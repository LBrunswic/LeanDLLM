"""§7.1's three tiers and the curriculum that mixes them. The per-epoch half of the data pipeline.

§7 puts steps 1–3 once and steps 4–5 every epoch, and this is step 4. Everything here is a pure
function of `(run_seed, epoch, example_id)` — never of worker id, iteration order or wall clock —
because §7.2's data-ceiling argument rests on the theorem repeating while the INSTANCE does not,
and §9's ablations compare runs that must have seen identical inputs. Both collapse if an epoch's
composition cannot be reproduced from its number.

WHY THIS FILE IS THE EXPERIMENT AND NOT PLUMBING
────────────────────────────────────────────────
"If distractors are uniform draws from 186,442 names, a topology lemma sits beside a `Nat` goal and
the model learns a shallow topic filter, not proof combinatorics. **This is the single largest risk
to the validity of the result.**" — §7.1. The tiers exist to make the discrimination problem real,
and each one fails differently:

  * `random` — uniform over the premise universe. Easy negatives; teaches basic filtering. Cheap,
    and the tier the curriculum starts on.
  * `sibling` — same file, else same namespace. Shared vocabulary with no topic shortcut. This is
    the tier DPR calls "gold negatives" (positives of other queries) and it needs no index.
  * `retrieval_hard` — top-scoring non-dependencies under BM25 (S7, `scmd.data.bm25`). Looks
    applicable, and carries the endpoint weight the withdrawn fourth tier used to.

THE FOURTH TIER IS WITHDRAWN, NOT DISABLED (2026-08-01; `scmd.common.schemas.DISTRACTOR_TIERS`
carries the argument in full). `near_miss` mutated a true dependency into a FALSE statement, and
every `BASE` slot must now carry a TRUE one — decisively because under a hypothesis-style substrate
a false premise lets a model derive `False` and score on verified pass@1 without selecting
anything, which corrupts R4. `scmd.data.nearmiss` and its bank are kept as the paraphrase tier's
raw material; nothing here draws from them.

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
§7.1 v1.2 anneals `(0.70, 0.25, 0.05)` to `(0.10, 0.25, 0.65)`. The classic bug is
interpolating each component independently against a mis-typed endpoint: the vector stays
plausible, sums to something near 1, and quietly reweights the corpus for the whole run.
`schemas.check_curriculum` is called on every vector this module produces, and S8's gate asks for
`|Σw − 1| < 1e-9` at 1,001 points rather than at the two endpoints.

A SHORT TIER IS REDISTRIBUTED, NOT PADDED WITH `random`
───────────────────────────────────────────────────────
`sibling` is now the tier that can run out — a one-declaration module supplies nothing, which is
why `siblings_of` falls back to the namespace. Falling back to `random` would mean a harder tier
silently becomes the easiest one exactly where the target is hardest to distract from, and the
realised mixture would drift from the nominal one with nothing reporting it. Instead the shortfall
is redistributed over the tiers that CAN still supply, hardest-first, and `TierDraw.shortfall`
records how much moved — so `[S8b].mixture_realised_maxdev` measures what the corpus can offer.

THE INTEGER REMAINDER IS ALLOCATED STOCHASTICALLY, AND THAT IS A GATE DECISION
─────────────────────────────────────────────────────────────────────────────
`tier_counts` used to hand the remainder to the largest fractional part. That is deterministic and
BIASED: at K=8 an example has ~5 distractor slots, the exact split `(0.5, 1.25, 3.25)` gives the
remainder to `random`, and the smallest weight is over-served at exactly the arities where the
rounding matters most. Simulated over corpus_v1's real `|gold|` distribution and the real
`choose_k` stream, allocator only, no pools [d]: largest-remainder lands at `maxdev 0.0033` against
`[S8b]`'s 0.0041 — passing, with 20% of the budget left for every real corpus effect, i.e. a gate
measuring its own rounding rule. Stochastic allocation off the per-example rng lands at 0.0004 and
makes `E[realised] = nominal` exactly, so a firing means a POOL could not supply the mixture, which
is a finding about mathlib rather than about the allocator.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from collections.abc import Sequence as _AbcSequence
from typing import Any, Final, Iterable, Mapping, Sequence

from scmd.common.rng import example_seed, python_random
from scmd.common.schemas import (CURRICULUM_END, CURRICULUM_START, DISTRACTOR_TIERS,
                                 check_curriculum)

RANDOM: Final[str] = "random"
SIBLING: Final[str] = "sibling"
RETRIEVAL_HARD: Final[str] = "retrieval_hard"

#: Below this many same-module premises, `siblings_of` falls back to the namespace. Named rather
#: than left as a literal default so `tools/measure/sibling_supply.py` measures the SHIPPED rule
#: instead of a copy of the number — GAP-M2-012 quotes its ceilings, and a tool that duplicates a
#: constant is a tool that reports the old value the day the constant moves.
MIN_SIBLING_POOL: Final[int] = 4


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
    """Split `n` slots over the tiers, exactly, with the remainder allocated STOCHASTICALLY.

    Still fully reproducible: `rng` is the example's own seeded stream, so two hosts building the
    same `(seed, epoch, example_id)` get the same counts. What changes against largest-remainder is
    the BIAS, not the determinism — see the module docstring. Each tier's floor is guaranteed and
    the `n - Σfloor` leftovers are drawn without replacement with probability proportional to the
    fractional parts, which makes `E[count_t] = n·w_t` exactly.

    `rng` was already in this signature, unused, with a docstring saying a draw "would also be
    defensible" and would be a one-line change. It was; this is it.
    """
    check_curriculum(weights)
    if n <= 0:
        return {t: 0 for t in DISTRACTOR_TIERS}
    exact = [n * float(w) for w in weights]
    base = [int(x) for x in exact]
    frac = [e - b for e, b in zip(exact, base)]
    for _ in range(n - sum(base)):
        total = sum(frac)
        if total <= 0.0:            # every fractional part already spent
            base[max(range(len(base)), key=lambda i: exact[i])] += 1
            continue
        x = rng.random() * total
        acc = 0.0
        for i in range(len(frac)):
            acc += frac[i]
            if x <= acc:
                base[i] += 1
                frac[i] = 0.0       # without replacement: a tier takes at most one leftover
                break
        else:                       # float accumulation fell short of `total`; take the last live
            i = max(range(len(frac)), key=lambda j: frac[j])
            base[i] += 1
            frac[i] = 0.0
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
    #: name -> the module that declares it. The `sibling` tier's first key, and it is keyed by NAME
    #: rather than by DRAWABLE name: a target has a module too, and `siblings_of` looks its own
    #: module up. Keeping the two sets equal is what broke the tier for 56% of corpus_v2 —
    #: GAP-M2-012, and `build`'s `drawable` argument is the repair.
    module_of: Mapping[str, str]
    #: module -> premises declared there, sorted. Same file, in mathlib's one-module-per-file layout.
    by_module: Mapping[str, tuple[str, ...]]
    #: namespace -> premises, sorted. The `sibling` fallback when a module is too small.
    by_namespace: Mapping[str, tuple[str, ...]]
    #: `universe` name -> its position, so the `random` tier can describe "everything but these
    #: three or four" without walking 100,853 names per example. Built once here because
    #: `PremisePools` is already the read-only, process-shared thing every worker forks; see
    #: `_take`'s `index` argument for what it costs not to have.
    universe_index: Mapping[str, int] = field(default_factory=dict)
    #: key -> its namespace, when a key is NOT a dotted name. A v5d view keys every slot by its
    #: database const_id (`scmd.data.view.universe`), and `"26895".rpartition(".")` has no namespace;
    #: without this map the sibling tier's namespace fallback would silently find nothing. Empty for
    #: a name-keyed corpus, which keeps reading the namespace off the name.
    namespace_of: Mapping[str, str] = field(default_factory=dict)

    #: NO `bank` FIELD SINCE S8b. It held the near-miss mutants, whose names exist in no
    #: environment; the tier is withdrawn and every slot is now an ordinary premise name. When the
    #: paraphrase tier lands it will need the same shape back — a slot whose TEXT is not the
    #: premise's own rendering — and it should arrive as its own field with its own certificate,
    #: not by reviving a name that meant something false.

    @staticmethod
    def build(module_of: Mapping[str, str],
              *, drawable: Iterable[str] | None = None,
              namespace_of: Mapping[str, str] | None = None) -> PremisePools:
        """`module_of` may name more than can be DRAWN, and `drawable` says which those are.

        THE TWO SETS ARE NOT THE SAME SET, and assuming they were is GAP-M2-012's inner defect.
        A slot must be renderable, so only the premise universe is drawable; but `siblings_of`
        looks up the TARGET's module, and a target no theorem cites is not in that universe. With
        one mapping serving both roles the lookup returned `()` for 108,165 of corpus_v2's 192,836
        targets, `min_pool` fell through to the namespace, and §7.1's "same file" half was silently
        unavailable for 56% of the corpus. Measured over the whole corpus with
        `tools/measure/sibling_supply.py` [m]: examples with NO eligible sibling 16,784 -> 2,885,
        and the tier's supply ceiling 0.203288 -> 0.222107 against a demand of 0.250196.

        It does not close the gap and it was never going to — no rule reaches 0.250196, the widest
        legal reading of "same file / same namespace" ceilinging at 0.233219 — and it is NOT
        monotone: 50,046 examples get a smaller pool, their file being thinner than the namespace
        they reached by accident, against 40,507 that gain. That is why it is a decision taken at
        P4's entry with the measurement in hand, and not a patch applied when the gate fired.

        `drawable=None` keeps the old behaviour exactly, which is what every caller that has only
        a premise universe still wants.
        """
        draw = set(module_of) if drawable is None else set(drawable)
        by_mod: dict[str, list[str]] = {}
        by_ns: dict[str, list[str]] = {}
        for name in sorted(draw):
            by_mod.setdefault(module_of.get(name, ""), []).append(name)
            ns = namespace_of.get(name, "") if namespace_of is not None else name.rpartition(".")[0]
            if ns:
                by_ns.setdefault(ns, []).append(name)
        universe = tuple(sorted(draw))
        return PremisePools(
            universe=universe,
            module_of=dict(module_of),
            by_module={k: tuple(v) for k, v in by_mod.items()},
            by_namespace={k: tuple(v) for k, v in by_ns.items()},
            universe_index={n: i for i, n in enumerate(universe)},
            namespace_of=dict(namespace_of or {}))

    def siblings_of(self, name: str, *, min_pool: int = MIN_SIBLING_POOL) -> tuple[str, ...]:
        """Same module, falling back to same namespace when the module is too small.

        Both, and in that order, because §7.1 says "same file / same namespace" and mathlib's
        modules are files. A one-declaration module would otherwise make the tier a no-op and the
        shortfall would silently land on `random`.

        GAP-M2-012 (S8b): this tier cannot be filled at §7.1's endpoint weight, and one part of the
        reason is here. `module_of` is keyed by the PREMISE UNIVERSE, so a target no theorem cites
        — 108,165 of corpus_v2's 192,836 — has no entry, the lookup below returns `()`, and "same
        file" degrades to "same namespace" for 56% of the corpus. Reading the target's module from
        S2's records takes the zero-eligible count 16,784 -> 2,885 and the ISOLATED ceiling
        0.203288 -> 0.222107, against a demand of 0.250196 — so it narrows the miss and cannot close
        it. LANDED at P4's entry (`build`'s `drawable`), taken as a decision with the measurement in
        hand rather than as a patch when the gate fired, because it is NOT monotone: 50,046 examples
        get a SMALLER pool, their file being thinner than the namespace they reached by accident,
        against 40,507 that gain. The IN-DRAW ceiling — what the committed report states, and not the
        same number — is 0.211033, and the realised miss is 0.0390.
        `tools/measure/sibling_supply.py` re-derives all of it.

        The tier's SCOPE is a §7.1 specification question rather than a supply accident: the mixture
        is a fraction of K while this pool is one file, and §7.1 defines the tier twice — as this
        locality predicate and as DPR's gold-of-other-queries, which is unbounded in K. The rungs and
        the arbiter are pre-registered in `[S8b].sibling_scope_ladder`; the treatment is
        `references/lean/notes/library-structure.md`.
        """
        pool = self.by_module.get(self.module_of.get(name, ""), ())
        if len(pool) >= min_pool:
            return pool
        ns = self.namespace_of.get(name, "") if self.namespace_of else name.rpartition(".")[0]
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
    #: per tier, what the curriculum ASKED for before any pool was consulted. With `shortfall` this
    #: separates the two questions `[S8b].mixture_realised_maxdev` was conflating: did the sampler
    #: ask for the nominal mixture (it does, 0.250196 for `sibling` against a nominal 0.25), and
    #: could the corpus answer (it cannot). GAP-M2-012.
    want: dict[str, int] = field(default_factory=dict)
    #: per tier, how many names the pool offered that were not already banned — the SUPPLY, measured
    #: at the moment of the draw and therefore net of the harder tiers taken before it. `min(want,
    #: eligible)` summed over the corpus is the ceiling the realised mixture is judged against.
    eligible: dict[str, int] = field(default_factory=dict)
    #: NO `texts` FIELD SINCE S8b — it carried the near-miss mutants' slot text, because a mutant
    #: name is in no environment. Every slot is now an ordinary premise name that `premise_text`
    #: can render, so a draw returns names and nothing else.
    shortfall: dict[str, int] = field(default_factory=dict)

    def __len__(self) -> int:
        return len(self.names)

    def as_dict(self) -> dict[str, Any]:
        return {"n": len(self.names), "tiers": dict(self.tier_counts()),
                "shortfall": dict(sorted(self.shortfall.items())),
                "want": dict(sorted(self.want.items())),
                "eligible": dict(sorted(self.eligible.items()))}

    def ceiling(self, tier: str) -> int:
        """`min(want, eligible)` — the most slots this tier could have been given, this example."""
        return min(self.want.get(tier, 0), self.eligible.get(tier, 0))

    def achievable(self, n: int) -> dict[str, int]:
        """The allocation the corpus ALLOWS for this example: `[S8b].mixture_vs_achievable_maxdev`.

        PER EXAMPLE, and that is the whole content of this method rather than an implementation
        detail. Aggregating supply corpus-wide and redistributing once gives a different — and
        flattering — answer: an example whose siblings ran out is credited with headroom that only
        exists in some *other* example's hard-negative list. The first cut of this gate did exactly
        that, and it read 0.0392 against a sampler whose `sibling` and `random` fractions match the
        model to five decimals. The deficit is a per-example quantity because `_redistribute` is.

        The rule mirrors `_redistribute` exactly: every tier takes `min(want, eligible)`, then the
        slots still empty go hardest-first to whatever tier still has eligible names left over.
        """
        got = {t: self.ceiling(t) for t in self.want}
        missing = n - sum(got.values())
        for tier in (RETRIEVAL_HARD, SIBLING, RANDOM):
            if missing <= 0:
                break
            spare = self.eligible.get(tier, 0) - got.get(tier, 0)
            take = min(missing, max(0, spare))
            got[tier] = got.get(tier, 0) + take
            missing -= take
        return got

    def tier_counts(self) -> dict[str, int]:
        out = {t: 0 for t in DISTRACTOR_TIERS}
        for t in self.tiers:
            out[t] = out.get(t, 0) + 1
        return out


class _EligibleView(_AbcSequence):
    """`pool` minus a handful of banned names, as a SEQUENCE, without ever materialising it.

    `random.sample` reaches a population only through `len()` and `population[j]` (CPython's
    selection-set branch, taken whenever the pool is larger than its `setsize` heuristic — 277 for
    `k = 64`, against a 100,853-name universe). So a view that answers those two questions produces
    the IDENTICAL sample, consuming the identical RNG state, in `O(len(banned))` instead of
    `O(len(pool))`. `test_the_eligible_view_draws_exactly_what_the_full_scan_draws` is what holds
    that to be true rather than argued.

    The mapping is `eligible[j] -> pool[j + shift]`, where `shift` is how many banned positions sit
    at or before the destination — resolved by walking the sorted banned positions, of which there
    are `|target| + |gold|`, mean 3.6 over corpus_v2.
    """

    __slots__ = ("_pool", "_holes", "_len")

    def __init__(self, pool: Sequence[str], holes: list[int]) -> None:
        self._pool = pool
        self._holes = holes                  # sorted positions of banned members within `pool`
        self._len = len(pool) - len(holes)

    def __len__(self) -> int:
        return self._len

    def __getitem__(self, j: Any) -> Any:
        if isinstance(j, slice):             # `random.sample` never slices; `list()` may.
            return [self[i] for i in range(*j.indices(self._len))]
        if j < 0:
            j += self._len
        idx = j
        for h in self._holes:                # each hole at or before us pushes the index up by one
            if h <= idx:
                idx += 1
            else:
                break
        return self._pool[idx]


def _take(pool: Sequence[str], k: int, *, banned: set[str], rng: Any,
          index: Mapping[str, int] | None = None) -> tuple[list[str], int]:
    """`(k distinct names from `pool` that are not banned, how many were eligible)`.

    Sampling WITHOUT replacement from the eligible subset rather than rejection-sampling the whole
    pool: a target whose module is mostly its own dependencies would otherwise loop for a long time
    and, on a small pool, could fail to terminate at all.

    The eligible COUNT rides back with the names because it is the supply half of GAP-M2-012.

    **`index` is what stops this being 85% of the training step.** Without it the eligible subset is
    built by scanning `pool`, and for the `random` tier `pool` is the whole 100,853-name universe —
    a 100k-element Python scan per example per epoch, to remove a mean of 3.6 names. Profiled on
    node1 at the S16 pre-flight: 34.8 ms of a 40.8 ms micro-batch assembly, against a 16.87 ms
    budget before `[S16].epochs_per_day` leaves its band. With `index` (a prebuilt `name -> position`
    map for `pool`) the same subset is described in `O(len(banned))` by `_EligibleView`, and the
    draw is bit-for-bit the one the scan produced.
    """
    # `len(index) == len(pool)` and not `index is not None`: an index that does not COVER its pool
    # reports every name it is missing as eligible, which both inflates the GAP-M2-012 supply figure
    # and lets a gold dependency into a slot. Caught by
    # `test_the_whole_draw_is_unchanged_by_the_index` while it was trying to force the scan path
    # with an empty index — an O(1) check against a failure whose other detector is a 4%-per-example
    # chance of tripping `draw`'s post-condition.
    if index is not None and len(index) == len(pool):
        holes = sorted(index[b] for b in banned if b in index)
        view = _EligibleView(pool, holes)
        n_elig = len(view)
        if not n_elig:
            return [], 0
        if k >= n_elig:
            return list(view), n_elig
        return rng.sample(view, k), n_elig
    eligible = [p for p in pool if p not in banned]
    if not eligible:
        return [], 0
    if k >= len(eligible):
        return list(eligible), len(eligible)
    return rng.sample(eligible, k), len(eligible)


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
    got = TierDraw(want=dict(counts))

    def add(tier: str, names: Sequence[str]) -> int:
        """Fill slots with `names`, skipping any already taken. Returns how many landed.

        `banned` is updated PER NAME rather than after the batch, because a batch could collide
        with itself. That was load-bearing for the withdrawn near-miss tier — two gold premises
        could carry mutants with the same generated name, and the free-name check was per PREMISE —
        and it is kept because the invariant it protects (`draw` never returns a duplicate slot) is
        about the ROWS, not about any one sampler.
        """
        n = 0
        for nm in names:
            if nm in banned:
                continue
            banned.add(nm)
            got.names.append(nm)
            got.tiers.append(tier)
            n += 1
        return n

    # HARDEST FIRST, because a tier drawn last has its shortfall decided by what the others
    # happened to leave, which makes the realised mixture depend on draw order rather than on the
    # corpus. `near_miss` used to lead for that reason; `retrieval_hard` inherits both its endpoint
    # weight and its place in the order.
    want = counts[RETRIEVAL_HARD]
    if want:
        picked, got.eligible[RETRIEVAL_HARD] = _take(list(hard), want, banned=banned, rng=rng)
        got.shortfall[RETRIEVAL_HARD] = want - add(RETRIEVAL_HARD, picked)

    want = counts[SIBLING]
    if want:
        picked, got.eligible[SIBLING] = _take(pools.siblings_of(target), want, banned=banned,
                                              rng=rng)
        got.shortfall[SIBLING] = want - add(SIBLING, picked)

    # RANDOM LAST, and it absorbs its own shortfall only. The redistribution below is what fills
    # the rest — see the module docstring on why a short tier is not padded with `random`.
    want = counts[RANDOM]
    if want:
        picked, got.eligible[RANDOM] = _take(pools.universe, want, banned=banned, rng=rng,
                                             index=pools.universe_index)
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

    Order is hardest-first among the tiers that are not exhausted, so a target whose module cannot
    supply siblings gives its slots to `retrieval_hard` before `random`. The alternative — pad with
    `random` — makes the easiest tier absorb every shortfall, which is precisely backwards: a
    target in a thin module is not thereby easier to distract from.
    """
    order = [RETRIEVAL_HARD, SIBLING, RANDOM]
    del weights
    for tier in order:
        if missing <= 0:
            break
        pool = (list(hard) if tier == RETRIEVAL_HARD
                else pools.siblings_of(target) if tier == SIBLING
                else pools.universe)
        picked, _n_elig = _take(pool, missing, banned=banned, rng=rng,
                                index=pools.universe_index if tier == RANDOM else None)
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
