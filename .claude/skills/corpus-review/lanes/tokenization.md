# Lane: tokenization and recovery

You are auditing **one aspect** of the SCMD Lean corpus: whether text survives the round trip, and
whether what the model would emit can still be checked by Lean. You do not fix anything and you do
not write into `reports/`.

**Substitute before dispatch:** `<CORPUS>` = shard name, `<CORPUS_ID>` = its id.

## The question you own

Lean 4 is **indentation-sensitive**, so tokenization is not a compression question here — it is a
correctness question. If `decode(encode(p)) != p`, verified `pass@k` is unmeasurable, and that is
not hypothetical: it is **GAP-TOK-001**, the project's only ever blocker-severity gap. Your lane
covers:

- **Round-trip byte-exactness** over the corpus and over the held-out files
- **`<unk>`** — gated at exactly 0
- **The layout codec** — `↵<n>` newline+indent markers and Metaspace, and the ways it can be made
  ambiguous
- **Truncation budgets** — what `Lt`/`Ly`/`Lp` actually cut, and the `NAME_LP = 8` split
- **Span↔token alignment and separability** — whether a tactic ever shares a token with another
  tactic (§6's masking depends on it)
- **Pointer-label rendering** — whether a label built over a tokenisation reproduces the premise name
- **End to end** — whether a decoded gold proof still *elaborates*, which is the only check that
  covers all of the above at once

## Already measured — cite, do not recompute

Committed with `evidence_id` and host provenance:

| row | value | where |
|---|---|---|
| `tok.unk_{ms16k,ms32k}`, `tok.corpus_unk_*` | **0** (gated `unk_rate_max = 0.0`) | `reports/S4-M4-tokenizer.json` |
| chars/token, 408-file holdout | ms16k **3.8206**, ms32k **4.0888**, legacy **4.8094** | S4/S5 |
| holdout files recovered | 408/408 (legacy: **0/408**, pinned by a negative test) | S4 |
| corpus texts recovered | 393,857 / 393,857 | S4 |
| `render_exact_frac` | **1.0** (gated at 1.0) | `reports/S5-M4-tokenizer.json` |
| `span_separable_frac` | **1.000000** — before and after the masking-granularity change | S5 |
| `span_alignment_frac` | 0.996722 (≥ 0.995) | S5 |
| `repl_clean_frac` / `repl_clean_canonical_frac` | 1.0 / 1.0 | S5, S15 |
| proofs above `Ly = 384` | ms16k 0.69%, ms32k 0.58% | S4 |

**Do not re-derive these.** The lane's value is in what they do not cover.

## Where recovery is currently unmeasured

1. **A multi-library corpus was never round-tripped.** Every figure above is over mathlib. A new
   library can introduce codepoints, notation and unicode the ms16k alphabet never saw — and `<unk>`
   is gated at exactly 0, so this is a *hard* failure waiting on a corpus that has not been measured.
   `make tok-roundtrip` over the v3 `records.jsonl` is the check, and it is ~40 s.
2. **Truncation is counted, not characterised.** `premise_truncated` is 13,481 on corpus_v2 and
   nothing says *which* premises lose their tails or whether the lost tail was load-bearing.
3. **The `Ly` body, not just its tail.** The budget was chosen against "0.69% exceed it"; the median
   proof is 11 tokens. That is the variety lane's finding but it lands here as a budget question.

## Instruments

| pass | what it gives | cost / host |
|---|---|---|
| `make tok-roundtrip` (`python -m scmd.tok.cli --pure roundtrip-corpus`) | byte-exact round trip over **all** statements and proofs, `<unk>` counts, first 20 concrete failures | ~40 s, needs `records.jsonl` |
| `make tok-holdout` (`… verify --holdout`) | chars/token, per-file round trip, unk, vocab, with the legacy artifact as control | fast, no Lean |
| `make tok-align` (`… --pure align-corpus`) | span alignment, gold-label rendering, `Ly` tail, over every parsed block | minutes, needs records+deps |
| `make tok-repl` (`… s5-measure`) | 200 gold proofs decoded and elaborated against a live REPL | **~14 min, needs Lean** |
| `python -m scmd.eval.cli oracle --n 200` / `--corrupt` | the instrument check: gold must verify at 1.000, corrupted at 0.000. Writes nothing; exits non-zero below 1.000 | minutes, needs Lean |
| `python tools/measure/gold_render_check.py` | does the gold block render back to mathlib's own source (99/200 exact) | ~90 s |

## Traps specific to this lane

- **A destructive pre-tokenizer cannot be fixed by adding a decoder.** `WhitespaceSplit` throws
  separators away at *encode* time. This is GAP-TOK-001's mechanism and the reason the layout must
  be tokens, not post-processing.
- **Metaspace maps *any* whitespace to a space on decode.** A tab would round-trip to a space with
  nothing raised — GAP-TOK-001 one layer down. The codec accepts `' '` and `'\n'` only, and
  `LayoutCodec.check` raises rather than producing an ambiguous string.
- **A leading space in the codec is worth 2.74% of the corpus's tokens**, and the 408-file holdout
  **cannot see it** — one file is one fragment, while every statement and proof is a fragment
  starting at position 0. A holdout figure is not a corpus figure.
- **`sorted(glob.glob(...))` is not `sorted(Path.rglob(...))`** — `'.'` sorts before `'/'` as a
  character and after it as a boundary. Same files, **34 of 408 holdout files different** once the
  seed-0 shuffle turns order into membership. `scmd.tok.split` is the one definition; call it.
- **A pointer label cannot be made by substituting into a tokenisation.** `simp only [Set.mem_setOf]`
  tokenises so the premise shares tokens with both brackets. Labels are cut at the occurrence and
  the pieces encoded — which is also what makes the render exact by construction.
- **Proof labels in the shard are `V + dep_index`, not `V + slot`.** `Assembled.proof` is the
  slot-indexed one. Confusing them silently mislabels every example.
- **`repl_clean_canonical_frac` and `eval.gold_oracle_pass1` are required to be equal** by `[S15]`.
  If you measure one, check the other.

## What to return

For each finding, all three roots: **(a)** the measurement with instrument and `corpus_id`, **(b)**
the `file:line` that causes the property, **(c)** the gate or design document that warrants it, or an
explicit statement that nothing does.

Report positives with the same rigour — a 1.000000 separability figure that survived a deliberate
3.40%-token-budget change is strong evidence and belongs in the review. Flag fragility candidates:
code whose change would break recovery **without** any string metric noticing. `render_exact_frac`
stayed 1.0 straight through GAP-M4-001, which is exactly that shape.

Return: findings, fragility candidates, and what you did not measure and why.
