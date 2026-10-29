"""A6's objective (`scmd.model.objective.DvObjective`): MDLM's `1/t` NELBO over the joint columns
`[V_out | K | Lt | Ly | 4]`, drawn with R14's coupling (`scmd.model.noise.corrupt_coupled`).

`unit` tier: CPU, `small_v6_dv`.
"""
from __future__ import annotations

import random

import pytest

torch = pytest.importorskip("torch")

from _dv_standin import example_hand, example_random  # noqa: E402

from scmd.common.schemas import MASK_ID  # noqa: E402
from scmd.model.dv import DvLayout  # noqa: E402
from scmd.model.objective import DvObjective, ObjectiveError, dv_pointer_accuracy  # noqa: E402
from scmd.model.scmd import build  # noqa: E402
from scmd.train.dv import collate_dv  # noqa: E402

V_OUT = 2560


def test_the_objective_is_the_1_over_t_nelbo_over_the_joint_columns_and_trains():
    rng = random.Random(2)
    b = collate_dv([example_hand()] + [example_random(rng, i=i) for i in range(5)], v_out=V_OUT,
                   ly=10, dynamic_size=2048)
    m = build("small_v6_dv")
    obj = DvObjective(seed=0, p_tac=0.5)
    c = obj.draw(b, t=torch.full((6,), 0.5, dtype=torch.float64))
    for r in range(6):
        for u, dp in enumerate(b["couple_of"][r].tolist()):
            if dp >= 0:
                assert bool(c.masked[r, u]) == bool(c.masked[r, dp]), "R14: one coin"
    terms = obj.terms(m, b, corruption=c)
    terms.check()
    assert terms.n_masked == int(c.masked.sum())
    assert terms.denom == pytest.approx(2.0 * terms.n_masked)
    lay = DvLayout(*b["dv_layout"])
    assert terms.ptr_gold_n == int(lay.is_pointer(b["proof"][c.masked]).sum())
    terms.loss_sum.backward()
    assert m.dv.alloc.weight.grad is not None and float(m.dv.alloc.weight.grad.abs().sum()) > 0
    with pytest.raises(ObjectiveError, match="couple_of"):
        obj.draw({k: v for k, v in b.items() if k != "couple_of"})
    with pytest.raises(ObjectiveError, match="dv=True"):
        obj.terms(build("small_v6"), b)



def test_every_gold_column_is_admissible_on_the_all_mask_canvas():
    """The training rule never puts a gold out of reach: on `t = 1`'s canvas every gold — a token,
    an entry pointer, a target binder, a (masked) proof binder, an allocation — has a finite logit."""
    rng = random.Random(1)
    exs = [example_hand()] + [example_random(rng, k=4 + i, i=i) for i in range(3)]
    b = collate_dv(exs, v_out=V_OUT, ly=12, dynamic_size=2048)
    m = build("small_v6_dv").double().eval()
    y = torch.full_like(b["proof"], MASK_ID)
    with torch.no_grad():
        lg = m.decode_dv(m.encode_dv(b), y)
    gold = lg.gather(-1, b["proof"].unsqueeze(-1)).squeeze(-1)
    assert bool(torch.isfinite(gold).all())


def test_pointer_accuracy_counts_only_pointers_at_declarations():
    lay = DvLayout(10, 2, 3, 4)
    gold = torch.tensor([[1, 10, 13, 15, lay.alloc(2)]])
    lg = torch.zeros(1, 5, lay.n_out)
    lg[0, 1, 10] = 5.0
    lg[0, 2, 11] = 5.0
    lg[0, 3, 15] = 5.0
    assert dv_pointer_accuracy(lg, gold, lay) == (2, 3)
