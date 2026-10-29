"""The pipeline's two schema contradictions with corpus v5e, as resolved (2026-10-04).

  * `VOCAB_SIZES` admits 2,560 — cst2k's V, the branch of the pre-registered rule ("2,048, or 2,560
    if the base exceeds 1,536 rows") that the measurement took — and still refuses 2,048, the branch
    it did not.
  * `LT`, `K_MAX` and `K_CHOICES` stay the pre-v5e shard geometry (128, 64, U{8..64}); the v5e
    geometry (`Lt` 256, `k_max` 128) is the model tier's, and the v5e path checks it against the
    view (`tests/unit/test_train_v5e.py`) rather than reading these.

`unit` tier: no torch, no `$data_root`.
"""

from __future__ import annotations

import json

import pytest

from scmd.common import schemas as S


def _card() -> dict:
    from scmd.tok.cst.tokenizer import DEFAULT_DIR

    return json.loads((DEFAULT_DIR / "CARD.json").read_text(encoding="utf-8"))


def test_vocab_sizes_admit_cst2ks_measured_v_and_it_is_the_rules_measured_branch():
    from scmd.tok.cst.tokenizer import BASE_LIMIT, V_LARGE, v_rule

    card = _card()
    assert card["V"] == V_LARGE == 2560 and card["V"] in S.VOCAB_SIZES
    assert card["base"]["n"] > BASE_LIMIT, "the base exceeds 1,536 rows, so the rule gives 2,560"
    assert v_rule(card["base"]["n"]) == card["V"]


def test_the_rules_unmeasured_branch_stays_refused():
    assert 2048 not in S.VOCAB_SIZES
    assert S.VOCAB_SIZES == (2560, 16384, 32768)


def test_a_shard_geometry_takes_2560_and_refuses_2048():
    from scmd.data.shard import ShardError, ShardGeometry

    ShardGeometry(vocab_size=2560).check()
    with pytest.raises(ShardError, match="not one of"):
        ShardGeometry(vocab_size=2048).check()


def test_the_artifact_layout_check_refuses_only_by_size_what_the_tuple_refuses():
    from scmd.tok.artifacts import check_vocab_layout

    def doc(n: int) -> dict:
        vocab = {t: i for i, t in enumerate(S.SPECIAL_TOKENS)}
        vocab.update({f"t{i}": i for i in range(S.N_SPECIAL, n)})
        return {"model": {"vocab": vocab}}

    check_vocab_layout(doc(2560), vocab_size=2560)
    with pytest.raises(ValueError, match="frozen sizes"):
        check_vocab_layout(doc(2048), vocab_size=2048)


def test_every_admitted_vocabulary_still_fits_its_labels_in_uint16():
    for v in S.VOCAB_SIZES:
        assert v + S.D_MAX <= 65535 and S.out_dim(v) < 65536
        assert S.UNK_ID < v and S.N_SPECIAL <= v


def test_the_pre_v5e_geometry_is_unchanged_and_the_v5e_geometry_is_the_model_tiers():
    pytest.importorskip("torch")
    from scmd.model.scmd import PILOT_V5E

    assert (S.LT, S.K_MAX, S.K_CHOICES) == (128, 64, (8, 16, 32, 64))
    # Lt 1,024 by the 2026-10-05 ruling (doc/v5e-review-2026-10-05.md §5, §8); was 256.
    assert (PILOT_V5E.lt, PILOT_V5E.k_max) == (1024, 128)
    assert PILOT_V5E.k_max not in S.K_CHOICES, "a v5e K is a bucket of its slot count, not a draw"
