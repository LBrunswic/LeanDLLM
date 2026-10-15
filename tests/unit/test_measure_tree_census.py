"""`tools/measure/tree_census.py` (X-064 M1, syntax-kind census) on a tiny hand-built fixture.

The census is counting, so what needs a test is what it decides itself: the oracle's `shape` is
reproduced (so the counts mean what the oracle's do), how an ident is classified from the row's
references, which slots are determined and what that does to the decision count, the coverage
curves, and the scoped-notation reading of a declaring command.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def _mod():
    spec = importlib.util.spec_from_file_location(
        "_tree_census_under_test", REPO / "tools" / "measure" / "tree_census.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# `:= by exact f h` with `src` = "theorem t : P\n:= by exact f h" — positions are byte offsets in src.
SRC1 = "theorem t : P\n:= by exact f h"
P1 = SRC1.index(":=")


def _row1():
    o = P1
    tree = ["node", "Lean.Parser.Command.declValSimple", o, o + 16, [
        ["atom", ":=", o, o + 2],
        ["node", "Lean.Parser.Term.byTactic", o + 3, o + 16, [
            ["atom", "by", o + 3, o + 5],
            ["node", "Lean.Parser.Tactic.tacticSeq", o + 6, o + 16, [
                ["node", "Lean.Parser.Tactic.tacticSeq1Indented", o + 6, o + 16, [
                    ["node", "null", o + 6, o + 16, [
                        ["node", "Lean.Parser.Tactic.exact", o + 6, o + 16, [
                            ["atom", "exact", o + 6, o + 11],
                            ["node", "Lean.Parser.Term.app", o + 12, o + 16, [
                                ["ident", "f", "f", o + 12, o + 13],
                                ["node", "null", o + 14, o + 16, [
                                    ["ident", "h", "h", o + 14, o + 15]]]]]]]]]]]]]]],
        ["node", "Lean.Parser.Termination.suffix", None, None, [
            ["node", "null", None, None, []], ["node", "null", None, None, []]]],
        ["node", "null", None, None, []]]]
    return {
        "id": "gold:1", "c": 1, "module": "M", "const": [["s", "t"]], "src": SRC1, "proof_off": P1,
        "refs": [["R", 1, o + 12, o + 13, "term", [["s", "f"]], False, "original", "ident", "", ""],
                 ["R", 1, o + 14, o + 15, "fvar", "_uniq.1", False, "original", "ident", "", ""]],
        "term_ranges": [[o + 12, o + 16, "Lean.Parser.Term.app"], [o + 12, o + 13, "ident"]],
        "syntax": tree,
        "shape": None,
    }


# `:= g.1 (x.foo)` — a paren with a hygieneInfo, a fieldIdx literal, a dotted local.
SRC2 = "theorem u : Q\n:= g.1 (x.foo)"
P2 = SRC2.index(":=")


def _row2():
    o = P2
    tree = ["node", "Lean.Parser.Command.declValSimple", o, o + 14, [
        ["atom", ":=", o, o + 2],
        ["node", "Lean.Parser.Term.app", o + 3, o + 14, [
            ["node", "Lean.Parser.Term.proj", o + 3, o + 6, [
                ["ident", "g", "g", o + 3, o + 4], ["atom", ".", o + 4, o + 5],
                ["node", "fieldIdx", o + 5, o + 6, [["atom", "1", o + 5, o + 6]]]]],
            ["node", "null", o + 7, o + 14, [
                ["node", "Lean.Parser.Term.paren", o + 7, o + 14, [
                    ["atom", "(", o + 7, o + 8],
                    ["node", "hygieneInfo", None, None, [
                        ["ident", "", "[anonymous]", None, None]]],
                    ["ident", "x.foo", "x.foo", o + 8, o + 13],
                    ["atom", ")", o + 13, o + 14]]]]]]],
        ["node", "Lean.Parser.Termination.suffix", None, None, [
            ["node", "null", None, None, []], ["node", "null", None, None, []]]],
        ["node", "null", None, None, []]]]
    return {
        "id": "gold:2", "c": 2, "module": "M", "const": [["s", "u"]], "src": SRC2, "proof_off": P2,
        "refs": [["R", 1, o + 3, o + 4, "term", [["s", "g"]], False, "original", "ident", "", ""],
                 ["R", 1, o + 8, o + 9, "fvar", "_uniq.2", False, "original", "ident", "", ""]],
        "term_ranges": [[o + 3, o + 14, "Lean.Parser.Term.app"]],
        "syntax": tree,
        "shape": None,
    }


def _count(t):
    if t[0] == "node":
        sub = [_count(c) for c in t[4]]
        return 1 + sum(s[0] for s in sub), 1 + max([s[1] for s in sub], default=0)
    return 1, 1


def test_split_name_honours_guillemets():
    t = _mod()
    assert t.split_name("Lean.Parser.Term.app") == ["Lean", "Parser", "Term", "app"]
    assert t.split_name("«term_+_»") == ["term_+_"]
    assert t.split_name("MeasureTheory.«term∫⁻_,_∂_»") == ["MeasureTheory", "term∫⁻_,_∂_"]
    assert t.split_name("Lean.«binderPred∈_»") == ["Lean", "binderPred∈_"]


def test_row_census_reproduces_the_oracle_shape():
    t = _mod()
    r = _row1()
    n, d = _count(r["syntax"])
    r["shape"] = {"nodes": n, "depth": d, "atoms": 3, "idents": 2, "missing": 0}
    st = t.row_census(r)
    assert t.shape_ok(r, st)
    assert st["n_null"] == 5 and st["n_null_empty"] == 3
    assert sum(st["kinds"].values()) == 7
    assert st["n_atoms"] == 3 and st["n_idents"] == 2
    # naive decisions: 7 kinds + 5 nulls + 2 free idents
    assert st["dec_naive"] == 14


def test_ident_classes_from_references():
    t = _mod()
    st1 = t.row_census(_row1())
    assert st1["ident_class"] == {"global": 1, "local": 1}
    st2 = t.row_census(_row2())
    assert st2["ident_class"]["global"] == 1          # g, an exact `term` reference
    assert st2["ident_class"]["internal"] == 1        # hygieneInfo's anonymous ident
    assert st2["ident_fine"]["dotted_local_head"] == 1  # x.foo: the reference covers `x` only
    assert st2["n_literal_atoms"] == 1                 # the fieldIdx `1`
    assert st2["wrappers"]["paren"] == 1
    assert st2["n_free_idents"] == 2


def test_position_categories():
    t = _mod()
    st = t.row_census(_row1())
    assert st["pos_cat"][("Lean.Parser.Tactic.exact", "tactic")] == 1
    assert st["pos_cat"][("Lean.Parser.Term.app", "term")] == 1
    assert t.name_category("Lean.Parser.Termination.suffix") == "command"
    assert t.name_category("Lean.Parser.Tactic.simpLemma") == "tactic_aux"
    assert t.name_category("«term_+_»") == "term_aux"
    assert t.name_category("hygieneInfo") == "builtin"


def test_determined_slots_prune_decisions():
    t = _mod()
    r = _row1()
    st = t.row_census(r)
    per = {}
    for (anchor, path, cons) in st["slots"]:
        per.setdefault((anchor, path), set()).add(cons)
    det = {s for s, v in per.items() if len(v) == 1}
    st2 = t.row_census(r, det)
    # one row: every slot shows one constructor, so only the free leaves remain
    assert st2["dec_pruned"] == 2
    assert st2["choice_atoms"] == 0 and st2["det_atoms"] == 3


def test_coverage_curve_and_row_coverage():
    t = _mod()
    import collections
    c = collections.Counter({"a": 90, "b": 9, "c": 1})
    assert t.coverage_curve(c) == {"0.9": 1, "0.99": 2, "0.999": 3, "0.9999": 3, "1.0": 3}
    rank = {"a": 0, "b": 1, "c": 2}
    rows = [{"kinds": ["a"]}, {"kinds": ["a", "b"]}, {"kinds": ["c"]}]
    rc = t.row_coverage(rows, rank, ks=(1, 2, 3))
    assert rc["1"]["rows"] == 1 and rc["2"]["rows"] == 2 and rc["3"]["rows"] == 3


def test_declaring_scope():
    t = _mod()
    assert t.declaring_scope("/-- doc -/\nscoped notation \"∞\" => top") == "scoped"
    assert t.declaring_scope("@[inherit_doc]\nscoped[ENNReal] notation \"ℝ≥0∞\" => ENNReal") == "scoped"
    assert t.declaring_scope("local notation \"𝕜\" => K") == "local"
    assert t.declaring_scope("notation \"∑\" => sum") is None
    assert t.declaring_scope("syntax (name := foo) \"foo\" : tactic") is None


def test_main_end_to_end_on_fixture(tmp_path):
    t = _mod()
    host = tmp_path / "raw" / "h"
    host.mkdir(parents=True)
    with open(host / "M.jsonl", "w") as f:
        f.write(json.dumps({"_module": "M", "module": "M", "status": "ok"}) + "\n")
        f.write(json.dumps(_row1()) + "\n")
        f.write(json.dumps(_row2()) + "\n")
    pops = tmp_path / "pops.json"
    pops.write_text(json.dumps({"populations": {"test1000": {"const_ids": [2], "names": ["u"]}}}))
    out = tmp_path / "m1.json"
    t.main(["--raw", str(tmp_path / "raw"), "--populations", str(pops), "--out", str(out), "--jobs", "1",
            "--expect-rows", "2"])
    d = json.loads(out.read_text())
    assert d["n_rows_distinct"] == 2 and d["n_duplicate_rows"] == 0
    assert d["test1000_rows"]["n_rows"] == 1
    a = d["all"]
    assert a["n_distinct_kinds"] == len({k for k, _, _, _ in d["all_kinds_ranked"]})
    assert a["coverage_kinds_for_occurrence_frac"]["1.0"] == a["n_distinct_kinds"]
    assert a["coverage_rows_fully_covered_by_topK"]["100"]["frac"] == 1.0
    assert a["atoms"]["literal_atoms_free"] == 1
    assert a["wrappers"]["paren"]["rows"] == 1
    assert d["top60"][0]["count"] >= d["top60"][-1]["count"]
    assert "Lean.Parser.Term.app" in d["categories"] and d["categories"]["Lean.Parser.Term.app"] == "term"


def test_null_slots_keep_a_sequence_apart_and_fold_a_list():
    t = _mod()
    assert [t.null_index(i) for i in range(7)] == [0, 1, 2, 3, 2, 3, 2]
    # `simp [a, b]`-like: `[` and `]` in one null are different slots, so neither is a choice atom
    tree = ["node", "K", 0, 9, [["node", "null", 0, 9, [
        ["atom", "[", 0, 1],
        ["node", "null", 1, 8, [["ident", "a", "a", 1, 2], ["atom", ",", 2, 3], ["ident", "b", "b", 4, 5]]],
        ["atom", "]", 8, 9]]]]]
    row = {"id": "x", "src": "[a, b]   ", "proof_off": 0, "refs": [], "syntax": tree}
    st = t.row_census(row)
    per = {}
    for (anchor, path, cons) in st["slots"]:
        per.setdefault((anchor, path), set()).add(cons)
    assert per[("K", (0, 0))] == {"atom:["} and per[("K", (0, 2))] == {"atom:]"}
