"""The SCMD model: TARGET + `BASE` -> a joint distribution over `[vocab ; K pointers]` per proof slot.

WHAT THIS ASSEMBLES, AND WHERE EACH PIECE'S ARGUMENT LIVES
──────────────────────────────────────────────────────────
`layers.py` holds the attention that respects padding, `encoder.py` the weight-shared set encoder,
`heads.py` the pointer head and the two hard rules on the output logits. This file is the wiring, the
frozen configuration of the two tiers §5.4 names, and the three properties that are *about the whole
model* rather than about any part of it:

  * **`causal` is the only structural difference between the arms** (`plan/P4-model/caveats.md` §5).
    Not a different class, not a subclass, not a flag that also switches an embedding: one boolean
    that reaches exactly one place — `DecoderLayer`'s self-attention mask. `xue2025anyorder`'s
    finding is that the AR/MDM comparison is *architecturally confounded* unless the arms are matched
    this tightly, so §9's entire result rests on `scmd.n_params() == ar.n_params()` being checkable.
  * **No parameter may have a `K`-sized axis** (fix 5). `k_axis_offenders` walks
    `named_parameters()` and `named_buffers()` reflectively. A `K`-indexed parameter trains fine at
    `K = 64` and silently breaks at `K = 8`, and it is invisible in a forward pass — the shapes still
    broadcast, the loss still falls, and padding invariance is simply gone.
  * **R9's init is measured, not assumed** (fix 6). See below.

THE PARAMETER COUNTS MOVED, AND THE PLAN SAID THEY WOULD
────────────────────────────────────────────────────────
The skeleton measured 46.95 M / 144.76 M; `[S9.thresholds]` pre-registers 47.0 / 144.8 ± 1.5 and
says of fix 4: "`ptr_in` adds d²; the delta must be explained in the report". Two things were added,
both disclosed:

    pilot-40M   46,952,448 -> 47,215,616   (+263,168)   ptr_in 262,144 + enc final norm 1,024
    main-150M  144,761,856 -> 145,353,216  (+591,360)   ptr_in 589,824 + enc final norm 1,536

`ptr_in` is fix 4 and was priced in advance. The encoder's final `LayerNorm` was NOT in the six
fixes: it is `2·d` parameters, it is the standard completion of a pre-norm stack, and the reason it
is here is fix 6 — without it the pooled premise vector's scale is a function of `n_enc`, so the R9
init band would be a property of encoder depth rather than of the head. It is called out as a
seventh, smaller deviation in the report rather than folded into fix 4's delta, and
`ScmdConfig.enc_final_norm` can turn it off so the skeleton's exact geometry stays reachable.
`ScmdConfig.expected_params()` states the whole count as a formula, so an accidental parameter shows
up as a mismatch rather than as a number nobody recomputes.

R9: WHY THE POINTER INIT IS SOLVED ON A FORWARD PASS, AND WHAT THE SOLVE COST TO GET RIGHT
──────────────────────────────────────────────────────────────────────────────────────────
Nothing balances `V` tied-embedding logits against `K` bilinear pointer logits at init, and
`[S9.thresholds]` bands BOTH the resulting mass (`[0.5, 2.0] x K/(V+K)`) and the argmax rate
(`[2e-4, 0.30]`). Neither can be read off the layer shapes, so construction runs ONE forward pass on
a seeded synthetic batch and solves for two knobs — a scale on `ptr_q` and the scalar
`PointerHead.balance` — against both bands at once (`heads.r9_calibrate`). Two constructions of the
same config give bitwise identical parameters, and `Scmd.r9_calibration` records what the solve did,
including whether it bracketed at all.

`heads.py` carries the two measurements that shaped it. This file carries the third, which is about
the calibration BATCH rather than about the head: **the argmax rate is an example-level property at
init.** Over 32 fresh pilot examples, the per-example rate has median 0.0000 and maximum 0.1198
**[m]** — the rank-1 common term shifts a whole example's pointer logits together, so an example is
either competitive at most of its positions or at none of them. A one-example calibration therefore
solves against a sample with no across-example variation, and its realised pooled rate lands
anywhere in `[0.0, 0.31]` depending on which example it drew. Four examples cost 1.5 s (pilot) and
4.2 s (main) of CPU per construction and bring the realised pooled rate to 0.00545 and 0.02498, both
inside the band. That is `ScmdConfig.r9_cal_examples`, and it is the one number in this file that
was chosen by measuring the alternatives.

WHAT S10 SHOULD CALL
────────────────────
`encode()` once per example and `decode()` per denoising step. `forward()` is `encode`+`decode` and
exists for the single-shot case; a repair loop that calls it four times re-encodes `BASE` four times
for nothing, and `BASE` is 5,120 of the 5,248 memory positions.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Any, Final

import torch
import torch.nn.functional as F
from torch import Tensor, nn

from scmd.common.schemas import K_MAX, LP, LT, LY, MASK_ID, N_SPECIAL, out_dim
from scmd.model.encoder import Encoded, SetEncoder
from scmd.model.heads import (
    PointerHead,
    apply_output_constraints,
    exchangeable_pointer_mass,
    pointer_argmax_rate,
    pointer_mass,
    r9_calibrate,
    split_ptr_in_ids,
)
from scmd.model.layers import DecoderLayer


@dataclass(frozen=True)
class ScmdConfig:
    """Everything that defines a model. Frozen and hashable, so a run config can carry it verbatim.

    `causal` is the AR arm. It is last in the field order and it is the only field §9's matched
    baseline is permitted to differ in — `matched_ar()` is the only supported way to build the other
    arm, and it does exactly `replace(self, causal=True)`.
    """

    vocab_size: int
    d: int
    h: int
    n_enc: int
    n_dec: int
    lt: int = LT
    ly: int = LY
    lp: int = LP
    k_max: int = K_MAX
    #: Truncated-normal-free `N(0, init_std)` on every `Embedding` and bias-free `Linear`. 0.02 is
    #: GPT-2's value and is what the skeleton's counts were produced under; it is named here because
    #: R9's calibration is relative to the vocab logits' scale, which this sets.
    init_std: float = 0.02
    #: Disclosed deviation from the skeleton — see the module docstring. `False` reproduces its exact
    #: geometry, at the cost of making the R9 band depend on `n_enc`.
    enc_final_norm: bool = True
    #: R9 (fix 6). `False` leaves both knobs neutral and still reports the realised figures.
    r9_calibrate: bool = True
    #: Target pointer MASS as a multiple of `K/(V+K)`. `1.0` is the exchangeable point and the
    #: centre of `[S9.thresholds]`'s `[0.5, 2.0]` band.
    r9_target_ratio: float = 1.0
    #: Target pointer ARGMAX rate as a multiple of `K/(V+K)`, the second pre-registered band. Also
    #: the exchangeable point: at init the pointer half should hold the mass it would hold if the
    #: `V + K` logits were interchangeable, AND win at the rate it would win at.
    r9_target_argmax_ratio: float = 1.0
    #: EXAMPLES in the calibration batch, not positions. 4 rather than 1, and the reason is measured:
    #: at init the argmax rate is an EXAMPLE-level property, because the rank-1 common term shifts a
    #: whole example's pointer logits at once. Over 32 fresh pilot examples the per-example rate has
    #: median 0.0000 and max 0.1198 **[m]** — so a one-example calibration solves against a sample
    #: that has no across-example variation at all, and the realised pooled rate then lands anywhere
    #: from 0.0 to 0.31. 4 examples costs 1.5 s (pilot) / 4.2 s (main) of CPU per construction and
    #: brings the realised pooled rate to 0.00545 / 0.02498, both inside `[2e-4, 0.30]`.
    r9_cal_examples: int = 4
    #: Seeds parameter init AND the calibration batch, so construction is reproducible end to end.
    init_seed: int = 0
    causal: bool = False

    def __post_init__(self) -> None:
        if self.d % self.h:
            raise ValueError(f"d ({self.d}) must be divisible by h ({self.h})")
        if self.k_max < 1:
            raise ValueError(f"k_max must be >= 1, got {self.k_max}")
        if self.r9_cal_examples < 1:
            raise ValueError(f"r9_cal_examples must be >= 1, got {self.r9_cal_examples}")
        if self.vocab_size <= N_SPECIAL:
            raise ValueError(f"vocab_size {self.vocab_size} must exceed the {N_SPECIAL} specials")

    @property
    def out_dim(self) -> int:
        """`V + K` — §5.3's augmented output space. One definition, in `scmd.common.schemas`."""
        return out_dim(self.vocab_size, self.k_max)

    @property
    def mem_len(self) -> int:
        """`Lt + K·Lp` cross-attention keys per example. 5,248 at the shipped geometry."""
        return self.lt + self.k_max * self.lp

    def matched_ar(self) -> ScmdConfig:
        """§9's baseline: the same model with a causal decoder. The ONLY permitted difference."""
        return replace(self, causal=True)

    def expected_params(self) -> int:
        """The parameter count as a formula, checked against the built module.

        Stated rather than measured so that an accidental extra parameter — a bias someone re-enabled,
        a second positional table — fails a test instead of quietly widening the model that §9's
        "same parameter count" claim is about.
        """
        d, dd = self.d, self.d * self.d
        emb = d * (self.vocab_size + max(self.lt, self.lp) + self.ly + 2)
        enc = self.n_enc * (4 * d + 12 * dd)
        dec = self.n_dec * (6 * d + 16 * dd)
        norms = (2 * d if self.enc_final_norm else 0) + 2 * d
        #: `+ 1` is `PointerHead.balance`, R9's scalar vocab-vs-pointer balance term.
        return emb + enc + dec + norms + 3 * dd + 1


