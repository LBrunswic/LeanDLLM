"""X-064 M2b: R1 on trees that never came from text — reduce `scmd-oracle rowcheck "mode": "mutate"`.

The maintainer's rule R1 is: tree -> printed text -> re-parsed tree is the identity under
`Syntax.structEq`, which ignores `SourceInfo`. With printer v2, R1 = R2 = 1.0 over all 186,012 parsed
gold trees of v5e (`doc/tree-fullcorpus-r1r2-2026-10-11.md`). A model builds trees the parser never
produced. This script reduces the oracle's mutate mode (scmd-bench-tree `exp/proof-syntax-mut`,
`lean/scmd-oracle/ScmdOracle/Mutate.lean`). That mode derives seeded, grammar-respecting mutants of
~2,000 gold trees IN LEAN, prints each with printer v2, re-parses the print in the declaration's scope,
and compares the two trees.

The mutation types:

- `swap`: two sibling subtrees of the same category are exchanged.
- `graft`: a `term`/`tactic` subtree is replaced by one of the same category from another proof.
- `list_drop` / `list_dup`: a list element is dropped or duplicated.
- `strip_*`: wrapper nodes are removed. These mutants are compared modulo the same strip.
- `id`: the control, with no mutation.

Every mutant is measured twice: printer v2 alone (`eq`), and Lean's parenthesizer then printer v2
(`eq_p`).

    python tools/measure/tree_mutants.py --dirs D1 [D2 ...] --requests R.jsonl --out m2_mutants.json

Analysis only. Nothing here moves a `config/gates.toml` threshold or edits an `[m]` figure.
"""
from __future__ import annotations

import argparse
import collections
import json
import re
from pathlib import Path

TYPES = ["id", "swap", "graft", "list_drop", "list_dup",
         "strip_paren", "strip_hyg", "strip_optcfg", "strip_null", "strip_all"]
N_EXAMPLES = 10
MAX_CATS = 30


def rate(k: int, n: int) -> dict:
    return {"k": k, "n": n, "rate": round(k / n, 6) if n else None}


def norm_msg(m: str) -> str:
    """A parse or print error with its position, and the digits and identifiers inside it, removed."""
    m = re.sub(r"^\d+:\d+: ", "", m or "")
    m = m.split("\n")[0]
    m = re.sub(r"\d+", "N", m)
    return m[:120]


def node_sig(d: str) -> str:
    d = d.strip()
    if d.startswith("atom "):
        return d
    if d.startswith("ident "):
        return "ident"
    return re.sub(r"/\d+$", "", d)


def diff_sig(diff: str | None) -> str:
    """`under K at P: A vs B` -> `under K: A vs B`, with arities, raw spellings and paths dropped."""
    if not diff:
        return "?"
    m = re.match(r"under (\S+)(?: at (?:#\[[^\]]*\]|\S*))?: (.*) vs (.*)$", diff, re.S)
    if not m:
        return diff[:120]
    return f"under {m.group(1)}: {node_sig(m.group(2))} vs {node_sig(m.group(3))}"


def category(m: dict, paren: bool) -> str | None:
    """The failure class of one mutant in one path (`paren`: after Lean's parenthesizer), or None
    when R1 holds there."""
    k = category0(m, paren)
    if k is None:
        return None
    if m.get("under_choice"):
        return "[site under a choice node] " + k
    if m.get("donor_under_choice"):
        return "[graft taken from under a choice node] " + k
    if m.get("binder_hole"):
        return "[site is a binder _] " + k
    return k


def category0(m: dict, paren: bool) -> str | None:
    if not paren:
        if m.get("eq") is True:
            return None
        if m.get("print_error"):
            return "print_error: " + norm_msg(m["print_error"])
        np = " [tree needs parens]" if m.get("paren_changed") else ""
        if m.get("parses") is False:
            return f"parse_error{np}: " + norm_msg(m.get("parse_error", ""))
        if m.get("paren_changed"):
            return "mismatch [tree needs parens]"
        return "mismatch: " + diff_sig(m.get("diff"))
    if m.get("eq_p") is True:
        return None
    if m.get("paren_error"):
        return "parenthesizer_error: " + norm_msg(m["paren_error"])
    if m.get("p_print_error"):
        return "print_error: " + norm_msg(m["p_print_error"])
    if m.get("p_parses") is False:
        return "parse_error: " + norm_msg(m.get("p_parse_error", ""))
    return "mismatch: " + diff_sig(m.get("p_diff"))


