"""verify_lanes_B S2: is novel_premises an alphabetical slice -- on v5c AND on corpus_v2?

Eligibility recomputed by my own code from the deps files (not the lane's s6_novel.py): v5c from
deps_ilean_v5c.jsonl unioned over modules per name (deps_union_by_name's reading), v2 from
corpus/deps_v3/deps.jsonl name-keyed last-wins (load_deps' reading); both restricted to the emitted
names. Then: is splits.json's test side exactly the first len//20 eligible names in str order?
"""
import json, sys, sqlite3
from collections import Counter

OUT = "/data/scmd/scratch/v5c-review/tmp/verify_lanes_B"


def analyse(tag, names, deps_by, test, basis):
    d = {n: deps_by.get(n, ()) for n in names}
    counts = Counter(p for ds in d.values() for p in ds)
    elig = [n for n, ds in d.items() if ds and any(counts[p] == 1 for p in ds)]
    minc = Counter(min(counts[p] for p in d[n]) for n in elig)
    want = len(d) // 20
    prefix = set(sorted(elig)[:want])
    se = sorted(elig)
    r = {"tag": tag, "names": len(d), "distinct_premises": len(counts), "eligible": len(elig), "want": want,
         "min_count_over_eligible": dict(minc), "test_in_splits": len(test),
         "test_equals_alphabetical_prefix": prefix == test,
         "sym_diff": len(prefix ^ test), "first_test": min(test), "last_test": max(test),
         "first_eligible_train": se[want] if want < len(se) else None, "basis_in_shard": basis,
         "test_first_letter": dict(sorted(Counter(n[0] for n in test).items())),
         "eligible_first_letter": dict(sorted(Counter(n[0] for n in elig).items()))}
    print(json.dumps(r, indent=1, ensure_ascii=False), flush=True)
    return r


def main():
    out = {}
    # ── v5c ──
    sp = json.load(open("/data/scmd/shards/corpus_v5c/splits.json"))
    names = set(open("/data/scmd/shards/corpus_v5c/decls.txt", encoding="utf-8").read().split("\n")) - {""}
    test = {n for n, a in sp["assignment"].items() if a["novel_premises"] == "test"}
    union = {}
    for line in open("/data/scmd/data/v5c/deps_ilean_v5c.jsonl", encoding="utf-8"):
        rec = json.loads(line)
        for r in rec.get("decls") or ():
            cur = union.setdefault(r["full_name"], [])
            have = set(cur)
            cur.extend(x for x in (r.get("deps") or ()) if x not in have and not have.add(x))
    out["v5c"] = analyse("v5c", names, union, test, sp["splits"]["novel_premises"]["basis"])
    # roles of the v5c novel test rows (per row, atlas)
    con = sqlite3.connect("file:/data/scmd/shards/corpus_v5c/atlas.sqlite?mode=ro", uri=True)
    q = con.execute("select role, count(*) from rows where split_novel_premises=1 group by role").fetchall()
    lab = dict(con.execute("select code,label from _codes where column_name='role'").fetchall())
    out["v5c"]["novel_test_rows_by_role"] = {lab[k].split(" ")[0]: v for k, v in q}
    tot = dict(con.execute("select role, count(*) from rows group by role").fetchall())
    out["v5c"]["rows_by_role_total"] = {lab[k].split(" ")[0]: v for k, v in tot.items()}
    print(out["v5c"]["novel_test_rows_by_role"], out["v5c"]["rows_by_role_total"])
    # ── corpus_v2 ──
    sp2 = json.load(open("/data/scmd/shards/corpus_v2/splits.json"))
    names2 = set(open("/data/scmd/shards/corpus_v2/decls.txt", encoding="utf-8").read().split("\n")) - {""}
    test2 = {n for n, a in sp2["assignment"].items() if a["novel_premises"] == "test"}
    for dep_file in ("/data/scmd/corpus/deps_v3/deps.jsonl", "/data/scmd/corpus/deps_v3b/deps.jsonl",
                     "/data/scmd/corpus/deps_v2/deps.jsonl"):
        try:
            d2 = {}
            for line in open(dep_file, encoding="utf-8"):
                for r in json.loads(line).get("decls") or ():
                    d2[r["full_name"]] = tuple(r.get("deps") or ())
        except FileNotFoundError:
            continue
        r = analyse("v2 with " + dep_file, names2, d2, test2, sp2["splits"]["novel_premises"]["basis"])
        out.setdefault("v2", []).append(r)
        if r["eligible"] == 40045 and r["distinct_premises"] == 105567:
            break
    json.dump(out, open(f"{OUT}/s2_novel.json", "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
