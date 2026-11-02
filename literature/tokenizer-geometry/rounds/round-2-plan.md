# Round 2 plan — derived from round 1

Chain step: `KB chain --max-tier 2 --min-relevance 2 --min-votes 2` over 11 seeds linked 484 works
and returned 24 new candidates. Most are benchmarks (PIQA, HellaSwag, ARC, MMLU) or canonical
background (Sennrich BPE, Kudo SentencePiece, GPT-3, LLaMA). Those are screened as background,
not included.

| # | derived from | strategy | query or seeds | what would change our view |
|---|---|---|---|---|
| 1 | Gap 6; cited by cognetta2024two, dagan2024getting (chain votes=4) | named-work | `gowda2020finding` | A frequency rule (e.g. 95% of types seen ≥100×) would give a corpus-size-based ceiling on V that applies directly at 21M tokens |
| 2 | Contradiction: schmidt2024tokenization vs compression-helps; cited by liu2025superbpe, lotz2025beyond | contradiction resolution | `goldman2024unpacking` | If compression predicts quality *at small scale*, Q4's "not a proxy" conclusion is scale-dependent |
| 3 | Gap 3; lead from dagan2024getting, af8f reader | gap filling / code | `chirkova2023codebpe` | Small-scale code evidence on how aggressive merges can be |
| 4 | Key point: pearce2024reconciling; its named independent confirmation | replication | `porian2024resolving` | Confirms or corrects the "embedding tax" at small scale, including last-layer (softmax) FLOP cost |
| 5 | Gap 1 (multi-epoch rare tokens); chain votes=7 | terminology + snowball | `provilkov2020bpe` | Subword regularisation as a lever when data repeats ~100× |
| 6 | Gap 1; term "representation degeneration" | terminology | `yu2021rare` | Mechanism by which rare-token rows damage all embeddings; how it scales with V at fixed data |
| 7 | land2024fishing caveat (merge residues / scaffold tokens) | terminology | `sun2026litetoken` | Size of the dead-vocabulary fraction in a BPE vocabulary, and whether removing it helps |
| 8 | Q1: tokenizer-training-data size (unasked in round 1); chain votes=3 | gap filling | `reddy2025how` | Whether a tokenizer trained on ~100 MB of Lean is under-trained |
| 9 | lead: small models compensate less for bad tokenization (lotz2025beyond reader) | adversarial / scale | `chai2024tokenization` | If small models are *more* tokenizer-sensitive, round 1's null vocabulary effects (≥350M) do not transfer down |
| 10 | Q1 inference method; lead from lotz/schmidt readers | named-work | `uzan2024greed` | Whether segmentation at inference (not the vocabulary) is the lever |
| 11 | Adversarial to "subword is right": ReProver (Lean prover) uses ByT5; chain votes=6 | adversarial | `xue2022byt5` | Byte-level may beat subword at small scale or on noisy/symbol-heavy text |
| 12 | huang2025over input/output decoupling | recency / named-work | `yu2025scalinga` (Scaling Embedding Layers) | Input-embedding capacity that costs no body FLOPs, relevant to tied small models |
| 13 | Gap 4 (diffusion) | gap filling | web: diffusion LM tokenizer; checked `rutte2025scaling`, `sahoo2026scaling`, `muller2026support` | **Result: no vocabulary ablation in any of the three**, since each uses a fixed tokenizer. The gap is confirmed rather than filled |
