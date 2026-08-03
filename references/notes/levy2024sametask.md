# levy2024sametask — Same Task, More Tokens: the Impact of Input Length on the Reasoning Performance of Large Language Models

Mosh Levy, Alon Jacoby, Yoav Goldberg (Bar-Ilan University / Allen Institute for AI)
ACL 2024 · arXiv:2402.14848 · fetched 2026-08-03 · `pdf/2402.14848.pdf`

## Substantiates
- **whitepaper §5.2 / §7.1 — question (d)'s residual.** SCMD's permutation invariance removes the
  *positional* half of `liu2024lostinmiddle` (see `hsieh2024foundinmiddle`, `wu2025positionbias`).
  This paper isolates the other half: the effect of **total input length**, with position and
  distractor-relevance both controlled away. It is the only source found that runs that control.
- **§7.1 — the `K = 64` decision.** If length alone degrades reasoning, then a slot budget is not
  free even when every extra slot is a harmless distractor, and `K` is a hyperparameter with a
  quality cost rather than only a compute cost.

## Verified quotes

> "We isolate the effect of input length using multiple versions of the same sample, each being
> extended with padding of different lengths, types and locations. Our findings show a notable
> degradation in LLMs' reasoning performance at much shorter input lengths than their technical
> maximum. We show that the degradation trend appears in every version of our dataset, although at
> different intensities." — abstract

> "We show that LLMs quickly degrade in their reasoning capabilities, even on input length of 3000
> tokens, which is much shorter than their technical maximum (on average over all tested models, a
> drop in accuracy from 0.92 to 0.68)." — §1

**0.92 → 0.68 between 250 and 3,000 tokens, on tasks the same models solve at 0.92 when the same
information is presented alone.** No new information is added; only length.

### The control that makes this entry load-bearing

> "We isolate the effect of relevance by testing a setting in which the padding is duplications of
> the exact text of the key paragraphs. In this setup, the LLMs are not required to" [ ] "search" [ ]
> "the input to find the key paragraphs, so any bias towards any position becomes irrelevant" [Liu et
> al., 2023b] ". Also, any difficulty that might be imposed by the distance between the key
> paragraphs also becomes irrelevant. Hence, we expect that there will be no degradation in
> performance. The Results shown in Figure 3, reveal that even in this setup length does play a
> factor, and accuracy decreases with length for all models." — §4

> "We consider these results surprising: duplicated texts are an artificial setup which is arguably
> the best case scenario of long inputs, as the information is constantly repeated and there is no
> distracting text." — §4

**This is the residual, measured.** Position is neutralised (the answer is everywhere), distraction is
neutralised (the padding *is* the relevant text), and performance still falls with length. Whatever
SCMD's structural invariance buys, it does not buy this. **The prediction for SCMD is that `K = 64`
costs something even in the limit where every distractor is perfectly ignorable** — which is exactly
the regime `izacard2021fid` and `hsia2025ragged` measure as a rising-then-flat curve and
`jin2025longcontextrag` measures as an inverted U.

> "We also show that next-word prediction performance of models on long inputs is uncorrelated with
> their performance on downstream tasks of reasoning on long inputs" — §1

**The R4 reading.** SCMD's kill-gate is verified pass@1 and its training signal is a denoising
likelihood. This paper reports that on long inputs those two decouple *within a single model family*
— a validation-loss improvement at 5,248 encoder positions is not evidence of a pass@1 improvement.
It joins `lourie2025unreliable`, `sahoo2026scalingbeyond` and `zhao2026stilltransfer` on that point,
and is the only one of the four whose decoupling is caused specifically by *length*.

> "while CoT prompting increases the accuracy over non-CoT prompting, the amount of increase is
> roughly consistent across context lengths, and is far from closing the performance drop due to long
> context" — §1

> "We also observe a bias towards answering "false", as well as a decline in the models' ability to
> incorporate relevant information in their responses, as input length increases." — §1

## Caveats
- **This is the weakest-transferring entry in the G.2 set, and it is included for its control, not
  its numbers.** The models are GPT-4, GPT-3.5, Gemini Pro, Mistral Medium and Mixtral 8x7B —
  instruction-tuned, ≥7B to frontier scale, causal, prompted rather than trained. SCMD is a 47M
  from-scratch bidirectional denoiser. **A mechanism that degrades in-context reasoning in a prompted
  LLM may be entirely absent in a model trained from scratch at exactly one input geometry**, which
  is the single most important caveat here: SCMD never sees a length it was not trained on, and every
  example it ever sees has 64 slots.
- Input lengths span 250–3,000 tokens. SCMD's encoder is 5,248 positions, but they are 64
  *independent* 80-token sequences under a block-diagonal mask, not one 5,248-token context — the
  distinction this whole tier exists to preserve. Whether "length" in this paper's sense means
  *positions attended over* or *items to integrate* is not resolved by the paper, and the two differ
  by 64× for SCMD.
- 300 samples per point; no seed variance for the API models (temperature-0 decoding is stated but
  API nondeterminism is not bounded).
- The task is synthetic two-hop QA over injected paragraphs, not proof search.
