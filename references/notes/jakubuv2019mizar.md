# jakubuv2019mizar — Hammering Mizar by Learning Clause Guidance

Jan Jakubův, Josef Urban (Czech Technical University in Prague)
CPP 2019 / arXiv 2019 · arXiv:1904.01677 · fetched 2026-08-17 · `pdf/1904.01677.pdf`

## Substantiates

- **The scaling limb of lane I.1: what happens to a hand-crafted structural feature space when the
  library is large.** SCMD's premise universe is 100,853 distinct premises with 110,181 citations,
  and `signature_keys.json` measures a conclusion key path whose p99 is 234 keys and whose max is
  2,649. A naive one-feature-per-distinct-key-triple vocabulary over a library that size is exactly
  the regime this paper reports on, and its answer is **feature hashing** — collapse the feature
  space to a fixed width and accept the collisions, because the alternative is a model too slow to
  use.
- **It is the citation for "the width is a free parameter, and shrinking it is nearly free".**
  That is the empirical claim the review needs when it argues that SCMD can afford a *short*
  signature: 8 or 14 tokens against the 45.094 free positions a premise slot already wastes. The
  paper's finding is that gradient-boosted performance is maintained after significant
  dimensionality reduction — measured in a prover, not in a retrieval index, but it is the only
  large-ITP-library evidence on this axis in the lane.
- **It is also the honest bound on `references/lean/notes/signature-keys.md`'s cost claim.** SCMD's
  key extraction runs at 1,285.8 premises/s with no elaboration; this paper is the reminder that the
  cost that bites is not extraction but *evaluation at inference*, repeated.

## Verified quotes

The scaling problem and its fix, §1:

> "our recent experiments with efficient feature hashing have shown that the very good performance of gradient boosted trees is maintained even after significant dimensionality reduction of the feature set" — §1

> "This opens the way to training learning-based internal guidance of saturation search even on very large ITP libraries, where the hundreds of thousands of handcrafted features would otherwise make the trained guiding systems impractically slow." — §1

The framing of the two arms, §1:

> "designed (handcrafted) clause features. The second method uses end-to-end training of recursive neural networks, thus removing the need for handcrafted features" — §1

Why the feature choice is the decision, §3:

> "Clause features represent a finite set of various syntactic properties of clauses, and are used to encode clauses by a fixed-length numeric vector. Various machine learning methods can handle numeric vectors and their success heavily depends on the selection of correct clause features." — §3

The headline, abstract:

> "We describe a very large improvement of existing hammer-style proof automation over large ITP libraries by combining learning and theorem proving." — abstract

## Caveats

- **Scale and setting: the whole Mizar Mathematical Library, E prover, 2019.** That is the right
  order of magnitude for SCMD's corpus and the wrong task: internal clause selection during
  saturation, scored by problems solved under a time limit.
- **"Maintained even after significant dimensionality reduction" is reported, not tabulated here in
  a form the review can quote as a ratio** — the paper attributes it to prior work ([6] in its own
  numbering) and uses it as a premise. Cite it for the design consequence, never for a number.
- **Feature hashing introduces collisions the review must not wave away.** In a prover a collision
  costs ranking quality that the proof search can recover from; in SCMD a collision between two
  premises' signatures is unrecoverable inside the slot, because nothing downstream re-separates
  them. The transfer is asymmetric and the review says so.
- **No held-out generalisation measurement in SCMD's sense.** The evaluation is bootstrapped over
  the library in proving iterations, so it does not speak to the `novel_premises` or `temporal`
  splits the SCMD corpus is partitioned by.
