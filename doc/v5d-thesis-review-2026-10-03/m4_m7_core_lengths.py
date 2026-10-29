"""M4 + M7 (q3-thesis, 2026-10-03), over all served (ok) rows of v5d-mathlibonly.

M4 — how far a declared core, or notation kept as syntax, would carry identity:
  - constant occurrences in the statement's kernel term (references side 1 or 3) and in the proof term
    (side 2 or 3): the share covered by the N most frequent constants, N = 25 … 1,000, and by package;
  - in statements whose stored print is the L0 print and reads back as the same term: the print's
    constant spans by kind, `head` (a name) against `notation` (`ℝ`, `+`, `∑`).
M7 — how long the target and the defining equations are:
  - the target as a term view (rows.jsonl sizes.statement_nodes: one token per distinct node) and as
    a hybrid view (the L0 print with index tokens, as q2-ladder/view_growth.py counts it, where it
    reads back; else the term view): shares over Lt = 128 and 256;
  - the equation lemmas (eq_<n>, eq_def, eq_unfold) of the definitions served proofs unfold
    (unfold_census_v2.py's 2,752): their types as term views, against Lp = 80.
"""
import json, re, statistics
from array import array
from collections import Counter
import numpy as np

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/q3-thesis"
FAITHFUL = {"exact", "alpha", "alpha_norm", "alpha_univ", "alpha_aux"}
REFK = {"head", "head_abbrev", "notation"}
WORD = re.compile(r"\w+|[^\w\s]")
EQ = re.compile(r"eq_\d+|eq_def|eq_unfold")

parent, part = array("q", [0]), [""]
for line in open(f"{REL}/names.jsonl"):
    p, k, s = json.loads(line)[:3]
    parent.append(p); part.append(str(s))
pkg, name_of, internal, is_eq, type_root = [], array("q"), bytearray(), bytearray(), array("q")
roff = array("q", [0]); rflat = array("q")
for line in open(f"{REL}/constants.jsonl"):
    o = json.loads(line)
    pkg.append(o.get("package") or "?"); name_of.append(o["name"]); type_root.append(o["type"])
    internal.append(1 if o["is_internal"] else 0); is_eq.append(1 if EQ.fullmatch(part[o["name"]]) else 0)
    rflat.extend(o["refs"]); roff.append(len(rflat))
N = len(name_of)

ok = {}
for line in open(f"{REL}/text/rows.jsonl"):
    t = json.loads(line)
    if t["status"] == "ok":
        ok[t["row"]] = t["c"]
okc = set(ok.values())

stmt_occ, proof_occ = Counter(), Counter()
stmt_nodes = {}
for line in open(f"{REL}/rows.jsonl"):
    r = json.loads(line)
    if r["row"] not in ok:
        continue
    stmt_nodes[r["const"]] = r["sizes"]["statement_nodes"]
    for cid, rl, side in r["references"]:
        if side in (1, 3):
            stmt_occ[cid] += 1
        if side in (2, 3):
            proof_occ[cid] += 1
def coverage(cnt):
    tot = sum(cnt.values()); vals = [v for _, v in cnt.most_common()]
    out = {}
    for n in (25, 50, 100, 250, 500, 1000):
        out[n] = round(sum(vals[:n]) / tot, 4)
    by_pkg = Counter()
    for c, v in cnt.items():
        by_pkg[pkg[c]] += v
    return {"occurrences": tot, "distinct": len(cnt), "top_n_share": out,
            "by_package": {k: round(v / tot, 4) for k, v in by_pkg.most_common(6)}}

span_kinds = Counter(); hybrid = {}
def print_tokens(r):
    text = r["text"]; cover = bytearray(len(text)); n_ref = 0
    for s, e, kind, cid, _ in r["spans"]:
        if kind in REFK and cid is not None and not any(cover[s:e]):
            n_ref += 1; cover[s:e] = b"\x01" * (e - s)
    n_loc = 0
    for s, e, *_ in r["locals"]:
        if not any(cover[s:e]):
            n_loc += 1; cover[s:e] = b"\x01" * (e - s)
    rest = "".join(ch if not cover[i] else " " for i, ch in enumerate(text))
    return n_ref + n_loc + len(WORD.findall(rest))
for line in open(f"{REL}/text/renders.jsonl"):
    if '"form":"stmt"' not in line:
        continue
    r = json.loads(line)
    if r["c"] not in okc or r["level"] != 0 or r["status"] not in FAITHFUL:
        continue
    for s, e, kind, cid, _ in r["spans"]:
        if kind in REFK and cid is not None:
            span_kinds["head" if kind != "notation" else "notation"] += 1
    hybrid[r["c"]] = print_tokens(r)

term = [stmt_nodes[c] for c in okc if c in stmt_nodes]
hyb = [hybrid.get(c, stmt_nodes[c]) for c in okc if c in stmt_nodes]
def lens(xs):
    xs2 = sorted(xs); n = len(xs2)
    return {"median": xs2[n // 2], "p90": xs2[int(.9 * n)], "p99": xs2[int(.99 * n)], "max": xs2[-1],
            "share_over_128": round(sum(1 for x in xs2 if x > 128) / n, 4),
            "share_over_256": round(sum(1 for x in xs2 if x > 256) / n, 4)}

# equation lemmas the served proofs use (the same walk as unfold_census_v2.py)
aux_memo = {}
def aux_eqs(c):
    if c in aux_memo:
        return aux_memo[c]
    found = set(); aux_memo[c] = found
    for a in rflat[roff[c]:roff[c + 1]]:
        if is_eq[a]:
            found.add(a)
        elif internal[a] and a != c:
            found |= aux_eqs(a)
    aux_memo[c] = found
    return found
used = set()
for c in okc:
    for a in rflat[roff[c]:roff[c + 1]]:
        if is_eq[a]:
            used.add(a)
        elif internal[a]:
            used |= aux_eqs(a)
TAG = np.memmap(f"{REL}/dag/tag.u8", dtype=np.uint8, mode="r")
F = [np.memmap(f"{REL}/dag/f{k}.i64", dtype="<i8", mode="r") for k in range(5)]
KIDF = {3: (0, 1), 4: (2, 3), 5: (2, 3), 6: (1, 2, 3), 9: (1,), 10: (2,)}
def distinct_nodes(root):
    seen, st = set(), [root]
    while st:
        v = st.pop()
        if v in seen:
            continue
        seen.add(v)
        ks = KIDF.get(int(TAG[v]))
        if ks:
            st.extend(int(F[k][v]) for k in ks)
    return len(seen)
eqlen = sorted(distinct_nodes(type_root[e]) for e in used)
n = len(eqlen)
out = {
    "M4_statement_kernel_occurrences": coverage(stmt_occ),
    "M4_proof_kernel_occurrences": coverage(proof_occ),
    "M4_L0_print_spans_by_kind": {k: [v, round(v / sum(span_kinds.values()), 4)] for k, v in span_kinds.items()},
    "M7_target_term_view_tokens": lens(term),
    "M7_target_hybrid_view_tokens": lens(hyb),
    "M7_equation_lemmas_used": {"lemmas": n, "median": eqlen[n // 2], "p90": eqlen[int(.9 * n)],
                                "p99": eqlen[int(.99 * n)], "max": eqlen[-1],
                                "share_over_80": round(sum(1 for x in eqlen if x > 80) / n, 4),
                                "share_over_128": round(sum(1 for x in eqlen if x > 128) / n, 4)},
}
json.dump(out, open(f"{OUT}/m4_m7_core_lengths.json", "w"), indent=1)
for k, v in out.items():
    print(f"{k}: {v}")