def example(o: dict, m: dict, paren: bool) -> dict:
    keep = ("path", "parent", "cat", "a", "b", "target_kind", "graft_kind", "form", "sep", "n_items",
            "index", "item", "removed", "cdot_scoping_parens", "guards")
    e = {"id": o["id"], "module": o["module"], **{k: m[k] for k in keep if k in m}}
    if paren:
        e.update({k: m.get(k) for k in ("paren_error", "p_print_error", "p_parse_error", "p_diff")
                  if m.get(k) is not None})
        e["printed"] = (m.get("g_printed") or m.get("p_printed") or m.get("printed") or "")[:600]
    else:
        e.update({k: m.get(k) for k in ("print_error", "parse_error", "diff", "paren_changed")
                  if m.get(k) is not None})
        e["printed"] = (m.get("printed") or "")[:600]
    return e


class Acc:
    def __init__(self) -> None:
        self.c = collections.Counter()
        self.cats = {False: collections.Counter(), True: collections.Counter()}
        self.ex = {False: collections.defaultdict(list), True: collections.defaultdict(list)}
        self.strata = collections.defaultdict(collections.Counter)
        self.by_cat = collections.defaultdict(collections.Counter)

    def add(self, o: dict, m: dict, stratum: int | None) -> None:
        c = self.c
        if m.get("removed") == 0:
            c["not_applicable"] += 1
            return
        c["n"] += 1
        c["print_error"] += bool(m.get("print_error"))
        c["printed"] += m.get("printed") is not None
        c["parses"] += m.get("parses") is True
        c["parse_fail"] += m.get("parses") is False
        c["eq"] += m.get("eq") is True
        c["paren_error"] += bool(m.get("paren_error"))
        c["p_print_error"] += bool(m.get("p_print_error"))
        c["p_parses"] += m.get("p_parses") is True
        c["p_parse_fail"] += m.get("p_parses") is False
        c["eq_p"] += m.get("eq_p") is True
        c["eq_p_noguard"] += m.get("eq_p_noguard", m.get("eq_p")) is True
        c["eq_mod_paren"] += m.get("eq_mod_paren") is True
        c["paren_changed"] += m.get("paren_changed") is True
        c["guards_fired"] += bool(m.get("guards"))
        c["tacseq_fixed"] += bool(m.get("paren_tacseq_fixed"))
        c["hyg_fixed"] += bool(m.get("paren_hyg_fixed"))
        if m.get("under_choice"):
            c["under_choice"] += 1
        if m.get("donor_under_choice"):
            c["donor_under_choice"] += 1
        if m.get("binder_hole"):
            c["binder_hole"] += 1
        if m.get("under_choice") or m.get("binder_hole") or m.get("donor_under_choice"):
            c["excluded"] += 1
        else:
            c["n_no_choice"] += 1
            c["eq_no_choice"] += m.get("eq") is True
            c["eq_p_no_choice"] += m.get("eq_p") is True
        if m.get("paren_changed") is False:
            c["n_paren_unchanged"] += 1
            c["eq_paren_unchanged"] += m.get("eq") is True
        if m.get("paren_changed") is True:
            c["n_paren_changed"] += 1
            c["eq_paren_changed"] += m.get("eq") is True
            c["eq_p_paren_changed"] += m.get("eq_p") is True
        if m.get("cdot_scoping_parens"):
            c["trees_with_cdot_scoping_parens"] += 1
            c["cdot_scoping_parens"] += m["cdot_scoping_parens"]
            c["cdot_trees_eq_p"] += m.get("eq_p") is True
            c["cdot_trees_restored"] += (m.get("cdot_scopes_reparsed") == m["cdot_scoping_parens"])
            c["cdot_trees_gold_exact"] += m.get("eq_gold_exact") is True
        if "eq_gold_exact" in m:
            c["n_gold_exact_measured"] += 1
            c["gold_exact"] += m["eq_gold_exact"] is True
        c["removed"] += m.get("removed") or 0
        s = self.strata[str(stratum)]
        s["n"] += 1
        s["eq"] += m.get("eq") is True
        s["eq_p"] += m.get("eq_p") is True
        if "cat" in m:
            b = self.by_cat[m["cat"]]
            b["n"] += 1
            b["eq"] += m.get("eq") is True
            b["eq_p"] += m.get("eq_p") is True
        for paren in (False, True):
            k = category(m, paren)
            if k is None:
                continue
            self.cats[paren][k] += 1
            if len(self.ex[paren][k]) < N_EXAMPLES:
                self.ex[paren][k].append(example(o, m, paren))

    def cats_json(self, paren: bool) -> dict:
        out = {}
        items = self.cats[paren].most_common()
        for k, n in items[:MAX_CATS]:
            out[k] = {"n": n, "examples": self.ex[paren][k]}
        rest = items[MAX_CATS:]
        if rest:
            out["(other categories)"] = {"n": sum(n for _, n in rest), "n_categories": len(rest),
                                         "names": [k for k, _ in rest[:50]]}
        return out

    def json(self, t: str) -> dict:
        c = self.c
        n = c["n"]
        out = {
            "n_mutants": n,
            "R1": rate(c["eq"], n),
            "parse_failure": rate(c["parse_fail"], n),
            "print_error": rate(c["print_error"], n),
            "with_parenthesizer": {
                "R1": rate(c["eq_p"], n),
                "R1_before_guards": rate(c["eq_p_noguard"], n),
                "parse_failure": rate(c["p_parse_fail"], n),
                "parenthesizer_error": rate(c["paren_error"], n),
                "print_error": rate(c["p_print_error"], n),
            },
            "repairs_fired": {
                "what": "after Lean's parenthesizer: the hygieneInfo identifier in the parser's form, a tactic paren's "
                        "body put back in a tacticSeq, and the three guards (by-block, identifier-ending projection, "
                        "let/have pattern); mutants on which each fired",
                "hygieneInfo_form": c["hyg_fixed"], "tactic_paren_tacticSeq": c["tacseq_fixed"],
                "guards": c["guards_fired"]},
            "by_stratum": {k: {"n": v["n"], "R1": rate(v["eq"], v["n"])["rate"],
                               "R1_with_parenthesizer": rate(v["eq_p"], v["n"])["rate"]}
                           for k, v in sorted(self.strata.items())},
            "failure_categories": self.cats_json(False),
            "failure_categories_with_parenthesizer": self.cats_json(True),
        }
        if t.startswith("strip_"):
            out["trees_not_applicable"] = c["not_applicable"]
            out["wrappers_removed"] = c["removed"]
            if t in ("strip_paren", "strip_all"):
                out["trees_with_cdot_scoping_parens"] = c["trees_with_cdot_scoping_parens"]
                out["cdot_scoping_parens"] = c["cdot_scoping_parens"]
                out["cdot_trees"] = {
                    "what": "trees with a paren that scopes a cdot function; the comparison modulo paren passes "
                            "whether or not the scope came back, so these say whether it did",
                    "R1_modulo_paren_with_parenthesizer": rate(c["cdot_trees_eq_p"], c["trees_with_cdot_scoping_parens"]),
                    "cdot_scopes_all_restored": rate(c["cdot_trees_restored"], c["trees_with_cdot_scoping_parens"]),
                    "gold_tree_exactly": rate(c["cdot_trees_gold_exact"], c["trees_with_cdot_scoping_parens"])}
                out["gold_tree_exactly_with_parenthesizer"] = {
                    "what": "the re-parse of the parenthesized print is the GOLD tree, every paren where the "
                            "source had one (redundant ones included); not R1, a stronger property",
                    **rate(c["gold_exact"], c["n_gold_exact_measured"])}
        else:
            out["tree_outside_parser_image"] = {
                "what": "Lean's parenthesizer changes the mutant (it would add a paren): the mutant is a "
                        "tree the parser cannot produce at that precedence",
                **rate(c["paren_changed"], n)}
            out["R1_when_parenthesizer_changes_nothing"] = rate(c["eq_paren_unchanged"], c["n_paren_unchanged"])
            out["R1_when_parenthesizer_adds_parens"] = rate(c["eq_paren_changed"], c["n_paren_changed"])
            out["R1_with_parenthesizer_when_it_adds_parens"] = rate(c["eq_p_paren_changed"], c["n_paren_changed"])
            out["R1_modulo_paren_with_parenthesizer"] = rate(c["eq_mod_paren"], n)
            out["ungrammatical_sites"] = {
                "what": "mutation sites the generator should not have used, reported apart: at or below a `choice` "
                        "node (an ambiguous parse whose alternatives must cover ONE text; mutating one alternative "
                        "breaks that; for `graft`, also a donor subtree taken from one alternative of a donor's `choice` node, "
                        "which re-parses as the whole ambiguity), or a `_` that is a binder name (`fun {_ _} h ↦`, a `binderIdent` whose node "
                        "kind is a term's)",
                "under_choice": c["under_choice"], "donor_under_choice": c["donor_under_choice"],
                "binder_hole": c["binder_hole"], "n": c["excluded"],
                "R1_excluding": rate(c["eq_no_choice"], c["n_no_choice"]),
                "R1_with_parenthesizer_excluding": rate(c["eq_p_no_choice"], c["n_no_choice"])}
            if self.by_cat:
                out["by_category"] = {k: {"n": v["n"], "R1": rate(v["eq"], v["n"])["rate"],
                                          "R1_with_parenthesizer": rate(v["eq_p"], v["n"])["rate"]}
                                      for k, v in sorted(self.by_cat.items())}
        return out


