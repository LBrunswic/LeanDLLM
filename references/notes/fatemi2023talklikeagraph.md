# fatemi2023talklikeagraph — Talk like a Graph: Encoding Graphs for Large Language Models

Bahare Fatemi, Jonathan Halcrow, Bryan Perozzi (Google Research)
ICLR 2024 · arXiv:2310.04560 · fetched 2026-08-17 · `pdf/2310.04560.pdf`

## Substantiates

- **The measurement that the *choice of textual encoding* changes downstream performance — which is
  precisely the claim `doc/signature-tokenization.md` is making empirically and citing nobody for.**
  The paper varies how a graph is written into a prompt, holding the model and the question fixed,
  and finds performance depends on the encoding method, on the task, and on the graph's own
  structure. That is the outside precedent for treating "how do I write this structure down" as a
  measurable design variable rather than a formatting detail.
- **The third factor is the one worth carrying**: performance depends on *the structure of the graph
  considered*, not only on the encoder and the task. SCMD's premise universe is wildly
  heterogeneous by this standard — `signature_keys.json` measures conclusion key paths with p50 18
  and p99 234, and a head census where `Eq/3` alone is 40% of premises. A single depth for all
  premises is exactly the assumption this finding warns against, and it is also what
  `slot_buckets.py`'s bucketed-width ladder was independently invented to relax.
- **It is the fixed-encoding baseline that `perozzi2024graphtoken` improves on**, so the two must be
  read together: the learned-prefix gain is measured against the best of these text encodings, not
  against a strawman.

## Verified quotes

The three dependencies, abstract:

> "the graph encoding method, (2) the nature of the graph task itself, and (3) interestingly, the very structure of the graph considered. These novel results provide valuable insight on strategies for encoding graphs as text." — abstract

> "we illustrate how the correct choice of encoders can boost performance on graph" — abstract

The decomposition the paper introduces, §1:

> "problem into graph encoding and graph prompt engineering. Varying graph encoding methods allows us to understand how LLM's learned representations are leveraged in graph tasks." — §1

The benchmark, §1:

> "we propose a new set of benchmarks GraphQA for measuring LLM performance reasoning over graph data. GraphQA is distinguished by using graphs" — §1

And the state of the question before it, §1:

> "initial foray into measuring LLMs graph reasoning capabilities, there are still many open questions due to the omission of several natural graph tasks and a lack of variety in the type of graph structure considered." — §1

## Caveats

- **Scale and setting: prompting large frozen LLMs on GraphQA, ICLR 2024.** In-context prompting,
  not training; the "encoding" is a natural-language rendering of an adjacency structure. SCMD
  trains from scratch on a fixed encoding and never prompts.
- **The graphs are small and synthetic**, generated to vary structural properties. A Lean `Expr`
  DAG is neither, and the "structure matters" finding is demonstrated on properties (density,
  degree distribution) that have no direct term-graph analogue.
- **No claim here transfers as a number.** The transferable content is the decomposition — encoding
  vs prompting — and the three-factor dependency.
- **It is also, read plainly, evidence that LLMs are *bad* at graphs written as text**, which cuts
  against writing a structural signature into a slot as tokens at all. That is the honest reading
  and the review states it: lane I.3's own conclusion is that written-out structure underperforms
  learned structure, which is an argument for C6 over C0–C3 that SCMD's measured 13.4% hybrid
  mean-rank reduction does not by itself refute.
