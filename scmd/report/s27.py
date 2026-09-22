"""`[S27]`'s rows — the GAP-RUNS-016 correction ladder's first rung, a real-shard smoke PAIR.

WHY A PAIR, AND WHY THESE ROWS. `s18-main150m` trained 263,800 steps with `ptr_frac_gold = 0.0`
because nothing between the config and the loss ever compared the run's vocabulary to the shard's
(GAP-RUNS-016, `reports/gaps/S18.json`). The correction is a ladder — smoke → pilot → main, on
corpus_v2 and corpus_v3 — and this stage is its first rung: **200k examples seen (`--steps 3125`
at effective batch 64) at BOTH tiers**, the pilot on `corpus_v2` (ms16k — the pairing that was
always healthy, run as the control) and the main tier on `corpus_v2_ms32k` (the per-tier
re-encode the maintainer chose on 2026-08-16, §8.1's pairing made real). The rows are exactly the
instruments whose absence let the defect run: the GOLD pointer rate each run actually trained
against, the PREDICTED pointer rate against its own gold (R9, `[S16]`'s band semantics), the
gold-control decode (the instrument that caught the defect, 12 minutes into the first eval), a
loss-fell check, and verified pass@k on the 200 pinned targets as the rung's baseline record.

WHY THE GOLD BANDS ARE PER-SIDE NUMBERS RATHER THAN ONE CONSTANT. The gold rate is a property of
the SHARD: measured from the arrays before any run existed (pointer ids over `n_examples x Ly`),
corpus_v2 predicts 0.00623 (the pilot pair then logged 0.005900/0.005897 over their whole runs)
and corpus_v2_ms32k predicts 0.005769. Each side is gated x[0.2, 5] of its own shard's predicted
rate — the same relative band `[S16]` used for R9 — so a run that reads its labels lands mid-band
and a pointer-blind run reads 0.0, outside any positive band, at the first logged step.

THIS MODULE IS M6 AND NEVER SAMPLES, NEVER VERIFIES, NEVER OPENS THE CARD — run-shape rows come
from the store through `s16.arm_detail` plus two direct queries (loss windows, provenance), eval
rows arrive as files from `tools/measure/` (`sampler_screen` → `verify_pool`) and from
`s16-pass1 --gold-control`, exactly as `[S16]`/`[S18]` take theirs.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from scmd.report.s16 import REPORT_ONLY, _row
from scmd.report.s18 import GATED_VARIANT, KEY_VARIANT, stratum_pass_at_k

#: The two rungs this stage runs, in the order they gate: the control first.
SIDES: tuple[str, ...] = ("pilot", "main")

S27_DIR = "s27_v1"


def _passk_rows(rows: list[dict[str, Any]], side: str, detail: Mapping[str, Any],
                gate: Mapping[str, Any], host: str, run_id: str) -> None:
    """pass@{1,32,128} over the 200 pinned file-split targets, REPORT-ONLY — the rung's baseline
    record, not its bar. `[S27.thresholds]` pre-registers `draws = 256` (the Codex estimator
    refuses `n <= k`, so 128 draws could never carry an unbiased pass@128) and no success bound:
    `[S24]`'s precedent — a smoke checkpoint's pass@k is the measured starting point of the climb,
    whichever value it lands, and what would void it is a protocol change after seeing it."""
    variants = (detail.get("passk") or {}).get(side) or {}
    conflicts = (detail.get("passk_conflicts") or {}).get(side, 0)
    # ── the protocol attestation the pass@k rows were missing (review, 2026-08-17): draws and
    # target count are PINNED in [S27.thresholds] and until this row nothing consumed them — a
    # screen accidentally run at 64 draws would have emitted clean-looking report-only rows. Added
    # before either side's verdicts existed; the running queue's argv already fixes both values,
    # so the row attests rather than steers.
    base = variants.get(GATED_VARIANT)
    if base:
        want_t, want_d = int(gate["smoke_targets"]), int(gate["draws"])
        got_t = len(base)
        got_d = min(len(v) for v in base.values())
        rows.append(_row(
            f"eval.screen_protocol_{side}", f"{got_t}x{got_d}", f"{want_t}x{want_d}", "==",
            f"[m] {host} run {run_id}: targets x min-draws in the gated variant's verdict shards, "
            f"against the pre-registered protocol. A smaller screen is an incomplete rung, not a "
            f"smaller measurement.",
            got_t == want_t and got_d >= want_d))
    for variant, per_target in sorted(variants.items()):
        tag = "" if variant == GATED_VARIANT else "_" + (
            "c1" if variant == KEY_VARIANT else variant)
        for k in (1, 32, 128):
            agg = stratum_pass_at_k(per_target, None, k)
            if agg is None:
                continue
            rows.append(_row(
                f"eval.pass{k}_file_{side}{tag}", round(agg["pass_at_k"], 6), "—", REPORT_ONLY,
                f"[m] {host} run {run_id}: unbiased pass@{k} over {agg['n_targets']} pinned "
                f"file-split targets, variant `{variant}`, {agg['n_draws_min']}+ per-draw-seeded "
                f"draws; ever-solved {agg['ever_solved']}. Verdict conflicts (side): {conflicts}. "
                f"REPORT-ONLY: the rung's baseline record after ~1.2 epochs — the go/no-go reads "
                f"the pointer and gold-control rows, not this one."))


def s27_measurements(detail: Mapping[str, Any], gate: Mapping[str, Any]) -> list[dict[str, Any]]:
    """`(detail, [S27.thresholds]) -> rows`. Pure, so a test can feed it a synthetic pair.

    `detail` carries, per side in `SIDES`:
      · `<side>`              — `s16.arm_detail(view, run_id)` plus `loss_start`, `loss_end`
                                (mean loss over the first/last `loss_window_steps` logged steps),
                                `ptr_gold_mean`, `corpus_id`, `tokenizer_id` (from the run row)
      · `gold_control.<side>` — the `s16-pass1 --gold-control` payload under that side's config
      · `passk.<side>`        — `{variant: {decl: [verified per draw]}}` from the verdict shards
    A quantity a side did not produce yields NO ROW and the stage renders INCOMPLETE naming it.
    """
    rows: list[dict[str, Any]] = []
    host = detail.get("host", "?")
    for side in SIDES:
        arm = detail.get(side) or {}
        run_id = arm.get("run_id", "?")
        if not arm:
            continue

        # ── protocol: the run IS the pre-registered smoke, on the pre-registered shard ──────────
        n_steps = arm.get("n_steps")
        if n_steps is not None:
            want_steps = int(gate["smoke_steps"])
            rows.append(_row(
                f"run.smoke_steps_{side}", int(n_steps), want_steps, "==",
                f"[m] {host} run {run_id}: logged optimizer steps. 3,125 x 64 = 200,000 examples "
                f"seen — the maintainer's 2026-08-16 rung size. More steps is a different rung; "
                f"fewer is an incomplete one.",
                int(n_steps) == want_steps))
        cid = str(arm.get("corpus_id") or "")
        want_cid = str(gate[f"{side}_shard_corpus_id"])
        if cid:
            # Hoisted out of the f-string, and that is not a style choice: a NEWLINE INSIDE a
            # replacement field is PEP 701, i.e. Python 3.12+, while `pyproject.toml` declares
            # `requires-python = ">=3.11"`. This was the only file in the tree that broke that
            # contract — found 2026-09-21 when the laptop's 3.11 interpreter could not import the
            # module at all, which took `tests/unit/test_report_s27.py` down at COLLECTION and so
            # stopped the whole suite rather than failing one test. The string it builds is
            # unchanged.
            which = ("corpus_v2, the healthy control pairing" if side == "pilot"
                     else "corpus_v2_ms32k — a main run whose corpus_id is "
                          "9831f3a0... is the defect re-run")
            rows.append(_row(
                f"run.corpus_is_pinned_{side}", cid[:16], want_cid, "==",
                f"[m] {host} run {run_id}: the store's `corpus_id` against the pre-registered "
                f"shard for this side ({which}).",
                cid.startswith(want_cid)))

        # ── run.ptr_frac_gold_<side> — GATED x[0.2, 5] of the SHARD's own predicted rate ────────
        gold = arm.get("ptr_gold_mean")
        if gold is not None:
            lo = float(gate[f"ptr_gold_lo_{side}"])
            hi = float(gate[f"ptr_gold_hi_{side}"])
            rows.append(_row(
                f"run.ptr_frac_gold_{side}", float(gold), f"[{lo:g}, {hi:g}]", "in",
                f"[m] {host} run {run_id}: mean fraction of scored positions whose GOLD label is a "
                f"pointer, as `_pointer_counts` charged them against the MODEL's vocab — the "
                f"number that read 0.0 on every one of s18-main150m's 263,800 steps. Band is "
                f"x[0.2, 5] of the shard's own predicted rate (pointer ids / n_examples x Ly, "
                f"measured from the arrays before any run).",
                lo <= float(gold) <= hi))

        # ── run.ptr_frac_pred_<side> — GATED, [S16]'s R9 semantics ──────────────────────────────
        r9 = arm.get("r9") or {}
        pred = r9.get("pred_mean") if r9.get("pred_mean") is not None else r9.get("pred")
        if pred is not None:
            if gold:
                lo, hi = 0.2 * float(gold), 5.0 * float(gold)
                basis = "x[0.2, 5] of the run's own gold rate ([S16]'s band)"
            else:
                lo = float(gate.get("r9_init_ptr_argmax_lo", 2e-4))
                hi = float(gate.get("r9_init_ptr_argmax_hi", 0.30))
                basis = "[S9]'s init band — no gold rate, which is itself the defect"
            rows.append(_row(
                f"run.ptr_frac_pred_{side}", float(pred), f"[{lo:g}, {hi:g}]", "in",
                f"[m] {host} run {run_id}: mean fraction of scored positions whose argmax is a "
                f"pointer (R9). Band: {basis}. s18-main150m read 2e-5 — below every band it could "
                f"have been given.",
                lo <= float(pred) <= hi))

        # ── run.smoke_loss_ratio_<side> — GATED: the loss must actually fall ────────────────────
        ls, le = arm.get("loss_start"), arm.get("loss_end")
        if ls and le is not None:
            want = float(gate["loss_end_over_start_max"])
            got = float(le) / float(ls)
            rows.append(_row(
                f"run.smoke_loss_ratio_{side}", round(got, 6), want, "<=",
                f"[m] {host} run {run_id}: mean loss over the last {int(gate['loss_window_steps'])} "
                f"logged steps ({float(le):.5f}) over the first window ({float(ls):.5f}) — "
                f"[S16]'s loss-decreasing clause at smoke scale. A coherent model of the WRONG "
                f"task also passes this (s18's loss fell to 0.08 while pointer-blind), which is "
                f"why this row never stands alone.",
                got <= want))

        # ── eval.gold_control_<side> — GATED: the instrument that caught GAP-RUNS-016 ───────────
        gc = (detail.get("gold_control") or {}).get(side) or {}
        if gc.get("pass_at_1") is not None:
            want = float(gate["gold_control_min"])
            got = float(gc["pass_at_1"])
            rows.append(_row(
                f"eval.gold_control_{side}", round(got, 6), want, ">=",
                f"[m] {host}: `s16-pass1 --gold-control` under this side's own config — the gold "
                f"proofs decoded through the run's tokenizer and verified in Lean "
                f"({gc.get('n_verified', '?')}/{gc.get('n_candidates', '?')}). The harness ceiling "
                f"is 0.915 (S16); s18's mis-paired decode read 0.30, twelve minutes into its first "
                f"eval. Below the bar, the checkpoint's ids do not mean what the eval thinks.",
                got >= want))

        # ── pass@k baseline record ──────────────────────────────────────────────────────────────
        _passk_rows(rows, side, detail, gate, host, run_id)
    return rows
