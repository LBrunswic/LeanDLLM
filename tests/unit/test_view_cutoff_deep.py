"""Arm 3's context, `cutoff.sym_deep` (SYM-total@64 then a second symmetric round-robin to `total`),
and its place in assembly (`assemble2`, `c_total`, `deep/`).

What is pinned: phase 1 IS `sym_total` (its prefix, row for row); the deal never shows BASE, the
target or a core constant; it stops at `total`; it is a function of the target, BASE as an unordered
set and the per-row lists (NC-20: no labels, no order); every row takes one turn per round, the
target included; `late_target = False` (fallback 1) withholds only the target's own late list. And in
assembly: the refusals (no `c_total`, no `deep/`, a policy the manifest does not name), phase-2 rows
cut first past `k_max`, the strata matched on `len0`, and a deep load meeting the model's contract."""
from __future__ import annotations

import itertools
import math
import random
import sys
from pathlib import Path

import pytest

from scmd.data.view import roles as RL
from scmd.data.view.cutoff import sym_deep, sym_total

sys.path.insert(0, str(Path(__file__).resolve().parent))


def _lists(seed=0, n=400, width=12):
    rng = random.Random(seed)
    d1 = {c: rng.sample(range(n), width) for c in range(n)}
    late = {c: rng.sample(range(n, n + 80), 4) for c in range(n)}
    return (lambda c: [x for x in d1.get(c, []) if x != c]), (lambda c: late.get(c, []))


@pytest.mark.parametrize("seed", range(6))
def test_phase_one_is_sym_total_row_for_row(seed):
    d1, late = _lists(seed)
    rng = random.Random(seed)
    target, base = 7, set(rng.sample(range(8, 400), 9))
    core = set(rng.sample(range(400), 15)) - base - {target}
    ref = sym_total(target, base, d1=d1, core=core, budget=64, seed=f"a{seed}")
    got, n1 = sym_deep(target, base, d1=d1, late=late, core=core, budget=64, total=96,
                       seed=f"a{seed}", seed2=f"b{seed}")
    assert n1 == len(ref) and got[:n1] == ref


@pytest.mark.parametrize("seed", range(6))
def test_never_deals_base_the_target_or_core_and_stops_at_total(seed):
    d1, late = _lists(seed)
    rng = random.Random(100 + seed)
    target, base = 3, set(rng.sample(range(4, 400), 12))
    core = set(rng.sample(range(400), 30)) - base - {target}
    for total in (64, 70, 96, 200):
        got, n1 = sym_deep(target, base, d1=d1, late=late, core=core, budget=64, total=total, seed=1, seed2=2)
        assert len(got) <= total and len(got) == len(set(got))
        assert not set(got) & (base | {target} | core)
        if total <= 96:
            assert len(got) == total          # the lists are long enough to fill it
    with pytest.raises(ValueError):
        sym_deep(target, base, d1=d1, late=late, budget=64, total=63)


def test_the_deal_reads_base_as_an_unordered_set_and_nothing_else():
    """NC-20: the same BASE handed over in any order, as a set, a list or a frozenset — and with no
    way to say which rows are gold — gives one context."""
    d1, late = _lists(9)
    target, base = 11, [40, 3, 77, 120, 5, 260, 99]
    outs = set()
    for perm in itertools.islice(itertools.permutations(base), 0, 40, 7):
        for kind in (list, set, frozenset, tuple):
            outs.add(tuple(sym_deep(target, kind(perm), d1=d1, late=late, budget=64, total=96,
                                    seed=5, seed2=6)[0]))
    assert len(outs) == 1


def test_every_row_takes_one_turn_per_round_and_the_target_no_more():
    """Phase 2 is round-robin: over m phase-2 rows dealt among r rows, no row contributes more than
    ceil(m / r) while every other row still has rows to give — the target included, even with the
    longest list of all."""
    n = 2000
    d1 = {c: [] for c in range(n)}
    late = {0: list(range(1000, 1400))}                  # the target: a very long late list
    for r in (1, 2, 3):                                  # three BASE rows, long lists of their own
        late[r] = list(range(100 * r + 1500, 100 * r + 1590))
    got, n1 = sym_deep(0, {1, 2, 3}, d1=lambda c: d1.get(c, []), late=lambda c: late.get(c, []),
                       budget=0, total=40, seed=0, seed2=0)
    assert n1 == 0 and len(got) == 40
    from_target = sum(1 for x in got if 1000 <= x < 1400)
    assert from_target <= math.ceil(40 / 4)
    for r in (1, 2, 3):
        assert sum(1 for x in got if x in set(late[r])) >= 40 // 4


