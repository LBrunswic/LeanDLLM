# signature-keys — Lean already tokenizes a type, and it is called `DiscrTree`

**Consumer:** GAP-M2-002 (the BM25 `k1`/`b` re-decision, `reports/gaps/S17.json`); the premise-slot
token budget in `scmd/data/dataset.py:142-162`; §7.1's `retrieval-hard` tier; `scmd/data/bm25.py`'s
`statement_terms`.

**What the outside literature calls this** (added 2026-08-17 with reference Tier I; the reading is
`doc/signature-tokenization-literature.md`). A `DiscrTree` key path is an instance of classical
**term indexing** — `schulz2012fingerprint` places discrimination trees, path indexing and
fingerprint indexing in one family and cites Graf's *Term Indexing* (LNAI 1053, 1995) as its
reference. So the encoding below is fifty years old, not new, and two consequences follow that this
note could not state before. First, **it was designed as a unification pre-filter**, where
over-approximation is free because real unification runs afterwards; SCMD has no such second stage,
so the same over-approximation is genuine ambiguity. Second, the *depth-k* idea has two other
established forms that a linearised path is not: a multiset of length-3 **term walks**
(`jakubuv2017enigma`) and a **height-k subtree pattern** per node (`shervashidze2011wl`) — and
`narayanan2017graph2vec` is explicit that a d-hop neighbourhood is not a d-prefix of a
linearisation. The `star` fraction measured below has its own literature too:
`kaliszyk2012flyspeck` ran the four-arm variable-normalisation experiment over a typed library, and
`ivanov2018anonymouswalk` gives the repair that keeps renaming-invariance without deleting
co-reference.

## The question

A theorem is a typed block `A_1..A_p → B`. Combining blocks means choosing which block, oriented
how, plugged where — and that only becomes a computation if a block's *signature* is representable
as something you can compare. So: is a signature tokenizable?

Lean's answer predates the question. `Lean/Meta/DiscrTree/Types.lean:16-24` defines a **seven-symbol
alphabet**

```
star | other | lit ℓ | fvar id arity | const name arity | arrow | proj struct idx arity
```

and `mkPath` (`Lean/Meta/DiscrTree/Main.lean:329-333`) flattens any `Expr` into a flat `Array Key`
over it. `simp`, `exact?`, `apply?` and `aesop` all index on this. The file's own first word is
**"(Imperfect)"** — it over-approximates the candidate set on purpose, and real unification then
runs on what survives. Cheap tokenized filter, expensive exact check.

The toolchain also ships `#discr_tree_key` as a built-in command
(`Lean/Elab/Tactic/DiscrTreeKey.lean`), whose `getType` is a plain `getConstInfo` lookup — **not an
elaboration**. That is why a corpus-wide extraction is cheap (see "What it costs" below).

## It indexes the conclusion, and throws the whole `A_i` side away

`E-discr-tree-key-is-conclusion-only` asks `#discr_tree_key mul_le_mul` — a lemma with **14
binders**:

```
@LE.le _ _ (@HMul.hMul _ _ _ _ _ _) (@HMul.hMul _ _ _ _ _ _)
```

Not one of the fourteen appears. The mechanism is in `mkKey`
(`Lean/Elab/Tactic/DiscrTreeKey.lean`): it runs `forallMetaTelescopeReducing` first, which turns
every hypothesis into a metavariable, then paths the *result* type only.

This is the right design for the query Lean is asking — *which lemma's output fits this hole* — and
it is the wrong shape for "which inputs does this block need". A signature channel that wants the
`A_i` side has to path each binder's type separately; the telescope is already materialised by
`forallMetaTelescopeReducing`, so the marginal cost is small.

**Consequence for the Lego framing:** the plug side of a Lean theorem is always a single head symbol
(`q = 1` — multi-output is encoded through `∧`, `∃` or a structure), while the socket side is a
telescope whose later sockets' types mention earlier sockets' variables. Blocks are not
interchangeable bricks; they are schemas whose socket shape changes as you fill them.

## Two thirds of a key path is `star`

`E-discr-tree-key-is-mostly-wildcard` counts the kinds directly:

```
Nat.add_comm        binders=2   keys=16  star=6   const=10
mul_le_mul          binders=14  keys=17  star=14  const=3
List.length_append  binders=3   keys=25  star=12  const=13
```

