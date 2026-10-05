# gandhi2023distil — Distil-Whisper: Robust Knowledge Distillation via Large-Scale Pseudo Labelling

Sanchit Gandhi, Patrick von Platen, Alexander M. Rush (Hugging Face)
arXiv preprint 2023 (v1, 1 Nov 2023) · arXiv:2311.00430 · `pdf/gandhi2023distil.pdf`

**Tier: T3** — unreviewed preprint. Code, data recipe and models are released and very widely deployed (distil-whisper checkpoints). The evaluation is broad: 11 ID and 4 OOD short-form test sets, 4 long-form sets, and noise robustness. The encoder-vs-decoder ablation (Table 12) is one short run per arm (10k steps), with no variance.
**Relevance: 2** — Q1: a 32-layer encoder over a 2-layer decoder for ASR, with a decoder sweep (16/8/4/2) and one encoder cut (32 → 16). ASR is a near-monotone transcription task, the extreme "copy, don't compose" end of the review's axis.
**Read:** full text, including the appendices (§3–§9, Tables 3, 5, 6, 12, 20).

## Summary
Whisper large-v2 (32 enc + 32 dec layers, 1.55B) is distilled by copying and freezing the whole encoder and keeping only 2 decoder layers (the teacher's first and last). The student is trained on 21,170 h of WER-filtered pseudo-labels with a KL + PL objective. The resulting distil-large-v2 (756M) is 5.8× faster and within about 1 WER point on OOD short-form audio, and slightly better on long-form because it hallucinates less. A model-size study (Table 12, 2-epoch runs) finds that decoder depth can drop 32 → 16 at +0.1 OOD WER and 32 → 2 at +2.1. Halving the *encoder* (32 → 16, with the 2-layer decoder kept) costs a further +3.1 OOD WER for only 19% fewer parameters. The authors conclude that a deep encoder is "paramount". The decoder is autoregressive throughout, and the shared encoder makes the student a natural speculative-decoding assistant.

## Key points
- [V] Task/metric: English speech recognition, WER on 11 ID and 4 OOD short-form test sets plus 4 OOD long-form sets. Decoder is **autoregressive** (§3, §7.3, §7.4).
- [V] Teacher: Whisper large-v2, 32 layers each side, width 1280, 1550M params. Whisper's encoder and decoder always have equal depth and width (Tables 1, 3, §3).
- [V] Student configuration: distil-large-v2 has a 32-layer encoder and a 2-layer decoder, 756M params; distil-medium.en has 24 and 2, 394M. The encoder is copied and **frozen**, and decoder layers are initialised from the teacher's first and last (§7.2, Table 3, Fig. 1).
- [V] Headline: distil-large-v2 short-form OOD average WER 10.1 vs large-v2 9.1, relative latency 5.8. Long-form 11.6 vs 11.7 (Table 5, §8.1).
- [V] **Decoder sweep, full 32-layer encoder, 2-epoch runs (Table 12).** Params 1124/914/809/756M, rel. latency 1.9/3.0/4.3/5.8. The column the prose calls OOD WER reads 5.4/6.0/6.5/7.4 against the teacher's 5.3: +0.1 at 16 layers, rising to +2.1 at 2 layers (§9.3).
- [V] **Encoder cut (Table 12).** 16-enc/2-dec is 441M at latency 8.6, OOD WER 10.5: +3.1 over the 32/2 model's 7.4 for 19% fewer parameters. The other WER column goes 12.6 → 16.0 (§9.3).
- [P] Per parameter removed, the encoder is far more costly. Dropping 30 decoder layers (−787M) costs +2.1 OOD WER; dropping 16 encoder layers (−315M) costs +3.1 (Table 12, my arithmetic). Not matched: the 16-layer encoder is a re-trained student, while the 32-layer one is the frozen teacher encoder.
- [V] Stated reason for the split: latency, with the decoder run once per token, plus speculative decoding. Because the encoder is shared, only the 2 decoder layers need loading as an assistant, which gives a 2× speed-up at an 8% parameter increase (§1, §8.5).
- [V] The pretrained teacher uses its decoder depth. Early exit on medium.en (24 dec layers) that skips about 3 decoder layers raises LibriSpeech WER 2.3% → 3.4% for only a 1.1× speed-up (App. D.1, Table 20). Decoder depth can be distilled away, but cannot simply be truncated at inference.
- [V] Robustness to noise is attributed to the shared, frozen encoder: "they show similar robustness to noise" (§8.3).
- [V] Long-form: the distilled model's insertion error rate is 1.2 points lower than Whisper's, but its substitution error rate is 1.4 points higher. A 2-layer decoder hallucinates less and substitutes more (§8.4).
- [V] Data scaling: OOD WER stops improving beyond about 13,933 h of pseudo-labels (§9.2).

## Verified quotes
> "The distilled model is 5.8 times faster with 51% fewer parameters, while performing to within 1% WER on outof-distribution test data in a zero-shot transfer setting."

> "For all model sizes, the encoder and decoder have the same width, heads and number of layers in the transformer blocks."

> "The decoder auto-regressively predicts a probability distribution for the next token"

> "The student’s decoder consists of only two decoder layers, which are initialised from the first and last decoder layer of the teacher (shown in red). All other decoder layers of the teacher are discarded."

> "We initialise the student models by copying the entire encoder from the teacher and freeze it during training."

> "24 32 2 2 1024 1280 16 20 394 756"

> "39 74 244 769 1550 6.1 4.9 2.6 1.4 1.0 18.9 14.3 10.8 9.5 9.1 5.4 4.3 2.2 1.3 1.0 18.9 15.7 14.7 12.3 11.7"

> "394 756 6.8 5.8 11.1 10.1 8.5 5.8 12.4 11.6"

> "the distil-large-v2 model achieves the lowest overall average WER of 10.1%. It is one percentage point higher than the large-v2 baseline, with 5.8 times faster inference speed and fewer than half the parameters."

> "The 16layer decoder model largely retains the WER performance of the 32-layer teacher model, performing to within 0.1% OOD WER with a 1.9 times improvement in latency."

> "The maximum increase is 2.1% for the 2-layer decoder model, however this configuration is 5.8 times faster than the teacher model."

> "When the encoder is reduced to 16-layers, the parameter count decreases by an additional 19%. However, the OOD WER performance degrades by 3.1% absolute. This suggests that having a deep encoder is paramount for maintaining strong WER performance of distilled Seq2Seq ASR models."

> "The following rows correspond to the distilled models, which are trained for 10,000 optimisation steps (or two epochs)."

> "32 32 1543 1.0 12.8 5.3 11.1 32 32 32 32 16 8 4 2 1124 914 809 756 1.9 3.0 4.3 5.8 11.3 11.6 12.0 12.6 5.4 6.0 6.5 7.4 9.9 10.3 10.8 11.4 16 2 441 8.6 16.0 10.5 14.7"

> "Therefore, when running SD, the encoder can be shared between the main and assistant models, and only the distilled decoder layers have to be loaded in addition to the main model."

> "Setting the threshold to 0.9750 results in an average of 3 skipped decoder layers, yielding an inference speed-up of 1.1 times. However, it also causes an increase in WER from 2.3% to 3.4%"

> "Since we copy the full encoder and freeze it during training, the student and teacher models share the same encoder. Thus, they show similar robustness to noise"

> "However, the substitution error rate (SER) is 1.4% higher for distil-large-v2, indicating that the distilled models are subject to more substitution errors."

## Methods and evidence
- Data / setting: 21,170 h across 9 public ASR corpora, pseudo-labelled by large-v2 with greedy decoding and filtered by a WER threshold. 80k steps at batch 256 (8 epochs) for the released models. Table 12 arms get 10k steps (2 epochs).
- Baselines: all Whisper sizes (tiny.en … large-v2), wav2vec 2.0 large (CTC), plus LibriSpeech-trained models for noise robustness.
- Evaluation: WER on held-out ID and zero-shot OOD sets; effective robustness against GigaSpeech; 5-gram duplication and IER for hallucination. Single runs, no variance.
- Artifacts: code, models and training-data collections released on the HF Hub and github.com/huggingface/distil-whisper.

## Limitations and caveats
- Table 12's column labels are hard to read in the extracted text. I mapped "OOD WER" to the column reading 5.3 → 5.4 … 7.4 → 10.5 because that is the only column consistent with the prose deltas (+0.1, +2.1, +3.1). On that mapping the teacher's OOD WER (5.3) is lower than its ID WER (12.8), which is odd. Check against the PDF before reusing absolute values. The deltas are prose-verified.
- The encoder comparison is n = 1 (32 vs 16 layers, each with a 2-layer decoder) and is confounded: frozen teacher encoder vs a re-trained, truncated one, after only 2 epochs.
- Never parameter- or compute-matched. Decoder-heavy splits (e.g. 16-enc/16-dec at about the same params as 32/2) are never tested.
- The abstract says "51% fewer parameters" and the conclusion says "49% smaller" (756 vs 1550M is 48.8% of the teacher, i.e. 51% fewer). This is a wording slip, not a number in conflict. The abstract's "within 1% WER" means percentage points (10.1 vs 9.1) and matches Table 5. Per-dataset gaps are larger (FLEURS 4.2 → 6.3, +48.2% relative; Table 6). No `claims_exceed_evidence`.
- ASR output is a near-deterministic function of the input (transcription). It shows what a decoder-light model can do when little must be composed. It does not generalise to generative tasks.

## Contradictions and tensions
- Agrees with [[shleifer2020pre]] (same SFT recipe, same senior author): cutting decoder layers is cheap, cutting encoder layers is expensive.
- Consistent with [[zhang2025encoder]]'s motivation for a big-encoder/small-decoder pair, and with that paper's finding that encoder capacity buys comprehension-style gains.
- Opposite design to [[li2022competition]] and [[wang2023codet5]] (code: shallow encoder, deep decoder). This fits the review's thesis: the split follows how much of the output must be composed rather than transcribed.

## Open questions
- At matched parameters, does 16-enc/16-dec beat 32-enc/2-dec for ASR, or is the encoder advantage partly an artefact of freezing a pretrained encoder?
- Does the 2-layer decoder's substitution-error increase concentrate on rare words or names, where the decoder's LM role matters most?

## Leads for next round
- term: "speculative decoding assistant shared encoder", "decoder layer pruning ASR", "early exit seq2seq ASR (CALM)".
- cited: Kasai et al. 2020 (deep encoder, shallow decoder, MT); Shleifer & Rush 2020 ([[shleifer2020pre]]); Li et al. 2022 (cited as confirming SFT for seq2seq summarisation).
- cited: Shao et al. 2023 (Whisper KD + QAT); Pang et al. 2018 (distilling LAS).
- related: Whisper-turbo (large-v3-turbo, 4 decoder layers), an OpenAI follow-up with the same design; check for a published ablation.
- author: Sanchit Gandhi, Alexander M. Rush.
