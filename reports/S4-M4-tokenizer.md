# S4 · M4 (tokenizer) — Layout codec, ms32k + ms16k retrained, legacy pinned

**Status: green** · evidence_id `96e5429ece8c47cb` · git `8b91f1bb6291` (parent of the commit carrying this report)

> Tree was dirty at generation time. Expected for a stage report: the code this report describes is staged, not yet committed. A *training* run refuses a dirty tree instead, since its numbers would be attributable to no commit.

> **Superseded by re-emission at `2bfe6c5`** — S5 retrained both tokenizer artifacts for span-alignment granularity and re-emitted this stage's report from the post-retrain suite in the same commit. The S4 stage commit 8b91f1b therefore carries the pre-retrain emission — evidence_id f58b07fd7b63826d, 537 passed, ms32k 4.2326 / ms16k 3.9370 — which describes artifacts that no longer exist; this file is the re-emission (561 passed, ms32k 4.0888 / ms16k 3.8206). Recorded 2026-08-01 by scoreboard.py supersede, for WORK_REVIEW WR-32.

Plan item: Layout codec, ms32k + ms16k retrained, legacy pinned

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 466 | 0 | 0 | 0 | 1.2 |
| cpu | 91 | 0 | 0 | 0 | 0.7 |
| measure | 4 | 0 | 0 | 0 | 5.7 |
| **total** | **561** | **0** | 0 | 0 | |

Required tiers (gates.toml): `['unit', 'cpu', 'measure']`

### Attested on `hyperlolipop`

- tiers executed: `['unit', 'cpu', 'measure']` (declared `['unit', 'cpu', 'measure']`)
- python 3.12.13 · Linux-7.0.0-28-generic-x86_64-inconnu-with-glibc2.43
- pytest -q · 8.4s
- cpu: 9 fixture(s) hashed

### Not run

Deselected by tier, not skipped. A not-run test is never a pass.

- lean/tier-not-selected: 45

## Measurements

