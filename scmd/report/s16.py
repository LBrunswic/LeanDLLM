"""`[S16]`'s five measurements, read out of the metric store a smoke run wrote.

WHY THIS LIVES IN M6. `[S16].module` is `"runs"`, which is a report filename and not a package, so
the code has to live somewhere real. Four of the five rows are queries over `step_metric`, and one
of them — `run.grad_norm_settled` — is *already computed here*, by `StoreView.r8_baseline`, whose
docstring says the chart and the risk row must come from ONE computation. A copy in M5 would be the
third, and M5 may not import M6 anyway: `scmd.report.queries` imports `scmd.train.metrics`, so the
edge already runs M6 -> M5 and the reverse would close a cycle. The fifth row, `run.pass1_nonzero`,
needs a live REPL and a checkpoint and arrives as a file, exactly as `[S12]`'s `train.mfu_reported`
does through `--mfu-from`.

WHAT `epochs_per_day` IS MEASURED OVER, AND WHY NOT SIMPLY total/wall. Two effects would otherwise
be folded into the throughput figure and neither belongs there. `torch.compile` pays its warm-up in
the first steps, and the shipped run configs have it ON; and the last epoch of a run is short — 44
examples of 64 at `corpus_v2` — so its wall time is not an epoch's wall time. So the rate is taken
over COMPLETE epochs only, the first one dropped, and the row's source string names the window it
used. A run too short to have two complete epochs after that drops the row rather than reporting a
number about something else.

EVERY ROW NAMES THE ARM IT DESCRIBES. `[S16]` is "20-epoch pilot smoke, SCMD **and** AR", and
`plan/P8-gate/caveats.md` §3 is explicit that an ablation run on one arm and reported alone "looks
like diligence". The gated rows are the SCMD arm's — they are what `[S16.thresholds]` was pinned
against — and every other arm appears beside them as `report-only`, which is the shape that lets a
reader see a pair rather than infer one.
"""

from __future__ import annotations

from collections import Counter
from typing import Any, Mapping, Sequence

from scmd.report.queries import R9_REL_HI, R9_REL_LO

#: Rows for an arm that is not the gated one are prefixed and never gated. `[S16.thresholds]`
#: pre-registers no bound for them, and inventing one here after the runs exist is the move
#: `plan/P8-gate/caveats.md` refuses.
REPORT_ONLY: str = "report-only"


def _row(key: str, measured: Any, target: Any, tol: Any, source: str,
         ok: bool | None = None) -> dict[str, Any]:
    """The row shape every stage pass produces. `ok=None` is a report-only row, never a silent pass."""
    return {"key": key, "measured": measured, "target": target, "tol": tol, "source": source,
            "verdict": "pass" if (ok is None or ok) else "fail"}


# ══ the four store-derived quantities ════════════════════════════════════════════════════════════
def epoch_rate(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any] | None:
    """`epochs/day` over complete epochs, the first dropped. `None` when there are too few.

    `rows` is `(epoch, n_steps, wall_s_at_epoch_end)` ordered by epoch — what one `GROUP BY epoch`
    produces. A "complete" epoch is one whose step count equals the modal count, which identifies
    the short final epoch without being told the shard size.

    The elapsed time is measured from the END of the epoch before the window to the END of the last
    epoch in it, so it is whole epochs of work and contains no partial one at either edge.
    """
    ordered = sorted(rows, key=lambda r: int(r["epoch"]))
    if len(ordered) < 3:
        return None
    modal = Counter(int(r["n_steps"]) for r in ordered).most_common(1)[0][0]
    # Drop the first epoch (compile warm-up rides in it) and every short epoch (the last one).
    window = [r for r in ordered[1:] if int(r["n_steps"]) == modal]
    if len(window) < 2:
        return None
    first_epoch = int(window[0]["epoch"])
    prior = [r for r in ordered if int(r["epoch"]) == first_epoch - 1]
    if not prior:
        return None
    elapsed = float(window[-1]["wall_s"]) - float(prior[0]["wall_s"])
    if elapsed <= 0:
        return None
    n_epochs = len(window)
    return {
        "epochs_per_day": 86_400.0 * n_epochs / elapsed,
        "n_epochs": n_epochs,
        "elapsed_s": elapsed,
        "first_epoch": first_epoch,
        "last_epoch": int(window[-1]["epoch"]),
        "steps_per_epoch": modal,
        "dropped_short": [int(r["epoch"]) for r in ordered[1:] if int(r["n_steps"]) != modal],
    }


