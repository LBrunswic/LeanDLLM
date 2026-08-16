# Lane: labels and dependency truth

You are auditing **one aspect** of the SCMD Lean corpus: whether the supervision is *true*. You do
not fix anything and you do not write into `reports/`.

**Substitute before dispatch:** `<CORPUS>` = shard name, `<CORPUS_ID>` = its id.

## The question you own

Every example asserts three things at once: that `BASE` is **sufficient** (a proof of `TARGET` exists
using only `BASE` + ambient `A`), that the gold proof's premise citations are **labelled** at the
right positions, and that the premises cited are the ones the proof actually **uses**. Each can be
false independently and none of them is visible in a string metric.

- **Dependency extraction** — does `deps` contain exactly the source-level premises the proof cites?
- **Pointer labels** — does every gold citation in the proof carry a pointer label at its occurrence?
- **Sufficiency** — is every cited premise present in that row's `BASE`?
- **Admissibility** — where is the `outside_base` boundary, and what does the verifier let through?
- **The ambient set `A`** — what does a proof reach *without* occupying a `BASE` slot?

## Already measured — cite, do not recompute

- `sufficiency_frac = 1.0` and `leakage_count = 0`, gated at `[S6]`/`[S8b]`/`[S21]`; measured 1.0/0.
- `render_exact_frac = 1.0` over the 135,672 blocks carrying a premise, of 196,929 parsed.
- gold-proof oracle **1.000** over 200 targets; `repl_clean_canonical_frac` 197/200 → 1.0 at S15.
- mean `|deps|` **2.5955**, K=64 coverage **0.99985**, zero-dependency **25.8%**,
  elaborator-confirmed **84.4%**, local hypotheses in `deps` **0**.
- **`verified` is three conjuncts**: `closed ∧ admissible ∧ axioms_ok`. `native_decide` is clean,
  error-free and `sorry`-free — only `#print axioms` sees it.
- **The default simp set is 97,393 lemmas** — 27% of the 358,640-name premise universe, reachable by
  one admissible token *without occupying a `BASE` slot*. A `simp` proof naming zero premises
  consumes 16 constants; proved explicitly, 2. That is **R7**, measured.

## The open gaps this lane must read before measuring anything

| gap | state | what it says |
|---|---|---|
| **GAP-M4-002** | `open-measured-at-S17` | **4,620 rows carry gold slots and zero pointer labels** — 19,748 of 429,538 gold slots (4.60%) unpointed |
| **GAP-RUNS-008** | `open-measured-at-S16` | 6.60% of parsed blocks have a gold proof citing a premise their own `BASE` lacks; **76.5% of that mass is GAP-RUNS-009**, and over the population S3 extracted the rate is **1.67%** |
| **GAP-RUNS-009** | `fix-implemented-at-S17-preflight-refused` | **14,025 of 196,929 parsed blocks have no deps record at all** — `iter_blocks` selects on the elaborator's `is_thm` while dependency extraction covered source-keyword `parsed_pairs`, so an `instance` ships with `BASE = ∅` while its gold proof cites real premises |
| **GAP-M2-010** | `open-filtered-at-S8b` | 1,095 position-impossible deps (958 self-citing + 137 citing an own-module premise declared at or below the target), filtered from S8b onward |
| **GAP-M1-006** | `fix-written-inert-at-S17` | stage-1 admissibility reads a `where`-clause field definition head as a term reference |
| **GAP-M1-005** | `open-disclosed-at-S17` | `prepare_targets` slices the local mathlib bytes with no consistency guard against `stmt_source` |
| **GAP-RUNS-005** | `open-measured-at-S16` | the gold control does not read 1.0 — **every `pass@1` sits under a harness ceiling of 0.915** (366/400) |

**GAP-M4-001 is CLOSED** (`closed-at-S15`) but its mechanism is the single best example of this
lane's hazard, so read it: `dep_occurrences` matched a premise by TEXT, so it also matched an
identifier that is not a term reference — `| one =>` became `| Submonoid.one =>`, and Lean answers
*Invalid alternative name*. **`render_exact_frac` stayed 1.0 throughout.** The string property was
never at risk; the *meaning* was.

## Instruments

| pass | what it gives | cost / host |
|---|---|---|
| `python tools/measure/missing_gold.py --all` | gold proofs citing a premise their `BASE` lacks, incl. the `correct_but_inadmissible` class | minutes, CPU |
| `python tools/measure/unconfirmed_audit.py` | classifies deps `usedConstants` does not confirm — separates "unfired `simp` argument" from extractor defect | minutes, **Lean** |
| `python tools/measure/dot_on_local_rate.py` | corpus-wide dot-notation-on-a-local rate (0.49%, superseding a 14-file sample) | fast |
| `python tools/measure/premise_axioms.py` | does any cited premise rest on an axiom outside `A`'s allowed three | minutes, **Lean** |
| `python -m scmd.eval.cli oracle --n 200` / `--corrupt` | gold must verify 1.000, corrupted 0.000; writes nothing | minutes, **Lean** |
| `python -m scmd.lean.cli deps-summary` | re-derives S3's rows from `deps.jsonl` | minutes, no Lean |
| `python tools/measure/field_head_floor.py` | cost of repairing the `where`-field-head rule (GAP-M1-006) | ~2 min |

## Traps specific to this lane

- **`deps.jsonl` has NO `confirmed` key** — only the count `n_confirmed`. The uncertain set is
  `ambiguous ∩ unconfirmed`, **never** "ambiguous minus confirmed". Both `scmd/data/build.py` and
  `scmd/tok/corpus.py` carry the warning in comments.
- **And `deps_v3` — the authoritative directory — does not carry `ambiguous`/`unconfirmed` at all.**
  `deps_v3b` and `deps_v3n_ctrl` do. `deps_carry_uncertainty()` in `scmd/tok/corpus.py` is the probe;
  call it before assuming a key exists.
- **`n_failed: 0` means every file produced a record, not that every file elaborated.** The other
  field is `n_files_ok`, and the two differ by 173.
- **The cheap verifier stage may only reject what it can justify.** It has no `usedConstants`, so it
  defers on an ambiguous name; its lexer must skip comments and dot-notation on a term, or it rejects
  correct proofs for premises that exist only in prose.
- **A declaration's context is a CHAIN, never per target.** One file's target contexts are nested, and
  the REPL retains every environment it creates. Elaborating the full prefix per target took node1
  from 90 GB available to 2 and had to be killed.
- **`set_option … in` / `open … in` / `variable … in` NEST the declaration**, and the wrapper text is
  load-bearing: a proof that only elaborates under `set_option maxHeartbeats 400000 in` will not
  verify without it. That is why `prefix_source` is kept and re-emitted.
- **`private` declarations are legitimate TARGETs and never premises** — no other module can cite
  them. 2,736 of them are in the corpus.
- **A per-step ratio over a rare class is noise.** Gold pointer tokens are ~0.6% of scored positions;
  read a bucketed series, never one row.

## What to return

For each finding, all three roots: **(a)** measurement + instrument + `corpus_id`, **(b)** the
`file:line` that *causes* it, **(c)** the gate or reference that warrants it, or an explicit
statement that nothing does.

Positives count. "Local hypotheses in `deps`: 0, and the `do_not_proceed_if` that guards it is live"
is a finding, and so is the two-independent-passes agreement on 429,538 citations.

Flag fragility candidates aggressively — this lane owns most of them. The archetype: code whose edit
changes what `BASE` means while every string and count metric stays put.

Return: findings, fragility candidates, and what you did not measure and why.
