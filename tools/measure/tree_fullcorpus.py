"""X-064 M2 on the WHOLE v5e corpus: the maintainer's two rules for a tree representation of proofs.

    python tools/measure/tree_fullcorpus.py \
        --raw /data/scmd/data/x064/full/raw \
        --requests /data/scmd/data/x064/full/req/gold.all.requests.jsonl \
        --rows /home/maxbrain/ssd-scmd/scratch/v5e/ml/release-b5/text/rows.jsonl \
        --out /data/scmd/data/x064/full/summary.json

NOT A GATED MEASUREMENT. Nothing here moves a `config/gates.toml` threshold or edits an `[m]` figure.

- **R2** — gold proof -> tree -> printed text is ACCEPTED by the kernel-mode row check: the oracle's
  `rt_status` on its own canonical print (`scmd-oracle rowcheck` `"mode": "syntax"`, scmd-bench-tree
  `exp/proof-syntax`, `docs/proof-syntax.md`). Accepted is the v5e D10 identity set `exact | alpha |
  alpha_univ` (`ScmdExport/Render.lean`, `acceptedStatus`).
- **R1** — tree -> text -> tree is the identity on parsed gold trees: `rt_syntax_equal`
  (`Syntax.structEq`, i.e. modulo `SourceInfo`).

**v2 (printer fixed, 2026-10-11).** `--v1-raw` names an earlier run's raw directory; every row is then
also compared with its v1 verdict (`v2_vs_v1`: per v1 mechanism, how many rows are fixed and what the
rest fail on; the REGRESSIONS, rows v1 passed and v2 fails; how many prints changed). `--ids-file`
restricts the reduction to the listed request ids (the 989 v1 failures). The oracle's `print_fixes`
(what `ScmdOracle.Print` repaired in each print) and `print_strip` are totalled.

Rows whose gold proof itself is not accepted on first elaboration are reported SEPARATELY and are
neither R1 nor R2 failures; the headline rates are over gold-accepted rows. Input: one directory per
host under `--raw`, one `<module>.jsonl` per module (`scmdb.syntax_shard`): a module record line
(`_module`) followed by the oracle's lines.
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from pathlib import Path

ACCEPTED = {"exact", "alpha", "alpha_univ"}
N_EX = 10


def strip(t):
    """The tree without positions: what `Syntax.structEq` compares."""
    if t is None:
        return None
    k = t[0]
    if k == "node":
        return ("node", t[1], tuple(strip(c) for c in t[4]))
    if k == "atom":
        return ("atom", t[1])
    if k == "ident":
        return ("ident", t[1], t[2])
    return ("missing",)


def first_diff(a, b, parent="<root>"):
    """(diff type, node kind where it happens, detail) of the first pre-order difference. A `null`
    (list) node is named by its nearest non-null ancestor, `null<Kind>`."""
    if a == b:
        return None
    if a[0] != b[0]:
        return ("leaf_type", parent, f"{a[0]} vs {b[0]}")
    if a[0] == "node":
        if a[1] != b[1]:
            return ("kind", parent, f"{a[1]} -> {b[1]}")
        if len(a[2]) != len(b[2]):
            return ("arity", a[1] if a[1] != "null" else f"null<{parent}>", f"{len(a[2])} -> {len(b[2])}")
        for x, y in zip(a[2], b[2]):
            d = first_diff(x, y, parent if a[1] == "null" else a[1])
            if d:
                return d
        return None
    if a[0] == "atom":
        return ("atom", parent, f"{a[1]!r} -> {b[1]!r}")
    if a[0] == "ident":
        return ("ident", parent, f"{a[1:]} -> {b[1:]}")
    return ("missing", parent, "")


def diff_nodes(a, b):
    """The pair of (stripped) subtrees at the first pre-order difference."""
    if a == b:
        return None
    if a[0] == "node" and b[0] == "node" and a[1] == b[1] and len(a[2]) == len(b[2]):
        for x, y in zip(a[2], b[2]):
            d = diff_nodes(x, y)
            if d:
                return d
    return a, b


EMPTY_NULL = ("node", "null", ())


def has_missing(t) -> bool:
    if t is None:
        return False
    if t[0] == "missing":
        return True
    return t[0] == "node" and any(has_missing(c) for c in t[4])


ERR_CLASSES = [
    ("unsolved_goals", r"^unsolved goals"),
    ("function_expected", r"^function expected"),
    ("parse:unexpected", r"^unexpected "),
    ("unknown_identifier", r"^unknown (identifier|constant)"),
    ("unknown_tactic", r"unknown tactic"),
    ("type_mismatch", r"type mismatch"),
    ("app_type_mismatch", r"^application type mismatch"),
    ("no_goals", r"^no goals"),
    ("failed_synth", r"failed to synthesize"),
    ("ambiguous", r"ambiguous"),
    ("invalid_field", r"invalid field"),
    ("motive", r"motive is not type correct"),
    ("rewrite_failed", r"did not find instance of the pattern|rewrite failed|motive is not"),
    ("simp_failed", r"simp made no progress|linarith failed|omega could not|failed"),
    ("timeout", r"heartbeats|maximum recursion"),
    ("fields_missing", r"^fields missing|is not a field of structure"),
    ("missing_cases", r"^missing cases"),
]


def err_class(status: str, detail: str | None) -> str:
    if status != "elab_error":
        return status
    d = (detail or "").strip()
    for name, pat in ERR_CLASSES:
        if re.search(pat, d, re.IGNORECASE):
            return "elab_error:" + name
    return "elab_error:other"


def semicolon_dedent(pr: str) -> bool:
    """Some line of `pr` ends in `;` and the next line is indented less than the column where that
    line's sequence starts (just after its last `by `, `=> `, `(disch := ` or `:= `, else its indent)."""
    lines = pr.split("\n")
    for i, line in enumerate(lines[:-1]):
        if not line.endswith(";"):
            continue
        col = None
        for op in ("by ", "=> ", "(disch := ", ":= "):
            k = line.rfind(op)
            if k >= 0:
                col = max(col or 0, k + len(op))
        if col is None:
            col = len(line) - len(line.lstrip())
        nxt = lines[i + 1]
        if len(nxt) - len(nxt.lstrip()) < col:
            return True
    return False


