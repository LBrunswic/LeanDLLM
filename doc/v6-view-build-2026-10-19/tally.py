"""The built v6 view's rows per family and per slice, with and without `Definitions.**` (review F5,
the maintainer's open decision), and its trainable count under the five-slice assignment.
Usage: python doc/v6-view-build-2026-10-19/tally.py <view dir> > tally.json
"""
import collections, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np
from scmd.data.view.shard2 import Shard2
from scmd.data.view import splits2 as S

view = Path(sys.argv[1])
s = Shard2(view)
man = s.manifest
root = collections.Counter(s.modules[int(m)].split(".")[0] for m in s.module.tolist())
out = {"view_id": man["view"]["view_id"], "n_examples": len(s), "by_root": dict(root),
       "n_examples_without_definitions": len(s) - root.get("Definitions", 0),
       "refusals": man["stats"]["refusals"], "by_family": man["stats"]["by_family"],
       "filters": man.get("filters")}
sp = view / "splits.json"
if sp.is_file():
    doc = json.loads(sp.read_text(encoding="utf-8"))
    names = list(S.splits_of(doc))
    side = doc["assignment_by_id"]
    consts = s.const.tolist()
    mods = [s.modules[int(m)] for m in s.module.tolist()]
    train = [i for i, c in enumerate(consts) if all(side[str(c)][k] == "train" for k in names)]
    tr_root = collections.Counter(mods[i].split(".")[0] for i in train)
    out["splits"] = {"names": names, "stats": doc["stats"],
                     "trainable": len(train), "trainable_by_root": dict(tr_root),
                     "trainable_without_definitions": len(train) - tr_root.get("Definitions", 0),
                     "a1_trainable (Mathlib+Init+Std)": sum(tr_root.get(k, 0) for k in ("Mathlib", "Init", "Std")),
                     "slices": {k: {kk: vv for kk, vv in v.items() if kk not in ("const_ids", "names")}
                                for k, v in doc.get("slices", {}).items()}}
    for k, v in out["splits"]["slices"].items():
        if "carry" in v:
            v["carry"] = {kk: vv for kk, vv in v["carry"].items() if kk != "entries"}
    b = 64
    for lab, n in (("all", len(train)), ("without_definitions", out["splits"]["trainable_without_definitions"]),
                   ("a1", out["splits"]["a1_trainable (Mathlib+Init+Std)"])):
        spe = -(-n // b)
        out["splits"][f"steps_per_epoch_{lab}"] = spe
        out["splits"][f"epochs_for_756900_{lab}"] = round(756900 / spe, 2) if spe else None
        out["splits"][f"epochs_at_1x_{lab}"] = round(252300 / spe, 2) if spe else None
print(json.dumps(out, indent=1))
