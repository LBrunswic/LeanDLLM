# ruoss2023randomized — Randomized Positional Encodings Boost Length Generalization of Transformers

Anian Ruoss, Grégoire Delétang, Tim Genewein, Jordi Grau-Moya, Róbert Csordás, Mehdi Bennani,
Shane Legg, Joel Veness (DeepMind / IDSIA)
ACL 2023 (short) · arXiv:2305.16843 · fetched 2026-08-03 · `pdf/2305.16843.pdf`

## Substantiates
- **whitepaper §5.1 / §7.1 — the closest published analogue of SCMD's per-example `BASE` shuffle.**
  This paper resamples the *position identifiers themselves* every training step, and then ablates
  whether the resampled positions must stay ordered. SCMD shuffles slot assignment, i.e. runs the
  *unordered* variant deliberately, so this paper's "sanity-check" ablation is SCMD's design being
  measured from the other side.
- **§5.1 / question (b) — the cost of giving a model positions it must learn to ignore.** Table 4's
  `CYCLE NAVIGATION` row is, as far as this pass could find, the only from-scratch measurement of a
  *permutation-invariant task* under six positional schemes including none, and the ranking inverts.
- The architecture is **encoder-only and bidirectional** — rare in this literature, and the reason
  this entry answers question (a) where `kazemnejad2023nope` (decoder-only) cannot.

## Verified quotes

> "our randomized positional encoding scheme simulates the positions of longer sequences and
> randomly selects an ordered subset to fit the sequence's length. Our large-scale empirical
> evaluation of 6000 models across 15 algorithmic reasoning tasks shows that our method allows
> Transformers to generalize to sequences of unseen length (increasing test accuracy by 12.0% on
> average)." — abstract

> "We consider the encoder-only Transformer architecture (Vaswani et al., 2017), with 5 blocks of 8
> heads each and dmodel = 64, which corresponds to 249 026 parameters (270 146 in the case of
> relative and randomized relative positional encodings)." — App. A

**249k parameters, bidirectional, 13 positional encodings × 15 tasks × 3 learning rates × 10 seeds.**
Two orders below `pilot-40M` and the only 10-seed positional sweep in the library, so its *rankings*
are trustworthy where its absolute numbers are not.

> "When applying our randomized positional encoding scheme, we subsample the extended positions only
> once per batch and not individually for every sequence." — §3

> "However, since we maintain the order of the encodings, the Transformer can still learn to extract
> the relevant positional information from the subsampled encodings. Indeed, we validate the
> necessity of ordering the sampled positions in our ablation study in Appendix B.1." — §3

> "We observe that sorting the positions is crucial, as it increases the test accuracy by 15.7% on
> average" — App. B.1

**The sorting ablation is the load-bearing one for SCMD, and it must be read in the right
direction.** Ruoss et al. randomise *which* position vectors a sequence gets but keep them in
ascending order, and report that removing the ordering costs 15.7 points — a model cannot recover
usable position from an unordered random assignment. **SCMD assigns premises to slots by a
per-example shuffle with no order to preserve. This paper is therefore the direct evidence that
SCMD's shuffle achieves what §7.1 claims it achieves**: after the shuffle, slot index carries no
extractable signal, so the pointer head cannot learn a position prior even in principle. The
whitepaper asserts this; nobody had measured the negative control. Ruoss et al. did, as a
sanity check they expected to fail, and it failed by 15.7 points.

### Table 4 — mean over seeds, permutation-invariant task `CYCLE NAVIGATION`† (random = 20%)

| encoding | None | sin/cos | Relative | ALiBi | RoPE | Learned |
|---|---|---|---|---|---|---|
| accuracy | **33.9 ± 10.5** | 23.8 ± 1.4 | 21.7 ± 0.8 | 31.1 ± 3.8 | 22.3 ± 0.9 | **21.0 ± 1.2** |

> "† denotes permutation-invariant tasks, which can be solved without positional information."
> — Table 1 caption

**On a task whose answer does not depend on order, the best positional encoding is no positional
encoding, and the *worst* is the learned absolute table SCMD uses — 33.9 against 21.0, one point
above chance.** Every explicit scheme except ALiBi lands within 4 points of random while NoPE is
14 points clear. That is question (b) answered with a number: giving a model positions over a
dimension along which the task is invariant is not free, and at this scale it costs more than it
could ever buy. It is also the empirical shadow of `wu2025positionbias`'s theory — a positional
signal the data does not support still shapes where attention goes.

**The qualification that keeps this honest:** these are *out-of-distribution* lengths (trained on
≤ 40, tested on 41–500), so part of the learned table's collapse is its known inability to
extrapolate rather than the invariance argument. `BUCKET SORT`† points the other way — Relative 83.4
against None 23.7 — because bucket sort's *output* is ordered even though its input is a multiset.
**The defensible reading is narrow and is the one SCMD needs: along a dimension that is invariant on
both the input and the output side, positions are a liability, not a neutral extra.** SCMD's slot
index is exactly such a dimension; its within-slot token index is not.

> "our method induces a negligible computational overhead." — App. A

> "our model trains at 168.4 steps per second compared to 22.1 steps per second for the naive
> approach (on a NVIDIA V100 GPU)." — §4

## Caveats
- **Algorithmic-reasoning benchmark (Delétang et al. 2023), not language.** 15 synthetic tasks,
  binary/small-vocab, sequences ≤ 500. Nothing here is a claim about Lean, tokenised code, or a
  denoising objective.
- **Every headline number is a length-generalization number.** The paper trains at `N = 40` and
  reports accuracy averaged over lengths 41–500. SCMD's lengths are fixed. Table 1's *maxima over
  10 seeds* are what the abstract quotes; Table 4's means, used above, are the honest version and
  are substantially lower.
- The model is bidirectional but has **no cross-attention and no decoder**; multi-token outputs are
  produced by padding the input and reading the encoder out in place. It is not an encoder-decoder,
  and it is not a diffusion model.
- 249k parameters. Ranking evidence, not magnitude evidence.
