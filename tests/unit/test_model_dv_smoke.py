"""A6's CPU training smoke at the SHIPPED init — `init_std = 0.02` with the decoder cross-attention
at `cross_att_init_std = 0.1` (R21, 2026-10-25) — and R9 RESTATED over the declaration count (WP-E3):
a `small_v6_dv` model trained on synthetic DV examples built by the real allocator, R9 re-solved on
the task's own examples before step 1 (what `build_runner` does on real rows).

THE TASK (`_dv_standin.example_random`): six entries with random four-token bodies (some naming
earlier entries), a target that names ONE entry and binds `h`, and the proof `A ⟨gold⟩ y B y h
<eos>`. Three pointers, three mechanisms, each read on the all-`<mask>` canvas (t = 1):

  * position 1 → the ENTRY the target names (content matching, chance 1/6);
  * position 4 → the proof's own binder `y` (the proof block; R14 masks it with its use);
  * position 5 → the statement binder `h` (the target block).

GAP-M3-006, AND ITS CLOSURE BY R21. At the pre-R21 init (0.02 everywhere, node1, 2026-10-23, one
thread, seed 0) the loss falls (~5 → ~0.2) and both BINDER pointers reach 1.0 within 250 steps — R9's
job — but the ENTRY (content) pointer does NOT leave chance: 0.09–0.30 at every read through 6,000
steps (lr 3e-4, 1e-3 and 3e-3; `small_v6_dv` and `micro_v6_dv`). Two controls located it: `init_std
= 0.1` learns it (0.67 at 1,000 steps, R9 on, so R9 does not block it), and the 0.02 init with ONLY
the decoder's cross-attention weights x5 learns it (0.84 at 2,000 steps) while `ptr_in`/`ptr_k` x5
does not (chance): the content saddle is the decoder's CROSS-ATTENTION routing the target's anchor to
the query, a path R9's `(ptr_q, balance)` cannot reach. R21 took the second control as the shipped
init — the cross-attention drawn at 0.1 on the DV tiers only — and the gap's strict xfail is now a
passing floor (`ENTRY_FLOOR`, its margin stated there). `pre_r21` stays as the negative control: the
same run at the old init stays below the floor, so the floor measures the knob and not the toy.

`cpu` tier (`cpu_int`): three 1,000-step runs of a 0.34M-parameter model on one thread (~18 s each).
"""
from __future__ import annotations

import random

import pytest

torch = pytest.importorskip("torch")

from _dv_standin import example_random  # noqa: E402

from scmd.common.schemas import MASK_ID  # noqa: E402
from scmd.model.dv import DvLayout, dv_r9_calibrate  # noqa: E402
from scmd.model.objective import DvObjective, dv_pointer_accuracy  # noqa: E402
from scmd.model.scmd import build  # noqa: E402
from scmd.train.dv import collate_dv  # noqa: E402

LY, STEPS, BATCH, LR = 8, 1000, 16, 3e-4
#: The proof positions of the three pointers (`example_random`), and their names.
POINTERS = {1: "entry", 4: "proof_binder", 5: "target_binder"}
CHANCE_ENTRY = 1 / 6
#: The cases (module docstring), each a `build` override of the registered tier: the shipped init
#: (R21's cross-attention 0.1), the pre-R21 init (0.02 everywhere — GAP-M3-006's state), and the
#: global-0.1 control (cross-attention follows `init_std`). GAP-M3-006's other localisation control —
#: the cross-attention x5 after construction — IS the shipped case now.
DIAGNOSTICS = {"shipped": {}, "pre_r21": {"cross_att_init_std": None},
               "init_0.1": {"init_std": 0.1, "cross_att_init_std": None},
               # X-092 (2026-10-27): the cross-attention one notch past R21's 0.1, the escape sweep's third arm
               "xatt_0.2": {"cross_att_init_std": 0.2}}
#: The entry-pointer floor, the toy's own measure: 3 x chance = 0.5, the threshold GAP-M3-006's strict
#: xfail asserted, kept rather than fitted to the new reading, so a regression to the saddle fails it
#: and a toy that gets easier does not move it. THE MARGIN, AND WHAT IT DOES NOT COVER, measured
#: (node1, 2026-10-25, one thread, `run_smoke`, entry accuracy over the 64 held-out examples):
#:
#:   steps   init       seed: 0     1     2     3     4     5     6     7    left chance
#:   1,000   shipped        0.95  0.67  0.17  0.27  0.89  0.09  0.13  0.69   4 of 8
#:   1,000   pre_r21        0.19  0.17  0.16  0.23  0.17  0.13  0.14  0.20   0 of 8
#:   4,000   shipped          -     -   0.59  0.19    -   0.78  0.56    -    3 of the 4 laggards
#:   4,000   pre_r21          -     -   0.14  0.17    -   0.09  0.19    -    0 of 4
#:
#: This test runs seed 0, which reads 0.95: 0.45 above the floor, ~7 binomial standard errors even at
#: the widest (p = 0.5, n = 64: 0.0625). Across seeds R21 makes leaving the content saddle FREQUENT,
#: not certain within 1,000 steps (4 of 8; 7 of 8 by 4,000; seed 3 still 0.14 at 8,000), where the
#: pre-R21 init left it in none (0 of 8, 0 of 4 by 4,000, and WP-E3's seed 0 through 6,000). The
#: single seed is a reading of the knob, not of the escape rate; the escape at pilot scale is what
#: A6's in-loop `heldout_ptr_top1_t1_entry` row is for (R21's second half).
ENTRY_FLOOR = 3 * CHANCE_ENTRY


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


