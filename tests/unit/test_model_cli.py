"""`[S9]`'s measurement pass: that it can emit every row `gates.toml` requires, and that it says
`fail` when the measurement fails.

WHY A TEST ABOUT ROW KEYS IS WORTH WRITING
──────────────────────────────────────────
`tools/scoreboard.py` refuses `green` when a `required_measurements` key is absent — "the stage is
INCOMPLETE until they are measured". That check runs at report time, on node1, at the end of a run
that costs GPU-hours. A typo in a row key would be discovered there. Here it costs 200 ms, and the
key list is read from `config/gates.toml` rather than duplicated, so adding a required measurement
without emitting it is a red test rather than a red report a day later.

The rows themselves are built from a synthetic `detail` dict, not from a real pass: the arithmetic
under test is "does this measured value satisfy this pre-registered threshold", and feeding it a real
measurement would make the test's outcome depend on the host it ran on.
"""

from __future__ import annotations

import json

import pytest

torch = pytest.importorskip("torch")

from scmd.model.cli import (  # noqa: E402
    GPU24_MIN_VRAM_GB,
    N_EXAMPLES_CORPUS_V2,
    _params_detail,
    _perf_provenance,
    build_parser,
    invariance_over_seeds,
    pad_slot_invariance,
    r9_init,
    s9_measurements,
)
from scmd.model.heads import exchangeable_pointer_mass  # noqa: E402
from scmd.model.scmd import PILOT, build  # noqa: E402


def _detail(**over):
    """A pass that measured everything, with every value inside its band."""
    exch = exchangeable_pointer_mass(PILOT.vocab_size, PILOT.k_max)

    def inv(rel: float, agree: float = 1.0):
        return {"dtype": "x", "perms": 200, "device": "cuda", "k": 64, "seeds": [0, 1, 2],
                "autocast": False, "rel_err": rel, "abs_err": rel, "ref_scale": 1.0,
                "rel_err_vocab": rel / 2, "rel_err_ptr": rel, "scale_vocab": 1.8,
                "scale_ptr": 1.5, "argmax_agree": agree, "argmax_agree_modulo_ties": 1.0,
                "disagreement_top_gap_max": 0.0, "disagreements": 0,
                "per_seed": {0: {"rel_err": rel, "argmax_agree": agree}}}

    d = {
        "host": "node1", "lp": 80, "advisory": False,
        "invariance_tiers": ["pilot"], "r9_tier": "pilot",
        "invariance": {"pilot": {"fp64": inv(1e-16), "fp32": inv(4e-7), "bf16": inv(5e-3)}},
        "params": {t: _params_detail(t) for t in ("small", "perm")},
        "k_axis_offenders": [], "arms_match": True,
        "r9": {"examples": 32, "positions": 12288, "device": "cuda", "ptr_mass": exch,
               "ptr_mass_ratio": 1.0, "ptr_argmax_rate": exch, "exchangeable": exch,
               "per_example_median": 0.0, "per_example_max": 0.1, "calibration": {}},
        "throughput": {t: {"batch": 8, "step_ms": 130.0, "examples_per_s": 60.0,
                           "peak_vram_gb": 11.0, "epochs_per_day": 26.9, "epoch_min": 53.5,
                           "n_examples": N_EXAMPLES_CORPUS_V2, "mem_len": 5248}
                       for t in ("pilot", "main")},
        "pad_slot": [{"k_eff": 8, "rel_err": 0.0, "abs_err": 0.0, "device": "cuda"}],
    }
    # `_params_detail` is keyed by tier name and the rows read `pilot`/`main`; relabel the two cheap
    # configs so the row arithmetic is exercised without building a 145M-parameter model.
    d["params"] = {"pilot": d["params"]["small"], "main": d["params"]["perm"]}
    d.update(over)
    return d


def test_every_required_measurement_key_can_be_emitted(gates):
    """The key list comes from `gates.toml`, never from a copy of it.

    A required measurement added there and not emitted here would otherwise surface as an INCOMPLETE
    report at the end of a node1 run — after the GPU-hours, not before them.
    """
    required = set(gates["S9"]["required_measurements"])
    rows = s9_measurements(_detail(), gates["S9"]["thresholds"])
    keys = {r["key"] for r in rows}
    assert required <= keys, sorted(required - keys)


def test_a_row_is_never_emitted_twice():
    """Duplicate keys make `scoreboard.py`'s presence check pass while the report shows two
    different values for the same figure, and nothing says which one is the measurement."""
    rows = s9_measurements(_detail(), _thresholds())
    keys = [r["key"] for r in rows]
    assert len(keys) == len(set(keys)), [k for k in keys if keys.count(k) > 1]


