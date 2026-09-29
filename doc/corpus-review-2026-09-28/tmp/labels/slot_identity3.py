import json, pickle, sys, re
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
sys.path.insert(0, str(Path(__file__).parent))
from scmd.data.shard import ShardReader
from fetch import fetch
TMP = Path("/data/scmd/scratch/v5c-review/tmp/labels")
A = pickle.loads((TMP / "pass_a.pkl").read_bytes())
decls = A["decls"]
ord_key = {o: (mod, name) for name, lst in decls.items() for o, mod, priv, pp in lst}
reader = ShardReader("/data/scmd/shards/corpus_v5c", check_geometry=False)
ords = reader.decl_ords()
deps_by_key = {}
with open("/data/scmd/data/v5c/deps_ilean_v5c.jsonl") as fh:
    for line in fh:
        for d in json.loads(line)["decls"]:
            deps_by_key[(d["module"], d["full_name"])] = d["deps"]
first_pp = {}
for name, lst in decls.items():
    for o, mod, priv, pp in lst:
        if pp: first_pp[name] = (o, mod, priv); break
pairs = []
for i, o in enumerate(ords):
    mod, name = ord_key[int(o)]
    for d in deps_by_key[(mod, name)]:
        fp = first_pp.get(d)
        if fp is None: continue
        lst = decls[d]
        own = [x for x in lst if x[1] == mod]
        if own and fp[1] != mod:
            pairs.append((i, d, fp[0], [x[0] for x in own], "own_elsewhere"))
        elif not own and len({x[1] for x in lst}) > 1:
            pairs.append((i, d, fp[0], [x[0] for x in lst if x[0] != fp[0]], "not_own_multi"))
need = set()
for p in pairs: need.add(p[2]); need.update(p[3])
got = fetch(need, keys=("full_name", "module", "stmt_source", "pp_type", "is_private", "keyword"))
QUAL = re.compile(r"(?<![\w.'])(?:[A-Za-z_][\w']*\.)+(?=[A-Za-z_Ͱ-Ͽᴀ-ᶿ])")
def norm(s):
    s = QUAL.sub("", s or "")
    return " ".join(s.split())
# alpha-normalise binder names: rename every {x : ..}/(x : ..)/[x : ..] binder in order of appearance
BIND = re.compile(r"[({\[⦃]\s*([^:(){}\[\]⦃⦄]+?)\s*:")
def alpha(s):
    s = norm(s)
    names = []
    for m in BIND.finditer(s):
        names += m.group(1).split()
    mp = {}
    for n in names:
        if n not in mp and re.fullmatch(r"[\w'₀-₉]+", n): mp[n] = f"v{len(mp)}"
    if not mp: return s
    pat = re.compile(r"(?<![\w'.])(" + "|".join(re.escape(k) for k in sorted(mp, key=len, reverse=True)) + r")(?![\w'])")
    return pat.sub(lambda m: mp[m.group(1)], s)
c = Counter(); ex = defaultdict(list); rows = defaultdict(set)
for i, d, ro, owns, kind in pairs:
    r = got[ro]
    lvl = "identical_pp"
    if not any(" ".join((got[x].get("pp_type") or "").split()) == " ".join((r.get("pp_type") or "").split()) for x in owns):
        lvl = "same_after_qual_strip" if any(norm(got[x].get("pp_type")) == norm(r.get("pp_type")) for x in owns) else (
              "same_after_alpha" if any(alpha(got[x].get("pp_type")) == alpha(r.get("pp_type")) for x in owns) else "DIFFERENT")
    c[(kind, lvl)] += 1
    rows[(kind, lvl)].add(i)
    if lvl == "DIFFERENT" and len(ex[kind]) < 30:
        x = owns[0]
        ex[kind].append({"row": i, "dep": d, "rendered_from": r.get("module"), "rendered_pp": (r.get("pp_type") or "")[:400],
                         "other_module": got[x].get("module"), "other_pp": (got[x].get("pp_type") or "")[:400], "other_private": got[x].get("is_private")})
res = {"counts": {f"{k[0]} / {k[1]}": v for k, v in c.items()}, "rows": {f"{k[0]} / {k[1]}": len(v) for k, v in rows.items()}, "examples": ex}
(TMP / "slot_identity3.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
print(json.dumps(res["counts"], indent=1)); print(json.dumps(res["rows"], indent=1))
