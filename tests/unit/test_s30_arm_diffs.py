"""[S31]'s comparison contract, asserted mechanically — the `matched_pair_diff` instrument reused.

The campaign's arms are deliberately NOT §9 matched pairs (a matched pair may differ only in
`{run.arm, run.tier}`), so each arm carries a PRE-REGISTERED allowed-diff set instead: the fields
it is permitted to differ from the control in, and no others. Everything else — seed, schedule,
batch, splits, perf knobs, the objective — stays checked-equal through the same instrument that
guards R4's pair. A drift anywhere else is a comparison of two accidents wearing the arms' names.
"""
from __future__ import annotations

from pathlib import Path

import scmd.train.run as R

CONFIGS = Path(__file__).resolve().parents[2] / "configs"


def _spec(name: str) -> R.RunSpec:
    return R.RunSpec.load(CONFIGS / name)


def _diff(a: R.RunSpec, b: R.RunSpec) -> set[str]:
    return set(R.matched_pair_diff(a, b))


def test_gnn_arm_differs_from_control_in_model_tier_alone() -> None:
    control, arm = _spec("pilot40m.toml"), _spec("pilot40m-gnn.toml")
    assert _diff(control, arm) == {"model_tier"}
    assert arm.tier != control.tier


def test_sigbag_arm_differs_from_control_in_model_tier_alone() -> None:
    control, arm = _spec("pilot40m.toml"), _spec("pilot40m-sigbag.toml")
    assert _diff(control, arm) == {"model_tier"}


def test_combo_arm_differs_from_control_in_model_tier_alone() -> None:
    control, arm = _spec("pilot40m.toml"), _spec("pilot40m-combo.toml")
    assert _diff(control, arm) == {"model_tier"}
    assert arm.model_tier == "pilot_gnnsig"


def test_every_s31_arm_keeps_the_control_schedule() -> None:
    control = _spec("pilot40m.toml")
    for name in ("pilot40m-gnn.toml", "pilot40m-sigbag.toml", "pilot40m-combo.toml"):
        arm = _spec(name)
        assert arm.epochs == control.epochs
        assert arm.seed == control.seed
        assert arm.effective_batch == control.effective_batch
        assert arm.ptr_aux_weight == control.ptr_aux_weight == 0.0, (
            "the objective probe is screen-only; a pilot arm carrying it would be measuring two "
            "things under one name ([S30]'s clause)")


def test_sig_tok_arms_differ_from_control_in_exactly_the_data_channel() -> None:
    control = _spec("pilot40m.toml")
    for name in ("pilot40m-sig-tele.toml", "pilot40m-sig-d8.toml"):
        arm = _spec(name)
        assert _diff(control, arm) == {"shard", "tokenizer", "n_examples"}, name
        assert arm.model_tier == control.model_tier == "pilot", (
            "the token-suffix arms are PURE data changes; an architecture difference here would "
            "confound H1 with H2")
        assert arm.n_examples == 168806
