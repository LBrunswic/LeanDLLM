"""R21's second half: the ENTRY-only t = 1 pointer row of the in-loop eval (A6 runs only).

`heldout_ptr_top1_t1` pools every pointer-at-a-declaration position — entries, statement binders
and proof binders — and on the DV toy the two binder pointers reach 1.0 while the entry (content)
pointer sat at chance (GAP-M3-006), so a stuck entry pointer hides in the pool. The split rows,
`heldout_ptr_top1_t1_entry` and `heldout_ptr_top1_t1_binder`, partition the pooled row's positions by
the `DvLayout` block of their gold column; they are report-only, emitted on a DV design only, and a
non-DV design's rows (and its `design_sha`, which no metric enters) are what they were.

`unit` tier: CPU, `small_v6_dv` on the stand-in examples.
"""
from __future__ import annotations

import random
from types import SimpleNamespace

import pytest

torch = pytest.importorskip("torch")

from _dv_standin import example_hand, example_random  # noqa: E402

from scmd.eval import inloop as IL  # noqa: E402
from scmd.model.dv import DvLayout  # noqa: E402
from scmd.model.objective import CLASS_CONTENT, CLASS_POINTER, DvObjective  # noqa: E402
from scmd.model.scmd import build  # noqa: E402
from scmd.train.dv import collate_dv  # noqa: E402

LY = 12


def test_the_split_rows_are_named_apart_from_the_pooled_family():
    assert IL.DV_PTR_T1_METRICS == ("heldout_ptr_top1_t1_entry", "heldout_ptr_top1_t1_binder")
    assert not set(IL.DV_PTR_T1_METRICS) & set(IL.PTR_T1_METRICS)
    assert set(IL.DV_PTR_T1_METRICS) <= set(IL.PER_POPULATION_METRICS)


def test_the_accumulator_splits_pointer_positions_by_the_gold_block():
    """A hand-built scored set over `[V_out=10 | K=3 | Lt=4 | Ly=2 | 4]`: two entry golds (one hit),
    one target-binder gold (hit), one proof-binder gold (miss), and a content position the split
    never reads."""
    lay = DvLayout(v_out=10, k=3, lt=4, ly=2)
    gold = torch.tensor([lay.entry_base + 1, lay.entry_base + 2, lay.target_base + 3,
                         lay.proof_base + 0, 7])
    pred = torch.tensor([lay.entry_base + 1, lay.entry_base + 0, lay.target_base + 3,
                         lay.proof_base + 1, 7])
    flat = torch.full((5, lay.n_out), -5.0)
    flat[torch.arange(5), pred] = 5.0
    classes = torch.tensor([CLASS_POINTER] * 4 + [CLASS_CONTENT])
    spos = SimpleNamespace(gold=gold, flat=flat, classes=classes)
    batch = {"proof": torch.zeros(1, 5, dtype=torch.long), "dv_layout": (lay.v_out, lay.k, lay.lt, lay.ly)}
    acc: dict[str, float] = {}
    IL._add_dv_ptr_t1(acc, spos, batch)
    assert acc == {"entry_n": 2.0, "entry_top1": 1.0, "binder_n": 2.0, "binder_top1": 1.0}
    rows = IL._class_rows({}, {"n": 4.0, "top1": 2.0, "slot_top1": 0.0, "isgold": 0.0, **acc})
    assert rows["heldout_ptr_top1_t1_entry"] == 0.5 and rows["heldout_ptr_top1_t1_binder"] == 0.5
    assert rows["heldout_ptr_top1_t1"] == 0.5


def test_a_non_dv_accumulator_emits_no_split_row():
    """Inertness: the flat arms' class rows are the dict they always were — no DV key, not even a
    None one (`rows()` would skip a None, but a reader of `classes` would see a new key)."""
    rows = IL._class_rows({"content_m": 1.0, "content_w": 2.0},
                          {"n": 4.0, "top1": 1.0, "slot_top1": 2.0, "isgold": 3.0})
    assert not set(rows) & set(IL.DV_PTR_T1_METRICS)
    assert set(rows) == set(IL.CLASS_METRICS) | set(IL.PTR_T1_METRICS)


def test_on_a_real_dv_model_the_split_partitions_the_pooled_row_exactly():
    m = build("small_v6_dv").eval()
    rng = random.Random(4)
    exs = [example_hand()] + [example_random(rng, i=i + 1) for i in range(5)]
    b = collate_dv(exs, v_out=m.cfg.v_out, ly=LY, dynamic_size=m.cfg.dynamic_size)
    obj = DvObjective(p_tac=0.0, seed=0)
    c = obj.draw(b, t=torch.ones(len(exs)))
    with torch.no_grad():
        spos = obj.score_positions(m, b, corruption=c)
    acc: dict[str, float] = {}
    IL._add_ptr_t1(acc, spos, b["proof"], m.cfg.v_out)
    IL._add_dv_ptr_t1(acc, spos, b)
    assert acc["entry_n"] > 0 and acc["binder_n"] > 0
    assert acc["entry_n"] + acc["binder_n"] == acc["n"]
    assert acc["entry_top1"] + acc["binder_top1"] == acc["top1"]
    lay = DvLayout(*b["dv_layout"])
    gold = b["proof"]
    assert acc["entry_n"] == int(lay.classes(gold)["entry"].sum())
