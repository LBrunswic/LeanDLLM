"""§9's pass@k — Codex's estimator, transcribed, with `n <= k` refused at the call.

THE DEFINITION, VERBATIM
────────────────────────
R4 kills the project on pass@1, and pass@32 is the number this work will be quoted on out of
context. `chen2021codex` §2 defines it, from `references/pdf/2107.03374.pdf` (reproduce with
`pdftotext -q references/pdf/2107.03374.pdf - | grep -n 'we generate n'`, line 164):

    "Kulal et al. (2019) evaluate functional correctness using the pass@k metric, where k code
     samples are generated per problem, a problem is considered solved if any sample passes the
     unit tests, and the total fraction of problems solved is reported. However, computing pass@k
     in this way can have high variance. Instead, to evaluate pass@k, we generate n >= k samples
     per task (in this paper, we use n = 200 and k <= 100), count the number of correct samples
     c <= n which pass unit tests, and calculate the unbiased estimator

         pass@k := E      [ 1 - C(n-c, k) / C(n, k) ]      (1)
                    Problems

     Calculating this estimator directly results in very large numbers and numerical instability.
     In Figure 3, we include a numerically stable numpy implementation that simplifies the
     expression and evaluates the product term-by-term. One may be tempted to estimate pass@k with
     1-(1-p^)^k where p^ is the empirical estimate of pass@1, but we show that it is biased in
     Appendix A."

and Figure 3, the reference implementation (line 192):

    def pass_at_k(n, c, k):
        if n - c < k: return 1.0
        return 1.0 - np.prod(1.0 - k / np.arange(n - c + 1, n + 1))

`pass_at_k` below is that product, evaluated term by term. Not the binomial ratio: the paper's own
reason is quoted above — "calculating this estimator directly results in very large numbers and
numerical instability" — and the shape it recommends instead is the one a transcription owes it.
(`pass_at_k_exact` computes the ratio anyway, in exact rationals, as the reference the brute force
is compared against. Worth knowing why it can: the instability is a float64 property, not a
property of the formula. C(200,100) ~ 9e58 overflows the numeric stack Figure 3 was written
against, while Python's ints are arbitrary precision and `Fraction` divides them exactly. The two
paths agree to `FLOAT_TOL` at n = 200, k = 100, and `test_eval_passk.py` pins that against a
verbatim numpy transcription of Figure 3 rather than against this paragraph.)

WHY `n <= k` RAISES, AND WHY CODEX IS NOT THE REASON
───────────────────────────────────────────────────
**Codex requires `n >= k`, not `n > k`, and it does not call the `n = k` value biased.** Getting
this backwards is easy and the repo has to not do it. Appendix A, line 1617:

    "While all estimators mentioned previously are consistent, only the empirical estimate used by
     Kulal et al. (2019), and (1) are unbiased. Evaluating pass@k in an unbiased way with any
     number of samples n is important for fair comparison."

So the empirical "solved if any of k passes" estimate — which is exactly what (1) degenerates to at
n = k, since C(n,k) = 1 and C(n-c,k) = 0 for any c >= 1 — is unbiased too. What §2 says about it is
"can have **high variance**". The thing Codex calls biased is a different expression entirely, the
plug-in `1 - (1 - p^)^k`, "a consistent underestimate ... the gap doesn't fully close even when
n > 5k". That expression is not implemented in this module, deliberately.

`[S14].n_gt_k_enforced = true` is a decision **this project** takes, on variance grounds, and the
reason must be written as such: at n = k each problem contributes 0 or 1, so the per-problem
estimate carries no information about the sampling distribution at all, and a benchmark mean of
those indicators is the highest-variance unbiased estimate available. §9 pins `n = 64` for
`k in {1, 8, 32}` (`scmd.common.schemas.PASSK_N` / `PASSK_KS`) precisely so that margin is never
thin, and nothing about a returned float records which n produced it — so the call is the only
place the rule can be enforced.

The naive value still has to be computable — an S16 smoke run may only afford `n = k`, and a
comparison against a paper that reported it sometimes needs it. It is reachable only through
`pass_at_k_naive`, which returns a `NaiveEstimate` and not a float, so it cannot be written into a
`pass@k` row by passing the wrong variable ([S15]'s `naive_estimator_in_passk_rows = 0` enforces
the same rule one layer down, in the store).

THE BRUTE FORCE IS INDEPENDENT ON PURPOSE
─────────────────────────────────────────
`[S14].bruteforce_agree = 1.0` is worth nothing if the reference is an algebraic rearrangement of
the expression under test — that compares one expression to itself. `pass_at_k_bruteforce`
enumerates every k-subset of the n samples with `itertools.combinations` and counts the ones
containing a correct sample. It touches no binomial coefficient and no product, and it refuses
n > 12: C(64, 32) is 1.8e18 subsets, so an accidental call at §9's real n must fail loudly rather
than hang.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass
from fractions import Fraction
from math import comb
from typing import Final, Iterable, Mapping, Sequence

from scmd.common.schemas import PASSK_KS

__all__ = [
    "BRUTEFORCE_N_MAX",
    "FLOAT_TOL",
    "NaiveEstimate",
    "PassAtKError",
    "bruteforce_agree",
    "bruteforce_disagreements",
    "mean_pass_at_k",
    "pass_at_k",
    "pass_at_k_bruteforce",
    "pass_at_k_exact",
    "pass_at_k_naive",
    "pass_at_ks",
]

#: `pass_at_k_bruteforce` refuses above this. [S14] asks for agreement over all n <= 12, and
#: C(12,6) = 924 subsets is instant; C(64,32) = 1.8e18 is not, and the failure mode of letting it
#: through is a test run that never returns rather than one that fails.
BRUTEFORCE_N_MAX: Final[int] = 12

#: The exact rational and the enumerated fraction are compared as `Fraction`s and must be EQUAL —
#: that half of `bruteforce_agree` has no tolerance. This applies only to the float Figure 3's
#: product returns, where exact equality would be a claim about IEEE rounding rather than about the
#: estimator. 1e-12 is ~4,500 ulp at 1.0: far tighter than any pass@k difference R4 could turn on,
#: far looser than the accumulated rounding of an n-term product.
FLOAT_TOL: Final[float] = 1e-12


class PassAtKError(ValueError):
    """Raised when pass@k is asked for a number it cannot honestly produce."""


def _validate(n: int, c: int, k: int) -> None:
    """Shape checks shared by every entry point. Type first: `pass_at_k(64, 0.5, 1)` must not
    produce a plausible float via arithmetic coercion."""
    for name, v in (("n", n), ("c", c), ("k", k)):
        if isinstance(v, bool) or not isinstance(v, int):
            raise PassAtKError(f"{name} must be an int, got {v!r} ({type(v).__name__}).")
    if n < 1:
        raise PassAtKError(f"n must be >= 1, got {n}. pass@k over zero samples is not a number.")
    if k < 1:
        raise PassAtKError(f"k must be >= 1, got {k}.")
    if not 0 <= c <= n:
        raise PassAtKError(f"c must satisfy 0 <= c <= n, got c={c}, n={n}.")


def _require_n_gt_k(n: int, c: int, k: int) -> None:
    """`[S14].n_gt_k_enforced`, and the shortest `do_not_proceed_if` in `gates.toml`."""
    if n <= k:
        raise PassAtKError(
            f"pass@{k} needs n > k; got n={n}. At n = k this problem contributes "
            f"{'1' if c else '0'} and nothing else — the estimate is an indicator, carrying no "
            "information about the sampling distribution, and a benchmark mean of indicators is "
            "the highest-variance unbiased estimate available (chen2021codex §2: 'computing "
            "pass@k in this way can have high variance'; its Appendix A calls that estimate "
            "unbiased, so the objection is variance, not bias). §9 pins n = 64 for k <= 32 "
            "(schemas.PASSK_N/PASSK_KS). If you genuinely need the n = k value, call "
            "pass_at_k_naive() — it returns a labelled NaiveEstimate that cannot be spent as this."
        )


def _figure3(n: int, c: int, k: int) -> float:
    """Figure 3's product, term by term. Stdlib rather than numpy: the shape the paper recommends
    is the term-by-term product, and `np.prod` over `np.arange` is how that shape is spelled in a
    library `scmd.eval` does not otherwise need. `test_eval_passk.py` transcribes the numpy form
    verbatim and asserts this equals it.

    Assumes `_validate` has run.
    """
    if n - c < k:
        # Every k-subset contains a correct sample. Figure 3 writes this as a guard because the
        # product below would otherwise pass through a zero factor at i = k and lose the reason.
        return 1.0
    acc = 1.0
    for i in range(n - c + 1, n + 1):
        acc *= 1.0 - k / i
    return 1.0 - acc


def pass_at_k(n: int, c: int, k: int) -> float:
    """Codex's pass@k over `n` samples of which `c` verified. RAISES when `n <= k`.

    The one value that may be labelled unbiased anywhere downstream — not because the naive one is
    biased (it is not; see the module docstring) but because this is the one whose variance the
    label is worth having.
    """
    _validate(n, c, k)
    _require_n_gt_k(n, c, k)
    return _figure3(n, c, k)


def pass_at_k_exact(n: int, c: int, k: int) -> Fraction:
    """`1 - C(n-c, k) / C(n, k)` as an exact rational — definition (1) as written. RAISES `n <= k`.

    The reference `bruteforce_agree` compares against, and the second opinion on `pass_at_k`.
    `comb(n-c, k)` is 0 whenever `n-c < k`, which is Figure 3's `if n - c < k: return 1.0` arriving
    from the definition instead of as a special case someone has to remember to write.
    """
    _validate(n, c, k)
    _require_n_gt_k(n, c, k)
    return 1 - Fraction(comb(n - c, k), comb(n, k))


def pass_at_ks(n: int, c: int, ks: Sequence[int] = PASSK_KS) -> Mapping[int, float]:
    """`{k: pass@k}` for §9's pinned `k in {1, 8, 32}` by default. Raises if any `k >= n`.

    All-or-nothing deliberately: a partial dict whose missing key means "n was too small for that
    k" is a row a reader completes from memory, and the memory that completes it is `n = k`.
    """
    return {k: pass_at_k(n, c, k) for k in ks}


def mean_pass_at_k(samples: Iterable[tuple[int, int]], k: int) -> float:
    """`E_Problems[...]` from (1) — the mean over problems of each problem's own estimate.

    `samples` is `(n, c)` per problem. The expectation is the outer half of the definition and is
    written here rather than left to a caller, because the two ways to compute a benchmark pass@k
    (mean of per-problem estimates; one estimate from pooled totals) differ whenever `n` varies,
    and only the first is what (1) says.
    """
    vals = [pass_at_k(n, c, k) for n, c in samples]
    if not vals:
        raise PassAtKError("mean pass@k over zero problems is not a number.")
    return sum(vals) / len(vals)


@dataclass(frozen=True, slots=True)
class NaiveEstimate:
    """The `n = k` value, wrapped so it cannot be spent as the low-variance one.

    Not a float: `estimator` says which one it is and `unbiased` is False. The flag is a
    *reporting* claim, not a statistical one — Codex's Appendix A calls this estimate unbiased, and
    what it lacks is variance reduction — but "unbiased" is the word that travels with a quoted
    pass@32, and the store's job is to stop this value carrying it. A bare float would be
    indistinguishable from `pass_at_k`'s return the moment it left this module, which is the whole
    failure this type exists to make impossible.
    """

    value: float
    n: int
    c: int
    k: int
    estimator: str = "naive"
    unbiased: bool = False

    def __str__(self) -> str:
        return (f"pass@{self.k}={self.value:.6g} [naive, n={self.n} c={self.c}: high variance, "
                "NOT the n > k estimate]")


def pass_at_k_naive(n: int, c: int, k: int) -> NaiveEstimate:
    """Kulal's "solved if any of k samples passes", evaluated on the n samples available.

    Permits `n == k`, which is the only reason it exists. Same expression as `pass_at_k`, minus the
    `n > k` guard — the difference between the two functions is the guard and nothing else, which
    is what makes the guard the enforcement point rather than a decoration on one of two divergent
    implementations.
    """
    _validate(n, c, k)
    if n < k:
        raise PassAtKError(f"cannot draw k={k} samples from n={n}.")
    return NaiveEstimate(value=_figure3(n, c, k), n=n, c=c, k=k)


def pass_at_k_bruteforce(n: int, c: int, k: int) -> Fraction:
    """The estimand by exhaustive enumeration: of the C(n, k) subsets, how many contain a correct
    sample. Refuses `n > BRUTEFORCE_N_MAX`.

    Deliberately shares no algebra with either implementation — no binomial coefficient, no
    product, the denominator is a count of subsets actually enumerated, and which samples are
    correct is decided by looking at them. `[S14].bruteforce_agree` is evidence only while that
    stays true.

    Permits `n == k` (one subset), because n = k is exactly where the estimate's meaning is
    contested and enumeration is what settles it.
    """
    _validate(n, c, k)
    if k > n:
        raise PassAtKError(f"cannot draw k={k} samples from n={n}.")
    if n > BRUTEFORCE_N_MAX:
        raise PassAtKError(
            f"brute force refuses n={n} > {BRUTEFORCE_N_MAX}: it enumerates C(n, k) subsets, and "
            f"at §9's n=64, k=32 that is 1.8e18 of them. Use pass_at_k for real n."
        )
    correct = [i < c for i in range(n)]          # the first c samples verified; labels, not counts
    total = solved = 0
    for subset in itertools.combinations(range(n), k):
        total += 1
        if any(correct[i] for i in subset):
            solved += 1
    return Fraction(solved, total)


def bruteforce_disagreements(n_max: int = BRUTEFORCE_N_MAX) -> list[tuple[int, int, int]]:
    """Every `(n, c, k)` with `n <= n_max` and `k < n` where an implementation parts from the
    enumeration.

    Two comparisons per triple and only one carries a tolerance: the exact rational must be EQUAL
    to the enumerated fraction, and Figure 3's float must be within `FLOAT_TOL` of it.
    """
    bad: list[tuple[int, int, int]] = []
    for n in range(2, n_max + 1):
        for k in range(1, n):                     # k < n: pass_at_k refuses the rest by design
            for c in range(n + 1):
                ref = pass_at_k_bruteforce(n, c, k)
                exact_ok = pass_at_k_exact(n, c, k) == ref
                float_ok = abs(pass_at_k(n, c, k) - float(ref)) <= FLOAT_TOL
                if not (exact_ok and float_ok):
                    bad.append((n, c, k))
    return bad


def bruteforce_agree(n_max: int = BRUTEFORCE_N_MAX) -> float:
    """`[S14]`'s `passk.bruteforce_agree` — the fraction of triples on which they agree. 1.0."""
    total = sum(n + 1 for n in range(2, n_max + 1) for _ in range(1, n))
    if total == 0:
        raise PassAtKError(f"n_max={n_max} leaves no (n, c, k) triples to check.")
    return (total - len(bruteforce_disagreements(n_max))) / total
