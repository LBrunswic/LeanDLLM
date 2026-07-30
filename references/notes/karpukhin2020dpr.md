# karpukhin2020dpr — Dense Passage Retrieval for Open-Domain Question Answering

Vladimir Karpukhin, Barlas Oğuz, Sewon Min, Patrick Lewis, Ledell Wu, Sergey Edunov, Danqi Chen,
Wen-tau Yih · EMNLP 2020 · arXiv:2004.04906 · `pdf/2004.04906.pdf`

## Substantiates
- **whitepaper §7.1 (distractor sampling)** — both the *claim that it matters* and the *tier design*.
  This is the closest methodological precedent in the library for §7.1.

## Verified quotes
> "In practice, how to select negative examples is often overlooked but could be decisive for
> learning a high-quality encoder. We consider three different types of negatives: (1) Random: any
> random passage from the corpus; (2) BM25: top passages returned by BM25 which don't contain the
> answer but match most question tokens; (3) Gold: positive passages paired with other questions
> which appear in the training set." — §3

This independently supports whitepaper §7.1's central assertion ("distractor sampling is the whole
experiment … the single largest risk to the validity of the result") and its tiering maps almost
one-to-one:

| whitepaper §7.1 tier | DPR analogue |
|---|---|
| `random` | (1) Random |
| `retrieval-hard` (BM25 over statement text) | (2) BM25 |
| `sibling` (same file/namespace) | (3) Gold — positives of *other* queries |
| `near-miss` (mutated true dependency) | no DPR analogue — SCMD-specific |

## Caveats
- DPR mines hard negatives to train a **retriever**; SCMD uses them to train a **generator** that
  must ignore them. The transfer is by analogy — evidence that tiering matters, not that these
  specific tiers are optimal for proof assembly.
- The `near-miss` tier has no precedent here and is the one the whitepaper flags as needing REPL
  checking. That is the genuinely novel and riskiest tier.
