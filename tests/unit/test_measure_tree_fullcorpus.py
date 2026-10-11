"""`tools/measure/tree_fullcorpus.py`'s classifiers (X-064 M2, whole v5e corpus).

The reducer's headline rates are counts of oracle fields (`rt_status`, `rt_syntax_equal`), so what
needs a test is the part it computes itself: the position-free tree comparison that names a
structEq mismatch, and the mechanism a failing row is filed under.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def _mod():
    spec = importlib.util.spec_from_file_location(
        "_tree_fullcorpus_under_test", REPO / "tools" / "measure" / "tree_fullcorpus.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _seq(*tacs, trailing_sep=False):
    kids = []
    for i, t in enumerate(tacs):
        if i:
            kids.append(["atom", ";", 0, 1])
        kids.append(["node", t, 0, 1, []])
    if trailing_sep:
        kids.append(["node", "null", None, None, []])
    return ["node", "Lean.Parser.Tactic.tacticSeq1Indented", 0, 9, [["node", "null", 0, 9, kids]]]


def test_strip_ignores_positions_but_not_raw_ident_text():
    t = _mod()
    a = ["ident", "Prop.top_eq_true", "Prop.top_eq_true", 3, 19]
    b = ["ident", "Prop.top_eq_true", "Prop.top_eq_true", 40, 56]
    c = ["ident", "«Prop».top_eq_true", "Prop.top_eq_true", 3, 21]
    assert t.strip(a) == t.strip(b)
    assert t.strip(a) != t.strip(c)              # structEq compares the raw text too
    d = t.first_diff(t.strip(a), t.strip(c))
    assert d[0] == "ident" and "«" in d[2]


def test_first_diff_names_a_list_by_its_parent():
    t = _mod()
    g = t.strip(_seq("Lean.Parser.Tactic.rwSeq", "Lean.Parser.Tactic.exact"))
    r = t.strip(_seq("Lean.Parser.Tactic.rwSeq"))
    assert t.first_diff(g, r) == ("arity", "null<Lean.Parser.Tactic.tacticSeq1Indented>", "3 -> 1")


def test_mechanisms():
    t = _mod()
    base = {"module": "M", "const": [["s", "x"]], "syntax": _seq("a", "b")}
    assert t.mechanism({**base, "printed": None, "print_why": "Unknown constant `term.pseudo.antiquot`"}) \
        == "print_failed:antiquotation"
    # the formatter's `by t₁;⏎ t₂` with t₂ dedented below t₁'s column
    o = {**base, "printed": ":=\n  f <| by rw [h];\n    exact g", "rt_syntax": _seq("a")}
    assert t.semicolon_dedent(o["printed"])
    assert t.mechanism(o) == "semicolon_linebreak"
    # the same separator with the continuation at the block's column is not that mechanism
    assert not t.semicolon_dedent(":= by rw [h];\n         exact g")
    # an empty trailing separator in the gold list, absent from the print's tree
    g = _seq("a", "b", trailing_sep=True)
    o = {**base, "syntax": g, "rt_syntax": _seq("a", "b"), "printed": ":= by\n  a\n  b"}
    assert t.mechanism(o) == "trailing_separator_dropped"


def test_reduce_end_to_end(tmp_path):
    t = _mod()
    raw = tmp_path / "raw" / "h1"
    raw.mkdir(parents=True)
    rows = [
        {"id": "gold:1", "status": "alpha", "rt_status": "alpha", "rt_syntax_equal": True,
         "syntax": _seq("a"), "printed": ":= by a"},
        {"id": "gold:2", "status": "exact", "rt_status": "elab_error", "rt_detail": "unsolved goals\n⊢ p",
         "rt_syntax_equal": False, "syntax": _seq("a", "b"), "rt_syntax": _seq("a"),
         "printed": ":=\n  f <| by a;\n    b"},
        {"id": "gold:3", "status": "elab_error", "detail": "unknown identifier `z`", "syntax": _seq("a")},
    ]
    with open(raw / "M.jsonl", "w") as fh:
        fh.write(json.dumps({"_module": "M", "status": "ok", "n_requests": 3, "wall_s": 2.0,
                             "driver_wall_s": 2.5}) + "\n")
        for r in rows:
            fh.write(json.dumps({**r, "module": "M", "const": [["s", "c" + r["id"][-1]]], "c": 1}) + "\n")
    req = tmp_path / "req.jsonl"
    req.write_text("".join(json.dumps({"id": r["id"], "module": "M"}) + "\n" for r in rows))
    rel = tmp_path / "rows.jsonl"
    rel.write_text("".join(json.dumps({"status": s}) + "\n" for s in ("ok", "ok", "ok", "refused")))
    out = tmp_path / "s.json"
    assert t.main(["--raw", str(tmp_path / "raw"), "--requests", str(req), "--rows", str(rel),
                   "--out", str(out)]) == 0
    s = json.loads(out.read_text())
    assert s["n_rows_returned"] == 3 and s["n_rows_missing"] == 0
    assert s["n_gold_accepted"] == 2                     # gold:3 is reported apart, not an R1/R2 failure
    assert s["gold_not_accepted_classes"] == {"elab_error:unknown_identifier": 1}
    assert s["R2"] == {"accepted": 1, "of": 2, "rate": 0.5}
    assert s["R1"] == {"identity": 1, "of": 2, "rate": 0.5}
    assert s["mechanism_totals"] == {"semicolon_linebreak": 1}
    assert s["R2_failure_categories"] == {"R2:elab_error:unsolved_goals": 1}


def _write_run(root, rows):
    raw = root / "h1"
    raw.mkdir(parents=True)
    with open(raw / "M.jsonl", "w") as fh:
        fh.write(json.dumps({"_module": "M", "status": "ok", "n_requests": len(rows), "wall_s": 1.0,
                             "driver_wall_s": 1.5}) + "\n")
        for r in rows:
            fh.write(json.dumps({**r, "module": "M", "const": [["s", "c" + r["id"][-1]]], "c": 1}) + "\n")


def test_v2_against_v1_counts_fixes_by_v1_mechanism_and_regressions(tmp_path):
    """v2 (printer fixed): every row is compared with its v1 verdict. gold:1 failed v1 on the `;` break
    and passes v2 (fixed); gold:2 passed v1 and fails v2 (a regression); gold:3 is outside `--ids-file`."""
    t = _mod()
    ok = {"status": "alpha", "rt_status": "alpha", "rt_syntax_equal": True, "syntax": _seq("a", "b")}
    bad = {"status": "alpha", "rt_status": "elab_error", "rt_detail": "unsolved goals", "rt_syntax_equal": False,
           "syntax": _seq("a", "b"), "rt_syntax": _seq("a"), "printed": ":=\n  f <| by a;\n    b"}
    _write_run(tmp_path / "v1", [{**bad, "id": "gold:1"}, {**ok, "id": "gold:2", "printed": ":= by a; b"},
                                 {**ok, "id": "gold:3", "printed": ":= by a"}])
    _write_run(tmp_path / "v2", [
        {**ok, "id": "gold:1", "printed": ":=\n  f <|\n    by a; b", "print_strip": True,
         "print_fixes": {"seqs": 1, "idents": 0}},
        {**bad, "id": "gold:2", "print_strip": True, "print_fixes": {"seqs": 0, "idents": 0}},
        {**ok, "id": "gold:3", "printed": ":= by a", "print_strip": True}])
    req = tmp_path / "req.jsonl"
    req.write_text("".join(json.dumps({"id": f"gold:{i}", "module": "M"}) + "\n" for i in (1, 2, 3)))
    ids = tmp_path / "ids.txt"
    ids.write_text("gold:1\ngold:2\n")
    rel = tmp_path / "rows.jsonl"
    rel.write_text(json.dumps({"status": "ok"}) + "\n")
    out = tmp_path / "s.json"
    assert t.main(["--raw", str(tmp_path / "v2"), "--requests", str(req), "--rows", str(rel), "--out", str(out),
                   "--v1-raw", str(tmp_path / "v1"), "--ids-file", str(ids)]) == 0
    s = json.loads(out.read_text())
    assert s["n_requests"] == 2 and s["n_rows_returned"] == 2
    v = s["v2_vs_v1"]
    assert v["rows_compared"] == 2 and v["v1_failures_compared"] == 1 and v["fixed"] == 1
    assert v["by_v1_mechanism"] == {"semicolon_linebreak": {"v1_rows": 1, "fixed": 1}}
    assert v["regressions"] == 1 and v["regression_mechanisms"] == {"semicolon_linebreak": 1}
    assert v["printed_changed"] == 2
    assert s["print_fixes_totals"]["seqs"] == 1 and s["print_fixes_totals"]["rows_with_seqs"] == 1
    assert s["print_strip_on_gold_accepted"] == {"True": 2}
