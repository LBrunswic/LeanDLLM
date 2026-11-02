"""Harness for `Scmd.Assembly.External.CheckpointPositionClaim` (#10) and the data of
`ScmdReal.Gpu.StreamDrawsPopulationClaim` (#13).

Part 1 (#10). The fresh WP-L smoke runs on the gen-1 encode view (`/data/scmd/scratch/v6/wp-l-smoke`,
`micro-v6` tier, `micro_batch = 4`, `accum = 2`, run seed 0, `k_bucket`; and its A1 sibling, `train_families =
mathlib,init,std`) wrote a `data_position` into every checkpoint meta. Lean's `positionAfter` predicts it from
the run's stream configuration, the External's two random primitives (`derive`, `random.Random(s).shuffle`) and
the K keys. This harness re-drives a REAL `IndexStream` with the run's configuration and the keys of
`diff_buckets.py` (`serial.tsv`: the in-process `final_k` at seed 0), with `scmd.train.loop`'s `python_random`
and `_derive` / `rng.derive` RECORDED, and writes the tables (`D`, `P`), the universes (`U`) and one `C` line per
checkpoint (a transcription of the meta's `data_position`; `Smoke/DiffCheckpoint.lean` re-reads each meta.json
with Lean's JSON parser and requires the transcription equal).

Part 2 (#13). One `R` line per view row (its side in each of the run's five slices, by const id through
`splits.json`'s `assignment_by_id`, and its family `module_root_v1(root of its module)`), and one `O` line per
(population, epoch) with the rows the real stream iterates that epoch (`IndexStream._index`).

Records: D dom parts value | P seed n perm | U name rows | K name epoch rows keys | R row sides family |
         C run step epoch epoch_seed sha cursor examples_seen univ mb accum seed kbucket meta_path |
         O pop epoch rows

    PYTHONNOUSERSITE=1 PYTHONPATH=/home/maxbrain/LeanDLLM-lp2 ~/miniconda3/envs/scmd/bin/python \
        tools/evidence/diff_checkpoint.py --keys /data/scmd/scratch/lp2-evidence/buckets/serial.tsv \
        --out /data/scmd/scratch/lp2-evidence/checkpoint/dump.tsv
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import random as _random
import sys
from pathlib import Path

REPO = Path(os.environ.get("SCMD_REPO", "/home/maxbrain/LeanDLLM-lp2"))
SMOKE = "/data/scmd/scratch/v6/wp-l-smoke"


def csv(xs) -> str:
    return ",".join(str(int(x)) for x in xs)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keys", required=True)
    ap.add_argument("--smoke", default=SMOKE)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    import scmd.common.rng as RNG
    import scmd.train.loop as LOOP
    from scmd.common.paths import load_host_config
    from scmd.train.run import RunSpec, _family_universe
    from scmd.train.v5e import V5eSource
    from scmd.train.curriculum import module_root_v1

    derive_tab: dict[tuple, int] = {}
    perm_tab: dict[tuple[int, int], list[int]] = {}

    real_derive = RNG.derive

    def derive(*parts):
        v = real_derive(*parts)
        derive_tab[(str(parts[0]), tuple(int(p) for p in parts[1:]))] = int(v)
        return v
    RNG.derive = derive
    if hasattr(LOOP, "_derive"):
        LOOP._derive = derive
    real_es = RNG.epoch_seed

    def epoch_seed(run_seed, epoch):
        return derive("epoch", run_seed, int(epoch))
    LOOP._epoch_seed = epoch_seed

    class RecRandom(_random.Random):
        def __init__(self, seed=None):
            super().__init__(seed)
            self._seed0 = seed

        def shuffle(self, x):                       # noqa: D401
            key = (int(self._seed0), len(x))
            if key not in perm_tab:
                idx = list(range(len(x)))
                _random.Random(self._seed0).shuffle(idx)
                perm_tab[key] = idx
            return super().shuffle(x)
    LOOP.python_random = lambda seed: RecRandom(seed)

    keys: dict[int, dict[int, int]] = {}
    for line in Path(a.keys).read_text().splitlines():
        if line and not line.startswith("#"):
            e, rows, ks = line.split("\t")
            keys[int(e)] = dict(zip(map(int, rows.split(",")), map(int, ks.split(","))))

    spec0 = RunSpec.load(REPO / "configs/pilot40m-v6.toml", [])
    src = V5eSource.from_host(load_host_config(), spec0, device="cpu")
    univ0 = list(src.universe)
    spec1 = RunSpec.load(REPO / "configs/pilot40m-v6-a1.toml", [])
    univ1 = list(_family_universe(spec1, src))
    universes = {"a0": univ0, "a1": univ1}
    out: list[str] = [f"# diff_checkpoint keys={a.keys} smoke={a.smoke} a0={len(univ0)} a1={len(univ1)}"]
    for nm, u in universes.items():
        out.append("\t".join(["U", nm, csv(u)]))

    # ── the checkpoints of the fresh smoke runs ──────────────────────────────────────────────────
    n_ck = 0
    for d in sorted(glob.glob(f"{a.smoke}/run*/box/runs/*/")):
        run = Path(d).name
        if run.endswith("-cd1x") or "-a8-" in run:
            continue                     # a branch (resumed, not fresh) / a curriculum run (phase: out of domain)
        nm = "a1" if "-a1-" in run else "a0"
        for m in sorted(glob.glob(f"{d}ckpt/*.meta.json")):
            j = json.loads(Path(m).read_text())
            c, dp = j["config_resolved"], j["data_position"]
            mb, acc, seed = int(c["micro_batch"]), int(c["accum_steps"]), int(c["seed"])
            out.append("\t".join(["C", run, str(int(j["step"])), str(int(dp["epoch"])), str(int(dp["epoch_seed"])),
                                  dp["sampler_index_sha256"], str(int(dp["cursor"])), str(int(dp["examples_seen"])),
                                  nm, str(mb), str(acc), str(seed), "1", m]))
            n_ck += 1
            # the stream the run built, re-driven with the run's config and the keys: records the tables
            u = universes[nm]
            e = int(dp["epoch"])
            st = LOOP.IndexStream(len(u), run_seed=seed, epoch=e, universe=u,
                                  bucket_of=lambda ep, r: keys[int(ep)][int(r)], micro_batch=mb)
            assert st._sha == dp["sampler_index_sha256"], (m, st._sha)

    # ── #13: the rows each population's stream iterates, per epoch ───────────────────────────────
    for nm, u in universes.items():
        for e in sorted(keys):
            st = LOOP.IndexStream(len(u), run_seed=int(spec0.seed), epoch=e, universe=u,
                                  bucket_of=lambda ep, r: keys[int(ep)][int(r)], micro_batch=int(spec0.micro_batch))
            out.append("\t".join(["O", nm, str(e), csv(st._index)]))
    s = src.shard
    side = src.splits_doc["assignment_by_id"]
    slices = list(spec0.split_names)
    mods = list(s.modules)
    mrow = s.module.tolist()
    for r in range(len(s)):
        sd = side[str(int(s.const[r]))]
        fam = module_root_v1(mods[int(mrow[r])].split(".")[0])
        out.append("\t".join(["R", str(r), "".join("t" if sd.get(k) == "train" else "h" for k in slices),
                              fam or "-"]))
    for (dom, parts), v in sorted(derive_tab.items()):
        out.append("\t".join(["D", dom, csv(parts), str(v)]))
    for (sd_, n), p in sorted(perm_tab.items()):
        out.append("\t".join(["P", str(sd_), str(n), csv(p)]))
    for e in sorted(keys):
        out.append("\t".join(["K", str(e), csv(keys[e].keys()), csv(keys[e].values())]))
    o = Path(a.out)
    o.parent.mkdir(parents=True, exist_ok=True)
    o.write_text("\n".join(out) + "\n", encoding="ascii")
    meta = {"out": str(o), "checkpoints": n_ck, "a0_rows": len(univ0), "a1_rows": len(univ1), "slices": slices,
            "derive": len(derive_tab), "perm": len(perm_tab), "rows": len(s)}
    Path(str(o) + ".meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta))
    return 0


if __name__ == "__main__":
    sys.exit(main())
