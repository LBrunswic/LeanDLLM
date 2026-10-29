# li2023openba — OpenBA: An Open-sourced 15B Bilingual Asymmetric seq2seq Model Pre-trained from Scratch

Juntao Li, Zecheng Tang, Yuyang Ding, Pinzheng Wang, Pei Guo, Wangjie You, Dan Qiao, Wenliang Chen, Guohong Fu, Qiaoming Zhu, Guodong Zhou, Min Zhang (Soochow University)
arXiv 2023 (technical report; DOI 10.1007/s11432-023-4128-3 is a Science China Information Sciences record, version not read) · arXiv:2309.10706 · `pdf/li2023openba.pdf`

**Tier: T3** — a technical report with code and checkpoints released. The one split ablation it contains is small and figure-only: unspecified model size, 15k steps, batch 128, loss/accuracy curves with no numbers, one seed. The headline benchmarks evaluate the final 12/36 model against other LLMs, not against a balanced split. The journal DOI is noted, but the arXiv text is what was read.
**Relevance: 2** — Q1 (a from-scratch split ablation, 18/6 vs 12/12 vs 6/18, on generation-flavoured vs infilling-flavoured objectives). It is weak evidence and adds no reasoning, code or diffusion data.
**Read:** full text, focusing on §1, §3.2 (architecture, Table 1), §4 (evaluation), §5.1 (architecture selection, Fig. 5), §6.2 (code), §7.

## Summary
OpenBA is a 14.6B encoder-decoder trained from scratch on 380B tokens (English, Chinese, 5% code). It is trained in three stages: UL2 pre-training, length adaptation and bilingual Flan. It deliberately uses a **shallow-encoder / deep-decoder** split, 12 encoder and 36 decoder layers at d_model 4096. Two motivations are given:
- a deeper decoder helped UL2's S-Denoising (prefix-LM continuation) task in a small pilot;
- dialogue history could be held in the decoder for KV caching.

The pilot (§5.1) trains 18/6, 12/12 and 6/18 layer models at matched parameters for 15k steps on R-, S- and X-Denoising. Only S-Denoising favours the deep decoder, and the authors concede it "doesn't outperform the balanced setup across all three tasks". The downstream evaluation (SuperGLUE, BELEBELE, MMLU, CMMLU, C-Eval, BBH, five NLG tasks) compares OpenBA with other LLMs. It never compares OpenBA with a different split, so the downstream results say nothing about the split.

## Key points
- [V] **Final architecture:** 12 encoder layers, 36 decoder layers, 40 heads, d_model 4,096, d_ff 16,384, 14.6B parameters (Table 1, §3.2).
- [V] **Stated rationale:** "shallow-encoder deep-decoder to enhance the generation capability", motivated by the paper's own §5.1 study. AlexaTM's deep-encoder/shallow-decoder is cited as the contrasting design (§1).
- [V] **Background claim, cited not shown:** "existing works indicate that an encoder-decoder model with more encoder layers can achieve powerful performance (Soltan et al., 2022)". AlexaTM ([[soltan2022alexatm]]) contains no split ablation, so this citation carries no split evidence (§3.2).
- [V] **The ablation (it exists):** three configurations at matched parameter count, EncoderLayer/DecoderLayer = 18/6, 6/18, 12/12. UL2 objective, batch 128, sequence 570/380, evaluated after 15k steps (§5.1).
- [P] Model width and parameter count for the ablation are not stated (§5.1).
- [P] The text labels configuration (1) "shallow encoder with a deep decoder" but then gives (1) EncoderLayer=18, DecoderLayer=6. The enumeration is internally inconsistent; the figure legends (6/18, 12/12, 18/6) are the reliable labels (§5.1).
- [V] **Metrics:** validation loss and next-token accuracy on held-out R-, S-, X-Denoising and their mix, chosen as "convenient metrics". No downstream task is evaluated per split (§5.1, eq. 3).
- [V] **Result:** "a deeper decoder setup is particularly effective for the S-Denoising task, which reflects the model’s language modeling ability". The 6/18 model is better on S-Denoising but "doesn’t outperform the balanced setup across all three tasks" (§5.1, Fig. 5).
- [P] Results appear only as curves (Fig. 5); the text gives no numeric gaps. Which configuration wins R- and X-Denoising (span infilling) is not stated in prose. From the concession, the deep decoder does not win all three, so balanced is at least competitive on the infilling objectives (§5.1).
- [P] **Task reading (mine).** S-Denoising is prefix-to-continuation, i.e. autoregressive generation of a long target (Table 3: one span, 25% corruption). R/X-Denoising are span infilling. The only objective that favoured the deep decoder is the autoregressive-continuation one.
- [V] **Second motivation is systems, not quality:** dialogue history can go into the decoder for KV caching, which "imposes a greater demand on the decoder’s capabilities" (§5.1).
- [P] **Downstream results do not isolate the split.** No balanced or encoder-heavy 15B was trained (§4).
  - The headline comparisons in the abstract are model-vs-model: better than LLaMA-70B on BELEBELE, BLOOM-176B on MMLU, GLM-130B on C-Eval (hard).
  - On reasoning, BBH (zero-shot) is 34.1, level with BatGPT-15B and below LLaMA-13B's 37.1 (Table 13; table text interleaved, not quoted).
  - Code: OpenBA-Code is fine-tuned on Evol-Instruct Python, and only qualitative examples are shown (§6.2).
- [V] **Tokenizer side note:** the original tokenizer "would ignore consecutive spaces, thereby erasing the indentation information within the code". It was patched with tab, newline and multi-space tokens (§6.2). This is the same class of defect as SCMD's GAP-TOK-001.

