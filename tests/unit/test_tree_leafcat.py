"""`scmd.data.tree.leafcat.view_tokenizer` (D27's one resolver for training and drawing), CPU, no view.

  * a view whose manifest names its cst2k by an ABSOLUTE build-worktree path that is gone resolves to
    the COMMITTED artifact whose re-derived `tokenizer_id` is the view's — `cst2k_v6` for a v6 view,
    not only the default `cst2k` (WP-M V02-02 / X1-03) — through `v5e_draw.view_tokenizer` too;
  * the match is by id, never by name: an id no committed card re-derives is still refused.
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from scmd.data.tree import leafcat as LC
from scmd.tok.artifacts import ARTIFACT_ROOT
from scmd.tok.cst.tokenizer import DEFAULT_DIR, Cst2k


def _shard(tmp_path, tid: str, stage: str = "fitted") -> SimpleNamespace:
    return SimpleNamespace(manifest={"tokenizer": {"name": "cst2k", "stage": stage, "tokenizer_id": tid,
                                                   "artifact": str(tmp_path / "gone" / "cst2k_v6")}})


def test_a_missing_build_path_falls_back_to_the_matching_committed_artifact(tmp_path):
    from scmd.eval import v5e_draw as D

    v6 = ARTIFACT_ROOT / "cst2k_v6"
    tid = Cst2k.load(v6).tokenizer_id
    assert tid != Cst2k.load(DEFAULT_DIR).tokenizer_id     # the default card can never stand in
    tok, where = LC.view_tokenizer(_shard(tmp_path, tid))
    assert tok.tokenizer_id == tid and str(v6) in where and "missing" in where
    tok, where = D.view_tokenizer(_shard(tmp_path, tid))
    assert tok.tokenizer_id == tid and str(v6) in where
    # a base-stage view of the same artifact: its base id, read off the same committed card
    bid = Cst2k.base(v6).tokenizer_id
    tok, _where = LC.view_tokenizer(_shard(tmp_path, bid, stage="base"))
    assert tok.tokenizer_id == bid and tok.V < Cst2k.load(v6).V


def test_an_id_no_committed_artifact_re_derives_is_still_refused(tmp_path):
    from scmd.eval import v5e_draw as D

    v6 = Cst2k.load(ARTIFACT_ROOT / "cst2k_v6").tokenizer_id[:16]
    with pytest.raises(LC.LeafCatError, match=f"cst2k_v6: {v6}"):   # the refusal names what it tried
        LC.view_tokenizer(_shard(tmp_path, "0" * 64))
    with pytest.raises(D.DrawError):
        D.view_tokenizer(_shard(tmp_path, "0" * 64))
