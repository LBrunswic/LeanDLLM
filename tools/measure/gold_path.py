"""P(the sampler emits the gold proof | temperature), exactly, from ONE gold-forced rollout.

NOT A GATED MEASUREMENT. It produces no `measurements.json` and satisfies no `required_measurement`.
It exists because `[S16]`'s pass@1 probe returned 0/800 on a checkpoint that reproduces gold proof
CONTENT token-for-token on 5 of 64 candidates, and "did the model learn anything?" is a question
about the decoder, not about the verifier.

WHY A ROLLOUT ANSWERS A QUESTION ABOUT A DISTRIBUTION
────────────────────────────────────────────────────
The obvious estimator is a sum over reachable mask states of P(reach it) x P(right token there),
made tractable by importance sampling. Reading the sampler collapses most of that sum, because of
one line — `sample.py:281`:

    pad_pred = masked & (greedy == cfg.pad_id)

`greedy` is the ARGMAX (`sample.py:264`), so it is a deterministic function of `y`; and
`_topk_mask` ends `& torch.isfinite(scores)` (`sample.py:618`), so a position held at `-inf` can
never be taken however large the quota grows. The set of positions ELIGIBLE to be committed at a
step is therefore `masked & ~pad_pred` — a function of the state alone, with no dependence on the
temperature or on what any draw happened to return.

Two consequences, and the whole tool rests on them:

  1. WHERE THE QUOTA DOES NOT BIND (`#eligible <= quota`), `take` IS the eligible set, whatever the
     confidence ordering does. The gold-consistent trajectory is then UNIQUE — `y0` is all-`<mask>`,
     which fixes `take_1`, and gold-consistency fixes `y1`, by induction — so

         log P(G; T) = SUM over taken positions of log_softmax(L_i / T)[gold_i]

     is exact rather than a bound. Any trajectory that commits a non-gold token can never reach gold,
     because the process is absorbing (`sample.py:310`, and `carry_over_unmask` collapses the
     distribution itself).
  2. The eligible set does not move with `T`, so the LOGITS ALONG THE ROLLOUT SERVE EVERY `T`. One
     sweep of at most `steps + 1` decodes per target gives the entire curve, and pass@k at every k
     comes from `1 - (1-p)^k` without drawing k samples. That is the point: pass@1e6 is readable
     from 33 forward passes.

THE QUOTA IS NOT ASSUMED NOT TO BIND — IT IS RECORDED
────────────────────────────────────────────────────
`_quota` (`sample.py:206`) is the gap to a linear schedule, so it starts at `n0/steps` = 12 and runs
away as the eligible count stays small (by step 10 it is ~100). Non-binding is expected to be the
common case, but expectation is not evidence: every step carries `determined` in the output, and the
`exactness` block totals it. Build the Poisson-binomial correction if and only if that number says
to — S16's own pre-flight lesson, where a prescribed prefetcher turned out to be one line.

TWO BRANCHES, TWO DIFFERENT FACTORS, AND GETTING THIS WRONG INVENTS A CURVE
──────────────────────────────────────────────────────────────────────────
`sample.py:307` — `commit = torch.where(rankable.unsqueeze(1), pred, greedy)`. On a row that still
has something rankable the commit is the tempered DRAW, so the factor is `softmax(L/T)[gold]`. On a
row whose every remaining position predicts `<pad>` the commit is the ARGMAX, so the factor is the
INDICATOR `1{argmax == gold}` and carries no temperature at all. Applying the tempered factor there
manufactures a temperature dependence where the code has none, and misses the real one (which is in
WHICH positions get taken). The post-loop fill at `sample.py:329-333` is the same indicator.

So a target can be UNREACHABLE at every temperature — when a gold CONTENT position is committed at
`greedy = <pad>`. `pad_confidence.json` measures the argmax as `<pad>` at 0.573 of masked content
positions from the all-masked state, so this is not a corner case, and `blocked_at` names the
`(step, position)` where it happens. Without that column the curve is a flat zero with no story.

WHAT THIS IS A LOWER BOUND ON
─────────────────────────────
    P(G)  <=  P(render-exact)  <=  P(verified)   <- what R4 actually gates on

and neither inequality is tight. `render_proof` drops `<pad>` WHEREVER it appears (`render.py:60`)
and the corpus writes no `<eos>`, so every pad-interleaved placement of the same content renders
identically; and any proof Lean accepts counts, gold or not. A NON-ZERO curve therefore answers
"did the model learn anything" affirmatively. A ZERO curve does not answer it negatively.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import statistics
import sys
import time
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.common.paths import load_host_config          # noqa: E402
from scmd.common.schemas import MASK_ID, PAD_ID          # noqa: E402

#: The grid. Dense below 1.0 because that is where a proof-shaped distribution lives, and `0.01`
#: stands in for greedy: `log_softmax(L/T)[gold] -> 0` iff gold is the argmax as `T -> 0`, so the
#: first column IS the `T = 0` indicator and validates the whole tool against `sample()`.
#: It runs ABOVE 1.0 deliberately. The shipped 0.7 sharpens the model's own distribution toward its
#: argmax, and gold is frequently not the argmax (measured `gold_rank` of 143, 46, 15 at real
#: positions), so sharpening can only cost P(gold). Capping the grid at 1.0 would find the optimum
#: at its own boundary and report it as a maximum.
DEFAULT_TEMPS = (0.01, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0,
                 1.1, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0)

#: pass@k is read off the same p. `[S17]` draws 64, so 64 is the operational column; the rest say
#: how far a GRPO-style search would have to go.
DEFAULT_KS = (1, 4, 8, 32, 64, 256, 1024, 10_000, 1_000_000)


def gold_length(row: Any) -> int:
    """Content tokens before the `<pad>` tail. The corpus carries no `<eos>`, so PAD is the mark."""
    nz = (row != PAD_ID).nonzero()
    return 0 if nz.numel() == 0 else int(nz[-1].item()) + 1


def pass_at_k(p: float, k: int) -> float:
    """`1 - (1-p)^k`, computed so it does not round to 0 when `p` is 1e-12 and `k` is 1e6."""
    if p <= 0.0:
        return 0.0
    if p >= 1.0:
        return 1.0
    return -math.expm1(k * math.log1p(-p))


#: The knobs this replay MODELS. Everything else on `SamplerConfig` changes the kernel below in a
#: way this file does not implement, and a `P(gold | T)` computed under a rule the sampler is not
#: running is worse than no curve at all — it is exact, plausible, and about a different program.
#:
#: DECISIONS FOR THE KNOBS ADDED SINCE (each one the guard in `test_measure_gold_path.py` forced):
#:   * `early_exit` (X-064) — MODELLED, AS A NO-OP. `SamplerConfig.early_exit` is an exact
#:     shortcut: the decoded text and the generator state are those of the full loop, which is the
#:     loop `rollout` replays. At `temperature > 0` it needs `max_take_per_step == 1`, which is
#:     unmodelled and refused here by name anyway.
#:   * `compact` (X-064) — MODELLED, AS A NO-OP. It skips the decoder on rows that are done and
#:     leaves every other row's step (draw shape, generator use, loop length) as it was: the draws
#:     "are samples of the same per-row process either way" (its docstring), and a per-row
#:     probability is what this replay computes. Its `temperature > 0` regime is refused through
#:     `max_take_per_step`, as above.
#:   * `shared_memory` (X-064) — MODELLED, AS A NO-OP. The same decoder FUNCTION through a
#:     different kernel schedule (not bitwise, measured before use): the distribution `rollout`
#:     prices is the same; only floating-point rounding differs, as it would across cards.
#:   * `ptr_first`, `ptr_temperature`, `ptr_slots_min` (WP-J, X-087 (iv)) — UNMODELLED, REFUSED.
#:     The first re-orders `take` by the choice's class, the second changes the draw distribution
#:     on the pointer block (so the temperature grid no longer describes it), the third restricts
#:     both the draw and the take while a row is short of pointers. Each changes the per-row
#:     distribution, so a curve under one would be a curve for a sampler nobody runs.
_MODELLED: Final[frozenset[str]] = frozenset({"steps", "exclude_pad_from_ranking", "temperature",
                                              "pad_id", "mask_id", "pad_logit_bias",
                                              "early_exit", "compact", "shared_memory"})


def _supported(cfg) -> None:
    """Refuse a config whose rule this replay does not implement. THE THIRD FORK PROBLEM.

    `sample()` is one implementation of the step kernel and `rollout` below is a second — a
    deliberate one, because the exactness argument in this module's docstring needs the eligible set
    and the commit rule spelled out rather than called. `tools/measure/demask_fix_probe.py` was a
    third, and it went stale silently: two of its four "variants" had become the shipped baseline
    underneath it, and nothing failed.

    That is the failure this guard prevents. `pad_draw_policy`, `top_p`/`top_k`, `schedule_domain`,
    `max_take_per_step`, `conf_threshold` and `guidance_scale` each change which positions are taken
    or what is committed there, and none of them is implemented below. A `P(gold | T)` curve emitted
    under one of them would be a curve for a sampler nobody runs.

    `pad_logit_bias` IS modelled, because it acts before the softmax and therefore just moves the
    logits this replay already reads — which is also why it is the one F3 lever this tool can price.
    """
    from scmd.model.sample import SamplerConfig

    default = SamplerConfig()
    unmodelled = sorted(
        f.name for f in dataclasses.fields(cfg)
        if f.name not in _MODELLED and getattr(cfg, f.name) != getattr(default, f.name))
    if unmodelled:
        raise SystemExit(
            f"gold_path replays the SHIPPED step kernel and does not implement {unmodelled}. "
            "Its exactness claim is that `take` is a function of the state alone; these knobs "
            "change `take` or the commit rule, so the curve would be exact about a sampler nobody "
            "runs. Extend `rollout` and `_MODELLED` together, or measure this variant with "
            "`tools/measure/sampler_screen.py` instead.")


def rollout(model, batch, gold, *, sampler, temps, vocab_size, device):
    """Replay `ConfidenceSampler`'s step kernel, committing GOLD instead of the draw.

    `_quota` and `_topk_mask` are CALLED, not reimplemented: `argsort`'s tie-break is unspecified
    and fp32 `conf` saturates at exactly 1.0 for any runner-up below 2^-24, so a second
    implementation of the selection would be biased in a way no test would catch.

    `_supported` is called first: this replay is a SECOND implementation of the commit rule, and a
    second implementation that silently stops matching the first is how a prototype goes stale.
    """
    import torch

    from scmd.model.heads import carry_over_unmask
    from scmd.model.objective import encode_batch
    from scmd.model.sample import _bias_pad, _topk_mask

    cfg = sampler.cfg
    _supported(cfg)
    B, ly = gold.shape
    nT = len(temps)

    enc = encode_batch(model, batch)
    y = torch.full_like(gold, cfg.mask_id)
    masked = y == cfg.mask_id
    n0 = masked.sum(dim=1)

    logp = [[0.0] * nT for _ in range(B)]
    blocked: list[dict | None] = [None] * B
    positions: list[list[dict]] = [[] for _ in range(B)]
    n_committed = [0] * B
    n_determined = [0] * B
    n_invariant = [0] * B
    n_ordered = [0] * B
    n_ordered_rankable = [0] * B

    step = 0
    with torch.no_grad():
        while bool(masked.any()) and step < cfg.steps:
            step += 1
            joint = model.decode(enc, y)
            constrained = carry_over_unmask(joint, y, mask_id=cfg.mask_id)
            #: fp32 for the ORDERING, because fp32 is the tensor `_topk_mask` sees (`sample.py:259`).
            #: The pad bias goes on FIRST and on the same tensor `_score` reads, because it acts
            #: before the softmax in `sample()` too — it moves `greedy`, and `greedy` is what R10
            #: excludes on and what the fallback commits. Applying it only to the ordering would
            #: price a lever that changed the eligible set but not the committed token, which is
            #: neither of the two things it does.
            constrained = _bias_pad(constrained.float(), masked, cfg.pad_logit_bias,
                                    pad_id=cfg.pad_id) if cfg.pad_logit_bias else constrained
            probs = torch.softmax(constrained.float(), dim=-1)
            conf_max, greedy = probs.max(dim=-1)

            pad_pred = masked & (greedy == cfg.pad_id)
            rank = conf_max.masked_fill(~masked, float("-inf"))
            if cfg.exclude_pad_from_ranking:
                rank = rank.masked_fill(pad_pred, float("-inf"))
            rankable = torch.isfinite(rank).any(dim=1)
            rank = torch.where(rankable.unsqueeze(1), rank,
                               conf_max.masked_fill(~masked, float("-inf")))

            remaining = masked.sum(dim=1)
            quota = sampler._quota(remaining, n0, step)          # verbatim
            if step == cfg.steps:
                quota = remaining
            n_finite = torch.isfinite(rank).sum(dim=1)
            #: THE EXACTNESS CONDITION, in two forms, because one of them is much weaker than the
            #: other and the weak one covers the whole `<pad>` tail.
            #:
            #: `determined` — the take set is the finite set whatever the ordering does, so
            #: `conf_max` standing in for the tempered `conf` selects the same positions and is not
            #: an approximation at all.
            #:
            #: `gold_invariant` — a FALLBACK row (nothing rankable) commits the ARGMAX at whatever
            #: it takes (`sample.py:307`). If every position still masked on that row has
            #: `argmax == gold`, then every ordering commits gold and the step's factor is exactly
            #: 1 however the tie fell. This is the normal state of the `<pad>` tail, and scoring it
            #: as "ordered" would report a run as approximate on the 300-odd positions where the
            #: sampler is in fact deterministic.
            n_bad = (masked & (greedy != gold)).sum(dim=1)
            determined = (n_finite <= quota)
            gold_invariant = (~rankable) & (n_bad == 0)
            take = _topk_mask(rank, quota)                       # verbatim

            _score(constrained, take, gold, greedy, rankable, step, temps,
                   logp, blocked, positions, n_committed, vocab_size, torch)
            for b in range(B):
                if not bool(take[b].any()):
                    continue
                if bool(determined[b]):
                    n_determined[b] += 1
                elif bool(gold_invariant[b]):
                    n_invariant[b] += 1
                else:
                    n_ordered[b] += 1
                    if bool(rankable[b]):
                        n_ordered_rankable[b] += 1

            y = torch.where(take, gold, y)                       # GOLD, not `commit`
            masked = masked & ~take

        if bool(masked.any()):
            #: The normal termination path, not an edge case: the `<pad>`-argmax tail is never
            #: `isfinite` in the ranking, so it survives the loop and is argmax-filled here.
            joint = model.decode(enc, y)
            constrained = carry_over_unmask(joint, y, mask_id=cfg.mask_id)
            greedy = constrained.argmax(dim=-1)
            fill = masked.clone()
            _score(constrained, fill, gold, greedy,
                   torch.zeros(B, dtype=torch.bool, device=gold.device),
                   step + 1, temps, logp, blocked, positions, n_committed, vocab_size, torch)
            #: The post-loop fill takes EVERY remaining position at its argmax, so there is no
            #: ordering left to be uncertain about — it is determined by construction.
            for b in range(B):
                if bool(fill[b].any()):
                    n_determined[b] += 1
            y = torch.where(masked, gold, y)
            masked = masked & ~fill

    return {"logp": logp, "blocked": blocked, "positions": positions,
            "n_committed": n_committed, "n_determined": n_determined, "n_invariant": n_invariant,
            "n_ordered": n_ordered, "n_ordered_rankable": n_ordered_rankable,
            "steps_taken": step}


def _score(constrained, take, gold, greedy, rankable, step, temps,
           logp, blocked, positions, n_committed, vocab_size, torch):
    """Add each taken position's factor. Tempered on a rankable row, an INDICATOR otherwise."""
    idx = take.nonzero(as_tuple=False)
    if idx.numel() == 0:
        return
    b_i, p_i = idx[:, 0], idx[:, 1]
    g_ids = gold[b_i, p_i]
    a_ids = greedy[b_i, p_i]
    is_tempered = rankable[b_i]

    #: The two branches are scored SEPARATELY, and not only for tidiness. The argmax branch takes
    #: the whole `<pad>` tail in one go — ~5,900 rows at a chunk of 16 — and its factor is a free
    #: indicator. Running the fp64 log-softmax over those rows as well would spend 780 MB and
    #: eighteen passes over 16,448 logits to compute numbers nothing reads.
    tmp_sel = is_tempered.nonzero(as_tuple=True)[0]
    arg_sel = (~is_tempered).nonzero(as_tuple=True)[0]

    def _rec(r_local, branch, rank_v, lp_unt, lp_vec):
        b = int(b_i[r_local])
        pos = int(p_i[r_local])
        gid = int(g_ids[r_local])
        rec = {"step": step, "pos": pos, "gold_id": gid, "argmax_id": int(a_ids[r_local]),
               "branch": branch, "gold_rank": rank_v, "gold_logprob": lp_unt, "logp": lp_vec,
               "cls": ("pointer" if gid >= vocab_size else
                       "pad" if gid == PAD_ID else "vocab")}
        n_committed[b] += 1
        #: Every tempered position is kept — they ARE the probability. Of the argmax positions only
        #: the DISAGREEING ones are, because the agreeing ones are the `<pad>` tail contributing a
        #: factor of exactly 1, and 200 targets x ~330 of them is 15 MB of JSON saying nothing.
        if branch == "tempered" or rec["argmax_id"] != gid:
            positions[b].append(rec)
        return b, pos, gid, rec

    if tmp_sel.numel():
        sel = tmp_sel
        #: fp64 log-space: `softmax(L/T)[gold]` underflows to exactly 0 in fp32 once
        #: `(L_gold - L_max)/T < -103`, which at `T = 0.1` is a logit gap of 11 — routine here.
        rows = constrained[b_i[sel], p_i[sel]].double()
        gsel = g_ids[sel].unsqueeze(-1)
        lp_unt = torch.log_softmax(rows, dim=-1).gather(-1, gsel).squeeze(-1)
        g_rank = (rows > rows.gather(-1, gsel)).sum(dim=-1)
        per_T = [torch.log_softmax(rows / float(T), dim=-1).gather(-1, gsel).squeeze(-1)
                 for T in temps]
        for k in range(sel.numel()):
            vals = [float(per_T[t][k]) for t in range(len(temps))]
            b, _, _, _ = _rec(int(sel[k]), "tempered", int(g_rank[k]), float(lp_unt[k]), vals)
            for t, v in enumerate(vals):
                logp[b][t] += v

    if arg_sel.numel():
        hit = (a_ids[arg_sel] == g_ids[arg_sel])
        for k in range(arg_sel.numel()):
            r_local = int(arg_sel[k])
            b, pos, gid, rec = _rec(r_local, "argmax", -1, 0.0, None)
            if not bool(hit[k]):
                for t in range(len(temps)):
                    logp[b][t] = float("-inf")
                if blocked[b] is None:
                    blocked[b] = {"step": step, "pos": pos, "gold_id": gid,
                                  "argmax_id": int(a_ids[r_local]), "cls": rec["cls"],
                                  "reason": "argmax-commit disagrees with gold"}