PAREN = "Lean.Parser.Term.paren"
CDOT = "Lean.Parser.Term.cdot"
CDOT_STOP = (PAREN, "Lean.Parser.Term.tuple", "Lean.Parser.Term.typeAscription")


def has_free_cdot(n) -> bool:
    if n[0] != "node":
        return False
    if n[1] == CDOT:
        return True
    if n[1] in CDOT_STOP:
        return False
    return any(has_free_cdot(c) for c in n[4])


def paren_census(n, acc: collections.Counter) -> None:
    """`Mutate.lean`'s `cdotScopingParens`, on the oracle's JSON trees: every `paren`, and those whose
    term holds a `·` not under a nearer paren/tuple/type ascription (the paren scopes a cdot function)."""
    if n[0] != "node":
        return
    if n[1] == PAREN and len(n[4]) == 3:
        acc["paren"] += 1
        if has_free_cdot(n[4][1]):
            acc["cdot_scoping"] += 1
    for c in n[4]:
        paren_census(c, acc)


def corpus_census(d: str) -> dict:
    """Over a whole syntax-mode run (one gold tree per row): how many trees hold a paren, and a paren that
    scopes a cdot function."""
    c = collections.Counter()
    for f in sorted(Path(d).glob("*.jsonl")):
        with open(f, encoding="utf-8") as fh:
            next(fh)
            for line in fh:
                o = json.loads(line)
                if not o.get("syntax"):
                    continue
                acc = collections.Counter()
                paren_census(o["syntax"], acc)
                c["trees"] += 1
                c["parens"] += acc["paren"]
                c["cdot_scoping_parens"] += acc["cdot_scoping"]
                c["trees_with_paren"] += acc["paren"] > 0
                c["trees_with_cdot_scoping_paren"] += acc["cdot_scoping"] > 0
    return {"dir": d, **dict(c),
            "trees_with_paren_frac": round(c["trees_with_paren"] / c["trees"], 6) if c["trees"] else None,
            "trees_with_cdot_scoping_paren_frac":
                round(c["trees_with_cdot_scoping_paren"] / c["trees"], 6) if c["trees"] else None,
            "cdot_scoping_frac_of_parens": round(c["cdot_scoping_parens"] / c["parens"], 6) if c["parens"] else None}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="tree_mutants")
    ap.add_argument("--dirs", nargs="+", required=True, help="per-module oracle output directories")
    ap.add_argument("--requests", required=True, help="the make-mutants request file (strata, donors)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--label", default="")
    ap.add_argument("--corpus-dir", help="a whole-corpus syntax-mode run: count parens and cdot-scoping parens")
    ap.add_argument("--compare", nargs="*", default=[],
                    help="LABEL=PATH of an earlier reduction of the SAME mutants, summarised beside this one")
    a = ap.parse_args(argv)

    reqs = {}
    with open(a.requests, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            reqs[r["id"]] = {"stratum": r.get("stratum"), "nodes": r.get("nodes"),
                             "donor_same_module": r.get("donor_same_module")}
    meta_p = Path(a.requests + ".meta.json")
    meta = json.loads(meta_p.read_text()) if meta_p.exists() else {}

    acc = {t: Acc() for t in TYPES}
    seen: dict[str, str] = {}
    trees = collections.Counter()
    modules = collections.Counter()
    hosts = collections.Counter()
    gold_parse_err = []
    mut_ms = []
    for d in a.dirs:
        for f in sorted(Path(d).glob("*.jsonl")):
            lines = f.read_text(encoding="utf-8").splitlines()
            head = json.loads(lines[0])
            modules[head.get("status")] += 1
            hosts[head.get("host")] += 1
            for line in lines[1:]:
                o = json.loads(line)
                if o["id"] in seen:
                    trees["duplicate"] += 1
                    continue
                seen[o["id"]] = str(f)
                trees["returned"] += 1
                st = o.get("mutate_status") or o.get("status")
                trees["status:" + str(st)] += 1
                if st != "ok":
                    if len(gold_parse_err) < N_EXAMPLES:
                        gold_parse_err.append({"id": o["id"], "status": o.get("status"),
                                               "detail": o.get("mutate_detail") or o.get("detail")})
                    continue
                mut_ms.append(o.get("mutate_ms") or 0)
                rq = reqs.get(o["id"], {})
                for m in o["mutants"]:
                    acc[m["t"]].add(o, m, rq.get("stratum"))
                ds = rq.get("donor_same_module") or []
                trees["donors_same_module"] += sum(1 for x in ds if x)
                trees["donors_other_module"] += sum(1 for x in ds if not x)
                trees["donors_parsed"] += o.get("donors_parsed", 0)
                trees["donors_failed"] += o.get("donors_failed", 0)
    missing = sorted(set(reqs) - set(seen))
    per_type = {t: acc[t].json(t) for t in TYPES}

    sp = per_type["strip_paren"]
    paren = {
        "question": "Can `paren` (Lean.Parser.Term.paren) be dropped from the model's vocabulary, with Lean's "
                    "parenthesizer restoring it before printing?",
        "trees_with_paren": sp["n_mutants"],
        "R1_modulo_paren_without_parenthesizer": sp["R1"],
        "R1_modulo_paren_with_parenthesizer": sp["with_parenthesizer"]["R1"],
        "trees_with_cdot_scoping_parens": sp.get("trees_with_cdot_scoping_parens"),
        "cdot_trees": sp.get("cdot_trees"),
        "gold_tree_exactly_with_parenthesizer": sp.get("gold_tree_exactly_with_parenthesizer"),
        "cdot_caveat": "A paren whose term holds a free `·` is the scope of a cdot function: `(· + 1)` is "
                       "`fun x => x + 1` and `· + 1` is not a term. A tree that drops it no longer says where "
                       "the function is, and the comparison here, being modulo paren, cannot see that.",
    }
    other = {t: {"R1": per_type[t]["R1"]["rate"], "R1_with_parenthesizer": per_type[t]["with_parenthesizer"]["R1"]["rate"]}
             for t in ("strip_hyg", "strip_optcfg", "strip_null", "strip_all")}
    paren["other_wrappers"] = other

    if a.corpus_dir:
        paren["corpus"] = corpus_census(a.corpus_dir)
    earlier = {}
    for spec in a.compare:
        lab, _, path = spec.partition("=")
        e = json.loads(Path(path).read_text(encoding="utf-8"))
        earlier[lab] = {"file": path, "summary": e["summary"]}
    out = {
        "what": "X-064 M2b: R1 (tree -> printed text -> re-parsed tree is the identity under Syntax.structEq, "
                "SourceInfo ignored) on MUTATED gold trees, which never came from text. Printer v2 (scmd-bench-tree "
                "7121862 Print.lean), re-parse by the parser alone in the declaration's scope.",
        "not_gated": "Analysis only: nothing here moves a config/gates.toml threshold or edits an [m] figure.",
        "label": a.label,
        "inputs": {"dirs": a.dirs, "requests": a.requests, "request_meta": meta,
                   "module_files": dict(modules), "hosts": dict(hosts)},
        "trees": {"requested": len(reqs), **dict(trees), "missing": len(missing), "missing_ids": missing[:20],
                  "not_ok_examples": gold_parse_err,
                  "mutate_ms_median": sorted(mut_ms)[len(mut_ms) // 2] if mut_ms else None},
        "summary": {t: {"n": per_type[t]["n_mutants"], "R1": per_type[t]["R1"]["rate"],
                        "parse_failure": per_type[t]["parse_failure"]["rate"],
                        "print_error": per_type[t]["print_error"]["rate"],
                        "R1_with_parenthesizer": per_type[t]["with_parenthesizer"]["R1"]["rate"],
                        "parse_failure_with_parenthesizer": per_type[t]["with_parenthesizer"]["parse_failure"]["rate"]}
                    for t in TYPES},
        "paren": paren,
        "earlier_runs": earlier,
        "per_type": per_type,
    }
    Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(out["summary"], indent=1))
    print(json.dumps({k: v for k, v in paren.items() if k not in ("question", "cdot_caveat")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
