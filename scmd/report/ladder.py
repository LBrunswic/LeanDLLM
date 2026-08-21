"""`[S28]`/`[S29]` — the correction ladder's 100-epoch rungs, one emitter for both.

THE SHAPE. After `[S27]`'s smoke pair, the ladder climbs: `[S28]` is pilot-40M on corpus_v2 for
100 epochs — the REPRODUCTION CONTROL, the run s17 already made, re-made under the guarded code so
that a drift between the two is a fact about the code rather than a mystery about the model — and
`[S29]` is main-150M on corpus_v2_ms32k for 100 epochs, the corrected spend that replaces
`s18-main150m`. Both stages read the same instruments `[S27]` proved out, at full length, plus the
throughput/VRAM rows every long run carries; their pass@k is drawn by the same 256-draw protocol
on the same 200 pinned targets.

WHY ONE MODULE. The rows differ between the stages only in their bounds and in one deliberate
asymmetry: `[S28]` GATES pass@128 against the pilot POC's committed curve (baseline 0.215044 /
C1 0.291383, `doc/pass256-audit.md`) inside a pre-registered reproduction band — that is what a
reproduction control is FOR — while `[S29]`'s pass@k is REQUIRED and REPORT-ONLY, because no
honest prior exists for the first main-tier model that ever read its pointer labels ([S24]'s
no-success-bar design, a third time). Duplicating the emitter per stage is how the two would
drift; the stage-specific facts live in `gates.toml` where they are pre-registered, and this
module just reads them.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from scmd.report.s16 import REPORT_ONLY, _row
from scmd.report.s18 import GATED_VARIANT, KEY_VARIANT, stratum_pass_at_k

#: stage -> the data directory its artifacts land in (`report.cli data-path` resolves these).
LADDER_DIRS: dict[str, str] = {"S28": "s28_v1", "S29": "s29_v1",
                               "S30": "s30_v1", "S31": "s31_v1"}


def ladder_measurements(detail: Mapping[str, Any], gate: Mapping[str, Any],
                        stage: str) -> list[dict[str, Any]]:
    """`(detail, [<stage>.thresholds], stage) -> rows`. Pure; `detail` is `cmd_ladder_gate`'s.

    `detail` carries `run` (`s16.arm_detail` + `loss_start`/`loss_end`/`ptr_gold_mean`/
    `corpus_id`), `gold_control` (the `s16-pass1 --gold-control` payload) and `passk`
    (`{variant: {decl: [verified per draw]}}`). Absent quantities yield no row → INCOMPLETE.
    """
    rows: list[dict[str, Any]] = []
    host = detail.get("host", "?")
    arm = detail.get("run") or {}
    run_id = arm.get("run_id", "?")

    # ── run.epochs_per_day (gated, [S16]'s window rule) ─────────────────────────────────────────
    rate = arm.get("rate")
    if rate and "epochs_per_day" in gate:
        want = float(gate["epochs_per_day"])
        tol = float(gate.get("epochs_per_day_tol_frac", 0.10))
        got = float(rate["epochs_per_day"])
        rows.append(_row(
            "run.epochs_per_day", got, want, f"±{tol:.0%}",
            f"[m] {host} run {run_id}: {rate['n_epochs']} complete epochs in "
            f"{rate['elapsed_s']:.1f} s, epoch 0 dropped — `s16.epoch_rate`, the same window rule "
            f"every run stage uses.",
            abs(got - want) <= want * tol))

    # ── run.peak_vram_gb (gated) ────────────────────────────────────────────────────────────────
    peak = arm.get("peak_vram_gb")
    if peak is not None and "peak_vram_gb_max" in gate:
        want = float(gate["peak_vram_gb_max"])
        rows.append(_row(
            "run.peak_vram_gb", float(peak), want, "<=",
            f"[m] {host} run {run_id}: `torch.cuda.max_memory_allocated` high-water mark over "
            f"{arm.get('n_steps', 0)} logged steps. The pin's basis is in the [{stage}] block — "
            f"a fresh pre-registration, never [S18]'s bar moved after its measurement.",
            float(peak) <= want))

    # ── the pointer rows, [S27]'s semantics at full length ──────────────────────────────────────
    gold = arm.get("ptr_gold_mean")
    if gold is not None and "ptr_gold_lo" in gate:
        lo, hi = float(gate["ptr_gold_lo"]), float(gate["ptr_gold_hi"])
        rows.append(_row(
            "run.ptr_frac_gold", float(gold), f"[{lo:g}, {hi:g}]", "in",
            f"[m] {host} run {run_id}: mean gold-pointer fraction over the whole run, as the loop "
            f"charged it against the model's vocab — banded x[0.2, 5] of the shard's own predicted "
            f"rate, [S27]'s rule at 100-epoch length.",
            lo <= float(gold) <= hi))
    r9 = arm.get("r9") or {}
    pred = r9.get("pred_mean") if r9.get("pred_mean") is not None else r9.get("pred")
    if pred is not None:
        if gold:
            lo, hi = 0.2 * float(gold), 5.0 * float(gold)
            basis = "x[0.2, 5] of the run's own gold rate"
        else:
            lo = float(gate.get("r9_init_ptr_argmax_lo", 2e-4))
            hi = float(gate.get("r9_init_ptr_argmax_hi", 0.30))
            basis = "[S9]'s init band — no gold rate, which is itself the defect"
        rows.append(_row(
            "run.ptr_frac_pred", float(pred), f"[{lo:g}, {hi:g}]", "in",
            f"[m] {host} run {run_id}: mean predicted-pointer fraction (R9). Band: {basis}.",
            lo <= float(pred) <= hi))

    # ── the shard pin ───────────────────────────────────────────────────────────────────────────
    cid = str(arm.get("corpus_id") or "")
    if cid and gate.get("shard_corpus_id"):
        want_cid = str(gate["shard_corpus_id"])
        rows.append(_row(
            "run.corpus_is_pinned", cid[:16], want_cid, "==",
            f"[m] {host} run {run_id}: the store's corpus_id against the stage's pre-registered "
            f"shard.",
            cid.startswith(want_cid)))

    # ── eval.gold_control (gated) ───────────────────────────────────────────────────────────────
    gc = detail.get("gold_control") or {}
    if gc.get("pass_at_1") is not None:
        want = float(gate["gold_control_min"])
        got = float(gc["pass_at_1"])
        rows.append(_row(
            "eval.gold_control", round(got, 6), want, ">=",
            f"[m] {host}: gold proofs decoded through the run's own config and Lean-verified "
            f"({gc.get('n_verified', '?')}/{gc.get('n_candidates', '?')}); harness ceiling 0.915.",
            got >= want))

    # ── shard.sibling_text_identity — [S29] only: the corpus leg's own row (review, 2026-08-17) ─
    sib = detail.get("sibling_identity") or {}
    if stage == "S29" and sib.get("fields_mismatch") is not None:
        want = int(gate.get("sibling_text_mismatch_max", 0))
        got = int(sib["fields_mismatch"])
        rows.append(_row(
            "shard.sibling_text_identity", got, want, "<=",
            f"[m] {sib.get('host', host)}: {sib.get('shard_a')} vs {sib.get('shard_b')} decoded "
            f"field-by-field over {sib.get('n_common_decls')} common decls — "
            f"{sib.get('fields_equal')} byte-equal, {sib.get('fields_prefix')} truncation-prefix "
            f"(ms16k's token budget cuts first, the one legitimate divergence), {got} mismatched. "
            f"Until this row, 'the sibling is the same corpus in another vocabulary' was held only "
            f"by build provenance; `tools/measure/sibling_text_identity.py` is the producer.",
            got <= want))

    # ── pass@k — [S28] gates the reproduction, [S29] records the baseline ───────────────────────
    variants = detail.get("passk") or {}
    conflicts = detail.get("passk_conflicts", 0)
    for variant, per_target in sorted(variants.items()):
        tag = "" if variant == GATED_VARIANT else "_" + (
            "c1" if variant == KEY_VARIANT else variant)
        for k in (1, 32, 128):
            agg = stratum_pass_at_k(per_target, None, k)
            if agg is None:
                continue
            key = f"eval.pass{k}_file{tag}"
            note = (f"[m] {host} run {run_id}: unbiased pass@{k} over {agg['n_targets']} pinned "
                    f"file-split targets, variant `{variant}`, {agg['n_draws_min']}+ per-draw-"
                    f"seeded draws; ever-solved {agg['ever_solved']}. Verdict conflicts: "
                    f"{conflicts}.")
            band_key = f"pass128_{'c1' if variant == KEY_VARIANT else 'baseline'}"
            if k == 128 and stage == "S28" and f"{band_key}_lo" in gate:
                lo, hi = float(gate[f"{band_key}_lo"]), float(gate[f"{band_key}_hi"])
                got = float(agg["pass_at_k"])
                rows.append(_row(
                    key, round(got, 6), f"[{lo:g}, {hi:g}]", "in",
                    note + " GATED: the reproduction band around the s17 POC figure "
                    "(doc/pass256-audit.md) — a control that does not reproduce is a fact about "
                    "the guarded code, and the ladder stops on it.",
                    lo <= got <= hi))
            else:
                rows.append(_row(
                    key, round(float(agg["pass_at_k"]), 6), "—", REPORT_ONLY, note
                    + (" THE 2026-08-09 RANKING KEY (verified pass@32+)."
                       if k == 32 and variant == KEY_VARIANT else "")))
    return rows
