"""§7 step 5: draw `K`, fill `BASE`, shuffle it, and re-point the proof. Once per example per epoch.

This is the only place a training instance is built, and it is three decisions and one relabel:

  1. **`K ~ U{8, 16, 32, 64}`** (§7.1) — "so the model generalises across `BASE` sizes rather than
     overfitting one arity". Drawn per example per epoch.
  2. **`K - |deps|` distractors** from `scmd.data.distractors`, mixed on the curriculum.
  3. **The slot order is a uniform permutation** — §7.1 calls this mandatory, "else the pointer head
     learns position priors — true dependencies must be uniform over slots".
  4. **The proof's pointer labels are re-pointed** from dep index to slot index.

WHY THE RELABEL IS A GATHER AND NOT A RE-TOKENISATION
────────────────────────────────────────────────────
`scmd.data.shard` stores a proof's premise reference as `V + j` where `j` indexes the example's
DEPENDENCY LIST, not the slot the premise will occupy. Slots are reshuffled every epoch, so
slot-indexed labels on disk would mean re-tokenising 160,654 proofs a hundred times. Here the
relabel is `slot_of[j]` applied to an array that was built once — which is also the §7 v1.2
amendment the plan schedules at this stage ("tokenise once, not per epoch").

WHAT `slot_tokens` IS, AND WHY IT IS PASSED IN
─────────────────────────────────────────────
Every slot's token sequence is precomputed: the gold ones travel in the shard, and the distractors'
are built once per run into a lookup keyed by name. Every key is now a real premise name — the
withdrawn near-miss tier was the one case where a slot's key named nothing in any environment and
its text had to come from the bank. Tokenising a distractor here would put a BPE call on the
per-epoch path for 60-odd slots per example — the exact cost §7's "steps 4–5 run every epoch"
cannot carry.

THE UNIFORMITY GATE, AND WHY IT IS SEEDED
─────────────────────────────────────────
S8 asks for the gold-slot distribution's chi-square to equal a committed reference to 1e-9 *and*
for that reference to satisfy `p > 0.001`. A seeded statistic asserted exactly gives both the
statistical reading and zero false alarms in CI; an unseeded one asserted loosely gives neither.
`gold_slot_histogram` is the measurement, and it is conditional on `K` because a prior that only
appears at `K = 8` would average away against 64 slots.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Final, Mapping, Sequence

from scmd.common.rng import example_seed, python_random
from scmd.common.schemas import K_CHOICES, K_MAX
from scmd.data.distractors import DistractorError, PremisePools, sample_distractors
from scmd.data.names import NamePool

#: Domain-separated sub-streams. The slot permutation and the `K` draw must not be able to move each
#: other: a run that changed only the curriculum would otherwise also change every `K`, and two
#: §9 arms that must differ in one thing would differ in two.
_K_STREAM: Final[int] = 0x4b
_PERM_STREAM: Final[int] = 0x50


class CorpusDriftError(ValueError):
    """The live `deps.jsonl` disagrees with the shard that was built from it.

    Its own class rather than a `DistractorError`, because the operator action is different: a
    distractor fault is a lookup to repair, and this is a corpus to rebuild (or an artifact to
    restore). Raised only from `assemble`, which is the one place the two sources meet.
    """


def choose_k(seed: int, epoch: int, example_id: int,
             choices: Sequence[int] = K_CHOICES) -> int:
    """`K ~ U{8, 16, 32, 64}` (§7.1), pure in `(seed, epoch, example_id)`.

    Its own derived stream, so the arity a model sees is independent of how many distractors the
    curriculum asked for at that epoch.
    """
    rng = python_random(example_seed(seed, epoch, example_id * 2 + _K_STREAM))
    return int(rng.choice(list(choices)))


def raised_k(k: int, n_deps: int) -> int | None:
    """`k`, or the smallest `K_CHOICES` member that fits `n_deps` gold premises; None if none does.

    ONE definition of `assemble`'s raise, because a K-bucketed stream must know an example's final
    `K` before the example is assembled — and a second copy of the rule would be a stream that
    groups by one `K` and a collate that pads to another. (Ported by hand from 13dfd81's bucketing
    half for the v5e pilot; the v5b selection half of that commit is not ported.)
    """
    if n_deps <= k:
        return k
    bigger = [c for c in K_CHOICES if c >= n_deps]
    return min(bigger) if bigger else None


@dataclass
class Assembled:
    """One epoch's view of one example. Everything a collate function needs and nothing else."""

    decl: str
    k: int
    target: Sequence[int]
    #: `V + slot` at a premise position — SLOT-indexed, unlike what the shard stores.
    proof: Sequence[int]
    #: `k` token sequences, in slot order. Empty slots are absent, not padded: padding is the
    #: collate function's job and it needs `k` to know how much.
    premises: list[Sequence[int]]
    #: slot -> the REAL premise occupying it. Never shown to the model since S8b; kept because
    #: evaluation has to decode a pointer back to a name Lean knows (`render_proof(base_names=…)`)
    #: and because every per-tier diagnostic is keyed by it.
    names: list[str]
    #: slot -> the RANDOMISED name the model actually reads, drawn per example from
    #: `scmd.data.names`. Gold and distractor slots draw from the SAME per-example list, indexed by
    #: slot position after the shuffle — two draws would let the name distribution itself separate
    #: gold from distractor, which is a worse leak than the one randomisation closes.
    slot_names: list[str]
    #: slot -> tier, `"gold"` for a true dependency.
    tiers: list[str]
    #: dep index -> slot. The gather that re-points the proof; kept for diagnostics.
    slot_of: list[int]
    #: what `choose_k` DREW, before §3's sufficiency guarantee raised it. Carried so the report can
    #: separate "the sampler is uniform" from "the corpus forces some examples up": an example with
    #: 9 gold dependencies cannot have K=8, and the deficit that creates in the realised histogram is
    #: a fact about mathlib's dependency tail, not about `choose_k`. Measured at seed 0 over 160,654
    #: examples: the drawn distribution is 0.32 sigma from uniform and the realised one 3.58.
    k_drawn: int = 0
    #: tier -> slots the curriculum ASKED for, before any pool was consulted.
    tier_want: dict[str, int] = field(default_factory=dict)
    #: tier -> `min(want, eligible)`, the most this example's pools could have supplied. The pair is
    #: carried up so the report can state the mixture's deviation against what the CORPUS allows and
    #: not only against the nominal endpoint — GAP-M2-012, where the two differ by 0.0390 on
    #: `sibling` (0.0562 before P4's entry repaired the module lookup) and the difference is a fact
    #: about mathlib's module sizes.
    tier_ceiling: dict[str, int] = field(default_factory=dict)
    #: tier -> the allocation the corpus ALLOWS once this example's own deficit is redistributed
    #: hardest-first. Per example, because `_redistribute` is per example — see `TierDraw.achievable`.
    tier_achievable: dict[str, int] = field(default_factory=dict)
    #: Tactic spans over `proof`, PASSED THROUGH untouched (S25): the dep->slot relabel above
    #: substitutes token VALUES positionwise, so build-time token indices stay valid through every
    #: epoch. `None` means the shard had no capability (pre-S25) — `collate` then ships no key and
    #: the objective's `p_tac > 0` refusal stays live; `[]` means a spans-bearing shard whose row
    #: has no tactics (a term proof), which `corrupt` handles row-wise.
    spans: Sequence[tuple[int, int]] | None = None

    @property
    def gold_slots(self) -> list[int]:
        return list(self.slot_of)

    def as_dict(self) -> dict[str, Any]:
        return {"decl": self.decl, "k": self.k, "n_gold": len(self.slot_of),
                "gold_slots": self.gold_slots,
                "tiers": {t: self.tiers.count(t) for t in sorted(set(self.tiers))}}


