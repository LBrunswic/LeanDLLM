# he2021deberta — DeBERTa: Decoding-enhanced BERT with Disentangled Attention

Pengcheng He, Xiaodong Liu, Jianfeng Gao, Weizhu Chen (Microsoft)
ICLR 2021 · arXiv:2006.03654 (v6) · fetched 2026-08-03 · `pdf/2006.03654.pdf`

## Substantiates
- **whitepaper §5.1 — *where* absolute positions enter a bidirectional masked-LM stack.** SCMD adds
  a learned absolute table to the token embedding at the input of both stacks, i.e. BERT's placement.
  DeBERTa is the one widely-reproduced bidirectional encoder that moves absolute positions **out of
  the input layer and into the decoding head**, and ablates the move against a from-scratch RoBERTa
  re-implementation at base scale.
- **§5.1/§5.2 — the content/position factorisation.** Disentangled attention splits the attention
  logit into content-to-content, content-to-position and position-to-content terms, each ablated
  separately. It is the closest thing in the literature to a *component-level* answer to "what is the
  position table for", inside SCMD's stack type and objective.

## Verified quotes

> "The first is the disentangled attention mechanism, where each word is represented using two
> vectors that encode its content and position, respectively, and the attention weights among words
> are computed using disentangled matrices on their contents and relative positions, respectively.
> Second, an enhanced mask decoder is used to incorporate absolute positions in the decoding layer to
> predict the masked tokens in model pre-training." — abstract

> "There are two methods of incorporating absolute positions. The BERT model incorporates absolute
> positions in the input layer. In DeBERTa, we incorporate them right after all the Transformer
> layers but before the softmax layer for masked token prediction" — §3.2

> "In this way, DeBERTa captures the relative positions in all the Transformer layers and only uses
> absolute positions as complementary information when decoding the masked words." — §3.2

> "In the empirical study, we compare these two methods of incorporating absolute positions and
> observe that EMD works much better. We conjecture that the early incorporation of absolute
> positions used by BERT might undesirably hamper the model from learning sufficient information of
> relative positions." — §3.2

### The ablation (Table 4, base models, from-scratch pre-training)

> "To verify our experimental setting, we pre-train the RoBERTa base model from scratch. The
> re-pre-trained RoBERTa model is denoted as RoBERTa-ReImp" — §5.2

> "we see that removing any one component in DeBERTa results in a sheer performance drop. For
> instance, removing EMD (-EMD) results in a loss of 1.4% (71.7% vs. 70.3%) on RACE, 0.3% (92.1% vs.
> 91.8%) on SQuAD v1.1, 1.2% (82.5% vs. 81.3%) on SQuAD v2.0, 0.2% (86.3% vs. 86.1%) and 0.1% (86.2%
> vs. 86.1%) on MNLI-m/mm, respectively. Similarly, removing either content-to-position or
> position-to-content leads to inferior performance in all the benchmarks." — §5.2

| variant | MNLI-m/mm | SQuAD v1.1 F1 | SQuAD v2.0 F1 | RACE |
|---|---|---|---|---|
| RoBERTa-ReImp (base, from scratch) | 84.9/85.1 | — | — | — |
| **DeBERTa (base)** | **86.3/86.2** | 92.1 | 82.5 | 71.7 |
| −EMD (absolute positions at the input instead) | 86.1/86.1 | 91.8 | 81.3 | 70.3 |
| −C2P | 85.9/85.7 | — | — | — |
| −P2C | 86.0/85.8 | — | — | — |

**The EMD effect is 0.1–1.4 points and is largest on the task with the longest inputs and the least
input-layer supervision (RACE, 1.4).** It is not a large effect, and it is not free: DeBERTa's
disentangled attention is a relative scheme with per-layer position projections.

## Caveats
- **The two contributions are entangled in the way that matters here.** EMD is ablated *inside* a
  model whose attention is already relative and disentangled. The paper never measures "learned
  absolute table at the input" vs "learned absolute table at the head" **holding the attention
  mechanism fixed** — so the 1.4 points are the value of late absolute positions *given* that
  relative positions are already carried through every layer. SCMD has no relative term, so the
  ablation does not transfer as a recommendation.
- Base models are pre-trained on 78 GB of English text (Wikipedia, BookCorpus, OPENWEBTEXT,
  STORIES) with batch size 2048. SCMD's corpus is 31.6M tokens of Lean.
- All reported metrics are **finetuned** downstream scores, not a generation metric.
- The `k = 512` maximum relative distance is larger than any SCMD field; the scheme's cost is a
  `2k × d` embedding plus two extra attention matmuls per layer (Algorithm 1), which is exactly the
  kind of per-layer cost `narang2021modifications` and `geiping2023cramming` find does not transfer.

## What it settles for SCMD

1. **The "inject absolute position at the decoding head" option is real, measured, and small.**
   It is worth **one line in §5.1 recording that the option exists and was priced at 0.1–1.4 points
   in the only bidirectional-MLM ablation of it** — not a P4 arm. SCMD's masked-diffusion decoder
   already has a natural place for it (the per-position head before the joint [vocab ; pointer]
   softmax), so the change would be cheap if it were ever wanted.
2. **The mechanism it names is a live risk in SCMD's encoder, in a stronger form.** The paper's
   conjecture is that early absolute positions "hamper the model from learning sufficient information
   of relative positions". SCMD's encoder sees **the same 80-entry table 64 times per example**, so
   the table receives 64× the gradient per example that a single-sequence encoder's does, while every
   slot is a different premise. If any argument for moving positions later applies to SCMD, it
   applies here — and it is testable for free at P4 as a diagnostic (the norm of the position
   embedding relative to the token embedding, per slot position), not as an architecture change.
3. **It is a second, independent instance of the `wang2021posbert` finding that the learned absolute
   table's value is special-casing a fixed-role position.** DeBERTa keeps absolute positions
   precisely because relative information cannot distinguish two identically-contextualised words —
   which is the same argument as `[CLS]`'s unshiftability, and the same argument that makes SCMD's
   fixed-offset randomised premise name a reason to keep the table.
