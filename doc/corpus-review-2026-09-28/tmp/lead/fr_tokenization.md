## 4 · Fragility register candidates

### FR-T1 · Target-pointer coordinates are frozen at extraction and trusted at build
**Code:**
- `scmd/data/build.py:564-575` builds `tocc` from `target_refs`, which are stored in target-text
  coordinates, and checks nothing about `tgt_text[s0:e0]` (only `_root_.` is stepped over).
- The coordinates were made at extraction by `tools/corpus/ilean_occurrences.py:122-145` through
  `from_source_with_map` (`scmd/data/premise.py:162-216`), with the renderer as it stood then.

**Holds:** 6,666,982 target pointers, each over a written form of its constant (T2: 0 `other`), on
`d8edcd75…`.

**Silent failure:** any edit to `_from_source` or `strip_attributes` shifts every later offset if
`occurrences.jsonl` is not regenerated. That includes every edit v5d is scheduled to make:
- widening `_KEYWORDS` (GAP-M2-033);
- cutting at `:=` (GAP-M2-032);
- stripping comments (Article 13).

The build then replaces whatever characters now sit in `[s0, e0)` with a pointer.
`_emit_labels`' check (`align.py:792`) is true by construction, and `n_target_label_error` counts
exceptions only. `corpus_id` moves only through `resolved_refs_sha`, and a stale file keeps its sha.

**Guarded by:** the extraction-time text check (`ilean_occurrences.py:139-141`), which cannot see a
later renderer. `tests/unit/test_data_premise.py:198-220` checks map self-consistency on hand-written
strings. **Nothing re-checks at build.** A mutation would pass the suite. The GAP-M2-032/033 fix
clauses say to "regenerate the target references in the same change", which is prose, not a guard.

### FR-T2 · Every round-trip metric is relative to the renderer it would need to judge
**Code:** `scmd/data/premise.py:138-159` (`_from_source`), `scmd/data/build.py:322-330`
(`target_text`) and `:654` (SOURCE slots).

**Holds:** P1/P2's exactness, and N1/N2's defect counts (T5: 20,786 / 12,498 distinct slots; the
ledger's 16,229 / 9,432 targets).

**Silent failure:** a renderer change moves hundreds of thousands of target and slot texts, and every
existing figure stays at 1.0. `render_exact_frac`, T2's alignment and the build's `n_label_error` all
compare the shard against the **same** renderer's output. That is exactly how GAP-M4-001 passed
`render_exact_frac` at 1.0.

**Guarded by:** nothing at corpus scale. The rules that measure fidelity to the source exist only as a
maintainer analysis script (`/data/scmd/data/v5c/analysis/target_defects.py`) and this lane's T5.
Neither is a test or a gate row.

### FR-T3 · Gold and distractor slots are rendered through different universes
**Code:**
- `scmd/train/run.py:1066-1068` and `:1106-1107`: `drawable = set(rests)`, from `premise_universe`,
  SOURCE only;
- `scmd/data/build.py:656-661`: gold falls back to bank HYP;
- `scmd/train/run.py:1163` → `scmd/data/dataset.py:215`: the frozen `LP`/`NAME_LP` budget.

**Holds:** gold/distractor indistinguishability on surface features, which §7.1 requires.

**Silent failure:** today, 30.4% of gold writes are in a style no distractor has (N7). The moment the
geometry refusal is relaxed for a v5c-geometry run, a second tell opens silently: 72-token distractors
against gold rests up to 248 tokens, with 469,397 gold writes ≥ 72.

**Guarded by:** `ShardReader.assert_current` (`scmd/data/shard.py:91-103`) refuses v5c's geometry
today, so the second tell is guarded loudly. **Nothing** guards the first. The `[S30]` sha check
(`run.py:1098-1103`) covers only the sig suffix.

### FR-T4 · `<unk>` refusal is opt-in
**Code:** `scmd/data/build.py:715` (`if refuse_unk and …`), switched by `--refuse-unk` in
`/data/scmd/data/v5c/scripts/v5c_run.sh`.

**Holds:** 0 `<unk>` in 365,648,814 tokens, with 2,038 refused.

**Silent failure:** a v5d/v6 build without the flag ships `<unk>` rows. The counters `n_unk_rows` and
`shard.unk_row_count` are report-only under `[S21]`, which is how corpus_v3 shipped 6,376.

**Guarded by:** `[S43c].unk_rows_max = 0` (`gates.toml:5054`), for this freeze only. Nothing makes the
flag the default.

---

