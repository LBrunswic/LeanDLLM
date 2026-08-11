"""M9's environment against `[S23]`'s two structural claims: parity, and a policy that cannot
escape the sampler's invariants.

WHY PARITY IS THE FIRST TEST AND NOT A FORMALITY
────────────────────────────────────────────────
`env_parity` compares a trajectory drawn through the policy hook (fixed `ConfidencePolicy`)
against one drawn with no hook, id-for-id — the DDPD fixed-planner identity
(`liu2025ddpd` Remark 3.2) as arithmetic. It pins the WIRING: that `PolicyObs` carries exactly
what the loop ranks on, at exactly the point it ranks. Every later figure about a trained policy
stands on this; a parity break after a sampler change is the mechanism working, and the fix is
the env, never the fixture (`plan/P12-rl/caveats.md` §4).

The adversarial-policy test is the other half: the seam's safety argument is that a policy
re-orders WITHIN the shipped ranking's support, so R10, the absorbing property and termination
hold whatever it returns. A guard that has never been seen to hold against an adversary is a
guard nobody knows is wired — so the adversary here is the exact cascade stub R10's own test
uses, driven by a policy that wants every position at once.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

from scmd.common.schemas import MASK_ID, PAD_ID  # noqa: E402
from scmd.model.sample import ConfidenceSampler, SampleError, SamplerConfig  # noqa: E402
from scmd.model.scmd import Scmd, ScmdConfig  # noqa: E402
from scmd.rl.env import DenoiseEnv, env_parity  # noqa: E402
from scmd.rl.policy import N_FEATURES, CnnPolicy, ConfidencePolicy  # noqa: E402

V, K, LT, LP, LY = 48, 4, 8, 6, 16
PLEN = 10

REPO = Path(__file__).resolve().parent.parent.parent


def cfg(**kw) -> ScmdConfig:
    base = {"vocab_size": V, "d": 16, "h": 2, "n_enc": 1, "n_dec": 1, "lt": LT, "ly": LY,
            "lp": LP, "k_max": K, "init_seed": 0}
    base.update(kw)
    return ScmdConfig(**base)


def make_batch(proof: torch.Tensor, *, seed: int = 0) -> dict:
    g = torch.Generator().manual_seed(seed)
    b = int(proof.shape[0])
    return {"target": torch.randint(8, V, (b, LT), generator=g),
            "target_mask": torch.ones(b, LT, dtype=torch.bool),
            "premise": torch.randint(8, V, (b, K, LP), generator=g),
            "premise_len": torch.full((b, K), LP),
            "premise_mask": torch.ones(b, K, dtype=torch.bool),
            "proof": proof}


GOLD = torch.tensor([[9 + i for i in range(PLEN)] + [PAD_ID] * (LY - PLEN)])


class _StubConfig:
    def __init__(self, causal: bool = False) -> None:
        self.causal, self.ly, self.vocab_size, self.k_max = causal, LY, V, K


class _Stub:
    def __init__(self, *, causal: bool = False) -> None:
        self.cfg = _StubConfig(causal)

    def encode(self, *a, **k):
        return None


class PadCascade(_Stub):
    """R10's own adversary, verbatim from `test_model_sample.py`: over-confident on `<pad>` next
    to a resolved `<pad>`, gold elsewhere — the stub whose cascade a broken guard lets loose."""

    def decode(self, enc, y, **k):
        b = int(y.shape[0])
        lg = torch.full((b, LY, V + K), -8.0)
        lg[..., MASK_ID] = float("-inf")
        for i in range(b):
            for j in range(LY):
                left = int(y[i, j - 1]) if j > 0 else None
                right = int(y[i, j + 1]) if j + 1 < LY else PAD_ID
                if j >= PLEN or left == PAD_ID or right == PAD_ID:
                    lg[i, j, PAD_ID] = 20.0
                else:
                    lg[i, j, int(GOLD[0, j])] = 3.0
        return lg


class TakeEverything:
    """The adversarial policy: wants every position, immediately, forever."""

    def rank(self, obs) -> torch.Tensor:
        return torch.full(obs.rank.shape, 1e9)


# ── parity: the fixed planner IS the shipped sampler ─────────────────────────────────────────────
@pytest.mark.parametrize("domain", ["block", "eligible"])
def test_the_fixed_policy_reproduces_the_shipped_sampler_id_for_id(domain):
    """`[S23].env_parity_frac_min = 1.0`'s shape, on the cascade stub at T = 0 — both schedule
    domains, because the quota arithmetic differs between them and the hook sits beside it."""
    batch = make_batch(GOLD)
    frac = env_parity(PadCascade(), batch, SamplerConfig(steps=LY, schedule_domain=domain))
    assert frac == 1.0


@pytest.mark.parametrize("domain", ["block", "eligible"])
def test_parity_holds_on_a_real_model_at_temperature(domain):
    """The stub never tempers; a real (tiny, seed-0) model at T = 0.7 exercises the draw path,
    where an unshared generator would make 'parity' compare two different trajectories and pass
    on luck. Seeded identically on both sides by `env_parity` itself."""
    m = Scmd(cfg())
    batch = make_batch(torch.stack([GOLD[0], GOLD[0]]), seed=3)
    frac = env_parity(m, batch,
                      SamplerConfig(steps=8, temperature=0.7, schedule_domain=domain), seed=11)
    assert frac == 1.0


# ── the seam's safety argument, held against an adversary ────────────────────────────────────────
def test_a_policy_cannot_widen_the_take_past_the_shipped_support():
    """`TakeEverything` outranks everything everywhere — and R10 still recovers the proof exactly,
    because the hook applies policy scores only where the shipped ranking is finite. If this test
    ever fails, the policy seam has become a second way to re-open GAP-M3-004."""
    batch = make_batch(GOLD)
    out = ConfidenceSampler(SamplerConfig(steps=LY), policy=TakeEverything()).sample(
        PadCascade(), batch)
    assert torch.equal(out.y, GOLD), f"cascade escaped through the policy seam: {out.y.tolist()}"


def test_a_policy_beside_conf_threshold_is_refused():
    """The threshold compares the ranking key to a probability bar; a policy's scores are not
    probabilities, so the combination is a silent no-op or a silent take-all — refused at
    construction, where the mistake is a stack trace instead of a run."""
    with pytest.raises(SampleError, match="conf_threshold"):
        ConfidenceSampler(SamplerConfig(conf_threshold=0.9), policy=ConfidencePolicy())


# ── rollouts: what the buffer keeps, and what it refuses to keep ─────────────────────────────────
def test_rollout_buffers_store_the_feature_summary_and_never_the_logits():
    """`caveats.md` §5 as an assertion: the stored observable is `(B, N_FEATURES, Ly)` — tens of
    channels — not the `(B, Ly, V+K)` logits. The S2 infotree lesson, held by shape."""
    env = DenoiseEnv(SamplerConfig(steps=LY))
    rollouts = env.rollout(PadCascade(), make_batch(GOLD), CnnPolicy(),
                           policy_generator=torch.Generator().manual_seed(0))
    buf = rollouts[0].buffer
    assert buf is not None and buf.n_steps >= 1
    for step in buf.steps:
        assert step.features.shape[1] == N_FEATURES
        assert step.features.shape[1] < V + K, "the buffer is retaining vocabulary-width tensors"


def test_rollout_orders_partition_the_policys_own_takes():
    """Each step's realised order lists every position the policy took at that step, once, inside
    that step's support — and never a position the post-loop fill resolved (those share the final
    step's `resolved_at` index and were `-inf` at every ranking, so they were never an action)."""
    env = DenoiseEnv(SamplerConfig(steps=LY))
    r = env.rollout(PadCascade(), make_batch(GOLD), CnnPolicy(),
                    policy_generator=torch.Generator().manual_seed(1))[0]
    seen: set[int] = set()
    for step in r.buffer.steps:
        idx = step.order[0].tolist()
        assert len(idx) == len(set(idx))
        assert not (set(idx) & seen), "a position was 'taken' at two different steps"
        assert all(bool(step.support[0, i]) for i in idx), "an order names an unsupported position"
        seen |= set(idx)
    resolved = set((r.sampled.resolved_at[0] > 0).nonzero(as_tuple=True)[0].tolist())
    assert seen <= resolved