def _thresholds():
    import tomllib

    from scmd.common.paths import repo_root
    with (repo_root() / "config" / "gates.toml").open("rb") as fh:
        return tomllib.load(fh)["S9"]["thresholds"]


@pytest.mark.parametrize("key,over", [
    ("model.perm_rel_err_fp64", {"fp64": 1e-6}),
    ("model.perm_rel_err_fp32", {"fp32": 1e-3}),
])
def test_a_broken_invariance_measurement_reads_fail(key, over):
    """The verdict must be computed from the number, not attached to the row.

    §5.1 is the architecture's central structural claim and `[S9]`'s `do_not_proceed_if` names it:
    "a failure means the implementation is not what the paper describes". A row that always reads
    `pass` would make that clause unenforceable.
    """
    d = _detail()
    for dt, val in over.items():
        d["invariance"]["pilot"][dt]["rel_err"] = val
    rows = {r["key"]: r for r in s9_measurements(d, _thresholds())}
    assert rows[key]["verdict"] == "fail"


def test_an_out_of_band_r9_init_reads_fail():
    """R9's two bands are the reason fix 6 exists. Both directions are checked, because the named
    failures are "the head never competes" and "the head wins everything"."""
    th = _thresholds()
    for factor in (0.1, 10.0):
        d = _detail()
        d["r9"]["ptr_mass"] = d["r9"]["exchangeable"] * factor
        rows = {r["key"]: r for r in s9_measurements(d, th)}
        assert rows["model.r9_init_ptr_mass"]["verdict"] == "fail", factor
    for rate in (1e-6, 0.9):
        d = _detail()
        d["r9"]["ptr_argmax_rate"] = rate
        rows = {r["key"]: r for r in s9_measurements(d, th)}
        assert rows["model.r9_init_ptr_argmax"]["verdict"] == "fail", rate


def test_a_K_indexed_parameter_reads_fail():
    rows = {r["key"]: r for r in s9_measurements(_detail(k_axis_offenders=["p(64, 64)"]),
                                                 _thresholds())}
    assert rows["model.k_axis_params"]["verdict"] == "fail"


def test_mismatched_arms_read_fail():
    """§9's matched baseline. `xue2025anyorder`: the comparison is architecturally confounded unless
    the arms have the same parameter count."""
    rows = {r["key"]: r for r in s9_measurements(_detail(arms_match=False), _thresholds())}
    assert rows["model.ar_arm_params_match"]["verdict"] == "fail"


def test_advisory_throughput_cannot_satisfy_a_required_measurement(gates):
    """A laptop figure must never be able to close a node1 gate by accident.

    `plan/P4-model/caveats.md` §7 refuses a ms/step from a different GPU part with a different power
    cap; `--advisory-throughput` exists so a batch size can still be sized on the laptop, and the
    `model.advisory_*` prefix is what makes that a dead end rather than a loophole.
    """
    rows = s9_measurements(_detail(advisory=True), gates["S9"]["thresholds"])
    keys = {r["key"] for r in rows}
    required = set(gates["S9"]["required_measurements"])
    assert not (required & {k for k in keys if k.startswith("model.advisory_")})
    assert "model.pilot_step_ms" not in keys and "model.advisory_pilot_step_ms" in keys
    assert all(r["verdict"] != "fail" for r in rows if r["key"].startswith("model.advisory_"))


def test_a_host_without_a_24GB_card_emits_six_rows_and_not_ten(gates):
    """The designed behaviour off node1: INCOMPLETE, not a green report that says nothing.

    `scoreboard.py` renders INCOMPLETE when a required key is absent. Emitting the four
    throughput/VRAM rows with a null or a laptop value would instead render a stage whose headline
    figures are uncomparable to §2.2's table.
    """
    d = _detail()
    del d["throughput"]
    keys = {r["key"] for r in s9_measurements(d, gates["S9"]["thresholds"])}
    required = set(gates["S9"]["required_measurements"])
    absent = required - keys
    assert absent == {"model.pilot_step_ms", "model.main_step_ms",
                      "model.pilot_peak_vram_gb", "model.main_peak_vram_gb"}, absent


def test_the_gpu24_rule_is_restated_as_arithmetic_and_not_as_a_copied_number():
    """`conftest._probe_gpu` refuses a card whose VRAM + 0.5 is below 24. Duplicating the 23.5 would
    be the defect `MIN_SIBLING_POOL` documents; duplicating the 24 and the arithmetic is checkable."""
    assert GPU24_MIN_VRAM_GB == 24.0


