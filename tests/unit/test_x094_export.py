"""X-094 WP-X1: the exporter's pure half — the Lean context of a declaration, the record, the sets.

The scope walk is what makes `preamble` + `name` + `statement` elaborate where the verifier elaborates the
row (`RowCheck.lean` `checkText`: namespace, `open`s, options, no `variable`s); each rule it applies is
pinned here on a synthetic source. Nothing reads /data.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load(name: str, file: str):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / "x094" / file)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod          # dataclasses resolve postponed annotations through sys.modules
    spec.loader.exec_module(mod)
    return mod


C = _load("x094_contract", "contract.py")
E = _load("x094_export", "export.py")

SRC = """/-
Copyright. -/
module

public import Mathlib.Algebra.Group.Basic
public meta import Mathlib.Tactic.Ring
import all Mathlib.Order.Basic

/-! # doc -/

public section

open Function
open scoped Topology  -- a trailing comment

namespace Foo.Bar

variable {α : Type*} [Monoid α]

section Inner
open Nat
theorem early : True := trivial
end Inner

open Set in
theorem wrapped : True := trivial

/- open Commented -/
-- open AlsoCommented
noncomputable section
set_option linter.unusedVariables false
set_option backward.isDefEq.respectTransparency false in
/-- doc -/
@[simp]
protected theorem target.{u} {β : Sort u} : True := trivial
"""


def test_module_imports_reads_the_header_in_every_module_system_spelling():
    assert E.module_imports(E.blank_doc(SRC)) == ["Mathlib.Algebra.Group.Basic", "Mathlib.Tactic.Ring",
                                                  "Mathlib.Order.Basic"]
    assert E.module_imports("prelude\nimport Init.Core\nimport Init.Data.Nat\n\nnamespace X\n") == \
        ["Init.Core", "Init.Data.Nat"]


def test_blank_doc_removes_nested_and_line_comments_and_keeps_strings():
    s = 'a /- x /- y -/ z -/ b -- c\n"--not" d'
    out = E.blank_doc(s)
    assert len(out) == len(s) and out.splitlines()[0].split() == ["a", "b"]
    assert '"--not" d' in out


def _decl(src: str, name: str) -> tuple[int, int]:
    """(command start, declId start) of `theorem name` in `src`. For `target` the command starts where the
    release puts it: at the `set_option … in` wrapper above the docstring and attribute."""
    did = src.index(name, src.index(f"theorem {name}"))
    start = src.index("set_option backward") if name == "target" else src.index(f"theorem {name}")
    return start, did


def test_scope_preamble_keeps_namespace_opens_and_options_in_force_and_no_variables():
    b = E.blank_doc(SRC)
    s, did = _decl(b, "target")
    pre = E.scope_preamble(b, s, did)
    assert pre == ["open Function", "open scoped Topology", "namespace Foo", "namespace Bar",
                   "set_option linter.unusedVariables false",
                   "set_option backward.isDefEq.respectTransparency false"]
    # a section's `open` ended with it; a commented `open` opens nothing; `variable` is never shown
    assert not any("Nat" in x or "Commented" in x or "variable" in x for x in pre)


def test_an_open_in_wrapper_applies_to_the_next_command_only():
    b = E.blank_doc(SRC)
    w = b.index("theorem wrapped")
    pre = E.scope_preamble(b, w, b.index("wrapped", w))
    assert pre[-1] == "open Set" and "open Nat" not in pre
    s, did = _decl(b, "target")
    assert "open Set" not in E.scope_preamble(b, s, did)


def test_end_closes_every_component_of_a_dotted_namespace():
    src = "namespace A.B\nend A.B\nnamespace C\ntheorem t : True := trivial\n"
    i = src.index("theorem")
    assert E.scope_preamble(src, i, i + len("theorem ")) == ["namespace C"]


def test_written_name_and_universe_line_are_the_verifiers():
    src = "protected theorem target.{u} {β : Sort u} : True"
    did = (src.index("target"), src.index("target") + len("target.{u}"))
    assert E.written_name(src, did) == "target"
    assert E.universe_line(["u_1", "v"]) == "universe u_1 v" and E.universe_line([]) is None


def test_one_line_and_anon_names():
    assert E.one_line("(x₀ : ℕ) :\n    x₀ = x₀") == "(x₀ : ℕ) : x₀ = x₀"
    assert E.anon_name(17) == "η₁₇" and E.anon_name(0) == "η₀"
    assert [E.gold_bucket(n) for n in (1, 7, 8, 15, 16, 23, 24, None)] == \
        ["1-7", "1-7", "8-15", "8-15", "16-23", "16-23", ">=24", None]


def _common(**kw):
    d = dict(pop="v5e_test1000", pin="v5e", target="Foo.Bar.target", c=7, module="Mathlib.X",
             family="mathlib", imports=["Mathlib.X"], preamble="namespace Foo", name="target",
             statement=": True", gold_proof=":= trivial", strata={"bucket": "1-7"})
    d.update(kw)
    return d


BASE = [{"real": "Nat.add_zero", "render": "(x₀ : ℕ) : x₀ + 0 = x₀", "c": 11, "tier": "gold", "handle": 17},
        {"real": "Eq.symm", "render": "…", "c": 12, "tier": "context", "handle": -1}]


def test_records_carry_real_names_under_base_and_handles_under_anon():
    o = E.make_record(cond="OPEN", base=BASE, **_common())
    b = E.make_record(cond="BASE", base=BASE, **_common())
    a = E.make_record(cond="ANON", base=BASE, **_common())
    assert o["base"] == [] and o["anon_map"] == {}
    assert [x["name"] for x in b["base"]] == ["Nat.add_zero", "Eq.symm"] and b["anon_map"] == {}
    # a core slot (handle -1) is a NAMED token for SCMD, so it keeps its real name under ANON too
    assert [x["name"] for x in a["base"]] == ["η₁₇", "Eq.symm"] and a["anon_map"] == {"η₁₇": "Nat.add_zero"}
    assert [x["c"] for x in a["base"]] == [x["c"] for x in b["base"]] == [11, 12]
    assert len({o["prompt_id"], b["prompt_id"], a["prompt_id"]}) == 3
    for r in (o, b, a):
        C.validate_prompt(r)


def test_anon_with_no_randomised_slot_refuses():
    with pytest.raises(E.ExportError):
        E.make_record(cond="ANON", base=[dict(BASE[1])], **_common())


def test_a_malformed_record_refuses_the_export():
    with pytest.raises(ValueError):
        E.make_record(cond="OPEN", base=[], **_common(gold_proof="by simp"))


def test_unique_by_prompt_merges_identical_prompts_across_pins():
    r1 = E.make_record(cond="OPEN", base=[], **_common())
    r2 = E.make_record(cond="OPEN", base=[], **_common(pop="v6b_mathlib", pin="v6b", c=9, gold_proof=":= by trivial"))
    r3 = E.make_record(cond="OPEN", base=[], **_common(statement=": False"))
    u = E.unique_by_prompt([r1, r2, r3])
    assert len(u) == 2
    assert u[r1["prompt_id"]]["occurrences"] == [["v5e_test1000", "v5e", "Foo.Bar.target"],
                                                 ["v6b_mathlib", "v6b", "Foo.Bar.target"]]
    rep = E.overlap_report([r1], [r2])
    assert rep["targets_in_both"] == 1 and rep["same_prompt"] == 1


def test_pilot_rule_is_one_rng_over_sorted_keys_v5e_first():
    import random
    a_keys = [f"a{i}" for i in range(100)]
    b_keys = [f"b{i}" for i in range(80)]
    a, b = E.pilot_targets(reversed(a_keys), b_keys)
    rng = random.Random(20261029)
    assert a == rng.sample(sorted(a_keys), 25) and b == rng.sample(sorted(b_keys), 25)
    assert (a, b) == E.pilot_targets(a_keys, reversed(b_keys))


def test_a_captured_slot_name_is_shown_and_back_translated_root_qualified():
    # `map_add` inside `namespace AddMonoidHom` resolves to `AddMonoidHom.map_add`: SCMD's decoder writes
    # `_root_.map_add`, so BASE shows it so and ANON maps the handle back to it (the first ANON gold pass
    # lost 8 of 997 v5e golds to plain names)
    from scmd.data.view.decode2 import bare_resolver
    ok = bare_resolver({"AddMonoidHom.map_add", "map_add"}.__contains__, ["AddMonoidHom"])
    full = "map_add"
    spelled = full if ok(full) else "_root_." + full
    base = [{"real": spelled, "full": full, "render": "…", "c": 5, "tier": "gold", "handle": 9}]
    b = E.make_record(cond="BASE", base=base, **_common())
    a = E.make_record(cond="ANON", base=base, **_common())
    assert b["base"][0]["name"] == "_root_.map_add" and b["base"][0]["full"] == "map_add"
    assert a["anon_map"] == {"η₉": "_root_.map_add"}
    assert C.back_translate(":= η₉ x", a["anon_map"]).source == ":= _root_.map_add x"


# ── amendment 2: the OPEN file prefix ─────────────────────────────────────────────────────────────

def test_header_end_and_the_prefix_cut_before_the_targets_own_wrappers_docstring_and_attributes():
    b = E.blank_doc(SRC)
    he = E.header_end(b)
    assert SRC[:he].rstrip().endswith("import all Mathlib.Order.Basic")
    s = SRC.index("set_option backward")            # the release's decl start for `target`
    fp, trunc = E.file_prefix(SRC, he, s)
    assert not trunc and fp.startswith("/-! # doc -/") and fp.endswith("set_option linter.unusedVariables false")
    assert "/-- doc -/" not in fp and "@[simp]" not in fp and "theorem target" not in fp
    assert "theorem early : True := trivial" in fp     # the earlier declarations ARE shown


def test_front_truncation_keeps_the_last_limit_characters_from_a_line_boundary():
    src = "".join(f"line {i:04d}\n" for i in range(100))        # 10 chars a line
    fp, trunc = E.file_prefix(src, 0, len(src), limit=95)
    assert trunc and fp.startswith("line ") and len(fp) <= 95 and fp.endswith("line 0099")
    assert fp.split("\n")[0] == "line 0091"
    assert E.file_prefix(src, 0, len(src), limit=10_000) == (src.rstrip(), False)


def test_only_open_records_carry_the_prefix():
    o = E.make_record(cond="OPEN", base=BASE, file_prefix="theorem early : True := trivial",
                      file_prefix_truncated=False, **_common())
    b = E.make_record(cond="BASE", base=BASE, file_prefix="theorem early : True := trivial", **_common())
    n = E.make_record(cond="OPEN", base=BASE, **_common())
    assert o["file_prefix"] and b["file_prefix"] == "" and n["file_prefix"] == ""
    assert o["prompt_id"] != n["prompt_id"] and C.PREFIX_HEAD in C.render_lean_file(o)


def test_the_leak_check_names_a_shown_declaration_and_tolerates_a_cited_earlier_lemma():
    def rec(prefix, gold):
        return E.make_record(cond="OPEN", base=[], file_prefix=prefix, **_common(gold_proof=gold))
    clean = E.leak_check(rec("theorem early : True := trivial\n", ":= early"))
    assert clean["gold_in_render"] and clean["gold_trivial"] and not clean["leak"]
    shown = E.leak_check(rec("theorem target : True := by\n  exact early_and_more_stuff_here\n",
                             ":= by\n  exact early_and_more_stuff_here"))
    assert shown["decl_in_render"] and shown["gold_in_render"] and not shown["gold_trivial"] and shown["leak"]
    assign = E.leak_check(rec("instance : Foo where\n  target := 1\n", ":= trivial"))
    assert assign["name_assign"] and assign["leak"]
    src_val = E.leak_check(rec("lemma other : True := by\n  simp [a, b, c, d, e, f, g]\n", ":= trivial"),
                           source_value=":= by\n  simp [a, b, c, d, e, f, g]")
    assert src_val["source_value_in_render"] and src_val["leak"]
