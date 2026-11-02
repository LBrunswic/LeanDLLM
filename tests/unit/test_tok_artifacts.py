"""The three artifacts: what each one guarantees, and the one that guarantees nothing.

`legacy` is here as EVIDENCE. GAP-TOK-001 was a paragraph in `reports/S0-M0-harness.md` for four
stages; a paragraph does not fail when someone points a config at the artifact that compresses
better. These tests make the gap mechanical in both directions — the 4.809 it earns and the zero
files it recovers — and they keep failing for as long as the artifact exists, which is forever.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

from scmd.common.schemas import K_MAX, N_SPECIAL, SPECIAL_TOKENS, VOCAB_SIZES, out_dim
from scmd.tok.artifacts import (ARTIFACTS, TRAILING_DELIMS, TRAINABLE, ArtifactMissing,
                                artifact, artifact_path, check_vocab_layout, load_artifact)
from scmd.tok.codec import METASPACE, NEWLINE_MARK


def test_the_three_artifacts_are_on_disk_where_the_registry_says():
    for key, spec in ARTIFACTS.items():
        assert spec.path.is_file(), f"{key} missing at {spec.path}"
        assert spec.path.parent.name == spec.dirname


def test_an_unknown_key_is_an_error_and_never_a_fallback():
    with pytest.raises(KeyError, match="unknown tokenizer artifact"):
        artifact("ms64k")
    with pytest.raises(KeyError):
        artifact("legacy/lean_ws32k.json")   # a path is not a key


@pytest.mark.parametrize("key", sorted(ARTIFACTS))
def test_every_artifact_has_the_frozen_vocabulary_layout(key):
    """Specials at 0..7, no `<ptr:*>`, contiguous ids, exactly V entries.

    `V` is the TOTAL including the specials — not `total + 8`. An off-by-eight here is an embedding
    matrix that indexes past its own end at exactly the tokens that carry the sequence structure.
    """
    doc = load_artifact(key)
    check_vocab_layout(doc, vocab_size=ARTIFACTS[key].vocab_size)
    vocab = doc["model"]["vocab"]
    assert len(SPECIAL_TOKENS) == N_SPECIAL == 8
    assert ARTIFACTS[key].vocab_size in VOCAB_SIZES


@pytest.mark.parametrize("key", sorted(ARTIFACTS))
def test_no_pointer_token_is_in_any_vocabulary(key):
    """§5.3 puts the K slots in the OUTPUT space only. Two routes would split the mass."""
    vocab = load_artifact(key)["model"]["vocab"]
    assert not [t for t in vocab if "<ptr" in t]
    assert out_dim(ARTIFACTS[key].vocab_size) == ARTIFACTS[key].vocab_size + K_MAX


def test_check_vocab_layout_actually_rejects_each_way_it_can_be_wrong():
    """A structural check nobody has seen fail is a structural check nobody has tested."""
    good = load_artifact("ms32k")
    for mutate, why in [
        (lambda d: d["model"]["vocab"].pop(SPECIAL_TOKENS[0]), "a missing special"),
        (lambda d: d["model"]["vocab"].update({"<ptr:0>": 9}), "a pointer token"),
        (lambda d: d["model"]["vocab"].update({"zzz-extra": 99999}), "an id past the end"),
    ]:
        doc = json.loads(json.dumps(good))
        mutate(doc)
        with pytest.raises(ValueError):
            check_vocab_layout(doc, vocab_size=32768)
    with pytest.raises(ValueError):
        check_vocab_layout(good, vocab_size=16384)


# ── GAP-TOK-001, as evidence rather than prose ───────────────────────────────────────────────────

def test_the_legacy_artifact_still_carries_the_defect_it_is_kept_for():
    """`WhitespaceSplit` + `decoder: null`. Both, in the committed bytes.

    If this ever passes with a decoder present, someone has edited the exhibit — and §4's 4.809 then
    describes an artifact that no longer exists.
    """
    doc = load_artifact("legacy")
    assert doc["pre_tokenizer"]["type"] == "WhitespaceSplit"
    assert doc["decoder"] is None, "the legacy artifact has NO decoder; that is the whole gap"


def test_the_legacy_artifact_is_not_retrainable_and_the_new_ones_are():
    assert artifact("legacy").retrainable is False
    assert "legacy" not in TRAINABLE
    for key in TRAINABLE:
        assert artifact(key).retrainable is True


def test_the_legacy_artifact_is_read_only_on_disk():
    """`chmod 444`. Not a security control — a tripwire against `train --which legacy`."""
    import os
    mode = artifact_path("legacy").stat().st_mode
    assert not (mode & 0o222), "the exhibit must not be writable; §4's 4.809 is its only copy"
    assert os.access(artifact_path("legacy"), os.R_OK)


def test_the_pure_tokenizer_refuses_the_legacy_artifact_rather_than_decoding_it_badly():
    """The failure GAP-TOK-001 describes must be an exception, not a silently wrong string."""
    from scmd.tok.pure import ArtifactShapeError, PureTokenizer
    with pytest.raises(ArtifactShapeError, match="GAP-TOK-001"):
        PureTokenizer.from_artifact("legacy")


# ── the WR-21 lesson, applied here before it can recur ───────────────────────────────────────────

#: A file that names one of these filenames for something that is NOT an SCMD artifact. Each entry
#: says what the string refers to; keep it per file and per name, never a directory.
NOT_AN_SCMD_ARTIFACT: dict[str, tuple[str, ...]] = {
    # X-094's competitor sampler pins a downloaded Hugging Face checkpoint and hashes THAT model's
    # own tokenizer.json (pins[repo]["tokenizer_json_sha16"]); no SCMD artifact is read there.
    "tools/x094/sample_vllm.py": ("tokenizer.json",),
}


def test_no_artifact_filename_is_spelled_twice_in_the_source(repo):
    """One definition, in `artifacts.py`. WR-21 is what the second copy costs.

    Scoped to the FILE names. The directory names are exempt because here they are the KEYS —
    `ms32k` is what a caller passes to `artifact()` and what `--which` takes, so it is the public
    vocabulary rather than a second spelling of a private path. That is the difference from the
    corpus case, where `deps` was the key and `deps_v3` the directory, and the two drifted apart.
    """
    names = {spec.filename for spec in ARTIFACTS.values()}
    home = (Path(__import__("scmd.tok.artifacts", fromlist=["x"]).__file__)).resolve()
    offenders = []
    for py in sorted((repo / "scmd").rglob("*.py")) + sorted((repo / "tools").rglob("*.py")):
        if py.resolve() == home:
            continue
        rel = str(py.relative_to(repo))
        for node in ast.walk(ast.parse(py.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Constant) and node.value in names \
                    and node.value not in NOT_AN_SCMD_ARTIFACT.get(rel, ()):
                offenders.append(f"{rel}:{node.lineno} {node.value!r}")
    assert offenders == [], "import from scmd.tok.artifacts instead:\n" + "\n".join(offenders)


def test_the_makefile_asks_the_cli_where_the_artifacts_are(repo):
    lines = [ln for ln in (repo / "Makefile").read_text(encoding="utf-8").splitlines()
             if not ln.lstrip().startswith("#")]
    mk = "\n".join(lines)
    for spec in ARTIFACTS.values():
        assert spec.filename not in mk, f"Makefile spells {spec.filename!r}; ask `cli artifact-path`"


# ── the training card ────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("key", sorted(TRAINABLE))
def test_each_retrained_artifact_ships_the_card_that_says_how_it_was_made(key):
    """A tokenizer with no provenance is a tokenizer whose split nobody can check."""
    card = json.loads(artifact(key).card_path.read_text(encoding="utf-8"))
    assert card["key"] == key
    assert card["vocab_size"] == ARTIFACTS[key].vocab_size
    assert card["n_train_files"] == 7761 and card["n_holdout_files"] == 408
    assert card["initial_alphabet"] == 458, "456 corpus codepoints + the 2 codec markers"
    assert card["roundtrip_files"] == 408 and card["unk_tokens"] == 0
    assert card["codec"] == {"newline_mark": NEWLINE_MARK, "metaspace": METASPACE,
                             "trailing_delims": TRAILING_DELIMS}
    assert len(card["tokenizer_id"]) == 64
    assert card["mathlib_rev"].startswith("fabf563a")


def test_both_new_artifacts_were_trained_on_the_same_split():
    """Different vocab sizes, one partition — or the 16k arm saw files the 32k arm was tested on."""
    cards = [json.loads(artifact(k).card_path.read_text(encoding="utf-8")) for k in TRAINABLE]
    assert len({c["split_sha256"] for c in cards}) == 1


def test_the_tokenizer_id_is_the_hash_of_the_bytes_that_shipped():
    from scmd.common.ids import tokenizer_id
    for key in TRAINABLE:
        card = json.loads(artifact(key).card_path.read_text(encoding="utf-8"))
        assert card["tokenizer_id"] == tokenizer_id(artifact_path(key)), (
            f"{key}'s CARD.json describes different bytes than the artifact beside it")


def test_a_missing_artifact_names_the_command_that_rebuilds_it(tmp_path, monkeypatch):
    import scmd.tok.artifacts as A
    monkeypatch.setattr(A, "ARTIFACT_ROOT", tmp_path)
    with pytest.raises(ArtifactMissing, match="scmd.tok.cli train"):
        A.load_artifact("ms32k")


@pytest.mark.parametrize("key", sorted(TRAINABLE))
def test_the_trailing_split_is_in_the_artifact_and_is_the_shape_pure_can_reproduce(key):
    """The pre-tokenizer S5 changed, pinned in the committed bytes.

    `PureTokenizer` reads the delimiter set out of the artifact instead of hardcoding it, so this
    is what stops the two implementations disagreeing after a retrain with a different set.
    """
    pre = load_artifact(key)["pre_tokenizer"]
    assert pre["type"] == "Sequence"
    ms, split = pre["pretokenizers"]
    assert ms["type"] == "Metaspace" and ms["prepend_scheme"] == "never"
    assert split["type"] == "Split" and split["behavior"] == "Isolated"
    assert split["pattern"]["Regex"] == f"[{TRAILING_DELIMS}]$"

    from scmd.tok.pure import PureTokenizer
    assert PureTokenizer.from_artifact(key).trailing_delims == TRAILING_DELIMS


def test_pure_refuses_a_split_pattern_it_cannot_reproduce_exactly():
    """Approximating a regex would agree on everything anyone tests and differ somewhere else."""
    import copy
    from scmd.tok.pure import ArtifactShapeError, PureTokenizer
    doc = copy.deepcopy(load_artifact("ms32k"))
    doc["pre_tokenizer"]["pretokenizers"][1]["pattern"]["Regex"] = r"[a-z]$"
    with pytest.raises(ArtifactShapeError, match="ranges"):
        PureTokenizer.from_doc(doc)
    doc["pre_tokenizer"]["pretokenizers"][1]["pattern"]["Regex"] = r"[;)]"
    with pytest.raises(ArtifactShapeError, match="trailing"):
        PureTokenizer.from_doc(doc)
