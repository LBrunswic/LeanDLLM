#!/usr/bin/env python3
"""Mechanical closure checks for doc/techreport against the repository's authorities.

Run from the repo root:  python .claude/skills/techreport-sync/checks.py

Every check is a CLOSURE check: it asks whether two sets that must agree do agree. None of them
can tell you whether a *sentence* is true — that is the reading pass's job, and this script exists
only so the reading pass never spends its attention on something a set difference would have found.

Each check prints its own false-positive classes. A check that flags nothing is evidence; a check
that flags something is a triage list, not a defect list.
"""

from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
TEXDIR = ROOT / "doc" / "techreport"


def sh(*args: str) -> str:
    out = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
    return out.stdout.strip()


def tex_blob() -> str:
    return "".join(p.read_text() for p in sorted(TEXDIR.rglob("*.tex")))


def head(title: str) -> None:
    print(f"\n{'=' * 78}\n{title}\n{'=' * 78}")


# ── 1. stamp drift ───────────────────────────────────────────────────────────────────────────────
def check_stamp() -> None:
    head("1. STAMP DRIFT — how far the report's claimed commit is from HEAD")
    root_tex = (TEXDIR / "scmd-techreport.tex").read_text()
    m = re.search(r"\\newcommand\{\\reportcommit\}\{([^}]*)\}", root_tex)
    stamp = m.group(1) if m else None
    d = re.search(r"\\newcommand\{\\reportdate\}\{([^}]*)\}", root_tex)
    print(f"  \\reportcommit = {stamp}   \\reportdate = {d.group(1) if d else '?'}")
    if not stamp:
        print("  !! no stamp found")
        return
    if sh("git", "cat-file", "-t", stamp) != "commit":
        print(f"  !! {stamp} is not a commit in this repository — the stamp is unanchored")
        return
    n = sh("git", "rev-list", "--count", f"{stamp}..HEAD")
    print(f"  commits since the stamp: {n}")
    if n == "0":
        print("  the report is current with HEAD")
        return
    # Which authorities moved is the whole question; which code moved is not.
    authorities = [
        "config/gates.toml",
        "reports/SCOREBOARD.md",
        "reports/",
        "reports/gaps/",
        "WORK_REVIEW.md",
        "CLAUDE.md",
        "whitepaper.md",
        "plan/",
        "references/INDEX.md",
        "references/scmd.bib",
        "references/DISCREPANCIES.md",
        "references/gpu/",
    ]
    print("\n  authority files touched since the stamp (read these commits, in this order):")
    for a in authorities:
        files = sh("git", "diff", "--name-only", f"{stamp}..HEAD", "--", a)
        if files:
            k = len(files.splitlines())
            print(f"    {a:32} {k:3} file(s)")
    print("\n  commit subjects since the stamp:")
    for line in sh("git", "log", "--oneline", f"{stamp}..HEAD").splitlines():
        print(f"    {line}")


# ── 2. gap-ledger closure ────────────────────────────────────────────────────────────────────────
def check_gaps() -> None:
    head("2. GAP LEDGER — cited ids vs reports/gaps/*.json, both directions")
    ledger: dict[str, tuple[str, str]] = {}
    for f in sorted((ROOT / "reports" / "gaps").glob("*.json")):
        for g in json.loads(f.read_text()):
            ledger[g["id"]] = (f.stem, g.get("state") or "?")
    cited = set(re.findall(r"GAP-[A-Z0-9]+-\d+", tex_blob()))
    print(f"  ledger holds {len(ledger)}   report cites {len(cited)}")

    ghost = sorted(cited - set(ledger))
    print(f"\n  CITED BUT NOT IN THE LEDGER ({len(ghost)}) "
          "— a hard error: the report invented or misspelled an id")
    for g in ghost:
        print(f"    {g}")
    if not ghost:
        print("    none")

    missing = sorted(set(ledger) - cited)
    openish = [g for g in missing if ledger[g][1].startswith("open") or "inert" in ledger[g][1]]
    print(f"\n  OPEN IN THE LEDGER, NOT CITED ANYWHERE IN THE REPORT ({len(openish)}) "
          "— triage: each is either out of scope or an orphan finding")
    for g in openish:
        print(f"    {g:16} {ledger[g][0]:6} {ledger[g][1]}")
    if not openish:
        print("    none")
    print(f"\n  (closed/superseded and uncited: {len(missing) - len(openish)} — normally fine)")


