# wu2025alchemy — Alchemy: Amplifying Theorem-Proving Capability through Symbolic Mutation

Shaonan Wu, Shuai Lu, Yeyun Gong, Nan Duan, Ping Wei · ICLR 2025
arXiv:2410.15748 · fetched 2026-08-01 · `pdf/2410.15748.pdf` · code `github.com/wclsn/Alchemy`

## Substantiates

- **whitepaper §7.1 — the `near-miss` tier.** §7.1 says the tier *"has no precedent in that
  literature; it is the novel tier and correspondingly the riskiest"*, where *that literature* is
  DPR's. Correct as written, and it is worth knowing that the **mutation machinery** has precedent
  in the neural-theorem-proving literature, at mathlib scale, on the same object — a mathlib theorem
  statement rewritten by another mathlib theorem.
- **§11 P5 — the forward-saturation generator.** A mathlib-native alternative to `wu2021int`, whose
  narrow algebraic domain §11 already flags as a limit.

## Verified quotes

> "for each candidate theorem in Mathlib, we identify all invocable theorems that can be used to
> rewrite or apply to it. Subsequently, we mutate the candidate theorem by replacing the
> corresponding term in the statement with its equivalent form or antecedent." — abstract

> "our method increases the number of theorems in Mathlib by an order of magnitude, from 110k to
> 6M." — abstract

> "Experimental results demonstrate the effectiveness of our approach, achieving a 4.70% absolute
> performance improvement on Leandojo benchmark. Additionally, our approach achieves a 2.47%
> absolute performance gain on the out-of-distribution miniF2F benchmark" — abstract

The two mutation operators, which are the whole of Φ:

> "we choose two frequently used basic tactics, rw and apply to formulate Φ." — §3.1

> "In the presence of an identity h : a = b or an iff rule h : P ⇐⇒ Q, rw [h] substitutes all
> occurrences of term on the left side of equality in the proof goal with term on the right side."
> — §3.1

## Why this is the *inverse* of the near-miss tier, and why that makes it the sharpest evidence for it

Alchemy's mutants are **provable by construction**. `rw [h]` with `h : a = b` produces a statement
equivalent to the original, and the proof of the mutant is the original's proof with one rewrite
prepended; `apply` produces a statement that *implies* the original. That is precisely what
`scmd/data/nearmiss.py`'s side 3 exists to reject:

> "Near-misses must be REPL-checked to be *not* provably equal to the original, else they are
> silently correct." — whitepaper §7.1

So Alchemy is a 6M-example constructive demonstration that **syntactic mutation of a mathlib
statement lands on an equivalent statement often enough to build a corpus out of it**. The hazard
`nearmiss.py` was built against is not hypothetical and not rare — it is somebody else's headline
result. Cite it as the reason the three-sided check is not over-engineering.

Two structural differences that keep the tiers apart:

- **Direction of acceptance.** Alchemy keeps the mutants that survive `VALID(next state)`; the
  near-miss tier keeps only the ones a bounded battery cannot close. Same generate step, opposite
  filter.
- **Operator families.** Alchemy mutates *by another theorem* (a rewrite that is licensed by
  mathlib), so it never touches a binder. §7.1's operators — `≤`↔`<`, swapped arguments, dropped or
  weakened hypothesis — are unlicensed by construction, which is what makes falsity the common case
  rather than the exception.

## For §11 P5, where it is a genuine option

§11 currently names INT (`wu2021int`) and notes: *"INT's domain is algebraic equalities and
inequalities, so the distribution is narrow relative to mathlib; a 372M model trained predominantly
on synthetic triples risks generalising to synthetic structure rather than to the library."*
Alchemy answers exactly that objection — its seeds *are* mathlib, so the synthetic distribution is
mathlib's own, and it is CPU-only.

It does **not** answer §11's second objection, and the note is the same one INT gets:

> "because forward saturation makes `BASE` sufficient *by construction*, it never exercises the
> distractor-discrimination skill §7.1 identifies as the whole experiment" — whitepaper §11

An Alchemy mutant arrives with a proof and therefore with a dep set, so `BASE` is free and correct;
the distractor tiers still have to be layered on top. What it buys is target diversity, not
supervision for the thing SCMD is testing.

## Caveats

- **Cost.** Their own limitations section: *"Despite the CPU-only nature of our algorithm, the cost
  of synthesizing remains huge."* The invocable-theorem search is a per-candidate × per-premise REPL
  loop — the same shape as S3's 100-minute corpus pass, but quadratic in the seed set rather than
  linear.
- **Two operators only.** *"We only define two symbolic rules (using two tactics) to synthesize new
  theorems … which affects the diversity and quality of synthetic data."*
- **The gains are small and on a fine-tuned AR prover** — 4.70% LeanDojo, 2.47% miniF2F, on a
  continual-pretraining + SFT recipe. Nothing here transfers to a from-scratch masked-diffusion
  budget, and P5 remains gated on P3 clearing.
- **Not a dependency and not a Tier D read for S7.** The repo is pinned in `INDEX.md` for the P5
  decision. `nearmiss.py`'s operators are unlicensed mutations, which Alchemy's code does not
  implement, so there is nothing to import even if importing were allowed.
