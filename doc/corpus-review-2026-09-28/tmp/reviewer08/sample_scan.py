"""Scan all 200 sampled dossiers (read-only) for slot-rendering defect classes."""
import glob, json, re
from collections import Counter, defaultdict
rows = [json.load(open(p)) for p in sorted(glob.glob("/data/scmd/scratch/v5c-review/dossiers/row_*.json"))]
KW = re.compile(r"(?:^|\s)(theorem|lemma|def|abbrev|instance|structure|class|inductive)\s")
C = Counter(); ex = defaultdict(list); rows_hit = defaultdict(set)
occ = 0
for d in rows:
    texts = Counter()
    for s in d["slots"]:
        occ += 1
        t = s["slot_text"]; src = s.get("premise_stmt_source") or ""
        texts[t] += 1
        def hit(k, show=None):
            C[k] += 1; rows_hit[k].add(d["row"])
            if len(ex[k]) < 4: ex[k].append((d["row"], s["j"], s["premise"], (show or t)[:110]))
        if not t.strip(): hit("empty")
        if re.search(r"(?<![:!<>=])\s:=\s|\s:=$", t): hit(":= in slot")
        if re.search(r"(^|\s)where(\s|$)", t): hit("where in slot")
        if re.search(r"\bderiving\b", t): hit("deriving in slot")
        if KW.search(t): hit("keyword mid-slot")
        if src and re.search(r"\]\s*--", src.split("\n")[0] if src.lstrip().startswith("@[") else "") : hit("attr then line comment (source)", src.split("\n")[0])
        if src and re.search(r"^\s*--|\n\s*--", src): hit("line comment in premise source", src[:110])
        if s["type_source"] == "record" and src and not t.startswith((":", "(", "{", "[", "⦃")) and t.strip(): hit("slot not starting with binder/colon")
        if s["type_source"] == "record" and src and ":" not in re.sub(r"\([^()]*\)|\{[^{}]*\}|\[[^\[\]]*\]|⦃[^⦃⦄]*⦄", "", t) and t.strip(): hit("record slot with no top-level type")
    for t, n in texts.items():
        if n > 1 and t.strip():
            C["identical texts within row (extra copies)"] += n - 1; rows_hit["identical texts within row (extra copies)"].add(d["row"])
            if len(ex["identical"]) < 6: ex["identical"].append((d["row"], n, t[:90]))
print("rows", len(rows), "slot occurrences", occ)
for k, v in C.most_common():
    print(f"{v:6d} occ in {len(rows_hit[k]):3d} rows  {k}")
for k, v in ex.items():
    print("--", k)
    for e in v: print("   ", e)
