"""V-refs REFS-06: my own classification of every NC-11 hit (nc11/hits.jsonl) of an ok row, then the
ok rows whose hits are ALL instrument false positives (which the view refuses for nothing).

Rules (mine, written before reading the lane's classify_*_hits.py):
  universe     the token is a universe parameter of the row's constant (constants.jsonl lparams)
  sort_kw      the token is `Type`/`Sort`/`max`/`imax`
  name_lit     preceded by a backtick (a Name literal)
  case_tag     proof: on its line, after `case ` / `next ` / an alternative `| ` / `| @` before `=>`
  tactic_word  proof: `iterate`/`next` at a tactic head
  open_ns      proof: inside `open … in`
  where_aux    proof: the name of a `where` helper of the same declaration (the text `where <tok>` occurs)
  rule_set     proof: inside `rule_sets := [...]`
  REAL classes (for the complement): dup (my Method-A dup occurrence at that start), front (`[`/`%`
  follows), kept_local (an author name the rename left, out/mp_kept_names.jsonl), other.
Writes out/nc11_classes.json and out/nc11_fp_rows.jsonl."""
import collections, json, pickle, re

B = "/data/scmd/scratch/v5d/ml-review"
REL = f"{B}/release"
OUT = f"{B}/verify/V-refs/out"
T = pickle.load(open(f"{OUT}/ctab.pkl", "rb"))
LP = {c: set(v["lparams"]) for c, v in T.items()}
del T
rowc, proof = {}, {}
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        rowc[t["row"]] = t["c"]
        if t["status"] == "ok":
            proof[t["row"]] = t["proof"]
dup = set()
for line in open(f"{OUT}/unspanned.jsonl", encoding="utf-8"):
    o = json.loads(line)
    if o["m"] == "A" and o["kind"] == "dup" and o["row"] is not None:
        dup.add((o["row"], o["s"]))
kept = collections.defaultdict(set)
for line in open(f"{OUT}/mp_kept_names.jsonl", encoding="utf-8"):
    k = json.loads(line)
    if k["verdict"] == "KEPT":
        kept[k["row"]].add(k["text"])
FP = {"universe", "sort_kw", "name_lit", "case_tag", "tactic_word", "open_ns", "where_aux", "rule_set"}


def classify(h):
    tok, s, row = h["token"], h["start"], h["row"]
    ctx = h["context"]
    off = ctx.find(tok, max(0, min(80, s) - 2))
    before = ctx[:off]
    after = ctx[off + len(tok):]
    if tok in LP.get(rowc[row], ()):
        return "universe"
    if tok in ("Type", "Sort", "max", "imax"):
        return "sort_kw"
    if before.endswith("`"):
        return "name_lit"
    if after[:1] in ("[", "%"):
        return "front"
    if h["part"] == "target":
        return "dup" if (row, s) in dup else "other_target"
    line = before[before.rfind("\n") + 1:]
    ls = line.lstrip()
    if re.match(r"(case|next)\b", ls) or (re.match(r"\|", ls) and "=>" in after[:80] and "=>" not in line):
        return "case_tag"
    if tok in ("iterate", "next") and (ls == "" or ls.endswith(";") or ls.endswith("·")):
        return "tactic_word"
    if re.search(r"\bopen\b[^\n]*$", line) and re.match(r"[\w.\s]*\bin\b", after):
        return "open_ns"
    if re.search(r"rule_sets\s*:=\s*\[[^\]]*$", before):
        return "rule_set"
    p = proof.get(row, "")
    if re.search(r"\bwhere\b[\s\S]*\b" + re.escape(tok) + r"\b", p) and re.search(r"(?m)^\s*(?:where\s+)?" + re.escape(tok) + r"\b[^\n]*:=", p):
        return "where_aux"
    if tok in kept.get(row, ()):
        return "kept_local"
    return "other_proof"


H = [json.loads(l) for l in open(f"{B}/nc11/hits.jsonl", encoding="utf-8")]
cls = collections.Counter()
cls_all = collections.Counter()
by_row = collections.defaultdict(list)
for h in H:
    k = classify(h)
    cls_all[(h["status"], h["part"], h["shape"] or "UNRECORDED", k)] += 1
    if h["status"] == "ok":
        by_row[h["row"]].append((k, h))
fp_rows = {r: v for r, v in by_row.items() if all(k in FP for k, _ in v)}
uni_only = {r for r, v in fp_rows.items() if all(k == "universe" for k, _ in v)}
with open(f"{OUT}/nc11_fp_rows.jsonl", "w") as fo:
    for r in sorted(fp_rows):
        fo.write(json.dumps({"row": r, "hits": [{"class": k, "token": h["token"], "constant": h["constant"],
                                                  "part": h["part"], "start": h["start"], "context": h["context"]}
                                                 for k, h in fp_rows[r]]}, ensure_ascii=False) + "\n")
unrec = [h for h in H if h["shape"] is None]
unrec_fp = sum(1 for h in unrec if classify(h) in FP)
out = {"ok_hit_rows": len(by_row), "fp_only_rows": len(fp_rows), "universe_only_rows": len(uni_only),
       "unrecorded_hits_all_status": len(unrec), "unrecorded_fp_hits_all_status": unrec_fp,
       "classes": {"|".join(map(str, k)): v for k, v in sorted(cls_all.items())}}
json.dump(out, open(f"{OUT}/nc11_classes.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in out.items() if k != "classes"}))
for k, v in sorted(cls_all.items()):
    print(k, v)
