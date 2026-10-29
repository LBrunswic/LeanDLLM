"""s3 — the accounting join. Streams rows.jsonl, text/rows.jsonl, exclusions.jsonl and s1/s2's projections.

Measures
- per-module theorems = rows + exclusions (re-derived from constants, independent of VALIDATE)
- text-status counts, refusal checks x tags x raw, per Mathlib area
- check records that map to no row (ELAB says 186,833 checks; ok+refused rows are fewer)
- every not_written row classified by MECHANISM, from the declaring command that binds it (decl kind,
  attributes text, name relation to the command's written theorem) and from constant flags
- the crude source grep against theorem-kind decls and checks, per module

Writes out/s3_join.json (counts + examples) and out/not_written.tsv (one line per not_written row).
"""
import collections
import json
import random
import re
import sys
from pathlib import Path

REL = Path("/data/scmd/scratch/v5d/ml-review/release")
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/accounting/out")
THM_KINDS = ("Lean.Parser.Command.theorem", "lemma")


def area(m):
    p = m.split(".")
    return p[1] if len(p) > 1 else m


# ---- constants (target zone) -------------------------------------------------------------------
TC = {}
thm_per_module = collections.Counter()
with open(OUT / "target_consts.jsonl") as fh:
    for line in fh:
        c = json.loads(line)
        TC[c["id"]] = c
        if c["k"] == "thm":
            thm_per_module[c["m"]] += 1
print("target consts", len(TC), file=sys.stderr)

# ---- rows and exclusions ------------------------------------------------------------------------
rows = []          # (const, module, name, flags)
row_of_const = {}
with open(REL / "rows.jsonl", "rb") as fh:
    for k, line in enumerate(fh):
        r = json.loads(line)
        assert r["row"] == k
        rows.append((r["const"], r["module"], r["name"], r["flags"]))
        row_of_const[r["const"]] = k
excl = collections.Counter()
excl_mod = collections.Counter()
excl_by_reason_mod = collections.Counter()
excl_const = {}
with open(REL / "exclusions.jsonl", "rb") as fh:
    for line in fh:
        e = json.loads(line)
        excl[e["reason"]] += 1
        excl_mod[e["module"]] += 1
        excl_by_reason_mod[(e["reason"], area(e["module"]))] += 1
        excl_const[e["const"]] = (e["reason"], e["name"], e["parent"])
rows_mod = collections.Counter(m for _, m, _, _ in rows)
mods = set(thm_per_module) | set(rows_mod) | set(excl_mod)
bad_mods = [m for m in mods if thm_per_module[m] != rows_mod[m] + excl_mod[m]]
print("rows", len(rows), "excl", sum(excl.values()), "bad modules", len(bad_mods), file=sys.stderr)

# ---- text rows ----------------------------------------------------------------------------------
T = []
with open(REL / "text" / "rows.jsonl", "rb") as fh:
    for k, line in enumerate(fh):
        t = json.loads(line)
        assert t["row"] == k and t["c"] == rows[k][0]
        T.append({"status": t["status"], "check": t.get("check"), "raw": t.get("raw"),
                  "tags": t.get("tags"), "stmt": t.get("stmt"), "has_proof": "proof" in t,
                  "row_refs": "row_refs" in t})
status = collections.Counter(t["status"] for t in T)
refused = collections.Counter((t["check"], tuple(t["tags"] or ()), t["raw"]) for t in T if t["status"] == "refused")
refused_check = collections.Counter(t["check"] for t in T if t["status"] == "refused")
ok_check = collections.Counter(t["check"] for t in T if t["status"] == "ok")
by_area = collections.defaultdict(collections.Counter)
mods_of_area = collections.defaultdict(set)
for k, t in enumerate(T):
    a = area(rows[k][1])
    by_area[a][t["status"]] += 1
    by_area[a]["_rows"] += 1
    mods_of_area[a].add(rows[k][1])
    if t["status"] == "refused":
        by_area[a]["refused:" + t["check"]] += 1
refused_by_module = collections.Counter(rows[k][1] for k, t in enumerate(T) if t["status"] == "refused")
nw_by_module = collections.Counter(rows[k][1] for k, t in enumerate(T) if t["status"] == "not_written")
ef_rows = [(k, rows[k][2], rows[k][1]) for k, t in enumerate(T) if t["status"] == "elab_failed"]

