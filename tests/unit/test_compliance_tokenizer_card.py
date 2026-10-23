"""Article 13(a)2's card lookup on a view bundle (WP-M V01-g02).

A view bundle names its tokenizer by `tokenizer_key` `cst2k` and by `tokenizer_id`. Two committed
cst2k artifacts carry that key: `artifacts/cst2k` (v5e) and `artifacts/cst2k_v6` (the v6 view's).
`test_article13_the_tokenizer_is_fit_to_comment_free_text` read `cst2k`'s card for every `cst2k`
bundle, so it was red on the v6 view, whose cst2k_v6 card certifies a comment-free fit: a verdict
about the suite, not the corpus. The card is the committed one whose `tokenizer_id` is the bundle's.
The test itself runs here, on a stub bundle, through the suite's own `SCMD_COMPLIANCE_BUNDLE`.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("constitution_v6m",
                                               _ROOT / "tests" / "compliance" / "test_constitution.py")
tc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tc)

ARTIFACTS = _ROOT / "scmd" / "tok" / "artifacts"


def _id(dirname: str) -> str:
    return json.loads((ARTIFACTS / dirname / "CARD.json").read_text(encoding="utf-8"))["tokenizer_id"]


def _run(monkeypatch, tmp_path, tokenizer_id: str) -> None:
    p = tmp_path / "view_bundle.json"
    p.write_text(json.dumps({"kind": "view", "tokenizer_key": "cst2k", "tokenizer_id": tokenizer_id,
                             "rows": [], "absent": []}), encoding="utf-8")
    monkeypatch.setenv("SCMD_COMPLIANCE_BUNDLE", str(p))
    tc.bundle.cache_clear()
    try:
        tc.test_article13_the_tokenizer_is_fit_to_comment_free_text()
    finally:
        tc.bundle.cache_clear()


def test_a_cst2k_v6_bundle_reads_the_cst2k_v6_card(monkeypatch, tmp_path):
    assert _id("cst2k_v6") != _id("cst2k")
    _run(monkeypatch, tmp_path, _id("cst2k_v6"))


def test_a_cst2k_v5e_bundle_still_reads_the_cst2k_card(monkeypatch, tmp_path):
    _run(monkeypatch, tmp_path, _id("cst2k"))


def test_a_bundle_whose_tokenizer_no_committed_card_has_fails(monkeypatch, tmp_path):
    with pytest.raises(AssertionError, match="no committed cst2k card has the tokenizer_id"):
        _run(monkeypatch, tmp_path, "0" * 64)
