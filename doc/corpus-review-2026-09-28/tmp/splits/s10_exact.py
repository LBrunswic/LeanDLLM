"""Step 10 (splits lane): EXACT-copy contamination, no shingle normalisation. A held-out row counts if
some TRAINABLE row (train-side in all three splits) has a byte-identical statement BODY (the build's
target_text minus its leading resolved name and a GAP-M2-033 keyword, whitespace collapsed) and, for
the stricter column, a byte-identical whitespace-collapsed proof_source. Reads s1_*.pkl.
"""
import json, pickle, re, hashlib, sys
from collections import Counter
from pathlib import Path
T = Path("/data/scmd/scratch/v5c-review/tmp/splits"); S = Path("/data/scmd/shards/corpus_v5c")
st = pickle.load((T / "s1_stmts_only.pkl").open("rb"))
proof = pickle.load((T / "s1_proof_meta.pkl").open("rb"))["proof"]
asg = json.loads((S / "splits.json").read_text())["assignment"]
rows = Counter((S / "decls.txt").read_text(encoding="utf-8").splitlines())
fx = json.loads(Path("tests/fixtures/eval_populations.json").read_text())["populations"]
KW = re.compile(r"^\s*(?:(?:private|protected|scoped|local|nonrec|noncomputable|partial|unsafe)\s+)*"
                r"(?:theorem|lemma|def|abbrev|instance|structure|class|inductive|opaque|axiom)\b")
WS = re.compile(r"\s+")
def body(n, s):
    b = s[len(n):].lstrip() if s.startswith(n) else s
    m = KW.match(b); b = b[m.end():].lstrip() if m else b
    return WS.sub(" ", b).strip()
h = lambda x: hashlib.blake2b(x.encode(), digest_size=16).digest()
kb = {n: h(body(n, s)) for n, s in st.items()}
kbp = {n: h(body(n, s) + "\x00" + WS.sub(" ", proof.get(n, "")).strip()) for n, s in st.items()}
tr = {n for n, a in asg.items() if all(v == "train" for v in a.values())}
trb, trbp = {kb[n] for n in tr}, {kbp[n] for n in tr}
pops = {s: {n for n, a in asg.items() if a[s] == "test"} for s in ("file", "temporal", "novel_premises")}
pops["union"] = set().union(*pops.values())
pops["heldout600"] = {n for n in fx["heldout600"]["names"] if n in asg}
pops["pinned200"] = {n for n in fx["pinned200"]["names"] if n in asg}
out = {}
for p, m in pops.items():
    nr = sum(rows[n] for n in m)
    bp = sum(rows[n] for n in m if kbp[n] in trbp); b = sum(rows[n] for n in m if kb[n] in trb)
    out[p] = {"rows": nr, "exact_body_proof_rows": bp, "frac_bp": round(bp / nr, 4),
              "exact_body_rows": b, "frac_b": round(b / nr, 4)}
    print(p, out[p])
allkeys = Counter(kbp.values())
out["corpus_excess_names_exact_body_proof"] = sum(c - 1 for c in allkeys.values() if c > 1)
out["corpus_groups_gt1"] = sum(1 for c in allkeys.values() if c > 1)
out["largest_group"] = max(allkeys.values())
print({k: out[k] for k in ("corpus_excess_names_exact_body_proof", "corpus_groups_gt1", "largest_group")})
(T / "s10_exact.json").write_text(json.dumps(out, indent=1) + "\n")
