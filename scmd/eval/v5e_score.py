"""`[S43f]`'s scoring: pass@k on the floor's complement, the paired gains, the bootstrap and D7.

PURE. Everything here is a function of files the draw, the verifier and the floor wrote; nothing
samples, verifies or opens a card, so the decision can be re-derived by anyone from the campaign
directory. `s43f_measurements(detail, gate)` is the emitter; `cmd_v5e_score` (`scmd.eval.cli`)
gathers `detail` and writes `measurements.json`, which `make report STAGE=S43f MODULE=runs
MEASUREMENTS=…` reads.

THE RULE IS THE SIGNED BLOCK'S, TRANSCRIBED (`config/gates.toml` `[S43f]`, signed 2026-10-04):
  gain_c,s(t) = arm c's pass@32 at seed s on target t, minus `none`'s at the same seed, over the
  complement of the ambient floor on the population, from 64 draws each (the unbiased estimator).
  Arm c QUALIFIES iff mean_t gain_c,s(t) > 0 for s = 1 AND s = 2, and the 95% bootstrap interval of
  the two-seed mean gain excludes 0. The interval resamples targets with replacement,
  `decision_resamples` times, with `decision_seed`. D7 = none if no arm qualifies, the qualifying
  arm if one does, and the larger two-seed mean gain if both do (lean_core on an exact tie).
Two readings the block leaves to the implementation, fixed here and nowhere else:
  * the two-seed mean gain of target t is (gain_c,1(t) + gain_c,2(t)) / 2, and the bootstrap
    statistic is its mean over a resample of the complement's targets (one index draw per
    resample, shared by both seeds, so the pairing by target is kept);
  * the interval is the percentile interval, `numpy.quantile` (linear) at (1 − ci)/2 and
    (1 + ci)/2 of the resampled statistics, drawn by `numpy.random.default_rng(decision_seed)`.

AND THE PILOT IS UNREAD — D7 stays `none` — if any validity row fails or is missing. `pass_at_k`
refuses n ≤ k, so a target short of draws is a validity failure and never a quietly dropped term.
An UNVERIFIED candidate (a worker that died at every bisection, or a candidate never answered) and a
candidate that did not DECODE are both failures: `c` counts `accepted` only.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

import numpy as np

from scmd.eval.passk import pass_at_k

ACCEPTED = "accepted"
UNVERIFIED = "unverified"
DECODE_ERROR = "decode_error"
NONE_ARM = "none"
TIE_ARM = "lean_core"          # "lean_core on an exact tie: the smaller core"
K_HEADLINE = 32
REPORT_KS = (1, 32, 128)


class ScoreError(ValueError):
    pass


@dataclass
class Job:
    """One checkpoint's draws, joined to their verdicts: `per_target[key]` is one verdict per draw,
    in draw order."""

    arm: str
    seed: int
    epochs_completed: int | None
    run_epochs: int | None
    identity: str
    population_sha: str
    per_target: dict[str, list[str]] = field(default_factory=dict)
    ablation: str | None = None
    #: The code-tree scorer's inputs (`scmd.eval.tt_score`), all defaulted so `s43f_measurements`,
    #: which reads none of them, is unchanged. `run_tier` is the RUN's tier (the manifest's, which
    #: `v5e-draw` records): `arm` above is the VIEW's D7 core arm and is `none` for X-066, X-067's
    #: flat reading and X-074 alike. `init_seed` is the seed the run's weights were built with, for
    #: the `distinct_init` row. `manifest` is the job's whole manifest (checkpoint, sampler entry,
    #: wall time, `tree_statuses`), and `tree_statuses` the per-draw `tree_status` counts of a tree
    #: job's records (None for a flat job), which the bug-counter row cross-checks against it.
    run_tier: str | None = None
    init_seed: int | None = None
    manifest: dict[str, Any] = field(default_factory=dict)
    tree_statuses: dict[str, int] | None = None

    def nc(self, key: str) -> tuple[int, int]:
        v = self.per_target.get(key, [])
        return len(v), sum(1 for x in v if x == ACCEPTED)


#: the manifest key a TREE job's PRINTED layer carries (`render -> tree_print` filled each `ok`
#: tree's `text`, or its `decode_error`: `render_error:…` / `tree_print_failed:…`)
TEXT_LAYER_KEY = "printed_by"
TREE_SAMPLER = "TreeSampler"


def require_text_layer(manifest: Mapping[str, Any] | None,
                       draws: Sequence[Mapping[str, Any]] = ()) -> None:
    """REFUSE a code-tree draw job that has no rendered text layer. A `TreeSampler` job's raw
    `draws.jsonl` holds trees, not text (`v5e_draw.tree_record`: `text` null by design); scored as
    it stands, EVERY draw reads `decode_error` and the job's pass@k is a confident 0 that measures
    nothing. The job must first go through `render -> tree_print` (its manifest then carries
    `printed_by`). The record half is checked whatever the manifest says: an `ok` tree with neither
    a text nor a `decode_error` was never printed, and is refused too."""
    if (((manifest or {}).get("sampler") or {}).get("class") == TREE_SAMPLER
            and not (manifest or {}).get(TEXT_LAYER_KEY)):
        raise ScoreError("a TreeSampler draw job with no rendered text layer (no "
                         f"{TEXT_LAYER_KEY!r} in its manifest): render and tree_print it first — "
                         "scored raw, every draw would read decode_error")
    for d in draws:
        if d.get("tree_status") == "ok" and d.get("text") is None and d.get("decode_error") is None:
            raise ScoreError(f"tree draw {d.get('target')!r}#{d.get('draw')} is an ok tree with no "
                             "text and no decode_error: it was never rendered and printed")


def join(draws: Sequence[Mapping[str, Any]], verdicts: Mapping[tuple[str, str], str]
         ) -> tuple[dict[str, list[str]], Counter]:
    """Draw records + `(target, proof_sha) -> verdict` -> `key -> [verdict per draw]`, and the
    count of each verdict. A decodable draw with no verdict is UNVERIFIED (never verified is never
    a pass); an undecodable one is `decode_error`. An unprinted code-tree draw is REFUSED
    (`require_text_layer`), never counted as `decode_error`."""
    require_text_layer(None, draws)
    by: dict[str, list[tuple[int, str]]] = {}
    cnt: Counter = Counter()
    for d in draws:
        if d.get("decode_error") is not None or d.get("text") is None:
            v = DECODE_ERROR
        else:
            v = verdicts.get((d["target"], d["proof_sha"]), UNVERIFIED)
        by.setdefault(d["target"], []).append((int(d["draw"]), v))
        cnt[v] += 1
    out = {}
    for k, xs in by.items():
        idx = [i for i, _ in xs]
        if len(set(idx)) != len(idx):
            raise ScoreError(f"target {k!r}: a draw index repeats; two jobs were concatenated")
        out[k] = [v for _, v in sorted(xs)]
    return out, cnt


def pass_table(job: Job, keys: Sequence[str], k: int) -> dict[str, float]:
    """`key -> pass@k` over `keys`. RAISES (through `pass_at_k`) when a target has n ≤ k."""
    out = {}
    for t in keys:
        n, c = job.nc(t)
        out[t] = pass_at_k(n, c, k)
    return out


def mean(xs: Sequence[float]) -> float:
    if not xs:
        raise ScoreError("a mean over zero targets is not a number")
    return float(sum(xs) / len(xs))


def bootstrap_ci(values: Sequence[float], *, resamples: int, seed: int, ci: float) -> tuple[float, float]:
    """The percentile interval of the mean of `values` under resampling with replacement."""
    v = np.asarray(values, dtype=np.float64)
    if v.size == 0:
        raise ScoreError("a bootstrap over zero targets")
    rng = np.random.default_rng(int(seed))
    idx = rng.integers(0, v.size, size=(int(resamples), v.size))
    stats = v[idx].mean(axis=1)
    lo, hi = np.quantile(stats, [(1.0 - ci) / 2.0, (1.0 + ci) / 2.0])
    return float(lo), float(hi)


def decide(gains: Mapping[str, Mapping[int, Mapping[str, float]]], keys: Sequence[str], *,
           seeds: Sequence[int], resamples: int, seed: int, ci: float) -> dict[str, Any]:
    """D7 by the signed rule. `gains[arm][seed][key]` over the complement's `keys`."""
    per_arm: dict[str, Any] = {}
    for arm, by_seed in gains.items():
        if any(s not in by_seed for s in seeds):
            per_arm[arm] = {"qualifies": False, "reason": "a seed is missing"}
            continue
        means = {s: mean([by_seed[s][t] for t in keys]) for s in seeds}
        two = [sum(by_seed[s][t] for s in seeds) / len(seeds) for t in keys]
        lo, hi = bootstrap_ci(two, resamples=resamples, seed=seed, ci=ci)
        positive = all(m > 0 for m in means.values())
        excludes = not (lo <= 0.0 <= hi)
        per_arm[arm] = {"mean_gain": {f"seed{s}": means[s] for s in seeds},
                        "two_seed_mean_gain": mean(two), "ci": [lo, hi],
                        "positive_every_seed": positive, "ci_excludes_0": excludes,
                        "qualifies": bool(positive and excludes)}
    q = [a for a, r in per_arm.items() if r["qualifies"]]
    if not q:
        d7 = NONE_ARM
    elif len(q) == 1:
        d7 = q[0]
    else:
        best = max(per_arm[a]["two_seed_mean_gain"] for a in q)
        top = [a for a in q if per_arm[a]["two_seed_mean_gain"] == best]
        d7 = top[0] if len(top) == 1 else (TIE_ARM if TIE_ARM in top else sorted(top)[0])
    return {"d7": d7, "qualifying": q, "arms": per_arm}


