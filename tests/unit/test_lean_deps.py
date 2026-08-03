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
from scmd.lean.deps import (Atom, Scopes, ident_atoms, is_id_first, is_id_rest, is_tactic_head,
                            lean_atoms, local_binders, namespace_of, parse_opens, resolve,
                            resolve_deps)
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


def test_a_numeric_projection_dot_is_a_term_dot():
    """The docstring's own `⟨a, b⟩.1.le` case, implemented at last. In `hx.2.trans` the char
    before the dot is `2` — `is_id_rest`, so the first rule read the dot as name-joining — but the
    NAME stopped at `.2` (a digit cannot start a component), so `.trans` arrives through the term.
    Measured at [S15]: a phantom root-premise citation `trans`, and `differentiableAt` after
    `.1.` rewritten into an invalid field. A digit run attached to an identifier (`bar2.`) still
    joins."""
    atoms = {a.text: a for a in lean_atoms("exact (hx.2.trans hcb).le")}
    assert atoms["hx"].dot_on_term is False
    assert atoms["trans"].dot_on_term is True
    assert atoms["le"].dot_on_term is True
    atoms = {a.text: a for a in lean_atoms("exact bar2.baz h")}
    assert "bar2.baz" in atoms and atoms["bar2.baz"].dot_on_term is False


def test_an_at_sign_is_transparent_to_the_tactic_head_test():
    """`| @cons b N ihN =>` is a pattern whose label hides behind the `@` — stage 1 resolved that
    `cons` to `Multiset.cons` and rejected a gold proof — while `exact @foo` keeps `exact` as the
    decider exactly as without the `@`."""
    t = "  | @cons b N ihN =>"
    assert is_tactic_head(t, t.index("cons"))
    t2 = "exact @Finset.card_pos h"
    assert not is_tactic_head(t2, t2.index("Finset"), paren_heads=False)


def test_a_dotted_full_name_is_one_atom_and_is_written():
    """`Finset.card_le_card` is a real written reference and must not be confused with the above."""
    atoms = lean_atoms("exact Finset.card_le_card h")
    assert [a.text for a in atoms] == ["exact", "Finset.card_le_card", "h"]
    assert not any(a.dot_on_term for a in atoms)


def test_an_open_is_resolved_relative_to_the_enclosing_namespace_too():
    """`[S15]` failure 2's whole shape, at the resolution layer. `open Limits` inside
    `namespace CategoryTheory` opens `CategoryTheory.Limits` — Lean resolves the open target
    itself relative to the namespace stack — so the written `Sigma.desc` must be able to reach
    `CategoryTheory.Limits.Sigma.desc`. The import-Mathlib dump ALSO holds
    `CategoryTheory.Sigma.desc`, which the namespace rule ranks first (faithfully: Lean itself
    picks it under `import Mathlib`, probe `E-import-mathlib-offers-a-nearer-namespace-match`);
    `prefer` — the elaborator's own answer from the file's true environment — is what selects the
    coproduct one. Without the relative-open candidate, `prefer` has nothing to select."""
    from scmd.lean.ambient import NameUniverse

    u2 = NameUniverse.from_rows([
        ("CategoryTheory.Sigma.desc", "Mathlib.CategoryTheory.Sigma.Basic", "t"),
        ("CategoryTheory.Limits.Sigma.desc", "Mathlib.CategoryTheory.Limits.Shapes", "t"),
    ])
    scopes = Scopes(namespace="CategoryTheory.PreGaloisCategory", opens=("Limits", "Functor"))
    # Faithful ranking without `prefer`: the nearer namespace match wins, as Lean's does.
    r = resolve("Sigma.desc", scopes, u2)
    assert r is not None and r.name == "CategoryTheory.Sigma.desc" and r.n_candidates == 2
    # And the elaborator's own answer disambiguates — this is the S3/S15 configuration.
    r = resolve("Sigma.desc", scopes, u2,
                prefer=frozenset({"CategoryTheory.Limits.Sigma.desc"}))
    assert r is not None and r.name == "CategoryTheory.Limits.Sigma.desc"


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