| key | measured | target | tol | source | verdict |
|---|---|---|---|---|---|
| `tok.compression_cost_pct` | 14.98 | — | report-only | what decodability costs at 32k. §4's headline against cl100k's 2.86 falls from +68% to +48%, and a proof that cannot be compiled is worth neither | pass |
| `tok.corpus_unk_ms16k` | 0 | 0 | <= | an <unk> in a proof is a character the model can never emit | pass |
| `tok.corpus_unk_ms32k` | 0 | 0 | <= | an <unk> in a proof is a character the model can never emit | pass |
| `tok.holdout_roundtrip_ms16k` | 408 | 408 | exact | decode(encode(file)) is the file, byte for byte | pass |
| `tok.holdout_roundtrip_ms32k` | 408 | 408 | exact | decode(encode(file)) is the file, byte for byte | pass |
| `tok.initial_alphabet` | 456 | 456 | exact | codepoints occurring >= 20x in the 7,761-file TRAIN half. The trainer was given 458: these plus `↵` and `▁`, which are not corpus characters (0 occurrences in all 8,169 files) and so are not part of §4's count | pass |
| `tok.lead_invariance_pct_ms16k` | 0.0 | 0.0 | == 0 | a fragment costs the same whether or not a space precedes it — the property `LayoutCodec.LEAD` buys. Without it every statement and proof paid the unmerged bare form of its first word: 5.767% at 32k, measured on the pre-lead artifact, and 2.74% realised after retraining | pass |
| `tok.lead_invariance_pct_ms32k` | 0.0 | 0.0 | == 0 | a fragment costs the same whether or not a space precedes it — the property `LayoutCodec.LEAD` buys. Without it every statement and proof paid the unmerged bare form of its first word: 5.767% at 32k, measured on the pre-lead artifact, and 2.74% realised after retraining | pass |
| `tok.legacy_chars_per_token` | 4.8094 | 4.8094 | +/-0.005 | 408-file seed-0 holdout, chars counted on RAW source; §4's published 4.809, from the vendored read-only artifact | pass |
| `tok.legacy_roundtrip` | 0 | 0 | == 0 | GAP-TOK-001, as a measurement: WhitespaceSplit + decoder:null recovers NO file. The compression above is real and the text is unrecoverable — both are true, and the second is why this artifact is never trained on | pass |
| `tok.ms16k_chars_per_token` | 3.8206 | 3.8206 | +/-0.01 | 408-file seed-0 holdout, chars counted on RAW source; layout codec + Metaspace, 16384 vocab | pass |
| `tok.ms32k_chars_per_token` | 4.0888 | 4.0888 | +/-0.01 | 408-file seed-0 holdout, chars counted on RAW source; layout codec + Metaspace, 32768 vocab | pass |
| `tok.parsed_blocks_seen` | 196929 | 182250 | >= | the population, re-counted [node1] rather than assumed: theorems with BOTH halves recovered, which is S2's `corpus.parsed_blocks_v2` and §3.2's 182,250. Two texts per block, so the round-trip denominators are 2x this | pass |
| `tok.roundtrip_frac` | 1.0 | 1.0 | >= | the lower of ms32k and ms16k over all statements and proofs; a mean would let one artifact hide behind the other | pass |
| `tok.roundtrip_frac_ms16k` | 1.0 | 1.0 | >= | 393857 statements and proofs from S2's records.jsonl [node1]; 0 failure(s) | pass |
| `tok.roundtrip_frac_ms32k` | 1.0 | 1.0 | >= | 393857 statements and proofs from S2's records.jsonl [node1]; 0 failure(s) | pass |
| `tok.uncodable_texts` | 0 | 0 | == 0 | texts the codec refuses — a marker character or unsupported whitespace. Any at all would mean part of the corpus cannot be represented exactly | pass |
| `tok.unk_ms16k` | 0 | 0 | <= | the 456-codepoint alphabet plus merges covers the holdout with no <unk> | pass |
| `tok.unk_ms32k` | 0 | 0 | <= | the 456-codepoint alphabet plus merges covers the holdout with no <unk> | pass |
| `tok.vocab_ms16k` | 16384 | 16384 | exact | asserted structurally by check_vocab_layout: specials at 0..7, no <ptr:*>, contiguous ids | pass |
| `tok.vocab_ms32k` | 32768 | 32768 | exact | asserted structurally by check_vocab_layout: specials at 0..7, no <ptr:*>, contiguous ids | pass |

## Open gaps

- **GAP-F2-001** (medium) blocks ['S6'] — Lp=32 was sized from the mean statement length (28.9), the wrong statistic for a truncation budget. The 66.8%-fit figure was measured against the PRE-S4 ms32k, which no longer exists — S4 retrained both artifacts, so the fit must be re-measured before it decides anything. S6 decides: >=90% of premises under 32 tokens with canonical `name : type` rendering, or Lp moves to 40 and §5.4's throughput table is re-measured.

## Gaps closed at this stage

- **GAP-TOK-001** (blocker) — lean_ws32k.json has decoder:null and a WhitespaceSplit pre-tokenizer, so decode() destroys all whitespace, newlines and indentation. Lean 4 is indentation-sensitive, so the shipped artifact cannot emit compilable multi-line Lean and verified pass@k is unmeasurable on it. Fix pinned at S4: Metaspace + layout codec, retrain 16k and 32k.
  - closed by: Layout codec (`↵<indent>` pre-tokens + a leading `▁`) and Metaspace, retrained at both vocab sizes on the same seed-0 split. Byte-exact decode over all 8,169 mathlib files, all 393,857 corpus statements and proofs, and the 408-file holdout; `<unk>` rate 0. The legacy artifact is vendored read-only and pinned by a NEGATIVE test at 4.809 chars/token and 0/408 files recovered, so the defect stays measurable rather than becoming a paragraph.

## Do not proceed if

> GAP-TOK-001 is unresolved. A model that cannot emit compilable multi-line Lean cannot be evaluated
> by verified pass@k at all, so S9 and everything downstream are blocked on an exact round-trip.

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.
