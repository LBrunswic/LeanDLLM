"""Dynamo's silent fallbacks become run events, and its budgets cover the v6 shape variants (2026-10-28).

THE FINDING (V6b specialist session, `/data/scmd/scratch/v6/place-top/trunk-watch/FINDING.md`): the first
two v6 trunks ran 21% (A0) and 38% (A1) slower than their pre-flights with +4 GB of VRAM. The step-0
held-out eval enters the COMPILED encode/decode under `no_grad`; grad mode is a dynamo global-state guard,
so eval and training entries share each frame's `recompile_limit` (8), and training's K x length shapes
then overflow it on three frames — the flex cross-attention among them, which from then on runs torch's
UNFUSED reference (the full score matrix). Dynamo says so only as a log warning, and a pre-flight that
read `metrics.jsonl` alone read `ok`. Three repairs, tested here: `compile_model` raises the budgets;
`CompileWatch` turns a limit hit and the unfused-flex warning into events; the runner writes them.
"""
from __future__ import annotations

import logging
import warnings

import pytest

torch = pytest.importorskip("torch")

from scmd.train import compile_watch as CW  # noqa: E402

LIMIT_FMT = ("torch._dynamo hit config.%s (%s)\n   function: %s\n   last reason: %s\n"
             'To log all recompilation reasons, use TORCH_LOGS="recompiles".\n'
             "To diagnose recompilation issues, see %s")
FLEX = ("flex_attention called without torch.compile() - this will use an unfused implementation that "
        "materializes the full scores matrix instead of generating a fused kernel.")


@pytest.fixture
def dynamo_config():
    import torch._dynamo
    c = torch._dynamo.config
    saved = (c.recompile_limit, c.accumulated_recompile_limit)
    yield c
    c.recompile_limit, c.accumulated_recompile_limit = saved


def test_compile_model_raises_dynamos_budgets_and_never_lowers_them(dynamo_config):
    from scmd.model.scmd import DYNAMO_ACCUMULATED_RECOMPILE_LIMIT, DYNAMO_RECOMPILE_LIMIT, build, compile_model

    dynamo_config.recompile_limit, dynamo_config.accumulated_recompile_limit = 8, 256   # torch's defaults
    compile_model(build("micro_v6"))
    assert dynamo_config.recompile_limit == DYNAMO_RECOMPILE_LIMIT >= 64
    assert dynamo_config.accumulated_recompile_limit == DYNAMO_ACCUMULATED_RECOMPILE_LIMIT >= 1024
    dynamo_config.recompile_limit, dynamo_config.accumulated_recompile_limit = 500, 5000
    compile_model(build("micro_v6"))
    assert (dynamo_config.recompile_limit, dynamo_config.accumulated_recompile_limit) == (500, 5000)


def test_a_dynamo_limit_hit_is_an_event_naming_the_frame():
    import torch._dynamo  # noqa: F401 - torch's own logging configuration, as in a run
    w = CW.CompileWatch().install()
    try:
        logging.getLogger("torch._dynamo.convert_frame").warning(
            LIMIT_FMT, "recompile_limit", 8, "'torch_dynamo_resume_in__decoder_hidden_at_1866' (scmd.py:1866)",
            "14/6: 2 <= enc.mem_block_mask.kv_indices.size()[2]", "https://example")
        logging.getLogger("torch._dynamo.convert_frame").warning("an unrelated dynamo warning")
        ev = w.drain()
    finally:
        w.uninstall()
    assert len(ev) == 1, ev
    e = ev[0]
    assert e["kind"] == "dynamo_recompile_limit" and e["limit_type"] == "recompile_limit" and e["limit"] == 8
    assert "_decoder_hidden_at_1866" in e["function"] and "mem_block_mask" in e["last_reason"]
    assert w.drain() == [], "drain empties"


def test_the_unfused_flex_warning_is_an_event_and_still_shown():
    shown = []
    with warnings.catch_warnings():
        warnings.simplefilter("always")
        warnings.showwarning = lambda *a, **k: shown.append(str(a[0]))
        w = CW.CompileWatch().install()
        try:
            warnings.warn(FLEX, UserWarning)
            warnings.warn("something else", UserWarning)
            ev = w.drain()
        finally:
            w.uninstall()
    assert [e["kind"] for e in ev] == ["flex_unfused"], ev
    assert len(shown) == 2, "the watch records; it does not swallow the warning"


