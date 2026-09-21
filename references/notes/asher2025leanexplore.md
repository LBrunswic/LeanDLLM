# asher2025leanexplore — LeanExplore: A search engine for Lean 4 declarations

Justin Asher (Independent Researcher)
2025 · arXiv:2506.11085 · fetched 2026-08-17 · `pdf/2506.11085.pdf`

## Substantiates

- **A shipped, hybrid retrieval system over Lean 4 declarations — and its ranking recipe is the one
  GAP-M2-002 is stuck deciding.** LeanExplore combines three scores: a **multi-source semantic
  embedding** (formal Lean code, docstrings, AI-generated informal translations, declaration
  titles), **BM25+** for lexical relevance, and a **PageRank-based** score reflecting a
  declaration's importance and interconnectedness. SCMD's `retrieval-hard` tier is BM25 alone at
  `k1=20, b=1.0`, with no interior optimum and a *negative* gold↔hard gap; round 1 added the typed
  channel as the literature's answer. This is a fourth signal neither round considered.
- **The PageRank term is the one worth stealing conceptually.** It scores a declaration by its place
  in the library's reference graph — which is the *proof/dependency DAG* the maintainer named,
  consumed as a prior rather than as an encoding. SCMD has the raw material: `deps.jsonl` records
  every theorem's resolved dependencies over 8,169 modules, and `bauer2023mlfmf` publishes the same
  structure as a network. Nothing in SCMD's distractor draw uses it.
- **It is downloadable and self-hostable with a Python API and an MCP interface**, which under the
  "ignore contracts" instruction makes it a genuinely available component rather than a paper.

## Verified quotes

The system and its ranking, abstract:

> "This paper introduces LeanExplore, a search engine for Lean 4 declarations. LeanExplore enables users to semantically search for statements, both formally and informally, across select Lean 4 packages" — abstract

> "This search capability is powered by a hybrid ranking strategy, integrating scores from a multi-source semantic embedding model (capturing conceptual meaning from formal Lean code, docstrings, AIgenerated informal translations, and declaration titles), BM25+ for keyword-based lexical relevance, and a PageRank-based score reflecting declaration importance and interconnectedness." — abstract

Availability, abstract:

> "The search engine is accessible via a dedicated website" — abstract

> "Furthermore, the database can be downloaded, allowing users to self-host the service." — abstract

> "declarations or utilize the search engine for building theorem-proving agents. This work details LeanExplore's architecture, data processing, functionalities, and its potential to enhance Lean 4 workflows and AI-driven mathematical research." — abstract

## Caveats

- **Scale and setting: a system paper by an independent researcher, 2025, with no controlled
  retrieval evaluation this project could quote.** There is no recall@k table comparable to
  `signature_ranking.json`'s arms, so it contributes a *recipe*, not a measurement.
- **Two of its four embedding sources do not exist for SCMD.** Docstrings and AI-generated informal
  translations are exactly the "string the model is structurally denied" problem GAP-M2-020 records:
  SCMD's slots are rest-only with randomised names, so a retriever leaning on docstrings would rank
  by evidence the model never sees — the same defect `bm25.py:41-44`'s docstring asserts away.
  Only the formal-code and graph-structure signals are legitimately available.
- **PageRank over a library graph is a popularity prior**, and popularity is precisely what
  §7.1's distractor tiers must not make separable — a distractor that is unpopular and a gold
  premise that is popular would be lexically indistinguishable and *graph*-distinguishable, which
  would make the tier easier, not harder. The dossier flags this as a direction that could cut
  against R2 rather than for it.
- **Serving a retriever is a service dependency.** Recorded as a line item under the maintainer's
  instruction, not as a blocker; Tier D already pins `hanwenzhu/premise-selection` with the same
  note (*"adopting it means standing up a service, not reading a file"*).
