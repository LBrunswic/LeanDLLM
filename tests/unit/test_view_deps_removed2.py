"""`deps_removed` for the v5e view (`assemble2.ABLATIONS`): the gold write set deleted from BASE, the
slot count kept, each gold slot replaced by the same rule's distractor, an evaluation control only.

It feeds `[S43f]`'s report-only `eval.s43f_deps_removed_ratio.<arm>`. Each guard has its negative
control: the default assembler builds no ablation, an unacknowledged one and a strict (training) one
are refused, and a training collate refuses an ablated example.
"""
from __future__ import annotations

import pytest

from scmd.data.view.assemble2 import (Arm, AssemblyError, BatchContractError, V5eAssembler,
                                      collate_v5e)
from tests.unit.test_view_assemble2 import SELF, V, _shard


#: rows 20-23 also write constants 11-19, so the distractor pool (constants some row writes) holds 19
#: theorems: a load's 2 gold and 8 distractors leave room for its replacements
EXTRA = {20: [11, 12, 13], 21: [14, 15], 22: [16, 17], 23: [18, 19]}
ROWS = range(20)


def _big(tmp_path):
    return _shard(tmp_path, w_extra=EXTRA)


def _asm(shard, **kw):
    kw.setdefault("H", 512)
    return V5eAssembler(shard, Arm("none", ()), vocab_size=V, self_id=SELF, **kw)


def _dr(shard, **kw):
    return _asm(shard, ablation="deps_removed", acknowledged=True, strict=False, **kw)


def test_no_gold_constant_is_shown_and_the_base_keeps_its_size(tmp_path):
    s = _big(tmp_path)
    plain, dr = _asm(s), _dr(s)
    n_removed = 0
    for i in ROWS:
        a, b = plain.assemble(i, seed=0, epoch=3), dr.assemble(i, seed=0, epoch=3)
        gold = {int(c) for c in s.ex("w", i)}
        assert not gold & set(b.slot_consts), "a gold constant is shown under deps_removed"
        assert "gold" not in b.tiers
        base_a = sum(1 for t in a.tiers if t != "context")
        base_b = sum(1 for t in b.tiers if t != "context")
        assert base_b == base_a, "the BASE slot count moved"
        assert b.tiers.count("replacement") == len(gold) == b.diag["gold_removed"]
        assert b.ablation == "deps_removed" and a.ablation is None
        n_removed += b.diag["gold_removed"]
    assert n_removed > 0


def test_replacements_are_drawn_by_the_same_rule_matched_to_each_gold_slot(tmp_path):
    s = _big(tmp_path)
    dr = _dr(s)
    for i in ROWS:
        b = dr.assemble(i, seed=1, epoch=0)
        gold = sorted(int(c) for c in s.ex("w", i))
        repl = sorted(c for c, t in zip(b.slot_consts, b.tiers) if t == "replacement")
        assert len(repl) == len(gold)
        assert sorted(dr.stratum(c)[0] for c in repl) == sorted(dr.stratum(c)[0] for c in gold)


def test_the_distractors_and_the_load_are_otherwise_the_plain_loads(tmp_path):
    s = _big(tmp_path)
    plain, dr = _asm(s), _dr(s)
    for i in range(len(s)):
        a, b = plain.plan(i, seed=0, epoch=1), dr.plan(i, seed=0, epoch=1)
        da = sorted(c for c, t in zip(a.slots, a.tiers) if t == "distractor")
        db = sorted(c for c, t in zip(b.slots, b.tiers) if t == "distractor")
        assert da == db
        assert dr.plan(i, seed=0, epoch=1) == b                       # a pure function of the load


def test_the_default_builds_no_ablation_and_an_unacknowledged_one_is_refused(tmp_path):
    s = _shard(tmp_path)
    assert _asm(s).ablation is None
    with pytest.raises(AssemblyError, match="acknowledged"):
        _asm(s, ablation="deps_removed", strict=False)
    with pytest.raises(AssemblyError, match="one of"):
        _asm(s, ablation="gold_only", acknowledged=True, strict=False)


def test_the_training_path_cannot_build_it(tmp_path):
    """The training path assembles with strict=True (Article 14 enforced): refused."""
    s = _shard(tmp_path)
    with pytest.raises(AssemblyError, match="Article 14"):
        _asm(s, ablation="deps_removed", acknowledged=True, strict=True)


def test_a_training_collate_refuses_an_ablated_example_and_an_evaluation_collate_takes_it(tmp_path):
    s = _big(tmp_path)
    dr = _dr(s)
    xs = [dr.assemble(i, seed=0, epoch=0) for i in range(4)]
    with pytest.raises(BatchContractError, match="deps_removed"):
        collate_v5e(xs, layout=dr.layout)
    b = collate_v5e(xs, layout=dr.layout, allow_ablation="deps_removed")
    assert not b["proof_mask"].any(), "the control's gold proof is no label and is not served"
    assert b["truncated"]["proof_withheld_by_ablation"] == 4
    plain = _asm(s)
    collate_v5e([plain.assemble(0, seed=0, epoch=0)], layout=plain.layout)   # a plain batch is unaffected
