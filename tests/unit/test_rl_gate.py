"""`[S23]`'s measurement pass, held to what its rows claim.

THE SEAM TEST CROSSES WITH THE REAL VERDICT CLASS, AND THAT IS THE POINT OF THE FILE
────────────────────────────────────────────────────────────────────────────────────
The first `binary_reward` read `.ok`, and every test fed it a stub shaped to match — the exact
synthetic-source failure S16's pre-flight named (`torch_collate`'s int32, one module over). The
real objects at the seam expose `verified` and no `ok` at all, so the adapter would have died on
its first real verdict. `test_binary_reward_reads_the_real_verdict_shape…` therefore imports
`ProofVerdict` itself: where a module has a synthetic and a real source, one test must cross the
seam with the real one.

THE BATTERY IS COMMITTED, SO ITS COVERAGE IS ASSERTED, NOT ASSUMED
──────────────────────────────────────────────────────────────────
`rl.env_parity_frac` is the MIN over `tests/fixtures/rl_parity_battery.json`. A fixture is
editable, so the coverage that makes the row mean something — both schedule domains, both
substrates, at least one tempered real-model case — is pinned here; shrinking the battery turns
this file red before it turns the row hollow.
"""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

from scmd.rl.gate import BATTERY_FIXTURE, parity_battery, policy_shape, s23_measurements  # noqa: E402
from scmd.rl.reward import binary_reward, offline_verdicts  # noqa: E402

REPO = Path(__file__).resolve().parent.parent.parent
BATTERY = REPO / "tests" / "fixtures" / BATTERY_FIXTURE


def _thresholds() -> dict:
    with (REPO / "config" / "gates.toml").open("rb") as fh:
        return tomllib.load(fh)["S23"]["thresholds"]


# ── the battery: coverage pinned, then run ───────────────────────────────────────────────────────
def test_the_parity_battery_fixture_covers_both_domains_and_both_substrates():
    doc = json.loads(BATTERY.read_text(encoding="utf-8"))
    cases = doc["cases"]
    assert {c["schedule_domain"] for c in cases} == {"block", "eligible"}, (
        "the quota arithmetic differs between schedule domains and the policy hook sits beside "
        "it — a battery covering one domain measures half the seam")
    assert {c["kind"] for c in cases} == {"cascade", "scmd"}, (
        "the cascade stub is the adversary R10's guard exists for; the real model at temperature "
        "is where an unshared draw generator would let parity pass on luck — both or neither")
    assert any(c["kind"] == "scmd" and c["temperature"] > 0 for c in cases), (
        "at T = 0 the draw is the argmax and the generator-sharing half of parity is untested")


def test_the_parity_battery_runs_green_over_the_committed_fixture():
    """`rl.env_parity_frac`'s producer, run exactly as the pass runs it. 1.0 or the gate fires."""
    p = parity_battery()
    assert p["n_cases"] == len(json.loads(BATTERY.read_text(encoding="utf-8"))["cases"])
    assert p["min_frac"] == 1.0, f"parity broke: {[c for c in p['cases'] if c['frac'] < 1.0]}"
    assert p["domains"] == ["block", "eligible"] and p["kinds"] == ["cascade", "scmd"]


# ── the rows: omission is the honest state, presence carries the verdict ─────────────────────────
def _fake_parity(min_frac: float = 1.0) -> dict:
    return {"fixture": "tests/fixtures/rl_parity_battery.json", "fixture_sha": "0" * 16,
            "n_cases": 2, "domains": ["block", "eligible"], "kinds": ["cascade", "scmd"],
            "cases": [{"name": "a", "kind": "cascade", "domain": "block", "temperature": 0.0,
                       "frac": 1.0},
                      {"name": "b", "kind": "scmd", "domain": "eligible", "temperature": 0.7,
                       "frac": min_frac}],
            "min_frac": min_frac, "wall_s": 0.1}


def _fake_agreement(frac: float = 1.0) -> dict:
    n = 324
    return {"n_targets": 200, "n_cases": n, "n_gold": 200, "n_corrupted": 124,
            "n_term_excluded": 76, "n_match": round(frac * n), "frac": frac,
            "gold_verified": 200, "corrupted_verified": 0, "by_status": {"ok": n},
            "corruption": "scmd_absurd_nonsense_xyz_not_a_lemma", "mismatches": [],
            "n_failed_jobs": 0, "workers": 8, "wall_s": 100.0}


def test_s23_measurements_omit_the_agreement_row_without_lean_and_never_fake_it():
    """The S15 split, inherited: a pass run without a REPL emits the rows it took and OMITS
    `rl.reward_oracle_agreement`, so `scoreboard.py` renders the stage INCOMPLETE — a placeholder
    or a `not-measured` verdict would turn `[S23]`'s `do_not_proceed_if` into a decoration."""
    gate = _thresholds()
    detail = {"host": "test", "parity": _fake_parity(),
              "policy": {"param_count": 3169, "n_features": 15, "forward_ms": 1.0, "b": 1,
                         "ly": 16, "vocab": 48, "k": 4, "reps": 2, "device": "cpu"}}
    rows = s23_measurements(detail, gate)
    keys = {m["key"] for m in rows}
    assert keys == {"rl.env_parity_frac", "rl.policy_param_count", "rl.policy_forward_ms"}
    assert all(m["verdict"] == "pass" for m in rows)

    detail["agreement"] = _fake_agreement(1.0)
    rows = s23_measurements(detail, gate)
    agree = next(m for m in rows if m["key"] == "rl.reward_oracle_agreement")
    assert agree["verdict"] == "pass" and agree["target"] == gate["reward_oracle_agreement_min"]

    detail["agreement"] = _fake_agreement(0.9)
    rows = s23_measurements(detail, gate)
    assert next(m for m in rows if m["key"] == "rl.reward_oracle_agreement")["verdict"] == "fail"


