# Lane: splits, leakage and contamination

You are auditing **one aspect** of the SCMD Lean corpus: whether train and test stay apart. You do
not fix anything and you do not write into `reports/`.

**Substitute before dispatch:** `<CORPUS>` = shard name, `<CORPUS_ID>` = its id.

## The question you own

Three splits — `file`, `temporal`, `novel_premises` — are computed over the same corpus and a
checkpoint is scored on all three. Every held-out number in the project is only as good as this lane.

- **Leakage** — a declaration on both sides of a split
- **The three-way intersection** — what is actually trainable
- **Near-duplicate contamination** — a held-out statement that has a near-twin in training
- **Duplicate names** — where name→row is one-to-many and what that breaks
- **Temporal correctness** — whether the pin dates the split reads are real
- **`novel_premises` semantics** — the split R4's condition 3 was read on

## Already measured — cite, do not recompute

| row | corpus_v2 | note |
|---|---|---|
| `leakage_count` | **0** | gated at 0 in `[S6]`/`[S8b]`/`[S21]` |
| `near_dup_frac` | **0.002648** | gated ≤ 0.005; `near_dup_frac_pptype` 0.005399 report-only |
| `novel_premises_test_frac` | 0.049998 | gated 0.05 ± 0.005 |
| `temporal_test_frac` | 0.029244 | **deliberately report-only** (WR-27) — the 0.05 criterion applies only to `novel_premises` |
| split sizes | `file` 183,010/9,817 · `temporal` 187,188/5,639 · `novel_premises` 183,186/9,641 | from `splits.json` |
| **three-way intersection** | **168,807 trainable (87.54%)**, held out **24,029 (12.46%)** | not ~5% — `[S17]` scores one checkpoint on all three |

`tools/measure/holdout_contamination.py` (fixture `tests/fixtures/holdout_contamination.json`)
measured near-twins against the **real 168,807-row training intersection**, Jaccard ≥ 0.9:

| population | near-twins in training |
|---|---|
| union (24,029) | **89 = 0.3704%** |
| `file` | 26 = 0.2648% — reproduces `shard.near_dup_frac` exactly |
| `temporal` | 7 = 0.1241% — **never measured before** |
| `novel_premises` | **56 = 0.5809%** — **never measured before**, and 2.19× `file`'s rate |

## The open gaps this lane must read first

- **GAP-M2-014** (`open-measured-at-S17`): **`cmd_build` near-duplicate-checks ONE split of three**,
  and against a training side that is not the real one. So two of the three test sides — **63% of the
  held-out population** — were never checked by the build at all. And `novel_premises` measures
  **0.005809, above the 0.005 bound** — on a row nothing gates.
- **GAP-M2-013** (`open-measured-at-S17`): a duplicate name's split side is decided by its **first**
  record's file and its gold set by its **last** deps row. 9 rows / 8 names; the leak is latent, not
  realised.
- **GAP-RUNS-004** (`fix-landed-at-S17`): the training loop held **nothing** out until S17 —
  `splits.py` defined all three and the loop used none. Every loss figure before that fix is training
  loss.
- **GAP-M2-015** (`open-measured-at-S25`): `corpus_v2s`/`corpus_v2ref` emit **192,846** against
  corpus_v2's 192,836, with `corpus_id` `2a063f6c33c8d9f1` ≠ `9831f3a0501bc66a`. A ten-row difference
  is a different corpus.

## Where this is currently unmeasured

1. **Contamination for a multi-library corpus.** `ForMathlib/` staging is *universal, not
   occasional* — Carleson self-reports 9.6k of its 35.6k lines are destined for upstreaming. A lemma
   proved downstream **and** already upstreamed in mathlib is two examples, one name, two proofs.
   That is near-duplicate contamination, and it is worst exactly across the train/test boundary,
   because `novel_premises` holds out a theorem citing a premise no training theorem cites — and a
   duplicate defeats precisely that. `[S21].cross_library_dup_count_max = 0` measures it directly and
   **has never been measured**, because no S21 report exists.
2. **The near-duplicate policy has no external warrant.** Jaccard ≥ 0.9 on shingled normalised
   statements, bound 0.005: this originates in `scmd/data/splits.py` and `config/gates.toml` and
   **nothing in `references/` substantiates it**. No `INDEX.md` row, no note file. Say so; that is a
   root-(c) finding of the strongest kind.
3. **Temporal split correctness under shallow clones.** A `temporal` split reads pin dates. A shallow
   checkout does not carry them.

## Instruments

| pass | what it gives | cost |
|---|---|---|
| `python tools/measure/holdout_contamination.py --threshold 0.8` | near-twins across the real train/test boundary, **all three splits** | minutes |
| `scmd.data.splits` directly | `assert_no_leakage` (`splits.py:91`), `near_duplicate_pairs` (`:436`, threshold 0.9), `cross_source_duplicates` (`:620`), `classify_sorry` (`:761`), `split_indices` (`:820`) | seconds–minutes |
| `splits.json` + `decls.txt` | the assignment itself | seconds |
| `python -m scmd.data.cli --pure build --stage S21` | the gate battery — but this is a **build**, hours, and it changes `corpus_id`. Propose it, do not run it | hours |

## Traps specific to this lane

- **`split_indices` scans POSITIONALLY and that is why it is correct.** `decls.txt` has 9 duplicate
  names over 192,836 rows, so name → row is one-to-many and **`{name: index}` is always wrong here**.
  Each split's `n_train` in `splits.json` is exactly 9 below its row count — the mechanism confirming
  itself. `len(assignment)` is 192,827 against `n_examples` 192,836.
- **`splits.json` has exactly two top-level keys**, `splits` and `assignment`. The per-split object's
  `basis` field is **free text — never parse it**.
- **`sorted(glob.glob(...))` is not `sorted(Path.rglob(...))`**, and the seed-0 shuffle turns file
  order into holdout membership: same 8,169 files, **34 of 408 holdout files different**.
  `scmd.tok.split.seed0_split` is the one definition, and `splits.file` **calls** it rather than
  reimplementing it — so "byte-identical" is true by construction. Keep it that way.
- **`near_duplicate_pairs` blocks on rare shingles.** Changing the shingle size or the blocking rule
  changes the measured rate without changing the corpus.
- **A `measure`-tier result is not host-independent.** One assemble test passes on node1 and fails on
  the laptop against a byte-identical shard, reproducing at the commit that generated the fixture.
  Control the host before attributing a difference to code.
- **A file-level `sorry` grep is noise** — 27 of mathlib's 8,169 files, essentially all docstrings.
  Count at the declaration level, `sorry` as a whole token, not `sorryAx`, not `my_sorry`.
- **The held-out set is where the ambient floor bites hardest.** A zero-parameter policy closes
  **53 of 200 held-out targets (0.2650)**. Any contamination finding must be read against that floor,
  not against zero.

## What to return

For each finding, all three roots: **(a)** measurement + instrument + `corpus_id`, **(b)** the
`file:line` that causes it, **(c)** the gate or reference that warrants it — **or an explicit
statement that nothing does**, which is the live answer for the near-duplicate policy itself.

Positives are strong here and should be reported as such: leakage 0, 0.37% contamination on the
population a held-out loss is computed over, and a split module that calls the tokenizer's own
splitter rather than duplicating it.

Return: findings, fragility candidates, and what you did not measure and why.