def test_fallback_one_withholds_only_the_targets_own_late_list():
    d1 = {0: [500, 501], 1: [600], 2: [700]}
    late = {0: [900, 901, 902], 1: [910], 2: [920, 902]}
    kw = dict(d1=lambda c: d1.get(c, []), late=lambda c: late.get(c, []), budget=0, total=50, seed=1, seed2=3)
    on, _ = sym_deep(0, {1, 2}, **kw)
    off, _ = sym_deep(0, {1, 2}, target_late=False, **kw)
    assert {900, 901, 902} <= set(on)
    assert not {900, 901} & set(off)
    assert 902 in off                    # another row's late list still deals it
    assert {500, 501} <= set(off)        # the target's own D1 is still dealt


# ---- in assembly ----------------------------------------------------------------------------------
V, SELF = 50, 8


def _deep_shard(tmp_path, *, name="deep", spec=None, len0_shift=0):
    from scmd.data.view.shard2 import HOLE_ID as H_, ExampleRec, Shard2, ShardWriter, UniverseRec
    w = ShardWriter(tmp_path / name, deep=True)
    n = 24
    for i in range(n):
        target = 1000 + i
        gold = sorted({i % 10 + 1, (i + 3) % 10 + 1})
        w.add(ExampleRec(const_id=target, row=i, module=0, family=i % 2, alpha=bytes([i]) * 16,
                         target=[10, H_, 11, H_, 12], target_holes=[gold[0], 40 + i % 5],
                         proof=[13, H_, 14, H_, 15, H_], proof_holes=[gold[0], gold[-1], target],
                         w=gold, spans=[0, 2, 2, 4], d1=[20 + i % 6, 21 + i % 6], trefs=[gold[0]],
                         late=[31 + i % 4, 35]))
    uni = []
    for c in range(1, 41):
        uni.append(UniverseRec(const_id=c, view=[H_, 16, H_, 17], view_holes=[c, 40 + c % 7],
                               role=(RL.THEOREM if c < 20 else RL.DEFINITION if c < 31 else RL.INSTANCE),
                               family=c % 2, ncomp=0, comp=0, d1=[c + 1] if c < 30 else [],
                               trefs=[c + 1], late=[31 + c % 9] if c < 31 else [], len0=4 + len0_shift * c))
    consts = {c: {"name": f"C{c}", "uid": f"{c:032x}", "module": "M", "package": "mathlib",
                  "role": RL.THEOREM, "kind": "thm"} for c in [*range(1, 60), *range(1000, 1000 + n)]}
    view = {"view_id": "t", "database_id": "d"}
    if spec is not None:
        view["spec"] = spec
    w.finish(uni, consts, ["Mathlib.M"], {"view": view, "tokenizer": {"tokenizer_id": "t"}, "stage": "symbols"})
    return Shard2(tmp_path / name, verify=True)


def _asm(shard, **kw):
    from scmd.data.view.assemble2 import Arm, V5eAssembler
    kw.setdefault("H", 512)
    return V5eAssembler(shard, kw.pop("arm", Arm("none", ())), vocab_size=V, self_id=SELF, **kw)


def test_sym_deep_needs_c_total_and_a_shard_with_late_lists(tmp_path):
    from scmd.data.view.assemble2 import AssemblyError
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from test_view_assemble2 import _shard
    deep = _deep_shard(tmp_path)
    with pytest.raises(AssemblyError, match="c_total"):
        _asm(deep, cutoff="sym_deep")
    with pytest.raises(AssemblyError, match="c_total"):
        _asm(deep, cutoff="sym_deep", c_max=8, c_total=4)
    with pytest.raises(AssemblyError, match="c_total is sym_deep"):
        _asm(deep, cutoff="sym_total", c_total=96)
    with pytest.raises(AssemblyError, match="late"):
        _asm(_shard(tmp_path, name="plain"), cutoff="sym_deep", c_max=4, c_total=8)
    _asm(deep, cutoff="sym_deep", c_max=4, c_total=8)


def test_a_policy_the_manifest_does_not_name_is_refused_unless_overridden(tmp_path):
    from scmd.data.view.assemble2 import AssemblyError
    spec = {"cutoff": {"policy": "sym_deep", "budget": 4, "total": 8}}
    s = _deep_shard(tmp_path, spec=spec)
    _asm(s, cutoff="sym_deep", c_max=4, c_total=8)
    for kw in (dict(cutoff="sym_total", c_max=4), dict(cutoff="sym_deep", c_max=4, c_total=10),
               dict(cutoff="sym_deep", c_max=4, c_total=8, late_target=False), dict(cutoff="p5", c_max=4)):
        with pytest.raises(AssemblyError, match="override"):
            _asm(s, **kw)
        _asm(s, override=True, **kw)


