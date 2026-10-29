"""HB-22 / HA-G4: pick the hardest-looking proof reference spans of the union sample (proofcmp.json: original
const occurrences mapped into the stored proof by my own alignment) and print them for reading by hand.
Hard = (a) the text is NOT the constant's name or a dotted suffix of it (after `@`, `_root_.`, a leading `.`),
or (b) the text is a suffix shared by >= 3 constants of the database (resolution depends on namespace/opens),
or (c) a leading-dot / anonymous-constructor / case-alternative / config position."""
import json, collections, re, random
H = "/data/scmd/scratch/v5d/ml-review/verify/V-hand"
d = json.load(open(f"{H}/proofcmp.json"))
spans = d["spans"]
names = []
with open(f"{H}/cnames.tsv") as f:
    for line in f:
        names.append(line.split("\t", 2)[1])
suffix_count = collections.Counter()
want_suffixes = set()
for s in spans:
    t = s["src_text"].replace("@", "").replace("_root_.", "").lstrip(".")
    want_suffixes.add(t)
for n in names:
    parts = n.split(".")
    for k in range(len(parts)):
        suf = ".".join(parts[k:])
        if suf in want_suffixes:
            suffix_count[suf] += 1


def cls(s):
    t = s["src_text"].replace("@", "").replace("_root_.", "")
    lead = t.startswith(".")
    t = t.lstrip(".")
    nm = s["const"]
    is_suffix = (nm == t or nm.endswith("." + t))
    if not is_suffix:
        return "not_suffix"
    if lead:
        return "leading_dot"
    if suffix_count[t] >= 3:
        return "ambiguous_suffix"
    return "plain"


for s in spans:
    s["cls"] = cls(s)
    s["n_cands"] = suffix_count[s["src_text"].replace("@", "").replace("_root_.", "").lstrip(".")]
print(collections.Counter(s["cls"] for s in spans))
hard = [s for s in spans if s["cls"] != "plain"]
print("hard spans:", len(hard), "in rows:", len({s["row"] for s in hard}))
json.dump(hard, open(f"{H}/hb22_hard.json", "w"), ensure_ascii=False, indent=1)
byrow = collections.defaultdict(list)
for s in hard:
    byrow[s["row"]].append(s)
for r in sorted(byrow):
    print("=" * 30, "ROW", r, byrow[r][0]["lane"])
    for s in byrow[r]:
        print(f"  [{s['cls'][:9]}|{s['n_cands']}] {s['src_text']!r:32} -> {s['const']:55} | {s['line'].strip()[:110]}")
