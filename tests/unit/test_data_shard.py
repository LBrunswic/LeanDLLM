"""Shard schema v1: what it refuses, and the one indexing choice everything downstream rests on.

A shard that reads back wrong does not crash — it trains a model on garbage and the loss curve looks
plausible. So every check here is about refusing rather than repairing.
"""

from __future__ import annotations

import json

import pytest

from scmd.common.schemas import K_MAX, LP, LT, LY, SHARD_SCHEMA, out_dim
from scmd.data.shard import (MANIFEST, Example, Manifest, ShardError, ShardGeometry, ShardReader,
                             write_shard)

V = 16384


def _geom(**kw) -> ShardGeometry:
    return ShardGeometry(vocab_size=kw.pop("vocab_size", V), **kw)


def _manifest(geom: ShardGeometry, **kw) -> Manifest:
    return Manifest(schema=SHARD_SCHEMA, corpus_id=kw.pop("corpus_id", "corpus-abc"),
                    tokenizer_id="tok-def", geometry=geom, n_examples=0,
                    split=kw.pop("split", "file"), seed=kw.pop("seed", 0), **kw)


def _example(i: int, *, deps=("p", "q"), proof=None) -> Example:
    return Example(decl=f"Foo.bar{i}", target=[10, 11, 12],
                   proof=list(proof if proof is not None else [20, 21, V + 0, 22, V + 1]),
                   premises=[[30, 31], [32]][:len(deps)], deps=list(deps))


def _write(tmp_path, examples, geom=None, manifest=None):
    geom = geom or _geom()
    return write_shard(tmp_path, iter(examples), manifest=manifest or _manifest(geom), geom=geom)


# ── round trip ───────────────────────────────────────────────────────────────────────────────────

def test_every_example_reads_back_exactly_as_written(tmp_path):
    exs = [_example(i) for i in range(25)]
    _write(tmp_path, exs)
    r = ShardReader(tmp_path)
    assert len(r) == 25
    for i, want in enumerate(exs):
        got = r.example(i)
        assert got["decl"] == want.decl
        assert list(got["target"]) == list(want.target)
        assert list(got["proof"]) == list(want.proof)
        assert [list(p) for p in got["premises"]] == [list(p) for p in want.premises]


def test_ragged_premises_survive_because_the_lengths_are_stored(tmp_path):
    """Padding to Lp on disk would cost K x Lp uint16 per example whether the slots are used or not."""
    ex = Example(decl="d", target=[1], proof=[2], deps=["a", "b", "c"],
                 premises=[[1, 2, 3, 4, 5], [6], [7, 8]])
    _write(tmp_path, [ex])
    got = ShardReader(tmp_path).example(0)
    assert [list(p) for p in got["premises"]] == [[1, 2, 3, 4, 5], [6], [7, 8]]


def test_an_empty_shard_is_writable_and_readable(tmp_path):
    _write(tmp_path, [])
    assert len(ShardReader(tmp_path)) == 0


# ── the indexing choice ──────────────────────────────────────────────────────────────────────────

def test_a_proof_label_indexes_the_dep_list_and_not_a_base_slot(tmp_path):
    """Slots reshuffle every epoch (§7.1); slot-indexed labels would mean re-tokenising 182,250
    proofs a hundred times. The per-epoch relabel is one gather because of this."""
    ex = _example(0, deps=("p", "q"), proof=[20, V + 1])
    _write(tmp_path, [ex])
    assert list(ShardReader(tmp_path).example(0)["proof"]) == [20, V + 1]

    bad = _example(0, deps=("p", "q"), proof=[20, V + 2])       # only two deps exist
    with pytest.raises(ShardError, match="DEP-indexed"):
        _write(tmp_path, [bad])


def test_an_id_past_v_plus_kmax_is_refused(tmp_path):
    with pytest.raises(ShardError, match="past V"):
        _write(tmp_path, [_example(0, proof=[V + K_MAX])])


def test_the_whole_layout_depends_on_uint16_and_says_so():
    assert out_dim(32768, K_MAX) == 32832 < 65536
    with pytest.raises(ShardError, match="uint16"):
        ShardGeometry(vocab_size=32768, k_max=40000).check()


# ── geometry, which is what a version number would not have caught ───────────────────────────────

def test_a_shard_built_for_a_different_lp_is_refused_rather_than_truncated(tmp_path):
    """S6 moved Lp 32 -> 64 with no format change, so a schema check would have passed."""
    _write(tmp_path, [_example(0)], geom=_geom(lp=32))
    with pytest.raises(ShardError, match="lp=32"):
        ShardReader(tmp_path)
    assert len(ShardReader(tmp_path, check_geometry=False)) == 1, "readable when asked explicitly"


