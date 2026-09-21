# li2025discretetokensurvey — Discrete Tokenization for Multimodal LLMs: A Comprehensive Survey

Jindong Li, Yali Fu, Jiahong Liu, Linxiao Cao, Wei Ji, Menglin Yang, Irwin King, Ming-Hsuan Yang
IEEE TPAMI 2026 (preprint 2025) · arXiv:2507.22920 · fetched 2026-08-17 · `pdf/2507.22920.pdf`

## Substantiates

- **The map for lane I.3, and the entry that says what candidate C6 actually is.** "Turn a
  continuous representation into a short sequence of discrete tokens an LLM can consume" is a named,
  surveyed problem with eight catalogued VQ variants, and its failure modes are catalogued too. SCMD
  would be applying it to a premise's structural embedding to get 4–8 tokens where the current
  encoding needs 14.50 (depth8) or 35.18 (full) — the same operation the survey covers for images,
  audio and graphs.
- **It names the three failure modes that decide whether C6 is viable**: codebook collapse, unstable
  gradient estimation, and modality-specific encoding constraints. Those are the risks the review
  must attach to C6, and they are the reason C6 sits at the expensive end of the menu despite being
  the only candidate that fits the token budget comfortably.
- **It also settles a framing question.** The review's subject — "graph tokenization" — is not one
  literature but two that barely cite each other: the ATP feature-engineering line (lanes I.1/I.2)
  and this one. This survey is the second's own account of itself, and it contains no formal-maths
  entry at all. Recording that absence is part of the review's contribution.

## Verified quotes

The problem and the technique, abstract:

> "continuous multimodal data into discrete representations suitable for language-based processing. Discrete tokenization, with vector quantization (VQ) as a central approach, offers both computational efficiency and compatibility with LLM architectures." — abstract

The scope, abstract:

> "This work fills this gap by presenting the first structured taxonomy and analysis of discrete tokenization methods designed for LLMs. We categorize 8 representative VQ variants that span classical and modern paradigms and analyze their algorithmic principles, training dynamics, and integration challenges with LLM pipelines." — abstract

**The three failure modes**, abstract:

> "codebook collapse, unstable gradient estimation, and modality-specific encoding constraints. Finally, we discuss emerging research directions such as dynamic and task-adaptive quantization, unified tokenization frameworks, and biologically inspired codebook learning." — abstract

Its own framing of what the field is for, §1:

> "Discrete tokenization based on vector quantization (VQ) has emerged as a key technique to address these challenges," — §1

> "Due to these strengths, discrete tokenization has become a core component in many state-of-the-art multimodal LLM systems." — §1

## Caveats

- **Scale and setting: multimodal LLMs — vision, audio, video, recommendation, graphs — at
  frontier-model scale, 2025–2026.** Every integration described assumes a large pretrained LLM
  whose token space is being extended. SCMD trains from scratch at 47M/145M with its own vocabulary,
  so "compatibility with LLM architectures" is not a benefit it needs; it can simply extend `ms16k`.
  That makes C6 *cheaper* here in one respect and *riskier* in another, since there is no pretrained
  semantic space for the codes to align to.
- **A survey, so no primary measurement.** `rajput2023tiger`, `yang2023vqgraph`, `wang2024gqt` and
  `luo2024nodeids` are archived in this tier as the primaries.
- **Codebook collapse is the failure mode most likely to bite SCMD** and the survey names it without
  quantifying it in any setting close to this one. A 100,853-premise universe quantised into a few
  hundred codes has an obvious collapse risk, and nothing here bounds it.
- **The graph coverage is thin relative to vision and audio**, which is consistent with
  `wang2024gqt`'s own observation that graph tokenizer development has lagged other modalities.