def mechanism(o) -> str:
    """The cause of an R1 or R2 failure, read off the print (one label per failing row):
    - `print_failed:<why>`: the formatter returned no text;
    - `ident_escape`: the first tree difference is an identifier whose resolved name is unchanged and
      whose raw text gained or lost `«»` (structEq compares the raw text);
    - `trailing_separator_dropped`: the gold tree's tactic/field list ends in an empty separator node
      (`null`, a layout artifact of the source) that the canonical print does not reproduce;
    - `semicolon_linebreak`: the print breaks a line right after a `;` tactic separator (`by t₁;⏎ t₂`,
      `=> t₁;⏎ t₂`, `conv => arg 1;⏎ …`) and puts `t₂` on a new line indented LESS than `t₁`'s
      column, so the re-parse closes the block after `t₁;` and reads `t₂` as something else. Applied
      to failing rows only: a `;⏎` in a print is not by itself a failure (term-mode `letI …;`);
    - `by_cdot_same_line`: `by ·` with the bullet's tactics on the next lines, at a column the bullet
      block does not accept;
    - `struct_ellipsis_after_by`: a structure instance's `..` printed on the line of a field whose
      value is `by …`, so the tactic block swallows it;
    - `where_decl_same_line`: `where helper … := by⏎ tac`, the auxiliary declaration on the `where`
      line and its tactic block indented less than the declaration's own column;
    - `other`."""
    if o.get("printed") is None:
        why = str(o.get("print_why"))
        return "print_failed:antiquotation" if "antiquot" in why else "print_failed:" + why[:80]
    rs = o.get("rt_syntax")
    if rs is not None and o.get("syntax") is not None:
        g, r = strip(o["syntax"]), strip(rs)
        d = first_diff(g, r)
        if d and d[0] == "ident":
            return "ident_escape" if "«" in d[2] else "ident_other"
        nodes = diff_nodes(g, r)
        if nodes and nodes[0][0] == "node" and nodes[0][1] == "null" and nodes[1][0] == "node" \
                and nodes[0][2][-1:] == (EMPTY_NULL,) and nodes[0][2][:-1] == nodes[1][2]:
            return "trailing_separator_dropped"
    pr = o["printed"]
    if re.search(r";\n", pr):
        return "semicolon_linebreak" if semicolon_dedent(pr) else "semicolon_other"
    if re.search(r"\bby ·", pr):
        return "by_cdot_same_line"
    if re.search(r"by [^\n{}]* \.\. \}", pr):
        return "struct_ellipsis_after_by"
    if re.search(r"(^|\n)where \S", pr):
        return "where_decl_same_line"
    return "other"


