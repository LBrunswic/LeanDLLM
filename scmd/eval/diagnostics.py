"""§9's decode-order diagnostics — AFP and Kendall's τ transcribed, and premise precision/recall.

WHERE THESE COME FROM, AND THE TWO THINGS THE PLAN GOT WRONG ABOUT IT
────────────────────────────────────────────────────────────────────
`zhong2026parallelism`, `references/pdf/2601.15593.pdf`. §9 warns against reimplementing them from
the name, and the warning is sharper than it knew:

  * The definitions are in **§5.1**, "Metrics for Decoding Dynamics: AFP and Kendall's τ",
    equations (6) and (7). Not §3 — §3 is Preliminaries and contains neither.
  * **AFP is Average Finalization *Parallelism***. `grep -ic 'forward progress'` over the PDF
    returns 0; that phrase is not this paper's metric and is not any metric here.

Verbatim (reproduce with
`pdftotext -q references/pdf/2601.15593.pdf - | grep -n 'the number of effective'`, line 615):

    "Average Finalization Parallelism(AFP). For a generated sequence of length n, let c_i in
     {1, . . . , T} denote the decoding step at which token i is finalized. We define the number of
     effective decoding steps as Teff = |{ t | ∃ i s.t. c_i = t }|, i.e., the number of distinct
     steps that finalize at least one token. The Average Finalization Parallelism (AFP) is then

         AFP = n / Teff = n / |{ t | ∃ i s.t. c_i = t }|.        (6)

     Autoregressive decoding yields AFP ≈ 1, while a fully parallel decoder that finalizes all
     tokens in a single step achieves AFP = n."

    "Kendall's τ. To quantify the alignment between finalization and surface order, we adopt
     Kendall's τ (Abdi, 2007), a rank correlation coefficient from statistics. For a sequence of
     length n, it measures the correlation between token indices i and their finalization steps
     c_i. A pair of indices (i, j) with i < j is concordant if c_i < c_j and discordant if
     c_i > c_j. The metric is defined as:

         τ = (C - D) / (n(n - 1)/2),                             (7)

     where C and D are the numbers of concordant and discordant pairs, respectively. While AR
     decoding yields τ = 1 (strictly monotonic), τ < 1 indicates a non-monotonic generation order
     where future tokens may be finalized before their predecessors."

THE DENOMINATOR IS T_eff, NOT T — WHICH IS THE WHOLE POINT OF THE METRIC
───────────────────────────────────────────────────────────────────────
A sampler that runs 100 steps and finalizes something on 20 of them has AFP = n/20, not n/100. The
obvious wrong reimplementation is `n / total_steps`, and it differs from (6) exactly when a step
finalizes nothing — which is the common case for confidence-thresholded parallel decoding
(`wu2025fastdllm`) and therefore exactly the regime R5 is asking about. `afp` takes the `c_i`
vector and never sees T, so the wrong denominator is not reachable from this signature.

THE TIE HAZARD IN (7), WHICH THE PAPER DOES NOT RESOLVE
──────────────────────────────────────────────────────
(7) is Kendall's **τ-a**: the denominator is `n(n-1)/2`, the count of ALL pairs, and the paper's
concordant/discordant definition covers only `c_i < c_j` and `c_i > c_j`. A pair finalized at the
same step is neither. But parallel finalization is what this paper measures — AFP > 1 *means*
ties — so whenever the metric is interesting, `C + D < n(n-1)/2` and τ-a is mechanically pulled
toward 0 by the tied pairs. A fully parallel decoder scores τ = 0 with a perfectly defined order
relation, not because its order is uncorrelated but because it has no order at all. The paper
states no tie handling anywhere.

`kendall_tau` implements (7) **literally, as written, ties excluded from C and D and the
denominator uncorrected** — that is what "transcribe it" means, and a transcription that silently
improves its source is not one. `kendall_tau_b` is the tie-corrected variant beside it, labelled,
and it is NOT equation (7): report τ-a as the paper's metric, and τ-b only when the deflation is
the thing being discussed. Note that τ-b is *undefined* for a fully parallel decoder (its
denominator is zero there) and returns nan, where τ-a returns 0.0 — a second reason the literal
form is the primary.

Also worth stating because it is the likeliest silent divergence: `scipy.stats.kendalltau`
defaults to **τ-b**. A future reader who "checks our implementation against scipy" will find a
disagreement on every tied sequence, and it is scipy answering a different question. Neither scipy
nor numpy is imported here.

PREMISE PRECISION/RECALL — §9's PREMISE UTILISATION
──────────────────────────────────────────────────
"Premise utilisation: precision/recall of pointer emissions against gold dependencies" (§9). Set
semantics: a premise pointed at three times is one premise selected, so both sides are deduplicated
before counting.

Two things make the aggregate, not the per-example number, the one to report:

  * **25.8% of mathlib targets have zero dependencies** (§3.1 [m]). Recall is undefined there, and
    macro-averaging over examples has to invent a value for a quarter of the corpus. `micro_average`
    sums the counts instead, so an undefined example contributes what it actually knows.
  * **A working alternative scores as imprecise** (§7.1, `qu2021rocketqa`: 70% of top-retrieved
    unlabelled passages were actually positives in their hand-check). Precision is measured against the
    gold dep set, so a model that selects a different sufficient premise and produces a verifying
    proof is counted wrong here and right by pass@k. That is a known property of the metric, not a
    bug to filter away — R2 is read as "near-100% premise precision with low pass@1", and the
    false-negative rate is what makes that reading safe. **S16 DID NOT SAMPLE IT** — this line read
    "S16 samples it per `k1`" in the future tense until 2026-08-07, and the committed S16 report
    mentions `bm25`, `k1`, `retrieval` and `rocketqa` zero times (WORK_REVIEW WR-70). The work is
    owed and its owner is S17; the escape clause `plan/P8-gate/objective.md` wrote for exactly this
    case — *"the decision escalates to S17's full campaign — and the report says so"* — is what
    applies, and GAP-M2-002 on `reports/gaps/S17.json` is where it is recorded.
"""

