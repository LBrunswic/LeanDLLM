"""D4 — a TRAINING-row population whose proof-length histogram matches val1000's, so seen vs unseen can be compared
without the length confound (train1000 is uniform over train rows: mean proof 31.6 tokens vs val1000's 47.0).

Rule (fixed before any loss is read): bin val1000's proof lengths by the held-out script's own canvas buckets
(≤15, 16–31, 32–63, 64–127, 128–255, ≥256 tokens); for each bin draw the same count uniformly without replacement
from rows train-side in EVERY split, with random.Random(20261018); one fixture per view, identical names. Written
in the population format `v5e_cli.carry_population` accepts. Not a gated population, not an [m] figure.
Run from ~/LeanDLLM-s43h-draw.
"""
from __future__ import annotations
import argparse, json, random, sys
from collections import Counter
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path.cwd()))

SEED = 20261018
OUT = Path("/home/maxbrain/LeanDLLM/.claude/worktrees/bridge-cse_01B7J6HHAbYwvZk5u9LiywnE/doc/v5e-training-review-2026-10-18/d4")
CONFIGS = {"base": "configs/pilot40m-v5e-none.toml", "deep": "configs/pilot40m-v5e-nonedeep.toml"}
VAL = "/data/scmd/data/s43h_v1/val/val1000.base.json"
BINS = [0, 16, 32, 64, 128, 256, 10 ** 9]


def main():
    from scmd.eval import v5e_cli as C
    from scmd.eval import v5e_draw as D
    from scmd.eval import v5e_population as P
    per_view = {}
    for tag, cfgp in CONFIGS.items():
        _c, _s, src = C._source(argparse.Namespace(host="", config=cfgp, set=[]))
        shard = src.shard
        sdoc = src.splits_doc or json.loads((shard.dir / "splits.json").read_text("utf-8"))
        off = np.fromfile(shard.dir / "examples" / "proof.off", dtype=np.int64); plen = np.diff(off)
        consts = shard.consts
        names = [str(consts[int(c)]["name"]) for c in shard.const.tolist()]
        dup = Counter(names)
        side = sdoc["assignment_by_id"]
        key_of = {}
        train_keys = []
        for i, (c, nm) in enumerate(zip(shard.const.tolist(), names)):
            k = nm if dup[nm] == 1 else f"{nm}@{consts[int(c)]['module']}"
            key_of[i] = k
            if all(v == "train" for v in side[str(int(c))].values()):
                train_keys.append((k, int(plen[i])))
        vkeys = P.load_fixture(VAL)["populations"]["test1000"]["names"]
        vrows = [r for _k, r in D.rows_for(shard, sdoc, vkeys)]
        vlen = plen[np.array(vrows)]
        per_view[tag] = (sorted(train_keys), vlen, shard.manifest["view"])
    base_keys, vlen, _ = per_view["base"]
    if per_view["deep"][0] != base_keys:
        raise SystemExit("the two views do not offer the same train keys")
    rng = random.Random(SEED)
    names = []
    hist = {}
    for lo, hi in zip(BINS[:-1], BINS[1:]):
        need = int(((vlen >= lo) & (vlen < hi)).sum())
        pool = [k for k, l in base_keys if lo <= l < hi]
        pick = rng.sample(pool, need)
        names += pick
        hist[f"{lo}-{hi - 1 if hi < 10**8 else 'max'}"] = {"val1000": need, "pool": len(pool)}
    sha = P.names_sha(names)
    OUT.mkdir(parents=True, exist_ok=True)
    for tag, (_k, _v, man) in per_view.items():
        doc = {"format": P.FORMAT, "final": False, "_doc": __doc__.split("\n\n")[0] + f" View: {tag}.",
               "populations": {"test1000": {"names": names, "names_sha256": sha, "n": len(names), "seed": SEED,
                                            "view_id": man["view_id"], "database_id": man["database_id"],
                                            "rule": "TRAINING ROWS, proof-length histogram matched to val1000 by canvas bucket",
                                            "bins": hist}}}
        p = OUT / f"train1000lm.{tag}.json"
        p.write_text(json.dumps(doc, indent=1) + "\n", "utf-8")
        P.load_fixture(p)
        print(f"{p}: {len(names)} names, sha {sha[:16]}, bins {hist}")


if __name__ == "__main__":
    main()
