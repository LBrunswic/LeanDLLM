"""M3 (q3-thesis, 2026-10-03): without names, which constants can a view still tell apart?

A view writes a row as its type with every constant an index token. Two constants are then
indistinguishable by their own view when their types are equal with constants renamed by first
occurrence: the type's SKELETON. Skeleton: the kernel type tree (sharing expanded, capped at 50,000
nodes), bound variables by de Bruijn index, binder info kept, binder and universe names erased, sorts
reduced to Prop / Type / Sort, literals kept, mdata dropped, and each constant (and each projection's
structure) replaced by the index of its first occurrence.

Population: the read-set of every served statement (constants.jsonl `type_refs` of the target),
weighted by how many served statements reference each constant. A constant is COLLAPSED when another
constant of the population shares its skeleton. Weights count a constant once per served
statement whose type mentions it (`type_refs` is a set): REFERENCES, not positions. Then, per role, the share still collapsed when
  - an inductive, structure or class also shows its constructors' types (as a set of skeletons);
  - a definition with a `value` in this release also shows its body's skeleton (the closest stand-in
    for its defining equation that every such definition has).
"""
import hashlib, json, statistics
from array import array
from collections import Counter, defaultdict
import numpy as np

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/q3-thesis"
CAP = 50000
TAG = np.memmap(f"{REL}/dag/tag.u8", dtype=np.uint8, mode="r")
F = [np.memmap(f"{REL}/dag/f{k}.i64", dtype="<i8", mode="r") for k in range(5)]
LV = [json.loads(l)[0] for l in open(f"{REL}/levels.jsonl")]
def sort_kind(level_id):
    k = LV[level_id] if 0 <= level_id < len(LV) else "?"
    return "P" if k == "zero" else ("T" if k == "succ" else "S")

parent, parts = array("q", [0]), [""]
for line in open(f"{REL}/names.jsonl"):
    p, k, s = json.loads(line)[:3]
    parent.append(p); parts.append(str(s))
def full(i):
    out = []
    while i:
        out.append(parts[i]); i = parent[i]
    return ".".join(reversed(out))

name_of = array("q"); type_root = array("q"); value_root = array("q"); role = []
toff = array("q", [0]); tflat = array("q")
for line in open(f"{REL}/constants.jsonl"):
    o = json.loads(line)
    name_of.append(o["name"]); type_root.append(o["type"])
    value_root.append(o["value"] if o.get("value") is not None else -1)
    role.append(o.get("role") or o["kind"])
    tflat.extend(o["type_refs"]); toff.append(len(tflat))
N = len(name_of)
const_of_name = {name_of[c]: c for c in range(N)}
ctors = defaultdict(list)
for c in range(N):
    if role[c] == "constructor":
        p = const_of_name.get(parent[name_of[c]])
        if p is not None:
            ctors[p].append(c)

def skeleton(root):
    idx, out, st, n = {}, [], [root], 0
    while st:
        v = st.pop()
        n += 1
        if n > CAP:
            return None
        t = int(TAG[v])
        if t == 0:
            out.append(("b", int(F[0][v])))
        elif t == 1:
            out.append(("s", sort_kind(int(F[0][v]))))
        elif t == 2:
            out.append(("c", idx.setdefault(int(F[0][v]), len(idx))))
        elif t == 3:
            out.append(("a",)); st.append(int(F[1][v])); st.append(int(F[0][v]))
        elif t in (4, 5):
            out.append(("L" if t == 4 else "P", int(F[1][v]))); st.append(int(F[3][v])); st.append(int(F[2][v]))
        elif t == 6:
            out.append(("let",)); st.append(int(F[3][v])); st.append(int(F[2][v])); st.append(int(F[1][v]))
        elif t in (7, 8):
            out.append(("lit", t, int(F[0][v])))
        elif t == 9:
            st.append(int(F[1][v]))
        elif t == 10:
            out.append(("p", idx.setdefault(("struct", int(F[0][v])), len(idx)), int(F[1][v]))); st.append(int(F[2][v]))
    return hashlib.blake2b(repr(out).encode(), digest_size=12).digest()

ok = set()
for line in open(f"{REL}/text/rows.jsonl"):
    t = json.loads(line)
    if t["status"] == "ok":
        ok.add(t["c"])
weight = Counter()
for c in ok:
    for a in tflat[toff[c]:toff[c + 1]]:
        if a != c:
            weight[a] += 1
pop = sorted(weight)
print("read-set constants", len(pop), "occurrences", sum(weight.values()), flush=True)

sk = {}
capped = 0
for c in pop:
    s = skeleton(type_root[c])
    if s is None:
        capped += 1
        s = ("capped", c)
    sk[c] = s
