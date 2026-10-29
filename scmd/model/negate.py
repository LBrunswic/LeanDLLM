"""WEIGHT NEGATION as a training restart — the `NoT` perturbation, ported to this architecture.

`khalil2025not` — *NoT: Federated Unlearning via Weight Negation*, CVPR 2025 — negates the
parameters of one early layer of a converged model and fine-tunes. (That key is a SHORTHAND, not a
`references/scmd.bib` entry: the library is scoped to `whitepaper.md`'s claims and this paper makes
none of them. `doc/negation-restart.md` carries the reasoning and the source path.) Its
framework asks two things of a perturbation:

    C1  STRONG      — it pushes the parameters far from the optimal set (Thm 2: among perturbations
                      of a layer, negation maximally changes that layer's post-activation output).
    C2  RESILIENT   — it is *layer-wise optimality preserving* (Thm 3) and has Jacobian control
                      (Thm 1), so re-optimisation is fast.

**WHAT THIS MODULE IS FOR IS NOT WHAT THE PAPER MEASURED, AND THAT HAS TO BE SAID FIRST.** Every
table in `khalil2025not` reports a *gap to Retrain*, minimised: the claim is "recovers to the same
optimum, cheaper" (the LWO appendix: CIFAR-10/CNN 82.32% test against Retrain's 82.32%, at
4.51e16 FLOPs against 5.81e16). The question here is whether a negate-and-recover cycle reaches a
*better* optimum than continuing to train — which the paper neither claims nor tested. This module
builds the instrument; `tools/measure/negation_probe.py` measures; nothing here asserts an outcome.

WHY THE QUESTION IS WORTH ASKING HERE. `doc/heldout-curves.md`: the pilot arm's held-out loss
bottoms at 0.223555 at epoch 88, reads 0.225133 at epoch 100, and its late-window slope is
POSITIVE (+1.2447e-04/epoch, t = +12.86) while training loss is still falling. Continuing is
already measured to buy nothing on corpus_v2, so the only way more compute helps is if it changes
basin.

═══ THE THREE TRAPS THIS ARCHITECTURE SETS, ALL EXACT ═══════════════════════════════════════════

`MultiHeadAttention` and `FeedForward` are BIAS-FREE (`layers.py`), so these are identities in
arithmetic, not approximations that a tolerance might hide:

1. **A negation of one attention module is TWO BITS, not a subset of four weights.** With
   `y = o( softmax(QKᵀ/√d) · V )`, `Q = xW_q`, `K = xW_k`, `V = xW_v` and every projection
   bias-free, the effect of negating any `S ⊆ {q, k, v, o}` depends only on

       flip_logits = (q ∈ S) XOR (k ∈ S)          flip_values = (v ∈ S) XOR (o ∈ S)

   because `QKᵀ` sees only the product of the first two signs and the output path only the product
   of the last two. Sixteen subsets, **four distinct perturbations**, and three consequences that
   each cost something if rediscovered:

     * `{}`, `{q,k}`, `{v,o}` and `{q,k,v,o}` are all `(F, F)` — **EXACT no-ops**. "Negate the whole
       attention sublayer" is the most natural reading of the paper's recipe and is a perfect
       identity here. This is the transformer form of the paper's own footnote about a convolution
       and its normalisation cancelling.
     * **negating `q` and negating `k` are the SAME perturbation**, as are `v` and `o`; so
       `{q,v}` and `{k,v}` are one arm wearing two names. `signature()` canonicalises, and
       `negation_probe.py c1` deduplicates on it rather than paying a GPU pass twice.
     * `{q,k,v}` is not `{q,k}` with a free `v`: the uncancelled `v` still flips the value path.

   Worse: **`kv` is a FUSED `nn.Linear(d, 2d)`**, so the natural named-parameter granularity hands
   you `W_k` and `W_v` together whether or not that is what you meant. `Site("...", "k")` and
   `Site("...", "v")` address the row blocks separately; nothing else in this repo does.

2. **The embedding is tied to the vocab head** (`scmd.py:478`, `F.linear(x, encoder.emb.weight)`),
   which makes it a MAXIMAL element of the layer poset — precisely what Thm 3's hypothesis
   (`L_neg` an antichain containing no maximal element) excludes. The paper's own ViT ablation saw
   the empirical shape: negating the positional embedding "resembles natural forgetting (FT)",
   i.e. null. It is in `CATALOGUE` as a NEGATIVE CONTROL, not as a candidate.

3. **GELU is not odd, so Thm 3 does not cover this model** — the paper conjectures LWOP for
   ReLU-like activations and does not prove it. But the FFN has an exact closed form that makes one
   candidate analytically legible: `gelu(-z) = gelu(z) - z` (true for both the erf and the tanh
   form, since `gelu(z) - gelu(-z) = z(Φ(z) + Φ(-z)) = z`). So negating `f1` alone gives

       ffn'(x) = f2(gelu(-f1 x)) = ffn(x) - f2(f1 x)

   — a strong, non-degenerate perturbation whose effect can be written down.

═══ THE POSET, AND WHY IT IS ALMOST A CHAIN ═════════════════════════════════════════════════════

Thm 3 wants `L_neg` to be an ANTICHAIN of the computational-graph poset. SCMD's graph is a chain
(encoder stack → pooled premises → decoder stack → heads) with only two branches, so the only
antichains with more than one element are subsets of `{q, k, v}` WITHIN a single attention module —
those three read the same input and are mutually incomparable. `o` is downstream of all three;
`f2` is downstream of `f1`; any two different modules are comparable. `antichain()` implements
exactly that, and the consequence is worth stating plainly: **in this architecture Thm 3's
hypothesis restricts a legal negation set to one site, or to a subset of one attention module's
q/k/v.** `enc0-att-qv` is the only multi-site candidate in `CATALOGUE` that survives it.

NOTHING HERE TALKS TO LEAN, AND NOTHING HERE IMPORTS `scmd.train`. `probe_batch` rebuilds the
shapes `SyntheticSource` produces rather than importing it: M5 imports M3, and the reverse would
be a cycle. The duplication is eleven lines and is the cheaper of the two costs.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Any, Final

if TYPE_CHECKING:                                           # pragma: no cover - typing only
    from torch import Tensor
    from torch.nn import Module

#: The parts of a module a `Site` can name. `k` and `v` are ROW BLOCKS of the fused `kv` weight;
#: everything else is a whole `nn.Linear` weight or an embedding table.
PARTS: Final[tuple[str, ...]] = ("q", "k", "v", "o", "f1", "f2", "table")

#: Parts that read the module's input directly and are therefore MUTUALLY INCOMPARABLE in the
#: computational-graph poset. Every other pair within a module is comparable (`o` is after q/k/v;
#: `f2` is after `f1`), and any two parts in different modules are comparable because the graph
#: outside a module is a chain.
PARALLEL_PARTS: Final[frozenset[str]] = frozenset({"q", "k", "v"})


class NegationError(ValueError):
    """A negation set that cannot be resolved against this model, or names a part it has not got."""


@dataclass(frozen=True)
class Site:
    """One negatable tensor: a module path plus which part of it.

    `module` is a `named_modules()` path (`encoder.layers.0.att`, `dec.0.ff`, `encoder.emb`) and is
    NOT pattern-matched — a typo is an error rather than a silently empty selection, which is the
    difference between "this arm measured nothing" and "this arm was not run".
    """

    module: str
    part: str

    def __post_init__(self) -> None:
        if self.part not in PARTS:
            raise NegationError(f"unknown part {self.part!r}; known: {PARTS}")

    def __str__(self) -> str:
        return f"{self.module}:{self.part}"


@dataclass(frozen=True)
class Slice:
    """A resolved site: a parameter name and the row half-open range to negate.

    `rows=None` means the whole tensor. The fused `kv` weight is `(2d, d)` and
    `k, v = kv(x).split(d, dim=-1)` (`layers.py`), so rows `[0, d)` are K and `[d, 2d)` are V.
    """

    site: Site
    param: str
    rows: tuple[int, int] | None
    numel: int


@dataclass(frozen=True)
class NegationSpec:
    """A named negation arm: which sites, why, and what is predicted BEFORE it is measured.

    `expect` is a pre-registration in miniature. `identity` arms are negative controls whose whole
    job is to come back null; an `identity` arm that measures a non-zero output delta means the
    algebra in this module's docstring is wrong, and that is a finding rather than a nuisance.
    """

    name: str
    sites: tuple[Site, ...]
    rationale: str
    #: `effective` | `identity` | `weak`. Checked against the measurement, never used to skip one.
    expect: str = "effective"

    def __post_init__(self) -> None:
        if self.expect not in ("effective", "identity", "weak"):
            raise NegationError(f"expect must be effective|identity|weak, got {self.expect!r}")
        if not self.sites:
            raise NegationError(f"negation spec {self.name!r} names no sites")


@dataclass(frozen=True)
class Verdict:
    """What the ALGEBRA says about a spec, before any tensor is touched.

    `exact_identity` is decided by the two cancellation rules, not by a numerical threshold: it is a
    property of the arithmetic and holds in any precision, on any input, at any tier.
    """

    exact_identity: bool
    cancelling: tuple[str, ...]
    antichain: bool
    contains_maximal: bool
    thm3_applicable: bool
    #: `signature(spec)` — two arms with one signature are one experiment.
    signature: tuple[Any, ...] = ((), ())
    notes: tuple[str, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        return {"exact_identity": self.exact_identity, "cancelling": list(self.cancelling),
                "antichain": self.antichain, "contains_maximal": self.contains_maximal,
                "thm3_applicable": self.thm3_applicable,
                "signature": str(self.signature), "notes": list(self.notes)}


@dataclass
class Report:
    """What `apply_` actually did — tensors, elements and the share of the model it flipped."""

    spec: str
    slices: list[Slice] = field(default_factory=list)
    n_elements: int = 0
    n_params_total: int = 0

    @property
    def fraction(self) -> float:
        return self.n_elements / self.n_params_total if self.n_params_total else 0.0

    def as_dict(self) -> dict[str, Any]:
        return {
            "spec": self.spec,
            "tensors": [{"site": str(s.site), "param": s.param, "rows": list(s.rows) if s.rows
                         else None, "numel": s.numel} for s in self.slices],
            "n_elements": self.n_elements,
            "n_params_total": self.n_params_total,
            "fraction_of_parameters": self.fraction,
        }


# ══ resolution ═══════════════════════════════════════════════════════════════════════════════════
def _param_for(site: Site) -> tuple[str, str]:
    """`(parameter name, which row block)` for a site. The block resolves against `d` later."""
    if site.part in ("q", "o"):
        return f"{site.module}.{site.part}.weight", "all"
    if site.part == "k":
        return f"{site.module}.kv.weight", "first"
    if site.part == "v":
        return f"{site.module}.kv.weight", "second"
    if site.part in ("f1", "f2"):
        return f"{site.module}.{site.part}.weight", "all"
    return f"{site.module}.weight", "all"                   # `table`: an nn.Embedding


def resolve(model: Module, spec: NegationSpec) -> list[Slice]:
    """Turn a spec's sites into concrete `(parameter, rows)` slices against THIS model.

    Raises on a site the model has not got. That is deliberate: a tier with two encoder layers
    cannot run an arm that negates the fourth, and an arm that silently negated nothing would be
    reported as a measured null.
    """
    names = dict(model.named_parameters())
    out: list[Slice] = []
    for site in spec.sites:
        param, which = _param_for(site)
        if param not in names:
            raise NegationError(
                f"{spec.name}: site {site} resolves to parameter {param!r}, which this model has "
                f"not got. Known parameters near it: "
                f"{sorted(n for n in names if n.startswith(site.module.rsplit('.', 1)[0]))[:6]}")
        t = names[param]
        if which == "all":
            rows: tuple[int, int] | None = None
            numel = int(t.numel())
        else:
            if t.shape[0] % 2:
                raise NegationError(
                    f"{spec.name}: site {site} addresses a row block of {param!r}, whose first "
                    f"dimension is {t.shape[0]} and is not even. `kv` is `(2d, d)` by construction "
                    "(`layers.py`); a non-even shape means this is not the fused weight.")
            d = t.shape[0] // 2
            rows = (0, d) if which == "first" else (d, 2 * d)
            numel = int(d * t.shape[1])
        out.append(Slice(site=site, param=param, rows=rows, numel=numel))
    return out


# ══ the algebra ══════════════════════════════════════════════════════════════════════════════════
#: Modules whose output IS the logits, or is tied to the projection that produces them. Thm 3
#: excludes a maximal element from `L_neg`; these are this architecture's.
MAXIMAL_MODULES: Final[tuple[str, ...]] = ("encoder.emb", "nf", "ptr")


def _is_maximal(site: Site) -> bool:
    return any(site.module == m or site.module.startswith(m + ".") for m in MAXIMAL_MODULES)


def antichain(spec: NegationSpec) -> bool:
    """True iff no two sites in `spec` are comparable in the computational-graph poset.

    See the module docstring: outside a module the graph is a chain, so two sites are incomparable
    only when they sit in the SAME module and both read its input — i.e. both are in `q/k/v`.
    """
    if len(spec.sites) == 1:
        return True
    modules = {s.module for s in spec.sites}
    if len(modules) > 1:
        return False
    return all(s.part in PARALLEL_PARTS for s in spec.sites)


#: The four parts of an attention module whose signs collapse into two bits. See the module
#: docstring: `q`/`k` multiply inside `QKᵀ` and `v`/`o` multiply along the value path.
ATTENTION_PARTS: Final[frozenset[str]] = frozenset({"q", "k", "v", "o"})


def signature(spec: NegationSpec) -> tuple[Any, ...]:
    """The CANONICAL perturbation a spec induces — two arms with one signature are one arm.

    Attention modules collapse to `(module, flip_logits, flip_values)` by the XOR rule above;
    everything else is carried as a parity set over `(module, part)`, so naming a site twice cancels
    (it is the same tensor negated twice) while `f1` and `f2` do NOT cancel against each other —
    GELU is not odd, so `f2(gelu(-f1 x))` is not `-f2(gelu(f1 x))`.

    The empty signature is an exact identity, and that is the *complete* test: no subset of the
    parts this module can address is a no-op without being empty here.
    """
    bits: dict[str, list[bool]] = {}
    other: set[tuple[str, str]] = set()
    for site in spec.sites:
        if site.part in ATTENTION_PARTS:
            b = bits.setdefault(site.module, [False, False])
            i = 0 if site.part in ("q", "k") else 1
            b[i] = not b[i]
        else:
            other ^= {(site.module, site.part)}          # parity: the same tensor twice cancels
    att = tuple(sorted((m, b[0], b[1]) for m, b in bits.items() if b[0] or b[1]))
    return (att, tuple(sorted(other)))


def equivalence_classes(specs: Mapping[str, NegationSpec]) -> dict[tuple[Any, ...], list[str]]:
    """Group arms by `signature`. A class with two members is two names for one experiment."""
    out: dict[tuple[Any, ...], list[str]] = {}
    for name, spec in specs.items():
        out.setdefault(signature(spec), []).append(name)
    return {k: sorted(v) for k, v in out.items()}


def algebra(spec: NegationSpec) -> Verdict:
    """Decide, from the arithmetic alone, whether a spec is an exact identity.

    TWO CANCELLATION RULES, both exact because the projections are bias-free:

        {q, k} in one attention module  ->  QKᵀ unchanged (two sign flips in a product)
        {v, o} in one attention module  ->  the value path unchanged, likewise

    A module is a perfect no-op when its negated parts decompose ENTIRELY into cancelling pairs —
    so `{q,k}` alone is already an identity (v and o are untouched), `{v,o}` alone likewise, and
    `{q,k,v,o}` is both at once. A leftover part (`{q,k,v}`, say) is not: the uncancelled v still
    flips the value path. A spec is an exact identity iff every module it touches is a no-op.
    """
    sig = signature(spec)
    by_module: dict[str, set[str]] = {}
    for s in spec.sites:
        by_module.setdefault(s.module, set()).add(s.part)

    cancelling: list[str] = []
    notes: list[str] = []
    fully_cancelled: set[str] = set()
    for module, parts in sorted(by_module.items()):
        qk = {"q", "k"} <= parts
        vo = {"v", "o"} <= parts
        if qk:
            cancelling.append(f"{module}: q+k leave QKᵀ unchanged")
        if vo:
            cancelling.append(f"{module}: v+o leave the value path unchanged")
        # The module is a no-op iff every negated part is consumed by a complete pair. `{q,k}`
        # alone qualifies — v and o are simply not negated — which is why this is a set-difference
        # test and not `qk and vo`.
        leftover = parts - ({"q", "k"} if qk else set()) - ({"v", "o"} if vo else set())
        if (qk or vo) and not leftover:
            fully_cancelled.add(module)
            cancelling.append(
                f"{module}: negating {{{', '.join(sorted(parts))}}} is an EXACT no-op on this "
                "module's output")
        if parts == {"k", "v"}:
            notes.append(
                f"{module}: k and v are the two row blocks of the FUSED `kv` weight — negating the "
                "named parameter whole lands here, which flips both the logits and the values and "
                "is NOT the same perturbation as either alone")
        if "f1" in parts and "f2" not in parts:
            notes.append(f"{module}: gelu(-z) = gelu(z) - z, so this is ffn(x) - f2(f1 x) exactly")

    # THE test is the canonical signature being empty, not the pair bookkeeping above — that
    # bookkeeping exists to produce readable `cancelling` strings and would have to be extended for
    # every new part, while the signature is complete by construction.
    exact = sig == ((), ())
    assert exact == all(s.module in fully_cancelled for s in spec.sites), (
        "the pair bookkeeping and the canonical signature disagree, which means one of the two "
        "descriptions of this architecture's algebra is wrong")
    maximal = any(_is_maximal(s) for s in spec.sites)
    ac = antichain(spec)
    if maximal:
        notes.append("contains a MAXIMAL element of the poset; Thm 3's hypothesis excludes it, so "
                     "no LWOP guarantee is claimed for this arm")
    if not ac:
        notes.append("not an antichain; Thm 3's hypothesis excludes it. §5.3 of the paper predicts "
                     "the layers between the two negated ones are fine-tuned under vanishing "
                     "gradients, i.e. strong forgetting and SLOW recovery")
    return Verdict(exact_identity=exact, cancelling=tuple(cancelling), antichain=ac,
                   contains_maximal=maximal, thm3_applicable=ac and not maximal,
                   signature=sig, notes=tuple(notes))


# ══ application ══════════════════════════════════════════════════════════════════════════════════
def apply_to_tensors_(tensors: Mapping[str, Tensor], slices: Sequence[Slice]) -> int:
    """Flip `slices` in any name -> tensor mapping, in place. Returns the element count.

    THE ONE IMPLEMENTATION OF THE FLIP, so that "the parameters and the EMA shadow are in the same
    sign frame" is a fact rather than two functions that agree today. `Ema.shadow` is keyed by the
    same `named_parameters()` names `resolve` returns, so the same `list[Slice]` applies to both
    verbatim — which is what a mid-run perturbation needs.

    WHY THE SHADOW HAS TO BE FLIPPED WITH THE PARAMETERS. The EMA recursion `s <- d*s + (1-d)*p` is
    affine and negation on a coordinate subset is linear, so `EMA(-w) = -EMA(w)` exactly on that
    subset. Flipping both puts the shadow in the parameters' frame and the average stays one
    average. Leaving it makes the shadow's block `d^n*(+w_old) + (1-n)*(-w_new)`, which at
    `decay = 0.999` passes through approximately zero around step 693 and is not a model anyone
    trained — and §8.1 evaluates the EMA, so that does not degrade the measurement, it deletes it.

    Honest about what it is NOT: because GELU is not odd, the flipped shadow is the exact ALGEBRAIC
    continuation of the average, not the average of any trajectory the model physically traversed.
    That is the property the measurement needs; it is not a claim about what the shadow means.

    `neg_()` IN PLACE, never `t = -t` or `p.data = -p.data`. Under `torch.compile`'s
    `reduce-overhead` mode parameters become static CUDA-graph inputs keyed by ADDRESS, so a
    reassignment would keep the graph replaying against the old buffer while every tensor a reader
    inspects looks correct. The storage must survive the flip. `test_model_negate.py` asserts
    `data_ptr()` is unchanged across a call, so the rule is checked and not merely written here.
    """
    import torch

    n = 0
    with torch.no_grad():
        for sl in slices:
            if sl.param not in tensors:
                raise NegationError(
                    f"slice {sl.site} names tensor {sl.param!r}, absent from this mapping. The "
                    "parameters and the EMA shadow are supposed to share key names; if they do "
                    "not, flipping one and not the other would leave the two in opposite frames.")
            t = tensors[sl.param]
            if sl.rows is None:
                t.neg_()
            else:
                t[sl.rows[0]:sl.rows[1]].neg_()
            n += sl.numel
    return n


def apply_(model: Module, spec: NegationSpec) -> Report:
    """Negate a model in place and report what was touched. AN INVOLUTION — calling it twice
    restores bitwise, because a sign flip is exact in IEEE-754 and no other arithmetic happens.

    That property is what lets `tools/measure/negation_probe.py` score a dozen arms off one loaded
    checkpoint without reloading between them. **It is also the sharpest hazard in any PERIODIC
    schedule**: a double fire at one step is not a crash, it is an exact identity, so the arm
    silently becomes its own control while the record says otherwise.
    """
    slices = resolve(model, spec)
    rep = Report(spec=spec.name, slices=slices,
                 n_params_total=sum(p.numel() for p in model.parameters()))
    rep.n_elements = apply_to_tensors_(dict(model.named_parameters()), slices)
    return rep


# ══ the numerical identity detector ══════════════════════════════════════════════════════════════
def probe_batch(cfg: Any, *, n: int = 4, seed: int = 0, device: str = "cpu") -> dict[str, Tensor]:
    """A batch of the right SHAPE from a seed — no corpus, no tokenizer, no `$data_root`.

    Deliberately a rebuild of `SyntheticSource`'s shapes rather than an import of it: that class
    lives in M5, which imports M3, and M3 importing back would be a cycle. Only the shapes matter
    here — this batch exists to be pushed through `forward` twice.

    corpus v5e (P17's probe, ported). The written vocabulary is `[0, V_out)` and the pointers start
    at `V_out` (`heads.output_vocab`), which is `vocab_size` for every pre-v5e tier — so a pre-v5e
    batch is the same draw bit for bit. A v5e tier also gets what its model refuses to run without,
    drawn AFTER everything above: each slot's own handle (distinct per example, the slot's view
    opening with it) and, with a role table, each slot's row kind.
    """
    import torch

    from scmd.model.encoder import ROLE_FIRST_KIND
    from scmd.model.heads import output_vocab

    v_out = output_vocab(cfg)
    g = torch.Generator().manual_seed(int(seed))
    k = max(1, cfg.k_max // 2)
    target = torch.randint(8, v_out, (n, cfg.lt), generator=g)
    tmask = torch.ones(n, cfg.lt, dtype=torch.bool)
    proof = torch.randint(8, v_out, (n, cfg.ly), generator=g)
    ptr = torch.rand(n, cfg.ly, generator=g) < 0.08
    proof[ptr] = v_out + torch.randint(0, k, (int(ptr.sum()),), generator=g)
    prem = torch.zeros(n, cfg.k_max, cfg.lp, dtype=torch.long)
    plen = torch.zeros(n, cfg.k_max, dtype=torch.long)
    pmask = torch.zeros(n, cfg.k_max, dtype=torch.bool)
    prem[:, :k] = torch.randint(8, v_out, (n, k, cfg.lp), generator=g)
    plen[:, :k] = cfg.lp
    pmask[:, :k] = True
    out = {"target": target, "target_mask": tmask, "proof": proof, "premise": prem,
           "premise_len": plen, "premise_mask": pmask}
    if getattr(cfg, "index_pool", 0):
        handles = torch.stack([torch.randperm(cfg.index_pool, generator=g)[:k] for _ in range(n)])
        slot_handle = torch.full((n, cfg.k_max), -1, dtype=torch.long)
        slot_handle[:, :k] = handles
        prem[:, :k, 0] = cfg.index_base + handles
        out["slot_handle"] = slot_handle
    if getattr(cfg, "n_roles", 0):
        role = torch.zeros(n, cfg.k_max, dtype=torch.long)
        role[:, :k] = torch.randint(ROLE_FIRST_KIND, cfg.n_roles, (n, k), generator=g)
        out["premise_role"] = role
    return {key: t.to(device) for key, t in out.items()}


def _logits(model: Module, batch: dict[str, Tensor]) -> Tensor:
    """corpus v5e: the per-slot channels ride when the batch carries them (`probe_batch`), as
    `scmd.model.objective.encode_batch` passes them; a pre-v5e batch reaches `forward` exactly as
    before."""
    v5e = {key: batch[key] for key in ("slot_handle", "premise_role") if key in batch}
    return model(batch["target"], batch["premise"], batch["proof"],
                 target_mask=batch["target_mask"], premise_len=batch["premise_len"],
                 premise_mask=batch["premise_mask"], **v5e)


def output_delta(model: Module, spec: NegationSpec, *, batch: dict[str, Tensor] | None = None,
                 seed: int = 0) -> dict[str, float]:
    """How much the model's OUTPUT moves under `spec`. The numerical half of the identity check.

    Reported separately over the vocab block and the pointer block, because the pointer logits are
    a bilinear form over the pooled premise vectors (`heads.py`) and an encoder-side negation
    reaches them by a different route than it reaches the tied vocab head. An arm that looks mild
    on `V` and violent on `K` is a real possibility here and would be invisible in one number.

    Positions the output constraints have set to `-inf` are excluded — `apply_output_constraints`
    masks the pointer block beyond `K` and `-inf - -inf` is `nan`, which would poison the norm and
    read as a failure of the arm rather than of the arithmetic.
    """
    import torch

    b = batch if batch is not None else probe_batch(model.cfg, seed=seed,
                                                    device=str(next(model.parameters()).device))
    was_training = model.training
    model.eval()
    try:
        with torch.no_grad():
            base = _logits(model, b).double()
            apply_(model, spec)
            try:
                pert = _logits(model, b).double()
            finally:
                apply_(model, spec)                 # involution: restores bitwise
    finally:
        if was_training:
            model.train()

    # `V_out`, not `vocab_size`: a core arm's core rows are vocabulary (written through the tied
    # table), so the pointer block starts after them.
    from scmd.model.heads import output_vocab

    v = output_vocab(model.cfg)
    out: dict[str, float] = {}
    for label, lo, hi in (("all", 0, base.shape[-1]), ("vocab", 0, v), ("pointer", v,
                                                                       base.shape[-1])):
        a, c = base[..., lo:hi], pert[..., lo:hi]
        live = torch.isfinite(a) & torch.isfinite(c)
        if not bool(live.any()):
            out[f"rel_l2_{label}"] = 0.0
            out[f"max_abs_{label}"] = 0.0
            continue
        num = float(torch.linalg.vector_norm(a[live] - c[live]).item())
        den = float(torch.linalg.vector_norm(a[live]).item())
        out[f"rel_l2_{label}"] = num / den if den > 0 else (math.inf if num > 0 else 0.0)
        out[f"max_abs_{label}"] = float((a[live] - c[live]).abs().max().item())
    return out


#: Below this relative L2 on the full logit block, an arm is called numerically an identity. fp32
#: forward, fp64 accumulation: a genuine no-op returns exactly 0.0 and anything real is O(1), so
#: the threshold sits in a gap five orders wide rather than on a judgement call.
IDENTITY_TOL: Final[float] = 1e-9


# ══ the catalogue ════════════════════════════════════════════════════════════════════════════════
def _enc(i: int, mod: str) -> str:
    return f"encoder.layers.{i}.{mod}"


def _dec(i: int, mod: str) -> str:
    return f"dec.{i}.{mod}"


CATALOGUE: Final[dict[str, NegationSpec]] = {s.name: s for s in (
    # ── candidates ───────────────────────────────────────────────────────────────────────────────
    NegationSpec(
        name="enc0-ff-f1",
        sites=(Site(_enc(0, "ff"), "f1"),),
        expect="effective",
        rationale="THE PRIMARY ARM. First encoder layer's FFN in-projection — the earliest weight "
                  "with a closed-form effect: gelu(-z) = gelu(z) - z gives ffn'(x) = ffn(x) - "
                  "f2(f1 x) exactly. Single site, no maximal element, so Thm 3's hypothesis is "
                  "satisfied up to the ReLU-like-activation conjecture the paper leaves open."),
    NegationSpec(
        name="enc0-att-q",
        sites=(Site(_enc(0, "att"), "q"),),
        expect="effective",
        rationale="Flips the sign of every attention logit in the first encoder layer, so the head "
                  "attends to the LEAST similar keys. This is the paper's ViT arm 'query weights "
                  "of the first self-attention head', which it found effective but below the "
                  "convolution projection."),
    NegationSpec(
        name="enc0-att-o",
        sites=(Site(_enc(0, "att"), "o"),),
        expect="effective",
        rationale="Negates the first attention sublayer's contribution to the residual stream "
                  "while leaving the attention pattern itself untouched — the cleanest separation "
                  "of 'what it attends to' from 'what it writes' available in this block."),
    NegationSpec(
        name="enc0-att-qv",
        sites=(Site(_enc(0, "att"), "q"), Site(_enc(0, "att"), "v")),
        expect="effective",
        rationale="THE ONLY MULTI-SITE ARM THAT IS A LEGAL ANTICHAIN in this architecture: q and v "
                  "both read the module's input and are incomparable, and unlike {q,k} and {v,o} "
                  "they do not cancel. Tests whether a second site strengthens C1 without costing "
                  "Thm 3."),
    NegationSpec(
        name="enc0-att-kv",
        sites=(Site(_enc(0, "att"), "k"), Site(_enc(0, "att"), "v")),
        expect="effective",
        rationale="What you get by negating the NAMED parameter `att.kv.weight` whole, because it "
                  "is fused. Included so the naive pick has a measured verdict instead of an "
                  "assumed one — it is not an antichain (k and v are, but this is the pair a "
                  "careless implementation reaches by accident)."),
    NegationSpec(
        name="dec0-ff-f1",
        sites=(Site(_dec(0, "ff"), "f1"),),
        expect="effective",
        rationale="The decoder-side analogue of the primary arm. The paper's ablation says early "
                  "negation forgets more because the break in co-adaptation propagates through "
                  "everything downstream; the decoder sits after the whole encoder, so this arm "
                  "measures how much of that ordering claim transfers to an encoder-decoder."),
    # ── negative controls: predicted null, run anyway ────────────────────────────────────────────
    NegationSpec(
        name="enc0-att-qk",
        sites=(Site(_enc(0, "att"), "q"), Site(_enc(0, "att"), "k")),
        expect="identity",
        rationale="CONTROL. Two sign flips inside the product QKᵀ. Predicted to be an exact "
                  "identity; a non-zero delta here falsifies this module's algebra."),
    NegationSpec(
        name="enc0-att-vo",
        sites=(Site(_enc(0, "att"), "v"), Site(_enc(0, "att"), "o")),
        expect="identity",
        rationale="CONTROL. Two sign flips along the value path. Predicted exactly null."),
    NegationSpec(
        name="enc0-att-full",
        sites=(Site(_enc(0, "att"), "q"), Site(_enc(0, "att"), "k"),
               Site(_enc(0, "att"), "v"), Site(_enc(0, "att"), "o")),
        expect="identity",
        rationale="CONTROL, and the trap worth having on the board: 'negate the whole attention "
                  "sublayer' is the most natural reading of the paper's recipe and is a perfect "
                  "no-op in a bias-free transformer. Predicted exactly null."),
    NegationSpec(
        name="emb-tied",
        sites=(Site("encoder.emb", "table"),),
        expect="weak",
        rationale="CONTROL. The token embedding is TIED to the vocab head, making it a maximal "
                  "element Thm 3 excludes; and the first attention's QKᵀ is invariant to a sign "
                  "flip of its input, so part of the perturbation is undone one layer later. The "
                  "paper's positional-embedding arm behaved like no perturbation at all."),
    NegationSpec(
        name="pos-dec",
        sites=(Site("pos_dec", "table"),),
        expect="weak",
        rationale="CONTROL, the closest thing SCMD has to the paper's positional-embedding arm — "
                  "the one it reports as resembling natural forgetting."),
)}


def _all_encoder_ff_f1(model: Module) -> NegationSpec:
    """Every encoder layer's FFN in-projection, sized to whatever depth this tier has.

    A DYNAMIC arm because the depth differs by tier (pilot 4, main 6, small 2) and a hard-coded
    range would either raise on the shallow tiers or silently negate fewer layers than its name
    claims on the deep ones. Both failures produce an arm whose NAME does not describe what ran.
    """
    n = len({name.split(".")[2] for name, _ in model.named_parameters()
             if name.startswith("encoder.layers.")})
    return NegationSpec(
        name="enc-all-ff-f1",
        sites=tuple(Site(_enc(i, "ff"), "f1") for i in range(n)),
        expect="effective",
        rationale=f"Every encoder layer's FFN in-projection ({n} of them at this tier). NOT an "
                  "antichain, deliberately: §5.3 predicts strong forgetting with SLOW recovery, "
                  "because the layers between the first and last negated one are fine-tuned under "
                  "vanishing gradients. This arm exists to price that prediction.")


#: Arms whose site list depends on the model's depth. Merged into `catalogue_for`'s result; kept
#: separate from `CATALOGUE` so a reader can see at a glance which arms are fixed text and which
#: are computed.
DYNAMIC_CATALOGUE: Final[dict[str, Any]] = {"enc-all-ff-f1": _all_encoder_ff_f1}


def catalogue_for(model: Module) -> dict[str, NegationSpec]:
    """The catalogue entries this model can actually run, by resolving every one of them.

    An arm that does not resolve is DROPPED rather than raised on, so a two-layer test tier can
    screen the arms it has without the deep arms turning the screen red. The caller reports which
    were dropped — a silently short catalogue is how an arm goes unmeasured and unnoticed.
    """
    out: dict[str, NegationSpec] = {}
    for name, spec in (*CATALOGUE.items(),
                       *((n, f(model)) for n, f in DYNAMIC_CATALOGUE.items())):
        try:
            resolve(model, spec)
        except NegationError:
            continue
        out[name] = spec
    return out


__all__ = [
    "ATTENTION_PARTS",
    "CATALOGUE",
    "DYNAMIC_CATALOGUE",
    "IDENTITY_TOL",
    "MAXIMAL_MODULES",
    "PARALLEL_PARTS",
    "PARTS",
    "NegationError",
    "NegationSpec",
    "Report",
    "Site",
    "Slice",
    "Verdict",
    "algebra",
    "antichain",
    "apply_",
    "apply_to_tensors_",
    "catalogue_for",
    "equivalence_classes",
    "output_delta",
    "probe_batch",
    "resolve",
    "signature",
]
