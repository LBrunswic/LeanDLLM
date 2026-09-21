# schneider2025slottedegraphs — Slotted E-Graphs: First-Class Support for (Bound) Variables in E-Graphs

Rudi Schneider (TU Berlin), Marcus Rossel (Barkhausen Institut), Amir Shaikhha (University of
Edinburgh), Andrés Goens (University of Amsterdam), Thomas Kœhler (INRIA), Michel Steuwer (TU Berlin)
PLDI 2025 · Proc. ACM Program. Lang. 9, PLDI, pp. 1888–1910 · **no arXiv preprint, so no
`pdf/<id>.pdf` archive** — the authors' copy is public.

**Retrievable source** (checked 2026-08-17):

- Publisher: <https://doi.org/10.1145/3729326>
- Authors' PDF: <https://steuwer.info/files/publications/2025/PLDI-Slotted-E-Graphs.pdf>
- Artifact: <https://doi.org/10.5281/zenodo.15237515>

```
curl -sSL -o PLDI-Slotted-E-Graphs.pdf https://steuwer.info/files/publications/2025/PLDI-Slotted-E-Graphs.pdf
```

Quotes below are from that copy and, being outside `references/pdf/`, are **not** covered by
`tests/unit/test_refs_quotes.py`; they were hand-checked once on 2026-08-17.

## Substantiates

- **The entry that makes the maintainer's "graph structure of lambda terms" and "combinatorics of
  premise combinations" the same object.** An e-graph is the right structure for the combinatorics
  and, until this paper, could not hold a lambda term properly. Slotted e-graphs make bound
  variables a **first-class feature of the data structure**: e-classes are parameterised by *slots*
  abstracting over the free variables of the terms they represent, and referring to an e-class from
  an e-node means relating that context's variables to the class's slots.
- **The consequence is exactly the property SCMD's randomised names and `star` keys are groping
  toward**: a slotted e-graph *represents terms that differ only by (bound or free) variable names
  **uniquely***. Name-invariance as an invariant of the representation, not as a preprocessing step
  — which is `wang2017deepgraph`'s rewiring and `blaauwbroek2024hashingcontext`'s bisimulation hash
  arriving a third time, now as a mutable structure you can *search in* rather than a code you emit.
- **It states the de Bruijn verdict this project needs twice over.** Round 1's
  `maziarz2021hashingalpha` said de Bruijn does not give subterm α-invariance; this says the
  same thing operationally and adds a result — with a theorem-proving case study, that there are
  *practically relevant problems solvable with slots and not solvable with de Bruijn indices*. Lean
  `Expr` is de Bruijn-indexed, so this is a direct statement about the representation SCMD reads
  from.
- **One of its two case studies is theorem proving**, which is the shortest bridge in this tier
  between the PL literature and SCMD's setting.

## Verified quotes

The open problem, abstract:

> "heart is the e-graph data structure, that space-efficiently represents equal sub-terms uniquely. An important open problem in this context is extending this efficient representation to languages featuring (bound) variables." — abstract

> "Independent of how we represent variables in e-graphs, either as names or nameless (using de Bruijn indices)," — abstract

**The construction**, abstract:

> "In this paper, we present a novel approach to representing bound variables in e-graphs by making them a first-class built-in feature of the data structure. Our slotted e-graph represents terms that differ only by (bound or free) variable names uniquely. To do so, e-classes that represent equivalent terms via e-nodes are parameterized by slots, abstracting over free variables of the represented terms. Referring to an e-class from an e-node now requires relating the variables from its context to the slots of the e-class." — abstract

**The result, including the de Bruijn comparison**, abstract:

> "Our evaluation of slotted e-graph uses two case studies from compiler optimization and theorem proving to show that performing equality saturation for languages with bound variables is greatly simplified and that we can solve practically relevant problems that cannot be solved with e-graphs using de Bruijn indices." — abstract

The prior art it displaces, §1:

> "use de Bruijn indices" — §1

> "to represent bound variables in e-graphs. De Bruijn indices encode variables as numbers counting the numbers of" — §1

> "Representing bound variables in e-graphs without these complexities and scaling problems is" — §1

> "In this paper, we address this outstanding open research question by making bound variables" — §1

## Caveats

- **Scale and setting: PLDI 2025, two case studies (compiler optimisation and theorem proving),
  evaluated as equality saturation runs.** There is no learning in this paper at all — no model, no
  embedding, no dataset. Its relevance to SCMD is as a *search structure* the model could be trained
  against or read from, which is a design SCMD would have to invent.
- **Its lambda calculus is not Lean's dependent type theory.** Slots abstract over free variables;
  Lean's binders additionally carry *types that may mention earlier binders*, implicit and
  instance-implicit binder info, and universe parameters. Whether a slot discipline extends to
  dependent binders is not addressed. `tiurin2025categoricalegraphs` explicitly compares and
  contrasts against this approach and is archived beside it for that reason.
- **NO_PDF, so its quotes are hand-checked once and never re-checked** — the standing cost recorded
  in `references/INDEX.md` and `tests/unit/test_refs_library.py`.
- **Nothing here is a number for SCMD.** The dossier cites it for the mechanism and for the de
  Bruijn verdict, and prices the port as a real piece of work rather than an adoption.
