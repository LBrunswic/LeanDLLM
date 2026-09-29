"""Step 6 (splits lane): what `novel_premises` selects on corpus_v5c, and why.

Re-runs the build's call exactly (cli.py:2525: `novel_premises_split({d: deps_by_name.get(d, ())
for d in emitted})` with `deps_by_name = deps_union_by_name(load_deps_by_module(deps))`), checks it
equals splits.json's test side, checks the ordering claim (splits.py:546-553: `rarity` = (min citation
count, name) over candidates that ALL have min count 1), and classifies the premise that makes each
test theorem novel.
"""
import json, sys, time
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path.cwd()))
from scmd.data.splits import novel_premise_violations, novel_premises_split
from scmd.tok.corpus import deps_union_by_name, load_deps_by_module

T = Path("/data/scmd/scratch/v5c-review/tmp/splits")
S = Path("/data/scmd/shards/corpus_v5c")
DEPS = Path("/data/scmd/data/v5c/deps_ilean_v5c.jsonl")
ROLE = {1: "solution", 2: "helper", 3: "shim", 4: "definition", 5: "mathlib"}
t0 = time.time()
decls = (S / "decls.txt").read_text(encoding="utf-8").splitlines()
emitted = set(decls)
asg = json.loads((S / "splits.json").read_text())["assignment"]
z = np.load(S / "atlas.npz")
aj = json.loads((S / "atlas.json").read_text())
role_c, sk_c = z["role"], z["solution_key"]
sktab = aj["tables"]["solution_key"]
first_row = {}
for i, nm in enumerate(decls):
    first_row.setdefault(nm, i)

by_key = load_deps_by_module(DEPS)
mods_of = defaultdict(set)
for (m, nm) in by_key:
    mods_of[nm].add(m)
dbn = deps_union_by_name(by_key)
del by_key
print(f"deps loaded {time.time()-t0:.0f}s", flush=True)
dd = {d: dbn.get(d, ()) for d in emitted}
sp = novel_premises_split(dd)
built_test = {n for n, a in asg.items() if a["novel_premises"] == "test"}
res = {"rebuilt_basis": sp.basis, "rebuilt_n_test": len(sp.test),
       "equals_splits_json_test": set(sp.test) == built_test,
       "violations": len(novel_premise_violations(sp, dbn))}
counts = Counter(p for deps in dd.values() for p in deps)
eligible = sorted(d for d, deps in dd.items() if deps and any(counts[p] == 1 for p in deps))
res["n_eligible"] = len(eligible)
res["min_count_over_eligible"] = sorted({min(counts[p] for p in dd[d]) for d in eligible})
res["test_is_alphabetical_prefix_of_eligible"] = set(eligible[:len(sp.test)]) == set(sp.test)
res["first_test"], res["last_test"], res["first_eligible_train"] = (
    eligible[0], eligible[len(sp.test) - 1], eligible[len(sp.test)])
res["n_premises_distinct"] = len(counts)
res["premises_cited_once"] = sum(1 for c in counts.values() if c == 1)
res["n_emitted_names_with_empty_deps"] = sum(1 for d in dd.values() if not d)


def kind(p, holder):
    if p.startswith("_private."):
        return "private"
    if p.endswith(".solution") and p.startswith("P2MW."):
        ks = sktab[int(sk_c[first_row[holder]])] if int(sk_c[first_row[holder]]) >= 0 else ""
        return "own_solution" if ks and ks in p else "other_solution"
    ms = mods_of.get(p, set())
    if any(m.startswith("Definitions.") for m in ms):
        return "flt_definitions"
    if any(m.startswith("Theorems.") for m in ms):
        return "flt_theorems"
    if any(m.startswith("P2M.") for m in ms):
        return "flt_p2m"
    if any(m.startswith("Mathlib.") for m in ms):
        return "mathlib"
    return "no_deps_record_module"


kinds = Counter(); kinds_by_role = defaultdict(Counter); novel_is_row = Counter()
row_side = Counter(); first_kind_examples = defaultdict(list)
for d in sp.test:
    r = ROLE.get(int(role_c[first_row[d]]))
    nov = [p for p in dd[d] if counts[p] == 1]
    ks = {kind(p, d) for p in nov}
    for k in ks:
        kinds[k] += 1
        kinds_by_role[r][k] += 1
        if len(first_kind_examples[k]) < 4:
            first_kind_examples[k].append({"test": d, "role": r, "novel": [p for p in nov if kind(p, d) == k][:2]})
    is_row = any(p in emitted for p in nov)
    novel_is_row[is_row] += 1
    for p in nov:
        if p in emitted:
            row_side[asg[p]["novel_premises"]] += 1
res["test_names_by_novel_premise_kind"] = dict(kinds.most_common())
res["by_test_role"] = {k: dict(v.most_common()) for k, v in kinds_by_role.items()}
res["test_names_whose_novel_premise_is_itself_an_emitted_row"] = novel_is_row[True]
res["novel_premise_rows_side_on_novel_split"] = dict(row_side)
res["examples"] = dict(first_kind_examples)
res["wall_s"] = round(time.time() - t0, 1)
(T / "s6_novel.json").write_text(json.dumps(res, indent=1) + "\n")
print(json.dumps(res, indent=1))
