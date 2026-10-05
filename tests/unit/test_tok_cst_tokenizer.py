"""`Cst2k`, the interface the v5e view and the model share (design §3): base symbols, T2L templates,
holes filled at assembly, and a decode that gives the text back byte for byte.

Two artifacts are exercised. A synthetic one is built here from a hand-made census, so every rule is
tested on symbols chosen to break it. The committed one (`scmd/tok/artifacts/cst2k/`) is checked for
what a consumer relies on: it loads, its `tokenizer_id` re-derives, and the specials sit at 0-7.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from scmd.common.schemas import SPECIAL_TOKENS
from scmd.tok.artifacts import CARD_FILE, TOKENIZER_FILE
from scmd.tok.cst.encode import HOLE_ID, EncodeRefusal, pre_tokenize
from scmd.tok.cst.fit import BaseRule, Census, base_symbols
from scmd.tok.cst.symbols import HOLE, LOCAL, render
from scmd.tok.cst.tokenizer import (DEFAULT_DIR, SYMBOLS_FILE, TOKENS_FILE, Cst2k, tokenizer_id_of,
                                    v_rule)

GLOBAL = ["(", ")", "[", "]", ":", ":=", ".", "fun", "by", "at", "=>", "ℕ", "→", "+", "=", "_",
          "⟨", "⟩", ",", "|", "Type"]


def _at(text: str, sub: str, nth: int = 0) -> tuple[int, int]:
    i = -1
    for _ in range(nth + 1):
        i = text.index(sub, i + 1)
    return i, i + len(sub)


_T2 = "(x₀ x₁ : ℕ) : Nat.add x₀ x₁ = Nat.add x₁ x₀"
_T3 = ":= by\n  simp only [foo] at h₀\n  exact h₀.symm"
TEXTS = [
    # (text, refs, locals, tactics, kind)
    ("(x₀ : ℕ) : x₀ + 0 = x₀", [], ["x₀"], None, "print"),
    (_T2, [(*_at(_T2, "Nat.add"), 5, "head"), (*_at(_T2, "Nat.add", 1), 5, "head")], ["x₀", "x₁"], None,
     "print"),
    (_T3, [(*_at(_T3, "foo"), 9, "term"), (*_at(_T3, "symm"), 11, "field_notation")],
     [(*_at(_T3, "h₀"), "h₀"), (*_at(_T3, "h₀", 1), "h₀")],
     [(*_at(_T3, "simp only [foo] at h₀"), "Lean.Parser.Tactic.simp"),
      (*_at(_T3, "exact h₀.symm"), "Lean.Parser.Tactic.exact")], "proof"),
]


def _census(texts) -> Census:
    from scmd.tok.cst.lex import TokenTable
    from scmd.tok.cst.symbols import symbolise
    tt = TokenTable(GLOBAL)
    c = Census()
    for text, refs, locs, tac, _k in texts:
        s = symbolise(text, refs, locs, matcher=tt.matcher(), tactics=tac)
        wi = set(s.word_class)
        words: dict[str, list[str]] = {}
        for i, cls in s.word_class.items():
            words.setdefault(cls, []).append(s.keys[i][1:])
        c.add([k[1:] for i, k in enumerate(s.keys) if k[0] == "s" and i not in wi], words,
              [k[1:] for k in s.keys if k[0] == LOCAL], [k[1:] for k in s.keys if k[0] == "n"])
    return c


def _write_artifact(d: Path, texts=TEXTS, *, merges: list[tuple[str, str]] | None = None) -> Cst2k:
    keys, cls_of = base_symbols(_census(texts), BaseRule(word_floor=1))
    d.mkdir(parents=True, exist_ok=True)
    (d / TOKENS_FILE).write_text(json.dumps({"global": GLOBAL, "scoped": {}, "lean_githash": "test"}))
    (d / SYMBOLS_FILE).write_text(json.dumps({"n_special": 8, "keys": keys,
                                              "classes": [cls_of[k] for k in keys]}, ensure_ascii=False))
    card = {"key": "cst2k", "stage": "base", "V": None}
    if merges is not None:
        (d / TOKENIZER_FILE).write_text(json.dumps({"model": {"merges": [list(m) for m in merges]}},
                                                   ensure_ascii=False))
        card["stage"] = "fitted"
        card["V"] = len(keys) + len(merges)
    files = {n: (d / n).read_bytes() for n in (SYMBOLS_FILE, TOKENS_FILE, TOKENIZER_FILE) if (d / n).is_file()}
    card["tokenizer_id"] = tokenizer_id_of(card, files)
    (d / CARD_FILE).write_text(json.dumps(card))
    return Cst2k.load(d) if merges is not None else Cst2k.base(d)


@pytest.fixture()
def base_tok(tmp_path) -> Cst2k:
    return _write_artifact(tmp_path / "cst2k")


def _roundtrip(tok: Cst2k, text, refs, locs, tac, kind):
    sym = tok.symbolise(text, refs, locs, tactics=tac, kind=kind)
    ids, holes = tok.encode(sym)
    assert [ids[p] for p, _c in holes] == [HOLE_ID] * len(holes)
    assert [c for _p, c in holes] == [c for _i, c in sym.holes]
    assert all(0 <= i < tok.V or i == HOLE_ID for i in ids)
    assert tok.decode(ids, sym.hole_text) == text
    return sym, ids, holes


# ── the base tokenizer ────────────────────────────────────────────────────────────────────────────

def test_the_base_tokenizer_writes_one_id_per_symbol_and_round_trips(base_tok):
    for t in TEXTS:
        sym, ids, _ = _roundtrip(base_tok, *t)
        assert len(ids) == len(sym.keys)


def test_specials_sit_at_ids_0_to_7_and_self_has_a_row(base_tok):
    assert base_tok.alphabet.keys[:8] == list(SPECIAL_TOKENS)
    assert base_tok.alphabet.keys[base_tok.self_id] == "⟨self⟩"


def test_a_symbol_outside_the_base_is_refused_never_unk(base_tok):
    sym = base_tok.symbolise("(x₀ : ℕ) → x₀", [], ["x₀"])
    sym.keys.append("s⨯")
    with pytest.raises(EncodeRefusal) as e:
        base_tok.encode(sym)
    assert e.value.reason == "unseen_token"


def test_assembly_writes_names_and_decode_reads_them_back(base_tok):
    """A hole filled with a pointer (an id past V) decodes through `filled`, by position."""
    text, refs, locs, tac, kind = TEXTS[1]
    sym = base_tok.symbolise(text, refs, locs, kind=kind)
    ids, holes = base_tok.encode(sym)
    for p, _c in holes:
        ids[p] = base_tok.V + 3                       # a pointer to slot 3
    assert base_tok.name_slots(ids) == [p for p, _ in holes]
    assert base_tok.decode(ids, {p: "Nat.add" for p, _ in holes}) == text
    ids[holes[0][0]] = base_tok.self_id               # `⟨self⟩` is a name slot too
    assert base_tok.decode(ids, ["foo", "Nat.add"]).count("foo") == 1


def test_a_tampered_artifact_does_not_load(tmp_path):
    _write_artifact(tmp_path / "a")
    p = tmp_path / "a" / SYMBOLS_FILE
    doc = json.loads(p.read_text())
    doc["keys"] = doc["keys"][:-1]
    p.write_text(json.dumps(doc))
    with pytest.raises(ValueError, match="tokenizer_id"):
        Cst2k.base(tmp_path / "a")


# ── templates ─────────────────────────────────────────────────────────────────────────────────────

def test_t2l_pieces_isolate_adjacent_names_line_breaks_and_separators_and_cut_after_by():
    iso, cut = frozenset("L;"), frozenset("B")
    assert pre_tokenize("(P:P)", iso, cut) == ["(P:P)"]
    assert pre_tokenize("aPPb", iso, cut) == ["a", "P", "P", "b"]
    assert pre_tokenize("aLbP", iso, cut) == ["a", "L", "bP"]
    assert pre_tokenize("x;y", iso, cut) == ["x", ";", "y"]
    assert pre_tokenize(":=BPx", iso, cut) == [":=B", "Px"]          # `:= by` stays whole


def test_a_template_is_followed_by_its_fillers_left_to_right(tmp_path):
    """Merge `(` with `P`: `(x₀` becomes the template `(P` then the local's row; `(c` becomes the
    template then `HOLE_ID`. Decode reads the template's arity and takes the fillers in order."""
    base = _write_artifact(tmp_path / "b")
    lp = base.alphabet.char[base.alphabet.id_of["s("]]
    tok = _write_artifact(tmp_path / "m", merges=[(lp, "P")])
    assert tok.V == base.V + 1 and tok.arity(base.V) == 1
    for t in TEXTS:
        sym, ids, holes = _roundtrip(tok, *t)
        assert len(ids) <= len(sym.keys)
    sym, ids, _ = _roundtrip(tok, *TEXTS[0])
    assert ids[0] == base.V and base.alphabet.keys[ids[1]] == LOCAL + "x₀"


