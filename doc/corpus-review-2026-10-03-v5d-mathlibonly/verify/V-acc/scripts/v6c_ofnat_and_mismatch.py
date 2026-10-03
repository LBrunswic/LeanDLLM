# V-acc v6c: ACC-07 counts (no_render rows whose stmt render is `mismatch`; with "(no structural
# difference found)"; mentioning OfNat) and the 4 `mismatch` refusals' errors and sources (ACC-03).
import json
X = [json.loads(l) for l in open("/data/scmd/scratch/v5d/ml-review/verify/V-acc/out/v5_refused.jsonl")]
nr = [x for x in X if x["check"] == "no_render" and x["stmt_render"] and x["stmt_render"]["status"] == "mismatch"]
nod = [x for x in nr if "no structural difference found" in (x["stmt_render"]["err"] or "")]
of = [x for x in nod if "OfNat" in (x["stmt_render"]["text"] or "") or "ofNat" in (x["stmt_render"]["text"] or "")]
print("no_render stmt mismatch", len(nr), "| no structural difference", len(nod), "| of which OfNat", len(of))
print("no-diff, not OfNat:", [(x["row"], x["name"]) for x in nod if x not in of])
print("ofNat examples:", [(x["row"], x["name"]) for x in of][:8])
for x in X:
    if x["check"] == "mismatch":
        print("MISMATCH", x["row"], x["name"], "| err:", x["check_rec"]["err"][:160].replace("\n", " "), "| src:", x["decl"]["text"][:160].replace("\n", " "))
