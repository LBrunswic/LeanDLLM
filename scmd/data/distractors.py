"""§7.1's four tiers and the curriculum that mixes them. The per-epoch half of the data pipeline.

§7 puts steps 1–3 once and steps 4–5 every epoch, and this is step 4. Everything here is a pure
function of `(run_seed, epoch, example_id)` — never of worker id, iteration order or wall clock —
because §7.2's data-ceiling argument rests on the theorem repeating while the INSTANCE does not,
and §9's ablations compare runs that must have seen identical inputs. Both collapse if an epoch's
composition cannot be reproduced from its number.

WHY THIS FILE IS THE EXPERIMENT AND NOT PLUMBING
────────────────────────────────────────────────
"If distractors are uniform draws from 186,442 names, a topology lemma sits beside a `Nat` goal and
the model learns a shallow topic filter, not proof combinatorics. **This is the single largest risk
to the validity of the result.**" — §7.1. The four tiers exist to make the discrimination problem
real, and each one fails differently:

  * `random` — uniform over the premise universe. Easy negatives; teaches basic filtering. Cheap,
    and the tier the curriculum starts on.
  * `sibling` — same file, else same namespace. Shared vocabulary with no topic shortcut. This is
    the tier DPR calls "gold negatives" (positives of other queries) and it needs no index.
  * `retrieval_hard` — top-scoring non-dependencies under BM25 (S7, `scmd.data.bm25`). Looks
    applicable.
  * `near_miss` — a true dependency of THIS target, syntactically mutated and three-sidedly
    REPL-verified (S7, `scmd.data.nearmiss`). Forces reading the type rather than the shape.

THE ONE INVARIANT EVERY TIER OBEYS, AND WHY IT IS CHECKED HERE RATHER THAN TRUSTED
─────────────────────────────────────────────────────────────────────────────────
**A drawn distractor is never a gold dependency of this target, and never the target itself.**
`gates.toml` sets `gold_in_hard_negatives_max = 0` with no tolerance for the BM25 tier, and the
same must hold for the other three — a "distractor" that is the answer is a training example whose
label contradicts its own slot. `draw` enforces it for every tier at the point of selection rather
than by filtering afterwards, and `sample_distractors` re-checks the assembled list, because the
property is about the ROWS and not about any one sampler.

THE CURRICULUM IS INTERPOLATED ONCE AND CHECKED AT EVERY POINT
─────────────────────────────────────────────────────────────
§7.1 anneals `(0.70, 0.25, 0.05, 0.00)` to `(0.10, 0.25, 0.35, 0.30)`. The classic bug is
interpolating each component independently against a mis-typed endpoint: the vector stays
plausible, sums to something near 1, and quietly reweights the corpus for the whole run.
`schemas.check_curriculum` is called on every vector this module produces, and S8's gate asks for
`|Σw − 1| < 1e-9` at 1,001 points rather than at the two endpoints.

A SHORT TIER IS REDISTRIBUTED, NOT PADDED WITH `random`
───────────────────────────────────────────────────────
Near-misses are the tier that runs out: they are mutations of the target's OWN dependencies, and
25.8% of mathlib theorems have none [m]. Falling back to `random` would mean the hardest tier
silently becomes the easiest one exactly where the target is hardest to distract from, and the
realised mixture would drift from the nominal one with nothing reporting it. Instead the shortfall
is redistributed over the tiers that CAN still supply, in their curriculum proportions, and
`TierDraw.shortfall` records how much moved — so S8's "realised mixture within 3σ of nominal" is
measured against a nominal that accounts for what the corpus can actually offer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Final, Mapping, Sequence

from scmd.common.rng import example_seed, python_random
from scmd.common.schemas import (CURRICULUM_END, CURRICULUM_START, DISTRACTOR_TIERS,
                                 check_curriculum)

RANDOM: Final[str] = "random"
SIBLING: Final[str] = "sibling"
RETRIEVAL_HARD: Final[str] = "retrieval_hard"
NEAR_MISS: Final[str] = "near_miss"


class DistractorError(ValueError):
    """A draw would produce an example whose label contradicts its own slots."""


# ══ the curriculum ═══════════════════════════════════════════════════════════════════════════════
def curriculum_weights(progress: float, *, start: Sequence[float] = CURRICULUM_START,
                       end: Sequence[float] = CURRICULUM_END) -> tuple[float, ...]:
    """§7.1's mixture at `progress ∈ [0, 1]`, linearly annealed and checked.

    EXACT AT BOTH ENDPOINTS. `progress = 0` returns `start` and `progress = 1` returns `end`, as
    tuples of the same floats and not as `a + (b - a) * t` evaluated at `t = 1` — which is `b` in
    exact arithmetic and need not be in binary floating point. S8's gate asks for both endpoints to
    be exact, and this is the only way to make that true rather than nearly true.

    `check_curriculum` runs on every returned vector, so a mis-typed endpoint fails at the first
    call rather than after an epoch of quietly reweighted data.
    """
    if not 0.0 <= progress <= 1.0:
        raise DistractorError(f"progress must be in [0, 1], got {progress!r}")
    check_curriculum(start)
    check_curriculum(end)
    if progress == 0.0:
        out = tuple(float(w) for w in start)
    elif progress == 1.0:
        out = tuple(float(w) for w in end)
    else:
        raw = [float(a) + (float(b) - float(a)) * progress for a, b in zip(start, end)]
        # Renormalise rather than trust the interpolation. Each component is a rounded product and
        # their sum can miss 1.0 by an ulp or two; S8's gate is `|sum - 1| < 1e-9` at 1,001 points,
        # and a bound that tight is not something linear interpolation gives for free.
        total = sum(raw)
        out = tuple(w / total for w in raw)
    check_curriculum(out)
    return out


def epoch_progress(epoch: int, n_epochs: int) -> float:
    """`epoch / (n_epochs - 1)`, clamped. Epoch 0 is the start and the LAST epoch is the end.

    Not `epoch / n_epochs`, which never reaches the end mixture: a 100-epoch run would finish at
    0.99 of the way through the anneal and the hardest curriculum point would never be trained on.
    """
    if n_epochs <= 1:
        return 0.0
    return min(1.0, max(0.0, epoch / (n_epochs - 1)))


def tier_counts(n: int, weights: Sequence[float], rng: Any) -> dict[str, int]:
    """Split `n` slots over the tiers, exactly, with the remainder allocated by largest fraction.

    Deterministic given `weights` — the remainder goes to the largest fractional parts, ties broken
    by tier order — so two hosts building the same epoch get the same counts. `rng` is accepted and
    unused for exactly one reason: a multinomial DRAW would also be defensible, and the signature
    keeps that a one-line change rather than a call-site change. Largest-remainder is chosen because
    S8's gate compares the realised mixture against the nominal within 3σ, and a deterministic split
    makes that comparison about the SAMPLER rather than about a second layer of noise.
    """
    del rng
    check_curriculum(weights)
    if n <= 0:
        return {t: 0 for t in DISTRACTOR_TIERS}
    exact = [n * float(w) for w in weights]
    base = [int(x) for x in exact]
    left = n - sum(base)
    order = sorted(range(len(DISTRACTOR_TIERS)),
                   key=lambda i: (-(exact[i] - base[i]), i))
    for i in order[:left]:
        base[i] += 1
    return dict(zip(DISTRACTOR_TIERS, base))


# ══ the pools ════════════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class PremisePools:
    """Everything a draw needs, built once per run and shared by every worker.

    Read-only and process-shared on purpose: a dataloader with 6 workers forks this, and a mutable
    index would either be copied six times or drift six ways.
    """

    #: every name a `BASE` slot may contain — the premise universe, sorted for determinism.
    universe: tuple[str, ...]
    #: premise -> the module that declares it. The `sibling` tier's first key.
    module_of: Mapping[str, str]
    #: module -> premises declared there, sorted. Same file, in mathlib's one-module-per-file layout.
    by_module: Mapping[str, tuple[str, ...]]
    #: namespace -> premises, sorted. The `sibling` fallback when a module is too small.
    by_namespace: Mapping[str, tuple[str, ...]]
    #: premise -> verified near-miss slot texts (`scmd.data.nearmiss.load_bank`).
    bank: Mapping[str, Sequence[Mapping[str, Any]]] = field(default_factory=dict)

    @staticmethod
    def build(module_of: Mapping[str, str], *,
              bank: Mapping[str, Sequence[Mapping[str, Any]]] | None = None) -> PremisePools:
        by_mod: dict[str, list[str]] = {}
        by_ns: dict[str, list[str]] = {}
        for name in sorted(module_of):
            by_mod.setdefault(module_of[name], []).append(name)
            ns = name.rpartition(".")[0]
            if ns:
                by_ns.setdefault(ns, []).append(name)
        return PremisePools(
            universe=tuple(sorted(module_of)),
            module_of=dict(module_of),
            by_module={k: tuple(v) for k, v in by_mod.items()},
            by_namespace={k: tuple(v) for k, v in by_ns.items()},
            bank=dict(bank or {}))

    def siblings_of(self, name: str, *, min_pool: int = 4) -> tuple[str, ...]:
        """Same module, falling back to same namespace when the module is too small.

        Both, and in that order, because §7.1 says "same file / same namespace" and mathlib's
        modules are files. A one-declaration module would otherwise make the tier a no-op and the
        shortfall would silently land on `random`.
        """
        pool = self.by_module.get(self.module_of.get(name, ""), ())
        if len(pool) >= min_pool:
            return pool
        ns = name.rpartition(".")[0]
        return self.by_namespace.get(ns, ()) or pool


# ══ the draw ═════════════════════════════════════════════════════════════════════════════════════
@dataclass
class TierDraw:
    """What one example's distractor slots were filled with, and what could not be filled.

    `shortfall` is per tier and is REPORTED rather than absorbed: it is the difference between the
    mixture the curriculum asked for and the one the corpus could supply, and S8 compares the
    realised mixture against a nominal that accounts for it.
    """

    names: list[str] = field(default_factory=list)
    tiers: list[str] = field(default_factory=list)
    #: near-miss slots are TEXT, not names — they do not exist in the environment.
    texts: dict[str, str] = field(default_factory=dict)
    shortfall: dict[str, int] = field(default_factory=dict)

    def __len__(self) -> int:
        return len(self.names)

    def as_dict(self) -> dict[str, Any]:
        return {"n": len(self.names), "tiers": dict(self.tier_counts()),
                "shortfall": dict(sorted(self.shortfall.items()))}

    def tier_counts(self) -> dict[str, int]:
        out = {t: 0 for t in DISTRACTOR_TIERS}
        for t in self.tiers:
            out[t] = out.get(t, 0) + 1
        return out


def _take(pool: Sequence[str], k: int, *, banned: set[str], rng: Any) -> list[str]:
    """`k` distinct names from `pool`, none of them banned. Reservoir-free, order-independent.

    Sampling WITHOUT replacement from the eligible subset rather than rejection-sampling the whole
    pool: a target whose module is mostly its own dependencies would otherwise loop for a long time
    and, on a small pool, could fail to terminate at all.
    """
    eligible = [p for p in pool if p not in banned]
    if not eligible:
        return []
    if k >= len(eligible):
        return list(eligible)
    return rng.sample(eligible, k)


def draw(target: str, gold: Sequence[str], *, n: int, weights: Sequence[float],
         pools: PremisePools, hard: Sequence[str] = (), seed: int = 0, epoch: int = 0,
         example_id: int = 0) -> TierDraw:
    """`n` distractors for one example, mixed per `weights`. Pure in `(seed, epoch, example_id)`.

    `hard` is this target's precomputed BM25 hard-negative list (S7). It is passed in rather than
    computed here because scoring 100,853 premises per example per epoch is the one thing §7's
    "steps 4–5 run every epoch" cannot afford — the list is built once with the shard and re-drawn
    from, which keeps the tier's cost a lookup.

    THE BAN SET IS THE POINT. `gold` and `target` are excluded from every tier at the point of
    selection. A distractor that is a gold dependency is not a hard example, it is a corrupt label:
    the pointer head is told that the slot holding the answer is the wrong slot.
    """
    rng = python_random(example_seed(seed, epoch, example_id))
    banned = {target, *gold}
    counts = tier_counts(n, weights, rng)
    got = TierDraw()

    def add(tier: str, names: Sequence[str], texts: Mapping[str, str] | None = None) -> int:
        """Fill slots with `names`, skipping any already taken. Returns how many landed.

        `banned` is updated PER NAME rather than after the batch, because a batch can collide with
        itself: two different gold premises can carry mutants with the same name — `Set.mem_image`
        and `Set.mem_image_of_mem` both rename toward `Set.mem_image'`, and the free-name check in
        `mutant_name` is per PREMISE, so nothing upstream prevents it. Updating `banned` after the
        loop let both into one BASE, which the duplicate-slot check at the end of `draw` then
        raised on — correctly, and only after the work was done.
        """
        n = 0
        for nm in names:
            if nm in banned:
                continue
            banned.add(nm)
            got.names.append(nm)
            got.tiers.append(tier)
            if texts and nm in texts:
                got.texts[nm] = texts[nm]
            n += 1
        return n

    # NEAR-MISS FIRST, because it is the tier that runs out. Drawing it last would mean its
    # shortfall is decided by what the other tiers happened to leave, which makes the realised
    # mixture depend on draw order rather than on the corpus.
    want = counts[NEAR_MISS]
    if want:
        cand = [(g, m) for g in gold for m in pools.bank.get(g, ())]
        picked = cand if want >= len(cand) else rng.sample(cand, want)
        # NOT `n` — that is this function's slot count, and shadowing it made `missing` below
        # compute from the near-miss tally instead of from the request.
        n_added = add(NEAR_MISS, [m["name"] for _g, m in picked],
                      {m["name"]: m["slot_text"] for _g, m in picked})
        got.shortfall[NEAR_MISS] = want - n_added

    want = counts[RETRIEVAL_HARD]
    if want:
        picked = _take(list(hard), want, banned=banned, rng=rng)
        got.shortfall[RETRIEVAL_HARD] = want - add(RETRIEVAL_HARD, picked)

    want = counts[SIBLING]
    if want:
        picked = _take(pools.siblings_of(target), want, banned=banned, rng=rng)
        got.shortfall[SIBLING] = want - add(SIBLING, picked)

    # RANDOM LAST, and it absorbs its own shortfall only. The redistribution below is what fills
    # the rest — see the module docstring on why a short tier is not padded with `random`.
    want = counts[RANDOM]
    if want:
        picked = _take(pools.universe, want, banned=banned, rng=rng)
        got.shortfall[RANDOM] = want - add(RANDOM, picked)

    missing = n - len(got)
    if missing > 0:
        got = _redistribute(got, missing, target=target, banned=banned, weights=weights,
                            pools=pools, hard=hard, rng=rng)
    if set(got.names) & {target, *gold}:
        raise DistractorError(
            f"{target}: a drawn distractor is a gold dependency or the target itself — "
            f"{sorted(set(got.names) & {target, *gold})}. The label would contradict the slot.")
    if len(set(got.names)) != len(got.names):
        raise DistractorError(f"{target}: duplicate distractor slots in {got.names}")
    return got


def _redistribute(got: TierDraw, missing: int, *, target: str, banned: set[str],
                  weights: Sequence[float], pools: PremisePools, hard: Sequence[str],
                  rng: Any) -> TierDraw:
    """Fill `missing` slots from the tiers that can still supply, in curriculum proportion.

    Order is hardest-first among the tiers that are not exhausted, so a corpus that cannot supply
    near-misses for a particular target gives up its slots to `retrieval_hard` before `sibling` and
    to `sibling` before `random`. The alternative — pad with `random` — makes the easiest tier
    absorb every shortfall, which is precisely backwards: it is easiest to run out of near-misses
    on the targets with fewest dependencies, and those are the ones already easiest to distract
    from.
    """
    order = [RETRIEVAL_HARD, SIBLING, RANDOM]
    del weights
    for tier in order:
        if missing <= 0:
            break
        pool = (list(hard) if tier == RETRIEVAL_HARD
                else pools.siblings_of(target) if tier == SIBLING
                else pools.universe)
        picked = _take(pool, missing, banned=banned, rng=rng)
        for nm in picked:
            if nm in banned:
                continue
            banned.add(nm)
            got.names.append(nm)
            got.tiers.append(tier)
            missing -= 1
    return got


def sample_distractors(target: str, gold: Sequence[str], *, k: int, pools: PremisePools,
                       hard: Sequence[str] = (), progress: float = 0.0, seed: int = 0,
                       epoch: int = 0, example_id: int = 0) -> TierDraw:
    """`k - |gold|` distractors at the curriculum point `progress`. The call `assemble` makes.

    Raises when `|gold| > k`: §3's sufficiency guarantee is that BASE contains every gold premise,
    and an example that cannot present them all is not a harder example but a false one. S6 drops
    those at build time (27 of 196,929 [m]); this is the second line of the same defence, at the
    point where `K` is chosen per example rather than fixed.
    """
    if len(gold) > k:
        raise DistractorError(
            f"{target}: {len(gold)} gold dependencies do not fit K={k}. §3's sufficiency guarantee "
            "is that BASE presents all of them; truncating would make it false.")
    return draw(target, gold, n=k - len(gold), weights=curriculum_weights(progress),
                pools=pools, hard=hard, seed=seed, epoch=epoch, example_id=example_id)
