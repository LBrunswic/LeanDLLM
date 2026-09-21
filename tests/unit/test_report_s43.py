"""`[S43]`'s rows — and the two properties that make them worth emitting.

FIRST: EVERY ROW MUST BE ABLE TO FAIL. `[S43]` is a freeze, and a freeze's rows are mostly
"this specification was taken rather than defaulted" — the easiest kind to write so that it
passes forever by restating itself. So every test here perturbs the thing a row watches and
asserts it goes red. A structural test that has never been seen to fail is a claim, not a check.

SECOND: THE STAGE MUST NOT IMPORT ANOTHER STAGE'S GATE. The shard build judges corpus_v5 under
`[S21]`, and two of its rows fail there. `compute_status` reds a stage on ANY failing row, so a
pass-through emitter would make S43 red on rows `[S43]` never pre-registered. The companion tests
below pin that those rows travel WITHOUT a verdict of their own and WITH their owning gate's
verdict recorded in the target string.
"""
from __future__ import annotations

import sys
import tomllib
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from scmd.report.s43 import COMPANIONS, s43_measurements  # noqa: E402


@pytest.fixture
def gate() -> dict:
    with (REPO / "config" / "gates.toml").open("rb") as fh:
        return tomllib.load(fh)["S43"]["thresholds"]


def _shard_row(key, measured, verdict="pass", target="—", tol="—"):
    return {"key": key, "measured": measured, "verdict": verdict, "target": target, "tol": tol}


def _detail(gate: dict, **over) -> dict:
    """A payload where every GATED row passes, so a test perturbs exactly one thing.

    Built from the gate's own values, so it cannot drift away from what the block says.
    """
    pins = {"mathlib": str(gate["eval_source_pin_mathlib"]),
            "flt_p2m": str(gate["eval_source_pin_flt"]),
            "flt_theorems": str(gate["eval_source_pin_flt"])}
    shard = {
        "shard.n_examples": _shard_row("shard.n_examples", 698736),
        "shard.corpus_id": _shard_row("shard.corpus_id", "51d33d31fb7f2b5e"),
        "shard.source_count": _shard_row("shard.source_count", 4),
        "shard.temporal_cut": _shard_row("shard.temporal_cut", {
            "rule": str(gate["temporal_cut_rule"]), "band": [0.03, 0.12],
            "held_files": 370, "n_files": 38797,
            "per_source": {"mathlib": "cut", "flt_p2m": "unavailable"}}),
        "shard.eval_source_pin": _shard_row("shard.eval_source_pin", {
            "rule": str(gate["eval_source_pin_rule"]), "pins": pins}),
    }
    shard.update(over.pop("shard_extra", {}))
    d = {"host": "test", "shard": shard, "shard_path": "/tmp/shard",
         "ambient_version": int(gate["ambient_version"])}
    d.update(over)
    return d


def _by_key(rows: list[dict]) -> dict[str, dict]:
    return {r["key"]: r for r in rows}


# ── the property that makes the stage worth emitting ─────────────────────────────────────────────

def test_the_happy_payload_passes_every_gated_row(gate):
    rows = s43_measurements(_detail(gate), gate)
    bad = [r["key"] for r in rows if r["verdict"] != "pass"]
    assert not bad, f"rows that should pass did not: {bad}"


def test_every_required_measurement_key_can_be_emitted(gate):
    """The per-stage half of `test_gate_key_producers`: the keys `[S43]` declares are exactly keys
    this module puts in its rows, so the stage cannot be permanently INCOMPLETE on a typo.

    This is the test that would have caught `shard.ambient_version`, which the tree declared as a
    required measurement and no code anywhere emitted.
    """
    with (REPO / "config" / "gates.toml").open("rb") as fh:
        required = set(tomllib.load(fh)["S43"]["required_measurements"])
    emitted = {r["key"] for r in s43_measurements(_detail(gate), gate)}
    assert required <= emitted, f"declared but not emitted: {sorted(required - emitted)}"


# ── the ambient version ──────────────────────────────────────────────────────────────────────────

def test_the_ambient_version_row_fails_on_the_value_its_producer_actually_returns(gate):
    """`ambient_version_of` returns 1 or 2 and cannot return the pre-registered 3. The row must
    read that honestly rather than being defaulted to the target."""
    rows = _by_key(s43_measurements(_detail(gate, ambient_version=2), gate))
    assert rows["shard.ambient_version"]["verdict"] == "fail"
    assert rows["shard.ambient_version"]["measured"] == 2
    assert "decision" in str(rows["shard.ambient_version"]["target"])


def test_an_absent_ambient_version_drops_the_row_rather_than_defaulting(gate):
    d = _detail(gate)
    d.pop("ambient_version")
    assert "shard.ambient_version" not in _by_key(s43_measurements(d, gate))


# ── specification 1: the temporal cut ────────────────────────────────────────────────────────────

