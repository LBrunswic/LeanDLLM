"""`tools/measure/signature_keys.py --export` — the S30 artifact producer's pure parts.

The Lean pass itself is lean-tier work; what is unit-testable is the compact-rendering contract
the export depends on: `split_keys` must invert the renderer for every atom kind, the template
must actually carry the binder-key field and the `{tele_keep}` cap, and the binder separator must
be the one character the renderer can never emit. GAP-M2-002's typed-signal question and the
[S30] rows all read through this file, so its encoding is pinned here rather than assumed.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "signature_keys", REPO / "tools" / "measure" / "signature_keys.py")
sk = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sk)


def test_split_keys_inverts_the_renderer_for_every_atom_kind() -> None:
    # One of each single-char kind plus two const atoms, exactly as the Lean side renders them:
    # `Name/arity ` space-terminated, everything else one character.
    compact = "*?>#vjEq/3 Nat.add/2 "
    atoms = sk.split_keys(compact)
    assert atoms == ["*", "?", ">", "#", "v", "j", "Eq/3", "Nat.add/2"]


def test_split_keys_tolerates_a_missing_trailing_space() -> None:
    # A truncated tail (the cap can cut after a const atom's name) must not drop the atom.
    assert sk.split_keys("*Eq/3") == ["*", "Eq/3"]


def test_template_carries_the_binder_field_and_its_cap() -> None:
    # The 9th tab field is the binder-key channel; `{tele_keep}` is its cap. A template without
    # either silently regresses the export to the length-only survey this tool used to be.
    assert "{tele_keep}" in sk.LEAN_TEMPLATE
    assert r"\t{{bkeys}}" in sk.LEAN_TEMPLATE
    src = sk.LEAN_TEMPLATE.format(names='"Nat.add"', keep=8, tele_keep=4)
    assert "renderCap bk 4" in src
    assert "renderCap ck 8" in src


def test_binder_separator_is_unrenderable() -> None:
    # Binder paths are joined by \x1f (unit separator). The renderer's alphabet is the six
    # single-char kinds plus `Name/arity ` — none of which can contain \x1e, so the split is
    # unambiguous without escaping.
    assert "\\x1f" in sk.LEAN_TEMPLATE
    for kind_char in sk.KINDS:
        assert "\x1f" not in kind_char
    # \x1e (record separator) IS a str.splitlines boundary and silently cut the SK line in two —
    # the first shakeout lost every binder path after the first. The separator must never be a
    # splitlines boundary, and this is the pin.
    assert len("a\x1fb".splitlines()) == 1
    assert len("a\x1eb".splitlines()) == 2


# ── the content-depth family (S33) ───────────────────────────────────────────────────────────────
# The Lean pass is lean-tier work; what is pinned here is the contract the artifact depends on —
# that the template renders in the SAME compact alphabet `split_keys` inverts, that its budget and
# cap are actually substituted, and that the two guards a measured 12.2% failure rate bought are
# still in the source.

def test_the_content_depth_template_substitutes_its_budget_and_cap() -> None:
    src = sk.CDEPTH_TEMPLATE.format(names='"Nat.add_comm"', budget=3, keep=48,
                                    pool_budget=64, pool_cap=128)
    assert "cdAtoms concl 3" in src
    assert "if i < 48 then" in src
    assert "cdPool ci.type #[] 64" in src
    assert "seen.size < 128" in src
    # every `{}` in the template is either a format field (now consumed) or a doubled Lean brace
    assert "{" not in src.split("let names")[1].split("for s in names")[0]


def test_the_content_depth_template_asks_for_param_info_only_of_a_const_head() -> None:
    """The guard is a measurement, not a habit.

    v1 asked `getFunInfoNArgs` of every application head and lost 367 of 3,000 sampled
    declarations to `goal ?[anonymous]`: `forallMetaTelescopeReducing` leaves metavariable heads
    whose own type is an unassigned metavariable. Asking only of `.const`, inside a `try`, took the
    same sample to 0 failures. Both halves are pinned, because either one alone regresses it.
    """
    src = sk.CDEPTH_TEMPLATE
    head, _, rest = src.partition("getFunInfoNArgs")
    assert head.rstrip().endswith("(try\n              let info ←") or "try" in head[-200:]
    assert "| .const c _ => do" in head[-800:], "param info is asked inside the const-head branch"
    assert "catch _ => pure (args.map fun _ => true)" in rest[:400]
    # and the non-const branch descends into every argument rather than starring the application:
    assert "for a in args do" in rest


def test_the_content_depth_renderer_emits_the_alphabet_split_keys_inverts() -> None:
    """Structural atoms are bare characters; a const atom is `Name/arity ` space-terminated.

    A ` `-joined rendering would round-trip through `split_keys` as empty atoms between every
    pair — the failure is silent and would only show up as vocabulary noise in a trained arm.
    """
    assert 'if structural.contains a then a else a ++ " "' in sk.CDEPTH_TEMPLATE
    assert '#["*", "?", ">", "#", "v", "j"]' in sk.CDEPTH_TEMPLATE
    # what Lean emits for `Eq/3 Polynomial.degree/3 * *`, measured on node1 2026-08-25:
    assert sk.split_keys("Eq/3 Polynomial.degree/3 **") == ["Eq/3", "Polynomial.degree/3", "*", "*"]


def test_the_content_depth_frontier_is_the_star_a_discrtree_would_write() -> None:
    """Budget 0 emits `*`, so the two families share an alphabet and `sigatoms` applies to both."""
    assert 'if r == 0 then return #["*"]' in sk.CDEPTH_TEMPLATE


# ── the two-pass parse (S33) ─────────────────────────────────────────────────────────────────────

def test_parse_rows_separates_a_printed_failure_from_a_name_never_printed() -> None:
    """The distinction the retry pass is built on.

    The 2026-08-25 content-depth export lost 126 names in one batch — every one of them an
    `AlgebraicGeometry.*` declaration with a mean d8 key length of 78 against the corpus's 33, and
    every one resolving in under a second when asked alone. A batch that loses its tail and a name
    that cannot resolve look identical to a caller that only counts. `parse_rows` therefore reports
    what Lean SAID; the caller compares that against what it asked for.
    """
    rows, seen, failed = sk.parse_rows(["CD\tA.b\t3\tEq/3 **", "CDFAIL\tC.d"])
    assert [r["name"] for r in rows] == ["A.b"]
    assert seen == {"A.b", "C.d"} and failed == ["C.d"]
    # "E.f" was asked for and never printed: absent from `seen`, and NOT in `failed` — the caller's
    # set difference is what turns it into a retry candidate.
    assert "E.f" not in seen and "E.f" not in failed


def test_parse_rows_reads_both_families_and_ignores_anything_else() -> None:
    rows, seen, _ = sk.parse_rows([
        "info: elaboration took 3ms",
        "CD\tA.b\t4\tEq/3 Nat/0 *\tNat/0 Eq/3 ",
        "SK\tE.f\t2\t4\t1\te\tEq/3\tEq/3 *\tNat/0 \x1f",
    ])
    cd, d8 = rows[0], rows[1]
    assert cd["const_pool"] == ["Nat/0", "Eq/3"]
    assert cd["keys"] == "Eq/3 Nat/0 *" and cd["head"] == "Eq/3"
    # binder paths stay in their COMPACT form here; `--export` is where `split_keys` is applied to
    # them, so the two families' rows are shaped by the writer rather than by the parser.
    assert d8["binder_keys"] == ["Nat/0 "] and d8["n_binders"] == 1
    assert seen == {"A.b", "E.f"}


def test_a_truncated_line_is_dropped_rather_than_half_parsed() -> None:
    """A cut line must not become a row with a wrong key count — it must simply not be seen."""
    rows, seen, failed = sk.parse_rows(["CD\tA.b\t3", "SK\tE.f\t2\t4"])
    assert rows == [] and seen == set() and failed == []
