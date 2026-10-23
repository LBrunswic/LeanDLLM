"""A6's dynamic-vocabulary switch (`ScmdConfig.dv`, X-083 phase 2) is INERT for every existing tier.

WHY A GOLDEN, AND WHEN IT WAS TAKEN
───────────────────────────────────
WP-E2-model adds the DV fields to `ScmdConfig` (`dv`, `dynamic_size`, `dv_bind_layer`), a DV module
built only when `dv` is on, an A6 objective, a coupled-unit noise draw and a DV sampler. The claim is
that every tier registered before them builds, draws and computes exactly what it did. Comparing the
edited code with itself proves nothing, so `tests/fixtures/model_dv_inert_golden.json` is captured
by `_write_golden` from `v6/wp-e2-model` at `82f4846` — the branch point, BEFORE any DV code exists —
and is never regenerated.

WHAT IS PINNED
──────────────
* `registry`: EVERY tier in `TIERS` at the branch point (tree tiers with a supplied `(n_cons, n_slots)
  = (5, 7)`, D25), built with `r9_calibrate = False` (the solve is pinned by the two older goldens;
  what this file adds is the v6 tiers and the global-RNG pin): the `state_dict` names / shapes /
  dtypes, `n_params`, the seeded draw (`rng_params_sha256`), the GLOBAL torch RNG state after the
  construction from a fixed seed (`rng_after_sha256` — one extra module built with `dv` off moves it
  even if every number survived), and the checkpoint geometry key (`tier_key`).
* `micro_v6`: `test_model_tree_inert.micro_fingerprint` (its v5e batch, decode, loss, sampler) on the
  v6 micro tier, which no older golden covers.

ONE DELIBERATE MOVE SINCE THE CAPTURE: R16
──────────────────────────────────────────
The golden was captured while ruling R9 put the three v6 tiers at `index_pool = 2,048`. R16
(2026-10-20) reverts them to 1,024 — a change to WHAT the tiers are, not to the code that builds them
— so the three are built here at the golden's H (`AT_CAPTURE`): the DV claim (the code builds, draws
and computes what it did) is still checked bit-for-bit, and the H move itself is pinned by
`test_model_v6_tiers.py` (both counts, both `<c>` ids, the built modules).

`micro_v5e` / `pilot_v5e` and the pre-v5e registry keep their own goldens
(`test_model_tree_inert.py`, `test_model_v5e_defaults.py`), which this change must also pass.
"""
from __future__ import annotations

import contextlib
import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

torch = pytest.importorskip("torch")

from test_model_tree_inert import _keys, _one_thread, _same_r9, _sha, _sha_tensors  # noqa: E402
from test_model_tree_inert import micro_fingerprint  # noqa: E402

from scmd.eval.smoke import tier_key  # noqa: E402
from scmd.model.scmd import TIERS, Scmd  # noqa: E402

@contextlib.contextmanager
def _nothing():
    yield


GOLDEN = Path(__file__).resolve().parent.parent / "fixtures" / "model_dv_inert_golden.json"
CALIBRATED = ("ptr.ptr_q.weight", "ptr.balance")
GLOBAL_SEED = 20261020
#: The tiers registered at the branch point. A tier added later is not in the golden.
TREE_SUPPLY = {"n_cons": 5, "n_slots": 7}
#: The fields a later RULING moved on a registered tier since the capture, restored to their value at
#: the capture so the golden still pins the code: R16 (2026-10-20) took the v6 tiers' H 2,048 -> 1,024.
AT_CAPTURE = {n: {"index_pool": 2048} for n in ("pilot_v6", "micro_v6", "small_v6")}


def _tier(name: str) -> Any:
    """The registered tier as it stood at the capture (`AT_CAPTURE`)."""
    return replace(TIERS[name], **AT_CAPTURE.get(name, {}))


def _cfg(name: str) -> Any:
    c = _tier(name)
    if getattr(c, "tree", False):
        c = replace(c, **TREE_SUPPLY)
    return replace(c, r9_calibrate=False)


def registry_fingerprint(name: str, *, calibrate: bool = True) -> dict[str, Any]:
    """`calibrate = False` replaces `_calibrate_pointer` by a no-op for the build. Nothing this
    record holds depends on it — the parameters are drawn before it, `r9_calibrate = False` writes
    no parameter, its batch comes from the model's PRIVATE generator and its forward draws nothing
    from the global one — and it is ~99% of the build's time at the v5e/v6 geometry (the golden's
    capture, which ran it, took 10 min on one thread; the test reproduces every hash without it)."""
    from unittest import mock

    cfg = _cfg(name)
    torch.manual_seed(GLOBAL_SEED)
    with _one_thread(), (mock.patch.object(Scmd, "_calibrate_pointer", lambda self, gen: {})
                         if not calibrate else _nothing()):
        m = Scmd(cfg)
    sd = m.state_dict()
    return {"keys": _keys(sd), "n_params": m.n_params(),
            "rng_params_sha256": _sha_tensors(sd, skip=CALIBRATED),
            "rng_after_sha256": _sha(torch.get_rng_state()),
            "tier_key": json.loads(json.dumps(tier_key(_tier(name))))}


