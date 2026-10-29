"""Amendment row 7's checks, quiet on a clean database and firing on each negative control.

The subject is `tests/fixtures/compliance_database_bundle_mini.json`, the database bundle of
scmd-bench's mini release (database 5e8aa8ee…, 13 rows; `tools/corpus/compliance_bundle.py --database
--all-rows`). The checks are `tests/compliance/test_database.py`'s, loaded from that file, so the
measure-tier suite and this unit-tier proof run one definition. The controls:
- NC-11: one reference span deleted, the text unchanged;
- NC-12: spans that overlap, or fall outside their text;
- NC-13: a view that writes a BASE reference as name text;
- NC-14: a view built against a different database, which the builder refuses;
- NC-15: gold assembled by NAME on a fixture whose two constants share a name.
"""
from __future__ import annotations

import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
FIXTURE = REPO / "tests" / "fixtures" / "compliance_database_bundle_mini.json"

_spec = importlib.util.spec_from_file_location("compliance_db", REPO / "tests" / "compliance" / "test_database.py")
cdb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cdb)
from tools.corpus.compliance_bundle import refuse_kind  # noqa: E402


def mini():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_the_clean_database_passes_every_check():
    b = mini()
    assert b["kind"] == "database" and len(b["rows"]) == 13
    assert not cdb.names_its_database(b)
    assert not cdb.span_violations(b)
    assert not cdb.spelled_outside_references(b)
    assert not cdb.comment_rows(b)
    assert not cdb.noncanonical(b)


def _row_with_head(b):
    """The first row whose statement has a `term` span (a head the delaborator tagged)."""
    for i, r in enumerate(b["rows"]):
        for k, sp in enumerate(r["target_refs"] or ()):
            if sp[3] == "term":
                return i, k
    raise AssertionError("the fixture has no statement head span")


def test_nc11_a_deleted_span_leaves_a_spelled_constant():
    b = mini()
    i, k = _row_with_head(b)
    del b["rows"][i]["target_refs"][k]
    bad = cdb.spelled_outside_references(b)
    assert bad and bad[0][0] == b["rows"][i]["name"]
    # and no recorded gap's shape covers it: the classified test fires too
    assert cdb.unrecorded(b) and cdb.unrecorded(b)[0][0] == b["rows"][i]["name"]
    assert not cdb.unrecorded(mini())


def test_nc12_overlapping_and_out_of_range_spans_are_refused():
    b = mini()
    i, k = _row_with_head(b)
    s, e, c, kind = b["rows"][i]["target_refs"][k]
    b["rows"][i]["target_refs"].append([s, e + 1, c + 1, "term"])            # overlaps
    assert any("overlap" in m for _, m in cdb.span_violations(b))
    b = mini()
    b["rows"][i]["target_refs"][k][1] = len(b["rows"][i]["target"]) + 3      # past the text
    assert any("outside" in m for _, m in cdb.span_violations(b))


def test_a_comment_or_a_noncanonical_local_is_caught():
    b = mini()
    p = next(r for r in b["rows"] if r.get("proof"))
    p["proof"] += " -- a note"
    assert cdb.comment_rows(b) == [p["name"]]
    b = mini()
    b["rows"][0]["locals"] = ["n"]
    assert cdb.noncanonical(b)


@pytest.mark.parametrize("mutate, why", [
    (lambda b: b.update(tokenizer_key="ms16k"), "tokenizer"),
    (lambda b: b.pop("database_id"), "database_id"),
    (lambda b: b["rows"][0].update(target_refs=None), "spans"),
    (lambda b: b.update(kind="banana"), "unknown"),
])
def test_a_database_bundle_is_refused_for_its_kind(mutate, why):
    b = mini()
    mutate(b)
    assert why in (refuse_kind(b) or "")


def test_a_shard_bundle_must_name_its_tokenizer():
    assert "tokenizer" in refuse_kind({"kind": "shard"}) and refuse_kind({"tokenizer_key": "ms16k"}) is None


