"""A6's CPU training smoke at the SHIPPED init (`init_std = 0.02`) with R9 RESTATED over the
declaration count (WP-E3): a `small_v6_dv` model trained on synthetic DV examples built by the real
allocator, R9 re-solved on the task's own examples before step 1 (what `build_runner` does on real
rows).

THE TASK (`_dv_standin.example_random`): six entries with random four-token bodies (some naming
earlier entries), a target that names ONE entry and binds `h`, and the proof `A ⟨gold⟩ y B y h
<eos>`. Three pointers, three mechanisms, each read on the all-`<mask>` canvas (t = 1):

  * position 1 → the ENTRY the target names (content matching, chance 1/6);
  * position 4 → the proof's own binder `y` (the proof block; R14 masks it with its use);
  * position 5 → the statement binder `h` (the target block).

WHAT THE SHIPPED INIT + R9 DOES, MEASURED (node1, 2026-10-23, one thread, seed 0). The loss falls
(~5 → ~0.2) and both BINDER pointers reach 1.0 within 250 steps — the pointer block competes from
step 1, which is R9's job. The ENTRY (content) pointer does NOT leave chance: 0.09–0.30 at every
read through 6,000 steps (lr 3e-4, 1e-3 and 3e-3; `small_v6_dv` and `micro_v6_dv`). Two controls
locate it (`DIAGNOSTICS`, run below): the same model at `init_std = 0.1` learns it (0.67 at 1,000
steps, R9 on, so R9 does not block it), and the shipped init with ONLY the decoder's cross-attention
weights x5 learns it (0.84 at 2,000 steps) while `ptr_in`/`ptr_k` x5 does not (chance). The content
saddle is the decoder's CROSS-ATTENTION routing the target's anchor to the query — a path R9's
`(ptr_q, balance)` cannot reach. Recorded as GAP-M3-006 (`xfail(strict)` below); the remedy is an
init decision for the maintainer (`init_std` is not changed here, by instruction).

`cpu` tier (`cpu_int`): three 1,000-step runs of a 0.34M-parameter model on one thread.
"""
from __future__ import annotations

import random
import re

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
#: The localisation controls (module docstring): `init_std`, and a regex of the weight matrices
#: multiplied by 5 after construction (before R9's re-solve).
DIAGNOSTICS = {"shipped": (0.02, ""), "init_0.1": (0.1, ""),
               "cross_att_x5": (0.02, r"^dec\.\d+\.cross_att\.")}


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


def run_smoke(case: str = "shipped", seed: int = 0, steps: int = STEPS) -> dict:
    n_threads = torch.get_num_threads()
    torch.set_num_threads(1)      # a 0.34M model: more threads only contend on a loaded host
    try:
        return _run(case, seed, steps)
    finally:
        torch.set_num_threads(n_threads)


def _run(case: str, seed: int, steps: int) -> dict:
    import time

    init_std, scale = DIAGNOSTICS[case]
    t0 = time.monotonic()
    torch.manual_seed(seed)
    m = build("small_v6_dv", init_seed=seed, init_std=init_std)
    if scale:
        with torch.no_grad():
            for n, w in m.named_parameters():
                if w.dim() >= 2 and re.search(scale, n):
                    w.mul_(5.0)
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
    return {"case": case, "loss_first": sum(losses[:k]) / k, "loss_last": sum(losses[-k:]) / k,
            "before": before, "after": after, "r9": r9, "seconds": round(time.monotonic() - t0, 1)}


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
@pytest.mark.xfail(strict=True, reason="GAP-M3-006: at the shipped init_std 0.02 the ENTRY (content) "
                   "pointer stays at chance on the toy task with R9 restated over declarations; the "
                   "saddle is in the decoder cross-attention (cross_att x5 learns it, ptr_in/ptr_k x5 "
                   "does not), which R9 cannot reach")
def test_at_the_shipped_init_the_entry_pointer_rises_above_chance(shipped):
    assert shipped["after"]["entry"] > 3 * CHANCE_ENTRY, shipped


@pytest.mark.cpu_int
@pytest.mark.parametrize("case", ["init_0.1", "cross_att_x5"])
def test_the_content_saddle_is_in_the_cross_attention_and_r9_does_not_block_it(case):
    """GAP-M3-006's two controls: with R9 ON, a larger init learns the entry pointer, and so does
    the shipped init with only the decoder cross-attention scaled — so the shipped init's chance-level
    entry pointer is a cross-attention saddle, not R9's DV solve getting in the way."""
    r = run_smoke(case)
    assert r["r9"]["bracketed"] == 1.0
    assert r["after"]["entry"] > 3 * CHANCE_ENTRY, r


if __name__ == "__main__":
    for c in DIAGNOSTICS:
        print(run_smoke(c))
