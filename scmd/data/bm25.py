"""§7.1's `retrieval-hard` tier: BM25 over premise statement text.

WHAT THIS TIER IS FOR, AND THE CAUTION §7.1 ATTACHES TO IT
──────────────────────────────────────────────────────────
"top-scoring non-dependencies under BM25 over statement text — *looks* applicable". The tier exists
because uniform draws from 186,442 names put a topology lemma beside a `Nat` goal, and a model that
learns "same topic" has learned a topic filter rather than premise selection. §7.1 calls distractor
sampling "the single largest risk to the validity of the result".

§7.1 also attaches a caution this module has to answer with numbers rather than prose: BM25 is
lexical, Lean statements are short and symbol-dense and share heavy boilerplate, so "a purely lexical
tier may be *easier* than intended rather than harder. Default `k1`/`b` are tuned for prose and
should be re-tuned or at minimum reported." Hence `sweep`, which reports the whole grid by
mean-rank-of-true-deps, and `discriminability`, which reports how far the gold premises sit above
the hard negatives in the same lexical space.

THE GAP IS REPORTED, NOT GATED, AND THAT IS DELIBERATE
─────────────────────────────────────────────────────
`gates.toml` sets `discriminability_gap_report_only = true`. A LARGE gold-vs-hard gap means the gold
premise is lexically separable from its hardest lexical neighbours — R2's signature, "distractors
trivially separable". There is no threshold at which that becomes a pass or a fail before the model
exists; what matters is that it is visible per commit rather than discovered after a 21.5 h run.
The one thing that IS gated is the direction: `score(retrieval-hard) > score(random)`, i.e. the tier
is harder than the tier it is supposed to be harder than.

TWO CHOICES THAT ARE NOT DEFAULTS
─────────────────────────────────
  * **The idf is clamped.** The Robertson–Sparck-Jones form `ln((N - df + 0.5)/(df + 0.5))` goes
    NEGATIVE once a term appears in more than half the collection, and then a document is penalised
    for containing it — the highest-scoring documents become the ones that OMIT the query's
    commonest symbols. The default scheme is Lucene's `ln(1 + x)`, which is monotone and strictly
    positive; the RSJ form is kept, floored, so the report can show what the clamp is worth instead
    of asserting it.

    The expectation this was written against was that Lean signatures would make the case
    structural, with `:`, `(`, `→` and the type-class boilerplate in most of the corpus. Measured on
    the real premise universe, it is **4 terms of 198,322** — so the clamp is a correctness guard on
    a handful of tokens, not a repair of the ranking. Reported rather than quietly dropped: a
    defence that turns out to be cheap is still worth having, and the size of the thing it defends
    against is a fact about the corpus that the next person should not have to re-derive.
  * **The document text is `name : type`** — the exact slot text `scmd.data.premise.render_premise`
    produces and the shard carries, name included. A retrieval tier scored on text the model never
    sees would be measuring a different corpus. The name is real lexical evidence (`Nat.succ_le_iff`
    shares `Nat` and `le` with a `Nat`/`≤` goal), and it is evidence the model has too.

WHY NUMPY AND NOT A DICT OF POSTINGS
────────────────────────────────────
The sweep scores ~100k premises against ~1k targets at every point of a `k1 × b` grid. Term postings
are gathered ONCE per query — `k1` and `b` change only the tf-saturation weight, never which
documents a term reaches — and the grid is then twenty re-weightings of the same gathered arrays.
That is the difference between a pass that runs in minutes and one that does not run.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any, Callable, Final, Iterable, Mapping, Sequence

#: Identifiers (dotted, primed) and single non-alphanumeric characters. The same basis
#: `scmd.data.splits._TOKEN` uses for near-duplicate shingles, so the two lexical views of a
#: statement in M2 are the same view.
_TOKEN: Final[re.Pattern[str]] = re.compile(r"[A-Za-z_][A-Za-z0-9_.']*|[^\sA-Za-z0-9]")

#: Splits a dotted identifier into its components AND its underscore-separated words.
#: `Nat.succ_le_iff` -> `Nat.succ_le_iff`, `Nat`, `succ_le_iff`, `succ`, `le`, `iff`.
#:
#: Mathlib names are a controlled vocabulary that spells out the statement — `add_le_add_left` says
#: what it is — so the sub-words carry most of the signal a lexical retriever can see. Keeping the
#: full name as well is what lets an exact-name match outrank a coincidence of parts.
_NAME_PART: Final[re.Pattern[str]] = re.compile(r"[A-Za-z0-9]+")

#: A one-letter ASCII identifier is a binder name (`a`, `n`, `f`), and `x✝` is an inaccessible one.
#: Both name a variable rather than a fact — `theorem foo (a : α)` and `theorem foo (b : α)` are the
#: same theorem — so they are dropped, exactly as `splits.shingles` drops them.
def _is_binder_name(tok: str) -> bool:
    return tok.endswith("✝") or (len(tok) == 1 and tok.isascii() and tok.isalpha())


def statement_terms(text: str) -> list[str]:
    """The bag of terms a premise statement contributes.

    Dotted names are kept whole AND split, so `Finset.sum_le_sum` matches a query mentioning
    `Finset`, a query mentioning `sum`, and a query naming the lemma itself — at three different
    idf weights, which is the ranking behaviour the tier wants. Repetition is kept: BM25's tf term
    is the whole reason the model is not a set-cover.
    """
    out: list[str] = []
    for tok in _TOKEN.findall(text or ""):
        if _is_binder_name(tok):
            continue
        if not (tok[0].isalpha() or tok[0] == "_"):
            out.append(tok)
            continue
        # One OCCURRENCE contributes each of its pieces once. `Nat.succ_le_iff` decomposes two ways
        # — by dot and by word — and both produce `Nat`; counting it twice would make a dotted name
        # score as if the namespace were written twice, which is a property of the decomposition
        # rather than of the statement.
        pieces = dict.fromkeys([tok, *_NAME_PART.findall(tok),
                                *(c for c in tok.split(".") if c)])
        out.extend(pieces)
    return out


#: Lucene's `ln(1 + (N - df + 0.5)/(df + 0.5))`. Strictly positive and monotone decreasing in `df`.
LUCENE: Final[str] = "lucene"
#: Robertson–Sparck-Jones `ln((N - df + 0.5)/(df + 0.5))`, floored at `idf_floor`. Negative above
#: `df = N/2` before the floor, which is what the floor is for.
RSJ: Final[str] = "rsj"
IDF_SCHEMES: Final[tuple[str, ...]] = (LUCENE, RSJ)


@dataclass(frozen=True)
class Bm25Params:
    """`k1`, `b`, and the idf clamp. Frozen so a score can be attributed to a parameterisation."""

    k1: float = 1.2
    b: float = 0.75
    idf_scheme: str = LUCENE
    #: Only consulted under `RSJ`. Zero, not a small epsilon: a term in more than half the
    #: collection should contribute NOTHING, not a negative amount and not a tie-breaking sliver.
    idf_floor: float = 0.0

    def as_dict(self) -> dict[str, Any]:
        return dict(self.__dict__)


def idf(df: int, n_docs: int, params: Bm25Params = Bm25Params()) -> float:
    """Inverse document frequency under the configured scheme, clamped."""
    if params.idf_scheme not in IDF_SCHEMES:
        raise ValueError(f"unknown idf scheme {params.idf_scheme!r}; known: {IDF_SCHEMES}")
    x = (n_docs - df + 0.5) / (df + 0.5)
    if params.idf_scheme == LUCENE:
        return math.log(1.0 + x)
    return max(params.idf_floor, math.log(x))


def brute_force_score(query: Sequence[str], doc: Sequence[str], *, df: Mapping[str, int],
                      n_docs: int, avgdl: float, params: Bm25Params = Bm25Params()) -> float:
    """BM25 of one query against one document, computed from raw term lists.

    THE REFERENCE, AND THE REASON IT EXISTS
    ───────────────────────────────────────
    `gates.toml` asks for "BM25 vs brute force to 1e-9". This is the brute force: no index, no
    postings, no accumulation order that could differ from a textbook's. `Bm25Index` exists only to
    make the same number reachable in milliseconds over 100k documents, and if the two ever disagree
    the index is wrong — the definition is here.

    Every distinct query term contributes once, weighted by its frequency in the document. A query
    term repeated twice does not count twice; that is BM25 and not a simplification.
    """
    if not doc:
        return 0.0
    tf: dict[str, int] = {}
    for t in doc:
        tf[t] = tf.get(t, 0) + 1
    dl = len(doc)
    norm = params.k1 * (1.0 - params.b + params.b * dl / avgdl) if avgdl > 0 else params.k1
    total = 0.0
    for term in dict.fromkeys(query):
        f = tf.get(term, 0)
        if not f:
            continue
        total += idf(int(df.get(term, 0)), n_docs, params) * (f * (params.k1 + 1.0)) / (f + norm)
    return total


class Bm25Index:
    """A flat postings index over premise statements. Built once, swept many times.

    `names[i]` is document `i`'s premise name; `postings[term]` is `(doc_ids, tfs)` as numpy arrays.
    Nothing here is mutable after construction — the sweep re-weights, it never re-indexes.
    """

    def __init__(self, docs: Mapping[str, str] | Sequence[tuple[str, str]], *,
                 params: Bm25Params = Bm25Params(),
                 terms: Callable[[str], list[str]] = statement_terms):
        """`terms` is the DOCUMENT REPRESENTATION, and it is the only thing an alternative
        retrieval signal is allowed to change.

        Swapping it leaves `gather`, `score_all`, `ranks_of`'s pessimistic tie policy, `sweep` and
        `discriminability` byte-identical, so a difference between two arms is attributable to the
        representation and to nothing else. That is the whole point of the seam: GAP-M2-002 asks
        whether a TYPED signal beats a lexical one, and a comparison that also changed the
        estimator would answer a different question. A caller passing a different `terms` must pass
        the same one to every index it intends to compare.
        """
        import numpy as np

        items = sorted(docs.items()) if isinstance(docs, Mapping) else list(docs)
        self.names: tuple[str, ...] = tuple(n for n, _ in items)
        self.index_of: dict[str, int] = {n: i for i, n in enumerate(self.names)}
        self.params = params
        self.terms_fn = terms

        raw: dict[str, dict[int, int]] = {}
        doclen = np.zeros(len(items), dtype=np.float64)
        self._terms: list[list[str]] = []
        for i, (_, text) in enumerate(items):
            doc_terms = terms(text)
            self._terms.append(doc_terms)
            doclen[i] = len(doc_terms)
            for t in doc_terms:
                raw.setdefault(t, {})
                raw[t][i] = raw[t].get(i, 0) + 1
        self.doclen = doclen
        self.avgdl: float = float(doclen.mean()) if len(items) else 0.0
        self.n_docs: int = len(items)
        self.df: dict[str, int] = {t: len(d) for t, d in raw.items()}
        self.postings: dict[str, tuple[Any, Any]] = {
            t: (np.fromiter(sorted(d), dtype=np.int64, count=len(d)),
                np.asarray([d[k] for k in sorted(d)], dtype=np.float64))
            for t, d in raw.items()}

    # ── introspection the report needs ───────────────────────────────────────────────────────────
    def doc_terms(self, i: int) -> list[str]:
        """The term list of document `i` — what `brute_force_score` is handed."""
        return list(self._terms[i])

    def negative_idf_terms(self) -> int:
        """How many distinct terms the UNCLAMPED RSJ idf would score below zero.

        The measurement behind the clamp: over prose this is a stopword rounding error, over Lean
        signatures it is `:`, `(`, `→`, `∀` and the type-class preamble — the tokens every statement
        has. Reported, so "the idf is clamped" is a number rather than a claim.
        """
        half = self.n_docs / 2.0
        return sum(1 for d in self.df.values() if d > half)

    def as_dict(self) -> dict[str, Any]:
        return {"n_docs": self.n_docs, "n_terms": len(self.df),
                "avgdl": round(self.avgdl, 4),
                "negative_idf_terms": self.negative_idf_terms(),
                "params": self.params.as_dict()}

    # ── scoring ──────────────────────────────────────────────────────────────────────────────────
    def gather(self, query: Sequence[str]) -> tuple[Any, Any, Any]:
        """`(doc_ids, tfs, idf_per_posting)` for every posting any query term reaches.

        Separated from `score` because `k1` and `b` do not change WHICH postings a query touches —
        only how a term frequency is saturated. The sweep gathers once and re-weights twenty times.
        The idf DOES depend on the scheme, so it travels with the parameters, not with the gather;
        this returns the raw df instead and `score` turns it into an idf.
        """
        import numpy as np

        ids, tfs, dfs = [], [], []
        for term in dict.fromkeys(query):
            p = self.postings.get(term)
            if p is None:
                continue
            ids.append(p[0])
            tfs.append(p[1])
            dfs.append(np.full(len(p[0]), self.df[term], dtype=np.float64))
        if not ids:
            empty = np.empty(0, dtype=np.int64)
            return empty, np.empty(0, dtype=np.float64), np.empty(0, dtype=np.float64)
        return np.concatenate(ids), np.concatenate(tfs), np.concatenate(dfs)

    def score_all(self, query: Sequence[str], *, params: Bm25Params | None = None,
                  gathered: tuple[Any, Any, Any] | None = None) -> Any:
        """A dense `float64` score per document. `O(sum of df over query terms)`."""
        import numpy as np

        p = params or self.params
        doc_ids, tfs, dfs = gathered if gathered is not None else self.gather(query)
        out = np.zeros(self.n_docs, dtype=np.float64)
        if not len(doc_ids):
            return out
        x = (self.n_docs - dfs + 0.5) / (dfs + 0.5)
        w = np.log1p(x) if p.idf_scheme == LUCENE else np.maximum(p.idf_floor, np.log(x))
        norm = p.k1 * (1.0 - p.b + p.b * self.doclen[doc_ids] / (self.avgdl or 1.0))
        contrib = w * (tfs * (p.k1 + 1.0)) / (tfs + norm)
        return np.bincount(doc_ids, weights=contrib, minlength=self.n_docs)

    def score_of(self, query: Sequence[str], name: str, *,
                 params: Bm25Params | None = None) -> float:
        """One document's score, through `brute_force_score`. The definition, not the index."""
        i = self.index_of[name]
        return brute_force_score(query, self._terms[i], df=self.df, n_docs=self.n_docs,
                                 avgdl=self.avgdl, params=params or self.params)

    def top(self, query: Sequence[str], k: int, *, exclude: Iterable[str] = (),
            params: Bm25Params | None = None,
            scores: Any = None) -> list[tuple[str, float]]:
        """The `k` highest-scoring documents, with `exclude` removed BEFORE the selection.

        WHY EXCLUSION IS NOT A POST-FILTER
        ──────────────────────────────────
        `gold_in_hard_negatives_max = 0`, with no tolerance. Taking the top `k + |exclude|` and
        filtering afterwards is the version of this that silently fails: it is correct only while
        every excluded name happens to land in that window, and the row where it does not is a
        training example whose "distractor" is the answer. Excluded documents are set to `-inf`
        here, so they cannot be selected at all — the postcondition is structural.

        Documents that no query term reaches score exactly 0 and are eligible; a corpus where fewer
        than `k` documents score above zero returns fewer than `k` rows rather than padding with
        arbitrary names.
        """
        import numpy as np

        s = self.score_all(query, params=params) if scores is None else np.array(scores, copy=True)
        for n in exclude:
            i = self.index_of.get(n)
            if i is not None:
                s[i] = -np.inf
        k = min(k, self.n_docs)
        if k <= 0:
            return []
        idx = np.argpartition(-s, k - 1)[:k]
        idx = idx[np.argsort(-s[idx], kind="stable")]
        return [(self.names[int(i)], float(s[int(i)])) for i in idx if np.isfinite(s[int(i)])]

    def ranks_of(self, query: Sequence[str], names: Sequence[str], *,
                 params: Bm25Params | None = None, scores: Any = None,
                 exclude: Iterable[str] = ()) -> list[int]:
        """The 1-based rank of each of `names` in the full ranking. Ties broken pessimistically.

        A tie is resolved AGAINST the premise being measured — its rank is the number of documents
        scoring at least as high. Mean-rank-of-true-deps is the sweep's objective, and an optimistic
        tie-break would let a parameterisation that scores everything identically report rank 1.
        """
        import numpy as np

        s = self.score_all(query, params=params) if scores is None else np.asarray(scores)
        drop = [self.index_of[n] for n in exclude if n in self.index_of]
        if drop:
            s = np.array(s, copy=True)
            s[drop] = -np.inf
        out = []
        for n in names:
            i = self.index_of.get(n)
            if i is None:
                continue
            out.append(int(np.count_nonzero(s >= s[i])))
        return out


