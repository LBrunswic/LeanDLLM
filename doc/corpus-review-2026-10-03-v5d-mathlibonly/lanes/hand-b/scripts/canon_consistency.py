"""Canonical-name consistency over the hand-b `ok` rows (dossiers only):
(a) Article 4 x/h split: every `local` record of a stored proof whose canonical text starts with `x`
    but whose binder is a proof (is_prop True), or starts with `h` but is data;
(b) numbering gaps in the STATEMENT: canonical x/h indices that the printed statement skips
    (an index consumed by a binder the delaborator hides);
(c) `renamed` vs header parameters: rows whose header parameters were renamed (seen in the text diff,
    precheck/summary.json) though `renamed` lists only proof-bound names.
Writes canon_consistency.json."""
import json, re
from pathlib import Path
ROOT = Path("/data/scmd/scratch/v5d/ml-review")
SUB = {c: i for i, c in enumerate("₀₁₂₃₄₅₆₇₈₉")}
def idx(s):
    return int("".join(str(SUB[c]) for c in s[1:]))
rows = json.load(open(ROOT / "sample.json"))["hand-b"]
summ = json.load(open(ROOT / "lanes/hand-b/precheck/summary.json"))
xh_bad, gaps, header_renamed = {}, {}, 0
n = 0
for r in rows:
    j = json.load(open(ROOT / "dossiers" / f"{r}.json"))
    if j["status"] != "ok":
        continue
    n += 1
    proof = j["proof"] or ""
    for o in j.get("proof_records") or []:
        if o["t"] == "local":
            t = proof[o["s"]:o["e"]]
            if re.fullmatch(r"[xh][₀-₉]+", t):
                if (t[0] == "x") == bool(o.get("is_prop")):
                    xh_bad.setdefault(r, []).append((t, "is_prop" if o.get("is_prop") else "data", o["s"]))
    names = set(re.findall(r"(?<![\w'])([xh][₀-₉]+)(?![\w'])", j["statement"]["text"]))
    for pre in "xh":
        ids = sorted(idx(s) for s in names if s[0] == pre)
        if ids:
            missing = sorted(set(range(ids[-1] + 1)) - set(ids))
            if missing:
                gaps.setdefault(r, []).append(f"{pre} missing {missing} (max {ids[-1]})")
    ren = summ[str(r)].get("renames") or {}
    pairs = dict(map(tuple, j.get("renamed") or []))
    if any(w not in pairs for w in ren):
        header_renamed += 1
res = {"n_ok_rows": n, "xh_split_violations": {str(k): v for k, v in xh_bad.items()},
       "statement_numbering_gaps": {str(k): v for k, v in gaps.items()},
       "rows_with_header_renames_absent_from_renamed": header_renamed}
json.dump(res, open(ROOT / "lanes/hand-b/canon_consistency.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