def _write_golden() -> None:
    """Run ONCE, at the branch point, from the repository root:

        PYTHONNOUSERSITE=1 python -c "import sys; sys.path.insert(0, 'tests/unit'); \\
            import test_model_dv_inert as t; t._write_golden()"
    """
    import subprocess

    if GOLDEN.exists():
        raise SystemExit(f"{GOLDEN} exists; it pins the pre-DV model and is never regenerated")
    git = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                         check=True).stdout.strip()
    doc = {"note": "scmd.model at the pre-DV branch point; never regenerated "
                   "(test_model_dv_inert.py)",
           "git": git, "torch": torch.__version__,
           "registry": {n: registry_fingerprint(n) for n in sorted(TIERS)},
           "micro_v6": micro_fingerprint(TIERS["micro_v6"])}
    GOLDEN.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")


@pytest.fixture
def golden(fixture_sha) -> dict[str, Any]:
    fixture_sha(GOLDEN)
    return json.loads(GOLDEN.read_text(encoding="utf-8"))


@pytest.mark.cpu_int
def test_every_tier_registered_before_dv_keeps_its_keys_its_draw_and_its_global_rng(golden):
    for name, want in sorted(golden["registry"].items()):
        assert name in TIERS, f"{name} was a registered tier before DV and is gone"
        got = registry_fingerprint(name, calibrate=False)
        assert got["keys"] == want["keys"], f"{name}: the state_dict's names, shapes or dtypes moved"
        assert got["n_params"] == want["n_params"], name
        assert got["rng_params_sha256"] == want["rng_params_sha256"], (
            f"{name}: the seeded draw moved — a parameter was added, renamed or re-ordered")
        assert got["rng_after_sha256"] == want["rng_after_sha256"], (
            f"{name}: building it drew a different amount from the GLOBAL torch RNG")
        assert got["tier_key"] == want["tier_key"], f"{name}: its checkpoint geometry key moved"


def test_the_capture_overrides_are_exactly_r16s_revert():
    """Nothing but R16's H is restored, and only on the tiers R16 moved: each override differs from
    the registered tier in `index_pool` alone, 1,024 now against 2,048 at the capture."""
    from dataclasses import fields
    for name, over in AT_CAPTURE.items():
        assert over == {"index_pool": 2048} and TIERS[name].index_pool == 1024
        diff = [f.name for f in fields(TIERS[name]) if getattr(TIERS[name], f.name) != getattr(_tier(name), f.name)]
        assert diff == ["index_pool"], (name, diff)


@pytest.mark.cpu_int
def test_micro_v6_with_dv_off_is_the_pre_dv_model_bit_for_bit(golden):
    want = golden["micro_v6"]
    got = micro_fingerprint(_tier("micro_v6"))
    assert got["keys"] == want["keys"]
    assert got["n_params"] == want["n_params"]
    assert got["rng_params_sha256"] == want["rng_params_sha256"]
    _same_r9(got["r9"], want["r9"], "micro_v6")
    assert got["logits_shape"] == want["logits_shape"]
    assert got["logits_nonfinite_sha256"] == want["logits_nonfinite_sha256"]
    assert got["logit_projections"] == pytest.approx(want["logit_projections"], rel=1e-5)
    assert got["loss"] == pytest.approx(want["loss"], rel=1e-5)
    assert got["loss_denom"] == want["loss_denom"]
    assert got["loss_n_masked"] == want["loss_n_masked"]
    assert got["rng_after_sha256"] == want["rng_after_sha256"]
    if torch.__version__ == golden["torch"]:
        for k in ("params_sha256", "logits_sha256", "loss_sha256", "sample_sha256",
                  "sample_resolved_at_sha256"):
            assert got[k] == want[k], f"micro_v6: {k} is no longer bit-identical"


def test_the_golden_was_taken_before_the_dv_fields_existed(golden):
    """The golden's registry is the branch point's: no DV tier in it, and the DV fields absent from
    every config it pins (the capture would have recorded a `dv` tier otherwise)."""
    assert golden["git"] == "82f4846"
    assert not any("dv" in n.split("_") for n in golden["registry"]), sorted(golden["registry"])
