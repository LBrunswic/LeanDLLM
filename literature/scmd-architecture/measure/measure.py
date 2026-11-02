#!/usr/bin/env python
"""Measurement pass for literature/scmd-architecture.

NOT A GATED MEASUREMENT. Reads corpus_v5b and the small-vocabulary study's artifacts under
$data_root and writes only beside this file, under out/. No figure here is an [m] for SCMD's
reports; they size proposals and nothing else.

Run (node1):
    PYTHONNOUSERSITE=1 ~/miniconda3/envs/scmd/bin/python measure.py [--freq]
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

SHARD = Path("/data/scmd/shards/corpus_v5b")
TOK = Path("/data/scmd/tok")
OUT = Path(__file__).resolve().parent / "out"
QS = (50, 75, 90, 95, 99, 99.9)

# Held-out length of the 2,025-row line-respecting template vocabulary (both-T2L-900) as a
# fraction of the constitutional base, from doc/type-tok-2026-09-25.md on tok/v5c-small-vocab.
T2L_STMT, T2L_PROOF = 0.703, 0.735

# Measured pins the cost model is validated against (scmd/model/scmd.py docstring, compile+flex):
# ms/step, MFU, micro-batch, against node1's 161.4 TFLOPS bf16 peak.
PINS = {
    "pilot": dict(d=512, n_enc=4, n_dec=6, ms=229.09, mfu=0.559, batch=32),
    "main": dict(d=768, n_enc=6, n_dec=8, ms=164.34, mfu=0.602, batch=8),
}
PEAK_TFLOPS = 161.4


def pct(v, qs=QS):
    return {f"p{q}": float(np.percentile(v, q)) for q in qs} | {"mean": float(np.mean(v)),
                                                              "max": float(np.max(v))}


def params(d, n_enc, n_dec, vocab, lt, lp, ly):
    """ScmdConfig.expected_params(), base model (no gnn/sig/dual channels)."""
    dd = d * d
    emb = d * (vocab + max(lt, lp) + ly + 2)
    return emb + n_enc * (4 * d + 12 * dd) + n_dec * (6 * d + 16 * dd) + 4 * d + 3 * dd + 1, emb


def enc_flops(lengths_sum, lengths_sq_sum, d):
    """One encoder layer, forward, mult-add = 2 FLOPs. Linear terms: 4 attention projections and
    an 8d^2 FFN per token; quadratic term: scores and the weighted sum, per sequence."""
    return 24 * lengths_sum * d * d + 4 * lengths_sq_sum * d


def dec_flops(n, m, d):
    """One decoder layer: self-attention + FFN on n positions, cross-attention to m keys. The
    memory's K/V projections are recomputed in every layer (4 m d^2), which is the large term."""
    return 24 * n * d * d + 4 * n * n * d + 4 * n * d * d + 4 * m * d * d + 4 * n * m * d


