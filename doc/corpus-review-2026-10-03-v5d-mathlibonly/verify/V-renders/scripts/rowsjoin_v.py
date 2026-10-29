"""V-renders: concept collapse (RND-01), spans vs references (RND-04), refused slots (RND-05),
references rendered (RND-12), joined over rows.jsonl (streamed) with my own projections.

Inputs: out/consts.pkl, out/rscan.pkl, out/proofocc.pkl. Writes out/rowsjoin_v.json (+ examples).
"""
import json, pickle, re, sys, collections, random

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-renders/out"
ACC = {"exact", "alpha", "alpha_norm", "alpha_univ", "alpha_aux", "defeq_inst"}

P = pickle.load(open(f"{OUT}/consts.pkl", "rb"))
R = pickle.load(open(f"{OUT}/rscan.pkl", "rb"))
G = pickle.load(open(f"{OUT}/proofocc.pkl", "rb"))["proof_gold"]
FL = P["FL"]
B = {k: 1 << i for i, k in enumerate(FL)}
FLAGS, ROLE, KIND, PLAIN, DISP = P["flags"], P["role"], P["kind"], P["plain"], P["disp"]
NAME, PARENT, LPAR, FULL = P["name"], P["parent_name"], P["lparams"], P["full"]
N = len(ROLE)
rstat, slot_tid, texts, served = R["rstat"], R["slot_tid"], R["texts"], R["served_info"]
forms = collections.Counter(f for (_, f) in rstat)
print("forms", forms, file=sys.stderr)

# ---- per-constant: structure detection (an inductive, not a class, with projection functions)
by_name = {NAME[c]: c for c in range(N)}
has_proj = set()
ctors = collections.defaultdict(list)
for c in range(N):
    if FLAGS[c] & B["is_projection"]:
        p = by_name.get(PARENT[c])
        if p is not None:
            has_proj.add(p)
    if KIND[c] == "ctor":
        p = by_name.get(PARENT[c])
        if p is not None:
            ctors[p].append(c)


def cat(c):
    r = ROLE[c]
    if KIND[c] == "induct":
        if FLAGS[c] & B["is_class"]:
            return "class"
        return "structure" if c in has_proj else "inductive"
    if r == "definition":
        return "definition"
    if KIND[c] == "thm":
        return "theorem"
    return "other:" + r


# ---- slot text per constant, the view's rule: the first EXISTING form of (sig, stmt) must be accepted
def slot(c):
    for f in ("sig", "stmt"):
        if (c, f) in rstat:
            return slot_tid.get((c, f))   # None when that render is refused
    return None


has_render = {c for (c, _) in rstat}
SLOT = {}
for (c, f) in rstat:
    if c not in SLOT:
        SLOT[c] = slot(c)

# universe-normalised text id for sig texts (level params renamed by first appearance)
norm_ids = {}


def norm_tid(c):
    tid = SLOT.get(c)
    if tid is None:
        return None
    t = texts[tid]
    lps = [x for x in LPAR[c] if x]
    if lps:
        pat = re.compile(r"(?<![\w.'])(" + "|".join(re.escape(x) for x in sorted(lps, key=len, reverse=True)) + r")(?![\w.'])")
        order = {}
        t = pat.sub(lambda m: "υ" + str(order.setdefault(m.group(1), len(order))), t)
    return norm_ids.setdefault(t, len(norm_ids))


# ---- constant-level collapse table (accepted sig renders only, as the lane's table)
sig_groups = collections.defaultdict(list)
for (c, f), tid in slot_tid.items():
    if f == "sig":
        sig_groups[tid].append(c)
tbl = collections.Counter()
tbl_share = collections.Counter()
tbl_share_same_cat = collections.Counter()
distinct = collections.defaultdict(set)
for tid, cs in sig_groups.items():
    cats = [cat(c) for c in cs]
    for c, k in zip(cs, cats):
        tbl[k] += 1
        distinct[k].add(tid)
        if len(cs) > 1:
            tbl_share[k] += 1
        if sum(1 for x in cats if x == k) > 1:
            tbl_share_same_cat[k] += 1
