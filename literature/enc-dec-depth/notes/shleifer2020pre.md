# shleifer2020pre — Pre-trained Summarization Distillation

Sam Shleifer, Alexander M. Rush (Hugging Face / Cornell)
arXiv preprint 2020 · arXiv:2010.13002 · *no archived PDF in `pdf/`: the arXiv **v1** PDF (24 Oct 2020) was fetched by hand and read as `text/shleifer2020pre.txt`*

**Tier: T3** — unreviewed preprint, but concrete and reproducible. All checkpoints (the DistilBART family) and code ship in HF transformers and are widely used as baselines. Rows in the layer comparison are trained with *different* distillation methods (Table 6 caption), the CNN/XSUM effort was deliberately unequal (Table 4), and every number is a single run.
**Relevance: 3** — Q1, directly: per-task (CNN/DM vs XSUM) effect of removing decoder layers versus encoder layers from a 12-12 BART, with parameter counts and latency given.
**Read:** full text of arXiv v1. The KB's stored abstract is from a later version: it says SFT beats KD/PL on CNN and under-performs PL on XSUM. The v1 abstract makes no such claim, but the v1 body (§1, §5) says the same thing.

## Summary
The paper compares three ways to compress fine-tuned BART (12-12, 406M) and Pegasus (16-16, 569M) for summarization. *Shrink and fine-tune* (SFT) copies maximally spaced layers and re-fine-tunes. *Pseudo-labelling* (PL) trains on teacher beam outputs. *KD* matches logits and hidden states. The compression is almost entirely **decoder-side**: the full encoder is copied and frozen, and the decoder is cut to 6, 3 or 1 layers. A few encoder-cut students (6-6, 9-6) are reported for BART on XSUM and CNN. On CNN/DM (extractive-leaning) plain SFT is enough. On XSUM (more abstractive) SFT falls short, and recovering teacher quality needs KD (BART) or pseudo-labels (Pegasus). The authors' rationale for the decoder-side cut is latency: a decoder layer costs about twice an encoder layer at inference, more under beam search. Near-matched parameters, a deep-encoder/shallow-decoder 12-3 student beats a balanced 6-6 student on both datasets.

## Key points
- [V] Task/metric: abstractive summarization on CNN/DailyMail and XSUM, ROUGE-2 (ROUGE-L also reported), beam search; EN-RO translation (BLEU) as a comparison. Decoding is **autoregressive** (§3, §4).
- [V] Scale and layers: BART-large is 12 enc + 12 dec layers, 406M; an encoder layer is 12.6M params and a decoder layer adds 4M cross-attention. Pegasus is 16-16, 569M (§1).
- [V] Configurations compared (Enc-Dec, BART teacher): XSUM 12-1 (222M), 12-3 (255M), 6-6 (230M), 9-6 (268M), 12-6 (306M) vs 12-12 (406M). CNN 12-3, 6-6, 12-6. Pegasus 16-4 (369M), 16-8 (435M) vs 16-16 (Tables 6, 7).
- [V] XSUM ROUGE-2 (Table 6): 12-1 17.98, 12-3 22.40, 6-6 21.17, 9-6 22.08, 12-6 22.32, teacher 22.29. Pegasus 16-4 23.18, 16-8 23.25, teacher 24.46.
- [V] CNN ROUGE-2 (Table 7, all SFT): 12-3 20.57, 6-6 20.17, 12-6 21.19, teacher 21.08. Pegasus 16-4 21.29 vs teacher 21.37.
- [P] **Encoder removal costs about the same on both datasets.** 12-6 → 6-6 is −1.15 R2 on XSUM (both KD) and −1.02 on CNN (both SFT) (Tables 6, 7).
- [P] **Near-matched parameters, deep-enc/shallow-dec beats balanced on both datasets.** 12-3 (255M) beats 6-6 (230M) on CNN by 0.40 R2 (both SFT) and on XSUM by 1.23 (but with different training methods, below), and 12-3 is faster (Tables 6, 7).
- [P] **Decoder removal 12-6 → 12-3.** On CNN it costs −0.62 R2 (both SFT). On XSUM the 12-3 figure (22.40) is *higher* than 12-6 (22.32), but the 12-3 row was trained on Pegasus pseudo-labels and 12-6 with KD. The XSUM decoder comparison is therefore **confounded by training method** (Table 6 caption, §5).
- [P] **Decoder collapse at 1 layer on XSUM.** 12-1 (SFT) is −4.31 R2 below the teacher. No CNN 12-1 is reported, so the "abstractive task needs decoder depth" thesis cannot be checked at the extreme (Table 6).
- [V] **Same 12-3 split, plain fine-tuning on original data, 2 epochs (Table 10 "Orig" column).** XSUM −1.2 R2 vs teacher, CNN −1.4. On this like-for-like row the decoder-light student loses *slightly more on CNN than XSUM*. That runs against the review's thesis (Table 10).
- [V] Where the tasks differ is the **training signal needed** to recover the loss, not the size of the loss. SFT is enough on CNN, while XSUM needs KD or pseudo-labels: SFT 12-3 XSUM 21.08 vs KD 21.63 vs teacher 22.29 (Table 5, §1, §5).
- [V] Dataset character, as the authors describe it: CNN summaries "tend to be similar to text from the beginning of the document"; XSUM summaries are "shorter and more abstractive" (§4). Average target length is 56 words (CNN) vs 21 (XSUM) (Table 3).
- [V] Stated reason for cutting the decoder: a linear regression over 12,000 random BART configs says a decoder layer adds 8% inference time and an encoder layer 4%. Width and FFN size had no effect on run time, and beam search makes the gap worse (§6.4). A second rationale is the residual-stream hypothesis that removing whole layers is cheap (§1).
- [V] Full-size encoders are **frozen** during student training. Students with a smaller encoder (6-6, 9-6) are not frozen. Encoder-cut and decoder-cut students therefore differ in what is trained (§4, Table 6 caption).
- [V] Initialisation matters: copying maximally spaced decoder layers (0, 6, 11) gives the lowest XSUM dev loss (2.14) among the alternatives (2.17–2.26) (Table 8).

