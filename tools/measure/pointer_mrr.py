"""HELD-OUT GOLD-PREMISE POINTER MRR — the WL-channel campaign's MECHANISM key.

    python tools/measure/pointer_mrr.py --run sweep-s30_screen-s30-ctl --config configs/micro.toml
    python tools/measure/pointer_mrr.py --run s31-tele --config configs/pilot40m-sig-tele.toml \
        --limit 0 --out /data/scmd/data/s31_v1/tele/pointer-mrr.json

NOT A GATED MEASUREMENT ON ITS OWN — `[S30]`'s screen ranks on it and `[S31]` reads the
arm-vs-control DELTA through `eval.pointer_mrr_delta_*`; this tool only produces one arm's number
beside its per-declaration values, so the delta can be paired and bootstrapped downstream.

WHAT IT MEASURES, EXACTLY. Over the held-out complement (the same population `heldout_loss.py`
scores — `scmd.eval.heldout.heldout_design`, the complement of the three-way train intersection):
for every gold (target, premise) pair — a slot whose `V + slot` id appears in the proof labels —
the reciprocal rank of that slot when ALL of the example's slots are scored by the pointer head
against the TARGET SUMMARY (the masked mean of the target's encoder states, the same query
`MdlmObjective._ptr_aux` and GraphTokennizer's proxy both use). Zero-gold rows are EXCLUDED and
counted — 31.5% of corpus_v2 rows carry no gold slot and cannot pose the question
(`doc/graph-tokenizer-wl.md` §3b's caveat, measured here per run rather than assumed.)

Scored under EMA (`ema.average_parameters`), matching `heldout_loss.py` — the number a checkpoint
would ship with, not the raw optimizer state.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--step", type=int, default=0, help="0 = the last checkpoint")
    ap.add_argument("--limit", type=int, default=4096,
                    help="held-out rows (0 = all). 4096 ranks a screen; the full set is an [S31] "
                         "arm's committed figure")
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--micro-batch", type=int, default=32)
    ap.add_argument("--out", default="")
    # THE ARM'S OWN OVERRIDES, AND THEIR ABSENCE WAS A DEFECT THAT OUTLIVED A WHOLE CAMPAIGN.
    # `tools/sweep.py` trains each arm with `--set data.shard=... data.tokenizer=... run.model_tier=...`
    # and then scored it with the BATCH config alone, so every `[S34]` arm was measured on
    # `configs/micro.toml`'s corpus_v2/ms16k whatever it had trained on — one `design_sha` across
    # twelve arms and four shards, which is the proof rather than a coincidence. For a `dual_key`
    # arm that is fatal rather than merely untidy: corpus_v2 carries no `<sig>`, and 15848 is an
    # unrelated ordinary token under ms16k, so the readout under test was switched off during the
    # measurement of it. `run.py` refuses that pairing at TRAINING time; this path never reaches
    # that guard, so the flag is what makes the refusal reachable here too.
    ap.add_argument("--set", dest="sets", action="append", default=[],
                    metavar="KEY=VALUE", help="config override, repeatable — the arm's own\n"
                         "`data.shard` / `data.tokenizer` / `run.model_tier`, exactly as `--set`\n"
                         "means to `scmd.train.run`")
    args = ap.parse_args()

    import torch

    from scmd.common.paths import load_host_config
    from scmd.data.splits import load_assignment
    from scmd.eval.heldout import heldout_design
    from scmd.eval.smoke import load_eval_model
    from scmd.model.objective import encode_batch
    from scmd.train import ckpt as ckpt_mod
    from scmd.train.run import RunPaths, RunSpec, ShardSource

    cfg = load_host_config()
    spec = RunSpec.load(Path(args.config), tuple(args.sets))
    src = ShardSource.from_host(cfg, spec, device=args.device)
    decls = src.base.reader.decls
    design = heldout_design(decls, load_assignment(cfg.shard_root / spec.shard),
                            arm=spec.arm, m=1, epoch=0, run_seed=spec.seed,
                            limit=args.limit, micro_batch=args.micro_batch,
                            shard=spec.shard)
    src.set_epoch(design.epoch)

    step = args.step
    if not step:
        stems = ckpt_mod.list_checkpoints(RunPaths(cfg.run_dir(args.run)).ckpt)
        if not stems:
            raise SystemExit(f"no checkpoint under run {args.run}")
        step = max(int(p.stem.split("_")[-1]) for p in stems)
    model, ema, meta = load_eval_model(cfg, args.run, model_tier=spec.model_tier,
                                       device=args.device, step=step)
    model.eval()

    v = int(model.cfg.vocab_size)
    t0 = time.time()
    rr_sum, n_pairs, n_zero_gold, n_rows = 0.0, 0, 0, 0
    rr_mid_sum = [0.0]
    strata: dict[str, list[float]] = {"target_pointed": [0.0, 0], "proof_only": [0.0, 0]}
    per_decl: dict[str, float] = {}
    with torch.no_grad(), ema.average_parameters(model):
        for ci, ch in enumerate(design.chunks):
            batch = src(list(ch.rows))
            # `ShardSource.__call__`'s keep-filter drops collate's `decls` key (run.py:788), so the
            # per-declaration dict below was silently empty for every run until 2026-08-22 — found
            # by the ceiling review's code pass. The item itself carries the truth, and per-epoch
            # assembly is deterministic per (epoch, row), so a second `ds[i]` is the same example.
            decl_list = [getattr(src.ds[int(i)], "decl", None) for i in ch.rows]
            enc = encode_batch(model, batch)
            lt = int(batch["target"].shape[1])
            tmask = batch["target_mask"].unsqueeze(-1).to(enc.mem.dtype)
            tsum = (enc.mem[:, :lt] * tmask).sum(1) / tmask.sum(1).clamp(min=1.0)
            scores = model.ptr.logits(tsum.unsqueeze(1), enc.pooled, enc.slot_mask).squeeze(1)
            proof = batch["proof"]
            k = int(enc.slot_mask.shape[1])
            is_ptr = (proof >= v) & (proof < v + k)
            # corpus_v5c stratum: a gold slot the TARGET also points at is visible to the query by
            # design (ruling 3 keeps it as legitimate information), so it is reported apart from
            # the proof-only slots. The headline is unchanged; a target-pointer shard's MRR is not
            # comparable with a text-target shard's, and the report says so.
            tgt = batch["target"]
            t_is_ptr = (tgt >= v) & (tgt < v + k)
            # rank = 1 + number of real slots scoring strictly higher than the gold slot
            for b in range(proof.shape[0]):
                slots = sorted(set((proof[b][is_ptr[b]] - v).tolist()))
                t_slots = set((tgt[b][t_is_ptr[b]] - v).tolist())
                decl = decl_list[b]
                n_rows += 1
                if not slots:
                    n_zero_gold += 1
                    continue
                row = scores[b]
                rrs = []
                for g in slots:
                    rank = 1 + int((row > row[g]).sum())
                    # Optimistic under exact ties (a slot tying gold does not count against it);
                    # kept as the headline for continuity with the [S30] screen. The mid-tie rank
                    # is reported beside it because byte-identical sibling premises produce exactly
                    # equal logits, and there the two conventions genuinely differ.
                    ties = int((row == row[g]).sum()) - 1
                    rank_mid = rank + ties / 2.0
                    rrs.append(1.0 / rank)
                    rr_sum += 1.0 / rank
                    strat = "target_pointed" if g in t_slots else "proof_only"
                    strata[strat][0] += 1.0 / rank
                    strata[strat][1] += 1
                    rr_mid_sum[0] += 1.0 / rank_mid
                    n_pairs += 1
                if decl is not None:
                    per_decl[decl] = sum(rrs) / len(rrs)
            if ci % 20 == 0:
                print(f"  chunk {ci}/{len(design.chunks)} · pairs {n_pairs} · "
                      f"{time.time() - t0:.0f}s", file=sys.stderr)

    mrr = rr_sum / n_pairs if n_pairs else 0.0
    out = {"run": args.run, "step": step, "config": args.config,
           # WHAT WAS ACTUALLY SCORED, not merely which config file was named. The [S34] defect was
           # invisible in the artifact precisely because only `config` was recorded: every arm said
           # `configs/micro.toml` and looked consistent. These three make the population legible.
           "sets": list(args.sets), "scored_shard": spec.shard, "scored_tokenizer": spec.tokenizer,
           # THE HOST, WITHOUT WHICH THE CROSS-HOST REFUSAL DOWNSTREAM CANNOT FIRE.
           # `pointer_mrr_delta.compare` refuses a comparison whose two sides were measured on
           # different machines — GAP-M7-008 measured 11 of 200 targets flipping on an IDENTICAL
           # checkpoint — but the guard reads `a_host and c_host and a_host != c_host`, and this
           # pass never wrote the key, so both sides were `None` and the refusal was dead code.
           # It is the guard `[S33]`/`[S34]` lean on hardest, node1's card being out.
           "host": cfg.name,
           "mrr": round(mrr, 6), "mrr_midtie": round(rr_mid_sum[0] / n_pairs, 6) if n_pairs else 0.0,
           "mrr_by_stratum": {k: {"pairs": int(v_[1]), "mrr": round(v_[0] / v_[1], 6) if v_[1] else None}
                              for k, v_ in strata.items()},
           "stratum_note": "target_pointed = gold slots the target also points at (visible to the "
                           "query by design on a target-pointer shard, corpus_v5c ruling 3); not "
                           "comparable across shards with different target label schemes",
           "n_pairs": n_pairs, "n_rows": n_rows,
           "n_zero_gold": n_zero_gold, "zero_gold_frac": round(n_zero_gold / max(1, n_rows), 6),
           "design_sha": design.design_sha, "ema": True,
           "model_tier": spec.model_tier, "wall_s": round(time.time() - t0, 1),
           "per_decl": {k2: round(v2, 6) for k2, v2 in sorted(per_decl.items())}}
    dest = Path(args.out) if args.out else (
        Path(cfg.data_root) / "data" / "pointer_mrr" / f"{args.run}.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"MRR {mrr:.6f} over {n_pairs} gold pairs ({n_zero_gold}/{n_rows} zero-gold rows "
          f"excluded) -> {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
