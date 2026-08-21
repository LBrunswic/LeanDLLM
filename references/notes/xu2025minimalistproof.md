# xu2025minimalistproof — A Minimalist Proof Language for Neural Theorem Proving over Isabelle/HOL

Qiyuan Xu, Conrad Watt (Nanyang Technological University), Renxi Wang, Haonan Li (MBZUAI),
Peixin Wang (East China Normal University)
2025 · arXiv:2507.18885 · fetched 2026-08-17 · `pdf/2507.18885.pdf`

## Substantiates

- **The alternative to constraining the output: *shrink* it.** Rather than policing a large,
  idiom-heavy proof language at decode time, Minilang redesigns the language — **10 proof
  operations**, each with clear semantic distinctions — chosen from the reasoning patterns that
  actually appear in informal and mechanised proofs. If the emittable language is small enough,
  syntactic invalidity mostly stops being reachable, and no constrainer is needed. That makes this
  the honest fallback for lane B if the B3 feasibility question comes back negative, and the dossier
  is committed to reporting it as a result rather than a failure.
- **It is the only entry in this tier that measures the *translation* cost of that move**, which is
  what SCMD would actually pay: a rule-based translator from Isar to Minilang converts **~340K
  existing Isabelle proofs at ~85% success**. Applied to SCMD, that number is the shape of the
  question — how much of mathlib's 192,836-example corpus survives a restricted proof language, and
  what happens to the 15% that does not.
- **And it runs the comparison SCMD would need**: two LLMs finetuned to compare performance on
  Minilang versus the original Isar. That is a controlled language-design ablation, which is rarer
  than it sounds and is the design this project would have to copy.
- **Its diagnosis is SCMD's situation stated from outside.** Proof languages carry many syntactic
  constructs and specialised tactics with *no direct counterpart in informal mathematical proofs* —
  a burden for a model that could otherwise reason. SCMD's own `AMBIENT_V1` classification argument
  (the AUTOMATION/STRUCTURAL split measured backwards by 1.65×, `references/lean/OPEN.md` L-1) is a
  symptom of the same sprawl.

## Verified quotes

The diagnosis, abstract:

> "proof languages often contain many syntactic constructs and diverse, specialized proof tactics, which facilitate expert use but have no direct counterpart in informal mathematical proofs. These prover-specific idioms represent an additional burden for LLM-based NTPs that might be otherwise successful in generating informal" — abstract

**The design, and its size**, abstract:

> "this work approaches these challenges from a language design perspective. We look at common reasoning patterns in informal proofs and in existing mechanized proofs, and design Minilang (formally named Isabelle/Minilang), a minimalist proof language that captures these reasoning patterns. In contrast to proof languages (informal and formal) that often feature a large collection of operations with unclear semantic boundaries, Minilang is deliberately kept minimalist" — abstract

> "its core design comprises only 10 proof operations, each with clear semantic distinctions." — abstract

**The translation cost and the comparison**, abstract:

> "We further develop a rule-based translator from Isabelle's proof language (Isar) to Minilang, translating" — abstract

> "existing Isabelle proofs with an" — abstract

> "success rate. Using this translated corpus, we finetune two LLMs to compare machine learning performance on Minilang versus the original Isar" — abstract

## Caveats

- **Scale and setting: Isabelle/HOL, 2025, LLM finetuning.** Isar is a *declarative* proof language;
  Lean 4 is tactic-first with a metaprogramming layer, so "10 operations" has no obvious Lean
  translation and the design work would be new.
- **~85% translation success means ~15% of proofs are lost or altered**, and for SCMD that
  interacts with everything downstream: `corpus_id` would move, the sufficiency guarantee would have
  to be re-established per translated proof, and the gold oracle (1.000 over 200 targets) would have
  to be re-run on the translated substrate. This is a corpus-schema change of the same magnitude as
  the S8b `Lp` move, not a decoder tweak.
- **A restricted language trades expressivity for learnability and the trade is not free.** SCMD's
  own measured ambient floor (GAP-M7-007: a zero-parameter one-word-tactic policy closes 53/200,
  0.2650) shows that Lean's *powerful* tactics are doing a great deal of the work; shrinking the
  language could remove exactly the operations that make targets reachable at all.
- **The paper's own citation block carries a placeholder venue**, so treat it as a preprint.
