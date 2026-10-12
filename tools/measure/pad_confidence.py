"""What the denoiser believes about `<pad>`, and what the sampler does with that belief.

NOT A GATED MEASUREMENT. It produces no `measurements.json` and satisfies no
`required_measurement`. It is the cheap half of `demask_probe.py`: that tool runs 32 decoder passes
per candidate to see what comes out, and this one runs ONE to see what the model thinks.

WHY ONE FORWARD PASS IS ENOUGH TO PREDICT A 32-STEP TRAJECTORY
─────────────────────────────────────────────────────────────
`ConfidenceSampler` excludes a masked position from the ranking when its PREDICTION is `<pad>`
(R10). At `temperature = 0` the prediction is the argmax, so every confidently-pad position is
excluded, nothing is rankable once the content is spent, and the `<pad>` tail is finalised by the
fallback — the design.

At `temperature > 0` the prediction is a DRAW. A position the model is 99% sure is `<pad>` becomes
rankable on the 1% of draws that return something else, and — because every confidently-pad position
IS excluded — those stray draws are the only rankable positions left, so they win the ranking slots
and are committed. The process is absorbing, so nothing revises them.

That makes the trajectory predictable from one number. Let `q` be the per-position probability that a
tail position samples a non-`<pad>` token after tempering, and `L_tail · steps` the number of such
draws a trajectory makes. Then

    P(the proof is correctly terminated)  ~=  (1 - q) ** (L_tail * steps)

and a single success is permanent, because `pred_len` is the LAST non-pad position. At the shipped
geometry `L_tail * steps` is ~373 x 32 = 11,936, so `q` must be below ~1e-5 for the length to
survive — a per-position pad confidence above ~0.999. This tool measures `q`.

`q` IS MEASURED, NOT DERIVED FROM THE ARGMAX
────────────────────────────────────────────
`1 - p_pad` is not `q`: tempering by `T < 1` sharpens, so the leak rate is far below the untempered
tail mass, and how far depends on the SHAPE of the remainder — a distribution whose runner-up holds
0.005 leaks orders of magnitude more than one that spreads the same 0.01 over the whole vocabulary.
So `q` is computed from the full tempered row (`softmax(logits / T)`), summed over every non-`<pad>`
id, and reported per temperature.

Two trajectory points are measured because they are not the same distribution: `t=all_masked` is
what the sampler sees at step 1, and `t=oracle_prefix` is what it sees once the content is resolved
and only the tail is open — the regime the trajectory spends 31 of its 32 steps in.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.common.paths import load_host_config          # noqa: E402
from scmd.common.schemas import MASK_ID, PAD_ID          # noqa: E402

TEMPS = (0.3, 0.7, 1.0)


def quantiles(xs: list[float]) -> dict[str, float]:
    s = sorted(xs)
    if not s:
        return {}
    def q(p: float) -> float:
        return s[min(len(s) - 1, int(p * len(s)))]
    return {"min": s[0], "p10": q(0.10), "p50": q(0.50), "p90": q(0.90),
            "p99": q(0.99), "max": s[-1], "mean": statistics.fmean(s)}


def main() -> int:
    import torch

    from scmd.data.splits import load_assignment, split_indices
    from scmd.eval.smoke import load_eval_model
    from scmd.model.objective import encode_batch
    from scmd.train.run import RunSpec, ShardSource

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run", default="s16-scmd-lr3e4")
    ap.add_argument("--config", default="configs/pilot40m.toml")
    ap.add_argument("--max-gold-len", type=int, default=16)
    ap.add_argument("--n", type=int, default=48)
    ap.add_argument("--chunk", type=int, default=8)
    ap.add_argument("--split", default="file")
    ap.add_argument("--steps", type=int, default=32, help="only to project E[leaks]; nothing is run")
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--force-local-gpu", action="store_true")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    cfg = load_host_config()
    if args.device.startswith("cuda") and not cfg.is_gpu_host() and not args.force_local_gpu:
        raise SystemExit(f"refusing --device {args.device} on host {cfg.name!r}: role "
                         f"{cfg.role!r} is not a GPU host. Use --device cpu, or "
                         f"--force-local-gpu if you mean it.")

    spec = RunSpec.load(Path(args.config))
    src = ShardSource.from_host(cfg, spec, device=args.device)
    ds, reader = src.base.epoch(0), src.base.reader
    assignment = load_assignment(cfg.shard_root / spec.shard)

    pool = list(split_indices(reader.decls, assignment, side="test", splits=(args.split,)))
    short = []
    for i in pool:
        a = ds[i]
        if 0 < len(a.proof) <= args.max_gold_len:
            short.append(i)
        if len(short) >= args.n:
            break
    print(f"{len(short)} targets, gold <= {args.max_gold_len}", file=sys.stderr)

    model, ema, meta = load_eval_model(cfg, args.run, model_tier=spec.model_tier, device=args.device)
    batch = src(short)
    proof = batch["proof"]
    ly = int(proof.shape[1])

    def gold_len(row: Any) -> int:
        nz = (row != PAD_ID).nonzero()
        return 0 if nz.numel() == 0 else int(nz[-1].item()) + 1

    lens = [gold_len(proof[b]) for b in range(proof.shape[0])]

    # Two states. `all_masked` is step 1. `oracle_prefix` fixes the CONTENT to gold and leaves the
    # tail masked — the regime the trajectory is in for 31 of its 32 steps, and the one whose leak
    # rate decides whether the proof terminates.
    y_all = torch.full_like(proof, MASK_ID)
    y_pref = torch.full_like(proof, MASK_ID)
    for b, L in enumerate(lens):
        y_pref[b, :L] = proof[b, :L]

    out: dict[str, Any] = {"run": args.run, "n_targets": len(short), "ly": ly,
                           "steps_projected": args.steps,
                           "gold_len_mean": statistics.fmean(lens), "states": {}}

    with ema.average_parameters(model):
        for state, y0 in (("all_masked", y_all), ("oracle_prefix", y_pref)):
            p_pad: list[float] = []          # P(<pad>) at a masked TAIL position, untempered
            content_p_pad: list[float] = []  # ... and at a masked CONTENT position
            argmax_pad = content_argmax_pad = 0
            n_tail = n_content = 0
            leak: dict[str, list[float]] = {f"{t}": [] for t in TEMPS}
            with torch.no_grad():
                for lo in range(0, len(short), args.chunk):
                    hi = min(lo + args.chunk, len(short))
                    sub = {k: v[lo:hi] for k, v in batch.items()}
                    logits = model.decode(encode_batch(model, sub), y0[lo:hi])
                    for j in range(hi - lo):
                        L = lens[lo + j]
                        if state == "all_masked" and L:       # content is resolved in the other
                            head = logits[j, :L, :].float()
                            n_content += L
                            content_p_pad.extend(
                                torch.softmax(head, dim=-1)[:, PAD_ID].tolist())
                            content_argmax_pad += int((head.argmax(dim=-1) == PAD_ID).sum())
                        rows = logits[j, L:, :].float()        # masked tail positions only
                        n_tail += int(rows.shape[0])
                        pr = torch.softmax(rows, dim=-1)
                        p_pad.extend(pr[:, PAD_ID].tolist())
                        argmax_pad += int((rows.argmax(dim=-1) == PAD_ID).sum())
                        for t in TEMPS:
                            pt = torch.softmax(rows / t, dim=-1)
                            leak[f"{t}"].extend((1.0 - pt[:, PAD_ID]).tolist())
            st: dict[str, Any] = {
                "n_tail_positions": n_tail,
                "argmax_is_pad_frac": argmax_pad / max(n_tail, 1),
                "n_content_positions": n_content,
                # IS R10 LOAD-BEARING FOR THIS CHECKPOINT? R10 exists to stop `<pad>` winning a
                # ranking slot at a CONTENT position and eating the proof from the right. If the
                # model's argmax is never `<pad>` inside the gold length, the exclusion is
                # protecting against a failure this checkpoint does not exhibit — which is what
                # decides whether turning it off is a fix or a second defect.
                "content_argmax_is_pad_frac": content_argmax_pad / max(n_content, 1),
                "content_p_pad": quantiles(content_p_pad),
                "p_pad": quantiles(p_pad),
                "leak_rate": {},
            }
            l_tail = n_tail / max(len(short), 1)
            for t in TEMPS:
                q = leak[f"{t}"]
                m = statistics.fmean(q)
                st["leak_rate"][f"{t}"] = {
                    **quantiles(q),
                    # the projection the docstring derives: one draw per tail position per step.
                    "E_leaks_per_step": m * l_tail,
                    "E_leaks_per_trajectory": m * l_tail * args.steps,
                    "p_terminates_correctly": float((1.0 - m) ** (l_tail * args.steps)),
                }
            out["states"][state] = st
            print(f"  {state:14s} tail argmax_pad {st['argmax_is_pad_frac']:.4f}  "
                  f"p_pad p50 {st['p_pad']['p50']:.6f} mean {st['p_pad']['mean']:.6f}",
                  file=sys.stderr)
            if n_content:
                print(f"      CONTENT positions ({n_content}): argmax_pad "
                      f"{st['content_argmax_is_pad_frac']:.4f}  p_pad mean "
                      f"{st['content_p_pad']['mean']:.6f} p90 {st['content_p_pad']['p90']:.6f}",
                      file=sys.stderr)
            for t in TEMPS:
                r = st["leak_rate"][f"{t}"]
                print(f"      T={t}: leak mean {r['mean']:.3e}  E[leaks/traj] "
                      f"{r['E_leaks_per_trajectory']:.1f}  P(terminates) "
                      f"{r['p_terminates_correctly']:.4f}", file=sys.stderr)

    dest = Path(args.out) if args.out else Path(cfg.data_root) / "data" / "pad_confidence.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {dest}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
