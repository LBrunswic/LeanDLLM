"""cst2k on the v5e-mathlibonly Phase B release (build 5), the certification evidence re-derived
(`measure` tier). Until 2026-10-05 this read the 4A release and the provisional fit; the base was
re-censused on build 5 with the term family (O1) and the view's split, and fit on the view's fit text.

Three things a reader of the adaptation note relies on, each re-derived here rather than believed:
- the committed base artifact is what the census evidence and the pre-declared rule give;
- a fixed sample of the release's texts round-trips through the committed base, byte for byte,
  with no `<unk>` and every refusal under a named reason;
- the certification rows `[S43e]` names for cst2k come out of the per-text evidence of the fitted
  artifact (the committed one) with the verdicts the note reports.

The evidence lives under `$data_root/tok/cst2k_v2/`, written by `tools/measure/cst2k_release.py`;
the decoded-gold re-elaboration gate is the view's whole-view oracle and is not here.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "measure"))

pytestmark = pytest.mark.measure

RELEASE_SUBDIR = Path("scratch") / "v5e" / "ml" / "release-b5"
EVIDENCE_SUBDIR = Path("tok") / "cst2k_v2"


@pytest.fixture(scope="module")
def paths(host_cfg):
    root = Path(host_cfg.data_root)
    rel, ev = root / RELEASE_SUBDIR, root / EVIDENCE_SUBDIR
    for p in (rel / "MANIFEST.json", ev / "census" / "texts.jsonl", ev / "measure" / "texts.jsonl"):
        assert p.is_file(), f"{p} is missing: run tools/measure/cst2k_release.py (see the note §8)"
    return rel, ev


def test_the_committed_base_is_what_the_census_and_the_rule_give(paths):
    import cst2k_release as C
    from scmd.tok.cst.fit import BaseRule, Census, base_symbols
    from scmd.tok.cst.tokenizer import DEFAULT_DIR, SYMBOLS_FILE
    _rel, ev = paths
    card = json.loads((DEFAULT_DIR / "CARD.json").read_text(encoding="utf-8"))
    texts = ev / "census" / "texts.jsonl"
    assert hashlib.sha256(texts.read_bytes()).hexdigest() == card["population"]["census"]["texts_sha256"]
    cen = Census()
    with open(texts, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            if C.served(r) and r["p"] == "train" and "r" not in r:
                cen.add(r["S"], r["W"], r["X"], r["num"], r.get("T", ()))
    keys, _cls = base_symbols(cen, BaseRule(**card["rule"]))
    assert keys == json.loads((DEFAULT_DIR / SYMBOLS_FILE).read_text(encoding="utf-8"))["keys"]


def test_a_sample_of_the_release_round_trips_through_the_committed_base(paths):
    """Every 97th print of the release: symbols, base ids, text again, byte for byte."""
    from scmd.common.schemas import UNK_ID
    from scmd.tok.cst.encode import EncodeRefusal
    from scmd.tok.cst.lex import REFUSALS
    from scmd.tok.cst.symbols import SYMBOL_REFUSALS, SymbolRefusal
    from scmd.tok.cst.tokenizer import Cst2k
    rel, _ev = paths
    tok = Cst2k.base()
    n = ok = 0
    reasons = set()
    with open(rel / "text" / "renders.jsonl", encoding="utf-8") as fh:
        for line in itertools.islice(fh, 0, None, 97):
            r = json.loads(line)
            if r.get("text") is None:
                continue
            n += 1
            refs = [(s, e, c, k) for s, e, k, c, _p in r["spans"] if c is not None]
            locs = [(s, e, "".join(p for _k, p in name)) for s, e, _i, name, _pp in r["locals"]]
            try:
                sym = tok.symbolise(r["text"], refs, locs)
                ids, holes = tok.encode(sym)
            except (SymbolRefusal, EncodeRefusal) as e:
                reasons.add(e.reason)
                continue
            assert UNK_ID not in ids
            assert tok.decode(ids, sym.hole_text) == r["text"], f"c{r['c']}:{r['form']}"
            ok += 1
    assert n > 3000 and ok / n > 0.9
    assert reasons <= set(REFUSALS) | set(SYMBOL_REFUSALS) | {
        "undeclared_word", "unseen_token", "unseen_local", "unseen_numeral", "unseen_symbol"}


def test_the_certification_rows_re_derive_from_the_per_text_evidence(paths):
    """`summarise_measure` over the fitted artifact's per-text records gives the rows the note
    reports: round trip 1.0, no `<unk>`, no spelled constant outside the exempt classes, span
    alignment at least 0.995, pure/HF parity, a certified fit text."""
    import argparse
    import cst2k_release as C
    _rel, ev = paths
    from scmd.tok.cst.tokenizer import DEFAULT_DIR
    recs = [json.loads(line) for line in open(ev / "measure" / "texts.jsonl", encoding="utf-8")]
    stored = json.loads((ev / "measure" / "measurements.json").read_text(encoding="utf-8"))
    a = argparse.Namespace(artifact=str(DEFAULT_DIR), fit_text=stored["fit_text"])
    doc = C.summarise_measure(recs, a)
    rows = {r["key"]: r for r in doc["rows"]}
    for key in ("v5e.cst2k_round_trip_frac", "v5e.cst2k_unk", "v5e.cst2k_spelled_constants",
                "v5e.cst2k_span_alignment_frac", "v5e.cst2k_pure_parity", "v5e.cst2k_fit_text_certified"):
        assert rows[key]["verdict"] == "PASS", (key, rows[key]["measured"])
    assert [(r["key"], r["measured"]) for r in stored["rows"]] == [(r["key"], r["measured"]) for r in doc["rows"]]