@pytest.mark.parametrize("field,value", [("lt", 64), ("ly", 128), ("k_max", 32), ("d_max", 99)])
def test_every_geometry_field_is_checked_not_just_lp(tmp_path, field, value):
    _write(tmp_path, [_example(0)], geom=_geom(**{field: value}))
    with pytest.raises(ShardError, match=f"{field}={value}"):
        ShardReader(tmp_path)


def test_the_current_geometry_is_the_frozen_one():
    g = ShardGeometry(vocab_size=V)
    assert (g.lp, g.lt, g.ly, g.k_max) == (LP, LT, LY, K_MAX)
    g.assert_current()


def test_an_unknown_schema_major_is_refused_with_no_best_effort_path(tmp_path):
    _write(tmp_path, [_example(0)])
    p = tmp_path / MANIFEST
    doc = json.loads(p.read_text(encoding="utf-8"))
    doc["schema"] = SHARD_SCHEMA + 1
    p.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(ShardError, match="no best-effort path"):
        ShardReader(tmp_path)


# ── budget ───────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("kind,ex", [
    ("target", Example(decl="d", target=[1] * (LT + 1), proof=[2], premises=[], deps=[])),
    ("proof", Example(decl="d", target=[1], proof=[2] * (LY + 1), premises=[], deps=[])),
    ("premise", Example(decl="d", target=[1], proof=[2], premises=[[3] * (LP + 1)], deps=["a"])),
    ("premises", Example(decl="d", target=[1], proof=[2], premises=[[3]] * (K_MAX + 1),
                         deps=["a"] * (K_MAX + 1))),
])
def test_an_example_over_budget_raises_at_write_time(tmp_path, kind, ex):
    with pytest.raises(ShardError):
        _write(tmp_path, [ex])


def test_a_rendered_premise_count_that_disagrees_with_the_deps_is_refused(tmp_path):
    ex = Example(decl="d", target=[1], proof=[2], premises=[[3], [4]], deps=["a"])
    with pytest.raises(ShardError, match="rendered vs"):
        _write(tmp_path, [ex])


# ── determinism and identity ─────────────────────────────────────────────────────────────────────

def test_the_same_examples_produce_byte_identical_arrays(tmp_path):
    """`shard_manifest_sha` is what makes 'the AR baseline saw the same data' checkable (§9)."""
    a = _write(tmp_path / "a", [_example(i) for i in range(30)])
    b = _write(tmp_path / "b", [_example(i) for i in range(30)])
    assert a.array_sha == b.array_sha
    assert ShardReader(tmp_path / "a").verify_arrays() == []


def test_a_tampered_array_fails_its_own_manifest(tmp_path):
    _write(tmp_path, [_example(i) for i in range(10)])
    p = tmp_path / "proof.u16"
    data = bytearray(p.read_bytes())
    data[0] ^= 0xFF
    p.write_bytes(bytes(data))
    bad = ShardReader(tmp_path).verify_arrays()
    assert len(bad) == 1 and bad[0].startswith("proof.u16")


def test_a_decl_list_that_disagrees_with_the_manifest_count_is_refused(tmp_path):
    _write(tmp_path, [_example(i) for i in range(6)])
    (tmp_path / "decls.txt").write_text("only\none\n", encoding="utf-8")
    with pytest.raises(ShardError, match="against a manifest"):
        ShardReader(tmp_path)


def test_the_manifest_records_what_a_rebuild_would_need(tmp_path):
    m = _write(tmp_path, [_example(i) for i in range(4)], manifest=_manifest(_geom(), seed=7))
    doc = json.loads((tmp_path / MANIFEST).read_text(encoding="utf-8"))
    assert doc["n_examples"] == 4 and doc["seed"] == 7 and doc["split"] == "file"
    assert doc["corpus_id"] and doc["tokenizer_id"]
    assert doc["geometry"]["lp"] == LP and doc["geometry"]["vocab_size"] == V
    assert set(doc["array_sha"]) >= {"proof.u16", "target.u16", "premise.u16"}
    assert Manifest.from_dict(doc).n_examples == 4


# ── the sixth array (S25 / GAP-M5-007) ───────────────────────────────────────────────────────────