def test_the_row_source_strings_carry_the_provenance_a_reader_needs():
    """A measurement row's `source` is what a later reader audits. `[S9]`'s figures are meaningless
    without the permutation count, the tier, the dtype and the host — and the fp32 row is meaningless
    without the vocab/pointer split, because the whole delta from the skeleton lives there."""
    rows = {r["key"]: r for r in s9_measurements(_detail(), _thresholds())}
    src = rows["model.perm_rel_err_fp32"]["source"]
    for token in ("200 seeded slot permutations", "node1", "pilot", "vocab", "pointer", "seeds"):
        assert token in src, token
    assert "Lp = 32" in rows["model.pilot_step_ms"]["source"], (
        "the stale-pin warning is not in the throughput row, so a reader could take the verdict at "
        "face value"
    )


def test_the_rows_are_json_serialisable():
    """`make report` writes them to `measurements.json`; a numpy scalar or a tensor in a row is a
    crash at the end of a long pass."""
    json.dumps(s9_measurements(_detail(), _thresholds()))


# ── the measurement functions themselves, at the cheap config ────────────────────────────────────
def test_pad_slot_invariance_reports_a_number_and_not_a_boolean():
    """GAP-M3-001's own statement is a magnitude: "K ~ U{8,16,32,64} is unsound" is a claim about how
    much the padded and unpadded calls differ, and a pass/fail would hide that it is float noise."""
    m = build("perm").double()
    r = pad_slot_invariance(m, k_eff=4, device="cpu")
    assert r["rel_err"] < 1e-12, r


def test_r9_init_reports_the_per_example_spread_beside_the_pooled_figure():
    """The measurement's whole design: the argmax rate is an EXAMPLE-level property at init, so a
    pooled number without the spread invites reading one example's coin flip as the head's
    behaviour."""
    r = r9_init(build("perm"), examples=4, device="cpu")
    assert r["positions"] == 4 * PERM_LY
    assert set(r) >= {"ptr_mass", "ptr_mass_ratio", "ptr_argmax_rate", "per_example_median",
                      "per_example_max", "calibration"}
    assert 0.5 <= r["ptr_mass_ratio"] <= 2.0, r


PERM_LY = 36


def test_the_parser_exposes_every_documented_subcommand():
    """`plan/P4-model/grounding.md` names `python -m scmd.model.cli invariance --tier pilot
    --dtype fp64,fp32,bf16` as the re-derivation command; a renamed flag makes that line a lie."""
    ap = build_parser()
    sub = next(a for a in ap._actions if getattr(a, "choices", None) and "s9-gate" in a.choices)
    assert set(sub.choices) >= {"params", "invariance", "r9-init", "throughput", "s9-gate",
                                "data-path"}
    ns = ap.parse_args(["invariance", "--tier", "pilot", "--dtypes", "fp64,fp32,bf16"])
    assert ns.tier == "pilot" and ns.dtypes == "fp64,fp32,bf16" and ns.perms == 200


# ── the two `[perf]` switches reach every pass that pins a row (WORK_REVIEW WR-63/WR-64) ──────────
# `[S9.thresholds]` pre-registered six `impl_*` conditions on 2026-08-04 before the ported code
# existed. Two of them — `impl_must_pass_s9_invariance` and `impl_must_pass_s11_resume` — were not
# discharged by the flip, and the reason was not an oversight anyone could see: the passes that
# produce those rows built the model with a bare `build(tier)` and had no flag to pass. The
# throughput pass had exactly this defect and was fixed in the same commit that flipped the
# defaults; these tests exist so the other two cannot regress into it.

@pytest.mark.needs_accelerator
def test_the_invariance_pass_can_be_taken_under_the_adopted_stack():
    """`impl_must_pass_s9_invariance` asks for "the WHOLE suite under the new path, not a subset".

    Before this wiring the condition was unsatisfiable by any invocation, and the evidence was in
    the committed report: across the flip that moved `[S9]`'s four throughput rows by 1.5x, all six
    invariance rows came back BYTE-IDENTICAL — which is only possible if they were taken on the
    unoptimised path, since the flex-vs-dense difference is 1.276e-06 and not zero.

    The assertion is that the switch is PLUMBED, not that the number is unchanged. It is not: at the
    `perm` tier on CPU the fp32 figure measures 6.668e-07 bare and 4.584e-07 compiled [m]. That is
    the whole point — a measurement that cannot move under a change cannot be evidence about it.
    """
    kw = dict(dtype="fp32", perms=4, device="cpu", seeds=(0,), chunk=2)
    bare = invariance_over_seeds("perm", **kw)
    compiled = invariance_over_seeds("perm", compile_model=True, **kw)
    assert bare["rel_err"] > 0 and compiled["rel_err"] > 0
    # Both are float noise at this tier; what matters is that the second ran at all and that the
    # pass reports the same shape either way, so `s9-gate` can emit a row from either.
    assert set(bare) == set(compiled)
    assert bare["rel_err"] < 1e-4 and compiled["rel_err"] < 1e-4


