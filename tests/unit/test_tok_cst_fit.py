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


# ── the base stage's own refusals (WP-M V02-03, X4-09) ────────────────────────────────────────────

def _base_inputs(tmp_path: Path) -> dict[str, str]:
    """The files `cmd_base` reads, minimal: an empty census (the base is stood in for), a release
    manifest and a token table."""
    census = tmp_path / "census"
    census.mkdir()
    (census / "texts.jsonl").write_text("", encoding="utf-8")
    (census / "census.json").write_text(json.dumps({"argv": [], "split": "test"}), encoding="utf-8")
    db = tmp_path / "db"
    db.mkdir()
    (db / "MANIFEST.json").write_text(json.dumps({"database_id": "test"}), encoding="utf-8")
    tokens = tmp_path / "tokens.json"
    tokens.write_text(json.dumps({"global": [], "scoped": {}, "lean_githash": "test"}), encoding="utf-8")
    return {"census": str(census), "db": str(db), "tokens": str(tokens), "out": str(tmp_path / "base")}


def test_cmd_base_refuses_an_unfittable_base(tmp_path, monkeypatch):
    """V02-03: at a floor that leaves more base rows than `v_rule` gives V (the v6a census at floor 10:
    3,038 rows, V 2560, n_merges -478), `base` wrote the card and exited 0, and the refusal came one
    stage later in `fit_artifact` — after a view had been built on it. Refused here, nothing written."""
    import argparse

    import cst2k_release as C
    import scmd.tok.cst.fit as fit
    from scmd.tok.cst.tokenizer import SELF_KEY, V_LARGE

    n = V_LARGE + 478
    keys = [SELF_KEY] + [f"w{i}" for i in range(n - 1)]
    monkeypatch.setattr(fit, "base_symbols", lambda cen, rule: (keys, {k: "word" for k in keys}))
    paths = _base_inputs(tmp_path)
    a = argparse.Namespace(**paths, word_floor=10, tokens_made_by=None, dynamic_locals=False)
    with pytest.raises(SystemExit) as hit:
        C.cmd_base(a)
    msg = str(hit.value)
    assert f"{n} rows" in msg and "word floor 10" in msg and f"V = {V_LARGE}" in msg
    assert not (Path(paths["out"]) / CARD_FILE).exists()


def test_base_requires_an_explicit_word_floor(monkeypatch, capsys):
    """X4-09: `--word-floor` defaulted to 10 while cst2k_v6's CARD records the ruled floor in
    `rule.word_floor`, so a refit that omitted the flag fitted a different base with nothing said.
    The floor is stated, never defaulted — and a stated floor reaches the stage as given."""
    import cst2k_release as C

    class _Reached(Exception):
        pass

    def cmd_base(a):
        raise _Reached(a.word_floor)

    monkeypatch.setattr(C, "cmd_base", cmd_base)
    argv = ["cst2k_release.py", "base", "--census", "c", "--db", "d", "--tokens", "t", "--out", "o"]
    monkeypatch.setattr(sys, "argv", argv)
    with pytest.raises(SystemExit) as hit:
        C.main()
    assert hit.value.code == 2 and "--word-floor" in capsys.readouterr().err
    monkeypatch.setattr(sys, "argv", argv + ["--word-floor", "20"])
    with pytest.raises(_Reached) as reached:
        C.main()
    assert reached.value.args == (20,)
