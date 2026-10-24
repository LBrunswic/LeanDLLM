"""The assembly harness: Python's `V5eAssembler.assemble` + `V5eSource.collate` against Lean's
`Scmd.Assembly.load` / `collate`, with Python's random primitives TABLED (#12, #17, #19, #13 data, #34).

`Scmd.Assembly` leaves four things as parameters it never reimplements: `Rng.derive` (blake2b-64),
`Rng.perm` (`random.Random(s).shuffle`'s position permutation), and the two draws `Draws.distractors`
(`DrawPool.draw`) and `Draws.inject` (`draw_injection`). This harness runs the REAL gen-1 source
(`RunSpec.load(configs/pilot40m-v6.toml)`, `V5eSource.from_host`, the code the training and draw processes
run) with those four primitives INSTRUMENTED — each call's arguments and answer recorded, nothing changed —
and dumps, per sampled load, the inputs the Lean model needs (the example, the universe entries it reads,
the arm) together with what Python produced (the assembled load, and the collated batch). The Lean reader
(`Smoke/DiffAssembly.lean`) instantiates `Rng`/`Draws`/`Universe` from the tables and checks that its own
`load`/`collate` reproduce every recorded answer.

What is tabled is exactly the primitives' input→output pairs at the points Python queried. A Lean query
off those points gets a default (`0`, `[]`, an empty injection), which can only make the Lean answer
differ, never coincide: a mismatch is reported, never hidden.

Records (tab-separated; `natss` = `;`-joined comma lists, `_` for []; a cell is its token id, or
`-(c+1)` for a hole on constant c):

  A  core(csv, -1 = None)  core_shown(0/1)
  U  c  showable  view(cells)  d1  role  own_len
  D  dom  parts(csv)  value
  P  seed  n  perm(csv)
  X  seed  cT  gold  excl  limit  result
  I  seed  shown  in_target(sorted set)  others(sorted set)  H  handle(c,h;...)  overflow(csv)
  E  row  const  w  d1  target(cells)  proof(cells)
  L  seed  epoch  row  ok|refused  k  target  proof  premises(natss)  role  handle  slot_consts  tiers
  B  kind  seed  epoch  rows  sampling  ok|refused  lt  ly  lp  K  target  tmask  proof  pmask  premise  plen
     premise_mask  role  handle  own_len  k            (premise: `;`-joined rows of `|`-joined slots)

Run (node1):

    PYTHONNOUSERSITE=1 PYTHONPATH=/home/maxbrain/LeanDLLM-lp2 ~/miniconda3/envs/scmd/bin/python \
        tools/evidence/diff_assembly.py --keys /data/scmd/scratch/lp2-evidence/buckets/serial.tsv \
        --train-mbs 20 --draw-rows 200 --out /data/scmd/scratch/lp2-evidence/assembly/dump.tsv
"""
from __future__ import annotations

import argparse
import json
import os
import random as _random
import sys
import time
from pathlib import Path

REPO = Path(os.environ.get("SCMD_REPO", "/home/maxbrain/LeanDLLM-lp2"))
LOAD_SEED, LOAD_EPOCH = 20261004, 0


def csv(xs) -> str:
    return ",".join(str(int(x)) for x in xs)


def natss(xss) -> str:
    xss = list(xss)
    return "_" if not xss else ";".join(csv(x) for x in xss)


def cells(ids, holes) -> str:
    out, hs = [], iter(int(h) for h in holes)
    for x in ids:
        x = int(x)
        out.append(-(next(hs) + 1) if x == -1 else x)
    return csv(out)


class Rec:
    """The four primitives, recorded."""

    def __init__(self) -> None:
        self.derive: dict[tuple, int] = {}
        self.perm: dict[tuple[int, int], list[int]] = {}
        self.dist: dict[int, tuple] = {}
        self.inj: dict[int, tuple] = {}


