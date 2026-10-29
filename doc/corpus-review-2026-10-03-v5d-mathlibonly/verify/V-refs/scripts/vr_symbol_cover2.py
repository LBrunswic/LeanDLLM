"""V-refs (beyond the lane): which NON-identifier notation symbols in ok statements carry no reference
span (no head/head_abbrev/notation span covers them). FORMAT.md:365-370 says a notation printed by its
own delaborator that tags none of its tokens is met only as mathlib's manifold notation, 3 rows of
8,355. This counts, per symbol character, its occurrences in ok statement renders and how many lie
outside every head/notation span, and how many ok rows hold at least one uncovered occurrence.
Binder syntax that names no constant (∀ → ↦ λ, ASCII punctuation) is listed too but is not a constant.
Writes out/symbol_cover.json."""
import collections, json, sys

sys.path.insert(0, "/home/maxbrain/scmd-bench-v5d-reader/reader")
from scmdb_reader import _idfirst, _idrest

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-refs/out"
SKIP = set(" \n\t()[]{},:.;@`'\"_|") | set("0123456789")
ok_stmt = {}
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        if t["status"] == "ok":
            ok_stmt[(t["c"], t["stmt"])] = t["row"]
tot = collections.Counter()
unc = collections.Counter()
rows_unc = collections.defaultdict(set)
ex = collections.defaultdict(list)
with open(f"{REL}/text/renders.jsonl", encoding="utf-8") as fh:
    for line in fh:
        r = json.loads(line)
        row = ok_stmt.get((r["c"], r["form"]))
        if row is None or r.get("text") is None:
            continue
        text = r["text"]
        cov = bytearray(len(text) + 1)
        for s, e, kind, cid, pos in r["spans"]:
            if kind in ("head", "head_abbrev", "notation") and cid is not None:
                cov[s:e] = b"\x01" * (e - s)
        for i, ch in enumerate(text):
            if ch in SKIP or _idrest(ch):
                continue
            tot[ch] += 1
            if not cov[i]:
                unc[ch] += 1
                rows_unc[ch].add(row)
                if len(ex[ch]) < 3:
                    ex[ch].append((row, text[max(0, i - 40):i + 40]))
HID = set("∃∑∏⨆⨅⋃⋂⊆⊂⊇⊔⊓∉")
COE = set("↑⇑↥")
u1 = set().union(*(rows_unc[ch] for ch in HID if ch in rows_unc))
u2 = u1 | set().union(*(rows_unc[ch] for ch in COE if ch in rows_unc))
u3 = u2 | rows_unc.get("∈", set())
print("UNION ok rows: binder/big-operator/lattice/set notations", len(u1), "| + coercion arrows", len(u2), "| + uncovered ∈", len(u3), "| of", len(ok_stmt))
top = sorted(unc, key=lambda ch: -len(rows_unc[ch]))
out = {"union_rows_hidden_notation": len(u1), "union_rows_with_coercions": len(u2), "union_rows_with_in": len(u3),
       "union_symbols": "".join(sorted(HID)), "coercions": "".join(sorted(COE)), "n_ok": len(ok_stmt), "symbols": [{"ch": ch, "occ": tot[ch], "uncovered": unc[ch], "rows_uncovered": len(rows_unc[ch]),
                    "examples": ex[ch]} for ch in top[:80]]}
json.dump(out, open(f"{OUT}/symbol_cover2.json", "w"), indent=1, ensure_ascii=False)
for s in out["symbols"][:60]:
    print(repr(s["ch"]), s["occ"], s["uncovered"], s["rows_uncovered"], repr(s["examples"][0][1]) if s["examples"] else "")
