"""Scale pass over ALL ok rows with my own comparator (proofcmp.compare):
  (1) HA-G1/HB-20 at scale: how many stored proofs are NOT their source span under my comparator
      (expected: rows that write out a local notation, which my comparator does not model);
  (2) Article 4 at scale (HB-05 / HA-09): every ORIGINAL local use (`occ`, prov fvar, binder or not) in the
      value region is mapped into the stored proof; a use whose stored text is still its non-canonical
      written name (not `this`, not `_…`) is an unrenamed local. Grouped by the enclosing tactic.
Writes scale_canon.json."""
import json, os, sys, collections, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lexlean import strip_comments
from proofcmp import compare, map_pos, toks, CANON
R = "/data/scmd/scratch/v5d/ml-review/release"
H = os.path.dirname(os.path.abspath(__file__))
rows = collections.defaultdict(list)
n_ok = 0
with open(f"{R}/text/rows.jsonl") as f:
    for line in f:
        t = json.loads(line)
        if t["status"] != "ok":
            continue
        n_ok += 1
        rows[t["module"]].append((t["row"], t["c"], t["proof"], bool(t.get("row_refs"))))
fails = []
fail_kinds = collections.Counter()
unren_rows = collections.defaultdict(list)
unren_by_tactic = collections.Counter()
unren_by_name = collections.Counter()
n_checked = 0
n_uses = 0
for mod in sorted(rows):
    src = open(f"{R}/text/src/{mod}.lean").read()
    decls = collections.defaultdict(list)
    fv = collections.defaultdict(list)
    with open(f"{R}/text/modules/{mod}.jsonl") as f:
        for line in f:
            o = json.loads(line)
            t = o.get("t")
            if t == "decl" and "value" in o["regions"]:
                for c in o["consts"]:
                    decls[c].append(o)
            elif t == "occ" and o.get("prov") == "fvar" and o.get("original"):
                fv[o["cmd"]].append(o)
    for row, c, proof, written in rows[mod]:
        ds = decls.get(c, [])
        if len(ds) != 1:
            fails.append((row, mod, f"{len(ds)} decls"))
            fail_kinds["decl"] += 1
            continue
        d = ds[0]
        vs, ve = d["regions"]["value"][0], d["e"]
        region = strip_comments(src[vs:ve])
        ok, why, pairs, colmap = compare(region, proof)
        n_checked += 1
        if not ok:
            fails.append((row, mod, ("WRITTEN_OUT " if written else "") + why[:200]))
            fail_kinds["written_out" if written else why.split(":")[0][:40]] += 1
            continue
        pl = proof.split("\n")
        for o in fv.get(d["cmd"], ()):
            if not (vs <= o["s"] and o["e"] <= ve):
                continue
            stext = src[o["s"]:o["e"]]
            if not stext or not re.match(r"^[^\W\d]", stext) or stext == "this" or stext.startswith("_"):
                continue
            n_uses += 1
            la, ca = map_pos(region, colmap, o["s"] - vs)
            lb, cb = map_pos(region, colmap, o["e"] - vs)
            if ca is None or cb is None or la != lb:
                continue
            ptext = pl[la][ca:cb]
            first = ptext.split(".")[0]
            if ptext == stext and not CANON.match(first) and "_scmdb" not in first:
                unren_rows[row].append((stext, o.get("tactic"), o.get("binder"), o.get("kind"), o.get("macro"),
                                        pl[la].strip()[:120]))
                unren_by_tactic[(o.get("tactic") or "(term)") + " | " + str(o.get("kind"))] += 1
                unren_by_name[stext] += 1
out = {"n_ok": n_ok, "n_checked": n_checked, "n_fail": len(fails), "fail_kinds": dict(fail_kinds),
       "fails": fails[:300], "n_local_uses_checked": n_uses,
       "rows_with_unrenamed_local": len(unren_rows), "unrenamed_by_tactic": dict(unren_by_tactic.most_common(40)),
       "unrenamed_by_name": dict(unren_by_name.most_common(40)),
       "unrenamed_rows": {str(k): v for k, v in list(unren_rows.items())}}
json.dump(out, open(f"{H}/scale_canon.json", "w"), ensure_ascii=False, indent=1)
print({k: v for k, v in out.items() if k not in ("fails", "unrenamed_rows")})
print("first fails:", fails[:12])
