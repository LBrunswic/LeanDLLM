"""SLOT BUCKETS — is a heterogeneously-sized premise slot worth building, and is it even legal?

    python tools/measure/slot_buckets.py
    python tools/measure/slot_buckets.py --shard corpus_v2 --out /tmp/buckets.json

NOT A GATED MEASUREMENT. Pure CPU: it reads the committed shard's `premise_len` array and S2/S3's
records for the premise universe. No Lean, no GPU, no model.

WHY IT EXISTS
-------------
A premise slot is `Lp = 80` wide and its REST is capped at `Lp - NAME_LP = 72`, of which the mean
gold slot uses 23.39 tokens (`tests/unit/test_measure_corpus_shape.py`). `references/gpu/notes/
packing.md` prices removing that waste at a measured **1.866x** on the whole step — the largest
unclaimed win in the GPU KB — and names its one unpriced risk: *"`torch.compile` contributes 1.19x
on this model precisely because every shape is static by construction, and packing makes the batch's
total length vary per step."*

BUCKETING IS THE VERSION THAT DODGES THAT RISK: a small ladder of FIXED slot widths keeps every
shape static (one compiled variant per width) while recovering most of the pad. `scmd/model/
encoder.py:169` already folds K into the batch — the reshape is `(B*K, Lp)` — so a micro-batch
POOLS `32 x 64 = 2,048` slots, and per-bucket counts concentrate far more tightly there than they
would per example. That pooling is what makes fixed capacities viable, and it is the design point
this pass exists to price.

THE THING THAT CAN KILL IT, MEASURED FIRST
------------------------------------------
`scmd/data/assemble.py:7-9` records §7.1 calling a uniform slot permutation MANDATORY — *"else the
pointer head learns position priors — true dependencies must be uniform over slots"* — and
`gold_slot_histogram` tests it by chi-square against a committed reference at 1e-9
(`tests/unit/test_data_assemble.py:131-148`).

**Grouping slots by length puts gold premises non-uniformly over slot positions whenever gold and
distractor length distributions differ.** Then bucket membership is a partial classifier for which
slot holds the answer — GAP-M2-003's suffix tell (82.9% suffixed against mathlib's 7.35%) in a new
costume, and the project has paid for that shape once already. So section 1 of the output is the
separation between the two length distributions, and everything after it is conditional on that
separation being small.

Note what the model does NOT object to. S9's architectural invariance (`perm_rel_err_fp64` 2.5e-16
against a 1e-12 bar) holds under ANY slot permutation, and no encoder layer sees across slots, so a
length-derived slot ORDER violates nothing there. The hazard is entirely on the data side.

THE COST MODEL, STATED RATHER THAN ASSUMED
------------------------------------------
Step time is interpolated from `packing.md`'s three MEASURED points at the shipped geometry
(`Lp = 80` -> 229.95 ms, `Lp = 48` -> 152.27 ms, `Lp = 35` -> 123.23 ms, each compile+flex on
node1's card). Those are very nearly linear in `Lp`; the fitted line and its residuals are reported
beside every projection, so a reader can see how much of the answer is the fit. A bucketed geometry
is priced at its MEAN ALLOCATED width, which is what the encoder actually pays.
"""
from __future__ import annotations

import argparse
import json
import socket
import sys
import time
from argparse import RawDescriptionHelpFormatter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

#: `references/gpu/notes/packing.md`, the `batch6_pack` group. Measured, not modelled.
PACKING_POINTS = ((80, 229.95), (48, 152.27), (35, 123.23))

#: Candidate ladders. The single-width rungs are controls: `(80,)` is what ships.
LADDERS = ((80,), (40, 80), (32, 56, 80), (24, 48, 80), (32, 48, 64, 80), (24, 40, 56, 80))

#: `scmd/model/encoder.py:169` reshapes to `(B*K, Lp)`, so a micro-batch pools this many slots.
#: 32 is `configs/pilot40m.toml`'s effective micro-batch ladder entry; 64 is `K_MAX`.
POOL = 32 * 64


def fit_line(points):
    """Least squares `ms = a + b*Lp` over the measured packing points."""
    n = len(points)
    sx = sum(p[0] for p in points)
    sy = sum(p[1] for p in points)
    sxx = sum(p[0] * p[0] for p in points)
    sxy = sum(p[0] * p[1] for p in points)
    b = (n * sxy - sx * sy) / (n * sxx - sx * sx)
    a = (sy - b * sx) / n
    resid = [(x, y, round(a + b * x - y, 3)) for x, y in points]
    return a, b, resid


