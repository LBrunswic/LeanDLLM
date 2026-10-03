"""s09 — measurements the 30-row reading pointed at (OK population: matched pairs, v5d-ml status ok).

v5d-ml (out/v5d_rows.jsonl, out/v5d_sigs.pkl):
  (a) depth-1 constants with no accepted signature (a view refuses the row: `gold_unrenderable`):
      by name shape (internal auxiliary `match_N` / `proof_N` / `eq_N` ...) and by whether any render
      record exists at all;
  (b) statement ladder rung (L0..L6) against depth-1 size and the instance-role share of depth-1;
  (c) statement length (chars) against corpus_v5c's own `stmt_chars` (atlas.npz: the source statement,
      keyword and written name included), per matched row;
  (d) depth-1 signatures carrying machine names (`x_scmdb`, `inst_scmdb`), an explicit `@`, or explicit
      universe arguments `.{` — readability markers of the higher ladder rungs.
corpus_v5c (verify_slots render_txt.pkl / idx.npz, out/v5c_deps.pkl):
  (e) gold slot occurrences whose text has no depth-0 ` : ` (binders shown, no type), on OK rows.
Writes out/extra.json."""
import collections, json, pickle, re, statistics
from pathlib import Path
import numpy as np
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/before-after/out")
VS = Path("/data/scmd/scratch/v5c-review/tmp/verify_slots")
S = pickle.load(open(OUT / "v5d_sigs.pkl", "rb"))
sig, names, roles = S["sig"], S["names"], S["roles"]
name2c = {v: k for k, v in names.items()}
AUX = re.compile(r"(^|\.)(match_\d+|proof_\d+|_proof_\d+|eq_\d+|_simp_\d+|_auxLemma\.\d+|_unfold|_sunfold)$|\._")
res = {}
miss_occ, miss_rows, miss_kind, miss_eg = 0, 0, collections.Counter(), collections.defaultdict(list)
lvl_d1 = collections.defaultdict(list); lvl_inst = collections.Counter(); lvl_n = collections.Counter()
ratio, v5d_chars, v5c_chars = [], [], []
z = np.load("/data/scmd/shards/corpus_v5c/atlas.npz"); sc = np.asarray(z["stmt_chars"])
marks = collections.Counter(); n_sig = 0
seen_c = set()
for l in open(OUT / "v5d_rows.jsonl", encoding="utf-8"):
    o = json.loads(l)
    if o["status"] != "ok":
        continue
    d1 = o["depth1"]
    m = 0
    for nm in d1:
        c = name2c.get(nm)
        x = sig.get(c) if c is not None else None
        if x is None or not x[3]:
            m += 1
            k = ("internal_aux_name" if AUX.search(nm) else "other_name") + ("|no_render_record" if x is None else f"|refused:{x[1]}")
            miss_kind[k] += 1
            if len(miss_eg[k]) < 12:
                miss_eg[k].append([o["row"], nm])
        elif c not in seen_c:
            seen_c.add(c)
            t = x[4]
            n_sig += 1
            marks["x_scmdb_or_inst_scmdb"] += ("_scmdb" in t)
            marks["explicit_at"] += bool(re.search(r"(^|[\s(])@", t))
            marks["explicit_universe_args"] += (".{" in t)
            marks["named_arg_(x := )"] += bool(re.search(r"\(\w+ := ", t))
    miss_occ += m; miss_rows += m > 0
    L = o.get("stmt_level")
    lvl_n[L] += 1
    lvl_d1[L].append(o["sig"]["n"])
    lvl_inst[L] += o["sig"]["roles"].get("instance", 0)
    if o.get("stmt_chars"):
        a, b = o["stmt_chars"], int(sc[o["v5c_row"]])
        if b > 0:
            ratio.append(a / b); v5d_chars.append(a); v5c_chars.append(b)
res["a_missing_signature_OK"] = {"occurrences": miss_occ, "rows": miss_rows, "by_kind": dict(miss_kind.most_common()),
                                 "examples": dict(miss_eg)}
res["b_statement_level_OK"] = {str(L): {"rows": lvl_n[L], "depth1_mean": round(statistics.mean(lvl_d1[L]), 2),
                                        "depth1_median": statistics.median(lvl_d1[L]),
                                        "instance_role_per_row": round(lvl_inst[L] / lvl_n[L], 2)}
                               for L in sorted(lvl_n, key=lambda x: (x is None, x))}
q = lambda xs, p: sorted(xs)[int(p * (len(xs) - 1))]
res["c_statement_chars_v5d_vs_v5c_stmt_source_OK"] = {
    "rows": len(ratio), "ratio_median": round(statistics.median(ratio), 3), "ratio_p10": round(q(ratio, .1), 3),
    "ratio_p90": round(q(ratio, .9), 3), "ratio_p99": round(q(ratio, .99), 3),
    "v5d_chars_median": statistics.median(v5d_chars), "v5c_stmt_chars_median": statistics.median(v5c_chars),
    "rows_v5d_longer_x2": sum(r > 2 for r in ratio), "rows_v5d_longer_x5": sum(r > 5 for r in ratio)}
res["d_signature_readability_markers_distinct_depth1_OK"] = {"distinct_signatures": n_sig, **dict(marks)}
# (e) corpus_v5c typeless gold slots on OK rows
rt = pickle.load(open(VS / "render_txt.pkl", "rb"))["shard_txt"]
nm5 = pickle.load(open(VS / "names.pkl", "rb"))["names"]
nid = {n: i for i, n in enumerate(nm5)}
deps = pickle.load(open(OUT / "v5c_deps.pkl", "rb"))
ok = [int(l.split("\t")[0]) for l in list(open(OUT / "pairs.tsv"))[1:] if l.split("\t")[4] == "ok"]
OPEN, CLOSE = "([{⟨⦃⟦", ")]}⟩⦄⟧"
def has_top_colon(t):
    d = 0
    for i, ch in enumerate(t):
        if ch in OPEN: d += 1
        elif ch in CLOSE: d = max(0, d - 1)
        elif d == 0 and ch == ":" and (i + 1 >= len(t) or t[i + 1] not in "=:") and (i == 0 or t[i - 1] != ":"):
            return True
    return False
cache = {}
typeless_occ = typeless_rows = tot = 0
eg = []
for r in ok:
    hit = 0
    for d in deps[r][0]:
        i = nid.get(d)
        if i is None:
            continue
        tot += 1
        v = cache.get(i)
        if v is None:
            t = rt[i]
            v = cache[i] = (t.strip() != "") and not has_top_colon(t)
        if v:
            hit += 1
            if len(eg) < 15:
                eg.append([r, d, rt[i][:120]])
    typeless_occ += hit; typeless_rows += hit > 0
res["e_v5c_gold_slots_without_type_OK"] = {"slot_occurrences": tot, "typeless_occurrences": typeless_occ,
                                           "frac": round(typeless_occ / tot, 6), "rows": typeless_rows,
                                           "rows_frac": round(typeless_rows / len(ok), 6), "examples": eg}
json.dump(res, open(OUT / "extra.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: (v if k != "a_missing_signature_OK" else {x: y for x, y in v.items() if x != "examples"})
                  for k, v in res.items() if k != "e_v5c_gold_slots_without_type_OK"}, indent=1, ensure_ascii=False))
print(json.dumps({k: v for k, v in res["e_v5c_gold_slots_without_type_OK"].items() if k != "examples"}))
for e in res["e_v5c_gold_slots_without_type_OK"]["examples"][:8]: print("  ", e)
for k, v in res["a_missing_signature_OK"]["examples"].items(): print(k, v[:6])