def row_verdicts(raw: Path, ids: set[str] | None = None) -> dict[str, dict]:
    """id -> {r1, r2, mech, printed} for every gold-accepted row of a run under `raw` (one directory per
    host, one `<module>.jsonl` per module; a file is used only if it is whole; the first file seen wins)."""
    out: dict[str, dict] = {}
    for hd in sorted(p for p in raw.iterdir() if p.is_dir()):
        for f in sorted(hd.glob("*.jsonl")):
            lines = f.read_text(encoding="utf-8").splitlines()
            try:
                if len(lines) != json.loads(lines[0])["n_requests"] + 1:
                    continue
            except (ValueError, KeyError, IndexError):
                continue
            for line in lines[1:]:
                o = json.loads(line)
                if o["id"] in out or (ids is not None and o["id"] not in ids) or o.get("status") not in ACCEPTED:
                    continue
                r1 = o.get("syntax") is not None and o.get("rt_syntax_equal") is True
                r2 = o.get("rt_status") in ACCEPTED
                out[o["id"]] = {"r1": r1, "r2": r2, "mech": None if (r1 and r2) else mechanism(o),
                                "printed": o.get("printed")}
    return out


def cname(o) -> str:
    c = o.get("const")
    return ".".join(str(p[1]) if isinstance(p, list) else str(p) for p in c) if isinstance(c, list) else str(c)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--requests", required=True)
    ap.add_argument("--rows", required=True, help="the release's text/rows.jsonl (all statuses)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--v1-raw", help="an earlier run's raw directory: compare every row with its v1 verdict")
    ap.add_argument("--ids-file", help="reduce only these request ids (one per line)")
    a = ap.parse_args(argv)
    ids = ({l.strip() for l in Path(a.ids_file).read_text().splitlines() if l.strip()}
           if a.ids_file else None)
    v1 = row_verdicts(Path(a.v1_raw), ids) if a.v1_raw else None

    row_status = collections.Counter()
    for line in open(a.rows, encoding="utf-8"):
        row_status[json.loads(line)["status"]] += 1
    want = collections.Counter()
    want_ids = set()
    for line in open(a.requests, encoding="utf-8"):
        r = json.loads(line)
        if ids is not None and r["id"] not in ids:
            continue
        want[r["module"]] += 1
        want_ids.add(r["id"])

    # one file per module; a module present under two hosts is taken once (an `ok` record first)
    files: dict[str, list[Path]] = collections.defaultdict(list)
    for hd in sorted(p for p in Path(a.raw).iterdir() if p.is_dir()):
        for f in hd.glob("*.jsonl"):
            files[f.stem].append(f)
    host_cpu_s = collections.Counter()
    host_cpu_all = collections.Counter()
    host_mods = collections.Counter()
    host_span: dict[str, list[float]] = {}
    mod_rec: dict[str, dict] = {}
    dup_modules = 0
    bad_files: list[str] = []
    dup_agree = collections.Counter()
    gold = collections.Counter()
    gold_detail_class = collections.Counter()
    n_rows = 0
    seen = set()
    n_acc = n_parsed_acc = r1_ok = r2_ok = joint_ok = 0
    n_parsed_all = r1_ok_all = 0
    rt_status_on_acc = collections.Counter()
    printed_identical = 0
    cats = collections.Counter()
    ex: dict[str, list] = collections.defaultdict(list)
    r1_cats = collections.Counter()
    r2_cats = collections.Counter()
    r1_x_r2 = collections.Counter()
    mech = collections.Counter()
    mech_ex: dict[str, list] = collections.defaultdict(list)
    per_mod_fail = collections.Counter()
    gold_fail_ex: dict[str, list] = collections.defaultdict(list)
    shape_nodes_acc = []
    fix_tot = collections.Counter()
    strip_seen = collections.Counter()
    cmp = collections.Counter()
    by_v1: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    regress = collections.Counter()
    regress_ex: list[dict] = []

    def add_ex(cat, o, extra):
        if len(ex[cat]) < N_EX:
            ex[cat].append({"module": o["module"], "const": cname(o), "c": o.get("c"), **extra})

    for m, fs in sorted(files.items()):
        if len(fs) > 1:
            dup_modules += 1
        best = None
        for f in fs:
            try:                                  # a file is whole: its record, then n_requests lines
                lines = f.read_text(encoding="utf-8").splitlines()
                rec = json.loads(lines[0])
                ok_file = len(lines) == rec["n_requests"] + 1 and all(json.loads(x) for x in lines[1:])
            except (ValueError, KeyError, IndexError):
                ok_file = False
            if not ok_file:
                bad_files.append(str(f))
                continue
            if best is None or (rec.get("status") == "ok" and best[1].get("status") != "ok"):
                best = (f, rec)
        if best is None:
            continue
        if len(fs) > 1:                           # the same module run on two hosts: compare them
            views = []
            for g in fs:
                if str(g) in bad_files:
                    continue
                v = {}
                for line in g.read_text(encoding="utf-8").splitlines()[1:]:
                    o = json.loads(line)
                    v[o["id"]] = (o.get("status"), o.get("rt_status"), o.get("rt_syntax_equal"), o.get("printed"),
                                  json.dumps(o.get("syntax")))
                views.append((g.parent.name, v))
            for (h1, v1), (h2, v2) in zip(views, views[1:]):
                for k in v1:
                    dup_agree["rows_compared"] += 1
                    dup_agree["rows_identical"] += v1[k] == v2.get(k)
                dup_agree["pairs:" + "|".join(sorted((h1, h2)))] += 1
        for g in fs:                              # every run, duplicates included
            if str(g) in bad_files:
                continue
            with open(g, encoding="utf-8") as fh:
                rg = json.loads(fh.readline())
            host_cpu_all[g.parent.name] += (rg.get("wall_s") or 0.0) + \
                ((rg.get("first_attempt") or {}).get("wall_s") or 0.0)
        f, rec = best
        host = f.parent.name
        mod_rec[m] = rec
        cpu = rec.get("wall_s") or 0.0           # the worker's own wall time, never the admission wait
        if rec.get("first_attempt"):
            cpu += rec["first_attempt"].get("wall_s") or 0.0
        host_cpu_s[host] += cpu
        host_mods[host] += 1
        mt = f.stat().st_mtime
        sp = host_span.setdefault(host, [mt - (rec.get("driver_wall_s") or 0.0), mt])
        sp[0] = min(sp[0], mt - (rec.get("driver_wall_s") or 0.0))
        sp[1] = max(sp[1], mt)
        with open(f, encoding="utf-8") as fh:
            fh.readline()
            for line in fh:
                o = json.loads(line)
                if o["id"] in seen or (ids is not None and o["id"] not in ids):
                    continue
                seen.add(o["id"])
                n_rows += 1
                st = o.get("status")
                gold[st] += 1
                if st not in ACCEPTED:
                    gc = err_class(st, o.get("detail"))
                    gold_detail_class[gc] += 1
                    if len(gold_fail_ex[gc]) < N_EX:
                        gold_fail_ex[gc].append({"module": o["module"], "const": cname(o), "c": o.get("c"),
                                                 "detail": (o.get("detail") or "")[:300]})
                parsed = o.get("syntax") is not None
                if parsed:
                    n_parsed_all += 1
                    r1_ok_all += o.get("rt_syntax_equal") is True
                if st not in ACCEPTED:
                    continue
                n_acc += 1
                if o.get("shape"):
                    shape_nodes_acc.append(o["shape"].get("nodes", 0))
                if o.get("printed_identical"):
                    printed_identical += 1
                strip_seen[str(o.get("print_strip"))] += 1
                for k, v in (o.get("print_fixes") or {}).items():
                    fix_tot[k] += v
                    fix_tot["rows_with_" + k] += v > 0
                rts = o.get("rt_status")
                rt_status_on_acc[str(rts)] += 1
                r2 = rts in ACCEPTED
                r1 = parsed and o.get("rt_syntax_equal") is True
                if parsed:
                    n_parsed_acc += 1
                    r1_ok += r1
                r2_ok += r2
                joint_ok += (r1 and r2)
                # --- categorise failures ---
                if not parsed:
                    c1 = "R1:gold_not_parsed:" + str(o.get("syntax_why"))
                elif o.get("printed") is None:
                    c1 = "R1:print_failed"
                elif o.get("rt_syntax_equal") is None:
                    c1 = "R1:print_reparse_no_root"
                elif o.get("rt_syntax_equal") is False:
                    rs = o.get("rt_syntax")
                    if rs is not None and has_missing(rs):
                        c1 = "R1:print_parse_error(missing)"
                    elif rs is not None:
                        d = first_diff(strip(o["syntax"]), strip(rs))
                        c1 = (f"R1:structEq:{d[0]}@{d[1]}" if d else "R1:structEq:equal_after_strip")
                    else:
                        c1 = "R1:structEq:no_rt_tree"
                else:
                    c1 = None
                if o.get("printed") is None:
                    c2 = "R2:print_failed"
                elif r2:
                    c2 = None
                else:
                    c2 = "R2:" + err_class(str(rts), o.get("rt_detail"))
                r1_x_r2[(r1, r2)] += 1
                if v1 is not None and o["id"] in v1:
                    w = v1[o["id"]]
                    cmp["rows_compared"] += 1
                    ok2 = r1 and r2
                    cmp["printed_changed"] += o.get("printed") != w["printed"]
                    if w["mech"] is not None:
                        b = by_v1[w["mech"]]
                        b["v1_rows"] += 1
                        if ok2:
                            b["fixed"] += 1
                        else:
                            b["still_failing:" + mechanism(o)] += 1
                    elif not ok2:
                        mk2 = mechanism(o)
                        regress[mk2] += 1
                        if len(regress_ex) < N_EX:
                            regress_ex.append({"module": o["module"], "const": cname(o), "c": o.get("c"),
                                               "mechanism": mk2, "R1": r1, "R2": r2,
                                               "printed": (o.get("printed") or "")[:400],
                                               "v1_printed": (w["printed"] or "")[:400],
                                               "rt_status": o.get("rt_status"),
                                               "rt_detail": (o.get("rt_detail") or "")[:200]})
                if not (r1 and r2):
                    mk = mechanism(o)
                    mech[(mk, r1, r2)] += 1
                    if len(mech_ex[mk]) < N_EX:
                        mech_ex[mk].append({"module": o["module"], "const": cname(o), "c": o.get("c"),
                                            "R1": r1, "R2": r2, "printed": (o.get("printed") or "")[:400],
                                            "rt_status": rts, "rt_detail": (o.get("rt_detail") or "")[:200]})
                for c in (c1, c2):
                    if c is None:
                        continue
                    cats[c] += 1
                    (r1_cats if c.startswith("R1") else r2_cats)[c] += 1
                    extra = {"printed": (o.get("printed") or "")[:400],
                             "rt_status": rts, "rt_detail": (o.get("rt_detail") or "")[:300]}
                    if c.startswith("R1:structEq") and o.get("rt_syntax") is not None:
                        d = first_diff(strip(o["syntax"]), strip(o["rt_syntax"]))
                        extra["first_diff"] = list(d) if d else None
                    if o.get("print_why"):
                        extra["print_why"] = o["print_why"]
                    add_ex(c, o, extra)
                if c1 or c2:
                    per_mod_fail[o["module"]] += 1

    missing_ids = want_ids - seen
    missing_mods = sorted(m for m in want if m not in files)
    mods_failed = sorted(m for m, r in mod_rec.items() if r.get("status") != "ok")
    host_tim = {h: {"modules": host_mods[h], "cpu_hours": round(host_cpu_s[h] / 3600, 3),
                    "wall_hours": round((host_span[h][1] - host_span[h][0]) / 3600, 3)} for h in host_mods}
    all_span = [min(s[0] for s in host_span.values()), max(s[1] for s in host_span.values())] if host_span else [0, 0]

    def rate(x, n):
        return round(x / n, 6) if n else None

    # R1 coarse groups
    def coarse(c):
        return ":".join(c.split(":")[:3]) if c.startswith("R1:structEq") else c
    r1_coarse = collections.Counter()
    for c, n in r1_cats.items():
        r1_coarse[coarse(c).split("@")[0]] += n
    summary = {
        "what": "X-064 M2 on the whole v5e corpus (release-b5, database 0b031c70…): R1 = tree->text->tree identity "
                "(Syntax.structEq), R2 = gold->tree->printed text accepted by the kernel-mode row check",
        "not_gated": "Analysis only: nothing here moves a config/gates.toml threshold or edits an [m] figure.",
        "release_text_rows": dict(row_status), "release_text_rows_total": sum(row_status.values()),
        "n_requests": len(want_ids), "n_modules_requested": len(want),
        "n_rows_returned": n_rows, "n_rows_missing": len(missing_ids), "modules_missing": missing_mods,
        "modules_failed": mods_failed, "malformed_files_ignored": bad_files, "modules_duplicated_across_hosts": dup_modules,
        "duplicate_runs_agreement": dict(dup_agree),
        "gold_first_elab_status": dict(gold.most_common()),
        "gold_not_accepted_classes": dict(gold_detail_class.most_common()),
        "gold_not_accepted_examples": gold_fail_ex,
        "n_gold_accepted": n_acc, "n_gold_accepted_parsed": n_parsed_acc,
        "R2": {"accepted": r2_ok, "of": n_acc, "rate": rate(r2_ok, n_acc)},
        "R1": {"identity": r1_ok, "of": n_parsed_acc, "rate": rate(r1_ok, n_parsed_acc)},
        "R1_all_parsed": {"identity": r1_ok_all, "of": n_parsed_all, "rate": rate(r1_ok_all, n_parsed_all),
                          "note": "including rows whose gold proof is not accepted"},
        "joint": {"both": joint_ok, "of": n_acc, "rate": rate(joint_ok, n_acc)},
        "r1_x_r2": {f"R1={k[0]},R2={k[1]}": v for k, v in sorted(r1_x_r2.items())},
        "rt_status_on_gold_accepted": dict(rt_status_on_acc.most_common()),
        "printed_identical_on_gold_accepted": printed_identical,
        "R1_failure_categories": dict(r1_cats.most_common()),
        "R1_failure_categories_coarse": dict(r1_coarse.most_common()),
        "R2_failure_categories": dict(r2_cats.most_common()),
        "mechanisms": {f"{k[0]} | R1={k[1]} R2={k[2]}": v for k, v in mech.most_common()},
        "mechanism_totals": dict(collections.Counter({k[0]: 0 for k in mech}) + collections.Counter(
            {k: sum(v for kk, v in mech.items() if kk[0] == k) for k in {kk[0] for kk in mech}})),
        "mechanism_examples": dict(mech_ex),
        "examples": dict(ex),
        "per_module_failures_top30": per_mod_fail.most_common(30),
        "timing": {"hosts": host_tim, "cpu_hours_total": round(sum(host_cpu_s.values()) / 3600, 3),
                   "cpu_hours_incl_duplicate_runs": {h: round(v / 3600, 3) for h, v in host_cpu_all.items()},
                   "wall_hours_first_to_last": round((all_span[1] - all_span[0]) / 3600, 3),
                   "note": "cpu_hours = sum of per-module worker wall time (one worker per module, elaboration "
                           "single-threaded), first failed attempt included; wall_hours = first worker start "
                           "to last module file written"},
    }
    summary["print_strip_on_gold_accepted"] = dict(strip_seen)
    summary["print_fixes_totals"] = dict(sorted(fix_tot.items()))
    if v1 is not None:
        summary["v2_vs_v1"] = {
            "v1_raw": str(a.v1_raw), "rows_compared": cmp["rows_compared"],
            "v1_failures_compared": sum(b["v1_rows"] for b in by_v1.values()),
            "fixed": sum(b["fixed"] for b in by_v1.values()),
            "by_v1_mechanism": {k: dict(v) for k, v in sorted(by_v1.items(), key=lambda kv: -kv[1]["v1_rows"])},
            "regressions": sum(regress.values()), "regression_mechanisms": dict(regress.most_common()),
            "regression_examples": regress_ex, "printed_changed": cmp["printed_changed"]}
    Path(a.out).write_text(json.dumps(summary, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps({k: summary[k] for k in ("n_requests", "n_rows_returned", "n_rows_missing", "n_gold_accepted",
                                             "R2", "R1", "joint")} | ({"v2_vs_v1": {k: v for k, v in summary["v2_vs_v1"].items()
                                     if k not in ("regression_examples", "by_v1_mechanism")}}
                                     if "v2_vs_v1" in summary else {}), indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
