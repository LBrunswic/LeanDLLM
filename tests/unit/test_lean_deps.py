"""Source-level dependency resolution: the lexer, Lean's name-resolution rule, and the binder rule.

Three claims carry S3, and each has its own section below:

  1. The lexer agrees with Lean's parser about what an identifier is. Validated against the whole
     536,783-row name table in the `cpu` tier — a property test with a real population rather than a
     handful of cases someone thought of.
  2. Resolution follows Lean's rule, including the `protected` exception that `open` cannot cross.
     Getting that wrong picks a real but WRONG constant, silently.
  3. A local hypothesis can never reach `deps`. `config/gates.toml` pre-registers
     `local_hyps_in_deps_max = 0`, and Appendix A4 records that the v1 extractor failed exactly here.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scmd.lean.ambient import NameUniverse
from scmd.lean.deps import (Atom, Scopes, ident_atoms, is_id_first, is_id_rest, lean_atoms,
                            local_binders, namespace_of, parse_opens, resolve, resolve_deps)
from scmd.lean.tactics import LineIndex

ROWS = [
    ("le_trans", "Mathlib.Order.Defs.PartialOrder", "t"),
    ("add_comm", "Mathlib.Algebra.Group.Defs", "t"),
    ("sq", "Mathlib.Algebra.Group.Defs", "."),
    ("abs", "Mathlib.Algebra.Order.AbsoluteValue", "."),
    ("Nat.add_comm", "Init.Data.Nat.Basic", "Pt"),
    ("Nat.succ_le_of_lt", "Init.Data.Nat.Basic", "t"),
    ("Nat.foo_bar", "Mathlib.Data.Nat.Extra", "t"),
    ("Finset.card_le_card", "Mathlib.Data.Finset.Card", "t"),
    ("Finset.val_le_iff", "Mathlib.Data.Finset.Basic", "t"),
    ("Iff.mp", "Init.Core", "t"),
    ("Mine.helper", "Mathlib.Mine", "pt"),
    ("Outer.thing", "Mathlib.Outer", "t"),
    ("symm", "Mathlib.Order.Antisymmetrization", "t"),
    ("Function.apply_update", "Mathlib.Logic.Function.Basic", "t"),
]


@pytest.fixture
def u() -> NameUniverse:
    return NameUniverse.from_rows(ROWS)


# ══ 1. the lexer ═════════════════════════════════════════════════════════════════════════════════
def test_ascii_greek_letterlike_and_subscripts_are_identifier_characters():
    assert is_id_first("a") and is_id_first("_") and is_id_first("ℕ") and is_id_first("δ")
    assert is_id_rest("'") and is_id_rest("!") and is_id_rest("?") and is_id_rest("₂")


def test_lambda_pi_and_sigma_are_notation_not_letters():
    """Lean excludes exactly these three from `isLetterLike`; they are binders, not name characters."""
    for ch in ("λ", "Π", "Σ"):
        assert not is_id_first(ch), ch


def test_char_isalpha_would_be_too_permissive():
    """`Char.isAlpha` is ASCII-only in Lean. A Unicode-wide test accepts names the parser rejects.

    `Ē` (U+0112) is a Latin capital with macron: `str.isalpha()` is True, Lean's `isLetterLike` is
    False. This is the exact character behind the one name in 536,783 that does not round-trip.
    """
    assert "Ē".isalpha()
    assert not is_id_first("Ē")


@pytest.mark.parametrize("src,expected", [
    ("exact Nat.le_add_right n k", ["exact", "Nat.le_add_right", "n", "k"]),
    ("simp only [Finset.card_le_card, h]", ["simp", "only", "Finset.card_le_card", "h"]),
    ("exact h.1", ["exact", "h"]),                       # numeric projection stops the name
    ("foo. bar", ["foo", "bar"]),                        # a trailing dot is not a name component
    ("Option.get! xs", ["Option.get!", "xs"]),           # `!` is an id-rest character
    ("List.find? p", ["List.find?", "p"]),
    ("ContinuousAt.comp₂ f", ["ContinuousAt.comp₂", "f"]),
    ("exact h'", ["exact", "h'"]),
    ("«weird name».foo", ["«weird name».foo"]),
])
def test_the_lexer_tokenises_real_lean(src, expected):
    assert [a.text for a in lean_atoms(src)] == expected


def test_comments_are_not_scanned_for_identifiers():
    """Lean prose contains Lean. `LSeries.LSeriesSummable_logMul_and_hasDerivAt` opens its proof with
    `-- … summable at some real \\`x < re s\\``, and under that file's `open Complex` the word `re` in
    that sentence is the real premise `Complex.re`. The elaborator never sees it."""
    assert [a.text for a in lean_atoms("-- summable at real x < re s\n  exact foo")] \
        == ["exact", "foo"]


def test_block_comments_nest_the_way_lean_nests_them():
    """`Mathlib/Data/Nat/Squarefree.lean` disables 180 lines with one `/-`. A `find('-/')` scan stops
    at the first inner terminator and reads the rest of the block as source."""
    assert [a.text for a in lean_atoms("/- outer /- inner -/ le_trans -/ exact foo")] \
        == ["exact", "foo"]


def test_skipping_comments_does_not_move_the_offsets():
    src = "-- le_trans\n  exact Nat.foo_bar h"
    for a in lean_atoms(src):
        assert src[a.char_start:a.char_end] == a.text


def test_string_literals_are_not_scanned_for_identifiers():
    """A `decide := by native_decide` message or a `Try this:` string must not manufacture premises."""
    assert [a.text for a in lean_atoms('exact foo "le_trans bar" baz')] == ["exact", "foo", "baz"]


def test_atom_offsets_point_at_the_source():
    src = "  exact Nat.foo_bar h"
    for a in lean_atoms(src):
        assert src[a.char_start:a.char_end] == a.text


@pytest.mark.cpu_int
def test_the_lexer_round_trips_the_names_the_environment_declares():
    """THE property test: lexing a declared name must yield that name and nothing else.

    Run over the whole 536,783-row table at S3 (see `reports/S3-M1-lean.md`), where the result was
    536,782 of 536,783; the committed fixture is a deterministic subsample so the `cpu` tier can
    reproduce the claim without a 38 MB artifact — every 6th non-ASCII name, because those are the
    character-class probes, plus every 120th plain name, plus the one exception.

    That exception is `Field.Emb.Cardinal.termĒ`, which `notation "Ē" => …` GENERATES via
    `Name.str`. `Ē` (U+0112) is in none of Lean's letter-like ranges, so the name can be stored but
    could only be *written* as `«termĒ»` — the lexer refusing it reproduces the parser rather than
    failing to keep up with it.
    """
    path = Path(__file__).resolve().parent.parent / "fixtures" / "lean_names_sample.txt"
    names = [n for n in path.read_text(encoding="utf-8").splitlines() if n]
    assert len(names) > 7000, "the name sample looks truncated"
    assert sum(1 for n in names if any(ord(c) > 127 for c in n)) > 3000
    bad = [n for n in names if [a.text for a in lean_atoms(n)] != [n]]
    assert bad == ["Field.Emb.Cardinal.termĒ"], bad[:10]


# ══ 2. resolution ════════════════════════════════════════════════════════════════════════════════
def test_the_namespace_is_taken_exactly_never_reconstructed():
    """S2 measured that `end` produces no `CommandInfo`, so a namespace STACK is not recoverable.

    `full_name` minus its last component is, and it is exact.
    """
    assert namespace_of("Nat.Prime.foo", "foo") == "Nat.Prime"
    assert namespace_of("foo", "foo") == ""


def test_a_dotted_declaration_name_opens_its_own_namespace():
    """`theorem Nat.foo` written at the ROOT is still inside `Nat` for the length of its body.

    Measured against the REPL at `0cc6026`: after `theorem Foo.a : True := trivial`,
    `theorem Foo.b : True := a` is CLEAN and `theorem b2 : True := a` reports
    `Unknown identifier 'a'`. An earlier rule read the namespace as `full_name` minus `source_name`
    and returned `""` here. The gold-proof oracle refuted it —
    `Mathlib/NumberTheory/Height/MvPolynomial.lean` writes `private lemma Height.iSup_fun_eq_max`
    with no `namespace` command in the file at all, and its proof cites bare `max_eq_iSup`, which is
    `Height.max_eq_iSup` and resolves no other way.
    """
    assert namespace_of("Nat.foo", "Nat.foo") == "Nat"
    assert namespace_of("Profinite.NobelingProof.GoodProducts.linearIndependentAux",
                        "GoodProducts.linearIndependentAux") == \
        "Profinite.NobelingProof.GoodProducts"
    assert Scopes(namespace="Foo.Bar").namespace_prefixes == ("Foo.Bar", "Foo")


def test_the_enclosing_namespace_beats_the_root(u):
    """Inside `namespace Nat`, `foo_bar` means `Nat.foo_bar` even if a root `foo_bar` exists."""
    s = Scopes(namespace="Nat", opens=())
    r = resolve("foo_bar", s, u)
    assert r is not None and r.name == "Nat.foo_bar" and r.via == "namespace"


def test_open_resolves_a_bare_name(u):
    s = Scopes(namespace="", opens=("Finset",))
    r = resolve("card_le_card", s, u)
    assert r is not None and r.name == "Finset.card_le_card" and r.via == "open"


def test_open_cannot_reach_a_protected_name(u):
    """THE quiet one. `Nat.add_comm` is protected, so `open Nat` + `add_comm` means ROOT `add_comm`.

    A resolver without the flag returns `Nat.add_comm` — a real constant, a plausible premise, and
    the wrong one. No error is ever raised; the dependency set is simply not what the source said.
    """
    s = Scopes(namespace="", opens=("Nat",))
    r = resolve("add_comm", s, u)
    assert r is not None and r.name == "add_comm" and r.via == "root"


def test_the_enclosing_namespace_still_reaches_a_protected_name(u):
    """`protected` blocks `open`, not the namespace itself."""
    s = Scopes(namespace="Nat", opens=())
    r = resolve("add_comm", s, u)
    assert r is not None and r.name == "Nat.add_comm"


def test_root_escape_is_honoured(u):
    s = Scopes(namespace="Nat", opens=())
    r = resolve("_root_.add_comm", s, u)
    assert r is not None and r.name == "add_comm" and r.via == "explicit"
    assert resolve("_root_.nonexistent", s, u) is None


def test_a_dotted_token_falls_back_to_its_longest_resolving_prefix(u):
    """`Finset.val_le_iff.mpr` is a written reference to `Finset.val_le_iff` with `.mpr` applied."""
    s = Scopes(namespace="", opens=("Finset",))
    r = resolve("val_le_iff.mpr", s, u)
    assert r is not None and r.name == "Finset.val_le_iff" and r.via == "prefix"


def test_a_private_name_resolves_only_inside_its_own_module(u):
    inside = Scopes(namespace="", opens=(), module="Mathlib.Mine")
    outside = Scopes(namespace="", opens=(), module="Mathlib.Other")
    assert resolve("Mine.helper", inside, u) is not None
    assert resolve("Mine.helper", outside, u) is None


def test_used_constants_break_a_tie_but_never_invent_a_resolution(u):
    """The file-level `open` list over-approximates; the elaborator's own answer settles the choice."""
    s = Scopes(namespace="Nat", opens=("Finset",))
    assert resolve("nope_not_a_name", s, u, prefer=frozenset({"anything"})) is None


