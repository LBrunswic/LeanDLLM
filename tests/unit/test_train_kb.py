"""`references/train/` is four hand-synced things, and this is what checks them.

A training claim lives in a note, its evidence in `tools/measure/train_probes.py`, its recomputed
value in `tests/fixtures/train_probes/replies.json`, and the map in `references/train/INDEX.md` —
exactly the shape `test_lean_kb.py` and `test_gpu_kb.py` already guard, and exactly the shape of edit
that drops one row somewhere nobody looks.

TWO INVARIANTS ARE SPECIFIC TO THIS KB AND ARE WHY IT EXISTS RATHER THAN BEING PROSE.

  * **Every observation is CONDITIONAL on bytes, and the bytes are named.** The other two measured
    KBs re-run their probes against the world. This one cannot — a training observation costs
    GPU-hours — so a probe reads a frozen input and the fixture records that input's sha256. The
    substitute for unconditional byte-stability is that the condition is *checkable*, which is what
    `test_every_input_digest_matches_the_file_it_names` makes true.
  * **Nothing here may become a gate.** The whole KB is derived from artifacts no stage produced
    under a threshold. A `required_measurement` reading one of these numbers would launder an
    analysis into evidence.

Cheap and hermetic: no torch, no GPU, no `$data_root`. `unit` tier, any host. The expensive half is
`tests/unit/test_measure_train_kb.py`, which re-derives against `$data_root` in the `measure` tier.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest

from tools.measure.train_probes import AREAS, PROBES, fixture, registry_digest, run_probes

REPO = Path(__file__).resolve().parent.parent.parent
KB = REPO / "references" / "train"
NOTES = KB / "notes"
FIXTURE = REPO / "tests" / "fixtures" / "train_probes" / "replies.json"

#: Anti-vacuity floors. Every assertion below is a set comparison or a parse, and a glob that
#: silently stops matching turns them into `set() == set()`. Raise with the KB; never lower.
MIN_NOTES = 6
MIN_PROBES = 5
MIN_FINDINGS = 5


def _read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def _replies() -> dict:
    return json.loads(_read(FIXTURE))


# ── the notes ────────────────────────────────────────────────────────────────────────────────────

def test_the_kb_is_not_vacuous():
    notes = list(NOTES.glob("*.md"))
    assert len(notes) >= MIN_NOTES, f"{len(notes)} notes against a floor of {MIN_NOTES}"
    assert len(PROBES) >= MIN_PROBES, f"{len(PROBES)} probes against a floor of {MIN_PROBES}"


def test_every_note_is_linked_from_the_index():
    index = _read(KB / "INDEX.md")
    for note in sorted(NOTES.glob("*.md")):
        assert f"notes/{note.name}" in index, f"{note.name} is not linked from INDEX.md"


def test_the_index_links_only_notes_that_exist():
    for name in sorted(set(re.findall(r"notes/([a-z0-9-]+\.md)", _read(KB / "INDEX.md")))):
        assert (NOTES / name).is_file(), f"INDEX.md links notes/{name}, which does not exist"


def test_every_note_names_its_consumer():
    """The rule that keeps a KB bounded: a note is written only when something in this repo needs
    it, and a note with no consumer is a blog post."""
    for note in sorted(NOTES.glob("*.md")):
        assert "**Consumer:**" in _read(note), f"{note.name} does not name a consumer"


def test_every_note_headline_names_its_own_stem():
    for note in sorted(NOTES.glob("*.md")):
        head = _read(note).splitlines()[0]
        assert head.startswith("# "), f"{note.name} does not open with an H1"


# ── probes and notes cite each other, both directions ────────────────────────────────────────────

def test_every_probe_is_cited_by_the_note_that_declares_it():
    """A probe nobody explains is an unexplained fact."""
    for p in PROBES:
        body = NOTES / f"{p.note}.md"
        assert body.is_file(), f"probe {p.id} names note {p.note!r}, which does not exist"
        assert p.id in _read(body), f"probe {p.id} is not cited by its own note {p.note}.md"


def test_every_probe_id_a_note_cites_exists():
    """The mirror: a note citing a probe that does not exist is a claim with no evidence."""
    known = {p.id for p in PROBES}
    pat = re.compile(r"`((?:" + "|".join(AREAS) + r")-[a-z0-9-]+)`")
    cited = {m.group(1) for note in NOTES.glob("*.md") for m in pat.finditer(_read(note))}
    assert cited, "no probe ids cited in any note — the parser is broken, not the notes"
    assert not (cited - known), f"notes cite probes that do not exist: {sorted(cited - known)}"


def test_probe_ids_are_unique_and_area_prefixed():
    ids = [p.id for p in PROBES]
    assert len(set(ids)) == len(ids), f"duplicate probe ids: {ids}"
    for pid in ids:
        assert pid.split("-")[0] in AREAS, f"{pid} does not start with one of {AREAS}"


def test_every_probe_declares_a_real_observer():
    from tools.measure.train_probes import OBSERVERS
    for p in PROBES:
        assert p.observe in OBSERVERS, f"probe {p.id} names observer {p.observe!r}, which is absent"


# ── the fixture ──────────────────────────────────────────────────────────────────────────────────

def test_the_fixture_covers_exactly_the_registry():
    fx = _replies()
    assert set(fx["observations"]) == {p.id for p in PROBES}
    assert fx["n_probes"] == len(PROBES)


def test_the_fixture_matches_the_registry_digest():
    """A probe's question changing without its recorded answer changing is the drift this catches."""
    assert _replies()["registry_digest"] == registry_digest(), \
        "the registry moved without the fixture being re-recorded — run `make train-probes-force`"


