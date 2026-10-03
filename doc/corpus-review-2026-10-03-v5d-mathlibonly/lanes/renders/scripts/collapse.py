"""Collapsed concepts: distinct constants whose accepted render TEXT is identical (the text a slot
shows; slot names are a view's choice, so the constant's own name is not part of it).

- sig renders grouped by exact text; per kind (class / structure / inductive / def / theorem /
  instance / projection / ctor / rec / ...): constants, constants in a group shared with another
  constant (any kind; same kind), distinct texts, the largest groups with examples;
- does the database carry what would tell a collapsed class/structure apart? its constructor's
  rendered signature (the fields), distinct within the group or not;
- does it carry what would tell a collapsed definition apart? a rendered equation lemma
  (`<def>.eq_1` / `<def>.eq_def`) — a value is never rendered as text;
- the corpus_v5c exhibits (Group/CommGroup/AddCommGroup, Function.Injective/Surjective,
  IsCocycle₁/IsCoboundary₁, Antivary/Monovary) looked up by name;
- identical `stmt` texts between distinct theorems (duplicate statements), for scale.
"""
import collections
import hashlib
import json
import sys

sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/lanes/renders/scripts")
from lib import ACCEPTED, OUT, Names, ckind, constproj, renders, rss_mb, structures  # noqa: E402

N = Names()
C = constproj()
S = structures(C, N)
NAME = C["name"]
by_name = {n: i for i, n in enumerate(NAME)}

sig_text = {}      # c -> text hash (accepted sig)
stmt_text = {}
texts = {}         # hash -> a text (for examples)
status_of = {}
for r in renders():
    status_of[(r["c"], r["form"])] = r["status"]
    if r["status"] not in ACCEPTED:
        continue
    h = hashlib.blake2b(r["text"].encode(), digest_size=12).digest()
    texts.setdefault(h, r["text"][:300])
    (sig_text if r["form"] == "sig" else stmt_text)[r["c"]] = h
print("loaded", len(sig_text), len(stmt_text), "rss", rss_mb(), flush=True)

groups = collections.defaultdict(list)
for c, h in sig_text.items():
    groups[h].append(c)
kind = {c: ckind(C, c, S) for c in sig_text}
per = collections.defaultdict(collections.Counter)
for h, cs in groups.items():
    kinds = collections.Counter(kind[c] for c in cs)
    for c in cs:
        k = kind[c]
        per[k]["constants"] += 1
        if len(cs) > 1:
            per[k]["shares_text_with_any"] += 1
        if kinds[k] > 1:
            per[k]["shares_text_with_same_kind"] += 1
distinct = collections.Counter()
for h, cs in groups.items():
    for k in {kind[c] for c in cs}:
        distinct[k] += 1
for k in per:
    per[k]["distinct_texts"] = distinct[k]

CONCEPT = ("class", "structure", "inductive", "def")
big = []
for h, cs in groups.items():
    cc = [c for c in cs if kind[c] in CONCEPT]
    if len(cc) > 1:
        big.append((len(cc), h, cc))
big.sort(key=lambda x: -x[0])
top_groups = []
for n_, h, cc in big[:40]:
    top_groups.append({"n_concepts": n_, "text": texts[h],
                       "kinds": dict(collections.Counter(kind[c] for c in cc)),
                       "examples": [N.user_joined(NAME[c]) for c in cc[:10]]})

# group-size distribution for concept kinds
size_hist = collections.defaultdict(collections.Counter)
for h, cs in groups.items():
    for k in CONCEPT:
        n_k = sum(1 for c in cs if kind[c] == k)
        if n_k:
            b = 1 if n_k == 1 else (2 if n_k == 2 else (5 if n_k <= 5 else (20 if n_k <= 20 else (100 if n_k <= 100 else 10**9))))
            size_hist[k][b] += n_k


def ctor_of(t):
    """The constructor of an inductive t: a ctor constant whose name's parent is t's name."""
    return CTORS.get(NAME[t], [])


CTORS = collections.defaultdict(list)
for i, k in enumerate(C["kind"]):
    if k == "ctor":
        CTORS[N.parent[NAME[i]]].append(i)

