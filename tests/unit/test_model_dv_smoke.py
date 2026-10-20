"""A6's CPU training smoke (X-083 phase 2, deliverable 5): a `small_v6_dv`-shaped model trained on
synthetic DV examples built by the real allocator learns — the loss falls and the
pointer-over-declarations accuracy rises far above chance, for each of the three pointer kinds.

THE TASK (`_dv_standin.example_random`): six entries with random four-token bodies (some naming
earlier entries), a target that names ONE entry and binds `h`, and the proof `A ⟨gold⟩ y B y h
<eos>`. Three pointers, three mechanisms, each read on the all-`<mask>` canvas (t = 1):

  * position 1 → the ENTRY the target names: the entry's anchor (`ptr_in(pooled)`) read through the
    target, carried to the proof by cross-attention, scored against the pooled keys — content
    matching, chance 1/6;
  * position 4 → the proof's own binder `y` (the proof block; R14 masks it with its use);
  * position 5 → the statement binder `h` (the target block).

TWO TOY-SCALE SETTINGS, AND WHY. `init_std = 0.1` (the shipped 0.02) and lr 3e-4. At 0.02 and
d = 48 the content pointer sits at chance for 2,000 steps — and so does the SHIPPED non-DV pointer
head (`small`, a visible pointer to copy, measured 2026-10-20 while building this): the pointer logit
is a product of four `N(0, 0.02)` maps (value, output, `ptr_q`, `ptr_k`), a saddle the shipped tiers
leave through R9's `ptr_q` rescale, which A6 does not run yet (R9's band is to be restated over the
declaration count; `ScmdConfig.r9_calibrate` is refused under `dv`). At `init_std = 0.1` the copy
learns in ~150 steps and the target→entry match in ~750. So this smoke shows the DV mechanisms CAN
learn; it is not a statement about the shipped init, which an integrator must still pair with an R9
restatement or an equivalent pointer-scale init before a real run.

`cpu` tier (`cpu_int`): 1,000 optimiser steps of a 0.34M-parameter model on one thread (~45 s on a
loaded node1).
"""
from __future__ import annotations

import random

import pytest

torch = pytest.importorskip("torch")

from _dv_standin import example_random  # noqa: E402

from scmd.common.schemas import MASK_ID  # noqa: E402
from scmd.model.dv import DvLayout  # noqa: E402
from scmd.model.objective import DvObjective, dv_pointer_accuracy  # noqa: E402
from scmd.model.scmd import build  # noqa: E402
from scmd.train.dv import collate_dv  # noqa: E402

LY, STEPS, BATCH, LR = 8, 1000, 16, 3e-4
#: The toy scale's init (module docstring); the shipped tiers keep 0.02.
INIT_STD = 0.1
#: The proof positions of the three pointers (`example_random`), and their names.
POINTERS = {1: "entry", 4: "proof_binder", 5: "target_binder"}


def _batch(rng, n, v_out):
    return collate_dv([example_random(rng, i=i) for i in range(n)], v_out=v_out, ly=LY,
                      dynamic_size=2048)


def _eval(m, b) -> dict:
    """Pointer accuracy on the all-`<mask>` canvas: overall, and per pointer kind."""
    with torch.no_grad():
        lg = m.decode_dv(m.encode_dv(b), torch.full_like(b["proof"], MASK_ID))
    c, n = dv_pointer_accuracy(lg, b["proof"], DvLayout(*b["dv_layout"]))
    pred, gold = lg.argmax(-1), b["proof"]
    out = {"all": c / n, "n": n}
    for p, name in POINTERS.items():
        out[name] = float((pred[:, p] == gold[:, p]).double().mean())
    return out


def run_smoke(seed: int = 0, steps: int = STEPS) -> dict:
    n_threads = torch.get_num_threads()
    torch.set_num_threads(1)      # a 0.34M model: more threads only contend on a loaded host
    try:
        return _run(seed, steps)
    finally:
        torch.set_num_threads(n_threads)


def _run(seed: int, steps: int) -> dict:
    import time

    t0 = time.monotonic()
    torch.manual_seed(seed)
    m = build("small_v6_dv", init_seed=seed, init_std=INIT_STD)
    obj = DvObjective(seed=seed, p_tac=0.5)
    opt = torch.optim.AdamW(m.parameters(), lr=LR)
    rng = random.Random(seed)
    held = _batch(random.Random(10_000 + seed), 64, m.cfg.v_out)
    m.eval()
    before = _eval(m, held)
    m.train()
    losses = []
    for _ in range(steps):
        terms = obj.terms(m, _batch(rng, BATCH, m.cfg.v_out))
        loss = terms.loss_sum / terms.denom
        opt.zero_grad()
        loss.backward()
        opt.step()
        losses.append(float(loss.detach()))
    m.eval()
    after = _eval(m, held)
    k = 50
    return {"loss_first": sum(losses[:k]) / k, "loss_last": sum(losses[-k:]) / k,
            "before": before, "after": after, "chance_entry": 1 / 6,
            "seconds": round(time.monotonic() - t0, 1)}


@pytest.mark.cpu_int
def test_the_loss_falls_and_every_pointer_kind_rises_far_above_chance():
    r = run_smoke()
    assert r["loss_last"] < 0.25 * r["loss_first"], r
    assert r["after"]["entry"] > 3 * r["chance_entry"], r          # content matching, chance 1/6
    assert r["after"]["proof_binder"] > 0.95 and r["after"]["target_binder"] > 0.95, r
    assert r["after"]["all"] > r["before"]["all"] + 0.5, r


if __name__ == "__main__":
    print(run_smoke())
