"""§7.1's `near-miss` tier: a true dependency, syntactically mutated, and REPL-checked.

"a true dependency, syntactically mutated: `≤`↔`<`, swapped arguments, dropped or weakened
hypothesis | forces reading the type, not the shape" — and then the sentence this whole module
exists for:

    "Near-misses must be REPL-checked to be *not* provably equal to the original, else they are
     silently correct."

§7.1 also says the tier "has no precedent in that literature; it is the novel tier and
correspondingly the riskiest". `gates.toml` turns the caution into a do-not-proceed condition:
near-misses that are not three-sidedly REPL-verified are not near-misses.

WHAT "SILENTLY CORRECT" MEANS HERE, PRECISELY
─────────────────────────────────────────────
A near-miss can never make a *generated proof* verify, because its name does not exist: mutant names
are checked against `import Mathlib`'s own constant table and only free names are used. The damage
is to the LABEL, and it is worse for being invisible. If the mutant is logically equivalent to the
premise it was made from, then the two slots present the same fact in different words, the gold
label points at one of them, and the model is trained to prefer an arbitrary one of two correct
answers. That teaches guessing — and it teaches it precisely on the tier built to force type
reading, so the pathology hides inside the mitigation.

THE THREE SIDES
───────────────
Each is one REPL command in the premise's own declaration context, and the mutant must survive all
three. They are asked in this order because each is cheaper than the next and any one of them ends
it.

  1. **Well-formed** — `theorem <mutant> := sorry` elaborates with no errors and exactly one sorry.
     A mutant that does not typecheck is not a statement, so it is not a near-miss: it is a
     syntactic distractor a model can reject without reading a type, which is the opposite of the
     tier's purpose. `theorem` and not `example` is deliberate — it also requires the conclusion to
     be a `Prop`, so a mutated *definition* is dropped here rather than surviving into a slot that
     presents a function as a fact.
  2. **Not provable** — the same statement with a bounded tactic battery must FAIL. If mathlib's
     own automation closes the mutant, the mutant is a true fact, and a mutation that lands on a
     true fact has almost always landed back on the premise: a dropped hypothesis that was
     redundant, a weakened one that was never used, a swap across a symmetric relation. Rejecting on
     provability is what catches the whole binder-mutation family, for which side 3 says nothing
     (their conclusion is unchanged, so `M ↔ P` is `X ↔ X`).
  3. **Not equivalent** — when the CONCLUSION changed, `(<mutant conclusion>) ↔ (<original
     conclusion>)` under the original's binders must FAIL under the same battery. This is §7.1's
     "not provably equal to the original" in the form Lean can be asked it. When the conclusion did
     not change, the side is `n/a` and recorded as such rather than silently passed.

WHY THE BATTERY IS BOUNDED AND WHY THAT IS A ONE-SIDED ERROR
────────────────────────────────────────────────────────────
`maxHeartbeats` is finite and the tactic list is finite, so "not provable" means "not provable by
this battery within this budget", never "false". The error is one-sided in the safe direction: a
mutant that IS equivalent but that the battery cannot see survives into the bank, so the bound
inflates the bank rather than corrupting the corpus — the same asymmetry `scmd.lean.verify`'s stage
1 is built around. Widening the battery only ever removes mutants, and `reject_frac` per operator is
reported so a battery that has stopped rejecting anything is visible.

WHAT A MUTANT IS CALLED
───────────────────────
The mutant occupies a `BASE` slot as `name : type`, so it needs a name, and the name is a lever:
`Nat.succ_le_iff__fake` would let a model filter the tier without reading anything. Every naming
rule here exists to close one such lever, and each was a real leak before it was closed:

  * The name is mutated the way mathlib names its own variants — `_le_` becomes `_lt_`, `_subset_`
    becomes `_ssubset_`, a dropped hypothesis drops the `_of_<hyp>` segment that named it, a
    converse reverses across the `_of_`.
  * The rename is PER OPERATOR and never by the conclusion's relation alone. A `weaken_hypothesis`
    mutant renamed that way carries `le` in its name and `<` in its conclusion, a mismatch present
    in no real mathlib lemma and therefore a free classifier for "this slot is the fake one".
  * Where the convention has no word for the mutation, or the mutated name is already taken, the
    name walks `DISAMBIGUATORS` — `'`, `''`, `₂`, `_aux`, all of which mathlib uses in the hundreds
    — rather than accumulating primes. An unbounded prime loop produced `Set.union_subset''''''''`
    on a premise with two hypotheses and eight surviving mutants.
  * `nearmiss.primed_name_frac` reports how often a disambiguator was needed at all, against
    mathlib's own rate for the same suffixes over the same premises. The leak is measured rather
    than argued away.

The one HARD requirement is that the result is not a constant `import Mathlib` reaches. A mutant
carrying a real name would be a `BASE` slot a generated proof could legitimately cite, and §3's
admissibility question would then have a wrong answer for a reason no verifier could see.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Any, Final, Iterable, Mapping, Sequence

# ══ operators ════════════════════════════════════════════════════════════════════════════════════
#: §7.1's `≤`↔`<`, generalised to the order-like relations mathlib actually writes. Each pair maps
#: both ways; the mutation is applied in the CONCLUSION for `RELATION` and inside a hypothesis for
#: `WEAKEN`, which are different mutations with different failure modes and so different operators.
RELATION_SWAPS: Final[dict[str, str]] = {
    "≤": "<", "<": "≤", "≥": ">", ">": "≥",
    "⊆": "⊂", "⊂": "⊆", "⊇": "⊃", "⊃": "⊇",
}

#: The strictly-weakening direction only. Relaxing a HYPOTHESIS strengthens the theorem, which is
#: what makes the mutant plausibly false and therefore a distractor; tightening it weakens the
#: theorem, and a weaker true statement is usually still true, so side 2 rejects it and the work is
#: wasted. Measured as per-operator yield rather than assumed — this is the prior, not a rule.
WEAKENINGS: Final[dict[str, str]] = {"<": "≤", ">": "≥", "⊂": "⊆", "⊃": "⊇"}

#: Relations whose two operands can be exchanged to make a different statement. `↔`, `→`, `∧`, `∨`
#: are excluded on purpose: they are the statement's SPINE, and swapping across them either produces
#: an equivalent statement (`∧`, `∨`, `↔`) or a converse that is a different theorem rather than a
#: near-miss of this one.
SWAPPABLE: Final[tuple[str, ...]] = ("≤", "<", "≥", ">", "=", "≠", "⊆", "⊂", "∣", "≡")

#: Where a swap's left operand starts and its right operand ends. The mutation is LOCAL: in
#: `h : a ∈ s → f a ≤ g a` the swap is around `≤` and must not drag `h : a ∈ s →` across it.
_SPINE: Final[tuple[str, ...]] = ("↔", "→", "∧", "∨", ",", "⟹")

#: The strictly-tightening direction, the mirror of `WEAKENINGS`. Tightening a hypothesis WEAKENS
#: the theorem, so the mutant is usually still true and side 2 rejects it — the opposite prior to
#: `weaken_hypothesis`. It is here because §7.1 asks for the yield per operator and a family
#: predicted to be poor is worth measuring rather than omitting.
TIGHTENINGS: Final[dict[str, str]] = {"≤": "<", "≥": ">", "⊆": "⊂", "⊇": "⊃"}

RELATION: Final[str] = "relation"
ARG_SWAP: Final[str] = "arg_swap"
DROP_HYP: Final[str] = "drop_hypothesis"
WEAKEN_HYP: Final[str] = "weaken_hypothesis"
STRENGTHEN_HYP: Final[str] = "strengthen_hypothesis"
OFF_BY_ONE: Final[str] = "off_by_one"
CONVERSE: Final[str] = "converse"
OPERAND_SUB: Final[str] = "operand_substitution"
OPERATORS: Final[tuple[str, ...]] = (RELATION, ARG_SWAP, DROP_HYP, WEAKEN_HYP, STRENGTHEN_HYP,
                                     OFF_BY_ONE, CONVERSE, OPERAND_SUB)

#: A numeric literal in the conclusion, at a token boundary. `n + 1` -> `n + 2`, `2 * k` -> `3 * k`.
_NUMERAL: Final[re.Pattern[str]] = re.compile(r"(?<![A-Za-z0-9_.'])([0-9]+)(?![A-Za-z0-9_.'])")

#: How mathlib's naming convention would have written each mutation, so the tier does not announce
#: itself. `Nat.succ_le_iff` with `≤ -> <` in the conclusion becomes `Nat.succ_lt_iff`; swapping the
#: operands of `≤` is `≥`, so `_le_` becomes `_ge_`; and a variant with a hypothesis removed drops
#: the `_of_<hyp>` segment that named it, which is exactly what `div_lt_div_left` is to
#: `div_lt_div_of_pos_left`.
#:
#: THE NAME MUST NOT DISAGREE WITH THE TYPE, and that is why these are per-operator rather than one
#: table. A `weaken_hypothesis` mutant renamed by the conclusion's relation would carry `le` in its
#: name and `<` in its conclusion — a mismatch present in no real mathlib lemma, and therefore a
#: free classifier for "this slot is the fake one". The tier would still look right and would test
#: nothing.
CONCL_NAME_SWAPS: Final[dict[str, str]] = {
    "le": "lt", "lt": "le", "ge": "gt", "gt": "ge",
    "subset": "ssubset", "ssubset": "subset",
}
#: `a ≤ b` with its operands exchanged is `b ≥ a`. Same relation, other direction.
SWAP_NAME_SWAPS: Final[dict[str, str]] = {
    "le": "ge", "ge": "le", "lt": "gt", "gt": "lt",
    "subset": "superset", "superset": "subset",
}
#: The hypothesis-weakening pairs mathlib writes after `_of_`: `_of_pos` vs `_of_nonneg`,
#: `_of_lt` vs `_of_le`.
HYP_NAME_SWAPS: Final[dict[str, str]] = {
    "pos": "nonneg", "nonneg": "pos", "lt": "le", "le": "lt", "gt": "ge", "ge": "gt",
}

#: The ladder a mutant's name walks when the convention-based rename is already taken, in the order
#: mathlib itself disambiguates. `''''''''` is what an unbounded prime loop produces once an operator
#: fires twice on a premise with several hypotheses, and a slot named `Set.union_subset''''''''` is
#: one a model classifies as synthetic without reading a character of its type — the exact leak the
#: per-operator renaming exists to close. Each of these appears in mathlib in the hundreds.
DISAMBIGUATORS: Final[tuple[str, ...]] = (
    "", "'", "''", "₂", "₃", "₄", "_aux", "_aux'", "_of_left", "_of_right", "_left", "_right",
)

_OPEN: Final[str] = "({[⦃⟨"
_CLOSE: Final[str] = ")}]⦄⟩"


def _depths(text: str) -> list[int]:
    """Bracket depth before each character. One scan, reused by every top-level query."""
    out, d = [], 0
    for ch in text:
        out.append(d)
        if ch in _OPEN:
            d += 1
        elif ch in _CLOSE:
            d = max(0, d - 1)
    return out


def split_signature(sig: str) -> tuple[str, str]:
    """`(binders, conclusion)` — the source signature cut at its top-level `:`.

    `sig` is what `scmd.data.premise.render_premise(..., style=SOURCE)` leaves after the name:
    binders, a colon, and a type. The cut is the FIRST `:` at bracket depth 0, because every binder
    writes its own colon inside brackets and the type may write any number of them inside `∀`/`∃`
    after the cut. A signature with no top-level colon (an `instance` written without one, a `def`
    with an inferred type) yields `("", sig)` and is dropped downstream by side 1.
    """
    d = _depths(sig)
    for i, ch in enumerate(sig):
        if ch == ":" and d[i] == 0 and not sig.startswith(":=", i):
            return sig[:i].strip(), sig[i + 1:].strip()
    return "", sig.strip()


def binder_spans(binders: str) -> list[tuple[int, int, str]]:
    """`(start, end, text)` for each bracketed binder group, in order."""
    out, d, start = [], 0, -1
    for i, ch in enumerate(binders):
        if ch in _OPEN:
            if d == 0:
                start = i
            d += 1
        elif ch in _CLOSE:
            d -= 1
            if d == 0 and start >= 0:
                out.append((start, i + 1, binders[start:i + 1]))
                start = -1
    return out


def _is_hypothesis(binder: str) -> bool:
    """An explicit `(h : P)` whose body reads like a proposition rather than a type ascription.

    Two signals, because either alone is wrong: mathlib names hypotheses `h`, `hs`, `hab`, `hx` by
    overwhelming convention, and a proposition contains a relation. `(n : ℕ)` has neither;
    `(hs : IsOpen s)` has the first; `(h₀ : 0 < n)` has both. An instance binder `[Group G]` and an
    implicit `{α : Type*}` are never hypotheses and are excluded by the bracket alone.

    `→` IS NOT ONE OF THE SIGNALS, and including it was a bug with a name: `(p : ℕ →. Bool)` is a
    FUNCTION, the arrow is its type constructor, and dropping it left every later binder referring
    to an `Unknown identifier 'p'`. Dropping a non-hypothesis does not produce a near-miss; it
    produces a signature that does not elaborate, which side 1 then charges to the mutation.
    """
    if not binder.startswith("("):
        return False
    body = binder[1:-1]
    head, _, rest = body.partition(":")
    if not rest.strip():
        return False
    names = head.split()
    named_h = bool(names) and all(n.startswith("h") for n in names)
    relational = any(sym in rest for sym in
                     ("≤", "<", "≥", ">", "=", "≠", "∈", "∉", "⊆", "∣", "↔", "¬"))
    return named_h or relational


def _top_level(text: str, symbols: Iterable[str]) -> list[tuple[int, str]]:
    """`(index, symbol)` for each occurrence of any of `symbols` at bracket depth 0."""
    d = _depths(text)
    out = []
    for i, ch in enumerate(text):
        if d[i] == 0 and ch in set(symbols):
            out.append((i, ch))
    return out


@dataclass(frozen=True)
class Mutant:
    """One candidate near-miss. Text only — nothing here has met the REPL yet."""

    premise: str
    name: str
    op: str
    binders: str
    conclusion: str
    #: The original's binders and conclusion, carried so side 3 can pose the equivalence goal
    #: without re-parsing, and so the report can show both.
    original_binders: str = ""
    original_conclusion: str = ""

    @property
    def sig(self) -> str:
        return f"{self.binders} : {self.conclusion}".strip() if self.binders \
            else f": {self.conclusion}"

    @property
    def slot_text(self) -> str:
        """What a `BASE` slot would carry — the same shape `render_premise` produces."""
        return f"{self.name} {self.sig}".strip()

    @property
    def conclusion_changed(self) -> bool:
        return self.conclusion.strip() != self.original_conclusion.strip()

    def as_dict(self) -> dict[str, Any]:
        return {"premise": self.premise, "name": self.name, "op": self.op,
                "slot_text": self.slot_text, "conclusion_changed": self.conclusion_changed}


def _renamed(last: str, op: str) -> str:
    """The mutated last name component, or `last` unchanged when the convention has no word for it.

    `_of_` is the hinge for the two hypothesis operators: mathlib writes the hypothesis into the
    name after it, so dropping a hypothesis drops that segment and weakening one rewrites it. The
    conclusion operators rewrite the FIRST relation word instead, because that is the one describing
    what is being proved.
    """
    parts = last.split("_")
    if op == OFF_BY_ONE or op == OPERAND_SUB:
        # An off-by-one has no word: mathlib writes `Nat.succ_le_iff` and `Nat.lt_iff_add_one_le`
        # for statements that differ by a literal, and no convention maps one to the other. Nor does
        # one exist for which variable a relation is about.
        return last
    if op == CONVERSE:
        # `_of_` is mathlib's implication marker and the converse reverses it: `le_of_lt` against
        # `lt_of_le`. Where the name has no `_of_`, the fallback applies.
        try:
            j = parts.index("of")
        except ValueError:
            return last
        return "_".join([*parts[j + 1:], "of", *parts[:j]])
    table = {RELATION: CONCL_NAME_SWAPS, ARG_SWAP: SWAP_NAME_SWAPS}.get(op)
    if table is not None:
        for i, p in enumerate(parts):
            if p in table:
                return "_".join([*parts[:i], table[p], *parts[i + 1:]])
        return last
    try:
        j = parts.index("of")
    except ValueError:
        return last
    if op == DROP_HYP:
        return "_".join(parts[:j] + parts[j + 2:]) if len(parts) > j + 1 else last
    for i in range(j + 1, len(parts)):
        if parts[i] in HYP_NAME_SWAPS:
            return "_".join([*parts[:i], HYP_NAME_SWAPS[parts[i]], *parts[i + 1:]])
    return last


def mutant_name(premise: str, op: str, *, taken: Any = ()) -> str:
    """A free name for the mutant, mutated the way mathlib names variants.

    `taken` is anything supporting `in` — a `NameUniverse`, a set, a dict. Every candidate is
    checked against it and a prime is appended until one is free, so the returned name is never a
    constant the environment reaches. That is not cosmetic: a mutant carrying a real name would be
    a `BASE` slot a generated proof could legitimately cite, and §3's admissibility question would
    then have a wrong answer for a reason no verifier could see.

    The prime is the FALLBACK, not the plan — for a name whose convention has no word for the
    mutation, and for a mutated name that mathlib already uses. It is mathlib's own idiom for "the
    other version of this", but a tier where every slot is primed would be a tier a model can filter
    on one character, so `nearmiss.primed_name_frac` is measured against the corpus's own rate
    rather than being argued about here.
    """
    head, _, last = premise.rpartition(".")
    cand = _renamed(last, op)
    for suffix in DISAMBIGUATORS:
        full = f"{head}.{cand}{suffix}" if head else f"{cand}{suffix}"
        if full not in taken and full != premise:
            return full
    full = f"{head}.{cand}" if head else cand
    while full in taken or full == premise:
        full += "'"
    return full


class _Taken:
    """`name in taken` over the environment AND the names already used for this premise.

    A pair rather than a union, because the environment side is a `NameUniverse` holding 488,820
    names and copying it once per premise would dominate the pass.
    """

    __slots__ = ("_a", "_b")

    def __init__(self, a: Any, b: Any):
        self._a, self._b = a, b

    def __contains__(self, name: object) -> bool:
        return name in self._a or name in self._b


def mutants_for(premise: str, rendered: str, *, taken: Any = (),
                ops: Sequence[str] = OPERATORS, max_per_op: int = 2) -> list[Mutant]:
    """Every candidate mutation of one premise, one per operator that applies.

    `rendered` is the premise's slot text, `name <binders> : <type>` — the exact string the shard
    carries, so the bank and the corpus speak one language. Candidates are proposals: the REPL
    decides which are near-misses (`verify_mutant`).
    """
    sig = rendered[len(premise):].strip() if rendered.startswith(premise) else rendered
    binders, concl = split_signature(sig)
    if not concl:
        return []
    out: list[Mutant] = []
    seen: set[tuple[str, str]] = set()
    # Names already handed out FOR THIS PREMISE. `max_per_op > 1` means one operator can fire twice,
    # and both firings rename by the same rule — so without this the two mutants share a name, and
    # a `BASE` carrying both would present one name on two slots.
    used: set[str] = set()

    def add(op: str, nb: str, nc: str) -> None:
        # Whitespace is normalised because the mutation is a text edit and the result is SLOT TEXT:
        # `{s : Set α}  (ht : ...)` with the double space left by a removed binder is a mutant a
        # model could recognise without reading anything.
        nb, nc = " ".join(nb.split()), " ".join(nc.split())
        if (nb, nc) == (" ".join(binders.split()), " ".join(concl.split())):
            return
        if (nb, nc) in seen:
            return
        seen.add((nb, nc))
        name = mutant_name(premise, op, taken=_Taken(taken, used))
        used.add(name)
        out.append(Mutant(premise=premise, name=name, op=op, binders=nb, conclusion=nc,
                          original_binders=binders, original_conclusion=concl))

    if RELATION in ops:
        for i, ch in _top_level(concl, RELATION_SWAPS)[:max_per_op]:
            add(RELATION, binders, concl[:i] + RELATION_SWAPS[ch] + concl[i + 1:])
    if ARG_SWAP in ops:
        sw = _swap_operands(concl)
        if sw:
            add(ARG_SWAP, binders, sw)
    spans = binder_spans(binders)
    if DROP_HYP in ops:
        for s, e, text in [sp for sp in spans if _is_hypothesis(sp[2])][:max_per_op]:
            add(DROP_HYP, (binders[:s] + binders[e:]).strip(), concl)
    for op, table in ((WEAKEN_HYP, WEAKENINGS), (STRENGTHEN_HYP, TIGHTENINGS)):
        if op not in ops:
            continue
        n = 0
        for s, e, text in spans:
            if n >= max_per_op or not _is_hypothesis(text):
                continue
            hit = next(((i, ch) for i, ch in enumerate(text) if ch in table), None)
            if hit is None:
                continue
            i, ch = hit
            add(op, binders[:s] + text[:i] + table[ch] + text[i + 1:] + binders[e:], concl)
            n += 1
    if OFF_BY_ONE in ops:
        for m in list(_NUMERAL.finditer(concl))[:max_per_op]:
            add(OFF_BY_ONE, binders,
                concl[:m.start()] + str(int(m.group(1)) + 1) + concl[m.end():])
    if CONVERSE in ops:
        for s, e, text in [sp for sp in spans if _is_hypothesis(sp[2])][:max_per_op]:
            body = text[1:-1]
            _head, _, hyp = body.partition(":")
            if not hyp.strip():
                continue
            # `(h : P) : Q` becomes `(h : Q) : P`. The binder KEEPS its name, so the mutant reads
            # like a lemma someone wrote; only the two propositions change places.
            add(CONVERSE, binders[:s] + f"({_head.strip()} : {concl.strip()})" + binders[e:],
                hyp.strip())
    if OPERAND_SUB in ops:
        for old, new in _sibling_substitutions(binders, concl)[:max_per_op]:
            add(OPERAND_SUB, binders,
                re.sub(rf"(?<![A-Za-z0-9_.'])({re.escape(old)})(?![A-Za-z0-9_.'])", new, concl,
                       count=1))
    return out


def _sibling_substitutions(binders: str, concl: str) -> list[tuple[str, str]]:
    """`(old, new)` variable pairs drawn from ONE binder group, so the types agree by construction.

    `{a b c : ℕ}` declares three variables of one type, and rewriting `a ≤ b` to `a ≤ c` is a
    statement about the same objects that is usually false and always well-typed. Same-group is what
    makes the second half true: substituting across groups produces a type error, which side 1
    charges to the mutation and which is a fact about this function rather than about mathlib.

    Only variables the conclusion actually MENTIONS are substituted from — rewriting a variable that
    does not appear changes nothing and would be filtered by `add` a step later, at the cost of a
    wasted candidate slot.
    """
    out: list[tuple[str, str]] = []
    for _s, _e, text in binder_spans(binders):
        head, sep, _rest = text[1:-1].partition(":")
        if not sep:
            continue
        names = [n for n in head.split() if n.isidentifier()]
        if len(names) < 2:
            continue
        present = [n for n in names
                   if re.search(rf"(?<![A-Za-z0-9_.'])({re.escape(n)})(?![A-Za-z0-9_.'])", concl)]
        for n in present:
            for other in names:
                if other != n:
                    out.append((n, other))
                    break
    return out


#: Tokens that BIND a variable whose scope runs past the next comma. A swap across one of them
#: moves an operand out of the scope of its own binder, which does not produce a near-miss — it
#: produces `∑ i ∈ s, f i ≤ ∑ i ∈ s, g i` rewritten as `∑ i ∈ s,∑ i ∈ s ≤ f i, g i`, which is not a
#: statement at all. Side 1 would reject it; refusing to propose it is cheaper and keeps
#: `arg_swap`'s reported yield a measure of the operator rather than of this parser.
_BINDERS: Final[tuple[str, ...]] = ("∀", "∃", "∑", "∏", "⨆", "⨅", "⋃", "⋂", "Σ", "Π", "fun", "λ")


def _swap_operands(concl: str) -> str:
    """Exchange the operands of the conclusion's last top-level swappable relation.

    LOCAL, not whole-conclusion. The operands are bounded by the nearest top-level spine token on
    each side (`↔ → ∧ ∨ ,`), so in `a ∈ s → f a ≤ g a` the swap produces `a ∈ s → g a ≤ f a` and not
    a re-association of the implication. Precedence can still be got wrong by a local text swap and
    that is left to side 1 to catch, in the house rule that the REPL decides and this only proposes;
    the two cases refused here are the ones where the swap is not wrong but MEANINGLESS — a binder
    whose scope is crossed, and a `¬` whose operand is only one of the two sides.
    """
    hits = _top_level(concl, SWAPPABLE)
    if not hits:
        return ""
    i, sym = hits[-1]
    spine = [j for j, _ in _top_level(concl, _SPINE)]
    lo = max([j + 1 for j in spine if j < i], default=0)
    hi = min([j for j in spine if j > i], default=len(concl))
    lhs, rhs = concl[lo:i].strip(), concl[i + 1:hi].strip()
    if not lhs or not rhs or lhs == rhs:
        return ""
    if any(b in lhs or b in rhs for b in (*_BINDERS, "¬")):
        return ""
    # The operands were stripped, so the spaces that separated them from the surrounding spine went
    # with them. `a ↔ b < c` swapped must not come back as `a ↔c < b`: a token boundary is not
    # whitespace in Lean, and `↔c` is one identifier.
    head, tail = concl[:lo], concl[hi:]
    lsep = " " if head and not head[-1].isspace() else ""
    rsep = " " if tail and not tail[0].isspace() else ""
    return f"{head}{lsep}{rhs} {sym} {lhs}{rsep}{tail}"


# ══ the three sides ══════════════════════════════════════════════════════════════════════════════
#: `maxHeartbeats` for the two proof-search sides. Lean's default is 200,000; this is a fifth of it.
#: The bound is the reason `reject_frac` is a measurement rather than a fact about mathematics —
#: see the module docstring on the one-sided error.
HEARTBEATS: Final[int] = 40000

#: The battery, in ascending cost. `rfl`, `assumption` and `trivial` are the definitional cases and
#: cost nothing; `omega` and `decide` are decision procedures; `simp`/`simp_all` reach the global
#: simp set; `exact?` searches the library and is last because it is the expensive one. `exact?` is
#: what catches a mutant that happens to BE a real lemma under a different name.
#:
#: EVERY MEMBER IS AVAILABLE IN EVERY MATHLIB FILE, AND THAT IS A CONSTRAINT, NOT A PREFERENCE
#: ───────────────────────────────────────────────────────────────────────────────────────────
#: The battery runs in the PREMISE'S OWN FILE CONTEXT (see the corpus-pass note), so it sees that
#: file's import closure and not all of Mathlib. `norm_num`, `tauto`, `aesop`, `positivity`,
#: `linarith` and `ring` are Mathlib tactics that most files do not import, and an unknown tactic is
#: a PARSE error — `first` cannot catch it, so one absent member poisons the whole battery. Measured
#: against `Mathlib/Computability/Partrec.lean`, whose closure is small: those six are unavailable
#: and the eight below are not. That misclassified 54 of 158 mutants as `repl-error` before the
#: battery was cut to what the substrate can actually parse.
BATTERY: Final[tuple[str, ...]] = (
    "rfl", "assumption", "trivial", "omega", "decide", "simp", "simp_all", "exact?",
)
#: Side 3's goal is an `Iff`, so the definitional case is `Iff.rfl` and `constructor <;> omega`
#: covers the arithmetic equivalences the relation operators produce most often.
BATTERY_IFF: Final[tuple[str, ...]] = (
    "exact Iff.rfl", "rfl", "omega", "decide", "simp", "simp_all",
    "constructor <;> intro _ <;> omega", "exact?",
)

#: Reasons a candidate is not a near-miss. `ok` is the only accepting value.
OK: Final[str] = "ok"
ILL_FORMED: Final[str] = "ill-formed"
PROVABLE: Final[str] = "provable"
EQUIVALENT: Final[str] = "equivalent"
NAME_TAKEN: Final[str] = "name-taken"
REPL_ERROR: Final[str] = "repl-error"
#: Accepted, but side 3 did not return a verdict. TWO DIFFERENT SITUATIONS SHARE THIS STRING and the
#: report must not: either the mutation left the conclusion alone (`drop`/`weaken`/`strengthen`), so
#: side 3 is `X ↔ X` and is vacuous BY CONSTRUCTION; or the conclusion did change, side 3 was posed,
#: and the equivalence goal itself failed to elaborate — which is undecided, not not-applicable, and
#: is weaker evidence. `Mutant.conclusion_changed` separates them in every stored row, so
#: `NearMissStats` splits them and `nearmiss.three_sided_frac` reports the split rather than one
#: number that reads as the better of the two.
EQ_NA: Final[str] = "ok-eq-na"
#: The premise's own FILE CONTEXT did not elaborate, so its candidates were never generated. An
#: S2/S3 fact about the file, not a verdict about a mutation — `observe_record` counts it outside
#: `attempted` — but it is a row in the artifact, and a row must carry a terminal code. The
#: 2026-08 bank stored 941 of these with the raw Lean error payload as the `reason`
#: (`context: [{'severity': …}]`), which any classifier over `reason` reads as an unnamed bucket:
#: the published 225,012 "candidates" was quietly a 225,953-row artifact (WR-41).
CONTEXT_FAILED: Final[str] = "context-failed"
ACCEPTING: Final[frozenset[str]] = frozenset({OK, EQ_NA})
#: THE CLOSED SET. Every row a driver writes carries exactly one of these — `NearMissVerdict`
#: asserts it at construction, `nearmiss_one` asserts it on every row it emits, and
#: `terminal_reason` raises on anything else at read time. An unlabelled outcome is therefore a
#: hard error, not a silent exclusion from the denominator. The S7b paraphrase driver reuses this
#: battery and MUST inherit the same contract: assert reason-code membership on every row.
REASON_CODES: Final[frozenset[str]] = frozenset({
    OK, EQ_NA, ILL_FORMED, PROVABLE, EQUIVALENT, NAME_TAKEN, REPL_ERROR, CONTEXT_FAILED,
})


def terminal_reason(raw: str) -> str:
    """The row's terminal code, tolerating exactly the two legacy shapes the shipped bank contains.

    The 2026-08 bank predates `REASON_CODES`: its 941 context-failure rows carry
    `context: <raw Lean payload>`, and the worker-exception path of the same driver wrote
    `repl-error: <ExcName>` (0 rows in the shipped bank, but the code path existed). Those two
    prefixes are grandfathered so the committed artifact still re-derives; anything else raises,
    which is what turns "a bucket the histogram never named" into a red test (WR-41).
    """
    if raw in REASON_CODES:
        return raw
    if raw.startswith("context: "):
        return CONTEXT_FAILED
    if raw.startswith(f"{REPL_ERROR}: "):
        return REPL_ERROR
    raise ValueError(
        f"unclassifiable mutant reason {raw[:80]!r} — not in {sorted(REASON_CODES)} and not a "
        "grandfathered legacy shape. A new outcome needs a new terminal code, not a payload.")


def _battery(tactics: Sequence[str]) -> str:
    """`first | (t; done) | … | sorry` — every alternative all-or-nothing, with a `sorry` floor.

    TWO MISTAKES THIS SHAPE PREVENTS, BOTH MEASURED BEFORE IT WAS WRITTEN
    ────────────────────────────────────────────────────────────────────
      * WITHOUT `; done`, `first` commits to the first alternative that *succeeds as a tactic*, and
        `simp` succeeds whenever it makes progress. So `first | omega | simp | exact?` on a goal
        `simp` merely simplifies stops there, the block ends with unsolved goals, and `exact?` is
        never reached. The battery was silently truncated at its cheapest useful member.
      * WITHOUT the `sorry` floor, a battery that fails to prove the goal returns an ERROR, and an
        error is also what an ill-formed statement returns. The two have to be told apart —
        "unproved" is the accepting outcome and "did not elaborate" is not — and doing it by
        matching Lean's message text is a classifier that goes wrong on a version bump. With the
        floor, the command always succeeds and the question becomes a count: errors mean it did not
        elaborate, zero sorries mean the battery proved it, one sorry means it did neither.
    """
    body = "\n    | ".join(f"({t}; done)" for t in tactics)
    return f"by\n  first\n    | {body}\n    | sorry"


def wf_command(m: Mutant) -> str:
    """Side 1. `theorem` and not `example`, so the conclusion must also be a `Prop`."""
    return f"theorem scmd_nm_wf {m.sig} := sorry"


def provable_command(m: Mutant, *, heartbeats: int = HEARTBEATS) -> str:
    """Side 2."""
    return (f"set_option maxHeartbeats {heartbeats} in\n"
            f"theorem scmd_nm_pv {m.sig} := {_battery(BATTERY)}")


def equivalence_command(m: Mutant, *, heartbeats: int = HEARTBEATS) -> str:
    """Side 3, posed under the ORIGINAL's binders — which is where both conclusions are meaningful.

    The mutant's binders are the original's for every operator that changes a conclusion, so this is
    the same context either way; using the original's is what keeps it true for an operator added
    later that touches both.
    """
    b = f"{m.original_binders} " if m.original_binders.strip() else ""
    return (f"set_option maxHeartbeats {heartbeats} in\n"
            f"theorem scmd_nm_eq {b}: ({m.conclusion}) ↔ ({m.original_conclusion}) := "
            f"{_battery(BATTERY_IFF)}")


@dataclass(frozen=True)
class NearMissVerdict:
    """One candidate's fate, with the side that decided it."""

    mutant: Mutant
    reason: str
    n_commands: int = 0
    elapsed_s: float = 0.0
    detail: str = ""

    def __post_init__(self) -> None:
        # The contract that keeps every artifact row classifiable (WR-41): a verdict's reason is a
        # terminal code, and anything descriptive goes in `detail`.
        assert self.reason in REASON_CODES, self.reason

    @property
    def accepted(self) -> bool:
        return self.reason in ACCEPTING

    def as_dict(self) -> dict[str, Any]:
        return {**self.mutant.as_dict(), "reason": self.reason, "accepted": self.accepted,
                "n_commands": self.n_commands, "elapsed_s": round(self.elapsed_s, 3),
                "detail": self.detail[:200]}


