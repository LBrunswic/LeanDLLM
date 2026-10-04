"""corpus v5e's model fields default to TODAY'S models, bit for bit — pinned against the pre-v5e tip.

WHY A GOLDEN, AND NOT TWO CONSTRUCTIONS COMPARED
────────────────────────────────────────────────
Phase 6 of the corpus v5e plan adds four fields to `ScmdConfig` (`index_pool`, `n_roles`, `anchor`,
`n_core`) and says their defaults "reproduce today's models bit for bit (tested)". A test that builds
a model at the defaults and compares it with a model built with the same defaults spelled out
compares the new code with itself, and passes whatever the new code does. So the reference here is
`tests/fixtures/model_defaults_golden.json`, captured by `_write_golden` from the code BEFORE the
fields existed (`corpus/v5e` @ `ced1f9b`, node1, torch 2.10.0+cu128), and committed in the same
commit as this file, before any model code moved. It is never regenerated: a change that moves it is
a change to every tier that already exists, which is exactly what this file is here to refuse.

WHAT IS PINNED, AND WHICH PARTS ARE EXACT
──────────────────────────────────────────
Per config:

  * `keys` — every `state_dict` name with its shape and dtype. Exact everywhere: a new parameter, a
    renamed table or a reshaped one is a different checkpoint format.
  * `rng_params_sha256` — the bytes of every tensor except the two the R9 solve writes
    (`ptr.ptr_q.weight`, `ptr.balance`). These come from one seeded CPU generator walked in sorted
    name order (`Scmd._init_parameters`), so they are exact on any host — and they are the first
    thing an added parameter would move, since every name sorting after it would draw different
    numbers.
  * `params_sha256` — all of them, the R9 solve included, built on ONE thread so that the solve's
    forward pass has a fixed reduction order; and `logits_sha256`, the float64 output of a forward
    pass (uncalibrated, so the parameters are generator-only) over a seeded batch that carries
    padded slots, a padded target tail, `<mask>`, vocabulary ids and resolved pointers. Both are
    asserted EXACTLY when the torch build is the golden's, which is node1's; under another build the
    BLAS kernels differ and the check becomes the next item.
  * `r9` and `logit_projections` — the R9 record and eight seeded projections of the finite logits,
    compared at `1e-5` / `1e-9` relative. These hold across hosts and catch any change that is not
    pure reduction-order noise.

The cheap configs (`small`, `perm` and one per switch that exists today: target pointers, the gnn
refiner, the sig bag, the dual key, its null control, the AR arm) run in the `unit` tier. Every
registered tier is pinned on `keys`, `rng_params_sha256` and `r9` in the `cpu` tier, where building
`main` costs a few seconds.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

torch = pytest.importorskip("torch")

from scmd.common.schemas import MASK_ID, N_SPECIAL  # noqa: E402
from scmd.model.scmd import PERM, PERM_GNN, SMALL, TIERS, Scmd, ScmdConfig  # noqa: E402

GOLDEN = Path(__file__).resolve().parent.parent / "fixtures" / "model_defaults_golden.json"

#: The two tensors `Scmd._calibrate_pointer` writes after the seeded draw. Everything else in a
#: freshly built model is the generator's output alone.
CALIBRATED = ("ptr.ptr_q.weight", "ptr.balance")

#: The `unit`-tier configs: every switch `ScmdConfig` had before v5e, at a width that builds in
#: milliseconds. The id 9 is an ordinary token in SMALL's 2,048-row vocabulary (the real marker,
#: 15848, does not exist there — see `scmd.model.scmd.PILOT_DUAL`).
CHEAP: dict[str, ScmdConfig] = {
    "small": SMALL,
    "perm": PERM,
    "perm_gnn": PERM_GNN,
    "perm_target_pointers": replace(PERM, target_pointers=True),
    "perm_sig": replace(PERM, sig_bag=True, sig_vocab=64),
    "perm_dual": replace(PERM, dual_key=True, sig_split_id=9),
    "perm_null": replace(PERM, dual_key=True, sig_split_id=9, null_channel=True),
    "perm_ar": PERM.matched_ar(),
}

#: What the R9 record must agree on across hosts. Relative, because the solve's inputs carry the
#: host's BLAS rounding; the solve returns the middle of a plateau, so a rounding difference moves
#: the answer by its own size and not by a step.
R9_FIELDS = ("scale", "balance", "mass_after", "argmax_rate", "target_mass", "exchangeable_mass",
             "cal_k", "cal_positions")


@contextlib.contextmanager
def _one_thread():
    """A fixed reduction order for the duration: the exact hashes are taken on one thread."""
    n = torch.get_num_threads()
    torch.set_num_threads(1)
    try:
        yield
    finally:
        torch.set_num_threads(n)


def _sha(sd: dict[str, Any], *, skip: tuple[str, ...] = ()) -> str:
    h = hashlib.sha256()
    for name in sorted(sd):
        if name in skip:
            continue
        t = sd[name].detach().cpu().contiguous()
        h.update(name.encode())
        h.update(repr((tuple(t.shape), str(t.dtype))).encode())
        h.update(t.numpy().tobytes())
    return h.hexdigest()


def _keys(sd: dict[str, Any]) -> list[list[Any]]:
    return [[n, list(sd[n].shape), str(sd[n].dtype)] for n in sorted(sd)]


def _batch(cfg: ScmdConfig, *, seed: int = 0, b: int = 2) -> dict[str, Any]:
    """A seeded batch that reaches every path a pre-v5e model has. Built HERE rather than by
    `scmd.model.cli.synthetic_batch`, so that the golden pins the model and nothing else: the CLI's
    batch builder is itself edited by the v5e work, and a golden that moved with it would pin
    nothing."""
    g = torch.Generator().manual_seed(seed)
    k = cfg.k_max
    real = max(1, k // 2)                                   # half the slots are padding
    lens = torch.zeros(b, k, dtype=torch.long)
    lens[:, :real] = torch.randint(max(3, cfg.lp // 2), cfg.lp + 1, (b, real), generator=g)
    prem = torch.randint(N_SPECIAL, cfg.vocab_size, (b, k, cfg.lp), generator=g)
    prem = torch.where(torch.arange(cfg.lp) < lens.unsqueeze(-1), prem, torch.zeros_like(prem))
    target = torch.randint(N_SPECIAL, cfg.vocab_size, (b, cfg.lt), generator=g)
    tmask = torch.ones(b, cfg.lt, dtype=torch.bool)
    tmask[-1, cfg.lt // 2:] = False                         # a padded target tail
    target = torch.where(tmask, target, torch.zeros_like(target))
    y = torch.randint(N_SPECIAL, cfg.vocab_size, (b, cfg.ly), generator=g)
    u = torch.rand(b, cfg.ly, generator=g)
    ptr = cfg.vocab_size + torch.randint(0, real, (b, cfg.ly), generator=g)
    y = torch.where(u < 0.5, torch.full_like(y, MASK_ID), torch.where(u > 0.85, ptr, y))
    if cfg.target_pointers:
        target[:, :3] = cfg.vocab_size + torch.randint(0, real, (b, 3), generator=g)
    if cfg.dual_key:
        # The marker may not open a slot (an empty text half is refused); plant one per real slot
        # two tokens before its end, after clearing any accidental ones at position 0.
        s = cfg.sig_split_id
        first = prem[..., 0]
        prem[..., 0] = torch.where(first == s, torch.full_like(first, s + 1), first)
        at = (lens - 2).clamp(min=1)
        has = lens >= 3
        plant = torch.zeros_like(prem, dtype=torch.bool)
        plant.scatter_(2, at.unsqueeze(-1), has.unsqueeze(-1))
        prem = torch.where(plant, torch.full_like(prem, s), prem)
    out: dict[str, Any] = {"target": target, "target_mask": tmask, "premise": prem,
                           "premise_len": lens, "premise_mask": lens > 0, "y_noisy": y}
    if cfg.encoder_kind == "gnn_mp":
        adj = torch.rand(b, k + 1, k + 1, generator=g) < 0.1
        adj[:, 0, :] = False
        adj[:, :, 0] = False
        adj[:, torch.arange(k + 1), torch.arange(k + 1)] = False
        live = torch.cat([torch.ones(b, 1, dtype=torch.bool), lens > 0], dim=1)
        out["slot_adj"] = adj & live.unsqueeze(1) & live.unsqueeze(2)
    if cfg.sig_bag:
        sig = torch.randint(1, cfg.sig_vocab, (b, k + 1, 6), generator=g)
        sig[:, 1:][~(lens > 0)] = 0
        out["slot_sig"] = sig
    return out


def _forward(m: Scmd, bt: dict[str, Any]) -> Any:
    return m(bt["target"], bt["premise"], bt["y_noisy"], target_mask=bt["target_mask"],
             premise_len=bt["premise_len"], premise_mask=bt["premise_mask"],
             slot_adj=bt.get("slot_adj"), slot_sig=bt.get("slot_sig"))


def _projections(logits: Any, n: int = 8) -> list[float]:
    flat = torch.where(torch.isfinite(logits), logits, torch.zeros_like(logits)).reshape(-1)
    g = torch.Generator().manual_seed(20261004)
    w = torch.randn(n, flat.numel(), generator=g, dtype=torch.float64)
    return [float(x) for x in (w @ flat.double())]


def fingerprint(cfg: ScmdConfig, *, forward: bool) -> dict[str, Any]:
    """Everything the golden records about one config. `forward` adds the logits (cheap configs)."""
    with _one_thread():
        m = Scmd(cfg)
    sd = m.state_dict()
    out: dict[str, Any] = {"keys": _keys(sd),
                           "rng_params_sha256": _sha(sd, skip=CALIBRATED),
                           "params_sha256": _sha(sd),
                           "r9": {f: float(m.r9_calibration[f]) for f in R9_FIELDS}}
    if forward:
        with _one_thread():
            raw = Scmd(replace(cfg, r9_calibrate=False)).double().eval()
            with torch.no_grad():
                logits = _forward(raw, _batch(cfg))
        out["logits_sha256"] = hashlib.sha256(logits.contiguous().numpy().tobytes()).hexdigest()
        out["logits_shape"] = list(logits.shape)
        out["logits_nonfinite_sha256"] = hashlib.sha256(
            (~torch.isfinite(logits)).numpy().tobytes()).hexdigest()
        out["logit_projections"] = _projections(logits)
    return out


def _registry_fingerprint(cfg: ScmdConfig) -> dict[str, Any]:
    """The `cpu`-tier record: no single-thread pin (a `main` solve on one thread is ~30 s), so the
    calibrated hash is left out and the R9 record carries the comparison."""
    m = Scmd(cfg)
    sd = m.state_dict()
    return {"keys": _keys(sd), "rng_params_sha256": _sha(sd, skip=CALIBRATED),
            "r9": {f: float(m.r9_calibration[f]) for f in R9_FIELDS}}


def _write_golden() -> None:
    """Run ONCE, at the pre-v5e tip, from the repository root:

        python -c "import sys; sys.path.insert(0, 'tests/unit'); \\
                   import test_model_v5e_defaults as t; t._write_golden()"

    Refuses to overwrite: the file is the record of the code before the v5e fields existed.
    """
    import subprocess

    if GOLDEN.exists():
        raise SystemExit(f"{GOLDEN} exists; it pins the pre-v5e model and is never regenerated")
    git = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                         check=True).stdout.strip()
    doc = {"note": "scmd.model at the pre-v5e tip; never regenerated (test_model_v5e_defaults.py)",
           "git": git, "torch": torch.__version__,
           "cheap": {n: fingerprint(c, forward=True) for n, c in CHEAP.items()},
           "registry": {n: _registry_fingerprint(c) for n, c in sorted(TIERS.items())}}
    GOLDEN.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")


@pytest.fixture
def golden(fixture_sha) -> dict[str, Any]:
    fixture_sha(GOLDEN)
    return json.loads(GOLDEN.read_text(encoding="utf-8"))


def _same_r9(got: dict[str, float], want: dict[str, float], who: str) -> None:
    for f in R9_FIELDS:
        assert got[f] == pytest.approx(want[f], rel=1e-5, abs=1e-12), (who, f, got[f], want[f])


@pytest.mark.parametrize("name", sorted(CHEAP))
def test_a_pre_v5e_config_builds_and_computes_exactly_what_it_did_before_the_v5e_fields(
        name, golden):
    want = golden["cheap"][name]
    got = fingerprint(CHEAP[name], forward=True)
    assert got["keys"] == want["keys"], f"{name}: the state_dict's names, shapes or dtypes moved"
    assert got["rng_params_sha256"] == want["rng_params_sha256"], (
        f"{name}: the seeded draw moved — a parameter was added, renamed or re-ordered")
    assert got["logits_shape"] == want["logits_shape"]
    assert got["logits_nonfinite_sha256"] == want["logits_nonfinite_sha256"], (
        f"{name}: the -inf pattern (<mask>, absent slots) moved")
    _same_r9(got["r9"], want["r9"], name)
    assert got["logit_projections"] == pytest.approx(want["logit_projections"], rel=1e-9), name
    if torch.__version__ == golden["torch"]:
        assert got["params_sha256"] == want["params_sha256"], f"{name}: the R9 solve moved"
        assert got["logits_sha256"] == want["logits_sha256"], (
            f"{name}: the float64 forward pass is no longer bit-identical to the pre-v5e model")


def test_the_golden_covers_every_switch_that_existed_before_v5e(golden):
    """The cheap set is the whole pre-v5e switch surface, so a default that leaks into one path
    cannot hide behind a config that never takes it."""
    assert set(golden["cheap"]) == set(CHEAP)
    flags = {"target_pointers", "dual_key", "null_channel", "sig_bag", "causal"}
    seen = {f for c in CHEAP.values() for f in flags if getattr(c, f)}
    assert seen == flags
    assert {c.encoder_kind for c in CHEAP.values()} == {"set", "gnn_mp"}


@pytest.mark.cpu_int
def test_every_tier_registered_before_v5e_keeps_its_weights_and_its_r9_solve(golden):
    """The registry as it stood at the pre-v5e tip, every tier: the same keys, the same seeded
    draw, the same R9 solve. Tiers registered later are not in the golden and are not read here."""
    for name, want in sorted(golden["registry"].items()):
        assert name in TIERS, f"{name} was a registered tier before v5e and is gone"
        got = _registry_fingerprint(TIERS[name])
        assert got["keys"] == want["keys"], name
        assert got["rng_params_sha256"] == want["rng_params_sha256"], name
        _same_r9(got["r9"], want["r9"], name)
