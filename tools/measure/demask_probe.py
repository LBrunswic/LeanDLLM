"""What the denoiser actually does, position by position — and whether LENGTH is the bottleneck.

NOT A GATED MEASUREMENT. `[S16]`'s five rows are pre-registered and this is not one of them; it
produces no `measurements.json` and satisfies no `required_measurement`. It exists because an
eyeball observation ("the answers are largely correct but drowned in approximated elaboration, and
the model cannot find the end of sequence") deserves a number rather than agreement.

THE FACT THAT MOTIVATES IT, measured over corpus_v2 before any arm of this tool was written:

    proof block                 64 x 384 = 24,576 positions
      real (proof_mask)              336     1.37%
      PAD                         24,240    98.63%
      EOS_ID anywhere                  0
    masked/scored positions       11,505
      gold is PAD                 11,364    98.77%
      gold is a pointer               12     0.104%
      among NON-pad gold, pointer rate       8.51%

**There is no end-of-sequence token to find.** `EOS_ID = 6` exists in `schemas.SPECIAL_TOKENS` and
occurs ZERO times in the corpus; a gold proof is `[content…, PAD, PAD, …]` and `proof_mask` is the
only thing that says where it stopped. So 98.77% of the diffusion objective's signal is "this
position is PAD", the median gold proof is 11 tokens in a 384-position block, and the sampler
excludes `<pad>` from confidence ranking (R10) — so the tail is resolved by the `forced` fallback
rather than by anything the model ranked.

TWO ARMS, AND THE COMPARISON IS THE POINT.

  free           the sampler as it runs at S16 — all-`<mask>` start, model chooses its own length.
  oracle_length  `y_init` carries the gold PAD tail from the gold length onward; only the CONTENT
                 positions are masked. The model is handed the answer's length and nothing else.

If `oracle_length` is much better, length/termination is the bottleneck and the remedy is a
termination signal (an EOS the corpus does not carry, `kim2025rainbowpadding`'s per-position pad
alphabet, or a length head) rather than more epochs. If it is not, content is the bottleneck and
20 epochs is simply too few. Those have opposite remedies, which is why guessing between them is
worse than spending an hour measuring.

Similarity is `difflib.SequenceMatcher` over the RENDERED Lean source, which is the thing that was
eyeballed. Reported beside exact match so "90% similar" cannot be mistaken for "nearly verified":
a proof that is 90% right is wrong.
"""

from __future__ import annotations

import argparse
import difflib
import json
import statistics
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.common.paths import load_host_config          # noqa: E402
from scmd.common.schemas import MASK_ID, PAD_ID          # noqa: E402


def gold_length(proof_row: Any) -> int:
    """Content tokens before the `<pad>` tail. The corpus carries no EOS, so PAD is the boundary."""
    import torch

    nz = (proof_row != PAD_ID).nonzero()
    return 0 if nz.numel() == 0 else int(nz[-1].item()) + 1


