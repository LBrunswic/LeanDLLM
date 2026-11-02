# yu2020pcgrad — Gradient Surgery for Multi-Task Learning

Tianhe Yu, Saurabh Kumar, Abhishek Gupta, Sergey Levine, Karol Hausman, Chelsea Finn
(Stanford · UC Berkeley · Google Brain · Robotics at Google)
NeurIPS 2020 · arXiv:2001.06782v4 (22 Dec 2020) · fetched 2026-09-18 · `pdf/2001.06782.pdf`

*(Added 2026-09-18, Tier N — P17 round-2. **A closure, not a discovery**: `doc/p16-literature.md`
§3 lists PCGrad as the estimator for reading D1's class cosines and cites it only by arXiv id, with
no bib key, no note and no archived PDF. It is now in the library.)*

## Substantiates

- **`doc/p16-literature.md` §3's D1 reading.** P17's Phase 0 measures the cosine between the `<pad>`
  class gradient and the content/pointer class gradients, and the rule that decides the pad grid
  reads `1 - cos`. The three-condition diagnosis this paper gives — a negative cosine between task
  gradients, PLUS high curvature, PLUS a large gradient-magnitude gap — is the statement that a
  negative cosine ALONE is not evidence of harmful interference. Phase 0's measured `1 - cos <= 4.4e-4`
  even at `w = 0.01` (i.e. cosines essentially 1, no conflict at all) is a null on the first of those
  three conditions, and it is the reason the pad grid was predicted null before it ran.
- **It names the concrete lever if the null ever inverts**: project one gradient onto the normal
  plane of a conflicting one. SCMD's pad-vs-content competition is the closest thing in the project
  to a multi-task objective — two classes in one loss with wildly different mass (91.3% of positions
  carrying 1.2% of loss mass) — so if a future Phase measures a real conflict, this is the published
  remedy rather than a reweighting.

## Verified quotes

> "In this work, we identify a set of three conditions of the multi-task optimization landscape that
> cause detrimental gradient interference, and develop a simple yet general approach for avoiding
> such interference between task gradients." — Abstract

> "We propose a form of gradient surgery that projects a task's gradient onto the normal plane of the
> gradient of any other task that has a conflicting gradient." — Abstract

> "Further, it is model-agnostic and can be combined with previously-proposed multi-task
> architectures for enhanced performance." — Abstract

## Caveats

- **Multi-task supervised learning and multi-task RL** — MultiMNIST, CityScapes, NYUv2, Meta-World.
  Its "tasks" are separate objectives with separate heads; SCMD's pad and content positions share one
  decoder, one vocabulary head and one loss, so the mapping is by analogy and the note says so.
- **SCMD is not currently in the regime the paper addresses.** Phase 0 measured no gradient conflict
  between the classes; this entry exists to support a rule that was applied and returned null, and to
  name the remedy if that ever changes. Nothing here is adopted.
- The method costs a per-task backward pass, which for a two-class split of one loss would roughly
  double SCMD's step time — a cost that must be priced against `references/gpu/notes/optimizations.md`
  before it could be considered.

Quotes re-derive with: `pdftotext -q references/pdf/2001.06782.pdf - | grep -n '<phrase>'`.
