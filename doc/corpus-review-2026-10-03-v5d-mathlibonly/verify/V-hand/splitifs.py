import json, re, collections
CANON = re.compile(r"^[xh][₀₁₂₃₄₅₆₇₈₉]+$")
n_with = 0; n_bad = 0; names = collections.Counter(); n_split = 0
for line in open("/data/scmd/scratch/v5d/ml-review/release/text/rows.jsonl"):
    t = json.loads(line)
    if t["status"] != "ok" or "split_ifs" not in (t.get("proof") or ""):
        continue
    n_split += 1
    p = t["proof"]
    bad = False; has_with = False
    for m in re.finditer(r"split_ifs\b[^\n;]*?\bwith\b([^\n;]*)", p):
        has_with = True
        for nm in re.findall(r"[^\s()⟨⟩,|]+", m.group(1).split("<")[0]):
            if nm in ("_", "-", "<;>", "·") or nm.startswith("_"):
                continue
            if not CANON.match(nm):
                bad = True; names[nm] += 1
    n_with += has_with; n_bad += bad
print("ok proofs with split_ifs:", n_split, "with a `with` clause:", n_with, "with a non-canonical name:", n_bad)
print(names.most_common(8))
