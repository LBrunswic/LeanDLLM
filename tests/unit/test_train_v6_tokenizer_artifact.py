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


def test_the_provenance_tokenizer_is_the_views(tmp_path, monkeypatch):
    """V02-01 / X1-01: the run's recorded `tokenizer_id` — an IMMUTABLE provenance field — is the
    artifact the VIEW names, resolved as `contract()` resolves it. Every v6 run recorded v5e's
    `cst2k` (`e0e67e4c…`) while its view was encoded with `cst2k_v6` (`1fe53b24…`), so the store
    named a tokenizer the run never read. The view here names the committed `cst2k_v6`."""
    from tests.unit.test_train_v5e import T_NONE, _run_spec, _testbox, build_view
    from scmd.data.view.shard2 import Shard2
    from scmd.model.scmd import TIERS
    from scmd.train import run as R

    monkeypatch.setitem(TIERS, "t_v5e", T_NONE)
    cfg = _testbox(tmp_path, monkeypatch)
    view = build_view(cfg.shard_root / "v5e_test")
    v6 = "scmd/tok/artifacts/cst2k_v6"
    v6_id = V.repo_cst2k_id(v6)
    assert v6_id != V.repo_cst2k_id(), "the two committed cst2k artifacts are two tokenizers"
    man = json.loads((view / "manifest.json").read_text(encoding="utf-8"))
    man["view"]["spec"]["tokenizer"]["artifact"] = v6
    man["tokenizer"]["tokenizer_id"] = v6_id
    (view / "manifest.json").write_text(json.dumps(man), encoding="utf-8")
    universe, _doc = V.train_universe(view, Shard2(view), ("file", "novel_premises"))
    spec = _run_spec(len(universe))
    want = f"cst2k:{v6_id[:16]}"
    assert R.build_provenance(spec, cfg).tokenizer_id == want
    assert R.tokenizer_identity(spec, cfg) == want
    # a source that reads no view names the committed default; a shard that is not a view is refused
    synth = _run_spec(len(universe), source="synthetic")
    assert R.tokenizer_identity(synth, cfg) == f"cst2k:{V.repo_cst2k_id()[:16]}"
    (cfg.shard_root / "not_a_view").mkdir()
    with pytest.raises(R.RunError, match="not an scmd-view/2 view"):
        R.tokenizer_identity(_run_spec(len(universe), shard="not_a_view"), cfg)
