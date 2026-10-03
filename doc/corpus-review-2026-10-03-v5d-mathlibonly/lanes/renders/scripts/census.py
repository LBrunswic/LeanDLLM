"""Pass 1 over text/renders.jsonl (streamed): status x level per form, ladder failure patterns,
length distributions, text-noise metrics, span-kind counts, local-name canonicality, and seeded
reservoir samples per (form, status) and per (form, level).

Writes out/census.json, out/render_index.tsv, out/samples_status.jsonl, out/samples_level.jsonl.
"""
import collections
import json
import random
import re
import sys

sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/lanes/renders/scripts")
from lib import ACCEPTED, OUT, metrics, pct, renders, rss_mb  # noqa: E402

CANON = re.compile(r"^[xh][₀₁₂₃₄₅₆₇₈₉]+$")
SUB = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
K = 25  # reservoir size per stratum

rng = random.Random(20261003)
res_status = collections.defaultdict(list)
seen_status = collections.Counter()
res_level = collections.defaultdict(list)
seen_level = collections.Counter()


def reservoir(store, seen, key, rec):
    seen[key] += 1
    n = seen[key]
    if len(store[key]) < K:
        store[key].append(rec)
    else:
        j = rng.randrange(n)
        if j < K:
            store[key][j] = rec


st = collections.Counter()           # (form, level, status)
tries_pat = collections.Counter()    # (form, final level, pattern of failed rungs)
lower_fail = collections.Counter()   # (form, failed status at a lower rung)
lens = collections.defaultdict(list)  # (form, level) -> lengths (accepted only)
noise = collections.defaultdict(collections.Counter)   # (form, level) -> metric -> renders with >0
noise_sum = collections.defaultdict(collections.Counter)  # (form, level) -> metric -> total count
span_kinds = collections.Counter()
zero_const_spans = collections.Counter()  # (form, status-accepted?) renders with no constant span
nonempty = collections.Counter()
local_bad = []
local_stats = collections.Counter()
scmdb_prefix = collections.Counter()
scmdb_examples = []
order_viol = collections.Counter()
order_examples = []
reuse = collections.Counter()
err_heads = collections.defaultdict(collections.Counter)
n = 0
idx = open(OUT / "render_index.tsv", "w")
cols = ["c", "form", "level", "status", "n", "nspans", "nconst", "univ", "sortmax", "named", "at",
        "scmdb", "arrows", "maxrun", "coefun", "nothead", "funtyped", "lines", "tries"]
