"""R10's `<pad>` rule at `temperature > 0` — the configuration R4 actually runs in.

WHY THIS FILE EXISTS BESIDE `test_model_sample.py`
──────────────────────────────────────────────────
Every trajectory test in `test_model_sample.py` runs at `SamplerConfig`'s default
`temperature = 0.0`, and so does `[S10]`'s `overfit_batch` gate. Nothing in the suite drives
`ConfidenceSampler` through a REVERSE TRAJECTORY at a temperature above zero — which is the only
setting §9's campaign uses, because `EvalProtocol.__post_init__` refuses `n > 1` at temperature 0
and `PROBE`/`FULL` both carry `temperature = 0.7`.

R10 behaves differently in the two regimes, and the difference is not a matter of degree.
`sample.py`'s own module docstring states the rule as

    "a masked position whose **argmax** is `<pad>` does not compete in the ranking"

and at `temperature = 0` the code implements exactly that, because `pred` IS the argmax there. Above
zero `pred` is a DRAW, so the exclusion keys off what a position happened to sample. A position the
model is 99.9% sure is `<pad>` is excluded on the draws that return `<pad>` and RANKABLE on the rare
draws that do not — and since every other tail position is excluded, those rare draws are the only
rankable positions left and win the ranking slots. The process is absorbing, so nothing revises them.

The stub below is the same shape as `test_model_sample.py`'s `PadCascade` argument run in the other
direction: a model that knows the proof AND knows where it ends. If the sampler returns anything
other than that proof, the sampler did it — there is no model error available to blame.
"""

from __future__ import annotations

import math

import pytest

torch = pytest.importorskip("torch")

from scmd.common.schemas import PAD_ID  # noqa: E402
from scmd.model.sample import ConfidenceSampler, SamplerConfig  # noqa: E402

V, K, LT, LP = 64, 4, 8, 6
#: big enough that `L_tail * steps` is a real number of Bernoulli draws, small enough to be fast.
LY = 96
PLEN = 6
#: The MEAN P(`<pad>`) the pilot checkpoint reads at masked tail positions **[m]** — 0.987385 over
#: 18,116 positions, `tools/measure/pad_confidence.py`, run `s16-scmd-lr3e4`. The MEDIAN there is
#: 0.999445 and the argmax is `<pad>` at 1.0000 of them; the mean is lower because a few positions
#: near the proof's end are genuinely uncertain, and the mean is the right summary here because
#: `E[leaks]` is a sum of Bernoullis, one per tail position per step. Using the median would build
#: a stub more confident than the model and hide the defect behind an optimistic constant.
P_PAD = 0.987385

GOLD = torch.tensor([[9 + i for i in range(PLEN)] + [PAD_ID] * (LY - PLEN)])


class _Cfg:
    def __init__(self) -> None:
        self.causal, self.ly, self.vocab_size, self.k_max = False, LY, V, K


class KnowsTheAnswerAndTheLength:
    """Gold at `[0, PLEN)`, `<pad>` at `P_PAD` after, remainder on four plausible competitors.

    The competitors matter: a distribution that spread its non-`<pad>` mass over the whole vocabulary
    would be tempered into nothing and the leak would not be reachable. A real LM concentrates the
    remainder on a few tokens, and that is what makes the tail leak at all.
    """

    def __init__(self) -> None:
        self.cfg = _Cfg()

    def encode(self, *a, **k):
        return None

    def decode(self, enc, y, **k):
        b, ly = y.shape
        logits = torch.full((b, ly, V + K), -30.0)
        for i in range(ly):
            if i < PLEN:
                logits[:, i, 9 + i] = 10.0
            else:
                logits[:, i, PAD_ID] = math.log(P_PAD)
                for j in range(4):
                    logits[:, i, 20 + j] = math.log((1.0 - P_PAD) / 4)
        return logits


def _batch(b: int = 1) -> dict:
    g = torch.Generator().manual_seed(0)
    return {"target": torch.randint(8, V, (b, LT), generator=g),
            "target_mask": torch.ones(b, LT, dtype=torch.bool),
            "premise": torch.randint(8, V, (b, K, LP), generator=g),
            "premise_len": torch.full((b, K), LP),
            "premise_mask": torch.ones(b, K, dtype=torch.bool),
            "proof": torch.zeros(b, LY, dtype=torch.long)}


def _draw(temperature: float, seed: int) -> torch.Tensor:
    s = ConfidenceSampler(SamplerConfig(steps=32, temperature=temperature))
    return s.sample(KnowsTheAnswerAndTheLength(), _batch(),
                    generator=torch.Generator().manual_seed(seed)).y[0]


def _junk_after_the_proof(y: torch.Tensor) -> int:
    return int((y[PLEN:] != PAD_ID).sum())


def test_a_model_that_knows_the_length_terminates_under_greedy_decoding():
    """The control. At `temperature = 0` the shipped sampler is correct, which is why the defect
    below has never been seen by a test: this is the only regime the suite exercises."""
    for seed in range(4):
        y = _draw(0.0, seed)
        assert torch.equal(y, GOLD[0]), f"greedy seed {seed} did not reproduce the proof"
        assert _junk_after_the_proof(y) == 0


