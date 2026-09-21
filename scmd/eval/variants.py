"""The named sampler variants `plan/P8-gate/sampler-screen.md` pre-registered, and nothing else.

WHY THIS TABLE IS HERE AND NOT IN `scmd/model/sample.py`
───────────────────────────────────────────────────────
`sample.py` is R4's critical path. An experiment table on that path is a table that eventually
acquires a row nobody pre-registered, and a module whose diff is scrutinised for the gate is the
wrong place to keep something that changes every afternoon. So the KNOBS live there — as
`SamplerConfig` fields, every one inert at its default — and the COMBINATIONS live here.

WHY IT IS ONE TABLE AND NOT TWO
───────────────────────────────
The Lean-free screen (`tools/measure/sampler_screen.py`) chooses a shortlist; the Lean-verified
stage (`scmd.eval.cli s16-pass1 --sampler-variant`) scores it. If those two resolved names
independently, the winner of the cheap stage and the subject of the expensive one could differ by a
constant nobody would ever see — the expensive stage would confirm a variant that was never
screened, and the screen's table would describe a variant that was never scored. `resolve()` is the
single definition, both callers import it, and `tests/unit/test_eval_variants.py` checks the keys
against the pre-registration fixture so a row cannot be added after the numbers exist.

THE ARMS COLUMN IS PART OF THE PRE-REGISTRATION, NOT A CONVENIENCE
─────────────────────────────────────────────────────────────────
`plan/P8-gate/caveats.md` §20 requires a sampler rule change to land on both arms or neither. Some
of these rules have an AR counterpart (`pad_draw_policy`, `top_p`/`top_k`), one has none at all
(`schedule_domain` — `_quota` is diffusion-only), and one is refused outright on the AR side
(`"remask"`: a left-to-right pass has no later step to defer to). `ar_kwargs` records which, so
"this variant has no AR analogue" is a property of the table rather than something a reader has to
reconstruct from two dataclass signatures.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from scmd.model.sample import ArSampler, ConfidenceSampler, SamplerConfig

__all__ = ["VARIANTS", "arm_variants", "requires_eos_checkpoint", "resolve", "resolve_ar",
           "sampler_for"]


class VariantError(ValueError):
    """A variant name, or an arm for it, that the pre-registration does not carry."""


#: Keyed exactly as `tests/fixtures/sampler_screen_prereg.json`. `scmd` holds `SamplerConfig`
#: keyword arguments; `ar` holds `ArSampler` ones, or `None` where the rule has no AR analogue —
#: which is a disclosure, since a variant that can only be applied to one arm cannot honour the
#: matched-pair rule in the form §20 states it and the report has to say so.
VARIANTS: Final[Mapping[str, dict[str, Any]]] = {
    # ── the null. Present so that "the dispatch is wired" and "the dispatch changed nothing" are
    # ── separable, which is Stage 2's strongest control and costs one run.
    "baseline": {"scmd": {}, "ar": {}},

    # ── A · GAP-M3-005's own two candidates. Bitwise inert at T = 0, both arms.
    "A1_greedy_on_pad_draw": {"scmd": {"pad_draw_policy": "greedy"},
                              "ar": {"pad_draw_policy": "greedy"}},
    "A2_remask_on_pad_draw": {"scmd": {"pad_draw_policy": "remask"}, "ar": None},

    # ── B · the same defect prevented rather than repaired, and the only family that applies to
    # ── both arms identically — which is why §7 prefers it where B and C are close.
    "B1_topk50": {"scmd": {"top_k": 50}, "ar": {"top_k": 50}},
    "B2_topp95": {"scmd": {"top_p": 0.95}, "ar": {"top_p": 0.95}},
    "B3_topp90": {"scmd": {"top_p": 0.90}, "ar": {"top_p": 0.90}},
    #: AN ANCHOR, NOT A CANDIDATE. `top_k = 1` is greedy: it scores perfectly on every splice
    #: statistic and proves nothing, which is why `distinct_frac` is a promotion criterion. It rides
    #: in the table because a screen whose winning criterion can be maximised by a degenerate policy
    #: needs that policy present and visibly rejected.
    "B_anchor_topk1": {"scmd": {"top_k": 1}, "ar": {"top_k": 1}},

    # ── C · does the confidence ordering ever bind? No AR analogue exists: `_quota` is the
    # ── diffusion schedule and a left-to-right pass has no schedule to change.
    "C1_quota_over_eligible": {"scmd": {"schedule_domain": "eligible"}, "ar": None},
    #: The cap is `⌈ly/steps⌉` and `ly` is not known until a batch exists, so it is DERIVED at
    #: resolve time rather than frozen as an integer that would silently stop matching the geometry.
    "C2_cap_per_step": {"scmd": {}, "ar": None, "derive": "cap_per_step"},
    "C3a_conf_thresh_50": {"scmd": {"conf_threshold": 0.50}, "ar": None},
    "C3b_conf_thresh_90": {"scmd": {"conf_threshold": 0.90}, "ar": None},

    # ── D · guidance. The bias moves `greedy`, so it is the only knob that can reach a target
    # ── `gold_path.py` reports as unreachable at every temperature. `pad_logit_bias` exists on
    # ── BOTH samplers precisely so this family keeps a matched-pair story.
    "D1a_pad_bias_1": {"scmd": {"pad_logit_bias": -1.0}, "ar": {"pad_logit_bias": -1.0}},
    "D1b_pad_bias_2": {"scmd": {"pad_logit_bias": -2.0}, "ar": None},
    #: Two decoder passes per step. The unconditional batch is the CALLER's — `scmd.data.ablate`
    #: through `scmd.eval.ablations` — so a driver that resolves this name must supply one or
    #: `ConfidenceSampler.sample` refuses.
    "D2_cfg_base_dropped": {"scmd": {"guidance_scale": 2.0}, "ar": None,
                            "needs_batch_uncond": True},

    # ── E · the sequential-prefix schedule — the maintainer's 2026-08-22 proposal from the ceiling
    # ── review. Both build on C1's eligible domain: while the first ~frac of the proof's estimated
    # ── content is being finalised, one token per step in confidence order; multi-token after.
    # ── No AR analogue exists for the same reason C has none: a left-to-right pass has no
    # ── unmasking schedule to reshape. Pre-registered 2026-08-22, before any E draw exists.
    "E1_seq_prefix_10": {"scmd": {"schedule_domain": "eligible", "seq_prefix_frac": 0.10},
                         "ar": None},
    "E2_seq_prefix_20": {"scmd": {"schedule_domain": "eligible", "seq_prefix_frac": 0.20},
                         "ar": None},
    # ── E3/E4 · the POSITIONAL prefix — added 2026-08-22 (same day, still before any E draw) from
    # ── the maintainer's superposition analysis: at a mode-mixture position the marginal is flat,
    # ── so a CONFIDENCE-ordered prefix commits the tokens the modes agree on and defers the
    # ── mode-DECIDING tokens past the prefix; committing left-to-right spends the sequential
    # ── budget at the proof's head, which is where Lean proof variants diverge. E1/E2 vs E3/E4
    # ── separates "sequentialise early" from "sequentialise where the mode is chosen".
    # ── G · the `<eos>` terminator (P17, 2026-09-16, before any G draw). Only meaningful on a
    # ── checkpoint trained with `objective.eos_terminator`: `<eos>` marks the end, `<pad>` is filler,
    # ── and banning `<pad>` left of the terminator removes the interior-pad splice at its source.
    # ── Both build on C1's eligible domain, the campaign's shipped variant. No AR analogue in P17:
    # ── the AR arm is not trained with a terminator.
    "G1_eos_cut": {"scmd": {"schedule_domain": "eligible", "eos_mode": "cut"}, "ar": None},
    "G2_eos_void": {"scmd": {"schedule_domain": "eligible", "eos_mode": "void"}, "ar": None},
    "E3_seq_prefix_pos_10": {"scmd": {"schedule_domain": "eligible", "seq_prefix_frac": 0.10,
                                      "seq_prefix_order": "position"}, "ar": None},
    "E4_seq_prefix_pos_20": {"scmd": {"schedule_domain": "eligible", "seq_prefix_frac": 0.20,
                                      "seq_prefix_order": "position"}, "ar": None},
}

#: `C2`'s cap is `⌈n0/steps⌉` and `n0` is not known until a batch exists, so it is derived at
#: resolve time from `steps` and the block length rather than frozen as an integer here.
_DERIVATIONS: Final[frozenset[str]] = frozenset({"cap_per_step"})


def _spec(name: str) -> dict[str, Any]:
    if name not in VARIANTS:
        raise VariantError(
            f"unknown sampler variant {name!r}. The table is pre-registered in "
            f"`plan/P8-gate/sampler-screen.md`; adding a row after the numbers exist is the move "
            f"WR-20 refuses. Known: {', '.join(sorted(VARIANTS))}")
    return VARIANTS[name]


def resolve(name: str, *, steps: int, temperature: float, ly: int | None = None) -> SamplerConfig:
    """The diffusion arm's config for a named variant.

    `steps` and `temperature` are supplied by the caller rather than stored in the table because
    they are the RUN's, not the variant's: `[S17.thresholds].denoise_steps` pins the first and
    `EvalProtocol` the second, and a table that carried its own copies would be a second place for
    them to drift from.

    `ly` is needed only by variants whose knob is derived from the block length, and asking for it
    unconditionally would make every caller supply a number most variants ignore.
    """
    spec = _spec(name)
    kwargs = dict(spec["scmd"])
    derive = spec.get("derive")
    if derive == "cap_per_step":
        if ly is None:
            raise VariantError(f"{name} derives its cap from the block length; pass `ly=`")
        kwargs["max_take_per_step"] = -(-int(ly) // int(steps))     # ceil, no float round-trip
    elif derive is not None:                                        # pragma: no cover - guard
        raise VariantError(f"{name} names an unknown derivation {derive!r}; "
                           f"known: {sorted(_DERIVATIONS)}")
    return SamplerConfig(steps=int(steps), temperature=float(temperature), **kwargs)


def resolve_ar(name: str, *, temperature: float) -> dict[str, Any]:
    """The AR arm's `ArSampler` keyword arguments, or a refusal.

    A variant with `ar: None` has NO AR analogue. Returning the baseline there would be the worst
    available behaviour: the run would succeed, produce a plausible number, and silently compare a
    tuned decoder against an untuned one while the artifact recorded both as the same variant.
    """
    spec = _spec(name)
    ar = spec.get("ar")
    if ar is None:
        raise VariantError(
            f"{name} has no AR analogue — it changes the diffusion schedule, which a left-to-right "
            "pass does not have. Scoring the AR arm under it would compare a tuned decoder against "
            "an untuned one; `plan/P8-gate/sampler-screen.md` §7 calls that a tuning asymmetry and "
            "requires it in the headline rather than in a footnote.")
    return {"temperature": float(temperature), **ar}


def arm_variants(arm: str) -> tuple[str, ...]:
    """Every variant that can be run on `arm`, in table order."""
    if arm not in ("scmd", "ar"):
        raise VariantError(f"arm must be 'scmd' or 'ar', got {arm!r}")
    if arm == "scmd":
        return tuple(VARIANTS)
    return tuple(k for k, v in VARIANTS.items() if v.get("ar") is not None)


def sampler_for(name: str, arm: str, *, steps: int, temperature: float,
                ly: int | None = None, policy: Any = None) -> ConfidenceSampler | ArSampler:
    """The built sampler, so a driver never assembles one from a config it half-understands.

    `policy` is P12's seam, passed THROUGH rather than resolved: a denoising policy is not a
    variant knob — it changes no `SamplerConfig` field and nothing in `VARIANTS` describes it — so
    it stays the caller's object and this function only wires it. That keeps the table's meaning
    intact: a row here is a sampler configuration, and `(variant, policy)` is a pair a figure names
    (`plan/P12-rl/caveats.md` §6).

    An AR arm with a policy is REFUSED. `ArSampler` has no demasking order to re-rank — a
    left-to-right pass resolves positions in one fixed sequence — so accepting the argument and
    ignoring it would report a policy-conditioned AR number that no policy touched.
    """
    if arm == "ar":
        if policy is not None:
            raise VariantError(
                "the AR arm takes no denoising policy: `ArSampler` resolves positions "
                "left-to-right, so there is no order for a policy to re-rank. Accepting this "
                "silently would label an untouched arm as policy-conditioned.")
        return ArSampler(**resolve_ar(name, temperature=temperature))
    cfg = resolve(name, steps=steps, temperature=temperature, ly=ly)
    return ConfidenceSampler(cfg, policy=policy)


def requires_eos_checkpoint(name: str) -> bool:
    """Whether this variant's diffusion arm only means something on a checkpoint trained with
    `objective.eos_terminator` (family G). On any other checkpoint `void` bans `<pad>` everywhere
    and `cut` never fires, so a driver must REFUSE the pairing rather than report it."""
    return (_spec(name).get("scmd") or {}).get("eos_mode", "off") != "off"


def needs_batch_uncond(name: str) -> bool:
    """Whether this variant's diffusion arm requires a caller-built unconditional batch."""
    return bool(_spec(name).get("needs_batch_uncond", False))