`mul_le_mul` is 82% wildcard. The reason is stated in `Main.lean`'s `ignoreArg`: **instance-implicit
arguments become `star`** ("morally canonical"), **proofs become `star`** (proof irrelevance), and
implicit arguments usually follow. Those are sockets that fill themselves by typeclass search — they
are not part of the model's combinatorial problem, and the key path says so structurally.

Measured over a 4,000-theorem sample at this pin: **star 66.9%, const 27.6%, proj 3.2%, other 1.1%,
lit 0.7%, arrow 0.5%, fvar 0.0%** (`fvar` requires a local context, which a library constant has
none of). Corpus-scale figures belong to a measurement pass and its fixture, not to a probe — see
`references/lean/OPEN.md` L-7 for the standing rule.

## The key sequence drops universe levels — and the rendering puts them back

`Main.lean`'s header says plainly: *"Constant names (and arity). **Universe levels are ignored.**"*
`E-discr-tree-key-drops-universes-but-the-rendering-shows-them` shows both halves at once. The raw
keys for `List.length_append` carry no universe anywhere:

```
const Eq arity=3 · const Nat arity=0 · const List.length arity=2 · star ·
const HAppend.hAppend arity=6 · const List arity=1 · star · ...        (25 keys)
```

while `keysAsPattern` (`Lean/Meta/DiscrTree/Basic.lean:82-112`) renders the same array as

```
Eq.{u_1} Nat (List.length.{u_1} _ (HAppend.hAppend.{u, v, w} (List.{u} _) ...))
```

because it reconstructs each `.const` through `mkConstWithLevelParams`. **The pattern rendering is
not a faithful serialisation of the key sequence** — it adds universe parameters the key never
carried, and prints each head as a full declaration name. Anything that serialises keys for
tokenisation should build the string from the `Key` constructors, not from `keysAsPattern`.

That universe-blindness is also the honest limit of the representation as a *fit* predicate, and it
is the same wall GAP-M2-008 measured from the other side: a universe parameter is rigid inside its
own declaration (0.6633 of gold proofs fail hypothesis-style re-elaboration on the universe class),
so two blocks with identical key paths can still fail to compose.

## Why the path is long, and where truncation is legitimate

Paths are longer than the `initCapacity = 8` in `Main.lean:326` suggests. Over the same 4,000-theorem
sample the conclusion path is **mean 33.17 keys, p50 20, p90 68, p99 232, max 3,628**; adding every
binder's path takes the telescope to **p50 38, p90 113, max 3,650** at a mean of 7.10 binders.

Truncation to the first *N* keys is not a hack here: a discrimination tree matches by descending
from the root, so the first *N* keys **are** its top *N* levels. A depth-limited prefix is the
representation the data structure itself uses at every internal node.

## What it costs

- **Extraction:** 4,000 theorems in **950 ms** in one session against the root `import Mathlib` env —
  `getConstInfo` + `forallMetaTelescopeReducing` + `mkPath`, no elaboration and no per-declaration
  context chain. That projects the whole 110,181-name cited universe to well under a minute, in the
  cost class of `tools/measure/premise_axioms.py` (110,181 names / 102 s) rather than the hypo
  bank's 49.4 min × 20 workers.
- **Tokens (ms16k):** the pattern rendering costs ~2.50 tokens per key, a compact rendering
  (structural keys as one character, const heads as names, no universes) ~1.67. So a *full*
  conclusion path is ~55-83 tokens — more than a premise slot has spare. A **depth-8 compact
  prefix is ~17 tokens**, and head-symbol-plus-binder-kinds is ~10.

For scale on the other side: a premise slot's rest is capped at `Lp - NAME_LP = 72` and averages
23.39 tokens (`tests/unit/test_measure_corpus_shape.py`), so ~48.6 positions per slot are already
`<pad>` — and `references/gpu/notes/packing.md` measures the cross-attention mask's sparsity at
0.0000, meaning every position is computed regardless. A signature that fits in existing pad is
free in FLOPs.

## What this note does not claim

Nothing here says a typed key sequence ranks premises better than the lexical `statement_terms`
BM25 ships. That is a measurement against the corpus_v2 population, pre-registered separately, and
the entry it bears on is GAP-M2-002.
