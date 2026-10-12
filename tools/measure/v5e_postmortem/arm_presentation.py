"""[S43f] post-mortem, follow-up: what each D7 arm PRESENTS to the model (REPORT-ONLY).

Nothing gated reads this; no [m] figure moves.

For each arm (none / lean_core / top100), assemble rows through the arm's own `V5eSource` (the
identical assembly training and evaluation used) and record, per example:
  * the plan: K, slots, gold / distractor / context counts, context cut;
  * which slots hold a constant of the lean_core list or the top100 list (only possible under `none`
    for lean_core, and under `none`/`lean_core` for top100), split by tier;
  * the distractors' popularity (the pool's own weight);
  * the read side: holes filled as core tokens vs index tokens vs `<c>`; constants of the target
    statement that are anchored (shown in a slot), core, or unanchored (an index with no slot);
  * the write side (gold proof): pointers, core tokens, `<self>`;
  * the token budget: target length, Σ slot-view tokens.

Two populations: the 1,000 test targets at the evaluation load (seed 20261004, epoch 0 — every draw's
assembly) and a seeded sample of train rows at run seed 1, epoch 0 (what training sees).

Run (CPU only), from /home/maxbrain/LeanDLLM-v5e-train:
  PYTHONPATH=. PYTHONNOUSERSITE=1 nice -n 19 taskset -c 16-31 \
    ~/miniconda3/envs/scmd/bin/python <this file> [--train-n 3000]
Writes /data/scmd/data/s43f_v1/postmortem/arm_presentation.json (+ per-example jsonl).
"""
import argparse
import json
import random
import statistics as st
import sys
import time
from collections import Counter
from pathlib import Path

REPO = Path("/home/maxbrain/LeanDLLM-v5e-train")
OUT = Path("/data/scmd/data/s43f_v1/postmortem")
ARMS = {"none": "configs/pilot40m-v5e-none.toml", "lean_core": "configs/pilot40m-v5e-leancore.toml",
        "top100": "configs/pilot40m-v5e-top100.toml"}