def example_flops(d, n_enc, n_dec, lt, ly, k, lp):
    """Forward+backward FLOPs of one example on a dense canvas (pad positions are computed)."""
    e = enc_flops(lt + k * lp, lt * lt + k * lp * lp, d)
    return 3 * (n_enc * e + n_dec * dec_flops(ly, lt + k * lp, d))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--freq", action="store_true", help="token-frequency pass (slow, ~minutes)")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    res: dict = {"note": "NOT A GATED MEASUREMENT", "shard": str(SHARD)}

    # ── 1. corpus_v5b, per row ────────────────────────────────────────────────────────────────
    manifest = json.loads((SHARD / "manifest.json").read_text())
    atlas_meta = json.loads((SHARD / "atlas.json").read_text())
    z = np.load(SHARD / "atlas.npz")
    n = int(manifest["n_examples"])
    assert z["target_len"].shape[0] == n == 698736, (z["target_len"].shape, n)
    res["n_examples"] = n
    res["corpus_id"] = manifest["corpus_id"][:16]
    libs = atlas_meta["tables"]["library"]
    lib = z["library"]
    res["rows_per_library"] = {libs[i]: int((lib == i).sum()) for i in range(len(libs))}

    cols = ["target_len", "proof_len", "n_premises", "max_premise_len", "sum_premise_len",
            "n_spans", "n_prem_uses", "type_atoms", "proof_atoms", "prem_atoms_max",
            "prem_atoms_sum", "n_tactics", "tactic_max_depth", "proof_lines", "type_depth",
            "type_dag_nodes", "n_used_constants"]
    c = {k: z[k].astype(np.int64) for k in cols}
    res["percentiles_all"] = {k: pct(v) for k, v in c.items()}
    res["percentiles_by_library"] = {
        libs[i]: {k: pct(c[k][lib == i]) for k in ("target_len", "proof_len", "n_premises",
                                                   "type_atoms", "proof_atoms", "n_tactics")}
        for i in range(len(libs))}
    t, y, k_gold = c["target_len"], c["proof_len"], c["n_premises"]
    res["tokens_ms16k"] = {"target": int(t.sum()), "proof": int(y.sum()),
                           "premise_gold": int(c["sum_premise_len"].sum())}
    res["zero_gold_frac"] = float((k_gold == 0).mean())
    res["term_mode_frac"] = float(z["is_term_mode"].mean())
    res["pointer_share_ms16k"] = float(c["n_prem_uses"].sum() / y.sum())
    res["atoms_per_ms16k_token"] = {"target": float(c["type_atoms"].sum() / t.sum()),
                                    "proof": float(c["proof_atoms"].sum() / y.sum())}

    buckets = [(0, 8), (8, 16), (16, 32), (32, 64), (64, 128), (128, 256), (256, 512),
               (512, 1024), (1024, 1 << 20)]
    res["proof_len_buckets_ms16k"] = [
        {"range": [lo, hi], "rows": float(((y > lo) & (y <= hi)).mean()),
         "token_mass": float(y[(y > lo) & (y <= hi)].sum() / y.sum()),
         "mean_n_premises": float(k_gold[(y > lo) & (y <= hi)].mean()),
         "mean_n_tactics": float(c["n_tactics"][(y > lo) & (y <= hi)].mean())}
        for lo, hi in buckets]

    # Premise (slot) lengths over all gold slots, ms16k. The distractor-fill model below draws
    # from this distribution, which is what the per-epoch assembler samples from in spirit.
    plen = np.fromfile(SHARD / "premise_len.u16", dtype="<u2").astype(np.int64)
    res["premise_slot_len_ms16k"] = pct(plen) | {"n_slots": int(plen.size)}

    def mean_clip(v, cap):
        return float(np.minimum(v, cap).mean())

    # ── 2. fixed-canvas geometries, ms16k units ───────────────────────────────────────────────
    def geometry_row(name, lt, ly, k, lp, tt, yy, kk, pmax, psum, slot_len, unit):
        fit = (tt <= lt) & (yy <= ly) & (kk <= k) & (pmax <= lp)
        fill = mean_clip(slot_len, lp)                       # a distractor slot's real tokens
        real_mem = tt[fit] + psum[fit] + (k - kk[fit]) * fill
        return {"name": name, "unit": unit, "lt": lt, "ly": ly, "k": k, "lp": lp,
                "memory_keys": lt + k * lp,
                "rows_fit": float(fit.mean()),
                "proof_token_mass_fit": float(yy[fit].sum() / yy.sum()),
                "decoder_pad_share": float(1 - yy[fit].mean() / ly),
                "encoder_pad_share": float(1 - real_mem.mean() / (lt + k * lp)),
                "encoder_pad_share_gold_only": float(
                    1 - (tt[fit] + psum[fit]).mean() / (lt + k * lp))}

    ms = dict(tt=t, yy=y, kk=k_gold, pmax=c["max_premise_len"], psum=c["sum_premise_len"],
              slot_len=plen, unit="ms16k")
    res["geometries_ms16k"] = [geometry_row(nm, *g, **ms) for nm, g in {
        "shipped": (128, 384, 64, 80), "pilot_v5": (384, 1024, 32, 80),
        "k32": (128, 384, 32, 80), "wide": (512, 2048, 64, 256)}.items()]

    # ── 3. constitutional units ───────────────────────────────────────────────────────────────
    # (a) the study's own streams: one line per statement / proof, one char per lexeme, names 'P'.
    streams = {}
    for kind in ("stmt", "proof"):
        lens, names = [], 0
        for part in ("train", "held"):
            with open(TOK / "type_tok_v1" / f"{kind}.{part}.txt", encoding="utf-8") as fh:
                for line in fh:
                    s = line.rstrip("\n")
                    lens.append(len(s))
                    names += s.count("P")
        lens = np.asarray(lens, dtype=np.int64)
        streams[kind] = pct(lens) | {
            "n": int(lens.size), "lexemes": int(lens.sum()),
            "name_share": float(names / lens.sum()),
            "fit": {str(b): float((lens <= b).mean()) for b in (64, 128, 256, 512, 1024)}}
    res["constitutional_base_streams"] = streams
    res["t2l_900"] = json.loads((TOK / "type_tok_v1" / "bpe_t2l.json").read_text())["both-T2L-900"]
    t2l = res["t2l_900"]
    res["reference_share_t2l"] = {k: t2l[k]["holes"] / t2l[k]["cost"] for k in ("stmt", "proof")}

    # (b) premise types in base lexemes, every declaration (a slot holds a premise's statement).
    lens_all = json.loads((TOK / "syntax_budget_v1" / "lens.json").read_text())
    type_lex = np.asarray([v["lexemes"] for v in lens_all.values()], dtype=np.int64)
    del lens_all
    res["premise_type_lexemes"] = pct(type_lex) | {
        "n": int(type_lex.size),
        "fit": {str(b): float((type_lex <= b).mean()) for b in (32, 64, 96, 128, 256, 512)}}

    # (c) joint coverage needs per-ROW units: `units.py` lexes every declaration with the study's
    # lexer and scores it under the study's 2,025-row vocabulary, then joins to rows by name.
    u = np.load(OUT / "units.npz")
    assert bool(u["joined"].all()), "a v5b row has no record"
    tu, yu = u["t_cost"].astype(np.int64), u["y_cost"].astype(np.int64)
    slot_u = u["slot_flat"].astype(np.int64)
    missing = (u["n_deps"] - u["n_slots_known"]).astype(np.int64)
    # 17% of gold slots are environment-generated names with no source statement; they are
    # charged the mean slot, and the row maximum is a lower bound for the rows that have one.
    pu_sum = (u["slot_sum"] + missing * slot_u.mean()).astype(np.int64)
    pu_max = u["slot_max"].astype(np.int64)
    k_units = u["n_deps"].astype(np.int64)
    res["units_join"] = json.loads((OUT / "units.json").read_text())
    res["units_join"]["n_deps_equals_shard_n_premises"] = float((k_units == k_gold).mean())
    res["per_row_units"] = {
        "target_base": pct(u["t_base"]), "target": pct(tu), "proof_base": pct(u["y_base"]),
        "proof": pct(yu), "slot_max": pct(pu_max[pu_max > 0]), "slot_any_gold": pct(slot_u),
        "slot_fit": {str(b): float((slot_u <= b).mean()) for b in (32, 48, 64, 96, 128, 256)},
        "tokens": {"target": int(tu.sum()), "proof": int(yu.sum()),
                   "gold_slots": int(pu_sum.sum())},
        "reference_share": {"target": float(u["t_names"].sum() / tu.sum()),
                            "proof": float(u["y_names"].sum() / yu.sum())},
        "layout_share_of_proof": float(u["y_layout"].sum() / yu.sum()),
        "by_library": {libs[i]: {"target": pct(tu[lib == i]), "proof": pct(yu[lib == i])}
                       for i in range(len(libs))}}
    res["units_per_ms16k_token"] = {"target": float(tu.sum() / t.sum()),
                                    "proof": float(yu.sum() / y.sum())}
    cu = dict(tt=tu, yy=yu, kk=k_gold, pmax=pu_max, psum=pu_sum, slot_len=slot_u, unit="T2L")
    cands = {"A 96/96/16/64": (96, 96, 16, 64), "B 128/128/32/64": (128, 128, 32, 64),
             "C 256/256/32/96": (256, 256, 32, 96), "D 256/256/32/128": (256, 256, 32, 128),
             "E 256/256/48/128": (256, 256, 48, 128), "F 256/512/48/128": (256, 512, 48, 128),
             "G 512/1024/64/256": (512, 1024, 64, 256)}
    res["geometries_units"] = [geometry_row(nm, *g, **cu) for nm, g in cands.items()]

    # Buckets: each row padded to the smallest rung that holds it, instead of to one canvas.
    rungs = np.array([16, 32, 64, 128, 256, 512, 1024])

    def bucket_pad(v, cap):
        vv = v[v <= cap]
        r = rungs[np.searchsorted(rungs, vv, side="left").clip(max=len(rungs) - 1)]
        return float(1 - vv.sum() / r.sum()), float(1 - vv.mean() / cap)
    res["bucketing"] = {}
    for nm, v, cap in (("proof_units", yu, 1024), ("target_units", tu, 1024),
                       ("proof_ms16k", y, 1024), ("target_ms16k", t, 1024)):
        b, f = bucket_pad(v, cap)
        res["bucketing"][nm] = {"cap": cap, "pad_share_bucketed": b, "pad_share_fixed_canvas": f,
                                "rows_within_cap": float((v <= cap).mean())}

    # ── 4. cost model ─────────────────────────────────────────────────────────────────────────
    val = {}
    for nm, p in PINS.items():
        model = example_flops(p["d"], p["n_enc"], p["n_dec"], 128, 384, 64, 80)
        meas = p["ms"] / 1e3 * p["mfu"] * PEAK_TFLOPS * 1e12 / p["batch"]
        val[nm] = {"model_gflops": model / 1e9, "measured_gflops": meas / 1e9,
                   "ratio": model / meas}
    val["main_over_pilot"] = {"model": val["main"]["model_gflops"] / val["pilot"]["model_gflops"],
                              "measured": val["main"]["measured_gflops"]
                              / val["pilot"]["measured_gflops"]}
    res["cost_model_validation"] = val
    e = enc_flops(128 + 64 * 80, 128 ** 2 + 64 * 80 ** 2, 512) * 4
    dcd = dec_flops(384, 5248, 512) * 6
    res["shipped_pilot_split"] = {
        "encoder_share": e / (e + dcd), "decoder_share": dcd / (e + dcd),
        "decoder_memory_kv_share": 6 * 4 * 5248 * 512 ** 2 / (e + dcd),
        "decoder_cross_scores_share": 6 * 4 * 384 * 5248 * 512 / (e + dcd)}

    def packed_cost(d, n_enc, n_dec, tt, yy, kk, psum, k, fill, fit):
        """Mean forward+backward FLOPs per example when only REAL tokens are computed."""
        mem = tt[fit] + psum[fit] + (k - kk[fit]) * fill
        # quadratic terms use the mean slot length; they are a few percent of the total
        sq = tt[fit] ** 2 + k * fill ** 2
        enc = 24 * mem * d * d + 4 * sq * d
        n_ = yy[fit]
        dec = 24 * n_ * d * d + 4 * n_ * n_ * d + 4 * n_ * d * d + 4 * mem * d * d + 4 * n_ * mem * d
        return float((3 * (n_enc * enc + n_dec * dec)).mean())

    shipped = example_flops(512, 4, 6, 128, 384, 64, 80)
    table = []
    for unit, tt, yy, kk, pmax, psum, slot, geoms in (
            ("ms16k", t, y, k_gold, c["max_premise_len"], c["sum_premise_len"], plen,
             {"shipped": (128, 384, 64, 80), "k32": (128, 384, 32, 80)}),
            ("T2L", tu, yu, k_gold, pu_max, pu_sum, slot_u, cands)):
        for nm, (lt, ly, k, lp) in geoms.items():
            fit = (tt <= lt) & (yy <= ly) & (kk <= k) & (pmax <= lp)
            dense = example_flops(512, 4, 6, lt, ly, k, lp)
            packed = packed_cost(512, 4, 6, tt, yy, kk, psum, k, mean_clip(slot, lp), fit)
            table.append({"unit": unit, "name": nm, "dense_gflops": dense / 1e9,
                          "dense_vs_shipped": dense / shipped,
                          "packed_gflops": packed / 1e9, "packed_vs_shipped": packed / shipped,
                          "packing_gain": dense / packed})
    res["cost_by_geometry_pilot_body"] = table

    shapes = []
    for nm, (d, ne, nd) in {"pilot 512/4+6": (512, 4, 6), "512/6+6": (512, 6, 6),
                            "512/8+4": (512, 8, 4), "512/10+2": (512, 10, 2),
                            "512/4+10": (512, 4, 10), "448/6+8": (448, 6, 8),
                            "384/8+12": (384, 8, 12), "640/6+6": (640, 6, 6),
                            "768/4+6": (768, 4, 6), "main 768/6+8": (768, 6, 8)}.items():
        for vocab, lt, ly, k, lp in ((16384, 128, 384, 64, 80), (2048, 256, 256, 32, 128)):
            p, emb = params(d, ne, nd, vocab, lt, lp, ly)
            f = example_flops(d, ne, nd, lt, ly, k, lp)
            shapes.append({"shape": nm, "vocab": vocab, "geometry": [lt, ly, k, lp],
                           "params_m": p / 1e6, "embedding_share": emb / p,
                           "dense_gflops": f / 1e9, "vs_shipped": f / shipped})
    res["shapes"] = shapes

    # ── 5. objective quantities ───────────────────────────────────────────────────────────────
    # Under t ~ U(0,1) a position is masked with probability t, so E[masked] = len/2 per step.
    res["objective"] = {
        "expected_masked_positions_per_example": {
            "ms16k_shipped_fit": float(y[(t <= 128) & (y <= 384)].mean() / 2),
            "units_D_fit": float(yu[(tu <= 256) & (yu <= 256)].mean() / 2)},
        "rows_with_proof_le_8_units": float((yu <= 8).mean()),
        "rows_with_proof_le_16_units": float((yu <= 16).mean()),
        "rows_whose_proof_is_one_reference": float((u["y_base"] <= 3).mean()),
        "rows_with_one_tactic": float((c["n_tactics"] <= 1).mean()),
        "spans_per_proof_p50_p90": [float(np.percentile(c["n_spans"], 50)),
                                    float(np.percentile(c["n_spans"], 90))]}

    # ── 6. token frequency of the 2,025-row vocabulary (optional) ─────────────────────────────
    if args.freq:
        from tokenizers import Tokenizer
        tk = Tokenizer.from_file(str(TOK / "type_tok_v1" / "arms" / "both-T2L-900"
                                     / "tokenizer.json"))
        v = tk.get_vocab_size()
        occ = np.zeros(v, dtype=np.int64)
        rows = np.zeros(v, dtype=np.int64)
        n_lines = 0
        for kind in ("stmt", "proof"):
            with open(TOK / "type_tok_v1" / f"{kind}.train.txt", encoding="utf-8") as fh:
                batch = []
                for line in fh:
                    batch.append(line.rstrip("\n"))
                    if len(batch) == 20000:
                        for enc in tk.encode_batch(batch):
                            ids = np.asarray(enc.ids, dtype=np.int64)
                            np.add.at(occ, ids, 1)
                            rows[np.unique(ids)] += 1
                        n_lines += len(batch)
                        batch = []
                for enc in tk.encode_batch(batch):
                    ids = np.asarray(enc.ids, dtype=np.int64)
                    np.add.at(occ, ids, 1)
                    rows[np.unique(ids)] += 1
                n_lines += len(batch)
        used = occ > 0
        res["token_frequency_t2l_900"] = {
            "vocab": int(v), "lines": n_lines, "tokens": int(occ.sum()), "used": int(used.sum()),
            "frac_types_occ_ge_100": float((occ >= 100).mean()),
            "frac_types_rows_ge_100": float((rows >= 100).mean()),
            "frac_types_rows_ge_1000": float((rows >= 1000).mean()),
            "types_rows_lt_100": int((rows < 100).sum()),
            "entropy_bits": float(-(occ[used] / occ.sum() * np.log2(occ[used] / occ.sum())).sum())}

    (OUT / "measure.json").write_text(json.dumps(res, indent=1, sort_keys=True))
    print(json.dumps({k: res[k] for k in ("n_examples", "rows_per_library",
                                          "cost_model_validation", "shipped_pilot_split")},
                     indent=1))
    assert math.isclose(sum(res["rows_per_library"].values()), n)


if __name__ == "__main__":
    main()
