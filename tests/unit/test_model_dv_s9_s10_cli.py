"""A6's `[S9]` and `[S10]` as MEASUREMENT PASSES on real DV rows (WP-P4, item 4).

`[S9]` restated on entries with their anchors (`test_model_dv.py` asserts it on stand-in examples)
moves into `scmd.model.cli` as `dv-invariance`: it reads real `DvSource` rows of a host view at a
named DV tier and prints `[S9]`-shaped rows under a DV prefix (`model.dv_perm_rel_err_fp64`,
`model.dv_perm_rel_err_fp32`, `model.dv_bf16_argmax_agree`), REPORT-ONLY (`[S9]`'s bounds named in the
row, not judged against). `[S10]` under R14 is `s10-gate --dv`: `noise.dv_tactic_atomic_frac` (every
ORIGINAL span masked in full or kept, at `p_tac = 1`) and `noise.dv_couple_atomic_frac` (every proof
declaration masked together with all its uses — D6 — at both granularities) over the view's real
`proof_spans` / `couple` through `corrupt_coupled`.

Tested here on the stand-in DV data the unit tests already build (`_dv_standin`, `small_v6_dv`) and
on the hand-built A6 fixture view (`test_train_dv_source`); the real runs need A6's view (the
integrator's Phase 3).

`unit` tier: CPU.
"""
from __future__ import annotations

import random

import pytest

torch = pytest.importorskip("torch")

import test_train_dv_source as TD  # noqa: E402
import test_train_v5e as TV  # noqa: E402
from _dv_standin import example_hand, example_random  # noqa: E402

from scmd.model import cli as C  # noqa: E402
from scmd.model import s10_gate as G  # noqa: E402
from scmd.model.scmd import build  # noqa: E402
from scmd.train.dv import collate_dv  # noqa: E402

_dv = TD._dv
LY = 12


def _standin_batch(m, n=3, seed=3):
    rng = random.Random(seed)
    exs = [example_hand()] + [example_random(rng, k=7, i=i + 1) for i in range(n)]
    return collate_dv(exs, v_out=m.cfg.v_out, ly=LY, dynamic_size=m.cfg.dynamic_size)


@pytest.fixture(scope="module")
def small():
    return build("small_v6_dv")


# ── [S9] on entries ──────────────────────────────────────────────────────────────────────────────
def test_the_pass_meets_s9s_fp64_bound_on_entries_with_their_anchors(small):
    b = _standin_batch(small)
    r = C.dv_permutation_invariance(small, b, perms=24, dtype="fp64", device="cpu", seed=0)
    assert r["dtype"] == "fp64" and r["perms"] == 24 and r["k"] == b["premise"].shape[1]
    assert r["rel_err"] < 1e-12, r
    assert r["argmax_agree"] == 1.0
    f32 = C.dv_permutation_invariance(small, b, perms=24, dtype="fp32", device="cpu", seed=0)
    assert f32["rel_err"] < 1e-5, f32
    bf = C.dv_permutation_invariance(small, b, perms=8, dtype="bf16", device="cpu", seed=0)
    assert bf["autocast"] and 0.0 <= bf["argmax_agree"] <= 1.0


def test_the_pass_discriminates_an_unrelabelled_proof_is_order_one(small):
    """The negative control the stand-in test carried: entries permuted, the proof's entry pointers
    NOT relabelled — the measure must read it as an O(1) change."""
    b = _standin_batch(small, n=0)
    r = C.dv_permutation_invariance(small, b, perms=4, dtype="fp64", device="cpu", seed=0,
                                    relabel=False)
    assert r["rel_err"] > 1e-4


def test_permuting_relabels_every_reference_to_an_entry():
    m = build("small_v6_dv")
    b = _standin_batch(m, n=1)
    k = b["premise"].shape[1]
    perm = torch.arange(k).flip(0)
    p = C.permute_dv_entries(b, perm)
    assert torch.equal(p["premise"][:, 0], b["premise"][:, k - 1])
    inv = torch.empty(k, dtype=torch.long)
    inv[perm] = torch.arange(k)
    e = b["t_entry"]
    assert torch.equal(p["t_entry"], torch.where(e >= 0, inv[e.clamp(min=0)], e))
    assert C.permute_dv_entries(p, perm)["proof"].tolist() == b["proof"].tolist(), "an involution"