def test_a_template_short_of_its_filler_does_not_decode(tmp_path):
    base = _write_artifact(tmp_path / "b")
    lp = base.alphabet.char[base.alphabet.id_of["s("]]
    tok = _write_artifact(tmp_path / "m", merges=[(lp, "P")])
    from scmd.tok.cst.decode import DecodeError
    with pytest.raises(DecodeError):
        tok.decode([tok.V - 1], [])


# ── the committed artifact ────────────────────────────────────────────────────────────────────────

def test_the_committed_artifact_loads_and_its_id_re_derives():
    card = json.loads((DEFAULT_DIR / CARD_FILE).read_text(encoding="utf-8"))
    tok = Cst2k.load(DEFAULT_DIR) if card.get("stage") == "fitted" else Cst2k.base(DEFAULT_DIR)
    assert tok.tokenizer_id == card["tokenizer_id"] and len(tok.tokenizer_id) == 64
    assert tok.alphabet.keys[:8] == list(SPECIAL_TOKENS)
    assert card["V"] == v_rule(card["base"]["n"]) and card["base"]["n"] == len(tok.alphabet)
    assert card["n_merges"] == card["V"] - card["base"]["n"]


def test_the_v_rule_is_the_pre_registered_one():
    assert v_rule(1536) == 2048 and v_rule(1537) == 2560


def test_render_is_the_decoder_of_symbols():
    assert render([HOLE, LOCAL + "x₀"], ["f"]) == "f x₀"


def test_the_base_of_the_fitted_artifact_presents_itself_as_the_base():
    """`Cst2k.base()` on the committed (fitted) artifact is the base its card names: stage `base`,
    the card's `base_tokenizer_id`, one id per base symbol. A view built at the symbols stage records
    that, not the fitted tokenizer's identity."""
    card = json.loads((DEFAULT_DIR / CARD_FILE).read_text(encoding="utf-8"))
    base = Cst2k.base()
    if card.get("stage") == "fitted":
        assert base.card["stage"] == "base" and base.tokenizer_id == card["base_tokenizer_id"]
        assert base.V == len(base.alphabet) < Cst2k.load().V
        assert Cst2k.load().tokenizer_id == card["tokenizer_id"] != base.tokenizer_id
