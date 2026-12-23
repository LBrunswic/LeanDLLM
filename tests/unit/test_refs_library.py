"""`references/` is maintained in several hand-synced places and nothing checked them until now.

A reference lives in `scmd.bib`, in `references/INDEX.md`'s tier tables and in `whitepaper.md`'s
Appendix B — and until 2026-08-01 the only thing keeping those in agreement was care. That held for
29 references and would not have held for 39: the Tier C pass added ten keys across every file in one
sitting, which is exactly the shape of edit that drops one row somewhere nobody looks.

**CLAUDE.md is the fourth surface and stopped being a duplicate on 2026-08-05.** It reproduced all
248 rows so a bib key could be resolved without opening a file; measured, that cost ~17k tokens of
every session's context — 45% of the file — to save a grep. It now carries a curated SPINE (the
entries substantiating C1/C2/C3 and §9's machinery) plus a pointer at `INDEX.md`, so its test asserts
SUBSET rather than equality. `INDEX.md` keeps the exact-equality contract and is where the library
lives.

The library's own invariants, from `scmd.bib`'s header comment: every entry has a note file, and
every entry except the paywalled monograph has an archived PDF.

Deliberately cheap. This never opens a PDF — the archive is ~87 MB and growing — only `iterdir()`
names and `stat().st_size`. It does not use the `fixture_sha` helper either: hashing 38 PDFs would
cost seconds and would write into the `cpu` tier's attestation, which is for evidence a stage claims,
not for documentation hygiene. It is unmarked, so it runs in the `unit` tier.

No gate in `config/gates.toml` and no measurement row: this produces no number about mathlib or
node1. It is a consistency check on prose.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent.parent
REFS = REPO / "references"

#: The entries with no archived PDF, each for the same reason: a journal publication with no arXiv
#: preprint, so there is nothing to fetch from `arxiv.org/pdf/<id>`. Declared here as a single
#: reviewable line — the same idiom as `.githooks/large-allowlist`, where every exception carries
#: its reason. `robertson2009bm25` is a paywalled Now Publishers monograph; `meng2009relevance` is
#: Journal of Applied Logic 7(1), whose public Cambridge author copy the note names and quotes.
#: Anything else missing a PDF is a fetch that silently failed, which is what the assertion catches.
#: Tier F additions (2026-08-02): `clune2024duper` is a LIPIcs open-access publication and
#: `carneiro2019leantt` a CMU thesis distributed as a GitHub release — neither has an arXiv
#: preprint, so neither can live at `pdf/<eprint>.pdf` without orphaning the file under
#: `test_every_archived_pdf_is_claimed_by_a_bib_entry`; each note names and quotes its public copy.
#: Tier G third-pass additions (2026-08-03): `huang2020tfixup` is PMLR v119 only and
#: `wang2021posbert` is an ICLR 2021 OpenReview paper whose every OpenReview endpoint now returns
#: HTTP 403 — its note names the Wayback Machine command that recovers the same PDF. Both were
#: quote-checked against those copies; neither is reachable at `pdf/<eprint>.pdf`, and neither is
#: covered by `test_refs_quotes.py`, which is the standing cost of a NO_PDF row.
#: Tier G.7 (2026-08-09): `bergstra2012randomsearch` is JMLR-only — searched, zero arXiv hits on the
#: exact title — and the tier's own preamble argues why the founding paper of the field is worth a
#: NO_PDF row. Its quotes were read from the public JMLR PDF, not from memory.
#: Tier I additions (2026-08-17) — four pre-arXiv or proceedings-only classics a depth-k review
#: cannot omit: `shervashidze2011wl` (JMLR 12, open access), `shiv2019treepe` (NeurIPS 2019
#: proceedings), and Schulz's two term-indexing papers `schulz2012fingerprint` (IJCAR 2012, LNCS
#: 7364) and `schulz2013fvindexing` (LNAI 7788), both from the author's own index at eprover.org.
#: Each note carries the `curl` line that recovers the exact bytes, and each was quote-checked by
#: hand against that copy on 2026-08-17. This tier doubled the NO_PDF count on purpose: the
#: alternative was a review of depth-k graph encodings that does not cite the Weisfeiler-Lehman
#: subtree kernel.
#: Tier J addition (2026-08-17): `schneider2025slottedegraphs` is PLDI 2025 / PACMPL 9 with no
#: arXiv preprint; its note carries the authors' public copy and the `curl` line. One row, against
#: a 34-entry tier, because the rest of that lane is on arXiv.
#: MERGED 2026-08-22, and this set is RECOMPUTED rather than taken from either branch. Tier G.7 and
#: Tiers I/J were written on branches that never saw each other, so each side's frozenset was a
#: complete list of the library IT knew. Taking one would have silently dropped the other's rows and
#: re-broken the `keys - pdfs == NO_PDF` set-equality below. Twelve members, and the merged tree
#: measures 353 bib entries against 341 archived PDFs — 353 - 341 = 12, which is the arithmetic
#: that makes this a derivation and not a choice.
NO_PDF = frozenset({
    "robertson2009bm25", "meng2009relevance", "clune2024duper", "carneiro2019leantt",
    "huang2020tfixup", "wang2021posbert", "bergstra2012randomsearch",
    "shervashidze2011wl", "shiv2019treepe", "schulz2012fingerprint", "schulz2013fvindexing",
    "schneider2025slottedegraphs",
})

#: Anti-vacuity floor. Every assertion below is a set comparison, and a regex that silently stops
#: matching turns all of them into `set() == set()`, which passes while checking nothing. This is
#: the guard: the parsers must find at least the library that existed when they were written.
#: Raised 39 -> 45 when Tier E landed, 45 -> 50 when Tier F landed at the S7b substrate fork,
#: and 50 -> 130 when Tier G landed the P4/P5 build surface (2026-08-03) — 81 notes were produced
#: and two lanes independently wrote up arXiv:2410.18514, so the merged tier is 80.
#: 130 -> 194 when Tier G's second pass deepened the same four lanes by 64, and 194 -> 248 when its
#: third pass added 54 more (16 architecture, 13 context, 13 diffusion, 12 pretraining).
#: 248 -> 269 when Tier G.7 landed the hyperparameter-search methodology lane (13 entries,
#: 2026-08-09). That bump was LARGER than the tier because the floor had drifted 8 keys behind a
#: 256-key library — slack in the safe direction, but 8 keys could have been deleted with nothing
#: going red, which is not what an anti-vacuity guard is for. `references/OPEN.md` R-7 recorded the
#: lag; raising it to the true count closed that row.
#: 269 -> 353 at the 2026-08-22 merge, which brought Tier H's 4 (2026-08-11), Tier I's 46
#: (2026-08-17, the graph-tokenization and lossy-graph-embedding surface, five lanes) and Tier J's
#: 34 (2026-08-17, the solution hunt) alongside G.7. The other branch's floor was 330 — slack again,
#: against its own 340 — and taking it here would have RE-OPENED R-7 with a lag of 23 while
#: `references/OPEN.md`, which merged cleanly, still reads ANSWERED. So this is the exact library
#: size, `grep -cE '^@[A-Za-z]+\{' references/scmd.bib` on the merged tree.
#: 353 -> 379 here (2026-09-17): Tier K's 19 (2026-09-16, P17's pad/LR/optimiser literature) had
#: never bumped this floor at all — an R-7-shaped lag of 19, caught only because Tier L's 7
#: (2026-09-17, the stochastic-to-classical LR phase-transition follow-up) needed a bump of its
#: own. 353 + 19 + 7 = 379, the exact `grep -cE '^@[A-Za-z]+\{' references/scmd.bib` count.
#: 379 -> 398 (2026-09-18): **the same lag happened again, one tier later.** Tier M's 3 (the
#: catapult surface, 2026-09-18) did not bump it either, so the floor was 3 behind before Tier N's
#: 16 (the P17 round-2 review) were added. 379 + 3 + 16 = 398. Twice in three tiers is a pattern,
#: not an accident: the bump is invisible to every other test, so a tier lands green without it.
#: Raise it with the library, never lower it.
#: 398 -> 419 (2026-12-23): Tier O's 21 (the tokens-per-parameter ratio, theory and practice, for
#: the ICML paper's page-1 figure), bumped in the same change that adds them.
MIN_KEYS = 419

#: Anti-vacuity floor for `references/OPEN.md`, the library's open-questions ledger — the shape
#: `references/gpu/OPEN.md` and `references/lean/OPEN.md` have always had and this one did not until
#: 2026-08-09. A question is closed by being ANSWERED IN PLACE (a `> **ANSWERED …**` block above the
#: original text, which is what the GPU ledger does), never by deleting the row — so this count is
#: monotone and a drop means someone tidied a question away.
MIN_OPEN_QUESTIONS = 8

#: Anti-vacuity floor for the coverage matrix specifically. It used to be `MIN_KEYS - 5`, which
#: assumed the matrix names very nearly every reference — true at 50 entries and false from Tier G
#: on, because that tier's 81 entries answer *build decisions* and many bear on no §-level claim
#: the matrix indexes. The matrix is a subset BY DESIGN (see
#: `test_the_coverage_matrix_and_the_prose_files_name_only_keys_that_exist`, which asserts subset,
#: not equality), so its floor is now its own number. Raise it when the matrix grows; never lower
#: it to make a failing run pass.
MIN_COVERAGE_KEYS = 60

#: Anti-vacuity floor for CLAUDE.md's SPINE. It was `MIN_KEYS` until 2026-08-05, when the tier tables
#: below Tier B were replaced by a pointer at `references/INDEX.md`: the duplicate cost ~17k tokens
#: of every session's context to save a file read, which is a bad trade against a grep. What stays is
#: the ~29 entries that substantiate C1/C2/C3 and §9's machinery — the ones an agent must not need to
#: be told to look up — plus the prose findings. Raise it if the spine grows; the point of the number
#: is to catch a parser that stopped matching, not to pin a curation.
MIN_CLAUDE_SPINE_KEYS = 25

#: `@type{key,` at column 0 with the comma at end of line — the file's own convention.
BIB_ENTRY = re.compile(r"^@(\w+)\{([A-Za-z][A-Za-z0-9]*),$", re.MULTILINE)
BIB_EPRINT = re.compile(r"^\s*eprint\s*=\s*\{(\d{4}\.\d{4,5})\},?$", re.MULTILINE)

#: A bib key in prose. Selective on purpose: requires lowercase-letters + 4 digits + alphanumerics,
#: which rejects `novel_premises` (underscore), `2606.12594` (leading digit), `ms16k` (two digits)
#: and `pdftotext` (no digits).
KEY_IN_PROSE = re.compile(r"`([a-z]+\d{4}[a-z0-9]+)`")


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _bib() -> dict[str, str]:
    """key -> entry type."""
    return {m.group(2): m.group(1) for m in BIB_ENTRY.finditer(_read(REFS / "scmd.bib"))}


def _bib_eprints() -> dict[str, str]:
    """key -> arXiv id, by walking entries in order and attaching the eprint that follows."""
    text = _read(REFS / "scmd.bib")
    out: dict[str, str] = {}
    entries = list(BIB_ENTRY.finditer(text))
    for i, m in enumerate(entries):
        end = entries[i + 1].start() if i + 1 < len(entries) else len(text)
        found = BIB_EPRINT.search(text, m.end(), end)
        if found:
            out[m.group(2)] = found.group(1)
    return out


def _section(text: str, start: str, stop: str) -> str:
    """The slice between two headings, so a key-set scan does not leak into the next section.

    `stop` is matched as a whole line. Matching it as a substring looked fine until Tier D, whose
    stop delimiter is a `---` rule and whose table separator is `|---|---|---|---|` — the substring
    search hit the separator and returned a section containing no data rows, which the anti-vacuity
    floor then caught. Whole-line matching is what was meant.
    """
    a = text.index(start)
    rest = text[a + len(start):]
    for m in re.finditer(r"^" + re.escape(stop), rest, re.MULTILINE):
        return text[a:a + len(start) + m.start()]
    raise AssertionError(f"no line starting {stop!r} after {start!r}")


def _index_tier_keys() -> set[str]:
    """Keys in INDEX.md's tier tables and the counter-evidence table — NOT Tier D, which is repos."""
    text = _read(REFS / "INDEX.md")
    body = _section(text, "## Tier A", "## Tier D")
    return {m.group(1) for m in KEY_IN_PROSE.finditer(body)}