#: §5.4's two tiers. `V` differs because §8.2 pairs the pilot with ms16k and §8.1 the main run with
#: ms32k; everything else is width and depth.
PILOT: Final[ScmdConfig] = ScmdConfig(vocab_size=16384, d=512, h=8, n_enc=4, n_dec=6)
MAIN: Final[ScmdConfig] = ScmdConfig(vocab_size=32768, d=768, h=12, n_enc=6, n_dec=8)
#: Structurally identical, width-reduced. Every property this stage gates — invariance, padding,
#: the `-inf` rules, the `K` axis — is structural and holds at any width, so the fast tier exercises
#: them here and the `cpu`/`gpu` tiers confirm at `PILOT`. Full `Lp` and full `K_MAX` deliberately:
#: those two are the axes the properties are ABOUT, so they are the two that are never reduced.
#:
#: `d = 48` rather than 64 is not arbitrary: `d == K_MAX` makes `k_axis_offenders` report every
#: parameter in the model, because a `d x d` matrix genuinely does have an axis of length `K`. The
#: check is right and the config was wrong — a reduced config must not collide with the constant the
#: reduced config exists to test.
SMALL: Final[ScmdConfig] = ScmdConfig(vocab_size=2048, d=48, h=4, n_enc=2, n_dec=2,
                                      lt=20, ly=36, lp=LP, k_max=K_MAX)