def build_index(premise_text: Mapping[str, str], *,
                params: Bm25Params = Bm25Params(),
                terms: Callable[[str], list[str]] = statement_terms) -> Bm25Index:
    """`{full_name: rendered statement} -> Bm25Index`. One place the corpus becomes a collection."""
    return Bm25Index(premise_text, params=params, terms=terms)


# ══ the measurements §7.1 asks for ═══════════════════════════════════════════════════════════════
#: One evaluation row: a target, the text it is queried by, and the premises that actually prove it.
Query = tuple[str, str, Sequence[str]]

#: The grid §7.1's caution asks to be swept. `b = 0` turns length normalisation OFF entirely and
#: `b = 1` is full normalisation; the parameter is not meaningful outside `[0, 1]`, so that side of
#: the grid is complete by definition and a boundary optimum there is an answer rather than a
#: truncation.
#:
#: `k1` HAS NO SUCH CEILING, and the sweep kept finding its optimum at the edge — 11,028 at
#: `k1 = 2`, 10,311 at `k1 = 6`, each extension improving less than the last. A grid whose argmin is
#: on its own boundary has not measured the argmin, it has measured the boundary, so the range runs
#: to where the curve flattens instead.
#:
#: WHAT THE SHAPE MEANS, AND IT IS §7.1'S CAUTION ANSWERED. `k1` controls TERM-FREQUENCY SATURATION
#: — the assumption that a word occurring ten times says little more than a word occurring three
#: times, which is what distinguishes BM25 from plain tf-idf. As `k1 → ∞` the saturation vanishes and
#: the tf term tends to `tf / norm`. Over Lean signatures the mean rank of the true dependencies
#: improves monotonically in that direction, so the modelling assumption BM25 exists for is not one
#: this corpus supports: a premise sharing a symbol five times with the goal really is about five
#: times more relevant than one sharing it once, because there are no stopwords, no synonyms and no
#: rhetorical repetition — a repeated symbol is a repeated occurrence of the same mathematical
#: object. The report carries the whole grid, so the flat top is visible rather than asserted.
DEFAULT_K1: Final[tuple[float, ...]] = (0.6, 0.9, 1.2, 1.5, 2.0, 3.0, 4.0, 6.0, 10.0, 20.0)
DEFAULT_B: Final[tuple[float, ...]] = (0.0, 0.25, 0.5, 0.75, 1.0)


