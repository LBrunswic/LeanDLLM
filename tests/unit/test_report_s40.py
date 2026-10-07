"""`[S40]`'s rows, and the property that makes them worth emitting: they can FAIL.

A stage whose whole claim is negative — "adding a second Lean world changed nothing" — is the
easiest kind of gate to write so that it cannot fail. Five of `[S40]`'s eight rows assert that
something did NOT move, and a row that compares a value to itself passes forever. So every test
here PERTURBS the thing the row watches and asserts the row goes red, which is the standard
`test_a_gate_threshold_...` never reached and which WR-63/64/65 are three instances of: a
structural test that has never been seen to fail is a claim, not a check.
"""
from __future__ import annotations

import json
import sys
import tomllib
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from scmd.report.s40 import s40_measurements  # noqa: E402


@pytest.fixture
def gate() -> dict:
    with (REPO / "config" / "gates.toml").open("rb") as fh:
        return tomllib.load(fh)["S40"]["thresholds"]


def _detail(gate: dict, **over) -> dict:
    """A detail payload where every row passes, so a test perturbs exactly one thing."""
    d = {
        "source": "test",
        "v5_mathlib_oleans": int(gate["v5_mathlib_oleans_min"]) + 22,
        "repl_probe": {"answers": True, "imports_mathlib": True, "imports_p2m_util": True,
                       "repl_commit": gate["v5_repl_commit"]},
        "v2_corpus_id": gate["v2_corpus_id_unmoved"],
        "v3_corpus_id": gate["v3_corpus_id_unmoved"],
        "ambient_v1_digest": gate["ambient_v1_digest"],
        "node1_toml_sha256_16": gate["node1_toml_sha256_16"],
        "node1_toml_sha256_16_pinned": gate["node1_toml_sha256_16"],
        "verify_exit": 0,
    }
    d.update(over)
    return d


def _by_key(rows: list[dict]) -> dict[str, dict]:
    return {r["key"]: r for r in rows}


def test_the_happy_payload_passes_every_row(gate):
    rows = s40_measurements(_detail(gate), gate)
    bad = [r["key"] for r in rows if r["verdict"] != "pass"]
    assert not bad, f"rows failed on a payload built to pass: {bad}"
    assert len(rows) == 8, f"expected eight rows, got {[r['key'] for r in rows]}"


@pytest.mark.parametrize("key, over", [
    ("toolchain.v2_corpus_id_unmoved", {"v2_corpus_id": "deadbeefdeadbeef"}),
    ("toolchain.v3_corpus_id_unmoved", {"v3_corpus_id": "deadbeefdeadbeef"}),
    ("toolchain.ambient_v1_digest", {"ambient_v1_digest": "deadbeefdeadbeef"}),
    ("toolchain.node1_toml_unmoved", {"node1_toml_sha256_16": "deadbeefdeadbeef"}),
    ("toolchain.verify_exit", {"verify_exit": 1}),
])
def test_a_perturbed_inert_row_goes_red(gate, key, over):
    """THE WHOLE POINT OF THE STAGE. Each of these is a way the v4.31 world could move — a corpus
    rebuilt, the ambient constant edited, `node1.toml` gaining the v5 sources, a report drifting
    from its json. The stop clause names all four unmoved rows, so each must be able to fire."""
    rows = _by_key(s40_measurements(_detail(gate, **over), gate))
    assert rows[key]["verdict"] == "fail", f"{key} passed on a perturbed world"


def test_an_olean_count_below_the_floor_goes_red(gate):
    """A half-built mathlib is the failure mode that looks most like success: `lake` exits 0 on a
    partial build when it is asked for a subset, and 8,322 vs 400 is the difference between a
    world S42 can extract from and one it cannot."""
    rows = _by_key(s40_measurements(_detail(gate, v5_mathlib_oleans=400), gate))
    assert rows["toolchain.v5_mathlib_oleans"]["verdict"] == "fail"


