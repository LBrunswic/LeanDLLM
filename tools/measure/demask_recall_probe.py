"""Four sampler variants on the real checkpoint, so a fix is chosen against numbers.

NOT A GATED MEASUREMENT and it does not modify `scmd.model.sample`. Every variant is a SUBCLASS
overriding `sample`, because `sample.py` is on R4's critical path and a prototype that edits it
cannot be compared against the thing it is replacing.

THE VARIANTS
────────────
  baseline   `ConfidenceSampler` exactly as shipped. R10 keys the pad exclusion off the SAMPLED
             token, so at `temperature > 0` a confidently-`<pad>` position becomes rankable on the
             draws where it happens to sample something else — and since every other tail position
             IS excluded, those stray draws are the only rankable positions left and win the slots.
  argmax_key R10 keyed off the ARGMAX instead. A position the model believes is `<pad>` is excluded
             whatever the draw returned. Identical to `baseline` at `temperature = 0` by
             construction (there `pred` IS the argmax), which is the property that keeps S9's
             invariance rows and S11's bitwise resume untouched.
  argmax_key_greedy_tail
             `argmax_key`, plus: when the fallback fires — nothing rankable, so the trajectory is
             resolving the tail rather than ordering content — commit the ARGMAX rather than the
             draw. The fallback is a termination decision, not a search decision, and sampling it
             is what puts junk in the last steps' quota.
  r10_off    `exclude_pad_from_ranking = False`. The control, NOT a candidate: it reopens the
             truncation cascade `test_model_sample.py`'s `PadCascade` pins. It is here to show how
             much of the gap is attributable to the exclusion itself.

WHAT IS REPORTED, AND WHY `junk_tail` IS THE HEADLINE
────────────────────────────────────────────────────
`pred_len` is the last non-`<pad>` position, so ONE stray token at position 300 makes a 6-token
proof read as 301 tokens long. `junk_tail` counts the stray tokens themselves, and the two together
separate "the model cannot find the end" (many junk tokens) from "the sampler committed three of
them" (a long `pred_len` off a tiny count). `content_acc` is over the gold-length prefix only, so a
variant cannot buy length correctness with content it got wrong.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.common.schemas import MASK_ID, PAD_ID          # noqa: E402
from scmd.common.paths import load_host_config           # noqa: E402


def lcs_len(a: list[int], b: list[int]) -> int:
    """Longest common SUBSEQUENCE, the recall-oriented half of "the answer is in there somewhere".

    `difflib`'s ratio is symmetric — `2M/(len(a)+len(b))` — so a 6-token proof recovered perfectly
    inside 383 tokens of tail junk scores 0.03 and reads as "the model got it wrong". It did not:
    it got the content right and the sampler buried it. Splitting that ratio into RECALL
    (`lcs/len(gold)`, is the gold content present) and PRECISION (`lcs/len(pred)`, how much is
    around it) is what tells a length defect from a content defect, and they have opposite remedies.
    """
    if not a or not b:
        return 0
    prev = [0] * (len(b) + 1)
    for x in a:
        cur = [0]
        for j, y in enumerate(b):
            cur.append(prev[j] + 1 if x == y else max(prev[j + 1], cur[j]))
        prev = cur
    return prev[-1]


def build_variants(torch: Any) -> dict[str, Any]:
    from scmd.model.heads import carry_over_unmask
    from scmd.model.objective import encode_batch, require_arm
    from scmd.model.sample import ConfidenceSampler, Sampled, _categorical, _topk_mask

    class Patched(ConfidenceSampler):
        """`ConfidenceSampler.sample` with two independent switches. Everything else is verbatim.

        `key_on_argmax` decides WHICH prediction R10's exclusion reads. `greedy_fallback` decides
        which prediction the no-rankable-positions branch COMMITS. They are separate because they
        fix different halves: the first stops stray draws from winning ranking slots, the second
        stops them from riding in on the final steps' quota.
        """

        def __init__(self, cfg=None, *, key_on_argmax=False, greedy_fallback=False):
            super().__init__(cfg)
            self.key_on_argmax = key_on_argmax
            self.greedy_fallback = greedy_fallback

        def sample(self, model, batch, *, y_init=None, generator=None, trace=False):
            require_arm(model, causal=False, who="Patched")
            cfg = self.cfg
            if y_init is None:
                ly = int(batch["proof"].shape[1]) if "proof" in batch else int(model.cfg.ly)
                b = int(batch["target"].shape[0])
                y = torch.full((b, ly), cfg.mask_id, dtype=torch.long,
                               device=batch["target"].device)
            else:
                y = y_init.clone().long()
            enc = encode_batch(model, batch)
            masked = y == cfg.mask_id
            n0 = masked.sum(dim=1)
            resolved_at = torch.zeros_like(y)
            would_revise = forced = step = 0
            # the instrument the shipped sampler has no column for: a position committed with a
            # non-`<pad>` token whose own argmax was `<pad>`. That is the defect's signature and
            # neither `forced` nor `pad_blocked` counts it.
            against_argmax = 0
            with torch.no_grad():
                while bool(masked.any()) and step < cfg.steps:
                    step += 1
                    joint = model.decode(enc, y)
                    raw_pred = joint.argmax(dim=-1)
                    would_revise += int(((raw_pred != y) & ~masked).sum())
                    constrained = carry_over_unmask(joint, y, mask_id=cfg.mask_id)
                    probs = torch.softmax(constrained.float(), dim=-1)
                    conf, greedy = probs.max(dim=-1)
                    pred = greedy
                    if cfg.temperature > 0.0:
                        pred = _categorical(constrained.float() / cfg.temperature,
                                            generator=generator)
                        conf = probs.gather(-1, pred.unsqueeze(-1)).squeeze(-1)
                    rank = conf.masked_fill(~masked, float("-inf"))
                    key = greedy if self.key_on_argmax else pred
                    pad_pred = masked & (key == cfg.pad_id)
                    if cfg.exclude_pad_from_ranking:
                        rank = rank.masked_fill(pad_pred, float("-inf"))
                    rankable = torch.isfinite(rank).any(dim=1)
                    rank = torch.where(rankable.unsqueeze(1), rank,
                                       conf.masked_fill(~masked, float("-inf")))
                    quota = self._quota(masked.sum(dim=1), n0, step)
                    if step == cfg.steps:
                        quota = masked.sum(dim=1)
                    take = _topk_mask(rank, quota)
                    forced_now = take & ~rankable.unsqueeze(1)
                    forced += int(forced_now.sum())
                    commit = pred
                    if self.greedy_fallback:
                        commit = torch.where(~rankable.unsqueeze(1), greedy, pred)
                    against_argmax += int(
                        (take & (commit != cfg.pad_id) & (greedy == cfg.pad_id)).sum())
                    y = torch.where(take, commit, y)
                    resolved_at = torch.where(take, torch.full_like(resolved_at, step),
                                              resolved_at)
                    masked = masked & ~take
                if bool(masked.any()):
                    joint = model.decode(enc, y)
                    constrained = carry_over_unmask(joint, y, mask_id=cfg.mask_id)
                    pred = constrained.argmax(dim=-1)
                    forced += int(masked.sum())
                    y = torch.where(masked, pred, y)
                    resolved_at = torch.where(masked, torch.full_like(resolved_at, step),
                                              resolved_at)
            out = Sampled(y=y, resolved_at=resolved_at, steps_taken=step,
                          would_revise=would_revise, forced=forced)
            # `Sampled` is frozen, deliberately; this is a prototype's extra column, not a field.
            object.__setattr__(out, "against_argmax", against_argmax)
            return out

    return {"baseline": dict(key_on_argmax=False, greedy_fallback=False, exclude=True),
            "argmax_key": dict(key_on_argmax=True, greedy_fallback=False, exclude=True),
            "argmax_key_greedy_tail": dict(key_on_argmax=True, greedy_fallback=True, exclude=True),
            "r10_off": dict(key_on_argmax=False, greedy_fallback=False, exclude=False)}, Patched


def main() -> int:
    import torch

    from scmd.data.splits import load_assignment, split_indices
    from scmd.eval.smoke import load_eval_model
    from scmd.model.sample import SamplerConfig
    from scmd.train.run import RunSpec, ShardSource

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run", default="s16-scmd-lr3e4")
    ap.add_argument("--config", default="configs/pilot40m.toml")
    ap.add_argument("--max-gold-len", type=int, default=16)
    ap.add_argument("--n", type=int, default=16)
    ap.add_argument("--draws", type=int, default=2)
    ap.add_argument("--steps", type=int, default=32)
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--split", default="file")
    ap.add_argument("--chunk", type=int, default=8)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--force-local-gpu", action="store_true")
    ap.add_argument("--variants", default="",
                    help="comma-separated subset; the default runs all four")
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
        if 0 < len(ds[i].proof) <= args.max_gold_len:
            short.append(i)
        if len(short) >= args.n:
            break
    print(f"{len(short)} targets, gold <= {args.max_gold_len}", file=sys.stderr)

    model, ema, meta = load_eval_model(cfg, args.run, model_tier=spec.model_tier,
                                       device=args.device)
    batch = src(short)
    proof = batch["proof"]

    def glen(row: Any) -> int:
        nz = (row != PAD_ID).nonzero()
        return 0 if nz.numel() == 0 else int(nz[-1].item()) + 1

    lens = [glen(proof[b]) for b in range(proof.shape[0])]
    variants, Patched = build_variants(torch)
    if args.variants:
        want = [v.strip() for v in args.variants.split(",") if v.strip()]
        unknown = [v for v in want if v not in variants]
        if unknown:
            raise SystemExit(f"unknown variant(s) {unknown}; have {sorted(variants)}")
        variants = {k: variants[k] for k in want}
    out: dict[str, Any] = {"run": args.run, "n_targets": len(short), "draws": args.draws,
                           "temperature": args.temperature, "steps": args.steps,
                           "ly": int(proof.shape[1]),
                           "gold_len_mean": statistics.fmean(lens), "variants": {}}

    with ema.average_parameters(model):
        for name, kw in variants.items():
            rows: list[dict[str, Any]] = []
            s = Patched(SamplerConfig(steps=args.steps, temperature=args.temperature,
                                      exclude_pad_from_ranking=kw["exclude"]),
                        key_on_argmax=kw["key_on_argmax"],
                        greedy_fallback=kw["greedy_fallback"])
            for d in range(args.draws):
                for lo in range(0, len(short), args.chunk):
                    hi = min(lo + args.chunk, len(short))
                    sub = {k: v[lo:hi] for k, v in batch.items()}
                    g = torch.Generator(device=args.device).manual_seed(d * 1000 + lo)
                    r = s.sample(model, sub, generator=g)
                    for j in range(hi - lo):
                        b = lo + j
                        n = lens[b]
                        y = r.y[j]
                        pl = glen(y)
                        g_ids = proof[b][:n].tolist()
                        p_ids = y[:pl].tolist()
                        m = lcs_len(p_ids, g_ids)
                        pref = 0
                        for u, v in zip(p_ids, g_ids):
                            if u != v:
                                break
                            pref += 1
                        rows.append({
                            "gold_recall": m / max(n, 1),
                            "precision": m / max(pl, 1),
                            "prefix_acc": pref / max(n, 1),
                            "gold_len": n, "pred_len": pl,
                            "junk_tail": int((y[n:] != PAD_ID).sum()),
                            "content_acc": int((y[:n] == proof[b][:n]).sum()) / max(n, 1),
                            "content_exact": bool(torch.equal(y[:n], proof[b][:n])),
                            "exact": bool(torch.equal(y, proof[b])),
                            "forced": int(r.forced),
                            "against_argmax": int(getattr(r, "against_argmax", 0)),
                        })
            agg = {k: statistics.fmean(float(r[k]) for r in rows) for k in
                   ("pred_len", "junk_tail", "content_acc", "content_exact", "exact",
                    "gold_recall", "precision", "prefix_acc")}
            agg["len_exact_frac"] = statistics.fmean(
                float(r["pred_len"] == r["gold_len"]) for r in rows)
            agg["gold_len_mean"] = statistics.fmean(float(r["gold_len"]) for r in rows)
            agg["against_argmax_per_call"] = statistics.fmean(
                float(r["against_argmax"]) for r in rows)
            agg["forced_per_call"] = statistics.fmean(float(r["forced"]) for r in rows)
            agg["n_candidates"] = len(rows)
            out["variants"][name] = {"summary": agg, "rows": rows}
            print(f"  {name:24s} pred_len {agg['pred_len']:7.1f} (gold "
                  f"{agg['gold_len_mean']:.1f})  junk {agg['junk_tail']:7.2f}  "
                  f"len_exact {agg['len_exact_frac']:.3f}  content_acc {agg['content_acc']:.4f}  "
                  f"exact {agg['exact']:.3f}  vs_argmax {agg['against_argmax_per_call']:.1f}\n"
                  f"  {'':24s} recall {agg['gold_recall']:.4f}  precision {agg['precision']:.4f}  "
                  f"prefix {agg['prefix_acc']:.4f}", file=sys.stderr)

    dest = Path(args.out) if args.out else Path(cfg.data_root) / "data" / "demask_fix.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {dest}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