# ---- checks vs rows ------------------------------------------------------------------------------
checks = {}
check_dupes = []
check_not_row = []
with open(OUT / "checks.jsonl") as fh:
    for line in fh:
        k = json.loads(line)
        c = k["c"]
        if c in checks:
            check_dupes.append(k)
        checks[c] = k
        if c not in row_of_const:
            info = TC.get(c, {})
            check_not_row.append({"const": c, "module": k["m"], "status": k["st"], "name": info.get("n"),
                                  "kind": info.get("k"), "excluded": excl_const.get(c),
                                  "const_module": info.get("m")})
# a check whose const IS a row, but the row's text status is not ok/refused
check_row_mismatch = []
for c, k in checks.items():
    if c in row_of_const:
        t = T[row_of_const[c]]
        if t["status"] not in ("ok", "refused"):
            check_row_mismatch.append({"const": c, "row": row_of_const[c], "status": t["status"],
                                       "module": k["m"], "row_module": rows[row_of_const[c]][1]})

# ---- decls ----------------------------------------------------------------------------------------
decls = []
decls_of_const = collections.defaultdict(list)
thm_decls_per_module = collections.Counter()
with open(OUT / "decls.jsonl") as fh:
    for line in fh:
        d = json.loads(line)
        i = len(decls)
        decls.append(d)
        for c in d["consts"]:
            decls_of_const[c].append(i)
        if d["kind"] in THM_KINDS:
            thm_decls_per_module[d["m"]] += 1


def bare(declid):
    if declid is None:
        return None
    w = declid.split(".{")[0]
    return w.split(".")[-1].replace("«", "").replace("»", "")


def last(name):
    return name.split(".")[-1]


ATTR_KEYS = ["to_additive", "to_dual", "simps", "reassoc", "elementwise", "mk_iff", "ext", "congr",
             "higher_order", "to_app", "inherit_doc", "deprecated", "norm_cast", "simp"]


def attr_class(attrs):
    if not attrs:
        return "no_attr"
    found = [a for a in ATTR_KEYS if re.search(r"(?<![\w.])" + re.escape(a) + r"(?![\w])", attrs)]
    # the generating attributes, in a fixed priority
    for a in ("to_additive", "to_dual", "simps", "reassoc", "elementwise", "mk_iff", "ext", "higher_order", "to_app"):
        if a in found:
            return a
    return "other_attr"


def classify(k):
    c, m, name, flags = rows[k]
    info = TC.get(c, {})
    ds = [decls[i] for i in decls_of_const.get(c, [])]
    if not ds:
        if info.get("is_projection"):
            return "no_decl/projection", None
        if info.get("is_instance"):
            return "no_decl/instance", None
        return "no_decl/other", None
    # prefer a decl in the row's own module
    ds.sort(key=lambda d: (d["m"] != m,))
    d = ds[0]
    kind = d["kind"]
    sib = [x for x in d["consts"] if x != c]
    written = [x for x in d["consts"] if x in checks]      # the command's checked theorem(s)
    wnames = [TC[x]["n"] for x in written if x in TC]
    if kind in THM_KINDS:
        if bare(d["declId"]) == last(name):
            return "thm_decl/SAME_NAME_AS_WRITTEN", d
        if any(name.startswith(w + ".") for w in wnames):
            return "thm_decl/nested_aux(where/let rec?)", d
        return "thm_decl/attr:" + attr_class(d["attrs"]), d
    short = kind.split(".")[-1]
    if kind == "Lean.Parser.Command.instance":
        if d["declId"] is not None and bare(d["declId"]) == last(name):
            return "instance_decl/named_primary", d
        if d["declId"] is None and len(d["consts"]) == 1:
            return "instance_decl/anon_primary(sole const)", d
        if d["declId"] is None:
            return "instance_decl/anon:" + attr_class(d["attrs"]), d
        return "instance_decl/twin:" + attr_class(d["attrs"]), d
    if kind in ("Batteries.Tactic.Alias.alias", "Batteries.Tactic.Alias.aliasLR"):
        return "alias/" + short, d
    if kind in ("Lean.Parser.Command.structure", "Lean.Parser.Command.inductive",
                "Lean.Parser.Command.classInductive", "Lean.Parser.Command.coinductive"):
        if info.get("is_projection"):
            return f"{short}_decl/projection", d
        return f"{short}_decl/" + attr_class(d["attrs"]), d
    if kind in ("Lean.Parser.Command.definition", "Lean.Parser.Command.abbrev", "Lean.Parser.Command.opaque"):
        return f"{short}_decl/" + attr_class(d["attrs"]), d
    return "other_decl/" + kind, d