# ── the parsers must actually find something ─────────────────────────────────────────────────────

def test_the_library_is_not_empty_and_every_parser_found_something():
    """The one test that makes the rest of this file mean anything.

    Every other assertion here is a set comparison. If a regex stops matching — a heading is
    renamed, a table is reformatted — the comparison becomes `set() == set()` and passes while
    checking nothing at all. This test is the floor under that failure mode.
    """
    bib = _bib()
    assert len(bib) >= MIN_KEYS, f"only {len(bib)} bib entries; the parser or the library shrank"
    for name, keys in (
        ("INDEX.md tiers", _index_tier_keys()),
        ("Appendix B", _appendix_b_keys()),
    ):
        assert len(keys) >= MIN_KEYS, f"{name} yielded {len(keys)} keys — the parser stopped matching"
    # CLAUDE.md carries a curated SPINE, not the whole library — see `MIN_CLAUDE_SPINE_KEYS`.
    assert len(_claude_keys()) >= MIN_CLAUDE_SPINE_KEYS, \
        f"CLAUDE.md index yielded {len(_claude_keys())} keys — the parser stopped matching"
    # The coverage matrix is a SUBSET by design — `ren2025deepseekproverv2` and `xin2025realprover`
    # are §1.1 prior-art rows with no claim to bound — so it gets a proportionate floor rather than
    # the exact one. Still enough to catch a parser that stopped matching entirely.
    assert len(_coverage_keys()) >= MIN_COVERAGE_KEYS, "the coverage-matrix parser stopped matching"