def test_the_invariance_pass_enforces_the_same_pairing_rule_as_the_run_path():
    """Uncompiled, `flex_attention` falls back to materialising the full score matrix — the object
    the flag exists to delete. `RunSpec.check` and `_built_for_throughput` both refuse the pair;
    a third caller that silently allowed it would measure a path nothing runs and call it adopted."""
    with pytest.raises(SystemExit, match="requires --compile-model"):
        invariance_over_seeds("perm", dtype="fp32", perms=2, device="cpu", seeds=(0,), chunk=2,
                              flex_cross_attention=True)


@pytest.mark.parametrize("perf,expect", [
    ({"compile_model": True, "flex_cross_attention": True}, "ADOPTED STACK"),
    ({"compile_model": False, "flex_cross_attention": False}, "UNOPTIMISED"),
    ({"compile_model": True, "flex_cross_attention": False}, "PARTIAL"),
])
def test_a_throughput_row_names_the_perf_configuration_it_was_taken_under(perf, expect):
    """WR-63's second half. The 2026-08-04 re-pin moved these rows to the adopted stack and their
    source strings named only the PREVIOUS re-pin (`Lp = 32 -> 80`), so a committed 226 ms figure
    carried nothing to say it is unreachable under `configs/base.toml`'s defaults.

    All three states are named, including "unoptimised": a row that is silent when the flags are off
    makes the silence ambiguous the next time someone forgets to pass them."""
    s = _perf_provenance({"perf": perf})
    assert expect in s
    other = {"ADOPTED STACK", "UNOPTIMISED", "PARTIAL"} - {expect}
    assert not any(o in s for o in other), s


# ── corpus v5e / v6: the `pool_own` tiers (WP-M V14-02) ────────────────────────────────────────────
#: sha256 of `synthetic_batch(TIERS[t], examples=2, k=3, seed=0)` at b6002a9, every key in sorted
#: order (name, dtype, shape, bytes). The legacy tiers' batches must not move by a byte, and a
#: `pool_own` tier's existing channels must not either — `premise_own_len` is ADDED, never drawn.
_SYNTH_SHA_AT_H = {
    "perm": "9ad38a366c84a6c032d719ea4d2ca3b91e4ecc6af551d9f3c6b529ca3526a9cc",
    "micro": "015d11305ab258e63b3a237d5219a9de3452b1698c8466160c5ca2bc5a0b59c1",
    "micro_v5e": "c77b3abdd47dc0fc6a33768018b11c80d16229c59f7109d8e0daee054a0da35a",
    "micro_v6": "6fc1b83acc16341b89c1414f889f9b474257a343eab7ac50222b9f908b6b28fb",
}


def _batch_sha(b) -> str:
    import hashlib

    h = hashlib.sha256()
    for k in sorted(b):
        t = b[k].contiguous()
        h.update(k.encode())
        h.update(str(t.dtype).encode())
        h.update(str(tuple(t.shape)).encode())
        h.update(t.cpu().numpy().tobytes())
    return h.hexdigest()


@pytest.mark.parametrize("tier", sorted(_SYNTH_SHA_AT_H))
def test_a_synthetic_batch_moves_by_nothing_but_premise_own_len(tier):
    """The golden half: every channel a batch carried before is byte-identical, and only a
    `pool_own` tier gains `premise_own_len`."""
    from scmd.model.cli import synthetic_batch
    from scmd.model.scmd import TIERS

    cfg = TIERS[tier]
    b = synthetic_batch(cfg, examples=2, k=3, seed=0)
    own = b.pop("premise_own_len", None)
    assert _batch_sha(b) == _SYNTH_SHA_AT_H[tier]
    assert (own is not None) == bool(cfg.pool_own)


@pytest.mark.parametrize("tier", ["micro_v5e", "micro_v6"])
def test_synthetic_batch_serves_a_pool_own_tier(tier):
    """V14-02: `synthetic_batch` never wrote `premise_own_len`, so a `pool_own` encoder (every v5e /
    v6 tier, the trunk's `pilot_v6` included) refused it — `r9-init`, `throughput` and `s9-gate`'s
    rows could not run on the trunk tier or its AR twin. A synthetic slot is all its own statement."""
    from scmd.model.cli import _forward, pad_slot_invariance, synthetic_batch

    m = build(tier)
    assert m.cfg.pool_own
    b = synthetic_batch(m.cfg, examples=1, k=2)
    assert torch.equal(b["premise_own_len"], b["premise_len"])
    r = r9_init(m, examples=2, device="cpu")
    assert r["ptr_mass"] == r["ptr_mass"] and r["ptr_mass"] > 0, r
    out = _forward(build(tier, causal=True), b)
    assert out.shape[:2] == (1, m.cfg.ly) and torch.isfinite(out).any()
    assert pad_slot_invariance(m.double(), k_eff=2, device="cpu")["rel_err"] < 1e-9
