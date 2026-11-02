"""Differential harness for `ScmdReal.Gpu.DecodeIsTokClaim` (#18): Python's proof decoder
(`V5eSource.decode` -> `scmd.data.view.decode2.decode_proof`, cst2k branch) against Lean's
`Scmd.Tok.decodeProof`, with the tokenizer's two primitives and the name writer TABLED.

`Scmd.Tok.decodeProof` keeps three things as parameters: the tokenizer's `name_slots` and
`decode(ids, filled)` (`Tokenizer.nameSlots`, `Tokenizer.decodeFilled`) and the name a constant is
written as after a given prefix (`ProofEnv.write`: `_name` / `render_pointer`, `display` for
`⟨self⟩`, the `bare` rewrite — it reads the release's name table). This harness runs the draw path's
decoder exactly as `v5e-draw` builds it (`view_tokenizer(src.shard)`, `Scmdb5Layer(release)`,
`bare_resolvers(layer)`), wraps `tok.name_slots` / `tok.decode` to record each call, and reads each
written name back off the result (`Decoded2.names`: the name `text[start:end]` written after the prefix
`text[:start]`), so every value the Lean decoder's parameters are asked for is Python's own.

Id lists decoded, per sampled held-out row at the eval load (20261004, 0): the gold proof; the gold with
`<eos>` + junk appended, and with `<pad>`/`<mask>` sprinkled in; `--variants` mutations (a pointer moved
to another slot, a pointer past the slots, an index id, `⟨c⟩`, a core token, `⟨self⟩`, a truncation).

Records (tab-separated; strings hex-encoded UTF-8):
  A  core(csv, -1 = None)
  C  row  target  slot_consts
  N  seq  slots                       (name_slots)
  F  seq  n_fills  hex(sent) | -      (decode(seq, [chr(0xF0000+k) for k < n]); - = raised)
  W  c  how  hex(prev)  hex(rep)      (the name written)
  O  ls  le  row  ids  hex(text) | -  (- = decode raised)

    PYTHONNOUSERSITE=1 PYTHONPATH=/home/maxbrain/LeanDLLM-lp2 ~/miniconda3/envs/scmd/bin/python \
        tools/evidence/diff_decode.py --rows 200 --out /data/scmd/scratch/lp2-evidence/decode/dump.tsv
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
from pathlib import Path

REPO = Path(os.environ.get("SCMD_REPO", "/home/maxbrain/LeanDLLM-lp2"))
RELEASE = "/data/scmd-bench/releases/v6a-59a84fd0825ec6e1"
LOAD_SEED, LOAD_EPOCH = 20261004, 0


def csv(xs) -> str:
    return ",".join(str(int(x)) for x in xs)


def hx(s: str) -> str:
    return s.encode("utf-8").hex()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(REPO / "configs/pilot40m-v6.toml"))
    ap.add_argument("--release", default=RELEASE)
    ap.add_argument("--rows", type=int, default=200)
    ap.add_argument("--variants", type=int, default=6)
    ap.add_argument("--seed", type=int, default=20261024)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    from scmd.common.paths import load_host_config
    from scmd.common.schemas import EOS_ID, MASK_ID, PAD_ID
    from scmd.eval import v5e_draw as D
    from scmd.data.view.source2 import Scmdb5Layer
    from scmd.train.run import RunSpec
    from scmd.train.v5e import V5eSource

    t0 = time.time()
    spec = RunSpec.load(Path(a.config), [])
    src = V5eSource.from_host(load_host_config(), spec, device="cpu")
    tok, tok_where = D.view_tokenizer(src.shard)
    man = json.loads((Path(load_host_config().shard_root) / spec.shard / "manifest.json").read_text())
    layer = Scmdb5Layer(a.release, expect_database_id=man["view"]["database_id"])
    t_build = time.time() - t0

    slots_tab: dict[tuple, list[int]] = {}
    dec_tab: dict[tuple, str | None] = {}
    real_slots, real_decode = tok.name_slots, tok.decode

    refused_slots: set[tuple] = set()

    def name_slots(ids):
        try:
            out = list(real_slots(ids))
        except Exception:
            # `Scmd.Tok.Tokenizer.nameSlots` is total: the Lean tokenizer folds a stream the tokenizer
            # cannot read into `decodeFilled = none`. Ask the tokenizer's own `decode` at this stream with
            # no fills, so the table holds ITS answer there (it raises on the same stream).
            refused_slots.add(tuple(int(x) for x in ids))
            try:
                decode(ids, [])
            except Exception:                       # noqa: BLE001
                pass
            raise
        slots_tab[tuple(int(x) for x in ids)] = [int(j) for j in out]
        return out

    def decode(ids, filled, *args, **kw):
        key = (tuple(int(x) for x in ids), len(filled))
        try:
            out = real_decode(ids, filled, *args, **kw)
        except Exception:
            dec_tab[key] = None
            raise
        if not args and not kw and list(filled) == [chr(0xF0000 + k) for k in range(len(filled))]:
            dec_tab[key] = out
        return out
    tok.name_slots, tok.decode = name_slots, decode

    s = src.shard
    side = src.splits_doc["assignment_by_id"]
    held = [i for i in range(len(s)) if not all(v == "train" for v in side[str(int(s.const[i]))].values())]
    rng = random.Random(a.seed)
    rows = sorted(rng.sample(held, min(a.rows, len(held))))
    # `D.bare_resolvers(layer)` keeps EVERY `ok` text row of the release in a dict (~15 GB on v6a, past
    # node1's 16 GB per-process limit for this harness). The same resolver, built exactly as it builds it
    # (`bare_resolver(names.__contains__, row_namespaces(layer, t))` over the constant's `ok` text row),
    # for the sampled targets only: the function is unchanged on every constant this harness asks it for.
    from scmd.data.view.decode2 import bare_resolver
    from scmd.data.view.oracle2 import row_namespaces
    want = {int(s.const[r]) for r in rows}
    trow = {}
    for t in layer.db.text_rows():
        if t["status"] == "ok" and int(t["c"]) in want:
            trow[int(t["c"])] = t
    names = layer.by_display()
    bare_cache = {c: bare_resolver(names.__contains__, row_namespaces(layer, t)) for c, t in trow.items()}

    def bare_of(c):
        return bare_cache.get(int(c))
    lay = src.layout
    writes: dict[tuple, str] = {}
    ctx: list[str] = []
    obs: list[str] = []
    n_ok = n_err = 0
    for r in rows:
        x = src.asm.assemble(int(r), seed=LOAD_SEED, epoch=LOAD_EPOCH)
        ctx.append("\t".join(["C", str(r), str(int(x.const_id)), csv(x.slot_consts)]))
        gold = [int(v) for v in x.proof]
        k = len(x.slot_consts)
        ptrs = [j for j, v in enumerate(gold) if lay.v_out <= v < lay.v_out + k]
        variants = [gold, gold + [EOS_ID, 17, lay.v_out + k + 3], [PAD_ID, MASK_ID] + gold[:3] + [PAD_ID] + gold[3:]]
        for _ in range(a.variants):
            ids = list(gold)
            kind = rng.randrange(7)
            j = rng.randrange(len(ids)) if ids else 0
            if kind == 0 and ptrs and k > 1:
                p = rng.choice(ptrs)
                ids[p] = lay.v_out + rng.choice([q for q in range(k) if q != ids[p] - lay.v_out])
            elif kind == 1 and ids:
                ids[j] = lay.v_out + k + rng.randrange(1, 8)          # a pointer past the slots
            elif kind == 2 and ids:
                ids[j] = lay.index_base + rng.randrange(lay.H)        # an index id
            elif kind == 3 and ids:
                ids[j] = lay.overflow_id                              # ⟨c⟩
            elif kind == 4 and ids:
                ids.insert(j, lay.vocab_size + rng.randrange(lay.v_out - lay.vocab_size))  # a core token
            elif kind == 5 and ids:
                ids.insert(j, int(tok.self_id))                       # ⟨self⟩
            else:
                ids = ids[: rng.randrange(len(ids) + 1)]               # a truncation
            variants.append(ids)
        bare = bare_of(x.const_id)
        for ids in variants:
            try:
                d = src.decode(ids, x, tok=tok, name_parts=layer.parts, bare=bare)
            except Exception:                       # noqa: BLE001 - a decode error is an observation
                obs.append("\t".join(["O", str(LOAD_SEED), str(LOAD_EPOCH), str(r), csv(ids), "-"]))
                n_err += 1
                continue
            for (st, en, c, how) in d.names:
                writes[(int(c), str(how), d.text[:st])] = d.text[st:en]
            obs.append("\t".join(["O", str(LOAD_SEED), str(LOAD_EPOCH), str(r), csv(ids), hx(d.text)]))
            n_ok += 1
    head = [f"# diff_decode config={a.config} release={a.release} tokenizer={tok_where} rows={len(rows)} "
            f"observations={len(obs)} ok={n_ok} raised={n_err}",
            "\t".join(["A", ",".join(str(-1 if c is None else int(c)) for c in src.asm.arm.core)])]
    head += ctx
    head += ["\t".join(["N", csv(k_), csv(v)]) for k_, v in slots_tab.items()]
    head += ["\t".join(["F", csv(k_[0]), str(k_[1]), "-" if v is None else hx(v)]) for k_, v in dec_tab.items()]
    head += ["\t".join(["W", str(c), how, hx(prev), hx(rep)]) for (c, how, prev), rep in writes.items()]
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(head + obs) + "\n", encoding="ascii")
    meta = {"out": str(out), "rows": len(rows), "observations": len(obs), "decoded": n_ok, "raised": n_err,
            "name_slots_calls": len(slots_tab), "decode_calls": len(dec_tab), "writes": len(writes),
            "name_slots_refused": len(refused_slots), "self_id": int(tok.self_id), "seconds": {"build": t_build, "total": time.time() - t0}}
    Path(str(out) + ".meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta))
    return 0


if __name__ == "__main__":
    sys.exit(main())
