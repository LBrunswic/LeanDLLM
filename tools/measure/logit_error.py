"""THE LOGIT ERROR MODEL: order-asymmetry, calibration and basin variance. No Lean. GPU, forward-only.

NOT A GATED MEASUREMENT. It writes no `measurements.json`, spawns no REPL and lives in
`tools/measure/` so that it is structurally incapable of producing a gated row — the same fence
`sampler_screen.py`'s docstring sets out. The theory, the decomposition and the pre-registered
predictions L-1…L-7 are `doc/theory-logit-error-model.md`, written before this file produced a
number.

WHAT IT MEASURES, AND WHY IT NEEDS NO LABELS
────────────────────────────────────────────
`SCMD.decode(enc, y_noisy)` takes no noise level (`scmd/model/scmd.py:657` — there is no `t`, no
timestep embedding). So the model IS a family of conditionals `p̂(· | R)` indexed by the revealed
set `R` alone, and that family is over-determined: a joint on the masked block has far fewer
degrees of freedom than the conditionals the model emits for every `R`. Over-determination makes an
internal contradiction detectable without a ground truth.

For two masked positions `i ≠ j` in context `R`, the chain rule gives two orders:

    J_i→j(a,b) = p̂(y_i=a | R) · p̂(y_j=b | R ∪ {y_i=a})
    J_j→i(a,b) = p̂(y_j=b | R) · p̂(y_i=a | R ∪ {y_j=b})

Both are probability distributions on the pair (each sums to 1 exactly). If the model's conditionals
came from ANY single joint `Q`, both would equal `Q(y_i, y_j | R)`. Therefore

    A_ij(R) := JS(J_i→j ‖ J_j→i)  >  0   CERTIFIES estimation error,

and no data distribution — however multimodal, whatever `m` is — can produce it: aleatoric ambiguity
enters both orders identically and cancels. That is the property this whole tool exists for, because
every entropy marker in `doc/theory-superposition-demasking.md` §5 necessarily conflates "the model
is uncertain" with "the model is incoherent", and `A` does not.

`A = 0` does NOT certify correctness (a model can cohere around the wrong joint). It is a one-sided
certificate, and `--calibration` is the arm that faces the data.

THE TRUNCATION IS ORDER-SYMMETRIC BY CONSTRUCTION, AND ITS COVERED MASS IS REPORTED
──────────────────────────────────────────────────────────────────────────────────
Conditioning on every token is `V+K` = 16,448/32,832 decodes per position. Instead the supports
`S_i`, `S_j` are the top-`κ` of the SAME base distribution `p̂(·|R)` for both orders, both joints are
restricted to `S_i × S_j` and renormalised, and the pre-renormalisation mass is written into every
row. A support chosen from one order would bias `A` in that order's favour; choosing it from the
base makes the two arms symmetric whatever `κ` is.

CONTEXTS COME FROM REAL TRAJECTORIES, NOT FROM RANDOM MASKING
────────────────────────────────────────────────────────────
The error that matters is the error on the manifold the sampler visits. `Sampled.resolved_at`
records the step each position was committed at, so the context at step `s` is recovered exactly by
re-masking everything resolved later — one `sample()` call yields every snapshot, and the snapshot
is bit-identical to what the sampler saw. Positions never masked read `resolved_at == 0` and stay
revealed; positions the loop never resolved read `resolved_at == 0` AND hold `mask_id`, and the two
are separated on the token rather than on the counter.

PAIR SELECTION IS TWO ARMS ON PURPOSE. `cocommit` draws pairs the parallel sampler would have taken
together at that step (`resolved_at` equal), which is the population the E-family question lives in;
`uniform` draws from the eligible set at random. Reporting one without the other would make a
selection effect unreadable.

    python tools/measure/logit_error.py --run s29-main150m --config configs/main150m.toml \\
        --at-step 177148 --n 120 --draws 2 --snapshots 2,8,16,24 --pairs 4 --kappa 8 \\
        --out /data/scmd/data/ceiling_v1/logit-error-s29-ep67.json
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
import time
from pathlib import Path
from typing import Any

_REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_REPO))

from scmd.common.paths import load_host_config          # noqa: E402

#: A pair both of whose marginals are below this is FROZEN: no conditioning can disagree with
#: itself where there is nothing to disagree about, so including it only dilutes the mean toward
#: zero. 0.05 nats ~ a 99/1 two-way split. Chosen before the first real run, and the unstratified
#: mean is reported beside every `|live` row so the choice is auditable rather than load-bearing.
LIVE_ENT_NATS = 0.05


def _js(p: Any, q: Any, torch: Any) -> float:
    """Jensen-Shannon divergence in NATS between two flattened distributions."""
    m = 0.5 * (p + q)
    def _kl(a: Any, b: Any) -> Any:
        mask = a > 0
        return (a[mask] * (a[mask].log() - b[mask].log())).sum()
    return float(0.5 * _kl(p, m) + 0.5 * _kl(q, m))


def _mi(j: Any, torch: Any) -> float:
    """KL(J ‖ J_i ⊗ J_j) in nats — the model's own estimate of the pair's dependence."""
    pi = j.sum(dim=1, keepdim=True)
    pj = j.sum(dim=0, keepdim=True)
    outer = pi * pj
    mask = j > 0
    # KL >= 0 is a theorem; at these magnitudes (1e-7) the float32 sum can land just below zero,
    # and a negative `I` would make `A/(A+I)` exceed 1 — which the smoke run did produce. Clamped
    # here rather than at the ratio, so the stored `I` is the one the ratio used.
    return max(0.0, float((j[mask] * (j[mask].log() - outer[mask].log())).sum()))


def _bootstrap(by_target: dict[str, list[float]], *, n_boot: int, seed: int) -> dict[str, float]:
    """Per-target block bootstrap. Targets cluster by mathlib file (`card2020power`), so the
    resampling unit is the TARGET and never the pair."""
    from scmd.common.rng import python_random

    keys = sorted(by_target)
    if not keys:
        return {}
    flat = [v for k in keys for v in by_target[k]]
    rng = python_random(seed)
    means = []
    for _ in range(n_boot):
        drawn = [by_target[rng.choice(keys)] for _ in keys]
        vals = [v for d in drawn for v in d]
        if vals:
            means.append(statistics.fmean(vals))
    means.sort()
    lo = means[int(0.025 * len(means))] if means else float("nan")
    hi = means[int(0.975 * len(means)) - 1] if means else float("nan")
    return {"mean": round(statistics.fmean(flat), 6), "ci95_lo": round(lo, 6),
            "ci95_hi": round(hi, 6), "n_pairs": len(flat), "n_targets": len(keys),
            "median": round(statistics.median(flat), 6)}


def main() -> int:                                                  # noqa: C901, PLR0912, PLR0915
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--at-step", type=int, default=0)
    ap.add_argument("--variant", default="C1_quota_over_eligible",
                    help="the sampler whose trajectories supply the contexts")
    # HOST-DERIVED, NOT HARDCODED. This default read "/data/scmd/data/s17_v1/stageA-names.jsonl"
    # until 2026-08-25, which is node1's `data_root` written into an argparse default — the exact
    # thing `scmd/common/paths.py` exists to prevent ("Nothing is hardcoded and nothing
    # environmental comes from `__file__`"). It went unnoticed because every caller so far WAS
    # node1. It surfaced when node1's card went out for repair and the eight `logit_error` arms
    # moved to a borrowed box, where all eight resolve to a path that does not exist. Empty means
    # "the host's own copy"; an explicit path still wins.
    ap.add_argument("--names-from", default="",
                    help="default: <data_root>/data/s17_v1/stageA-names.jsonl on this host")
    ap.add_argument("--split", default="file")
    ap.add_argument("--n", type=int, default=120, help="targets; truncates the pinned list")
    ap.add_argument("--draws", type=int, default=2, help="trajectories per target")
    ap.add_argument("--snapshots", default="2,8,16,24")
    ap.add_argument("--pairs", type=int, default=4, help="pairs per (context, arm)")
    ap.add_argument("--kappa", type=int, default=8)
    ap.add_argument("--steps", type=int, default=32)
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--chunk", type=int, default=4)
    ap.add_argument("--seed", type=int, default=-1)
    ap.add_argument("--pair-seed", type=int, default=20260824)
    ap.add_argument("--n-boot", type=int, default=2000)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--force-local-gpu", action="store_true",
                    help="run CUDA work on a host that is not node1. `sampler_screen.py` has had "
                         "this flag since it was written; this one gained it when node1's card "
                         "went out for repair and the GPU jobs moved to a borrowed 4090. The "
                         "emitted `host` field is the host that ran, always — the flag widens what "
                         "may run, never what may be claimed")
    ap.add_argument("--calibration", action=argparse.BooleanOptionalAction, default=True)
    ap.add_argument("--calibration-rho", type=float, default=0.5)
    ap.add_argument("--dump-contexts", default="",
                    help="write the (decl, draw, step, y) contexts so a BASIN checkpoint can be "
                         "scored on exactly these — §3.3's D_epi arm")
    ap.add_argument("--contexts-from", default="",
                    help="score THESE contexts instead of sampling new ones (basin arm)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--measured-at", default="")
    args = ap.parse_args()

    import torch                                                    # noqa: PLC0415

    from scmd.common.rng import python_random                       # noqa: PLC0415
    from scmd.data.splits import load_assignment                    # noqa: PLC0415
    from scmd.eval.smoke import load_eval_model, probe_targets      # noqa: PLC0415
    from scmd.eval.variants import sampler_for                      # noqa: PLC0415
    from scmd.model.objective import encode_batch                   # noqa: PLC0415
    from scmd.train.run import RunSpec, ShardSource                 # noqa: PLC0415

    cfg = load_host_config()
    if args.device.startswith("cuda") and not cfg.is_gpu_host() and not args.force_local_gpu:
        raise SystemExit(
            f"refusing --device {args.device} on host {cfg.name!r}: role {cfg.role!r} is not a "
            f"GPU host.\n"
            f"  --device cpu       runs here, slower, and cannot cook the machine\n"
            f"  --force-local-gpu  if you mean it")

    spec = RunSpec.load(Path(args.config))
    seed = spec.seed if args.seed < 0 else args.seed
    src = ShardSource.from_host(cfg, spec, device=args.device)
    ds, reader = src.base.epoch(0), src.base.reader
    assignment = load_assignment(cfg.shard_root / spec.shard)

    names_from = Path(args.names_from) if args.names_from else (
        Path(cfg.data_root) / "data" / "s17_v1" / "stageA-names.jsonl")
    raw = names_from.read_text(encoding="utf-8")
    names = [json.loads(ln)["decl"] for ln in raw.splitlines() if ln.strip()][:args.n]
    rows = probe_targets(reader.decls, assignment, split=args.split, n=len(names),
                         seed=seed, side="test", names_from=names)

    model, _ema, _meta = load_eval_model(cfg, args.run, model_tier=spec.model_tier,
                                         step=(int(args.at_step) or None), device=args.device)
    model.eval()

    from scmd.common.schemas import MASK_ID                      # noqa: PLC0415
    mask_id = int(MASK_ID)
    snapshots = [int(s) for s in args.snapshots.split(",") if s.strip()]
    prng = python_random(args.pair_seed)
    t0 = time.time()

    # ── contexts ────────────────────────────────────────────────────────────────────────────────
    contexts: list[dict[str, Any]] = []
    if args.contexts_from:
        for ln in Path(args.contexts_from).read_text(encoding="utf-8").splitlines():
            if ln.strip() and not ln.startswith("#"):
                contexts.append(json.loads(ln))
        print(f"contexts: {len(contexts)} replayed from {args.contexts_from}", file=sys.stderr)
    else:
        sampler = sampler_for(args.variant, "scmd", steps=args.steps,
                              temperature=args.temperature,
                              ly=len(ds[rows[0]].proof), policy=None)
        gen = torch.Generator(device=torch.device(args.device))
        for draw in range(args.draws):
            gen.manual_seed(int(seed) * 1_000_003 + draw)
            for lo in range(0, len(rows), args.chunk):
                sub = rows[lo:lo + args.chunk]
                sampled = sampler.sample(model, src(sub), generator=gen)
                y, res = sampled.y, sampled.resolved_at
                for b, ri in enumerate(sub):
                    for s in snapshots:
                        revealed = ((res[b] > 0) & (res[b] <= s)) | \
                                   ((res[b] == 0) & (y[b] != mask_id))
                        ys = torch.where(revealed, y[b], torch.full_like(y[b], mask_id))
                        n_masked = int((ys == mask_id).sum())
                        if n_masked < 2:
                            continue
                        contexts.append({"decl": ds[ri].decl, "row": int(ri), "draw": draw,
                                         "step": s, "n_masked": n_masked,
                                         "y": [int(t) for t in ys.tolist()],
                                         "resolved_at": [int(t) for t in res[b].tolist()]})
        print(f"contexts: {len(contexts)} built in {time.time()-t0:.0f}s", file=sys.stderr)
        if args.dump_contexts:
            p = Path(args.dump_contexts); p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("".join(json.dumps(c) + "\n" for c in contexts), encoding="utf-8")

    if not contexts:
        raise SystemExit("no usable context (every snapshot had fewer than two masked positions)")

    # ── the order-asymmetry pass ────────────────────────────────────────────────────────────────
    per_row: list[dict[str, Any]] = []
    by_target: dict[str, dict[str, list[float]]] = {}
    with torch.no_grad():
        for ci, ctx in enumerate(contexts):
            ri = ctx["row"]
            batch = src([ri])
            enc = encode_batch(model, batch)
            ys = torch.tensor(ctx["y"], device=args.device).unsqueeze(0)
            base = model.decode(enc, ys)[0].float()                  # (Ly, V+K)
            # ONE kappa-wide encode per CONTEXT, not per pair. `Encoded` depends on (target,
            # premise) only — re-encoding inside the pair loop was 64 slots x 80 tokens of
            # encoder for a decoder-side question, and the encoder is the expensive half.
            enc_k = encode_batch(model, src([ri] * args.kappa))
            masked_pos = [p for p, t in enumerate(ctx["y"]) if t == mask_id]
            res = ctx["resolved_at"]

            # `H_masked` orders the eligible positions by how undecided they are. The smoke run
            # is why this arm exists: at step 8 a uniformly drawn masked pair had entropies of
            # 2e-4 and 7e-4 nats — the model is near-deterministic over most of the block (mostly
            # pad), so `A` there is trivially 0 and a mean over such pairs measures the padding.
            # The superposition question lives where the marginal is FLAT, and `topent` goes there.
            ent_masked = {p: float(torch.special.entr(
                torch.softmax(base[p], dim=-1)).sum()) for p in masked_pos}
            hot = sorted(masked_pos, key=lambda p: -ent_masked[p])[:max(4, 2 * args.pairs)]

            for arm in ("cocommit", "uniform", "topent"):
                if arm == "cocommit":
                    groups: dict[int, list[int]] = {}
                    for p in masked_pos:
                        groups.setdefault(res[p], []).append(p)
                    cands = [(g[a], g[b]) for g in groups.values() if len(g) >= 2
                             for a in range(len(g)) for b in range(a + 1, len(g))]
                elif arm == "topent":
                    cands = [(hot[a], hot[b]) for a in range(len(hot))
                             for b in range(a + 1, len(hot))]
                else:
                    cands = [(masked_pos[a], masked_pos[b])
                             for a in range(len(masked_pos))
                             for b in range(a + 1, len(masked_pos))]
                if not cands:
                    continue
                pairs = (cands if len(cands) <= args.pairs
                         else prng.sample(cands, args.pairs))

                for (i, j) in pairs:
                    pi_full = torch.softmax(base[i], dim=-1)
                    pj_full = torch.softmax(base[j], dim=-1)
                    si = torch.topk(pi_full, args.kappa).indices
                    sj = torch.topk(pj_full, args.kappa).indices
                    mass_i, mass_j = float(pi_full[si].sum()), float(pj_full[sj].sum())

                    # one batched decode per order: kappa conditioned copies of the context
                    cond_i = ys.repeat(args.kappa, 1); cond_i[:, i] = si
                    cond_j = ys.repeat(args.kappa, 1); cond_j[:, j] = sj
                    lj = torch.softmax(model.decode(enc_k, cond_i)[:, j, :].float(), dim=-1)
                    li = torch.softmax(model.decode(enc_k, cond_j)[:, i, :].float(), dim=-1)

                    j_ij = pi_full[si].unsqueeze(1) * lj[:, sj]          # (kappa_i, kappa_j)
                    j_ji = (pj_full[sj].unsqueeze(1) * li[:, si]).T      # -> (kappa_i, kappa_j)
                    m_ij, m_ji = float(j_ij.sum()), float(j_ji.sum())
                    if m_ij <= 0 or m_ji <= 0:
                        continue
                    j_ij, j_ji = j_ij / m_ij, j_ji / m_ji
                    a = _js(j_ij.flatten(), j_ji.flatten(), torch)
                    jbar = 0.5 * (j_ij + j_ji)
                    mi = _mi(jbar, torch)
                    row = {"decl": ctx["decl"], "draw": ctx["draw"], "step": ctx["step"],
                           "arm": arm, "i": i, "j": j, "A": round(a, 8), "I": round(mi, 8),
                           "A_frac": round(a / (a + mi), 6) if (a + mi) > 0 else None,
                           "H_i": round(float(torch.special.entr(pi_full).sum()), 6),
                           "H_j": round(float(torch.special.entr(pj_full).sum()), 6),
                           "mass_i": round(mass_i, 6), "mass_j": round(mass_j, 6),
                           # §3.3's D_epi needs the BASE distribution, not just A: two basin
                           # checkpoints replaying the same `--contexts-from` produce identical
                           # `cocommit`/`uniform` pairs (both are context-determined), so these
                           # two fields join on (decl, draw, step, i) and give JS across the
                           # basin. `topent` pairs are NOT joinable — its `hot` list is read off
                           # the checkpoint's own entropies and moves with it.
                           "p_i_ids": [int(t) for t in si.tolist()],
                           "p_i": [round(float(x), 6) for x in pi_full[si].tolist()],
                           "p_j_ids": [int(t) for t in sj.tolist()],
                           "p_j": [round(float(x), 6) for x in pj_full[sj].tolist()],
                           "renorm_ij": round(m_ij, 6), "renorm_ji": round(m_ji, 6),
                           "same_glob": int(res[i] == res[j])}
                    per_row.append(row)
                    keys = [f"{arm}|s{ctx['step']}"]
                    # LIVE = both marginals carry real uncertainty. Reported as its own stratum
                    # rather than as a filter, so the dilution is visible instead of chosen.
                    if min(row["H_i"], row["H_j"]) >= LIVE_ENT_NATS:
                        keys.append(f"{arm}|s{ctx['step']}|live")
                    for key in keys:
                        by_target.setdefault(key, {}).setdefault(ctx["decl"], []).append(a)
                        by_target.setdefault(key + "|frac", {}).setdefault(ctx["decl"], []).append(
                            row["A_frac"] if row["A_frac"] is not None else 0.0)
                        by_target.setdefault(key + "|I", {}).setdefault(
                            ctx["decl"], []).append(mi)
            if (ci + 1) % 50 == 0:
                print(f"  {ci+1}/{len(contexts)} contexts · {len(per_row)} pairs · "
                      f"{time.time()-t0:.0f}s", file=sys.stderr)

    summary = {k: _bootstrap(v, n_boot=args.n_boot, seed=args.pair_seed)
               for k, v in sorted(by_target.items())}

    # ── calibration ─────────────────────────────────────────────────────────────────────────────
    calib: dict[str, Any] = {}
    if args.calibration:
        rng = python_random(args.pair_seed + 1)
        bins = [{"n": 0, "p_sum": 0.0, "hit": 0} for _ in range(10)]
        low_ent = [0, 0]
        nll_sum, n_tok = 0.0, 0
        logit_gap: list[float] = []
        with torch.no_grad():
            for lo in range(0, len(rows), args.chunk):
                sub = rows[lo:lo + args.chunk]
                batch = src(sub)
                enc = encode_batch(model, batch)
                gold = batch["proof"].clone()
                keep = batch["proof_mask"].bool() if "proof_mask" in batch else gold != mask_id
                # SEEDED PER CHUNK, so the two tiers hide the SAME gold positions. An unseeded
                # mask would make the tier difference a difference of draws.
                cg = torch.Generator(device=gold.device); cg.manual_seed(args.pair_seed + lo)
                r = torch.rand(gold.shape, device=gold.device, generator=cg)
                hide = (r < args.calibration_rho) & keep
                if not bool(hide.any()):
                    continue
                yin = torch.where(hide, torch.full_like(gold, mask_id), gold)
                lg = model.decode(enc, yin).float()
                p = torch.softmax(lg, dim=-1)
                ph = p[hide]                                        # (n, V+K)
                gh = gold[hide]
                conf, pred = ph.max(dim=-1)
                pg = ph.gather(1, gh.unsqueeze(1)).squeeze(1)
                ent = torch.special.entr(ph).sum(dim=-1)
                nll_sum += float(-(pg.clamp_min(1e-12).log()).sum()); n_tok += int(gh.numel())
                for c, pr, g, e in zip(conf.tolist(), pred.tolist(), gh.tolist(), ent.tolist()):
                    b = min(9, int(c * 10))
                    bins[b]["n"] += 1; bins[b]["p_sum"] += c; bins[b]["hit"] += int(pr == g)
                    if e < 0.2:
                        low_ent[0] += 1; low_ent[1] += int(pr == g)
                logit_gap.extend((conf - pg).tolist()[:200])
        n_all = sum(b["n"] for b in bins) or 1
        ece = sum(b["n"] / n_all * abs(b["p_sum"] / b["n"] - b["hit"] / b["n"])
                  for b in bins if b["n"])
        calib = {
            "_doc": "gold-anchored; the gold proof is ONE mode of m, so a confident prediction of a "
                    "DIFFERENT valid token counts as a miss and this ECE is an UPPER bound.",
            "rho": args.calibration_rho, "n_tokens": n_all,
            "ece": round(ece, 6), "nll_per_token": round(nll_sum / max(n_tok, 1), 6),
            "mean_confidence": round(sum(b["p_sum"] for b in bins) / n_all, 6),
            "accuracy": round(sum(b["hit"] for b in bins) / n_all, 6),
            "low_entropy_n": low_ent[0],
            "low_entropy_accuracy": round(low_ent[1] / low_ent[0], 6) if low_ent[0] else None,
            "reliability": [{"bin": f"{b/10:.1f}-{(b+1)/10:.1f}", "n": bins[b]["n"],
                             "mean_conf": round(bins[b]["p_sum"] / bins[b]["n"], 6),
                             "accuracy": round(bins[b]["hit"] / bins[b]["n"], 6)}
                            for b in range(10) if bins[b]["n"]],
        }

    out = {
        "_doc": "logit error model: order-asymmetry A, dependence I, calibration. "
                "NOT A GATED MEASUREMENT. Theory + register: doc/theory-logit-error-model.md",
        "run": args.run, "config": args.config, "at_step": args.at_step or None,
        "variant": args.variant, "host": cfg.name, "device": args.device,
        "model_tier": spec.model_tier, "shard": spec.shard,
        "n_targets": len(rows), "draws": args.draws, "snapshots": snapshots,
        "kappa": args.kappa, "pairs_per_context": args.pairs, "steps": args.steps,
        "temperature": args.temperature, "seed": seed, "pair_seed": args.pair_seed,
        "n_contexts": len(contexts), "n_pairs": len(per_row), "n_boot": args.n_boot,
        "measured_at": args.measured_at, "wall_s": round(time.time() - t0, 1),
        "contexts_from": args.contexts_from or None,
        "summary": summary, "calibration": calib, "pairs": per_row,
    }
    p = Path(args.out); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8")

    print(f"\n{args.run} @ {args.at_step or 'terminal'} · {len(per_row)} pairs over "
          f"{len(contexts)} contexts · {time.time()-t0:.0f}s")
    for k in sorted(summary):
        if k.endswith("|frac") or k.endswith("|I"):
            continue
        s = summary[k]
        f = summary.get(k + "|frac", {})
        print(f"  A[{k:22s}] mean {s['mean']:.5f} nats  CI95 [{s['ci95_lo']:.5f},"
              f" {s['ci95_hi']:.5f}]  median {s['median']:.5f}  "
              f"A/(A+I) {f.get('mean', float('nan')):.4f}  "
              f"({s['n_pairs']} pairs / {s['n_targets']} targets)")
    if calib:
        print(f"  ECE {calib['ece']:.5f} · mean conf {calib['mean_confidence']:.4f} vs "
              f"accuracy {calib['accuracy']:.4f} · NLL/tok {calib['nll_per_token']:.4f}")
    print(f"-> {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
