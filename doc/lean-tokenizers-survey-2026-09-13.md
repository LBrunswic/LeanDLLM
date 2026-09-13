# Tokenizers for Lean / formal theorem proving — a verified survey

Written 2026-09-13 on `node1`, for the LeanDLLM tokenizer benchmark. Nothing in the repo was edited.
Working files (downloaded `tokenizer.json`s, arXiv PDFs + `pdftotext` dumps) were in `/tmp/ltok/` on node1 and are NOT archived; the tokenizers this benchmark uses are re-fetched and sha-pinned in `tools/measure/tokenizer_bench.py::EXTERNAL`. Archived into `doc/` on 2026-09-13 unedited otherwise, because `/tmp` does not survive.

**Verification markers.** **[F]** = verified by fetching the source (HF file downloaded and parsed,
or arXiv PDF downloaded and the quoted sentence grepped from `pdftotext`). **[R]** = verified from a
PDF already archived in `references/pdf/`. **[B]** = believed, not verified.

**Method for "base tokenizer" claims.** Every prover `tokenizer.json` below was downloaded and a
fingerprint computed as `sha256(sorted(vocab.items()), merges-as-strings)` — i.e. the regular
vocabulary and merge table, excluding `added_tokens`. Identical fingerprint = byte-identical
segmentation of ordinary text. `added_tokens` were then diffed separately. This is stronger than
any model card's `base_model` field. HTTP status is from
`curl -L https://huggingface.co/<repo>/resolve/main/tokenizer.json` on 2026-09-13.

---

## (a) Candidate tokenizers to benchmark

Fingerprint groups (regular vocab + merges):

