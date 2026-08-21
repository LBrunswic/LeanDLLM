# alon2020bottleneck — On the Bottleneck of Graph Neural Networks and its Practical Implications

Uri Alon, Eran Yahav (Technion)
ICLR 2021 · arXiv:2006.05205 · fetched 2026-08-17 · `pdf/2006.05205.pdf`

## Substantiates

- **The reason a depth-k code cannot simply be made deeper, stated as a mechanism rather than a
  cost.** Over-squashing: the amount of information reachable within *k* hops grows exponentially in
  *k*, and it is being compressed into a fixed-size vector. Increase *k* and you do not get more
  signal — you get the same vector describing exponentially more graph. That is the shape of
  `signature_tokens.json`'s own measured curve read from the other side: `depth32` costs 30.79 mean
  tokens against `depth8`'s 14.50 and buys a *fit* fraction that falls from 0.9646 to 0.8797
  citation-weighted, and `full` at 35.18 tokens fits only 0.8040. SCMD is paying more tokens for a
  representation whose marginal content per token is falling.
- **It bounds the review's own recommendation to go deeper**, which matters because
  `signature_ranking.json` says ranking quality improves monotonically with depth (8598.09 → 7532.51
  from d4 to full) while token cost also rises monotonically. Those two facts alone would suggest
  "use full depth and pay". This paper is the reason not to read that as a general law: the
  measurement was taken through BM25, where every atom is an independent term and nothing is being
  squashed; a *learned encoder* over the same atoms has a squashing regime the BM25 sweep cannot see.
- **It names the class of tasks where the bottleneck bites: those depending on long-range
  interaction.** Whether premise retrieval is such a task is exactly the unmeasured question, and
  `signature_keys.json` gives the prior — a conclusion key path with p50 18 and p99 234 means most
  premises have a short problem radius and a tail of very deep ones do not.

## Verified quotes

The mechanism, abstract:

> "a new explanation for this problem: GNNs are susceptible to a bottleneck when aggregating messages across a long path. This bottleneck causes the over-squashing of exponentially growing information into fixed-size vectors." — abstract

The consequence, abstract:

> "As a result, GNNs fail to propagate messages originating from distant nodes and perform poorly when the prediction task depends on long-range interaction." — abstract

What they demonstrate, abstract:

> "the bottleneck hinders popular GNNs from fitting long-range signals in the training data; we further show that GNNs that absorb incoming edges equally, such as GCN" — abstract

> "are more susceptible to over-squashing than GAT and GGNN; finally, we show that prior work, which extensively tuned GNN models of long-range problems, suffer from over-squashing, and that breaking the bottleneck improves their state-of-the-art results without any tuning or additional weights." — abstract

The problem-radius framing, §1:

> "depend on long-range information (and thus have larger problem radii), we hypothesize that the explanation for limited performance is over-squashing." — §1

## Caveats

- **Scale and setting: GNN benchmarks with controlled long-range synthetic tasks plus molecular and
  program-analysis datasets, 2020–2021.** The remedy the paper proposes (a fully-adjacent final
  layer) is architectural and has no analogue in a token encoding.
- **Over-squashing is a property of message passing into a fixed-size vector. A token sequence does
  not squash** — it lengthens, and pays in `Lp` instead. So the honest statement is that SCMD
  converts an over-squashing problem into a *budget* problem, and the budget is the thing
  `signature_tokens.py` and `slot_buckets.py` measure. That conversion is a real advantage of a
  token encoding over a GNN embedding, and the review should say so rather than importing the
  pessimism wholesale.
- **The paper is explicitly distinguished from over-smoothing** (§6) and the two are often conflated
  in secondary sources; cite it for squashing only.
- **GIN is named as one of the more susceptible variants**, which sits slightly awkwardly beside
  `xu2018gin`'s expressivity optimality — the two are compatible (maximal *distinguishing power* at
  a given depth says nothing about *information throughput* across depth) and the review notes the
  pairing rather than letting a reader treat them as contradictory.
