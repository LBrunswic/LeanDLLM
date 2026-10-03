"""Exact count of spanless binder-notation TOKENS in served statements: for every occurrence of
∑ ∏ ⨆ ⨅ ⋂ ⋃ ∃ (and the binder forms that follow them) in the `stmt` render of an `ok` row, whether ANY
span carrying a constant covers that character position. Distinguishes `∑'`/`∏'` (tsum/tprod) and
`⋃₀`/`⋂₀` by the next character. Also the infix tokens ∉ ⊆ <*> for comparison. Streams the two files."""
import collections, json, re
REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/lanes/hand-b/scale_spanless_tokens.json"
SYMS = ["∑", "∏", "⨆", "⨅", "⋂", "⋃", "∃", "∀ᶠ", "∉", "⊆", "<*>"]
ok_c = set()
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        if t["status"] == "ok" and t.get("stmt") == "stmt":
            ok_c.add(t["c"])
tok = {s: collections.Counter() for s in SYMS}
rows_with = {s: collections.Counter() for s in SYMS}
with open(f"{REL}/text/renders.jsonl", encoding="utf-8") as fh:
    for line in fh:
        if '"form":"stmt"' not in line:
            continue
        r = json.loads(line)
        if r["form"] != "stmt" or r["c"] not in ok_c:
            continue
        text = r.get("text") or ""
        cov = [(s, e) for s, e, kind, cid, pos in r["spans"] if cid is not None]
        for sym in SYMS:
            seen_no, seen_yes = False, False
            for m in re.finditer(re.escape(sym), text):
                a = m.start()
                nxt = text[m.end():m.end() + 1]
                key = sym + ("'" if nxt == "'" and sym in "∑∏" else "₀" if nxt == "₀" and sym in "⋃⋂" else "")
                spanned = any(s <= a < e for s, e in cov)
                tok.setdefault(key, collections.Counter())
                tok[key]["spanned" if spanned else "no_span"] += 1
                seen_yes |= spanned
                seen_no |= not spanned
            if seen_no:
                rows_with[sym]["has_spanless"] += 1
            if seen_yes:
                rows_with[sym]["has_spanned"] += 1
res = {"tokens": {k: dict(v) for k, v in tok.items() if v}, "statements": {k: dict(v) for k, v in rows_with.items()}}
json.dump(res, open(OUT, "w"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
