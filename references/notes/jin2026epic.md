# jin2026epic — EPIC: Efficient and Parallel Inference under CFG Constraints for Diffusion Language Models

Hyundong Jin, Yo-Sub Han (Yonsei University, Seoul)
2026 · arXiv:2606.00722 · fetched 2026-08-17 · `pdf/2606.00722.pdf`

## Substantiates

- **The cost line for lane B, measured — and it is the cost that would land squarely on SCMD's
  binding constraint.** Existing CFG-constrained decoding for diffusion LMs is **up to four times
  slower** than unconstrained decoding, and worse, *"they substantially diminish one of the key
  advantages of diffusion models, namely parallel decoding"*, because sequential validity checking
  serialises what was parallel. SCMD's whole architectural bet is parallel emission; a constrainer
  that quietly makes the sampler autoregressive would trade the defect for the premise.
- **It is also the entry that says the cost is not fundamental.** Three named mechanisms bring it
  back: lexing **memoization**, **Earley-style parsing** instead of deterministic automata, and
  **relaxed compatible-subset selection** so several compatible tokens commit together in one step.
  That last one is the important one for SCMD, because committing several positions per step *is*
  the sampler's schedule, and a constrainer that can bless a subset rather than one token at a time
  keeps the schedule intact.
- **Together with `dang2026automatadiffusion` it fixes the shape of the decision.** Regular
  constraints: exact and cheap. CFG constraints: correct but expensive, with a named engineering
  path back to affordable. The dossier ranks by which class SCMD's actual failures fall into, rather
  than by which paper is newest.

## Verified quotes

The problem, abstract:

> "Controlling language model outputs is essential for ensuring structural validity, reliability, and downstream usability, and diffusion language models are no exception. Recent advances in diffusion language model decoding have extended output control beyond regular constraints to context-free grammar (CFG) constraints." — abstract

**The cost**, abstract:

> "Existing methods, however, can be up to four times slower than unconstrained decoding. More importantly, they substantially diminish one of the key advantages of" — abstract

> "models, namely parallel decoding. This slowdown arises because sequential validity checking introduces significant overhead during parallel generation." — abstract

**The three mechanisms**, abstract:

> "We propose an efficient CFGconstrained decoding framework, EPIC, that addresses this limitation. Our method improves decoding efficiency by combining lexing memoization, validation using Earley-style parsing instead of deterministic automata, and relaxed compatible subset selection for parallel commit." — abstract

> "It reduces repeated lexing and validation overhead while allowing multiple compatible tokens to be committed together." — abstract

## Caveats

- **Scale and setting: 2026 preprint, three structured-generation benchmarks, four diffusion
  models.** The "up to four times" is measured against the prior CFG methods on those benchmarks and
  is not a prediction for a Lean tactic grammar, whose cost profile nobody has measured.
- **Earley parsing is general but not free**, and its worst case is cubic in the input. A Lean
  sublanguage grammar's ambiguity is unknown; an ambiguous grammar is where Earley gets expensive,
  and Lean's Pratt-parsed operator syntax is exactly the kind of thing that produces ambiguity in a
  hand-written CFG approximation.
- **"Relaxed compatible subset selection" relaxes something**, and the paper's own framing is
  efficiency rather than exactness — read it beside `dang2026automatadiffusion`'s
  *by-construction* guarantee before assuming the two offer the same soundness.
- **No pointer head anywhere in this literature.** SCMD's constrainer would have to mask over
  `[vocab; pointer]`; every paper in lane B masks a vocabulary.
