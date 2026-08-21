# hu2024minictx — miniCTX: Neural Theorem Proving with (Long-)Contexts

Jiewen Hu, Thomas Zhu, Sean Welleck (Carnegie Mellon University)
ICLR 2025 · arXiv:2408.03350 · fetched 2026-08-17 · `pdf/2408.03350.pdf`

## Substantiates

- **The benchmark whose premise is SCMD's premise, arrived at from the evaluation side.**
  Real-world proving depends on a *wealth of context* — definitions, lemmas, comments, file
  structure — and miniCTX tests proving theorems that depend on **new context not seen during
  training**. SCMD's `novel_premises` split is the same idea imposed on a corpus rather than a
  benchmark, and its 0.049998 rate is what the split guarantees.
- **Its headline finding is a direct argument for lane C.** Conditioning on preceding context —
  by fine-tuning or by prompting — *substantially outperforms* traditional methods relying solely on
  state information, and **this ability is not captured by miniF2F**. Translated into SCMD's terms:
  what the model is shown about the surrounding library matters, benchmarks that hide it will not
  see the difference, and SCMD's premise slots are its only channel for it.
- **NTP-TOOLKIT is the extraction tool this project already pins and does not use.**
  `cmu-l3/ntp-toolkit` sits in Tier D at `64c9047dc53b`, named as prior art for GAP-M2-001's
  environment-name extraction and recorded as unusable under M1's stdlib-only contract. This is its
  paper, and under the maintainer's "ignore contracts" instruction the dossier can finally evaluate
  it on merit.
- **It is also a warning about SCMD's own evaluation.** miniCTX exists because miniF2F could not see
  a real capability difference. SCMD scores pass@k on held-out mathlib targets whose measured
  zero-parameter ambient floor is 0.2650 (GAP-M7-007) — a benchmark-design problem of the same
  family, found by this project in its own harness.

## Verified quotes

The premise and the task, abstract:

> "Real-world formal theorem proving often depends on a wealth of context, including definitions, lemmas, comments, file structure, and other information. We introduce miniCTX, which tests a model's ability to prove formal mathematical theorems that depend on new context that is not seen during training." — abstract

> "miniCTX contains theorems sourced from real Lean projects and textbooks, each associated with a context that can span tens of thousands of tokens. Models are tasked with proving a theorem given access to code from the theorem's repository, which contains context that is needed for the proof." — abstract

**The finding**, abstract:

> "As a baseline for miniCTX, we tested fine-tuning and prompting methods that condition theorem proving on preceding context. Both approaches substantially outperform traditional methods that rely solely on state information. We found that this ability to use context is not captured by previous benchmarks such as miniF2F." — abstract

The tool, abstract:

> "Alongside miniCTX, we offer NTP" — abstract

> "TOOLKIT for automatically extracting and annotating theorem proving data, making it easy to add new projects into miniCTX to ensure that contexts are not seen during training." — abstract

## Caveats

- **Scale and setting: ICLR 2025, LLM fine-tuning and prompting over long file contexts.** The
  models are pretrained language models given repository code in-context; SCMD is a 47M/145M
  from-scratch model given a *presented, sufficient* premise set with a `K`-slot geometry. "Context
  in the prompt" and "premises in slots" are different mechanisms for the same information.
- **The context is raw file text, not a selected set.** SCMD's `BASE` carries a sufficiency
  guarantee (claim C1) that no benchmark in this family provides, so the tasks are not comparable
  and the numbers are not transferable.
- **NTP-TOOLKIT extracts against its own toolchain assumptions.** SCMD pins mathlib `fabf563a` at
  Lean v4.31.0 and its `corpus_id` hashes the source list; any external extractor's output is
  incomparable row-for-row until re-derived at the pin.
- **Archived for the finding and for the tool's provenance**, not as a benchmark SCMD should adopt —
  `[S22]`'s evaluation pin is a separate, already-pre-registered decision.
