"""s01 — match corpus_v5c's Mathlib rows to v5d-ml's rows by (module, user name), and diagnose
every row that has no partner.

corpus_v5c side (shard d8edcd75..., /data/scmd/shards/corpus_v5c):
  * atlas.npz `library`/`module`/`keyword`/`is_private` + atlas.json tables, decls.txt (row order);
  * the v5c review's own index of canon_v9/records.jsonl (provenance lane, p1_records.pkl): every
    declaration v5c's extraction saw, with module, keyword, is_thm, and the per-module `ok` flag.
v5d-ml side (database 258bae4d..., the release dir):
  * rows.jsonl (`name`, `module`, `const`, `flags`), streamed;
  * text/rows.jsonl (`status`, `check`), streamed, same order (VALIDATE text_rows_aligned);
  * exclusions.jsonl (`name`, `module`, `reason`, `parent`), streamed.
A v5d-ml private name is `_private.<module>.<n>.<user name>`; v5c stores the user name
(decls.txt holds no `_private`), so the key is (module, user name) on both sides.

Writes out/match.json (counts + examples) and out/pairs.tsv (v5c_row, v5d_row, module, name,
v5d text status).
"""
import collections
import json
import pickle
import re
import sys
import time
from pathlib import Path

import numpy as np

T0 = time.time()
REL = Path("/data/scmd/scratch/v5d/ml-review/release")
V5C = Path("/data/scmd/shards/corpus_v5c")
P1 = Path("/data/scmd/scratch/v5c-review/tmp/provenance/p1_records.pkl")
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/before-after/out")
PRIV = re.compile(r"^_private\.(.+?)\.(\d+)\.(.+)$")


def log(*a):
    print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)


def user_name(name, module):
    m = PRIV.match(name)
    if not m:
        return name, False, None
    return m.group(3), True, m.group(1)


# ---------------- v5d-ml ----------------
d_rows = []          # (name, module, const, private)
priv_mod_mismatch = 0
for r in (json.loads(l) for l in open(REL / "rows.jsonl", encoding="utf-8")):
    un, is_priv, pmod = user_name(r["name"], r["module"])
    if is_priv and pmod != r["module"]:
        priv_mod_mismatch += 1
    d_rows.append((un, r["module"], r["const"], is_priv, bool(r["flags"].get("instance")),
                   bool(r["flags"].get("shares_range"))))
d_status = []
for k, t in enumerate(json.loads(l) for l in open(REL / "text" / "rows.jsonl", encoding="utf-8")):
    assert t["row"] == k and t["c"] == d_rows[k][2], (k, t["row"], t["c"])
    d_status.append((t["status"], t.get("check")))
log("v5d-ml rows", len(d_rows), "private/module mismatches", priv_mod_mismatch)
d_key = collections.defaultdict(list)
for k, (un, mod, c, p, inst, sr) in enumerate(d_rows):
    d_key[(mod, un)].append(k)
d_dupkeys = {k: v for k, v in d_key.items() if len(v) > 1}
excl = {}
excl_reason_n = collections.Counter()
for e in (json.loads(l) for l in open(REL / "exclusions.jsonl", encoding="utf-8")):
    un, _, _ = user_name(e["name"], e["module"])
    excl.setdefault((e["module"], un), (e["reason"], e.get("parent")))
    excl_reason_n[e["reason"]] += 1
d_mod_names = collections.defaultdict(set)
for (mod, un) in d_key:
    d_mod_names[un].add(mod)
log("exclusions", sum(excl_reason_n.values()), dict(excl_reason_n), "dup v5d keys", len(d_dupkeys))

# ---------------- corpus_v5c ----------------
atlas = json.load(open(V5C / "atlas.json"))
T = atlas["tables"]
z = np.load(V5C / "atlas.npz")
lib = np.asarray(z["library"]); modc = np.asarray(z["module"]); kwc = np.asarray(z["keyword"])
privc = np.asarray(z["is_private"])
decls = (V5C / "decls.txt").read_text(encoding="utf-8").split("\n")[:-1]
assert len(decls) == len(lib) == 697393
MATH = T["library"].index("mathlib")
c_rows = [i for i in range(len(decls)) if lib[i] == MATH]
c_key = collections.defaultdict(list)
for i in c_rows:
    c_key[(T["module"][int(modc[i])], decls[i])].append(i)
c_dupkeys = {k: v for k, v in c_key.items() if len(v) > 1}
log("v5c mathlib rows", len(c_rows), "distinct keys", len(c_key), "dup keys", len(c_dupkeys))

# ---------------- match ----------------
pairs = []                      # (v5c_row, v5d_row)
c_unmatched, d_matched = [], set()
for key, cis in c_key.items():
    dks = d_key.get(key)
    if dks:
        # one-to-one where both sides are unique; record ambiguity otherwise
        for ci, dk in zip(cis, dks):
            pairs.append((ci, dk))
            d_matched.add(dk)
        for ci in cis[len(dks):]:
            c_unmatched.append((ci, "dup_key_extra_v5c"))
    else:
        for ci in cis:
            c_unmatched.append((ci, None))
log("pairs", len(pairs), "v5c unmatched", len(c_unmatched))

# ---------------- diagnose v5c-only ----------------
p1 = pickle.load(open(P1, "rb"))
rec_by_key = collections.defaultdict(list)
for k in range(len(p1["names"])):
    if p1["libs"][p1["lib_idx"][k]] != "mathlib":
        continue
    rec_by_key[(p1["modules"][k], p1["names"][k])].append(k)
