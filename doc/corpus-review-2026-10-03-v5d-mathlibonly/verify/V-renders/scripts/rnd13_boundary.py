"""V-renders RND-13 follow-up: every head/head_abbrev span whose neighbours are identifier characters
(by Lean's isIdRest, my own implementation) - classified by the neighbouring characters, to show whether
any head span is a PIECE of a longer identifier. Also RND-02's prefix-notation flag with a narrower list."""
import json, pickle, sys, collections
sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/verify/V-renders/scripts")
from proj import idrest, idfirst
REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-renders/out"
P = pickle.load(open(f"{OUT}/consts.pkl", "rb"))
DISP = P["disp"]
del P
cls = collections.Counter()
ex = collections.defaultdict(list)
n = 0
with open(f"{REL}/text/renders.jsonl", encoding="utf-8") as fh:
    for line in fh:
        r = json.loads(line)
        t = r["text"] or ""
        for a, b, kind, k, pos in r["spans"]:
            if kind not in ("head", "head_abbrev") or k is None:
                continue
            n += 1
            prev = t[a - 1] if a > 0 else " "
            prev2 = t[a - 2] if a > 1 else " "
            nxt = t[b] if b < len(t) else " "
            nxt2 = t[b + 1] if b + 1 < len(t) else " "
            bp = idrest(prev) or prev == "."
            bn = idrest(nxt) or (nxt == "." and (idfirst(nxt2) or nxt2 == "«"))
            if not (bp or bn):
                continue
            if prev == "!" and not idrest(prev2):
                c = "prev_is_boolean_not"
            elif prev == "." and prev2 == ".":
                c = "prev_is_interval_dotdot"
            elif nxt == "." and nxt2 == ".":
                c = "next_is_interval_dotdot"
            else:
                c = f"other prev={prev!r} next={nxt!r}"
            cls[c] += 1
            if len(ex[c]) < 5:
                ex[c].append((r["c"], r["form"], t[max(0, a - 20):b + 20]))
R = pickle.load(open(f"{OUT}/rscan.pkl", "rb"))
NARROW = {"Eq", "Ne", "Not", "And", "Or", "Iff", "LT.lt", "LE.le", "GT.gt", "GE.ge", "HAdd.hAdd", "HSub.hSub",
          "HMul.hMul", "HDiv.hDiv", "HPow.hPow", "HSMul.hSMul", "Neg.neg", "Inv.inv", "Membership.mem",
          "HasSubset.Subset", "Union.union", "Inter.inter", "SDiff.sdiff", "Function.comp", "Dvd.dvd", "HMod.hMod"}
S = R["served_info"]
noisy = clean0 = pref = 0
for f in S.values():
    pn = any(kd in ("head", "head_abbrev") and DISP[k] in NARROW for kd, k in f["spans"])
    pref += pn
    any_flag = pn or f["univ"] or f["named"] or f["at"] or f["scmdb"] or f["internal_span"] or f["long"]
    noisy += any_flag
    clean0 += (not any_flag) and f["level"] == 0
out = {"n_head_spans": n, "boundary_classes": cls, "examples": ex,
       "rnd02_narrow": {"n": len(S), "prefix_narrow": pref, "noisy": noisy, "noisy_share": round(noisy / len(S), 4),
                         "clean_L0": clean0, "clean_L0_share": round(clean0 / len(S), 4)}}
json.dump(out, open(f"{OUT}/rnd13_boundary.json", "w"), indent=1, ensure_ascii=False, default=list)
print(json.dumps(out, indent=1, ensure_ascii=False, default=list))