## Verified quotes
> "BART consists of a pre-trained Seq2Seq transformer where both encoder and decoder are 12 layer transformers. Each encoder layer uses self attention, and has 12.6 million parameters. Decoder layers have an extra 4 million cross attention parameters."

> "Pegasus uses 16 encoder layers and 16 decoder layers. Each layer is identical to a BART layer in parameter sizes. Pegasus, therefore, uses 569 million parameters whereas BART uses 406 million."

> "Since transformer layers are stacked using residual connections, we hypothesize that fully removing layers has a minimal impact on summarization performance."

> "On the CNN dataset, SFT is a strong baseline. For both BART and Pegasus, SFT produces distilled models that are 75% faster than their teacher with minimal loss in performance. On the more abstractive XSUM task, more expensive distillation methods generate significant improvements over SFT."

> "The CNN summaries are roughly 3 sentences long, and tend to be similar to text from the beginning of the document. The XSUM summaries are the first sentence of a BBC news article, which is then removed from the article, so are both shorter and more abstractive than CNN summaries."

> "CNN XSUM 262,567 204,017 756 358 56 21"

> "12-1 12-3 6-6 9-6 12-6 Baseline (12-12) 222 255 230 268 306 406 743 905 1179 1184 1221 1743 2.35 1.93 1.48 1.47 1.43 1.00 17.98 22.40 21.17 22.08 22.32 22.29"

> "16-4 16-8 Baseline (16-16) 369 435 570 2038 2515 4890 2.40 1.94 23.18 23.25 24.46"

> "dBART-12-3 and dPegasus-16-4 are trained on Pegasus pseudo-labels. dBART-12-6, dBART-6-6, and dBART-9-6 are trained with KD. dPegasus-16-8 and dBART-12-1 are trained with SFT. For the BART experiments where the encoder is smaller than 12 layers, we do not freeze it during training."

> "12-3 6-6 12-6 Baseline (12-12) 255 230 306 406 1483 1684 1709 2461 1.66 1.46 1.44 1.00 20.57 20.17 21.19 21.08"

> "Table 7: Best CNN/Daily Mail Results: All distilled models are trained with SFT."

> "BART † Pegasus BART Pegasus 12-3 16-4 12-6 16-4 XSUM XSUM CNN CNN 22.29 24.56 21.06 21.37 21.08 22.64 21.21 21.29 2.5 13 2 31 21.63 21.92 20.95"

> "BART Pegasus BART 12-3 16-4 12-3 XSUM XSUM CNN 22.3 24.5 21.1 -1.2 -1.9 -1.4"

> "All students are initialized by copying maximally spaced layers from the teacher and trained for 2 epochs."

> "On XSUM, both the 12-3 and 12-6 sized BART students outperform the teacher model at 93% and 43% speedups, whereas the PEGASUS student falls more than a full ROUGE-2 point below the teacher model."