# ---- the view controls, on the view layer's hand-built database --------------------------------

def _view_parts():
    sys.path.insert(0, str(REPO / "tests" / "unit"))
    import test_view_build as T
    return T


def test_nc13_a_view_writing_a_base_reference_as_text_is_a_token_violation(tmp_path):
    from scmd.data.view.audit import audit_view
    from scmd.data.view.build import build_view
    from scmd.data.view.source import FixtureLayer
    T = _view_parts()
    layer = FixtureLayer(T._wide_fixture())
    tok = T.CharTok()
    tok.decode_codec = lambda ids: "".join(chr(i - 1) for i in ids if 0 < i < 1000)
    build_view(layer, T.spec(references={"term": "text"}), tok, tmp_path, vocab_size=T.V,
               tokenizer_id="t" * 64)
    a = audit_view(tmp_path, layer, tok)
    assert a["reference_without_pointer"] > 0 and a["reference_token_violations"] >= a["reference_without_pointer"]
    assert a["denoting_spans_written_as_text"].get("term", 0) > 0


def test_nc14_a_view_refuses_another_database():
    from scmd.data.view.build import ViewBuilder
    from scmd.data.view.source import FixtureLayer
    T = _view_parts()
    doc = copy.deepcopy(T.FIX)
    doc["database_id"] = "e" * 64
    with pytest.raises(ValueError, match="NC-14"):
        ViewBuilder(FixtureLayer(doc), T.spec(), T.CharTok(), vocab_size=T.V)


def test_nc15_gold_assembled_by_name_on_duplicate_names_is_caught(tmp_path):
    """Two constants share the name `Dup.lemma` (two modules). The row cites the second. By id, the
    view's gold is right. Re-assemble gold BY NAME, the way corpus_v5c's `from_host` did (FR-1), and
    the audit's depth-1 check fails."""
    import numpy as np

    from scmd.data.view.audit import audit_view
    from scmd.data.view.build import build_view
    from scmd.data.view.source import FixtureLayer
    T = _view_parts()
    doc = copy.deepcopy(T.FIX)
    sig = {"text": "(x₀ : ℕ) : x₀ = x₀", "refs": []}
    doc["constants"]["40"] = {"name": "Dup.lemma", "module": "Mini.M1", "role": "premise", "sig": sig}
    doc["constants"]["41"] = {"name": "Dup.lemma", "module": "Mini.M2", "role": "premise", "sig": sig}
    doc["constants"]["42"] = {"name": "Mini.A.dup_user", "module": "Mini.Targets.A", "role": "premise"}
    doc["rows"] = [{"row": 0, "const_id": 42, "module": "Mini.Targets.A", "status": "ok",
                    "statement": {"text": "(x₀ : ℕ) : x₀ = x₀", "refs": []},
                    "proof": {"text": ":= Dup.lemma x₀", "refs": [[3, 12, 41, "term"]]}}]
    layer = FixtureLayer(doc)
    tok = T.CharTok()
    tok.decode_codec = lambda ids: "".join(chr(i - 1) for i in ids if 0 < i < 1000)
    build_view(layer, T.spec(), tok, tmp_path, vocab_size=T.V, tokenizer_id="t" * 64)
    assert audit_view(tmp_path, layer, tok)["depth1_in_base_frac"] == 1.0
    first_by_name = {}
    for k, c in sorted(doc["constants"].items(), key=lambda kv: int(kv[0])):
        first_by_name.setdefault(c["name"], int(k))
    gold = np.fromfile(tmp_path / "gold.u16", dtype=np.uint16)
    ids = [(int(gold[j]) << 16) | int(gold[j + 1]) for j in range(0, len(gold), 2)]
    by_name = [first_by_name[doc["constants"][str(c)]["name"]] for c in ids]
    np.asarray([v for c in by_name for v in (c >> 16, c & 0xFFFF)], dtype=np.uint16).tofile(tmp_path / "gold.u16")
    assert by_name != ids and audit_view(tmp_path, layer, tok)["depth1_in_base_frac"] < 1.0
