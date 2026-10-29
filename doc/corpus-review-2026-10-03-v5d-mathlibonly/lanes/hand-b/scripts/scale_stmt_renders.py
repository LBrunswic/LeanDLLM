"""Database-scale checks on the `stmt` renders that SERVE as statements of `ok` rows, sizing classes the
hand reading found (streamed; one pass over text/rows.jsonl, one over text/renders.jsonl):

1. ladder level distribution (L0..L6) and status of the served statement;
2. statements holding an elaboration auxiliary `._proof_` / `._simp_` (row 38686), a machine binder
   `x_scmdb` (rows 90261, 90837), or explicit universe annotations `.{` (L≥2 renders and source `.{u}`);
3. scoped notation printed vs spelled: for the CategoryTheory heads whose notation is `scoped`
   (CategoryStruct.comp `≫`, CategoryStruct.id `𝟙`, Functor `⥤`, MonoidalCategoryStruct.tensorObj `⊗`,
   tensorHom `⊗ₘ`) and `nhds` (`𝓝`): renders where the constant's span is a `head` (its name spelled)
   vs a `notation` token;
4. spanless binder notations: renders whose text holds ∑ ∏ ⨆ ⨅ ⋂ ⋃ and no span naming the matching
   constant (Finset.sum, Finset.prod, iSup, iInf, Set.iInter, Set.iUnion).

Writes scale_stmt_renders.json in the lane dir and prints a summary.
"""
import collections
import json

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/lanes/hand-b/scale_stmt_renders.json"
SCOPED = {64630: "CategoryStruct.comp (≫)", 64633: "CategoryStruct.id (𝟙)", 71977: "Functor (⥤)",
          105077: "MonoidalCategoryStruct.tensorObj (⊗)", 105075: "MonoidalCategoryStruct.tensorHom (⊗ₘ)",
          736639: "nhds (𝓝)"}
BIG = {"∑": 197598, "∏": 196628, "⨆": 719527, "⨅": 719411, "⋂": 469193, "⋃": 469284}

ok_c = {}
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        if t["status"] == "ok" and t.get("stmt") == "stmt":
            ok_c[t["c"]] = t["row"]
level = collections.Counter()
status = collections.Counter()
aux, aux_ex, scmdb, univ = 0, [], 0, 0
lens = collections.Counter()
scoped = {k: collections.Counter() for k in SCOPED}
scoped_l0 = {k: collections.Counter() for k in SCOPED}
big = {k: collections.Counter() for k in BIG}
big_ex = {k: [] for k in BIG}
lvl_univ = collections.Counter()
n = 0
with open(f"{REL}/text/renders.jsonl", encoding="utf-8") as fh:
    for line in fh:
        if '"form":"stmt"' not in line:
            continue
        r = json.loads(line)
        if r["form"] != "stmt" or r["c"] not in ok_c:
            continue
        n += 1
        text = r.get("text") or ""
        level[r["level"]] += 1
        status[r["status"]] += 1
        if "._proof_" in text or "._simp_" in text:
            aux += 1
            if len(aux_ex) < 10:
                aux_ex.append((ok_c[r["c"]], text[:160]))
        if "x_scmdb" in text:
            scmdb += 1
        if ".{" in text:
            univ += 1
            lvl_univ[r["level"]] += 1
        L = len(text)
        lens["<200" if L < 200 else "200-499" if L < 500 else "500-999" if L < 1000 else ">=1000"] += 1
        kinds = collections.defaultdict(set)
        for s, e, kind, cid, pos in r["spans"]:
            if cid is not None:
                kinds[cid].add(kind)
        for cid in SCOPED:
            if cid in kinds:
                k = kinds[cid]
                kk = "notation" if "notation" in k else "head" if ("head" in k or "head_abbrev" in k) else "other"
                scoped[cid][kk] += 1
                if r["level"] == 0:
                    scoped_l0[cid][kk] += 1
        for sym, cid in BIG.items():
            if sym in text:
                spanned = cid in kinds
                big[sym]["spanned" if spanned else "no_span"] += 1
                if not spanned and len(big_ex[sym]) < 3:
                    big_ex[sym].append(ok_c[r["c"]])
res = {"n_ok_stmt_rows": len(ok_c), "n_stmt_renders_scanned": n,
       "level": dict(sorted(level.items())), "status": status,
       "aux_in_statement": aux, "aux_examples": aux_ex,
       "machine_binder_x_scmdb": scmdb, "explicit_universes_dotbrace": univ,
       "explicit_universes_by_level": dict(sorted(lvl_univ.items())),
       "length_chars": lens,
       "scoped_notation_head_vs_notation": {SCOPED[c]: v for c, v in scoped.items()},
       "scoped_notation_head_vs_notation_L0_only": {SCOPED[c]: v for c, v in scoped_l0.items()},
       "binder_notation_spanned": big, "binder_notation_no_span_examples(rows)": big_ex}
json.dump(res, open(OUT, "w"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
