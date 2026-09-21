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


# ── [S34]: the readout arms ──────────────────────────────────────────────────────────────────────
def test_the_d8_dual_arm_differs_from_its_own_twin_in_model_tier_alone() -> None:
    """The readout contrast at pilot scale is ONE field. Its twin is `pilot40m-sig-d8`, not the
    plain control: comparing against the control would fold the channel's effect into the
    readout's, which is the confound [S34]'s six-arm screen is built to avoid."""
    twin, arm = _spec("pilot40m-sig-d8.toml"), _spec("pilot40m-sig-d8-dual.toml")
    assert _diff(twin, arm) == {"model_tier"}
    assert arm.model_tier == "pilot_dual" and twin.model_tier == "pilot"
    assert arm.shard == twin.shard and arm.tokenizer == twin.tokenizer


def test_the_cdepth_dual_arm_differs_from_the_control_in_the_channel_and_the_readout() -> None:
    """Two fields' worth, and the asymmetry is REAL rather than an oversight: no 100-epoch
    single-stream cdepth run exists, so this arm has no twin to be one field away from. The config
    header says so, and if the screen promotes it the twin is a second arm on the calendar."""
    control, arm = _spec("pilot40m.toml"), _spec("pilot40m-sig-cdepth-dual.toml")
    assert _diff(control, arm) == {"shard", "tokenizer", "n_examples", "model_tier"}
    assert arm.model_tier == "pilot_dual"


def test_both_readout_arms_keep_the_control_schedule() -> None:
    control = _spec("pilot40m.toml")
    for name in ("pilot40m-sig-d8-dual.toml", "pilot40m-sig-cdepth-dual.toml"):
        arm = _spec(name)
        assert arm.epochs == control.epochs
        assert arm.seed == control.seed
        assert arm.effective_batch == control.effective_batch
        assert arm.ptr_aux_weight == control.ptr_aux_weight == 0.0


#: The hosts that may train a readout arm, and the arms they may train. Its predecessor asserted
#: that NO host admitted any `-dual` tier, and it went red on 2026-08-30 exactly as designed: that
#: was the promotion decision arriving as a visible diff. Deleting it would have left nothing
#: behind, so it is REPLACED rather than removed — the constraint moves from "none, anywhere" to
#: "these, here", which is still a diff a reviewer sees and still refuses a fourth arm appearing
#: on a fifth box because someone was in a hurry.
READOUT_TIERS_BY_HOST: dict[str, set[str]] = {
    "jiaming-US-Desktop-Infinite-RS": {"pilot40m-sig-d8-dual", "pilot40m-sig-cdepth-dual"},
}


def test_only_the_promoted_hosts_admit_a_readout_tier_and_only_those_arms() -> None:
    """`check_host_allows` reads `run.tier` against the host's list, so this table is the mechanism.

    `[S34.promotion]` authorises three arms on ws-rtx4090: the two `-dual` readouts and the
    `pilot40m-sig-cdepth` twin one of them is read against. Only the readout tiers are pinned here —
    the twin is an ordinary single-stream arm and needs no special permission — but no OTHER host
    may admit a `-dual` tier, and this host may admit no other one.
    """
    import tomllib
    from pathlib import Path
    for f in sorted((Path(__file__).parent.parent.parent / "config" / "hosts").glob("*.toml")):
        cfg = tomllib.load(f.open("rb"))
        host = cfg.get("host", {}).get("name", f.stem)
        got = {t for t in (cfg.get("gpu", {}).get("tiers_allowed") or []) if t.endswith("-dual")}
        assert got == READOUT_TIERS_BY_HOST.get(host, set()), (host, sorted(got))


def test_the_cdepth_twin_exists_because_its_dual_arm_cannot_be_read_without_it() -> None:
    """A readout contrast needs a same-shard twin; d8 has one already trained, cdepth did not.

    So `pilot40m-sig-cdepth` is a PURE data change from the control, exactly like `-sig-d8` — an
    architecture difference here would confound the readout contrast it exists to enable.
    """
    control, twin = _spec("pilot40m.toml"), _spec("pilot40m-sig-cdepth.toml")
    assert _diff(control, twin) == {"shard", "tokenizer", "n_examples"}
    assert twin.model_tier == control.model_tier == "pilot"
    dual = _spec("pilot40m-sig-cdepth-dual.toml")
    assert twin.shard == dual.shard and twin.tokenizer == dual.tokenizer
    assert twin.n_examples == dual.n_examples == 168797
