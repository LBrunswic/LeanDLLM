"""The cst2k artifact a view NAMES is the one the training side checks it against
(`scmd.train.v5e.cst2k_artifact_dir` / `repo_cst2k_id(artifact)` / `contract`): the v6 view names
`scmd/tok/artifacts/cst2k_v6`, a v5e view `scmd/tok/artifacts/cst2k`, and a view naming none reads
the committed default — the v5e behaviour, bit for bit.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from scmd.train import v5e as V

REPO = Path(__file__).resolve().parents[2]


def test_no_artifact_named_is_the_committed_default_and_the_v5e_specs_name_that_same_directory():
    from scmd.tok.cst.tokenizer import DEFAULT_DIR
    assert V.cst2k_artifact_dir(None) == DEFAULT_DIR == V.cst2k_artifact_dir("")
    assert V.cst2k_artifact_dir("scmd/tok/artifacts/cst2k") == DEFAULT_DIR
    assert V.repo_cst2k_id() == V.repo_cst2k_id("scmd/tok/artifacts/cst2k") == V.repo_cst2k_id(None)
    from scmd.data.view.spec2 import ViewSpec2
    for f in (REPO / "config" / "views").glob("v5e-*cst2k*.toml"):
        assert V.cst2k_artifact_dir(ViewSpec2.load(f).tokenizer_artifact) == DEFAULT_DIR, f.name


def test_a_named_artifact_is_resolved_and_its_id_is_that_artifacts(tmp_path):
    """A copy of the committed artifact under another name re-derives the same id; a byte moved
    in the copy's card moves the id the training side wants — the two are never confused."""
    from scmd.tok.cst.tokenizer import DEFAULT_DIR
    art = tmp_path / "cst2k_other"
    shutil.copytree(DEFAULT_DIR, art)
    assert V.cst2k_artifact_dir(str(art)) == art
    assert V.repo_cst2k_id(str(art)) == V.repo_cst2k_id()
    card = json.loads((art / "CARD.json").read_text(encoding="utf-8"))
    card["what"] = card.get("what", "") + " (a copy)"
    (art / "CARD.json").write_text(json.dumps(card), encoding="utf-8")
    with pytest.raises(ValueError, match="does not re-derive"):
        V.repo_cst2k_id(str(art))
    with pytest.raises(V.V5eError, match="not committed"):
        V.repo_cst2k_id(str(tmp_path / "nowhere"))


def test_the_contract_checks_the_shard_against_the_artifact_the_view_names(tmp_path, monkeypatch):
    """A spec names its artifact RELATIVE to the repo (an absolute path is refused by `spec2`), so
    the repo root is pointed at a scratch tree holding a second artifact directory."""
    from tests.unit.test_train_v5e import T_NONE, build_view
    from scmd.tok.cst.tokenizer import DEFAULT_DIR
    art = tmp_path / "scmd" / "tok" / "artifacts" / "cst2k_v6"
    shutil.copytree(DEFAULT_DIR, art)
    shutil.copytree(DEFAULT_DIR, tmp_path / "scmd" / "tok" / "artifacts" / "cst2k")
    view = build_view(tmp_path / "v")
    man = json.loads((view / "manifest.json").read_text())
    _i, ok = V.contract(man, T_NONE, tokenizer_key="cst2k", tier_label="t")
    assert ok == []
    monkeypatch.setattr("scmd.common.paths.repo_root", lambda: tmp_path)
    man["view"]["spec"]["tokenizer"]["artifact"] = "scmd/tok/artifacts/cst2k_v6"
    info, p = V.contract(man, T_NONE, tokenizer_key="cst2k", tier_label="t")
    assert p == [] and info["run_tokenizer_artifact"] == str(art)
    # the copy's id moved: the shard (encoded with the committed artifact) is refused against it
    card = json.loads((art / "CARD.json").read_text(encoding="utf-8"))
    card["what"] = "moved"
    (art / "CARD.json").write_text(json.dumps(card), encoding="utf-8")
    with pytest.raises(ValueError, match="does not re-derive"):
        V.contract(man, T_NONE, tokenizer_key="cst2k", tier_label="t")
    man["view"]["spec"]["tokenizer"]["artifact"] = "scmd/tok/artifacts/does-not-exist"
    with pytest.raises(V.V5eError, match="not committed"):
        V.contract(man, T_NONE, tokenizer_key="cst2k", tier_label="t")