# ── bib ↔ notes ↔ pdf ────────────────────────────────────────────────────────────────────────────

def test_every_bib_key_has_a_note_file():
    missing = sorted(k for k in _bib() if not (REFS / "notes" / f"{k}.md").is_file())
    assert not missing, f"bib entries with no notes/<key>.md: {missing}"


def test_every_note_file_has_a_bib_entry():
    bib = _bib()
    orphans = sorted(p.stem for p in (REFS / "notes").glob("*.md") if p.stem not in bib)
    assert not orphans, f"note files with no bib entry: {orphans}"


def test_every_note_headline_names_its_own_key():
    """A note copied from a sibling and half-edited is the drift this catches."""
    bad = []
    for p in sorted((REFS / "notes").glob("*.md")):
        first = _read(p).lstrip().splitlines()[0]
        if not first.startswith(f"# {p.stem} "):
            bad.append(f"{p.name}: {first[:70]!r}")
    assert not bad, "note H1 does not lead with its own key:\n  " + "\n  ".join(bad)


def test_every_bib_entry_has_an_archived_pdf_except_the_paywalled_monograph():
    eprints = _bib_eprints()
    missing = sorted(k for k, i in eprints.items() if not (REFS / "pdf" / f"{i}.pdf").is_file())
    assert not missing, f"bib entries whose eprint has no archived PDF: {missing}"
    # The exception set must be exactly the keys with no eprint at all, so a future entry that
    # silently loses its `eprint` field cannot hide inside the exemption.
    assert set(_bib()) - set(eprints) == NO_PDF


