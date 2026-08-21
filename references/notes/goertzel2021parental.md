# goertzel2021parental — Fast and Slow Enigmas and Parental Guidance

Zarathustra A. Goertzel, Karel Chvalovský, Jan Jakubův, Miroslav Olšák, Josef Urban
(Czech Technical University in Prague; IHES)
FroCoS 2021 · arXiv:2107.06750 · fetched 2026-08-17 · `pdf/2107.06750.pdf`

## Substantiates

- **The cheap-code/expensive-code cascade, which is the shape SCMD's menu should be read in.** This
  paper's central move is to stop choosing between a cheap engineered representation and an
  expensive learned one, and instead run the cheap one as a **pre-filter** for the expensive one.
  Translated to `doc/signature-tokenization.md`: a short structural signature (C0/C1/C7) and a
  learned code (C6) are not competitors for the same slot budget — the first can gate what the
  second is ever asked about. That reframing is the most useful thing lane I.1 contributes to the
  menu, and it belongs to this paper.
- **It prices the axis the review's cost column needs.** The paper is explicit that a predictor
  100× slower is not 100× worse but *differently* worse — fewer problems solved under a fixed
  budget, and less training data generated for the next round. SCMD's analogue is direct: a signature
  that must be recomputed per example is charged against `epochs_per_day`, while one materialised
  once into the shard is free at train time and paid once at build time.
- **`references/gpu/notes/optimizations.md`'s framing, arriving from the ATP literature.** That
  register scores every proposed speedup on four axes of which three are not speed. This paper is
  the same discipline applied to representation choice: what a representation costs is *where* it is
  evaluated, not how many features it has.

## Verified quotes

The pre-filter idea, abstract:

> "The second addition is motivated by fast weight-based rejection filters that are currently used in systems like E and Prover9. Such" — abstract

> "systems can be made more intelligent by instead training fast versions of ENIGMA that implement more intelligent pre-filtering. This results in combinations of trainable fast and slow thinking that improves over both the fast-only and slow-only methods." — abstract

The cost argument, §1 — why "slower but better" is not automatically better:

> "Another issue related to the use of expensive predictors can be summarized as the explore-exploit tradeoff introduced in reinforcement learning research" — §1

> "only typically solve fewer problems due to much more expensive backtracking but also generate much less data for training the predictor in the next iteration." — §1

The fast/slow assignment, §1:

> "In the context of ENIGMA, fast(er) is easy to implement by variously parameterized predictors based on gradient-boosted decision trees (GBDTs). Slow(er) models are in those based on graph neural networks (GNNs)." — §1

## Caveats

- **Scale and setting: E prover on a large Mizar benchmark, with four commodity GPUs serving neural
  evaluation, 2021.** The cascade is designed for a loop that calls the predictor on every generated
  clause; SCMD's premise encoder is called once per slot per example. The *structure* of the
  argument transfers, the operating point does not.
- **The reported speedup ("about four times in real time" from server-based GPU evaluation) is an
  engineering figure for their deployment**, not a property of the representation, and must not be
  carried into SCMD's cost column.
- **No ablation isolates the pre-filter from the other two additions.** The paper contributes three
  changes and reports their combination; the review may cite the cascade as a design pattern with a
  positive aggregate result, not as a measured contribution of the filter alone.
- **"Fast" here means GBDT over engineered features and "slow" means a GNN.** SCMD's C6 (RQ-VAE
  codes) is neither: the expensive part is amortised into a *training* pass and the inference is a
  table lookup. The cascade argument therefore applies to C3 (a WL pass over the `Expr` DAG, which
  is genuinely per-premise work) more directly than to C6.
