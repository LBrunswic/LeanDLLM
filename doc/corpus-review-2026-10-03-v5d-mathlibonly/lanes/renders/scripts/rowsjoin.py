"""Join the render layer with the rows (streamed, in lockstep: text/rows.jsonl is aligned with rows.jsonl).

Per text row with a statement render:
- the served statement's level/status/noise, row-weighted (what a model trains on);
- span constants vs the row's kernel `references`: spans naming a constant that is no reference of
  the row (and of which role), spans naming an INTERNAL constant (and whether it carries the target's
  own name), statement-side references with no span (hidden), by role;
- every referenced constant's render (stmt before sig, as `Database.render` picks): refused or
  missing text, level and noise, weighted by citation and split by role.
"""
import collections
import json
import random
import sys
from array import array

sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/lanes/renders/scripts")
from lib import ACCEPTED, OUT, REL, Names, constproj, jsonl, renders, rss_mb, text_rows  # noqa: E402

N = Names()
C = constproj()
NAME, INTERNAL, ROLE = C["name"], C["is_internal"], C["role"]
rng = random.Random(20261003)

# render index: (c, form) -> (level, status, n, noisy)
RI = {}
with open(OUT / "render_index2.tsv") as fh:
    hdr = fh.readline().rstrip("\n").split("\t")
    for line in fh:
        v = line.rstrip("\n").split("\t")
        d = dict(zip(hdr, v))
        noisy = any(int(d[k]) for k in ("nothead", "auxname", "internal_spans", "scmdb", "univ", "named", "at"))
        RI[(int(d["c"]), d["form"])] = (int(d["level"]), d["status"], int(d["n"]), noisy)
# stmt span constants
SP = {}
for r in renders():
    if r["form"] != "stmt" and r["form"] != "sig":
        continue
    cs = sorted({sp[3] for sp in r["spans"] if sp[3] is not None})
    SP[(r["c"], r["form"])] = array("i", cs)
print("loaded", len(RI), len(SP), "rss", rss_mb(), flush=True)


def best(c):
    for f in ("stmt", "sig"):
        if (c, f) in RI:
            return f, RI[(c, f)]
    return None, None


served = collections.Counter()            # (row status, level, status) for the row's statement render
served_noisy = collections.Counter()
extra_role = collections.Counter()        # span constant that is no reference of the row, by role
extra_rows = 0
extra_ex = []
extra_internal_rows = 0
own_name_rows = 0
own_name_ex = []
hidden_ref_role = collections.Counter()   # statement-side references with no span, by role
rows_hidden_noninst = 0
n_ok = 0
ref_render = collections.defaultdict(collections.Counter)   # role -> outcome -> citations
ref_rows_bad = collections.Counter()      # role -> ok rows with >=1 referenced constant whose render has no text
ref_rows_bad_any = 0
ref_bad_consts = collections.defaultdict(collections.Counter)
ref_level = collections.defaultdict(collections.Counter)    # role -> level -> citations
ref_noisy = collections.Counter()
ref_total = collections.Counter()
norender = collections.Counter()
for t, row in zip(text_rows(), jsonl(REL / "rows.jsonl")):
    assert t["row"] is not None and t["c"] == row["const"]
    c = t["c"]
    form = t.get("stmt")
    if form:
        lv = RI.get((c, form))
        if lv:
            served[(t["status"], form, lv[0], lv[1])] += 1
            if lv[3]:
                served_noisy[(t["status"], form)] += 1
    if t["status"] != "ok":
        continue
    n_ok += 1
    refs = row["references"]
    R = {x for x, _, _ in refs}
    R1 = {x for x, _, side in refs if side in (1, 3)}
    S = set(SP.get((c, "stmt"), ()))
    S.discard(c)
    extra = [x for x in S if x not in R]
    ext_nonint = [x for x in extra if not INTERNAL[x]]
    if ext_nonint:
        extra_rows += 1
        for x in ext_nonint:
            extra_role[ROLE[x]] += 1
        if len(extra_ex) < 25 and rng.random() < 0.05:
            extra_ex.append((t["row"], N.user_joined(NAME[c]), [N.user_joined(NAME[x]) for x in ext_nonint][:6]))
    ints = [x for x in S if INTERNAL[x]]
    if ints:
        extra_internal_rows += 1
        own = N.user_joined(NAME[c])
        if any(N.user_joined(NAME[x]).startswith(own + ".") for x in ints):
            own_name_rows += 1
            if len(own_name_ex) < 20:
                own_name_ex.append((t["row"], own, [N.user_joined(NAME[x]) for x in ints][:4]))
    hid = [x for x in R1 if x not in S]
    hn = 0
    for x in hid:
        hidden_ref_role[ROLE[x]] += 1
        if ROLE[x] != "instance":
            hn += 1
    rows_hidden_noninst += hn > 0
    bad_roles = set()
    for x, role, side in refs:
        f, v = best(x)
        ref_total[role] += 1
        if v is None:
            ref_render[role]["no_render_record"] += 1
            bad_roles.add(role)
            norender[N.user_joined(NAME[x])] += 1
            continue
        lvl, st, n, noisy = v
        if st in ACCEPTED:
            ref_render[role][f"{f}:accepted"] += 1
            ref_level[role][lvl] += 1
            if noisy:
                ref_noisy[role] += 1
        else:
            ref_render[role][f"{f}:{st}"] += 1
            bad_roles.add(role)
            ref_bad_consts[role][N.user_joined(NAME[x])] += 1
    for role in bad_roles:
        ref_rows_bad[role] += 1
    ref_rows_bad_any += bool(bad_roles)

out = {
    "n_ok_rows": n_ok,
    "served_statement": {f"{a}|{b}|L{c_}|{d}": v for (a, b, c_, d), v in sorted(served.items())},
    "served_statement_noisy": {f"{a}|{b}": v for (a, b), v in served_noisy.items()},
    "ok_rows_with_span_const_not_in_references": extra_rows,
    "span_const_not_in_references_by_role": dict(extra_role),
    "span_const_not_in_references_examples": extra_ex,
    "ok_rows_with_internal_span_const": extra_internal_rows,
    "ok_rows_whose_statement_names_own_internal_aux": own_name_rows,
    "own_name_examples": own_name_ex,
    "statement_side_refs_without_span_by_role": dict(hidden_ref_role),
    "ok_rows_with_hidden_noninstance_statement_ref": rows_hidden_noninst,
    "ref_render_outcome_by_role": {k: dict(v) for k, v in ref_render.items()},
    "ref_total_by_role": dict(ref_total),
    "ok_rows_with_a_referenced_constant_without_text_by_role": dict(ref_rows_bad),
    "ok_rows_with_a_referenced_constant_without_text_any": ref_rows_bad_any,
    "ref_bad_consts_top": {k: v.most_common(12) for k, v in ref_bad_consts.items()},
    "ref_level_by_role": {k: dict(sorted(v.items())) for k, v in ref_level.items()},
    "ref_noisy_by_role": dict(ref_noisy),
    "no_render_record_top": norender.most_common(10),
    "peak_rss_mb": rss_mb(),
}
json.dump(out, open(OUT / "rowsjoin.json", "w"), ensure_ascii=False, indent=1)
print("ok rows", n_ok, "peak MB", rss_mb())
