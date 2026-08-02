"""Randomised slot names: the default since S8b, and the reason R1 stops being measurable.

§7.1 v1.2: statement names must not be memorisable. Only TACTIC names are, being the language's
fixed vocabulary — a proof writes `simp`, `linarith`, `exact` and those are the same strings in
every Lean file ever written. A LEMMA name is not vocabulary; it is a handle, and a model that
learns `Nat.add_comm` closes goals about commutativity has learned an association the deployment
distribution does not license, because a premise the prover has never seen carries a name it has
never seen. That is R1, and randomising every slot name turns it from a risk to be measured into
one the data cannot express: §9's `opaque_names` ablation becomes the DEFAULT and the informative
arm inverts to REAL names.

WHERE A NAME APPEARS, WHICH IS LESS PLACE THAN IT SOUNDS
───────────────────────────────────────────────────────
Only in the slot text `<name> : <type>`. A proof's references to its premises are POINTER labels
(`V + slot`) by the time anything trains on them — that is what `scmd.tok.align.gold_labels` builds
— so the proof never spells the name, and randomising it cannot make a proof wrong. The name is
decoded back to something real only at evaluation, by `render_proof(ids, base_names, …)`, which has
taken the name list as a parameter since S5.

THE THREE LEGALITY RULES, TWO OF WHICH LEAN ENFORCES AND ONE IT DOES NOT
───────────────────────────────────────────────────────────────────────
From `references/lean/notes/binder-names.md`, each probed:

  * **un-dotted.** `theorem t (Foo.bar : Nat) : True := trivial` -> "invalid binder name `Foo.bar`,
    it must be atomic". The refusal is the ELABORATOR's, not the parser's: a dotted identifier lexes
    as one token. So the 85% of cited names that are dotted are a distribution the generator must
    NOT imitate — it emits a name shaped like a mathlib name's LAST COMPONENT.
  * **not a keyword.** `(from : Nat)` is a parse error, and S7's lesson is that a parse error
    poisons the whole declaration rather than one slot. `at`, `from`, `have`, `in`, `to` are all
    plausible fragments of a Lean-conventional name.
  * **no collision with a real constant** — the rule Lean does NOT enforce. A binder that shadows a
    global is legal and SILENT, for the term elaborator and the simp-lemma resolver alike, and not
    even `open` makes it ambiguous. So the check has to be ours, against the environment's own name
    table, and `[S7b].name_collision_max = 0` is that check's bar. Under the minted-globals fork
    candidate the same collision is instead a hard "has already been declared", so zero is the
    right bar under either substrate — only the failure mode moves.

MORPHOLOGY IS GATED, AND THE ARGUMENT IS §9's RATHER THAN GAP-M2-003's
─────────────────────────────────────────────────────────────────────
GAP-M2-003 measured the withdrawn near-miss bank at 82.9% suffixed against mathlib's cited 7.35% —
a free classifier for "this slot is the fake one", reachable without reading a type. That version of
the hazard is gone: every name is generated, so there is no real-name population inside an example
to contrast with. What survives is §9's: the inverted ablation pair is randomised names (default)
against REAL names (informative arm), and if the two arms differ in surface morphology as well as in
memorability then the ablation measures two things and R1's number means neither. So the generated
distribution matches the one it replaces.

The targets are the CITED population's last components, `[m]` 2026-08-02 over all 110,181 via
`tools/measure/naming_rates.py`: 7.35% suffixed, 1.888 underscores, 3.39% uppercase-initial. Cited
and not declared — a slot is drawn from what proofs CITE, and the declared population's 5.50%
suffixed would set the bar 1.85 pp too low.

WHY THE WORD VOCABULARY IS A COMMITTED HEAD AND NOT THE CORPUS'S TAIL
────────────────────────────────────────────────────────────────────
`VOCAB` is the 245 most-cited lowercase alphabetic word fragments, 73% of all fragment occurrences.
Taking the tail too would be worse, not better: a rare fragment is exactly what makes a real name
identify its premise (`isLimitPullbackCone` names one lemma in mathlib), and a generator that could
emit one could reintroduce by accident the association the randomisation exists to destroy. A head
vocabulary carries no such signal by construction. The cost is that generated names use a smaller
word set than real ones — recorded here because it is the one respect in which the two ablation arms
still differ, and it is not measured.

A POOL, NOT A DRAW PER SLOT
───────────────────────────
`NamePool` generates `size` names once and tokenises them once. §7's "tokenise once, not per epoch"
would otherwise be lost the moment a slot's TEXT depended on the example: a name drawn fresh per
`(example, slot)` makes every slot string unique and re-tokenising 4.6M of them per epoch is exactly
the cost the amendment exists to avoid. With a pool, a slot's tokens are `pool.tokens[j] +
rest_tokens[premise]` — a concatenation that is token-EXACT rather than approximate, because the
tokenizer's Metaspace pre-tokenizer starts a new pre-token at every space and a name contains none
(verified by `test_the_name_and_the_rest_tokenise_as_the_whole`).

`names_for` draws WITHOUT REPLACEMENT from the pool per example, so two slots of one signature can
never share a name — which is a legality rule under the minted fork ("private declaration has
already been declared") and a correctness rule under either, since two slots with one name are one
slot as far as any reader is concerned.

NO EPOCH TERM. `[S8b].names_per_epoch = false`: the name at position `s` of example `e` is the same
string in every epoch. C2's repetition argument needs "the theorem repeats while the instance does
not" to keep meaning what §7.2 measured, and re-drawing names per epoch would make every example
string-unique across the run — the corpus effectively 100x larger for the repetition claim, and C2
untested rather than supported. The premise occupying position `s` still changes per epoch, because
the slot shuffle is per epoch; that variation was already there and is not this module's to add.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Final, Iterable, Mapping, Sequence

from scmd.common.rng import example_seed, python_random

#: The 245 most-cited lowercase alphabetic fragments of mathlib's CITED last components, in
#: descending frequency. `[m]` 2026-08-02 over all 110,181 cited names; 73.15% of occurrences.
VOCAB: Final[tuple[str, ...]] = (
    "of", "eq", "iff", "le", "mem", "mul", "zero", "map", "one", "apply", "add", "lt", "coe",
    "comp", "smul", "exists", "sub", "pow", "ne", "prod", "inv", "mk", "subset", "norm", "top",
    "sum", "neg", "self", "div", "card", "tendsto", "injective", "range", "symm", "image", "not",
    "const", "pos", "ext", "def", "mono", "succ", "singleton", "integral", "bot", "id", "dvd",
    "hom", "pi", "left", "right", "lift", "forall", "closure", "two", "comap", "nhds", "sup",
    "union", "surjective", "nonneg", "univ", "preimage", "span", "coeff", "support", "inter",
    "assoc", "ae", "single", "cons", "inf", "rpow", "continuous", "congr", "measure", "compl",
    "dist", "disjoint", "finite", "empty", "restrict", "nat", "sdiff", "nonempty", "exp", "comm",
    "abs", "app", "eval", "fst", "equiv", "sq", "ker", "insert", "val", "log", "lintegral", "set",
    "or", "snd", "finrank", "cast", "inj", "prime", "deriv", "degree", "adjoin", "subtype", "and",
    "rank", "trans", "inner", "tsum", "cancel", "finset", "measurable", "filter", "zpow", "op",
    "length", "eventually", "basis", "det", "ball", "max", "monotone", "inr", "on", "obj",
    "summable", "naturality", "induction", "iso", "re", "fun", "star", "inl", "bijective", "swap",
    "indicator", "monomial", "real", "integrable", "cos", "sin", "angle", "to", "refl", "iterate",
    "aeval", "unique", "sqrt", "nsmul", "ge", "pair", "nnnorm", "min", "count", "conj", "erase",
    "gcd", "index", "nil", "vadd", "append", "tmul", "zsmul", "epi", "fg", "nonpos", "im", "int",
    "update", "countable", "quotient", "interior", "mod", "vsub", "dual", "extend", "diagonal",
    "ite", "pred", "edist", "unit", "rel", "gt", "exact", "uniformity", "unop", "nontrivial",
    "list", "center", "principal", "floor", "choose", "derivative", "roots", "enorm", "infinite",
    "sign", "reverse", "root", "tsub", "distrib", "inverse", "adj", "units", "pure", "fderiv",
    "commute", "bind", "imp", "cfc", "pairwise", "three", "order", "ncard", "frequently",
    "valuation", "some", "head", "source", "finprod", "odd", "volume", "ideal", "repr", "bound",
    "oangle", "fin", "orthogonal", "limsup", "nth", "is", "coprime", "even", "num", "arg",
    "multiset", "tprod", "rat", "trace", "tail",
)

#: P(name has k underscore-separated words), k = 1..6, the last bucket absorbing 6+. `[m]` over the
#: same population. Mean words 2.888, i.e. the 1.888 underscores the gate names.
WORD_COUNT_WEIGHTS: Final[tuple[float, ...]] = (0.1828, 0.3362, 0.2108, 0.1232, 0.0739, 0.0731)

#: Overall P(suffixed) and the mix within it — `[m]`, 8,101 of 110,181 suffixed, split
#: `'` 4161 · `_left` 1638 · `_right` 1537 · `₂` 488 · `_aux` 181 · `''` 96.
SUFFIX_FRAC: Final[float] = 0.0735
SUFFIXES: Final[tuple[tuple[str, float], ...]] = (
    ("'", 4161 / 8101), ("_left", 1638 / 8101), ("_right", 1537 / 8101),
    ("₂", 488 / 8101), ("_aux", 181 / 8101), ("''", 96 / 8101),
)
#: P(the first word is capitalised). Real names do this for `Set`, `Nat`, `Finset` and friends
#: appearing as the head of a last component.
UPPER_FRAC: Final[float] = 0.0339

#: Lean's keyword table, as far as a BINDER position is concerned. A keyword here is a PARSE error,
#: which poisons the whole declaration rather than one slot (`T-a-keyword-is-not-a-binder`).
#: `VOCAB` is filtered against this at import, so a future vocabulary edit cannot reintroduce one.
KEYWORDS: Final[frozenset[str]] = frozenset({
    "at", "by", "calc", "do", "else", "end", "example", "exists", "from", "fun", "have", "if",
    "in", "let", "match", "show", "suffices", "then", "this", "with", "where", "deriving",
    "theorem", "lemma", "def", "abbrev", "instance", "structure", "class", "inductive", "opaque",
    "axiom", "variable", "open", "section", "namespace", "universe", "attribute", "macro",
    "notation", "set_option", "mutual", "partial", "unsafe", "private", "protected",
    "noncomputable", "return", "for", "while", "try", "catch", "finally", "using", "generalizing",
    "sorry", "rec", "nomatch", "fn", "forall",
})

#: Universe-variable names a generated slot name must not shadow. `autoImplicit false` is set by the
#: lakefile, so an undeclared `u` is an error rather than a silent universe — but a BINDER named `u`
#: beside a declared `universe u` is a shadow Lean will not report, which is the same silence the
#: constant-collision rule exists for.
UNIVERSE_NAMES: Final[frozenset[str]] = frozenset(
    {f"u_{i}" for i in range(1, 32)} | {"u", "v", "w", "u'", "v'", "w'"})


class SlotNameError(ValueError):
    """A generated name would not be a legal, collision-free binder."""


def is_legal(name: str) -> bool:
    """The three rules, applied to one string. Cheap enough to run on every emitted name."""
    if not name or "." in name or name in KEYWORDS or name in UNIVERSE_NAMES:
        return False
    if not (name[0].isalpha() or name[0] == "_"):
        return False
    return all(c.isalnum() or c in "_'₂" for c in name)


# A KEYWORD IS ILLEGAL AS A NAME, NOT AS A FRAGMENT — and the difference is not pedantry. mathlib
# writes `exists_and_left`, `Set.forall_mem`, `def_eq` and `set_integral_congr`, so `exists`,
# `forall`, `def` and `set` are among the most-cited fragments in the corpus; excluding them from
# `VOCAB` would bias the generated vocabulary away from the population it is matching. What must
# never be emitted is a WHOLE name that is a keyword, and `is_legal` — which `build` calls on every
# candidate — is where that is caught. This loop pins the weaker property the fragments do have.
for _w in VOCAB:                     # import-time, so a vocabulary edit cannot break the alphabet
    if "." in _w or not _w.isalnum() or not _w[0].isalpha():
        raise SlotNameError(f"VOCAB carries {_w!r}, which is not a usable name fragment")


def _pick(rng: Any, options: Sequence[tuple[Any, float]]) -> Any:
    """Weighted choice over `(value, p)` pairs. The tail absorbs float slack."""
    x, acc = rng.random(), 0.0
    for value, p in options:
        acc += p
        if x <= acc:
            return value
    return options[-1][0]


_WORD_COUNTS: Final[tuple[tuple[int, float], ...]] = tuple(
    (i + 1, w) for i, w in enumerate(WORD_COUNT_WEIGHTS))


def draw_shape(rng: Any) -> tuple[int, str, bool]:
    """`(word_count, suffix, uppercase_initial)` — the morphology, drawn BEFORE any word is chosen.

    THE ORDER IS THE WHOLE POINT, AND IT COST A POOL TO LEARN. Generating a name and then rejecting
    it on collision looks equivalent and is not: the acceptance rate depends on the very shape the
    gate measures. A one-word name from `VOCAB` is a head fragment of mathlib's own vocabulary, so
    it almost certainly IS a mathlib constant and is almost always rejected; a five-word name almost
    never is. A suffixed candidate is likewise rarer in the real table and so survives more often.
    Generate-then-filter over the real 488,820-name universe produced 0.0938 suffixed and 2.281
    underscores against targets of 0.0735 and 1.888 — both outside `[S8b]`'s bands, and both from a
    filter nobody intended as a distribution.

    Drawing the shape first and then searching within it makes the realised morphology the drawn one
    by construction, and turns "we could not find an accepted name of this shape" into a counted
    fallback instead of a silent skew.
    """
    k = _pick(rng, _WORD_COUNTS)
    suffix = _pick(rng, SUFFIXES) if rng.random() < SUFFIX_FRAC else ""
    return k, suffix, rng.random() < UPPER_FRAC


def compose(rng: Any, k: int, suffix: str = "", upper: bool = False) -> str:
    """`k` words from `VOCAB`, joined, with the drawn shape applied."""
    words = [rng.choice(VOCAB) for _ in range(k)]
    if upper:
        words[0] = words[0][:1].upper() + words[0][1:]
    return "_".join(words) + suffix


def generate(rng: Any) -> str:
    """One Lean-conventional last-component name, drawn to the measured morphology.

    Convenience over `draw_shape` + `compose`, for callers that do no filtering. `NamePool.build`
    does filter, so it uses the two halves separately — see `draw_shape`.
    """
    return compose(rng, *draw_shape(rng))


@dataclass(frozen=True)
class NamePool:
    """`size` legal, collision-free names, generated once and tokenised once.

    `tokens` is parallel to `names`. Both are built by `build`, which is the only way to make one:
    a pool assembled by hand would be a pool nothing checked against the environment.
    """

    names: tuple[str, ...]
    tokens: tuple[tuple[int, ...], ...]
    #: The generator seed, so a pool is reproducible from two integers and this module.
    seed: int
    #: `max(len(t) for t in tokens)` — the name budget `Lp` has to leave for a slot's rest.
    name_lp: int
    #: How many draws had to be widened by one word to find an accepted name. Reported, never
    #: absorbed: a large count means the short shapes have run out and the pool has drifted long.
    widened: int = 0

    def __len__(self) -> int:
        return len(self.names)

    @staticmethod
    def build(tokenizer: Any, *, size: int = 65536, seed: int = 0,
              taken: Iterable[str] = (), max_name_tokens: int = 8) -> NamePool:
        """Generate until `size` DISTINCT legal names avoid `taken` and fit `max_name_tokens`.

        `taken` is the public name table — every one of the 488,820 names `import Mathlib` makes
        reachable, premise and ambient alike, because a collision only needs the name to EXIST. Root
        level is where the pressure is: 2,093 of the 33,891 undotted public names are ambient, but
        they are 45.4% of every root name four characters or shorter, and a conventional-name
        generator emits short names most often. Passing only the premise universe would leave `id`,
        `rfl` and `trivial` unguarded — the 2026-08-02 correction, `[S7b].name_collision_max`.

        `max_name_tokens` bounds what a name may cost so that `Lp` can be split at build time into a
        name budget and a rest budget. 8 is generous: a three-word name from `VOCAB` costs 3-6.

        THE SHAPE IS DRAWN FIRST AND THEN SEARCHED WITHIN — see `draw_shape` for why generate-then-
        filter is a distribution and not a filter. `widened` counts the draws whose shape could not
        be satisfied inside `tries_per_shape` and fell back to one more word; it is reported rather
        than absorbed, because a large count would mean the vocabulary has run out at the short
        shapes and the realised morphology has drifted long again for a new reason.
        """
        banned = set(taken)
        rng = python_random(seed)
        names: list[str] = []
        seen: set[str] = set()
        tokens: list[tuple[int, ...]] = []
        widened = 0
        tries_per_shape = 64
        while len(names) < size:
            k, suffix, upper = draw_shape(rng)
            cand, toks = "", ()
            for attempt in range(tries_per_shape * 4):
                if attempt and attempt % tries_per_shape == 0:
                    k += 1                       # this shape is exhausted; widen and count it
                    widened += 1
                c = compose(rng, k, suffix, upper)
                if c in seen or c in banned or not is_legal(c):
                    continue
                t = tuple(tokenizer.encode(c))
                if len(t) > max_name_tokens:
                    continue
                cand, toks = c, t
                break
            if not cand:
                raise SlotNameError(
                    f"no legal, collision-free name of shape (k={k}, suffix={suffix!r}) after "
                    f"{tries_per_shape * 4} attempts, with {len(names)} of {size} generated. The "
                    "vocabulary or the legality rules have made the space too small to fill.")
            seen.add(cand)
            names.append(cand)
            tokens.append(toks)
        return NamePool(names=tuple(names), tokens=tuple(tokens), seed=seed,
                        name_lp=max(len(t) for t in tokens), widened=widened)

    # ── assignment ───────────────────────────────────────────────────────────────────────────────
    def names_for(self, example_id: int, k: int, *, corpus_seed: int = 0) -> list[int]:
        """`k` DISTINCT pool indices for one example. Pure in `(corpus_seed, example_id)`.

        No epoch term — `[S8b].names_per_epoch = false`, and the module docstring says why. Without
        replacement because two slots of one signature sharing a name is a hard redeclaration error
        under the minted fork and an unreadable example under either.
        """
        if k > len(self.names):
            raise SlotNameError(f"asked for {k} distinct slot names from a pool of {len(self.names)}")
        rng = python_random(example_seed(corpus_seed, 0, example_id))
        return rng.sample(range(len(self.names)), k)

    def morphology(self) -> dict[str, float]:
        """The realised distribution, for `[S8b]`'s bands. Computed over the pool, which IS the
        emitted population: `names_for` samples it uniformly without replacement."""
        n = len(self.names)
        suf = tuple(s for s, _ in SUFFIXES)
        return {
            "n": n,
            "suffixed_frac": round(sum(1 for x in self.names if x.endswith(suf)) / n, 6),
            "underscores_mean": round(sum(x.count("_") for x in self.names) / n, 6),
            "upper_frac": round(sum(1 for x in self.names if x[:1].isupper()) / n, 6),
            "tokens_mean": round(sum(len(t) for t in self.tokens) / n, 6),
            "tokens_max": self.name_lp,
        }

    def collisions(self, universe: Mapping[str, Any] | Iterable[str]) -> list[str]:
        """Every pool name that already exists in `universe`. `[S8b].name_collision_max = 0`.

        Recomputed against the table rather than trusted from `build`'s `taken`, because the two
        can be different objects and the gate is about the pool that shipped.
        """
        known = universe if isinstance(universe, (set, frozenset, dict)) else set(universe)
        return sorted(x for x in self.names if x in known)
