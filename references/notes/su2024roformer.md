# su2024roformer — RoFormer: Enhanced Transformer with Rotary Position Embedding

Jianlin Su, Yu Lu, Shengfeng Pan, Ahmed Murtadha, Bo Wen, Yunfeng Liu (Zhuiyi Technology)
Neurocomputing 568 (2024), art. 127063 · arXiv:2104.09864 (v5, Nov 2023) · fetched 2026-08-03 ·
`pdf/2104.09864.pdf`

## Substantiates
- **whitepaper §5.1 / §8.1 — the origin of RoPE**, conspicuously missing from a library that already
  holds `press2022alibi`, `kazemnejad2023nope`, `ke2021tupe`, `haviv2022nopos` and `sinha2022curiousape`.
  Every one of those defines its contribution *against* RoPE; the primary source was not archived.
- **The one measurement in this paper that lands on SCMD's regime is §4.2/§4.3: RoPE swapped into a
  BERT-base *bidirectional* MLM pre-training run.** That is the closest thing in the RoPE literature
  to question (a) — is a learned absolute table actually worse than RoPE in a bidirectional stack at
  ~110M from scratch? — and the answer it gives is *loss-curve yes, downstream no*.

## Verified quotes

> "the proposed RoPE encodes the absolute position with a rotation matrix and meanwhile incorporates
> the explicit relative position dependency in self-attention formulation." — abstract

> "Following Vaswani et al. [2017], we set" [θi = 10000−2i/d] ". One can prove that this setting
> provides a long-term decay property (refer to Section (3.4.3) for more details), which means the
> inner-product will decay when the relative position increase. This property coincides with the
> intuition that a pair of tokens with a long relative distance should have less connection." — §3.3

**Read that sentence against SCMD's slot geometry.** RoPE's decay is a *prior* that distance implies
irrelevance. Inside one `BASE` slot (`Lp = 80` tokens of a single Lean type) the prior is roughly
harmless. Across slots it is actively wrong — slot 3 and slot 61 are exchangeable by construction,
and any scheme that makes their tokens interact less as their index gap grows has invented an order
the assembler explicitly shuffled away. This is the mechanism `wu2025positionbias` later formalises,
and it is the reason a *global* RoPE phase over the 5,248-position encoder is not merely unnecessary
for SCMD but harmful. A *per-slot* RoPE phase reset (each slot's phase restarted at 0) has neither
problem and is the live alternative to the learned 80-entry table.

### §4.2 — the bidirectional MLM arm

> "we replace the original sinusoidal position encoding of BERT with our RoPE during the pre-training
> step." — §4.2

> "We use the masked language-modeling (MLM) loss values of the training process as an evaluation
> metric. The well-known BERT" [Devlin et al. 2019] "is adopted as our baseline model. Note that we
> use bert-base-uncased in our experiments." — §4.2.1

> "We train both BERT and RoFormer with batch size 64 and maximum sequence length of 512 for 100k
> steps." — §4.2.2

> "The MLM loss during pre-training is shown on the left plot of Figure (3). Compare to the vanilla
> BERT, RoFormer experiences faster convergence." — §4.2.3

**The comparison is against a *learned absolute* table, not a sinusoidal one, and the paper says the
wrong thing.** `bert-base-uncased` carries an `nn.Embedding(512, 768)` position table
(`position_embedding_type="absolute"`); it has never used the sinusoidal encoding of Vaswani et al.
This is the note's own correction, not the paper's, and it *strengthens* the paper's relevance here:
the arm SCMD cares about — learned-absolute vs RoPE, bidirectional, 110M, from scratch — is exactly
the arm that ran, mislabelled.

### §4.3 — what happens downstream (Table 2, GLUE dev)

| model | MRPC | SST-2 | QNLI | STS-B | QQP | MNLI (m/mm) |
|---|---|---|---|---|---|---|
| BERT | 88.9 | **93.5** | **90.5** | 85.8 | 71.2 | **84.6/83.4** |
| RoFormer | **89.5** | 90.7 | 88.0 | **87.0** | **86.4** | 80.2/79.8 |

> "As can be seen, RoFormer can significantly outperform BERT in three out of six datasets, and the
> improvements are considerable." — §4.3.3

**The sentence is true and the table is a wash.** RoFormer wins MRPC (+0.6), STS-B (+1.2) and QQP
(+15.2); it loses SST-2 (−2.8), QNLI (−2.5) and MNLI (−4.4/−3.6). The +15.2 on QQP against a BERT
number of 71.2 — where the published BERT-base F1 is ordinarily ~88 — says the baseline's QQP run
was broken, not that RoPE is worth 15 points. Strip that row and the remaining five are −2.8, −2.5,
−4.4, +0.6, +1.2: **RoPE loses on average downstream while winning on MLM loss.** For SCMD, whose
gate is verified pass@1 and not a loss curve, that is the whole finding, and it is the same
loss↔downstream dissociation `zhao2026stilltransfer` and `sahoo2026scalingbeyond` document elsewhere.
Two seeds are not reported; neither is a variance estimate; and the LR is a single 1e-5.

> "With short text cut-offs, i.e., 512, the result from RoFormer is comparable to WoBERT and is
> slightly better than the BERT implementation. However, when increasing the maximum input text
> length to 1024, RoFormer outperforms WoBERT by an absolute improvement of 1.5%." — §4.5.5

**RoPE's measured advantage in this paper is a *length* advantage** — 64.13 → 66.07 validation
accuracy on CAIL2019-SCM when the cut-off doubles from 512 to 1024. SCMD's lengths are fixed and
known at build time (`Lp = 80`, `Ly = 384`, `Lt = 128`); nothing is ever evaluated at a length it was
not trained at. **The benefit this paper actually demonstrates is one SCMD has declared a non-goal**,
which is the same conclusion `kazemnejad2023nope`'s note reaches from the other side.

## Caveats
- The paper's own limitations section is unusually frank and both bullets matter here:

> "there lacks of thorough explanations on why it converges faster than baseline models that
> incorporates other position encoding strategies."

> "Although we have proved that our model has favourable property of long-term decay for intern-token
> products, Section (3.3), which is similar to the existing position encoding mechanisms, our model
> shows superior performance on long texts than peer models, we have not come up with a faithful
> explanation."

- **No ablation isolates RoPE.** The MT arm (§4.1) and the Chinese arm (§4.5) change tokeniser,
  corpus and training length alongside the encoding.
- **Scale**: BERT-base, 110M, bidirectional, BookCorpus + Wikipedia, 100k steps at batch 64,
  sequence length 512. Nearest of any positional-encoding primary source to SCMD's `main-150M`,
  and still 5× the corpus repetition regime SCMD lives in.
