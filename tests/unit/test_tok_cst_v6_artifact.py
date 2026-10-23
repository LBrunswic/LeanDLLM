"""The committed v6 refit `scmd/tok/artifacts/cst2k_v6` is pinned here, as the v5e artifact is by
`test_tok_cst_tokenizer.py` / `test_tok_cst_release.py` (WP-M V02-04). Until this file every
committed-artifact test read `DEFAULT_DIR` (the v5e `cst2k`), so nothing named the identity the
v6 encode view, `configs/pilot40m-v6.toml`'s pinned `data.view_id` and the v6 eval populations all
carry, nor reached `Cst2k._from_dir`'s two structural refusals.

WHAT IS PINNED IS THE CURRENT IDENTITY, NOT A RULING ON IT. `tokenizer_id` 1fe53b24… and
`base_tokenizer_id` 758f125b… are what the committed card carries and what the encode view
9ba56a78… was built on. The card also carries two v5e literals (`database.corpus`
'v5e-mathlibonly', `token_table.made_by` '… v4.33.1') against the v6a release and its v4.34.0
token table, and since cleanup b41c872 `cst2k_release.py base` no longer re-stamps them, so the
base id does not re-derive from the tool (V02-06). Whether to keep the card as is or re-stamp it —
moving 1fe53b24 → the encode view_id → the config pins — is an OPEN maintainer ruling; if the card
is re-stamped, the literals here move in that commit, with the view and the configs.

- unit: the artifact loads (its id re-derives), the literals hold, V is the pre-registered rule over
  its base, the merges and their arities are the card's, the base classes are the card's census of
  them, and the populations fixture names this id on the config's view;
- unit: tampered copies (under `tmp_path`, ids re-derived so the digest check passes) — specials out
  of place, the card's V moved — are refused by the two load guards no other test reached;
- measure: the base symbol list re-derives byte for byte from the census evidence under
  `$data_root/tok/cst2k_v6/census/` with the card's rule (the twin of `test_tok_cst_release`'s
  re-derivation, which reads the v5e evidence only). The base `tokenizer_id` is deliberately NOT
  re-derived there: that is V02-06, above.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
import tomllib
from collections import Counter
from pathlib import Path

import pytest

from scmd.tok.cst.tokenizer import (SYMBOLS_FILE, TOKENS_FILE, Cst2k, tokenizer_id_of, v_rule)

REPO = Path(__file__).resolve().parents[2]
ART = REPO / "scmd" / "tok" / "artifacts" / "cst2k_v6"
EVIDENCE_SUBDIR = Path("tok") / "cst2k_v6"

#: the committed identity (see the module docstring: current, not ruled)
TOKENIZER_ID = "1fe53b24973496ab2a92f906ea4c4450997d3ac743e4572cc52482b3058f2303"
BASE_TOKENIZER_ID = "758f125b824b323a7e5d29e1d8786efe5431c14006274a6a50e7776c0fb3802d"
N_BASE, V, N_MERGES = 2257, 2560, 303


def _card(d: Path = ART) -> dict:
    return json.loads((d / "CARD.json").read_text(encoding="utf-8"))


def test_cst2k_v6_re_derives_and_its_pins_hold():
    tok = Cst2k.load(ART)                       # refuses an id that does not re-derive
    card = _card()
    assert tok.tokenizer_id == card["tokenizer_id"] == TOKENIZER_ID
    assert card["base_tokenizer_id"] == BASE_TOKENIZER_ID and card["stage"] == "fitted"
    sy = json.loads((ART / SYMBOLS_FILE).read_text(encoding="utf-8"))
    n_base = len(sy["keys"])
    assert n_base == card["base"]["n"] == N_BASE
    # the pre-registered V rule over this base, and the merges are V's remainder
    assert tok.V == card["V"] == v_rule(n_base) == V
    assert tok.V - n_base == card["n_merges"] == N_MERGES == len(tok.merges.tokens)
    arity = Counter(tok.arity(i) for i in range(n_base, tok.V))
    assert {str(a): n for a, n in sorted(arity.items())} == card["templates"]["by_arity"]
    assert sum(n for a, n in arity.items() if a > 0) == card["templates"]["n"]
    # the base classes are the card's census of them
    assert dict(Counter(sy["classes"])) == card["base"]["by_class"]
    tokens_sha = hashlib.sha256((ART / TOKENS_FILE).read_bytes()).hexdigest()
    assert tokens_sha == card["token_table"]["sha256"]
    # the base presents the id the fitted card names as its base, with no merges
    base = Cst2k.base(ART)
    assert (base.tokenizer_id, base.card["stage"], base.V, base.merges) == (
        BASE_TOKENIZER_ID, "base", N_BASE, None)
    assert base.card["base_of"] == TOKENIZER_ID


def test_the_v6_populations_and_the_pinned_view_name_this_artifact():
    """The trunk config's `data.view_id` is the encode view the v6 eval populations were drawn on,
    and every population records THIS artifact's id for it."""
    with (REPO / "configs" / "pilot40m-v6.toml").open("rb") as fh:
        view_id = tomllib.load(fh)["data"]["view_id"]
    pops = json.loads((REPO / "tests" / "fixtures" / "eval_populations_v6.json")
                      .read_text(encoding="utf-8"))
    on_view = {k: p for k, p in pops["populations"].items() if p["view_id"] == view_id}
    assert on_view, f"no v6 population is drawn on the pinned view {view_id[:8]}"
    assert {k: p["tokenizer_id"] for k, p in on_view.items()} == {k: TOKENIZER_ID for k in on_view}


