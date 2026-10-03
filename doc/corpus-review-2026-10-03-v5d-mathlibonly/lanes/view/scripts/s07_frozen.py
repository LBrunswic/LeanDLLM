"""s07_frozen: the frozen evaluation populations (tests/fixtures/eval_populations.json, minus train400)
against this database and view: each frozen name -> the constants of that display name, their text
row status and the replay's view reason. Writes out/frozen.json."""
from __future__ import annotations

import array
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5d-view")
from scmd.data.vendor import scmdb_reader as R  # noqa: E402
from scmd.data.view import splits as S  # noqa: E402

REL = Path("/data/scmd/scratch/v5d/ml-review/release")
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/view/out")
FIX = "/home/maxbrain/LeanDLLM-v5d-view/tests/fixtures/eval_populations.json"
doc = json.loads(Path(FIX).read_text())
pops = {k: set(v["names"]) for k, v in doc["populations"].items() if isinstance(v, dict) and "names" in v}
frozen = set(S.frozen_names(FIX))
n_parent = array.array("i", [0]); n_kind = bytearray(b"s"); n_part: list = [""]
for line in open(REL / "names.jsonl", encoding="utf-8"):
    p, k, x = json.loads(line)[:3]
    n_parent.append(p); n_kind.append(ord(k)); n_part.append(x)


def parts_of(i):
    out = []
    while i:
        out.append((chr(n_kind[i]), n_part[i])); i = n_parent[i]
    return tuple(reversed(out))


hits = collections.defaultdict(list)
for line in open(REL / "constants.jsonl", encoding="utf-8"):
    c = json.loads(line)
    nm = R.display_parts(R.user_parts(parts_of(c["name"])))
    if nm in frozen:
        hits[nm].append({"c": c["id"], "module": c["module"], "kind": c["kind"]})
rep = {}
for line in open(OUT / "replay_rows.jsonl", encoding="utf-8"):
    o = json.loads(line)
    rep[o["c"]] = o
excl = {}
want = {h["c"] for v in hits.values() for h in v}
for line in open(REL / "exclusions.jsonl", encoding="utf-8"):
    e = json.loads(line)
    if e["const"] in want:
        excl[e["const"]] = e.get("reason")
res = {"populations": {k: len(v) for k, v in pops.items()}, "n_frozen_names": len(frozen),
       "overlap_heldout600_pinned200": len(pops.get("heldout600", set()) & pops.get("pinned200", set()))}
why = collections.Counter()
detail = []
for nm in sorted(frozen):
    hs = hits.get(nm, [])
    if not hs:
        w = "absent_from_database"
    elif len(hs) > 1:
        w = "several_constants:" + ",".join(sorted({str(h["module"]).split(".")[0] for h in hs}))
    else:
        c = hs[0]["c"]
        o = rep.get(c)
        if o is None:
            w = f"not_a_row:{excl.get(c, 'not_a_target_theorem')}"
        else:
            w = "view_row" if o["reason"] == "emitted" else f"refused:{o['reason']}"
    why[w] += 1
    if w != "view_row":
        detail.append({"name": nm, "why": w, "constants": hs[:3],
                       "populations": [k for k, v in pops.items() if nm in v]})
res["by_outcome"] = dict(why.most_common())
res["non_mathlib_modules_among_hits"] = sum(1 for v in hits.values() for h in v if not str(h["module"]).startswith("Mathlib."))
res["not_view_rows"] = detail
(OUT / "frozen.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n")
print(json.dumps({k: v for k, v in res.items() if k != "not_view_rows"}, indent=1))
