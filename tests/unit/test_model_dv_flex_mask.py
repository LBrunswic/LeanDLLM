"""A6's cross-attention `BlockMask` is built at the BATCH's proof canvas, and never inside a compiled decode.

A6's second pre-flight (ws-rtx5080-top, 2026-11-10) touched illegal memory in its step-0 eval; the
four-mode bisect localised it to compile AND flex together (eager flex, compiled dense and eager dense
all clean; `/data/scmd/scratch/v6/science/a6-gpu-diag/top-gpu0/`), in a flex kernel into which Inductor
had fused the mask's construction. `encode_dv` built the mask at `Ly` while A6's batches are
length-bucketed, so `dv_hidden` rebuilt it inside the compiled `decode_dv`. Asserted on the CPU:
  * `encode_dv` builds it at `batch["proof"]`'s length, and a decode at that length builds none;
  * a decode at another length rebuilds it once, through `_block_mask_eager`, which dynamo may not trace;
  * the flex logits equal the dense ones at either length (fp32).
"""
from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

import test_model_dv as TM  # noqa: E402

from scmd.common.schemas import MASK_ID  # noqa: E402
from scmd.model import dv as DV  # noqa: E402
from scmd.model import layers as L  # noqa: E402
from scmd.model.scmd import build  # noqa: E402

pytestmark = pytest.mark.skipif(not L.flex_attention_available(), reason="torch has no flex_attention")


def _model(flex: bool):
    torch.manual_seed(0)
    m = build("small_v6_dv").eval()
    return m.use_flex_cross_attention(True) if flex else m


def _counting(monkeypatch):
    calls: list[int] = []
    real = L.cross_attention_block_mask

    def counted(mem_mask, *, q_len, **kw):
        calls.append(int(q_len))
        return real(mem_mask, q_len=q_len, **kw)

    monkeypatch.setattr(L, "cross_attention_block_mask", counted)
    import scmd.model.scmd as S
    monkeypatch.setattr(S, "cross_attention_block_mask", counted)
    return calls


def test_the_mask_is_built_at_the_batch_canvas_and_the_decode_builds_none(monkeypatch):
    model = _model(True)
    batch = TM._batch(model.cfg, TM._examples(), ly=12)
    calls = _counting(monkeypatch)
    with torch.no_grad():
        denc = model.encode_dv(batch)
        assert calls == [12] and int(denc.enc.mem_block_mask.shape[-2]) == 12
        y = torch.full_like(batch["proof"], MASK_ID)
        model.decode_dv(denc, y)
    assert calls == [12], "a decode at the encoded canvas rebuilds nothing"


def test_another_canvas_is_rebuilt_once_eagerly_and_flex_equals_dense(monkeypatch):
    flex, dense = _model(True), _model(False)
    batch = TM._batch(flex.cfg, TM._examples(), ly=12)
    calls = _counting(monkeypatch)
    with torch.no_grad():
        for ly in (12, 8):
            y = torch.full((int(batch["proof"].shape[0]), ly), MASK_ID, dtype=torch.long)
            a = flex.decode_dv(flex.encode_dv(batch), y)
            b = dense.decode_dv(dense.encode_dv(batch), y)
            fin = torch.isfinite(b)
            assert torch.equal(fin, torch.isfinite(a))
            assert float((a[fin] - b[fin]).abs().max() / b[fin].abs().max()) < 1e-5, ly
    assert calls == [12, 12, 8], "the encode builds at 12 twice; the 8-wide decode rebuilds once"
    assert getattr(DV._block_mask_eager, "_torchdynamo_disable", False), \
        "the rebuild must be invisible to dynamo (torch.compiler.disable)"
