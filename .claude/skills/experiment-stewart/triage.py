#!/usr/bin/env python3
"""Triage worklist for `plan/EXPERIMENTS.md` — what to ASK the maintainer about, row by row.

    PYTHONNOUSERSITE=1 python .claude/skills/experiment-stewart/triage.py [--json] [--id X-012 ...]

NOT A GATED MEASUREMENT and NOT A VERDICT. It reads the register and the repo tree, writes nothing,
and emits *candidates* for three kinds of question. Every candidate still has to be read in its row
and in the design it points at before it becomes a question; the signals below are text matches, and
a text match is how this project has been wrong before (`getattr` guards, literal greps for f-string
key families). The skill (`SKILL.md`) is what turns a candidate into a question.

THE THREE LANES, and the signal each one keys on:

  UNLOCK   — the row cannot move until someone supplies a missing detail or a decision:
             a `CODE PARTIAL` / `CODE NONE` gap, a `*none yet*` design, a pointer in the design cell
             that does not exist in this tree, a "blocked on X-0NN", or prose that names a decision
             as the maintainer's (deferred, re-confirm, "(a) … (b)", "may not be adoptable").
  PROMOTE  — the instrument exists and the row sits below where it could be: a `CODE READY` row in
             the Proposed block (code, no design), or a row blocked on a row that is now superseded.
  COST     — the row is expensive, and cheap to ask "is it still worth it?" about: GPU-day / epoch /
             seed figures in its text, words like DEAD / deferred / does-not-transfer, and every
             "Overlaps X-0NN" edge — two rows asking one question is where a withdrawal pays.

Reuses the row parser of `.claude/skills/experiment-spec/backlog.py`, so the two tools can never
disagree about what a row is.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve()
REPO = HERE.parents[3]

_spec = importlib.util.spec_from_file_location(
    "backlog", REPO / ".claude/skills/experiment-spec/backlog.py")
backlog = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(backlog)  # type: ignore[union-attr]

XREF = re.compile(r"\bX-\d{3}\b")
PATH = re.compile(r"`((?:plan|configs|tests|doc|tools|scmd|config|reports)/[^`\s]+?)`")
OVERLAP = re.compile(r"\b[Oo]verlaps? (X-\d{3}(?:(?:, | and | / |/)X-\d{3})*)")
BLOCKED = re.compile(r"blocked on (X-\d{3})")
COST = re.compile(
    r"~?\d+(?:\.\d+)?\s*(?:GPU-days?|GPU-hours?|days?\b)|\b\d+(?:\.\d+)? h\b|\b\d+\.\d+ d\b"
    r"|\b\d{2,3} epochs\b|\b(?:two|three|four|\d) seeds(?: per arm)?\b|\bSAM costs 2×")
DECISION = re.compile(
    r"maintainer'?s?\b|[Dd]eferred|re-confirm|may not be adoptable|is the maintainer's"
    r"|\*\*\(a\)\*\*|request for an AMENDMENT|not scheduled|[Oo]wed after")
STALE = re.compile(r"\bDEAD\b|does not transfer|not to transfer|cannot rank|RANKS and cannot"
                   r"|motion, not progress|[Dd]eferred")


def _missing_paths(cell: str) -> list[str]:
    out = []
    for p in PATH.findall(cell):
        p = p.split(":")[0].split("§")[0].rstrip(",.")
        if "*" in p or "<" in p:            # a glob or a template, not a pointer
            if not list(REPO.glob(p)):
                out.append(p)
            continue
        if not (REPO / p).exists():
            # `scmd/train/loop.param_groups` is a symbol inside a module, not a missing file
            mod = re.sub(r"\.[A-Za-z_]\w*$", ".py", p)
            if not (REPO / mod).exists():
                out.append(p)
    return out


def triage(ids: set[str] | None = None) -> list[dict]:
    rows = backlog._rows((REPO / "plan/EXPERIMENTS.md").read_text(encoding="utf-8"))
    superseded = {r for r, _s, c, _raw in rows
                  if len(c) == 4 and backlog.SUPERSEDED.search(c[3])}
    withdrawn_block = {r for r, s, _c, _raw in rows if s.startswith("Superseded")}
    named_by: dict[str, set[str]] = {}
    for rid, _s, cells, _raw in rows:
        for x in XREF.findall(" ".join(cells[2:])):
            if x != rid:
                named_by.setdefault(x, set()).add(rid)
    out = []
    for rid, section, cells, _raw in rows:
        if ids and rid not in ids:
            continue
        if rid in withdrawn_block:
            continue                          # kept forever, never re-asked
        text = " ".join(cells[2:]) if len(cells) >= 3 else ""
        design = cells[3] if len(cells) == 4 else ""
        marker = next((m for m in backlog.MARKERS if m in design), None)
        unlock, promote, cost = [], [], []

        if marker in ("CODE PARTIAL", "CODE NONE"):
            gap = design.split(marker, 1)[1].lstrip("*").strip().lstrip("—").strip()
            unlock.append(f"{marker}: {gap.split(' · ')[0][:160]}")
        if "*none yet*" in design:
            unlock.append("no design document (`*none yet*`)")
        for p in dict.fromkeys(_missing_paths(design)):
            unlock.append(f"design points at a path absent from this tree: {p}")
        for b in BLOCKED.findall(text):
            (promote if b in superseded else unlock).append(
                f"blocked on {b}" + (" — which is SUPERSEDED" if b in superseded else ""))
        last = -1
        for m in DECISION.finditer(text):
            if m.start() < last:             # one snippet per passage, not one per keyword
                continue
            s, e = max(0, m.start() - 70), min(len(text), m.end() + 90)
            unlock.append("decision named: …" + text[s:e] + "…")
            last = e

        if marker == "CODE READY" and section.startswith("Proposed"):
            promote.append("CODE READY in the Proposed block — the instrument exists, the design does not")

        for m in COST.finditer(text):
            cost.append(m.group(0))
        overlaps = sorted({x for g in OVERLAP.findall(text) for x in XREF.findall(g)} - {rid})
        for m in STALE.finditer(text):
            s = max(0, m.start() - 60)
            if any(text[s:m.end()] in c for c in cost):
                continue
            cost.append("relevance: …" + text[s:m.end() + 40] + "…")

        if unlock or promote or cost or overlaps:
            out.append({
                "id": rid, "name": cells[1] if len(cells) > 1 else "", "section": section,
                "marker": marker or ("superseded" if rid in superseded else "UNANNOTATED"),
                "unlock": unlock, "promote": promote,
                "cost": sorted(set(cost), key=cost.index), "overlaps": overlaps,
                "xrefs": sorted(set(XREF.findall(text)) - {rid}),
                "named_by": sorted(named_by.get(rid, ())),
            })
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--id", nargs="*", default=None, help="restrict to these row ids")
    args = ap.parse_args()
    items = triage(set(args.id) if args.id else None)
    if args.json:
        print(json.dumps(items, indent=1, ensure_ascii=False))
        return 0
    print(f"plan/EXPERIMENTS.md — {len(items)} rows carry at least one signal "
          "(candidates, not verdicts)\n")
    for it in items:
        print(f"{it['id']}  [{it['marker']}]  {it['name']}   ({it['section'][:40]})")
        for lane in ("unlock", "promote", "cost"):
            for s in it[lane]:
                print(f"    {lane.upper():8s} {s}")
        if it["overlaps"]:
            print(f"    {'OVERLAP':8s} {', '.join(it['overlaps'])}")
        if it["named_by"]:
            print(f"    {'NAMED BY':8s} {', '.join(it['named_by'])}  (dependents — read before withdrawing)")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
