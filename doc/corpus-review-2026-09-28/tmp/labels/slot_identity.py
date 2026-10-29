"""Slot identity (labels lane, v5c review): does slot j render the declaration deps[j] DENOTES?

The build renders a slot from `types[name]` = the FIRST records.jsonl record carrying that name and
a pp_type (`scmd/data/cli.py:159-181` premise_universe), or the bank. A dep name is a DEMANGLED
full name (`scmd/lean/ilean.py:152-158`, `demangle`) — so two same-named declarations in different
modules (privates above all, which Lean scopes to their module) collapse to one key.

For every emitted row and every gold slot this counts:
  * the dep's name is declared by >1 record (any module)                 -> multi
  * the dep is a PRIVATE of the row's own module (a record with that name, is_private, in the
    row's module exists) and the FIRST pp_type record is in ANOTHER module     -> wrong_private
  * the dep is declared in the row's own module (public or private) but the first pp_type
    record is elsewhere                                                        -> own_module_elsewhere
Writes slot_identity.json. Analysis, not evidence. No Lean.
"""
import json
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.data.shard import ShardReader  # noqa: E402

TMP = Path("/data/scmd/scratch/v5c-review/tmp/labels")
SHARD = Path("/data/scmd/shards/corpus_v5c")
DEPS = Path("/data/scmd/data/v5c/deps_ilean_v5c.jsonl")
BANK = Path("/data/scmd/data/v5c/bank_merged_v5c.jsonl")

A = pickle.loads((TMP / "pass_a.pkl").read_bytes())
decls = A["decls"]
# ordinal -> (module, name)
ord_key = {}
for name, lst in decls.items():
    for o, mod, priv, pp in lst:
        ord_key[o] = (mod, name)

reader = ShardReader(SHARD, check_geometry=False)
ords = reader.decl_ords()
row_of_ord = {int(o): i for i, o in enumerate(ords)}
n_prem = np.diff(reader._o["premise_len"])

# deps by (module, name)
deps_by_key = {}
with DEPS.open() as fh:
    for line in fh:
        r = json.loads(line)
        for d in r["decls"]:
            deps_by_key[(d["module"], d["full_name"])] = d["deps"]

first_pp = {}
for name, lst in decls.items():
    for o, mod, priv, pp in lst:
        if pp:
            first_pp[name] = (o, mod, priv)
            break
bank = set()
with BANK.open() as fh:
    for line in fh:
        try:
            ch = json.loads(line)
        except json.JSONDecodeError:
            continue
        for r in ch.get("rows", ()):
            if r.get("name") and r.get("hyp_type"):
                bank.add(r["name"])

c = Counter()
ex = defaultdict(list)
per_role = Counter()
z = np.load(SHARD / "atlas.npz")
role = z["role"]
rows_wrong = set()
rows_multi = set()
for o, i in row_of_ord.items():
    mod, name = ord_key[o]
    deps = deps_by_key.get((mod, name))
    if deps is None:
        c["row_no_deps_record"] += 1
        continue
    if len(deps) != int(n_prem[i]):
        c["row_len_mismatch"] += 1
    for d in deps:
        c["slots"] += 1
        lst = decls.get(d, ())
        fp = first_pp.get(d)
        if fp is None:
            c["slot_from_bank" if d in bank else "slot_no_type_anywhere"] += 1
            if not lst:
                c["slot_name_not_in_records"] += 1
            continue
        mods = {m for _o, m, _p, _pp in lst}
        if len(lst) > 1:
            c["slot_multi_record"] += 1
            rows_multi.add(i)
            if len(mods) > 1:
                c["slot_multi_module"] += 1
        own = [x for x in lst if x[1] == mod]
        if own and fp[1] != mod:
            c["slot_declared_in_own_module_but_rendered_from_other"] += 1
            if any(x[2] for x in own):
                c["slot_wrong_private"] += 1
            per_role[int(role[i])] += 1
            rows_wrong.add(i)
            if len(ex["own_elsewhere"]) < 40:
                ex["own_elsewhere"].append({"row": i, "decl": name, "row_module": mod, "dep": d,
                                            "rendered_from": fp[1], "own_private": any(x[2] for x in own),
                                            "n_records": len(lst)})
        elif not own and len(mods) > 1:
            c["slot_multi_module_not_own"] += 1
            if len(ex["ambiguous_not_own"]) < 20:
                ex["ambiguous_not_own"].append({"row": i, "decl": name, "row_module": mod, "dep": d,
                                                "rendered_from": fp[1], "modules": sorted(mods)[:5]})
c["rows_with_wrong_slot"] = len(rows_wrong)
c["rows_with_multi_record_slot"] = len(rows_multi)
out = {"corpus_id": reader.manifest.corpus_id, "counts": dict(c), "wrong_by_role": dict(per_role),
       "examples": ex}
(TMP / "slot_identity.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out["counts"], indent=1))
print(dict(per_role))
