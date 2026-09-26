"""`tools/corpus/ilean_occurrences._flags` — which references are NOT a written name's first piece
(corpus_v5c's deps rule, C1): field notation after a `.`, and case-alternative labels."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.corpus.ilean_occurrences import _flags   # noqa: E402


def _refs(text, *pairs):
    out, at = [], 0
    for w, c in pairs:
        i = text.index(w, at)
        out.append((i, i + len(w), c))
        at = i + len(w)
    return out


def test_the_second_piece_of_a_dotted_atom_is_a_continuation_and_the_first_is_not():
    text = "by\n  exact Subtype.coe_inj.symm"
    refs = _refs(text, ("Subtype.coe_inj", "Subtype.coe_inj"), ("symm", "Iff.symm"))
    assert _flags("proof", text, refs, labels=True)["proof_cont"] == [1]


def test_field_notation_on_a_local_is_a_continuation():
    text = "by exact h.symm"
    refs = _refs(text, ("symm", "Eq.symm"))
    assert _flags("proof", text, refs, labels=False) == {"proof_cont": [0]}


def test_a_case_label_is_flagged_and_a_term_reference_is_not():
    text = "by\n  induction n with\n  | zero => exact Nat.zero_le _\n  | succ n ih => omega"
    refs = _refs(text, ("zero", "Nat.zero"), ("Nat.zero_le", "Nat.zero_le"))
    f = _flags("proof", text, refs, labels=True)
    assert f["proof_label"] == [0] and f["proof_cont"] == []