from __future__ import annotations

import collections.abc
from collections import Counter
from dataclasses import dataclass
from math import isqrt
from typing import Final, Iterable, Sequence

__all__ = [
    "Concordance",
    "ContentMetrics",
    "DiagnosticsError",
    "PremisePRF",
    "afp",
    "concordance",
    "content_metrics",
    "effective_steps",
    "finalization_steps_from_schedule",
    "glob_sizes",
    "kendall_tau",
    "kendall_tau_b",
    "lcs_len",
    "live_len",
    "max_glob",
    "micro_average",
    "premise_prf",
]

#: The name the paper gives AFP, kept as a constant so a report can print it without an author
#: paraphrasing it back into "average forward progress" — the phrase that appears nowhere in the
#: source and that §9's warning is about.
AFP_FULL_NAME: Final[str] = "Average Finalization Parallelism"


class DiagnosticsError(ValueError):
    """Raised when a diagnostic is asked for a number the inputs do not define."""


def _validate_steps(steps: Sequence[int], *, min_len: int) -> None:
    """`c_i` must be a non-empty sequence of ints.

    Ints, strictly: both metrics are defined through `c_i == c_j`, and a float step would make ties
    depend on rounding — a decoder that finalized two tokens at the same step would silently stop
    being tied, which moves τ and AFP in opposite directions and reads as a real finding.
    """
    if not isinstance(steps, collections.abc.Sequence) or isinstance(steps, (str, bytes)):
        raise DiagnosticsError(f"finalization steps must be a sequence, got {type(steps).__name__}.")
    if len(steps) < min_len:
        raise DiagnosticsError(
            f"needs at least {min_len} token(s), got {len(steps)}."
            + (" τ's denominator n(n-1)/2 is zero for n < 2." if min_len > 1 else "")
        )
    for i, s in enumerate(steps):
        if isinstance(s, bool) or not isinstance(s, int):
            raise DiagnosticsError(
                f"c[{i}] = {s!r} is {type(s).__name__}, not int. Both metrics compare steps for "
                "EQUALITY, and float ties are a rounding accident rather than a decode event."
            )


