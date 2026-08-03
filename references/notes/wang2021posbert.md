# wang2021posbert — On Position Embeddings in BERT

Benyou Wang, Lifeng Shang, Christina Lioma, Xin Jiang, Hao Yang, Qun Liu, Jakob Grue Simonsen
(University of Padova · Huawei Noah's Ark Lab · University of Copenhagen)
ICLR 2021 · **no arXiv preprint** · fetched 2026-08-03 · **no archived PDF** (see *Provenance* below)

## Substantiates
- **whitepaper §5.1/§8.1 — "which positional scheme for a bidirectional stack".** This is the paper
  the second G.2 pass named as *"the one real hole left in this lane"*: **13 position embeddings
  benchmarked inside one bidirectional MLM pre-training setup at 110M parameters**, on 11 tasks.
  Every other positional comparison the library holds is either causal (`kazemnejad2023nope`),
  encoder–decoder MT (`shaw2018relative`), a single swap (`su2024roformer`), or a synthetic
  length-generalization suite (`ruoss2023randomized`). This one is SCMD's stack type and SCMD's
  objective family, with all thirteen arms trained in the same codebase.
- **§5.2 — the size of the within-slot position table.** `Lp = 80`; the paper measures how far the
  usable positional signal actually reaches in a bidirectional encoder, and what the fully-learnable
  table buys that a `D/2`-parameter sinusoidal parameterisation does not.

## Provenance

**There is no arXiv version** (the second pass checked the arXiv API; re-checked 2026-08-03). The
camera-ready lives on OpenReview at `openreview.net/forum?id=onxoVA9FxMw`, and both
`openreview.net/pdf?id=onxoVA9FxMw` and the content-hash endpoint
`openreview.net/pdf/be0283e323f1b118c975dbc46f7f75c59b467fe0.pdf` now return **HTTP 403
`ChallengeRequiredError`** to `curl` under any user agent — as do `api.openreview.net` and
`api2.openreview.net`. The copy quoted here was retrieved from the Wayback Machine and is
reproducible:

```
curl -sL -A "Mozilla/5.0" -o w.pdf \
  "https://web.archive.org/web/2022id_/https://openreview.net/pdf?id=onxoVA9FxMw"
curl -sL -A "Mozilla/5.0" -C - -o w.pdf \
  "https://web.archive.org/web/2022id_/https://openreview.net/pdf?id=onxoVA9FxMw"   # resume: the
# archive serves the first 1,048,576 of 2,226,221 bytes on the first request
```

21 pages, `pdfTeX-1.40.20`, `CreationDate 2021-03-02`, header "Published as a conference paper at
ICLR 2021". It is **not** archived under `references/pdf/` because that directory is keyed by arXiv
id (`test_every_archived_pdf_is_claimed_by_a_bib_entry`); the key therefore joins `NO_PDF`, the same
idiom as `clune2024duper` and `carneiro2019leantt`. Quotes below were verified against the retrieved
file with the `test_refs_quotes.py` normaliser.

## Verified quotes

> "An empirical evaluation of seven PEs (and their combinations) for classification (GLUE) and span
> prediction (SQuAD) shows that: (1) both classification and span prediction benefit from
> translation invariance and local monotonicity, while symmetry slightly decreases performance;
> (2) The fully-learnable absolute PE performs better in classification, while relative PEs perform
> better in span prediction." — abstract

> "We benchmark 13 PEs (including APEs, RPEs, and their combinations) in GLUE and SQuAD, in a total
> of 11 individual tasks." — §1

> "All models have about 110M parameters corresponding to a typical base setting, with minor
> differences solely depending on the parameterization in Tab. 1." — §4

### The result that matters for SCMD's §5.1: the learned table is not beaten in the classification-like regime

> "Tab. 3 shows that the fully-learnable APE (a.k.a, BERT-style APE) performs well in GLUE. No PE
> variants, especially BERT with solely APEs or RPEs, notably outperform the fully-learnable APE."
> — §5.1

GLUE mean over 9 tasks (Table 3), 5 runs each:

| PE | GLUE mean ± std |
|---|---|
| BERT **without PE** | 76.6 ± 0.41 |
| **fully learnable (BERT-style) APE** | **82.2 ± 0.30** |
| fixed sin. APE | 80.5 ± 0.71 |
| learnable sin. APE | 80.6 ± 0.29 |
| fully-learnable RPE | 81.7 ± 0.31 |
| fixed sin. RPE | 81.8 ± 0.53 |
| learnable sin. RPE | 82.2 ± 0.40 |
| fully learnable APE + learnable sin. RPE | **82.5 ± 0.44** |
| learnable sin. APE + fully-learnable RPE | 80.8 ± 0.44 |

**The spread across twelve real schemes is 80.5 → 82.5, i.e. 2.0 points, and the learned absolute
table is inside 0.3 of the best.** Against that, removing position entirely costs **5.6 points**.

> "Removing PEs (BERT without PE) dramatically decreases performance in SQuAD V1.1 and V2.0, and
> slightly harms performance on GLUE, showing that PEs are more important in SQuAD than GLUE." — §5.1

SQuAD V1.1 F1: **36.47 ± 0.19 with no PE against 89.44 ± 0.08** for the learned table. Span
prediction is where RPEs win — 90.50 (fully-learnable RPE), 90.72 (learnable sin. APE +
fully-learnable RPE) — every RPE arm marked significant at p < 0.05 against the learned APE.

### How far the positional signal actually reaches

> "Monotonicity holds locally in a small neighboring window (usually in 5-20 offsets) for all PE
> variants" — §6.2

> "This shows that BERT models generally are not sensitive to longer-distance attendance patterns,
> also evidenced by the fact that performance in downstream tasks correlates more highly with
> monotonicity in middle-distance offsets" — §6.2

> "it is monotonous when m is roughly between 0 and 50, indicating that it can only strictly perceive
> a maximum distance of 50 and it is insensitive to faraway distances" — §3.1, on fixed sinusoidal PEs

**Third independent confirmation of `shaw2018relative`'s clipping-distance result** (`k = 2` already
at the plateau) and `haviv2022nopos`'s: the usable positional signal in a bidirectional stack spans
single-digit to low-tens of tokens. `Lp = 80` is at or beyond the edge of that window.

