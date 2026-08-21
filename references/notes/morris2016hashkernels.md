# morris2016hashkernels — Faster Kernels for Graphs with Continuous Attributes via Hashing

Christopher Morris, Nils M. Kriege, Kristian Kersting, Petra Mutzel (TU Dortmund University)
ICDM 2016 · arXiv:1610.00064 · fetched 2026-08-17 · `pdf/1610.00064.pdf`

## Substantiates

- **The bridge between a discrete depth-k scheme and a domain whose labels are not discrete —
  which is Lean's, if the encoding ever wants to carry more than symbol names.** WL relabelling
  needs discrete node labels; the paper's move is to turn continuous attributes into discrete labels
  with randomised hash functions, iterate, and average, recovering an approximation of a
  continuous-attribute kernel at discrete-kernel cost. SCMD does not have continuous attributes
  today, but every candidate that wants to carry a *type* or a *universe level* or an instance
  argument into the code faces the same discretisation question, and this is the standard answer.
- **It is the general licence for hashing in this family**, which the review needs because
  candidate C3 is otherwise stuck on `narayanan2016subgraph2vec`'s vocabulary explosion. Hashing a
  WL label into a bounded alphabet is exactly what `jakubuv2019mizar` reports works in a prover, and
  this paper is the graph-kernel-side statement of the same technique with a theoretical analysis
  attached.
- **"Explicit feature maps" is the property that makes any of this tokenizable.** A kernel with an
  explicit feature map is a vector of counted features you can enumerate — and a vector of counted
  features over a bounded alphabet is a token multiset. Kernels *without* explicit feature maps
  cannot be turned into tokens at all, which is a distinction the review uses to prune the
  graph-kernel literature down to the WL family.

## Verified quotes

The construction, abstract:

> "the few existing kernels for graphs with continuous attributes, unfortunately, do not scale well. To overcome this limitation, we present hash graph kernels, a general framework to derive kernels for graphs with continuous attributes from discrete ones." — abstract

> "The idea is to iteratively turn continuous attributes into discrete labels using randomized hash functions. We illustrate hash graph kernels for the Weisfeiler-Lehman subtree kernel and for the shortest-path kernel." — abstract

What it claims, abstract:

> "to be, both, able to handle graphs with continuous attributes and scalable to large graphs and data sets. This is supported by our theoretical analysis and demonstrated by an extensive" — abstract

The explicit-feature-map property, §1:

> "compared efficiently by graph kernels based on explicit feature maps. This is what we make use of to develop a unifying treatment." — §1

## Caveats

- **Scale and setting: graph kernels on bioinformatics and image-classification benchmarks, 2016.**
  No sequence models, no tokens, no formal mathematics.
- **The theoretical analysis is an approximation guarantee for the *kernel value*** under repeated
  randomised hashing, not a statement about what any single hashed labelling preserves. A single
  pass — which is all a token encoding gets — has no guarantee at all, and the review should say so
  rather than importing the analysis.
- **Hash collisions are the cost and they are silent.** In a kernel, a collision perturbs a
  similarity that gets averaged over many draws. In a token encoding it merges two premises'
  structural atoms permanently, with nothing downstream to separate them. Same asymmetry as
  `jakubuv2019mizar`'s, and it is the standing reason the review treats hashing as a mitigation with
  a price rather than a free fix.
- **The continuous attributes here are real-valued node features.** Lean's analogue would be
  something like a universe level or a numeric literal — `signature_keys.json` measures the `lit`
  key class at 0.00981 of the path, which is small enough that this entry is a *method for a future
  need*, not a fix for a present one. It is filed for that reason and the review says so.
