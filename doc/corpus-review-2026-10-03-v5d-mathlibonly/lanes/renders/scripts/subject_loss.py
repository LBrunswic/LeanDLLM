"""Heuristic scan for `defeq_inst` statements whose text drops the type the statement is about:
an untyped lattice/numeric constant under a coercion (`↑⊤`, `↑Top.top`, `↑⊥`, `↑∅`, `↑1`, `↑0`), the
BooleanSubalgebra.coe_top shape. Compares the rate across statuses (an `alpha` render with the same
shape read back exactly, so it is the control). Prints seeded examples per status."""
import collections, json, random, re, sys
sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/lanes/renders/scripts")
from lib import ACCEPTED, OUT, Names, constproj, renders
N = Names(); C = constproj(); rng = random.Random(20261003)
PAT = re.compile(r"↑\s*\(?\s*(⊤|⊥|Top\.top(?:\.\{[^}]*\})?|Bot\.bot(?:\.\{[^}]*\})?|∅|EmptyCollection\.emptyCollection(?:\.\{[^}]*\})?|1|0)(?![\w.'])")
cnt = collections.Counter(); tot = collections.Counter(); ex = collections.defaultdict(list)
for r in renders():
    if r["status"] not in ACCEPTED:
        continue
    k = (r["form"], r["status"])
    tot[k] += 1
    t = r["text"]
    if PAT.search(t):
        cnt[k] += 1
        if len(ex[k]) < 12 and rng.random() < 0.5:
            sc = {sp[3] for sp in r["spans"] if sp[3] is not None}
            hid = [N.user_joined(C["name"][x]) for x in C["type_refs"][r["c"]] if x not in sc and C["role"][x] in ("inductive", "class", "definition")]
            ex[k].append((r["c"], N.user_joined(C["name"][r["c"]]), r["level"], hid[:6], t[-260:].replace("\n", " ")))
out = {"pattern": PAT.pattern, "renders_with_pattern": {f"{a}|{b}": v for (a, b), v in cnt.items()},
       "renders": {f"{a}|{b}": v for (a, b), v in tot.items()},
       "examples": {f"{a}|{b}": v for (a, b), v in ex.items()}}
json.dump(out, open(OUT / "subject_loss.json", "w"), ensure_ascii=False, indent=1)
for k in sorted(tot):
    print(k, cnt[k], tot[k], round(cnt[k] / tot[k], 4))
