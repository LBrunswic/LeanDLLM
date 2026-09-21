"""P17's optimiser arms: Muon on the hidden matrices, AdamW on everything else — as ONE optimizer.

WHY MUON IS A CANDIDATE AT ALL. `2509.26030` (Wang et al.) finds Muon's advantage over Adam lives in
the attention value/output and FFN matrices and that it "optimizes tail classes more effectively
than Adam" — group-15 extreme-tail accuracy 0.976 against 0.264 on their synthetic task. SCMD's
pointer tokens are ~1% of scored positions and pointer placement at t = 1 is at chance even on
training rows, which is a tail-class failure. `liu2025muon`'s `match_rms_adamw` scaling
(`0.2 · sqrt(max(A, B))`) lets Muon reuse AdamW's learning rate and weight decay, so ONE peak LR and
ONE schedule serve both halves and `Trainer.run_step`'s single `group["lr"] = lr` write stays right.
The countervailing evidence is `marek2025smallbatch` ("at small batch sizes, all optimizers achieve
similar loss", 30M) — Phase 0's GSNR decides whether the arm runs.

WHY ONE OPTIMIZER AND NOT TWO. `scmd.train.ckpt._flatten_optimizer` takes one `state_dict()`, the
trainer writes the LR into `opt.param_groups`, and a checkpoint that carried two optimizers would be
a second checkpoint format. So `HybridMuonAdamW` IS a `torch.optim.Optimizer`: it owns every param
group and the one `state`, and delegates `step()` to a `Muon` and an `AdamW` built over the SAME
group dicts and the SAME state mapping. `load_state_dict` re-points them, because the base class
rebuilds the group dicts on load.

SELECTION IS BY MODULE, NEVER BY NAME. Muon takes the weight of every `nn.Linear` inside the encoder
layer stack and the decoder layer stack (2-D, as `torch.optim.Muon` requires). Embeddings — including
the tied vocab head — positional tables, norms, biases, `ptr.*` (the pointer head and its input
projection) and the final norm stay on AdamW, as `liu2025muon` keeps embeddings and the LM head on
AdamW. The pointer head therefore does NOT move to Muon: the arm changes the representation that
reaches the selection layer, not the selection layer, and that is stated rather than discovered.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any, Final

import torch
from torch import Tensor, nn

#: Keys `TrainConfig.optimizer` accepts.
OPTIMIZERS: Final[tuple[str, ...]] = ("adamw", "muon_hybrid")


def muon_params(model: nn.Module) -> list[Tensor]:
    """The 2-D `nn.Linear` weights owned by the encoder and decoder LAYER STACKS, in module order."""
    out: list[Tensor] = []
    seen: set[int] = set()
    for name, m in model.named_modules():
        if not isinstance(m, nn.Linear):
            continue
        if not (name.startswith("encoder.layers.") or name.startswith("dec.")):
            continue
        w = m.weight
        if w.requires_grad and w.dim() == 2 and id(w) not in seen:
            seen.add(id(w))
            out.append(w)
    return out


class HybridMuonAdamW(torch.optim.Optimizer):
    """Muon (`match_rms_adamw`) on `muon_params(model)`, AdamW on the rest, one `state_dict`."""

    def __init__(self, model: nn.Module, *, lr: float, weight_decay: float,
                 betas: tuple[float, float], eps: float, momentum: float = 0.95,
                 fused: bool | None = None) -> None:
        from scmd.train.loop import param_groups

        mu = muon_params(model)
        mu_ids = {id(p) for p in mu}
        adam_groups = []
        for g in param_groups(model, weight_decay=weight_decay):
            rest = [p for p in g["params"] if id(p) not in mu_ids]
            if rest:
                adam_groups.append({**g, "params": rest})
        groups: list[dict[str, Any]] = []
        if mu:
            groups.append({"params": mu, "weight_decay": float(weight_decay), "scmd_group": "muon"})
        groups += adam_groups
        super().__init__(groups, {"lr": float(lr)})
        if fused is None:
            fused = torch.cuda.is_available() and all(p.is_cuda for p in model.parameters())
        self._hyper = {"lr": float(lr), "betas": tuple(betas), "eps": float(eps),
                       "momentum": float(momentum), "fused": bool(fused),
                       "weight_decay": float(weight_decay)}
        self._build_subs()

    def _build_subs(self) -> None:
        h = self._hyper
        muon_groups = [g for g in self.param_groups if g.get("scmd_group") == "muon"]
        adam_groups = [g for g in self.param_groups if g.get("scmd_group") != "muon"]
        self._muon = (torch.optim.Muon(muon_groups, lr=h["lr"], weight_decay=h["weight_decay"],
                                       momentum=h["momentum"], nesterov=True,
                                       adjust_lr_fn="match_rms_adamw")
                      if muon_groups else None)
        self._adamw = torch.optim.AdamW(adam_groups, lr=h["lr"], betas=h["betas"], eps=h["eps"],
                                        fused=h["fused"])
        # The SAME group dicts (torch appends the dict it is given) and the SAME state mapping.
        for sub in (self._muon, self._adamw):
            if sub is not None:
                sub.state = self.state

    @torch.no_grad()
    def step(self, closure: Any = None) -> Any:
        if closure is not None:
            raise NotImplementedError("HybridMuonAdamW takes no closure")
        if self._muon is not None:
            self._muon.step()
        self._adamw.step()
        return None

    def load_state_dict(self, state_dict: Mapping[str, Any]) -> None:
        super().load_state_dict(state_dict)
        # The base class rebuilt `param_groups` as new dicts and `state` as a new mapping; re-point
        # the delegates at them rather than leaving them stepping the pre-load copies.
        muon_groups = [g for g in self.param_groups if g.get("scmd_group") == "muon"]
        adam_groups = [g for g in self.param_groups if g.get("scmd_group") != "muon"]
        if self._muon is not None:
            self._muon.param_groups = muon_groups
            self._muon.state = self.state
        self._adamw.param_groups = adam_groups
        self._adamw.state = self.state


def build(model: nn.Module, *, optimizer: str, lr: float, weight_decay: float,
          betas: tuple[float, float], eps: float, momentum: float = 0.95,
          fused: bool | None = None) -> torch.optim.Optimizer:
    if optimizer not in OPTIMIZERS:
        raise ValueError(f"optimizer {optimizer!r} must be one of {OPTIMIZERS}")
    return HybridMuonAdamW(model, lr=lr, weight_decay=weight_decay, betas=betas, eps=eps,
                           momentum=momentum, fused=fused)


def sam_perturbation(params: Iterable[Tensor], rho: float, *, adaptive: bool = False
                     ) -> list[Tensor | None]:
    """`foret2021sam`'s ε̂ = ρ g/‖g‖ (ASAM, `kwon2021asam`: ε̂_i = ρ θ_i² g_i / ‖θ ⊙ g‖).

    Computed from the gradients ALREADY in `.grad` — the full accumulated, denominator-normalised
    step gradient — never per micro-batch."""
    ps = list(params)
    if adaptive:
        scaled = [None if p.grad is None else p.detach().abs() * p.grad for p in ps]
    else:
        scaled = [None if p.grad is None else p.grad for p in ps]
    norm = torch.sqrt(sum((s.detach().float().pow(2).sum() for s in scaled if s is not None),
                          torch.zeros((), device=ps[0].device)))
    scale = float(rho) / max(float(norm), 1e-12)
    out: list[Tensor | None] = []
    for p, s in zip(ps, scaled, strict=True):
        if s is None:
            out.append(None)
        elif adaptive:
            out.append((p.detach().abs() * s * scale).detach().clone())
        else:
            out.append((s * scale).detach().clone())
    return out


__all__ = ["OPTIMIZERS", "HybridMuonAdamW", "build", "muon_params", "sam_perturbation"]