def finalization_steps_from_schedule(schedule: Sequence[Iterable[int]], n: int) -> list[int]:
    """`[positions finalized at step 1, at step 2, ...]` -> the `c_i` vector (1-based steps).

    The conversion exists so callers do not each invent one. It enforces what (6) and (7) assume
    and a sampler log does not: every position is finalized exactly once. A position finalized
    twice is a remasking event (`wang2025remdm`) that these metrics have no definition for, and a
    position never finalized means the sequence was not fully decoded — both are findings, so both
    raise rather than producing a plausible number.

    Steps that finalize nothing are kept in the schedule and simply contribute no `c_i`, which is
    what makes `T_eff <= T` in (6) rather than an error.
    """
    if n < 1:
        raise DiagnosticsError(f"n must be >= 1, got {n}.")
    steps: list[int | None] = [None] * n
    for t, positions in enumerate(schedule, start=1):
        for p in positions:
            if not isinstance(p, int) or isinstance(p, bool) or not 0 <= p < n:
                raise DiagnosticsError(f"step {t} finalizes position {p!r}, outside [0, {n}).")
            if steps[p] is not None:
                raise DiagnosticsError(
                    f"position {p} is finalized at both step {steps[p]} and step {t}. Remasking "
                    "has no definition under (6)/(7); record it separately."
                )
            steps[p] = t
    missing = [i for i, s in enumerate(steps) if s is None]
    if missing:
        raise DiagnosticsError(
            f"{len(missing)} position(s) were never finalized (first: {missing[0]}). The sequence "
            "was not fully decoded, so n in (6) is not len(schedule's coverage)."
        )
    return [s for s in steps if s is not None]


def effective_steps(steps: Sequence[int]) -> int:
    """`T_eff = |{ t | ∃ i s.t. c_i = t }|` — distinct steps that finalized at least one token."""
    _validate_steps(steps, min_len=1)
    return len(set(steps))


def afp(steps: Sequence[int]) -> float:
    """Equation (6): `AFP = n / T_eff`. AR decoding gives ≈ 1; one-step parallel gives n.

    `steps[i]` is `c_i`, the decoding step at which token `i` was finalized. T — the number of
    steps the sampler ran — is deliberately not a parameter; see the module docstring.
    """
    _validate_steps(steps, min_len=1)
    return len(steps) / len(set(steps))


def glob_sizes(steps: Sequence[int]) -> list[int]:
    """Sorted-descending sizes of the finalization GLOBS: `[|{i : c_i = t}|` for each distinct t]`.

    A glob is the set of tokens finalized together at one step — the unit the superposition theory's
    `m^(1−k)` estimator is a statement about (`doc/theory-superposition-demasking.md`; the ceiling
    review §1.6): the `k` in that exponent is a glob's SIZE, because tokens committed in the same
    step are drawn from independent per-position marginals of the same mode mixture, and the chance
    they land in one mode decays geometrically in how many of them there are. Neither existing
    metric can express it: AFP is `n / T_eff`, which fixes only the MEAN glob size, and τ-a reads
    0 for a fully parallel decoder — one glob of size n and n globs of size 1 with a shuffled order
    are different mechanisms that (6) and (7) between them cannot separate.

    Invariants a caller can lean on: the sizes sum to `n`, their count is `effective_steps(steps)`,
    and `afp(steps)` is their mean. Sorted descending so `[0]` is `max_glob` and a truncated report
    (`glob_sizes[:5]`) keeps the tail that matters. T is not a parameter for the same reason it is
    not one to `afp`: a step that finalized nothing produced no glob.
    """
    _validate_steps(steps, min_len=1)
    return sorted(Counter(steps).values(), reverse=True)


def max_glob(steps: Sequence[int]) -> int:
    """The largest glob — the worst single `k` a trajectory paid `m^(1−k)` on. `glob_sizes[0]`.

    AR decoding gives 1 (every glob is a singleton); one-step parallel gives n. This is the number
    to read beside AFP: AFP near 1 with `max_glob` large means the mean hides one catastrophic
    parallel commit.
    """
    return glob_sizes(steps)[0]


@dataclass(frozen=True, slots=True)
class Concordance:
    """Pair counts behind (7), exposed because the deflation is only visible in `tied`."""

    concordant: int
    discordant: int
    tied: int
    n_pairs: int

    def __post_init__(self) -> None:
        if self.concordant + self.discordant + self.tied != self.n_pairs:
            raise DiagnosticsError("C + D + tied must exhaust the pairs.")


def concordance(steps: Sequence[int]) -> Concordance:
    """Count concordant, discordant and tied pairs `(i, j)` with `i < j`, per (7)'s definition.

    O(n²), which at `Ly` = 384 is 73,536 comparisons — cheaper than the check that produced the
    trajectory, and written the way the paper states it so that a hand-computed order can be
    verified against it line by line. An O(n log n) merge-sort count is available if a sequence
    length ever makes it matter; it would not be transcription.
    """
    _validate_steps(steps, min_len=2)
    n = len(steps)
    c = d = 0
    for i in range(n - 1):
        si = steps[i]
        for j in range(i + 1, n):
            sj = steps[j]
            if si < sj:
                c += 1
            elif si > sj:
                d += 1
    n_pairs = n * (n - 1) // 2
    return Concordance(concordant=c, discordant=d, tied=n_pairs - c - d, n_pairs=n_pairs)


