"""The declaration ordinal a shard row carries, and why a partial one is refused.

`decls.txt` is not a key on this corpus: corpus_v5b holds 995 duplicated names over 3,100 rows, and
EVERY one of those names is declared in more than one module (139 in more than one library). So a
`{name: row}` map loses the module a row came from, and a `{name: [rows]}` map cannot say which
declaration is which. `prov` is the repair — the row's index among all declarations of
`records.jsonl` — and these tests pin the three properties that make it trustworthy: it round-trips
past the uint16 ceiling, it is absent-or-total rather than partial, and adding it moves no id.
"""

from __future__ import annotations

import json

import pytest

from scmd.common.schemas import SHARD_SCHEMA
from scmd.data.shard import (ARRAYS, MANIFEST, Example, Manifest, ShardError, ShardGeometry,
                             ShardReader, write_shard)

V = 16384


def _geom(**kw) -> ShardGeometry:
    return ShardGeometry(vocab_size=kw.pop("vocab_size", V), **kw)


def _manifest(geom: ShardGeometry, **kw) -> Manifest:
    return Manifest(schema=SHARD_SCHEMA, corpus_id=kw.pop("corpus_id", "corpus-abc"),
                    tokenizer_id="tok-def", geometry=geom, n_examples=0,
                    split=kw.pop("split", "file"), seed=kw.pop("seed", 0), **kw)


def _ex(i: int, *, ordinal: int | None = None) -> Example:
    prov = () if ordinal is None else (ordinal >> 16, ordinal & 0xFFFF)
    return Example(decl=f"Foo.bar{i}", target=[10, 11], proof=[20, V + 0], premises=[[30]],
                   deps=["p"], prov=prov)


def _write(tmp_path, examples, geom=None):
    geom = geom or _geom()
    return write_shard(tmp_path, iter(examples), manifest=_manifest(geom), geom=geom)


def test_the_decl_ordinal_survives_the_write_read_roundtrip_past_the_uint16_ceiling(tmp_path):
    """891,497 declarations do not fit in a uint16, which is why the value is a (hi, lo) pair."""
    ords = [0, 1, 65535, 65536, 698_735, 891_496]
    _write(tmp_path, [_ex(i, ordinal=o) for i, o in enumerate(ords)])
    r = ShardReader(tmp_path)
    assert r.has_prov
    assert [r.example(i)["decl_ord"] for i in range(len(ords))] == ords
    assert list(r.decl_ords()) == ords


def test_decl_ords_is_vectorised_and_agrees_with_the_row_by_row_read(tmp_path):
    ords = [5, 70_000, 123_456, 4]
    _write(tmp_path, [_ex(i, ordinal=o) for i, o in enumerate(ords)])
    r = ShardReader(tmp_path)
    assert list(r.decl_ords()) == [r.example(i)["decl_ord"] for i in range(len(ords))]


def test_a_shard_without_provenance_reads_as_it_always_did_and_reports_no_capability(tmp_path):
    """The `spans` precedent: absent files are a capability, never an error."""
    _write(tmp_path, [_ex(i) for i in range(3)])
    assert not (tmp_path / "prov.u16").stat().st_size
    for f in ("prov.u16", "prov.off"):
        (tmp_path / f).unlink()
    man = json.loads((tmp_path / MANIFEST).read_text(encoding="utf-8"))
    man["array_sha"] = {k: v for k, v in man["array_sha"].items() if not k.startswith("prov")}
    (tmp_path / MANIFEST).write_text(json.dumps(man), encoding="utf-8")
    r = ShardReader(tmp_path)
    assert not r.has_prov
    assert r.example(0)["decl_ord"] is None
    assert r.decl_ords() is None
    assert r.verify_arrays() == []


def test_a_partial_provenance_array_is_refused_at_write_time(tmp_path):
    """Unlike `spans`, which is legitimately empty for a term proof, a half-populated join is a
    defect: it would attribute some rows and silently skip others, which is the exact failure the
    array exists to prevent."""
    with pytest.raises(ShardError, match="partial provenance|1 of 2"):
        _write(tmp_path, [_ex(0, ordinal=7), _ex(1)])


def test_provenance_is_attested_by_the_manifest_like_every_other_array(tmp_path):
    _write(tmp_path, [_ex(0, ordinal=9)])
    man = json.loads((tmp_path / MANIFEST).read_text(encoding="utf-8"))
    assert "prov.u16" in man["array_sha"] and "prov.off" in man["array_sha"]
    assert man["extra"]["provenance"]["format"] == "decl_ord_u16_pair_v1"
    assert man["extra"]["provenance"]["n_with_prov"] == 1
    p = tmp_path / "prov.u16"
    data = bytearray(p.read_bytes())
    data[0] ^= 1
    p.write_bytes(bytes(data))
    bad = ShardReader(tmp_path).verify_arrays()
    assert len(bad) == 1 and bad[0].startswith("prov.u16")


def test_a_sidecar_in_the_shard_directory_is_not_hashed_as_an_array(tmp_path):
    """`array_sha` reads `ARRAYS`, not a glob.

    `tools/corpus/shard_metrics.py` writes `metrics.u16` INTO the shard directory. Under the glob
    this replaces, a rebuild in place of a shard that already carried a sidecar hashed the sidecar
    into the shard's own attestation — so `verify_arrays` would depend on a file no build produces,
    and deleting the sidecar would make the shard fail its own manifest.
    """
    (tmp_path / "metrics.u16").write_bytes(b"\x00\x01\x02\x03")
    _write(tmp_path, [_ex(0, ordinal=3)])
    man = json.loads((tmp_path / MANIFEST).read_text(encoding="utf-8"))
    assert "metrics.u16" not in man["array_sha"]
    assert set(man["array_sha"]) <= {f"{k}.{e}" for k in ARRAYS for e in ("u16", "off")}
    (tmp_path / "metrics.u16").unlink()
    assert ShardReader(tmp_path).verify_arrays() == []


def test_adding_the_seventh_array_does_not_move_the_corpus_id_or_the_schema(tmp_path):
    """`corpus_id` is computed from `build_config`, which holds no array list — so provenance is
    free of it by construction, and this is the check that says so."""
    a = _write(tmp_path / "with", [_ex(i, ordinal=i) for i in range(3)])
    b = _write(tmp_path / "without", [_ex(i) for i in range(3)])
    assert a.corpus_id == b.corpus_id
    assert a.schema == b.schema == SHARD_SCHEMA
    for k in ("target", "proof", "premise", "premise_len"):
        assert a.array_sha[f"{k}.u16"] == b.array_sha[f"{k}.u16"]
        assert a.array_sha[f"{k}.off"] == b.array_sha[f"{k}.off"]


@pytest.mark.parametrize("prov", [(1,), (1, 2, 3)])
def test_a_prov_that_is_not_a_pair_is_refused(tmp_path, prov):
    ex = Example(decl="d", target=[1], proof=[2], premises=[], deps=[], prov=prov)
    with pytest.raises(ShardError, match="expected 0 or a"):
        _write(tmp_path, [ex])


def test_a_prov_value_past_the_uint16_ceiling_is_refused_rather_than_wrapped(tmp_path):
    ex = Example(decl="d", target=[1], proof=[2], premises=[], deps=[], prov=(0, 65536))
    with pytest.raises(ShardError, match="not a uint16"):
        _write(tmp_path, [ex])
