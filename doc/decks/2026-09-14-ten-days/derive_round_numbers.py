"""Re-derive the round-specific numbers the 2026-09-14 deck quotes that are not in a committed report.

NOT A GATED MEASUREMENT. Reads verdict shards under $data_root on node1 and prints JSON.
  PYTHONNOUSERSITE=1 PYTHONPATH=. python doc/decks/2026-09-14-ten-days/derive_round_numbers.py > numbers.json
"""
import json
from scmd.report.s18 import stratum_pass_at_k
from scmd.report.s38 import arm_per_target, complement_of, paired_ever_solved, POPULATION_FIXTURE, AMBIENT_HELDOUT600

D = "/data/scmd/"
out = {}

# 1. AR vs SCMD on the pinned 200, 256 draws each, node1, T=0.7
ar, _ = arm_per_target([D + "data/s17_v1/ar_p256/verdicts.jsonl"], variant="baseline")
sb, _ = arm_per_target([D + "data/s17_v1/p256/verdicts-node1.jsonl"], variant="baseline")
sc, _ = arm_per_target([D + "data/s17_v1/p256/verdicts-node1.jsonl"], variant="C1_quota_over_eligible")
reach = set(json.load(open(D + "data/s17_v1/ambient-node1.summary.json"))["reachable_decls"])
decls = sorted(ar)
comp = [d for d in decls if d not in reach]
p256 = {}
for name, a in [("ar_baseline", ar), ("scmd_baseline", sb), ("scmd_C1", sc)]:
    p256[name] = {
        "pass_at_k": {k: round(stratum_pass_at_k(a, None, k)["pass_at_k"], 6) for k in (1, 8, 32, 64, 128)},
        "ever_solved_prefix": {n: sum(any(a[d][:n]) for d in decls) for n in (1, 4, 16, 64, 128, 256)},
        "complement147_pass32": round(stratum_pass_at_k(a, comp, 32)["pass_at_k"], 6),
        "complement147_ever256": sum(any(a[d]) for d in comp),
    }
p256["mcnemar_ever_ar_vs_scmd_baseline"] = paired_ever_solved(ar, sb, decls)
p256["mcnemar_ever_ar_vs_scmd_C1"] = paired_ever_solved(ar, sc, decls)
p256["ambient_best_of_battery"] = len(reach)
out["pinned200_pass256"] = p256

# 2. Terminal S37 contrast, node1 draws, 64 draws/target
pops = json.load(open(POPULATION_FIXTURE))["populations"]
names = pops["heldout600"]["names"]
amb = json.load(open(D + AMBIENT_HELDOUT600))["reachable_decls"]
asg = json.load(open(D + "shards/corpus_v3/splits.json"))["assignment"]
leak = {n for n in names if n in asg and all(v == "train" for v in asg[n].values())}
c502 = complement_of(names, amb)
c487 = [n for n in c502 if n not in leak]
all583 = [n for n in names if n not in leak]
R = D + "data/s37_terminal_v1/"
arms = {}
term = {"n_leak": len(leak), "leak": sorted(leak)}
for r in ["s37-v2-control", "s37-tuned-pilot", "s37-v3-pilot"]:
    h, ch = arm_per_target([R + r + "-h600/verdicts.jsonl"])
    t, ct = arm_per_target([R + r + "-train400/verdicts.jsonl"])
    arms[r] = h
    pk = lambda a, d: round(stratum_pass_at_k(a, d, 32)["pass_at_k"], 6)
    term[r] = {"h600": pk(h, names), "h583": pk(h, all583), "c502": pk(h, c502), "c487": pk(h, c487),
               "c502_ever": sum(any(h[d]) for d in c502), "c487_ever": sum(any(h[d]) for d in c487),
               "train400": pk(t, None), "conflicts": ch + ct}
    term[r]["gap_h600"] = round(term[r]["train400"] / term[r]["h600"], 3)
    term[r]["gap_h583"] = round(term[r]["train400"] / term[r]["h583"], 3)
term["mcnemar_tuned_vs_control_c502"] = paired_ever_solved(arms["s37-tuned-pilot"], arms["s37-v2-control"], c502)
term["mcnemar_v3_vs_control_c487"] = paired_ever_solved(arms["s37-v3-pilot"], arms["s37-v2-control"], c487)
out["s37_terminal"] = term
print(json.dumps(out, indent=1))