def assemble(example: Any, *, pools: PremisePools, slot_tokens: Mapping[str, Sequence[int]],
             vocab_size: int, names: NamePool, hard: Sequence[str] = (), progress: float = 0.0,
             seed: int = 0, epoch: int = 0, example_id: int = 0, k: int | None = None,
             lp: int | None = None, corpus_seed: int = 0) -> Assembled:
    """Build the epoch's instance for one shard example. Pure in `(seed, epoch, example_id)`.

    `example` is a `scmd.data.shard.Example` or the dict `ShardReader.example` returns plus `deps`.
    `k` overrides the draw, for the ablations that hold arity fixed and for `batch_golden`.

    A DISTRACTOR WITH NO TOKENS IS AN ERROR, NOT A DROPPED SLOT. Silently skipping it would make the
    realised `K` differ from the drawn one, and every arity statistic downstream would be measuring
    the lookup's coverage rather than the sampler.

    `names` IS NOT OPTIONAL, and the reason is a leak rather than a convenience. `slot_tokens` and
    the shard both hold each premise's REST — everything after the name — because since S8b the name
    is randomised per example. A default of "no pool" would mean a corpus of nameless slots, and a
    pool applied to only one kind of slot would mean the name distribution separates gold from
    distractor. Both are silent, so neither gets a default.
    """
    deps = list(getattr(example, "deps", None) or example["deps"])
    gold_tokens = list(getattr(example, "premises", None) or example["premises"])
    decl = getattr(example, "decl", None) or example["decl"]
    proof = list(getattr(example, "proof", None) or example["proof"])
    target = list(getattr(example, "target", None) or example["target"])
    # Spans: verbatim from a dict source (`None` = no capability, the reader's contract), content
    # from an `Example` (whose `spans` is never None). The `or []` on the dict branch is absent on
    # purpose — None must SURVIVE, it is what keeps corpus_v2 batches key-less at collate.
    if isinstance(example, dict):
        raw = example.get("spans")
        spans = [(int(a), int(b)) for a, b in raw] if raw is not None else None
    else:
        spans = [(int(a), int(b)) for a, b in getattr(example, "spans", ())]

    # THE LIVE ARTIFACT AND THE BAKED SHARD MUST AGREE, AND UNTIL NOW NOTHING CHECKED THAT THEY DID.
    #
    # `deps` comes from the LIVE `deps.jsonl` — `ScmdDataset.__getitem__` fills it from
    # `deps_by_decl`, which `ShardSource.from_host` loads off disk at run start. `gold_tokens` is
    # the array the SHARD baked at build time, and the shard persists no dep NAMES to check it
    # against (`ShardReader.example` returns decl/target/proof/premises). The two are zipped by
    # index below, and `slot_of` re-points the proof's baked `V + j` labels through the LIVE
    # `len(deps)`.
    #
    # So a `deps.jsonl` regenerated under an already-built shard silently changes what the model is
    # trained on, while `corpus_id`, `shard_manifest_sha` and `config_hash` all stay bit-identical —
    # `corpus_id` does not fold the deps artifact (`scmd.data.build.build_config_of`). A gained
    # entry surfaced as an `IndexError` from inside the slot loop, blaming the wrong thing; a lost
    # or merely REORDERED one produced no error at all and mislabelled every pointer in the proof.
    # That is the exact configuration a corpus rebuild leaves behind when the shard is not rebuilt
    # with it.
    if len(deps) != len(gold_tokens):
        raise CorpusDriftError(
            f"{decl}: the live deps.jsonl lists {len(deps)} dependencies and the shard baked "
            f"{len(gold_tokens)} premise slots. Refusing: the two are paired by index and the "
            f"proof's pointer labels are re-pointed through the live count, so continuing would "
            f"train on labels that name the wrong premise. Rebuild the shard against this "
            f"deps.jsonl (`make shards`), or restore the artifact the shard was built from.")

    # THE COUNT AGREEING DOES NOT MEAN THE ORDER DID, and that half is deliberately NOT checked
    # here. Comparing each gold slot against `slot_tokens[deps[i]]` would catch a reordering, but it
    # would also make the lookup authoritative for gold slots — and this module's contract is the
    # opposite ("the gold ones travel in the shard, and the distractors' are built once per run into
    # a lookup", above). It would additionally fire on the ~9k premises GAP-M2-001's bank join
    # recovered, which are rendered from the bank at build time and are absent from the train-time
    # premise universe. Reordering is caught once per run instead, by `deps_sha` in
    # `scmd.train.run.shard_identity`, which compares the artifact's BYTES and costs nothing per
    # example.
    if k is None:
        k = choose_k(seed, epoch, example_id)
    drawn = k
    if len(deps) > k:
        # `K` is drawn per example and the smallest choice is 8, so a target with more gold premises
        # than the draw allows is a real state. It is NOT truncated — §3's sufficiency guarantee is
        # the one promise the task makes — so `K` is raised to the smallest choice that fits.
        raised = raised_k(k, len(deps))
        if raised is None:
            raise DistractorError(
                f"{decl}: {len(deps)} gold dependencies exceed K_MAX={K_MAX}. S6 drops these at "
                "build time; an example that reaches here with one is a shard/geometry mismatch.")
        k = raised

    # The key the draw bans and finds siblings by: a view's target const_id (`target_key`, set by
    # `ScmdDataset` for a shard carrying gold ids), else the declaration name as before.
    key = (example.get("target_key") if isinstance(example, dict)
           else getattr(example, "target_key", None)) or decl
    d = sample_distractors(key, deps, k=k, pools=pools, hard=hard, progress=progress,
                           seed=seed, epoch=epoch, example_id=example_id)

    real_names = list(deps) + list(d.names)
    tiers = ["gold"] * len(deps) + list(d.tiers)
    tokens: list[Sequence[int]] = list(gold_tokens)
    for nm in d.names:
        toks = slot_tokens.get(nm)
        if toks is None:
            raise DistractorError(
                f"{decl}: no token sequence for distractor {nm!r}. Slots are tokenised ONCE per "
                "run (§7 v1.2); a missing entry would silently shrink K and every arity statistic "
                "downstream would be measuring this lookup instead of the sampler.")
        # The REST only; `lp` is applied after the name is prepended, below.
        tokens.append(list(toks))

    # THE SHUFFLE. Uniform over all `k` slots, in its own derived stream so it cannot be moved by
    # the curriculum or by `K`. §7.1 calls this mandatory: without it the pointer head learns that
    # the answer is in the first `|deps|` slots, which is true of every example as built above.
    perm = list(range(k))
    python_random(example_seed(seed, epoch, example_id * 2 + _PERM_STREAM)).shuffle(perm)

    # THE RANDOMISED NAMES. One draw per example, indexed by slot POSITION — so the name a slot
    # carries is decided after the shuffle and is independent of whether the slot is gold. Drawing
    # per tier, or baking gold names into the shard while distractors drew fresh ones, would make
    # the name distribution a classifier for the answer (`scmd.data.names`, and GAP-M2-003's lesson
    # arriving from the other side).
    picks = names.names_for(example_id, k, corpus_seed=corpus_seed)
    budget = lp or 0

    slotted_tokens: list[Sequence[int]] = [()] * k
    slotted_names: list[str] = [""] * k
    slotted_slot_names: list[str] = [""] * k
    slotted_tiers: list[str] = [""] * k
    for src, dst in enumerate(perm):
        j = picks[dst]
        toks = list(names.tokens[j]) + list(tokens[src])
        slotted_tokens[dst] = toks[:budget] if budget else toks
        slotted_names[dst] = real_names[src]
        slotted_slot_names[dst] = names.names[j]
        slotted_tiers[dst] = tiers[src]

    # dep index j occupied position j before the shuffle, so its slot is `perm[j]`.
    slot_of = [perm[j] for j in range(len(deps))]
    repointed = [(vocab_size + slot_of[i - vocab_size]) if i >= vocab_size else i for i in proof]
    # THE TARGET GETS THE SAME REMAP (corpus_v5c, ruling 2, 2026-09-26). A target-pointer shard
    # stores target pointers dep-indexed exactly like the proof's; passing them through unmapped
    # would leave each pointing at whatever slot its DEP INDEX happens to name after the shuffle —
    # a statement silently naming the wrong premises, with nothing raised. Inert on a target
    # carrying no id >= V (every pre-v5c shard).
    retargeted = [(vocab_size + slot_of[i - vocab_size]) if i >= vocab_size else i for i in target]

    return Assembled(decl=decl, k=k, target=retargeted, proof=repointed, premises=slotted_tokens,
                     names=slotted_names, slot_names=slotted_slot_names, tiers=slotted_tiers,
                     slot_of=slot_of, k_drawn=drawn, tier_want=dict(d.want),
                     tier_ceiling={t: d.ceiling(t) for t in d.want},
                     tier_achievable=d.achievable(len(d)), spans=spans)