# classes/structures in collapsed groups: do their constructors' sig texts tell them apart?
cs_stats = collections.Counter()
cs_examples = []
for h, cs in groups.items():
    cc = [c for c in cs if kind[c] in ("class", "structure")]
    if len(cc) < 2:
        continue
    ctor_texts = []
    for c in cc:
        ks = ctor_of(c)
        cs_stats["members"] += 1
        if not ks:
            cs_stats["no_ctor"] += 1
            continue
        k0 = ks[0]
        if k0 in sig_text:
            cs_stats["ctor_rendered"] += 1
            ctor_texts.append(sig_text[k0])
        else:
            cs_stats["ctor_not_rendered_or_refused"] += 1
    cnt = collections.Counter(ctor_texts)
    cs_stats["members_with_unique_ctor_text_in_group"] += sum(1 for t in ctor_texts if cnt[t] == 1)
    if len(cs_examples) < 6 and len(cc) >= 3:
        cs_examples.append({"sig": texts[h], "members": [N.user_joined(NAME[c]) for c in cc[:6]],
                            "ctor_sigs": [texts.get(sig_text.get(ctor_of(c)[0])) if ctor_of(c) else None for c in cc[:3]]})

# definitions in collapsed groups: is an equation lemma rendered?
eq_names = collections.Counter()
def_stats = collections.Counter()
child = {}
for i, nm in enumerate(NAME):
    last = N.part[nm]
    if last in ("eq_1", "eq_def"):
        child.setdefault(N.parent[nm], []).append(i)
for h, cs in groups.items():
    dd = [c for c in cs if kind[c] == "def"]
    if len(dd) < 2:
        continue
    for c in dd:
        def_stats["members"] += 1
        eqs = child.get(NAME[c], [])
        if any((e, "sig") in status_of or (e, "stmt") in status_of for e in eqs):
            def_stats["eq_lemma_rendered"] += 1
        elif eqs:
            def_stats["eq_lemma_constant_without_render"] += 1
        else:
            def_stats["no_eq_lemma_constant"] += 1
# all defs (not only collapsed): equation lemma availability
all_def = collections.Counter()
for c, k in kind.items():
    if k != "def":
        continue
    all_def["defs_with_sig"] += 1
    eqs = child.get(NAME[c], [])
    if any((e, "sig") in status_of or (e, "stmt") in status_of for e in eqs):
        all_def["eq_lemma_rendered"] += 1


def lookup(name):
    parts = name.split(".")
    # walk the names table by parts (cheap: build once)
    return NAME_INDEX.get(name)


NAME_INDEX = {}
wanted = ["Group", "CommGroup", "AddCommGroup", "Function.Injective", "Function.Surjective", "IsCocycle₁",
          "IsCoboundary₁", "Antivary", "Monovary", "Ring", "CommRing", "Field", "Subgroup", "AlgebraicGeometry.Scheme",
          "Monoid", "AddMonoid", "Real.sin", "Real.cos", "Nat.Prime", "Even", "Odd", "IsUnit", "IsOpen", "IsClosed",
          "Continuous", "Group.mk", "CommGroup.mk", "Subgroup.mk"]
want_set = set(wanted)
for i, nm in enumerate(NAME):
    j = N.user_joined(nm)
    if j in want_set:
        NAME_INDEX[j] = i
exhibits = {}
for w in wanted:
    i = NAME_INDEX.get(w)
    if i is None:
        exhibits[w] = None
        continue
    h = sig_text.get(i) or stmt_text.get(i)
    exhibits[w] = {"kind": kind.get(i, ckind(C, i, S)), "text": texts.get(h) if h else None,
                   "status": status_of.get((i, "sig")) or status_of.get((i, "stmt")),
                   "shares_text_with": len(groups.get(h, [])) - 1 if h in groups else None}

# duplicate theorem statements
sg = collections.defaultdict(list)
for c, h in stmt_text.items():
    sg[h].append(c)
dup_stmt = sum(len(v) for v in sg.values() if len(v) > 1)
dup_examples = [[N.user_joined(NAME[c]) for c in v[:4]] + [texts[h][:120]] for h, v in sorted(sg.items(), key=lambda x: -len(x[1]))[:15]]

out = {"per_kind": {k: dict(v) for k, v in per.items()},
       "concept_group_size_hist": {k: dict(v) for k, v in size_hist.items()},
       "top_concept_groups": top_groups,
       "class_structure_ctor_disambiguation": dict(cs_stats),
       "class_structure_examples": cs_examples,
       "collapsed_def_equation_lemma": dict(def_stats),
       "all_defs_equation_lemma": dict(all_def),
       "exhibits": exhibits,
       "stmt_renders": len(stmt_text), "stmt_in_duplicate_text_groups": dup_stmt,
       "stmt_duplicate_examples": dup_examples,
       "peak_rss_mb": rss_mb()}
json.dump(out, open(OUT / "collapse.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(out["per_kind"], indent=1))
print("peak", rss_mb())
