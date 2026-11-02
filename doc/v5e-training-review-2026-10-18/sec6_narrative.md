**D0 — the scale (T1, T2).** Every [S43f] run's held-out loss sits below its logged training loss from
epoch 2 on, by a factor 0.89–0.97 at epoch 100 (T1), and the two numbers divide different things. Training's
realised canvases average 132.7–139.9 positions per example (content share 0.221–0.233; the core arms' slightly
longer canvases come from their K buckets); the held-out script's batches of 16 consecutive population rows
average 325 (test1000), 378 (val1000) and 241 (train1000) positions per row — the simulated canvas reproduces
each stored denominator to 0.1–0.7% (T2) — so their content shares are 0.148, 0.141 and 0.134. Dividing a
training loss by 0.233 and a held-out loss by 0.148 puts both on the content-position scale, where `none` s1
reads 0.91 (train, tail CE assumed 0) against 1.28 (test1000) at epoch 100 — and the measured content-only CE on test1000 is 1.18 (T3), the naive conversion crediting the pointer positions, 22% of the numerator on 2% of the denominator, to content. The per-bucket arithmetic (T2,
bottom) is what §0's gradient remark rests on: a step's gradient is divided by the same Σ(1/t), so its content
tokens share a total weight equal to the step's content share, 0.53 for a 16-position canvas, 0.14–0.67 for a
512-position one depending on how long the other seven proofs are — a factor ~4 between the typical short and
long steps. `none_deep`'s partial `metrics.jsonl` (three epochs) gives a canvas of 151.6 and a content share of
0.204 against `none`'s 0.233: ratio 0.875, which is where its "11% lower training loss" (0.898 at epoch 2)
comes from.

**D1 — the loss by class (T3).** Measured, not assumed: the tail is 85–87% of the denominator and 0.5–0.8% of
the numerator (CE 0.011–0.018 per weight), content is 11–12% of the denominator and 76–79% of the numerator,
pointers 1.9–2.1% of the denominator and 19–23% of the numerator — a pointer position costs ~1.7× a content
position (CE 2.06 vs 1.14 on unseen rows at epoch 100), `<eos>` is cheap (0.35–0.55). The whole number is
therefore `0.12 × content CE + 0.02 × pointer CE + ~0.001`, and the "0.19" everyone has been reading is a
content loss of ~1.14 nats per masked content token with pointers at ~2.1. On a uniform sample of seen rows the same
model reads 0.81 / 1.15 (T3, train1000 at epoch 100, 4 draws) — but those rows are short (mean 31.6 tokens
against val1000's 52.4) and short proofs are cheaper per token, so that 1.54× is mostly length; the
length-matched comparison is D4.

**D2 — the context is read (T5).** With each micro-batch's corruption held fixed, rolling the BASE slots to
the neighbouring row raises the content loss ×1.67 (`none` s1, unseen, epoch 100; ×1.63 on seed 2), rolling
the target ×1.37, rolling both ×2.14 (95% CIs exclude 1 by a wide margin), and the dependence grows
monotonically with training (×1.34 at epoch 10). On seen rows it is stronger still (×2.98 at epoch 100): what
the model memorises is keyed to the presented context. The arms order as their design says they should: the
shown-core arms depend most on BASE (×1.79–1.80, the core constants' statements are in the slots), the
hidden-core arm least (×1.54, a static token carries the constant), `none_deep` the same as `none` at the
epochs both have (×1.35 vs ×1.35 at epoch 40). None of this is the "channel attended and not used" shape.

**D3 — the pointer head knows the slot (T6).** On unseen rows the joint argmax at a masked gold-pointer
position is the gold pointer 0.22 → 0.38 of the time from epoch 10 to 100 (`none` s1), the argmax within the
pointer block 0.32 → 0.48 against a chance of 0.008 (K = 128), the gold slot in the top 3 0.56 → 0.70 and in
the top 16 0.91 → 0.95; every arm sits within 0.01 of `none` at every epoch measured, `none_deep` included.
Teacher-forced, the models emit *some* pointer at 0.50 → 0.61 of gold-pointer positions — the same 0.67 ratio
the stop clause reads at epoch 16 — while the sampled draws emit pointers at 0.014–0.036 of real positions
against a gold 0.12–0.15. The gap between 0.48 top-1 under teacher forcing and the sampled share is the
sampler's, which is the post-mortem's conclusion reached from the other side.

**D4 — length-matched seen rows (T4).** The same probe on 1,000 training rows drawn to val1000's proof-length
histogram, in shuffled order so the 16-row batches mix lengths as val1000's do, at the 4-draw design: content CE
per weight 1.664 / 1.283 / 1.061 at epochs 10 / 50 / 100 against val1000's 1.677 / 1.346 / 1.243. The
generalisation gap is **1.01× at epoch 10, 1.05× at 50, 1.17× at 100** — it opens late and is small; the
uniform sample's 1.20 / 1.30 / 1.54× is the length distribution, not memorisation. The same rows in
length-bin order (every batch length-homogeneous, canvases tight, tail share 0.36 instead of 0.86) read a raw
loss of 0.661 instead of 0.155 at epoch 100 — a factor 4.3 from batch order alone, same rows, same weights,
same corruption seed — and even the per-content number moves 8% (0.979 against 1.061), because a tight canvas
is a length cue the model learned from training's bucketing and the sampler never sees (`keep_proof=False`
at training, full Ly at sampling). Seen rows depend on the context more than unseen ones (both rolled ×2.42
against ×2.14 at epoch 100, length-matched): what is memorised is memorised through the context.

**EMA against raw weights (T7).** Raw weights read 8% higher at epoch 10 and 2% at epoch 100 on unseen rows;
it is a small part of the logged-vs-held-out gap and in the expected direction.

**D5 — the `none_deep` pointer reads (T9).** The stored [S43h] rows give the two seeds the same count to the
unit (2,238 of 3,358 gold-pointer positions, ratio 0.666468…), which read like a reader scoring one checkpoint
twice. It is not: the archived epoch-16 checkpoints differ in 632 of 790 tensors (max |Δ| 1.39), load through
`smoke.load_eval_model` as different raw and EMA weights, the reader re-run on the GPU and on the CPU gives
2,238 for both again, and on the first 48 / 500 / 999 rows it gives 127 vs 123, 1,146 vs 1,155 and 2,236 vs
2,240 — the thousandth row contributes +2 to seed 1 and −2 to seed 2. Two seeds from the same initial weights
(`init_seed = 0`) on the same data are strongly correlated, so an exact tie of two counts near 2,240 is a
~1-in-50 event, not a mechanism. The stored rows stand; what this review adds is that they were checked.
