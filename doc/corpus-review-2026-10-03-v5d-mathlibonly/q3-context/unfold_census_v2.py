"""What do proofs take from definitions? v2 of q2-ladder/unfold_census.py, which was structurally blind.

v1 read rows.jsonl `references`, built by premise rule v1, which DISSOLVES every internal auxiliary,
and `f.eq_N` is internal (scmdb/names.py). So `rw [f]` / `simp [f]` / `unfold f`, which leave `f.eq_N`
in the proof term, were invisible: row 0 (ADEInequality.Admissible.one_lt_sumInv) uses four equation
lemmas and v1 counted none.

v2 reads each target constant's own `refs` (constants.jsonl: every constant its type and value
mention, taken from the kernel term before any dissolving) and follows internal auxiliaries
(`is_internal`) into their own `refs`, stopping at equation lemmas. An equation lemma is a constant
whose last name component is eq_<n>, eq_def or eq_unfold; its definition is its name's parent.
Signals, per served (ok) row:
  (a) the proof text is definitional only (rfl / decide family; the same regex as v1);
  (b) the proof term, through its auxiliaries, uses an equation lemma.
Both are lower bounds: unfolding by definitional equality (an exact checked up to defeq, show,
change, dsimp) leaves no constant behind. Text hints of such tactics are reported apart.
"""
import json, re, statistics
from array import array
from collections import Counter
REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/q3-thesis"
EQ = re.compile(r"eq_\d+|eq_def|eq_unfold")
RFL = re.compile(r"^(?::=)?\s*(?:by\s+)?(?:exact\s+)?(?:rfl|Iff\.rfl|HEq\.rfl|Eq\.refl\s+_|\(rfl\)|decide|⟨\s*rfl\s*(?:,\s*rfl\s*)*⟩|fun\s+\w+\s*=>\s*rfl|fun\s+_\s*=>\s*rfl)\s*$", re.S)
HINT = re.compile(r"\b(unfold|delta|dsimp|show|change)\b")

parent, part = array("q", [0]), [""]
for line in open(f"{REL}/names.jsonl"):
    p, k, s = json.loads(line)[:3]
    parent.append(p); part.append(str(s))
def full(i):
    out = []
    while i:
        out.append(part[i]); i = parent[i]
    return ".".join(reversed(out))

off = array("q", [0]); flat = array("q")
internal = bytearray(); is_eq = bytearray(); has_value = bytearray()
name_of = array("q"); role = []
for line in open(f"{REL}/constants.jsonl"):
    o = json.loads(line)
    flat.extend(o["refs"]); off.append(len(flat))
    internal.append(1 if o["is_internal"] else 0)
    is_eq.append(1 if EQ.fullmatch(part[o["name"]]) else 0)
    has_value.append(1 if o.get("value") is not None else 0)
    name_of.append(o["name"]); role.append(o.get("role") or o["kind"])
N = len(name_of)
const_of_name = {name_of[c]: c for c in range(N)}
def refs(c):
    return flat[off[c]:off[c + 1]]

# equation lemmas reachable from an internal auxiliary, cached once per auxiliary
aux_memo = {}
def aux_eqs(c, stack=()):
    if c in aux_memo:
        return aux_memo[c]
    found = set()
    aux_memo[c] = found                       # provisional, breaks cycles
    for a in refs(c):
        if is_eq[a]:
            found.add(a)
        elif internal[a] and a != c:
            found |= aux_eqs(a)
    aux_memo[c] = found
    return found

rendered = {}
for line in open(f"{REL}/text/renders.jsonl"):
    r = json.loads(line)
    rendered[r["c"]] = r["status"]

ok = {}
for line in open(f"{REL}/text/rows.jsonl"):
    t = json.loads(line)
    if t["status"] == "ok":
        ok[t["row"]] = (t["c"], t["proof"])

v1_eq = set(c for c in range(N) if is_eq[c])   # v1 matched the same names, but in `references`
n = n_rfl = n_eq = n_union = n_v1 = n_hint = n_hint_only = 0
v1_not_in_v2 = 0
v1_lemma_only = 0
per_row = Counter()
defs_used = Counter()
row0 = None
for line in open(f"{REL}/rows.jsonl"):
    r = json.loads(line)
    if r["row"] not in ok:
        continue
    c, proof = ok[r["row"]]
    n += 1
    eqs = set()
    for a in refs(c):
        if is_eq[a]:
            eqs.add(a)
        elif internal[a]:
            eqs |= aux_eqs(a)
    v1 = {cid for cid, rl, side in r["references"] if side in (2, 3) and cid in v1_eq}
    if v1 and not eqs:
        v1_not_in_v2 += 1                     # row level: must stay 0
    if not v1 <= eqs:
        v1_lemma_only += 1                    # lemma level: an eq_def v1 reached through f.eq_N's own proof
    is_rfl = bool(RFL.match(proof.strip()))
    hint = bool(HINT.search(proof))
    n_rfl += is_rfl; n_eq += bool(eqs); n_union += (is_rfl or bool(eqs)); n_v1 += bool(v1)
    n_hint += hint; n_hint_only += (hint and not is_rfl and not eqs)
    if eqs:
        per_row[min(len(eqs), 10)] += 1
        for e in eqs:
            defs_used[const_of_name.get(parent[name_of[e]], -1)] += 1
    if r["row"] == 0:
        row0 = sorted(full(name_of[e]) for e in eqs)

defs = [d for d in defs_used if d >= 0]
cov = Counter()
for d in defs:
    cov["definitions"] += 1
    cov["with_value_in_release"] += has_value[d]
    cov["role_" + role[d]] += 1
out = {
    "served_rows": n,
    "rfl_or_decide_only": [n_rfl, n_rfl / n],
    "uses_equation_lemma_v2": [n_eq, n_eq / n],
    "uses_equation_lemma_v1_blind": [n_v1, n_v1 / n],
    "union_v2": [n_union, n_union / n],
    "text_hint_unfold_delta_dsimp_show_change": [n_hint, n_hint / n],
    "text_hint_only_rows": [n_hint_only, n_hint_only / n],
    "rows_flagged_by_v1_not_v2": v1_not_in_v2,
    "rows_with_a_v1_lemma_v2_stops_before": v1_lemma_only,
    "distinct_eq_lemmas_per_using_row": dict(sorted(per_row.items())),
    "definitions_unfolded_by_equation_lemma": dict(cov),
    "row0_equation_lemmas": row0,
}
json.dump(out, open(f"{OUT}/unfold_census_v2.json", "w"), indent=1)
for k, v in out.items():
    print(f"{k}: {v}")