def test_a_model_that_knows_the_length_terminates_at_the_campaign_temperature():
    """§9 draws every candidate at `temperature = 0.7`. The model here is certain about `<pad>` at
    every tail position — more certain than the pilot checkpoint measured — and the proof it emits
    must still end where the model says it ends."""
    for seed in range(4):
        y = _draw(0.7, seed)
        assert _junk_after_the_proof(y) == 0, (
            f"T=0.7 seed {seed}: {_junk_after_the_proof(y)} tokens committed past the proof")


def test_no_token_is_committed_against_the_models_own_pad_argmax():
    """Independent of `pred_len`, and the property a fix should be checked against.

    `pred_len` is the last non-`<pad>` position, so one stray token makes a 6-token proof read as
    90 tokens long — a length assertion cannot distinguish "committed three stray tokens" from
    "generated 90 tokens of content". This asserts the mechanism instead."""
    model = KnowsTheAnswerAndTheLength()
    for seed in range(4):
        y = _draw(0.7, seed)
        # every tail position's argmax is `<pad>` by construction, so any non-`<pad>` token
        # sitting past the proof was committed against the model's own prediction.
        with torch.no_grad():
            argmax = model.decode(None, y.unsqueeze(0)).argmax(dim=-1)[0]
        against = int(((y != PAD_ID) & (argmax == PAD_ID)).sum())
        assert against == 0, f"seed {seed}: {against} tokens committed against a `<pad>` argmax"


# ══ the other arm ════════════════════════════════════════════════════════════════════════════════
# R4 is a COMPARISON, so a rule on one arm and not the other is a defect in the gate rather than in
# either sampler. The diffusion arm's exposure is 32x the AR arm's — 32 denoising steps give every
# position 32 chances to leak where a left-to-right pass gives it one — and "32x less exposed" was
# read as "unaffected" until it was written down. It biases R4 AGAINST the arm that has to win.
class _CausalCfg(_Cfg):
    def __init__(self) -> None:
        super().__init__()
        self.causal = True


class KnowsTheAnswerAndTheLengthCausal(KnowsTheAnswerAndTheLength):
    """The same model on the `causal=True` arm. `ArSampler` reads `logits[:, i, :]` to choose token
    `i`, which is the alignment the stub already has, so the two arms see the identical beliefs."""

    def __init__(self) -> None:
        super().__init__()
        self.cfg = _CausalCfg()


def _ar_draw(temperature: float, seed: int, *, honour: bool = True) -> torch.Tensor:
    from scmd.model.sample import ArSampler

    s = ArSampler(temperature=temperature, honour_pad_argmax=honour)
    return s.sample(KnowsTheAnswerAndTheLengthCausal(), _batch(),
                    generator=torch.Generator().manual_seed(seed)).y[0]


def test_the_ar_baseline_holds_the_same_pad_invariant_as_the_diffusion_arm():
    """THE SYMMETRY, asserted over both samplers at once rather than twice in separate files.

    `ConfidenceSampler` gained `against_argmax == 0` when GAP-M3-004 landed. This arm had no
    counterpart, and R4's headline is a comparison BETWEEN them: whichever way the rule goes, it has
    to go the same way on both, or the gate measures the rule instead of the models."""
    for seed in range(4):
        for y, who in ((_draw(0.7, seed), "diffusion"), (_ar_draw(0.7, seed), "ar")):
            against = int(((y != PAD_ID) & _tail_argmax_is_pad(y)).sum())
            assert against == 0, f"{who} seed {seed}: {against} tokens against a `<pad>` argmax"


def _tail_argmax_is_pad(y: torch.Tensor) -> torch.Tensor:
    with torch.no_grad():
        return KnowsTheAnswerAndTheLength().decode(None, y.unsqueeze(0)).argmax(dim=-1)[0] == PAD_ID


def test_the_ar_arm_leaks_without_the_rule_which_is_why_it_needs_one():
    """Not a test of the fix — a measurement of what it is worth, in the file that fixes it.

    A rule whose absence changes nothing is a rule nobody needs, and this stub is MORE certain about
    `<pad>` than the pilot checkpoint measured. Turning it off must put junk past the proof, or the
    32x-exposure argument above is arithmetic about a leak that does not occur."""
    leaked = sum(_junk_after_the_proof(_ar_draw(0.7, s, honour=False)) for s in range(8))
    assert leaked > 0, ("the AR arm emitted no token past the proof in 8 draws with the rule OFF; "
                        "either `_categorical` stopped sampling or the stub stopped being tempted")
    for seed in range(8):
        assert _junk_after_the_proof(_ar_draw(0.7, seed)) == 0, f"seed {seed} leaked with it ON"


def test_the_rule_is_bitwise_inert_under_greedy_decoding():
    """`[S10]`'s overfit gate, every trajectory test in `test_model_sample.py` and S11's bitwise
    resume all run at `temperature = 0`, where the draw IS the argmax. A fix that moved any of them
    would be a fix that changed the committed numbers, and the flip has to be provably free."""
    for seed in range(4):
        assert torch.equal(_ar_draw(0.0, seed), _ar_draw(0.0, seed, honour=False))
        assert torch.equal(_ar_draw(0.0, seed), GOLD[0]), "greedy AR did not reproduce the proof"


