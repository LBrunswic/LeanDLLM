"""WP-J (X-087 (iv)): the three pointer knobs on `SamplerConfig`, CPU.

  * INERT AT THEIR DEFAULTS, BITWISE: a golden of seeded draws — ids and the generator's state
    after the draws — recorded from the sampler BEFORE the knobs existed
    (`tests/fixtures/sampler_ptr_knobs_golden.json`, written at `fd211fa` on node1, torch
    2.10.0+cu128, CPU generator), re-drawn here under six schedules (greedy, the headline
    parallel draw, l1seq, truncation + eligible-domain + greedy pad policy, `eos_mode = cut` +
    early exit, the positional sequential prefix).
  * `ptr_first`: with one take per step, the committed position is a pointer whenever any
    eligible position's choice is one; the take set's SIZE never changes.
  * `ptr_temperature`: block tempering of the normalised log-probabilities, refused at T = 0.
  * `ptr_slots_min`: the forced-pointer rule raises the distinct pointer count, capped per row at
    the row's reachable slots, and never commits an id the l1 grammar forbids.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

sys.path.insert(0, str(Path(__file__).resolve().parent))

from scmd.common.schemas import EOS_ID, MASK_ID, PAD_ID  # noqa: E402
from scmd.model.sample import ConfidenceSampler, SampleError, SamplerConfig  # noqa: E402
from test_model_syntax_l1 import GRAMMAR, K_AXIS, LP, LT, LY, N_CORE, N_IDS, SLOTS, V  # noqa: E402

REPO = Path(__file__).resolve().parent.parent.parent
GOLDEN = REPO / "tests" / "fixtures" / "sampler_ptr_knobs_golden.json"
V_OUT = V + N_CORE                        # the first pointer id
N_REAL = len(SLOTS)                       # pointers V_OUT .. V_OUT + 2 are real; 3, 4 are not


class PtrModel:
    """Deterministic, canvas-dependent logits over `[0, V_out + K)`: a position bias plus the left
    neighbour's row (so commit order matters), `<eos>` likelier to the right, the two absent slots
    at `-inf` (as `heads.PointerHead.logits` masks them) and the pointer block shifted by `ptr_bias`."""

    class cfg:
        causal, ly, vocab_size, k_max, n_core = False, LY, V, K_AXIS, N_CORE

    def __init__(self, seed: int, *, ptr_bias: float = 0.0) -> None:
        g = torch.Generator().manual_seed(4000 + seed)
        self.base = torch.randn(LY, N_IDS, generator=g) * 2.0
        self.base[:, EOS_ID] += torch.linspace(-3.0, 6.0, LY)
        self.base[:, V_OUT:] += ptr_bias
        self.base[:, MASK_ID] = float("-inf")
        self.base[:, V_OUT + N_REAL:] = float("-inf")
        self.trans = torch.randn(N_IDS, N_IDS, generator=g)

    def encode(self, *a, **k):
        return None

    def decode(self, enc, y, **k):
        left = torch.cat([torch.full_like(y[:, :1], MASK_ID), y[:, :-1]], dim=1)
        return self.base.unsqueeze(0) + self.trans[left]


def fixed_batch(b: int) -> dict:
    g = torch.Generator().manual_seed(7)
    return {"target": torch.randint(9, V, (b, LT), generator=g),
            "target_mask": torch.ones(b, LT, dtype=torch.bool),
            "premise": torch.randint(9, V, (b, K_AXIS, LP), generator=g),
            "premise_len": torch.full((b, K_AXIS), LP),
            "premise_mask": torch.ones(b, K_AXIS, dtype=torch.bool),
            "proof": torch.full((b, LY), PAD_ID, dtype=torch.long)}


#: name -> (SamplerConfig kwargs, uses the l1 grammar)
SCHEDULES: dict[str, tuple[dict, bool]] = {
    "greedy": ({"steps": 8, "temperature": 0.0}, False),
    "headline": ({"steps": 32, "temperature": 0.7}, False),
    "l1seq": ({"steps": LY, "temperature": 0.7, "max_take_per_step": 1}, True),
    "trunc_eligible": ({"steps": 8, "temperature": 0.9, "top_k": 5, "schedule_domain": "eligible",
                        "pad_draw_policy": "greedy"}, False),
    "eos_cut_exit": ({"steps": LY, "temperature": 0.7, "max_take_per_step": 1, "eos_mode": "cut",
                      "early_exit": True}, True),
    "seq_prefix_pos": ({"steps": 12, "temperature": 0.7, "seq_prefix_frac": 0.5,
                        "seq_prefix_order": "position"}, False),
}


def draws(name: str, seed: int, **extra) -> dict:
    """Two batches of 6 sharing one generator, as `v5e_draw.draw_target` shares it."""
    kw, gram = SCHEDULES[name]
    s = ConfidenceSampler(SamplerConfig(**{**kw, **extra}))
    gen = torch.Generator().manual_seed(seed)
    m = PtrModel(seed, ptr_bias=1.0)
    ys = [s.sample(m, fixed_batch(6), generator=gen, grammar=GRAMMAR if gram else None).y.tolist()
          for _ in range(2)]
    return {"y": ys, "gen_sha": hashlib.sha256(gen.get_state().numpy().tobytes()).hexdigest()}


def golden() -> dict:
    return {f"{name}/{seed}": draws(name, seed) for name in SCHEDULES for seed in (0, 1)}


if __name__ == "__main__" and "--write-golden" in sys.argv:
    GOLDEN.write_text(json.dumps({"torch": torch.__version__, "draws": golden()}, sort_keys=True)
                      + "\n", encoding="utf-8")


# ══ inert at the defaults ════════════════════════════════════════════════════════════════════════
GOLD = json.loads(GOLDEN.read_text(encoding="utf-8"))


@pytest.mark.parametrize("key", sorted(GOLD["draws"]))
def test_the_defaults_draw_the_golden_recorded_before_the_knobs_existed(key):
    """Same ids, same generator state — explicit defaults included."""
    name, seed = key.split("/")
    want = GOLD["draws"][key]
    assert draws(name, int(seed)) == want
    assert draws(name, int(seed), ptr_first=False, ptr_temperature=None, ptr_slots_min=0) == want


def test_the_default_config_is_still_the_shipped_one_and_each_knob_leaves_it():
    assert SamplerConfig().is_shipped_default and not SamplerConfig().pointer_knobs_on
    for kw in ({"ptr_first": True}, {"ptr_temperature": 1.0, "temperature": 0.7},
               {"ptr_slots_min": 1}):
        c = SamplerConfig(**kw)
        assert c.pointer_knobs_on and not c.is_shipped_default, kw


def test_a_default_sampler_never_reads_v_out():
    """A stub without `vocab_size` still samples: `V_out` is read only when a knob is on."""
    class NoVocab(PtrModel):
        class cfg:
            causal, ly = False, LY
    m = NoVocab(0)
    ConfidenceSampler(SamplerConfig(steps=4)).sample(m, fixed_batch(2))
    with pytest.raises(AttributeError):
        ConfidenceSampler(SamplerConfig(steps=4, ptr_first=True)).sample(m, fixed_batch(2))


# ══ ptr_first ════════════════════════════════════════════════════════════════════════════════════
def _replay_violations(m, res, *, grammar) -> tuple[int, int]:
    """Re-derive, at T = 0, each step's state from `(y, resolved_at)` (the process is absorbing),
    the eligible positions whose CHOICE (argmax) is a pointer, and count the steps that committed a
    content-choice position while a pointer-choice position stayed masked — the order `ptr_first`
    forbids. Returns `(violations, steps with a pointer choice available)`."""
    from scmd.model.heads import carry_over_unmask

    bad = avail = 0
    for s in range(1, int(res.resolved_at.max()) + 1):
        y = torch.where((res.resolved_at > 0) & (res.resolved_at < s), res.y,
                        torch.full_like(res.y, MASK_ID))
        masked = y == MASK_ID
        lg = carry_over_unmask(m.decode(None, y), y, mask_id=MASK_ID).float()
        if grammar is not None:
            lg = lg.masked_fill(~grammar.allowed(y, masked, lg.shape[-1]), float("-inf"))
        choice = lg.argmax(dim=-1)
        ptr = masked & (choice >= V_OUT)
        took = res.resolved_at == s
        for r in range(y.shape[0]):
            if not bool(took[r].any()) or not bool(ptr[r].any()):
                continue
            avail += 1
            if bool((took[r] & ~ptr[r]).any()) and bool((ptr[r] & ~took[r]).any()):
                bad += 1
    return bad, avail


@pytest.mark.parametrize("grammar", [None, GRAMMAR], ids=["flat", "l1"])
@pytest.mark.parametrize("kw", [{"steps": LY, "max_take_per_step": 1}, {"steps": 6}],
                         ids=["seq", "parallel"])
def test_ptr_first_commits_pointer_choices_before_content_ones(grammar, kw):
    """With one take per step: whenever an eligible position's choice is a pointer, the committed
    position is one. With a wider budget: no content position is taken while a pointer-choice one
    is left. The same model without the knob violates it, so the test has teeth."""
    on = off = avail = 0
    for seed in range(4):
        m = PtrModel(seed, ptr_bias=-0.5)
        for flag in (True, False):
            res = ConfidenceSampler(SamplerConfig(temperature=0.0, ptr_first=flag, **kw)).sample(
                m, fixed_batch(6), grammar=grammar)
            bad, a = _replay_violations(m, res, grammar=grammar)
            if flag:
                on += bad
                avail += a
            else:
                off += bad
    assert avail > 0
    assert on == 0
    assert off > 0


def test_ptr_first_keeps_the_take_count_and_the_generator_use():
    """Only the order moves: at one take per step the loop is the same length and every step makes
    one categorical call over the same shape, so the generator ends in the same state."""
    def go(flag):
        gen = torch.Generator().manual_seed(3)
        res = ConfidenceSampler(SamplerConfig(steps=LY, temperature=0.8, max_take_per_step=1,
                                              ptr_first=flag)).sample(
            PtrModel(3, ptr_bias=-0.5), fixed_batch(6), generator=gen, trace=True)
        return res, gen.get_state()
    a, sa = go(False)
    b, sb = go(True)
    assert torch.equal(sa, sb) and a.steps_taken == b.steps_taken
    assert [r.taken for r in a.trace] == [r.taken for r in b.trace]


# ══ ptr_temperature ══════════════════════════════════════════════════════════════════════════════
def test_ptr_temperature_is_refused_where_it_has_no_meaning():
    with pytest.raises(SampleError, match="temperature > 0"):
        SamplerConfig(ptr_temperature=1.0)
    for bad in (0.0, -1.0):
        with pytest.raises(SampleError, match="ptr_temperature must be > 0"):
            SamplerConfig(temperature=0.7, ptr_temperature=bad)


def test_the_block_tempering_is_the_stated_distribution():
    from scmd.model.sample import _temper

    g = torch.Generator().manual_seed(0)
    lg = torch.randn(3, 5, N_IDS, generator=g) * 3 + 11.0       # an arbitrary offset
    lg[..., MASK_ID] = float("-inf")
    assert torch.equal(_temper(lg, 0.7, None, V_OUT), lg / 0.7)                # None: same bits
    same = torch.softmax(_temper(lg, 0.7, 0.7, V_OUT), -1)
    assert torch.allclose(same, torch.softmax(lg / 0.7, -1), atol=1e-6)        # T_ptr = T: same q
    p = torch.softmax(lg, -1)
    want = torch.cat([p[..., :V_OUT] ** (1 / 0.7), p[..., V_OUT:] ** (1 / 1.6)], -1)
    want = want / want.sum(-1, keepdim=True)
    assert torch.allclose(torch.softmax(_temper(lg, 0.7, 1.6, V_OUT), -1), want, atol=1e-5)
    # offset-invariant, which a raw-logit block division would not be
    assert torch.allclose(torch.softmax(_temper(lg + 40.0, 0.7, 1.6, V_OUT), -1), want, atol=1e-5)


def _ptr_share(**kw) -> float:
    n_ptr = n_real = 0
    for seed in range(4):
        gen = torch.Generator().manual_seed(seed)
        y = ConfidenceSampler(SamplerConfig(steps=8, temperature=0.8, **kw)).sample(
            PtrModel(seed, ptr_bias=-2.0), fixed_batch(16), generator=gen).y
        real = (y != PAD_ID) & (y != EOS_ID)
        n_ptr += int(((y >= V_OUT) & real).sum())
        n_real += int(real.sum())
    return n_ptr / n_real


def test_a_hotter_pointer_block_draws_more_pointers_and_a_colder_one_fewer():
    base = _ptr_share()
    assert _ptr_share(ptr_temperature=0.4) < base < _ptr_share(ptr_temperature=2.0)


def test_ptr_temperature_under_l1_never_commits_an_illegal_id():
    for seed in range(3):
        gen = torch.Generator().manual_seed(seed)
        res = ConfidenceSampler(SamplerConfig(steps=4, temperature=1.0, ptr_temperature=2.5)).sample(
            PtrModel(seed), fixed_batch(16), generator=gen, grammar=GRAMMAR)
        assert all(GRAMMAR.accepts(r) for r in res.y.tolist())


# ══ ptr_slots_min ════════════════════════════════════════════════════════════════════════════════
def _distinct(y) -> list[int]:
    return [len({x for x in r if x >= V_OUT}) for r in y.tolist()]


def test_ptr_slots_min_is_refused_where_no_row_could_meet_it():
    with pytest.raises(SampleError, match=">= 0"):
        SamplerConfig(ptr_slots_min=-1)
    with pytest.raises(SampleError, match="canvas"):
        ConfidenceSampler(SamplerConfig(ptr_slots_min=LY + 1)).sample(PtrModel(0), fixed_batch(2))
    with pytest.raises(SampleError, match="pointer axis"):
        ConfidenceSampler(SamplerConfig(ptr_slots_min=K_AXIS + 1)).sample(PtrModel(0), fixed_batch(2))


@pytest.mark.parametrize("grammar", [None, GRAMMAR], ids=["flat", "l1"])
@pytest.mark.parametrize("kw", [{"steps": 8, "temperature": 0.8},
                                {"steps": LY, "temperature": 0.8, "max_take_per_step": 1},
                                {"steps": 8, "temperature": 0.0}], ids=["parallel", "seq", "greedy"])
def test_ptr_slots_min_raises_the_distinct_pointer_count(grammar, kw):
    lo = hi = met_lo = met_hi = forced = 0
    for seed in range(4):
        m = PtrModel(seed, ptr_bias=-1.5)
        for k, acc in ((0, "lo"), (2, "hi")):
            gen = torch.Generator().manual_seed(seed)
            res = ConfidenceSampler(SamplerConfig(ptr_slots_min=k, **kw)).sample(
                m, fixed_batch(16), generator=gen, grammar=grammar)
            d = _distinct(res.y)
            if grammar is not None:
                assert all(GRAMMAR.accepts(r) for r in res.y.tolist())
            assert not any(V_OUT + N_REAL <= x for r in res.y.tolist() for x in r)
            if acc == "lo":
                lo += sum(d)
                met_lo += sum(x >= 2 for x in d)
                assert res.ptr_forced == 0
            else:
                hi += sum(d)
                met_hi += sum(x >= 2 for x in d)
                forced += res.ptr_forced
                assert res.ptr_slots_capped == 0
    assert forced > 0 and hi > lo and met_hi > met_lo


def test_a_row_with_fewer_slots_than_the_minimum_is_capped_not_refused():
    m = PtrModel(1, ptr_bias=0.0)
    m.base[:, V_OUT + 1:] = float("-inf")          # one real slot
    res = ConfidenceSampler(SamplerConfig(steps=8, temperature=0.8, ptr_slots_min=3)).sample(
        m, fixed_batch(5), generator=torch.Generator().manual_seed(0))
    assert res.ptr_slots_capped == 5
    assert max(_distinct(res.y)) <= 1


def test_ptr_slots_min_uses_the_generator_as_the_default_does_at_one_take_per_step():
    """The restriction lives inside the step's one categorical call (same shape), and at one take
    per step the loop length is unchanged — so the generator ends where the default leaves it."""
    def go(k):
        gen = torch.Generator().manual_seed(5)
        ConfidenceSampler(SamplerConfig(steps=LY, temperature=0.8, max_take_per_step=1,
                                        ptr_slots_min=k)).sample(
            PtrModel(5, ptr_bias=-1.5), fixed_batch(6), generator=gen)
        return gen.get_state()
    assert torch.equal(go(0), go(3))


def test_all_three_knobs_keep_early_exit_exact():
    """X-064's exactness argument (`SamplerConfig.early_exit`) survives the knobs: the same text up
    to the first `<eos>` and the same generator state, with and without the exit."""
    from scmd.tok.render import split_at_eos

    def exiting(seed: int) -> PtrModel:
        # `<eos>` at mid-canvas and `<pad>` the argmax right of it: R10 keeps the right half out of
        # the ranking, so every row is done (an `<eos>`, nothing masked left of it) before the end
        m = PtrModel(seed)
        m.base[LY // 2, EOS_ID] += 12.0
        m.base[LY // 2 + 1:, PAD_ID] += 12.0
        return m

    n_exit = n_forced = 0
    for seed in range(3):
        out = []
        for early in (False, True):
            gen = torch.Generator().manual_seed(seed)
            s = ConfidenceSampler(SamplerConfig(
                steps=LY, temperature=0.8, max_take_per_step=1, early_exit=early,
                ptr_first=True, ptr_temperature=1.4, ptr_slots_min=2))
            res = [s.sample(exiting(seed), fixed_batch(6), generator=gen, grammar=GRAMMAR)
                   for _ in range(2)]
            out.append(([[split_at_eos(r) for r in x.y.tolist()] for x in res], gen.get_state()))
            if early:
                n_exit += sum(x.early_exited for x in res)
                n_forced += sum(x.ptr_forced for x in res)
        assert out[0][0] == out[1][0] and torch.equal(out[0][1], out[1][1])
    assert n_exit > 0 and n_forced > 0
