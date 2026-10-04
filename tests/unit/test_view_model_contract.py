"""The view's batch is the v5e model's batch: a shard assembled per load, in each D7 arm, collated by
`collate_v5e`, is read by a v5e `Scmd` (`corpus/v5e`, `doc/v5e-model-2026-10-04.md` §7) and its
MDLM loss is finite and reaches the model's v5e tables (index rows, roles, core rows)."""
from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from scmd.data.view.assemble2 import Arm, V5eAssembler, torch_collate_v5e  # noqa: E402
from scmd.model.objective import MdlmObjective, encode_batch  # noqa: E402
from scmd.model.scmd import V5E_N_ROLES, Scmd, ScmdConfig  # noqa: E402

pytestmark = pytest.mark.cpu_int

K_MAX, H, LT, LY, LP = 16, 32, 8, 12, 6


def _shard(tmp_path):
    from tests.unit.test_view_assemble2 import _shard as mk
    return mk(tmp_path)


@pytest.mark.parametrize("core", [(), (4,), (4, 7, 9)])
def test_a_v5e_model_reads_the_views_batch_in_each_arm(tmp_path, core):
    from tests.unit.test_view_assemble2 import SELF, V
    s = _shard(tmp_path)
    asm = V5eAssembler(s, Arm(f"core{len(core)}", core), vocab_size=V, self_id=SELF, H=H, k_max=K_MAX,
                       buckets=(16,), c_max=4)
    batch = [asm.assemble(i, seed=0, epoch=e) for e in (0, 1) for i in range(4)]
    bt = torch_collate_v5e(batch, lt=LT, ly=LY, lp=LP, layout=asm.layout)
    cfg = ScmdConfig(vocab_size=V, d=24, h=2, n_enc=1, n_dec=1, lt=LT, ly=LY, lp=LP, k_max=K_MAX,
                     index_pool=H, n_roles=V5E_N_ROLES, n_core=len(core), anchor="late", init_seed=0)
    assert (cfg.v_out, cfg.index_base, cfg.overflow_id) == (asm.layout.v_out, asm.layout.index_base,
                                                            asm.layout.overflow_id)
    m = Scmd(cfg)
    enc = encode_batch(m, bt)
    assert enc is not None
    terms = MdlmObjective(p_tac=0.0, seed=0)(m, bt)
    assert torch.isfinite(terms.loss_sum)
    terms.loss_sum.backward()
    grads = {n: p.grad for n, p in m.named_parameters()}
    assert grads["encoder.index.weight"] is not None and bool(grads["encoder.index.weight"].any())
    assert grads["encoder.seg.weight"] is not None and bool(grads["encoder.seg.weight"].any())