#: What a battery command came back as. See `_battery` for why these are counts and not messages.
ELABORATED_UNPROVED: Final[str] = "unproved"
ELABORATED_PROVED: Final[str] = "proved"
NOT_ELABORATED: Final[str] = "not-elaborated"


def battery_outcome(reply: Any) -> str:
    """`proved` / `unproved` / `not-elaborated`, from the error and sorry counts alone."""
    if reply.errors:
        return NOT_ELABORATED
    return ELABORATED_UNPROVED if reply.sorries else ELABORATED_PROVED


def verify_mutant(m: Mutant, *, session: Any, env: int | None = None,
                  timeout_s: int = 120, heartbeats: int = HEARTBEATS,
                  taken: Any = ()) -> NearMissVerdict:
    """The three sides, in order, short-circuiting. The REPL decides; this only proposes.

    `env` is an `import Mathlib` environment id. Each command is run FROM it rather than after the
    previous one, so `scmd_nm_wf` never accumulates and one mutant's declarations can never be in
    scope for the next — the same reason `env_cache` is keyed by header text rather than being one
    growing environment.
    """
    t0 = time.perf_counter()
    if m.name in taken:
        return NearMissVerdict(mutant=m, reason=NAME_TAKEN, elapsed_s=time.perf_counter() - t0,
                               detail=f"{m.name} is already a constant")

    def done(reason: str, n: int, detail: str = "") -> NearMissVerdict:
        return NearMissVerdict(mutant=m, reason=reason, n_commands=n,
                               elapsed_s=time.perf_counter() - t0, detail=detail)

    r1 = session.run(wf_command(m), env=env, timeout_s=timeout_s)
    if not getattr(r1, "ok", False):
        return done(REPL_ERROR, 1, str(getattr(r1, "outcome", "")))
    if r1.errors or len(r1.sorries) != 1:
        return done(ILL_FORMED, 1, str(r1.errors[:1] or f"{len(r1.sorries)} sorries"))

    r2 = session.run(provable_command(m, heartbeats=heartbeats), env=env, timeout_s=timeout_s)
    if not getattr(r2, "ok", False):
        # A TIMEOUT is not a rejection. The battery failing to finish says nothing about whether the
        # statement is provable, and treating it as "not provable" would let the slowest mutants —
        # the ones with the biggest search spaces — into the bank preferentially.
        return done(REPL_ERROR, 2, str(getattr(r2, "outcome", "")))
    o2 = battery_outcome(r2)
    if o2 == ELABORATED_PROVED:
        return done(PROVABLE, 2, "the battery closed the mutant")
    if o2 == NOT_ELABORATED:
        # Side 1 said the statement elaborates, so this is the `set_option … in` wrapper or the
        # battery itself failing to elaborate, not the mutant. Reported rather than folded into a
        # verdict about the mathematics.
        return done(REPL_ERROR, 2, str(r2.errors[:1]))

    if not m.conclusion_changed:
        return done(EQ_NA, 2, "conclusion unchanged; side 3 is X ↔ X and says nothing")
    r3 = session.run(equivalence_command(m, heartbeats=heartbeats), env=env, timeout_s=timeout_s)
    if not getattr(r3, "ok", False):
        return done(REPL_ERROR, 3, str(getattr(r3, "outcome", "")))
    o3 = battery_outcome(r3)
    if o3 == ELABORATED_PROVED:
        return done(EQUIVALENT, 3, "the battery proved mutant ↔ original")
    if o3 == NOT_ELABORATED:
        # The equivalence GOAL did not elaborate — a conclusion that is not a `Prop`, or a notation
        # that does not survive being wrapped in parentheses. Undecided, not decided-negative.
        return done(EQ_NA, 3, str(r3.errors[:1]))
    return done(OK, 3, "")