def _q(xs):
    xs = sorted(xs)
    if not xs:
        return None
    return {"mean": round(st.mean(xs), 4), "p50": xs[len(xs) // 2], "p90": xs[int(0.9 * (len(xs) - 1))],
            "n": len(xs)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train-n", type=int, default=3000)
    args = ap.parse_args()

    from scmd.common.paths import load_host_config
    from scmd.common.schemas import PAD_ID
    from scmd.eval import v5e_draw as D
    from scmd.eval import v5e_population as P
    from scmd.tok.render import split_at_eos
    from scmd.train.run import RunSpec
    from scmd.train.v5e import V5eSource

    cores = {}
    for a in ("lean_core", "top100"):
        cores[a] = [c["name"] for c in json.loads((REPO / f"config/views/cores/{a}.json").read_text())["constants"]]

    cfg = load_host_config(None)
    doc = P.load_fixture(str(REPO / "tests/fixtures/eval_populations_v5e.json"))
    keys = list(doc["populations"]["test1000"]["names"])
    out = {"meta": {"script": __file__, "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "eval_load": [D.LOAD_SEED, D.LOAD_EPOCH], "train_load": [1, 0],
                    "report_only": "nothing gated reads this"}, "arms": {}}
    train_rows = None
    for arm, conf in ARMS.items():
        t0 = time.time()
        spec = RunSpec.load(REPO / conf, ["seed=1"])
        src = V5eSource.from_host(cfg, spec, device="cpu")
        asm = src.asm
        lay = src.layout
        V, v_out = lay.vocab_size, lay.v_out
        tok, _ = D.view_tokenizer(src.shard)
        # constant id -> name, for the two core lists, through the shard's name table
        shard = src.shard
        by_name = {v["name"]: int(c) for c, v in shard.consts.items()}
        ids_of = {a: [by_name.get(nm) for nm in names] for a, names in cores.items()}
        weight = getattr(asm.pool, "weight", None)

        def w_of(c):
            if weight is None:
                return None
            try:
                return float(weight[c])
            except Exception:  # noqa: BLE001
                try:
                    return float(weight.get(c, 0))
                except Exception:  # noqa: BLE001
                    return None

        splits = src.splits_doc or json.loads((src.shard.dir / "splits.json").read_text("utf-8"))
        targets = D.rows_for(src.shard, splits, keys)
        if train_rows is None:
            tr = sorted(int(i) for i in (src.universe or range(len(shard))))
            rnd = random.Random(20261012)
            train_rows = sorted(rnd.sample(tr, min(args.train_n, len(tr))))
        out["arms"][arm] = {"V_tok": V, "V_out": v_out, "n_core": lay.n_core}
        for pop, rows, (seed, epoch) in (("test1000", [int(r) for _, r in targets], (D.LOAD_SEED, D.LOAD_EPOCH)),
                                         ("train_sample", train_rows, (1, 0))):
            recs = []
            with open(OUT / f"arm_presentation_{arm}_{pop}.jsonl", "w", encoding="utf-8") as fh:
                for i in rows:
                    plan = asm.plan(i, seed=seed, epoch=epoch)
                    a = asm.assemble(i, seed=seed, epoch=epoch, plan=plan)
                    dg = a.diag
                    real = [int(x) for x in split_at_eos(list(a.proof)) if int(x) != PAD_ID]
                    tiers = Counter(plan.tiers)
                    rec = {"i": i, "K": plan.k, "n_slots": len(plan.slots), "gold": plan.n_gold,
                           "distractors": plan.n_distractors, "context": plan.n_context,
                           "context_cut": plan.context_cut,
                           "core_read": dg.get("core_read", 0), "index_read": dg.get("index", 0),
                           "overflow_read": dg.get("overflow", 0),
                           "unanchored_consts": dg.get("out_of_context_indices", 0),
                           "proof_len": len(real), "proof_ptr": sum(1 for x in real if x >= v_out),
                           "proof_core": sum(1 for x in real if V <= x < v_out),
                           "proof_self": sum(1 for x in real if x == tok.self_id),
                           "target_len": int(sum(1 for x in a.target if x != PAD_ID)),
                           "slot_tokens": int(sum(sum(1 for x in p if x != PAD_ID) for p in a.premises))}
                    t_holes = [int(x) for x in src.shard.ex("target_holes", i)]
                    tset = set(t_holes)
                    shown = set(plan.slots)
                    rec["target_holes"] = len(t_holes)
                    rec["target_holes_core"] = sum(1 for x in t_holes if x in asm.core)
                    rec["target_consts"] = len(tset)
                    rec["target_consts_core"] = sum(1 for x in tset if x in asm.core)
                    rec["target_consts_shown"] = sum(1 for x in tset if x in shown and x not in asm.core)
                    rec["target_consts_unanchored"] = sum(1 for x in tset if x not in shown and x not in asm.core
                                                          and x != plan.const_id)
                    for a2, cids in ids_of.items():
                        cs = {c for c in cids if c is not None}
                        if not cs:
                            continue
                        for tier in ("gold", "distractor", "context"):
                            rec[f"slots_{a2}_{tier}"] = sum(1 for c, t in zip(plan.slots, plan.tiers)
                                                            if t == tier and c in cs)
                    dw = [w_of(c) for c, t in zip(plan.slots, plan.tiers) if t == "distractor"]
                    dw = [x for x in dw if x is not None]
                    rec["distractor_weight_mean"] = round(st.mean(dw), 3) if dw else None
                    gw = [w_of(c) for c, t in zip(plan.slots, plan.tiers) if t == "gold"]
                    gw = [x for x in gw if x is not None]
                    rec["gold_weight_mean"] = round(st.mean(gw), 3) if gw else None
                    fh.write(json.dumps(rec) + "\n")
                    recs.append(rec)
            summ = {k: _q([r[k] for r in recs if r.get(k) is not None])
                    for k in recs[0] if k != "i"}
            summ["frac_target_holes_core"] = round(sum(r["target_holes_core"] for r in recs)
                                                   / max(1, sum(r["target_holes"] for r in recs)), 4)
            summ["frac_proof_core"] = round(sum(r["proof_core"] for r in recs)
                                            / max(1, sum(r["proof_core"] + r["proof_ptr"] for r in recs)), 4)
            out["arms"][arm][pop] = summ
        print(arm, "done", round(time.time() - t0, 1), "s", file=sys.stderr)
    (OUT / "arm_presentation.json").write_text(json.dumps(out, indent=1), "utf-8")
    print("wrote", OUT / "arm_presentation.json", file=sys.stderr)


if __name__ == "__main__":
    main()