## Verified quotes
> "we utilize another asymmetric model structure, i.e., shallow-encoder deep-decoder to enhance the generation capability, which is motivated by our empirical study in Sec. 5.1."

> "Unlike the vanilla Flan-T5 (Chung et al., 2022) of a balanced encoder-decoder structure and the asymmetric deep-encoder shallow-decoder in AlexaTM (Soltan et al., 2022)"

> "existing works indicate that an encoder-decoder model with more encoder layers can achieve powerful performance (Soltan et al., 2022)"

> "12 36 40 4,096 16,384 14.6∗"

> "a deeper decoder setup is particularly effective for the S-Denoising task, which reflects the model’s language modeling ability."

> "Specifically, we set the batch size as 128 and the sequence length as 570/380. We validate the model performance after 15k training steps."

> "To maintain consistent parameter counts across different configurations, we adopt these layer structures: (1) EncoderLayer=18, DecoderLayer=6, (2) EncoderLayer=6, DecoderLayer=18, and (3) EncoderLayer=DecoderLayer=12."

> "Model Configuration We mainly explore three model structures: (1) a shallow encoder with a deep decoder, (2) a deep encoder with a shallow decoder, and (3) the encoder and decoder with equal depth."

> "we choose Loss and Acc. as convenient metrics."

> "As a measurement of the model’s generation ability, the S-Denoising task is generally more challenging to learn."

> "The model with a shallow encoder and deep decoder configuration performs better on the S-denoising task (from Fig. 5(b) and 5(f)), though it doesn’t outperform the balanced setup across all three tasks (from Fig. 5(b) and 5(f))."

> "we can place the dialogue history into the decoder. This shift imposes a greater demand on the decoder’s capabilities."

> "The original tokenizer of OpenBA would ignore consecutive spaces, thereby erasing the indentation information within the code."

> "also achieve very competitive performance with only 380B tokens"

## Methods and evidence
- Data / setting: 380B tokens (190B English from the Pile, 190B Chinese, 20B code). UL2 mixture (R/S/X-Denoising), then length adaptation, then BiFlan instruction tuning.
- Baselines: for the split, the 18/6 and 12/12 pilots only. For the model, other public LLMs (LLaMA, BLOOM, GLM, ChatGLM, Baichuan, BatGPT, MOSS).
- Evaluation: the split pilot uses validation loss/accuracy curves at ≤15k steps, one run each, no numbers in text. Downstream uses zero/few-shot benchmarks, held-in/held-out distinguished.
- Artifacts: code and checkpoints released (github.com/OpenNLG/openBA, huggingface.co/openBA).

## Limitations and caveats
- The split ablation is very short (15k steps at batch 128), its size is unstated, and it is reported only as curves on pre-training objectives. It is not a downstream comparison.
- The final model's 1:3 ratio (12/36) was never tested. The pilot tested 1:3 at 6/18 against 3:1 and 1:1.
- The intro presents the deep decoder as "motivated by our empirical study", but the study's own conclusion is that it wins one of three objectives and does not beat balanced overall. **The claim exceeds the evidence** (`factor.claims_exceed_evidence=true`).
- The configuration enumeration in §5.1 is internally inconsistent (label (1) = shallow encoder, numbers (1) = 18/6).
- No task-level split result on understanding vs generation, reasoning, code or math exists in the paper. Every downstream number confounds the split with data, scale and recipe.

## Contradictions and tensions
- **Extends round-1's "design convention, not evidence" finding** for shallow-encoder/deep-decoder ([[li2022competition]], [[wang2023codet5]]). OpenBA is a third production model with that split, and the only one with an ablation. The ablation supports the deep decoder only for long autoregressive continuation (S-Denoising), not for span infilling.
- **Partly consistent with [[zhang2025encoder]]** (decoder capacity bounds generation and reasoning): the deep decoder helps the generation objective. But OpenBA has no reasoning ablation, so it cannot corroborate the BBH/MATH finding.
- **Tension with [[xue2021byt5]]** (36/12 beat 24/24 and 12/36 on XSum generation too). OpenBA's pilot favours the deep decoder on continuation. The settings differ: subword vs byte input, LM-continuation loss vs fine-tuned XSum BLEU, 15k-step pilot vs a full pre-train. The difference is consistent with round 1's reading that ByT5's encoder preference is tied to byte input.
- **Relevance to SCMD's masked-diffusion decoder (mine):** the objective closest to masked diffusion is span infilling (R/X-Denoising), and there OpenBA did *not* report a deep-decoder win. This does not support "deep decoder" for an infilling generator. Read together with [[lib:kasai2021deepshallow]] (iterative/NAR decoders need depth), the evidence is mixed, not contradictory: Kasai's comparison is decoder depth for NAR translation quality, OpenBA's is a pre-training loss.
- Cites [[soltan2022alexatm]] for "more encoder layers → powerful performance", but AlexaTM has no ablation. That is a citation chain with no evidence at the end.

## Open questions
- What were the R- and X-Denoising orderings in Fig. 5? Only the PDF figure carries them; a pixel reading could settle whether balanced or encoder-heavy won infilling.
- Model size of the §5.1 pilots.

## Leads for next round
- term: "S-Denoising vs R/X-Denoising" as a generation-vs-infilling probe of the split; "UL2 mixture-of-denoisers"
- cited: Tay et al. 2022, *UL2: Unifying Language Learning Paradigms*. The R/S/X objectives; check whether UL2 itself ablates the encoder/decoder split.
- cited: Soltan et al. 2022 (AlexaTM, read: [[soltan2022alexatm]]).
- author: Juntao Li / Zecheng Tang (Soochow). Possible follow-up OpenBA-V2 or a pruning paper with depth analysis.