# ══ the diagnostics S8 gates on ══════════════════════════════════════════════════════════════════
@dataclass
class SlotHistogram:
    """Where gold dependencies landed, conditional on `K`. §7.1's "uniform over slots".

    Conditional because a position prior that only shows at `K = 8` would average away against 64
    slots — and `K = 8` is where it would bite hardest, since 87% of pointer slots are padding
    there (GAP-M3-001's other half).
    """

    by_k: dict[int, list[int]] = field(default_factory=dict)
    k_freq: dict[int, int] = field(default_factory=dict)
    #: the same over what `choose_k` DREW. See `Assembled.k_drawn`.
    k_drawn_freq: dict[int, int] = field(default_factory=dict)
    #: examples whose K was raised because their gold set did not fit the draw.
    n_k_raised: int = 0
    by_tier: dict[str, int] = field(default_factory=dict)
    n_examples: int = 0
    #: tier -> slots asked for, and tier -> slots the pools could have supplied. Accumulated here
    #: rather than measured in a second pass because the eligible count is a by-product of the draw
    #: the draw already paid for: `random` scans all 100,853 universe names per example, so asking
    #: again would double the pass to learn a number this loop had in hand.
    want_by_tier: dict[str, int] = field(default_factory=dict)
    ceiling_by_tier: dict[str, int] = field(default_factory=dict)
    #: the per-example achievable allocations, summed. NOT `ceiling_by_tier` redistributed at the
    #: end: a corpus-wide redistribution credits an example whose siblings ran out with headroom
    #: that exists only in some other example's hard-negative list.
    achievable_by_tier: dict[str, int] = field(default_factory=dict)

    def observe(self, a: Assembled) -> None:
        self.n_examples += 1
        for t, w in (a.tier_want or {}).items():
            self.want_by_tier[t] = self.want_by_tier.get(t, 0) + w
        for t, c in (a.tier_ceiling or {}).items():
            self.ceiling_by_tier[t] = self.ceiling_by_tier.get(t, 0) + c
        for t, v in (a.tier_achievable or {}).items():
            self.achievable_by_tier[t] = self.achievable_by_tier.get(t, 0) + v
        self.k_freq[a.k] = self.k_freq.get(a.k, 0) + 1
        drawn = a.k_drawn or a.k
        self.k_drawn_freq[drawn] = self.k_drawn_freq.get(drawn, 0) + 1
        self.n_k_raised += int(drawn != a.k)
        hist = self.by_k.setdefault(a.k, [0] * a.k)
        for s in a.slot_of:
            hist[s] += 1
        for t in a.tiers:
            if t:
                self.by_tier[t] = self.by_tier.get(t, 0) + 1

    def chi2(self, k: int) -> tuple[float, int]:
        """`(chi-square, df)` of the slot histogram at `K = k` against uniform."""
        hist = self.by_k.get(k) or []
        n = sum(hist)
        if not hist or not n:
            return 0.0, 0
        exp = n / len(hist)
        return sum((o - exp) ** 2 / exp for o in hist), len(hist) - 1

    def k_deviation(self, *, drawn: bool = False) -> float:
        """Max |observed − 1/4| over `K_CHOICES`. S8's `k_freq_maxdev`.

        `drawn=True` measures `choose_k` alone; the default measures what the model actually sees.
        They differ by §3's sufficiency guarantee and not by anything about the sampler, which is
        why both are reported.
        """
        if not self.n_examples:
            return 0.0
        want = 1.0 / len(K_CHOICES)
        src = self.k_drawn_freq if drawn else self.k_freq
        return max(abs(src.get(c, 0) / self.n_examples - want) for c in K_CHOICES)

    def obs_over_exp_maxdev(self, k: int) -> float:
        hist = self.by_k.get(k) or []
        n = sum(hist)
        if not hist or not n:
            return 0.0
        exp = n / len(hist)
        return max(abs(o / exp - 1.0) for o in hist)

    def achievable_mix(self) -> dict[str, float]:
        """The mixture the corpus ALLOWS, over distractor slots — the nominal, corrected for supply.

        `[S8b].mixture_realised_maxdev` compares the realised mixture against §7.1's endpoint and
        so asks two questions at once: does the sampler ask for the right mixture, and can mathlib
        answer? GAP-M2-012 measured the second as no — the `sibling` tier's supply ceiling is
        0.2033 against a demand of 0.2502, and no legal reading of "same file / same namespace"
        reaches it. A bound that cannot be satisfied by any correct implementation is not a gate on
        the implementation.

        So the achievable mixture is the nominal one with each tier capped at what its pools could
        supply, and the deficit moved hardest-first exactly as `_redistribute` moves it. Comparing
        the realised mixture against THIS isolates the sampler, which is the half the project
        controls; `mixture_realised_maxdev` stays reported beside it so the corpus's own shortfall
        stays visible rather than being absorbed into a passing row.

        Summed from PER-EXAMPLE allocations (`TierDraw.achievable`) and not redistributed here.
        Doing it here — over corpus totals — was the first cut, and it read 0.0392 against a
        sampler whose `sibling` and `random` fractions matched to five decimals: it left every
        tier's headroom at zero by construction, so the deficit never moved and the whole of it
        landed on `retrieval_hard` as an apparent sampler error.
        """
        total = sum(self.want_by_tier.values())
        if not total:
            return {}
        return {t: round(v / total, 6) for t, v in sorted(self.achievable_by_tier.items())}

    def as_dict(self) -> dict[str, Any]:
        return {"n_examples": self.n_examples,
                "want_by_tier": dict(sorted(self.want_by_tier.items())),
                "ceiling_by_tier": dict(sorted(self.ceiling_by_tier.items())),
                "achievable_by_tier": dict(sorted(self.achievable_by_tier.items())),
                "achievable_mix": self.achievable_mix(),
                "k_freq": {str(c): self.k_freq.get(c, 0) for c in K_CHOICES},
                "k_freq_maxdev": round(self.k_deviation(), 6),
                "k_drawn_freq": {str(c): self.k_drawn_freq.get(c, 0) for c in K_CHOICES},
                "k_drawn_maxdev": round(self.k_deviation(drawn=True), 6),
                "n_k_raised": self.n_k_raised,
                "chi2": {str(k): round(self.chi2(k)[0], 6) for k in sorted(self.by_k)},
                "df": {str(k): self.chi2(k)[1] for k in sorted(self.by_k)},
                "obs_over_exp_maxdev": {str(k): round(self.obs_over_exp_maxdev(k), 6)
                                        for k in sorted(self.by_k)},
                "tier_mix": {t: round(v / max(1, sum(self.by_tier.values())), 6)
                             for t, v in sorted(self.by_tier.items())}}


def gold_slot_histogram(examples: Sequence[Any], *, pools: PremisePools,
                        slot_tokens: Mapping[str, Sequence[int]], vocab_size: int,
                        names: NamePool,
                        hard_by_decl: Mapping[str, Sequence[str]] | None = None,
                        progress: float = 0.0, seed: int = 0,
                        epoch: int = 0) -> SlotHistogram:
    """Assemble every example once and record where its gold premises landed. The S8 measurement."""
    h = SlotHistogram()
    for i, ex in enumerate(examples):
        decl = getattr(ex, "decl", None) or ex["decl"]
        a = assemble(ex, pools=pools, slot_tokens=slot_tokens, vocab_size=vocab_size, names=names,
                     hard=(hard_by_decl or {}).get(decl, ()), progress=progress, seed=seed,
                     epoch=epoch, example_id=i)
        h.observe(a)
    return h
