"""[S43f] post-mortem, step 1 of 2 (report-only; nothing gated reads this).

For each arm, assemble every test1000 target at the eval load (load_seed 20261004, epoch 0 -- the
identical assembly every draw used, v5e_draw.draw_target) and record the GOLD proof's token
anatomy at that arm's layout: real length, pointer ids (>= V_out), core ids (V_tok..V_out), BASE
size (slots), and the decoded names (pointer / core / self) with their constant names.

Run (CPU only), from /home/maxbrain/LeanDLLM-v5e-train:
  PYTHONPATH=. PYTHONNOUSERSITE=1 nice -n 19 taskset -c 16-31 \
    ~/miniconda3/envs/scmd/bin/python /data/scmd/data/s43f_v1/postmortem/gold_info.py
Writes /data/scmd/data/s43f_v1/postmortem/gold_<arm>.jsonl
"""
import json, sys, time
from pathlib import Path

REPO = Path("/home/maxbrain/LeanDLLM-v5e-train")
OUT = Path("/data/scmd/data/s43f_v1/postmortem")
RELEASE = "/data/scmd/scratch/v5e/ml/release-b5"
ARMS = {"none": "configs/pilot40m-v5e-none.toml", "lean_core": "configs/pilot40m-v5e-leancore.toml",
        "top100": "configs/pilot40m-v5e-top100.toml"}


def main():
    from scmd.common.paths import load_host_config
    from scmd.common.schemas import PAD_ID
    from scmd.data.view.source2 import Scmdb5Layer
    from scmd.eval import v5e_draw as D
    from scmd.eval import v5e_population as P
    from scmd.tok.render import split_at_eos
    from scmd.train.run import RunSpec
    from scmd.train.v5e import V5eSource

    cfg = load_host_config(None)
    doc = P.load_fixture(str(REPO / "tests/fixtures/eval_populations_v5e.json"))
    keys = list(doc["populations"]["test1000"]["names"])
    layer = None
    core_sets = {}
    for arm, conf in ARMS.items():
        t0 = time.time()
        spec = RunSpec.load(REPO / conf, ["seed=1"])
        src = V5eSource.from_host(cfg, spec, device="cpu")
        if layer is None:
            layer = Scmdb5Layer(RELEASE, expect_database_id=src.shard.manifest["view"]["database_id"])
            bare_of = D.bare_resolvers(layer)
        tok, _ = D.view_tokenizer(src.shard)
        targets = D.rows_for(src.shard, src.splits_doc or json.loads(
            (src.shard.dir / "splits.json").read_text("utf-8")), keys)
        lay = src.layout
        V, v_out = lay.vocab_size, lay.v_out
        n_err = 0
        with open(OUT / f"gold_{arm}.jsonl", "w", encoding="utf-8") as fh:
            for key, row in targets:
                a = src.asm.assemble(int(row), seed=D.LOAD_SEED, epoch=D.LOAD_EPOCH)
                real = [int(x) for x in split_at_eos(list(a.proof)) if int(x) != PAD_ID]
                rec = {"target": key, "row": int(row), "c": int(a.const_id),
                       "n_slots": len(a.slot_consts), "n_real": len(real),
                       "n_ptr": sum(1 for x in real if x >= v_out),
                       "n_core": sum(1 for x in real if V <= x < v_out),
                       "n_self": sum(1 for x in real if x == tok.self_id),
                       "n_distinct_ptr": len({x for x in real if x >= v_out}),
                       "V": V, "v_out": v_out,
                       "slot_consts": [int(c) for c in a.slot_consts],
                       "cited_slot_consts": sorted({int(a.slot_consts[x - v_out]) for x in real if x >= v_out}),
                       "core_consts_cited": sorted({int(src.asm.arm.core[x - V]) for x in real if V <= x < v_out})}
                try:
                    d = src.decode(a.proof, a, tok=tok, name_parts=layer.parts, bare=bare_of(a.const_id))
                    rec["text"] = d.text
                    rec["names"] = [[d.text[s:e], how] for s, e, _c, how in d.names]
                except Exception as e:  # noqa: BLE001
                    n_err += 1
                    rec["text"] = None
                    rec["decode_error"] = f"{type(e).__name__}: {e}"[:200]
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        core_sets[arm] = sorted({int(c) for c in (src.asm.arm.core or []) if c is not None})
        print(arm, len(targets), "rows", n_err, "decode errors", round(time.time() - t0, 1), "s",
              "V", V, "v_out", v_out, file=sys.stderr)
    (OUT / "core_sets.json").write_text(json.dumps(core_sets), "utf-8")


if __name__ == "__main__":
    main()