# ══ the bank, and what the report says about it ══════════════════════════════════════════════════
@dataclass
class NearMissStats:
    """`nearmiss.per_example` and `nearmiss.reject_frac`, with the per-operator split §7.1 asks for.

    Per operator, because a single yield hides the case that matters: an operator that never
    produces a surviving mutant is a mutation family the tier does not actually have, and §7.1
    names four. `by_reason` says WHICH side did the rejecting, which is the difference between "the
    mutation is too weak" (`provable`/`equivalent`) and "the mutation is broken" (`ill-formed`).
    """

    attempted: int = 0
    accepted: int = 0
    n_commands: int = 0
    repl_seconds: float = 0.0
    by_reason: dict[str, int] = field(default_factory=dict)
    by_op: dict[str, list[int]] = field(default_factory=dict)   # op -> [attempted, accepted]
    n_premises: int = 0
    #: premises with at least one surviving mutant
    n_premises_covered: int = 0
    #: `EQ_NA` split by which of its two situations applied — see the constant's own note.
    n_eq_na_unchanged: int = 0
    n_eq_na_undecided: int = 0
    #: premises whose own file context did not elaborate — an S2/S3 fact about the file, not a
    #: verdict about a mutation, so it is counted outside `attempted` rather than inside it.
    n_context_failed: int = 0
    #: mutants whose name needed a DISAMBIGUATOR rather than a clean convention-based rename.
    #: Reported against mathlib's own rate for the same suffixes, because a tier where every slot
    #: carries one is a tier a model filters without reading a type.
    n_primed: int = 0
    examples: list[dict[str, Any]] = field(default_factory=list)

    def observe(self, v: NearMissVerdict) -> None:
        self.attempted += 1
        self.accepted += int(v.accepted)
        self.n_commands += v.n_commands
        self.repl_seconds += v.elapsed_s
        self.by_reason[v.reason] = self.by_reason.get(v.reason, 0) + 1
        slot = self.by_op.setdefault(v.mutant.op, [0, 0])
        slot[0] += 1
        slot[1] += int(v.accepted)
        if v.accepted and len(self.examples) < 40:
            self.examples.append(v.as_dict())

    @property
    def accept_frac(self) -> float:
        return self.accepted / self.attempted if self.attempted else 0.0

    @property
    def reject_frac(self) -> float:
        return 1.0 - self.accept_frac

    def as_dict(self) -> dict[str, Any]:
        return {"attempted": self.attempted, "accepted": self.accepted,
                "accept_frac": round(self.accept_frac, 4),
                "reject_frac": round(self.reject_frac, 4),
                # The artifact's FULL row count. `attempted` is the classified-candidate
                # denominator; the difference is the `context-failed` rows, and publishing the
                # first without the second is how 225,012 stood in for 225,953 (WR-41).
                "n_rows": self.attempted + self.n_context_failed,
                "n_context_failed": self.n_context_failed, "n_primed": self.n_primed,
                "n_eq_na_unchanged": self.n_eq_na_unchanged,
                "n_eq_na_undecided": self.n_eq_na_undecided,
                "primed_frac": round(self.n_primed / self.attempted, 4) if self.attempted else 0.0,
                "n_premises": self.n_premises, "n_premises_covered": self.n_premises_covered,
                "premise_coverage": round(self.n_premises_covered / self.n_premises, 4)
                                    if self.n_premises else 0.0,
                "n_commands": self.n_commands, "repl_seconds": round(self.repl_seconds, 1),
                "by_reason": dict(sorted(self.by_reason.items(), key=lambda kv: -kv[1])),
                "by_op": {k: {"attempted": v[0], "accepted": v[1],
                              "yield": round(v[1] / v[0], 4) if v[0] else 0.0}
                          for k, v in sorted(self.by_op.items())},
                "examples": self.examples[:20]}


