"""The A6 example contract (`scmd.data.view.dv_example`): a hand-built example passes `check()`, each
invariant's violation is caught, and R14's reference merge couples a proof declaration's unit with its
users' units."""
from __future__ import annotations

import pytest

from scmd.data.view.dv_example import (KIND_CODE, RANK_ENTRY, RANK_PROOF, RANK_TARGET, ContractError,
                                       DvAnchor, DvEntry, DvExample, coupled_units)

K = KIND_CODE


def _example() -> DvExample:
    # entry 0: stub of constant 7 (d0) | entry 1: slot head 5 (d1) naming 7 | target: binder x (d2),
    # uses 7 | proof: uses x, declares h (d3), uses h twice
    #  pos:   0     1    2      3    4     5    6     7    8     9
    dyn = [0, 1, 0, 2, -1, 0, 2, 3, -1, 3, 3]
    tok = [-1, -1, -1, 90, 11, -1, 90, 91, 12, 91, 91]
    is_decl = [True, True, False, True, False, False, False, True, False, False, False]
    decl_of = [0, 1, 0, 3, -1, 0, 3, 7, -1, 7, 7]
    kind = [K["constant"], K["type"], K["constant"], K["term"], 0, K["constant"], K["term"], K["hyp"], 0,
            K["hyp"], K["hyp"]]
    seg = [0, 1, 1, 2, 2, 2, 3, 3, 3, 3, 3]
    rank = [RANK_ENTRY] * 3 + [RANK_TARGET] * 3 + [RANK_PROOF] * 5
    segments = [("context:0", 0, 1), ("slot:1", 1, 3), ("target", 3, 6), ("proof", 6, 11)]
    entries = [DvEntry("context:0", 0, 1, "stub", 0), DvEntry("slot:1", 1, 3, "gold", 1)]
    anchors = [DvAnchor(0, "stub", 0, 0, (2, 5)), DvAnchor(1, "entry", 1, 1), DvAnchor(2, "local", 3),
               DvAnchor(3, "local", 7)]
    return DvExample(i=0, seed=1, epoch=0, tok=tok, dyn=dyn, is_decl=is_decl, decl_of=decl_of, kind=kind,
                     seg=seg, rank=rank, segments=segments, entries=entries, anchors=anchors,
                     entity_kind=["constant", "type", "term", "hyp"], entity_const=[7, 5, -1, -1], k=4,
                     k_pre=3, proof_spans=[(6, 8), (8, 9), (9, 11)], couple=[(7, (9, 10))])


def test_a_well_formed_example_passes():
    x = _example()
    x.check()
    assert x.span(RANK_PROOF) == (6, 11) and x.ids(1000)[:2] == [1000, 1001] and x.ids(1000)[4] == 11
    assert x.as_dict()["format"] == "scmd-dv-example/1"


@pytest.mark.parametrize("breaks, msg", [
    (lambda x: x.dyn.__setitem__(1, 2), "DV"),
    (lambda x: x.is_decl.__setitem__(3, False), "DV2"),
    (lambda x: x.decl_of.__setitem__(5, 1), "DV3"),
    (lambda x: x.kind.__setitem__(6, K["hyp"]), "DV3"),
    (lambda x: x.rank.__setitem__(2, RANK_TARGET), "SegOrder"),
    (lambda x: setattr(x, "k_pre", 4), "DV4"),
    (lambda x: x.anchors.__setitem__(0, DvAnchor(0, "stub", 0, 0, (2, 9))), "mention"),
    (lambda x: x.anchors.__setitem__(1, DvAnchor(1, "entry", 1, 0)), "wrong entry"),
    (lambda x: setattr(x, "couple", [(3, (6,))]), "couple"),
    (lambda x: setattr(x, "couple", [(7, (6,))]), "couple"),
])
def test_each_invariant_is_checked(breaks, msg):
    x = _example()
    breaks(x)
    with pytest.raises(ContractError, match=msg):
        x.check()


def test_r14_merges_a_declaration_unit_with_its_users_units():
    x = _example()
    units = coupled_units(x.proof_spans, x.couple, x.span(RANK_PROOF))
    # (6,8) holds h's declaration at 7, (9,11) its uses: one unit; (8,9) stays its own
    assert units == [[6, 7, 9, 10], [8]]
    # a position no span covers is its own unit, and without couples nothing merges
    assert coupled_units([(6, 8)], [], (6, 11)) == [[6, 7], [8], [9], [10]]
