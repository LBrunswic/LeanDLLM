"""Path B's two new knobs are INERT at their defaults, pinned against the code before they existed.

WHY A GOLDEN, AND NOT TWO CONSTRUCTIONS COMPARED
────────────────────────────────────────────────
`MdlmObjective(p_block=…)` (X-071) and `ArSampler(early_exit=…, compact=…)` (X-074's instrument)
each claim "default = today's behaviour bit for bit, and nothing drawn from any RNG". Comparing an
object built with the defaults against one built with the defaults spelled out compares the new code
with itself. So the reference is `tests/fixtures/flat_inert_golden.json`, captured by `capture()`
from the code at `exp/tree-train` C0 (`2fbbc67`, node1) — before either knob existed — by running
this file as a script against an export of that commit:

    git archive 2fbbc67 scmd | tar -x -C /tmp/c0
    PYTHONPATH=/tmp/c0 python tests/unit/test_flat_inert.py --write

It is never regenerated: a change that moves it moves every shipped corruption or every AR draw.

WHAT IS EXACT
─────────────
Both models are deterministic STUBS whose logits are table lookups plus one add (no BLAS), and the
noise comes from a seeded CPU generator, so the corruption tensors, the generator state after each
call, and the AR draw's ids are exact on any host. The loss is one fp32 `cross_entropy` reduction:
asserted exactly when the torch build is the golden's (node1's), to 1e-6 relative otherwise.

`unit` tier: CPU, tiny stubs, no `$data_root`.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import pytest

torch = pytest.importorskip("torch")

from scmd.common.schemas import EOS_ID, MASK_ID, PAD_ID  # noqa: E402

GOLDEN = Path(__file__).resolve().parent.parent / "fixtures" / "flat_inert_golden.json"
V, K, LY, LT = 40, 4, 24, 6
LENGTHS = (5, 11, LY, 17, 1, 9)


def _sha(*ts: Any) -> str:
    h = hashlib.sha256()
    for t in ts:
        t = t.detach().cpu().contiguous()
        h.update(str((tuple(t.shape), str(t.dtype))).encode())
        h.update(t.numpy().tobytes())
    return h.hexdigest()


class DiffStub:
    """A bidirectional stub whose logits depend on the canvas: a position bias plus the id at the
    position itself (so a `<mask>` and a real id read differently)."""

    class cfg:  # noqa: D106
        causal, ly, vocab_size, k_max = False, LY, V, K

    def __init__(self) -> None:
        g = torch.Generator().manual_seed(11)
        self.base = torch.randn(LY, V + K, generator=g)
        self.trans = torch.randn(V + K, V + K, generator=g) * 0.5
        self.base[:, MASK_ID] = float("-inf")

    def encode(self, *a, **k):
        return None

    def decode(self, enc, y, **k):
        return self.base[: y.shape[1]].unsqueeze(0) + self.trans[y]


class ArStub:
    """A causal stub: position `i` reads `y_in[:, i]` (the previous id) and a position bias that
    makes `<eos>` likelier to the right, so rows end at different lengths."""

    class cfg:  # noqa: D106
        causal, ly, vocab_size, k_max = True, LY, V, K

    def __init__(self, seed: int = 3) -> None:
        g = torch.Generator().manual_seed(100 + seed)
        self.base = torch.randn(LY, V + K, generator=g) * 1.5
        self.base[:, EOS_ID] += torch.linspace(-3.0, 6.0, LY)
        self.base[:, MASK_ID] = float("-inf")
        self.trans = torch.randn(V + K, V + K, generator=g)
        self.calls = 0

    def encode(self, *a, **k):
        return None

    def decode(self, enc, y, **k):
        self.calls += int(y.shape[0])
        return self.base[: y.shape[1]].unsqueeze(0) + self.trans[y]


def padded_batch(seed: int = 0) -> dict:
    g = torch.Generator().manual_seed(seed)
    b = len(LENGTHS)
    proof = torch.full((b, LY), PAD_ID, dtype=torch.long)
    mask = torch.zeros(b, LY, dtype=torch.bool)
    spans = []
    for i, n in enumerate(LENGTHS):
        proof[i, :n] = torch.randint(8, V, (n,), generator=g)
        if n > 2:
            proof[i, 1] = V + int(torch.randint(0, K, (1,), generator=g))
        mask[i, :n] = True
        spans.append([(a, min(a + 4, n)) for a in range(0, n, 5)] if i % 2 == 0 else [])
    return {"target": torch.randint(8, V, (b, LT), generator=g),
            "target_mask": torch.ones(b, LT, dtype=torch.bool),
            "premise": torch.randint(8, V, (b, K, 3), generator=g),
            "premise_len": torch.full((b, K), 3), "premise_mask": torch.ones(b, K, dtype=torch.bool),
            "proof": proof, "proof_mask": mask, "spans": spans}


#: The objectives pinned: §6's default, the v5e eos arm (`configs/pilot40m-v5e.toml`'s
#: `eos_terminator = true, pad_weight = 0.1`), and a `p_tac` row so the span path is covered too.
OBJECTIVES: dict[str, dict[str, Any]] = {
    "default": {"p_tac": 0.0, "seed": 5},
    "v5e_eos": {"p_tac": 0.0, "seed": 5, "eos_terminator": True, "pad_weight": 0.1},
    "p_tac": {"p_tac": 0.5, "seed": 7},
}
#: The AR draws pinned: greedy, and at temperature with a shared generator over two batches.
AR_DRAWS: dict[str, dict[str, Any]] = {
    "greedy": {"temperature": 0.0},
    "t08": {"temperature": 0.8},
    "t08_topk": {"temperature": 0.8, "top_k": 5},
}


def capture(obj_extra: dict[str, Any] | None = None,
            ar_extra: dict[str, Any] | None = None) -> dict[str, Any]:
    """Everything pinned, from whatever `scmd` is importable. `*_extra` adds keyword arguments, so
    the test can pass the new knobs at their defaults explicitly."""
    from scmd.model.objective import MdlmObjective
    from scmd.model.sample import ArSampler

    out: dict[str, Any] = {"torch": torch.__version__, "mdlm": {}, "ar": {}}
    m, batch = DiffStub(), padded_batch()
    for name, kw in OBJECTIVES.items():
        obj = MdlmObjective(**kw, **(obj_extra or {}))
        rec = {}
        for step in range(2):
            c = obj.draw(batch)
            terms = obj.terms(m, batch, corruption=c)
            rec[f"step{step}"] = {
                "corruption_sha": _sha(c.y_noisy, c.masked, c.t, c.tactic),
                "generator_sha": _sha(obj.generator.get_state()),
                "loss_sum": float(terms.loss_sum).hex(), "denom": float(terms.denom).hex(),
                "n_masked": terms.n_masked}
        out["mdlm"][name] = rec
    for name, kw in AR_DRAWS.items():
        s = ArSampler(eos_id=EOS_ID, **kw, **(ar_extra or {}))
        gen = torch.Generator().manual_seed(17)
        rec = {}
        for j in range(2):
            r = s.sample(ArStub(), padded_batch(j), generator=gen)
            rec[f"batch{j}"] = {
                "y_sha": _sha(r.y), "generator_sha": _sha(gen.get_state()),
                "argmax_pad_sha": _sha(r.argmax_was_pad), "steps_taken": r.steps_taken,
                "counters": [r.against_argmax, r.pad_against_argmax, r.content_takes, r.pad_takes,
                             r.decoded_rows, int(r.early_exited), r.burned_steps]}
        out["ar"][name] = rec
    return out


@pytest.fixture(scope="module")
def golden() -> dict[str, Any]:
    return json.loads(GOLDEN.read_text(encoding="utf-8"))


def _assert_matches(got: dict[str, Any], want: dict[str, Any]) -> None:
    same_build = got["torch"] == want["torch"]
    for name, steps in want["mdlm"].items():
        for step, w in steps.items():
            g = got["mdlm"][name][step]
            assert g["corruption_sha"] == w["corruption_sha"], f"{name}/{step}: the corruption moved"
            assert g["generator_sha"] == w["generator_sha"], f"{name}/{step}: the generator moved"
            assert g["n_masked"] == w["n_masked"] and g["denom"] == w["denom"], f"{name}/{step}"
            gl, wl = float.fromhex(g["loss_sum"]), float.fromhex(w["loss_sum"])
            if same_build:
                assert gl == wl, f"{name}/{step}: loss {gl!r} against the golden {wl!r}"
            else:
                assert abs(gl - wl) <= 1e-6 * abs(wl), f"{name}/{step}: {gl} vs {wl}"
    assert got["ar"] == want["ar"], "an AR draw, its generator or its counters moved"


def test_the_shipped_objective_and_ar_sampler_are_what_they_were_before_the_knobs(golden):
    _assert_matches(capture(), golden)


def test_the_block_knobs_spelled_out_at_their_defaults_are_the_same_objective(golden):
    """`p_block = 0` draws nothing and returns `corrupt`'s object. (The AR sampler's knobs spelled
    out are pinned in `test_model_sample_ar_early_exit.py` against the same golden.)"""
    from scmd.model.noise import BLOCK_LEN

    got = capture(obj_extra={"p_block": 0.0, "block_len": BLOCK_LEN, "block_unit": "fixed"})
    _assert_matches(got, golden)


def test_a_zero_p_block_corruption_carries_no_block_fields():
    from scmd.model.objective import MdlmObjective

    c = MdlmObjective(p_tac=0.0, seed=1, p_block=0.0).draw(padded_batch())
    assert c.block is None and c.row_scale is None and c.n_block_fallback == 0


if __name__ == "__main__":
    if "--write" not in sys.argv:
        sys.exit("usage: PYTHONPATH=<export of C0> python tests/unit/test_flat_inert.py --write")
    GOLDEN.write_text(json.dumps(capture(), indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {GOLDEN}")