def run_smoke(case: str = "shipped", seed: int = 0, steps: int = STEPS, reads: tuple[int, ...] = ()) -> dict:
    n_threads = torch.get_num_threads()
    torch.set_num_threads(1)      # a 0.34M model: more threads only contend on a loaded host
    try:
        return _run(case, seed, steps, reads)
    finally:
        torch.set_num_threads(n_threads)


def _run(case: str, seed: int, steps: int, reads: tuple[int, ...] = ()) -> dict:
    """`reads` (X-092): the held-out pointer accuracies at those steps too, under `"reads"`. A read is a
    no-grad forward in eval mode on the fixed held-out batch and draws from no generator, so the
    trajectory — every later loss and the final `after` — is the run without it (tested)."""
    import time

    t0 = time.monotonic()
    torch.manual_seed(seed)
    m = build("small_v6_dv", init_seed=seed, **DIAGNOSTICS[case])
    # R9 on the task's own examples, as `build_runner` re-solves on real rows before step 1
    r9 = dv_r9_calibrate(m, _batch(random.Random(20_000 + seed), 4, m.cfg.v_out), ly=LY,
                         source="real")
    obj = DvObjective(seed=seed, p_tac=0.5)
    opt = torch.optim.AdamW(m.parameters(), lr=LR)
    rng = random.Random(seed)
    held = _batch(random.Random(10_000 + seed), 64, m.cfg.v_out)
    m.eval()
    before = _eval(m, held)
    m.train()
    losses = []
    at = {}
    want = set(int(r) for r in reads)
    for step in range(1, steps + 1):
        terms = obj.terms(m, _batch(rng, BATCH, m.cfg.v_out))
        loss = terms.loss_sum / terms.denom
        opt.zero_grad()
        loss.backward()
        opt.step()
        losses.append(float(loss.detach()))
        if step in want and step < steps:
            m.eval()
            at[step] = _eval(m, held)
            m.train()
    m.eval()
    after = _eval(m, held)
    k = 50
    out = {"case": case, "loss_first": sum(losses[:k]) / k, "loss_last": sum(losses[-k:]) / k,
           "before": before, "after": after, "r9": r9, "seconds": round(time.monotonic() - t0, 1)}
    if want:
        out["reads"] = {**at, **({steps: after} if steps in want else {})}
    return out


@pytest.fixture(scope="module")
def shipped():
    return run_smoke("shipped")


@pytest.mark.cpu_int
def test_at_the_shipped_init_with_r9_the_loss_falls_and_the_binder_pointers_learn(shipped):
    r = shipped
    assert r["r9"]["bracketed"] == 1.0
    assert r["loss_last"] < 0.25 * r["loss_first"], r
    assert r["after"]["proof_binder"] > 0.95 and r["after"]["target_binder"] > 0.95, r
    assert r["after"]["all"] > r["before"]["all"] + 0.5, r       # pointers over declarations


@pytest.mark.cpu_int
def test_at_the_shipped_init_the_entry_pointer_rises_above_chance(shipped):
    """GAP-M3-006, closed by R21: the strict xfail's own assertion, now at the shipped DV init."""
    assert shipped["after"]["entry"] >= ENTRY_FLOOR, shipped


@pytest.mark.cpu_int
def test_at_the_pre_r21_init_the_entry_pointer_stays_below_the_floor():
    """The negative control: the same run at the old init (0.02 everywhere) is GAP-M3-006's saddle —
    the binders learn, the entry pointer does not — so the floor above is the knob's doing."""
    r = run_smoke("pre_r21")
    assert r["r9"]["bracketed"] == 1.0
    assert r["after"]["proof_binder"] > 0.95 and r["after"]["target_binder"] > 0.95, r
    assert r["after"]["entry"] < ENTRY_FLOOR, r


@pytest.mark.cpu_int
def test_a_global_init_of_0_1_also_learns_it_so_r9_does_not_block_the_content_pointer():
    """GAP-M3-006's other control: with R9 ON, a larger init everywhere learns the entry pointer too,
    so the pre-R21 chance-level entry pointer was the init, not R9's DV solve getting in the way."""
    r = run_smoke("init_0.1")
    assert r["r9"]["bracketed"] == 1.0
    assert r["after"]["entry"] >= ENTRY_FLOOR, r


@pytest.mark.cpu_int
def test_an_intermediate_read_does_not_move_the_trajectory():
    """X-092's instrument reads the entry pointer at several steps of ONE run; that is only the run
    without reads if a read draws nothing and changes nothing. 120 steps with reads at 40 and 80 against
    the same run without: every loss and the final accuracies equal, bitwise."""
    a = run_smoke("shipped", seed=3, steps=120)
    b = run_smoke("shipped", seed=3, steps=120, reads=(40, 80, 120))
    assert a["after"] == b["after"] and a["loss_first"] == b["loss_first"] and a["loss_last"] == b["loss_last"]
    assert sorted(b["reads"]) == [40, 80, 120] and b["reads"][120] == b["after"]


if __name__ == "__main__":
    for c in DIAGNOSTICS:
        print(run_smoke(c))
