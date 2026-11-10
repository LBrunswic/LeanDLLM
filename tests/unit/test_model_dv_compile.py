"""`compile_model` on a DV model (WP-E3): A6's entry points are `encode_dv` / `decode_dv`
(`DvObjective`, `DvSampler`, R9's DV solve), so those are what is compiled — `encode` / `decode`
refuse a DV model and compiling them would record `compile = true` on a run that ran eager.

Measured on node1's CPU (Inductor, default mode, `micro_v6_dv`, 2026-10-23): both lower; dynamo
graph-breaks at `dv_encode`'s data-dependent refusals and at the packed slot pass's
`_compact_memory` `.item()` (the flat encoder's own break); the compiled loss equals eager's to the
bit and the gradients agree to 2.2e-6 relative (first call 27.7 s, then 0.04 s). Asserted here at
`small_v6_dv`, against `[S9]`'s fp32 bar (1e-5) for the loss and 1e-4 for every gradient.

`cpu` tier (`cpu_int`): one Inductor compile on CPU.
"""
from __future__ import annotations

import random

import pytest

torch = pytest.importorskip("torch")

from _dv_standin import example_random  # noqa: E402

from scmd.model.objective import DvObjective  # noqa: E402
from scmd.model.scmd import build, compile_model  # noqa: E402
from scmd.train.dv import collate_dv  # noqa: E402


def _loss_and_grads(m, b):
    obj = DvObjective(seed=0, p_tac=0.5)
    t = obj.terms(m, b, corruption=DvObjective(seed=0, p_tac=0.5).draw(b))
    loss = t.loss_sum / t.denom
    m.zero_grad()
    loss.backward()
    return float(loss.detach()), {n: p.grad.clone() for n, p in m.named_parameters()
                                  if p.grad is not None}


def test_compile_model_compiles_the_dv_entry_points_only():
    m = compile_model(build("small_v6_dv"))
    assert m._compiled_mode == "default"
    assert "encode" not in vars(m) and "decode" not in vars(m), "the refusing flat entry points stay eager"
    # the encoder's TENSOR entry and the decoder; `encode_dv` itself stays the eager filter in front
    assert "_encode_dv_tensors" in vars(m) and "decode_dv" in vars(m) and "encode_dv" not in vars(m)


def test_a_batch_that_differs_only_in_its_python_values_reuses_the_compiled_encoder():
    """A6's third pre-flight (ws-rtx5080-top, 2026-11-10) spent `encode_dv`'s 64 recompiles on guards
    over the collated batch's Python values (`not batch['spans'][0]`, `len(batch['spans'][0]) == 1`;
    23 recompiles of that frame in 24 real batches on node1's CPU, 2 once only tensors reached it).
    Only tensors reach the compiled frame now: a batch whose `spans` / `dv_layout` differ recompiles
    nothing (dynamo's `error_on_recompile`), where a function compiled over the whole dict does."""
    import torch._dynamo
    from scmd.model.dv import dv_encode

    b = collate_dv([example_random(random.Random(i), i=i) for i in range(3)], v_out=2560, ly=16,
                   dynamic_size=2048)
    variants = ([[]] * 3, [[(0, 1)], [], [(1, 2), (3, 4)]], [[(0, 9)]] * 3)

    def recompiles(f) -> bool:
        with torch.no_grad():
            f(b)
            torch._dynamo.config.error_on_recompile = True
            try:
                for sp in variants:
                    f({**b, "spans": sp, "dv_layout": ("anything", len(sp[0]))})
                return False
            except torch._dynamo.exc.RecompileError:
                return True
            finally:
                torch._dynamo.config.error_on_recompile = False

    torch._dynamo.reset()
    m = build("small_v6_dv").eval()
    m._encode_dv_tensors = torch.compile(m._encode_dv_tensors, backend="eager")
    assert not recompiles(m.encode_dv), "encode_dv recompiled on a batch's Python values"
    torch._dynamo.reset()
    m2 = build("small_v6_dv").eval()
    assert recompiles(torch.compile(lambda batch: dv_encode(m2, batch), backend="eager")), \
        "the whole-dict arrangement does recompile on them: the check is live"
    torch._dynamo.reset()


@pytest.mark.cpu_int
def test_the_compiled_dv_loss_and_gradients_equal_eager():
    n = torch.get_num_threads()
    torch.set_num_threads(4)
    try:
        b = collate_dv([example_random(random.Random(i), i=i) for i in range(4)], v_out=2560, ly=16,
                       dynamic_size=2048)
        le, ge = _loss_and_grads(build("small_v6_dv").eval(), b)
        lc, gc = _loss_and_grads(compile_model(build("small_v6_dv")).eval(), b)
    finally:
        torch.set_num_threads(n)
    assert abs(le - lc) / abs(le) < 1e-5
    assert set(ge) == set(gc)
    worst = max(float((ge[k] - gc[k]).abs().max() / (ge[k].abs().max() + 1e-12)) for k in ge)
    assert worst < 1e-4, worst
