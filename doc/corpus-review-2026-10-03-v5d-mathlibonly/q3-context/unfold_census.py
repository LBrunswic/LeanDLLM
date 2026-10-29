"""How often does a proof look INSIDE a context definition? v5d-mathlibonly, served (ok) rows.
Two signals, both lower bounds, neither needs Lean:
  (a) the proof text is definitional only: `rfl`, `Iff.rfl`, `HEq.rfl`, `by rfl`, `by decide`, `decide`,
      `by exact rfl`, an anonymous constructor of rfl's; the kernel checks it by unfolding definitions;
  (b) the proof term uses a definition's equation lemma (`f.eq_1`, `f.eq_def`, `f.eq_unfold`, ...):
      `rw [f]`, `simp [f]`, `unfold f` leave one behind.
Unfolding by definitional equality inside a larger proof (an `exact` that only checks up to defeq,
`show`, `change`, `dsimp`) leaves no trace in the term; only re-checking with opaque definitions
measures it."""
import json, re
from collections import Counter
REL = "/data/scmd/scratch/v5d/ml-review/release"
lines = open(f"{REL}/names.jsonl").read().split("\n")
def last(i):
    return json.loads(lines[i - 1])[2] if i else ""
ok = {}
for line in open(f"{REL}/text/rows.jsonl"):
    t = json.loads(line)
    if t["status"] == "ok":
        ok[t["row"]] = t["proof"]
RFL = re.compile(r"^(?::=)?\s*(?:by\s+)?(?:exact\s+)?(?:rfl|Iff\.rfl|HEq\.rfl|Eq\.refl\s+_|\(rfl\)|decide|⟨\s*rfl\s*(?:,\s*rfl\s*)*⟩|fun\s+\w+\s*=>\s*rfl|fun\s+_\s*=>\s*rfl)\s*$", re.S)
# equation lemmas: the constants whose last name component is eq_<n>, eq_def, eq_unfold
eqlem = set()
for i, line in enumerate(open(f"{REL}/constants.jsonl")):
    o = json.loads(line)
    lc = str(last(o["name"]))
    if re.fullmatch(r"eq_\d+|eq_def|eq_unfold", lc):
        eqlem.add(i)
n = len(ok); n_rfl = 0; n_eq = 0; n_either = 0; n_def_in_proof = 0
for line in open(f"{REL}/rows.jsonl"):
    r = json.loads(line)
    p = ok.get(r["row"])
    if p is None:
        continue
    is_rfl = bool(RFL.match(p.strip()))
    uses_eq = any(cid in eqlem for cid, role, side in r["references"] if side in (2, 3))
    n_rfl += is_rfl; n_eq += uses_eq; n_either += (is_rfl or uses_eq)
    n_def_in_proof += any(role == "definition" and side in (2, 3) for cid, role, side in r["references"])
print(f"served rows: {n:,}")
print(f"(a) definitional-only proof text (rfl / decide family): {n_rfl:,} ({n_rfl/n:.1%})")
print(f"(b) proof term uses a definition's equation lemma: {n_eq:,} ({n_eq/n:.1%})  [{len(eqlem):,} equation lemmas in the database]")
print(f"(a) or (b): {n_either:,} ({n_either/n:.1%})")
print(f"for scale: proof term references any definition at all: {n_def_in_proof:,} ({n_def_in_proof/n:.1%})")
