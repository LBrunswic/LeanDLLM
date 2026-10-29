"""WP-M B06 (V12-g01, V12-08's document half): the v6 scoring prose, held to the scorer's inputs.

- The bridge's size in `doc/v6-gen1-implementation-2026-10-19.md` and `plan/EXPERIMENTS.md` is the
  SCORED population's, re-derived from the committed fixture. `bridge_check` pairs the identical
  carried keys ∩ the scored names ∩ the reference. 12 of the fixture's 805 identical keys are not
  names of the mathlib population, so the bridge reads 793 rows, and 691 after v5e's floor. The
  documents said 805 / 703 (V12-g01).
- The implementation record's `epochs_completed` states the `None` case `v5e_cli` returns when a
  checkpoint's step is not a whole number of epochs (V12-08).
"""
from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
IMPL = REPO / "doc" / "v6-gen1-implementation-2026-10-19.md"
EXPERIMENTS = REPO / "plan" / "EXPERIMENTS.md"
FIXTURE = REPO / "tests" / "fixtures" / "eval_populations_v6.json"


def _flat(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


def test_the_documented_bridge_size_is_the_scored_populations():
    from scmd.eval import v5e_population as P
    from scmd.eval.v5e_cli import identical_keys
    doc = P.load_fixture(str(FIXTURE))
    entry = P.population_entry(doc, "mathlib", where=str(FIXTURE))
    identical = set(identical_keys(entry))
    scored = identical & set(entry["names"])
    n_id, n_scored = len(identical), len(scored)
    assert n_scored < n_id, "the fixture's identical keys are all scored names: re-derive the prose"
    impl, exp = _flat(IMPL), _flat(EXPERIMENTS)
    phrase = f"{n_scored} in the scored population"
    assert phrase in impl, (
        f"the implementation record's bridge paragraph must state {phrase!r} ({n_id} identical "
        f"carried keys, of which {n_scored} are names of the mathlib population the scorer pairs)")
    assert exp.count(phrase) >= 2, (
        f"plan/EXPERIMENTS.md must state {phrase!r} where it sizes the bridge (the Order line and "
        f"the X-080 row)")
    for stale in ("703 after the v5e floor", "703 once v5e's floor", "805 statement-identical",
                  "805 of 975 — within"):
        for name, text in (("doc", impl), ("plan/EXPERIMENTS.md", exp)):
            assert stale not in text, (
                f"{name} still sizes the bridge without the population: {stale!r}")


def test_the_documented_epochs_completed_states_the_none_case():
    src = (REPO / "scmd" / "eval" / "v5e_cli.py").read_text(encoding="utf-8")
    assert "% spe == 0 else None" in src, "v5e_cli's epochs_completed derivation moved: re-read it"
    m = re.search(r"`epochs_completed` \(eval side, ([^)]*)\)", _flat(IMPL))
    assert m, "the implementation record no longer defines epochs_completed"
    assert "None" in m.group(1), (
        f"the implementation record defines epochs_completed as {m.group(1)!r}; v5e_cli returns None "
        f"unless the checkpoint's step is a whole number of epochs")