def test_parse_opens_reads_a_declarations_own_prefix():
    assert parse_opens("open Nat Finset in") == ("Nat", "Finset")
    assert parse_opens("open scoped Topology in") == ("Topology",)
    assert parse_opens("set_option maxHeartbeats 400000 in") == ()
    # `open Foo (a b)` imports only the listed names, so `Foo` is not a namespace to search.
    assert parse_opens("open Foo (a b) in") == ("Foo",)


# ══ 3. the binder rule ═══════════════════════════════════════════════════════════════════════════
def test_a_binder_shadows_a_real_premise_and_is_counted(u):
    """`sq` is a genuine Mathlib constant AND a plausible local name. The local wins.

    `shadowed` records that it would have become a premise — that count IS Appendix A4's over-count.
    """
    atoms = [Atom("sq", 0, is_binder=True), Atom("sq", 10), Atom("le_trans", 20)]
    r = resolve_deps(full_name="M.thm", source_name="thm", module="Mathlib.M",
                     atoms=atoms, universe=u)
    assert r.deps == ("le_trans",)
    assert r.shadowed == ("sq",)
    assert "sq" not in r.deps


def test_dot_notation_on_a_local_is_not_a_premise(u):
    """`hs.card_le_card` reaches a constant through `hs`'s TYPE; no constant is written.

    §3.1(a) counts identifiers written in the proof text, and Appendix A4 names this as one of the
    two things v1 over-counted. `verify.py` must make the same call or the gold oracle drops below 1.
    """
    atoms = [Atom("hs", 0, is_binder=True), Atom("hs.card_le_card", 10)]
    r = resolve_deps(full_name="M.thm", source_name="thm", module="Mathlib.M",
                     atoms=atoms, universe=u)
    assert r.deps == ()
    assert r.dot_on_local == ("hs.card_le_card",)


