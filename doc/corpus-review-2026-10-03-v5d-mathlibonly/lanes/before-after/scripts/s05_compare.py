"""s05 — aggregate s03 (corpus_v5c) and s04 (v5d-ml) over the matched rows, like for like.

Populations (every number below names one):
  ALL  = every matched pair (out/pairs.tsv), 193,195;
  OK   = matched pairs whose v5d-ml text row is `ok` (statement + proof, row check passed): the
         like-for-like comparison, since only these have text on both sides;
  TEXT = OK plus v5d-ml `refused` (text exists, row check failed).
Inputs: out/v5c_rows.jsonl, out/v5d_rows.jsonl, out/v5c_deps.pkl, out/v5d_sigs.pkl, the v5c review's
verify_slots names.pkl / render_txt.pkl (v5c slot texts, for identical-slot-text counts) and
l2_label_only_v3.npy (v5c label-only slots), and the release's names/constants (streamed, compact) to
name v5d-ml kernel references. Writes out/compare.json.
"""
import array
import collections
import json
import pickle
import statistics
import sys
import time
from pathlib import Path

import numpy as np

T0 = time.time()
REL = Path("/data/scmd/scratch/v5d/ml-review/release")
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/before-after/out")
VS = Path("/data/scmd/scratch/v5c-review/tmp/verify_slots")
sys.path.insert(0, "/home/maxbrain/scmd-bench-v5d-reader/reader")
import scmdb_reader as R  # noqa: E402


def log(*a):
    print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)


def dist(xs):
    xs = sorted(xs)
    if not xs:
        return {}
    q = lambda p: xs[min(len(xs) - 1, int(p * len(xs)))]
    return {"n": len(xs), "mean": round(sum(xs) / len(xs), 3), "median": statistics.median(xs),
            "p10": q(0.10), "p90": q(0.90), "p99": q(0.99), "max": xs[-1], "zero": sum(1 for x in xs if x == 0)}


def frac(a, b):
    return round(a / b, 6) if b else None


res = {}
# ---------------------------------------------------------------- corpus_v5c
v5c = {}
for l in open(OUT / "v5c_rows.jsonl", encoding="utf-8"):
    o = json.loads(l)
    v5c[o["row"]] = o
deps = pickle.load(open(OUT / "v5c_deps.pkl", "rb"))
log("v5c rows", len(v5c))
names_v5c = pickle.load(open(VS / "names.pkl", "rb"))["names"]
nid = {n: i for i, n in enumerate(names_v5c)}
shard_txt = pickle.load(open(VS / "render_txt.pkl", "rb"))["shard_txt"]
lo = np.load(Path("/data/scmd/scratch/v5c-review/tmp/verify_lanes_B/l2_label_only_v3.npy"))
label_only = collections.defaultdict(set)
for r, j in lo:
    if int(r) in v5c:
        label_only[int(r)].add(int(j))