def test_spans_survive_the_write_read_roundtrip_exactly(tmp_path):
    exs = [Example(decl="a", target=[1], proof=[2, 3, 4, 5], premises=[], deps=[],
                   spans=[(0, 2), (2, 4)]),
           Example(decl="b", target=[1], proof=[2, 3], premises=[], deps=[], spans=[]),
           Example(decl="c", target=[1], proof=[2, 3, 4], premises=[], deps=[],
                   spans=[(1, 3)])]
    _write(tmp_path, exs)
    r = ShardReader(tmp_path)
    assert r.has_spans
    assert r.example(0)["spans"] == [(0, 2), (2, 4)]
    assert r.example(1)["spans"] == [], "a zero-span example reads an EMPTY list, not None"
    assert r.example(2)["spans"] == [(1, 3)]
    extra = r.manifest.extra["tactic_spans"]
    assert extra["format"] == "token_pairs_v1"
    assert extra["n_with_spans"] == 2 and extra["n_spans"] == 3


def test_a_pre_s25_shard_reads_as_it_always_did_and_reports_no_capability(tmp_path):
    """Capability, not content: absent files -> has_spans False, example()['spans'] is None.

    None vs [] is the load-bearing distinction — collate ships the key on the READER capability,
    so a corpus_v2 batch carries no key and the objective's p_tac refusal stays live for it.
    """
    _write(tmp_path, [_example(i) for i in range(3)])
    for f in ("spans.u16", "spans.off"):
        (tmp_path / f).unlink()
    man = json.loads((tmp_path / MANIFEST).read_text(encoding="utf-8"))
    man["extra"].pop("tactic_spans", None)
    man["array_sha"] = {k: v for k, v in man["array_sha"].items() if not k.startswith("spans")}
    (tmp_path / MANIFEST).write_text(json.dumps(man), encoding="utf-8")
    r = ShardReader(tmp_path)
    assert not r.has_spans
    assert r.example(0)["spans"] is None
    assert r.verify_arrays() == []


def test_span_pairs_are_attested_by_the_manifest_like_every_other_array(tmp_path):
    _write(tmp_path, [Example(decl="a", target=[1], proof=[2, 3], premises=[], deps=[],
                              spans=[(0, 2)])])
    man = json.loads((tmp_path / MANIFEST).read_text(encoding="utf-8"))
    assert "spans.u16" in man["array_sha"] and "spans.off" in man["array_sha"]
    p = tmp_path / "spans.u16"
    data = bytearray(p.read_bytes())
    data[0] ^= 1
    p.write_bytes(bytes(data))
    bad = ShardReader(tmp_path).verify_arrays()
    assert len(bad) == 1 and bad[0].startswith("spans.u16")


@pytest.mark.parametrize("spans,msg", [
    ([(0, 99)], "outside"),
    ([(3, 2)], "outside"),
    ([(2, 2)], "outside"),
    ([(2, 4), (0, 1)], "not sorted"),
])
def test_a_malformed_span_is_refused_at_write_time(tmp_path, spans, msg):
    ex = Example(decl="d", target=[1], proof=[2, 3, 4, 5], premises=[], deps=[], spans=spans)
    with pytest.raises(ShardError, match=msg):
        _write(tmp_path, [ex])


def test_overlapping_spans_are_legal_because_atomic_units_owns_the_merge(tmp_path):
    """S5's separability question travels as data; noise.atomic_units merges at train time."""
    ex = Example(decl="d", target=[1], proof=[2, 3, 4, 5], premises=[], deps=[],
                 spans=[(0, 3), (2, 4)])
    _write(tmp_path, [ex])
    assert ShardReader(tmp_path).example(0)["spans"] == [(0, 3), (2, 4)]


# ── corpus_v5c: pointers in the TARGET (ruling 2, 2026-09-26) ────────────────────────────────────

def test_a_target_pointer_indexes_the_dep_list_like_a_proof_pointer(tmp_path):
    ex = _example(0, deps=("p", "q"))
    ex = Example(decl=ex.decl, target=[10, V + 1, 12], proof=ex.proof, premises=ex.premises,
                 deps=ex.deps)
    _write(tmp_path, [ex])
    assert list(ShardReader(tmp_path).example(0)["target"]) == [10, V + 1, 12]


def test_a_target_pointer_past_the_deps_or_past_kmax_is_refused(tmp_path):
    base = _example(0, deps=("p", "q"))
    bad = Example(decl=base.decl, target=[10, V + 2], proof=base.proof, premises=base.premises,
                  deps=base.deps)
    with pytest.raises(ShardError, match="target points at dep 2"):
        _write(tmp_path, [bad])
    worse = Example(decl=base.decl, target=[V + K_MAX], proof=base.proof, premises=base.premises,
                    deps=base.deps)
    with pytest.raises(ShardError, match="target id"):
        _write(tmp_path, [worse])