def dist(vals) -> dict:
    import numpy as np
    a = np.asarray(vals, dtype=np.float64)
    if not a.size:
        return {}
    return {"n": int(a.size), "mean": round(float(a.mean()), 4),
            "std": round(float(a.std()), 4),
            "p50": float(np.percentile(a, 50)), "p90": float(np.percentile(a, 90)),
            "p99": float(np.percentile(a, 99)), "max": float(a.max())}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=RawDescriptionHelpFormatter)
    ap.add_argument("--shard", default="corpus_v2")
    ap.add_argument("--tokenizer", default="ms16k")
    ap.add_argument("--signature-tokens", type=int, nargs="*", default=[0, 9, 15, 22, 35],
                    help="signature sizes to re-price the packing prize at; the defaults are "
                         "signature_tokens.py's measured head_sockets / depth8 / depth16 / full")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    import numpy as np

    from scmd.common.paths import load_host_config
    from scmd.data.cli import premise_universe
    from scmd.data.premise import SOURCE, premise_rest
    from scmd.data.shard import ShardReader
    from scmd.lean.corpus import DEPS_DIR, EXTRACT_DIR
    from scmd.tok.align import encode_continuation
    from scmd.tok.pure import PureTokenizer

    t0 = time.time()
    cfg = load_host_config()
    r = ShardReader(cfg.shard_root / args.shard)
    g = r.manifest.geometry
    rest_cap = g.lp - g.name_lp

    # ── the GOLD population: measured, exact, citation-weighted by construction ─────────────────
    gold = np.asarray(r._a["premise_len"], dtype=np.int64)   # noqa: SLF001 — arrays are the API

    # ── the DISTRACTOR population: every premise the tiers can draw, tokenised the same way ─────
    # Distractor draws are not citation-weighted (that is the whole point of the tiers), so the
    # universe taken UNWEIGHTED is the right proxy. The control that this proxy is sound is that
    # the same universe, weighted BY citation count, must reproduce the gold array's mean.
    types, cited = premise_universe(Path(cfg.corpus_root) / EXTRACT_DIR / "records.jsonl",
                                    Path(cfg.corpus_root) / DEPS_DIR / "deps.jsonl")
    tk = PureTokenizer.from_artifact(args.tokenizer)
    uni_len, uni_w = [], []
    for i, (name, (pp, src)) in enumerate(sorted(types.items())):
        n = len(encode_continuation(tk, premise_rest(name, pp, style=SOURCE, stmt_source=src)))
        uni_len.append(min(n, rest_cap))
        uni_w.append(cited.get(name, 0))
        if i and i % 20000 == 0:
            print(f"  {i}/{len(types)}  {time.time() - t0:.0f}s", file=sys.stderr)
    uni = np.asarray(uni_len, dtype=np.int64)
    w = np.asarray(uni_w, dtype=np.float64)
    weighted_mean = float((uni * w).sum() / max(1.0, w.sum()))

    # ── 1. THE LEAKAGE TEST ──────────────────────────────────────────────────────────────────────
    # If a length-derived bucket assignment separates gold from distractor, bucket membership is a
    # partial classifier for the answer and the idea stops here.
    pooled_std = float(np.sqrt((gold.var() + uni.var()) / 2.0))
    cohen_d = float((gold.mean() - uni.mean()) / pooled_std) if pooled_std else 0.0
    leakage = {
        "gold_slot_rest_tokens": dist(gold),
        "distractor_universe_rest_tokens": dist(uni),
        "control_weighted_universe_mean_vs_gold_mean": {
            "citation_weighted_universe_mean": round(weighted_mean, 4),
            "gold_array_mean": round(float(gold.mean()), 4),
            "note": ("these two measure the same quantity two ways — if they disagree, the "
                     "universe is not a sound proxy for what fills a slot and nothing below holds"),
        },
        "cohens_d_gold_vs_distractor": round(cohen_d, 4),
        "per_bucket_gold_share": {},
    }
    for ladder in LADDERS:
        if len(ladder) == 1:
            continue
        key = "/".join(map(str, ladder))
        rows = []
        for i, hi in enumerate(ladder):
            lo = 0 if i == 0 else ladder[i - 1]
            gshare = float(((gold > lo) & (gold <= hi)).mean())
            dshare = float(((uni > lo) & (uni <= hi)).mean())
            rows.append({"bucket": hi, "gold_frac": round(gshare, 6),
                         "distractor_frac": round(dshare, 6),
                         # >1 means gold is ENRICHED in this bucket: the tell, quantified.
                         "enrichment": round(gshare / dshare, 4) if dshare else None})
        leakage["per_bucket_gold_share"][key] = rows

    # ── 2. LADDERS: occupancy, mean allocated width, spill under pooled fixed capacities ─────────
    a, b, resid = fit_line(PACKING_POINTS)
    base_ms = a + b * g.lp

    def price(mean_width: float) -> dict:
        ms = a + b * mean_width
        return {"mean_allocated_width": round(mean_width, 4),
                "projected_step_ms": round(ms, 3),
                "speedup_vs_shipped": round(base_ms / ms, 4)}

    rng = np.random.default_rng(0)
    ladders = {}
    for ladder in LADDERS:
        key = "/".join(map(str, ladder))
        # A slot is assigned the SMALLEST rung that holds it; anything above the top rung is
        # truncated exactly as `dataset.py:193` truncates today.
        alloc = np.full(gold.shape, ladder[-1], dtype=np.int64)
        for hi in reversed(ladder):
            alloc[gold <= hi] = hi
        occupancy = {str(hi): round(float((alloc == hi).mean()), 6) for hi in ladder}

        # Spill: with capacities FIXED at the pooled (B*K) level, how often does a real draw
        # exceed its bucket's reservation? Reservations are set at the population rate plus a
        # margin; the reported number is the fraction of pools in which some bucket overflows.
        spill = {}
        n_pool = 400
        draws = rng.choice(alloc, size=(n_pool, POOL), replace=True)
        for margin in (0.00, 0.02, 0.05, 0.10):
            over = np.zeros(n_pool, dtype=bool)
            for hi in ladder:
                cap = int(np.ceil(float((alloc == hi).mean()) * POOL * (1 + margin)))
                over |= (draws == hi).sum(axis=1) > cap
            spill[f"margin_{margin:.2f}"] = round(float(over.mean()), 6)

        ladders[key] = {"occupancy": occupancy,
                        "truncated_frac": round(float((gold > ladder[-1]).mean()), 6),
                        **price(float(alloc.mean())),
                        "pool_overflow_frac_by_capacity_margin": spill}

    # ── 3. THE INTERACTION WITH A SIGNATURE CHANNEL ──────────────────────────────────────────────
    # Signature tokens and slot-shrinking are two uses of the SAME pad. Adding k tokens to every
    # slot raises the width each one needs and shrinks the packing prize by exactly that much.
    interaction = {}
    best = min((v["mean_allocated_width"], k) for k, v in ladders.items() if k != "80")
    best_key = best[1]
    for k in args.signature_tokens:
        alloc = np.full(gold.shape, 80, dtype=np.int64)
        ladder = tuple(int(x) for x in best_key.split("/"))
        for hi in reversed(ladder):
            alloc[gold + k <= hi] = hi
        interaction[f"signature_{k}_tokens"] = {
            "ladder": best_key,
            **price(float(alloc.mean())),
            "slots_no_longer_fitting_top_rung": round(float((gold + k > ladder[-1]).mean()), 6),
        }

    doc = {
        "shard": args.shard,
        "corpus_id": r.manifest.corpus_id,
        "geometry": {"lp": g.lp, "name_lp": g.name_lp, "rest_cap": rest_cap, "k_max": g.k_max},
        "pool_slots": POOL,
        "leakage": leakage,
        "ladders": ladders,
        "signature_interaction": interaction,
        "cost_model": {
            "measured_points_lp_ms": [list(p) for p in PACKING_POINTS],
            "source": "references/gpu/notes/packing.md, batch6_pack, compile+flex on node1",
            "fit": {"intercept_ms": round(a, 4), "slope_ms_per_lp": round(b, 4)},
            "residuals_lp_measured_fitminus": [list(x) for x in resid],
            "shipped_step_ms_from_fit": round(base_ms, 3),
            "caveat": ("a bucketed geometry is priced at its MEAN ALLOCATED width. That treats "
                       "cost as linear in Lp, which the three measured points support over "
                       "[35, 80] but which cannot hold for the attention term alone; the residuals "
                       "above are how much slack that leaves."),
        },
        "rule": ("`enrichment` > 1 means gold premises are over-represented in a bucket relative "
                 "to the distractor universe. Any ladder whose enrichment departs materially from "
                 "1.0 makes bucket membership a partial classifier for the gold slot and is "
                 "refused on §7.1's uniform-permutation requirement, whatever it saves."),
        "host": socket.gethostname(),
        "wall_s": round(time.time() - t0, 1),
    }

    out = Path(args.out) if args.out else (
        Path(cfg.data_root) / "data" / "signature_keys" / "slot_buckets.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(f"\nwrote {out}", file=sys.stderr)
    print(f"  gold mean {gold.mean():.2f}  distractor mean {uni.mean():.2f}  "
          f"cohen d {cohen_d:+.4f}", file=sys.stderr)
    print(f"  control: weighted universe {weighted_mean:.2f} vs gold {gold.mean():.2f}",
          file=sys.stderr)
    for k, v in ladders.items():
        print(f"  {k:16s} mean width {v['mean_allocated_width']:6.2f}  "
              f"speedup {v['speedup_vs_shipped']:.3f}x  "
              f"trunc {v['truncated_frac']:.4f}  "
              f"pool overflow @5% margin {v['pool_overflow_frac_by_capacity_margin']['margin_0.05']}",
              file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
