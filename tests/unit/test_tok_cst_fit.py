"""cst2k's fit and its certification instruments: the HF BPE fit over the merge view, the pure path
that must match it id for id, the card's `fit_text` record (Article 13), and the measure stage's
span alignment and spelled-name attribution (`tools/measure/cst2k_release.py`).

`cpu` tier: the fit needs HF `tokenizers`, as the other tokenizer-training tests do.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "measure"))

from scmd.data.compliance import tokenizer_fit_violation  # noqa: E402
from scmd.tok.artifacts import CARD_FILE, TOKENIZER_FILE  # noqa: E402
from scmd.tok.cst.encode import HOLE_ID, cut_pattern, merge_parts, split_pattern, unit_ranges  # noqa: E402
from scmd.tok.cst.fit import fit_artifact  # noqa: E402
from scmd.tok.cst.symbols import SYNTAX, TACTIC  # noqa: E402
from scmd.tok.cst.tokenizer import Cst2k  # noqa: E402

pytestmark = pytest.mark.cpu_int

from test_tok_cst_tokenizer import TEXTS, _write_artifact  # noqa: E402

#: More texts of the same shapes, so BPE has pairs to merge (min_frequency 2).
CORPUS = TEXTS * 6


@pytest.fixture()
def fitted(tmp_path) -> tuple[Cst2k, Path, Path]:
    base = _write_artifact(tmp_path / "base")
    views = [base.merge_view(base.symbolise(t, r, lo, tactics=ta, kind=k)) for t, r, lo, ta, k in CORPUS]
    fit_text = tmp_path / "fit_text.txt"
    fit_text.write_text("".join(v + "\n" for v in views), encoding="utf-8")
    # a tiny base; give the V rule a base it can fill: V = 2048 here, so ask for the merges BPE finds
    card = fit_artifact(fit_text, tmp_path / "base", tmp_path / "fit", population={"what": "test"},
                        comment_free_checked=len(views), n_merges=8)
    return Cst2k.load(tmp_path / "fit"), tmp_path / "fit", fit_text


def test_the_fitted_tokenizer_round_trips_and_shortens(fitted):
    tok, _d, _f = fitted
    assert tok.merges is not None and len(tok.merges) == 8
    shorter = 0
    for text, refs, locs, tac, kind in TEXTS:
        sym = tok.symbolise(text, refs, locs, tactics=tac, kind=kind)
        ids, holes = tok.encode(sym)
        assert tok.decode(ids, sym.hole_text) == text
        assert [ids[p] for p, _ in holes] == [HOLE_ID] * len(holes)
        shorter += len(ids) < len(sym.keys)
    assert shorter, "no merge applied anywhere"


def test_the_hf_path_and_the_pure_path_agree_token_for_token(fitted):
    from tokenizers import Tokenizer
    tok, d, _f = fitted
    hf = Tokenizer.from_file(str(d / TOKENIZER_FILE))
    for text, refs, locs, tac, kind in TEXTS:
        view = tok.merge_view(tok.symbolise(text, refs, locs, tactics=tac, kind=kind))
        assert hf.encode(view).tokens == merge_parts(view, tok.alphabet, tok.merges)


def test_the_stored_pre_tokenizer_is_the_one_the_pure_path_applies(fitted):
    tok, d, _f = fitted
    pre = json.loads((d / TOKENIZER_FILE).read_text(encoding="utf-8"))["pre_tokenizer"]
    pats = [p["pattern"]["Regex"] for p in pre["pretokenizers"]]
    assert pats[0] == split_pattern(tok.alphabet)
    assert pats[1:] == ([cut_pattern(tok.alphabet)] if cut_pattern(tok.alphabet) else [])


def test_the_card_certifies_its_fit_text_and_a_broken_record_does_not(fitted):
    """Article 13(a)2: `fit_text` names the policy, the stripper and the sha256 of what was fit."""
    import hashlib
    tok, d, fit_text = fitted
    card = json.loads((d / CARD_FILE).read_text(encoding="utf-8"))
    assert tokenizer_fit_violation(card) is None
    assert card["fit_text"]["sha256"] == hashlib.sha256(fit_text.read_bytes()).hexdigest()
    assert card["V"] == tok.V and card["stage"] == "fitted"
    bad = dict(card, fit_text=dict(card["fit_text"], comments="kept"))
    assert tokenizer_fit_violation(bad) is not None


def test_a_merge_never_holds_two_adjacent_names(fitted):
    tok, _d, _f = fitted
    assert not any("PP" in t for t in tok.merges.tokens)


# ── the measure stage's instruments ───────────────────────────────────────────────────────────────

def test_span_alignment_counts_a_token_crossing_a_tactic_boundary():
    import cst2k_release as C
    from scmd.tok.cst.symbols import Symbols
    # `by simp`: symbols `by`, `simp`; a tactic `simp` at [3, 7)
    sym = Symbols(keys=[SYNTAX + "by", SYNTAX + "simp"], offs=[(0, 2), (3, 7)])
    tac = [(3, 7, "Lean.Parser.Tactic.simp")]
    assert C.alignment(sym, [(0, 1), (1, 2)], tac) == (1, 1, 1)      # two tokens: aligned
    assert C.alignment(sym, [(0, 2)], tac) == (1, 0, 1)              # one token `by simp`: not


def test_a_spelled_name_is_attributed_to_the_symbol_it_lands_on():
    import cst2k_release as C
    from scmd.tok.cst.symbols import Symbols, render_spans
    keys = [SYNTAX + "simp", SYNTAX + "[X]", "P"]
    sym = Symbols(keys=keys, word_class={0: TACTIC})
    text, spans = render_spans(keys, ["f"])
    assert text == "simp[X]f"
    assert C.spelled_class(sym, spans, text.index("X")) == "token"
    assert C.spelled_class(sym, spans, 0) == TACTIC
    assert C.spelled_class(sym, spans, text.index("f")) == "hole"


def test_the_provisional_split_is_by_module_and_stable():
    import cst2k_release as C
    a = [C.held_out(f"Mathlib.M{i}") for i in range(2000)]
    assert 0.08 < sum(a) / len(a) < 0.12
    assert a == [C.held_out(f"Mathlib.M{i}") for i in range(2000)]
