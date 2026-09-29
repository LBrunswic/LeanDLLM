"""Refined sample scan: body/proof ':=' excluding named arguments; own short name leaked in the slot;
leading keyword/modifier; comment prose. Read-only over the 200 dossiers."""
import glob, json, re
from collections import Counter, defaultdict
rows = [json.load(open(p)) for p in sorted(glob.glob("/data/scmd/scratch/v5c-review/dossiers/row_*.json"))]
C = Counter(); R = defaultdict(set); EX = defaultdict(list)
def hit(k, d, s, show):
    C[k] += 1; R[k].add(d["row"])
    if len(EX[k]) < 5: EX[k].append((d["row"], s["j"], s["premise"], show[:120]))
occ = 0
for d in rows:
    for s in d["slots"]:
        occ += 1
        t = s["slot_text"]
        # remove named arguments `(x := …)` before looking for a body/proof `:=`
        t_nonamed = re.sub(r"\(\s*[A-Za-z_][\w']*\s*:=", "(", t)
        if re.search(r":=", t_nonamed): hit("body/proof `:=` (named args excluded)", d, s, t)
        if re.search(r"(?:^|\s):=\s*by\b|\bby\s+(simp|rw|exact|intro|refine|rfl|norm_num|omega|aesop|ext)\b", t_nonamed): hit("tactic proof text", d, s, t)
        short = s["premise"].split(".")[-1]
        if len(short) > 2 and re.search(r"(?<![\w.'])" + re.escape(short) + r"(?![\w'])", t):
            hit("slot text contains its own short name", d, s, t)
        if re.match(r"\s*(?:@\[|private|protected|scoped|local|nonrec|noncomputable|partial|unsafe|theorem|lemma|def|abbrev|instance|structure|class|inductive)\b", t):
            hit("slot starts with a keyword/modifier/attribute", d, s, t)
        if re.match(r"\s*\(priority", t): hit("slot starts with `(priority := …)`", d, s, t)
        if re.search(r"--|/-", t): hit("comment marker in slot", d, s, t)
        if re.match(r"\s*[A-Z][a-z]+[:,]?\s+[a-z`]", t) and not re.match(r"\s*(Type|Prop|Sort)\b", t): hit("slot starts with prose-like word", d, s, t)
print("rows", len(rows), "slot occurrences", occ)
for k, v in C.most_common(): print(f"{v:5d} occ in {len(R[k]):3d} rows  {k}")
for k, v in EX.items():
    print("--", k)
    for e in v: print("   ", e)