| fp | members (all downloaded, all HTTP 200 unless noted) |
|---|---|
| `2cdccc7fd95f` Qwen2/2.5/3 BBPE, 151,643 regular | Qwen2.5-7B, Qwen2.5-Math-1.5B/7B, Qwen3-8B, DeepSeek-R1-Distill-Qwen-7B, **Kimina-Prover** (Preview-Distill-7B, 72B, Distill-8B, RL-1.7B), **Goedel-Prover-V2** (8B, 32B), **BFS-Prover** (V1 `bytedance-research/BFS-Prover`, V2-7B, V2-32B), **REAL-Prover**, **Pythagoras-Prover** (4B, Diffusion-4B), Fast-dLLM-v2-7B (Diffusion-Proof's base) |
| `f3d1fa7fac3e` DeepSeek-LLM BBPE, 100,000 regular | deepseek-coder-7b-base-v1.5, deepseek-math-7b-base, **DeepSeek-Prover-V1**, **V1.5-Base**, **V1.5-RL**, **V2-7B**, **Goedel-Prover-SFT** (V1), **Leanabell-Prover-GD-RL** |
| `196058e830fe` DeepSeek-V3, 128,000 regular | DeepSeek-V3, **DeepSeek-Prover-V2-671B** |
| `2a01325856f1` InternLM2 SentencePiece-BPE, 92,544 | internlm2_5-7b, **InternLM2-StepProver**, **InternLM2.5-StepProver**; `tokenizer.model` sha256 prefix `f868398fc4e05ee1` is identical across internlm2-7b, internlm2_5-7b, **internlm2-math-plus-7b**, both StepProvers and **ScalableMath/Lean-STaR-plus** |
| `c82db9d190cd` Llama-2/CodeLlama SP-BPE, 32,016 | CodeLlama-7b-hf, **Llemma-7b** (Llemma-34b = CodeLlama-34b's 32,000 variant, fp `1de6ca581160`) |
| `5652a45cfad0` GPT-NeoX BBPE, 50,254 regular | pythia-2.8b, **llmstep-mathlib4-pythia2.8b** (adds one `[PAD]` token, id 50277) |
| ByT5 bytes, vocab 384 | google/byt5-small, **LeanDojo/ReProver** `kaiyuy/leandojo-lean4-tacgen-byt5-small` and `...-retriever-byt5-small` (no `tokenizer.json`; `config.json` vocab_size 384, identical to byt5-small; used by **Lean Copilot** and LeanAgent) |

Table of candidates:

| name | team | HF repo (tokenizer file) | vocab (regular / max id+1) | base | Lean-specific modification | download | source |
|---|---|---|---|---|---|---|---|
| **LeanStateSearch WordPiece** | Tao, Liu, Wang, Xu (RUC) | `ruc-ai4math/LeanStateSearch2025.3` (`tokenizer.json`, `vocab.txt`); also `ruc-ai4math/Lean_State_Search_Random` (subdirs) | 30,520 WordPiece (+1 added; paper says 30,522) | **none — trained from scratch on Lean states + premises** | **YES — the only openly released Lean-trained tokenizer found.** Vocab contains `Finset`×46, `Submonoid`×26, `Tendsto`×21, `⁻¹`×162, `ᶜ`×74 entries | 200, ungated | [F] arXiv 2501.13959; GitHub `ruc-ai4math/Premise-Retrieval` README "Train the Lean-specific tokenizer" |
| ReProver / LeanDojo tactic gen + retriever | Yang et al. (Caltech/NVIDIA) | `kaiyuy/leandojo-lean4-tacgen-byt5-small` | 384 (bytes + specials + 125 `<extra_id>`) | ByT5 unchanged | No modification; **byte-level chosen *because of* Lean Unicode** (quote in (b)) | tokenizer_config/config 200; no `tokenizer.json` (ByT5 is rule-based — benchmark as UTF-8 bytes) | [R] `references/pdf/2306.15626.pdf`, note `references/notes/yang2023leandojo.md` |
| Lean Copilot | Song, Yang, Anandkumar | (uses ReProver ByT5 via CTranslate2) | 384 | ByT5 | No | — | [F] arXiv 2404.12534: "We do not perform tokenization since ByT5 is a tokenizer-free model that works directly on UTF-8 bytes, so is ReProver." |
| llmstep | Welleck & Saha | `wellecks/llmstep-mathlib4-pythia2.8b` | 50,254 / 50,278 | Pythia (GPT-NeoX) unchanged | +`[PAD]` only | 200 | [F] hash; arXiv 2310.18457 ("uses a Pythia 2.8b language model … fine-tuned on (state, next-tactic) examples") |
| Llemma 7B / 34B | EleutherAI (Azerbayev et al.) | `EleutherAI/llemma_7b`, `EleutherAI/llemma_34b` | 32,016 / 32,000 | Code Llama unchanged | **No** (byte-identical to CodeLlama) | 200 | [F] hash; arXiv 2310.10631 "Each model is initialized from Code Llama" |
| DeepSeek-Prover-V1 | DeepSeek | `deepseek-ai/DeepSeek-Prover-V1` | 100,000 / 100,002 | DeepSeek-LLM/Math 100k unchanged | No | 200 | [F] hash; [R] 2405.14333 "We utilize DeepSeekMath 7B" |
| DeepSeek-Prover-V1.5 Base/SFT/RL | DeepSeek | `deepseek-ai/DeepSeek-Prover-V1.5-Base` (-RL, -SFT) | 100,000 / 100,002 | same | No (Lean only in continued pretraining *data*) | 200 | [F] hash; 2408.08152 |
| DeepSeek-Prover-V2-7B | DeepSeek | `deepseek-ai/DeepSeek-Prover-V2-7B` | 100,000 / 100,018 | same 100k | No; ids 100002–100017 re-assigned to chat/tool specials (`<｜User｜>`, `<｜tool▁calls▁begin｜>`…) | 200 | [F] hash + added-token diff |
| DeepSeek-Prover-V2-671B | DeepSeek | `deepseek-ai/DeepSeek-Prover-V2-671B` | 128,000 / 128,815 | DeepSeek-V3 unchanged | No | 200 | [F] hash; [R] 2504.21801 (note `ren2025deepseekproverv2.md`) |
| Goedel-Prover (V1, SFT) | Princeton (Lin et al.) | `Goedel-LM/Goedel-Prover-SFT` | 100,000 / 100,002 | DeepSeek-Prover-V1.5-Base unchanged | No | 200 | [F] hash; 2502.07640 "SFT of DeepSeek-Prover-V1.5-Base" |
| Goedel-Prover-V2 8B/32B | Princeton | `Goedel-LM/Goedel-Prover-V2-8B`, `-32B` | 151,643 / 151,669 | Qwen3 unchanged | No | 200 | [F] hash; 2508.03613 "SFT on both Qwen3-8B and Qwen3-32B" |
| Kimina-Prover Preview / 72B / Distill | Moonshot + Numina | `AI-MO/Kimina-Prover-72B`, `AI-MO/Kimina-Prover-Preview-Distill-7B`, `AI-MO/Kimina-Prover-Distill-8B`, `AI-MO/Kimina-Prover-RL-1.7B` | 151,643 / 151,665 (Qwen2.5) or 151,669 (Qwen3) | Qwen2.5-72B / Qwen2.5-Math-7B / Qwen3 unchanged | No | 200 | [F] hash; 2504.11354 "RL training is conducted starting from Qwen2.5-72B" |
| BFS-Prover V1 / V2 | ByteDance Seed | `bytedance-research/BFS-Prover` (= `ByteDance-Seed/BFS-Prover-V1-7B`), `ByteDance-Seed/BFS-Prover-V2-7B`, `-V2-32B` | 151,643 / 151,665 | Qwen2.5(-Math) unchanged | No | 200 | [F] hash; 2509.06493 "built upon the Qwen2.5-Math-7B and Qwen2…" |
| InternLM2(.5)-StepProver, InternLM2-Math-Plus, Lean-STaR-plus | Shanghai AI Lab; CMU | `internlm/internlm2_5-step-prover`, `internlm/internlm2-step-prover`, `internlm/internlm2-math-plus-7b`, `ScalableMath/Lean-STaR-plus` | 92,544 | InternLM2 unchanged | No | 200 | [F] hash + tokenizer.model sha; 2407.17227, 2410.15700 |
| REAL-Prover | FrenzyMath | `FrenzyMath/REAL-Prover` | 151,643 / 151,665 | Qwen2.5-Math-7B unchanged | No | 200 | [F] hash; [R] `references/pdf/2505.20613.pdf` "base models Qwen2.5Math-7B"; note `xin2025realprover.md` |
| Leanabell-Prover | Kuaishou | `stoney0062/Leanabell-Prover-GD-RL` | 100,000 / 100,002 | DeepSeek-Prover-V1.5 unchanged | No | 200 | [F] hash only (paper not fetched) |
| Pythagoras-Prover 4B / Diffusion-4B / 32B | Leang et al. | `Pythagoras-LM/Pythagoras-Prover-4B`, `-Diffusion-4B` | 151,643 / 151,669 (+`<|mask|>` in Diffusion) | Qwen3 unchanged | No (Diffusion variant adds one mask token) | 200 | [F] hash; HF `base_model: Qwen/Qwen3-4B`; note `references/notes/leang2026pythagoras.md` |
| Diffusion-Proof (dLLM-Prover-7B) | Wang et al. | model not found on HF; base `Efficient-Large-Model/Fast_dLLM_v2_7B` | 151,643 (+`|<MASK>|`) | Qwen2.5 unchanged | No | base 200; prover not located | [R] `references/pdf/2606.19315.pdf` "we start with the base model Fast-dLLM-V2-7B" |
| LeanNavigator | Yin & Gao | not located on HF | 32,100 Unigram | **flan-t5** unchanged | No — and **lossy on Lean** (see below) | base `google/flan-t5-base` 200 | [F] arXiv 2503.04772 "train the flan-t5 base and flan-t5 small … generative models"; "Our model uses a BPE tokenizer just like most language models today" (sic — T5 is Unigram SentencePiece) |
| Seed-Prover (1.0) | ByteDance Seed | **not released** (`ByteDance-Seed/Seed-Prover` → 401, i.e. absent/private) | unknown | Seed internal | unknown | n/a | [F] 2507.23726 only mentions "a pretrained byte-pair encoding" for its geometry data |
| PACT, GPT-f | OpenAI | not released | ~50k | GPT-3 BPE (= GPT-2 r50k) | No | n/a | [F] 2102.06203 "We use the standard BPE encoding (Brown et al., 2020)"; 2009.03393 quote in (b) |
| Thor | Jiang et al. | not released | 50,400 | GPT-2 (GPT-J variant) | No | n/a | [F] 2205.10893 "a GPT-2 [Radford et al., 2019] tokenizer with a vocabulary size of 50400" |
| Magnushammer | Mikuła et al. | not released | 50,257 | GPT-2 | No | n/a | [F] 2303.04488 "For all the models, we use the original GPT-2 tokenizer" |
| HTPS / Evariste (Lean) | Meta (Lample et al.) | not released | not stated | BPE "following previous work" | No | n/a | [F] 2205.11491 "In order to avoid hooking into the Lean parser, we tokenize goals and tactics using byte-pair encoding (BPE [38]) following previous work [16, 18]" |
| COPRA | Thakur et al. | API (GPT-4) | cl100k | cl100k | No | n/a | [F] 2310.04353 (GPT-4 agent); tokenizer inferred [B] |
| Baldur | First et al. | not released | PaLM SentencePiece 256k [B] | Minerva/PaLM | No | n/a | [R] `references/pdf/2303.04910.pdf` (only "we first tokenize all these statements") |

**General reference tokenizers downloaded for the same benchmark (all HTTP 200 on these repos):**
`openai-community/gpt2` (50,257), `Xenova/gpt-4` (cl100k, 100,263 incl. specials), `Xenova/gpt-4o`
(o200k, 200,000), `NousResearch/Meta-Llama-3-8B` (128,256; the official `meta-llama/Meta-Llama-3-8B`
returns **401 gated**; the unsloth Llama-3.1 mirror has the same fingerprint), `codellama/CodeLlama-7b-hf`,
`mistralai/Mistral-7B-v0.1`, `Qwen/Qwen2.5-7B`, `deepseek-ai/deepseek-math-7b-base`,
`deepseek-ai/DeepSeek-V3`, `internlm/internlm2_5-7b`, `EleutherAI/pythia-2.8b`,
`bigcode/starcoder2-7b` (49,152), `google/flan-t5-base` (32,100), `google-bert/bert-base-uncased`.
Xenova's cl100k/o200k are community HF ports of tiktoken — prefer `tiktoken` itself for the
authoritative encoding [B: parity not checked].

**Net effect for the benchmark:** once de-duplicated, the entire open prover field collapses to
**six distinct segmentations** — Qwen2 151k, DeepSeek 100k, DeepSeek-V3 128k, InternLM2 92k,
Llama-2/CodeLlama 32k, GPT-NeoX 50k — plus ByT5 bytes and **one** genuinely Lean-trained tokenizer
(RUC WordPiece). Benchmarking "Kimina vs Goedel-V2 vs BFS vs REAL vs Pythagoras" separately would
measure the same tokenizer five times.

## (b) Dedicated Lean / formal-math tokenizers

**Plain answer: among open *prover LLMs*, none modifies its tokenizer for Lean.** Every released
prover checked inherits its base model's tokenizer byte-for-byte (regular vocab and merges),
at most adding chat/tool/mask special tokens. This agrees with the repo's own earlier search,
`doc/lean-reading-list.md` Layer 4 ("There is no paper on tokenizing Lean", 2026-08-07) — but that
statement needs two qualifications, found here:

1. **RUC premise retriever — a Lean-trained WordPiece, released.** [F] arXiv **2501.13959**
   (Tao, Liu, Wang, Xu; "Assisting Mathematical Formalization with A Learning-based Premise
   Retriever", later retitled "Learning an Effective Premise Retrieval Model for Efficient
   Mathematical Formalization"). Quotes (from arxiv.org/html/2501.13959):
   *"we first pre-train a BERT model from scratch based on existing formalized corpora, in which a
   new tokenizer is learned for formal language."* and *"Their tokenizers are the same and trained
   on formalized language corpus using WordPiece … algorithm."* Corpus: *"states from the training
   set and all premises' argument lists and goals"* (mathlib at Lean v4.10-ish,
   `ruc-ai4math/mathlib_handler_benchmark_410`). Measured here: 30,520 WordPiece entries, only 2,656
   shared with bert-base-uncased. **Caveat for a compression benchmark:** `BertPreTokenizer` +
   `BertNormalizer` discard whitespace/newlines (decode of a test snippet gave
   `: = by exact ⟨ fun h ↦ h, rfl ⟩`), so it is **not round-trip** — it can be compared on
   tokens/char of *statements/states* but cannot emit Lean source. Same class of defect as the
   repo's GAP-TOK-001.
2. **Passport (Coq) — BPE over identifiers.** [F] arXiv **2204.10370** (Sanchez-Stern, First, et
   al., TOPLAS): *"In Passport, identifiers are broken into subwords using a byte-pair encoding
   algorithm (BPE) … The algorithm uses the training corpus to make a list of common subwords"*.
   Not a full-text tokenizer (Proverbot9001-style tactic/term model); no released artifact
   located [B].
3. **EvoGPT-f** [F] arXiv **2402.16878** (J. D. Mercer, preprint): trains small GPTs on Lean 3,
   Lean 4 (mathlib4, "∼48M" characters, 3,890 files, downloaded 2023-12-26), Coq, HOL 4, HOL Light
   with *"four tokenization methods (character, word-level, Byte Pair Encoding and StarCoder
   tokenizer)"*; per-corpus BPE vocab chosen by an elbow over ten log-spaced sizes, stating
   *"adjusted losses stabilize consistently when reaching a vocabulary size between 2,000 to
   4,000."* No artifact released [B].
4. **Justified byte-level choice (LeanDojo).** [R] `references/pdf/2306.15626.pdf` App. C.1:
   *"We choose ByT5 [44] instead of T5 because Lean code makes extensive use of Unicode math
   symbols, which may cause problems to T5's pretrained tokenizer."* and in the limitations:
   *"treating texts as raw bytes makes the sequence length much longer than necessary … it might be
   helpful to pretrain a customized tokenizer or adopt more advanced tokenizer-free models such as
   MegaByte."* — i.e. the LeanDojo authors named a custom Lean tokenizer as future work.
   **Confirmed here:** flan-t5 on `theorem foo (s : Finset ℕ) : ∀ x ∈ s, x⁻¹ ≤ 0 := by …` emits
   **7 `<unk>`** and NFKC-normalises `ℕ→N`, `⁻¹→−1`; decode returns
   `'theorem foo (s : Finset N) :  x  s, x1  0 := by exact fun h  h, rfl'`. LeanNavigator
   (2503.04772) nonetheless trained on flan-t5.
5. **GPT-f flagged specialised tokenization as promising, never published it.** [F] 2009.03393:
   *"The models are trained with the BPE encoding reported in [21], the same tokenization being
   used for text, code or formalized statements. We leave as future work a thorough ablation of the
   encoding as preliminary experimental results demonstrate possible gains with specialized
   tokenization techniques."*
6. **HTPS** tokenizes Metamath and its Equations environment by symbol (*"Tokenization in Metamath
   is trivial, as statements are composed of space-separated tokens"*), and Lean by BPE [F].
7. Structure-based non-tokenizers (not benchmarkable as tokenizers): ASTactic/CoqGym grammar
   decoder (`references/notes/yang2019astactic.md`), Graph2Tac's graph of Coq definitions [F,
   2401.02949 — no tokenizer discussion], ENIGMA term walks (`references/notes/jakubuv2017enigma.md`).

**Correction to a repo document:** `doc/lean-reading-list.md:345-346` describes Llemma as *"a
math-specific vocabulary at scale"*. **Refuted [F]:** `EleutherAI/llemma_7b`'s tokenizer.json has
the same vocab+merges fingerprint as `codellama/CodeLlama-7b-hf`, and the paper says only *"Each
model is initialized from Code Llama"*.

## (c) Prior comparison results on Lean / formal math

Very thin. Everything found:

| source | what was compared | numbers | status |
|---|---|---|---|
| RUC premise retriever, 2501.13959, Table 3 | Lean-trained WordPiece vs original BERT tokenizer, retrieval R@5 | 20.09 → 20.49 without pretraining; 23.81 → 25.81 with pretraining | [F] (via arxiv HTML fetch, summarised by the fetch tool — re-check the table before quoting) |
| EvoGPT-f, 2402.16878, Table 2 | char / BPE / StarCoder / word on 5 formal corpora: vocab size and "baseline entropy" | Lean 4: char V=513 H=3.625; BPE V=3,566 H=6.263; StarCoder V=13,524 H=5.855; word V=172,410 H=5.924. Lean 3: 421/3.532, 2,673/5.965, 10,702/5.482, 107,756/5.602. Coq BPE 3,904/5.870 | [F] table values via fetch tool; no per-tokenizer downstream loss comparison was found in the HTML; no chars/token compression figure |
| Passport, 2204.10370 §5.4 | identifier encodings with vs without BPE subwords (Coq, CoqGym) | "Adding the subword encoding does not benefit all types of identifiers individually … makes two (type constructors and global definitions) out of the three identifier categories perform worse"; all three identifier categories without subwords: +33% theorems proven | [F] |
| LeanNavigator, 2503.04772 | BPE-style (flan-t5) vs ByT5 — only qualitative length argument; dataset 1B tokens vs ReProver 57M | no controlled tokenizer ablation | [F] |
| Llemma, 2310.10631 Table 9 | AlgebraicStack token counts *with the Llama tokenizer*: Lean 285.6M, Coq 281.9M, Isabelle 1,089.7M | counts only, no compression ratio | [F] |
| GraphTokennizer spin-off (in-house, `doc/graph-tokenizer-wl.md`) | 17 structural tokenizations of mathlib statements for premise pointing | in-house, not "other teams" | repo |
| This repo, `reports/S4-M4-tokenizer.md` | chars/token on the 408-file mathlib holdout: legacy 4.8094, ms32k 4.0888, ms16k 3.8206 | in-house | repo |

**No published chars/token or fertility comparison of GPT-2/cl100k/o200k/Llama-3/Qwen/DeepSeek on
Lean or mathlib was found.** Smoke check only (one hand-written 4-line snippet, 168 chars, not a
measurement): tokens = Qwen2.5 60, cl100k 61, Llama-3 62, DeepSeek-V3 66, o200k 70, StarCoder2 70,
CodeLlama 74, Pythia 74, GPT-2 79, InternLM2 79, DeepSeek-100k 80, Mistral 81, flan-t5 90 (lossy),
RUC WordPiece 56 (lossy). All byte-level BBPE tokenizers round-tripped exactly.

## (d) Contamination notes (is mathlib in the tokenizer-training / pretraining data?)

What is documented about **tokenizer training data**:

- **GPT-2 (r50k)**: trained on WebText (Reddit outbound links, pre-2018) [B — GPT-2 report, not on
  arXiv, not fetched]. mathlib4 did not exist (2021+); Lean 3 mathlib source is very unlikely to
  have been a material fraction. Low contamination prior.
- **cl100k / o200k**: training data undisclosed [B]. Cannot be ruled in or out.
- **Qwen (all 2/2.5/3 share one vocab)**: [F] Qwen tech report 2309.16609: *"We start with the
  open-source fast BPE tokenizer, tiktoken … and select the vocabulary cl100k base as our starting
  point"*, augmented for Chinese/multilingual. Qwen2.5 (2412.15115) [F]: *"we utilize Qwen's
  tokenizer … with a vocabulary of 151,643 regular tokens"*. So Qwen inherits cl100k's unknown data.
- **Llama 3**: [F] 2407.21783: *"Our token vocabulary combines 100K tokens from the tiktoken
  tokenizer with 28K additional tokens to better support non-English languages."* Same cl100k
  lineage.
- **DeepSeek-LLM 100k (DeepSeek-Math/Coder-v1.5/Prover V1–V2-7B)**: [F] 2401.02954: *"The tokenizer
  was trained on a multilingual corpus of approximately 24 GB"* — composition not given.
- **StarCoder2**: [F] 2402.19173: *"train a byte-level Byte-Pair-Encoding tokenizer on a small subset
  of The Stack v1."* The Stack v1 contains Lean: [F] Llemma 2310.10631 *"The Stack … has over 700
  gigabytes of Python, compared to 322 megabytes of Lean."* Whether the tokenizer subset included
  Lean files is not stated.
- **Llama-2/CodeLlama, Mistral, InternLM2, DeepSeek-V3**: tokenizer data not documented [B].

What is documented about **pretraining data** (matters for downstream, less for compression):
Llemma's Proof-Pile-2 includes Lean proofsteps from *"Mathlib 4 commit c779bd5, which was created on
August 20th 2023"* [F]; DeepSeek-Prover-V1.5-Base was further pretrained *"with a focus on formal
languages such as Lean, Isabelle, and Metamath"* [F, 2408.08152]; GitHub-scale code corpora (The
Stack) include Lean [F]. **None of these changed the tokenizer**, so for a *compression* benchmark
the relevant question is only tokenizer-training data.