def test_remask_reopens_positions_and_the_next_segment_stays_absorbing():
    """The remask action lives at the segment boundary (the `repair.py` composition): re-opened
    positions come back `<mask>`, the next segment resolves them, and every position NOT re-opened
    keeps its token bitwise — the absorbing property re-established across the boundary."""
    env = DenoiseEnv(SamplerConfig(steps=LY))
    first = ConfidenceSampler(env.cfg).sample(PadCascade(), make_batch(GOLD))
    reopen = torch.zeros_like(first.y, dtype=torch.bool)
    reopen[0, 2:5] = True
    y_init = env.remask(first.y, reopen)
    assert (y_init[reopen] == MASK_ID).all()
    second = ConfidenceSampler(env.cfg).sample(PadCascade(), make_batch(GOLD), y_init=y_init)
    assert torch.equal(second.y[~reopen], first.y[~reopen])
    assert (second.y != MASK_ID).all()


# ── the module boundary ──────────────────────────────────────────────────────────────────────────
def test_scmd_rl_never_imports_scmd_lean():
    """M9's reward arrives through an injected callable; importing M1 would let a policy module
    spawn Lean, which is the boundary `scmd/lean/`'s contract reserves to itself. AST over every
    file, so an import hidden inside a function body is caught too."""
    offenders = []
    for path in sorted((REPO / "scmd" / "rl").glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            if any(n == "scmd.lean" or n.startswith("scmd.lean.") for n in names):
                offenders.append(f"{path.name}:{node.lineno}")
    assert not offenders, f"scmd/rl imports scmd.lean at: {offenders}"
