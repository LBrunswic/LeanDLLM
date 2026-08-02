# P1 — grounding

## Whitepaper sections that bind

| § | what it constrains |
|---|---|
| §3.1 | source-level dependency resolution; the under-specified `d₁…dₙ` that `Canonicaliser` pins via `simp?` — **amended at S3** |
| §3.2 | the corpus tables. v1's figures are a **regex over source lines, not a count of declarations**; §3.2 now carries v2 tables beside them |
| §3 | the sufficiency guarantee, and the `B ∪ A` clause that makes `verify()`'s stage 2 necessary |
| §7 step 3 | extraction → canonicalisation → dep resolution as once-only work |
| §9 | "verified pass@k" — which is only the intended metric if admissibility is checked |
| Appendix A | the over-count bug, and the prediction that a REPL extractor tightens the regex baseline |

## Lean knowledge base — the notes that ground this phase

`references/lean/INDEX.md` first. Then, by stage:

| note | grounds | probes |
|---|---|---|
| [infotrees](../../references/lean/notes/infotrees.md) | S2's extraction; GAP-M4-001; GAP-M1-002 | `T-infotree-original-drops-roots`, `T-infotree-full-keeps-roots`, `T-tactic-spans-are-nested` |
| [names-and-visibility](../../references/lean/notes/names-and-visibility.md) | `deps.py`'s `resolve`; `verify.py`'s admissibility | `E-protected-open`, `E-dotted-decl-opens-namespace`, `E-private-name-mangling` |
| [kernel-and-axioms](../../references/lean/notes/kernel-and-axioms.md) | `verify.py`'s `axioms_ok`; `AMBIENT_V1.axioms` | `K-native-decide-axioms`, `K-sorry-axioms` |
| [ambient-reach](../../references/lean/notes/ambient-reach.md) | §3's `A`; **R3**; `canon.py` | `K-default-simp-set-size`, `K-decide-constant-use` |
| [sufficiency-source-vs-kernel](../../references/lean/notes/sufficiency-source-vs-kernel.md) | **R7**, §3's guarantee, R1/R3's reading | `K-print-axioms-is-not-a-constant-closure`, `K-theorem-values-are-opaque-by-default`, `K-elaborator-introduces-unwritten-constants` |
| [tactic-framework](../../references/lean/notes/tactic-framework.md) | `canon.py`'s battery; S15's repair | `T-unknown-tactic-is-a-parse-error`, `T-first-commits-on-progress`, `T-simp-alone-cannot-close-it`, `T-first-with-done-backtracks` |
| [constantinfo](../../references/lean/notes/constantinfo.md) | GAP-M2-001; `NameUniverse` | `E-constantinfo-variants`, `E-constantinfo-census` |
| [generated-declarations](../../references/lean/notes/generated-declarations.md) | GAP-M2-001 — the 9,328 typeless premises | `E-generated-recursor-has-no-source`, `E-equation-lemmas-are-lazy` |

**Open, and deliberately unresolved:** `references/lean/OPEN.md` **L-1** — eleven tactics in
`STRUCTURAL_TACTICS` meet `AUTOMATION_TACTICS`' own stated criterion. Whether it matters is one grep
and is not being run: a knowledge base does not silently retune a frozen `A`.

## External references

| key | binds | local |
|---|---|---|
| `yang2023leandojo` | §1.1; the `novel_premises` split definition consumed at P3 | [notes](../../references/notes/yang2023leandojo.md) · [pdf](../../references/pdf/2306.15626.pdf) |
| `zhu2025premise` | §1.1, §9 — the 43.0% LeanHammer calibration line, with both of §9's qualifications | [notes](../../references/notes/zhu2025premise.md) · [pdf](../../references/pdf/2506.07477.pdf) |
| `leang2026pythagoras` | §6's tactic-granular masking, which is why span extraction must be exact | [notes](../../references/notes/leang2026pythagoras.md) · [pdf](../../references/pdf/2606.12594.pdf) |

## Gap ledger

| gap | state | note |
|---|---|---|
| **GAP-M1-001** | closed at S1 | timeout abandoned a reader thread on shared stdout |
| **GAP-M1-002** | ledger says `open`, code says fixed | `scmd/lean/tactics.py` implements it; the record was never updated at S2. **Settle the record; do not re-implement.** Recorded in `reports/S0-M0-harness.md`. |

Ledger files: `reports/gaps/S4.json` onward. S1–S3 opened no ledger of their own; their gaps are
recorded in `reports/S0-M0-harness.md` and in the stage reports.

## Re-derivation

```bash
SCMD_TIERS=unit,cpu,lean make test
python -m scmd.lean.cli deps-summary            # S3 headline figures, no Lean toolchain
python -m scmd.lean.cli selfcheck --with-lean   # true clean, false not-clean, sorry visible
make lean-probes                                # ~8 s, one session; regenerates the probe fixture
python tools/scoreboard.py emit --module M1 --stage S3
```

Measurement scripts: `tools/measure/nonelab_audit.py` (the 177-file partition),
`tools/measure/dot_on_local_rate.py` (0.49% corpus-wide).

## Reuse provenance

`scmd/lean/repl.py` is vendored from `/home/maxbrain/LeanAI/benchmark/lean_repl.py`. The wire
contract is `/home/maxbrain/LeanAI/deps/tools/repl/REPL/JSON.lean`:
`CommandOptions{allTactics, infotree}`, `Tactic{pos, endPos, tactic, usedConstants}`, `File{path}`.

`/home/maxbrain/LeanAI/harness/tools.py` (`ToolBus`) is **explicitly not reused** — it is built
around a per-target answer-key denylist SCMD has no analogue for, and is one-target/one-session
where a pool is needed. Every `harness.tools.ToolBus` reference in the whitepaper is rewritten to
`scmd.lean.*` in v1.2.
