"""Reason 3 at corpus scale: what KIND of constant fills each corpus_v5c BASE slot occurrence, and for
concepts (def/abbrev/instance/structure/class/inductive/opaque) whether the slot shows a body or only a
signature. Build semantics: a premise's type record is the FIRST record carrying pp_type
(`scmd/data/cli.py` premise_universe); no record -> the hypothesis bank (a pure type, never a body).

    cd ~/LeanDLLM/.claude/worktrees/v5c && PYTHONPATH=$PWD PYTHONNOUSERSITE=1 \
        ~/miniconda3/envs/scmd/bin/python /data/scmd/scratch/v5c-review/concept_census.py
"""
import json, re, sys
from collections import Counter
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path.cwd()))
from scmd.data.premise import premise_rest, SOURCE
from scmd.tok.corpus import load_deps_by_module

SHARD = Path("/data/scmd/shards/corpus_v5c")
RECORDS = Path("/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl")
DEPS = Path("/data/scmd/data/v5c/deps_ilean_v5c.jsonl")
atlas = json.load(open(SHARD / "atlas.json")); z = np.load(SHARD / "atlas.npz")
mods = atlas["tables"]["module"]; roles = z["role"]
decls = (SHARD / "decls.txt").read_text(encoding="utf-8").split("\n")[:-1]
deps_by_key = load_deps_by_module(DEPS)
occ = Counter(); occ_by_role = {r: Counter() for r in range(6)}
modcol = z["module"]  # NpzFile re-reads an array on EVERY access: hoist it
for i, name in enumerate(decls):
    ds = deps_by_key.get((mods[modcol[i]], name), ())
    occ.update(ds)
del deps_by_key
print("slot occurrences", sum(occ.values()), "distinct premises", len(occ), flush=True)
first = {}
with RECORDS.open("r", encoding="utf-8") as fh:
    for line in fh:
        for d in (json.loads(line).get("decls") or ()):
            n = d.get("full_name")
            if n in occ and n not in first and d.get("pp_type"):
                first[n] = (d.get("keyword") or "?", d.get("stmt_source") or "", d["pp_type"])
CONCEPT = {"def", "abbrev", "instance", "structure", "class", "inductive", "opaque"}
BODY = re.compile(r":=|\bwhere\b|(^|\s)\|\s")
kind_occ, shows = Counter(), Counter()
examples = {}
for n, k in occ.items():
    if n not in first:
        kind_occ["bank(no record)"] += k; continue
    kw, src, pp = first[n]
    kw = kw.split()[-1] if kw else "?"
    kind_occ[kw] += k
    if kw in CONCEPT:
        rest = premise_rest(n, pp, style=SOURCE, stmt_source=src)
        cls = "body_or_fields" if BODY.search(rest) else "signature_only"
        shows[(kw, cls)] += k
        examples.setdefault((kw, cls), []).append((n, rest[:160])) if len(examples.get((kw, cls), [])) < 3 else None
tot = sum(kind_occ.values())
concept_occ = sum(v for (kw, _), v in shows.items())
sig = sum(v for (kw, c), v in shows.items() if c == "signature_only")
out = {"slot_occurrences": tot, "distinct_premises": len(occ),
       "by_keyword": {k: [v, round(v / tot, 4)] for k, v in kind_occ.most_common()},
       "concept_occurrences": concept_occ, "concept_share": round(concept_occ / tot, 4),
       "concept_signature_only": sig, "concept_signature_only_share": round(sig / max(concept_occ, 1), 4),
       "by_concept_keyword": {f"{kw}/{c}": v for (kw, c), v in sorted(shows.items())},
       "examples": {f"{kw}/{c}": ex for (kw, c), ex in examples.items()}}
print(json.dumps(out, indent=1, ensure_ascii=False))
json.dump(out, open("/data/scmd/scratch/v5c-review/concept_census.json", "w"), indent=1, ensure_ascii=False)