def test_from_spec_reads_every_assembly_key_of_the_spec(tmp_path):
    from scmd.data.view.assemble2 import Arm, V5eAssembler
    from scmd.data.view.spec2 import ViewSpec2
    raw = {"view": {"name": "t", "database_id": "0" * 64},
           "geometry": {"k_buckets": [16, 32, 64], "k_max": 64, "index_pool": 256},
           "cutoff": {"policy": "sym_deep", "budget": 4, "total": 9, "late_target": False},
           "distractors": {"draw": "U"}, "universe": {"late": True}}
    spec = ViewSpec2.from_dict(raw)
    s = _deep_shard(tmp_path, spec=raw)
    a = V5eAssembler.from_spec(s, Arm("none", ()), spec, vocab_size=V, self_id=SELF, strict=False)
    assert (a.H, a.k_max, a.buckets, a.c_max, a.c_total, a.late_target, a.draw_how, a.cutoff) == \
        (256, 64, (16, 32, 64), 4, 9, False, "U", "sym_deep")
    b = V5eAssembler.from_spec(s, Arm("none", ()), spec, vocab_size=V, self_id=SELF, H=512, draw="F")
    assert (b.H, b.draw_how) == (512, "F")


def test_a_deep_load_keeps_phase_one_deals_phase_two_and_cuts_phase_two_first(tmp_path):
    s = _deep_shard(tmp_path)
    tot = _asm(s, cutoff="sym_total", c_max=4)
    deep = _asm(s, cutoff="sym_deep", c_max=4, c_total=12)
    tight = _asm(s, cutoff="sym_deep", c_max=4, c_total=12, k_max=9, buckets=(16,))
    tot_tight = _asm(s, cutoff="sym_total", c_max=4, k_max=9, buckets=(16,))
    n_deep = 0
    for i in range(len(s)):
        for seed, epoch in ((0, 0), (2, 5)):
            p0, p1 = tot.plan(i, seed=seed, epoch=epoch), deep.plan(i, seed=seed, epoch=epoch)
            c0 = [c for c, t in zip(p0.slots, p0.tiers) if t == "context"]
            c1 = [c for c, t in zip(p1.slots, p1.tiers) if t == "context"]
            base0 = {c for c, t in zip(p0.slots, p0.tiers) if t != "context"}
            base1 = {c for c, t in zip(p1.slots, p1.tiers) if t != "context"}
            assert base0 == base1                                   # the same gold and distractors
            assert set(c0) <= set(c1) and p1.n_context == len(c1)
            assert p1.n_context_deep == len(set(c1) - set(c0))
            n_deep += p1.n_context_deep
            pt, pq = tight.plan(i, seed=seed, epoch=epoch), tot_tight.plan(i, seed=seed, epoch=epoch)
            ct = {c for c, t in zip(pt.slots, pt.tiers) if t == "context"}
            cq = {c for c, t in zip(pq.slots, pq.tiers) if t == "context"}
            assert len(pt.slots) <= 9
            # past k_max phase-2 rows are cut first: every phase-1 row SYM-total keeps is kept
            assert cq <= ct
            if pq.context_cut:
                assert ct == cq and pt.n_context_deep == 0
    assert n_deep > 0


def test_the_audit_nc20_check_passes_under_sym_deep(tmp_path):
    from scmd.data.view.audit2 import context_mismatch
    s = _deep_shard(tmp_path)
    for kw in (dict(c_total=12), dict(c_total=12, late_target=False), dict(c_total=12, k_max=9, buckets=(16,))):
        asm = _asm(s, cutoff="sym_deep", c_max=4, **kw)
        for i in range(len(s)):
            a = asm.assemble(i, seed=1, epoch=3)
            assert not context_mismatch(asm, a, seed=1, epoch=3)


def test_a_deep_batch_meets_the_models_contract(tmp_path):
    from scmd.data.view.assemble2 import collate_v5e
    s = _deep_shard(tmp_path)
    asm = _asm(s, cutoff="sym_deep", c_max=4, c_total=12)
    batch = [asm.assemble(i, seed=0, epoch=1) for i in range(len(s))]
    collate_v5e(batch, lt=16, ly=16, lp=8, layout=asm.layout)
    assert all(a.diag.get("write_set_missing", 0) == 0 and "context_deep" in a.diag for a in batch)


def test_the_strata_match_on_len0_when_the_shard_has_it(tmp_path):
    from scmd.data.view.distract import length_bucket
    s = _deep_shard(tmp_path, len0_shift=5)
    asm = _asm(s)
    for j, c in enumerate(s.u_ids.tolist()):
        assert asm.stratum(c)[1] == length_bucket(4 + 5 * c)
        assert int(s.u_len()[j]) == 4                     # the whole slot is 4; len0 is what matches