def test_ambient_constants_are_resolved_but_never_premises(u):
    atoms = [Atom("Nat.succ_le_of_lt", 0), Atom("le_trans", 20)]
    r = resolve_deps(full_name="M.thm", source_name="thm", module="Mathlib.M",
                     atoms=atoms, universe=u)
    assert r.deps == ("le_trans",)
    assert r.ambient == ("Nat.succ_le_of_lt",)


def test_tactic_tokens_never_become_premises(u):
    atoms = [Atom("simp", 0), Atom("exact", 5), Atom("le_trans", 12)]
    r = resolve_deps(full_name="M.thm", source_name="thm", module="Mathlib.M",
                     atoms=atoms, universe=u)
    assert r.deps == ("le_trans",)


def test_deps_are_deduplicated_by_CONSTANT_not_by_written_token(u):
    """v1 counted `Nat.add_comm` and a bare `add_comm` as two dependencies. They can be one constant."""
    atoms = [Atom("add_comm", 0), Atom("_root_.add_comm", 10)]
    r = resolve_deps(full_name="M.thm", source_name="thm", module="Mathlib.M",
                     atoms=atoms, universe=u)
    assert r.deps == ("add_comm",)


def test_confirmed_and_unconfirmed_split_on_the_elaborators_own_answer(u):
    """An unfired `simp [foo]` argument is written, so it is a dep, but leaves no trace in the term."""
    atoms = [Atom("le_trans", 0), Atom("abs", 10)]
    r = resolve_deps(full_name="M.thm", source_name="thm", module="Mathlib.M", atoms=atoms,
                     universe=u, used_constants={"le_trans"})
    assert r.confirmed == ("le_trans",)
    assert r.unconfirmed == ("abs",)