def test_the_campaign_temperature_is_the_one_this_file_pins():
    """If §9's protocols stop drawing at 0.7 this file is measuring the wrong regime, and a stale
    temperature here would make the two checks above cover a path nobody runs.."""
    from scmd.eval.harness import FULL, PROBE

    assert PROBE.temperature == 0.7 and FULL.temperature == 0.7
    assert SamplerConfig().temperature == 0.0, (
        "the sampler's default is greedy, so every test that does not pass a temperature "
        "exercises the one regime in which R10 is correct")


# ── GAP-M3-005: the OTHER direction — a drawn `<pad>` committed at a content-argmax position ─────
#: Strong-but-losing `<pad>` at content positions: gold stays the argmax, so R10 (which keys on the
#: argmax) never blocks these positions, and above `temperature = 0` the DRAW can return `<pad>`
#: and be committed as-is (`commit = where(rankable, pred, greedy)` takes `pred` on rankable rows).
#: 0.40 is deliberately harsher than the pilot checkpoint's content positions so the leak is
#: reachable in a handful of seeds; the direction, not the rate, is what these tests pin. Measured
#: on the real checkpoint at T = 0.7: 18 such commits over 32 candidates (0.56/candidate), each a
#: token `render_proof` silently DELETES from the emitted source.
P_DOUBT = 0.40


class KnowsTheAnswerButDoubtsIt(KnowsTheAnswerAndTheLength):
    """Gold argmax at `[0, PLEN)` with `<pad>` as a 0.40 runner-up; solid `<pad>` tail after."""

    def decode(self, enc, y, **k):
        b, ly = y.shape
        logits = torch.full((b, ly, V + K), -30.0)
        for i in range(ly):
            if i < PLEN:
                logits[:, i, 9 + i] = math.log(1.0 - P_DOUBT)
                logits[:, i, PAD_ID] = math.log(P_DOUBT)
            else:
                logits[:, i, PAD_ID] = math.log(P_PAD)
                for j in range(4):
                    logits[:, i, 20 + j] = math.log((1.0 - P_PAD) / 4)
        return logits


class KnowsTheAnswerButDoubtsItCausal(KnowsTheAnswerButDoubtsIt):
    def __init__(self) -> None:
        super().__init__()
        self.cfg = _CausalCfg()


def _pad_deletions(y: torch.Tensor) -> int:
    """Committed `<pad>` inside the proof body — each one a silently render-deleted token."""
    return int((y[:PLEN] == PAD_ID).sum())


@pytest.mark.xfail(strict=True,
                   reason="GAP-M3-005: a rankable position commits the DRAW, and a drawn <pad> at "
                          "a content-argmax position is committed, absorbed, and render-deleted")
def test_no_drawn_pad_is_committed_where_the_diffusion_models_own_argmax_is_content():
    """The dual of R10's `against_argmax == 0`, and it does not hold yet.

    GAP-M3-004 closed one direction: no CONTENT token where the argmax is `<pad>`. This is the
    other: no `<pad>` token where the argmax is CONTENT. `take` guarantees only `greedy != pad`;
    it says nothing about `pred`, so the drawn `<pad>` is committed, absorbing (nothing revises
    it), and deleted by `render_proof` — invisible in the emitted source, visible only as a
    missing token. Fixing it (commit `greedy` when the draw returns `<pad>` at a content-argmax
    position, or re-mask) flips this test red-to-green and must close GAP-M3-005 on the S17
    ledger in the same commit. Any rule change is a matched-pair protocol change: both arms or
    neither, never between paired runs.
    """
    for seed in range(6):
        s = ConfidenceSampler(SamplerConfig(steps=32, temperature=0.7))
        y = s.sample(KnowsTheAnswerButDoubtsIt(), _batch(),
                     generator=torch.Generator().manual_seed(seed)).y[0]
        assert _pad_deletions(y) == 0, \
            f"seed {seed}: {_pad_deletions(y)} drawn <pad> committed inside the proof body"


@pytest.mark.xfail(strict=True,
                   reason="GAP-M3-005: ArSampler keeps the drawn token wherever greedy != pad, so "
                          "a drawn <pad> at a content-argmax position is committed terminally")
def test_no_drawn_pad_is_committed_where_the_ar_models_own_argmax_is_content():
    """Same invariant, other arm — `honour_pad_argmax` guards only the argmax==pad direction."""
    from scmd.model.sample import ArSampler

    for seed in range(6):
        s = ArSampler(temperature=0.7, honour_pad_argmax=True)
        y = s.sample(KnowsTheAnswerButDoubtsItCausal(), _batch(),
                     generator=torch.Generator().manual_seed(seed)).y[0]
        assert _pad_deletions(y) == 0, \
            f"seed {seed}: {_pad_deletions(y)} drawn <pad> committed inside the proof body"
