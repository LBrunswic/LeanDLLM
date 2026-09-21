# dufter2021positioninfo — Position Information in Transformers: An Overview

Philipp Dufter, Martin Schmitt, Hinrich Schütze (Center for Information and Language Processing,
LMU Munich)
Computational Linguistics 2022 · arXiv:2102.11090 · fetched 2026-08-17 · `pdf/2102.11090.pdf`

## Substantiates

- **The systematisation that lets the review say *where* a structural signal can enter a
  transformer, exhaustively rather than by example.** Its taxonomy of over 30 position models sorts
  the options into three injection points: position embeddings added to the input, manipulation of
  the attention matrices, and preprocessing the input. Every candidate on the review's menu lands in
  exactly one of those — C0–C7 are input-side (they change the tokens), C8 as
  `shiv2019treepe` implements it is an embedding-side change, and a structural attention bias would
  be the third. Naming the three is how the menu avoids conflating "add a signature channel" with
  "make the encoder tree-aware", which cost very different amounts.
- **It states the bag-of-words baseline the whole exercise is escaping**, in the sentence the review
  can reuse verbatim: a sequence without position information is a multiset. That is precisely what
  `doc/signature-tokenization.md:197`'s load-bearing caveat is about — the signature was measured as
  a *bag* of BM25 terms, and whether the ordering it discards matters is the open question.
- **`references/INDEX.md`'s Tier G.2 has 47 entries on context length and positional schemes and no
  overview.** This is the map for that lane as well as for this one, which is a second reason to
  archive it.

## Verified quotes

The objectives, abstract:

> "an overview and theoretical comparison of existing methods to incorporate position information into Transformer models. The objectives of this survey are to" — abstract

> "showcase that position information in Transformer is a vibrant and extensive research area; (2) enable the reader to compare existing methods by providing a unified notation and systematization of different approaches along important" — abstract

The bag-of-words baseline, §1:

> "Without position information the meaning of a sentence is not well-defined," — §1

> "Clearly it should be beneficial to incorporate this essential inductive bias into any model that" — §1

**The three injection points**, §1:

> "Adding position information can be done by using position embeddings, manipulating attention matrices, or preprocessing the input with a recurrent neural network. Overall, there is a large variety of methods that add absolute and relative position information to Transformer models." — §1

The scope, §1:

> "we provide a theoretical comparison of over 30 Transformer position models, and a systematization of different approaches along important model dimensions," — §1

And its explicit refusal to rank, §1:

> "The goal of this work is not to identify the best way to model position information in Transformer but rather to analyze existing works and identify common components and blind spots of current research efforts." — §1

## Caveats

- **A survey of *sequence* position, 2021–2022.** Structural or tree positions are outside its
  scope; `shiv2019treepe` is the entry for those, and the two do not cite each other in a way that
  resolves the question of how a tree position and a sequence position compose.
- **It explicitly does not rank the methods**, so nothing in it licenses a choice. It is filed for
  the taxonomy.
- **Pre-dates the RoPE-dominant era's consolidation** and the long-context work in Tier G.2; treat
  its coverage as complete for 2021 and partial thereafter.
- **No code, no formal mathematics, no tokens-as-structure.** Its use here is entirely
  organisational, which is why this note is short.
