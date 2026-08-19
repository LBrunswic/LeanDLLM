"""`[S18]`'s four measurements — main-150M's two run-shape rows and its two eval rows — plus the
report-only companions the evaluation campaign produced beside them.

WHY THIS LIVES IN M6, LIKE `s16.py`. `[S18].module` is `"runs"`, a report filename and not a
package. The two run-shape rows are the same store queries `[S16]` reads (`epoch_rate`, the VRAM
high-water mark) and are taken from `s16.arm_detail` rather than re-implemented; the two eval rows
arrive as FILES from a campaign that ran through `tools/measure/` (`sampler_screen`, `verify_pool`,
`score_passk`), exactly as `[S12]`'s `train.mfu_reported` and `[S16]`'s `run.pass1_nonzero` do —
so this module never samples, never verifies and never opens the card.

WHAT `eval.pass1_file` IS, STATED ONCE. `[S18]` pre-registers the KEY and no sampler variant, and
`[S18.thresholds]` carries no bound for it (the only eval figure there is the LeanHammer 43.0%
calibration line, "never a pass/fail"). So the row is REQUIRED — the stage is INCOMPLETE without
it — and REPORT-ONLY in verdict, and what it measures is the project's pre-registered probe
sampler: `baseline` (`ConfidenceSampler(SamplerConfig(steps=32))`, T = 0.7 — the `PROBE`
protocol every committed pass@1 in this project used), estimated with the Codex unbiased pass@1
over ALL of the campaign's per-draw-seeded draws rather than four of them. The C1 variant and
pass@32 — the ranking key of the 2026-08-09 decision — sit beside it as report-only rows, never
in its place: `[S18]` was written when pass@1 was the headline and the row keeps the name it was
given.

THE VRAM ROW SHIPS RED, BY DECISION. GAP-RUNS-015 (`reports/gaps/S18.json`, maintainer
2026-08-12): the pin derives a training peak from a bench that never allocates optimizer state,
the run exceeded it at step 2, and the threshold is not moved after the measurement it governs.
This emitter judges the run by the bar it was given and lets the row fail.

WHAT THE STRATA ARE. `tests/fixtures/ambient_baseline.json` names the 53 of the 200 pinned targets
that a ZERO-PARAMETER policy (one tactic word) closes — GAP-M7-007. Every aggregate pass@k is read
against that floor, and the pre-registered ranking key
(`tests/fixtures/main150m_eval_prereg.json`) is C1 pass@32 on the OTHER 147, where a model's own
contribution lives. The strata are computed here from the verdict shards, not from the scorer's
aggregate, because `score_passk` keeps no per-target detail.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

from scmd.eval.passk import pass_at_k
from scmd.report.s16 import REPORT_ONLY, _row

#: The pre-registered probe sampler — the one every committed pass@1 in this project was drawn
#: with (`PROBE`: `ConfidenceSampler(SamplerConfig(steps=32))`, T = 0.7). `[S18]` names no
#: variant, so the gated key reads THIS one, and the file's docstring says why.
GATED_VARIANT: str = "baseline"

#: THE STAGE-SPECIFIC HALF OF THE TWO GATED ROWS' PROVENANCE. `s18_measurements` is otherwise
#: stage-agnostic — it takes a `gate` mapping and judges against whatever bars it holds — but the
#: `source` sentence of a `[m]` row must name the derivation its bar actually came from, and those
#: differ between the two stages that share this emitter. `[S18]` pins main-150M on corpus_v2;
#: `[S22]` pins pilot-40M on corpus_v3, whose epoch is 15.6% bigger. Quoting S18's derivation on an
#: S22 row would be a provenance claim about a run that did not happen.
#:
#: TWO ENTRIES, EACH QUOTING ITS OWN `config/gates.toml` BLOCK. The NUMBERS are never here — they
#: are read from `gate` — so this table cannot drift into a second source of truth for a threshold;
#: only the sentence that says where a threshold came from lives here.
_PIN_PROVENANCE: dict[str, dict[str, str]] = {
    "S18": {
        "epoch": "The pin is [d] from S9's 161.995 ms over the 168,807-row hold-out",
        "vram": "The bar is the bench figure (12.609, forward+backward only) x 1.10; a training "
                "step also holds Adam's two moments and the EMA shadow (~1.74 GB at 145.35M "
                "params), which the bench never allocates. GAP-RUNS-015 (reports/gaps/S18.json): "
                "the threshold is NOT moved after the run and this row ships RED — the derivation "
                "is owed to the NEXT pin, not this one",
    },
    "S22": {
        "epoch": "The pin is [d] from S9's 225.533 ms over corpus_v3's 195,151-row three-way "
                 "train-side intersection (was 72.62 over corpus_v2's 168,807) — the model is not "
                 "slower, the epoch is 15.6% bigger",
        "vram": "The bar is [S16]'s micro-16 measurement (10.485) x 1.10, UNCHANGED from the "
                "corpus_v2 pin and that is the claim rather than an omission: peak VRAM is a "
                "function of the geometry and the micro-batch split, and corpus_v3 is 33.5% more "
                "EXAMPLES at identical Lt/Ly/Lp/k_max. If this run measures above the bar, the "
                "assumption is what failed and this row is where it shows",
    },
}
#: The 2026-08-09 decision's ranking variant, reported beside the gated one.
KEY_VARIANT: str = "C1_quota_over_eligible"


# ══ verdict shards -> per-target counts -> pass@k ═══════════════════════════════════════════════
def verdict_counts(paths: Iterable[Path | str]) -> tuple[dict[str, dict[str, list[bool]]], dict[str, int]]:
    """`variant -> decl -> [verified per draw]`, deduplicated on `(variant, decl, draw)`.

    The same join `tools/measure/score_passk.py` performs, re-stated here because `scmd/` does not
    import from `tools/`. A DISAGREEMENT between two verdicts for one key is counted per variant and
    returned rather than resolved: Lean answering differently for the same candidate is a fact about
    the toolchain, not something an emitter averages away.
    """
    seen: dict[tuple[str, str, int], bool] = {}
    conflicts: dict[str, int] = {}
    for p in paths:
        for ln in Path(p).read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            k = (str(r.get("variant", "?")), str(r["decl"]), int(r["draw"]))
            v = bool(r.get("verified", False))
            if k in seen and seen[k] != v:
                conflicts[k[0]] = conflicts.get(k[0], 0) + 1
            seen[k] = v
    out: dict[str, dict[str, list[bool]]] = {}
    for (variant, decl, _draw), v in sorted(seen.items(), key=lambda kv: kv[0]):
        out.setdefault(variant, {}).setdefault(decl, []).append(v)
    return out, conflicts


def stratum_pass_at_k(per_target: Mapping[str, Sequence[bool]], decls: Iterable[str] | None,
                      k: int) -> dict[str, Any] | None:
    """Mean unbiased pass@k over the targets in `decls` (all of them when `decls` is None).

    Returns `None` when no target has more than `k` draws — the estimator refuses `n <= k` and so
    does this, rather than falling back to the naive form under the same name.
    """
    names = list(per_target) if decls is None else [d for d in decls if d in per_target]
    vals: list[float] = []
    for d in names:
        v = per_target[d]
        n, c = len(v), sum(1 for x in v if x)
        if n > k:
            vals.append(pass_at_k(n, c, k))
    if not vals:
        return None
    return {"pass_at_k": sum(vals) / len(vals), "k": k, "n_targets": len(vals),
            "ever_solved": sum(1 for d in names if any(per_target[d])),
            "n_draws_min": min(len(per_target[d]) for d in names)}


# ══ the rows ═════════════════════════════════════════════════════════════════════════════════════
def _pin(stage: str, which: str) -> str:
    """The provenance sentence, or a refusal to invent one. An unknown stage is a caller bug and a
    silently generic sentence would put an unsourced `[m]` claim in a committed report."""
    try:
        return _PIN_PROVENANCE[stage][which]
    except KeyError:
        raise ValueError(f"no {which} pin provenance for stage {stage!r}; "
                         f"known: {sorted(_PIN_PROVENANCE)}") from None


def s18_measurements(detail: Mapping[str, Any], gate: Mapping[str, Any], *,
                     stage: str = "S18") -> list[dict[str, Any]]:
    """`(detail, [<stage>.thresholds]) -> rows`. Pure, so a test can feed it a synthetic campaign.

    `stage` selects ONLY the provenance sentence of the two gated rows (`_PIN_PROVENANCE`); every
    number is read from `gate`. `[S22]` reuses this emitter wholesale because it asks the same four
    questions of a different run — `[S22].required_measurements` is a subset of what this produces,
    and building a second emitter for the same keys is how two stages come to disagree about what
    `eval.pass32_file` means.

    A quantity the campaign did not produce yields NO ROW: `tools/scoreboard.py` then reports the
    stage INCOMPLETE naming the absent key. `detail` carries:
      · `scmd`      — `s16.arm_detail(view, run_id)` for the main-150M run (rate, peak VRAM, ...)
      · `passk`     — `{split: {variant: {decl: [verified per draw]}}}` from the verdict shards,
                      plus `passk_conflicts`, `passk_files`
      · `strata`    — `{"reachable": [...53 names...], "source": ...}` from the ambient fixture
      · `pilot`     — the committed pilot p256 curve (`tests/fixtures/scmd_passk256.json`), for the
                      "beside" column; report-only, never a target
      · `heldout`   — the terminal / best held-out loss from `tools/measure/heldout_loss.py`
      · `gold_control` — the `s16-pass1 --gold-control` payload under this run's config
    """
    rows: list[dict[str, Any]] = []
    host = detail.get("host", "?")
    arm = detail.get("scmd") or {}
    run_id = arm.get("run_id", "?")

    # ── run.epochs_per_day (gated, two-sided ±10%) ───────────────────────────────────────────────
    rate = arm.get("rate")
    if rate:
        want = float(gate["epochs_per_day"])
        tol = float(gate.get("epochs_per_day_tol_frac", 0.10))
        got = float(rate["epochs_per_day"])
        rows.append(_row(
            "run.epochs_per_day", got, want, f"±{tol:.0%}",
            f"[m] {host} run {run_id}: {rate['n_epochs']} complete epochs "
            f"({rate['first_epoch']}-{rate['last_epoch']}, {rate['steps_per_epoch']} steps each) in "
            f"{rate['elapsed_s']:.1f} s. Epoch 0 dropped (compile warm-up) and short epochs "
            f"{rate['dropped_short'] or 'none'} dropped — `s16.epoch_rate`, the same window rule "
            f"[S16] used. {_pin(stage, 'epoch')}",
            abs(got - want) <= want * tol))

    # ── run.peak_vram_gb (gated, and it FAILS by decision — GAP-RUNS-015) ────────────────────────
    peak = arm.get("peak_vram_gb")
    if peak is not None:
        want = float(gate["peak_vram_gb_max"])
        rows.append(_row(
            "run.peak_vram_gb", peak, want, "<=",
            f"[m] {host} run {run_id}: `torch.cuda.max_memory_allocated` high-water mark over "
            f"{arm.get('n_steps', 0)} logged steps. "
            f"{_pin(stage, 'vram')}",
            peak <= want))

    # ── run.ptr_frac_{pred,gold} (REPORT-ONLY — the rows that would have caught GAP-RUNS-016) ────
    # `[S18]` pre-registers neither, and `[S16]` gated `run.ptr_frac_pred` against the arm's own gold
    # rate. They are reported here because on `s18-main150m` the gold rate is 0.0: the run read
    # every `16384 + slot` pointer label as a vocabulary token (ms32k tier over an ms16k shard,
    # GAP-RUNS-016), and the number that says so was in the store from step 1. Report-only, no bound.
    r9 = arm.get("r9") or {}
    if r9.get("gold") is not None or r9.get("pred") is not None:
        gold, pred = r9.get("gold"), r9.get("pred")
        blind = gold is not None and float(gold) == 0.0
        rows.append(_row(
            "run.ptr_frac_gold_report_only", None if gold is None else float(gold), "—", REPORT_ONLY,
            f"[m] {host} run {run_id}: fraction of scored positions whose GOLD label is a pointer, "
            f"as the training loop counted them against the MODEL's vocab_size (`_pointer_counts`). "
            + ("ZERO: the run never recognised a pointer label — GAP-RUNS-016 (reports/gaps/"
               "S18.json): the MAIN tier's vocab_size 32,768 read corpus_v2's `16384 + slot` "
               "labels as ordinary tokens for the whole run. The pilot arm's rate is 0.0059."
               if blind else "The pilot arm's rate is 0.0059 (S16/S17).")))
        rows.append(_row(
            "run.ptr_frac_pred_report_only", None if pred is None else float(pred), "—", REPORT_ONLY,
            f"[m] {host} run {run_id}: fraction of scored positions whose argmax is a pointer "
            f"(R9). `[S16]` gated this row against x[0.2, 5] of the arm's gold rate and, with no gold "
            f"rate, against `[S9]`'s init band [2e-4, 0.30]"
            + (f" — {float(pred):.2e} sits BELOW that band, which is the reading a gated row would "
               f"have given at step 1." if pred is not None and float(pred) < 2e-4 else ".")))

    # ── eval.pass1_file / eval.pass1_novel_premises (REQUIRED keys, no pre-registered bound) ─────
    passk = detail.get("passk") or {}
    strata = detail.get("strata") or {}
    reachable = list(strata.get("reachable") or [])
    pilot = detail.get("pilot") or {}
    conflicts = detail.get("passk_conflicts") or {}
    for split, key in (("file", "eval.pass1_file"), ("novel_premises", "eval.pass1_novel_premises")):
        variants = passk.get(split) or {}
        base = variants.get(GATED_VARIANT)
        if not base:
            continue
        p1 = stratum_pass_at_k(base, None, 1)
        if p1 is None:
            continue
        n_draws = min(len(v) for v in base.values())
        pilot_note = ""
        pv = ((pilot.get(split) or {}).get(GATED_VARIANT) or {})
        if pv.get("pass_at_1") is not None:
            pilot_note = (f" Beside it, the pilot-40M SCMD arm on the same targets: "
                          f"{pv['pass_at_1']:.6f} ({pv.get('provenance', 'committed fixture')}).")
        rows.append(_row(
            key, round(p1["pass_at_k"], 6), "—", REPORT_ONLY,
            f"[m] {host} run {run_id}: unbiased pass@1 over {p1['n_targets']} `{split}`-split "
            f"held-out targets x {n_draws} per-draw-seeded draws of the pre-registered probe sampler "
            f"(`{GATED_VARIANT}`: ConfidenceSampler 32 steps, T 0.7 — the `PROBE` protocol every "
            f"committed pass@1 used), Lean-verified through `verify_pool` (8 workers); "
            f"{p1['ever_solved']} targets ever solved. REQUIRED by [S18] and REPORT-ONLY in verdict: "
            f"[S18.thresholds] pre-registers no bound for it and this emitter invents none. "
            f"Verdict conflicts: {conflicts.get(GATED_VARIANT, 0)}.{pilot_note}"))

        # ── companions on the same split ────────────────────────────────────────────────────────
        for variant, per_target in sorted(variants.items()):
            tag = "" if variant == GATED_VARIANT else "_" + ("c1" if variant == KEY_VARIANT else variant)
            for k in (8, 32):
                agg = stratum_pass_at_k(per_target, None, k)
                if agg is None:
                    continue
                pk = ((pilot.get(split) or {}).get(variant) or {}).get(f"pass_at_{k}")
                beside = f" Pilot-40M SCMD, same targets: {pk:.6f}." if pk is not None else ""
                rows.append(_row(
                    f"eval.pass{k}_{split}{tag}", round(agg["pass_at_k"], 6), "—", REPORT_ONLY,
                    f"[m] {host} run {run_id}: unbiased pass@{k} over {agg['n_targets']} targets, "
                    f"variant `{variant}`, {agg['n_draws_min']}+ draws each; ever-solved "
                    f"{agg['ever_solved']}.{beside}"
                    + (" THE 2026-08-09 RANKING KEY (verified pass@32+), reported beside "
                       "[S18]'s pass@1 and never in its place." if k == 32 and variant == KEY_VARIANT
                       else "")))
            if split == "file" and reachable:
                comp = [d for d in per_target if d not in set(reachable)]
                for name, decls, label in (
                        ("complement", comp, "the 147 targets no constant tactic reaches"),
                        ("reachable", reachable, "the 53 GAP-M7-007 targets `by aesop`/`simp`/… close")):
                    s32 = stratum_pass_at_k(per_target, decls, 32)
                    if s32 is None:
                        continue
                    pk = (((pilot.get("file_strata") or {}).get(variant) or {}).get(name) or {}
                          ).get("pass_at_32")
                    beside = f" Pilot-40M SCMD, same stratum: {pk:.6f}." if pk is not None else ""
                    rows.append(_row(
                        f"eval.pass32_file_{name}{tag}", round(s32["pass_at_k"], 6), "—",
                        REPORT_ONLY,
                        f"[m] {host} run {run_id}: unbiased pass@32 over {s32['n_targets']} of "
                        f"{label} (tests/fixtures/ambient_baseline.json), variant `{variant}`; "
                        f"ever-solved {s32['ever_solved']}.{beside}"
                        + (" THE PRE-REGISTERED PRIMARY KEY (tests/fixtures/"
                           "main150m_eval_prereg.json): where a model's own contribution lives."
                           if name == "complement" and variant == KEY_VARIANT else "")))

    # ── the calibration line, with both of §9's qualifications attached ─────────────────────────
    cal = gate.get("leanhammer_calibration")
    if cal is not None and passk.get("file"):
        rows.append(_row(
            "eval.leanhammer_calibration_report_only", float(cal), "—", REPORT_ONLY,
            "LeanHammer given ground-truth premises (zhu2025premise) — CALIBRATION ONLY, never a "
            "pass/fail, and it travels with §9's two qualifications: it is a reported UPPER BOUND "
            "rather than a realised score (realised 33.3% / 37.3%), and its premise sets are "
            "kernel-level while SCMD's are source-level (R7: a `simp` proof naming zero premises "
            "consumes 16 constants). A pass@1 beside 43.0% without both sentences is a comparison "
            "the evidence does not support (plan/P9-main/objective.md)"))

    # ── held-out loss, terminal and best (report-only; the pre-registration's P1 tie-break) ──────
    ho = detail.get("heldout") or {}
    if ho.get("terminal") is not None:
        t = ho["terminal"]
        b = ho.get("best") or {}
        pilot_ho = ho.get("pilot_terminal_union")
        rows.append(_row(
            "run.heldout_loss_union_terminal", round(float(t["union"]), 6), "—", REPORT_ONLY,
            f"[m] {host} run {run_id}: held-out masked-diffusion NELBO at step {t['step']} over "
            f"{t.get('n_rows', '?')} held-out rows (file {t.get('file', float('nan')):.5f} / "
            f"novel_premises {t.get('novel_premises', float('nan')):.5f} / temporal "
            f"{t.get('temporal', float('nan')):.5f}), `tools/measure/heldout_loss.py --draws 2 "
            f"--micro-batch 16`, the estimator doc/heldout-curves.md used for the pilot"
            + (f". Best retained checkpoint: step {b['step']} at {float(b['union']):.6f} over "
               f"{ho.get('n_checkpoints', '?')} checkpoints" if b else "")
            + (f". Pilot-40M SCMD terminal, same tool: {float(pilot_ho):.6f}"
               if pilot_ho is not None else "")))

    # ── the instrument control ──────────────────────────────────────────────────────────────────
    gc = detail.get("gold_control")
    if gc is not None:
        rows.append(_row(
            "eval.gold_control_pass1_report_only", float(gc["pass_at_1"]), "—", REPORT_ONLY,
            f"[m] {host}: `s16-pass1 --gold-control` under configs/main150m.toml — the gold proof "
            f"substituted for the sampler's output through the identical path, "
            f"{gc.get('n_verified', '?')}/{gc.get('n_candidates', '?')} verified over "
            f"{gc.get('n_targets', '?')} targets. Anything below 1.000000 is a harness defect and "
            f"every pass@k above is unreadable until it is explained (the pre-registration's first "
            f"falsification clause)"))
    return rows
