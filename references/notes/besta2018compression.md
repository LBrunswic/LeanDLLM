# besta2018compression — Survey and Taxonomy of Lossless Graph Compression and Space-Efficient Graph Representations

Maciej Besta, Torsten Hoefler (Department of Computer Science, ETH Zurich)
ACM Computing Surveys 2019 · arXiv:1806.01799 · fetched 2026-08-17 · `pdf/1806.01799.pdf`

## Substantiates

- **The vocabulary for saying what SCMD's encoding actually is, on the axis it actually sits on.**
  `doc/signature-tokenization.md` speaks of a depth-truncated key path as if the only questions were
  cost and ranking gain. The compression literature's framing is sharper: a representation is
  **lossless** (the original is exactly reconstructible, possibly with correction data) or **lossy**
  (it is not), and a lossy one is characterised by *what query it still answers*. A depth-8
  `DiscrTree` key path is lossy, and the review's job is to say which queries survive it — that is
  the frame this survey supplies.
- **It is the entry that keeps the review honest about a word it would otherwise use loosely.** The
  survey is exhaustively about the *lossless* half and says so in its title and abstract; the user's
  framing ("lossy graph embedding") names the other half. Filing the lossless taxonomy is how the
  review establishes that the lossy side has no comparable taxonomy — the closest things are graph
  *summarization* with bounded reconstruction error and the rate–distortion framing, neither of
  which is a settled literature. That absence is a finding, and it goes in
  `references/SOLUTIONS.md`'s "searched, and nothing exists" section rather than being papered over.
- **Its three-dimensional organisation — area, technique, feature — is a usable template** for the
  review's own candidate menu, which is organised by cost, gain, invariance, and geometry impact.

## Verified quotes

The scope and the claim, abstract:

> "subsystem. Yet, selecting a proper compression method is challenging as there exist a plethora of techniques, algorithms, domains, and approaches in compressing graphs. To facilitate this, we present a survey and taxonomy on lossless graph compression that is the first, to the best of our knowledge, to exhaustively analyze this domain." — abstract

The three dimensions:

> "discusses formal underpinning in selected works, and describes the space of the existing compression schemes using three dimensions: areas of research (e.g., compressing web graphs), techniques (e.g., gap encoding), and features (e.g., whether or not a given scheme targets dynamic graphs)." — abstract

Its intended use:

> "Our survey can be used as a guide to select the best lossless compression scheme in a given setting." — abstract

And the classification vocabulary it standardises:

> "Graph Compression, Network Compression, Lossless Compression, Succinct Data Structures, Compact Data Structures, Succinct Graphs, Compact Graphs" — keywords

## Caveats

- **Scale and setting: web graphs, social networks and scientific graphs at billions of edges,
  2018–2019, from a systems and data-structures perspective.** The optimisation target is bytes in
  memory and query latency; nothing in it is about learning, embedding, or tokens.
- **It is explicitly the *lossless* survey.** Do not cite it for anything about lossy encoding, which
  is the half SCMD lives in. It is here to establish the axis and to mark the gap.
- **Term DAGs are tiny by this literature's standards.** SCMD's largest measured conclusion key path
  is 2,649 keys and the mean is 31.535; the techniques catalogued here (gap encoding, reference
  encoding, succinct structures for adjacency) are engineered for graphs six orders of magnitude
  larger and buy nothing at this size.
- **No entry in this tier answers "how much does depth-*k* truncation lose, in bits".** The review
  states that as an open question with a named cheap instrument (`purgal2021study`'s decoder
  probe), rather than inventing a number.
