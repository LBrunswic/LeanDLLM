# The graph-tokenizer and WL findings — what a controlled ablation says about C0…C4

**2026-08-21, from `GraphTokennizer` @ `942b589`. Report-only. Nothing here moves a gate, no
`[m]` figure is altered, and no candidate is adopted.** The measurements are another project's,
on another task, at another scale; what they are good for is deciding which of
`doc/signature-tokenization-literature.md`'s candidates is worth SCMD's GPU-days and which is not.

**Where the work lives.** `node1:/data/git/GraphTokennizer.git`, cloned at `~/GraphTokennizer` on
node1 and on the laptop. Its own technical report is `doc/techreport/build/gtok-techreport.pdf`
(36 pp, and in the maintainer's Dropbox beside the SCMD editions); the pre-registrations are
`prereg/v1.toml` (the tokenizer matrix) and `prereg/v2.toml` (the k-hop ablation); artifacts are
under `/media/maxbrain/DATA/gtok/` on the laptop.

**What it is.** A spin-off built to answer the `references/SOLUTIONS.md` row *"a depth-k structural
tokenization of a dependent-type term, consumed by a sequence model — nothing"*. It benchmarks 17
tokenizations of mathlib statements (`fabf563a`, the corpus_v2 pin, so the population is SCMD's own)
on a **simplified SCMD task**: premise pointing — TARGET type plus K=16 premise types, names
stripped, size-matched distractors, gold-slot BCE over a bilinear pointer — with a 1.39M-parameter
encoder, V=4096 rows for *every* arm, equal steps, 3 seeds, paired 64-chunk evaluation on frozen
slates. It is SCMD's pointer head in miniature and nothing else: no proof, no diffusion, no verifier.

---

## 1. The candidate menu, measured

`doc/signature-tokenization-literature.md` §3 ranks nine candidates by cost-to-first-measurement and
says of C1 that it is *"the cheapest decision-relevant experiment on the menu, and the outcome is
informative either way"*. Four of them now have a number. MRR on the headline fold, paired against
the named twin, 3 seeds; z from the pooled chunk SE.

| candidate | what it is | file Δ | z | novel Δ | z | verdict |
|---|---|---|---|---|---|---|
| **C0** conclusion keys alone | `discr_d8` vs the text baseline | −0.0413 | −10.6 | −0.0721 | −19.1 | a **complement, not a substitute** |
| **C0 as a channel** | text + depth-8 keys vs text | **+0.0105** | **+3.7** | +0.0042 | +2.0 | **confirmed**, Holm-significant, same sign 3/3 |
| **C4** telescope keys | `discr_tele` vs `discr_d8` | **+0.0414** | **+13.8** | **+0.0454** | **+15.1** | the largest positive effect measured |
| **C4** vs text | `discr_tele` vs the text baseline | +0.0002 | +0.0 | −0.0267 | −10.3 | parity in-distribution, worse out |
| **C1** arity anonymisation | `arity_anon` vs its name-keeping twin | **−0.0374** | **−10.1** | **−0.1093** | **−31.1** | **do not adopt** |

**C0 is a channel, not a representation.** Adding the depth-8 key prefix to the pretty-printed text
is worth +0.0105 MRR and survives a Holm correction over three pre-registered contrasts; *replacing*
the text with it costs −0.0413. The direction the whitepaper's §5.3 hoped for is real, and it is
additive — which is `bechlerspeicher2026lost`'s prediction (complementary tokenizations must be
concatenated because a depth-bounded transformer cannot convert one family into another) confirmed
on Lean terms. Cost: 190 tokens per example against the text baseline's 658, so the standalone code
buys 94% of the baseline's MRR at 29% of the length — a trade the equal-steps frame does not price.

**C4 is the real signal, and SCMD identified it correctly.** The doc calls the telescope *"the
cheapest unexploited signal SCMD has measured"* — 766,826 binders censused and none encoded, because
`#discr_tree_key` runs `forallMetaTelescopeReducing` and discards the hypotheses by construction.
Encoding depth-4 keys per binder recovers **+0.0414/+0.0454** over conclusion-only keys, which is
essentially the whole gap to the pretty-printed text (parity in-distribution at 492 tokens against
658). The `signature_match.py` probe predicted the direction — telescope query 0.1214 gold-in-match
against the conclusion query's 0.0703 — and understated the size.

**C1 is refuted at this scale, and the refutation is one-sided.** Collapsing constants to
`Name/arity` classes (top-64 whitelist kept) costs −0.0374 in-distribution and **−0.1093** on unseen
premises, z = −31. This is the disagreement `references/DISCREPANCIES.md` **I-1** records — four
entries recommending name-invariance against `paliwal2019graphrepr`'s one controlled ablation
(−12.6 points for variable blinding) — resolved in the ablation's favour, and by a wider margin.
I-1's reconciliation still stands and matters: Paliwal blinds *variables*, ENIGMA-anon abstracts
*symbols*, and this arm abstracts **constants**. SCMD's randomised *binder* names are a different
object again, so nothing here says the slot-name randomisation was wrong; it says that abstracting
the constants a statement is *about* removes the signal the model actually uses.

## 2. Why: the name channel dominates, and structure is a null

Four independent measurements of the same factor, each holding the structural encoding fixed and
varying only how constant names are spelled (subword pieces against whole names with rare ones
hashed into 512 buckets):

| structure held fixed | file Δ | novel Δ | z (novel) |
|---|---|---|---|
| first-occurrence prefix | +0.0021 | **+0.0222** | +10.5 |
| nominal prefix | +0.0067 | **+0.0198** | +9.9 |
| de Bruijn prefix | +0.0051 | **+0.0188** | +8.6 |
| hash-consed DAG | +0.0063 | +0.0089 | +4.2 |

And, on the same slates, every structural factor is a null: token **order** (a deliberately shuffled
arm against its unshuffled twin) +0.0004 / −0.0021; **variable discipline** (nominal vs de Bruijn vs
first-occurrence, all three pairings) |Δ| ≤ 0.004 with mixed signs; **structure vs text** at fixed
name scheme −0.0006 / −0.0018; **subterm sharing** +0.0048 / −0.0040, signs mixed.

The pre-registered broken-arm control therefore *fails* — a randomly permuted encoding does not lose
— and the failure is the finding: under masked-mean pooling at 1.4M parameters, premise pointing is
solved from the **multiset** of symbols, not their arrangement.

## 3. The WL measurement — SCMD's open question, answered

`references/SOLUTIONS.md` lists under *"searched, and nothing exists"*: **whether 1-WL's known blind
spots bite on term DAGs**, with the note that it is *"a cheap check … and it is nobody's published
result"*. It is now checked, over a 20,042-statement sample of the 160,332-statement universe
(`reports/v1/geometry.json`):

| code | statements separated |
|---|---|
| 1-WL, height 0 (the bag of node labels — no structure at all) | **0.99095** |
| 1-WL, height 1 | 0.99665 |
| 1-WL, height 2 | 0.99825 |
| 1-WL, height 3 | 0.99835 |
| the pretty-printed string | 0.99795 |

**The bound does not bite.** The blind spots the graph literature worries about are cyclic; term DAGs
are acyclic with sharing, and on mathlib they are almost invisible. Two consequences for SCMD:

- **A bag of labels already identifies a mathlib statement.** Height 0 is a multiset of constants,
  binder kinds and arities with no structure whatsoever, and it separates 99.1%. Structure buys the
  last 0.73 points. That is the same fact §2's nulls report from the training side.
- **The pretty-print is not injective.** Over the whole universe, **147 pp strings carry more than
  one α-class, affecting 329 statements** — systematically, because Lean renders every coercion as
  one arrow (`↑1 = 1`, `↑0 = 0`, `∀ (n : ℕ), ↑↑n = ↑n`). Anything keyed on rendered text conflates
  those; anything keyed on the term does not.

**Separation is not the same as usefulness, and the maintainer's correction is recorded.** A code can
identify every statement in the library and say nothing about how statements *combine*. Measuring
that instead — the mutual information a representation carries about the gold (target, premise)
relation, held out over 90,448 pairs on the frozen slates — gives:

| representation | MI (bits), file | MI (bits), novel |
|---|---|---|
| pretty-print (token Jaccard, length ratio) | 0.0331 | 0.0465 |
| label bag, h=0 (constant Jaccard, size ratio) | **0.0660** | **0.0940** |
| graph (WL h=1,2; shared subterms; heads; first-order matching) | 0.0455 | 0.0624 |
| everything | 0.0761 | 0.1001 |

The graph carries **37% more information about the dependency relation than the pretty-print**, and
the structure-free label bag carries more than either. Structure is a ~10% complement on top of text
plus vocabulary, which is exactly the size of C0-as-a-channel's win.

One number worth carrying into SCMD's own thinking: the relation *"the premise's conclusion
first-order matches a subterm of the target's statement"* — the syntactic form of "this block
applies" — holds for only **4.8% of gold pairs** (against 0.9% for random distractors: a 5× lift on
a rare event). A source-level dependency records that a block was used *somewhere in the proof*, not
that it applies to the stated goal; after the first tactic the object a premise meets is an
intermediate goal the corpus does not store. Any statement-level premise signal is bounded by that.

