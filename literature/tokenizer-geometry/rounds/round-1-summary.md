# Round 1 summary

**Reading effort.** 168 records screened. 127 were screened out, 25 deferred and 16 read in full.
Tiers: 11 × T2 and 5 × T3. `verify-quotes`: 271/271.

**Scale caveat on everything below.** No round-1 paper tests models under ~33M params, repeated-data
(multi-epoch) training, masked diffusion, or formal languages. Code is covered by one paper
(`dagan2024getting`, 1.5B). Bear this in mind when applying any of it to a 47M/145M model trained
~100 epochs on 21M Lean tokens.

## Findings per research question

### Q1: how tokenizers are trained, and the caveats
- Pre-tokenization is load-bearing. Removing it gives the best compression and the worst models.
  This holds in two independent settings: 350M on English (`schmidt2024tokenization`, T2 [V]) and
  1.5B on code (`dagan2024getting`, T2 [V]; 30% better compression, worse on every metric).
  **High confidence.**
- Under-trained ("glitch") tokens make up 0.1–1% of the vocabulary in every model tested
  (0.4B–104B). The main cause is training the tokenizer on data different from the model's data.
  BPE can also mint tokens from a single repeated document (`land2024fishing`, T2 [V]). Detection
  is harder with tied embeddings. **Medium confidence** (one T2, but broad coverage).
- Tokenizer choice moves English downstream averages by only ~2 points (13 tokenizers × 1 seed),
  and multilingual results by more (`ali2023tokenizer`, T3). **Medium.**
- Superword tokens (merges across whitespace) help at 8B with FLOPs, params and bytes fixed
  (`liu2025superbpe`, T2). They lose on HumanEval and in the parameter-matched over-trained arm.
  **Medium, and cautionary for code.**

### Q2: optimal vocabulary size vs params, compute and data
- The compute-optimal vocabulary grows with compute, but more slowly than the rest of the model:
  γ ≈ 0.83–0.84, validated at 33M–3B, single pass (`tao2024scaling`, T2 [V]). In the data-limited
  arm the optimum moves **down**, 16K → 10K. That arm has fewer characters and no repetition.
  **Medium.**
- Holding embedding cost roughly fixed, the compute-optimal compression is ~4 bytes/token and
  *falls* slowly with compute (`limisiewicz2026compute`, T3 [V], 50M–6.7B). **Low–medium.**
- Larger vocabularies lower loss mainly on the ~2,500 most frequent words, while loss on the rarest
  words rises (11.18 → 13.40 nats; `chung2025exploiting`, T2 [V]). `takase2024large` (T3): accuracy
  rises monotonically from 5k to 500k at 680M, but each cell is a single run with no compute match.

### Q3: fitting the tokenizer to model geometry
- **At fixed total params below ~200M, embedding params are worth less than body params.**
  `chung2025exploiting` App. E (T2 [V]): 24K/122M gives CE 3.179 vs 3.563 for 49K/124M, a large
  reversal. `tang2024pangu` (T3) recommends an embedding+head share <20%, but its evidence is
  confounded with depth. `pearce2024reconciling` (T2 [V]): the total vs non-embedding parameter
  curve bends below ~200M, and embedding params equal body params at about 1e7 non-embedding
  params. This bias is why Kaplan's exponent is 0.73. **Medium–high** (three sources, one direct).
- Input and output vocabularies behave differently. A larger *input* table helps at all sizes; a
  larger *output* vocabulary hurts small models: the 2.4M model is harmed and the 85M model is
  helped, on a 10-epoch synthetic task (`huang2025over`, T2 [V]). **Medium.**
- Tied vs untied makes little difference to the vocabulary-size trend (`chung2025exploiting`
  App. F, T2). **Low–medium.**
- Vocabulary size silently changes model size in small-scale comparisons. The "350M" model with the
  256k vocab has 566M params (`lotz2025beyond`, T2 [V]). Scaling embeddings by √d hurt.

### Q4: compression as a proxy for quality
- **Compression is not a reliable proxy.** Evidence:
  - 54 models at 350M give r = +0.241 between token count and accuracy (`schmidt2024tokenization`,
    T2).
  - Rényi efficiency correlates *negatively* with code pass@1 (`dagan2024getting`, T2).
  - Rankings do not transfer from 350M to 2.7B on English (`lotz2025beyond`, T2).
  - Fertility is "necessary not sufficient" (`ali2023tokenizer`, T3).
  - In the other direction: Rényi efficiency at α=2.5 correlates 0.78 with BLEU in MT
    (`zouhar2023tokenization`, T2). α was tuned on the same experiment, and adversarial BPE variants
    raise the metric while BLEU falls (`cognetta2024two`, T2).
  **High confidence that no single intrinsic metric is sufficient; it is contested whether any of
  them is useful.**

## Consensus (≥2 T1/T2 sources)
1. Pre-tokenization matters more than compression (`schmidt2024tokenization`, `dagan2024getting`).
2. Intrinsic compression and entropy metrics do not reliably rank tokenizers
   (`schmidt2024tokenization`, `dagan2024getting`, `cognetta2024two`, `lotz2025beyond`).
3. Over 32k–256k, vocabulary size barely matters at ≥350M on fixed downstream tasks
   (`dagan2024getting`, `schmidt2024tokenization`).
4. At small parameter budgets the embedding share is a real cost (`chung2025exploiting` App. E,
   `pearce2024reconciling`, `huang2025over` output-vocab arm).

## Contradictions
- `tao2024scaling` (grow V with compute) vs `limisiewicz2026compute` (the compression optimum does
  not grow). Resolved by what each measures. Tao couples compression to embedding cost and matches
  context in tokens; Limisiewicz decouples the two and matches in bytes (its App. E). **Both favour
  small V/embedding at small compute.**
- `zouhar2023tokenization` vs `cognetta2024two`/`dagan2024getting`/`schmidt2024tokenization` on
  Rényi efficiency. The likely reasons are the setting (MT with small vocabularies vs LM
  pretraining/code) and α being tuned on the same data.
- `takase2024large` (bigger V is monotonically better, and not because of embedding params) vs
  `chung2025exploiting` App. E (at matched params, bigger V is worse). The scales differ: 680M with
  V up to 500k vs 122M.

## Gaps
1. The **multi-epoch** interaction of vocabulary with repetition: whether rare tokens are
   under-trained, or over-fit, when data is seen ~100 times.
2. **Sub-100M** parameter-matched vocabulary sweeps. Chung App. E is a single run.
3. **Code and formal-language** tokenizer evidence at small scale (CodeBPE and others).
4. Whether any finding transfers to **masked diffusion / bidirectional** models (all round-1
   evidence is AR).
5. Byte-normalised evaluation, needed to compare losses across tokenizers.
6. A frequency rule of thumb for sizing V from corpus size (Gowda & May's 95%@100 rule).

## Vocabulary learned
unigram-normalised loss / bits-per-byte · Rényi efficiency · percentile frequency · fertility ·
parity · superword tokens · pre-tokenization regex · under-trained / glitch tokens · scaffold
tokens · over-encoding / input vs output vocabulary decoupling · embedding tax / non-embedding
parameters · compute-optimal compression rate · token healing / prompt boundary · CodeBPE ·
subword regularization / BPE-dropout · vocabulary trimming