nw_class = collections.Counter()
nw_examples = collections.defaultdict(list)
rng = random.Random(20261003)
with open(OUT / "not_written.tsv", "w") as fo:
    fo.write("row\tconst\tname\tmodule\tclass\tdecl_kind\tdeclId\tattrs\tshares_range\tinstance\tprojection\n")
    for k, t in enumerate(T):
        if t["status"] != "not_written":
            continue
        cls, d = classify(k)
        nw_class[cls] += 1
        c, m, name, flags = rows[k]
        info = TC.get(c, {})
        fo.write("\t".join(map(str, [k, c, name, m, cls, d["kind"] if d else "", (d or {}).get("declId"),
                                     ((d or {}).get("attrs") or "").replace("\t", " ").replace("\n", " ")[:120],
                                     flags["shares_range"], flags["instance"], bool(info.get("is_projection"))]))
                 + "\n")
        nw_examples[cls].append((k, name, m, (d or {}).get("declId"), ((d or {}).get("attrs") or "")[:100]))
nw_examples = {c: rng.sample(v, min(8, len(v))) for c, v in nw_examples.items()}

# flags of ok/refused rows vs not_written rows
flag_x_status = collections.Counter()
for k, t in enumerate(T):
    f = rows[k][3]
    flag_x_status[(t["status"], f["shares_range"], f["instance"], f["private"])] += 1

# ---- grep reconciliation ---------------------------------------------------------------------------
G = {}
with open(OUT / "grep.jsonl") as fh:
    for line in fh:
        g = json.loads(line)
        G[g["m"]] = g
checks_per_module = collections.Counter(k["m"] for k in checks.values())
gsum = collections.Counter()
diffs = []
for m, g in G.items():
    gsum["raw_head"] += g["raw_head"]
    if g.get("unelaborated"):
        gsum["raw_head_unelaborated_module"] += g["raw_head"]
        continue
    gsum["nc_head"] += g["nc_head"]
    gsum["nc_any"] += g["nc_any"]
    gsum["thm_decls"] += thm_decls_per_module[m]
    gsum["checks"] += checks_per_module[m]
    diffs.append((g["nc_any"] - thm_decls_per_module[m], g["nc_head"] - thm_decls_per_module[m], m,
                  g["raw_head"], g["nc_head"], g["nc_any"], thm_decls_per_module[m]))
diffs.sort()
nonzero_any = [d for d in diffs if d[0] != 0]
nonzero_head = [d for d in diffs if d[1] != 0]

out = {
    "n_rows": len(rows), "exclusions": dict(excl), "n_target_thm": sum(thm_per_module.values()),
    "modules_theorems_ne_rows_plus_excl": bad_mods[:20], "n_modules_bad": len(bad_mods),
    "n_modules_with_target_thm": len(thm_per_module),
    "exclusions_by_reason_area": {f"{r}|{a}": v for (r, a), v in sorted(excl_by_reason_mod.items())},
    "text_status": dict(status),
    "refused_by_check": dict(refused_check.most_common()),
    "refused_check_tags_raw": [[c, list(t), r, v] for (c, t, r), v in refused.most_common()],
    "ok_by_check": dict(ok_check.most_common()),
    "by_area": {a: dict(v) for a, v in sorted(by_area.items(), key=lambda x: -x[1]["_rows"])},
    "n_modules_by_area": {a: len(v) for a, v in mods_of_area.items()},
    "refused_top_modules": refused_by_module.most_common(30),
    "not_written_top_modules": nw_by_module.most_common(30),
    "elab_failed_rows": ef_rows,
    "n_checks": len(checks), "check_dupes": check_dupes, "check_not_row": check_not_row,
    "check_row_mismatch": check_row_mismatch[:50], "n_check_row_mismatch": len(check_row_mismatch),
    "not_written_classes": dict(nw_class.most_common()),
    "not_written_examples": nw_examples,
    "flag_x_status": [[s, sr, i, p, v] for (s, sr, i, p), v in sorted(flag_x_status.items(), key=str)],
    "grep_sums": dict(gsum),
    "grep_modules_any_ne_thmdecls": len(nonzero_any), "grep_modules_head_ne_thmdecls": len(nonzero_head),
    "grep_any_diff_extremes": nonzero_any[:15] + nonzero_any[-15:],
    "grep_head_diff_hist": dict(collections.Counter(d[1] for d in diffs)),
    "grep_any_diff_hist": dict(collections.Counter(d[0] for d in diffs)),
}
(OUT / "s3_join.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
for k in ("n_rows", "exclusions", "n_target_thm", "n_modules_bad", "text_status", "refused_by_check",
          "n_checks", "check_dupes", "check_not_row", "n_check_row_mismatch", "not_written_classes",
          "grep_sums", "grep_modules_any_ne_thmdecls", "grep_modules_head_ne_thmdecls"):
    print(k, json.dumps(out[k], ensure_ascii=False)[:3000])