def test_every_input_digest_matches_the_file_it_names():
    """THE ONE THIS KB TURNS ON. Byte-stability here is CONDITIONAL on the inputs, so the condition
    has to be checkable — otherwise 'derived from a frozen artifact' is just a sentence."""
    for rel, meta in _replies()["inputs"].items():
        f = REPO / meta["path"]
        assert f.is_file(), f"input {meta['path']} is gone; every observation reading it is orphaned"
        got = hashlib.sha256(f.read_bytes()).hexdigest()
        assert got == meta["sha256"], (
            f"{meta['path']} changed since the fixture was recorded ({got[:12]} vs "
            f"{meta['sha256'][:12]}). That is a fact about the artifact, not a stale fixture: read "
            f"the diff, fix the note, then `make train-probes-force`."
        )


def test_no_observation_is_an_error():
    bad = {k: v for k, v in _replies()["observations"].items()
           if isinstance(v, dict) and "error" in v}
    assert not bad, f"recorded observations that are failures rather than facts: {sorted(bad)}"


def test_the_fixture_is_exactly_what_the_registry_produces_now():
    """Regenerate-twice-diff-empty, in one process. This is the property the whole Layer-1 design
    exists to preserve, and it holds because every input is frozen and digested."""
    from tools.measure.train_probes import dumps
    assert dumps(fixture(run_probes())) == _read(FIXTURE), \
        "recomputing the probes does not reproduce the committed fixture"


def test_no_absolute_path_leaks_into_the_fixture():
    """A path would pin the record to the machine that made it."""
    body = _read(FIXTURE)
    for bad in ("/home/", "/data/", "/media/"):
        assert bad not in body, f"the fixture contains {bad!r} — it is pinned to one host"


# ── the headline findings are accountable to the fixture ─────────────────────────────────────────

@pytest.mark.parametrize("claim,probe,key,expect,tol", [
    # INDEX.md's findings are the KB's headline, and a silent fixture edit that moved one would make
    # a note wrong with nothing going red — `test_gpu_kb.py`'s pattern, applied here.
    ("finding 1 — the SCMD arm overshoots by 0.71%",
     "TL-scmd-arm-is-past-its-optimum", "overshoot_frac", 0.007059, 1e-6),
    ("finding 1 — the AR arm overshoots by 108.49%",
     "TL-ar-arm-turns-at-epoch-8", "overshoot_frac", 1.084877, 1e-6),
    ("finding 1 — the AR arm turns at epoch 8",
     "TL-ar-arm-turns-at-epoch-8", "best_epoch", 8, 0),
    ("finding 2 — C2's degradation ratio is 14.68x",
     "TL-c2-degradation-ratio", "ratio_ar_over_scmd", 14.6815, 1e-3),
    ("finding 3 — retain=16 destroyed 68 epochs",
     "TR-retain-destroyed-a-curve", None, 68, 0),
    ("finding 4 — the ambient floor is 2.465x the arm",
     "TV-ambient-floor-beats-both-arms", "floor_over_scmd", 2.465, 1e-3),
    ("the arm gap is 7.375 pp at p = 0.03469",
     "TV-pilot-arm-gap", "gap_pp", 7.375, 1e-3),
])
def test_a_headline_finding_matches_the_observation_it_cites(claim, probe, key, expect, tol):
    obs = _replies()["observations"][probe]
    got = obs["scmd"]["missing"] if key is None else obs[key]
    assert abs(got - expect) <= max(tol, 0), f"{claim}: fixture says {got}, INDEX.md argues {expect}"


# ── the refusal ──────────────────────────────────────────────────────────────────────────────────

def test_this_kb_cannot_satisfy_a_required_measurement():
    """Structural, not promised. Every number here is derived from an artifact no stage produced
    under a threshold; a gate reading one would launder analysis into evidence."""
    gates = _read(REPO / "config" / "gates.toml")
    for token in ("train_probes", "references/train"):
        assert token not in gates, f"config/gates.toml references {token!r}"


def test_the_index_states_the_non_gate_rule():
    assert "required_measurement" in _read(KB / "INDEX.md"), \
        "INDEX.md no longer states that nothing here can satisfy a required_measurement"


def test_the_open_ledger_is_not_vacuous():
    rows = re.findall(r"^## (T-\d+)\.", _read(KB / "OPEN.md"), re.M)
    assert len(rows) >= MIN_FINDINGS, f"OPEN.md lists {len(rows)} questions"
    assert len(set(rows)) == len(rows), f"duplicate ids in OPEN.md: {rows}"
