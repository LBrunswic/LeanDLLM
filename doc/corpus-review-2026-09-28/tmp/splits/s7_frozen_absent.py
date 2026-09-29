"""Step 7 (splits lane): the 29 frozen eval names ABSENT from corpus_v5c — renamed at db584cd6? —
and whether their renamed counterpart is TRAINABLE in v5c (force_holdout matches by name only,
splits.py:478-519). Their statement comes from corpus_v2's own records (mathlib fabf563a, the
revision the populations were drawn at): /data/scmd/corpus/extract_v2/records.jsonl.
Brute force with a size filter, both bases (A with name, B body-only), Jaccard >= 0.9.
"""
import json, math, pickle, re, sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from scmd.data.build import target_text
from scmd.data.splits import SPLIT_NAMES, jaccard, shingles
from scmd.tok.corpus import iter_blocks

T = Path("/data/scmd/scratch/v5c-review/tmp/splits")
S = Path("/data/scmd/shards/corpus_v5c")
V2REC = Path("/data/scmd/corpus/extract_v2/records.jsonl")
fx = json.loads(Path("tests/fixtures/eval_populations.json").read_text())["populations"]
asg = json.loads((S / "splits.json").read_text())["assignment"]
want = {n: k for k in ("heldout600", "pinned200") for n in fx[k]["names"]}
absent = sorted(n for n in want if n not in asg)
print("absent", len(absent), {k: sum(1 for n in absent if want[n] == k) for k in ("heldout600", "pinned200")})
KW = re.compile(r"^\s*(?:(?:private|protected|scoped|local|nonrec|noncomputable|partial|unsafe)\s+)*"
                r"(?:theorem|lemma|def|abbrev|instance|structure|class|inductive|opaque|axiom)\b")


def body(name, s):
    b = s[len(name):].lstrip() if s.startswith(name) else s
    m = KW.match(b)
    return b[m.end():].lstrip() if m else b


v2 = {}
for d in iter_blocks(V2REC):
    if d["full_name"] in absent and d["full_name"] not in v2:
        v2[d["full_name"]] = target_text(d)
print("v2 statements found", len(v2))
stmts = pickle.load((T / "s1_stmts_only.pkl").open("rb"))
trainable = [n for n, a in asg.items() if all(a[s] == "train" for s in SPLIT_NAMES)]
TH = Fraction("0.9")
out = {"n_absent": len(absent), "v2_found": len(v2), "rows": []}
for basis in ("A", "B"):
    tsets = {n: shingles(stmts[n] if basis == "A" else body(n, stmts[n])) for n in trainable}
    for q in absent:
        if q not in v2:
            continue
        qs = shingles(v2[q] if basis == "A" else body(q, v2[q]))
        n = len(qs)
        lo, hi = math.ceil(TH * n), math.floor(n / TH)
        best = sorted(((jaccard(qs, s), c) for c, s in tsets.items() if lo <= len(s) <= hi and qs & s),
                      reverse=True)[:3]
        hit = [(round(j, 4), c) for j, c in best if j >= 0.9]
        out["rows"].append({"basis": basis, "name": q, "pop": want[q], "twins": hit,
                            "best": [(round(j, 4), c) for j, c in best[:1]]})
        print(basis, q, want[q], "->", hit or best[:1], flush=True)
    del tsets
(T / "s7_frozen_absent.json").write_text(json.dumps(out, indent=1) + "\n")