# ══ the corpus pass ══════════════════════════════════════════════════════════════════════════════
#
# THE SUBSTRATE IS THE PREMISE'S OWN FILE, AND THAT IS NOT AN OPTIMISATION
# ───────────────────────────────────────────────────────────────────────
# The first version of this pass ran every mutant in one `import Mathlib` environment, which is what
# `env-names` does and is enormously cheaper. It produced a 6.8% accept rate, and 120 of the 133
# rejections were `ill-formed` — almost none of them the mutation's fault. Measured directly, over
# 300 premises drawn uniformly and 300 drawn by citation count:
#
#     the UNMUTATED source signature elaborates in a bare `import Mathlib`   7.7% / 22.3%
#
# A mathlib signature is not self-contained. `variable {α : Type*} [Monoid α]`, `open`, `namespace`
# and locally-declared notation live in the file above it, and without them `f i` is `Function
# expected at f but this term has type ?m.1`. S3 learned this as the gold-proof oracle scoring
# 0.0/200 and answered it with `env_cache.declaration_context`; this pass is the same answer applied
# to premises instead of targets, and the chain discipline comes with it — one prefix per chunk plus
# a small delta per premise, never one full prefix per premise.
#
# One difference from S3's chain: the cut is the premise's own `char_end`, so the premise IS in scope
# for its own mutants. That is deliberate. Side 2 asks whether the mutant is provable, and the most
# interesting way for it to be provable is FROM THE PREMISE IT WAS MADE FROM — which is exactly the
# "silently correct" case §7.1 names.
#
# M1 REMAINS THE ONLY MODULE THAT SPAWNS LEAN. This one asks `scmd.lean.pool` for sessions and
# `scmd.lean.env_cache` for the cut; it does not know what a `lake` is. The driver lives here rather
# than in `scmd/lean/corpus.py` because the near-miss tier is M2's deliverable and M1 must not
# import M2 — that would be a cycle, and `corpus.canon_one` calling `scmd.lean.canon` is M1 calling
# itself, not the same shape.

