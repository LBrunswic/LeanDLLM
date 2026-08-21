# yang2023vqgraph — VQGraph: Rethinking Graph Representation Space for Bridging GNNs and MLPs

Ling Yang, Ye Tian, Shenda Hong, Wentao Zhang, Bin Cui, Muhan Zhang (Peking University),
Zhongyi Liu (Ant Group), Minkai Xu, Jure Leskovec (Stanford University)
ICLR 2024 · arXiv:2308.02117 · fetched 2026-08-17 · `pdf/2308.02117.pdf`

## Substantiates

- **The missing middle of candidate C6: a VQ tokenizer whose codes are explicitly *structural*.**
  `rajput2023tiger` quantises a text embedding; this quantises a node together with its **local
  substructure**, and the codebook becomes a representation space that identifies different local
  neighbourhood structures by code index. That is, precisely, a learned version of
  `shervashidze2011wl`'s depth-*k* relabelling — WL assigns a canonical label to a *k*-hop
  neighbourhood by hashing, VQGraph assigns one by learning. Setting the two side by side is the
  cleanest statement the review can make of what C3 and C6 have in common.
- **It is therefore the entry that makes "depth-k tokenization of a lambda term" a single coherent
  design space rather than two.** Hash the neighbourhood (cheap, exact, brittle, huge vocabulary) or
  learn the codebook (expensive, approximate, robust, bounded vocabulary). The choice is the
  vocabulary-explosion trade `narayanan2016subgraph2vec` diagnoses, resolved in opposite directions.
- **Its own use case is knowledge distillation from GNN to MLP**, which is not SCMD's — but the
  reason it works is: a discrete code over local structure is a *transferable* summary that a model
  with no graph machinery can consume. SCMD's decoder has no graph machinery either.

## Verified quotes

The tokenizer, abstract:

> "distillation. Specifically, we propose a variant of VQ-VAE (Van Den Oord et al., 2017) to learn a structure-aware tokenizer on graph data that can encode each node's local substructure as a discrete code." — abstract

**What the codebook is**, abstract:

> "The discrete codes constitute a codebook as a new graph representation space that is able to identify different local graph structures of nodes with the corresponding code indices." — abstract

The distillation target it enables, abstract:

> "based on the learned codebook, we propose a new distillation target, namely soft code assignments, to directly transfer the structural knowledge of each node from GNN" — abstract

Restated in §1, with the novelty claim:

> "learn a structure-aware tokenizer on graph data that can encode each node with its substructure as a discrete code. The numerous codes constitute a codebook as our new graph representation space that is able to identify different local neighborhood structures of nodes with the corresponding code indices." — §1

> "directly learn to label nodes' local neighborhood structures to acquire a powerful node representation" — §1

> "for bridging GNNs and MLPs." — §1

## Caveats

- **Scale and setting: node classification on seven standard graph benchmarks, ICLR 2024, with
  GNN-to-MLP distillation as the task.** Neither the task nor the graphs resemble SCMD's, and the
  reported state-of-the-art is on that distillation setting only.
- **The codes label *nodes*, and SCMD needs a code for a *whole premise*.** Pooling node codes into
  a statement-level sequence is an extra design step the paper does not take — `wang2024gqt` and
  `luo2024nodeids` are closer on that axis, and none of the three does it for a rooted term DAG
  where the root is privileged.
- **"Structure-aware" here means the local neighbourhood in an attributed graph with rich node
  features.** A Lean `Expr` node's only feature is its constructor and (for constants) its name and
  arity, which SCMD randomises away at the slot level. Whether a learned codebook has enough to
  learn from in that setting is unmeasured, and it is the first thing a C6 spike should check.
- **Codebook collapse applies** — see `li2025discretetokensurvey`'s failure-mode list — and this
  paper's codebook is sized for node-classification benchmarks, not for 100,853 distinct premises.
