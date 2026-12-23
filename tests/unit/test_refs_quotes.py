"""Every verbatim quote in `references/notes/` must be reproducible from the archived PDF.

`test_refs_library.py`'s fifteen tests keep the library's four hand-synced indexes in agreement,
but all of them check key sets, file existence and PDF↔bib linkage — none ever opens a PDF. That
is exactly the hole the 2026-08-02 audit fell through: `notes/blanchette2013enctypes.md` carried
three quotes, none of which occur in `pdf/1609.08916.pdf` ("Finite monomorphisation" for the
paper's "Heuristic monomorphisation"; a "System F" sentence with zero hits in the PDF), and every
consistency test was green while it happened. A quote nobody can reproduce is worse than a
paraphrase, because it borrows the authority of verbatimness. This file closes the hole: each
markdown block quote in a note whose bib entry has an archived PDF must appear, normalised, in
`pdftotext` output of that PDF.

What counts as a verbatim quote: a `> ` block whose first character is a double quote — the house
convention every note follows (`> "text..." — §N`). Blocks opening with anything else are
commentary callouts (correction preambles, warnings), which may legitimately restate a historical
misquote in order to document it, so they are exempt BY SHAPE, not by allowlist. A block whose
attribution tail names the whitepaper quotes this repo's own prose, not the paper, and is skipped.

Normalisation folds everything `pdftotext` is known to mangle: ligatures (NFKC plus an explicit
table), unicode quotes/dashes, hyphenation across line breaks, whitespace — by keeping only
lowercased alphanumerics, which subsumes all four at once. Deliberate elisions (`…`/`...`) and
editorial insertions (`[brackets]`, per INDEX.md's provenance note) split a quote into fragments,
each required independently. Fragments too short after normalisation to be probative — section
tags, math debris left by splitting on non-prose symbol runs — are skipped, and the anti-vacuity
floor at the bottom guarantees the skipping never quietly becomes "checked nothing".

Cost: one `pdftotext` run per archived PDF (a second `-raw` pass only for the two-column PDFs
whose default extraction interleaves columns), cached per eprint for the session. ~10 s for the
46-PDF library — heavier than its sibling on purpose: this one exists precisely because the
cheap checks could not see the defect.

If `pdftotext` is unavailable the module skips with a reason. A skip is visible; a vacuous pass
is not.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import unicodedata
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent.parent
REFS = REPO / "references"

if shutil.which("pdftotext") is None:  # pragma: no cover
    pytest.skip(
        "pdftotext is not on PATH — quote↔PDF verification cannot run; install poppler-utils",
        allow_module_level=True,
    )

#: Same bib conventions as test_refs_library.py: `@type{key,` at column 0, `eprint = {NNNN.NNNNN}`.
BIB_ENTRY = re.compile(r"^@(\w+)\{([A-Za-z][A-Za-z0-9]*),$", re.MULTILINE)
BIB_EPRINT = re.compile(r"^\s*eprint\s*=\s*\{(\d{4}\.\d{4,5})\},?$", re.MULTILINE)

#: Split points inside a quote's body: an ellipsis marks a deliberate elision, `[brackets]` an
#: editorial insertion (INDEX.md, Provenance: "any inserted words are marked with [brackets]").
#: Each resulting fragment must appear in the PDF on its own.
ELISION = re.compile(r"…|\.\.\.|\[[^\]]*\]")

#: A run of anything outside plain prose — math symbols, arrows, Greek, box-drawing — is a split
#: point too: `pdftotext` renders formulae nondeterministically across poppler versions, so only
#: the prose between formulae is checkable. The kept class is deliberately narrow.
NON_PROSE = re.compile(r"[^A-Za-z0-9 ,.;:'\"()%\-]+")

#: Below this many normalised characters a fragment is not probative — "§3.4, eq. (10)" or the
#: debris of a split formula would match almost any paper — so it is skipped rather than checked.
MIN_FRAGMENT = 24

#: Anti-vacuity floors, same idiom as test_refs_library.MIN_KEYS: if the extractor stops matching
#: (a note format change, a regex typo) every test above would pass on zero fragments. These are
#: the counts on 2026-08-07 rounded down, after Tier G.6's macro-design pass took the library to
#: 256 entries and 250 archived PDFs: 241 of those notes quote, and they yield 2,187 fragments.
#: Re-counted on 2026-08-17 after Tier I's 46 entries took the library to 306 entries and 296
#: archived PDFs: **287 PDF-backed notes quote and they yield 2,485 fragments** (296 notes quote in
#: total; the other nine are NO_PDF and outside this test by construction). Both floors below count
#: the PDF-backed set only, which is what `PDF_BACKED` parametrizes.
#: Re-counted again on 2026-08-17 after Tier J's 34 entries took the library to 340 entries and 329
#: archived PDFs: **320 PDF-backed notes quote and they yield 2,673 fragments**.
#: Re-counted again on 2026-09-18 after Tiers K/L/M/N (19 + 7 + 3 + 16) took the library to 398
#: entries and 386 archived PDFs: **378 PDF-backed notes quote and they yield 2,878 fragments**.
#: Re-counted again on 2026-12-23 after Tier O's 21 entries (the tokens-per-parameter pass) took the
#: library to 419 entries and 407 archived PDFs: **400 PDF-backed notes quote and they yield 3,079
#: fragments**.
#: Raise them with the library, never lower them — they went 30/100 -> 230/2100 -> 240/2180 ->
#: 280/2400 -> 310/2600 -> 370/2800 -> 400/3000 here.
MIN_CHECKED_FRAGMENTS = 3000
MIN_QUOTING_NOTES = 400

#: pdftotext folds these inconsistently across versions; NFKC catches most ligatures but not the
#: dash/quote variants. Applied before the alphanumeric strip, so only the ligatures truly matter —
#: the rest is documentation of what the strip is absorbing.
#: Written as codepoint escapes, not literals: the characters are confusables by definition
#: (RUF001 would flag them) and an editor normalising the file must not be able to change what
#: the table folds. Singles/primes -> apostrophe; doubles -> straight quote; the dash family
#: (en, em, minus, hyphen, non-breaking hyphen) -> hyphen-minus.
_LIGATURES = {
    "\ufb00": "ff", "\ufb01": "fi", "\ufb02": "fl", "\ufb03": "ffi", "\ufb04": "ffl",
}
_FOLD = str.maketrans({
    "\u2018": "'", "\u2019": "'", "\u201a": "'", "\u201b": "'", "\u2032": "'",
    "\u201c": '"', "\u201d": '"', "\u201e": '"',
    "\u2013": "-", "\u2014": "-", "\u2212": "-", "\u2010": "-", "\u2011": "-",
})

_ALNUM_ONLY = re.compile(r"[^a-z0-9]+")


def _fold(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)
    for lig, exp in _LIGATURES.items():
        s = s.replace(lig, exp)
    return s.translate(_FOLD)


def _norm(s: str) -> str:
    """Lowercased alphanumerics only. Subsumes hyphenation across line breaks, whitespace
    collapse, quote/dash style and ligature drift in one move — `single-\\nstep`, `single-step`
    and `singlestep` all normalise identically."""
    return _ALNUM_ONLY.sub("", _fold(s).lower())


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _bib_eprints() -> dict[str, str]:
    """key -> arXiv id, entries walked in order — the parser test_refs_library.py already trusts."""
    text = _read(REFS / "scmd.bib")
    out: dict[str, str] = {}
    entries = list(BIB_ENTRY.finditer(text))
    for i, m in enumerate(entries):
        end = entries[i + 1].start() if i + 1 < len(entries) else len(text)
        found = BIB_EPRINT.search(text, m.end(), end)
        if found:
            out[m.group(2)] = found.group(1)
    return out


def _block_quotes(md: str) -> list[str]:
    """Consecutive `> ` lines joined into one string per block."""
    blocks: list[str] = []
    current: list[str] = []
    for line in md.splitlines():
        stripped = line.strip()
        if stripped.startswith(">"):
            current.append(stripped.lstrip(">").strip())
        elif current:
            blocks.append(" ".join(current))
            current = []
    if current:
        blocks.append(" ".join(current))
    return blocks


def _verbatim_fragments(md: str) -> list[str]:
    """The checkable fragments of every verbatim quote block in a note.

    A block is verbatim iff it opens with a double quote (house convention); its body is the text
    between the first and last quote mark, so multi-quote blocks (`"..." … "..."`) contribute both
    spans and the attribution tail (`— §5`) is dropped. A tail naming the whitepaper marks a
    self-quote and exempts the block.
    """
    fragments: list[str] = []
    for block in _block_quotes(md):
        folded = _fold(block)
        if not folded.startswith('"'):
            continue  # commentary callout, not a source quote
        first, last = folded.find('"'), folded.rfind('"')
        if last <= first:
            continue
        body, tail = folded[first + 1:last], folded[last + 1:]
        if "whitepaper" in tail.lower():
            continue  # quotes this repo's own prose, not the paper
        for elided in ELISION.split(body):
            for piece in NON_PROSE.split(elided):
                if len(_norm(piece)) >= MIN_FRAGMENT:
                    fragments.append(piece.strip())
    return fragments


#: eprint -> tuple of normalised extractions already produced. The default layout comes first; the
#: `-raw` content-stream order is appended lazily, only when a fragment misses — two-column PDFs
#: interleave their columns under the default layout and split sentences across column boundaries.
_PDF_CACHE: dict[str, list[str]] = {}


def _pdf_norms(eprint: str, want_raw: bool) -> list[str]:
    modes = _PDF_CACHE.setdefault(eprint, [])
    targets = 2 if want_raw else 1
    while len(modes) < targets:
        flags = ["-raw"] if modes else []
        result = subprocess.run(
            ["pdftotext", "-q", *flags, str(REFS / "pdf" / f"{eprint}.pdf"), "-"],
            capture_output=True, text=True, check=True,
        )
        modes.append(_norm(result.stdout))
    return modes


def _found_in_pdf(fragment: str, eprint: str) -> bool:
    needle = _norm(fragment)
    if needle in _pdf_norms(eprint, want_raw=False)[0]:
        return True
    return any(needle in hay for hay in _pdf_norms(eprint, want_raw=True))


PDF_BACKED = sorted(
    (key, eprint) for key, eprint in _bib_eprints().items()
    if (REFS / "pdf" / f"{eprint}.pdf").is_file()
)


# ── every quote reproduces ───────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize(("key", "eprint"), PDF_BACKED, ids=[k for k, _ in PDF_BACKED])
def test_every_quote_fragment_appears_in_the_archived_pdf(key: str, eprint: str):
    """The one assertion this file exists for. RED here means the note quotes text the archived
    PDF does not contain — a transcription from memory, a different edition, or an invented
    sentence — and the fix is the note, with the discrepancy stated in it, never this test."""
    md = _read(REFS / "notes" / f"{key}.md")
    missing = [f for f in _verbatim_fragments(md) if not _found_in_pdf(f, eprint)]
    assert not missing, (
        f"{key}: {len(missing)} quote fragment(s) not found in pdf/{eprint}.pdf — "
        "reproduce with `pdftotext -q references/pdf/" + eprint + ".pdf - | grep -in '<words>'`:\n  "
        + "\n  ".join(m[:120] for m in missing)
    )


# ── the extractor still extracts ─────────────────────────────────────────────────────────────────

def test_the_quote_extractor_still_finds_the_library():
    """Floor under the whole file. If `_verbatim_fragments` stops matching — the note quote
    convention changes, a regex is edited badly — every parametrized test above passes on an
    empty fragment list, which is the vacuous green this suite was built to end. Pure text
    parsing, no PDF is opened here."""
    per_note = {
        key: _verbatim_fragments(_read(REFS / "notes" / f"{key}.md"))
        for key, _ in PDF_BACKED
    }
    quoting = [k for k, frags in per_note.items() if frags]
    total = sum(len(f) for f in per_note.values())
    assert len(quoting) >= MIN_QUOTING_NOTES, (
        f"only {len(quoting)} PDF-backed notes yield verbatim quote blocks "
        f"(floor {MIN_QUOTING_NOTES}) — the extractor or the convention changed"
    )
    assert total >= MIN_CHECKED_FRAGMENTS, (
        f"only {total} checkable fragments across the library (floor {MIN_CHECKED_FRAGMENTS}) — "
        "the extractor or the convention changed"
    )