@dataclass
class SweepCell:
    """One `(k1, b)` point, scored by where the true dependencies land in the full ranking."""

    k1: float
    b: float
    idf_scheme: str = LUCENE
    n_ranked: int = 0
    rank_sum: int = 0
    #: How many true deps land in the top 10 / 64 — 64 because that is `K_MAX`, i.e. the number of
    #: slots a BASE has, so `recall_at_k` is "could this retriever have supplied the answer at all".
    n_top10: int = 0
    n_top64: int = 0
    ranks: list[int] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.ranks is None:
            self.ranks = []

    def observe(self, ranks: Sequence[int]) -> None:
        for r in ranks:
            self.n_ranked += 1
            self.rank_sum += r
            self.n_top10 += r <= 10
            self.n_top64 += r <= 64
            self.ranks.append(r)

    @property
    def mean_rank(self) -> float:
        return self.rank_sum / self.n_ranked if self.n_ranked else 0.0

    @property
    def median_rank(self) -> float:
        if not self.ranks:
            return 0.0
        xs = sorted(self.ranks)
        return float(xs[len(xs) // 2])

    def as_dict(self, *, n_docs: int = 0) -> dict[str, Any]:
        return {"k1": self.k1, "b": self.b, "idf_scheme": self.idf_scheme,
                "n_ranked": self.n_ranked, "mean_rank": round(self.mean_rank, 2),
                "median_rank": self.median_rank,
                "mean_rank_frac": round(self.mean_rank / n_docs, 6) if n_docs else 0.0,
                "recall_at_10": round(self.n_top10 / self.n_ranked, 4) if self.n_ranked else 0.0,
                "recall_at_64": round(self.n_top64 / self.n_ranked, 4) if self.n_ranked else 0.0}


def sweep(index: Bm25Index, queries: Sequence[Query], *,
          k1s: Sequence[float] = DEFAULT_K1, bs: Sequence[float] = DEFAULT_B,
          idf_scheme: str = LUCENE) -> list[SweepCell]:
    """`k1`/`b` reported by mean-rank-of-true-deps, which is the only objective available here.

    WHY MEAN RANK OF THE TRUE DEPS, WHEN THE TIER SAMPLES NON-DEPS
    ──────────────────────────────────────────────────────────────
    `retrieval-hard` draws the top-scoring NON-dependencies, so nothing about it is measured by how
    well the retriever finds the dependencies — directly. What mean-rank-of-true-deps measures is
    whether the ranking is about the query at all. A parameterisation under which the gold premises
    sit at random depth is one whose "top-scoring non-dependencies" are an arbitrary slice of the
    library, i.e. the `random` tier wearing a more expensive name. §7.1's caution is exactly that
    this can happen, and this is the number that would show it.

    The target itself is excluded from every ranking: a theorem is its own best lexical match, and
    a target cited elsewhere in mathlib IS in the premise universe.
    """
    cells = {(k1, b): SweepCell(k1=k1, b=b, idf_scheme=idf_scheme) for k1 in k1s for b in bs}
    for target, text, deps in queries:
        gold = [d for d in deps if d in index.index_of]
        if not gold:
            continue
        q = index.terms_fn(text)
        gathered = index.gather(q)
        for (k1, b), cell in cells.items():
            p = Bm25Params(k1=k1, b=b, idf_scheme=idf_scheme)
            s = index.score_all(q, params=p, gathered=gathered)
            cell.observe(index.ranks_of(q, gold, scores=s, exclude=(target,)))
    return [cells[(k1, b)] for k1 in k1s for b in bs]


def best_cell(cells: Sequence[SweepCell]) -> SweepCell:
    """The lowest mean rank, ties broken by the smaller `k1` then the smaller `b`.

    A deterministic tie-break rather than `min()`'s first-seen, because the grid is iterated in
    dict order and a committed `bm25.k1` must not depend on it.
    """
    return min(cells, key=lambda c: (c.mean_rank, c.k1, c.b))


@dataclass
class Discriminability:
    """Where the gold premises sit against the hard negatives, and the hard against the random.

    Two differences of means, in BM25 score units, over the same targets:

      * `gap` = gold − hard. R2's signature when it is large: the tier is lexically filterable, and
        a model can reach the right slot without reading a type. REPORTED, never gated — see the
        module docstring.
      * `hard_over_random` = hard − random. GATED, and the direction is the whole point of having a
        `retrieval-hard` tier: if the top-scoring non-dependencies do not outscore uniform draws,
        the tier is not hard, it is expensive.
    """

    n_targets: int = 0
    hard_k: int = 0
    gold_sum: float = 0.0
    n_gold: int = 0
    hard_sum: float = 0.0
    n_hard: int = 0
    random_sum: float = 0.0
    n_random: int = 0
    #: Gold premises that appeared in a hard-negative list. Must be zero, by construction.
    leaks: list[str] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.leaks is None:
            self.leaks = []

    @property
    def gold_mean(self) -> float:
        return self.gold_sum / self.n_gold if self.n_gold else 0.0

    @property
    def hard_mean(self) -> float:
        return self.hard_sum / self.n_hard if self.n_hard else 0.0

    @property
    def random_mean(self) -> float:
        return self.random_sum / self.n_random if self.n_random else 0.0

    @property
    def gap(self) -> float:
        return self.gold_mean - self.hard_mean

    @property
    def hard_over_random(self) -> float:
        return self.hard_mean - self.random_mean

    def as_dict(self) -> dict[str, Any]:
        return {"n_targets": self.n_targets, "hard_k": self.hard_k,
                "gold_mean": round(self.gold_mean, 4), "hard_mean": round(self.hard_mean, 4),
                "random_mean": round(self.random_mean, 4), "gap": round(self.gap, 4),
                "hard_over_random": round(self.hard_over_random, 4),
                "n_gold": self.n_gold, "n_hard": self.n_hard, "n_random": self.n_random,
                "n_gold_in_hard": len(self.leaks), "leaks": self.leaks[:20]}


def discriminability(index: Bm25Index, queries: Sequence[Query], *, params: Bm25Params,
                     hard_k: int = 16, seed: int = 0) -> Discriminability:
    """Mean BM25 score of gold / hard-negative / random premises, over the same targets.

    The `random` arm is drawn with the same seed derivation the per-epoch assembler will use
    (`scmd.common.rng`), so the baseline this reports is the baseline S8 actually samples rather
    than a differently-seeded stand-in.

    `leaks` is the `gold_in_hard_negatives` postcondition, checked on the returned lists rather than
    asserted from `top`'s implementation — the gate is about the rows, not about the function.
    """
    import numpy as np

    from scmd.common.rng import numpy_generator, stream_seed

    d = Discriminability(hard_k=hard_k)
    rng = numpy_generator(stream_seed(seed, "bm25/discriminability"))
    for target, text, deps in queries:
        gold = [g for g in deps if g in index.index_of]
        if not gold:
            continue
        d.n_targets += 1
        q = index.terms_fn(text)
        s = index.score_all(q, params=params)
        for g in gold:
            d.gold_sum += float(s[index.index_of[g]])
            d.n_gold += 1
        hard = index.top(q, hard_k, exclude=[target, *gold], params=params, scores=s)
        goldset = {*gold, target}
        for name, sc in hard:
            if name in goldset:
                d.leaks.append(f"{target} -> {name}")
            d.hard_sum += sc
            d.n_hard += 1
        for i in rng.integers(0, index.n_docs, size=hard_k):
            name = index.names[int(i)]
            if name in goldset:
                continue
            d.random_sum += float(s[int(i)])
            d.n_random += 1
    return d


def bruteforce_max_abs_err(index: Bm25Index, queries: Sequence[Query], *, params: Bm25Params,
                           per_query: int = 8, seed: int = 0) -> tuple[float, int]:
    """`max |indexed − brute force|` over sampled (query, document) pairs, and how many were checked.

    Sampled rather than exhaustive because the product is 100k × 1k, and stratified rather than
    uniform because a uniform draw over 100k documents almost never lands on one the query touches
    — and a pair scoring 0.0 both ways agrees to 1e-9 while testing nothing. Each query contributes
    its own gold premises, its top hard negatives, and uniform draws, so the sample covers the top
    of the ranking, the middle, and the zero floor.
    """
    from scmd.common.rng import numpy_generator, stream_seed

    rng = numpy_generator(stream_seed(seed, "bm25/bruteforce"))
    worst, n = 0.0, 0
    for target, text, deps in queries:
        q = index.terms_fn(text)
        s = index.score_all(q, params=params)
        cand = [d for d in deps if d in index.index_of]
        cand += [n for n, _ in index.top(q, per_query, exclude=[target], params=params, scores=s)]
        cand += [index.names[int(i)] for i in rng.integers(0, index.n_docs, size=per_query)]
        for name in dict.fromkeys(cand):
            got = float(s[index.index_of[name]])
            want = index.score_of(q, name, params=params)
            worst = max(worst, abs(got - want))
            n += 1
    return worst, n