def _row(key: str, measured: Any, target: Any, tol: Any, source: str,
         ok: bool | None = None) -> dict[str, Any]:
    from scmd.report.s16 import _row as row
    return row(key, measured, target, tol, source, ok)


def s43f_measurements(detail: Mapping[str, Any], gate: Mapping[str, Any]) -> list[dict[str, Any]]:
    """`(detail, [S43f.thresholds]) -> rows`. Pure. `detail` carries:
      · `population`  — `{"names": [...], "sha": str, "final": bool}`
      · `floor`       — `{"reachable": [...], "n_unverified": int, "battery": [...]}` or absent
      · `jobs`        — `[Job]`: every checkpoint's joined draws (headline and report-only epochs)
      · `conflicts`   — verdict conflicts over every verdict file read
      · `ptr16`       — `{(arm, seed): pointer_emission(...)}` at the epoch-16 checkpoint
      · `r9`          — `{arm: bool}` R9 at construction, when supplied (not this module's to measure)
      · `continuity`  — the fixture's `heldout600 ∩ test` block
    A quantity the campaign did not produce yields NO ROW (the scoreboard then names it missing)."""
    rows: list[dict[str, Any]] = []
    arms = [str(a) for a in gate["arms"]]
    seeds = [int(s) for s in gate["seeds"]]
    pop = detail.get("population") or {}
    names = list(pop.get("names") or [])
    jobs: list[Job] = list(detail.get("jobs") or [])
    floor = detail.get("floor")
    valid: dict[str, bool] = {}

    epochs_ok = {int(gate["epochs"]), int(gate.get("epochs_fallback", gate["epochs"]))}
    headline: dict[tuple[str, int], Job] = {}
    for j in jobs:
        if j.ablation is None and j.run_epochs in epochs_ok and j.epochs_completed == j.run_epochs:
            if (j.arm, j.seed) in headline:
                raise ScoreError(f"two headline jobs for {j.arm} seed {j.seed}")
            headline[(j.arm, j.seed)] = j
    want = [(a, s) for a in arms for s in seeds]
    have = [p for p in want if p in headline]
    run_epochs = sorted({headline[p].run_epochs for p in have})
    ok = len(have) == len(want) and len(run_epochs) == 1
    valid["runs_complete"] = ok
    rows.append(_row("eval.s43f_runs_complete", len(have), len(want), "==",
                     f"[m] (arm, seed) pairs with draws at their LAST epoch ({sorted(have)}); every "
                     f"run at one epoch count {run_epochs} (100, or the pre-registered fallback, "
                     f"chosen once for all six).", ok))

    hosts = [str(h) for h in (gate.get("draw_hosts") or ())]
    if hosts:
        # AMENDED 2026-10-07 (the maintainer: draws may run on other cards). The decision rule pairs
        # arm c with `none` AT THE SAME SEED, so the unit that must be one card's is a (checkpoint
        # epoch, seed) group: its three arms on one card, every pairing the rule makes card-internal.
        # Different groups may use different cards among `draw_hosts`.
        groups: dict[tuple[Any, int], set[str]] = {}
        for j in jobs:
            groups.setdefault((j.epochs_completed, j.seed), set()).add(j.identity)
        split = {f"epoch{e}.seed{s}": sorted(v) for (e, s), v in sorted(groups.items(), key=str)
                 if len(v) > 1}
        outside = sorted({j.identity for j in jobs if j.identity.split("|")[0] not in hosts})
        worst = max((len(v) for v in groups.values()), default=0)
        ok = bool(jobs) and not split and not outside
        valid["draw_host"] = ok
        rows.append(_row("eval.s43f_draw_host", worst if ok else {"split": split, "outside": outside},
                         1, "== 1 distinct per (epoch, seed)",
                         f"[m] host|device|card per (checkpoint epoch, seed) group ({len(jobs)} jobs, "
                         f"{len(groups)} groups), each on one of {hosts}. GAP-M7-008: an identical "
                         f"checkpoint flipped 11 of 200 targets across machines, so every paired "
                         f"comparison the decision rule makes is drawn on ONE card.", ok))
    else:
        idents = sorted({j.identity for j in jobs})
        ok = len(idents) == 1
        valid["draw_host"] = ok
        rows.append(_row("eval.s43f_draw_host", idents[0] if ok else idents, 1, "== 1 distinct",
                         f"[m] host|device|card of every draw job ({len(jobs)} jobs). GAP-M7-008: an "
                         f"identical checkpoint flipped 11 of 200 targets across machines, so every "
                         f"draw of every arm is ONE card's.", ok))

    want_sha = str(gate.get("test1000_population_sha") or "")
    shas = sorted({j.population_sha for j in jobs} | ({pop.get("sha")} if pop.get("sha") else set()))
    ok = bool(want_sha) and shas == [want_sha] and bool(pop.get("final"))
    valid["population_sha"] = ok
    rows.append(_row("eval.s43f_population_sha", shas[0] if len(shas) == 1 else shas,
                     want_sha or "(not yet committed)", "==",
                     f"[m] the population's names sha (fixture final = {pop.get('final')}), and the sha "
                     f"each draw job recorded. The committed `test1000_population_sha` is the "
                     f"population; a draw over any other is a different measurement.", ok))

    floor_hit = set((floor or {}).get("reachable") or [])
    comp = [t for t in names if t not in floor_hit]
    draws_min = int(gate["draws_min"])
    counts = [len(j.per_target.get(t, [])) for j in headline.values() for t in comp]
    if counts:
        worst = min(counts)
        ok = worst >= draws_min
        valid["draws_min"] = ok
        rows.append(_row("eval.s43f_draws_min", worst, draws_min, ">=",
                         f"[m] fewest draws any scored complement target carries in any headline "
                         f"job. `pass_at_k` REFUSES n <= k, so a short job is a validity failure "
                         f"and never a dropped term.", ok))
    else:
        valid["draws_min"] = False

    vc: Counter = Counter()
    for j in headline.values():
        for t in names:
            vc.update(j.per_target.get(t, []))
    total = sum(vc.values())
    if total:
        frac = vc[UNVERIFIED] / total
        ok = frac <= float(gate["unverified_frac_max"])
        valid["unverified_frac"] = ok
        rows.append(_row("eval.s43f_unverified_frac", round(frac, 6), float(gate["unverified_frac_max"]),
                         "<=", f"[m] unverified headline candidates over all {total} "
                               f"({dict(sorted(vc.items()))}); each counted a FAILURE in pass@k.", ok))
    else:
        valid["unverified_frac"] = False

    if "conflicts" in detail:
        conf = int(detail["conflicts"])
        ok = conf <= int(gate["verdict_conflicts_max"])
        valid["verdict_conflicts"] = ok
        rows.append(_row("eval.s43f_verdict_conflicts", conf, int(gate["verdict_conflicts_max"]), "<=",
                         "[m] (target, proof sha) keys two verdict files answer differently. "
                         "Verification is the deterministic half and must be a function.", ok))
    else:
        valid["verdict_conflicts"] = False

    r9 = detail.get("r9") or {}
    for a in arms:
        valid[f"r9.{a}"] = bool(r9.get(a, False))
        # The R9 input is EMITTED as a row when given (post-mortem 2026-10-12 §2.4: it used to be
        # validity input only, so `eval.<stage>_r9_in_band.<arm>` had no producer). Not given, no row:
        # the scoreboard names it missing and the validity map already reads it as failed.
        if a in r9:
            rows.append(_row(f"eval.s43f_r9_in_band.{a}", bool(r9[a]), True, "==",
                             f"[m] R9 at construction for arm {a}, as the --r9 file states it (mass and "
                             f"argmax rate inside [S9.thresholds]'s band at the arm's own V_out).",
                             bool(r9[a])))

    # ── the stop clause at epoch 16 (a review trigger) ──────────────────────────────────────────
    ptr = detail.get("ptr16") or {}
    pmin = float(gate["pointer_emission_ratio_epoch16_min"])
    for (a, s), p in sorted(ptr.items()):
        r = p.get("ratio")
        rows.append(_row(f"eval.s43f_pointer_emission_ratio_epoch16.{a}.seed{s}",
                         None if r is None else round(float(r), 6), pmin, ">=",
                         f"[m] epoch-16 EMA: predicted pointer share {p.get('pred_share')} over gold "
                         f"pointer share {p.get('gold_share')} on {p.get('n_real_masked')} masked REAL "
                         f"proof positions of {p.get('n_rows')} held-out rows. Below the bound the "
                         f"arms STOP and return to the maintainer (a review trigger).",
                         r is not None and float(r) >= pmin))

    # ── the floor and the headline on its complement ────────────────────────────────────────────
    if floor is not None and names:
        f = len(floor_hit & set(names)) / len(names)
        rows.append(_row("eval.ambient_floor_v5e_test1000", round(f, 6), None, "report-only",
                         f"[m] {len(floor_hit & set(names))} of {len(names)} targets closed by the "
                         f"zero-parameter battery ({len(floor.get('battery') or [])} tactics, "
                         f"GAP-M7-007), kernel mode; {floor.get('n_unverified', 0)} battery checks "
                         f"unverified. The complement is the other {len(comp)}."))

    tables: dict[tuple[str, int], dict[str, float]] = {}
    for (a, s), j in sorted(headline.items()):
        if not comp or any(len(j.per_target.get(t, [])) <= K_HEADLINE for t in comp):
            continue
        tab = pass_table(j, comp, K_HEADLINE)
        tables[(a, s)] = tab
        rows.append(_row(f"eval.pass32_v5e_complement.{a}.seed{s}", round(mean(list(tab.values())), 6),
                         None, "report-only",
                         f"[m] pass@32 (Codex's unbiased estimator) over the {len(comp)} complement "
                         f"targets, EMA weights, epoch {j.epochs_completed}, "
                         f"{sum(1 for t in comp if j.nc(t)[1])} ever solved."))

    # ── the decision ────────────────────────────────────────────────────────────────────────────
    gains: dict[str, dict[int, dict[str, float]]] = {}
    for a in arms:
        if a == NONE_ARM:
            continue
        for s in seeds:
            if (a, s) in tables and (NONE_ARM, s) in tables:
                g = {t: tables[(a, s)][t] - tables[(NONE_ARM, s)][t] for t in comp}
                gains.setdefault(a, {})[s] = g
                rows.append(_row(f"eval.s43f_paired_gain.{a}.seed{s}", round(mean(list(g.values())), 6),
                                 0.0, "> (decision input)",
                                 f"[m] mean over the {len(comp)} complement targets of pass@32({a}) − "
                                 f"pass@32(none), seed {s}, paired by target."))
    dec = None
    if gains:
        dec = decide(gains, comp, seeds=seeds, resamples=int(gate["decision_resamples"]),
                     seed=int(gate["decision_seed"]), ci=float(gate["decision_ci"]))
        for a, r in dec["arms"].items():
            if "ci" in r:
                rows.append(_row(f"eval.s43f_paired_gain_ci95.{a}", [round(x, 6) for x in r["ci"]],
                                 "excludes 0", "decision input",
                                 f"[m] {gate['decision_resamples']} resamples of the complement's targets "
                                 f"(seed {gate['decision_seed']}), percentile interval of the two-seed mean "
                                 f"gain {r['two_seed_mean_gain']:.6f}; qualifies = {r['qualifies']}."))
            # Per-arm qualification, emitted on its own ([S43h] asks one question per arm; [S43f]
            # folds them into one D7 pick below, which is unchanged).
            rows.append(_row(f"eval.s43f_qualifies.{a}", bool(r["qualifies"]), True, "decision",
                             f"[m] the signed rule for arm {a} against none: gain > 0 at every seed AND "
                             f"the {gate['decision_ci']} bootstrap interval of the two-seed mean excludes "
                             f"0 — {r.get('reason') or 'computed'}; qualifies = {r['qualifies']}.",
                             True))
    unread = sorted(k for k, v in valid.items() if not v)
    if dec is not None or unread:
        d7 = NONE_ARM if (unread or dec is None) else dec["d7"]
        why = (f"UNREAD — validity not met: {unread}; D7 stays `none` by the signed rule" if unread
               else f"qualifying arms {dec['qualifying']}")
        rows.append(_row("eval.s43f_d7", d7, "none | lean_core | top100", "decision",
                         f"[m] D7 by [S43f]'s signed rule: {why}."))

    # ── report-only ─────────────────────────────────────────────────────────────────────────────
    for ep_key, ep in (("eval.s43f_pass32_epoch16", 16), ("eval.s43f_pass32_epoch50", 50)):
        got = {}
        for j in jobs:
            if j.ablation is None and j.epochs_completed == ep and comp and \
                    all(len(j.per_target.get(t, [])) > K_HEADLINE for t in comp):
                got[f"{j.arm}.seed{j.seed}"] = round(mean(list(pass_table(j, comp, K_HEADLINE).values())), 6)
        if got:
            rows.append(_row(ep_key, got, None, "report-only",
                             f"[m] pass@32 on the complement at the epoch-{ep} checkpoint, per arm and "
                             f"seed (EMA)."))
    for kk, key in ((1, "eval.s43f_pass1"), (128, "eval.s43f_pass128")):
        got = {}
        for (a, s), j in sorted(headline.items()):
            if comp and all(len(j.per_target.get(t, [])) > kk for t in comp):
                got[f"{a}.seed{s}"] = round(mean(list(pass_table(j, comp, kk).values())), 6)
        if got:
            rows.append(_row(key, got, None, "report-only",
                             f"[m] pass@{kk} on the complement at the last epoch, per arm and seed."))
        elif kk > K_HEADLINE and headline:
            print(f"NOT MEASURED: {key} — pass@{kk} needs more than {kk} draws per target; the "
                  f"headline jobs carry {min(counts) if counts else 0}")
    cont = detail.get("continuity")
    if cont:
        rows.append(_row("eval.s43f_heldout600_continuity",
                         {k: cont.get(k) for k in ("n_heldout600", "in_view", "test_side",
                                                   "train_side", "not_in_view", "in_test1000")},
                         None, "report-only",
                         "[m] where the frozen heldout600 lands in this view (the fixture's "
                         "continuity block); not gated, by the signed block."))
    return rows


__all__ = ["ACCEPTED", "DECODE_ERROR", "Job", "K_HEADLINE", "NONE_ARM", "REPORT_KS", "ScoreError",
           "TEXT_LAYER_KEY", "TIE_ARM", "TREE_SAMPLER", "UNVERIFIED", "bootstrap_ci", "decide", "join",
           "mean", "pass_table", "require_text_layer", "s43f_measurements"]