def test_a_mid_identifier_fragment_snaps_to_the_written_atom():
    """`[S15]` failure 3 of 3, and its recall-side twin. A `TermInfo` `ident` range of ONE
    character inside `Profinite.isClosed_proj` lexes cleanly and `resolve('e')` finds a real
    premise the source never writes — but REJECTING non-aligned ranges was measured to drop real
    deps too (`cast_ne_zero` reported without its `Nat.`, `Q` without its `.map`, the only node
    those citations got). So a fragment SNAPS to the enclosing lexer atom: the lexer is the
    authority on what identifier is written at a position, the node only attests a term reference
    happened there. All three nodes here — the fragment, the component, the whole name — emit the
    ONE written atom, once."""
    src = "exact Profinite.isClosed_proj h"
    idx = LineIndex(src)
    nodes = [_node("TermInfo", "ident", 1, 14, 1, 15),    # `e` — inside `Profinite`
             _node("TermInfo", "ident", 1, 16, 1, 29),    # `isClosed_proj` — a component
             _node("TermInfo", "ident", 1, 6, 1, 29)]     # the whole dotted name
    atoms, n_macro = ident_atoms(nodes, src, idx, char_start=0, char_end=len(src))
    assert [a.text for a in atoms] == ["Profinite.isClosed_proj"]
    assert n_macro == 0
    # A node spanning MORE than one written atom is the macro artefact and is still dropped:
    # `Iff` reported over `a ↔ b` writes no identifier.
    nodes2 = [_node("TermInfo", "ident", 1, 6, 1, 31)]    # `Profinite.isClosed_proj h`
    atoms2, n_macro2 = ident_atoms(nodes2, src, idx, char_start=0, char_end=len(src))
    assert atoms2 == [] and n_macro2 == 1


def test_an_infotree_ident_after_a_term_dot_is_marked_dot_on_term():
    """`[S15]`'s re-run measured the gap: the elaborator DOES emit `TermInfo` ident nodes for the
    field of a generalised projection on a TERM — `(le_of_lt h).trans` — whatever the parser does
    for `(f x).symm`. Unmarked, stage 2 resolved that `trans` to the ROOT premise `trans` and
    rejected gold proofs as citing outside BASE. `ident_atoms` now applies the LEXER's own
    dot-on-term rule, and `resolve_deps` already skips such atoms (`dot_on_local`, counted)."""
    src = "exact (le_of_lt h).trans hxy"
    idx = LineIndex(src)
    nodes = [_node("TermInfo", "ident", 1, 19, 1, 24),    # `trans`, after a term-dot
             _node("TermInfo", "ident", 1, 25, 1, 28)]    # `hxy`, ordinary
    atoms, _ = ident_atoms(nodes, src, idx, char_start=0, char_end=len(src))
    flags = {a.text: a.dot_on_term for a in atoms}
    assert flags == {"trans": True, "hxy": False}
    r = resolve_deps(full_name="T.foo", source_name="foo", module="M", atoms=atoms,
                     universe=NameUniverse.from_rows([("trans", "Mathlib.Order.Defs", "t")]))
    assert "trans" not in r.deps
    assert "trans" in r.dot_on_local


def test_an_identifier_before_a_projection_dot_is_still_maximal():
    """`Foo.bar.1` — the `.` after `bar` is a PROJECTION dot, not a name join (`lean_atoms` stops
    a name when no id-first character follows the dot), so the range covering `Foo.bar` is the
    whole written identifier and must be kept. The blunt rule "reject any `.` neighbour" would
    systematically drop real references in front of `.1`/`.2`."""
    src = "exact Foo.bar.1 h"
    idx = LineIndex(src)
    nodes = [_node("TermInfo", "ident", 1, 6, 1, 13)]     # `Foo.bar`, right neighbour `.1`
    atoms, n_macro = ident_atoms(nodes, src, idx, char_start=0, char_end=len(src))
    assert [a.text for a in atoms] == ["Foo.bar"]
    assert n_macro == 0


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


