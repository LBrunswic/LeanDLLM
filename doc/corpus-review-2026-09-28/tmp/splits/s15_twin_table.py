"""Step 15 (splits lane): the full list of held-out names with a TRAINABLE twin, one line each —
which rows are near-twins across the boundary. Columns: name, held-out on (file/temporal/novel),
role, rows, best twin (basis A, the build's instrument; else basis B), its role, stmt J, class,
proof J, exact body copy?, exact body+proof copy?  -> cross_boundary_twins.tsv"""
import json, pickle, re, hashlib, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path.cwd()))
from scmd.data.splits import SPLIT_NAMES, jaccard, shingles
T = Path("/data/scmd/scratch/v5c-review/tmp/splits"); S = Path("/data/scmd/shards/corpus_v5c")
R = {1: "solution", 2: "helper", 3: "shim", 4: "definition", 5: "mathlib"}
asg = json.loads((S / "splits.json").read_text())["assignment"]
decls = (S / "decls.txt").read_text(encoding="utf-8").splitlines()
aj = json.loads((S / "atlas.json").read_text()); z = np.load(S / "atlas.npz")
role_c, sk_c = z["role"], z["solution_key"]; sktab = aj["tables"]["solution_key"]
first, nrows = {}, defaultdict(int)
for i, n in enumerate(decls):
    first.setdefault(n, i); nrows[n] += 1
st = pickle.load((T / "s1_stmts_only.pkl").open("rb")); proof = pickle.load((T / "s1_proof_meta.pkl").open("rb"))["proof"]
KW = re.compile(r"^\s*(?:(?:private|protected|scoped|local|nonrec|noncomputable|partial|unsafe)\s+)*"
                r"(?:theorem|lemma|def|abbrev|instance|structure|class|inductive|opaque|axiom)\b")
WS = re.compile(r"\s+")
def body(n, s):
    b = s[len(n):].lstrip() if s.startswith(n) else s
    m = KW.match(b); b = b[m.end():].lstrip() if m else b
    return WS.sub(" ", b).strip()
h = lambda x: hashlib.blake2b(x.encode(), digest_size=16).digest()
tr = {n for n, a in asg.items() if all(v == "train" for v in a.values())}
kb = {n: h(body(n, st[n])) for n in st}; kbp = {n: h(body(n, st[n]) + "\x00" + WS.sub(" ", proof.get(n, "")).strip()) for n in st}
trb, trbp = {kb[n] for n in tr}, {kbp[n] for n in tr}
role = lambda n: R.get(int(role_c[first[n]]))
key = lambda n: sktab[int(sk_c[first[n]])] if int(sk_c[first[n]]) >= 0 else ""
def cls(a, b):
    if key(a) and key(a) == key(b):
        return "shim<->own_solution" if {role(a), role(b)} == {"shim", "solution"} else "same_family"
    fa, fb = role(a) != "mathlib", role(b) != "mathlib"
    return "flt_cross_family" if fa and fb else ("flt<->mathlib" if fa != fb else "mathlib<->mathlib")
best = {}
for basis in ("B", "A"):                      # A overwrites B where both exist
    d = pickle.load((T / f"s4_twins_{basis}.pkl").open("rb")); names = d["names"]
    for q, lst in d["twins"].items():
        tw = [(names[c], j) for c, j in lst if names[c] in tr]
        if tw:
            c, j = max(tw, key=lambda x: (x[1], x[0]))
            best[names[q]] = (basis, c, j)
held = [n for n, a in asg.items() if n not in tr]
extra = [n for n in held if n not in best and kb[n] in trb]     # exact body copies no Jaccard pass saw
n_out = 0
with (T / "cross_boundary_twins.tsv").open("w", encoding="utf-8") as fh:
    fh.write("name\theld_out_on\trole\trows\tbasis\ttwin\ttwin_role\tstmt_j\tclass\tproof_j\texact_body\texact_body_proof\n")
    for n in sorted(set(best) | set(extra)):
        on = ",".join(s for s in SPLIT_NAMES if asg[n][s] == "test")
        if n in best:
            b, c, j = best[n]
            pj = jaccard(shingles(proof.get(n, "")), shingles(proof.get(c, "")))
            fh.write(f"{n}\t{on}\t{role(n)}\t{nrows[n]}\t{b}\t{c}\t{role(c)}\t{j:.4f}\t{cls(n, c)}\t{pj:.4f}\t{int(kb[n] in trb)}\t{int(kbp[n] in trbp)}\n")
        else:
            fh.write(f"{n}\t{on}\t{role(n)}\t{nrows[n]}\tX\t\t\t\t\t\t1\t{int(kbp[n] in trbp)}\n")
        n_out += 1
print("wrote", n_out, "held-out names with a trainable twin (A, else B, else exact body)")
