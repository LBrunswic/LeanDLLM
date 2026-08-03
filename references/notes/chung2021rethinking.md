# chung2021rethinking — Rethinking Embedding Coupling in Pre-trained Language Models

Hyung Won Chung, Thibault Févry, Henry Tsai, Melvin Johnson, Sebastian Ruder
ICLR 2021 · arXiv:2010.12821 · fetched 2026-08-03 · `pdf/2010.12821.pdf`

## Substantiates
- **whitepaper §5.3 — "output vocab head TIED to the token embedding".** This is the paper that
  `geiping2023cramming` and `warner2024modernbert` both cite when they discuss the tie, on a
  **bidirectional, masked-LM, 12-layer, hidden-768 model** — the closest architecture family to
  SCMD's decoder among the tying sources.
- **R9 — the output head's role.** Its mechanism claim (a larger output embedding stops the last
  layers over-specialising to the pre-training task) is directly relevant to SCMD, whose
  pre-training task and deployment task are the same, and whose output head is additionally
  competing with a pointer head.

## Verified quotes

> "We re-evaluate the standard practice of sharing weights between input and output embeddings in
> state-of-the-art pre-trained language models. We show that decoupled embeddings provide increased
> modeling flexibility, allowing us to significantly improve the efficiency of parameter allocation
> in the input embedding of multilingual models." — Abstract

> "We also show that allocating additional capacity to the output embedding provides benefits to
> the model that persist through the fine-tuning stage even though the output embedding is
> discarded after pre-training. Our analysis shows that larger output embeddings prevent the
> model's last layers from overspecializing to the pre-training task and encourage Transformer
> representations to be more general and more transferable to other tasks and languages."
> — Abstract

> "Naı̈vely decoupling the output embedding matrix slightly improves the performance as evidenced
> by a 0.4 increase on average. However, the gain is not uniformly observed in all tasks. Overall,
> these results suggest that decoupling the embedding matrices naı̈vely while keeping the
> dimensionality fixed does not greatly affect the performance of the model. What is more important,
> however, is that decoupling the input and output embeddings decouples the shapes, endowing
> significant modeling flexibility" — §4

> "Reducing the input embedding dimension saves a significant number of parameters at a noticeably
> smaller cost to accuracy than reducing the output embedding size." — §4

> "Our baseline has the same architecture as multilingual BERT (mBERT; Devlin et al., 2019). It
> consists of 12 Transformer layers with a hidden size H of 768" — §3

## What it does and does not settle

**It settles the *naive* half of question (e): untying alone, at fixed shape, is worth 0.4 points
on a 6-task average and is not uniform across tasks.** Combined with `geiping2023cramming`'s
*"no improvements from decoupling the input and output embeddings"* at a one-GPU budget and
`liu2024mobilellm`'s −0.2 for tying at 135M, the picture is consistent: **at SCMD's scale the tie
is approximately free, and SCMD should keep it.**

**The interesting half is the one SCMD has not considered: decoupling the *shapes*.** The paper's
`E_in = 128, E_out = 768` model beats `E_in = 768, E_out = 128` on average *with 77M fewer
fine-tuning parameters*. Read against SCMD's spec, the analogue would be a **low-rank input
embedding with a full-width output head** — which at vocab 16,384 / `d = 512` would free a
meaningful share of `pilot-40M`'s 8.4M embedding parameters. **But the tie forbids exactly that**,
and SCMD's output head additionally shares its softmax with 64 pointer logits, so the two
degrees of freedom are entangled in a way no source measures.

## Caveats
- **Multilingual, 177M parameters, vocabulary ~250k, single-pass, XTREME zero-shot transfer.** The
  paper's *motivating* problem — embeddings dominating the parameter budget of a massively
  multilingual model — is far more extreme than SCMD's. At `pilot-40M` the tied embedding is 8.4M
  of 47.0M (**18%**) and at `main-150M` 25.2M of 144.8M (**17%**) [d]; in mBERT it is ~50%. Effect
  sizes will not transfer; directions may.
- **Every result is measured on cross-lingual *transfer* after fine-tuning.** SCMD never
  fine-tunes across a distribution shift of that kind, and the "over-specialising to the
  pre-training task" mechanism is defined relative to that shift. The claim that a larger output
  embedding buys generality has no direct SCMD analogue.
- **No arm has a pointer head, a copy mechanism, or any second logit source.** Question (e) as SCMD
  poses it — a tied head competing with an untied pointer head in one softmax — is **not** answered
  by this paper; the only source that speaks to that shape is `gu2016copying`.
- **`batley2026leviathan` (held) is the modern, scale-resolved version of this question** and
  should be read first; this note supplies the bidirectional masked-LM data point and the
  shape-decoupling idea that Leviathan generalises.
