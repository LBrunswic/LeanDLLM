# guo2019hoogleplus — Program Synthesis by Type-Guided Abstraction Refinement

Zheng Guo, Michael James, David Justo, Jiaxiao Zhou, Ziteng Wang, Ranjit Jhala, Nadia Polikarpova
(UC San Diego)
POPL 2020 · arXiv:1911.04091 · fetched 2026-08-17 · `pdf/1911.04091.pdf`

## Substantiates

- **The other half of "guide the combinatorics", and it is the half SCMD is closest to already.**
  The problem statement is *type-directed component-based synthesis*: given a set of typed
  components and a **query type**, synthesise a term inhabiting that type. Substitute "the `K`
  premises in `BASE`" for components and "the `TARGET` statement" for the query type and it is
  SCMD's task, minus the learning. The point of the paper is that the *types* prune the search
  before anything ranks candidates — which is what `signature_keys.py`'s `head_sockets` encoding
  (8.93 tokens: head symbol plus binder kinds) describes and which nothing in SCMD consumes.
- **It says why the naive version does not scale, and the reason is SCMD's reason.** Classical proof
  search in intuitionistic logic does not reach the size of a modern standard library; graph
  reachability does scale but only for **monomorphic** components, because polymorphic data
  *"infinitely explode the size of the graph"*. mathlib is polymorphic and universe-polymorphic
  throughout — GAP-M2-008 is the project's own encounter with exactly that explosion, from the
  substrate side. TYGAR's answer — build the graph over **abstract types** representing an unbounded
  set of concrete ones, search by reachability, and refine the abstraction when a candidate turns out
  ill-typed — is the only published route past it that this pass found.
- **Abstraction-refinement over types is a *lossy structural index that repairs itself*, which is a
  shape round 1 did not have.** Tier I's candidates are static: a depth-*k* code is chosen once and
  its collisions are permanent. TYGAR's abstraction is deliberately coarse and gets *refined where
  it was wrong*. For a project whose whole signature-encoding question is "how much structure, at
  what token cost", a scheme that starts coarse and refines on failure is a different point in the
  space and the dossier should say so.

## Verified quotes

The problem and the obstacle, abstract:

> "We consider the problem of type-directed component based synthesis where, given a set of (typed) components and a query type, the goal is to synthesize a term that inhabits the query. Classical approaches based on proof search in intuitionistic logics do not scale up to the standard libraries of modern languages, which span hundreds or thousands of components." — abstract

**The polymorphism explosion**, abstract:

> "Recent graph reachability based methods proposed for languages like Java do scale, but only apply to monomorphic data and components: polymorphic data and components infinitely explode the size of the graph that must be searched, rendering synthesis intractable." — abstract

**The mechanism**, abstract:

> "We introduce type-guided abstraction refinement (TYGAR), a new approach for scalable type-directed synthesis over polymorphic datatypes and components. Our key insight is that we can overcome the explosion by building a graph over abstract types which represent a potentially unbounded set of concrete types." — abstract

> "We show how to use graph reachability to search for candidate terms over abstract types, and introduce a new algorithm that uses" — abstract

The result, abstract:

> "Our results demonstrate that H+ returns an interesting solution within the first five results for 32 out of 44 queries. Moreover, TYGAR allows H+ to rapidly return well-typed terms, with the median time to first solution of just 1.4 seconds." — abstract

The user-facing framing, §1 — the Hoogle lineage:

> "using components from a standard library. If you are a Haskell programmer, at this point you will likely fire up Hoogle" — §1

## Caveats

- **Scale and setting: Haskell, POPL 2020, 44 benchmark queries.** The component set is a handful of
  popular libraries, not 100,853 premises; the terms synthesised are short straight-line programs,
  not proofs. Do not read "32 of 44" as a rate that means anything here.
- **Haskell's type system is not Lean's.** Rank-1 polymorphism with typeclasses against dependent
  types with universe polymorphism, definitional unfolding and instance resolution. Lean's
  type-directed search already exists as `exact?`/`apply?` over `DiscrTree`, and this project's own
  rule is that those *must never be admissible* for the model (`references/lean/OPEN.md:13`) — so
  the transfer is to the *representation*, not to a tactic.
- **No learning anywhere.** TYGAR is a search algorithm. Its relevance is that it prices the search
  SCMD's model is implicitly performing, and names the abstraction-refinement move; combining it
  with a learned ranker is nobody's published result.
- **`Hoogle*` (ECOOP 2023) extends this line to constants and λ-abstractions** and is deliberately
  not archived here — one entry is enough to establish the lane, and a second would add a NO_PDF row
  for a refinement the dossier does not lean on.
