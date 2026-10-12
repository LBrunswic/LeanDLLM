"""`tools/measure/branch_resample.py`'s model side on a tiny real `Scmd`, on the CPU.

The database side — parent selection, the per-node quota, the ingest computing depth and round —
runs against a scratch database in `branch_resample.py --self-test`.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

from scmd.common.schemas import MASK_ID, PAD_ID  # noqa: E402
from scmd.eval.variants import sampler_for  # noqa: E402
from scmd.model.scmd import Scmd, ScmdConfig  # noqa: E402

pytestmark = pytest.mark.cpu_int
REPO = Path(__file__).resolve().parents[2]
V, K, LT, LP, LY = 48, 4, 8, 6, 16


def _br():
    spec = importlib.util.spec_from_file_location(
        "_branch_resample_under_test", REPO / "tools" / "measure" / "branch_resample.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _model_batch():
    model = Scmd(ScmdConfig(vocab_size=V, d=16, h=2, n_enc=1, n_dec=1, lt=LT, ly=LY, lp=LP,
                            k_max=K, init_seed=0)).eval()
    g = torch.Generator().manual_seed(1)
    gold = [9 + i for i in range(10)] + [PAD_ID] * (LY - 10)
    batch = {"target": torch.randint(8, V, (1, LT), generator=g),
             "target_mask": torch.ones(1, LT, dtype=torch.bool),
             "premise": torch.randint(8, V, (1, K, LP), generator=g),
             "premise_len": torch.full((1, K), LP),
             "premise_mask": torch.ones(1, K, dtype=torch.bool),
             "proof": torch.tensor([gold])}
    return model, batch, gold


def test_a_branch_keeps_the_parent_frame_bitwise_and_runs_on_the_roots_clock():
    br = _br()
    model, batch, gold = _model_batch()
    ra = [1, 2, 2, 3, 1, 4, 3, 2, 4, 1] + [4] * (LY - 10)
    p = 2
    smp = sampler_for("baseline", "scmd", steps=4 - p, temperature=0.7, ly=LY)
    got = br.resume_branch(model, batch, smp, ids=gold, resolved_at=ra, parent_step=p, seed=11)
    for i, r in enumerate(ra):
        if 0 < r <= p:
            assert got["ids"][i] == gold[i] and got["resolved_at"][i] == r
        else:
            assert got["resolved_at"][i] > p
    assert got["steps_taken"] > p and MASK_ID not in got["ids"]


def test_the_same_seed_draws_the_same_branch_and_another_seed_may_not():
    br = _br()
    model, batch, gold = _model_batch()
    ra = [1] * 3 + [3] * (LY - 3)
    smp = sampler_for("baseline", "scmd", steps=3, temperature=1.0, ly=LY)
    a = br.resume_branch(model, batch, smp, ids=gold, resolved_at=ra, parent_step=1, seed=5)
    b = br.resume_branch(model, batch, smp, ids=gold, resolved_at=ra, parent_step=1, seed=5)
    assert a == b


def test_the_parent_frame_masks_everything_resolved_after_the_parent_step():
    br = _br()
    assert br.parent_frame([7, 8, 9], [1, 3, 2], 2) == [7, MASK_ID, 9]


def test_an_ar_run_and_a_seq_prefix_variant_are_refused():
    br = _br()
    with pytest.raises(br.BranchRefused, match="y_init"):
        br.check_sampler("baseline", "ar", steps=32, temperature=0.7)
    with pytest.raises(br.BranchRefused, match="seq_prefix"):
        br.check_sampler("E2_seq_prefix_20", "scmd", steps=32, temperature=0.7)
    br.check_sampler("baseline", "scmd", steps=32, temperature=0.7)
