#!/usr/bin/env python3
"""Structural checker for `plan/EXPERIMENTS.md` — the experiment register.

    PYTHONNOUSERSITE=1 python .claude/skills/experiment-spec/backlog.py [--strict]

NOT A GATED MEASUREMENT. It reads one markdown file, computes no project figure, writes nothing and
satisfies no `required_measurement`. It exists because every invariant it checks has already been
broken by hand at least once, and because a register that silently loses its shape stops being read.

WHAT IT CHECKS, and why each one is here rather than being obvious:

  * UNIQUE IDS. The file's own rule 1 says an ID is permanent and never reused. A duplicate is
    invisible to a reader scanning a 35-row table and fatal to any cross-reference.
  * FOUR COLUMNS PER ROW. The table renders wrong with three and swallows a cell with five, and the
    swallowed cell is usually the caveat — the one part rule 2 says matters most.
  * THE PROPOSED BLOCK EQUALS THE `*none yet*` ROWS. This is the file's own stated invariant and it
    is easy to break by annotating a row in place: marking X-040 superseded while it still sat in
    the Proposed block broke it, which is why that row now lives in its own section.
  * A READINESS MARKER ON EVERY ROW. `CODE READY` / `CODE PARTIAL` / `CODE NONE`, leading the design
    column. PARTIAL and NONE must NAME THE GAP — a bare `CODE NONE` is exactly the failure the
    annotation exists to prevent, so it is reported rather than accepted.

WHAT IT DOES NOT CHECK, deliberately. Whether a row's claim is true, whether a design file it points
at exists, or whether code marked READY really is. The first two would need a repo walk that goes
stale; the third is a judgement the skill asks you to make by RESOLVING the config, which a text
checker cannot do for you.

EXIT CODE. 0 unless `--strict`, which returns 1 when any invariant fails — so it can be wired into a
pre-commit hook later without changing the default, interactive behaviour of printing a work list.
"""
from __future__ import annotations

import argparse
import pathlib
import re
import sys

ROW = re.compile(r"^\| \*\*(X-\d{3})\*\* \|")
HEADING = re.compile(r"^## (.+)$")
MARKERS = ("CODE READY", "CODE PARTIAL", "CODE NONE")
#: The design cell of a row that has been superseded; it carries no readiness of its own.
SUPERSEDED = re.compile(r"\*superseded by X-\d{3}\*")


def _repo() -> pathlib.Path:
    return pathlib.Path(__file__).resolve().parents[3]


def _rows(text: str) -> list[tuple[str, str, list[str], str]]:
    """(id, section, cells, raw) for every row, in file order."""
    out, section = [], ""
    for line in text.splitlines():
        h = HEADING.match(line)
        if h:
            section = h.group(1).strip()
            continue
        m = ROW.match(line)
        if m:
            cells = [c.strip() for c in line.strip().strip("|").split(" | ")]
            out.append((m.group(1), section, cells, line))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--file", default="plan/EXPERIMENTS.md")
    ap.add_argument("--strict", action="store_true",
                    help="exit 1 when any invariant fails (default: report and exit 0)")
    args = ap.parse_args()

    path = _repo() / args.file
    if not path.is_file():
        print(f"MISSING {path}\n  The register arrived in this lineage by cherry-pick from a0cd871.")
        return 1
    rows = _rows(path.read_text(encoding="utf-8"))
    problems: list[str] = []

    print(f"{path.relative_to(_repo())} — {len(rows)} rows")

    seen: dict[str, str] = {}
    for rid, section, _cells, _raw in rows:
        if rid in seen:
            problems.append(f"DUPLICATE ID {rid} (also in {seen[rid]!r}) — IDs are permanent, never reused")
        seen[rid] = section

    for rid, _section, cells, _raw in rows:
        if len(cells) != 4:
            problems.append(f"{rid}: {len(cells)} columns, expected 4 — a swallowed cell is usually the caveat")

    proposed = {r for r, s, _c, _raw in rows if s.startswith("Proposed")}
    none_yet = {r for r, _s, c, _raw in rows if len(c) == 4 and "*none yet*" in c[3]}
    if proposed != none_yet:
        problems.append(
            "the proposed block and the `*none yet*` rows disagree — the file's own invariant\n"
            f"    proposed only : {sorted(proposed - none_yet) or '—'}\n"
            f"    none-yet only : {sorted(none_yet - proposed) or '—'}")

    ready: dict[str, list[str]] = {m: [] for m in MARKERS}
    unannotated, superseded, bare = [], [], []
    for rid, _section, cells, _raw in rows:
        design = cells[3] if len(cells) == 4 else ""
        if SUPERSEDED.search(design):
            superseded.append(rid)
            continue
        hit = next((m for m in MARKERS if m in design), None)
        if hit is None:
            unannotated.append(rid)
            continue
        ready[hit].append(rid)
        # PARTIAL and NONE must say what is missing: the marker plus an em-dash clause.
        if hit in ("CODE PARTIAL", "CODE NONE"):
            after = design.split(hit, 1)[1].lstrip("*").strip()
            if not after.startswith("—") or len(after) < 8:
                bare.append(f"{rid} ({hit} names no gap)")

    print()
    for m in MARKERS:
        ids = ready[m]
        print(f"  {m:14s} {len(ids):3d}   {', '.join(ids) if ids else '—'}")
    print(f"  {'superseded':14s} {len(superseded):3d}   {', '.join(superseded) or '—'}")
    print(f"  {'UNANNOTATED':14s} {len(unannotated):3d}   {', '.join(unannotated) or '—'}")

    if unannotated:
        problems.append(f"{len(unannotated)} row(s) carry no readiness marker: {', '.join(unannotated)}")
    if bare:
        problems.append("marker names no gap: " + "; ".join(bare))

    print()
    if problems:
        print(f"{len(problems)} problem(s):")
        for p in problems:
            print(f"  - {p}")
    else:
        print("all invariants hold")
    return 1 if (problems and args.strict) else 0


if __name__ == "__main__":
    sys.exit(main())