def install(src, rec: Rec):
    import scmd.data.view.assemble2 as A2
    import scmd.data.view.cutoff as CU

    real_derive = A2.derive

    def derive(*parts):
        v = real_derive(*parts)
        rec.derive[(str(parts[0]), tuple(int(p) for p in parts[1:]))] = int(v)
        return v
    A2.derive = derive

    class RecRandom(_random.Random):
        def __init__(self, seed=None):
            super().__init__(seed)
            self._seed0 = seed

        def shuffle(self, x):                       # noqa: D401
            n = len(x)
            if isinstance(self._seed0, int):
                key = (int(self._seed0), n)
                if key not in rec.perm:
                    idx = list(range(n))
                    _random.Random(self._seed0).shuffle(idx)
                    rec.perm[key] = idx
            return super().shuffle(x)

    class Shim:
        Random = RecRandom
    A2.random = Shim
    CU.random = Shim

    pool = src.asm.pool
    real_draw = pool.draw

    def draw(c_t, gold, *, rng, how, exclude, limit):
        out = real_draw(c_t, gold, rng=rng, how=how, exclude=exclude, limit=limit)
        rec.dist[int(rng._seed0)] = (int(c_t), [int(g) for g in gold], sorted(int(e) for e in exclude),
                                      int(limit), [int(x) for x in out])
        return out
    pool.draw = draw

    real_inj = A2.draw_injection

    def draw_injection(shown, in_target, others, H, seed):
        pi = real_inj(shown, in_target, others, H, seed)
        rec.inj[int(seed)] = ([int(x) for x in shown], sorted({int(x) for x in in_target}),
                              sorted({int(x) for x in others}), int(H),
                              [(int(c), int(h)) for c, h in pi.handle.items()], sorted(int(x) for x in pi.overflow))
        return pi
    A2.draw_injection = draw_injection


def batch_fields(out) -> list[str]:
    import numpy as np
    prem = out["premise"]
    pr = ";".join("|".join(csv(s) for s in row) for row in prem.tolist()) if len(prem) else "_"
    own = out.get("premise_own_len")
    if own is None:
        own = np.zeros(out["premise_len"].shape, dtype=np.int64)
    b = lambda m: natss([[1 if v else 0 for v in r] for r in m.tolist()])  # noqa: E731
    return [str(out["target"].shape[1]), str(out["proof"].shape[1]), str(prem.shape[2]), str(prem.shape[1]),
            natss(out["target"].tolist()), b(out["target_mask"]), natss(out["proof"].tolist()), b(out["proof_mask"]),
            pr, natss(out["premise_len"].tolist()), b(out["premise_mask"]), natss(out["premise_role"].tolist()),
            natss_i(out["slot_handle"].tolist()), natss(own.tolist()), csv(out["k"].tolist())]


