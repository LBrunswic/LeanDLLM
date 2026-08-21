# aniva2024pantograph — Pantograph: A Machine-to-Machine Interaction Interface for Advanced Theorem Proving, High Level Reasoning, and Data Extraction in Lean 4

Leni Aniva, Chuyue Sun, Brando Miranda, Clark Barrett, Sanmi Koyejo (Stanford University)
ITP / CADE 2025 · arXiv:2410.16429 · fetched 2026-08-17 · `pdf/2410.16429.pdf`

## Substantiates

- **The direct alternative to the substrate every M1 figure in this project rests on.** SCMD drives
  the community REPL pinned at `0cc6026`, and `scmd/lean/__init__.py` declares M1 *"the only module
  that talks to Lean"*. Pantograph is an API and REPL for Lean 4 built expressly as a
  machine-to-machine interface rather than a human one, with the stated goal of supporting training
  and evaluating theorem-proving agents.
- **Its three claimed capabilities map onto three things SCMD does by hand.** (1) It supports
  **proof sketching** — holes finished by automation — which is the shape of §6's repair loop and of
  the `sorry`-boundary work in `shen2026snapshotting`. (2) It enables **search algorithms such as
  MCTS** over the proof state, which SCMD deliberately does not do but P12's sampler policy is
  adjacent to. (3) It *"fully supports essential data extraction tasks"*, naming before- and
  after-goal states of tactic executions as things *usually not* available — and SCMD's
  `scmd/lean/tactics.py` reconstructs tactic spans from the REPL's `tactics` array with three
  documented hazards (positions are 1-indexed line / 0-indexed **codepoint** column; spans nest and
  are sometimes emitted twice; the `tactic` text is not a source slice, 0 of 27 multi-line cases
  byte-exact).
- **The stated motivation is that the LSP is the wrong interface for machines**, which is the same
  conclusion SCMD reached from the other direction when it vendored a REPL rather than driving the
  language server.
- **It bears directly on the highest-value M1 hole, GAP-M7-003**: `Verdict` carries neither an error
  position nor tactic spans, and that is what blocks §6's verifier-guided repair — i.e. claim **C3**,
  one of the three the project rests on. Before- and after-goal states per tactic are precisely the
  missing payload.

## Verified quotes

What it is and why, §1:

> "proof assistants and machine learning systems. In this paper, we introduce Pantograph," — §1

> "an API and Read-Eval-Print Loop (REPL) for Lean 4, whose primary goal is to provide a convenient interface for training and evaluating theorem proving agents." — §1

**The motivation** — the LSP is a human interface, §1:

> "The main motivation for creating Pantograph is to overcome the limitations of the interface provided by the Lean 4 Language Server Protocol (LSP), which is the standard interface provided for interactive use by a human user." — §1

> "to extract tactic training data from the LSP interface or sketch out a proof to be finished by automation tactics. In contrast, Pantograph is designed from the ground up as an efficient and convenient interface for machine (and especially" — §1

The capabilities, abstract and §1:

> "efficient proof search via powerful search algorithms such as Monte Carlo Tree Search. In addition, Pantograph enables high-level reasoning by enabling a more robust handling of Lean 4's inference steps." — abstract

> "an illustrative use case: using machine learning models and proof sketches to prove Lean 4 theorems." — abstract

> "enables more powerful search algorithms such as Monte Carlo Tree Search" — §1

**The data-extraction claim** — the payload GAP-M7-003 lacks, §1:

> "Pantograph fully supports essential data extraction tasks (e.g., it can extract the before- and after-goal states of tactic executions, which are usually not" — §1

## Caveats

- **Scale and setting: a system-description paper, 2024–2025, with a draft-sketch-proof
  demonstration on miniF2F.** There is no throughput comparison against the community REPL that this
  project could quote, so "faster" is a claim the dossier must not repeat as a measurement.
- **Adopting it would move every M1 measurement.** The REPL commit is a frozen pin checked by
  `schemas.py:57-63`; `verify.py`'s two-stage verifier, the gold-oracle 1.000, the corpus
  extraction's `infotree: "full"` behaviour, `env_cache`'s header keying and the whole `pool.py`
  memory model are all properties of *that* substrate. Under the maintainer's "ignore contracts"
  instruction this is not a veto, but it is the single largest re-measurement bill in the dossier
  and the entry states it plainly.
- **Written in Lean 4 rather than Python**, which removes SCMD's ability to patch its own client
  behaviour — GAP-M1-001's poison-on-timeout guard, the size-scaled timeouts, `HeavyGate`, and the
  interleaved scheduling that fixed a measured deadlock (57 files in 13 minutes at 91 GB of 94) all
  live on SCMD's side of the boundary today.
- **Version drift is the standing hazard.** SCMD pins Lean v4.31.0 and mathlib `fabf563a`;
  `repl.py:264` already records that the community REPL's `master` does not compile at that
  toolchain. Any third-party Lean-side tool inherits the same fragility, and the dossier notes it
  once for the whole lane.