def test_no_binder_name_can_ever_appear_in_deps(u):
    """The hard gate, stated as the property it is: `deps ∩ binders = ∅`, whatever the input."""
    atoms = [Atom(t, i * 8, is_binder=(i % 2 == 0))
             for i, t in enumerate(["sq", "abs", "le_trans", "sq", "add_comm", "abs"])]
    r = resolve_deps(full_name="M.thm", source_name="thm", module="Mathlib.M",
                     atoms=atoms, universe=u)
    assert set(r.deps).isdisjoint(set(r.binders))


# ══ the local-binder accelerator (never load-bearing; see the module docstring) ═══════════════════
def test_local_binders_finds_statement_and_tactic_binders():
    names = local_binders("theorem foo (n k : Nat) (h : 0 < n) : n <= n + k",
                          "by\n  intro a b\n  obtain ⟨p, q⟩ := h\n  exact le_trans a b")
    for expected in ("n", "k", "h", "a", "b", "p", "q"):
        assert expected in names, expected


def test_local_binders_over_collects_rather_than_under_collects():
    """The safe direction: a missed rejection costs a REPL call, a wrong admission costs the score."""
    names = local_binders("theorem foo (sq : Nat) : sq = sq", "by rfl")
    assert "sq" in names


# ══ dot notation on a TERM: the lexer has to agree with the parser ═══════════════════════════════
def test_a_projection_on_a_parenthesised_term_is_not_a_written_name():
    """`(f x).symm` reaches `Eq.symm` through the term's TYPE, exactly as `h.symm` does through a
    local's. The parser emits no `ident` node for it; the lexer must mark it so.

    Measured: without this, the root premise `symm` was reported as a citation in 5 of 200 gold
    proofs, each of which then failed the oracle against its own extracted `BASE`."""
    atoms = {a.text: a for a in lean_atoms("funext fun j => (apply_update f i x j).symm")}
    assert atoms["symm"].dot_on_term
    assert not atoms["apply_update"].dot_on_term
    assert not atoms["funext"].dot_on_term


