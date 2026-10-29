"""X-094: the shared contract — the one render, the one extractor, the ANON back-translation.

The extractor's failure modes are each named and tested, because an extractor that silently returns the
wrong span reads exactly like a model that failed (X-022's lesson). The `:=`-inside-a-binder case is the
bug the regex X-022 copied from scmd-bench had.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("x094_contract", ROOT / "tools" / "x094" / "contract.py")
C = importlib.util.module_from_spec(_spec)
sys.modules["x094_contract"] = C          # dataclasses resolve postponed annotations through sys.modules
_spec.loader.exec_module(C)


def _rec(cond="OPEN", base=(), anon_map=None):
    r = {"pop": "v5e_test1000", "pin": "v5e", "cond": cond, "target": "Foo.bar", "c": 7, "module": "Mathlib.X",
         "family": "mathlib", "imports": ["Mathlib.Data.Nat.Basic"], "preamble": "namespace Foo\nopen Nat",
         "name": "Foo.bar", "statement": "(x₀ : ℕ) : x₀ + 0 = x₀", "base": list(base),
         "anon_map": dict(anon_map or {}), "gold_proof": ":= Nat.add_zero x₀", "strata": {}}
    r["prompt_id"] = C.prompt_id(r)
    return r


def test_render_shows_context_premises_and_the_canonical_statement():
    r = _rec("BASE", base=[{"name": "Nat.add_zero", "render": "(n : ℕ) : n + 0 = n", "kind": "gold"}])
    C.validate_prompt(r)
    src = C.render_lean_file(r)
    assert src.startswith("import Mathlib.Data.Nat.Basic\n\nnamespace Foo\nopen Nat\n")
    assert "-- Nat.add_zero (n : ℕ) : n + 0 = n" in src
    assert "theorem Foo.bar (x₀ : ℕ) : x₀ + 0 = x₀ := by\n  sorry" in src
    assert "Premises" not in C.render_lean_file(_rec())


def test_prompt_id_is_a_content_address_shared_across_pins_and_targets():
    a, b = _rec(), dict(_rec(), pin="v6b", pop="v6b_mathlib", target="other")
    assert C.prompt_id(a) == C.prompt_id(b)
    assert C.prompt_id(a) != C.prompt_id(dict(a, statement="(x₀ : ℕ) : 0 + x₀ = x₀"))


@pytest.mark.parametrize("bad", [dict(cond="OPEN", base=[{"name": "a", "render": "b"}]),
                                 dict(cond="BASE", base=[]), dict(gold_proof="by simp")])
def test_validate_refuses_malformed_records(bad):
    r = dict(_rec(), **bad)
    r["prompt_id"] = C.prompt_id(r)
    with pytest.raises(ValueError):
        C.validate_prompt(r)


def test_extract_takes_the_named_declaration_from_the_last_block():
    reply = ("Plan...\n```lean\ntheorem other : True := trivial\n```\nFinal:\n```lean4\n"
             "theorem helper : 1 = 1 := rfl\n\ntheorem Foo.bar (x₀ : ℕ) : x₀ + 0 = x₀ := by\n  simp\n```\n")
    e = C.extract_proof(reply, "Foo.bar")
    assert (e.reason, e.text, e.name_match) == ("ok", ":= by\n  simp", True)


def test_extract_skips_an_assign_inside_a_binder_and_stops_at_the_next_command():
    reply = "```lean\ntheorem bar (f : ℕ → ℕ := id) : f 0 = f 0 := rfl\n\nexample : True := trivial\n```"
    e = C.extract_proof(reply, "Foo.bar")
    assert e.text == ":= rfl" and e.name_match


@pytest.mark.parametrize("reply,reason", [("no code at all", "no_block"),
                                          ("```lean\n-- nothing\n```", "no_decl"),
                                          ("```lean\ntheorem Foo.bar : True\n```", "no_assign"),
                                          ("```lean\ntheorem Foo.bar : True := by\n  sorry\n```", "sorry")])
def test_every_extraction_failure_is_named(reply, reason):
    e = C.extract_proof(reply, "Foo.bar")
    assert e.text is None and e.reason == reason


def test_back_translate_is_atom_level_and_counts_what_it_withholds():
    bt = C.back_translate("by\n  rw [hslot, hslot.symm]\n  exact hslot2 zz", {"hslot": "Nat.add_zero", "zz": "Nat.zero"})
    assert bt.source == "by\n  rw [Nat.add_zero, Nat.add_zero.symm]\n  exact hslot2 Nat.zero"
    assert bt.n_replaced == 3 and bt.withheld == ()


def test_extract_takes_equation_compiler_alternatives_and_where_values():
    # the U-1 gold path (2026-10-29): 6 of v5e's 1,000 gold proofs are `|` alternatives and 4 are `where`
    alt = "```lean\ntheorem Foo.bar (x₀ : ℕ) : x₀ + 0 = x₀\n  | 0 => rfl\n  | x₁ + 1 => by\n    have h := 1\n    simp\n```"
    e = C.extract_proof(alt, "Foo.bar")
    assert (e.reason, e.name_match) == ("ok", True)
    assert e.text == "| 0 => rfl\n  | x₁ + 1 => by\n    have h := 1\n    simp"
    wh = "```lean\ntheorem bar : Iff A B\nwhere\n  mp h₀ := h₀\n  mpr h₀ := h₀\n```"
    assert C.extract_proof(wh, "Foo.bar").text == "where\n  mp h₀ := h₀\n  mpr h₀ := h₀"


def test_an_absolute_value_is_not_an_alternative_and_a_primed_name_matches():
    reply = ("```lean\ntheorem helper : True := trivial\n\ntheorem bar' (x₀ : ℝ) :\n    |x₀| = |x₀| := by\n"
             "  rfl\n```")
    e = C.extract_proof(reply, "Foo.bar'")
    assert (e.text, e.name_match) == (":= by\n  rfl", True)


@pytest.mark.parametrize("gold", [":= rfl", "| 0 => rfl", "where\n  mp := id", "\n  := rfl"])
def test_validate_accepts_every_value_form_the_verifier_splices(gold):
    r = dict(_rec(), gold_proof=gold)
    r["prompt_id"] = C.prompt_id(r)
    C.validate_prompt(r)


def test_a_statement_holding_its_own_assign_or_alternative_is_read_past():
    # the U-1 gold path (2026-10-29): ns_euler 2, init 3, std 3 golds were cut inside their statements
    have = ": have x₁ : ℕ → ℕ := fun x₂ ↦ x₂;\n  ∀ x₃, x₁ x₃ = x₃"
    alt = ": x₀.getD 0 =\n  match x₀ with\n  | Option.some x₄ => x₄\n  | Option.none => 0"
    for st, proof in ((have, ":= by\n  intro x₃\n  rfl"), (alt, ":= by\n  cases x₀ <;> rfl")):
        reply = f"```lean\ntheorem Foo.bar {st} {proof}\n```"
        assert C.extract_proof(reply, "Foo.bar", st).text == proof
        assert C.extract_proof(reply, "Foo.bar").text != proof          # the statement-blind scan stops early
    # a reply that altered the statement falls back to the scan from the name
    r = "```lean\ntheorem Foo.bar : True := trivial\n```"
    assert C.extract_proof(r, "Foo.bar", have).text == ":= trivial"


# ── amendment 2: OPEN shows the file's earlier source ─────────────────────────────────────────────

PREFIX = "namespace Foo\nopen Nat\n\ntheorem helper (n : ℕ) : n = n := rfl\n"


def _open_with(prefix, truncated=False, preamble="namespace Foo\nopen Nat\nset_option maxHeartbeats 0\nuniverse u_1"):
    r = dict(_rec(), file_prefix=prefix, file_prefix_truncated=truncated, preamble=preamble)
    r["prompt_id"] = C.prompt_id(r)
    return r


def test_an_open_prefix_is_rendered_verbatim_and_the_preamble_only_where_the_prefix_cannot_carry_it():
    r = _open_with(PREFIX)
    C.validate_prompt(r)
    src = C.render_lean_file(r)
    assert src.startswith("import Mathlib.Data.Nat.Basic\n\n" + C.PREFIX_HEAD + "\n" + PREFIX.rstrip())
    # namespace/open are carried by the prefix and not repeated; the declaration's own wrapper and the
    # checker's universe line are not, so they are code
    assert src.count("namespace Foo") == 1 and src.count("open Nat") == 1
    assert "\nset_option maxHeartbeats 0\nuniverse u_1\n\ntheorem Foo.bar" in src
    assert C.PREFIX_OMITTED not in src and C.PREFIX_SCOPE not in src
    assert src.endswith(f"theorem Foo.bar {r['statement']} := by\n  sorry\n")


def test_a_truncated_prefix_says_so_and_gives_the_scope_as_comments():
    r = _open_with("theorem helper (n : ℕ) : n = n := rfl\nuniverse u_1\n", truncated=True)
    src = C.render_lean_file(r)
    head = "\n".join([C.PREFIX_HEAD, C.PREFIX_OMITTED, "theorem helper"])
    assert head in src
    assert "\n".join([C.PREFIX_SCOPE, "-- namespace Foo", "-- open Nat", "-- set_option maxHeartbeats 0",
                      "-- universe u_1"]) in src
    # the visible prefix declares u_1, so no second `universe` command; nothing else becomes code
    assert "\nuniverse u_1\n\ntheorem Foo.bar" not in src and "\nset_option maxHeartbeats 0" not in src
    assert src.endswith(":= by\n  sorry\n")


def test_prefix_ids_and_the_validation_rules():
    plain = _rec()
    assert "file_prefix" not in plain and C.prompt_id(plain) == C.prompt_id(dict(plain, file_prefix="",
                                                                               file_prefix_truncated=False))
    assert C.prompt_id(_open_with(PREFIX)) != C.prompt_id(_open_with(PREFIX, truncated=True))
    for bad in (dict(cond="BASE", base=[{"name": "a", "render": "b"}], file_prefix=PREFIX),
                dict(file_prefix="", file_prefix_truncated=True), dict(file_prefix=7)):
        r = dict(_rec(), **bad)
        r["prompt_id"] = C.prompt_id(r)
        with pytest.raises(ValueError):
            C.validate_prompt(r)
