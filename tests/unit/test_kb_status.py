"""Every count this project states about its own knowledge bases is derived, not remembered.

`references/STATUS.md` is the interleaved viewpoint: one row per claim the project rests on, graded
by how strongly it is pinned. This module is what keeps it — and the four `INDEX.md` files, and
`CLAUDE.md` — from drifting away from the filesystem.

THE REASON IT EXISTS. On 2026-08-09 the same defect was found three times in one afternoon:

  * `references/lean/INDEX.md` said "the 48 probes" against `len(PROBES) == 49`,
  * `CLAUDE.md` said `scmd/lean/probes.py`, "22 of them" against the same 49,
  * `CLAUDE.md` said the GPU KB had "23 findings" against an INDEX that lists 24.

Not one of the three was caught by anything, because until now no test had ever compared a STATED
count to a DERIVED one. Each was individually trivial; together they are the failure mode of a
knowledge base whose whole value proposition is that you can trust it without re-checking.

THE ONE DISTINCTION WORTH PRESERVING. A *historical* count is not a stale count. `references/lean/`
records a green probe run "at 48 probes", and that is an accurate record of a run that happened —
`f7616f7` added the 49th afterwards and never re-ran the suite. Bumping that 48 to a 49 would
fabricate a verification. So the KB carries a separate, explicitly-current `**Registry: N probes.**`
line, and this module checks *that* line against the module. Prose about the past stays free.

Cheap and hermetic: no Lean, no torch, no GPU, no network. `unit` tier, any host.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from scmd.lean.probes import PROBES

REPO = Path(__file__).resolve().parent.parent.parent
REFS = REPO / "references"
STATUS = REFS / "STATUS.md"

#: Anti-vacuity floors. Nearly every assertion below compares a parsed number to a derived one, and
#: a regex that silently stops matching turns the whole module green. Raise these with the KBs;
#: never lower one to make a run pass.
MIN_STATUS_ROWS = 10
MIN_GRADES = 6
MIN_INVENTORY_ROWS = 4

#: The six-grade vocabulary `STATUS.md` defines. A row grading a claim with anything else is either
#: a typo or an invented grade nobody defined, and both are worth failing on.
GRADES = {"P", "M", "A", "D", "L", "∅"}

#: Spelled-out counts appear in the findings headings ("The twenty-four findings these passes
#: produced"). Only the range the KBs actually use is worth supporting.
_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
    "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
    "twenty": 20, "twenty-one": 21, "twenty-two": 22, "twenty-three": 23, "twenty-four": 24,
    "twenty-five": 25, "twenty-six": 26, "twenty-seven": 27, "twenty-eight": 28,
    "twenty-nine": 29, "thirty": 30,
}


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


# ── the derived side: every count, taken from the filesystem or the module ───────────────────────

def _lean_probe_count() -> int:
    return len(PROBES)


def _gpu_probe_count() -> int:
    """The ids `gpu_probes.py` can produce, from its own registry lines.

    Deliberately the same parser `test_gpu_kb.py::_probe_ids` uses. If that one is broken this one
    is broken identically, which is better than two parsers disagreeing about the same file.
    """
    src = _read(REPO / "tools" / "measure" / "gpu_probes.py")
    return len(set(re.findall(r'"([A-F]-[a-z0-9-]+)"', src)))


def _train_probe_count() -> int:
    from tools.measure.train_probes import PROBES as TRAIN_PROBES
    return len(TRAIN_PROBES)


def _notes(kb: Path) -> int:
    d = kb / "notes"
    return len(list(d.glob("*.md"))) if d.is_dir() else 0


def _bib_keys() -> int:
    return len(re.findall(r"^@\w+\{([^,]+),", _read(REFS / "scmd.bib"), re.M))


def _archived_pdfs() -> int:
    return len(list((REFS / "pdf").glob("*.pdf")))


def _numbered_findings(index: Path) -> int:
    """Top-level numbered list items in a KB INDEX — the findings list.

    Counted as DISTINCT leading numbers rather than as lines, because the GPU INDEX writes its
    findings newest-first (24, 23, 18, 19, …) and a duplicate would otherwise inflate the total.
    """
    nums = re.findall(r"^(\d+)\. ", _read(index), re.M)
    return len(set(nums))


def _spelled(text: str, pattern: str) -> int:
    """Parse a heading like "## The twenty-four findings these passes produced"."""
    m = re.search(pattern, text, re.I)
    assert m, f"no heading matching {pattern!r} — the parser is broken, not the file"
    word = m.group(1).lower()
    assert word in _WORDS, f"unsupported spelled number {word!r}; extend _WORDS"
    return _WORDS[word]


# ── the stated side: STATUS.md itself ────────────────────────────────────────────────────────────

def _status_tables() -> list[list[list[str]]]:
    """Every markdown table in STATUS.md, as a list of rows of cells."""
    tables, current = [], []
    for line in _read(STATUS).splitlines():
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not all(set(c) <= set("-: ") for c in cells):     # skip the ---|--- separator
                current.append(cells)
        elif current:
            tables.append(current)
            current = []
    if current:
        tables.append(current)
    return tables


def _claim_matrix() -> list[list[str]]:
    """The claim matrix: the table whose header starts with `claim`."""
    for t in _status_tables():
        if t and t[0][0].lower() == "claim":
            return t[1:]
    raise AssertionError("STATUS.md has no claim matrix (a table whose first column is `claim`)")


def _inventory() -> list[list[str]]:
    """The KB inventory: the table whose header starts with `KB`."""
    for t in _status_tables():
        if t and t[0][0].upper() == "KB":
            return t[1:]
    raise AssertionError("STATUS.md has no KB inventory (a table whose first column is `KB`)")


# ── STATUS.md is internally coherent ─────────────────────────────────────────────────────────────

def test_the_claim_matrix_is_not_vacuous():
    rows = _claim_matrix()
    assert len(rows) >= MIN_STATUS_ROWS, (
        f"the claim matrix has {len(rows)} rows against a floor of {MIN_STATUS_ROWS}. Either claims "
        f"were dropped or the table parser stopped matching."
    )


def test_every_grade_used_is_one_the_vocabulary_defines():
    """An invented grade is a row that looks graded and is not."""
    used = set()
    for row in _claim_matrix():
        # The grade column carries markup: `**A**, and provisional`, `**L** / **∅** uniformly`.
        here = {g for g in GRADES if re.search(rf"\*\*{re.escape(g)}\*\*", row[3])}
        assert here, (
            f"row {row[0]!r} names no grade from the vocabulary in its grade column {row[3]!r}. "
            f"An ungraded row is a claim listed without being assessed, which is what this file "
            f"exists to prevent."
        )
        used |= here
    assert len(used) >= MIN_GRADES - 2, (
        f"only {sorted(used)} appear in the matrix; a vocabulary nothing uses is decoration"
    )


def test_the_vocabulary_table_defines_every_grade():
    body = _read(STATUS)
    for g in GRADES:
        assert re.search(rf"\|\s*\*\*{re.escape(g)}\*\*\s*\w*\s*\|", body), \
            f"grade {g!r} is not defined in STATUS.md's vocabulary table"


def test_every_fixture_the_matrix_names_exists():
    """A row arguing from `tests/fixtures/x.json` is only as good as that file."""
    named = set(re.findall(r"tests/fixtures/([A-Za-z0-9_/]+\.json)", _read(STATUS)))
    assert named, "STATUS.md names no fixture — the parser is broken, not the file"
    for rel in sorted(named):
        assert (REPO / "tests" / "fixtures" / rel).is_file(), \
            f"STATUS.md argues from tests/fixtures/{rel}, which does not exist"


# ── the counts: STATUS.md's inventory against the filesystem ─────────────────────────────────────

def test_the_inventory_note_and_probe_counts_are_the_real_ones():
    """THE ONE THIS MODULE WAS WRITTEN FOR. See the docstring."""
    derived = {
        "`references/`": (_notes(REFS), None),
        "`references/lean/`": (_notes(REFS / "lean"), _lean_probe_count()),
        "`references/gpu/`": (_notes(REFS / "gpu"), _gpu_probe_count()),
        "`references/train/`": (_notes(REFS / "train"), _train_probe_count()),
    }
    rows = _inventory()
    assert len(rows) >= MIN_INVENTORY_ROWS, f"the inventory lists only {len(rows)} KBs"
    seen = set()
    for row in rows:
        kb = row[0]
        assert kb in derived, f"the inventory lists an unknown KB {kb!r}"
        seen.add(kb)
        want_notes, want_probes = derived[kb]
        assert row[2] == str(want_notes), \
            f"{kb} inventory says {row[2]} notes; the filesystem has {want_notes}"
        if want_probes is not None:
            assert row[3] == str(want_probes), \
                f"{kb} inventory says {row[3]} probes; the registry has {want_probes}"
    assert seen == set(derived), f"the inventory is missing {sorted(set(derived) - seen)}"


# ── the counts: the four other surfaces, against the same derived numbers ────────────────────────

def test_the_train_index_registry_line_matches_the_module():
    """Same guard as the Lean one, on the KB that landed 2026-08-09 — so its INDEX cannot acquire
    the "48 probes" defect that motivated this whole module."""
    m = re.search(r"\*\*Registry:\s*(\d+)\s*probes", _read(REFS / "train" / "INDEX.md"))
    assert m, "references/train/INDEX.md has no `**Registry: N probes**` line"
    assert int(m.group(1)) == _train_probe_count(), (
        f"references/train/INDEX.md states {m.group(1)} probes; the registry has "
        f"{_train_probe_count()}"
    )


def test_the_lean_index_registry_line_matches_the_module():
    """The line that replaced the stale "48 probes". It is explicitly about NOW, so it may be
    checked; the historical green-run record beside it is about a past run and may not."""
    m = re.search(r"\*\*Registry:\s*(\d+)\s*probes", _read(REFS / "lean" / "INDEX.md"))
    assert m, "references/lean/INDEX.md has no `**Registry: N probes**` line"
    assert int(m.group(1)) == _lean_probe_count(), (
        f"references/lean/INDEX.md states {m.group(1)} probes; `scmd.lean.probes.PROBES` has "
        f"{_lean_probe_count()}"
    )


def test_claude_md_states_the_real_lean_probe_count():
    m = re.search(r"`scmd/lean/probes\.py`,\s*\n?\s*(\d+)\s+of them", _read(REPO / "CLAUDE.md"))
    assert m, "CLAUDE.md no longer states a probe count for scmd/lean/probes.py"
    assert int(m.group(1)) == _lean_probe_count(), (
        f"CLAUDE.md says {m.group(1)} Lean probes; the registry has {_lean_probe_count()}"
    )


def test_claude_md_states_the_real_gpu_findings_count():
    gpu_index = _read(REFS / "gpu" / "INDEX.md")
    listed = _numbered_findings(REFS / "gpu" / "INDEX.md")
    heading = _spelled(gpu_index, r"##\s+The\s+([a-z-]+)\s+findings")
    assert heading == listed, \
        f"references/gpu/INDEX.md's heading says {heading} findings; it lists {listed}"
    m = re.search(r"\*\*(\d+)\s+findings\*\*", _read(REPO / "CLAUDE.md"))
    assert m, "CLAUDE.md no longer states a GPU findings count"
    assert int(m.group(1)) == listed, \
        f"CLAUDE.md says {m.group(1)} GPU findings; references/gpu/INDEX.md lists {listed}"


def test_the_lean_findings_heading_matches_its_own_list():
    index = REFS / "lean" / "INDEX.md"
    listed = _numbered_findings(index)
    heading = _spelled(_read(index), r"##\s+The\s+([a-z-]+)\s+findings")
    assert heading == listed, \
        f"references/lean/INDEX.md's heading says {heading} findings; it lists {listed}"


def test_claude_md_states_the_real_library_size():
    """`references/` is the one KB whose size CLAUDE.md quotes in the spine."""
    m = re.search(r"\*\*(\d+)\s+entries,\s*(\d+)\s+archived\s+PDFs", _read(REPO / "CLAUDE.md"))
    assert m, "CLAUDE.md no longer states the library size"
    assert int(m.group(1)) == _bib_keys(), \
        f"CLAUDE.md says {m.group(1)} bib entries; scmd.bib has {_bib_keys()}"
    assert int(m.group(2)) == _archived_pdfs(), \
        f"CLAUDE.md says {m.group(2)} archived PDFs; references/pdf/ has {_archived_pdfs()}"


# ── the shape STATUS.md asserts about the world ──────────────────────────────────────────────────

def test_the_producerless_fixtures_really_have_no_producer():
    """STATUS.md's central argument for `references/train/` is that six fixtures carrying the
    project's training evidence are written by nothing. If someone wires a producer, that argument
    weakens and the grade should move from A — so this fails rather than going quietly stale."""
    # `ambient_baseline.json` LEFT this list on 2026-08-19: `tools/measure/ambient_baseline.py`
    # exists on the corpus lineage, which the branch this test arrived on could not see. That is the
    # test working — it refused to go quietly stale across a merge — and the STATUS.md row moved with
    # it. Five remain.
    orphans = [
        "heldout_curves.json", "r4_pilot_arm_comparison.json", "pass1_host_reproducibility.json",
        "corpus_shape.json", "holdout_contamination.json",
    ]
    # `tools/measure/train_probes.py` is EXCLUDED, and the exclusion is the distinction this test is
    # about. It READS all six as digested Layer-1 inputs; reading is not producing. That is exactly
    # `references/train/OPEN.md` T-1: the KB makes the evidence checkable (a moved input is now a red
    # test) without making it re-derivable, so the grade stays A. If the exclusion ever hides a real
    # producer, that producer is in the wrong file.
    # `example_quality.py` JOINED the exclusion at the 2026-08-22 merge, for the identical reason
    # and by the identical mechanism: it names `r4_pilot_arm_comparison.json` as the DEFAULT of its
    # `--universe` argument, and it reaches that file through `read_text()` and nothing else. It was
    # written on the corpus lineage this test's branch could not see, so the merge is the first
    # moment the two met — the same thing that happened to `ambient_baseline.json` three days
    # earlier, in the other direction.
    # THE EXCLUSION LIST IS THE WEAK PART OF THIS TEST AND SAYING SO IS THE POINT: the predicate is
    # "the filename appears in a source file", which cannot distinguish reading from writing, so
    # every reader has to be named here by hand — and a genuine producer could be hidden by someone
    # extending this list carelessly. Before adding a name, open the file and confirm it never
    # WRITES the fixture. Both current entries were checked that way.
    haystack = "\n".join(
        _read(p) for d in ("tools", "scmd") for p in (REPO / d).rglob("*.py")
        if p.name not in ("train_probes.py", "example_quality.py")
    ) + _read(REPO / "Makefile")
    still_orphan = [f for f in orphans if f not in haystack]
    for f in orphans:
        assert (REPO / "tests" / "fixtures" / f).is_file(), f"STATUS.md names {f}, which is gone"
    assert still_orphan == orphans, (
        f"these fixtures now have a producer: {sorted(set(orphans) - set(still_orphan))}. That is "
        f"good news — move their STATUS.md rows off grade A and update this list."
    )


def test_status_is_not_a_report():
    """`tools/scoreboard.py verify` re-derives everything in `reports/` and runs in pre-commit. A
    hand-written matrix there would either break it or need an exemption."""
    assert not (REPO / "reports" / "STATUS.md").exists(), \
        "STATUS.md belongs in references/, not reports/ — see its own header"


def test_status_cannot_be_read_by_a_gate():
    gates = _read(REPO / "config" / "gates.toml")
    assert "STATUS.md" not in gates, \
        "config/gates.toml references STATUS.md; a grade is not a measurement and must not gate"


def test_the_inventory_open_md_column_is_derived_not_asserted():
    """"Unresolved is a result, an absent row is not" — so the inventory's last column is a claim
    about the filesystem and must be checked against it.

    This one caught its own author. STATUS.md was written with `yes` against `references/` while
    `references/OPEN.md` did not yet exist — true by the end of the commit, false when the row was
    typed, and nothing would have noticed if the file had never landed.
    """
    kb_dir = {
        "`references/`": REFS,
        "`references/lean/`": REFS / "lean",
        "`references/gpu/`": REFS / "gpu",
        "`references/train/`": REFS / "train",
    }
    for row in _inventory():
        kb, stated = row[0], row[-1].strip().lower()
        assert stated in {"yes", "no", "**no**"}, \
            f"{kb}'s OPEN.md column reads {row[-1]!r}; it must be yes or no"
        real = (kb_dir[kb] / "OPEN.md").is_file()
        assert real == stated.startswith(("yes",)), (
            f"{kb} inventory says OPEN.md {stated!r}; the filesystem says "
            f"{'present' if real else 'absent'}"
        )


# ── R-9: what the quote verifier can and cannot certify ──────────────────────────────────────────

def test_the_quote_verifier_checks_prose_and_never_a_formula():
    """R-9, pinned. `references/OPEN.md` and `CLAUDE.md` both now say the guarantee covers PROSE.

    The mechanism is `NON_PROSE` splitting on `^ × · − ∝` plus `MIN_FRAGMENT = 24` dropping the
    pieces, so a formula never reaches `_found_in_pdf` at all. That is what makes the corruption in
    44 of 250 archived PDFs harmless HERE — no false verification is possible — and it is also why
    "every load-bearing number is confirmed verbatim" was too strong.

    If this ever goes red, a formula HAS become checkable and the two prose corrections should be
    revisited rather than the test relaxed.
    """
    import sys
    sys.path.insert(0, str(REPO / "tests" / "unit"))
    from test_refs_quotes import _bib_eprints, _verbatim_fragments

    superscripty = re.compile(r"\^|[⁰¹²³⁴⁵⁶⁷⁸⁹]|[₀-₉]|×\s*10")
    eprints = _bib_eprints()
    checked = offenders = 0
    for note in sorted((REFS / "notes").glob("*.md")):
        if note.stem not in eprints:
            continue
        for frag in _verbatim_fragments(_read(note)):
            checked += 1
            if superscripty.search(frag):
                offenders += 1
    assert checked >= 2000, f"only {checked} fragments parsed — the extractor moved, not the notes"
    assert offenders == 0, (
        f"{offenders} checked fragments now carry superscript structure. `_norm` keeps only "
        f"alphanumerics, so it cannot tell `10^1.956` from `101.956` — the very ambiguity behind "
        f"the 13-orders-of-magnitude error. Update references/OPEN.md R-9 before relaxing this."
    )


def test_the_load_bearing_number_claim_is_not_overstated():
    """`CLAUDE.md` used to say all four load-bearing numbers were "confirmed verbatim". Only 43.0%
    is inside a mechanically-checked fragment; the corrected sentence must say so."""
    body = _read(REPO / "CLAUDE.md")
    assert "confirmed verbatim against the archived\nPDF." not in body, \
        "the overstated claim is back — see references/OPEN.md R-9"
    assert "by\na human reading it" in body or "by a human reading it" in body, \
        "CLAUDE.md no longer states HOW the load-bearing numbers were checked"