def _tampered(tmp_path: Path, edit) -> Path:
    """A copy of the artifact with `edit(card, symbols)` applied and its id RE-DERIVED, so the
    digest check passes and the structural guard is what has to refuse it."""
    d = tmp_path / "cst2k_v6"
    shutil.copytree(ART, d)
    card, sy = _card(d), json.loads((d / SYMBOLS_FILE).read_text(encoding="utf-8"))
    edit(card, sy)
    (d / SYMBOLS_FILE).write_text(json.dumps(sy, ensure_ascii=False, indent=0) + "\n",
                                  encoding="utf-8")
    files = {n: (d / n).read_bytes() for n in (SYMBOLS_FILE, TOKENS_FILE, "tokenizer.json")}
    card["tokenizer_id"] = tokenizer_id_of(card, files)
    (d / "CARD.json").write_text(json.dumps(card, ensure_ascii=False), encoding="utf-8")
    return d


def test_a_copy_with_its_specials_out_of_place_is_refused(tmp_path):
    def swap(_card, sy):
        for f in ("keys", "classes"):
            sy[f][0], sy[f][1] = sy[f][1], sy[f][0]
    d = _tampered(tmp_path, swap)
    with pytest.raises(ValueError, match="the specials are not at ids 0-7"):
        Cst2k.load(d)
    with pytest.raises(ValueError, match="the specials are not at ids 0-7"):
        Cst2k.base(d)


def test_a_copy_whose_card_moves_v_is_refused(tmp_path):
    def move_v(card, _sy):
        card["V"] = 2048
    d = _tampered(tmp_path, move_v)
    with pytest.raises(ValueError, match=f"{V} ids, the card says V = 2048"):
        Cst2k.load(d)


@pytest.mark.measure
def test_cst2k_v6s_base_re_derives_from_its_census(host_cfg):
    """The twin, for cst2k_v6, of `test_tok_cst_release.py::
    test_the_committed_base_is_what_the_census_and_the_rule_give`: the census texts are the ones
    the card names, its served / train / refused counts are the card's, and the card's rule over
    them gives the committed `symbols.json` byte for byte.
    The base `tokenizer_id` is NOT re-derived (V02-06, open: see the module docstring)."""
    sys.path.insert(0, str(REPO / "tools" / "measure"))
    import cst2k_release as C
    from scmd.tok.cst.fit import BaseRule, Census, base_symbols

    texts = Path(host_cfg.data_root) / EVIDENCE_SUBDIR / "census" / "texts.jsonl"
    assert texts.is_file(), (f"{texts} is missing: run tools/measure/cst2k_release.py census "
                             "(the card's population.census.argv)")
    card = _card()
    h, cen = hashlib.sha256(), Census()
    n = {"served": 0, "served_train": 0, "refused_train": 0}
    with open(texts, "rb") as fh:
        for raw in fh:
            h.update(raw)
            r = json.loads(raw)
            if not C.served(r):
                continue
            n["served"] += 1
            if r["p"] != "train":
                continue
            n["served_train"] += 1
            if "r" in r:
                n["refused_train"] += 1
                continue
            cen.add(r["S"], r["W"], r["X"], r["num"], r.get("T", ()))
    assert h.hexdigest() == card["population"]["census"]["texts_sha256"]
    assert n == {k: card["population"][k] for k in n}
    keys, cls_of = base_symbols(cen, BaseRule(**card["rule"]))
    sym_doc = {"n_special": 8, "keys": keys, "classes": [cls_of[k] for k in keys]}
    got = json.dumps(sym_doc, ensure_ascii=False, indent=0) + "\n"
    assert got.encode("utf-8") == (ART / SYMBOLS_FILE).read_bytes()