def test_every_archived_pdf_is_claimed_by_a_bib_entry():
    """An orphan PDF is megabytes of unexplained history that the size hook will never flag."""
    claimed = set(_bib_eprints().values())
    orphans = sorted(p.name for p in (REFS / "pdf").glob("*.pdf") if p.stem not in claimed)
    assert not orphans, f"PDFs no bib entry points at: {orphans}"


def test_a_note_points_at_the_pdf_its_own_bib_entry_names():
    bad = []
    for key, eprint in sorted(_bib_eprints().items()):
        body = _read(REFS / "notes" / f"{key}.md")
        if f"pdf/{eprint}.pdf" not in body:
            bad.append(f"{key} -> expected pdf/{eprint}.pdf")
    assert not bad, "note cites the wrong archived PDF:\n  " + "\n  ".join(bad)


# ── the four hand-synced indexes ─────────────────────────────────────────────────────────────────

def _claude_keys() -> set[str]:
    body = _section(_read(REPO / "CLAUDE.md"), "### Index", "## Citation hygiene")
    return {m.group(1) for m in KEY_IN_PROSE.finditer(body)}


def _appendix_b_keys() -> set[str]:
    body = _section(_read(REPO / "whitepaper.md"), "## Appendix B", "## Appendix C")
    return {m.group(1) for m in KEY_IN_PROSE.finditer(body)}


