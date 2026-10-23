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


DB = "b0e240dc80c9457c0deb95f7c4285680c47981a6ac70d810d11572d57f08f57c"


class _Layer:
    """A database with no rows: `audit2.audit`'s database keys and identity checks read empty or
    negative answers from it, so the run reaches the assembled measurements, where NC-20 lives."""

    def __init__(self, path, expect_database_id=None):
        from types import SimpleNamespace
        self.path, self.database_id, self.features = Path(path), expect_database_id, frozenset()
        self.db = SimpleNamespace(text_rows=lambda: iter(()), rows=lambda: iter(()))
        self.consts = SimpleNamespace(showable_definition=lambda c: False, asks_equations=lambda c: False,
                                      eqns={}, lparams={})
        self.equations = {}

    def name_table(self):
        return {}

    def declared_ambient(self):
        return frozenset()

    def name(self, c):
        return f"C{c}"

    def module_of(self, c):
        return "M"

    def render(self, c, form=None):
        return None

    def faithful(self, r):
        return False

    def defining_equations(self, c):
        return []


def _audit(tmp_path, monkeypatch, cutoff):
    """`audit2.audit` itself — the call site, not the helper — on the hand-built shard of
    `test_view_assemble2`, under `cutoff` with c_max 3."""
    import json

    from scmd.data.view import audit2, source2
    from scmd.data.view.shard2 import Shard2
    from scmd.data.view.standin import StandinTokenizer
    from test_view_assemble2 import SELF, V
    s = _shard(tmp_path)
    view = tmp_path / "v"
    man = json.loads((view / "manifest.json").read_text(encoding="utf-8"))
    man.update(stats={"n_rows": len(s), "n_emitted": len(s), "refusals": {}}, fallbacks={})
    (view / "manifest.json").write_text(json.dumps(man), encoding="utf-8")
    (view / "splits.json").write_text(json.dumps(
        {"splits": ["file"], "stats": {}, "audit": {},
         "assignment_by_id": {str(int(c)): {"file": "train"} for c in s.const.tolist()}}), encoding="utf-8")
    spec = tmp_path / "spec.toml"
    spec.write_text(f'[view]\ndatabase_id = "{DB}"\n[cutoff]\npolicy = "{cutoff}"\nbudget = 3\n'
                    '[cores]\narms = ["none"]\n', encoding="utf-8")
    db = tmp_path / "db"
    db.mkdir()
    (db / "VALIDATE.json").write_text(json.dumps({"_summary": {"ok": True}}), encoding="utf-8")
    tok = StandinTokenizer([f"s{i}" for i in range(V - 9)])
    assert (tok.vocab_size, tok.self_id) == (V, SELF)
    monkeypatch.setattr(source2, "Scmdb5Layer", _Layer)
    monkeypatch.setattr(Shard2, "tokenizer", lambda self: tok)
    return audit2.audit(str(spec), str(view), str(db), n_rows=len(s), log=lambda *a: None)


@pytest.mark.parametrize("cutoff", ["sym_total", "p5"])
def test_the_audit_reports_a_leak_under_every_policy(tmp_path, monkeypatch, cutoff):
    """`v5e.cutoff_proof_independent` as `audit` computes it: true on an honest assembler, false
    with the mismatches counted once `plan`'s context reads what the cutoff is not given — under
    either policy. Behavioural, so a re-spelled policy skip at the call site goes red and a neutral
    rewrite of it does not (WP-M X2-11, replacing a test that pinned source strings)."""
    from scmd.data.view.assemble2 import V5eAssembler
    honest = _audit(tmp_path / "honest", monkeypatch, cutoff)
    assert honest["v5e.cutoff_proof_independent"] is True
    assert honest["cutoff_proof_independent_mismatches"] == 0
    context, plan = V5eAssembler.context, V5eAssembler.plan
    state = {"in_plan": False}

    def leaky(self, i, c_t, base, *, seed=0, epoch=0):
        ctx = list(context(self, i, c_t, base, seed=seed, epoch=epoch))
        if state["in_plan"] and i % 2 and 30 not in ctx:   # e.g. a policy that peeks at the proof
            ctx = [30] + ctx
        return ctx

    def planning(self, *a, **k):
        state["in_plan"] = True
        try:
            return plan(self, *a, **k)
        finally:
            state["in_plan"] = False
    monkeypatch.setattr(V5eAssembler, "context", leaky)
    monkeypatch.setattr(V5eAssembler, "plan", planning)
    got = _audit(tmp_path / "leaky", monkeypatch, cutoff)
    assert got["v5e.cutoff_proof_independent"] is False
    assert got["cutoff_proof_independent_mismatches"] > 0