> "The results suggest that adding a decoder layer would slow down inference by 8%, while adding an encoder layer would slow down inference by only 4%. We also observed that changing width or feed forward dimensions had no impact on run time"

> "This difference is exacerbated during beam search, where the decoder is run beam size times per example."

> "In experiments with a full sized (completely copied) encoder, we freeze its parameters during training."

> "0,6,11 9,10,11 0,1,2 5,6,7 0,0,0 3 Random 0,6,11 0,6,11 XSUM XSUM XSUM XSUM XSUM PT CNN 2.14 2.18 2.20 2.19 2.24 2.26 2.17 2.18"

## Methods and evidence
- Data / setting: CNN/DM (262,567 train, 756 source words, 56 target words) and XSUM (204,017, 358, 21); EN-RO for comparison. Teachers are BART-large and Pegasus-large fine-tuned per dataset. Students are initialised from the *fine-tuned* teacher, so this is compression of a trained model, not training from scratch at a chosen split.
- Baselines: teacher; BertAbs 6-6 (110M) as an external reference.
- Evaluation: ROUGE-1/2/L on test, single runs, no variance reported. Latency is measured on 1 GPU, batch 32, fp16 for BART.
- Artifacts: code and all checkpoints in HF transformers (dBART / distilbart-*).

## Limitations and caveats
- The main layer table (Table 6) mixes training methods across rows (PL from Pegasus, KD, SFT), so its encoder-vs-decoder contrasts on XSUM are not controlled. Only CNN (Table 7, all SFT) and Table 10 (all "Orig" SFT, 2 epochs) are like-for-like.
- Full encoders are frozen and smaller encoders are trained, which confounds encoder-cut vs decoder-cut comparisons.
- No 12-1 on CNN and no 6-3 or 3-12 style splits. Decoder-heavy splits are never tested; the design space is truncation of a balanced pretrained model only.
- Effort was unequal by design (Table 4: far fewer CNN and Pegasus experiments). XSUM results got more tuning.
- Not parameter-matched except incidentally (12-3 at 255M vs 6-6 at 230M).
- Abstract vs tables: the v1 abstract makes no numeric claim. The later-version abstract stored in the KB ("SFT outperforms … on CNN … under-performs pseudo-labeling on XSUM") matches Table 5. No `claims_exceed_evidence`.

## Contradictions and tensions
- [[zhang2025encoder]] motivates a big-encoder/small-decoder pair with summarization ("doesn't need to generate any new information") but measures no summarization. This paper is the summarization evidence for that intuition. At near-matched size a deep-encoder/shallow-decoder BART beats the balanced one on both CNN and XSUM, and decoder cuts to 3 layers cost about 0.5–1.4 R2 depending on the training recipe.
- With [[gandhi2023distil]]: the same group and SFT recipe applied to ASR. Both find the encoder is the part you must not cut.
- Partial tension with the review thesis (decoder-light loses more on abstractive outputs): Table 10's like-for-like 12-3 losses are −1.2 (XSUM) vs −1.4 (CNN). The XSUM penalty shows up only as a need for richer training signal (KD or PL) and as the 1-layer collapse (−4.31), which has no CNN counterpart.
- [[li2022competition]] and [[wang2023codet5]] (code) go the opposite way: shallow encoder, deep decoder. Their outputs are composed programs, not summaries of the input.

## Open questions
- Does 12-1 also collapse on CNN? If not, decoder depth would matter task-dependently only at the extreme.
- Same split, same method (KD) on both datasets: does XSUM lose more from the 12-6 → 12-3 cut than CNN?
- Would a 6-6 trained from scratch (not truncated from 12-12) show the same encoder sensitivity?

## Leads for next round
- term: "shrink and fine-tune", "deep encoder shallow decoder", "layer dropping", "decoder layer pruning seq2seq summarization".
- cited: Kasai et al. 2020, "Deep encoder, shallow decoder: Reevaluating the speed-quality tradeoff in machine translation" (cited in footnote 11 for the same latency finding in MT). This is the core MT reference for Q1 and must be in the KB.
- cited: Fan et al. 2019, "Reducing transformer depth on demand with structured dropout" (LayerDrop).
- cited: Kim & Rush 2016, sequence-level KD.
- author: Alexander M. Rush (also on [[gandhi2023distil]]), Sam Shleifer.
- follow-up: Li et al. 2022 (cited by Distil-Whisper as confirming SFT for seq2seq summarisation) — identify and check for encoder/decoder splits.
