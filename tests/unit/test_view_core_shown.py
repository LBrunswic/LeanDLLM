"""[S43h] arms 1-2, the data half of `core_shown` (`V5eAssembler(core_shown=True)`;
`doc/v5e-d7-arms-2026-10-13.md`; maintainer rulings 2026-10-13).

A named core constant is PRESENTED like every other constant — gold, distractor, context — and its id
stays STATIC: it is a core token wherever it is read or written, and its slot opens with that core
token (handle −1). Pinned here, over the hand-built shard of `test_view_assemble2.py`:
  * the plan (slots, order, tiers, K) is the `none` arm's plan, load for load — the pairing [S43h]
    reads its decision on;
  * a core slot opens with its core id, carries handle −1, and the batch passes `check_v5e_batch`;
  * the gold proof writes a core constant as its core token, never as a pointer to its slot;
  * every non-core slot keeps a distinct handle and opens with it;
  * off, the assembler is the [S43f] one: a core constant is never a slot.
"""
from __future__ import annotations

import pytest

from scmd.data.view.assemble2 import Arm, check_v5e_batch, collate_v5e

from tests.unit.test_view_assemble2 import SELF, V, _asm, _shard

CORE = (4, 7)      # gold of several examples (i % 10 + 1, (i + 3) % 10 + 1)


def _shown(s, **kw):
    return _asm(s, Arm("lean_core_shown", CORE), core_shown=True, **kw)


def test_the_shown_plan_is_the_none_arms_plan_load_for_load(tmp_path):
    s = _shard(tmp_path)
    none, shown = _asm(s), _shown(s)
    for i in range(len(s)):
        for seed, epoch in ((0, 0), (1, 5), (20261004, 0)):
            a, b = none.plan(i, seed=seed, epoch=epoch), shown.plan(i, seed=seed, epoch=epoch)
            assert (a.slots, a.tiers, a.k) == (b.slots, b.tiers, b.k), (i, seed, epoch)


def test_a_core_slot_opens_with_its_core_id_and_carries_no_handle(tmp_path):
    s = _shard(tmp_path)
    asm = _shown(s)
    seen = 0
    for i in range(len(s)):
        a = asm.assemble(i, seed=0, epoch=0)
        handles = [h for c, h in zip(a.slot_consts, a.slot_handle) if c not in CORE]
        assert len(set(handles)) == len(handles) and min(handles) >= 0
        for j, c in enumerate(a.slot_consts):
            if c in CORE:
                seen += 1
                assert a.slot_handle[j] == -1
                assert a.premises[j][0] == asm.core_id[c]
            else:
                assert a.premises[j][0] == asm.idx_base + a.slot_handle[j]
    assert seen, "no example shows a core constant: the test is vacuous"


def test_the_gold_proof_writes_a_core_constant_as_its_core_token_and_never_points_at_its_slot(tmp_path):
    s = _shard(tmp_path)
    asm = _shown(s)
    wrote_core = 0
    for i in range(len(s)):
        a = asm.assemble(i, seed=0, epoch=0)
        holes = [int(x) for x in s.ex("proof_holes", i)]
        written = [x for x in a.proof if x >= V or x == SELF]
        assert len(written) == len(holes)
        for x, c in zip(written, holes):
            if c == a.const_id:
                assert x == SELF
            elif c in CORE:
                wrote_core += 1
                assert x == asm.core_id[c]
                assert c in a.slot_consts, "a core constant the proof writes must be SHOWN (gold)"
            else:
                assert a.slot_consts[x - asm.ptr_base] == c
        assert a.diag.get("write_set_missing", 0) == 0
    assert wrote_core


def test_the_shown_batch_passes_the_model_contract(tmp_path):
    s = _shard(tmp_path)
    asm = _shown(s)
    batch = collate_v5e([asm.assemble(i, seed=0, epoch=0) for i in range(8)], lt=8, ly=12, lp=6,
                        layout=asm.layout)
    check_v5e_batch(batch, asm.layout)


def test_off_a_core_constant_is_never_a_slot_as_in_s43f(tmp_path):
    s = _shard(tmp_path)
    asm = _asm(s, Arm("lean_core", CORE))
    for i in range(len(s)):
        a = asm.assemble(i, seed=0, epoch=0)
        assert not set(a.slot_consts) & set(CORE)
        assert -1 not in a.slot_handle


@pytest.mark.measure
def test_on_the_real_view_lean_core_shown_presents_none_s_slots_for_the_1000_test_targets():
    """The pairing on the training view itself, at the evaluation load: every one of the 1,000
    test targets gets `none`'s slots, order and K under `pilot_v5e_leancore_shown`."""
    from scmd.common.paths import load_host_config
    from scmd.eval import v5e_draw as D
    from scmd.eval import v5e_population as P
    from scmd.train.run import RunSpec
    from scmd.train.v5e import V5eSource
    from scmd.common.paths import repo_root

    cfg = load_host_config(None)
    root = repo_root()
    src_none = V5eSource.from_host(cfg, RunSpec.load(root / "configs/pilot40m-v5e-none.toml", ["seed=1"]),
                                   device="cpu")
    src_shown = V5eSource.from_host(cfg, RunSpec.load(root / "configs/pilot40m-v5e-leancore-shown.toml",
                                                      ["seed=1"]), device="cpu")
    doc = P.load_fixture(str(root / "tests/fixtures/eval_populations_v5e.json"))
    rows = D.rows_for(src_none.shard, src_none.splits_doc, list(doc["populations"]["test1000"]["names"]))
    for _, r in rows:
        a = src_none.asm.plan(int(r), seed=D.LOAD_SEED, epoch=D.LOAD_EPOCH)
        b = src_shown.asm.plan(int(r), seed=D.LOAD_SEED, epoch=D.LOAD_EPOCH)
        assert (a.slots, a.k) == (b.slots, b.k), r
