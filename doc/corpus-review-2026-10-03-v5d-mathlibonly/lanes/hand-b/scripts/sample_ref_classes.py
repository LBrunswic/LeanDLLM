"""Sample-level reference classes over the hand-b `ok` rows (dossiers only):
(a) synthetic (original=False) constant occurrences whose span is EXACTLY a tactic record's span
    (references attached to a whole tactic by its macro expansion: simp_rw/by_cases/cat_disch/rw/...),
    vs synthetic occurrences over notation/anonymous-constructor syntax;
(b) occurrences at a case-alternative label position (`| name` … `=>` in an induction/cases/match alt);
(c) kernel premises: total, named by a proof occurrence, and 'tactic-internal' by namespace prefix.
Writes sample_ref_classes.json."""
import collections, json, re
from pathlib import Path
ROOT = Path("/data/scmd/scratch/v5d/ml-review")
INTERNAL = ("Mathlib.Tactic.", "Mathlib.Meta.", "Int.Internal.", "Nat.Internal.", "Lean.Grind.", "Nat.ToInt.",
            "Lean.Meta.", "Aesop.", "Nat.Simproc.", "Int.Linear.", "Lean.Omega.")
rows = json.load(open(ROOT / "sample.json"))["hand-b"]
syn_tac, syn_tac_rows, syn_other = collections.Counter(), {}, 0
case_rows = {}
prem_tot = prem_named = prem_internal = 0
rows_internal_majority = []
n = 0
for r in rows:
    j = json.load(open(ROOT / "dossiers" / f"{r}.json"))
    if j["status"] != "ok":
        continue
    n += 1
    pr = j.get("proof_records") or []
    tac_spans = {(o["s"], o["e"]) for o in pr if o["t"] == "tactic"}
    proof = j["proof"]
    for o in pr:
        if o["t"] != "occ" or o.get("const") is None:
            continue
        if not o.get("original"):
            if (o["s"], o["e"]) in tac_spans:
                syn_tac[o["const_name"]] += 1
                syn_tac_rows.setdefault(r, set()).add(proof[o["s"]:o["e"]].split()[0])
            else:
                syn_other += 1
        else:
            line_start = proof.rfind("\n", 0, o["s"]) + 1
            before = proof[line_start:o["s"]]
            after = proof[o["e"]:o["e"] + 40]
            if re.match(r"^\s*\|\s*$", before) and re.match(r"^[^\n]*=>", after) and "|" in before:
                case_rows.setdefault(r, []).append((proof[o["s"]:o["e"]], o["const_name"]))
    prem = [p for _, p in j["kernel"]["premises"]]
    named = {o.get("const_name") for o in pr if o["t"] == "occ"}
    prem_tot += len(prem)
    prem_named += sum(p in named for p in prem)
    k = sum(p.startswith(INTERNAL) for p in prem)
    prem_internal += k
    if prem and k / len(prem) > 0.5:
        rows_internal_majority.append((r, j["name"], k, len(prem)))
res = {"n_ok_rows": n,
       "synthetic_refs_over_whole_tactic": {"n_occ": sum(syn_tac.values()), "n_rows": len(syn_tac_rows),
                                            "constants": syn_tac.most_common(),
                                            "rows": {str(k): sorted(v) for k, v in syn_tac_rows.items()}},
       "synthetic_refs_over_notation_or_constructor_syntax": syn_other,
       "case_label_refs": {str(k): v for k, v in case_rows.items()},
       "kernel_premises": {"total": prem_tot, "named_in_proof_text": prem_named,
                           "tactic_internal": prem_internal,
                           "rows_majority_internal": rows_internal_majority}}
json.dump(res, open(ROOT / "lanes/hand-b/sample_ref_classes.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
