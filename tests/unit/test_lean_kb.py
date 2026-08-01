"""`references/lean/` is four hand-synced things and nothing checked them until now.

A Lean claim in that knowledge base lives in a note, its evidence lives in `scmd/lean/probes.py`,
its recorded reply lives in `tests/fixtures/lean_probes/replies.json`, and the map lives in
`references/lean/INDEX.md`. Exactly the shape of `tests/unit/test_refs_library.py`, and exactly the
shape of edit that drops one row somewhere nobody looks.

Two invariants are specific to this KB and are the reason it exists rather than being prose:

  * **Every note names a consumer.** A gap id, a stage, a risk, or a `scmd/lean/*.py` function. The
    Lean source tree is 34 MB; the only thing keeping a knowledge base bounded is the rule that a
    note nobody needs does not get written, and the only thing keeping that rule real is a test.
  * **Every probe is cited by the note it belongs to, and every cited probe exists.** A probe nobody
    explains is an unexplained fact; a note citing a probe that does not exist is a claim with no
    evidence, which is the failure this whole design is against.

Deliberately cheap and hermetic. It never starts Lean — that is
`tests/integration/test_int_lean_probes.py`, which re-runs the probes live. This one runs in the
`unit` tier on any host, including node1 mid-run.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from scmd.common.schemas import (
    PINNED_LEAN_TOOLCHAIN,
    PINNED_MATHLIB_REV,
    PINNED_REPL_COMMIT,
)
from scmd.lean.probes import OBSERVERS, PROBES, registry_digest

REPO = Path(__file__).resolve().parent.parent.parent
KB = REPO / "references" / "lean"
NOTES = KB / "notes"
FIXTURE = REPO / "tests" / "fixtures" / "lean_probes" / "replies.json"

#: Anti-vacuity floors. Every assertion below is a set comparison, and a parser that silently stops
#: matching turns them into `set() == set()`. Raise these with the KB; never lower them.
MIN_NOTES = 7
MIN_PROBES = 20

#: A probe id in prose: `E-generated-recursor-has-no-source`. Anchored on the area letter so it
#: cannot match an ordinary hyphenated phrase in a sentence.
PROBE_IN_PROSE = re.compile(r"`([KETN]-[a-z0-9-]+)`")

#: The line every note must carry. Not a heading a reader skims past — a line a test can find.
CONSUMER = re.compile(r"^\*\*Consumer:\*\*\s+(\S.*)$", re.MULTILINE)


def _read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def _notes() -> dict[str, str]:
    return {p.stem: _read(p) for p in sorted(NOTES.glob("*.md"))}


def _fixture() -> dict:
    return json.loads(_read(FIXTURE))


# ── the parsers must actually find something ────────────────────────────────────────────────────

def test_the_kb_is_not_empty_and_every_parser_found_something():
    notes = _notes()
    assert len(notes) >= MIN_NOTES, f"only {len(notes)} notes; the KB or the parser shrank"
    assert len(PROBES) >= MIN_PROBES, f"only {len(PROBES)} probes"
    cited = {m.group(1) for body in notes.values() for m in PROBE_IN_PROSE.finditer(body)}
    assert len(cited) >= MIN_PROBES, f"the citation parser found {len(cited)} probe ids in prose"


# ── notes ↔ probes ──────────────────────────────────────────────────────────────────────────────

def test_every_note_names_a_consumer():
    """The rule that keeps a 34 MB source tree from becoming an unbounded reading project."""
    bad = [stem for stem, body in _notes().items() if not CONSUMER.search(body)]
    assert not bad, ("notes with no `**Consumer:**` line — a note nobody needs does not get "
                     f"written: {bad}")


def test_every_note_headline_names_its_own_stem():
    """A note copied from a sibling and half-edited is the drift this catches."""
    bad = []
    for stem, body in _notes().items():
        first = body.lstrip().splitlines()[0]
        if not first.startswith(f"# {stem} "):
            bad.append(f"{stem}.md: {first[:70]!r}")
    assert not bad, "note H1 does not lead with its own stem:\n  " + "\n  ".join(bad)


def test_every_probe_is_cited_by_the_note_it_declares():
    """A probe nobody explains is an unexplained fact."""
    notes = _notes()
    bad = []
    for p in PROBES:
        body = notes.get(p.note)
        if body is None:
            bad.append(f"{p.id} declares note {p.note!r}, which does not exist")
        elif f"`{p.id}`" not in body:
            bad.append(f"{p.id} is not cited in notes/{p.note}.md")
    assert not bad, "probes not explained by their own note:\n  " + "\n  ".join(bad)


def test_every_probe_cited_in_prose_exists():
    """A claim whose evidence does not exist is worse than an uncited claim."""
    known = {p.id for p in PROBES}
    bad = []
    for stem, body in _notes().items():
        for m in PROBE_IN_PROSE.finditer(body):
            if m.group(1) not in known:
                bad.append(f"notes/{stem}.md cites {m.group(1)}, which is not in the registry")
    assert not bad, "\n  ".join(bad)


def test_probe_ids_are_unique_and_area_prefixed():
    ids = [p.id for p in PROBES]
    assert len(ids) == len(set(ids)), "duplicate probe id"
    bad = [i for i in ids if not re.fullmatch(r"[KETN]-[a-z0-9-]+", i)]
    assert not bad, f"probe ids must be <AREA>-<kebab>, AREA in KETN: {bad}"


def test_every_probe_declares_a_real_observer():
    bad = [p.id for p in PROBES if p.observe not in OBSERVERS]
    assert not bad, f"probes naming an observer that does not exist: {bad}"


# ── the recorded replies ────────────────────────────────────────────────────────────────────────

def test_the_fixture_covers_exactly_the_registry():
    fx = _fixture()
    recorded, declared = set(fx["observations"]), {p.id for p in PROBES}
    assert recorded == declared, (
        f"only recorded: {sorted(recorded - declared)} · "
        f"only declared: {sorted(declared - recorded)} — re-run `make lean-probes`")


def test_the_fixture_matches_the_registry_digest():
    """Catches a probe whose SOURCE was edited without the replies being re-recorded.

    The id set can stay identical while a probe's Lean text changes underneath it, and then the
    recorded reply answers a question nobody is asking any more.
    """
    assert _fixture()["registry_digest"] == registry_digest(), (
        "the recorded replies were produced by a different registry — re-run `make lean-probes`")


def test_the_fixture_records_the_pins_it_was_measured_under():
    pins = _fixture()["pins"]
    assert pins["toolchain"] == PINNED_LEAN_TOOLCHAIN
    assert pins["mathlib_rev"] == PINNED_MATHLIB_REV
    assert pins["repl_commit"] == PINNED_REPL_COMMIT


def test_no_recorded_reply_carries_an_absolute_path():
    """A fixture that names `/home/maxbrain/...` is pinned to the host that produced it.

    Not hypothetical: the first run of `K-elaborator-introduces-unwritten-constants` hit a `panic!`
    and recorded 90 backtrace frames, every one carrying this laptop's REPL path. node1 regenerates
    the same file and its paths differ, so the scrub in `scmd.lean.probes` is load-bearing.
    """
    hits = re.findall(r"/(?:home|data|usr|nix|root)/[^\s\"]+", json.dumps(_fixture()))
    assert not hits, f"absolute paths in the recorded replies: {hits[:5]}"


def test_every_reply_is_an_observation_rather_than_a_transport_failure():
    """`{"error": …}` means the REPL never answered. Recording that as evidence would be a lie."""
    bad = [k for k, v in _fixture()["observations"].items() if "outcome" not in v]
    assert not bad, f"probes with no outcome — the header or the transport failed: {bad}"