## 4. Geometry, and whether a GNN is the right consumer

Whole universe, 160,332 statements (`gtok geometry`, `tools/injectivity.py`):

| object | mean | p50 | p99 | max |
|---|---|---|---|---|
| elided term (implicit/instance args and universes dropped) | 46.9 | 40 | 157 | 546 |
| full term, as the kernel holds it | 583.0 | 110 | 7,972 | 1,038,627 |
| depth of the elided term | 12.0 | 11 | 29 | 78 |

**92.0% of an elaborated mathlib statement is implicit content.** And statement size does **not**
grow with mathematical sophistication: against the dependency-poset level (the longest chain in the
premise→target DAG, max 35) the Spearman correlations are −0.077 (elided), −0.057 (full),
−0.078 (depth); from level 1 upward the elided size is flat at ≈41.8 nodes while the full size
*falls* from 526 to 291. Abstraction compresses statements — the complexity migrates into the
constants a theorem names, i.e. into the library graph, not into its own syntax tree.

For a message-passing consumer that reads: size is fine (47 nodes is an ordinary small graph), depth
is marginal (12 mean / 29 p99 against the 2–5 rounds such models use — `alon2020bottleneck`'s
regime), and the 1-WL ceiling is not the binding constraint. The binding constraint is the *library*
graph, which SCMD already holds as `deps.jsonl` and does not use (`SOLUTIONS.md` Tier J, the
`bauer2023mlfmf`/`asher2025leanexplore` row).

