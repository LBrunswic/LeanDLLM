"""WP-0 of the v6 generation (`doc/v6-gen1-implementation-2026-10-19.md`): the five held-out slices
of a v6 view are admitted wherever a split name is checked, and corpus_v2's `SPLITS` triple — which
the v2 writers iterate — is untouched."""

from __future__ import annotations

import pytest

from scmd.common import schemas as S


def test_the_v6_slices_are_five_named_sub_corpora_and_splits_is_still_the_v2_triple():
    assert S.V6_SLICES == ("mathlib", "p2m", "ns_euler", "init", "std")
    assert S.SPLITS == ("file", "temporal", "novel_premises")
    assert S.SPLIT_NAMES_ALL == S.SPLITS + S.V6_SLICES
    assert not set(S.V6_SLICES) & set(S.SPLITS)


def test_split_indices_and_split_admit_a_v6_slice_and_still_refuse_a_typo():
    from scmd.data.splits import KNOWN_SPLIT_NAMES, SPLIT_NAMES, Split, SplitError
    assert SPLIT_NAMES == S.SPLITS
    assert KNOWN_SPLIT_NAMES == S.SPLIT_NAMES_ALL
    ok = Split(name="init", train=("a",), test=("b",))
    assert ok.name == "init"
    with pytest.raises(SplitError, match="unknown split"):
        Split(name="inits", train=("a",), test=("b",))


def test_an_eval_key_carries_a_v6_slice_and_refuses_a_typo():
    from scmd.train.metrics import EvalKey, MetricError
    k = EvalKey(metric="heldout_loss", split="p2m")
    assert k.name == "heldout_loss/p2m"
    assert EvalKey.parse(k.name) == k
    with pytest.raises(MetricError, match="not one of"):
        EvalKey(metric="heldout_loss", split="p2ms")


def test_a_run_spec_admits_the_five_slices_as_data_split_and_refuses_a_typo():
    from scmd.train import run as R
    names = [s for s in S.V6_SLICES]
    assert not [s for s in names if s not in S.SPLIT_NAMES_ALL]
    assert "inits" not in S.SPLIT_NAMES_ALL
    assert R.schemas.SPLIT_NAMES_ALL == S.SPLIT_NAMES_ALL