Empirical proxy computed here [F, on the downloaded files]: counting vocabulary entries (decoded)
containing mathlib-specific strings. **No general or prover tokenizer has a single entry containing
`Finset`, `Mathlib`, `simp_all`, `linarith`, `nlinarith`, `Tendsto`, `nhds`, `Submonoid` or
`CategoryTheory`**; Lean glyphs appear only as single-character tokens (`∀`, `ℝ`, `⟨`, `⟩`, `→`;
Qwen additionally has `ᶜ` and `↦`). The RUC Lean-trained WordPiece, by contrast, has 46 `Finset`
entries, 162 containing `⁻¹`. This is weak but real evidence that mathlib did **not** materially
shape the merges of any standard tokenizer — so a chars/token comparison against them is mostly an
in-domain vs out-of-domain comparison, not a contamination artefact. The SCMD tokenizers themselves
are trained on mathlib's seed-0 train split, so the benchmark must evaluate on the 408-file holdout
(and ideally a non-mathlib Lean library) to be fair to the baselines.

## (e) Not verified / open

- **EvoGPT-f** and **RUC Table 3** numbers were read through the WebFetch summariser on the arXiv
  HTML, not grepped from a PDF; re-extract before quoting. EvoGPT-f's BPE training library/data is
  not stated in the paper per that fetch.
- **Seed-Prover / Seed-Prover 1.5**, AlphaProof, Aristotle (Harmonic): closed; tokenizers unknown.
- **Diffusion-Proof's dLLM-Prover-7B** and **LeanNavigator** weights: no HF repo located.
- **Proverbot9001** (1907.07794): the PDF contains no tokenization discussion; its term encoding was
  not investigated further.
- **COPRA / Baldur** tokenizers inferred from their base models (GPT-4 → cl100k; Minerva → PaLM
  SentencePiece), not stated in the papers.
- GPT-2 WebText tokenizer-data claim and cl100k/o200k data: not verifiable from public sources.
- Xenova `gpt-4`/`gpt-4o` HF ports were not parity-checked against `tiktoken`.
- The official `meta-llama/Meta-Llama-3-8B` is **gated (401)**; the NousResearch mirror was used.
- InternLM2-Math-Plus: `tokenizer.json` not present at root (404) — `tokenizer.model` (200) is
  identical by sha256 to InternLM2's.
- No archived note exists yet in `references/notes/` for 2501.13959, 2402.16878, 2204.10370,
  2503.04772 or 2310.10631; per CLAUDE.md, any of these cited in the whitepaper needs a note.