def _validation(rows: list[dict], temps) -> dict:
    """`P(G) -> 1` as `T -> 0` iff greedy emits gold. Cross-tabulate the two and report the cells.

    A disagreement in either direction is a defect in the ESTIMATOR, not a finding about the model:
    the rollout claims to model `ConfidenceSampler`, and at `temperature = 0` there is no draw for
    it to be approximately right about.
    """
    got = [r for r in rows if "greedy" in r]
    #: the coldest column stands in for the limit; `exp(-1e-3)` is 0.999, so a hit is unambiguous.
    pred = [r["logp"][0] > math.log(0.5) for r in got]
    obs = [r["greedy"]["token_exact"] for r in got]
    cells = {"both": 0, "predicted_only": 0, "observed_only": 0, "neither": 0}
    for p_, o_ in zip(pred, obs):
        cells["both" if (p_ and o_) else "predicted_only" if p_ else
              "observed_only" if o_ else "neither"] += 1
    return {
        "n": len(got), "coldest_T": temps[0],
        "cells": cells,
        "agrees": cells["predicted_only"] == 0 and cells["observed_only"] == 0,
        "greedy_token_exact_frac": sum(obs) / max(len(got), 1),
        "greedy_render_exact_frac": sum(r["greedy"]["render_exact"] for r in got)
        / max(len(got), 1),
        #: render-exact minus token-exact IS the fiber `render_proof`'s `<pad>` dropping opens up.
        "fiber_gap": (sum(r["greedy"]["render_exact"] for r in got) - sum(obs)) / max(len(got), 1),
    }