def test_the_rows_are_report_only_in_s9s_shape_under_a_dv_prefix():
    detail = {"host": "h", "tier": "small_v6_dv", "view_id": "v" * 64, "n_rows": 4,
              "invariance": {"fp64": {"rel_err": 2e-16, "argmax_agree": 1.0, "perms": 24, "seeds": [0]},
                             "fp32": {"rel_err": 3e-7, "argmax_agree": 1.0, "perms": 24, "seeds": [0]},
                             "bf16": {"rel_err": 4e-3, "argmax_agree": 0.998, "perms": 24,
                                      "seeds": [0]}}}
    rows = C.dv_s9_measurements(detail, {"perm_rel_err_fp64_max": 1e-12, "perm_rel_err_fp32_max": 1e-5,
                                         "bf16_argmax_agree_min": 1.0})
    assert [r["key"] for r in rows] == list(C.DV_S9_KEYS)
    assert all(r["tol"] == "report-only" and r["verdict"] == "pass" for r in rows)
    by = {r["key"]: r for r in rows}
    assert by["model.dv_perm_rel_err_fp64"]["measured"] == 2e-16
    assert "1e-12" in by["model.dv_perm_rel_err_fp64"]["source"]
    assert "OUTSIDE" in by["model.dv_bf16_argmax_agree"]["source"]     # 0.998 < [S9]'s 1.0, named


def test_the_pass_reads_real_dv_source_rows_of_a_view(tmp_path):
    root = TD.add_dv_table(TV.build_view(tmp_path / "v", v6_slices=True))
    assert root.exists()
    detail = C.dv_invariance_pass(TV._Host(tmp_path), TD._Spec(), n_rows=4, perms=6,
                                  seeds=(0, 1), dtypes=("fp64", "fp32"), device="cpu",
                                  tokens=TD.NO_LOCALS)
    assert detail["tier"] == "t_dv" and detail["n_rows"] == 4 and detail["view_id"]
    assert detail["k"] >= 2 and detail["source"] == "DvSource"
    assert detail["invariance"]["fp64"]["rel_err"] < 1e-12
    assert detail["invariance"]["fp64"]["seeds"] == [0, 1]
    with pytest.raises(SystemExit, match="not a DV tier"):
        C.dv_invariance_pass(TV._Host(tmp_path), TD._Spec(model_tier="small_v6"), n_rows=4,
                             perms=2, seeds=(0,), dtypes=("fp64",), device="cpu",
                             tokens=TD.NO_LOCALS)


def test_the_cli_has_the_dv_invariance_pass_and_s10_gate_dv():
    p = C.build_parser()
    a = p.parse_args(["dv-invariance", "--config", "configs/pilot40m-v6-dv.toml"])
    assert a.func is C.cmd_dv_invariance and a.dtypes == "fp64,fp32,bf16"
    a = p.parse_args(["s10-gate", "--dv", "--config", "configs/pilot40m-v6-dv.toml"])
    assert a.dv and a.func is C.cmd_s10_gate
    with pytest.raises(SystemExit, match="--config"):
        C.cmd_s10_gate(p.parse_args(["s10-gate", "--dv"]))


# ── [S10] under R14 ──────────────────────────────────────────────────────────────────────────────
def test_coupled_masking_is_tactic_atomic_and_couple_atomic_on_dv_batches(small):
    b = _standin_batch(small, n=3)
    r = G.dv_tactic_atomic([b], draws=12)
    assert r["n_spans"] > 0 and r["n_couples"] > 0 and r["n_rows"] == 4
    assert r["tactic_worst"] == 1.0
    assert r["couple_worst"] == 1.0 and r["d6_violations"] == 0
    assert set(r["couple_worst_by_p_tac"]) == {"0.0", "1.0"}


def test_the_couple_measure_discriminates_an_uncoupled_draw(small):
    """Negative control: `noise.corrupt` (no coupling) leaves a use visible with its declaration
    masked on some draw — the measure is not 1.0 by construction."""
    b = _standin_batch(small, n=3)
    r = G.dv_tactic_atomic([b], draws=24, coupled=False)
    assert r["couple_worst"] < 1.0 and r["d6_violations"] > 0


def test_the_s10_dv_rows_are_report_only(small):
    b = _standin_batch(small, n=3)
    detail = {"host": "h", "view_id": "v" * 64, "dv_tactic": G.dv_tactic_atomic([b], draws=4)}
    rows = G.s10_dv_measurements(detail, {"tactic_atomic_frac": 1.0})
    assert [r["key"] for r in rows] == list(G.DV_S10_KEYS)
    assert all(r["tol"] == "report-only" and r["verdict"] == "pass" for r in rows)


def test_s10_gate_dv_reads_a_dv_view(tmp_path):
    root = TD.add_dv_table(TV.build_view(tmp_path / "v", v6_slices=True))
    assert root.exists()
    detail = G.dv_s10_pass(TV._Host(tmp_path), TD._Spec(), n_rows=8, micro=4, draws=4,
                           tokens=TD.NO_LOCALS)
    t = detail["dv_tactic"]
    assert detail["n_rows"] == 8 and t["n_rows"] == 8 and detail["view_id"]
    # the fixture view's examples carry no proof binder (no locals): the couple figure is then None
    # (an empty population is not a 1.0), and the stand-in tests above carry the semantics
    assert (t["n_couples"] == 0 and t["couple_worst"] is None) or t["couple_worst"] == 1.0
