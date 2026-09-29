"""Step 13 (splits lane): held-out names with an EXACT trainable copy (statement body; body+proof)
that the build's own instrument (basis A, s4) reports as having NO trainable near-twin. Reads s1, s4."""
import json, pickle, re, hashlib
from pathlib import Path
T = Path("/data/scmd/scratch/v5c-review/tmp/splits"); S = Path("/data/scmd/shards/corpus_v5c")
st = pickle.load((T / "s1_stmts_only.pkl").open("rb")); proof = pickle.load((T / "s1_proof_meta.pkl").open("rb"))["proof"]
asg = json.loads((S / "splits.json").read_text())["assignment"]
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
d = pickle.load((T / "s4_twins_A.pkl").open("rb")); names = d["names"]
hitA = {names[q] for q, lst in d["twins"].items() if any(names[c] in tr for c, _ in lst)}
out = {}
for s in ("file", "temporal", "novel_premises"):
    te = [n for n, a in asg.items() if a[s] == "test"]
    eb = [n for n in te if kb[n] in trb]; ebp = [n for n in te if kbp[n] in trbp]
    out[s] = {"exact_body_names": len(eb), "missed_by_build": sum(n not in hitA for n in eb),
              "exact_body_proof_names": len(ebp), "missed_by_build_bp": sum(n not in hitA for n in ebp),
              "examples_missed_bp": [n for n in ebp if n not in hitA][:5]}
    print(s, out[s])
(T / "s13_missed_exact.json").write_text(json.dumps(out, indent=1) + "\n")