#: The 200-permutation sweep's config: `SMALL` with narrow slots, so 201 examples of `Lt + K·Lp`
#: memory fit one fp64 forward pass. Invariance does not depend on `Lp` or on `K` — `SMALL` runs the
#: same assertions at full `Lp` and full `K_MAX`, with fewer permutations. `lt`, `ly` and `lp` are
#: all chosen away from `k_max = 16` for the same reason `SMALL`'s `d` is chosen away from 64.
PERM: Final[ScmdConfig] = replace(SMALL, lt=12, ly=36, lp=14, k_max=16)

TIERS: Final[Mapping[str, ScmdConfig]] = {"pilot": PILOT, "main": MAIN,
                                          "small": SMALL, "perm": PERM}


class Scmd(nn.Module):
    """§5's architecture. `forward` returns `(B, Ly, V + K)` logits over the augmented output space.

    Masks are REQUIRED keyword arguments throughout. GAP-M3-001 was not a missing capability — the
    skeleton's attention already accepted a key-padding mask — it was four call sites taking a
    default, so there is no default here to take.
    """

    def __init__(self, cfg: ScmdConfig) -> None:
        super().__init__()
        self.cfg = cfg
        self.encoder = SetEncoder(vocab_size=cfg.vocab_size, d=cfg.d, h=cfg.h,
                                  n_layers=cfg.n_enc, lt=cfg.lt, lp=cfg.lp,
                                  final_norm=cfg.enc_final_norm)
        self.pos_dec = nn.Embedding(cfg.ly, cfg.d)
        self.dec = nn.ModuleList([DecoderLayer(cfg.d, cfg.h, causal=cfg.causal)
                                  for _ in range(cfg.n_dec)])
        self.nf = nn.LayerNorm(cfg.d)
        self.ptr = PointerHead(cfg.d)
        #: What the R9 calibration did. Populated by `_init_parameters`; read by the report.
        self.r9_calibration: dict[str, float] = {}
        self._init_parameters()

    # ── construction ─────────────────────────────────────────────────────────────────────────────
    def _init_parameters(self) -> None:
        """`N(0, init_std)` on every weight matrix and embedding, off a seeded CPU generator.

        LayerNorm keeps torch's `(1, 0)`. The generator is explicit rather than a global
        `manual_seed` because a model built inside a training script must not depend on how many
        random numbers the script drew before it — §9's two arms are supposed to differ in one flag,
        and "the AR arm was constructed second" is not that flag.
        """
        gen = torch.Generator(device="cpu").manual_seed(int(self.cfg.init_seed))
        for _, p in sorted(self.named_parameters(), key=lambda kv: kv[0]):
            if p.dim() >= 2:
                with torch.no_grad():
                    p.normal_(0.0, self.cfg.init_std, generator=gen)
        self.r9_calibration = self._calibrate_pointer(gen)

    def _calibration_batch(self, gen: torch.Generator) -> dict[str, Tensor]:
        """A seeded synthetic batch at the SHIPPED `K`, `Lt` and `Lp`, over `r9_cal_examples`.

        THREE SIZING DECISIONS, ALL MEASURED RATHER THAN CHOSEN:

        * **Full `K` and full `Lp`.** An earlier version reduced `K` to 8 to save a second, and the
          reduction did not transfer: the argmax rate it produced at `K = 64` was 0 over 12,288
          positions at the main tier. Pointer logits are correlated across slots (cosine 0.97), so
          `max` over 64 depends on `K` in a way their standard deviation does not show.
        * **Several EXAMPLES, `Ly` reduced to keep the position count.** The argmax rate is an
          example-level property at init — per-example median 0.0000, max 0.1198 over 32 fresh pilot
          examples **[m]** — so one example gives a sample with no across-example variation and a
          realised rate anywhere in `[0.0, 0.31]`. `r9_cal_examples` carries the numbers.
        * **Every slot real.** Absent slots are `-inf`, so including them would make the solved
          balance depend on how much padding the calibration batch happened to carry.

        `y_noisy` is entirely `<mask>` — the `t = 1` endpoint, where every reverse trajectory starts
        and where the pointer head's competitiveness actually matters.
        """
        cfg = self.cfg
        b, k = cfg.r9_cal_examples, cfg.k_max
        ly = max(1, min(cfg.ly, -(-cfg.ly // b)))       # ceil-divide: b·ly ≈ Ly positions in total
        lo, hi = N_SPECIAL, cfg.vocab_size

        def ids(*shape: int) -> Tensor:
            return torch.randint(lo, hi, shape, generator=gen, dtype=torch.long)

        lens = torch.randint(max(1, cfg.lp // 2), cfg.lp + 1, (b, k), generator=gen)
        return {
            "target": ids(b, cfg.lt),
            "target_mask": torch.ones(b, cfg.lt, dtype=torch.bool),
            "premise": ids(b, k, cfg.lp),
            "premise_len": lens.to(torch.long),
            "premise_mask": torch.ones(b, k, dtype=torch.bool),
            "y_noisy": torch.full((b, ly), MASK_ID, dtype=torch.long),
        }

    def _calibrate_pointer(self, gen: torch.Generator) -> dict[str, float]:
        """Fix 6: solve `(ptr_q` scale, `balance)` against BOTH pre-registered R9 bands at once.

        ONE encoder pass and one decoder pass. The decoder hidden state is cached across the two
        logit evaluations (before and after) because only the pointer head's output changes —
        re-running the decoder to observe a change in `ptr_q` would re-derive a quantity that did not
        move.

        Returns the record the report reads. `r9_calibrate = False` records the same fields with both
        knobs neutral, so "did not calibrate" and "calibrated to no change" are distinguishable in
        committed evidence rather than only in the config.
        """
        cfg = self.cfg
        batch = self._calibration_batch(gen)
        with torch.no_grad():
            enc = self.encode(batch["target"], batch["premise"],
                              target_mask=batch["target_mask"],
                              premise_len=batch["premise_len"],
                              premise_mask=batch["premise_mask"])
            x = self._decoder_hidden(enc, batch["y_noisy"])
            vocab_logits = F.linear(x, self.encoder.emb.weight)
            ptr_logits = self.ptr.logits(x, enc.pooled, enc.slot_mask)
            k = int(enc.pooled.shape[1])
            exch = exchangeable_pointer_mass(cfg.vocab_size, k)
            before = float(pointer_mass(apply_output_constraints(vocab_logits, ptr_logits),
                                        cfg.vocab_size).mean())
            scale, balance, bracketed = 1.0, 0.0, False
            if cfg.r9_calibrate:
                sol = r9_calibrate(vocab_logits, ptr_logits,
                                   target_mass=cfg.r9_target_ratio * exch,
                                   target_argmax=cfg.r9_target_argmax_ratio * exch)
                scale, balance, bracketed = sol.spread_scale, sol.balance, sol.bracketed
                self.ptr.ptr_q.weight.mul_(scale)
                self.ptr.balance.fill_(balance)
                ptr_logits = self.ptr.logits(x, enc.pooled, enc.slot_mask)
            joint = apply_output_constraints(vocab_logits, ptr_logits)
            after = float(pointer_mass(joint, cfg.vocab_size).mean())
            argmax = float(pointer_argmax_rate(joint, cfg.vocab_size))
        return {"scale": scale, "balance": balance, "bracketed": float(bracketed),
                "mass_before": before, "mass_after": after, "argmax_rate": argmax,
                "target_mass": cfg.r9_target_ratio * exch,
                "target_argmax": cfg.r9_target_argmax_ratio * exch,
                "cal_k": float(k), "cal_positions": float(batch["y_noisy"].numel()),
                "exchangeable_mass": exch}

    # ── the forward path ─────────────────────────────────────────────────────────────────────────
    def encode(self, target: Tensor, premise: Tensor, *, target_mask: Tensor,
               premise_len: Tensor, premise_mask: Tensor) -> Encoded:
        """The half that does not change between denoising steps. Call it once per repair loop."""
        return self.encoder(target, target_mask, premise, premise_len, premise_mask)

    def decoder_input(self, enc: Encoded, y_noisy: Tensor) -> Tensor:
        """Fix 4, made explicit: what the decoder reads at each of the `Ly` proof positions.

        A vocab id embeds normally. A RESOLVED POINTER id `V + k` embeds as
        `emb(PREMISE_ID) + ptr_in(pooled[k])` — §5.3 states the output space and never states this,
        and every alternative fails a property the rest of the module has: a per-slot input table is
        a `K`-indexed parameter, the raw premise text is the wrong length, and a bare `<premise>`
        token loses which premise, so a repair round cannot read its own previous choice.
        """
        cfg = self.cfg
        if y_noisy.shape[1] > cfg.ly:
            raise ValueError(f"proof block is {y_noisy.shape[1]} positions but Ly is {cfg.ly}")
        tok, slot, is_ptr = split_ptr_in_ids(y_noisy, cfg.vocab_size, cfg.k_max)
        pos = torch.arange(y_noisy.shape[1], device=y_noisy.device)
        x = self.encoder.emb(tok) + self.pos_dec(pos)
        if bool(is_ptr.any()):
            x = x + is_ptr.unsqueeze(-1).to(x.dtype) * self.ptr.input_embedding(enc.pooled, slot)
        return x

    def _decoder_hidden(self, enc: Encoded, y_noisy: Tensor,
                        y_perturb: Tensor | None = None) -> Tensor:
        """The decoder stack's normalised output, `(B, Ly, d)` — everything before either head."""
        x = self.decoder_input(enc, y_noisy)
        if y_perturb is not None:
            # A diagnostic seam, not a modelling feature: it is how the causality test takes
            # d(logits)/d(input) and shows the AR arm's Jacobian is strictly lower-triangular.
            # `plan/P4-model/objective.md` asks for causality "by gradient, not just by behaviour",
            # and behaviour alone cannot distinguish "position 7 does not affect position 3" from
            # "position 7 happened not to change the argmax".
            x = x + y_perturb
        for layer in self.dec:
            x = layer(x, mem=enc.mem, mem_mask=enc.mem_mask)
        return self.nf(x)

    def decode(self, enc: Encoded, y_noisy: Tensor, *,
               y_perturb: Tensor | None = None) -> Tensor:
        """`Encoded` + `(B, Ly)` noisy proof -> `(B, Ly, V + K)` constrained logits."""
        x = self._decoder_hidden(enc, y_noisy, y_perturb)
        # Tied: `F.linear` against the embedding table rather than a second `nn.Linear` whose weight
        # is reassigned. Reassignment works and `parameters()` dedups it, but it leaves a
        # `head.weight` in `named_parameters()` that a reader has to know is not really there.
        vocab_logits = F.linear(x, self.encoder.emb.weight)
        ptr_logits = self.ptr.logits(x, enc.pooled, enc.slot_mask)
        return apply_output_constraints(vocab_logits, ptr_logits)

    def forward(self, target: Tensor, premise: Tensor, y_noisy: Tensor, *,
                target_mask: Tensor, premise_len: Tensor, premise_mask: Tensor,
                y_perturb: Tensor | None = None) -> Tensor:
        """`encode` then `decode`. The three masks have no defaults — that IS GAP-M3-001's fix."""
        enc = self.encode(target, premise, target_mask=target_mask,
                          premise_len=premise_len, premise_mask=premise_mask)
        return self.decode(enc, y_noisy, y_perturb=y_perturb)

    # ── the properties the stage gates ───────────────────────────────────────────────────────────
    def n_params(self) -> int:
        """Trainable parameters, tied weights counted once (torch's `named_parameters` dedups).

        `assert scmd.n_params() == ar.n_params()` is §9's matched-baseline claim reduced to one
        line, and it holds because `causal` reaches a mask and never a shape.
        """
        return sum(p.numel() for p in self.parameters())

    def param_breakdown(self) -> dict[str, int]:
        """Parameter count by top-level submodule, plus `total`.

        `[S9]`'s exit criterion asks for the counts "with a per-submodule breakdown" — because the
        headline moving by 0.6 M means nothing on its own, and moving by 0.6 M *in `ptr`* is fix 4
        arriving exactly where it was predicted to.
        """
        out: dict[str, int] = {}
        for name, p in self.named_parameters():
            out[name.split(".")[0]] = out.get(name.split(".")[0], 0) + p.numel()
        out["total"] = sum(out.values())
        return out

    def k_axis_offenders(self) -> list[str]:
        """Fix 5, reflectively: every parameter or buffer with an axis of length `K`.

        Not "every parameter I remembered to check". A `K`-indexed table is invisible in a forward
        pass — the shapes broadcast, the loss falls — and only shows up as padding invariance
        quietly not holding, which is the property this whole stage exists to establish.

        `d`, `4d` and `max(Lt, Lp)` are all far from `K_MAX = 64` at both shipped tiers; if a future
        config made one of them equal, this would fire, and the right response is to look at the
        parameter rather than to add an exemption.
        """
        k = self.cfg.k_max
        named = list(self.named_parameters()) + list(self.named_buffers())
        return [f"{n}{tuple(t.shape)}" for n, t in named if k in tuple(t.shape)]

    def assert_no_k_axis(self) -> None:
        bad = self.k_axis_offenders()
        if bad:
            raise AssertionError(
                f"parameters with a K={self.cfg.k_max} axis: {bad}. Fix 5 forbids these: a "
                "K-indexed parameter trains at K=64 and silently breaks padding invariance at K=8."
            )

    def summary(self) -> dict[str, Any]:
        """Everything a report row needs about a constructed model, in one JSON-able dict."""
        return {
            "params": self.n_params(),
            "params_m": round(self.n_params() / 1e6, 4),
            "expected_params": self.cfg.expected_params(),
            "breakdown": self.param_breakdown(),
            "k_axis_offenders": self.k_axis_offenders(),
            "mem_len": self.cfg.mem_len,
            "out_dim": self.cfg.out_dim,
            "causal": self.cfg.causal,
            "r9": dict(self.r9_calibration),
        }


def build(tier: str, *, causal: bool = False, **overrides: Any) -> Scmd:
    """`build("pilot")` / `build("pilot", causal=True)` — the two arms, from one name.

    The AR arm goes through `ScmdConfig.matched_ar()` rather than through a keyword on the
    constructor, so "the arms differ in exactly one field" is expressed by the code that builds them
    and not only by a comment.
    """
    if tier not in TIERS:
        raise KeyError(f"unknown tier {tier!r}; known: {sorted(TIERS)}")
    cfg = TIERS[tier]
    if overrides:
        cfg = replace(cfg, **overrides)
    return Scmd(cfg.matched_ar() if causal else cfg)


__all__ = ["MAIN", "PERM", "PILOT", "SMALL", "TIERS", "Encoded", "Scmd", "ScmdConfig", "build"]
