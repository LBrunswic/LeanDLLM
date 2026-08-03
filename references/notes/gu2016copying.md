# gu2016copying — Incorporating Copying Mechanism in Sequence-to-Sequence Learning (CopyNet)

Jiatao Gu, Zhengdong Lu, Hang Li, Victor O.K. Li
ACL 2016 · arXiv:1603.06393 · fetched 2026-08-03 · `pdf/1603.06393.pdf`

## Substantiates
- **whitepaper §5.3 — the pointer head, and specifically the ONE-SOFTMAX form SCMD uses.** This is
  the missing precedent. The library already holds `vinyals2015pointer` (a pointer *instead of* a
  vocabulary), `see2017pointergen` (two separate distributions blended by a learned scalar `p_gen`)
  and `merity2017pointersentinel` (a sentinel token gating between two distributions). **SCMD does
  none of those**: its `K = 64` pointer logits are concatenated with the vocabulary logits and
  normalised **once**. CopyNet is the published architecture with exactly that normalisation, and
  it is the only one that says out loud what it costs.
- **R9 — pointer/vocab logit competition.** §3.2's shared `Z` *is* R9's mechanism, stated in 2016
  and named as competition rather than as a risk.

## Verified quotes

> "C OPY N ET predicts words based on a mixed probabilistic model of two modes, namely the
> generate-mode and the copy-mode, where the latter picks words from the source sequence" — §3

> "the instance-specific vocabulary for source X is V" — §3.2 (the union with UNK and X follows in
> set notation)

> "where ψg (·) and ψc (·) are score functions for generate-mode and copy-mode, respectively, and Z
> is the normalization term shared by the two modes" — §3.2

> "Due to the shared normalization term, the two modes are basically competing through a softmax
> function (see Figure 1 for an illustration with example), rendering Eq.(4) different from the
> canonical definition of the mixture model (McLachlan and Basford, 1988)." — §3.2

> "Since the probabilistic model for observing any target word is a mixture of generate-mode and
> copy-mode, there is no need for any additional labels for modes. The network can learn to
> coordinate the two modes from data." — §4, Learning

> "in the source sequence, the copy-mode will contribute to the mixture model, and the gradient will
> more or less encourage the copy-mode; otherwise, the copy-mode is discouraged due to the
> competition from the shared normalization term Z. In practice, in most cases one mode dominates."
> — §4, Learning

> "A closer look (see Figure 3 for example) reveals that the decoder is dominated by copy-mode when
> moving into the subsequence to replicate, and switch to generate-mode after leaving this"
> — §5.1

## What it answers for SCMD

**Question (e) — is there evidence on an output head that competes with an untied pointer head in
one softmax? — is answered "yes, and the competition is the design, not a defect".** Three points
transfer directly:

1. **No mode labels are needed.** SCMD does not have to supervise "this token is a pointer" — the
   shared `Z` makes the gradient do it. That is worth knowing because a pointer-supervision loss is
   the obvious thing to reach for and it is unnecessary.
2. **The gradient on the losing mode is *negative*, not merely absent.** When the target is not
   copyable, copy-mode is actively pushed down through `Z`. SCMD's slots are `K = 64` per example
   and most proof tokens are ordinary Lean syntax, so the pointer head spends most of every step
   being suppressed. **That is the concrete shape of R9**, and it argues for watching the pointer
   head's logit scale during the pilot run rather than only its accuracy.
3. **"In practice, in most cases one mode dominates."** CopyNet's own §5.1 shows the decoder
   switching wholesale into copy-mode inside a copied span and out of it afterwards. For SCMD the
   analogous prediction is that pointer mass concentrates on the token positions that name a
   premise and collapses elsewhere — which is a *testable* diagnostic for the pilot, and a cheaper
   one than pass@1.

**It also names the asymmetry SCMD inherits and `see2017pointergen`/`merity2017pointersentinel` do
not have.** A gated architecture normalises each distribution separately, so the vocabulary head's
calibration is independent of how many pointer slots exist. Under one softmax it is not: SCMD's
`K` is fixed at 64 but the number of *usable* slots varies per example, and every unusable slot is
still a logit inside `Z`. Nothing in the library measures that, and it is the one thing this note
would want measured at P4.

## Caveats
- **2016 RNN encoder-decoder, GRU, embedding 350, hidden 500, vocabulary 3,000–10,000**, on a
  synthetic transduction task, Chinese text summarisation (LCSTS) and single-turn dialogue.
  Everything about the backbone is obsolete; the **normalisation structure** is what is cited here,
  and it is architecture-independent.
- **The copy source is the *input sequence*, indexed by position.** SCMD's pointer targets are
  `K = 64` **slots**, not token positions, and slot order is deliberately meaningless
  (permutation-invariant encoder). The mechanism carries; the addressing does not — CopyNet's
  "selective read" and its location-based addressing (§3.3/§3.4) are precisely the parts SCMD must
  *not* copy.
- **No ablation of one-softmax against a gate.** The paper never trains the `p_gen` variant for
  comparison, and neither does `see2017pointergen` train the shared-`Z` variant. **The choice
  between SCMD's one-softmax and a gated head is unmeasured in the literature**, in either
  direction.
- **`p(y_t, g|·) = 0` for `y_t ∈ X ∩ V̄`** — CopyNet zeroes generate-mode for source words outside
  the vocabulary. SCMD's slot contents are always renderable from the vocabulary, so the two
  pathways genuinely overlap on every token, which is a *harder* competition than CopyNet's.