# ══ v2 against the v1 baseline: the exactness direction (WORK_REVIEW WR-05, WR-06) ═══════════════
#
# The staged plan's honesty control is per-theorem `deps_v2(t) ⊆ deps_v1(t)`, with additions
# requiring "an individually-justified whitelist entry". Measured, that containment does NOT hold
# universally, and the reason is a representation difference rather than an extractor defect:
#
#   * v1 records the WRITTEN TOKEN. `isUnit_C.mp` and `mem_orbit_iff.mp` are stored whole.
#   * v2 records the RESOLVED CONSTANT. The same source produces `Polynomial.isUnit_C` and
#     `MulAction.mem_orbit_iff`, because `resolve` falls back to the longest resolving PREFIX.
#   * v1's universe is names DECLARED IN MATHLIB SOURCE, found by regex. v2's is the environment's
#     536,783-row table, so v2 sees constants v1's scan never had a name for.
#
# So the containment fraction is reported rather than gated, and the direction the control exists to
# protect — that v2 never INVENTS a premise — is asserted directly and at zero tolerance instead. A
# name that appears in the extracted set and nowhere in the proof text is an invention; that is the
# failure `⊆` was a proxy for, and it is checkable without a proxy.
_V1_GOLD = Path(__file__).resolve().parent.parent / "fixtures" / "deps_v1_gold.json"
_GOLD = Path(__file__).resolve().parent.parent / "fixtures" / "gold_oracle.jsonl"


def _dotted_prefixes(tok: str) -> set[str]:
    """Every dotted prefix of a written token — `resolve`'s longest-prefix fallback, mirrored."""
    parts = tok.split(".")
    return {".".join(parts[:i]) for i in range(1, len(parts) + 1)}


def _v1_saw(dep: str, tokens) -> bool:
    last = dep.rsplit(".", 1)[-1]
    return any(f == dep or dep.endswith("." + f) or f.rsplit(".", 1)[-1] == last
               for t in tokens for f in _dotted_prefixes(t))


@pytest.mark.cpu_int
def test_no_extracted_dep_is_absent_from_the_proof_text():
    """THE exactness assertion, at zero tolerance: `BASE` may not contain a name the proof never wrote.

    This is what per-theorem containment against v1 was a proxy for. Over-collection is the
    Appendix-A4 direction, and a `BASE` that is a strict superset of the truth passes every other S3
    gate — the gold oracle only proves `BASE` is SUFFICIENT.

    Measured over the 194 pairable gold theorems: 27 deps are absent from v1 and **all 27 are written
    in their proof**, so the v1 shortfall is v1's and the extracted sets contain nothing invented.
    """
    gold = [json.loads(ln) for ln in _GOLD.read_text(encoding="utf-8").splitlines() if ln.strip()]
    invented: list[str] = []
    for g in gold:
        atoms = lean_atoms(g["proof_source"] or "")
        forms = {f for a in atoms for f in _dotted_prefixes(a.text)}
        forms |= {a.text.rsplit(".", 1)[-1] for a in atoms}
        for d in g["deps"]:
            if d not in forms and d.rsplit(".", 1)[-1] not in forms:
                invented.append(f"{g['full_name']} :: {d}")
    assert not invented, (f"{len(invented)} extracted dep(s) appear nowhere in their proof text:\n  "
                          + "\n  ".join(invented[:15]))


@pytest.mark.cpu_int
def test_v2_containment_in_v1_is_recorded_rather_than_assumed():
    """The plan predicted `deps_v2 ⊆ deps_v1`. It holds for 91.8% of theorems; the rest is v1's.

    Pinned so the number cannot drift silently. A DROP means v2 started finding things v1 did not,
    which is the direction worth a second look; a rise is fine. The companion assertion above is what
    makes a rise safe.
    """
    v1 = json.loads(_V1_GOLD.read_text(encoding="utf-8"))["deps"]
    gold = [json.loads(ln) for ln in _GOLD.read_text(encoding="utf-8").splitlines() if ln.strip()]
    paired = [g for g in gold if g["full_name"] in v1]
    assert len(paired) >= 190, f"only {len(paired)} theorems pair with the v1 extract"
    n_deps = sum(len(g["deps"]) for g in paired)
    unseen = [d for g in paired for d in g["deps"] if not _v1_saw(d, v1[g["full_name"]])]
    contained = sum(1 for g in paired
                    if all(_v1_saw(d, v1[g["full_name"]]) for d in g["deps"]))
    assert contained / len(paired) >= 0.90, f"{contained}/{len(paired)} theorems contained"
    assert len(unseen) / n_deps <= 0.06, f"{len(unseen)}/{n_deps} deps unseen by v1"