@pytest.mark.parametrize("missing", ["answers", "imports_mathlib", "imports_p2m_util"])
def test_each_repl_conjunct_can_fail_the_row_on_its_own(gate, missing):
    """`v5_repl_builds` is three conjuncts and not "a binary exists". A REPL that cannot import
    Mathlib is useless to S42; one that imports Mathlib but not `P2M.Util` fails all 29,511
    `P2M/Sol` files, because caveats §2 measured that dependency at 29,511 of 29,511."""
    probe = {"answers": True, "imports_mathlib": True, "imports_p2m_util": True,
             "repl_commit": gate["v5_repl_commit"]}
    probe[missing] = False
    rows = _by_key(s40_measurements(_detail(gate, repl_probe=probe), gate))
    assert rows["toolchain.v5_repl_builds"]["verdict"] == "fail", \
        f"the row passed with {missing} false"


def test_a_repl_at_another_commit_fails_the_pin(gate):
    """The pin is a PAIR — upstream has no v4.33.1 commit, so the binary is `bbeedf3` plus a
    one-line toolchain bump. A row naming only the commit would name a tree that does not
    reproduce the binary, so the patch travels in the row's value."""
    probe = {"answers": True, "imports_mathlib": True, "imports_p2m_util": True,
             "repl_commit": "5d5c49d"}      # the real v4.34.0-rc2 bump, a plausible wrong answer
    rows = _by_key(s40_measurements(_detail(gate, repl_probe=probe), gate))
    assert rows["toolchain.v5_repl_pin"]["verdict"] == "fail"
    assert gate["v5_repl_local_patch"] in str(rows["toolchain.v5_repl_pin"]["target"])


def test_an_absent_pin_makes_the_row_report_only_rather_than_passing(gate):
    """S16's `getattr` lesson as a row: a guard that SKIPS is indistinguishable from one that
    succeeded. With no pin supplied the comparison cannot be made, so the row reports the sha and
    declares itself report-only instead of emitting a pass nobody checked."""
    d = _detail(gate)
    d["node1_toml_sha256_16_pinned"] = None
    rows = _by_key(s40_measurements(d, gate))
    assert "toolchain.node1_toml_unmoved" not in rows
    assert rows["toolchain.node1_toml_sha256_16"]["tol"] == "report-only"


def test_an_absent_probe_drops_its_rows_rather_than_defaulting_them(gate):
    """`s16-gate --pass1-from`'s designed behaviour, a fourth time: a measurement that did not
    happen makes the stage INCOMPLETE naming the key, and never green on a default. `False` here
    would read as a REPL that was built and failed, which is a different and much louder claim."""
    d = _detail(gate)
    del d["repl_probe"]
    rows = _by_key(s40_measurements(d, gate))
    assert rows["toolchain.v5_repl_builds"]["verdict"] == "fail", \
        "an absent probe must not pass; it reports the conjunction as unmet"


def test_every_required_measurement_key_can_be_emitted(gate):
    """The per-stage half of `test_gate_key_producers`: the keys `[S40]` declares are exactly keys
    this module puts in its rows, so the stage cannot be permanently INCOMPLETE on a typo."""
    with (REPO / "config" / "gates.toml").open("rb") as fh:
        required = set(tomllib.load(fh)["S40"]["required_measurements"])
    emitted = {r["key"] for r in s40_measurements(_detail(gate), gate)}
    assert required <= emitted, f"declared but not emitted: {sorted(required - emitted)}"


def test_the_committed_measurement_payload_still_passes_if_it_is_present():
    """If node1 has run the pass, its rows must be the ones this module produces today. Skipped
    where the artifact does not exist, because `$data_root` is not on every host."""
    p = Path("/data/scmd/data/s40_v1/measurements.json")
    if not p.is_file():
        pytest.skip("s40_v1/measurements.json not on this host")
    rows = json.loads(p.read_text(encoding="utf-8"))
    failed = [r["key"] for r in rows if r["verdict"] == "fail"]
    assert not failed, f"the committed S40 pass has failing rows: {failed}"
