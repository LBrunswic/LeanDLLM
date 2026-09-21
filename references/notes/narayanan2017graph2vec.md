# narayanan2017graph2vec — graph2vec: Learning Distributed Representations of Graphs

Annamalai Narayanan, Mahinthan Chandramohan, Rajasekar Venkatesan, Lihui Chen, Yang Liu,
Shantanu Jaiswal (Nanyang Technological University, Singapore)
MLG workshop 2017 · arXiv:1707.05005 · fetched 2026-08-17 · `pdf/1707.05005.pdf`

## Substantiates

- **The paper that performs the graph→token move explicitly, and names it.** A graph is a
  *document*; the rooted subgraphs around each node are the *words* that compose it. The words are
  WL-compressed labels — so `shervashidze2011wl`'s depth-*i* subtree identifiers become a
  vocabulary, and a graph becomes a bag of them. That is the literature's own answer to
  "how do I tokenize a labelled graph", it predates the LLM-era graph-tokenizer papers of lane I.3
  by six years, and it is the direct ancestor of what `sig_terms_factory` does by hand.
- **It defines the depth parameter in the form SCMD's ladder should be read in.** A rooted subgraph
  of degree *d* around a node is everything reachable in *d* hops. `signature_tokens.py`'s
  `DEPTHS = (8, 16, 24, 32)` are key-path prefixes, which is a different thing — a prefix of a
  *linearisation* is not a *d*-hop neighbourhood, because the path descends one branch rather than
  fanning out. Making that distinction sayable is most of why this note exists.
- **It gives the reason to prefer rooted subgraphs over walks**, which is the C2-vs-C3 question:
  non-linear substructures preserve structural equivalence, so structurally similar graphs get
  similar embeddings. ENIGMA's walks are linear substructures; WL subgraphs are not.

## Verified quotes

The document analogy — the graph→word move, §1:

> "in graph2vec, we propose to view an entire graph as a document and the rooted subgraphs around every node in the graph as words that compose the document and extend document embedding neural networks to learn representations of entire graphs." — §1

Why rooted subgraphs rather than walks, §1:

> "and considers non-linear substructures, namely, rooted subgraphs for learning embeddings. Considering such non-linear substructures are known to preserve structural" — §1

> "and hence this ensures graph2vec's representation learning process yields similar embeddings for structurally similar graphs." — §1

The depth parameter, §2:

> "namely, rooted subgraphs. In a given graph G, a rooted subgraph of degree d around node n" — §2

> "encompasses all the nodes (and corresponding edges) that are reachable in d hops from n." — §2

The provenance of the technique, §3:

> "Our goal is to learn the distributed representations of graphs by extending the recently proposed document embedding techniques in NLP for multi-relational data." — §3

## Caveats

- **Scale and setting: a 2017 workshop paper on graph classification and malware analysis**, with
  skip-gram-style training over small graphs. It is not refereed at a main conference, the
  benchmarks are small, and the embeddings are 1,024-dimensional dense vectors rather than a token
  sequence a decoder consumes.
- **The "words" are learned into a dense embedding, and SCMD needs *discrete tokens in an existing
  vocabulary*.** graph2vec stops one step short of what the review needs: it turns structure into a
  vocabulary but then embeds continuously. Bridging that step is lane I.3's subject, and nothing
  here does it.
- **`narayanan2016subgraph2vec`, the same group's earlier paper, names the failure mode this one
  inherits** — the WL feature space grows with the number of substructures and few are shared
  between graphs (diagonal dominance). For a Lean premise universe of 100,853 statements, a depth-3
  WL vocabulary is plausibly larger than ms16k's entire 16,384-token alphabet, which is an
  arithmetic problem the review must state rather than assume away.
- **No relation to the `word2vec`/`doc2vec` claims is re-verified here**; the analogy is the
  paper's, and its strength is rhetorical rather than measured.
