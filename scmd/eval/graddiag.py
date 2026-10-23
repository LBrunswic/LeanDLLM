"""P17 Phase 0: gradient and curvature diagnostics that PREDICT a loss re-weighting before training it.

NOT A GATED MEASUREMENT. Nothing here writes a `measurements.json` or is read by `gates.toml`.

WHY THIS EXISTS
───────────────
Every compared arm reads the same verified pass@k, and the candidate cause is `<pad>` overweight —
91% of the scored decoder positions. But clipping is inactive (pre-clip norm 0.22-0.47 against 1.0)
and AdamW cancels a constant rescale of the loss, so a pad weight can act only through (a) the
DIRECTION of the gradient, coordinate by coordinate, (b) the noise in it, and (c) Adam's `eps`. Each
of those is measurable on a trained checkpoint, and measuring them costs minutes where training an
arm costs hours. So the pad-weight sweep, CART and the learning rate are chosen from these numbers.

THE ONE TRICK: SCHEMES ARE WEIGHT VECTORS OVER ONE FORWARD
─────────────────────────────────────────────────────────
A re-weighted objective is `Σ_i w_i · ce_i / D`, with the same `ce_i` for every weighting of the
same corruption. So ONE forward pass (`MdlmObjective.score_positions`) serves every scheme — the
three class components (content / pointer / tail), each pad weight, each CART `p` — and each scheme
is one `autograd.grad` with `retain_graph`. Every scheme's gradient is therefore taken on the SAME
positions, logits and corruption, which is what makes their cosines comparable at all.

`<eos>` is NOT predictable here: an arm trained with a terminator has a different target, and the
`<eos>` embedding of a checkpoint trained without one is untrained. It is measured by training.

`pad_norm = "content"` (V6 generation 1, the A2 arm) is a DENOMINATOR, so it is one more scheme over
the same forward: `Scheme(kind="pad", pad_norm="content")` divides by `Σ 1/t` over content and
pointer positions only (`scmd.model.objective.PAD_NORMS`). `content_norm_report` is the measurement
the deck pre-registers A2's `clip_norm` from — the median `D_base / D_content` over sampled steps and
the pre-clip gradient norm under both norms — and **A2 must not launch before it is measured**:
content is a minority of the base denominator, so the norm the clip reads grows by `D_base /
D_content` and `clip_norm = 1.0` would fire on most steps. The ratio is a property of the canvas,
which `len_bucket` sizes per micro-batch — ~5x at the v6 arms' 8 x 8, ~8.8x on the full unbucketed
512 canvas (WP-M V06-02; "~11-12% / ~7x" was the unbucketed figure) — so it is measured at the
config's micro-batch. `tools/measure/pad_norm_content.py` is the entry point.

THE ESTIMATORS (each cited where it is implemented)
──────────────────────────────────────────────────
  D1  class/scheme gradients, norms, cosines — and the Adam-preconditioned direction
      `u = G / (sqrt(v̂_scheme) + eps)`, with `v̂_scheme = v̂_ckpt · S_scheme / S_base` per coordinate
      (the checkpoint's second moment re-scaled by how the scheme changes the gradient's second
      moment), so a coordinate the scheme mostly SILENCES is renormalised by Adam, as it would be.
  D2  gradient noise scale, `mccandlish2018noisescale` App. A.1's unbiased two-batch estimator.
  D3  GSNR per parameter group, `liu2020gsnr` Eq. 2 over small-batch gradients.
  D4  top eigenvalue of H and of the Adam-preconditioned `P^-1/2 H P^-1/2` by power iteration,
      compared with `38/η` (`cohen2022adaptive`, β1 = 0.9) and `2/η`.
  D5  line probe along the checkpoint's own Adam update.
  D6  Adam-state readout: update RMS, eps-dominated fraction, β2 half-life.
  D7  SAM sharpness gap `L(θ + ρ g/‖g‖) − L(θ)` (`foret2021sam`).
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Mapping, Sequence
from contextlib import nullcontext
from dataclasses import dataclass, field
from typing import Any

import torch
from torch import Tensor, nn

from scmd.model.objective import (
    CLASS_CONTENT,
    CLASS_EOS,
    CLASS_POINTER,
    CLASS_TAIL,
    MdlmObjective,
    ScoredPositions,
    cart_weights,
)

#: Parameter groups, by ownership. `emb` is the tied vocab head; `ptr` the pointer head.
GROUPS: tuple[str, ...] = ("emb", "pos", "enc_mat", "enc_vec", "dec_mat", "dec_vec", "ptr")


def group_of(name: str, p: Tensor) -> str:
    if name.startswith("encoder.emb."):
        return "emb"
    if name.startswith(("encoder.pos_enc.", "encoder.seg.", "pos_dec.")):
        return "pos"
    if name.startswith("ptr."):
        return "ptr"
    vec = p.dim() < 2
    if name.startswith("encoder."):
        return "enc_vec" if vec else "enc_mat"
    return "dec_vec" if vec else "dec_mat"


def named_trainable(model: nn.Module) -> list[tuple[str, Tensor]]:
    return [(n, p) for n, p in model.named_parameters() if p.requires_grad]


# ══ schemes ══════════════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class Scheme:
    """A per-position weighting over one `ScoredPositions`, plus the denominator training divides by.

    `kind`:
      * `class`  — base `1/t` weight on the named classes only (a gradient COMPONENT, not an objective);
      * `pad`    — `inv_t` with the tail multiplied by `pad_weight`, denominator per `pad_norm`;
      * `cart`   — CART with `cart_p`, tail multiplied by `pad_weight`, denominator per `pad_norm`.
    """

    name: str
    kind: str
    classes: tuple[int, ...] = ()
    pad_weight: float = 1.0
    pad_norm: str = "base"
    cart_p: float = 0.0
    cart_prefix: bool = True

    def weights(self, s: ScoredPositions, inv_t: Tensor) -> tuple[Tensor, Tensor]:
        """`(loss weights, denominator weights)` over the flat masked positions."""
        if self.kind == "class":
            keep = torch.zeros_like(s.classes, dtype=torch.bool)
            for c in self.classes:
                keep |= s.classes == c
            w = torch.where(keep, inv_t, torch.zeros_like(inv_t))
            return w, inv_t
        if self.kind == "cart":
            masked = s.corruption.masked
            base = cart_weights(masked.to(inv_t.device), self.cart_p, prefix=self.cart_prefix
                                ).reshape(-1)[masked.reshape(-1).to(inv_t.device)].to(inv_t.dtype)
        elif self.kind == "pad":
            base = inv_t
        else:
            raise ValueError(f"unknown scheme kind {self.kind!r}")
        cw = torch.where(s.classes == CLASS_TAIL, torch.full_like(base, self.pad_weight),
                         torch.ones_like(base))
        lw = base * cw
        if self.pad_norm == "content":
            # The rule `MdlmObjective.fold` applies, mirrored: content + pointer only, `<eos>` out.
            keep = (s.classes == CLASS_CONTENT) | (s.classes == CLASS_POINTER)
            return lw, torch.where(keep, base, torch.zeros_like(base))
        if self.pad_norm == "weighted":
            return lw, lw
        if self.pad_norm != "base":
            raise ValueError(f"unknown pad_norm {self.pad_norm!r}")
        return lw, base


def default_schemes(pad_weights: Sequence[float] = (1.0, 0.3, 0.1, 0.03, 0.01),
                    cart_ps: Sequence[float] = (0.05, 0.1, 0.2, 0.5)) -> list[Scheme]:
    out = [Scheme("base", "pad"),
           Scheme("class:content", "class", classes=(CLASS_CONTENT, CLASS_EOS)),
           Scheme("class:pointer", "class", classes=(CLASS_POINTER,)),
           Scheme("class:tail", "class", classes=(CLASS_TAIL,))]
    for w in pad_weights:
        if w != 1.0:
            out.append(Scheme(f"pad:w={w:g}", "pad", pad_weight=w))
            out.append(Scheme(f"pad:w={w:g}:weighted", "pad", pad_weight=w, pad_norm="weighted"))
        # The content-normed denominator, at every pad weight INCLUDING 1 (it is a denominator
        # choice, not a tail weight): `tools/p17_rules.py` reads schemes by name, so this is additive.
        out.append(Scheme(f"pad:w={w:g}:content", "pad", pad_weight=w, pad_norm="content"))
    for p in cart_ps:
        out.append(Scheme(f"cart:p={p:g}", "cart", cart_p=p))
    return out


# ══ accumulation ═════════════════════════════════════════════════════════════════════════════════
@dataclass
class Moments:
    """Per-coordinate first and second moments of one scheme's SMALL-batch normalised gradient,
    plus the two-batch noise-scale sums per group."""

    g_sum: list[Tensor]
    g2_sum: list[Tensor]
    n_small: int = 0
    small_sq: dict[str, float] = field(default_factory=dict)     # Σ |g_small|² per group
    big_sq: dict[str, float] = field(default_factory=dict)       # Σ |g_big|² per group
    n_big: int = 0
    raw_sum: list[Tensor] = field(default_factory=list)          # Σ G (unnormalised) over all
    denom_sum: float = 0.0
    norm_sq_big: list[float] = field(default_factory=list)       # |g_big|² total, per big batch


def _zeros_like(params: Sequence[Tensor], dtype: torch.dtype = torch.float32) -> list[Tensor]:
    return [torch.zeros_like(p, dtype=dtype) for p in params]


@dataclass
class Accumulator:
    """Running sums per scheme. Memory is `(2 + [first moment]) x params x 4 B` per scheme, so the
    per-coordinate FIRST moment (GSNR's only use) is kept for `first_moment_for` alone, and `store`
    can put every sum on the CPU for a 16 GB card."""

    names: list[str]
    params: list[Tensor]
    schemes: list[Scheme]
    second_moments: bool = True
    first_moment_for: tuple[str, ...] = ("base",)
    store: Any = None
    moments: dict[str, Moments] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.groups = [group_of(n, p) for n, p in zip(self.names, self.params, strict=True)]
        dev = self.store

        def zeros() -> list[Tensor]:
            return [torch.zeros(p.shape, dtype=torch.float32,
                                device=p.device if dev is None else dev) for p in self.params]
        for s in self.schemes:
            self.moments[s.name] = Moments(
                g_sum=zeros() if s.name in self.first_moment_for else [],
                g2_sum=zeros() if self.second_moments else [],
                raw_sum=zeros())

    def _group_sq(self, grads: Sequence[Tensor]) -> dict[str, float]:
        out: dict[str, float] = {}
        for g, grp in zip(grads, self.groups, strict=True):
            out[grp] = out.get(grp, 0.0) + float(g.double().pow(2).sum())
        return out

    def add_big(self, smalls: Iterable[dict[str, tuple[list[Tensor], float]]]) -> None:
        """One big batch = several small ones. Each small maps scheme -> (raw gradient Σw·∇ce, D).

        `smalls` is CONSUMED LAZILY and each small is released before the next is drawn: pass a
        generator. Materialising a big batch's smalls first holds `smalls x schemes x params` of
        gradients at once — 8 x 16 x 188 MB ≈ 24 GB at pilot size, which is exactly how the first
        live Phase-0 launch OOMed on both 4090s."""
        big_raw: dict[str, list[Tensor]] = {}
        big_den: dict[str, float] = {}
        for small in smalls:
            for name, (raw, den) in small.items():
                m = self.moments[name]
                g = [r / den for r in raw]
                if m.g_sum:
                    for acc, x in zip(m.g_sum, g, strict=True):
                        acc.add_(x.to(acc.device))
                if self.second_moments:
                    for acc, x in zip(m.g2_sum, g, strict=True):
                        acc.add_((x * x).to(acc.device))
                for acc, x in zip(m.raw_sum, raw, strict=True):
                    acc.add_(x.to(acc.device))
                m.denom_sum += den
                m.n_small += 1
                for grp, v in self._group_sq(g).items():
                    m.small_sq[grp] = m.small_sq.get(grp, 0.0) + v
                if name not in big_raw:
                    big_raw[name] = [r.to(acc.device, copy=True) for r, acc in zip(raw, m.raw_sum, strict=True)]
                    big_den[name] = den
                else:
                    for acc, x in zip(big_raw[name], raw, strict=True):
                        acc.add_(x.to(acc.device))
                    big_den[name] += den
            del small
        for name, raw in big_raw.items():
            m = self.moments[name]
            g = [r / big_den[name] for r in raw]
            sq = self._group_sq(g)
            for grp, v in sq.items():
                m.big_sq[grp] = m.big_sq.get(grp, 0.0) + v
            m.norm_sq_big.append(sum(sq.values()))
            m.n_big += 1


# ══ gradients on one small batch ═════════════════════════════════════════════════════════════════
def scheme_gradients(model: nn.Module, objective: MdlmObjective, batch: Mapping[str, Any],
                     params: Sequence[Tensor], schemes: Sequence[Scheme], *,
                     corruption: Any = None, autocast: Any = None,
                     stats: dict[str, float] | None = None
                     ) -> dict[str, tuple[list[Tensor], float]]:
    """ONE forward, one `autograd.grad` per scheme. Returns `scheme -> (Σ_i w_i ∇ce_i, Σ denom_w)`.

    `objective` must be the DEFAULT objective (inv_t, no class weight): its `score_positions`
    supplies the shared `ce_i`; each scheme supplies its own weights."""
    ctx = autocast if autocast is not None else nullcontext()
    with ctx:
        s = objective.score_positions(model, batch, corruption=corruption)
    inv_t = objective.schedule.weight(s.t_pos).to(s.losses.dtype)
    if stats is not None:
        lw = (s.losses.detach() * inv_t).double()
        for c, nm in ((CLASS_CONTENT, "content"), (CLASS_POINTER, "pointer"), (CLASS_EOS, "eos"),
                      (CLASS_TAIL, "tail")):
            sel = s.classes == c
            stats[f"mass_{nm}"] = stats.get(f"mass_{nm}", 0.0) + float(lw[sel].sum())
            stats[f"weight_{nm}"] = stats.get(f"weight_{nm}", 0.0) + float(inv_t[sel].double().sum())
            stats[f"n_{nm}"] = stats.get(f"n_{nm}", 0.0) + float(sel.sum())
    out: dict[str, tuple[list[Tensor], float]] = {}
    for i, sc in enumerate(schemes):
        lw, dw = sc.weights(s, inv_t)
        loss = (s.losses * lw.detach()).sum()
        last = i == len(schemes) - 1
        grads = torch.autograd.grad(loss, list(params), retain_graph=not last, allow_unused=True)
        grads = [torch.zeros_like(p) if g is None else g.detach().float()
                 for g, p in zip(grads, params, strict=True)]
        out[sc.name] = (grads, float(dw.detach().double().sum()))
    return out


def content_norm_report(model: nn.Module, objective: MdlmObjective,
                        steps: Iterable[Sequence[Mapping[str, Any]]], params: Sequence[Tensor], *,
                        pad_weight: float, autocast: Any = None) -> dict[str, Any]:
    """`D_base / D_content` and the pre-clip gradient norm under both denominators, per STEP.

    `steps` is an iterable of steps, each a sequence of micro-batches — the unit the clip reads,
    since `Trainer.run_step` sums `Σ_m ∇S_m` and `Σ_m D_m` over the micro-batches before scaling by
    `1 / Σ D` and taking the norm. The numerator is the same under both norms (`pad_weight` on the
    tail, 1 elsewhere), so per step `‖g‖_content = ‖g‖_base · D_base / D_content` exactly, and the
    two norms are reported beside the ratio rather than derived from it so a reader can check.
    Median over steps, because the ratio's distribution has a tail (a step with little content).

    `tail_only_micro` counts micro-batches whose content denominator was 0 — the case
    `LossTerms.check` admits under `content` — and `n_steps_zero_content` the steps that would be
    refused as `empty_step`.
    """
    import statistics

    schemes = [Scheme("base", "pad", pad_weight=pad_weight, pad_norm="base"),
               Scheme("content", "pad", pad_weight=pad_weight, pad_norm="content")]
    per: list[dict[str, Any]] = []
    tail_only = 0
    for micros in steps:
        g_sum: list[Tensor] | None = None
        d_base = d_content = 0.0
        n_micro = 0
        for b in micros:
            out = scheme_gradients(model, objective, b, params, schemes, autocast=autocast)
            (g_b, db), (g_c, dc) = out["base"], out["content"]
            for x, y in zip(g_b, g_c, strict=True):
                if not torch.equal(x, y):
                    raise ValueError("the two norms must share the numerator; they do not")
            g_sum = g_b if g_sum is None else [x + y for x, y in zip(g_sum, g_b, strict=True)]
            d_base += db
            d_content += dc
            n_micro += 1
            tail_only += int(dc == 0.0)
        assert g_sum is not None
        gnorm = _norm(g_sum)
        per.append({"d_base": d_base, "d_content": d_content, "n_micro": n_micro,
                    "ratio": d_base / d_content if d_content > 0 else float("inf"),
                    "grad_norm_preclip_base": gnorm / d_base if d_base > 0 else float("nan"),
                    "grad_norm_preclip_content": gnorm / d_content if d_content > 0
                    else float("inf")})
    finite = [r for r in per if math.isfinite(r["ratio"])]
    med = statistics.median
    return {
        "pad_weight": float(pad_weight), "n_steps": len(per),
        "n_steps_zero_content": len(per) - len(finite), "tail_only_micro": tail_only,
        "median_ratio_d_base_over_d_content": med(r["ratio"] for r in finite) if finite else None,
        "median_grad_norm_preclip": {
            "base": med(r["grad_norm_preclip_base"] for r in per) if per else None,
            "content": med(r["grad_norm_preclip_content"] for r in finite) if finite else None},
        "per_step": per,
    }


# ══ reductions ═══════════════════════════════════════════════════════════════════════════════════
def _cos(a: Sequence[Tensor], b: Sequence[Tensor]) -> float:
    dot = sum(float((x.double() * y.double()).sum()) for x, y in zip(a, b, strict=True))
    na = math.sqrt(sum(float(x.double().pow(2).sum()) for x in a))
    nb = math.sqrt(sum(float(y.double().pow(2).sum()) for y in b))
    return dot / (na * nb) if na > 0 and nb > 0 else float("nan")


def _norm(a: Sequence[Tensor]) -> float:
    return math.sqrt(sum(float(x.detach().double().pow(2).sum()) for x in a))


def noise_scale(m: Moments, b_small: int, b_big: int) -> dict[str, dict[str, float]]:
    """`mccandlish2018noisescale` App. A.1: unbiased |G|² and tr Σ from two batch sizes, then
    `B_simple = tr Σ / |G|²` as a ratio of means (the ratio of per-batch estimates is biased)."""
    out: dict[str, dict[str, float]] = {}
    if m.n_small == 0 or m.n_big == 0:
        return out
    groups = sorted(set(m.small_sq) | {"__all__"})
    for grp in groups:
        if grp == "__all__":
            s_sq = sum(m.small_sq.values()) / m.n_small
            b_sq = sum(m.big_sq.values()) / m.n_big
        else:
            s_sq = m.small_sq[grp] / m.n_small
            b_sq = m.big_sq.get(grp, 0.0) / m.n_big
        g2 = (b_big * b_sq - b_small * s_sq) / (b_big - b_small)
        tr = (s_sq - b_sq) / (1.0 / b_small - 1.0 / b_big)
        out[grp] = {"G2": g2, "trSigma": tr,
                    "B_simple": tr / g2 if g2 > 0 else float("inf")}
    return out


def gsnr(m: Moments, groups: Sequence[str]) -> dict[str, dict[str, float]]:
    """`liu2020gsnr` Eq. 2 per coordinate over the small-batch gradients: mean² / var. Reported per
    group as the median over coordinates and as the ratio of sums Σmean² / Σvar."""
    out: dict[str, dict[str, float]] = {}
    if m.n_small < 2 or not m.g2_sum or not m.g_sum:
        return out
    n = m.n_small
    per: dict[str, list[Tensor]] = {}
    sums: dict[str, list[float]] = {}
    for g1, g2, grp in zip(m.g_sum, m.g2_sum, groups, strict=True):
        mean = g1.double() / n
        var = (g2.double() / n - mean * mean).clamp_min(0.0) * n / (n - 1)
        r = mean * mean / var.clamp_min(1e-30)
        flat = r.reshape(-1)
        if flat.numel() > 200_000:
            idx = torch.randperm(flat.numel(), generator=torch.Generator().manual_seed(0))[:200_000]
            flat = flat[idx.to(flat.device)]
        per.setdefault(grp, []).append(flat.float().cpu())
        s = sums.setdefault(grp, [0.0, 0.0])
        s[0] += float((mean * mean).sum())
        s[1] += float(var.sum())
    for grp, parts in per.items():
        allr = torch.cat(parts)
        out[grp] = {"median": float(allr.median()), "ratio_of_sums": sums[grp][0] / sums[grp][1]
                    if sums[grp][1] > 0 else float("inf"),
                    "adam_gamma_median": float(torch.sqrt(allr / (1 + allr)).median())}
    return out


@dataclass(frozen=True)
class AdamState:
    """The checkpoint's second moment, bias-corrected, aligned with `named_trainable(model)`."""

    exp_avg: list[Tensor]
    v_hat: list[Tensor]
    beta1: float
    beta2: float
    eps: float
    step: int
    lr: float


def adam_state_from_checkpoint(loaded: Any, model: nn.Module, *, weight_decay: float,
                               device: Any) -> AdamState:
    """Map `opt/<idx>/{exp_avg,exp_avg_sq,step}` onto parameters through `loop.param_groups`'
    order — the order the optimizer was built in and `state_dict` indexed."""
    from scmd.train.loop import param_groups

    groups = param_groups(model, weight_decay=weight_decay)
    meta_groups = loaded.meta.opt_param_groups
    if len(groups) != len(meta_groups):
        raise ValueError(f"{len(groups)} param groups built, checkpoint has {len(meta_groups)}")
    by_id: dict[int, tuple[Tensor, Tensor, float]] = {}
    for g, mg in zip(groups, meta_groups, strict=True):
        if len(g["params"]) != len(mg["params"]):
            raise ValueError("param group sizes disagree with the checkpoint")
        for p, idx in zip(g["params"], mg["params"], strict=True):
            m = loaded.tensors[f"opt/{idx}/exp_avg"].to(device)
            v = loaded.tensors[f"opt/{idx}/exp_avg_sq"].to(device)
            st = loaded.tensors.get(f"opt/{idx}/step")
            if st is None:
                st = loaded.meta.opt_scalars.get(f"opt/{idx}/step", loaded.meta.step)
            by_id[id(p)] = (m, v, float(st))
    b1, b2 = (float(x) for x in meta_groups[0]["betas"])
    eps = float(meta_groups[0]["eps"])
    ms, vs, step = [], [], 0.0
    for _, p in named_trainable(model):
        m, v, st = by_id[id(p)]
        step = st
        ms.append(m.float())
        vs.append(v.float() / (1.0 - b2 ** st))
    return AdamState(exp_avg=ms, v_hat=vs, beta1=b1, beta2=b2, eps=eps, step=int(step),
                     lr=float(loaded.meta.lr))


def predict_schemes(acc: Accumulator, adam: AdamState | None) -> dict[str, dict[str, Any]]:
    """D1/D1b: per scheme, the mean big-batch gradient, its pre-clip norm, and — with Adam state —
    the preconditioned direction's cosine with the base step, with the content-only step and with
    the pointer-only step, and the fraction of coordinates Adam's `eps` would dominate."""
    base = acc.moments["base"]
    content = acc.moments.get("class:content")
    pointer = acc.moments.get("class:pointer")

    def mean_g(m: Moments) -> list[Tensor]:
        return [x / m.denom_sum for x in m.raw_sum]

    gb = mean_g(base)
    u_base = u_content = u_pointer = None
    if adam is not None:
        def precond(m: Moments, g: list[Tensor], rescale: bool) -> list[Tensor]:
            out = []
            for i, (x, v) in enumerate(zip(g, adam.v_hat, strict=True)):
                v = v.to(x.device)
                vv = v
                if rescale and base.g2_sum and m.g2_sum:
                    vv = v * (m.g2_sum[i] / base.g2_sum[i].clamp_min(1e-30))
                out.append(x / (vv.sqrt() + adam.eps))
            return out
        u_base = precond(base, gb, False)
        if content is not None:
            u_content = precond(base, mean_g(content), False)
        if pointer is not None:
            u_pointer = precond(base, mean_g(pointer), False)
    out: dict[str, dict[str, Any]] = {}
    for name, m in acc.moments.items():
        g = mean_g(m)
        row: dict[str, Any] = {
            "grad_norm_mean_big": float(sum(math.sqrt(x) for x in m.norm_sq_big) / len(m.norm_sq_big))
            if m.norm_sq_big else float("nan"),
            "cos_grad_vs_base": _cos(g, gb),
            "grad_norm_share_vs_base": _norm(g) / max(_norm(gb), 1e-30),
        }
        if adam is not None and u_base is not None:
            is_scheme = not name.startswith("class:")
            u = precond(m, g, is_scheme)
            row["cos_update_vs_base"] = _cos(u, u_base)
            if u_content is not None:
                row["cos_update_vs_content"] = _cos(u, u_content)
            if u_pointer is not None:
                row["cos_update_vs_pointer"] = _cos(u, u_pointer)
            if is_scheme and m.g2_sum and base.g2_sum:
                tot = dom = 0
                for i, v in enumerate(adam.v_hat):
                    v = v.to(m.g2_sum[i].device)
                    vv = v * (m.g2_sum[i] / base.g2_sum[i].clamp_min(1e-30))
                    dom += int((vv.sqrt() < 10 * adam.eps).sum())
                    tot += vv.numel()
                row["frac_coords_eps_dominated"] = dom / tot
        out[name] = row
    return out


def adam_readout(adam: AdamState, groups: Sequence[str], tokens_per_step: float) -> dict[str, Any]:
    """D6. Update RMS of `m̂/(sqrt(v̂)+eps)` per group, eps-dominated fraction, β2 half-life."""
    per: dict[str, list[float]] = {}
    for m, v, grp in zip(adam.exp_avg, adam.v_hat, groups, strict=True):
        m_hat = m / (1.0 - adam.beta1 ** adam.step)
        u = m_hat / (v.sqrt() + adam.eps)
        s = per.setdefault(grp, [0.0, 0.0, 0.0])
        s[0] += float(u.double().pow(2).sum())
        s[1] += float((v.sqrt() < 10 * adam.eps).sum())
        s[2] += u.numel()
    half = math.log(0.5) / math.log(adam.beta2) if 0 < adam.beta2 < 1 else float("inf")
    return {"per_group": {g: {"update_rms": math.sqrt(s[0] / s[2]), "frac_eps_dominated": s[1] / s[2]}
                          for g, s in per.items()},
            "beta2": adam.beta2, "beta2_half_life_steps": half,
            "beta2_half_life_tokens": half * tokens_per_step, "lr": adam.lr, "step": adam.step}


# ══ curvature ════════════════════════════════════════════════════════════════════════════════════
LossClosure = Callable[[], Tensor]


def hvp_autograd(loss_fn: LossClosure, params: Sequence[Tensor], v: Sequence[Tensor]) -> list[Tensor]:
    """Exact `H v` by double backward. A parameter a batch never touches (a pointer projection on a
    batch with no pointer label) has no gradient and a zero row of H, so it is excluded from the
    second backward rather than breaking it."""
    loss = loss_fn()
    g = torch.autograd.grad(loss, list(params), create_graph=True, allow_unused=True)
    used = [i for i, x in enumerate(g) if x is not None and x.requires_grad]
    out = [torch.zeros_like(p) for p in params]
    if not used:
        return out
    hv = torch.autograd.grad([g[i] for i in used], [params[i] for i in used],
                             grad_outputs=[v[i] for i in used], allow_unused=True)
    for i, h in zip(used, hv, strict=True):
        if h is not None:
            out[i] = h.detach()
    return out


def hvp_fd(loss_fn: LossClosure, params: Sequence[Tensor], v: Sequence[Tensor], *,
           step: float = 1e-3) -> list[Tensor]:
    """Central finite difference of gradients. Works under compile/flex/bf16, which cannot
    double-backward; validated against `hvp_autograd` before it is trusted.

    The perturbation has ABSOLUTE parameter-space norm `step`. Scaling it to ‖θ‖ (≈300 at pilot
    size) moved the weights far outside the quadratic regime and read λ_H low by 13x in the first
    live smoke; an absolute 1e-3 keeps the difference quotient local while staying well above
    fp32 gradient noise."""
    vn = max(_norm(v), 1e-30)
    eps = step / vn
    with torch.no_grad():
        for p, d in zip(params, v, strict=True):
            p.add_(d, alpha=eps)
    gp = torch.autograd.grad(loss_fn(), list(params), allow_unused=True)
    gp = [torch.zeros_like(p) if g is None else g.detach().double() for g, p in zip(gp, params, strict=True)]
    with torch.no_grad():
        for p, d in zip(params, v, strict=True):
            p.add_(d, alpha=-2 * eps)
    gm = torch.autograd.grad(loss_fn(), list(params), allow_unused=True)
    gm = [torch.zeros_like(p) if g is None else g.detach().double() for g, p in zip(gm, params, strict=True)]
    with torch.no_grad():
        for p, d in zip(params, v, strict=True):
            p.add_(d, alpha=eps)
    return [((a - b) / (2 * eps)).to(p.dtype) for a, b, p in zip(gp, gm, params, strict=True)]


def power_iteration(op: Callable[[list[Tensor]], list[Tensor]], shapes: Sequence[Tensor], *,
                    iters: int = 20, tol: float = 1e-3, seed: int = 0) -> dict[str, Any]:
    """Largest-|λ| eigenvalue of a symmetric operator; if it comes out negative, the largest
    POSITIVE one is found by shifting (`op + |λ| I`) — power iteration converges to magnitude, and a
    negative top-magnitude eigenvalue is not the stability quantity."""
    def run(shift: float) -> tuple[float, int]:
        g = torch.Generator(device="cpu").manual_seed(seed)
        v = [torch.randn(s.shape, generator=g, dtype=torch.float32).to(s.device) for s in shapes]
        nv = _norm(v)
        v = [x / nv for x in v]
        lam, it = 0.0, 0
        for it in range(1, iters + 1):
            hv = op(v)
            if shift:
                hv = [h + shift * x for h, x in zip(hv, v, strict=True)]
            new = sum(float((h.double() * x.double()).sum()) for h, x in zip(hv, v, strict=True))
            nh = _norm(hv)
            if nh == 0:
                return 0.0, it
            v = [h / nh for h in hv]
            if it > 1 and abs(new - lam) <= tol * max(abs(new), 1e-30):
                lam = new
                break
            lam = new
        return lam - shift, it
    lam, it = run(0.0)
    out: dict[str, Any] = {"lambda_top_magnitude": lam, "iters": it}
    if lam < 0:
        pos, it2 = run(abs(lam))
        out.update(lambda_max=pos, iters_shifted=it2)
    else:
        out["lambda_max"] = lam
    return out


def lanczos(op: Callable[[list[Tensor]], list[Tensor]], shapes: Sequence[Tensor], *, steps: int,
            seed: int = 0) -> tuple[list[float], list[float]]:
    """`steps` Lanczos iterations from a Rademacher start: `(alphas, betas)` of the tridiagonal T.

    THREE-TERM RECURRENCE, NO REORTHOGONALISATION, deliberately: only two Krylov vectors are held,
    so the memory is 3 x params rather than `steps` x params (80 x 188 MB at pilot size would not fit
    a 16 GB card). Loss of orthogonality adds ghost copies of converged extreme Ritz values; for a
    DENSITY estimate (`slq_density`) that shifts weight between copies but keeps the node positions,
    which is the standard SLQ practice (`yao2020pyhessian` Algorithm 1 uses the same recurrence)."""
    g = torch.Generator(device="cpu").manual_seed(seed)
    v = [(torch.randint(0, 2, s.shape, generator=g).float() * 2 - 1).to(s.device) for s in shapes]
    nv = _norm(v)
    v = [x / nv for x in v]
    v_prev = [torch.zeros_like(x) for x in v]
    beta = 0.0
    alphas: list[float] = []
    betas: list[float] = []
    for i in range(steps):
        w = op(v)
        alpha = sum(float((a.double() * b.double()).sum()) for a, b in zip(w, v, strict=True))
        w = [a - alpha * b - beta * c for a, b, c in zip(w, v, v_prev, strict=True)]
        alphas.append(alpha)
        beta = _norm(w)
        if i == steps - 1 or beta < 1e-10:
            break
        betas.append(beta)
        v_prev, v = v, [x / beta for x in w]
    return alphas, betas


def slq_density(runs: Sequence[tuple[list[float], list[float]]]) -> dict[str, Any]:
    """Stochastic Lanczos quadrature: per probe, the Ritz values of T and the squared first
    components of its eigenvectors are the nodes and weights of a spectral measure whose weights sum
    to 1; averaged over probes they estimate the eigenvalue density (normalised to 1)."""
    nodes: list[float] = []
    weights: list[float] = []
    for alphas, betas in runs:
        k = len(alphas)
        t = torch.zeros(k, k, dtype=torch.float64)
        for i, a in enumerate(alphas):
            t[i, i] = a
        for i, b in enumerate(betas[:k - 1]):
            t[i, i + 1] = t[i + 1, i] = b
        ev, vec = torch.linalg.eigh(t)
        nodes += ev.tolist()
        weights += (vec[0, :] ** 2 / len(runs)).tolist()
    return {"nodes": nodes, "weights": weights,
            "lambda_max": max(nodes) if nodes else float("nan"),
            "lambda_min": min(nodes) if nodes else float("nan")}


def mass_above(density: Mapping[str, Any], cutoff: float) -> float:
    """Fraction of the spectral measure strictly above `cutoff` (e.g. 38/eta)."""
    return float(sum(w for x, w in zip(density["nodes"], density["weights"], strict=True)
                     if x > cutoff))


def preconditioned(op: Callable[[list[Tensor]], list[Tensor]], v_hat: Sequence[Tensor],
                   eps: float) -> Callable[[list[Tensor]], list[Tensor]]:
    """`x -> P^-1/2 H P^-1/2 x`, `P = diag(sqrt(v̂) + eps)`: symmetric, same spectrum as `P^-1 H`."""
    inv_sqrt = [1.0 / (v.sqrt() + eps).sqrt() for v in v_hat]

    def f(x: list[Tensor]) -> list[Tensor]:
        y = op([a * s for a, s in zip(x, inv_sqrt, strict=True)])
        return [a * s for a, s in zip(y, inv_sqrt, strict=True)]
    return f


def stability_thresholds(lr: float, beta1: float) -> dict[str, float]:
    """`cohen2022adaptive`: Adam's preconditioned sharpness equilibrates at `(2+2β1)/((1−β1)η)`
    (38/η at β1 = 0.9); GD's raw sharpness at `2/η` (`cohen2021eos`)."""
    return {"adam_threshold": (2 + 2 * beta1) / ((1 - beta1) * lr) if lr > 0 else float("inf"),
            "gd_threshold": 2.0 / lr if lr > 0 else float("inf")}


def line_probe(loss_fn: LossClosure, params: Sequence[Tensor], direction: Sequence[Tensor],
               lr: float, multipliers: Sequence[float] = (0, 0.5, 1, 2, 4, 8, 16, 32)
               ) -> dict[str, Any]:
    """D5: `L(θ − α d)` for `α = m·η`, and the vertex of a quadratic fitted to it. A CEILING on the
    step, never a setting (`stepping on the edge`)."""
    losses = []
    with torch.no_grad():
        for mult in multipliers:
            a = mult * lr
            for p, d in zip(params, direction, strict=True):
                p.add_(d, alpha=-a)
            losses.append(float(loss_fn()))
            for p, d in zip(params, direction, strict=True):
                p.add_(d, alpha=a)
    xs = torch.tensor([m * lr for m in multipliers], dtype=torch.float64)
    ys = torch.tensor(losses, dtype=torch.float64)
    coef = torch.linalg.lstsq(torch.stack([xs * xs, xs, torch.ones_like(xs)], 1),
                              ys.unsqueeze(1)).solution.squeeze(1)
    a2, a1 = float(coef[0]), float(coef[1])
    alpha_star = -a1 / (2 * a2) if a2 > 0 else float("inf")
    return {"multipliers": list(multipliers), "losses": losses, "alpha_star": alpha_star,
            "alpha_star_over_lr": alpha_star / lr if lr > 0 else float("inf")}


def sam_gap(loss_fn: LossClosure | Sequence[LossClosure], params: Sequence[Tensor],
            rhos: Sequence[float] = (0.01, 0.05)) -> dict[str, float]:
    """D7: `L(θ + ρ g/‖g‖) − L(θ)`, the first-order SAM sharpness at radius ρ.

    `loss_fn` may be a LIST of per-micro-batch closures whose values sum to the loss; the gradient is
    then accumulated one micro-batch at a time. A single closure over a whole fp32 batch holds every
    micro-batch's activations in one graph — ~25 GB at 32 pilot rows under the MATH kernel, which is
    what OOMed the first Phase-0 probe after its curvature pass."""
    fns = list(loss_fn) if isinstance(loss_fn, (list, tuple)) else [loss_fn]
    g = [torch.zeros_like(p) for p in params]
    l0 = 0.0
    for f in fns:
        lv = f()
        gs = torch.autograd.grad(lv, list(params), allow_unused=True)
        for acc, x in zip(g, gs, strict=True):
            if x is not None:
                acc.add_(x.detach())
        l0 += float(lv.detach())
        del lv, gs
    gn = max(_norm(g), 1e-30)
    out = {"loss": l0}
    with torch.no_grad():
        for rho in rhos:
            for p, d in zip(params, g, strict=True):
                p.add_(d, alpha=rho / gn)
            out[f"gap_rho={rho:g}"] = sum(float(f()) for f in fns) - out["loss"]
            for p, d in zip(params, g, strict=True):
                p.add_(d, alpha=-rho / gn)
    return out


__all__ = ["GROUPS", "Accumulator", "AdamState", "Moments", "Scheme", "adam_readout",
           "adam_state_from_checkpoint", "default_schemes", "group_of", "gsnr", "hvp_autograd",
           "hvp_fd", "lanczos", "line_probe", "mass_above", "named_trainable", "noise_scale", "power_iteration",
           "preconditioned", "predict_schemes", "sam_gap", "scheme_gradients", "slq_density",
           "stability_thresholds"]
