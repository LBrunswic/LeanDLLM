<!-- EXAMPLE, not a real board pack: the question is invented and BD-018 is not on the
     docket. It is here to show the standard a board slide is held to — a real example
     from a named artifact, every term defined, options priced, what is not claimed.
     Written by board.py deck --scaffold; checked by board.py deck <file>. -->

# Board — BD-018: which tokenizer does the v5e pilot train on?

## BD-018 — The v5e pilot's tokenizer: a new 2k vocabulary, or the one every arm so far used

**The ask.** Does the first corpus_v5e training run use (a) the new `cst2k` vocabulary of 2,048
tokens, or (b) `ms16k`, the 16,384-token vocabulary every arm to date was trained with?

**Where this came from.** The v5e corpus renders Lean types rather than source text, so the old
vocabulary was fitted on a kind of text the new corpus no longer contains. A refit measured a
better fit at a far smaller size. Nothing has been trained on the new vocabulary yet, so choosing
it means the first v5e result cannot be put beside any earlier run.

**Terminology.** `cst2k` — the candidate 2,048-token vocabulary fitted on v5e-style rendered
types. `ms16k` — the 16,384-token vocabulary used by every training run so far. `corpus_v5e` —
the corpus being built now, in which a premise is a rendered type rather than its source text.
pass@32 — the project's ranking key: a target counts as proved if any of 32 sampled proofs
verifies.

**Example.** The same premise as the model sees it under each vocabulary — one real
row from the v5e build, `/data/scmd/shards/corpus_v5e/…` row 41,207:

```
(b) ms16k  : 31 tokens   ▁Continuous ▁Map . ▁comp _ continuous ▁{ f ▁: …
(a) cst2k  : 44 tokens   ▁Cont inuous Map ▁. ▁comp ▁_ ▁cont inuous …
```

So (a) is longer per premise on this row and the whole-corpus figure is not
measured yet — which is the *Not claimed* line below, not a reason to pick (b).

**Options.**

| | what it does | cost | what it buys | what it loses | reversible? |
|---|---|---|---|---|---|
| (a) | re-encode and train on `cst2k` | ~0.5 d re-encode + the run | a vocabulary fitted on the text the corpus has | no comparison with any earlier arm | yes, at the cost of the run |
| (b) | train on `ms16k` | free | every earlier arm is a comparator | trains on a vocabulary fitted on text this corpus does not contain | yes |

**Recommendation.** (b), because the first v5e number is worth more as a comparison than as a
best effort; one finding would change it — an unknown-token rate above a few parts in 10,000.

**Not claimed.** No arm has been trained on either vocabulary over v5e, so both columns are
predictions. The costs are derived from the v5c re-encode, not measured on v5e.
