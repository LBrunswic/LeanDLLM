"""For each hand-b row with a proof: the constants a proof reference span names (occ records with a
const, from the dossier's proof_records) that are NOT in the row's kernel `references` (by name), and the
same for the statement's spans. Reads dossiers only. Writes text_refs_vs_kernel.json and prints a table."""
import json
from pathlib import Path
ROOT = Path("/data/scmd/scratch/v5d/ml-review")
OUT = ROOT / "lanes/hand-b/text_refs_vs_kernel.json"
rows = json.load(open(ROOT / "sample.json"))["hand-b"]
res = {}
tot_occ = tot_out = rows_with = n_rows = 0
for r in rows:
    j = json.load(open(ROOT / "dossiers" / f"{r}.json"))
    if j["status"] != "ok":
        continue
    n_rows += 1
    kref = {n for _, _, _, n in j["kernel"]["references"]}
    prem = {n for _, n in j["kernel"]["premises"]}
    occ = [o for o in (j.get("proof_records") or []) if o["t"] == "occ" and o.get("const") is not None]
    out = sorted({o["const_name"] for o in occ if o["const_name"] not in kref})
    occ_out = [o for o in occ if o["const_name"] not in kref]
    st_out = sorted({s[4] for s in (j.get("statement_refs") or []) if s[4] not in kref})
    tot_occ += len(occ)
    tot_out += len(occ_out)
    rows_with += bool(out)
    res[r] = {"n_const_occ": len(occ), "n_occ_outside_refs": len(occ_out), "outside_refs": out,
              "stmt_outside_refs": st_out}
    if out or st_out:
        print(r, j["name"], "| proof refs outside kernel references:", out, "| stmt:", st_out)
summary = {"n_ok_rows": n_rows, "n_const_occ": tot_occ, "n_occ_outside_refs": tot_out,
           "n_rows_with_outside": rows_with}
print(summary)
json.dump({"summary": summary, "rows": res}, open(OUT, "w"), indent=1, ensure_ascii=False)