def test_a_parity_break_fails_the_row_and_names_its_worst_case():
    rows = s23_measurements({"host": "t", "parity": _fake_parity(0.5)}, _thresholds())
    row = next(m for m in rows if m["key"] == "rl.env_parity_frac")
    assert row["verdict"] == "fail" and "b" in row["source"], (
        "a failing battery must name its worst case, not average it away")


def test_the_emitted_keys_are_the_stanza_required_measurements():
    """The pass and the gate must agree on the key strings, or a green pass emits rows the
    scoreboard cannot match — the WR-79 shape, one layer down."""
    with (REPO / "config" / "gates.toml").open("rb") as fh:
        required = set(tomllib.load(fh)["S23"]["required_measurements"])
    detail = {"host": "t", "parity": _fake_parity(), "agreement": _fake_agreement()}
    assert required <= {m["key"] for m in s23_measurements(detail, _thresholds())}


def test_policy_shape_prices_the_baseline_at_a_stated_geometry():
    s = policy_shape(ly=16, vocab=48, k=4, reps=2, warmup=1)
    assert 0 < s["param_count"] < 50_000
    assert s["forward_ms"] > 0 and s["device"] == "cpu" and s["ly"] == 16


# ── the reward adapter, against the REAL verdict shape ───────────────────────────────────────────
def test_binary_reward_reads_the_real_verdict_shape_and_refuses_ok_only_objects():
    """Crossed with the real class on purpose — the stub-only version shipped an adapter that
    read `.ok`, a field no real verdict has and `ReplResult` (whose ok means 'the REPL ran', not
    'the proof verified') does. Scoring that object must be a TypeError, never a reward."""
    from scmd.eval.harness import ProofVerdict

    assert binary_reward(ProofVerdict(verified=True, admissible=True, correct=True)) == 1.0
    assert binary_reward(ProofVerdict(verified=False, admissible=True, correct=False)) == 0.0
    assert binary_reward(True) == 1.0 and binary_reward(False) == 0.0

    class OkOnly:
        ok = True

    with pytest.raises(TypeError, match="verified"):
        binary_reward(OkOnly())


def test_offline_verdicts_read_the_pool_schema_verbatim(tmp_path):
    """The defaults are `tools/measure/verify_pool.py`'s own record fields — the first version
    defaulted to a `key`/`ok` shape no real record carries, which is the same stub-only failure
    as the adapter's, at the offline door."""
    p = tmp_path / "verdicts.jsonl"
    rec = {"variant": "baseline", "decl": "Foo.bar", "draw": 0, "verified": True,
           "admissible": True, "correct": True, "status": "", "decided_at": "stage2",
           "errors": [], "outside_base": []}
    rec2 = dict(rec, draw=1, verified=False)
    p.write_text(json.dumps(rec) + "\n" + json.dumps(rec2) + "\n", encoding="utf-8")
    assert offline_verdicts(p) == {("baseline", "Foo.bar", 0): True,
                                   ("baseline", "Foo.bar", 1): False}
    p.write_text('{"variant": "baseline", "decl": "Foo.bar"}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="refusing"):
        offline_verdicts(p)


# ── the ids-level corruption, pinned byte-identical to S15's source-level arm ────────────────────
@pytest.mark.cpu_int
def test_ids_level_corruption_renders_byte_identical_to_the_source_level_arm():
    """`corrupt_ids` claims decode is concatenative enough that appending the encoded corruption
    line equals `corrupt_proof` on the rendered source. Checked on real fixture rows through the
    real tokenizer, because 'decode is concatenative' is exactly the kind of sentence GAP-TOK-001
    was made of."""
    from scmd.eval.agreement import corrupt_ids
    from scmd.eval.gate import TOKENIZER_V, load_tokenizer
    from scmd.eval.harness import (OracleRow, TargetSpec, _gold_ids, corrupt_proof,
                                   render_candidate)

    rows = [json.loads(ln) for ln in
            (REPO / "tests" / "fixtures" / "gold_oracle.jsonl").read_text(
                encoding="utf-8").splitlines() if ln.strip()]
    tactic = [r for r in rows if r.get("has_tactic_proof", True)][:5]
    assert len(tactic) == 5
    tok = load_tokenizer()
    for r in tactic:
        deps = list(r["deps"])
        spec = TargetSpec(decl=r["full_name"], base_names=tuple(deps), gold_deps=tuple(deps),
                          context={"stmt_source": r.get("stmt_source", "")})
        orow = OracleRow(spec=spec, proof_source=r["proof_source"], has_tactic_proof=True,
                         used_constants=tuple(r["used_constants"])
                         if r.get("used_constants") is not None else None,
                         uncertain=tuple(r["deps_uncertain"])
                         if r.get("deps_uncertain") is not None else None)
        ids, _canon = _gold_ids(orow, tok, TOKENIZER_V)
        gold_source = render_candidate(ids, spec, TOKENIZER_V, tokenizer=tok)
        got = render_candidate(corrupt_ids(ids, tok), spec, TOKENIZER_V, tokenizer=tok)
        assert got == corrupt_proof(gold_source, has_tactic_proof=True), r["full_name"]