def test_a_leading_dot_constructor_is_not_a_written_name():
    """`.intro` resolves through the EXPECTED type; nothing names a constant."""
    atoms = {a.text: a for a in lean_atoms("exact .intro h")}
    assert atoms["intro"].dot_on_term


def test_a_dotted_full_name_is_one_atom_and_is_written():
    """`Finset.card_le_card` is a real written reference and must not be confused with the above."""
    atoms = lean_atoms("exact Finset.card_le_card h")
    assert [a.text for a in atoms] == ["exact", "Finset.card_le_card", "h"]
    assert not any(a.dot_on_term for a in atoms)


def test_a_term_projection_never_reaches_the_dependency_set(u):
    r = resolve_deps(full_name="Function.update_smul", source_name="update_smul",
                     module="Mathlib.Algebra.Group.Action.Pi",
                     atoms=lean_atoms("funext fun j => (apply_update f i x j).symm"),
                     universe=u)
    assert "symm" not in r.deps
    assert "symm" in r.dot_on_local


# ══ infotree ident extraction ════════════════════════════════════════════════════════════════════
def _node(kind, stx_kind, line, col, eline, ecol, is_binder=False):
    return {"kind": kind, "children": [],
            "node": {"isBinder": is_binder,
                     "stx": {"kind": stx_kind,
                             "range": {"start": {"line": line, "column": col},
                                       "finish": {"line": eline, "column": ecol}}}}}


def test_macro_expansion_nodes_are_dropped_because_notation_writes_no_identifier():
    """A `TermInfo` `ident` whose RANGE covers `a ↔ b` is `Iff` arriving through notation.

    Measured on `Mathlib/Logic/Lemmas.lean`: `Iff` over `((a ↔ b) ↔ c) ↔ …`, `Iff.intro` over a whole
    `⟨…⟩` proof body, `dite` over `by_cases hp : p`. Taking those at face value put entire proof
    bodies into the token stream.
    """
    src = "theorem t : a ↔ b := foo"
    idx = LineIndex(src)
    nodes = [_node("TermInfo", "ident", 1, 12, 1, 17),    # `a ↔ b` — macro artefact
             _node("TermInfo", "ident", 1, 21, 1, 24)]    # `foo` — genuinely written
    atoms, n_macro = ident_atoms(nodes, src, idx, char_start=0, char_end=len(src))
    assert [a.text for a in atoms] == ["foo"]
    assert n_macro == 1


def test_only_nodes_inside_the_requested_range_are_returned():
    src = "theorem t : P := by exact foo"
    idx = LineIndex(src)
    nodes = [_node("TermInfo", "ident", 1, 12, 1, 13),    # `P`, in the statement
             _node("TermInfo", "ident", 1, 26, 1, 29)]    # `foo`, in the proof
    atoms, _ = ident_atoms(nodes, src, idx, char_start=17, char_end=len(src))
    assert [a.text for a in atoms] == ["foo"]


def test_is_binder_travels_from_the_elaborator():
    src = "fun x => x"
    idx = LineIndex(src)
    nodes = [_node("TermInfo", "ident", 1, 4, 1, 5, is_binder=True),
             _node("TermInfo", "ident", 1, 9, 1, 10)]
    atoms, _ = ident_atoms(nodes, src, idx, char_start=0, char_end=len(src))
    assert [(a.text, a.is_binder) for a in atoms] == [("x", True), ("x", False)]


def test_non_ident_and_non_term_nodes_are_ignored():
    src = "theorem t : P := foo"
    idx = LineIndex(src)
    nodes = [_node("TacticInfo", "ident", 1, 17, 1, 20),
             _node("TermInfo", "Lean.Parser.Term.app", 1, 17, 1, 20)]
    atoms, n_macro = ident_atoms(nodes, src, idx, char_start=0, char_end=len(src))
    assert atoms == [] and n_macro == 0