def natss_i(xss) -> str:
    xss = list(xss)
    return "_" if not xss else ";".join(",".join(str(int(x)) for x in r) for r in xss)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(REPO / "configs/pilot40m-v6.toml"))
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--keys", default=None, help="diff_buckets serial.tsv: the epoch keys of the stream")
    ap.add_argument("--train-mbs", type=int, default=20, help="micro-batches per epoch sampled from the stream")
    ap.add_argument("--draw-rows", type=int, default=200)
    ap.add_argument("--ablation", default="", help="deps_removed: the draw source under the ablation")
    ap.add_argument("--seed", type=int, default=20261024)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    from scmd.common.paths import load_host_config
    from scmd.train.loop import IndexStream
    from scmd.train.run import RunSpec
    from scmd.train.v5e import V5eSource

    t0 = time.time()
    spec = RunSpec.load(Path(a.config), list(a.set))
    ablation = None
    if a.ablation:
        from scmd.data import ablate
        ablation = ablate.make(a.ablation, seed=int(spec.seed), acknowledged=True)
    src = V5eSource.from_host(load_host_config(), spec, device="cpu", ablation=ablation)
    rec = Rec()
    install(src, rec)
    s = src.shard
    rng = _random.Random(a.seed)
    univ = list(src.universe)
    lines: list[str] = []
    loads: list[tuple[int, int, int]] = []
    assembled: dict[tuple[int, int, int], object] = {}
    errors: dict[tuple[int, int, int], str] = {}

    def assemble(seed, epoch, row):
        key = (seed, epoch, row)
        if key in assembled or key in errors:
            return assembled.get(key)
        loads.append(key)
        try:
            x = src.asm.assemble(int(row), seed=seed, epoch=epoch)
        except Exception as e:                      # noqa: BLE001 - a refusal is an observation
            errors[key] = f"{type(e).__name__}: {e}"
            return None
        assembled[key] = x
        return x

    # ── the training stream's micro-batches ──────────────────────────────────────────────────────
    n_train = 0
    if a.keys and not a.ablation:
        table: dict[int, dict[int, int]] = {}
        for line in Path(a.keys).read_text().splitlines():
            if not line or line.startswith("#"):
                continue
            e, rows, ks = line.split("\t")
            table[int(e)] = dict(zip(map(int, rows.split(",")), map(int, ks.split(","))))
        for e in sorted(table):
            ue = univ if len(table[e]) == len(univ) else [r for r in univ if r in table[e]]  # a --limit trial
            st = IndexStream(len(ue), run_seed=spec.seed, epoch=e, universe=ue,
                             bucket_of=lambda ep, r: table[int(ep)][int(r)], micro_batch=spec.micro_batch)
            idx = st._index
            n_mb = len(idx) // spec.micro_batch
            picks = sorted(set(list(range(min(3, n_mb))) + rng.sample(range(n_mb), min(a.train_mbs, n_mb))))
            for j in picks:
                rows = idx[j * spec.micro_batch:(j + 1) * spec.micro_batch]
                src.set_epoch(e)
                xs = [assemble(int(spec.seed), e, r) for r in rows]
                try:
                    out = src.collate(xs)
                    lines.append("\t".join(["B", "train", str(spec.seed), str(e), csv(rows), "0", "ok"]
                                           + batch_fields(out)))
                except Exception as ex:             # noqa: BLE001
                    lines.append("\t".join(["B", "train", str(spec.seed), str(e), csv(rows), "0", "refused"]))
                    print("collate refused", e, j, ex, file=sys.stderr)
                n_train += 1

    # ── the draw path: one-row sampling batches at the eval load ─────────────────────────────────
    doc = src.splits_doc
    side = doc["assignment_by_id"]
    held = [i for i in range(len(s)) if not all(v == "train" for v in side[str(int(s.const[i]))].values())]
    draw_rows = sorted(rng.sample(held, min(a.draw_rows, len(held))))
    n_rep_ok = 0
    for r in draw_rows:
        x = assemble(LOAD_SEED, LOAD_EPOCH, r)
        if x is None:
            lines.append("\t".join(["B", "draw", str(LOAD_SEED), str(LOAD_EPOCH), str(r), "1", "refused"]))
            continue
        out = src.collate([x], sampling=True)
        lines.append("\t".join(["B", "draw", str(LOAD_SEED), str(LOAD_EPOCH), str(r), "1", "ok"]
                               + batch_fields(out)))
        rep = src.collate([x] * 4, sampling=True)
        same = all((rep[k][j] == out[k][0]).all() for k in ("target", "proof", "premise", "premise_len", "slot_handle")
                   for j in range(4))
        n_rep_ok += int(bool(same))

    # ── the inputs: arm, examples, universe entries, primitive tables ────────────────────────────
    arm = src.asm.arm
    head = [f"# diff_assembly config={a.config} set={a.set} ablation={a.ablation or '-'} seed={spec.seed} "
            f"train_mbs={n_train} draw_rows={len(draw_rows)} loads={len(loads)} refused={len(errors)}",
            "\t".join(["A", ",".join(str(-1 if c is None else int(c)) for c in arm.core),
                       "1" if src.asm.core_shown else "0"])]
    rows_seen = sorted({r for (_, _, r) in loads})
    for r in rows_seen:
        head.append("\t".join(["E", str(r), str(int(s.const[r])), csv(s.ex("w", r)), csv(s.ex("d1", r)),
                               cells(s.ex("target", r), s.ex("target_holes", r)),
                               cells(s.ex("proof", r), s.ex("proof_holes", r))]))
    full: set[int] = set()
    flag: set[int] = set()
    for key, x in assembled.items():
        full.update(int(c) for c in x.slot_consts)
    for (seed, epoch, r) in loads:
        flag.update(int(c) for c in s.ex("w", r))
        flag.update(int(c) for c in s.ex("d1", r))
    for _, (_, _, _, _, res) in rec.dist.items():
        flag.update(res)
    for c in list(full):
        if c in s.u_pos:
            flag.update(int(y) for y in s.u("d1", c))
    for c in sorted(full | flag):
        if c in full and c in s.u_pos:
            head.append("\t".join(["U", str(c), "1", cells(s.u("view", c), s.u("view_holes", c)),
                                   csv(s.u("d1", c)), str(s.role_of(c)), str(src.own_len(c))]))
        else:
            head.append("\t".join(["U", str(c), "1" if c in s.u_pos else "0", "", "", "0", "0"]))
    for (dom, parts), v in sorted(rec.derive.items()):
        head.append("\t".join(["D", dom, csv(parts), str(v)]))
    for (sd, n), p in sorted(rec.perm.items()):
        head.append("\t".join(["P", str(sd), str(n), csv(p)]))
    for sd, (ct, gold, excl, lim, res) in sorted(rec.dist.items()):
        head.append("\t".join(["X", str(sd), str(ct), csv(gold), csv(excl), str(lim), csv(res)]))
    for sd, (sh, it, ot, H, hd, ov) in sorted(rec.inj.items()):
        head.append("\t".join(["I", str(sd), csv(sh), csv(it), csv(ot), str(H),
                               ";".join(f"{c},{h}" for c, h in hd) if hd else "_", csv(ov)]))
    for key in loads:
        seed, epoch, r = key
        x = assembled.get(key)
        if x is None:
            head.append("\t".join(["L", str(seed), str(epoch), str(r), "refused"]))
            continue
        head.append("\t".join(["L", str(seed), str(epoch), str(r), "ok", str(int(x.k)), csv(x.target), csv(x.proof),
                               natss(x.premises), csv(x.premise_role), ",".join(str(int(h)) for h in x.slot_handle),
                               csv(x.slot_consts), ",".join(t[0] for t in x.tiers)]))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(head + lines) + "\n", encoding="ascii")
    meta = {"out": str(out), "config": a.config, "ablation": a.ablation, "seed": int(spec.seed),
            "train_mbs": n_train, "draw_rows": len(draw_rows), "loads": len(loads), "refused": len(errors),
            "refusals": dict(list({f"{k}": v for k, v in errors.items()}.items())[:10]),
            "replicated_batches_equal": f"{n_rep_ok}/{len(draw_rows) - sum(1 for k in errors if k[0] == LOAD_SEED)}",
            "universe_entries": len(full | flag), "derive": len(rec.derive), "perm": len(rec.perm),
            "distractors": len(rec.dist), "inject": len(rec.inj), "seconds": time.time() - t0,
            "refuse_truncation": bool(src.refuse_truncation), "layout": [src.layout.vocab_size, src.layout.v_out,
                                                                           src.layout.index_base, src.layout.overflow_id,
                                                                           src.layout.k_max, src.layout.H],
            "self_id": int(src.asm.self_id)}
    Path(str(out) + ".meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta))
    return 0


if __name__ == "__main__":
    sys.exit(main())