def main() -> int:
    import torch

    from scmd.data.splits import load_assignment
    from scmd.eval.harness import TargetSpec, render_candidate
    from scmd.eval.smoke import load_eval_model, probe_targets
    from scmd.model.sample import ConfidenceSampler, SamplerConfig
    from scmd.tok.hf import LeanTokenizer
    from scmd.train.run import RunSpec, ShardSource

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run", default="s16-scmd-lr3e4")
    ap.add_argument("--config", default="configs/pilot40m.toml")
    ap.add_argument("--n", type=int, default=64)
    ap.add_argument("--split", default="file")
    ap.add_argument("--side", default="test", choices=("test", "train"))
    ap.add_argument("--names-from", default="",
                    help="pin the draw to a committed artifact's `targets` (e.g. pass1.json)")
    ap.add_argument("--max-gold-len", type=int, default=0,
                    help="0 = no filter. A length filter makes the number easier and less honest")
    ap.add_argument("--steps", type=int, default=32)
    ap.add_argument("--temps", default=",".join(str(t) for t in DEFAULT_TEMPS))
    ap.add_argument("--chunk", type=int, default=8)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--force-local-gpu", action="store_true")
    ap.add_argument("--validate", action="store_true",
                    help="also run the SHIPPED sampler at T=0 and compare. `P(G) -> 1` as `T -> 0` "
                         "iff greedy emits gold, so this is a free end-to-end check of the whole "
                         "estimator against the code it claims to model")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    cfg = load_host_config()
    if args.device.startswith("cuda") and not cfg.is_gpu_host() and not args.force_local_gpu:
        raise SystemExit(
            f"refusing --device {args.device} on host {cfg.name!r}: role {cfg.role!r} is not a "
            f"GPU host.\n"
            f"  --device cpu       runs here, slower, and cannot cook the machine\n"
            f"  --force-local-gpu  if you mean it")

    temps = tuple(float(t) for t in args.temps.split(",") if t.strip())
    spec = RunSpec.load(Path(args.config))
    src = ShardSource.from_host(cfg, spec, device=args.device)
    ds, reader = src.base.epoch(0), src.base.reader
    assignment = load_assignment(cfg.shard_root / spec.shard)
    tok = LeanTokenizer.from_artifact(spec.tokenizer)
    V = tok.vocab_size

    names = None
    if args.names_from:
        payload = json.loads(Path(args.names_from).read_text(encoding="utf-8"))
        names = list(payload["targets"]) if isinstance(payload, dict) else list(payload)
    rows = probe_targets(reader.decls, assignment, split=args.split, n=args.n,
                         seed=spec.seed, side=args.side, names_from=names)
    if args.max_gold_len:
        rows = [i for i in rows if 0 < len(ds[i].proof) <= args.max_gold_len]
    print(f"{len(rows)} targets from the `{args.split}` {args.side} side", file=sys.stderr)

    model, ema, meta = load_eval_model(cfg, args.run, model_tier=spec.model_tier,
                                       device=args.device)
    sampler = ConfidenceSampler(SamplerConfig(steps=args.steps))

    out_targets: list[dict[str, Any]] = []
    t0 = time.time()
    with ema.average_parameters(model):
        for lo in range(0, len(rows), args.chunk):
            hi = min(lo + args.chunk, len(rows))
            sub = rows[lo:hi]
            batch = src(sub)
            gold = batch["proof"]
            res = rollout(model, batch, gold, sampler=sampler, temps=temps,
                          vocab_size=V, device=args.device)
            for j, i in enumerate(sub):
                lens = gold_length(gold[j])
                pos = res["positions"][j]
                bad = [p for p in pos if p["branch"] == "argmax"
                       and p["argmax_id"] != p["gold_id"]]
                out_targets.append({
                    "row": int(i), "decl": ds[i].decl, "gold_len": lens,
                    "n_committed": res["n_committed"][j],
                    "n_tempered": sum(1 for p in pos if p["branch"] == "tempered"),
                    "n_steps_determined": res["n_determined"][j],
                    "n_steps_gold_invariant": res["n_invariant"][j],
                    "n_steps_ordered": res["n_ordered"][j],
                    "n_steps_ordered_rankable": res["n_ordered_rankable"][j],
                    "reachable": res["blocked"][j] is None,
                    "blocked_at": res["blocked"][j],
                    "n_blocked": len(bad),
                    #: where the structural kills sit relative to the proof's own end — inside the
                    #: content, or past it. Those are different failures with different remedies.
                    "n_blocked_in_content": sum(1 for p in bad if p["pos"] < lens),
                    "logp": res["logp"][j],
                    "positions": pos,
                })
            if args.validate:
                #: The shipped sampler, unmodified, at its default `temperature = 0`. Nothing here
                #: is a re-implementation: this is the object `[S16]`'s probe constructs.
                greedy_out = ConfidenceSampler(SamplerConfig(steps=args.steps)).sample(model, batch)
                for j, i in enumerate(sub):
                    n = gold_length(gold[j])
                    spec = TargetSpec(decl=ds[i].decl, base_names=tuple(ds[i].names),
                                      slot_names=tuple(ds[i].slot_names),
                                      gold_deps=tuple(ds[i].names[s] for s in ds[i].slot_of))
                    yi = greedy_out.y[j]
                    try:
                        cand = render_candidate(yi[:gold_length(yi)].tolist(), spec, V,
                                                tokenizer=tok)
                        ref = render_candidate(gold[j][:n].tolist(), spec, V, tokenizer=tok)
                    except Exception:
                        cand, ref = None, ""
                    out_targets[-len(sub) + j]["greedy"] = {
                        "token_exact": bool(torch.equal(yi, gold[j])),
                        #: the FIBER: `render_proof` drops `<pad>` wherever it appears, so a proof
                        #: can render to the gold source without being the gold token block.
                        "render_exact": bool(cand is not None and cand == ref),
                        "pred_len": gold_length(yi),
                    }
            done = len(out_targets)
            reach = sum(1 for t in out_targets if t["reachable"])
            print(f"  {done}/{len(rows)}  reachable {reach}/{done}  "
                  f"({time.time() - t0:.0f}s)", file=sys.stderr)

    det = sum(t["n_steps_determined"] for t in out_targets)
    inv = sum(t["n_steps_gold_invariant"] for t in out_targets)
    ordd = sum(t["n_steps_ordered"] for t in out_targets)
    ordr = sum(t["n_steps_ordered_rankable"] for t in out_targets)

    def _curve(rows: list[dict]) -> dict:
        out = {}
        for ti, T in enumerate(temps):
            lps = [r["logp"][ti] for r in rows]
            ps = [math.exp(v) if v > -700 else 0.0 for v in lps]
            finite = [v for v in lps if v > float("-inf")]
            out[f"{T}"] = {
                "n": len(rows),
                "n_nonzero": sum(1 for p in ps if p > 0.0),
                "mean_p": statistics.fmean(ps) if ps else 0.0,
                "max_p": max(ps) if ps else 0.0,
                "max_logp": max(lps) if lps else float("-inf"),
                "median_logp": statistics.median(lps) if lps else float("-inf"),
                "mean_logp_finite": statistics.fmean(finite) if finite else float("-inf"),
                #: per-CONTENT-TOKEN, so proofs of different lengths are comparable and the curve
                #: is not just a plot of how long the sampled proofs were.
                "mean_logp_per_token": (statistics.fmean(
                    [r["logp"][ti] / max(r["n_tempered"], 1) for r in rows
                     if r["logp"][ti] > float("-inf")]) if finite else float("-inf")),
                "pass_at_k": {str(k): statistics.fmean([pass_at_k(p, k) for p in ps])
                              if ps else 0.0 for k in DEFAULT_KS},
            }
        return out

    curve = _curve(out_targets)
    #: The mean of a rare-event probability is dominated by its largest member, so a curve over all
    #: targets hides whether two proofs are learnable or two hundred are marginal. Bucketing by gold
    #: length is the split that matters here: the median gold proof is 11 tokens and P(G) is a
    #: product over content positions, so length is the first-order term.
    buckets = ((1, 8), (9, 16), (17, 32), (33, 64), (65, 10_000))
    by_len = {f"{lo}-{hi}": _curve([t for t in out_targets if lo <= t["gold_len"] <= hi])
              for lo, hi in buckets if any(lo <= t["gold_len"] <= hi for t in out_targets)}

    payload = {
        "run": args.run, "step": int(meta.step), "split": args.split, "side": args.side,
        "n_targets": len(out_targets), "steps": args.steps, "temps": list(temps),
        "ks": list(DEFAULT_KS),
        "held_out": False,
        "exactness": {
            "n_steps_determined": det, "n_steps_gold_invariant": inv,
            "n_steps_ordered": ordd, "n_steps_ordered_rankable": ordr,
            "frac_exact": (det + inv) / max(det + inv + ordd, 1),
            "n_targets_exact": sum(1 for t in out_targets if t["n_steps_ordered"] == 0),
        },
        "reachable": {
            "n": sum(1 for t in out_targets if t["reachable"]),
            "frac": sum(1 for t in out_targets if t["reachable"]) / max(len(out_targets), 1),
            "blocked_cls": {c: sum(1 for t in out_targets
                                   if t["blocked_at"] and t["blocked_at"]["cls"] == c)
                            for c in ("vocab", "pointer", "pad")},
            "blocked_argmax_is_pad": sum(1 for t in out_targets if t["blocked_at"]
                                         and t["blocked_at"]["argmax_id"] == PAD_ID),
            "n_blocked_in_content_total": sum(t["n_blocked_in_content"] for t in out_targets),
        },
        "curve": curve,
        "curve_by_gold_len": by_len,
        "validation": _validation(out_targets, temps) if args.validate else None,
        "wall_s": round(time.time() - t0, 1),
        "targets": out_targets,
    }
    dest = Path(args.out) if args.out else Path(cfg.data_root) / "data" / "gold_path.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {dest}", file=sys.stderr)
    print(f"exactness: {det + inv}/{det + inv + ordd} steps exact "
          f"({det} determined + {inv} gold-invariant), {ordr} of the rest on a rankable row; "
          f"reachable {payload['reachable']['n']}/{len(out_targets)}", file=sys.stderr)
    best = max(curve, key=lambda k: curve[k]["mean_logp_per_token"])
    print(f"best T by mean logp/token: {best} "
          f"({curve[best]['mean_logp_per_token']:.4f}/token, "
          f"max_p {curve[best]['max_p']:.3e})", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