def _coverage_keys() -> set[str]:
    body = _section(_read(REFS / "INDEX.md"), "## Coverage by claim", "## Provenance")
    return {m.group(1) for m in KEY_IN_PROSE.finditer(body)}


def test_the_index_tier_tables_carry_exactly_the_bib_key_set():
    bib, idx = set(_bib()), _index_tier_keys()
    assert bib == idx, f"only in bib: {sorted(bib - idx)} · only in INDEX.md: {sorted(idx - bib)}"


def test_claude_mds_spine_names_only_keys_that_exist_and_points_at_the_full_index():
    """CLAUDE.md carries a SPINE, not a duplicate index, and the difference is deliberate.

    Until 2026-08-05 this asserted `bib == claude` — CLAUDE.md reproduced all 248 rows so a bib key
    could be resolved without opening a file. Measured, that convenience cost **~17k tokens of every
    session's context**, 45% of the file, to save a grep. The tables below Tier B are now a pointer
    at `references/INDEX.md`, which keeps its own exact-equality test against `scmd.bib`
    (`test_the_index_tier_tables_carry_exactly_the_bib_key_set`) and is where the whole library
    lives.

    So the invariant here inverts: SUBSET, not equality. A key named in CLAUDE.md must exist —
    a spine entry pointing at a note that was renamed is the failure this still catches — but the
    library may hold keys CLAUDE.md does not name, which is now the normal state for 219 of them.

    The second assertion is what keeps the curation navigable: if the spine ever stops naming the
    file that holds the rest, the trim has turned a duplicate into a loss.
    """
    bib, cl = set(_bib()), _claude_keys()
    orphans = sorted(cl - bib)
    assert not orphans, f"CLAUDE.md names keys with no bib entry: {orphans}"
    assert len(cl) < len(bib), (
        "CLAUDE.md names every bib key again. The tier tables were removed on purpose; if the "
        "library shrank to the spine instead, this test is measuring the wrong thing.")

    body = _section(_read(REPO / "CLAUDE.md"), "### Index", "## Citation hygiene")
    assert "references/INDEX.md" in body, \
        "the spine no longer points at the full index — the trim has become a loss, not a pointer"


def test_appendix_b_carries_the_same_key_set():
    bib, ap = set(_bib()), _appendix_b_keys()
    assert bib == ap, f"only in bib: {sorted(bib - ap)} · only in Appendix B: {sorted(ap - bib)}"


def test_claude_mds_index_links_point_at_the_row_they_are_on():
    """A copy-pasted row that keeps the previous row's links passes a key-set check and is wrong."""
    eprints = _bib_eprints()
    body = _section(_read(REPO / "CLAUDE.md"), "### Index", "## Citation hygiene")
    bad = []
    for line in body.splitlines():
        note = re.search(r"\(references/notes/([a-z0-9]+)\.md\)", line)
        pdf = re.search(r"\(references/pdf/(\d{4}\.\d{4,5})\.pdf\)", line)
        if not note:
            continue
        key = note.group(1)
        if not line.lstrip().startswith(f"| `{key}`"):
            bad.append(f"row links to notes/{key}.md but is not that key's row: {line[:60]}")
        elif pdf and eprints.get(key) != pdf.group(1):
            bad.append(f"{key}: row links pdf/{pdf.group(1)} but bib says {eprints.get(key)}")
    assert not bad, "CLAUDE.md index row links do not match their row:\n  " + "\n  ".join(bad)


