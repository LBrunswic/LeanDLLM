"""`elaborated_pairs` must really be a superset of `parsed_pairs`, which it was not until S32.

THE DEFECT, AND WHY A DOCSTRING WAS NOT ENOUGH. `elaborated_pairs`' own docstring said "a superset
of `parsed_pairs`" and the implementation was `[d for d in self.decls if d.is_thm and
d.proof_source]`. But `parsed_pairs` selects on the SOURCE KEYWORD (`is_theorem`) and that selected
on the ELABORATOR (`ConstantInfo.isThm`) — and those disagree in BOTH directions, which
`scmd/lean/extract.py` already knew: `isThm_disagrees` is literally
`is_thm != (keyword in THEOREM_KEYWORDS)`.

So a declaration written `theorem` or `lemma` whose `isThm` is False was in `parsed_pairs` and NOT
in `elaborated_pairs`, and asking for the WIDER population silently dropped it.

MEASURED, not hypothetical: `tools/corpus/deps_population_control.py` over the corpus_v4 sweep found
**8 declarations lost** out of 245,259 shared — 5 `Mertens.E*` (primenumbertheoremand), 2
`SSet.Quasicategory₂.*` (infinitycosmos), mathlib's `expandLemma` — every one `theorem|lemma` +
`is_thm False` + a proof. Re-running one affected source reproduced the loss exactly, so it is
systematic rather than GAP-M1-013's non-determinism.

The pre-registered GAP-RUNS-009 control assumes "a widened population must be purely additive".
That assumption was false, and these tests are what make it true.
"""
from __future__ import annotations

import pytest

from scmd.lean.extract import THEOREM_KEYWORDS, Decl, FileExtract


def _decl(name: str, *, keyword: str, is_thm: bool, proof: str = "rfl") -> Decl:
    """A minimal `Decl`. Built from the real dataclass, so a field added upstream breaks this
    fixture loudly instead of the tests quietly measuring a shape that no longer exists."""
    from pathlib import Path

    from scmd.lean.extract import Pos

    return Decl(full_name=name, source_name=name, pp_type="True", is_thm=is_thm, is_private=False,
                keyword=keyword, stx_kind="decl", module="M", file=Path("M.lean"),
                decl_start=Pos(1, 0), decl_end=Pos(1, 20), name_pos=None,
                char_start=0, char_end=20, stmt_source=f"{keyword} {name} : True",
                proof_source=proof or None, value_char_start=10, has_tactic_proof=False)


def _extract(decls: list[Decl]) -> FileExtract:
    from pathlib import Path

    return FileExtract(path=Path("M.lean"), module="M", decls=tuple(decls))


def test_elaborated_pairs_is_really_a_superset_of_parsed_pairs():
    """The property the name and the docstring both promise. Every one of the four
    (keyword, is_thm) combinations is present, so the test cannot pass by the fixture avoiding the
    case that broke."""
    decls = [
        _decl("A.kw_and_thm", keyword="theorem", is_thm=True),     # both populations
        _decl("A.kw_not_thm", keyword="lemma", is_thm=False),      # THE BUG: parsed only
        _decl("A.thm_not_kw", keyword="instance", is_thm=True),    # the intended widening
        _decl("A.neither", keyword="def", is_thm=False),           # neither
    ]
    ex = _extract(decls)
    parsed = {d.full_name for d in ex.parsed_pairs}
    elab = {d.full_name for d in ex.elaborated_pairs}
    assert parsed <= elab, (
        f"elaborated_pairs is NOT a superset: {sorted(parsed - elab)} are in parsed_pairs and not "
        "in the population that claims to widen it. That is the S32 defect — asking for MORE "
        "returned FEWER, and the pre-registered control assumes additivity.")
    assert "A.thm_not_kw" in elab and "A.thm_not_kw" not in parsed, "the widening must still widen"
    assert "A.neither" not in elab


def test_the_declaration_shape_that_was_lost_is_now_kept():
    """The exact shape of all 8 real losses: a THEOREM keyword with `isThm` False and a proof."""
    ex = _extract([_decl("Mertens.E1p", keyword="theorem", is_thm=False)])
    assert [d.full_name for d in ex.parsed_pairs] == ["Mertens.E1p"]
    assert [d.full_name for d in ex.elaborated_pairs] == ["Mertens.E1p"]


def test_a_declaration_with_no_proof_is_in_neither_population():
    """Both predicates require `proof_source`; widening the theorem-ness test must not widen that."""
    ex = _extract([_decl("A.stmt_only", keyword="theorem", is_thm=True, proof="")])
    assert ex.parsed_pairs == [] and ex.elaborated_pairs == []


@pytest.mark.parametrize("keyword", sorted(THEOREM_KEYWORDS))
def test_every_theorem_keyword_survives_the_widening_whatever_the_elaborator_says(keyword):
    """`isThm_disagrees` exists because the elaborator and the keyword disagree in both directions.
    Whichever way it goes, a declaration the SOURCE calls a theorem must reach the wider
    population — that is what 'wider' means."""
    ex = _extract([_decl(f"A.{keyword}_case", keyword=keyword, is_thm=False)])
    assert len(ex.elaborated_pairs) == 1, f"{keyword} with is_thm False was dropped by the widening"
