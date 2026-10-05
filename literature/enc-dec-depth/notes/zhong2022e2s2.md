# zhong2022e2s2 — E2S2: Encoding-Enhanced Sequence-to-Sequence Pretraining for Language Understanding and Generation

Qihuang Zhong, Liang Ding, Juhua Liu, Bo Du, Dacheng Tao (Wuhan University / JD Explore Academy)
IEEE TKDE 2023 (doi:10.1109/tkde.2023.3341917); arXiv:2205.14912 · *no archived PDF in `pdf/`: the arXiv **v1** PDF (30 May 2022) was fetched by hand and read as `text/zhong2022e2s2.txt`*

**Tier: T3** — the journal version is peer-reviewed (TKDE), but I read only arXiv v1. The finding this review wants, the encoder/decoder "functionality" study with layer and neuron analysis, **is not in v1**. It appears only in the later abstract stored in the KB, so for this KB's purposes it is `secondary_only` and capped at T3. What v1 does contain is a small continued-pretraining study (50k updates on BART-large) with single runs and small deltas.
**Relevance: 1** — Q1, tangential. v1 adds encoder-side objectives and does not vary encoder/decoder depth. Its only bearing is that encoder-side supervision helps NLU and GEC more than summarization.
**Read:** full text of arXiv v1. For the TKDE version, abstract only (KB metadata).

## Summary
E2S2 continues pretraining BART-large (12+12 layers, 1024 hidden) for 50k updates with two extra objectives on the encoder: an ELECTRA-style token classifier that detects shuffled or randomly replaced tokens, and a contrastive (optionally prompt-based) sentence-representation loss. The decoder keeps BART's reconstruction loss. Gains are largest on GLUE (+1.0 avg, CoLA up to +2.3) and CoNLL-2014 GEC (+1.75 F0.5). They are small on summarization (CNN/DM RL +0.27; XSum about flat to +0.3). A continued-pretraining control (BART-cont) rules out "more steps" as the cause. In v1 the encoder is never shrunk, grown or ablated by layer. The KB's (TKDE) abstract says the journal version adds an empirical study finding the encoder "takes an important but under-exploitation role than the decoder regarding the downstream performance and neuron activation". I could not read that study.

## Key points
- [V] Backbone/scale: BART-large, 24 transformer layers (12 enc + 12 dec), hidden 1024, continued pretraining of 50K updates on BART's 160GB corpus (§3.2.1).
- [V] Tasks/metrics: GLUE (NLU, using the last decoder token's state), CNN/DM and XSum summarization (ROUGE-1/2/L), CoNLL-2014 GEC (M² P/R/F0.5). Generation is **autoregressive** (§3.1, §3.2.2).
- [V] Summarization (Table 2): BART-re CNN/DM 43.88/21.09/40.64 and XSum 44.49/21.81/36.69; best E2S2 variant CNN/DM 44.18/21.32/40.91. XSum best R1 is BART-cont's 45.19 vs E2S2-denoising's 45.22, so the XSum gain over the continued-pretraining control is essentially nil (Table 2).
- [V] GEC: E2S2-denoising F0.5 58.16 vs BART-re 56.41 (+1.75), precision +2.82 (Table 2, §3.4).
- [V] The authors say the summarization gain is smaller than the GLUE gain, and attribute it to summarization being "insensitive to the noise of input sentence" (§3.4).
- [V] Dataset characterisation used by the authors: CNN/DM targets "closely related to source documents", XSum "more abstractive" (§3.1).
- [S] **Encoder vs decoder functionality study (journal version only, from the KB abstract):** the encoder "takes an important but under-exploitation role than the decoder regarding the downstream performance and neuron activation". I have not seen the method (layer removal? neuron activation?), the tasks or the numbers. Do not reuse any figure from it until the TKDE / later-arXiv text is read.
- [S] The KB abstract reports "+1.1% averaged gain on GLUE"; v1 reports 1.0% (v1 abstract and Table 1). This is a version difference, not an error.

## Verified quotes
> "We show that E2S2 can consistently boost the performance, including 1.0% averaged gain on GLUE benchmark and 1.75% F0.5 score improvement on CoNLL2014 dataset"

> "we initialize our E2S2-BART model with the corresponding pretrained BART model of the same size and continue pretrain the model for 50K updates."

> "with 24 transformer layers, a hidden size of 1024, a maximum sequence length of 2048 and a learning rate of 1.5e-6"

> "Notably, the target summaries are closely related to source documents in CNN/DM, while the target summaries in XSum are more abstractive."

> "43.88 21.09 40.64 44.49 21.81 36.69 60.74 43.89 56.41 43.90 21.00 40.63 45.19 21.80 36.63 60.64 42.66 55.93"

> "44.12 21.23 40.84 45.22 21.85 36.91 63.56 43.41 58.16 44.11 21.23 40.87 44.87 21.84 36.88 63.51 43.39 58.12 44.18 21.32 40.91 44.96 21.96 36.95 64.09 41.14 57.66"

> "Notably, the improvement of our E2S2 on abstractive summarization tasks is slightly smaller than that on GLUE benchmark."

> "the text summarization tasks are insensitive to the noise of input sentence and more independent on the syntactic and semantic knowledge of pretrained models"

> "with the denoising self-supervision, our E2S2 method achieves the performance improvement 2.82% and 1.75% in terms of precision and F0.5 score, respectively."

> "we input the source sentence, i.e. long document for summarization or grammatical-error sentence for GEC, into the encoder and generate the corresponding outputs on the decoder side auto-regressively"

## Methods and evidence
- Data / setting: continued pretraining of BART-large on BookCorpus, Wiki, Stories, OpenWebText and CC-News (160GB), 50k updates; fine-tuning per task.
- Baselines: BART-re (reproduced), BART-cont (same extra steps without E2S2 objectives); BERT/UniLM/SpanBERT etc. for GLUE context.
- Evaluation: GLUE test server, single runs, no variance; small deltas (GLUE +0.4 to +1.0, CNN RL +0.2–0.3).
- Artifacts: v1 says code "will be released upon acceptance".

## Limitations and caveats
- No depth or split manipulation in v1. The specific focus question (encoder vs decoder layer removal) cannot be answered from the text read.
- Single runs and sub-point deltas, with no significance testing. XSum shows no gain over the continued-pretraining control.
- The journal-version abstract claims more than v1 shows (the functionality study). That is not a defect of either version, but it means this note's relevant claim is `[S]`.

## Contradictions and tensions
- None with numbers in the KB. Directionally, the journal abstract's "encoder under-exploited relative to decoder" fits [[shleifer2020pre]] and [[gandhi2023distil]] (encoder layers are the costly ones to remove) and [[elfeki2025return]] (2/3-encoder split). This is unverified until the study is read.

## Open questions
- What exactly does the TKDE functionality study remove (encoder vs decoder layers? at fine-tuning or pretraining?), on which tasks, and with what deltas? Does it separate NLU tasks (classification read off the decoder) from generation?

## Leads for next round
- fetch: the TKDE version (doi:10.1109/tkde.2023.3341917) or the latest arXiv version of 2205.14912 (v2+), which should contain the encoder/decoder functionality analysis. Re-read and upgrade this note.
- cited: Liu et al. 2021b, "Understanding and improving encoder layer fusion in sequence-to-sequence learning" (Ding, Chao, Tu; ICLR 2021). Relevant to which encoder layers the decoder actually uses.
- cited: Krishna et al. 2021 (pretraining with nonsense words is comparable on summarization). Relevant to how much the summarization encoder actually needs.
- author: Liang Ding, Qihuang Zhong (several follow-ups on seq2seq PLM internals).
