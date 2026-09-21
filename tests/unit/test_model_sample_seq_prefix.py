"""Family E — the sequential-prefix schedule, pinned at the unit level.

The knob exists for the maintainer's superposition argument (2026-08-22,
`doc/ceiling-review-2026-08.md` §1.6): tokens committed in one step are drawn independently from
per-position marginals that mix the acceptable proofs, so a parallel glob decodes coherently with
probability ~`m^(1-k)`. The prefix serialises the opening commits; `seq_prefix_order` decides
WHICH token each sequential step commits. These tests pin the three properties the campaign
depends on, against a stub whose confidence gradient OPPOSES position — the one configuration
that separates the two orders (on a stub where confidence falls left-to-right the two are
indistinguishable, which is why the gradient here rises).
"""

from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from scmd.common.schemas import MASK_ID, PAD_ID  # noqa: E402
from scmd.model.sample import ConfidenceSampler, SamplerConfig  # noqa: E402

V, K, LY = 48, 4, 16
#: content length; positions past it are the pad tail.
PLEN = 8


class _StubConfig:
    def __init__(self) -> None:
        self.causal, self.ly, self.vocab_size, self.k_max = False, LY, V, K


class RightwardConfidence:
    """Gold at content positions with logits RISING left-to-right; `<pad>` past `PLEN`.

    Confidence order therefore commits rightmost-first — the mirror image of positional order —
    so `resolved_at` tells the two prefixes apart unambiguously.
    """

    def __init__(self) -> None:
        self.cfg = _StubConfig()

    def encode(self, *a, **k):
        return None

    def decode(self, enc, y, **k):
        b = int(y.shape[0])
        lg = torch.full((b, LY, V + K), -8.0)
        lg[..., MASK_ID] = float("-inf")
        for j in range(LY):
            if j < PLEN:
                lg[:, j, 9 + j] = 3.0 + 0.5 * j       # rising: rightmost is most confident
            else:
                lg[:, j, PAD_ID] = 20.0
        return lg


def _sample(steps: int = LY, **kw):
    cfg = SamplerConfig(steps=steps, temperature=0.0, schedule_domain="eligible", **kw)
    lt, lp = 4, 6
    g = torch.Generator().manual_seed(0)
    batch = {"target": torch.randint(8, V, (1, lt), generator=g),
             "target_mask": torch.ones(1, lt, dtype=torch.bool),
             "premise": torch.randint(8, V, (1, K, lp), generator=g),
             "premise_len": torch.full((1, K), lp),
             "premise_mask": torch.ones(1, K, dtype=torch.bool),
             "proof": torch.zeros(1, LY, dtype=torch.long)}
    return ConfidenceSampler(cfg).sample(RightwardConfidence(), batch)


def test_the_confidence_prefix_commits_the_most_confident_token_first():
    s = _sample(seq_prefix_frac=0.5)
    order = [int(j) for j in torch.argsort(s.resolved_at[0][:PLEN]) ]
    # step-1 commit is the rightmost content position — confidence order, as shipped.
    first = int((s.resolved_at[0] == 1).nonzero()[0])
    assert first == PLEN - 1, f"confidence prefix committed position {first}, wanted {PLEN - 1}"
    assert order  # decoded fully


def test_the_positional_prefix_commits_leftmost_first_against_the_confidence_gradient():
    s = _sample(seq_prefix_frac=0.5, seq_prefix_order="position")
    # the first ceil(0.5·8) = 4 sequential commits are positions 0,1,2,3 in that step order,
    # even though confidence points the other way.
    for step, pos in enumerate(range(4), start=1):
        got = [int(x) for x in (s.resolved_at[0] == step).nonzero().flatten().tolist()]
        assert got == [pos], f"step {step}: committed {got}, wanted [{pos}]"


def test_the_prefix_is_one_token_per_step_and_the_remainder_is_parallel():
    # 6 steps for 8 content tokens: the prefix's 4 single commits leave 4 tokens for 2 steps, so
    # the eligible quota MUST parallelise after the prefix — at the default 16 steps it stays 1
    # everywhere and the property is vacuous, which is a fact about the geometry worth this line.
    s = _sample(steps=6, seq_prefix_frac=0.5, seq_prefix_order="position")
    content = s.resolved_at[0][:PLEN]
    takes_per_step = {int(t): int((content == t).sum()) for t in content.unique().tolist()}
    prefix_steps = [t for t, n in sorted(takes_per_step.items()) if n == 1]
    assert len(prefix_steps) >= 4, f"expected >=4 single-commit steps, got {takes_per_step}"
    assert max(takes_per_step.values()) > 1, "the post-prefix phase never parallelised"


def test_frac_zero_is_bitwise_inert_whatever_the_order_says():
    a = _sample()
    b = _sample(seq_prefix_order="position")           # frac = 0.0: order must be unreachable
    assert torch.equal(a.y, b.y) and torch.equal(a.resolved_at, b.resolved_at)