TYPEU = "(x₀ : Type u) : Type u"
tu = texts.index(TYPEU) if TYPEU in texts else None
tu_group = sig_groups.get(tu, []) if tu is not None else []
tu_cats = collections.Counter(cat(c) for c in tu_group)
# universe-normalised groups among concepts
ng = collections.defaultdict(list)
for (c, f), tid in slot_tid.items():
    if f == "sig":
        ng[norm_tid(c)].append(c)
ntbl_share = collections.Counter()
for k2, cs in ng.items():
    if len(cs) > 1:
        for c in cs:
            ntbl_share[cat(c)] += 1
big = sorted(ng.items(), key=lambda kv: -len(kv[1]))[:5]
big_norm = [(len(cs), next(texts[SLOT[c]] for c in cs), collections.Counter(cat(c) for c in cs).most_common(4),
             [DISP[c] for c in cs[:12]]) for k2, cs in big]

# ctor disambiguation for class/structure members of collapsed (exact-text) sig groups
ctor_stats = collections.Counter()
for tid, cs in sig_groups.items():
    if len(cs) < 2:
        continue
    members = [c for c in cs if cat(c) in ("class", "structure")]
    ctexts = {}
    for c in members:
        ks = ctors.get(c, [])
        if not ks:
            ctor_stats["no_ctor"] += 1
            continue
        t = slot_tid.get((ks[0], "sig"))
        if t is None:
            ctor_stats["ctor_sig_not_accepted"] += 1
            continue
        ctor_stats["ctor_rendered"] += 1
        ctexts[c] = t
    cnt = collections.Counter(ctexts.values())
    for c, t in ctexts.items():
        ctor_stats["ctor_unique_in_group" if cnt[t] == 1 else "ctor_shared_in_group"] += 1
    ctor_stats["members"] += len(members)

# equation lemmas of definitions
eq_names = {}
for c in range(N):
    f = FULL[c]
    if f.endswith(".eq_1") or f.endswith(".eq_def"):
        eq_names[f] = c
defs_with_sig = [c for (c, f) in slot_tid if f == "sig" and cat(c) == "definition"]
eqs = collections.Counter()
collapsed_defs = set()
for tid, cs in sig_groups.items():
    if len(cs) > 1:
        collapsed_defs.update(c for c in cs if cat(c) == "definition")
for c in defs_with_sig:
    e1, ed = eq_names.get(FULL[c] + ".eq_1"), eq_names.get(FULL[c] + ".eq_def")
    exists = e1 is not None or ed is not None
    rendered = any(x is not None and any(slot_tid.get((x, f)) is not None for f in ("sig", "stmt")) for x in (e1, ed))
    eqs["defs_with_sig"] += 1
    eqs["eq_const_exists"] += exists
    eqs["eq_rendered"] += rendered
    if c in collapsed_defs:
        eqs["collapsed_defs"] += 1
        eqs["collapsed_no_eq_const"] += not exists
        eqs["collapsed_eq_rendered"] += rendered
eqs["kind_def_with_sig"] = sum(1 for (c, f) in slot_tid if f == "sig" and KIND[c] == "def")

# ---- rows
tstat = []
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        tstatus = t["status"]
        tstat.append((tstatus, t["c"], t.get("stmt"), t.get("check")))

INFER = next(c for c in range(N) if FULL[c] == "inferInstance")
CONCEPT = {"class", "inductive", "definition"}
V = collections.Counter()
ex = collections.defaultdict(list)
role_outside = collections.Counter()
internal_kinds = collections.Counter()
refused_roles = collections.Counter()
unrendered_refs = set()
random.seed(20261003)


def collides(cs, key=SLOT.get):
    seen = {}
    for c in cs:
        t = key(c)
        if t is None:
            continue
        if t in seen and seen[t] != c:
            return (seen[t], c, t)
        seen.setdefault(t, c)
    return None


