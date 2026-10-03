import json, collections, runpy, sys
ns = runpy.run_path("/data/scmd/scratch/v5d/ml-review/verify/V-refs/scripts/vr_nc11_classify.py")
classify = ns["classify"]; H = ns["H"]; FP = ns["FP"]
by_row = collections.defaultdict(list)
for h in H:
    if h["status"] == "ok":
        k = classify(h)
        by_row[h["row"]].append((k, h))
        if k.startswith("other"):
            print("OTHER", h["row"], h["part"], h["shape"], h["token"], h["constant"], repr(h["context"][max(0,60):200]))
for extra in ([], ["kept_local"], ["kept_local", "other_proof"]):
    F = FP | set(extra)
    rows = {r for r, v in by_row.items() if all(k in F for k, _ in v)}
    print("FP set +", extra, "->", len(rows))