idx.write("\t".join(cols) + "\n")
for r in renders():
    n += 1
    form, lvl, s = r["form"], r["level"], r["status"]
    st[(form, lvl, s)] += 1
    tries = r.get("tries") or []
    pat = ",".join(f"{t[0]}:{t[1]}" for t in tries)
    acc = s in ACCEPTED
    # which rungs failed before the stored one
    fails = [t[1] for t in tries if t[1] not in ACCEPTED]
    for f in fails:
        lower_fail[(form, f)] += 1
    if acc:
        tries_pat[(form, lvl, "+".join(sorted(set(fails))) or "-")] += 1
    text = r.get("text") or ""
    if text:
        nonempty[form] += 1
    m = metrics(text) if text else {k: 0 for k in ("univ", "sortmax", "named", "at", "scmdb", "arrows",
                                                   "maxrun", "coefun", "nothead", "funtyped", "lines")}
    spans = r.get("spans") or []
    nconst = sum(1 for sp in spans if sp[3] is not None)
    for sp in spans:
        span_kinds[(form, sp[2], sp[3] is not None)] += 1
    if acc:
        lens[(form, lvl)].append(len(text))
        lens[(form, "all")].append(len(text))
        for k, v in m.items():
            if k in ("lines",):
                continue
            if v:
                noise[(form, lvl)][k] += 1
                noise_sum[(form, lvl)][k] += v
        noise[(form, lvl)]["_n"] += 1
        if nconst == 0:
            zero_const_spans[(form, lvl)] += 1
        # locals: canonical names, first-occurrence order, reuse of a name by distinct locals
        locs = sorted(r.get("locals") or [], key=lambda x: (x[0], x[1]))
        name_of = {}
        firsts = []
        for a, b, li, nm, isp in locs:
            parts = [p for _, p in nm]
            s_nm = ".".join(str(p) for p in parts)
            local_stats["spans"] += 1
            if CANON.match(s_nm):
                local_stats["canonical"] += 1
            elif "_scmdb" in s_nm:
                local_stats["scmdb"] += 1
                scmdb_prefix[re.sub(r"_scmdb\d+$", "", s_nm)] += 1
            else:
                local_stats["other"] += 1
                if len(local_bad) < 50:
                    local_bad.append((r["c"], form, s_nm))
            if li not in name_of:
                name_of[li] = s_nm
                firsts.append(s_nm)
        # reuse: two distinct locals printed with one name (shadowing in the text)
        cnt = collections.Counter(name_of.values())
        if any(v > 1 for v in cnt.values()):
            reuse[form] += 1
        # canonical numbering in reading order (first occurrence), per class x/h
        ok = True
        for cls in ("x", "h"):
            seq = [int(nm[1:].translate(SUB)) for nm in firsts if CANON.match(nm) and nm[0] == cls]
            ded = []
            for v in seq:
                if v not in ded:
                    ded.append(v)
            if ded != sorted(ded):
                ok = False
        if not ok:
            order_viol[form] += 1
            if len(order_examples) < 30:
                order_examples.append((r["c"], form, lvl, firsts[:12], text[:300]))
        if m["scmdb"] and len(scmdb_examples) < 40:
            scmdb_examples.append((r["c"], form, lvl, s, text[:400]))
    else:
        e = (r.get("err") or "")[:60]
        err_heads[(form, s)][re.sub(r"\d+", "N", e)] += 1
    rec = {"c": r["c"], "form": form, "level": lvl, "status": s, "n": len(text), "err": (r.get("err") or "")[:600],
           "tries": tries, "text": text[:4000], "nspans": len(spans), "nconst": nconst}
    reservoir(res_status, seen_status, f"{form}|{s}", rec)
    if acc:
        reservoir(res_level, seen_level, f"{form}|L{lvl}", rec)
    idx.write("\t".join(str(x) for x in [r["c"], form, lvl, s, len(text), len(spans), nconst, m["univ"],
                                         m["sortmax"], m["named"], m["at"], m["scmdb"], m["arrows"],
                                         m["maxrun"], m["coefun"], m["nothead"], m["funtyped"], m["lines"],
                                         pat]) + "\n")
idx.close()

out = {
    "n_renders": n,
    "status_level": {f"{f}|L{l}|{s}": v for (f, l, s), v in sorted(st.items())},
    "accepted_by_failed_rungs": {f"{f}|L{l}|{p}": v for (f, l, p), v in sorted(tries_pat.items())},
    "lower_rung_failures": {f"{f}|{s}": v for (f, s), v in sorted(lower_fail.items())},
    "lengths": {f"{f}|{l}": pct(v) for (f, l), v in sorted(lens.items(), key=lambda x: (x[0][0], str(x[0][1])))},
    "noise_renders_with": {f"{f}|L{l}": dict(v) for (f, l), v in sorted(noise.items())},
    "noise_total_count": {f"{f}|L{l}": dict(v) for (f, l), v in sorted(noise_sum.items())},
    "span_kinds": {f"{f}|{k}|{'const' if c else 'null'}": v for (f, k, c), v in sorted(span_kinds.items())},
    "accepted_with_zero_const_spans": {f"{f}|L{l}": v for (f, l), v in sorted(zero_const_spans.items())},
    "nonempty_text": dict(nonempty),
    "locals": dict(local_stats),
    "locals_other_examples": local_bad,
    "scmdb_prefixes": scmdb_prefix.most_common(40),
    "scmdb_examples": scmdb_examples,
    "local_name_reused_by_distinct_locals": dict(reuse),
    "canonical_order_violations": dict(order_viol),
    "canonical_order_examples": order_examples,
    "refusal_err_heads": {f"{f}|{s}": v.most_common(15) for (f, s), v in err_heads.items()},
    "peak_rss_mb": rss_mb(),
}
json.dump(out, open(OUT / "census.json", "w"), ensure_ascii=False, indent=1)
with open(OUT / "samples_status.jsonl", "w") as fh:
    for k in sorted(res_status):
        for rec in res_status[k]:
            fh.write(json.dumps({"stratum": k, **rec}, ensure_ascii=False) + "\n")
with open(OUT / "samples_level.jsonl", "w") as fh:
    for k in sorted(res_level):
        for rec in res_level[k]:
            fh.write(json.dumps({"stratum": k, **rec}, ensure_ascii=False) + "\n")
print("renders", n, "peak MB", rss_mb())