def kendall_tau(steps: Sequence[int]) -> float:
    """Equation (7): `τ = (C - D) / (n(n-1)/2)` — Kendall's τ-a, ties uncorrected. THE metric.

    AR decoding gives 1.0. A reversed order gives -1.0. A fully parallel decoder gives **0.0**,
    because every pair is tied and ties are counted in the denominator but in neither C nor D —
    the deflation described in the module docstring, present in the source and preserved here.
    Read it beside `afp`: τ near 0 with AFP near 1 is a shuffled order, τ near 0 with AFP near n is
    no order at all, and (7) alone cannot tell them apart.
    """
    k = concordance(steps)
    return (k.concordant - k.discordant) / k.n_pairs


def kendall_tau_b(steps: Sequence[int]) -> float:
    """Tie-corrected τ-b. **Not equation (7)** — report it only alongside, never instead.

    `(C - D) / sqrt((n0 - n1)(n0 - n2))` with `n0` all pairs, `n1` pairs tied in the token index
    (always 0: indices are distinct) and `n2` pairs tied in the finalization step. This is what
    `scipy.stats.kendalltau` returns by default, which is the reason it is here at all: a reader
    who checks (7) against scipy finds a disagreement on every tied sequence, and this names it
    instead of leaving it to be rediscovered.

    Returns nan when every token is finalized at one step — `n2 = n0` makes the denominator zero.
    τ-a answers 0.0 there.
    """
    k = concordance(steps)
    tied_pairs = sum(t * (t - 1) // 2 for t in Counter(steps).values())
    denom_sq = k.n_pairs * (k.n_pairs - tied_pairs)
    if denom_sq <= 0:
        return float("nan")
    exact = isqrt(denom_sq)
    denom = float(exact) if exact * exact == denom_sq else denom_sq ** 0.5
    return (k.concordant - k.discordant) / denom


# ── premise utilisation (§9) ──────────────────────────────────────────────────────────────────────

@dataclass(frozen=True, slots=True)
class PremisePRF:
    """Counts first, ratios derived. `micro_average` sums the counts, which is the only aggregate
    that stays defined over the 25.8% of targets with no dependencies at all."""

    n_pred: int
    n_gold: int
    n_correct: int

    def __post_init__(self) -> None:
        if min(self.n_pred, self.n_gold, self.n_correct) < 0:
            raise DiagnosticsError("counts must be non-negative.")
        if self.n_correct > min(self.n_pred, self.n_gold):
            raise DiagnosticsError(
                f"n_correct={self.n_correct} exceeds min(n_pred={self.n_pred}, "
                f"n_gold={self.n_gold}); the intersection cannot outgrow either set."
            )

    @property
    def precision(self) -> float | None:
        """None when the model emitted no pointer — undefined, not 1.0.

        The "vacuously precise" convention would score a model that never selects anything at
        precision 1.0, which is the exact reading R2 turns on ("near-100% premise precision with
        low pass@1"). A model that emits nothing must not be able to produce that signature.
        """
        return None if self.n_pred == 0 else self.n_correct / self.n_pred

    @property
    def recall(self) -> float | None:
        """None when the target has no gold dependencies — 25.8% of mathlib, so not a corner."""
        return None if self.n_gold == 0 else self.n_correct / self.n_gold

    @property
    def f1(self) -> float | None:
        p, r = self.precision, self.recall
        if p is None or r is None or p + r == 0.0:
            return None
        return 2 * p * r / (p + r)


def premise_prf(predicted: Iterable[str], gold: Iterable[str]) -> PremisePRF:
    """Precision/recall of pointer emissions against gold dependencies, per example.

    Both sides are deduplicated: §5.3's pointers are emitted per occurrence, and a premise cited
    twice in one proof is one premise selected. Counting occurrences instead would make a proof
    that repeats one lemma look more precise than one that uses two.
    """
    p, g = set(predicted), set(gold)
    return PremisePRF(n_pred=len(p), n_gold=len(g), n_correct=len(p & g))


def micro_average(items: Iterable[PremisePRF]) -> PremisePRF:
    """Sum the counts across examples. The aggregate §9 reports.

    Micro, not macro, and the reason is measurable: a quarter of mathlib targets have no gold deps,
    so macro-averaging recall must either drop them (changing the population the number describes)
    or impute a value for them (inventing it). Summing counts does neither.
    """
    n_pred = n_gold = n_correct = 0
    for it in items:
        n_pred += it.n_pred
        n_gold += it.n_gold
        n_correct += it.n_correct
    return PremisePRF(n_pred=n_pred, n_gold=n_gold, n_correct=n_correct)


# ══ how a decoded proof compares to gold, as tokens ══════════════════════════════════════════════
# Moved here from `tools/measure/demask_fix_probe.py` when that prototype was deleted: its `Patched`
# fork of the step kernel had gone stale (two of its four variants had become the shipped baseline
# underneath it), but these metrics had not, and a metric that lives in a tool is a metric the next
# tool reimplements slightly differently.


def lcs_len(a: Sequence[int], b: Sequence[int]) -> int:
    """Longest common SUBSEQUENCE, the recall-oriented half of "the answer is in there somewhere".

    `difflib`'s ratio is symmetric — `2M/(len(a)+len(b))` — so a 6-token proof recovered perfectly
    inside 383 tokens of tail junk scores 0.03 and reads as "the model got it wrong". It did not: it
    got the content right and the sampler buried it. Splitting that ratio into RECALL
    (`lcs/len(gold)`, is the gold content present) and PRECISION (`lcs/len(pred)`, how much is
    around it) is what tells a length defect from a content defect, and they have opposite remedies.
    """
    if not a or not b:
        return 0
    prev = [0] * (len(b) + 1)
    for x in a:
        cur = [0]
        for j, y in enumerate(b):
            cur.append(prev[j] + 1 if x == y else max(prev[j + 1], cur[j]))
        prev = cur
    return prev[-1]


def live_len(ids: Sequence[int], *, pad_id: int) -> int:
    """One past the last non-`<pad>` position. The corpus writes no `<eos>`, so `<pad>` is the mark.

    NOT the count of non-`<pad>` tokens, deliberately: one stray token at position 300 makes a
    6-token proof read as 301 long, and that is the defect being measured rather than an artefact of
    measuring it. `ContentMetrics.junk_tail` counts the stray tokens themselves, and the two
    together separate "the model cannot find the end" from "the sampler committed three of them".
    """
    for i in range(len(ids) - 1, -1, -1):
        if ids[i] != pad_id:
            return i + 1
    return 0


@dataclass(frozen=True)
class ContentMetrics:
    """One decoded proof against its gold, in the six numbers that have different remedies."""

    gold_len: int
    pred_len: int
    junk_tail: int
    #: over the GOLD-LENGTH PREFIX only, so a variant cannot buy length correctness with wrong
    #: content — or the reverse.
    content_acc: float
    gold_recall: float
    precision: float
    prefix_acc: float
    content_exact: bool
    exact: bool

    def as_dict(self) -> dict[str, float | int | bool]:
        return {"gold_len": self.gold_len, "pred_len": self.pred_len, "junk_tail": self.junk_tail,
                "content_acc": round(self.content_acc, 6),
                "gold_recall": round(self.gold_recall, 6), "precision": round(self.precision, 6),
                "prefix_acc": round(self.prefix_acc, 6), "content_exact": self.content_exact,
                "exact": self.exact}


def content_metrics(pred: Sequence[int], gold: Sequence[int], *, pad_id: int) -> ContentMetrics:
    """Compare a decoded block to its gold block. Both are full `Ly` rows, `<pad>`-terminated."""
    n = live_len(gold, pad_id=pad_id)
    pl = live_len(pred, pad_id=pad_id)
    g_ids, p_ids = list(gold[:n]), list(pred[:pl])
    m = lcs_len(p_ids, g_ids)
    pref = 0
    for u, v in zip(p_ids, g_ids):
        if u != v:
            break
        pref += 1
    head = list(pred[:n])
    return ContentMetrics(
        gold_len=n, pred_len=pl,
        junk_tail=sum(1 for t in pred[n:] if t != pad_id),
        content_acc=sum(1 for u, v in zip(head, g_ids) if u == v) / max(n, 1),
        gold_recall=m / max(n, 1), precision=m / max(pl, 1), prefix_acc=pref / max(n, 1),
        content_exact=head == g_ids, exact=list(pred) == list(gold))