def v5c_block(pop):
    rows = [v5c[r] for r in pop]
    n = len(rows)
    out = {"rows": n}
    # comments
    c_t = sum(o["c_tgt"] for o in rows); c_p = sum(o["c_prf"] for o in rows)
    c_sa = sum(o["slots"]["audit"] > 0 for o in rows); c_se = sum(o["slots"]["eaten"] > 0 for o in rows)
    c_te = sum(o["c_tgt_eaten"] for o in rows)
    any_a = sum((o["c_tgt"] or o["c_prf"] or o["slots"]["audit"] > 0) for o in rows)
    any_c = sum((o["c_tgt"] or o["c_prf"] or o["slots"]["audit"] > 0 or o["slots"]["eaten"] > 0 or o["c_tgt_eaten"])
                for o in rows)
    occ_a = sum(o["slots"]["audit"] for o in rows); occ_e = sum(o["slots"]["eaten"] for o in rows)
    out["comments"] = {"rows_target_audit": c_t, "rows_proof_audit": c_p, "rows_slot_audit": c_sa,
                       "rows_slot_eaten_marker": c_se, "rows_target_eaten_marker": c_te,
                       "rows_any_audit_visible": any_a, "rows_any_incl_eaten": any_c,
                       "frac_rows_any_incl_eaten": frac(any_c, n),
                       "slot_occ_audit": occ_a, "slot_occ_eaten": occ_e}
    # pointers
    cls = collections.Counter(); cls_rows = collections.Counter()
    for o in rows:
        seen = set()
        for k, v in o["ptr_classes"].items():
            cls[k] += v
            seen.add(k)
        for k in seen:
            cls_rows[k] += 1
    unb = {k[len("unbacked:"):]: (v, cls_rows[k]) for k, v in cls.items() if k.startswith("unbacked:")}
    out["pointers"] = {
        "proof_pointers": sum(o["n_prf_ptr"] for o in rows), "target_pointers": sum(o["n_tgt_ptr"] for o in rows),
        "proof_pointers_aligned_rows": sum(o["align_ok"] for o in rows),
        "unbacked": sum(o["n_unbacked"] for o in rows), "rows_with_unbacked": sum(o["n_unbacked"] > 0 for o in rows),
        "unbacked_by_class_(pointers,rows)": dict(sorted(unb.items(), key=lambda kv: -kv[1][0])),
        "backed_linestart_field_label_(pointers,rows)": (cls["backed_linestart_field_label"],
                                                         cls_rows["backed_linestart_field_label"]),
        "textual_census_all_pointers": {k: [v, cls_rows[k]] for k, v in cls.most_common()},
    }
    tl = collections.Counter(); tl_rows = collections.Counter()
    for o in rows:
        for k, v in o["tgt_label_ptrs"].items():
            tl[k] += v; tl_rows[k] += 1
        if o["tgt_label_ptrs"]:
            tl_rows["any"] += 1
    out["target_label_pointers_(pointers,rows)"] = {k: (tl[k], tl_rows[k]) for k in tl} | {"any_rows": tl_rows["any"]}
    out["label_only_slots_(slots,rows)"] = (sum(len(label_only.get(o["row"], ())) for o in rows),
                                            sum(1 for o in rows if label_only.get(o["row"])))
    # slots
    S = collections.Counter(); SR = collections.Counter()
    for o in rows:
        for k, v in o["slots"].items():
            S[k] += v
            SR[k] += v > 0
    nslot = sum(o["n_slots"] for o in rows)
    out["slots"] = {"occurrences": nslot, "rows_with_any_slot": sum(o["n_slots"] > 0 for o in rows),
                    **{f"{k}_(occ,rows)": (S[k], SR[k]) for k in S},
                    **{f"{k}_occ_frac": frac(S[k], nslot) for k in S}}
    # identical slot text between distinct premises of one row
    coll_rows, coll_pairs = 0, 0
    for o in rows:
        ds = sorted(set(deps[o["row"]][0]))
        c = collections.Counter(shard_txt[nid[d]] for d in ds if d in nid)
        p = sum(v * (v - 1) // 2 for v in c.values() if v > 1)
        coll_pairs += p
        coll_rows += p > 0
    out["slots"]["identical_text_pairs"] = coll_pairs
    out["slots"]["rows_with_identical_slot_texts"] = coll_rows
    # target
    out["target"] = {"starts_with_own_name": sum(o["t_starts_own_name"] for o in rows),
                     "starts_with_keyword": sum(o["t_kw"] for o in rows),
                     "value_text_in_target_(c4pass)": sum(bool(o["t_value_text"]) for o in rows),
                     "value_text_classes": dict(collections.Counter(c for o in rows for c in o["t_value_text"])),
                     "omits_explicit_binder": sum(o["t_expl"] for o in rows),
                     "omits_named_binder": sum(o["t_named"] for o in rows),
                     "omits_instance_binder": sum(o["t_inst"] for o in rows),
                     "proof_only_fieldnotation_rows": sum(o["proof_only_fieldnotation"] for o in rows),
                     "proof_only_fieldnotation_emptybase_rows": sum(o["proof_only_fieldnotation_emptybase"] for o in rows)}
    # BASE
    out["base"] = {"gold_slots": dist([o["n_slots"] for o in rows]),
                   "gold_slots_distinct": dist([o["n_slots_distinct"] for o in rows]),
                   "slots_pointed": dist([o["n_slots_pointed"] for o in rows]),
                   "fp0_consts_outside_base": dist([o["n_fp0_consts_outside_base"] for o in rows])}
    return out


pairs = [l.rstrip("\n").split("\t") for l in list(open(OUT / "pairs.tsv"))[1:]]
ALL = [int(p[0]) for p in pairs]
st_of = {int(p[0]): p[4] for p in pairs}
OK = [r for r in ALL if st_of[r] == "ok"]
TEXT = [r for r in ALL if st_of[r] in ("ok", "refused")]
res["populations"] = {"ALL": len(ALL), "OK": len(OK), "TEXT": len(TEXT),
                      "not_written": sum(1 for r in ALL if st_of[r] == "not_written")}
res["v5c"] = {"ALL": v5c_block(ALL), "OK": v5c_block(OK)}
log("v5c blocks done")
# distinct premises cited by OK rows, and how many share their slot text with another distinct premise
cited = collections.Counter()
for r in OK:
    for d in deps[r][0]:
        cited[d] += 1
by_text = collections.defaultdict(set)
for d in cited:
    if d in nid:
        by_text[shard_txt[nid[d]]].add(d)
shared = {d for t, ds in by_text.items() if len(ds) > 1 for d in ds}
res["v5c"]["slot_text_shared_by_distinct_premises_OK"] = {
    "distinct_premises": len(cited), "sharing_text": len(shared), "frac": frac(len(shared), len(cited)),
    "occurrences": sum(cited.values()), "occurrences_sharing": sum(cited[d] for d in shared),
    "occ_frac": frac(sum(cited[d] for d in shared), sum(cited.values())),
    "largest_groups": sorted(([t[:120], len(ds), sorted(ds)[:8]] for t, ds in by_text.items() if len(ds) > 1),
                             key=lambda x: -x[1])[:15]}
del shard_txt
del v5c

# ---------------------------------------------------------------- v5d-ml
v5d = {}
for l in open(OUT / "v5d_rows.jsonl", encoding="utf-8"):
    o = json.loads(l)
    v5d[o["v5c_row"]] = o
log("v5d rows", len(v5d))


def v5d_block(pop):
    rows = [v5d[r] for r in pop]
    n = len(rows)
    out = {"rows": n, "status": dict(collections.Counter(o["status"] for o in rows)),
           "stmt_status": dict(collections.Counter(o.get("stmt_status") for o in rows)),
           "stmt_level": dict(collections.Counter(o.get("stmt_level") for o in rows))}
    out["comments"] = {
        "rows_stmt_has_comment": sum(bool(o.get("c_stmt_has_comment")) for o in rows),
        "rows_stmt_audit_lexer": sum(bool(o.get("c_stmt_audit")) for o in rows),
        "rows_proof_has_comment": sum(bool(o.get("c_prf_has_comment")) for o in rows),
        "rows_proof_audit_lexer": sum(bool(o.get("c_prf_audit")) for o in rows),
        "src_comments_in_proof_regions": sum(o.get("src_comments", 0) for o in rows),
        "rows_with_src_comments": sum(o.get("src_comments", 0) > 0 for o in rows),
        "src_comments_with_a_surviving_char": sum(o.get("src_comments_leaked", 0) for o in rows),
        "depth1_signatures_with_comment": sum(o["sig"]["comment"] for o in rows)}
    pk = collections.Counter(); pk_rows = collections.Counter()
    sk = collections.Counter(); prov = collections.Counter()
    cd = collections.Counter(); cd_rows = collections.Counter()
    for o in rows:
        for k, v in (o.get("proof_ref_kinds") or {}).items():
            pk[k] += v; pk_rows[k] += 1
        for k, v in (o.get("stmt_ref_kinds") or {}).items():
            sk[k] += v
        for k, v in (o.get("proof_occ_prov") or {}).items():
            prov[k] += v
        for k, v in (o.get("cls_denoting") or {}).items():
            cd[k] += v; cd_rows[k] += 1
    out["references"] = {
        "proof_by_view_kind_(refs,rows)": {k: (pk[k], pk_rows[k]) for k in pk},
        "statement_by_view_kind": dict(sk),
        "proof_occ_by_(prov|original)": dict(prov),
        "denoting_proof_refs_textual_census_(refs,rows)": {k: (v, cd_rows[k]) for k, v in cd.most_common()},
        "denoting_on_linestart_field_label_(refs,rows)": (sum(o.get("denoting_on_linestart_field_label", 0) for o in rows),
                                                         sum(o.get("denoting_on_linestart_field_label", 0) > 0 for o in rows)),
        "pattern_rfl_tokens_(tokens,rows)": (sum(o.get("n_pattern_rfl_tokens", 0) for o in rows),
                                             sum(o.get("n_pattern_rfl_tokens", 0) > 0 for o in rows)),
        "pattern_rfl_tokens_with_a_reference": sum(o.get("n_pattern_rfl_with_ref", 0) for o in rows),
        "case_alternative_spans": sum(o.get("n_case_alt_spans", 0) for o in rows)}
    S = collections.Counter(); SR = collections.Counter(); roles = collections.Counter(); forms = collections.Counter()
    for o in rows:
        g = o["sig"]
        for k in ("n", "missing", "comment", "hyp", "colon", "concept", "chars", "collapsed_pairs"):
            S[k] += g[k]; SR[k] += g[k] > 0
        roles.update(g["roles"]); forms.update(g["forms"])
    out["depth1"] = {"occurrences": S["n"], "rows_with_any": SR["n"],
                     "missing_signature_(occ,rows)": (S["missing"], SR["missing"]),
                     "signature_with_comment": S["comment"], "hyp_regex_(occ,frac)": (S["hyp"], frac(S["hyp"], S["n"])),
                     "colon_first_(occ,frac)": (S["colon"], frac(S["colon"], S["n"])),
                     "concept_roles_(occ,rows)": (S["concept"], SR["concept"]),
                     "identical_signature_pairs_(pairs,rows)": (S["collapsed_pairs"], SR["collapsed_pairs"]),
                     "mean_signature_chars": round(S["chars"] / max(1, S["n"] - S["missing"]), 1),
                     "roles": dict(roles.most_common()), "forms": dict(forms.most_common(20))}
    out["base"] = {"depth1": dist([o["sig"]["n"] for o in rows]),
                   "kernel_references": dist([o["n_kernel_refs"] for o in rows]),
                   "kernel_premises": dist([o["n_kernel_premises"] for o in rows])}
    via = collections.Counter()
    for o in rows:
        for nm, v in o["depth1"].items():
            via["|".join(v)] += 1
    out["depth1_reached_via"] = dict(via.most_common(20))
    return out


res["v5d"] = {"ALL": v5d_block(ALL), "OK": v5d_block(OK), "TEXT": v5d_block(TEXT)}
log("v5d blocks done")

# ---------------------------------------------------------------- BASE overlap, by name
n_parent = array.array("i", [0]); n_isnum = bytearray(b"\0"); n_part = [""]
for l in open(REL / "names.jsonl", encoding="utf-8"):
    p, k, x = json.loads(l)[:3]
    n_parent.append(p); n_isnum.append(1 if k == "n" else 0); n_part.append(sys.intern(x) if isinstance(x, str) else x)


def parts(i):
    out = []
    while i:
        out.append(("n" if n_isnum[i] else "s", n_part[i])); i = n_parent[i]
    return tuple(reversed(out))


c_name = array.array("i"); c_role = []
for l in open(REL / "constants.jsonl", encoding="utf-8"):
    c = json.loads(l)
    c_name.append(c["name"]); c_role.append(sys.intern(R.Database.role(c)))
_disp = {}


def cdisplay(c):
    s = _disp.get(c)
    if s is None:
        s = _disp[c] = R.display_parts(R.user_parts(parts(c_name[c])))
    return s


log("names/constants for kernel references")
all_names = {}
for c in range(len(c_name)):
    all_names.setdefault(cdisplay(c), c)
log("display names", len(all_names))
ov = collections.Counter()
v5c_only_cls = collections.Counter(); v5d_only_cls = collections.Counter()
v5c_only_eg = collections.defaultdict(list); v5d_only_eg = collections.defaultdict(list)
size_pairs = []
import random
rng = random.Random(20261003)
for r in OK:
    o6 = v5d[r]
    A = set(deps[r][0])
    lab = {deps[r][0][j] for j in label_only.get(r, ())}
    B = set(o6["depth1"])
    K = {cdisplay(c): sd for c, sd in zip(o6["kernel_ref_ids"], o6["kernel_ref_sides"])}
    ov["rows"] += 1
    ov["v5c_gold"] += len(A); ov["v5d_depth1"] += len(B); ov["both"] += len(A & B)
    size_pairs.append((len(A), len(B)))
    for x in A - B:
        if x not in all_names:
            c = "not_a_v5d_constant_name"
        elif x in lab:
            c = "v5c_label_only_slot"
        elif x in K:
            c = f"in_v5d_kernel_refs_side{K[x]}_but_not_denoted_in_text"
        else:
            c = "not_in_v5d_kernel_refs"
        v5c_only_cls[c] += 1
        if len(v5c_only_eg[c]) < 40:
            v5c_only_eg[c].append([r, o6["row"], x])
    for x in B - A:
        c = "|".join(o6["depth1"][x])
        v5d_only_cls[c] += 1
        if len(v5d_only_eg[c]) < 40:
            v5d_only_eg[c].append([r, o6["row"], x])
res["base_overlap_OK"] = {
    "rows": ov["rows"], "v5c_gold_total": ov["v5c_gold"], "v5d_depth1_total": ov["v5d_depth1"], "in_both": ov["both"],
    "rows_v5c_bigger": sum(a > b for a, b in size_pairs), "rows_equal": sum(a == b for a, b in size_pairs),
    "rows_v5d_bigger": sum(a < b for a, b in size_pairs),
    "rows_same_set": None,
    "v5c_only_by_reason": dict(v5c_only_cls.most_common()), "v5d_only_by_how_reached": dict(v5d_only_cls.most_common(30)),
    "v5c_only_examples": {k: v[:20] for k, v in v5c_only_eg.items()},
    "v5d_only_examples": {k: v[:20] for k, v in v5d_only_eg.items()}}
same = 0
for r in OK:
    if set(deps[r][0]) == set(v5d[r]["depth1"]):
        same += 1
res["base_overlap_OK"]["rows_same_set"] = same

# ---------------------------------------------------------------- gold form against the universe (v5d-ml)
S = pickle.load(open(OUT / "v5d_sigs.pkl", "rb"))
pop, sig = S["pop"], S["sig"]
need = set(S["need"])
# gold occurrence-weighted (OK rows) vs distinct gold constants (the view's universe is gold of emitted rows)
occ = collections.Counter()
for r in OK:
    for nm in v5d[r]["depth1"]:
        occ[nm] += 1
name2c = {cdisplay(c): c for c in need}
def rate(items, w=None):
    tot = acc = hyp = col = 0
    for c in items:
        p = pop.get(c)
        if p is None:
            continue
        wt = w(c) if w else 1
        tot += wt
        if p[1]:
            acc += wt; hyp += wt * p[2]; col += wt * p[3]
    return {"n": tot, "accepted": frac(acc, tot), "hyp_regex": frac(hyp, acc), "colon_first": frac(col, acc)}
gold_c = [name2c[nm] for nm in occ if nm in name2c]
by_text = collections.defaultdict(set)
for nm in occ:
    c = name2c.get(nm)
    x = sig.get(c) if c is not None else None
    if x and x[3]:
        by_text[x[4]].add(nm)
shared = {d for t, ds in by_text.items() if len(ds) > 1 for d in ds}
res["v5d_signature_shared_by_distinct_constants_OK"] = {
    "distinct_constants": len(occ), "sharing_text": len(shared), "frac": frac(len(shared), len(occ)),
    "occurrences": sum(occ.values()), "occurrences_sharing": sum(occ[d] for d in shared),
    "occ_frac": frac(sum(occ[d] for d in shared), sum(occ.values())),
    "largest_groups": sorted(([t[:120], len(ds), sorted(ds)[:8]] for t, ds in by_text.items() if len(ds) > 1),
                             key=lambda x: -x[1])[:15]}
res["form_tell_v5d"] = {
    "gold_occurrence_weighted_OK": rate(gold_c, w=lambda c: occ[cdisplay(c)]),
    "distinct_gold_constants_(view_universe_proxy)": rate(gold_c),
    "all_rendered_constants": rate(list(pop)),
    "all_rendered_premise_role": rate([c for c in pop if c_role[c] == "premise"])}
res["elapsed_s"] = round(time.time() - T0, 1)
json.dump(res, open(OUT / "compare.json", "w"), indent=1, ensure_ascii=False)
log("done")