def test_drained_events_are_written_with_the_step():
    class Handle:
        def __init__(self):
            self.events = []

        def event(self, kind, payload=None, **kw):
            self.events.append((kind, dict(payload or {})))

    w = CW.CompileWatch()
    w._add({"kind": "flex_unfused", "message": FLEX[:40]})
    h = Handle()
    assert CW.drain_into(w, h, step=0) == 1
    assert h.events == [("flex_unfused", {"kind": "flex_unfused", "message": FLEX[:40], "step": 0})]
    assert CW.drain_into(w, h, step=1) == 0 and CW.drain_into(None, h, step=2) == 0


def test_the_watch_reads_real_dynamo_not_our_copy_of_its_message(dynamo_config):
    """The synthetic record above copies dynamo's message; this one holds the matcher to torch's OWN
    (the V6b specialist's review of a0f8512): a function compiled with recompile_limit 2 and called on
    four shapes logs one limit hit through the real `torch._dynamo.convert_frame` logger. `backend =
    "eager"` keeps it a CPU, compiler-free test — dynamo's cache and its limit are the same."""
    import torch._dynamo

    torch._dynamo.reset()
    dynamo_config.recompile_limit = 2
    saved_dynamic = torch._dynamo.config.automatic_dynamic_shapes
    torch._dynamo.config.automatic_dynamic_shapes = False      # one entry per shape, as a static guard
    w = CW.CompileWatch().install()
    try:
        f = torch.compile(lambda x: x * 2 + 1, backend="eager")
        for n in (2, 3, 4, 5):
            f(torch.ones(n))
        ev = w.drain()
    finally:
        w.uninstall()
        torch._dynamo.config.automatic_dynamic_shapes = saved_dynamic
        torch._dynamo.reset()
    assert [e["kind"] for e in ev] == ["dynamo_recompile_limit"], ev
    assert ev[0]["limit_type"] == "recompile_limit" and ev[0]["limit"] == 2, ev



# ── the caching allocator's reserve, recorded (the V6b specialist's addendum, 2026-10-28) ──────────
def test_the_cuda_memory_snapshot_carries_the_reserved_peak_beside_the_allocated(monkeypatch):
    """On top's RTX 5080s the trainers held 13.8 / 15.2 GB of 16.3 (nvidia-smi) against allocated peaks of
    10.3 / 9.8: the caching allocator's reserve across the bucket shapes, which `vram_peak_gb`
    (allocated) cannot show. The snapshot carries both and the card's size."""
    from types import SimpleNamespace

    from scmd.train import run as R

    monkeypatch.setattr(torch.cuda, "max_memory_allocated", lambda *a, **k: 10.3e9)
    monkeypatch.setattr(torch, "device", lambda d: SimpleNamespace(index=None if ":" not in d else int(d.split(":")[1])))
    monkeypatch.setattr(torch.cuda, "max_memory_reserved", lambda *a, **k: 13.8e9)
    monkeypatch.setattr(torch.cuda, "current_device", lambda: 0)
    monkeypatch.setattr(torch.cuda, "get_device_properties", lambda i: SimpleNamespace(total_memory=16.3e9))
    snap = R.cuda_memory_peaks("cuda")
    assert snap == {"allocated_peak_gb": 10.3, "reserved_peak_gb": 13.8, "card_total_gb": 16.3}

    class Handle:
        def __init__(self):
            self.events = []

        def event(self, kind, payload=None, **kw):
            self.events.append((kind, dict(payload or {})))

    r = R.Runner.__new__(R.Runner)
    r.device, r.handle, r.trainer = "cuda", Handle(), SimpleNamespace(step=300)
    r._vram_event("heldout_eval")
    assert r.handle.events == [("vram", {**snap, "step": 300, "at": "heldout_eval"})]
    r.device = "cuda:0"            # an indexed CUDA device is a CUDA run too — never a silent skip
    r._vram_event("fit_end")
    assert [k for k, _ in r.handle.events] == ["vram", "vram"]
    r.device = "cpu"
    r._vram_event("checkpoint")
    assert len(r.handle.events) == 2, "a CPU run records no CUDA memory"
