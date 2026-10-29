"""§8.1's EMA: a float64 shadow, advanced once per OPTIMIZER step, with no bias correction.

WHY THE EVALUATED WEIGHTS ARE NOT THE TRAINED ONES
──────────────────────────────────────────────────
§8.1 says `EMA 0.999` and *"evaluate the EMA weights"*, so every number R4 turns on is produced by
this shadow rather than by the parameters the optimizer touched. That makes the shadow a first-class
piece of run state: it goes in the checkpoint, it is compared bitwise on resume, and a run whose EMA
diverged from its parameters after a crash is a run whose pass@1 belongs to no trajectory.

At `d = 0.999` the shadow's memory is ~1,000 steps — a third of one `corpus_v2` epoch (3,014 steps,
see `loop.py`) — so it smooths within an epoch and follows across epochs, which is the regime C2
predicts we will be in for a hundred of them.

THREE DECISIONS THAT LOOK LIKE STYLE AND ARE NOT
───────────────────────────────────────────────
**The shadow is float64, and that is a measured decision rather than a careful-looking default.**
`[S11].ema_rel_err_max = 1e-6` is pre-registered against the closed form, and an fp32 shadow CANNOT
MEET IT. The recursion `s ← d·s + (1-d)·p` rounds twice per step and the error it injects decays
only by `d`, so it accumulates to a steady state of roughly `eps / (1-d)` — at `d = 0.999` that is
1,000 ulp. Measured on this laptop over 1,000 values in `[1, 2)` converging to `[3, 4)` **[m]**:

    n            1        10        50       200     1,000     5,000    20,000
    fp32   9.3e-08   6.6e-07   3.1e-06   1.1e-05   3.0e-05   5.1e-05   6.5e-05
    fp64   2.0e-16   1.1e-15   4.8e-15   1.6e-14   4.3e-14   7.3e-14   7.4e-14

fp32 crosses the pre-registered bound between step 10 and step 50 of a 284,800-step run and plateaus
65× above it; fp64 plateaus four orders of magnitude below. So the shadow is float64 and the price
is stated rather than absorbed: **+4 B/param resident and on disk** — the checkpoint goes from 16 to
20 B/param (752 → 940 MB pilot, 2,317 → 2,896 MB main), which supersedes the sizing in
`plan/P5-train/objective.md`, and the resident figure that corroborates §5.4's VRAM goes from 20 to
24 B/param. A Kahan-compensated fp32 shadow costs exactly the same 8 B/param and lands three orders
of magnitude worse, so it is not a cheaper alternative — it is a worse one at the same price.
`test_train_ema.py` pins the fp32 figure as a negative test, so the decision stays a measurement
that can be re-derived rather than a paragraph that can rot.

**Never the parameter's dtype.** §8.1 trains in bf16 autocast with fp32 master weights, so the cast
is an upcast today. It is written down anyway because the day someone stores parameters in bf16,
`shadow.mul_(0.999).add_(p, alpha=0.001)` STOPS UPDATING: bf16 carries 8 mantissa bits, so for a
shadow of order 1 the ulp is ~0.0078 and a 0.001-scaled increment rounds straight back to where it
started. The EMA would not degrade, it would silently become the identity, and every eval would
score the initialisation.

**Constant decay, no bias correction and no warm-up ramp.** `[S11].ema_rel_err_max = 1e-6` is stated
against `d^n·t0 + (1-d^n)·t`, which IS plain constant decay seeded from the parameters; any of the
usual `min(d, (1+n)/(10+n))` ramps would make that closed form false. The cost is real and is
accepted knowingly: for the first ~1/(1-d) steps the shadow still remembers the initialisation, so
an eval at step 200 is evaluating mostly noise. The mitigation is not to correct the average, it is
not to read it that early — a 284,800-step run spends 0.35% of itself in that regime.

**Only floating-point parameters are averaged.** An integer buffer (a step counter, a mask) has no
meaningful average, and `.mul_(0.999)` on an integer tensor either raises or truncates to something
that is not a number anybody chose. Buffers are excluded entirely and `copy_to` leaves them alone,
which is correct for this architecture — `scmd.model` has no running statistics, only positional
tables and weights, and `k_axis_offenders()` already enumerates every buffer it does have.

ONCE PER OPTIMIZER STEP, AND WHO ENFORCES THAT
──────────────────────────────────────────────
`update()` cannot tell whether its caller is inside a gradient-accumulation loop, so it does not try:
it counts, and `n_updates` is compared against the trainer's `step` after every step in `loop.py`.
Called per micro-batch at `accum = 4` the shadow would advance 4× too fast, its effective horizon
would be 250 optimizer steps instead of 1,000, and nothing in the loss curve would look wrong.

`average_parameters()` is the only supported way to evaluate: it swaps the shadow in, yields, and
puts the trained parameters back even if the body raises. Reading `ema.shadow` and calling
`copy_to()` by hand is what leaves a process training from averaged weights after an eval — a
failure that shows up as a mysteriously smooth loss curve and nothing else.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from typing import Any, Final

import torch
from torch import Tensor, nn

#: §8.1. Named here so a config that omits it gets the paper's value rather than a library default.
DEFAULT_DECAY: Final[float] = 0.999

#: The shadow's dtype, measured rather than chosen — see the module docstring's table. Lowering it to
#: fp32 fails `[S11].ema_rel_err_max` from about step 50 onwards.
SHADOW_DTYPE: Final[torch.dtype] = torch.float64


class EmaError(ValueError):
    """A shape, key or decay problem that would make the shadow describe a different model."""


class Ema:
    """An exponential moving average of a model's floating-point parameters.

    The shadow is keyed by `named_parameters()` name, not by position, so a checkpoint written
    before a module was renamed fails loudly on load instead of averaging the wrong tensor into the
    wrong slot.
    """

    def __init__(self, model: nn.Module, *, decay: float = DEFAULT_DECAY,
                 device: torch.device | str | None = None,
                 dtype: torch.dtype = SHADOW_DTYPE) -> None:
        if not 0.0 < decay < 1.0:
            raise EmaError(
                f"decay must be in (0, 1), got {decay}. 1.0 freezes the shadow at the "
                "initialisation and 0.0 makes it a copy of the parameters — both produce an 'EMA' "
                "that evaluates green and means nothing.")
        self.decay = float(decay)
        self.dtype = dtype
        self.n_updates = 0
        #: Detached float64 copies. `clone()` rather than a reference: an in-place optimizer update
        #: on the parameter would otherwise move the 'average' too, and the shadow would track the
        #: parameters exactly while every test that only checks shapes stayed green.
        self.shadow: dict[str, Tensor] = {
            name: p.detach().to(device=device or p.device, dtype=dtype).clone()
            for name, p in model.named_parameters()
            if p.is_floating_point()
        }
        if not self.shadow:
            raise EmaError("model has no floating-point parameters to average")
        self._stashed: dict[str, Tensor] | None = None

    # ── the update ───────────────────────────────────────────────────────────────────────────────
    @torch.no_grad()
    def update(self, model: nn.Module) -> None:
        """One optimizer step's worth of averaging. Call it AFTER `optimizer.step()`.

        Before the step the parameters are the previous step's, so an EMA advanced first is an EMA
        of a trajectory shifted by one — invisible in every metric and wrong in the checkpoint.
        """
        params = dict(model.named_parameters())
        missing = [k for k in self.shadow if k not in params]
        if missing:
            raise EmaError(
                f"model is missing {len(missing)} averaged parameter(s), first {missing[:3]}. The "
                "shadow was built against a different module; averaging by name is what stops that "
                "from being a silent no-op.")
        d = self.decay
        for name, shadow in self.shadow.items():
            p = params[name]
            # `lerp_` is `shadow + (1-d)*(p - shadow)`, algebraically the same and NOT bitwise the
            # same. `[S11].ema_rel_err_max` is stated against `d^n·t0 + (1-d^n)·t`, so the update is
            # written in the form that closed form is the exact unrolling of.
            shadow.mul_(d).add_(p.detach().to(shadow.dtype), alpha=1.0 - d)
        self.n_updates += 1

    # ── reading the average ──────────────────────────────────────────────────────────────────────
    @torch.no_grad()
    def copy_to(self, model: nn.Module) -> None:
        """Overwrite the model's parameters with the shadow. Prefer `average_parameters()`."""
        params = dict(model.named_parameters())
        for name, shadow in self.shadow.items():
            if name not in params:
                raise EmaError(f"parameter {name!r} is in the shadow and not in the model")
            params[name].copy_(shadow.to(params[name].dtype))

    @contextmanager
    def average_parameters(self, model: nn.Module) -> Iterator[nn.Module]:
        """Evaluate under the averaged weights, then put the trained ones back — even on an error.

        Not re-entrant on purpose: a nested use would stash the *averaged* parameters as the ones to
        restore, and the model would silently keep them for the rest of the run.
        """
        if self._stashed is not None:
            raise EmaError("average_parameters() is already active; nesting it would stash the "
                           "averaged weights as the ones to restore")
        self._stashed = {name: p.detach().clone()
                         for name, p in model.named_parameters() if name in self.shadow}
        try:
            self.copy_to(model)
            yield model
        finally:
            stashed, self._stashed = self._stashed, None
            with torch.no_grad():
                params = dict(model.named_parameters())
                for name, saved in stashed.items():
                    params[name].copy_(saved)

    # ── state, in the two halves the checkpoint format wants ─────────────────────────────────────
    def tensors(self) -> dict[str, Tensor]:
        """The shadow, for the tensors-only `.pt`. Live references — the caller saves, not mutates."""
        return dict(self.shadow)

    @torch.no_grad()
    def load_tensors(self, tensors: Mapping[str, Tensor]) -> None:
        """Restore the shadow in place, refusing a key set that is not exactly this model's.

        Strict in both directions: a missing key would leave a stale average in place, and an extra
        one means the checkpoint knows about a parameter this model does not have.
        """
        extra = sorted(set(tensors) - set(self.shadow))
        missing = sorted(set(self.shadow) - set(tensors))
        if extra or missing:
            raise EmaError(
                f"EMA shadow key mismatch: {len(missing)} missing {missing[:3]}, {len(extra)} "
                f"unexpected {extra[:3]}. A resumed run must average the same tensors it did "
                "before the crash.")
        for name, t in tensors.items():
            dst = self.shadow[name]
            if tuple(t.shape) != tuple(dst.shape):
                raise EmaError(f"EMA shadow {name}: checkpoint has {tuple(t.shape)}, model wants "
                               f"{tuple(dst.shape)}")
            dst.copy_(t.to(dst.dtype))

    def state_dict(self) -> dict[str, Any]:
        """torch-idiomatic state, for anything that is not `scmd.train.ckpt`."""
        return {"decay": self.decay, "n_updates": self.n_updates, "dtype": str(self.dtype),
                "shadow": {k: v.clone() for k, v in self.shadow.items()}}

    def load_state_dict(self, state: Mapping[str, Any]) -> None:
        got = float(state["decay"])
        if abs(got - self.decay) > 0.0:
            raise EmaError(
                f"checkpoint EMA decay {got} != configured {self.decay}. Resuming with a different "
                "decay produces one curve out of two different averages, which is exactly the "
                "'trajectory that never happened' this stage exists to prevent.")
        self.load_tensors(state["shadow"])
        self.n_updates = int(state["n_updates"])

    def __repr__(self) -> str:
        return (f"Ema(decay={self.decay}, n_updates={self.n_updates}, "
                f"tensors={len(self.shadow)})")


__all__ = ["DEFAULT_DECAY", "SHADOW_DTYPE", "Ema", "EmaError"]
