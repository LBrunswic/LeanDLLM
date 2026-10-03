"""At each level: accepted renders whose text writes equality infix (` = `) vs prefix (`Eq.{`, `Eq (`),
and `+` infix vs `HAdd.hAdd`. Isolates what pp.universes does to notation (L2+ inherit it)."""
import collections, re, sys
sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/lanes/renders/scripts")
from lib import ACCEPTED, OUT, renders
P = {"eq_infix": re.compile(r" = "), "eq_prefix": re.compile(r"(?<![\w.'@])@?Eq(?:\.\{| \()"),
     "add_infix": re.compile(r" \+ "), "add_prefix": re.compile(r"(?<![\w.'@])@?HAdd\.hAdd(?:\.\{| )"),
     "mem_infix": re.compile(r" ∈ "), "mem_prefix": re.compile(r"(?<![\w.'@])@?Membership\.mem(?:\.\{| )")}
c = collections.Counter()
for r in renders():
    if r["status"] not in ACCEPTED: continue
    k = (r["form"], r["level"])
    c[k + ("n",)] += 1
    for name, rx in P.items():
        if rx.search(r["text"]): c[k + (name,)] += 1
import json
out = {f"{f}|L{l}": {nm: c[(f, l, nm)] for nm in ["n"] + list(P)} for (f, l, x) in sorted({k[:2] + ("",) for k in c})}
json.dump(out, open(OUT / "eq_forms.json", "w"), indent=1)
for k, v in out.items(): print(k, v)
