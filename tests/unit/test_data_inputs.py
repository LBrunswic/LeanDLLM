"""Which artifacts a shard was built from, resolved by content — `scmd.data.inputs`.

WHAT THESE GUARD. `doc/corpus-review-2026-08-19.md` §6 measured the training path resolving
corpus_v2's `records.jsonl` and `deps.jsonl` for a corpus_v3 shard, with exit 0, because
`ARTIFACT_DIRS` carries one `extract`/`deps` pair and had no shard-aware route. Those two files feed
`premise_universe` -> `premise_rest` -> `PremisePools.build`, i.e. the entire premise universe and
distractor pool. §8 found the same defect in five shipped instruments.

Everything here runs on a TEMP tree with hand-written bytes, so it is `unit` and needs no
`$data_root`: the property under test is the resolution rule, not this host's corpus.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from scmd.data.inputs import (CorpusInputs, InputResolutionError, resolve_corpus_inputs,
                              sha256_file, shard_input_shas)
from scmd.lean.corpus import ARTIFACT_DIRS


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


@pytest.fixture()
def tree(tmp_path: Path) -> dict[str, Path]:
    """A corpus root with BOTH artifact layouts populated, which is the situation on node1 and the
    only one in which a positional default can be wrong."""
    corpus = tmp_path / "corpus"
    sweep = corpus / "v3d"
    (sweep / "extract").mkdir(parents=True)
    (sweep / "deps").mkdir(parents=True)
    (sweep / "hypo").mkdir(parents=True)
    (corpus / ARTIFACT_DIRS["extract"]).mkdir(parents=True)
    (corpus / ARTIFACT_DIRS["deps"]).mkdir(parents=True)
    (corpus / ARTIFACT_DIRS["hypo"]).mkdir(parents=True)
    paths = {
        "v3_records": sweep / "extract" / "records.jsonl",
        "v3_deps": sweep / "deps" / "deps.jsonl",
        "v3_bank": sweep / "hypo" / "hypo.jsonl",
        "v2_records": corpus / ARTIFACT_DIRS["extract"] / "records.jsonl",
        "v2_deps": corpus / ARTIFACT_DIRS["deps"] / "deps.jsonl",
        "v2_bank": corpus / ARTIFACT_DIRS["hypo"] / "hypo.jsonl",
    }
    for k, p in paths.items():
        p.write_bytes(k.encode())
    paths["corpus"] = corpus
    return paths


def _shard(tmp_path: Path, name: str, extra: dict) -> Path:
    d = tmp_path / "shards" / name
    d.mkdir(parents=True)
    (d / "manifest.json").write_text(json.dumps({"extra": extra}))
    return d


def test_a_shard_that_records_its_shas_gets_the_artifacts_it_names(tmp_path, tree):
    """The A1 case. Both layouts are present and the shard's digests pick the right one — which is
    the whole property, since a positional default would answer with the other."""
    shard = _shard(tmp_path, "corpus_v3", {
        "records_sha": _sha(b"v3_records"), "deps_sha": _sha(b"v3_deps"),
        "hyp_bank_sha": _sha(b"v3_bank")})
    got = resolve_corpus_inputs(tree["corpus"], shard_dir=shard, want_hyp_bank=True)
    assert got.records == tree["v3_records"]
    assert got.deps == tree["v3_deps"]
    assert got.hyp_bank == tree["v3_bank"]
    assert got.verified()
    assert all(v.startswith("sha-matched") for v in got.provenance.values())


def test_a_shard_whose_sha_matches_nothing_on_this_host_is_refused(tmp_path, tree):
    """The direction that matters: a WRONG answer with exit 0 is what this replaces, so a shard
    naming bytes this host does not hold must stop rather than fall back to something plausible."""
    shard = _shard(tmp_path, "corpus_vX", {"records_sha": _sha(b"never-written"),
                                           "deps_sha": _sha(b"v3_deps")})
    with pytest.raises(InputResolutionError) as exc:
        resolve_corpus_inputs(tree["corpus"], shard_dir=shard)
    msg = str(exc.value)
    assert "REFUSED" in msg
    # It must name what it hashed, or the operator cannot act on the refusal.
    assert str(tree["v3_records"]) in msg and str(tree["v2_records"]) in msg


def test_a_pre_contract_shard_refuses_for_an_instrument_and_defaults_for_the_run(tmp_path, tree):
    """corpus_v1 and corpus_v2 predate `records_sha`/`deps_sha`, and the two callers correctly want
    different answers — which is why `missing_sha` exists rather than one global policy.

    An instrument asked to measure a named shard must refuse: guessing is the §8 defect. The run
    path must NOT, because its pre-A1 behaviour was a documented state and not an error, and
    turning a corpus that trains today into a crash on resume is a regression dressed as rigour.
    """
    shard = _shard(tmp_path, "corpus_v2", {"hyp_bank_sha": _sha(b"v2_bank")})
    with pytest.raises(InputResolutionError, match="records no sha"):
        resolve_corpus_inputs(tree["corpus"], shard_dir=shard, missing_sha="refuse")
    got = resolve_corpus_inputs(tree["corpus"], shard_dir=shard, want_hyp_bank=True,
                                missing_sha="versioned")
    assert got.records == tree["v2_records"] and got.deps == tree["v2_deps"]
    # PER KIND, not per shard: the one digest it DOES record is still resolved by content.
    assert got.hyp_bank == tree["v2_bank"]
    assert got.provenance["hyp_bank"].startswith("sha-matched")
    assert got.provenance["records"].startswith("UNVERIFIED")
    assert not got.verified(), "a versioned default must never read as verified"


def test_no_shard_named_is_the_pre_a1_behaviour_exactly(tmp_path, tree):
    """The inertness claim. Ten call sites pass no shard, and every one of them must keep resolving
    through `ARTIFACT_DIRS` as before, or this module is a silent re-pointing of the whole tree —
    the same failure with a different sign, which is why an `ARTIFACT_DIRS` bump was refused."""
    got = resolve_corpus_inputs(tree["corpus"])
    assert got.records == tree["v2_records"]
    assert got.deps == tree["v2_deps"]
    assert got.hyp_bank is None, "the bank is resolved only when asked for"


def test_an_explicit_path_wins_and_is_never_hashed(tmp_path, tree):
    """The escape hatch a refusal needs. `--records`/`--deps` state what the caller means, so they
    are taken verbatim even against a shard whose digests say otherwise."""
    shard = _shard(tmp_path, "corpus_v3", {"records_sha": _sha(b"v3_records"),
                                           "deps_sha": _sha(b"v3_deps")})
    got = resolve_corpus_inputs(tree["corpus"], shard_dir=shard,
                                records=tree["v2_records"], deps=tree["v2_deps"])
    assert got.records == tree["v2_records"] and got.deps == tree["v2_deps"]
    assert got.provenance["records"].startswith("explicit")


def test_an_explicit_path_that_does_not_exist_is_an_error_not_a_fallback(tmp_path, tree):
    with pytest.raises(InputResolutionError, match="missing input"):
        resolve_corpus_inputs(tree["corpus"], records=tmp_path / "nope.jsonl")


def test_missing_sha_only_accepts_the_two_policies(tmp_path, tree):
    with pytest.raises(ValueError, match="missing_sha"):
        resolve_corpus_inputs(tree["corpus"], missing_sha="whatever")


def test_shard_input_shas_maps_manifest_fields_to_kinds(tmp_path):
    shard = _shard(tmp_path, "s", {"records_sha": "a", "deps_sha": "b", "hyp_bank_sha": "c"})
    assert shard_input_shas(shard) == {"records": "a", "deps": "b", "hyp_bank": "c"}
    bare = _shard(tmp_path, "bare", {})
    assert shard_input_shas(bare) == {"records": None, "deps": None, "hyp_bank": None}


def test_sha256_file_agrees_with_hashlib(tmp_path):
    p = tmp_path / "x"
    p.write_bytes(b"abc" * 1000)
    assert sha256_file(p) == hashlib.sha256(b"abc" * 1000).hexdigest()


def test_verified_is_a_property_of_provenance_not_of_the_paths():
    """`verified()` is what a caller reads to tell 'the shard said so' from 'it was the only one
    there', so it must key on HOW each input was chosen and nothing else."""
    ok = CorpusInputs(Path("r"), Path("d"), None,
                      {"records": "sha-matched aa at r", "deps": "explicit d"})
    assert ok.verified()
    weak = CorpusInputs(Path("r"), Path("d"), None,
                        {"records": "sha-matched aa at r",
                         "deps": "UNVERIFIED: shard records no sha for deps; versioned default d"})
    assert not weak.verified()
