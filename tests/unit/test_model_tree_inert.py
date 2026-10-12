"""The code-tree fields default to TODAY'S v5e models bit for bit, pinned against the pre-tree tip.

WHY THIS FILE, AND WHY A GOLDEN
───────────────────────────────
`doc/tree-train/workload-2026-10-12.md` §5 (row "model") puts the tree decoder into `scmd.model.scmd`
behind six `ScmdConfig` fields (`tree`, `n_cons`, `n_slots`, `ln`, `tree_pe`, `anc_bias`) and gates
the merge on the v5e tiers being UNCHANGED with `tree` off. `tests/unit/test_model_v5e_defaults.py`
pins the pre-v5e tiers only — its golden predates `micro_v5e`/`pilot_v5e` and is never regenerated —
so the v5e path the tree is built on had no golden of its own. This one is captured by
`_write_golden` from `exp/tree-train` at C0 (`2fbbc67`, node1, torch 2.10.0+cu128) in a commit that
touches no model code, BEFORE any tree field exists, and is never regenerated: comparing the edited
code with itself would pass whatever it did.

WHAT IS PINNED
──────────────
`micro_v5e`, built on one thread (a fixed reduction order for the R9 solve):

  * `keys` (every `state_dict` name, shape, dtype) and `n_params` — exact on any host;
  * `rng_params_sha256` — every tensor but the two R9 writes; one seeded generator in sorted-name
    order, so exact on any host and the first thing an added parameter would move;
  * `params_sha256`, `logits_sha256`, `loss_sha256`, `sample_sha256` — the calibrated parameters,
    a float32 decode over a seeded v5e batch (pointers, core-free vocabulary, `<mask>`, padded
    slots), `MdlmObjective(p_tac=0).terms(...).loss_sum`, and a temperature-1 `ConfidenceSampler`
    draw. Exact when the torch build is the golden's (BLAS reduction order), compared through
    projections / values at `1e-5` otherwise;
  * `rng_after_sha256` — the GLOBAL torch RNG state after all of the above, from a fixed
    `manual_seed`. It is NOT the state `manual_seed` leaves: every `nn.Linear`/`nn.Embedding`
    constructor runs torch's default init off the global generator before `_init_parameters`
    overwrites it (measured at capture: both tiers' hashes differ from the fresh-seed state
    `7f2c6d9e…`). That is what makes it the right pin for "new modules exist only when enabled" —
    one extra module built with `tree` off moves it even if every number above survived.

`pilot_v5e`, also built on one thread (`pilot_fingerprint` says why): `keys`, `n_params`,
`rng_params_sha256` and the R9 record (the calibrated hash is left out: a pilot solve on one thread
is ~1 min, and `rng_params_sha256` plus the R9 record already pin both the draw and the solve's
outcome).

Both are `cpu`-tier: a `micro_v5e` construction is 12.2 s on one thread **[m]** node1 2026-10-12,
which is a bug in a `unit` test by `conftest.TIER_BUDGET_S`'s rule.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

torch = pytest.importorskip("torch")

from scmd.common.schemas import MASK_ID, N_SPECIAL  # noqa: E402
from scmd.model.encoder import ROLE_FIRST_KIND, ROLE_PAD  # noqa: E402
from scmd.model.objective import MdlmObjective, encode_batch  # noqa: E402
from scmd.model.sample import ConfidenceSampler, SamplerConfig  # noqa: E402
from scmd.model.scmd import MICRO_V5E, PILOT_V5E, Scmd, ScmdConfig  # noqa: E402

GOLDEN = Path(__file__).resolve().parent.parent / "fixtures" / "model_tree_inert_golden.json"
CALIBRATED = ("ptr.ptr_q.weight", "ptr.balance")
R9_FIELDS = ("scale", "balance", "mass_after", "argmax_rate", "target_mass", "exchangeable_mass",
             "cal_k", "cal_positions")
#: The global seed set before the fingerprint; `rng_after_sha256` is the state it leaves.
GLOBAL_SEED = 20261012
#: Batch geometry: short canvases (the v5e path is length-bucketed, so a short batch is a real one).
B, LT, LY, REAL = 2, 40, 48, 6


@contextlib.contextmanager
def _one_thread():
    n = torch.get_num_threads()
    torch.set_num_threads(1)
    try:
        yield
    finally:
        torch.set_num_threads(n)


def _sha_tensors(sd: dict[str, Any], *, skip: tuple[str, ...] = ()) -> str:
    h = hashlib.sha256()
    for name in sorted(sd):
        if name in skip:
            continue
        t = sd[name].detach().cpu().contiguous()
        h.update(name.encode())
        h.update(repr((tuple(t.shape), str(t.dtype))).encode())
        h.update(t.numpy().tobytes())
    return h.hexdigest()


def _sha(t: Any) -> str:
    return hashlib.sha256(t.detach().cpu().contiguous().numpy().tobytes()).hexdigest()


def _keys(sd: dict[str, Any]) -> list[list[Any]]:
    return [[n, list(sd[n].shape), str(sd[n].dtype)] for n in sorted(sd)]


def v5e_batch(cfg: ScmdConfig, *, seed: int = 0, b: int = B, lt: int = LT, ly: int = LY,
              real: int = REAL, lp: int | None = None) -> dict[str, Any]:
    """A seeded v5e batch built HERE (not by `scmd.model.cli`, which other builders edit), so the
    golden pins the model and nothing else. Real slots open with their own handle; target and slot
    views name shown and unshown constants and `<c>`; the proof carries pointers and `<mask>`."""
    g = torch.Generator().manual_seed(seed)
    lp = cfg.lp if lp is None else lp
    v_out = cfg.v_out
    lens = torch.zeros(b, cfg.k_max, dtype=torch.long)
    lens[:, :real] = torch.randint(4, lp + 1, (b, real), generator=g)
    own = torch.minimum(lens, torch.randint(3, lp + 1, (b, cfg.k_max), generator=g))
    prem = torch.randint(N_SPECIAL, v_out, (b, cfg.k_max, lp), generator=g)
    target = torch.randint(N_SPECIAL, v_out, (b, lt), generator=g)
    tmask = torch.ones(b, lt, dtype=torch.bool)
    tmask[-1, lt // 2:] = False
    perm = torch.argsort(torch.rand(b, cfg.index_pool, generator=g), dim=1)
    shown, free = perm[:, :real], perm[:, real:]
    handle = torch.full((b, cfg.k_max), -1, dtype=torch.long)
    handle[:, :real] = shown
    prem[:, :real, 0] = cfg.index_base + shown
    prem[:, :real, 1] = cfg.index_base + shown.roll(1, dims=1)
    prem[:, :real, 2] = cfg.index_base + free[:, :1]
    target[:, 0] = cfg.index_base + shown[:, 1]
    target[:, 1] = cfg.index_base + free[:, 1]
    target[:, 2] = cfg.overflow_id
    target = torch.where(tmask, target, torch.zeros_like(target))
    prem = torch.where(torch.arange(lp) < lens.unsqueeze(-1), prem, torch.zeros_like(prem))
    role = torch.full((b, cfg.k_max), ROLE_PAD, dtype=torch.long)
    role[:, :real] = torch.randint(ROLE_FIRST_KIND, cfg.n_roles, (b, real), generator=g)
    proof = torch.randint(N_SPECIAL, v_out, (b, ly), generator=g)
    u = torch.rand(b, ly, generator=g)
    ptr = v_out + torch.randint(0, real, (b, ly), generator=g)
    proof = torch.where(u > 0.8, ptr, proof)
    y_noisy = torch.where(torch.rand(b, ly, generator=g) < 0.5, torch.full_like(proof, MASK_ID),
                          proof)
    return {"target": target, "target_mask": tmask, "premise": prem, "premise_len": lens,
            "premise_mask": lens > 0, "premise_own_len": own, "slot_handle": handle,
            "premise_role": role, "proof": proof, "y_noisy": y_noisy}


def micro_fingerprint(cfg: ScmdConfig = MICRO_V5E) -> dict[str, Any]:
    """Everything the golden records about a `micro_v5e`-shaped model (see the module docstring)."""
    torch.manual_seed(GLOBAL_SEED)
    with _one_thread():
        m = Scmd(cfg)
        sd = m.state_dict()
        out: dict[str, Any] = {"keys": _keys(sd), "n_params": m.n_params(),
                               "rng_params_sha256": _sha_tensors(sd, skip=CALIBRATED),
                               "params_sha256": _sha_tensors(sd),
                               "r9": {f: float(m.r9_calibration[f]) for f in R9_FIELDS}}
        bt = v5e_batch(cfg)
        m.eval()
        with torch.no_grad():
            logits = m.decode(encode_batch(m, bt), bt["y_noisy"])
        out["logits_sha256"] = _sha(logits)
        out["logits_shape"] = list(logits.shape)
        out["logits_nonfinite_sha256"] = _sha(~torch.isfinite(logits))
        flat = torch.where(torch.isfinite(logits), logits, torch.zeros_like(logits)).reshape(-1)
        w = torch.randn(8, flat.numel(), generator=torch.Generator().manual_seed(20261012),
                        dtype=torch.float64)
        out["logit_projections"] = [float(x) for x in (w @ flat.double())]
        m.train()
        terms = MdlmObjective(seed=0, p_tac=0.0).terms(m, bt)
        out["loss_sha256"] = _sha(terms.loss_sum)
        out["loss"] = float(terms.loss_sum.detach())
        out["loss_denom"] = float(terms.denom)
        out["loss_n_masked"] = int(terms.n_masked)
        m.eval()
        s = ConfidenceSampler(SamplerConfig(steps=4, temperature=1.0)).sample(
            m, bt, generator=torch.Generator().manual_seed(7))
        out["sample_sha256"] = _sha(s.y)
        out["sample_resolved_at_sha256"] = _sha(s.resolved_at)
    out["rng_after_sha256"] = _sha(torch.get_rng_state())
    return out


def pilot_fingerprint(cfg: ScmdConfig = PILOT_V5E) -> dict[str, Any]:
    """ON ONE THREAD, like `micro_fingerprint`, and that is the order-dependence fix.

    The R9 solve reads a float32 forward pass, whose reductions follow the process's intra-op
    thread configuration — which is PROCESS state, not this function's. Built on whatever pool the
    process happened to hold, the solve was a function of what ran before it: `test_model_tree.py`
    first, then this test, read `balance` -0.0314656531 against the golden's -0.0314660319 (rel
    1.2e-5 against `_same_r9`'s 1e-5; tt/model 1d0c2b8). Measured on node1 2026-10-12 (4 cores,
    `taskset -c 20-23`), one process, the same seeded build each time: the lazily-initialised
    default pool -0.0314660191, `set_num_threads(4)` -0.0314660319, (3) -0.0314658652, (2)
    -0.0314659754 — and `set_num_threads(1)` -0.0314659216 every time, whatever ran first (after
    a `pilot_tree` build, after 2, 3 and 4 threads, after the default pool). `_one_thread`'s own
    restore is one of the writers: it leaves an EXPLICIT pool where the default one was. One thread
    is the one reduction order no earlier test can move; it sits rel 3.5e-6 from the golden, which
    was captured on a multi-thread pool, inside the unchanged 1e-5.
    """
    torch.manual_seed(GLOBAL_SEED)
    with _one_thread():
        m = Scmd(cfg)
        sd = m.state_dict()
        return {"keys": _keys(sd), "n_params": m.n_params(),
                "rng_params_sha256": _sha_tensors(sd, skip=CALIBRATED),
                "r9": {f: float(m.r9_calibration[f]) for f in R9_FIELDS},
                "rng_after_sha256": _sha(torch.get_rng_state())}


def _write_golden() -> None:
    """Run ONCE, at C0, from the repository root:

        python -c "import sys; sys.path.insert(0, 'tests/unit'); \\
                   import test_model_tree_inert as t; t._write_golden()"
    """
    import subprocess

    if GOLDEN.exists():
        raise SystemExit(f"{GOLDEN} exists; it pins the pre-tree v5e model and is never regenerated")
    git = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                         check=True).stdout.strip()
    doc = {"note": "scmd.model v5e tiers at the pre-tree tip; never regenerated "
                   "(test_model_tree_inert.py)",
           "git": git, "torch": torch.__version__,
           "micro_v5e": micro_fingerprint(), "pilot_v5e": pilot_fingerprint()}
    GOLDEN.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")


@pytest.fixture
def golden(fixture_sha) -> dict[str, Any]:
    fixture_sha(GOLDEN)
    return json.loads(GOLDEN.read_text(encoding="utf-8"))


def _same_r9(got: dict[str, float], want: dict[str, float], who: str) -> None:
    for f in R9_FIELDS:
        assert got[f] == pytest.approx(want[f], rel=1e-5, abs=1e-12), (who, f, got[f], want[f])


@pytest.mark.cpu_int
def test_micro_v5e_with_tree_off_is_the_pre_tree_model_bit_for_bit(golden):
    want = golden["micro_v5e"]
    got = micro_fingerprint()
    assert got["keys"] == want["keys"], "the state_dict's names, shapes or dtypes moved"
    assert got["n_params"] == want["n_params"]
    assert got["rng_params_sha256"] == want["rng_params_sha256"], (
        "the seeded draw moved — a parameter was added, renamed or drawn in the main init loop")
    _same_r9(got["r9"], want["r9"], "micro_v5e")
    assert got["logits_shape"] == want["logits_shape"]
    assert got["logits_nonfinite_sha256"] == want["logits_nonfinite_sha256"]
    assert got["logit_projections"] == pytest.approx(want["logit_projections"], rel=1e-5)
    assert got["loss"] == pytest.approx(want["loss"], rel=1e-5)
    assert got["loss_denom"] == want["loss_denom"]
    assert got["loss_n_masked"] == want["loss_n_masked"]
    assert got["rng_after_sha256"] == want["rng_after_sha256"], (
        "something on the build / forward / loss / sample path drew from the GLOBAL torch RNG")
    if torch.__version__ == golden["torch"]:
        for k in ("params_sha256", "logits_sha256", "loss_sha256", "sample_sha256",
                  "sample_resolved_at_sha256"):
            assert got[k] == want[k], f"micro_v5e: {k} is no longer bit-identical"


@pytest.mark.cpu_int
def test_pilot_v5e_with_tree_off_keeps_its_keys_its_draw_and_its_r9_solve(golden):
    want = golden["pilot_v5e"]
    got = pilot_fingerprint()
    assert got["keys"] == want["keys"]
    assert got["n_params"] == want["n_params"]
    assert got["rng_params_sha256"] == want["rng_params_sha256"]
    assert got["rng_after_sha256"] == want["rng_after_sha256"]
    _same_r9(got["r9"], want["r9"], "pilot_v5e")


@pytest.mark.parametrize("causal", [False, True])
def test_the_flat_decoder_self_attention_is_called_with_no_mask_and_no_bias(causal):
    """The flat path must keep passing `key_padding_mask=None` (and `attn_bias=None`) to the
    decoder's self-attention. On CPU an all-True bool mask is bitwise identical to no mask, so the
    golden above cannot see that change; on GPU it changes SDPA's backend. A spy pins it here
    (adversarial review of c581d2c, mutation M2)."""
    from dataclasses import replace
    cfg = replace(MICRO_V5E, causal=causal)
    torch.manual_seed(GLOBAL_SEED)
    m = Scmd(cfg).eval()
    seen: list[tuple[Any, Any]] = []
    for layer in m.dec:
        orig = layer.self_att.forward

        def spy(x, *a, _orig=orig, **kw):
            seen.append((kw.get("key_padding_mask", "absent"), kw.get("attn_bias", "absent")))
            return _orig(x, *a, **kw)
        layer.self_att.forward = spy
    bt = v5e_batch(cfg)
    with torch.no_grad():
        m.decode(encode_batch(m, bt), bt["y_noisy"])
    assert len(seen) == len(m.dec) and seen == [(None, None)] * len(m.dec)