# skeleton classes over the WHOLE database would need every constant's skeleton; the population
# is the constants statements read, and a class counts every population member sharing it
cls = Counter(sk.values())
def collapsed(c, table, counts):
    return counts[table[c]] > 1

# constructors and bodies, for the roles they apply to
sk_ctor, sk_body = {}, {}
for c in pop:
    if c in ctors:
        cs = sorted(skeleton(type_root[x]) or b"capped" for x in ctors[c])
        # fixed 2026-10-03 after the adversarial check: the first version parsed as
        # blake2b(sk[c] if … else …) and hashed the type skeleton alone, ignoring the constructors
        sk_ctor[c] = (hashlib.blake2b(sk[c] + b"|" + b"|".join(cs), digest_size=12).digest()
                      if isinstance(sk[c], bytes) else ("capped", c))
    if value_root[c] >= 0 and role[c] == "definition":
        b = skeleton(value_root[c])
        sk_body[c] = hashlib.blake2b((sk[c] if isinstance(sk[c], bytes) else b"x") + b"|" + (b or b"capped"), digest_size=12).digest()
cls_ctor = Counter(sk_ctor.values()); cls_body = Counter(sk_body.values())

by_role = defaultdict(lambda: Counter())
for c in pop:
    r = role[c]; w = weight[c]
    by_role[r]["occ"] += w; by_role[r]["constants"] += 1
    if collapsed(c, sk, cls):
        by_role[r]["occ_collapsed_type_only"] += w; by_role[r]["constants_collapsed_type_only"] += 1
    tc = collapsed(c, sk, cls)
    if c in sk_ctor:
        by_role[r]["occ_with_ctors"] += w
        if tc:
            by_role[r]["occ_type_collapsed_with_ctors"] += w
        if collapsed(c, sk_ctor, cls_ctor):
            by_role[r]["occ_collapsed_with_ctors"] += w
    if c in sk_body:
        by_role[r]["occ_with_body"] += w
        if tc:
            by_role[r]["occ_type_collapsed_with_body"] += w
        if collapsed(c, sk_body, cls_body):
            by_role[r]["occ_collapsed_with_body"] += w
tot = sum(weight.values())
coll = sum(weight[c] for c in pop if collapsed(c, sk, cls))
# among the references that are type-collapsed AND have constructors (or a body): the share those
# separate. The occ_* shares above are of ALL references of the role.
separated = {}
for r, d in by_role.items():
    for what in ("ctors", "body"):
        base = d.get(f"occ_type_collapsed_with_{what}", 0)
        if base:
            separated[f"{r}_separated_by_{what}"] = round(1 - d.get(f"occ_collapsed_with_{what}", 0) / base, 4)
top = []
members = defaultdict(list)
for c in pop:
    members[sk[c]].append(c)
for s, ms in sorted(members.items(), key=lambda kv: -sum(weight[c] for c in kv[1]))[:12]:
    ms = sorted(ms, key=lambda c: -weight[c])
    top.append({"constants": len(ms), "occurrences": sum(weight[c] for c in ms),
                "examples": [full(name_of[c]) for c in ms[:5]]})
members_ctor = defaultdict(list)
for c, s_ in sk_ctor.items():
    if role[c] in ("class", "inductive") and isinstance(s_, bytes):
        members_ctor[s_].append(c)
top_ctor = []
for s_, ms in sorted(members_ctor.items(), key=lambda kv: -sum(weight[c] for c in kv[1])):
    if len(ms) < 2:
        continue
    ms = sorted(ms, key=lambda c: -weight[c])
    top_ctor.append({"constants": len(ms), "occurrences": sum(weight[c] for c in ms),
                     "examples": [full(name_of[c]) for c in ms[:6]]})
    if len(top_ctor) == 10:
        break
out = {"read_set_constants": len(pop), "occurrences": tot, "capped": capped,
       "distinct_type_skeletons": len(cls),
       "occurrence_share_collapsed_type_only": round(coll / tot, 4),
       "constant_share_collapsed_type_only": round(sum(1 for c in pop if collapsed(c, sk, cls)) / len(pop), 4),
       "by_role": {r: {k: (round(v / d["occ"], 4) if k.startswith("occ_") else v) for k, v in d.items()}
                   for r, d in sorted(by_role.items(), key=lambda kv: -kv[1]["occ"])},
       "separated_among_type_collapsed": separated,
       "largest_classes": top,
       "largest_classes_still_collapsed_with_ctors": top_ctor}
json.dump(out, open(f"{OUT}/m3_identity.json", "w"), indent=1, ensure_ascii=False)
for k, v in out.items():
    if not k.startswith("largest_classes"):
        print(f"{k}: {v}")
print("largest classes:")
for t in top:
    print("  ", t)
print("largest class/inductive groups still collapsed with constructors:")
for t in top_ctor:
    print("  ", t)