#: Premises per chunk. Smaller than the deps pass's file granularity for the reason `canon_one`
#: gives: a job's retained set grows with the number of environments it builds, so the chunk is what
#: bounds a worker's memory rather than the file.
BANK_CHUNK: Final[int] = 12


def nearmiss_targets(records_path: Any, deps_path: Any, *, theorems: Any = None,
                     top_cited: int = 0,
                     limit_names: Any = None) -> tuple[dict[str, list[dict[str, Any]]],
                                                       dict[str, Any]]:
    """Every cited premise that has a source signature, grouped by the FILE that declares it.

    A JOIN over two artifacts that already exist — S3's `deps.jsonl` for who is cited and S2's
    `records.jsonl` for the source slices — and no Lean, exactly as `corpus.canon_targets` is. The
    population is the premises the CORPUS cites, not every declaration in mathlib: a near-miss is a
    mutation of a true dependency, so a premise no example depends on is one no example could draw
    a near-miss from.

    KEYED BY MODULE NAME, NOT BY THE RECORDED PATH. `Decl.file` is the absolute path of the host
    that ran S2, and `records.jsonl` was produced on node1 against `/data/scmd/lean/library-v4.31.0`;
    a laptop resolving that gets `FileNotFoundError` on the first chunk. The module name is the same
    string on both hosts and `module_path` turns it back into a file — which is also the reason the
    resume key is a module name, as it is for every other corpus pass.

    `theorems` is `NameUniverse.theorems`, and passing it is what keeps DEFINITIONS out. A `def`
    is cited, occupies a `BASE` slot and is a legitimate premise, but it is not a FACT — mutating
    `Nat.rfind : Part ℕ` produces `type of theorem is not a proposition` from side 1, every time,
    for every operator. §7.1's near-miss is a mutated statement, so the population is the statements.

    `top_cited` BOUNDS THE PASS BY CITATION COUNT, AND THE SECOND RETURN VALUE IS WHY THAT IS
    HONEST. Verifying every mutant of all 87,373 cited theorems is a multi-day elaboration; the
    quantity the gate is about — how many near-misses a training example can draw on — is
    citation-weighted, because an example draws from ITS OWN dependencies and dependencies are
    distributed as citations are. So the population is the most-cited premises, and the returned
    `coverage` says exactly what fraction of dep-set MEMBERSHIPS that reaches. A cap that is not
    reported reads as "we covered everything"; this one is a row in the report.
    """
    import json

    counts: dict[str, int] = {}
    n_memberships = 0
    with open(deps_path, encoding="utf-8") as fh:
        for line in fh:
            for r in (json.loads(line).get("decls") or ()):
                for d in (r.get("deps") or ()):
                    counts[d] = counts.get(d, 0) + 1
                    n_memberships += 1
    # Materialised ONCE. `theorems` is a 300k-name frozenset and the coverage figures below iterate
    # 110k cited names; rebuilding it inside that loop turned a 5-second pass into a 20-minute one
    # on node1, with nothing to see but a process at 100% CPU and an empty log.
    thm = None if theorems is None else set(theorems)
    cited = set(counts)
    if thm is not None:
        cited &= thm
    if limit_names is not None:
        cited &= set(limit_names)
    n_all_cited, n_theorem_cited = len(counts), len(cited)
    if top_cited and len(cited) > top_cited:
        # Ties broken by NAME, not by iteration order: the population a committed measurement was
        # taken over has to be the same population on a re-run.
        cited = set(sorted(cited, key=lambda n: (-counts[n], n))[:top_cited])
    covered = sum(counts[n] for n in cited)
    coverage = {
        "n_memberships": n_memberships, "n_cited": n_all_cited,
        "n_cited_theorems": n_theorem_cited, "n_selected": len(cited),
        "top_cited": top_cited,
        "membership_coverage": round(covered / n_memberships, 6) if n_memberships else 0.0,
        "theorem_membership_frac": round(
            sum(c for n, c in counts.items() if thm is None or n in thm)
            / n_memberships, 6) if n_memberships else 0.0,
    }

    out: dict[str, list[dict[str, Any]]] = {}
    seen: set[str] = set()
    with open(records_path, encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            module = rec.get("module") or ""
            for d in (rec.get("decls") or ()):
                name = d.get("full_name")
                if name not in cited or name in seen or not d.get("stmt_source"):
                    continue
                seen.add(name)
                out.setdefault(d.get("module") or module, []).append({
                    "full_name": name, "module": d.get("module") or module,
                    "char_start": d["char_start"], "char_end": d["char_end"],
                    "stmt_source": d["stmt_source"],
                    "prefix_source": d.get("prefix_source") or "",
                    "pp_type": d.get("pp_type") or "",
                })
    coverage["n_with_source_record"] = sum(len(v) for v in out.values())
    return out, coverage


def module_path(module: str, mathlib_root: Any, *, sources: Sequence[Any] = ()) -> Any:
    """`Mathlib.Logic.Lemmas` -> `<mathlib_root>/Mathlib/Logic/Lemmas.lean`.

    The inverse of `scmd.lean.extract.module_name_of`, and the reason this pass is host-portable:
    the artifact records a module name, and each host resolves it against its own frozen copy.

    WITH `sources`, THE MODULE'S FIRST COMPONENT PICKS THE PACKAGE. Without it the whole module name
    is joined onto `mathlib_root`, so `SLT.Dudley` resolves to `<mathlib_root>/SLT/Dudley.lean` —
    a path under the WRONG package that simply does not exist, and the caller reads a missing file.
    A source matches when the module starts with one of its `prefixes`, which is the same boundary
    `NameUniverse` uses to decide premise-vs-ambient, so the two cannot disagree.

    An unmatched module falls back to `mathlib_root`, which is what every existing caller gets today
    because none passes sources — the inert path.
    """
    from pathlib import Path

    rel = module.replace(".", "/") + ".lean"
    for s in sources:
        if any(module.startswith(p) for p in s.prefixes):
            return Path(s.package_root) / rel
    return Path(mathlib_root) / rel


def nearmiss_one(session: Any, path: Any, rows: Sequence[dict[str, Any]], universe: Any, *,
                 timeout_s: int = 600, max_per_op: int = 2,
                 heartbeats: int = HEARTBEATS) -> dict[str, Any]:
    """Verify every mutant of every premise in one chunk, in each premise's own context. In a worker.

    The chain is `canon_one`'s, and its docstring is the reference for why it is a chain. What
    differs is the cut: each delta ends at the premise's own `char_end` rather than before its
    declaration, so the premise is in scope when its mutants are judged.
    """
    from scmd.data.premise import SOURCE, render_premise
    from scmd.lean.env_cache import MATHLIB_LEAN_OPTIONS, _command_keyword, context_cut

    source = open(path, encoding="utf-8").read()
    rows = sorted(rows, key=lambda r: r["char_start"])
    results: list[dict[str, Any]] = []
    env: int | None = None
    prev_cut = 0

    for n, row in enumerate(rows):
        # The premise's own declaration is INSIDE its context (see the module note), so the delta
        # runs to `char_end`. `context_cut` still decides where the FIRST one starts, because a
        # dangling `set_option … in` above it would not elaborate on its own.
        cut = max(row["char_end"], context_cut(source, row["char_start"], row["prefix_source"]))
        if n == 0:
            delta = source[:cut]
            lines = delta.splitlines(keepends=True)
            last_import = 0
            for j, ln in enumerate(lines):
                if _command_keyword(ln.strip()) == "import":
                    last_import = j + 1
            lines[last_import:last_import] = [MATHLIB_LEAN_OPTIONS]
            delta = "".join(lines)
        else:
            delta = source[prev_cut:cut]
        prev_cut = cut

        if delta.strip() or env is None:
            reply = session.run(delta, env=env, timeout_s=timeout_s)
            if not reply.ok or reply.env is None or reply.errors:
                # `reason` is the terminal code; the payload goes in `detail` where prose belongs.
                # The 2026-08 bank wrote `context: <payload>` into `reason` instead — 941 rows the
                # published candidate histogram silently excluded (WR-41).
                why = (reply.error or str(reply.errors[:1]))[:160]
                results.append({"premise": row["full_name"], "reason": CONTEXT_FAILED,
                                "accepted": False, "op": "", "name": "", "slot_text": "",
                                "conclusion_changed": False, "n_commands": 0, "elapsed_s": 0.0,
                                "detail": why, "context_failed": True})
                continue
            env = reply.env

        rendered = render_premise(row["full_name"], row["pp_type"], style=SOURCE,
                                  stmt_source=row["stmt_source"])
        for m in mutants_for(row["full_name"], rendered, taken=universe, max_per_op=max_per_op):
            try:
                v = verify_mutant(m, session=session, env=env, timeout_s=timeout_s,
                                  heartbeats=heartbeats, taken=universe)
            except Exception as exc:  # noqa: BLE001 — one mutant must not cost the chunk
                results.append({**m.as_dict(), "reason": REPL_ERROR,
                                "accepted": False, "n_commands": 0, "elapsed_s": 0.0,
                                "detail": f"{type(exc).__name__}: {exc}"[:160]})
                continue
            results.append(v.as_dict())
    for r in results:  # the write-side half of the WR-41 contract, beside the read-side raise
        assert r["reason"] in REASON_CODES, r["reason"]
    return {"file": str(path), "n_premises": len(rows), "mutants": results}


def build_bank(paths: Any, out_dir: Any, universe: Any, *,
               targets: Mapping[str, list[dict[str, Any]]], mathlib_root: Any,
               sources: Sequence[Any] = (),
               workers: int = 8, limit: int = 0, resume: bool = True,
               recycle_after_jobs: int = 6, max_per_op: int = 2,
               heartbeats: int = HEARTBEATS, chunk: int = BANK_CHUNK,
               pool_factory: Any = None, progress_every: int = 25,
               on_progress: Any = None) -> Any:
    """The bank over the whole premise universe. Same pool, resume and writer rules as S3's passes.

    Resume is per CHUNK keyed `module#i`, so a killed run costs at most one chunk of work and a
    re-run of a finished pass attempts nothing. Sessions are retired after every job for the reason
    `canonicalise_corpus` gives: the environments a job builds are unreachable from the next one and
    the REPL does not release them.
    """
    import time
    from pathlib import Path

    from scmd.lean.corpus import RunStats, _absorb, _RecordWriter, modules_already_done
    from scmd.lean.pool import Job, PoolConfig, ReplPool
    from scmd.lean.repl import ReplOutcome, ReplResult

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    records_path = out / "nearmiss.jsonl"

    chunks: list[tuple[str, str, list[dict[str, Any]]]] = []
    for module, rows in sorted(targets.items()):
        rows = sorted(rows, key=lambda r: r["char_start"])
        for i in range(0, len(rows), chunk):
            chunks.append((f"{module}#{i // chunk}", module, rows[i:i + chunk]))

    done = modules_already_done(records_path) if resume else set()
    todo = [c for c in chunks if c[0] not in done]
    stats = RunStats(n_requested=len(chunks))
    stats.n_skipped_resume = len(chunks) - len(todo)
    if limit:
        todo = todo[:limit]
    stats.n_attempted = len(todo)
    emit = on_progress or (lambda msg: None)
    if not todo:
        emit(f"nothing to do: {stats.n_skipped_resume} chunk(s) already recorded")
        return stats

    # Heaviest first, by premise count: a job's cost is one environment per premise plus up to
    # three commands per mutant, and the chunk cap flattens the rest.
    todo.sort(key=lambda c: -len(c[2]))
    cfg = PoolConfig(n_workers=workers, warm="none", cmd_timeout_s=1800,
                     recycle_after_jobs=recycle_after_jobs, recycle_after_rss_gb=3.0)
    writer = _RecordWriter(records_path)

    def make_job(key: str, module: str, rows: list[dict[str, Any]]) -> Job:
        # `sources=` is what keeps a non-mathlib module off `mathlib_root`. `module_path` grew the
        # parameter for exactly this call site and this call site did not pass it, so a
        # `Batteries.*` module resolved to `<mathlib_root>/Batteries/…` — a path that does not
        # exist, read as a missing file rather than as a configuration error. GAP-M2-001's bank
        # join (P10 caveat 17's repair for the widened boundary) runs through here.
        p = module_path(module, mathlib_root, sources=sources)

        def work(session: Any, timeout_s: int) -> tuple[Any, Any]:
            del timeout_s
            rec = nearmiss_one(session, p, rows, universe, max_per_op=max_per_op,
                               heartbeats=heartbeats)
            rec["module"] = key
            rec["ok"] = True
            session.retire()
            return ReplResult(ok=True, outcome=ReplOutcome.CLEAN, raw={"messages": []}), rec
        return Job(key=key, work=work, timeout_s=1800)

    jobs = [make_job(k, m, rows) for k, m, rows in todo]
    emit(f"{sum(len(r) for _k, _m, r in todo)} premise(s) in {len(todo)} chunk(s) of <= {chunk}, "
         f"{workers} workers")
    pool = (pool_factory(cfg) if pool_factory is not None else ReplPool(cfg, paths))
    t0 = time.perf_counter()
    try:
        with pool:
            if hasattr(pool, "warmup"):
                stats.warmup = pool.warmup()
            for res in pool.map(jobs):
                _absorb(res, stats, writer, emit, progress_every, t0, len(jobs))
            stats.pool = pool.stats.as_dict() if hasattr(pool, "stats") else {}
    finally:
        writer.close()
    stats.wall_s = time.perf_counter() - t0
    stats.n_records = writer.n_written
    return stats


def summarise_bank(records_path: Any) -> NearMissStats:
    """The pass's figures, re-derived from `nearmiss.jsonl` alone.

    A PURE function of the artifact, so anyone holding the file recomputes every number in the S7
    report without a Lean toolchain and without trusting a counter a multi-hour run incremented.
    """
    import json

    st = NearMissStats()
    with open(records_path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            observe_record(st, rec)
    return st


def observe_record(stats: NearMissStats, rec: Mapping[str, Any]) -> None:
    """Fold one worker record into the stats. The pass's numbers come from the JSONL, not the run.

    Same rule as `corpus.summarise`: the measurement must be re-derivable from the artifact by
    anyone holding it, without a Lean toolchain and without trusting a counter a 3-hour run
    incremented.
    """
    by_premise: dict[str, int] = {}
    for m in rec.get("mutants") or ():
        # EVERY row is classified, and an unclassifiable one raises (WR-41). Before this call the
        # context-failure rows carried a raw payload as `reason` and the histogram never saw them:
        # the bank published 225,012 candidates out of a 225,953-row artifact, with the missing
        # 941 in no bucket at all.
        reason = terminal_reason(str(m.get("reason", "")))
        if m.get("context_failed") or reason == CONTEXT_FAILED:
            stats.n_context_failed += 1
            by_premise.setdefault(str(m.get("premise", "")), 0)
            continue
        stats.attempted += 1
        stats.accepted += int(m.get("accepted", False))
        stats.n_commands += int(m.get("n_commands", 0))
        stats.repl_seconds += float(m.get("elapsed_s", 0.0))
        stats.by_reason[reason] = stats.by_reason.get(reason, 0) + 1
        if reason == EQ_NA:
            if m.get("conclusion_changed"):
                stats.n_eq_na_undecided += 1
            else:
                stats.n_eq_na_unchanged += 1
        slot = stats.by_op.setdefault(str(m.get("op", "")), [0, 0])
        slot[0] += 1
        slot[1] += int(m.get("accepted", False))
        if _is_disambiguated(str(m.get("name", "")), str(m.get("premise", ""))):
            stats.n_primed += 1
        p = str(m.get("premise", ""))
        by_premise[p] = by_premise.get(p, 0) + int(m.get("accepted", False))
        if m.get("accepted") and len(stats.examples) < 40:
            stats.examples.append(dict(m))
    stats.n_premises += int(rec.get("n_premises", 0))
    stats.n_premises_covered += sum(1 for v in by_premise.values() if v)


def _is_disambiguated(name: str, premise: str) -> bool:
    """Did this name need a `DISAMBIGUATORS` suffix, rather than a clean convention rename?

    Compared against the PREMISE's own last component, because `div_lt_div_left` is a rename and
    `div_lt_div_left'` is a rename plus a disambiguator, and only the second is a tell.
    """
    last = name.rpartition(".")[2]
    base = premise.rpartition(".")[2]
    return any(s and last.endswith(s) and not base.endswith(s) for s in DISAMBIGUATORS)


def load_bank(records_path: Any) -> dict[str, list[dict[str, Any]]]:
    """`premise -> [accepted mutant, …]` from the pass's JSONL. What S8's sampler draws from."""
    import json

    bank: dict[str, list[dict[str, Any]]] = {}
    with open(records_path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            for m in rec.get("mutants") or ():
                if m.get("accepted"):
                    bank.setdefault(m["premise"], []).append(
                        {"name": m["name"], "op": m["op"], "slot_text": m["slot_text"],
                         "reason": m.get("reason", "")})
    return bank


def per_example_availability(deps_by_decl: Any, bank: Any) -> dict[str, Any]:
    """`nearmiss.per_example` — how many verified near-misses each training example can draw on.

    A near-miss is a mutation of a TRUE DEPENDENCY OF THIS TARGET (§7.1), so availability is a
    property of the example and not of the bank's size: an example with no dependencies has no
    near-misses however large the bank grows, and 25.8% of mathlib theorems have none [m]. The mean
    is therefore reported over ALL examples, with the zero-dependency share stated beside it —
    excluding them would report the availability of a corpus that does not exist.
    """
    counts: list[int] = []
    with_deps: list[int] = []
    for _decl, deps in deps_by_decl.items():
        c = sum(len(bank.get(d, ())) for d in deps)
        counts.append(c)
        if deps:
            with_deps.append(c)
    n = len(counts) or 1
    ordered = sorted(counts)
    return {"n_examples": len(counts),
            "mean": round(sum(counts) / n, 4),
            "median": ordered[len(ordered) // 2] if ordered else 0,
            "zero_dep_frac": round((len(counts) - len(with_deps)) / n, 4),
            "frac_with_none": round(sum(1 for c in counts if c == 0) / n, 4),
            "frac_at_least_3": round(sum(1 for c in counts if c >= 3) / n, 4),
            # The same mean over examples that HAVE dependencies: a near-miss is a mutation of one,
            # so the two numbers separate "the bank is thin" from "the corpus has nothing to mutate".
            "mean_with_deps": round(sum(with_deps) / len(with_deps), 4) if with_deps else 0.0}