def arm_detail(view: Any, run_id: str) -> dict[str, Any]:
    """Everything `[S16]` reads about one arm, from the store that arm wrote.

    `r8_baseline` is CALLED, not reimplemented — see the module docstring. R9's band is not a
    function to call (`_r9_state` returns a prose state for the risk table, not a verdict), so what
    is shared instead is the pair of constants, `queries.R9_REL_LO/HI`. A green stage row beside a
    firing risk box would be the disagreement this whole module is arranged to prevent.
    """
    out: dict[str, Any] = {"run_id": run_id}
    cur = view.conn.execute(
        "SELECT epoch, COUNT(*) AS n_steps, MAX(wall_s) AS wall_s, MAX(step) AS last_step "
        "FROM step_metric WHERE run_id=? GROUP BY epoch ORDER BY epoch", (run_id,))
    epochs = [dict(r) for r in cur.fetchall()]
    out["n_epochs_seen"] = len(epochs)
    out["n_steps"] = sum(int(r["n_steps"]) for r in epochs)
    out["rate"] = epoch_rate(epochs)

    peak = view.conn.execute(
        "SELECT MAX(vram_peak_gb) FROM step_metric WHERE run_id=?", (run_id,)).fetchone()[0]
    out["peak_vram_gb"] = None if peak is None else float(peak)

    series = view.series_pack(run_id)
    baseline, worst, ratio_max, window = view.r8_baseline(series)
    out["r8"] = {"baseline": baseline, "worst": worst, "ratio_max": ratio_max, "window": window,
                 "ratio": (worst / baseline) if (baseline and worst is not None) else None}
    out["r8_sustained"] = view.r8_sustained(series)
    p, g = series.get("ptr_frac_pred"), series.get("ptr_frac_gold")
    out["r9"] = {"pred": None if p is None else p.last,
                 "gold": None if g is None else g.last,
                 "pred_mean": None if p is None else p.mean,
                 "n_rows": 0 if p is None else p.n_rows}
    return out


# ══ the rows ═════════════════════════════════════════════════════════════════════════════════════
def matched_from_runs(a: Mapping[str, Any], b: Mapping[str, Any]) -> dict[str, Any]:
    """Diff two RUNS on the fields §9's comparison holds equal. `(differences, unchecked)`.

    `matched_pair_diff` takes two `RunSpec`s and there is no `RunSpec` here: `RunRow` stores a
    `config_hash` and not the config, and the checkpoint's `config_resolved` is `TrainConfig`'s, not
    `RunSpec`'s. So this diffs what the runs actually recorded, and — the part that matters — RETURNS
    THE FIELDS IT COULD NOT CHECK rather than quietly reporting a clean diff over a subset.

    `model_tier`, `source`, `shard`, `tokenizer`, `autocast`, `compile_model` and
    `flex_cross_attention` are in `MATCHED_FIELDS` and not in `TrainConfig`; three of them are
    covered indirectly by the store's `corpus_id`, `tokenizer_id` and `shard_manifest_sha`, which are
    diffed here too. The remainder are named in `unchecked` and the row says so.
    """
    from scmd.train.run import MATCHED_FIELDS

    ca, cb = dict(a.get("config_resolved") or {}), dict(b.get("config_resolved") or {})
    ra, rb = dict(a.get("row") or {}), dict(b.get("row") or {})
    diff: dict[str, Any] = {}
    for f in MATCHED_FIELDS:
        if f in ca and f in cb:
            if ca[f] != cb[f]:
                diff[f] = [ca[f], cb[f]]
    for f in ("corpus_id", "tokenizer_id", "shard_manifest_sha"):
        if ra.get(f) is not None and rb.get(f) is not None and ra[f] != rb[f]:
            diff[f] = [ra[f], rb[f]]
    unchecked = sorted(f for f in MATCHED_FIELDS if f not in ca or f not in cb)
    return {"diff": diff, "unchecked": unchecked,
            "checked": sorted(f for f in MATCHED_FIELDS if f in ca and f in cb)}


