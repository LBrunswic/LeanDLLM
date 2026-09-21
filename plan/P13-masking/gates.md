# P13 — masking: gates digest

`config/gates.toml` is authoritative for every threshold; this file says what a firing **means**.
Both stanzas were committed before any of their code existed (pre-registration table rows 20/21 — written as 18/19, renumbered at the 2026-08-16 reconciliation).

## [S25] — tactic spans through the shard boundary (module M2)

Required tiers: `unit`, `cpu`, `measure`, `gpu24` — the `gpu24` requirement is what makes the
smoke rows a precondition of green, so the stage cannot report from a CPU-only host.

| row | meaning of a firing |
|---|---|
| `spans_exact_frac_min = 0.99` | the mapping onto the final label sequence lost more boundary exactness than the occurrence cuts explain — diagnose against S5's plain-surface figure before touching the floor |
| `span_boundary_in_occurrence_count_max = 0` | a tactic boundary sat strictly inside a premise occurrence — "cannot happen"; a non-zero count is a mis-rebased span or a canonicalisation surprise, a defect, not a rate |
| `span_map_error_count_max = 0` | a span raised during mapping and was dropped — same class: diagnose, never tolerate |
| `spans_rederive_frac = 1.0` | the seeded sample's shard bytes are not a pure function of the committed inputs — the corpus cannot be certified |
| `v2_array_identity = true` | the `gold_labels` refactor changed a byte of some legacy array — every label in the new corpus is suspect, spans included; **stop** |
| `tactic_atomic_frac_corpus = 1.0` | `[S10]`'s bound failed over REAL corpus spans through the real collate path — the synthetic gate was hiding a seam defect |
| `p_tac_repin_with_adopted = true` | protocol pin: the S21e freeze's `[S22]` throughput numbers must name the `p_tac` they ran at |

Report-only: `spans_present_frac` (term-mode proofs have no spans — no honest prior),
`spans_separable_frac` (`n_merged` is the live counter; coarsening cannot break `[S10]`'s gate),
`spans_present_by_source` (v3 per-library coverage), `p_tac_smoke_*` (three arms; the smoke adopts
nothing — the S22 value is the maintainer's recorded decision).

The stop clause also forbids flipping any config's `[objective].p_tac` above 0 before the smoke
rows exist and before the corpus that run reads carries spans.

## [S26] — tactic-complete tokenizer artifacts (module M4)

Required tiers: `unit`, `cpu`, `measure`.

| row | meaning of a firing |
|---|---|
| `tactic_single_frac = 1.0` | some frozen base tactic is still multi-token — the splice's fixed point missed a decomposition |
| `ms16kt_roundtrip_frac = 1.0` | the completion cost a byte of some text — GAP-TOK-001's bar, zero exceptions |
| `ms16kt_span_alignment_frac_min = 0.995` | the S5 floor, re-measured on the new artifact |
| `ms16kt_span_separable_frac_min = 1.0` | the hazard `[S5]`'s comment names — separability can break silently under a tokenizer change; a firing means a token now spans two tactics and §6's masking granularity is compromised on this artifact |
| `frozen_artifacts_unchanged = true` | ms16k or ms32k moved a byte — the provenance of corpus_v1/v2, the S21c pilot and the s17 checkpoints; **stop and revert** |
| `ms16kt_unk_max = 0.0` | the base retrain's alphabet rule regressed |

Report-only: `ms16kt_chars_per_token` (prices the splice), `bare_form_tactic_frac` (what the
leading-space scope excludes), `ms32kt_rows` (built for symmetry; gates nothing until a consumer
stage names it).
