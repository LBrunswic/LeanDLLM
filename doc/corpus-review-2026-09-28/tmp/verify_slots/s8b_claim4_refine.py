"""CLAIM 4 refinements: population-level false-positive classes found in the hand check.
  B/A false positive: the first depth-0 `:=` belongs to a statement-level `let`/`letI`/`haveI`/`have`
                      binding in the TYPE, not to a body (hand check: 2/20 B samples).
  C false positive:   the text ends with the closing bar of an absolute value `|x|` (hand check 1/20).
Writes the corrected counts; the flags are re-derived here with the same scan as s8_claim4.py."""
import json, pickle, re, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, "."); src = open("s8_claim4.py").read()
ns = {"re": re}; exec(src[src.index("OPEN, CLOSE"):src.index("DANGLE =")], ns)
scan = ns["scan"]
names = pickle.load(open("names.pkl", "rb"))["names"]
idx = np.load("idx.npz"); occ = idx["occ"]; name_id = idx["name_id"]; row_of_slot = idx["row_of_slot"]
srcs = np.load("render.npz")["srcs"]
tx = pickle.load(open("render_txt.pkl", "rb")); shard_txt, rest_txt = tx["shard_txt"], tx["rest_txt"]
prem = pickle.load(open("records_extract.pkl", "rb"))["prem"]
fl = np.load("claim4_flags.npz")
N = len(names); R = int(row_of_slot.max()) + 1
LETQ = re.compile(r"(?:^|[\s;(])(?:let|letI|haveI|have)\s+[^:=;]*$")
let_fp = np.zeros(N, dtype=bool); abs_fp = np.zeros(N, dtype=bool)
for nid in range(N):
    t = shard_txt[nid] or ""
    a, w = scan(t)
    if a >= 0 and (w < 0 or a < w) and LETQ.search(t[max(0, a - 80):a]):
        let_fp[nid] = True
    r = (rest_txt[nid] or "").rstrip()
    if r.endswith("|") and not r.endswith("<|") and re.search(r"\|[^|]+\|$", r):
        abs_fp[nid] = True
def tally(m):
    rows = int(len(np.unique(row_of_slot[m[name_id]])))
    return {"premises": int(m.sum()), "occ": int(occ[m].sum()), "rows": rows, "rows_frac": round(rows / R, 4),
            "record_occ": int(occ[m & (srcs == 0)].sum())}
typedecl_where = fl["A_where_typedecl_shown"]
res = {
  "B_shown_let_in_statement_fp": tally(fl["B_shown"] & let_fp),
  "B_shown_corrected": tally(fl["B_shown"] & ~let_fp),
  "B_rest_record_corrected": tally(fl["B_rest"] & ~let_fp & (srcs == 0)),
  "A_shown_corrected_body_or_proof": tally(fl["A_shown"] & ~(let_fp & ~fl["A_where_other_shown"] & ~typedecl_where)),
  "A_shown_excluding_typedecl_fields_and_let": tally(fl["A_shown"] & ~typedecl_where & ~(let_fp & ~fl["A_where_other_shown"])),
  "C_rest_abs_value_fp": tally(fl["C_rest"] & abs_fp),
  "C_rest_corrected": tally(fl["C_rest"] & ~abs_fp),
  "C_rest_record_corrected": tally(fl["C_rest"] & ~abs_fp & (srcs == 0)),
  "C_shown_corrected": tally(fl["C_shown"] & ~abs_fp),
}
print(json.dumps(res, indent=1))
json.dump(res, open("claim4_refine.json", "w"), indent=1)
