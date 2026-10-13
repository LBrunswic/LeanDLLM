"""`[S43e]`'s `cutoff_proof_independent` (NC-20) is computed for EVERY cutoff policy.

Until 2026-10-13 `audit2.audit` re-dealt the context only when the spec's policy was `sym_total`, so
under `p5` (or any later policy) `v5e.cutoff_proof_independent` read `true` with nothing checked. The
check now goes through the assembler's one `context()` method (`audit2.context_mismatch`), which is
the method `plan` itself deals with, so a policy cannot be added without being checked."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

from scmd.data.view.audit2 import context_mismatch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_view_assemble2 import _asm, _shard  # noqa: E402


@pytest.mark.parametrize("cutoff,c_max", [("sym_total", 64), ("sym_total", 3), ("p5", 3), ("p5", 16)])
def test_the_check_runs_and_passes_for_every_policy(tmp_path, cutoff, c_max):
    s = _shard(tmp_path)
    asm = _asm(s, cutoff=cutoff, c_max=c_max)
    n_ctx = 0
    for i in range(len(s)):
        for seed, epoch in ((0, 0), (3, 7)):
            a = asm.assemble(i, seed=seed, epoch=epoch)
            n_ctx += sum(t == "context" for t in a.tiers)
            assert not context_mismatch(asm, a, seed=seed, epoch=epoch)
            for k in range(3):
                assert not context_mismatch(asm, a, seed=seed, epoch=epoch, shuffle_seed=k)
    assert n_ctx > 0                      # the check compared real contexts, not empty sets


@pytest.mark.parametrize("cutoff", ["sym_total", "p5"])
def test_the_check_bites_when_the_plan_context_reads_what_the_cutoff_is_not_given(tmp_path, cutoff):
    """A context that differs when `plan` deals it (where the write-set is in hand) from when it is
    dealt from the target and BASE alone is caught, under either policy — the check re-deals rather
    than reading back what `plan` stored."""
    s = _shard(tmp_path)
    asm = _asm(s, cutoff=cutoff, c_max=3)
    honest, plan = asm.context, asm.plan
    state = {"in_plan": False}

    def leaky(i, c_t, base, *, seed=0, epoch=0):
        ctx = list(honest(i, c_t, base, seed=seed, epoch=epoch))
        if state["in_plan"] and i % 2 and 30 not in ctx:   # e.g. a policy that peeks at the proof
            ctx = [30] + ctx
        return ctx

    def planning(*a, **k):
        state["in_plan"] = True
        try:
            return plan(*a, **k)
        finally:
            state["in_plan"] = False
    asm.context, asm.plan = leaky, planning
    bad = 0
    for i in range(len(s)):
        a = asm.assemble(i, seed=0, epoch=0)
        bad += context_mismatch(asm, a, seed=0, epoch=0)
    assert bad > 0


def test_the_audit_no_longer_skips_the_check_for_another_policy():
    """The source line the old skip lived on is gone: the check is keyed on the arm alone."""
    src = (Path(__file__).resolve().parents[2] / "scmd/data/view/audit2.py").read_text(encoding="utf-8")
    assert 'spec.cutoff == "sym_total"' not in src
    assert "indep_bad += context_mismatch(asm, a" in src
