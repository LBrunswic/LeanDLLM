"""#6 UniverseRuleClaim: re-derive the encode view's universe from its own arrays.

The builder's rule (scmd/data/view/build2.py:897-921): `uni_ids = gold ∪ ⋃_{targets} d1 ∪ ⋃_{gold} d1`, then
each id whose slot stream encodes is a universe entry (`universe/ids.i64`, ascending); the others are counted
`universe_unencodable`. `gold` is every emitted row's write set (`examples/w`), `targets` the rows' consts
(`examples/const.i64`), and `d1 = self.d1` (cutoff_v1's `d1_ranked`), which the build STORED for every target
(`examples/d1`) and every universe constant (`universe/d1`). So the rule is re-derivable from the arrays alone
whenever every gold member is in the universe (its d1 is then stored) — this script checks that, recounts, and
lists the ids the rule admits that the universe does not hold (the unencodable ones). It also checks that a
target that is also a universe constant has the same d1 in both arrays (one function, two copies). Read-only.

    PYTHONNOUSERSITE=1 PYTHONPATH=/home/maxbrain/LeanDLLM-lp2 ~/miniconda3/envs/scmd/bin/python \
        lean/scmd-lp/tools/evidence/universe_rule.py --out /data/scmd/scratch/v6/lp-evidence/universe_rule.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


def ragged(root: Path, name: str):
    return (np.fromfile(root / f"{name}.i32", dtype=np.int32), np.fromfile(root / f"{name}.off", dtype=np.int64))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--view", default="/data/scmd/shards/corpus_v6_ml_view")
    ap.add_argument("--out", default="", help="write the document here too (stdout always)")
    a = ap.parse_args()
    R = Path(a.view)
    man = json.loads((R / "manifest.json").read_text(encoding="utf-8"))
    const = np.fromfile(R / "examples" / "const.i64", dtype=np.int64)
    w, _ = ragged(R / "examples", "w")
    d1, d1o = ragged(R / "examples", "d1")
    ids = np.fromfile(R / "universe" / "ids.i64", dtype=np.int64)
    ud1, ud1o = ragged(R / "universe", "d1")
    pos = {int(c): j for j, c in enumerate(ids.tolist())}
    gold = set(w.tolist())
    gold_outside = sorted(c for c in gold if c not in pos)
    uni = set(gold)
    uni.update(d1.tolist())
    for c in gold:
        j = pos.get(c)
        if j is not None:
            uni.update(ud1[ud1o[j]:ud1o[j + 1]].tolist())
    d1_disagree = 0
    n_target_in_universe = 0
    for i, c in enumerate(const.tolist()):
        j = pos.get(int(c))
        if j is None:
            continue
        n_target_in_universe += 1
        if d1[d1o[i]:d1o[i + 1]].tolist() != ud1[ud1o[j]:ud1o[j + 1]].tolist():
            d1_disagree += 1
    ids_set = set(ids.tolist())
    out = {"format": "scmd-lp-evidence/universe-rule/1", "view": a.view,
           "n_targets": int(len(const)), "n_w_entries": int(len(w)), "gold_pool": len(gold),
           "gold_outside_universe": len(gold_outside), "n_rule": len(uni), "n_universe": int(len(ids)),
           "ids_ascending": bool(np.all(ids[1:] > ids[:-1])), "universe_outside_rule": len(ids_set - uni),
           "rule_outside_universe": sorted(int(x) for x in uni - ids_set),
           "n_target_in_universe": n_target_in_universe, "target_d1_disagree": d1_disagree,
           "manifest_gold_pool": man["stats"]["universe"]["gold_pool"],
           "manifest_universe_unencodable": man["stats"]["universe"]["universe_unencodable"],
           "manifest_n_universe": man["n_universe"]}
    if a.out:
        Path(a.out).write_text(json.dumps(out, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, sort_keys=True))


if __name__ == "__main__":
    main()