with open(f"{REL}/rows.jsonl", encoding="utf-8") as fh:
    for i, line in enumerate(fh):
        row = json.loads(line)
        st, tc, sform, check = tstat[i]
        assert tc == row["const"]
        refs = row["references"]
        for c, role, side in refs:
            if c not in has_render:
                unrendered_refs.add(c)
        if st != "ok":
            continue
        V["ok_rows"] += 1
        tgt = row["const"]
        refset = {c for c, _, _ in refs}
        # RND-01 variants
        v1 = sorted({c for c, role, side in refs if role in CONCEPT})
        v2 = sorted({c for c, role, side in refs if role in CONCEPT and side in (1, 3)})
        v1nc = sorted({c for c, role, side in refs if role in ("inductive", "definition")})
        sinfo = served[i]
        stmt_heads = {k for kd, k in sinfo["spans"] if kd in ("head", "head_abbrev")}
        gold = (stmt_heads | set(G.get(i, ()))) - {tgt}
        g_concept = sorted(c for c in gold if ROLE[c] in CONCEPT)
        g_def = sorted(c for c in gold if ROLE[c] == "definition")
        g_cls = sorted(c for c in gold if ROLE[c] in ("class", "inductive"))
        g_all = sorted(gold)
        for name, cs in (("V1_refs_concept_any_side", v1), ("V2_refs_concept_stmt_side", v2),
                         ("V1nc_refs_inductive_definition", v1nc), ("V3_gold_concept", g_concept),
                         ("V3d_gold_definition", g_def), ("V3c_gold_class_inductive", g_cls),
                         ("V3a_gold_all_roles", g_all)):
            hit = collides(cs)
            if hit:
                V[name] += 1
                if len(ex[name]) < 8 and random.random() < 0.02:
                    a, b, t = hit
                    ex[name].append((i, DISP[tgt], DISP[a], DISP[b], texts[t][:120]))
            if collides(cs, key=norm_tid):
                V[name + "_univnorm"] += 1
        # RND-04
        sp = {k for kd, k in sinfo["spans"]}
        ints = [k for k in sp if FLAGS[k] & B["is_internal"]]
        if ints:
            V["ok_rows_internal_span"] += 1
            if any(PLAIN[k].startswith(PLAIN[tgt] + ".") for k in ints):
                V["ok_rows_internal_own"] += 1
            for k in ints:
                last = PLAIN[k].rsplit(".", 1)[-1]
                internal_kinds[re.sub(r"\d+$", "N", last)] += 1
        outside = [k for k in sp if not FLAGS[k] & B["is_internal"] and k not in refset and k != tgt]
        if outside:
            V["ok_rows_span_outside_refs_nonint"] += 1
            for k in outside:
                role_outside[ROLE[k]] += 1
            if len(ex["outside"]) < 10 and random.random() < 0.01:
                ex["outside"].append((i, DISP[tgt], [DISP[k] for k in outside][:4]))
        # RND-05
        bad = [(c, role) for c, role, side in refs if SLOT.get(c) is None]
        if bad:
            V["ok_rows_citing_refused_slot"] += 1
            for c, role in bad:
                refused_roles[role] += 1
            if any(c == INFER for c, _ in bad):
                V["ok_rows_citing_inferInstance"] += 1
        bad_gold = [c for c in gold if SLOT.get(c) is None]
        if bad_gold:
            V["ok_rows_gold_refused_slot"] += 1
            if INFER in bad_gold:
                V["ok_rows_gold_inferInstance"] += 1

out = {
    "forms_in_renders": dict(forms),
    "infer_instance_id": INFER, "infer_instance_render": [rstat.get((INFER, "sig")), rstat.get((INFER, "stmt"))],
    "collapse_table_sig": {k: {"n": tbl[k], "share_text_with_any": tbl_share[k],
                                 "share_text_same_category": tbl_share_same_cat[k],
                                 "distinct_texts": len(distinct[k]),
                                 "share_text_univ_normalised": ntbl_share[k]} for k in tbl},
    "TypeU_group": {"n": len(tu_group), "cats": tu_cats, "examples": [DISP[c] for c in tu_group[:40]]},
    "largest_univ_normalised_groups": big_norm,
    "ctor_disambiguation": ctor_stats,
    "equation_lemmas": eqs,
    "rows": V, "internal_name_kinds": internal_kinds.most_common(20),
    "outside_refs_by_role": role_outside, "refused_slot_roles": refused_roles,
    "n_refs_without_render_record": len(unrendered_refs), "examples": ex,
}
json.dump(out, open(f"{OUT}/rowsjoin_v.json", "w"), indent=1, ensure_ascii=False, default=list)
print(json.dumps({k: out[k] for k in ("rows", "collapse_table_sig", "ctor_disambiguation", "equation_lemmas",
                                      "n_refs_without_render_record")}, indent=1, default=list), file=sys.stderr)