line_ok = {}
for ln in p1["lines"]:
    if ln["library"] == "mathlib":
        line_ok[ln["module"]] = ln["ok"]
log("v5c records index: mathlib decl keys", len(rec_by_key), "mathlib module lines", len(line_ok),
    "not ok", sum(1 for v in line_ok.values() if not v))

c_diag = collections.Counter()
c_diag_eg = collections.defaultdict(list)
unresolved_names = {}
for ci, why in c_unmatched:
    mod = T["module"][int(modc[ci])]
    nm = decls[ci]
    kw = T["keyword"][int(kwc[ci])]
    if why is None:
        e = excl.get((mod, nm))
        if e:
            why = f"v5d_excluded:{e[0]}"
        elif nm in d_mod_names:
            why = "v5d_row_in_other_module"
        else:
            why = "not_a_v5d_row_or_exclusion"
            unresolved_names[nm] = (ci, mod, kw)
    c_diag[(why, kw)] += 1
    if len(c_diag_eg[(why, kw)]) < 8:
        c_diag_eg[(why, kw)].append([int(ci), mod, nm])

# ---------------- diagnose v5d-only ----------------
c_mods = {T["module"][int(modc[i])] for i in c_rows}
d_diag = collections.Counter()
d_diag_eg = collections.defaultdict(list)
for k, (un, mod, c, p, inst, sr) in enumerate(d_rows):
    if k in d_matched:
        continue
    st, chk = d_status[k]
    if st == "not_written":
        why = "v5d_not_written(attribute twin)"
    elif mod not in line_ok:
        why = "module_absent_from_v5c_records"
    elif not line_ok[mod]:
        why = "module_not_ok_in_v5c_records"
    elif mod not in c_mods:
        why = "module_ok_in_records_but_no_v5c_row"
    else:
        recs = rec_by_key.get((mod, un))
        if not recs:
            why = "decl_absent_from_v5c_records"
        else:
            kws = sorted({p1["kw"][x] for x in recs})
            why = "in_v5c_records_but_no_row:" + ("thm" if any(p1["is_thm"][x] for x in recs) else "not_thm") \
                  + ":" + "/".join(kws)
    key = (why, st if st != "not_written" else "-", "instance" if inst else "")
    d_diag[key] += 1
    if len(d_diag_eg[key]) < 8:
        d_diag_eg[key].append([k, mod, un, chk])

# ---------------- write ----------------
with open(OUT / "pairs.tsv", "w", encoding="utf-8") as fo:
    fo.write("v5c_row\tv5d_row\tmodule\tname\tv5d_status\tv5d_check\n")
    for ci, dk in sorted(pairs):
        st, chk = d_status[dk]
        fo.write(f"{ci}\t{dk}\t{d_rows[dk][1]}\t{d_rows[dk][0]}\t{st}\t{chk}\n")
json.dump({str(k): v for k, v in unresolved_names.items()}, open(OUT / "v5c_unresolved_names.json", "w"))
st_of_matched = collections.Counter(d_status[dk] for _, dk in pairs)
res = {
    "v5c": {"corpus_id": "d8edcd7502f2560e53864e5f8ea995408613d3b739ee253490532574cb0e2386",
            "mathlib_rows": len(c_rows), "distinct_keys": len(c_key), "dup_keys": len(c_dupkeys),
            "dup_key_examples": [[list(k), v] for k, v in list(c_dupkeys.items())[:10]]},
    "v5d_ml": {"database_id": json.load(open(REL / "MANIFEST.json"))["database_id"], "rows": len(d_rows),
               "status": dict(collections.Counter(s for s, _ in d_status)),
               "dup_keys": len(d_dupkeys), "dup_key_examples": [[list(k), v] for k, v in list(d_dupkeys.items())[:10]],
               "private_rows": sum(1 for x in d_rows if x[3]), "private_module_mismatch": priv_mod_mismatch,
               "exclusions": dict(excl_reason_n)},
    "pairs": len(pairs),
    "pairs_by_v5d_status": {f"{s}|{c}": n for (s, c), n in st_of_matched.most_common()},
    "pairs_by_v5d_status_coarse": dict(collections.Counter(d_status[dk][0] for _, dk in pairs)),
    "v5c_unmatched": len(c_unmatched),
    "v5c_unmatched_by_reason_keyword": {f"{w}|{kw}": n for (w, kw), n in c_diag.most_common()},
    "v5c_unmatched_examples": {f"{w}|{kw}": v for (w, kw), v in c_diag_eg.items()},
    "v5d_unmatched": len(d_rows) - len(d_matched),
    "v5d_unmatched_by_reason": {"|".join(k): n for k, n in d_diag.most_common()},
    "v5d_unmatched_examples": {"|".join(k): v for k, v in d_diag_eg.items()},
    "v5c_records_mathlib_modules_not_ok": sorted(m for m, ok in line_ok.items() if not ok)[:200],
    "n_v5c_records_mathlib_modules_not_ok": sum(1 for v in line_ok.values() if not v),
    "elapsed_s": round(time.time() - T0, 1),
}
json.dump(res, open(OUT / "match.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in res.items() if "examples" not in k and "not_ok" not in k}, indent=1,
                 ensure_ascii=False))
