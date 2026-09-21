# P13 — masking: grounding

Pointers only; each authority is named. Relative paths are from this directory.

## The gap and its trail

- **GAP-M5-007** — `../../reports/gaps/S12.json` (state authority). The fix text names all three
  missing pieces: shard schema, `collate` key, config flip — and "it should be measured, not
  assumed."
- **GAP-RUNS-003** — `../../reports/gaps/S16.json`: the same mechanism on the smoke's ledger, so a
  reader of the S16 report knows §6's stated objective is not the objective that ran. Superseded
  when S25 closes.
- **GAP-M5-011** — same S12 ledger: the profile-before-building lesson the smoke's `step_ms_frac`
  follow-up cites.
- `../../configs/base.toml` `[objective]` — the disclosed `p_tac = 0.0` with the gap comment.

## The mechanism, already built and measured

- `../../scmd/model/noise.py` — `corrupt` (raises on `p_tac > 0` without spans), `atomic_units`,
  `tactic_atomic_frac`; `../../scmd/model/objective.py` — the `ObjectiveError` refusal,
  `batch_spans` (pairs → `Span`, because frozen dataclasses do not survive a DataLoader collate).
- `[S10]` in `../../config/gates.toml` and `../../reports/S10-M3-model.md` — `tactic_atomic_frac`
  1.0 at `p_tac = 1.0`, worst draw reported, not the mean.
- `../../scmd/lean/tactics.py` — TacticSpan from the REPL infotree; `outermost()` is the tiling
  antichain §6's granularity is defined on. `../../scmd/lean/extract.py` attaches `spans` to every
  record regardless of library.
- `../../scmd/tok/align.py` — `align_spans` (the bisect the mapping reuses), `gold_labels` (the
  cut/shift arithmetic the mapping factors out); `../../scmd/tok/corpus.py` — `antichain`,
  `proof_offset`, and the S5 corpus pass that measured alignment.
- `../../reports/S5-M4-tokenizer.md` — `span_align_frac` 0.9967 / `span_separable_frac` 1.000000,
  and the 3.40% token-budget cost S4 paid for boundary exactness, whose only consumer is this
  masking.

## The tokenizer side

- `../../scmd/tok/train_bpe.py` — the trainer (Metaspace `prepend_scheme="never"`, the trailing
  `[;)⟩]$` isolation, `special_tokens` at ids 0..7); `../../scmd/tok/pure.py` — the node1 parity
  path, which reads only `model.vocab`/`model.merges` (why `added_tokens` cannot work);
  `../../scmd/tok/artifacts.py` — `check_vocab_layout`, `VOCAB_SIZES`, the `legacy` freeze
  precedent.
- `../../scmd/lean/ambient.py` — `AUTOMATION_TACTICS` (7) ∪ `STRUCTURAL_TACTICS` (77), digest-
  frozen; the completion list is pinned in M4 and cross-checked against these by test.
- `../../references/lean/OPEN.md` L-1 — the semantic split caveat (eleven tactics on the wrong side
  of the stated criterion); irrelevant to completion, which takes the union.

## Literature

- `../../references/notes/leang2026pythagoras.md` — §6's source for tactic-unit masking, Eq. (1);
  its regime is `p_tac = 1.0`, and its own report is that tactic masking AMPLIFIES the length/time
  instability (read as a variance risk, R8) — both corrections recorded in `../../whitepaper.md`
  §6 (2026-08-03).
- `../../references/notes/chao2025mdmprime.md` — the only granularity measurement in the library
  runs the OPPOSITE (sub-token) direction; nothing external supports 0.5.
- `../../references/notes/sahoo2024mdlm.md` — the forward process the granularity coin sits inside.

## Session measurements awaiting the S26 report (not yet evidence)

- 73/83 base tactics single-token in ms16k (10 missing), 77/83 in ms32k (6 missing). Re-derive:
  encode each tactic's leading-space form through `scmd.tok.pure.PureTokenizer` against the
  shipped artifacts and count ids.
- Merge-splice prototype: 13 entries (10 finals + 3 intermediates) complete ms16k; HF↔pure parity
  id-for-id on tactic-bearing samples; roundtrip byte-exact; a tactic-free sample's encoding
  unchanged.

## Planning record

- The approved plan: `~/.claude/plans/1-the-30-pass-128-piped-steele.md` (outside the repo, the
  superseded-plan convention); its spans design appendix sits beside it.
- Pre-registration: `../../config/gates.toml` rows 20/21 (written as 18/19; renumbered 2026-08-16) and the `[S25]`/`[S26]` stanzas.