def test_the_coverage_matrix_and_the_prose_files_name_only_keys_that_exist():
    """Subset, not equality — the matrix and the audit legitimately omit keys."""
    bib = set(_bib())
    for label, body in (
        ("coverage matrix", _section(_read(REFS / "INDEX.md"), "## Coverage by claim", "## Provenance")),
        ("DISCREPANCIES.md", _read(REFS / "DISCREPANCIES.md")),
        ("SOLUTIONS.md", _read(REFS / "SOLUTIONS.md")),
        ("OPEN.md", _read(REFS / "OPEN.md")),
        ("STATUS.md", _read(REFS / "STATUS.md")),
    ):
        unknown = sorted({m.group(1) for m in KEY_IN_PROSE.finditer(body)} - bib)
        assert not unknown, f"{label} names keys with no bib entry: {unknown}"


def test_the_library_carries_an_open_questions_ledger():
    """Both measured KBs have carried one since they were written; the paper library was the one
    without, so an unresolved citation question had nowhere to live but the last paragraph that
    touched it. "Unresolved is a result, an absent row is not" — the rule is only real if the file
    exists and is not empty."""
    body = _read(REFS / "OPEN.md")
    rows = re.findall(r"^## (R-\d+)\.", body, re.M)
    assert len(rows) >= MIN_OPEN_QUESTIONS, (
        f"references/OPEN.md lists {len(rows)} questions against a floor of "
        f"{MIN_OPEN_QUESTIONS}. Questions are closed by being ANSWERED in place (the shape "
        f"references/gpu/OPEN.md uses), never by deletion."
    )
    assert len(set(rows)) == len(rows), f"duplicate question ids in references/OPEN.md: {rows}"


# ── Tier D: pinned repos, not references ─────────────────────────────────────────────────────────

def test_tier_d_pins_every_repo_to_a_commit():
    """An unpinned reference implementation is not a reference. Same rule as PINNED_REPL_COMMIT."""
    body = _section(_read(REFS / "INDEX.md"), "## Tier D", "---")
    rows = [ln for ln in body.splitlines() if ln.startswith("| `") and "/" in ln]
    assert len(rows) >= 5, f"Tier D parser found {len(rows)} rows"
    for row in rows:
        assert re.search(r"\|\s*`[0-9a-f]{7,40}`\s*\|", row), f"Tier D row has no commit pin: {row[:70]}"


# ── the size hook that lets the archive exist at all ─────────────────────────────────────────────

def test_the_reference_pdfs_are_still_allowlisted_past_the_size_hook():
    """This one line is the only reason a multi-MB PDF can be committed. Narrowing it breaks the
    archive silently — `pre-commit` would start rejecting, but only on the next PDF added."""
    allow = _read(REPO / ".githooks" / "large-allowlist")
    assert "references/pdf/*.pdf" in allow.splitlines(), "the PDF allowlist glob is gone or narrowed"
    subdirs = [p.name for p in (REFS / "pdf").iterdir() if p.is_dir()]
    assert not subdirs, f"the glob is single-level; these would not be allowlisted: {subdirs}"


def test_the_allowlist_comment_states_the_pdf_count_it_actually_covers():
    """`large-allowlist`'s own header says "This file IS the audit trail". A comment reading
    "28 PDFs" over 38 files is a lie in the file whose whole job is to not lie.

    Both sides are derived from the filesystem, so this never needs editing again — only the comment
    does, which is the point.
    """
    allow = _read(REPO / ".githooks" / "large-allowlist")
    stated = re.search(r"(\d+) PDFs, ~(\d+) MB", allow)
    assert stated, "the allowlist comment no longer states a PDF count and size"
    pdfs = sorted((REFS / "pdf").glob("*.pdf"))
    measured_mb = sum(p.stat().st_size for p in pdfs) / 1_000_000
    assert int(stated.group(1)) == len(pdfs), \
        f"comment says {stated.group(1)} PDFs, directory has {len(pdfs)}"
    assert abs(int(stated.group(2)) - measured_mb) <= max(5.0, 0.1 * measured_mb), \
        f"comment says ~{stated.group(2)} MB, directory is {measured_mb:.0f} MB"