### The parameter-scale column, which is the cheap-arm argument

Table 1 lists each scheme's parameter cost (`L` = max positions, `D` = model width):

| PE | parameter scale |
|---|---|
| fully learnable APE | **L × D** |
| fixed sinusoidal APE | 0 |
| **learnable sinusoidal APE** | **D/2** |
| fully learnable RPE | L × D |
| fixed sinusoidal RPE | 0 |
| learnable sinusoidal RPE | L |

At SCMD's `Lp = 80`, `d = 512`: the learned table is **40,960** parameters; the learnable sinusoidal
APE is **256**, and it is the arm that best satisfies all three of the paper's properties.

### Why the learned table wins anyway — and it is a fact about `[CLS]`, not about position

> "Fully learnable APE generally performs worse in translation invariance (see the 4-th column) as it
> has to deal with the unshiftable [CLS] which is always in the first position." — §4.2.2

Table 2, translation-invariance indicator (lower is better): BERT-style APE scores **0.5030 with
`[CLS]`/`[SEP]` counted and 0.0143 without** — a 35× difference, better than every other APE on the
second measure and far worse on the first.

> "the fully learnable APE satisfies translation invariance better than other APEs, showing that the
> fully learnable APE can flexibly deal with both special tokens and normal positions" — §4.2.2

> "The results show that violating monotonicity in relatively-small offsets (e.g., 20) and
> translation invariance is harmful since it is negatively correlated to the performance on …
> GLUE and SQuAD. However, violating symmetry (and direction-balance) is slightly beneficial."
> — §6.1 (a footnote marker and a page break fall inside the sentence)

## Caveats
- **Every arm starts from the `bert-base-uncased` checkpoint** and re-trains after swapping the PE
  module ("The pre-trained 'BERT-base-uncased' checkpoint (Devlin et al., 2018) is used to train by
  replacing the original absolute PE module with a new PE variant", §4), for 5 epochs at length 128
  then 2 at 512, on BooksCorpus + Wikipedia. This is **not** from-scratch pre-training; the word
  embeddings and most of the stack carry information learned under a learned absolute table, which
  plausibly favours that arm. The paper says the APE baseline "is also further trained in the same
  way", so the comparison is fair *between arms* but is not a clean from-scratch ranking.
- 110M, 16 GB of natural language, English. SCMD is 47M/145M on 31.6M tokens of Lean.
- GLUE and SQuAD are **finetuned** evaluations. Nothing here measures a generation metric, which is
  what R4 gates on, and `tay2022scale` is the library's own warning that the two can invert.
- The paper's three properties are its own proposal, not a standard; the correlation analysis in §6.1
  is over **12 points** (12 PEs, one per point), so a Pearson coefficient there is descriptive.

## What it settles for SCMD

1. **Q1 answered, and it does not move SCMD off the learned absolute table.** In the only
   thirteen-way comparison run inside a bidirectional masked-LM pre-training setup, the fully
   learnable absolute PE is within 0.3 of the best scheme on the classification-style metric and is
   never *notably* outperformed. The G.2 second pass's F4 already concluded "nothing supports moving
   SCMD off the learned absolute table" from indirect evidence; this is the direct evidence, and it
   agrees. **`[S9.thresholds]` can pin the learned table without an arm.**
2. **But the reason it wins is a mechanism SCMD has too, and the whitepaper should say so.** The
   learned table's advantage is entirely its ability to special-case an *unshiftable* first position
   (`[CLS]`) that violates translation invariance. **SCMD's slot has exactly that structure**: the
   randomised premise name occupies the head of every `Lp = 80` field, at a fixed offset, in all 64
   slots and all 192,836 examples — a far stronger and far more repeated positional regularity than
   `[CLS]`. So the one thing the learned table is measured to be good at is the one thing SCMD's slot
   layout demands. That is a *positive* argument for the current design, not merely an absence of a
   negative one.
3. **The cheap arm is `learnable sinusoidal APE`, not RoPE, and it is not worth running.** It costs
   `D/2 = 256` parameters against 40,960 and satisfies the properties better — but it loses 1.6 GLUE
   points to the learned table (80.6 vs 82.2), and its wins are all on span prediction, whose
   defining feature (an *unshiftable* answer offset in a long passage) SCMD does not have. Combined
   with (2), **the 40,960 parameters buy the special-casing SCMD needs; save the arm.**
4. **It bounds `Lp` from a direction §5.2 has not considered.** The usable positional signal is
   5–20 offsets, and fixed sinusoidal PEs "can only strictly perceive a maximum distance of 50".
   `Lp = 80` therefore contains positions the model cannot distinguish by distance at all. This does
   not argue for a smaller `Lp` — the budget is set by a coverage gate on premise length, not by
   attention range — but it does say the *marginal* positions 50…79 carry position information the
   architecture cannot use, so if `Lp` is ever cut for throughput the quality cost is smaller than a
   token-count argument suggests.
