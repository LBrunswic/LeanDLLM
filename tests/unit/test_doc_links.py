"""Every `doc/…` path the configs and the package cite exists in the tree.

A config comment or a docstring that cites a document is how a reader finds out WHY a value is what
it is; a citation of a path that was never committed sends them nowhere, and nothing else notices
(X4-08: ten files cited `doc/v6beta-arms-2026-10-19.md`, which no commit on any branch touched).

Two citations are known absent and are listed rather than skipped: each names the branch that holds
the document, and `test_the_known_absent_list_is_still_absent` turns red the moment one arrives, so
the list cannot outlive its reason.
"""
from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCANNED = ("configs", "scmd")
CITED = re.compile(r"\bdoc/[A-Za-z0-9_./-]*[A-Za-z0-9_-]\.(?:md|toml|tex|pdf|html)\b")

#: Cited, absent from this lineage, committed on another one (WP-M B06, 2026-10-23). Not B06's to
#: carry over: neither file is in its allowed set, and each branch's document is that branch's record.
#: `doc/v5e-d7-arms-2026-10-13.md` left this list on 2026-10-29: it reached `main` from
#: pm/v5e-d7-analysis (33b37cb), and the v6/gen1 merge into `main` brought it into this lineage.
#: `doc/canvas-ladder-2026-09-10.md` left this list on 2026-11-02: the worktree cleanup merged
#: p15/canvas-ladder into `main` (record only) and committed the ladder's two documents.
KNOWN_ABSENT: dict[str, str] = {}


def _citations() -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for top in SCANNED:
        for f in sorted((REPO / top).rglob("*")):
            if f.suffix not in (".py", ".toml") or not f.is_file():
                continue
            for m in CITED.finditer(f.read_text(encoding="utf-8")):
                out.setdefault(m.group(0), []).append(str(f.relative_to(REPO)))
    return out


def test_every_doc_cited_in_configs_and_scmd_exists():
    cited = _citations()
    assert cited, "no doc/ citation found under configs/ or scmd/: the scan is broken"
    missing = {p: sorted(set(w)) for p, w in cited.items()
               if p not in KNOWN_ABSENT and not (REPO / p).exists()}
    assert not missing, (
        "cited documents absent from the tree (commit the document, or a pointer to where it "
        f"lives): {missing}")


def test_the_known_absent_list_is_still_absent():
    cited = _citations()
    for p in KNOWN_ABSENT:
        assert p in cited, f"{p} is no longer cited: drop it from KNOWN_ABSENT"
        assert not (REPO / p).exists(), f"{p} is in the tree now: drop it from KNOWN_ABSENT"