## 5. What SCMD might do with this, and what it must not

**Cheap and indicated.** (a) **Encode the telescope.** C4 is the largest measured effect and needs no
Lean pass — `signature_keys.py:87-88` already computes `mkPath` per binder type and keeps only the
length. (b) **Keep the signature as a channel beside the text, never instead of it** — the hybrid
wins, the replacement loses. (c) **Do not anonymise constants**; if a name-invariance experiment is
run anyway, run it against a name-keeping twin at fixed structure, because that contrast is where
the effect lives. (d) The obvious untested cell is **text + telescope keys**, which no arm here
covers and whose components both exist.

**Not indicated.** Sharing-aware codes (C5), tree positional encodings (C8) and learned discrete
codes (C6) target factors this ablation measures as nulls at 1.4M parameters. That is a statement
about this scale and this task, not about SCMD's: `lotz2025scales` is explicit that small-model
tokenizer rankings need not transfer, and a 47M-parameter decoder generating proof text is a
different consumer from a 1.4M-parameter pointer.

**What is NOT claimed.** No gate moves; `config/gates.toml` is untouched by this work. No number here
is an `[m]` for SCMD. The task is premise pointing at K=16 with names stripped, not proof synthesis;
the model is 1.39M parameters, not 47M or 145M; the objective is BCE over a bilinear score, not a
`1/t`-weighted masked diffusion loss; and the evaluation is MRR on frozen slates, not verified
pass@k. Every contrast above is pre-registered in `GraphTokennizer/prereg/v1.toml` with its decision
rule, and the arms still running (the two order-free bag arms, the whole of task M, and the ten-arm
k-hop ladder of `prereg/v2.toml`) may change the exploratory readings, though not the five
Holm-tested rows in §1.