def test_a_temporal_cut_under_the_wrong_rule_fails(gate):
    d = _detail(gate)
    d["shard"]["shard.temporal_cut"]["measured"]["rule"] = "global"
    assert _by_key(s43_measurements(d, gate))["shard.temporal_cut"]["verdict"] == "fail"


def test_unavailable_is_a_legal_outcome_and_a_made_up_state_is_not(gate):
    """The block is explicit: "A declared-unavailable split is an honest measurement; a degenerate
    one is not." So `unavailable` passes and a state the rule does not name is refused."""
    d = _detail(gate)
    d["shard"]["shard.temporal_cut"]["measured"]["per_source"] = {"mathlib": "unavailable"}
    assert _by_key(s43_measurements(d, gate))["shard.temporal_cut"]["verdict"] == "pass"
    d["shard"]["shard.temporal_cut"]["measured"]["per_source"] = {"mathlib": "widened_to_global"}
    assert _by_key(s43_measurements(d, gate))["shard.temporal_cut"]["verdict"] == "fail"


def test_an_empty_per_source_map_is_refused_rather_than_vacuously_true(gate):
    d = _detail(gate)
    d["shard"]["shard.temporal_cut"]["measured"]["per_source"] = {}
    assert _by_key(s43_measurements(d, gate))["shard.temporal_cut"]["verdict"] == "fail"


# ── specification 2: the eval pin ────────────────────────────────────────────────────────────────

def test_a_pin_that_disagrees_with_the_rule_fails_and_names_which_source(gate):
    d = _detail(gate)
    d["shard"]["shard.eval_source_pin"]["measured"]["pins"]["mathlib"] = "deadbeef" * 5
    r = _by_key(s43_measurements(d, gate))["shard.eval_source_pin"]
    assert r["verdict"] == "fail"
    assert "mathlib" in str(r["target"]), "the row must say WHICH limb disagreed"


def test_a_single_pin_for_every_source_is_refused(gate):
    """"A single pin for both is refused in both directions" — so pinning FLT to mathlib's rev
    fails even though every source is pinned."""
    d = _detail(gate)
    for k in d["shard"]["shard.eval_source_pin"]["measured"]["pins"]:
        d["shard"]["shard.eval_source_pin"]["measured"]["pins"][k] = str(gate["eval_source_pin_mathlib"])
    assert _by_key(s43_measurements(d, gate))["shard.eval_source_pin"]["verdict"] == "fail"


def test_an_empty_pin_map_is_refused(gate):
    d = _detail(gate)
    d["shard"]["shard.eval_source_pin"]["measured"]["pins"] = {}
    assert _by_key(s43_measurements(d, gate))["shard.eval_source_pin"]["verdict"] == "fail"


# ── the companions: the stage must not import [S21]'s gate ───────────────────────────────────────

def test_a_companion_the_build_failed_does_not_make_this_stage_red(gate):
    """The load-bearing one. `near_dup_frac` fails under `[S21]` on v5; if this stage inherited
    that verdict it would be RED on a row `[S43]` never pre-registered."""
    d = _detail(gate, shard_extra={
        "shard.near_dup_frac": _shard_row("shard.near_dup_frac", 0.269114, verdict="fail",
                                          target="<= 0.005")})
    rows = _by_key(s43_measurements(d, gate))
    assert rows["shard.near_dup_frac"]["verdict"] == "pass", "no verdict of its own"
    assert not [r for r in s43_measurements(d, gate) if r["verdict"] == "fail"]


def test_a_failing_companion_carries_its_owning_gates_verdict_in_the_target(gate):
    """Unjudged is not the same as unreported: the number travels with the freeze and the verdict
    travels with the gate that owns it, or the report hides a failing measurement."""
    d = _detail(gate, shard_extra={
        "shard.cross_library_dup_frac": _shard_row("shard.cross_library_dup_frac", 0.02603,
                                                   verdict="fail", target="<= 0.005")})
    tgt = str(_by_key(s43_measurements(d, gate))["shard.cross_library_dup_frac"]["target"])
    assert "judged it fail" in tgt and "0.005" in tgt


def test_no_companion_is_ever_given_a_verdict_of_its_own(gate):
    d = _detail(gate, shard_extra={
        k: _shard_row(k, 1, verdict="fail", target="x") for k in COMPANIONS})
    rows = _by_key(s43_measurements(d, gate))
    for k in COMPANIONS:
        assert rows[k]["verdict"] == "pass"
        assert "report-only here" in str(rows[k]["target"])


def test_no_frozen_eval_leak_row_is_invented(gate):
    """The build emits no leak count, and a row computed as `m.get("n_leaked", 0)` would read 0 on
    every corpus forever — a measurement that cannot fail."""
    keys = {r["key"] for r in s43_measurements(_detail(gate), gate)}
    assert "shard.frozen_eval_population_leak" not in keys


def test_an_absent_shard_emits_nothing_rather_than_defaulting(gate):
    assert s43_measurements({"host": "t"}, gate) == []
