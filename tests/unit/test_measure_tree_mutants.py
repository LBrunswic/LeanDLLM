"""`tools/measure/tree_mutants.py` (X-064 M2b): the reducer of `scmd-oracle rowcheck "mode": "mutate"`.

Its rates are counts of oracle fields (`eq`, `eq_p`, `parses`, ...); what it computes itself is the
failure classification (diff signatures, the ungrammatical-site tags), the paren census over a whole
syntax-mode run, and the not-applicable rule of the `strip_*` types. Those are tested here.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def _mod():
    spec = importlib.util.spec_from_file_location(
        "_tree_mutants_under_test", REPO / "tools" / "measure" / "tree_mutants.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_diff_signature_drops_paths_arities_and_raw_spellings():
    t = _mod()
    d = "under Lean.Parser.Term.app at #[1, 1, 0, 3]: Lean.Parser.Term.proj/3 vs ident h₁.e/h₁.e"
    assert t.diff_sig(d) == "under Lean.Parser.Term.app: Lean.Parser.Term.proj vs ident"
    assert t.diff_sig("under Lean.Parser.Command.declValSimple: «term_<|_» vs Lean.Parser.Term.byTactic") == \
        "under Lean.Parser.Command.declValSimple: «term_<|_» vs Lean.Parser.Term.byTactic"


def test_categories_name_the_path_and_tag_ungrammatical_sites():
    t = _mod()
    ok = {"t": "swap", "eq": True, "eq_p": True}
    assert t.category(ok, False) is None and t.category(ok, True) is None
    m = {"t": "graft", "eq": False, "parses": False, "parse_error": "2:29: unexpected token 'by'; expected command",
         "paren_changed": True, "eq_p": False, "p_parses": True,
         "p_diff": "under choice at #[1]: Lean.Parser.Term.app/2 vs «term{_}»/3", "under_choice": True}
    assert t.category(m, False) == ("[site under a choice node] parse_error [tree needs parens]: "
                                    "unexpected token 'by'; expected command")
    assert t.category(m, True) == "[site under a choice node] mismatch: under choice: Lean.Parser.Term.app vs «term{_}»"
    e = {"t": "strip_null", "removed": 3, "print_error": "format: uncaught backtrack exception", "eq": None,
         "paren_error": "parenthesize: uncaught backtrack exception", "eq_p": None}
    assert t.category(e, False) == "print_error: format: uncaught backtrack exception"
    assert t.category(e, True) == "parenthesizer_error: parenthesize: uncaught backtrack exception"


def _paren(inner):
    return ["node", "Lean.Parser.Term.paren", None, None,
            [["node", "Lean.Parser.Term.hygienicLParen", None, None, [["atom", "(", None, None]]],
             inner, ["atom", ")", None, None]]]


CDOT = ["node", "Lean.Parser.Term.cdot", None, None, [["atom", "·", None, None]]]


def test_a_paren_scopes_a_cdot_only_when_no_nearer_bracket_does():
    t = _mod()
    plus = ["node", "«term_+_»", None, None, [CDOT, ["atom", "+", None, None], ["ident", "x", "x", None, None]]]
    acc = t.collections.Counter()
    t.paren_census(_paren(plus), acc)                      # (· + x)
    assert acc == {"paren": 1, "cdot_scoping": 1}
    acc = t.collections.Counter()
    t.paren_census(_paren(["node", "Lean.Parser.Term.app", None, None,
                           [["ident", "f", "f", None, None], ["node", "null", None, None, [_paren(plus)]]]]), acc)
    assert acc == {"paren": 2, "cdot_scoping": 1}          # (f (· + x)): only the inner paren scopes it


def _module_file(d: Path, mod: str, rows: list[dict]) -> None:
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{mod}.jsonl").write_text(json.dumps({"_module": mod, "status": "ok", "host": "h"}) + "\n" +
                                    "".join(json.dumps(r) + "\n" for r in rows))


def test_end_to_end_rates_and_the_strip_not_applicable_rule(tmp_path):
    t = _mod()
    rows = [{"id": "mut:1", "module": "M", "mutate_status": "ok", "mutate_ms": 3, "donors_parsed": 2,
             "mutants": [
                 {"t": "id", "printed": ":= rfl", "parses": True, "eq": True, "eq_p": True, "eq_p_noguard": True},
                 {"t": "swap", "eq": False, "parses": True, "paren_changed": True, "diff": "under null at #[0]: a/1 vs b/1",
                  "eq_p": True, "eq_p_noguard": False, "guards": 1, "eq_mod_paren": True, "cat": "term"},
                 {"t": "strip_paren", "removed": 0},
                 {"t": "strip_null", "removed": 2, "print_error": "format: uncaught backtrack exception",
                  "eq": None, "eq_p": None, "paren_error": "x"}]}]
    _module_file(tmp_path / "out", "M", rows)
    req = tmp_path / "req.jsonl"
    req.write_text(json.dumps({"id": "mut:1", "stratum": 2, "nodes": 99, "donor_same_module": [True, True]}) + "\n")
    out = tmp_path / "o.json"
    assert t.main(["--dirs", str(tmp_path / "out"), "--requests", str(req), "--out", str(out)]) == 0
    o = json.loads(out.read_text())
    s = o["summary"]
    assert s["id"]["R1"] == 1.0 and s["swap"]["R1"] == 0.0 and s["swap"]["R1_with_parenthesizer"] == 1.0
    sw = o["per_type"]["swap"]
    assert sw["with_parenthesizer"]["R1_before_guards"]["rate"] == 0.0
    assert sw["tree_outside_parser_image"]["rate"] == 1.0 and sw["repairs_fired"]["guards"] == 1
    assert o["per_type"]["strip_paren"]["n_mutants"] == 0
    assert o["per_type"]["strip_paren"]["trees_not_applicable"] == 1
    assert s["strip_null"]["print_error"] == 1.0
    assert o["trees"]["returned"] == 1 and o["trees"]["missing"] == 0