def main() -> int:
    import torch

    from scmd.data.splits import load_assignment, split_indices
    from scmd.eval.harness import render_candidate, TargetSpec
    from scmd.eval.smoke import load_eval_model
    from scmd.model.sample import ConfidenceSampler, SamplerConfig
    from scmd.tok.hf import LeanTokenizer
    from scmd.train.run import RunSpec, ShardSource

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run", default="s16-scmd-lr3e4")
    ap.add_argument("--config", default="configs/pilot40m.toml")
    ap.add_argument("--max-gold-len", type=int, default=16,
                    help="only targets whose gold proof is this short (65%% of the corpus at 16)")
    ap.add_argument("--n", type=int, default=64)
    ap.add_argument("--draws", type=int, default=4)
    ap.add_argument("--steps", type=int, default=32)
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--split", default="file")
    ap.add_argument("--chunk", type=int, default=8,
                    help="targets per forward pass. The encoder is K x Lp per example, "
                         "so 64 targets OOMs a 16 GB card at 13.9 GB")
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--force-local-gpu", action="store_true",
                    help="override the refusal to run CUDA on a dev host. The refusal exists "
                         "because the laptop reboots thermally under sustained load and loses "
                         "the run")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    cfg = load_host_config()
    # THE LAPTOP IS NOT A GPU HOST, AND THIS REFUSES RATHER THAN WARNS.
    # `CLAUDE.md`: "All computation runs on node1 — the laptop reboots thermally under a sustained
    # suite and loses the run silently." A diagnostic is exactly the kind of job that looks small
    # enough to be an exception and is not: this one sampled 64 targets x 4 draws x 2 arms and
    # reached 13.9 GB before it OOMed. The card's own counters showed no thermal slowdown, which is
    # the trap — the failure mode the rule is about is the CHASSIS, and by the time it shows the run
    # is gone. `--force-local-gpu` exists so the refusal can be overridden deliberately and appears
    # in the shell history when it is. The borrowed desktop cards are GPU hosts and pass
    # (`HostConfig.is_gpu_host`); this was a node1-by-name check until 2026-09-23.
    if args.device.startswith("cuda") and not cfg.is_gpu_host() and not args.force_local_gpu:
        raise SystemExit(
            f"refusing --device {args.device} on host {cfg.name!r}: role {cfg.role!r} is not a "
            f"GPU host.\n"
            f"  --device cpu            runs here, slower, and cannot cook the machine\n"
            f"  a GPU host              `python -m scmd.bench.fleet show` lists them\n"
            f"  --force-local-gpu       if you mean it")
    spec = RunSpec.load(Path(args.config))
    src = ShardSource.from_host(cfg, spec, device=args.device)
    ds, reader = src.base.epoch(0), src.base.reader
    assignment = load_assignment(cfg.shard_root / spec.shard)
    tok = LeanTokenizer.from_artifact(spec.tokenizer)
    V = tok.vocab_size

    pool = list(split_indices(reader.decls, assignment, side="test", splits=(args.split,)))
    short = []
    for i in pool:
        a = ds[i]
        if 0 < len(a.proof) <= args.max_gold_len:
            short.append(i)
        if len(short) >= args.n:
            break
    print(f"{len(short)} targets with gold <= {args.max_gold_len} tokens "
          f"(from {len(pool)} `{args.split}`-test rows)", file=sys.stderr)

    model, ema, meta = load_eval_model(cfg, args.run, model_tier=spec.model_tier, device=args.device)
    sampler = ConfidenceSampler(SamplerConfig(steps=args.steps, temperature=args.temperature))
    batch = src(short)
    proof = batch["proof"]
    lens = [gold_length(proof[b]) for b in range(proof.shape[0])]

    # `oracle_length`: everything from the gold length onward is FIXED to gold (the PAD tail);
    # content positions stay masked. `y_init` is exactly the seam `scmd.model.repair` uses.
    y_oracle = torch.full_like(proof, MASK_ID)
    for b, L in enumerate(lens):
        y_oracle[b, L:] = proof[b, L:]

    specs = [TargetSpec(decl=ds[i].decl, base_names=tuple(ds[i].names),
                        slot_names=tuple(ds[i].slot_names),
                        gold_deps=tuple(ds[i].names[s] for s in ds[i].slot_of)) for i in short]
    gold_src = [render_candidate(proof[b][:lens[b]].tolist(), specs[b], V, tokenizer=tok)
                for b in range(len(short))]

    out: dict[str, Any] = {"run": args.run, "n_targets": len(short), "draws": args.draws,
                           "max_gold_len": args.max_gold_len, "steps": args.steps,
                           "gold_len": {"mean": statistics.fmean(lens), "max": max(lens)},
                           "ly": int(proof.shape[1]), "arms": {}}

    for arm, y_init in (("free", None), ("oracle_length", y_oracle)):
        rows: list[dict[str, Any]] = []
        t0 = time.time()
        with ema.average_parameters(model):
            for d in range(args.draws):
                for lo in range(0, len(short), args.chunk):
                    hi = min(lo + args.chunk, len(short))
                    sub = {k: v[lo:hi] for k, v in batch.items()}
                    gen = torch.Generator(device=args.device).manual_seed(d * 1000 + lo)
                    s = sampler.sample(model, sub,
                                       y_init=None if y_init is None else y_init[lo:hi].clone(),
                                       generator=gen, trace=True)
                    for j in range(hi - lo):
                        b = lo + j
                        pred_len = gold_length(s.y[j])
                        n = lens[b]
                        tokens_right = int((s.y[j][:n] == proof[b][:n]).sum())
                        try:
                            cand = render_candidate(s.y[j][:pred_len].tolist(), specs[b], V,
                                                    tokenizer=tok)
                        except Exception:
                            cand = None
                        rows.append({
                            "gold_len": n, "pred_len": pred_len,
                            "tokens_right": tokens_right, "token_acc": tokens_right / max(n, 1),
                            "exact": bool(cand is not None and cand == gold_src[b]),
                            "similarity": (difflib.SequenceMatcher(None, cand, gold_src[b]).ratio()
                                           if cand is not None else 0.0),
                            # content positions the ordering never ranked — R10's fallback.
                            "forced": int(s.forced), "would_revise": int(s.would_revise),
                            "resolved_content_mean": float(
                                s.resolved_at[j][:n].float().mean()) if n else 0.0,
                            "resolved_tail_mean": float(s.resolved_at[j][n:].float().mean()),
                        })
        agg = {
            "wall_s": round(time.time() - t0, 1),
            "n_candidates": len(rows),
            "exact_frac": statistics.fmean(float(r["exact"]) for r in rows),
            "similarity_mean": statistics.fmean(r["similarity"] for r in rows),
            "token_acc_mean": statistics.fmean(r["token_acc"] for r in rows),
            "pred_len_mean": statistics.fmean(r["pred_len"] for r in rows),
            "gold_len_mean": statistics.fmean(r["gold_len"] for r in rows),
            "len_exact_frac": statistics.fmean(float(r["pred_len"] == r["gold_len"]) for r in rows),
            "len_over_frac": statistics.fmean(float(r["pred_len"] > r["gold_len"]) for r in rows),
            "resolved_content_mean": statistics.fmean(r["resolved_content_mean"] for r in rows),
            "resolved_tail_mean": statistics.fmean(r["resolved_tail_mean"] for r in rows),
        }
        out["arms"][arm] = {"summary": agg, "rows": rows}
        print(f"  {arm:14s} exact {agg['exact_frac']:.4f}  sim {agg['similarity_mean']:.4f}  "
              f"tok_acc {agg['token_acc_mean']:.4f}  len {agg['pred_len_mean']:.1f} vs "
              f"{agg['gold_len_mean']:.1f}  len_exact {agg['len_exact_frac']:.3f}  "
              f"({agg['wall_s']}s)", file=sys.stderr)

    dest = Path(args.out) if args.out else Path(cfg.data_root) / "data" / "demask_v1.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {dest}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