def s16_measurements(detail: Mapping[str, Any], gate: Mapping[str, Any]) -> list[dict[str, Any]]:
    """`(detail, [S16.thresholds]) -> rows`. Pure, so a test can feed it a synthetic arm.

    A quantity the run did not produce yields NO ROW. `tools/scoreboard.py` then reports the stage
    INCOMPLETE naming the absent key, which is the designed behaviour — a defaulted row would let a
    smoke that measured nothing render green.
    """
    rows: list[dict[str, Any]] = []
    arm = detail.get("scmd") or {}
    run_id = arm.get("run_id", "?")

    # ── run.epochs_per_day ───────────────────────────────────────────────────────────────────────
    rate = arm.get("rate")
    if rate:
        want = float(gate["epochs_per_day"])
        tol = float(gate.get("epochs_per_day_tol_frac", 0.15))
        got = float(rate["epochs_per_day"])
        # TWO-SIDED, deliberately. A run that comes back much FASTER than the pin has had something
        # change that the pin does not describe, and `[S9].impl_default_off_until_measured` exists
        # because exactly that happened when the adopted stack landed: 63.57 against a band built
        # for 42.0. The band is what makes "the model got faster" visible instead of silently fine.
        rows.append(_row(
            "run.epochs_per_day", got, want, f"±{tol:.0%}",
            f"[m] {detail.get('host', '?')} run {run_id}: {rate['n_epochs']} complete epochs "
            f"({rate['first_epoch']}–{rate['last_epoch']}, {rate['steps_per_epoch']} steps each) in "
            f"{rate['elapsed_s']:.1f} s. Epoch 0 dropped (compile warm-up) and short epochs "
            f"{rate['dropped_short'] or 'none'} dropped",
            abs(got - want) <= want * tol))

    # ── run.peak_vram_gb ─────────────────────────────────────────────────────────────────────────
    peak = arm.get("peak_vram_gb")
    if peak is not None:
        want = float(gate["peak_vram_gb_max"])
        rows.append(_row(
            "run.peak_vram_gb", peak, want, "<=",
            f"[m] {detail.get('host', '?')} run {run_id}: `torch.cuda.max_memory_allocated` "
            f"high-water mark over {arm.get('n_steps', 0)} logged steps, never reset — §5.4's peak "
            "is a property of the run and the peak often falls outside a step",
            peak <= want))

    # ── run.grad_norm_settled (R8) ───────────────────────────────────────────────────────────────
    r8 = arm.get("r8") or {}
    if r8.get("ratio") is not None:
        want = float(r8.get("ratio_max") or gate.get("r8_sustained_ratio_max", 5.0))
        window = str(r8.get("window", ""))
        # A run shorter than `grad_norm_settled_by_step` has no post-warm-up window, and
        # `r8_baseline` says so by falling back to the back half. Reporting that under the gate's
        # own key would attach `[S16]`'s meaning to a number that does not have it, so the key is
        # renamed instead — the `dash.render_ms_SMOKE_not_the_gate` precedent.
        short = "back half" in window
        rows.append(_row(
            "run.grad_norm_settled" + ("_SHORT_RUN_not_the_gate" if short else ""),
            r8["ratio"], want, "<=",
            f"[m] {detail.get('host', '?')} run {run_id}: worst bucket maximum "
            f"{r8['worst']:.4f} over the median post-warm-up bucket mean {r8['baseline']:.4f} "
            f"({window}). Computed by `StoreView.r8_baseline`, the same call the grad-norm chart's "
            "band is drawn from",
            None if short else r8["ratio"] <= want))

    # ── run.grad_norm_sustained (R8, REPORT-ONLY — the clause's own quantity) ─────────────────────
    # THE GATED ROW ABOVE IS A PEAK AND `[S16]`'s CLAUSE SAYS "SUSTAINED". `do_not_proceed_if` reads
    # *"R8 fires (SUSTAINED grad norm > 5x the post-warm-up baseline, `r8_sustained_ratio_max`)"*,
    # and `r8_baseline`'s numerator is the worst bucket MAXIMUM — one clipped step sets it. The two
    # have disagreed since before any run existed, so this is a pre-existing mismatch surfaced, not
    # a threshold moved to fit a measurement: the gated row keeps its definition, its bound and its
    # verdict, and this row is report-only and bounds nothing.
    #
    # It is worth reporting because it DISCRIMINATES rather than merely being smaller. Over S16's
    # three arms **[m]**: SCMD @ 3e-4 peak 189.50 / sustained 3.55 / 0 of 547 buckets sustained
    # above 5x, against SCMD @ 6e-4 peak 41943 / sustained 429.31 / **19 of 547**. An arm whose
    # spikes are isolated and clipped reads differently from one that is genuinely unstable, and the
    # isolated-spike arm is the one `configs/pilot40m.toml` runs.
    rs = arm.get("r8_sustained") or {}
    if rs.get("ratio") is not None:
        rows.append(_row(
            "run.grad_norm_sustained_report_only", rs["ratio"], None, "",
            f"[m] {detail.get('host', '?')} run {run_id}: worst bucket MEAN "
            f"{rs['sustained']:.4f} over the median post-warm-up bucket mean {rs['baseline']:.4f} "
            f"({rs['window']}) — {rs['n_sustained']} of {rs['n_buckets']} post-warm-up buckets have "
            f"a mean above {rs['ratio_max']:g}x baseline. This is the quantity `[S16]`'s "
            "`do_not_proceed_if` names; `run.grad_norm_settled` above is a PEAK ratio and is the "
            "gated row. Both from `StoreView.r8_sustained`, which calls `r8_baseline`",
            None))

    # ── run.ptr_frac_pred (R9) ───────────────────────────────────────────────────────────────────
    r9 = arm.get("r9") or {}
    pred, gold = r9.get("pred"), r9.get("gold")
    if pred is not None:
        lo, hi = R9_REL_LO, R9_REL_HI
        if gold:
            rel = pred / gold
            ok = lo <= rel <= hi
            src = (f"[m] {detail.get('host', '?')} run {run_id}: predicted {pred:.6f} against gold "
                   f"{gold:.6f} — {rel:.2f}×. R9's named failures are collapse to ~0 and to ~100%, "
                   f"so the band is a factor of five either side of the arm's own gold rate")
            rows.append(_row("run.ptr_frac_pred", pred, gold, f"×[{lo}, {hi}] of gold", src, ok))
        else:
            # No gold rate to compare against — fall back to `[S9]`'s init band and SAY so, because
            # that band was measured before any training and is a much weaker claim.
            s9lo = float(gate.get("r9_init_ptr_argmax_lo", 2e-4))
            s9hi = float(gate.get("r9_init_ptr_argmax_hi", 0.30))
            rows.append(_row(
                "run.ptr_frac_pred", pred, f"[{s9lo}, {s9hi}]", "in",
                f"[m] {detail.get('host', '?')} run {run_id}: predicted {pred:.6f}; no "
                f"`ptr_frac_gold` in this store, so the comparison is `[S9]`'s INIT-time band and "
                "not the arm's own gold rate", s9lo <= pred <= s9hi))

    # ── run.pass1_nonzero ────────────────────────────────────────────────────────────────────────
    # `[S16].pass1_train_control_report_only`. `pass1_min` conflates "the pipeline is broken" with
    # "a 20-epoch model cannot prove anything yet", and those have opposite remedies. The control
    # runs the SAME probe over targets the model saw ~20 times: non-zero here beside zero on the
    # test side is a generalisation reading; zero on both is a capability reading. Never gated —
    # nothing pre-registered a bound on it, and inventing one now is the move WR-20 refuses.
    ctrl = detail.get("pass1_train_control")
    if ctrl is not None:
        rows.append(_row(
            "run.pass1_nonzero_train_control", float(ctrl["pass_at_1"]), "—", REPORT_ONLY,
            f"[m] {detail.get('host', '?')}: {ctrl['n_verified']}/{ctrl['n_candidates']} verified "
            f"over {ctrl['n_targets']} TRAIN-side `{ctrl.get('split', '?')}` targets — examples the "
            f"model saw ~20 times. Breakdown {ctrl.get('breakdown', {}).get('status', {})}. Read it "
            "beside `run.pass1_nonzero`, never instead of it"))

    p1 = detail.get("pass1")
    if p1 is not None and p1.get("plumbing_check"):
        # `s16-pass1 --plumbing N` runs the whole path on a handful of targets to prove the wiring
        # without spending the REPL budget — and without occupying the card, which would inflate the
        # very epochs `run.epochs_per_day` is measured over. Its output is NOT the measurement, and
        # the refusal is here rather than in the writer because this is where a file becomes a row.
        rows.append(_row(
            "run.pass1_nonzero_PLUMBING_not_the_gate", float(p1["pass_at_1"]), "—", REPORT_ONLY,
            f"a {p1['n_targets']}-target wiring check, not `[S16]`'s {gate.get('pass1_probe_targets')}"
            "-target probe. `run.pass1_nonzero` is absent and the stage is INCOMPLETE until the "
            "real pass runs"))
        p1 = None
    if p1 is not None:
        want = float(gate["pass1_min"])
        got = float(p1["pass_at_1"])
        rows.append(_row(
            "run.pass1_nonzero", got, want, ">",
            f"[m] {detail.get('host', '?')} run {run_id}: {p1['n_verified']} of "
            f"{p1['n_candidates']} sampled proofs verified over {p1['n_targets']} `"
            f"{p1.get('split', '?')}`-split targets at n={p1.get('n_draws', '?')}, Lean "
            f"{p1.get('repl_rev', '?')[:12]}. Any non-zero value proves the pipeline end to end",
            got > want))

    # ── report-only companions ───────────────────────────────────────────────────────────────────
    for tag, label in (("ar", "the matched AR arm"), ("lr6e4", "the peak-LR 6e-4 arm (WR-60)")):
        other = detail.get(tag)
        if not other:
            continue
        o_rate = other.get("rate")
        if o_rate:
            rows.append(_row(
                f"run.{tag}_epochs_per_day", float(o_rate["epochs_per_day"]), "—", REPORT_ONLY,
                f"[m] {label}, run {other['run_id']}: {o_rate['n_epochs']} complete epochs. "
                "Reported beside the gated arm rather than gated itself — `[S16.thresholds]` "
                "pre-registers no bound for it"))
        if other.get("peak_vram_gb") is not None:
            rows.append(_row(
                f"run.{tag}_peak_vram_gb", other["peak_vram_gb"], "—", REPORT_ONLY,
                f"[m] {label}, run {other['run_id']}"))
        o8 = other.get("r8") or {}
        if o8.get("ratio") is not None:
            rows.append(_row(
                f"run.{tag}_grad_norm_settled", o8["ratio"], "—", REPORT_ONLY,
                f"[m] {label}, run {other['run_id']}: R8 read on BOTH arms — "
                "`plan/P8-gate/caveats.md` §3, an ablation run only where it will pass "
                "'looks like diligence'"))
        o9 = other.get("r9") or {}
        if o9.get("pred") is not None:
            rows.append(_row(
                f"run.{tag}_ptr_frac_pred", o9["pred"], o9.get("gold", "—"), REPORT_ONLY,
                f"[m] {label}, run {other['run_id']}: predicted against its own gold rate. The AR "
                "arm scores every position including the `<pad>` tail, so its denominator differs "
                "from the diffusion arm's and the two rates are not comparable across arms"))

    # ── the matched-pair check, which an instruction already asked for ───────────────────────────
    m = detail.get("matched")
    if m is not None:
        diff, unchecked = m["diff"], m["unchecked"]
        rows.append(_row(
            "run.arms_matched_fields_differ", len(diff), 0, "==",
            f"the two runs that ACTUALLY happened, not the two config files — `scmd/train/run.py` "
            f"says 'S16 should call it again' and until this row nothing did. Differs: "
            f"{diff or 'nothing'}. Checked {len(m['checked'])} of "
            f"{len(m['checked']) + len(unchecked)} matched fields; NOT checkable from a run's own "
            f"record: {unchecked or 'none'} — `RunRow` stores a `config_hash` and not the config, "
            "and the checkpoint carries `TrainConfig`'s resolved view rather than `RunSpec`'s",
            len(diff) == 0))

    return rows


__all__ = ["arm_detail", "epoch_rate", "s16_measurements"]