# ── 3. bibliography closure, against BOTH the worktree and HEAD ──────────────────────────────────
def check_bib() -> None:
    head("3. BIBLIOGRAPHY — cited keys vs references/scmd.bib, worktree AND HEAD")
    tex = tex_blob()
    cited: set[str] = set()
    pat = r"\\(?:cite|textcite|parencite|shortcite|citeauthor|autocite)\*?(?:\[[^]]*\])*\{([^}]*)\}"
    for m in re.findall(pat, tex):
        cited |= {k.strip() for k in m.split(",") if k.strip()}
    cited -= {"#1"}  # \newcommand{\shortcite}[1]{\textcite{#1}} in macros.tex

    work = set(re.findall(r"@\w+\{([^,]+),", (ROOT / "references" / "scmd.bib").read_text()))
    head_bib = sh("git", "show", "HEAD:references/scmd.bib")
    at_head = set(re.findall(r"@\w+\{([^,]+),", head_bib))

    print(f"  cited {len(cited)}   in worktree bib {len(cited & work)}   in HEAD bib {len(cited & at_head)}")
    miss_w = sorted(cited - work)
    print(f"\n  CITED, ABSENT FROM THE WORKTREE BIB ({len(miss_w)}) — the build will fail")
    for k in miss_w:
        print(f"    {k}")
    if not miss_w:
        print("    none")

    only_work = sorted((cited & work) - at_head)
    print(f"\n  CITED, PRESENT ONLY UNCOMMITTED ({len(only_work)}) "
          "— the report does not build from a clean checkout of HEAD")
    for k in only_work:
        print(f"    {k}")
    if not only_work:
        print("    none")


# ── 4. gate-key triage ───────────────────────────────────────────────────────────────────────────
def check_gate_keys() -> None:
    head("4. GATE KEYS — snake_case \\code{} tokens that occur nowhere in config/gates.toml")
    gates = (ROOT / "config" / "gates.toml").read_text()
    cand = sorted({c.replace("\\_", "_") for c in re.findall(r"\\code\{([a-z0-9_\\]+)\}", tex_blob())
                   if "_" in c})
    absent = [c for c in cand if c not in gates and c.rstrip("_") not in gates]
    print(f"  {len(cand)} snake_case \\code{{}} tokens; {len(absent)} absent from gates.toml\n")
    print("  FALSE-POSITIVE CLASSES, all legitimate and all common here:")
    print("    · Python/Lean identifiers the report names as code (`resolve_device`, `to_additive`)")
    print("    · report-only metric names that live in reports/*.json, not in a gate")
    print("    · truncated prefixes the report factors out for line-breaking (`pass1_payload_`)")
    print("    · proposals not yet pinned — F-3's `n_seeds_min` is SUPPOSED to be absent")
    print("  What this check is really for: a key the report says was PINNED and that is not there.\n")
    for a in absent:
        print(f"    {a}")


# ── 5. build health ──────────────────────────────────────────────────────────────────────────────
def check_build() -> None:
    head("5. BUILD LOG — baselines from the last build in build/")
    log = TEXDIR / "build" / "scmd-techreport.log"
    if not log.exists():
        print("  no build/scmd-techreport.log — run `make -C doc/techreport all` first")
        return
    text = log.read_text(errors="replace")
    for pat, label, base in [
        (r"LaTeX Error", "LaTeX Error", 0),
        (r"Undefined control", "Undefined control seq", 0),
        (r"Citation .* undefined", "Citation undefined", 0),
        (r"Reference .* undefined", "Reference undefined", 0),
        (r"undefined", "'undefined' (any)", 2),
        (r"Overfull", "Overfull hbox", 4),
    ]:
        n = len(re.findall(pat, text))
        flag = "  ok" if n <= base else "  ^^ REGRESSION"
        print(f"    {label:24} {n:3}   (baseline {base}){flag}")
    print("\n  Baselines are 2026-08-08's: the two 'undefined' are pre-existing font-shape warnings")
    print("  (02-corpus.tex \\textsc{base} inside \\emph, 11-arch-lit.tex \\textbf{\\textsc{...}}),")
    print("  and the 4 overfull boxes predate the sync passes. Do not ship a regression on any row.")


def main() -> int:
    print(f"techreport-sync checks · repo {ROOT} · HEAD {sh('git', 'rev-parse', '--short', 'HEAD')}"
          f" · tree {'dirty' if sh('git', 'status', '--porcelain') else 'clean'}")
    for fn in (check_stamp, check_gaps, check_bib, check_gate_keys, check_build):
        fn()
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
