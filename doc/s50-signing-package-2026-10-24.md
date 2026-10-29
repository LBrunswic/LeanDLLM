# The S50 signing package — 2026-10-24

**For:** the orchestrator (placement, stage id, plan row) and the maintainer (the signature).
**Branch:** `v6/wp-o-s50pkg` off `v6/gen1` @ `47b70ba`, in `~/LeanDLLM-s50pkg`. **The code is committed at `590cf20`
(the commit the Lean model pins, §7); this note is doc-only above it. Nothing below is signed, placed, merged or
pushed.** This note says what is left between the draft stanza
(`doc/v6-gates-draft-2026-10-19.toml`) and a signed `[S50]` in `config/gates.toml`. It names the Lean theorem in
`~/LeanDLLM-lp2/lean/scmd-lp` (branch `lean/lp2-surface`) that re-checks each item. "S50" is still PROVISIONAL.
The orchestrator allocates the stage id (ruling (3), 2026-10-19).

Authority: the plan `~/.claude/plans/i-am-considering-porting-glimmering-pancake.md`, Part B and "Design of the
verifier citation check". Where this note and a file disagree, the file wins: `gates.toml` for thresholds, the
draft for what is proposed.

---

## 0. What this branch changed (WP-O)

| file | change |
|---|---|
| `doc/v6-gates-draft-2026-10-19.toml` | `arms_by_tier` keys are now real run tiers for a0/a1/a8. a4's key is an explicit `PLACEHOLDER:pilot40m-v6-tree`. `control_tier = "pilot40m-v6-none"`. New `tree_arms = ["a4"]`. Five `eval.s50_tree_gold_accept_frac.<slice>` rows added to `required_measurements`. The header now (1) states the accept-rule change (the citation check; `refused_citation` is a failure), (2) flags `min_abs_gain` without choosing, (3) records R11 as scorer-enforced, and (4) records the input sha256 provenance. **No threshold value moved.** |
| `scmd/eval/v5e_score.py` | **R11 (#33):** `tree_arm_labels` and `tree_control_rows`, plus per-arm validity (`arm_unread`) in both decision rules (the two-seed D7 is re-picked by `d7_of`). **#23:** `provenance_of`, `provenance_row` and `read_sha256_sidecar`. Also `load_tree_control` and `Job.source_dir`. |
| `scmd/eval/v5e_cli.py` | **Outside this package's file list; a minimal wiring edit, so the integrator should check it.** `cmd_v5e_score` loads the tree control (`--tree-gold-control`, default `<campaign>/controls/<slice>/tree_gold/control.json`). It hashes every input into `detail["provenance"]` and passes the population's `view_id`. `load_job` records `source_dir`. |
| `tests/unit/test_v6_gates_draft.py` | New tests: `test_arms_by_tier_keys_are_real_tiers`, `test_the_draft_states_the_accept_rule_change_and_flags_min_abs_gain`, `test_a4_without_its_tree_gold_control_is_unread_and_the_text_arms_are_not` and `test_a_draw_or_verdict_file_that_disagrees_with_its_sha256_sidecar_leaves_every_arm_unread`. The synthetic campaign now records each arm's real tier and writes a4's tree control. |
| `tests/unit/test_v5e_score_r11.py` | New: the pure R11 and provenance cases (18 tests), covering both decision rules. |

**The verifier citation check itself (#20)** was built in the same worktree by the py-verify owner
(`scmd/lean/v5e_verify.py`, `scmd/eval/v5e_draw.py`, the `v5e-verify` block of `scmd/eval/v5e_cli.py`;
`doc/s50-citation-check-2026-10-24.md`). This package states its consequence in the draft (§7) and reads the
sha256 sidecars that owner's jobs write (§9).

**Round-7 review fixes (2026-10-24), on top of the above:**

| file | change |
|---|---|
| `tools/measure/tree_gold_control.py` | The R11 tree control now runs the citation check: each sidecar gold item carries its gold row's `Base` (slots at the load, the arm's whole core, the release's ambient), `control` hands `(target, text, base)` to the verifier and reads the verdict back under that digest. `--citations {auto,on,off}` (auto: on for `--source sidecar`; `on` with `--source raw` is refused, a raw row has no BASE). `control.json` records `citations`, `refused_citation`, the population's `names_sha256`, and gets a `.sha256` sidecar; the verdict meta records `citations`. |
| `scmd/eval/v5e_score.py` | `verdict_of` (base-aware lookup, used by `join`); `accept_rule_row` (`eval.s50_accept_rule`, read when the stanza sets `verify_citations`); `tree_control_rows` also refuses a control of another accept rule or another population (`names_sha256`), and says which identity it could not compare; the sidecar reader is `scmd.common.sidecar`'s. |
| `scmd/eval/v5e_cli.py` | `load_controls` is base-aware; `verdict_rule` and the refusal (rows written, then `SystemExit`, exit 1); `cmd_v5e_score` turns a `VerifyError` into a `SystemExit`; `v5e-floor` writes `floor.json.sha256` and records `citations = "off"`; `v5e-ptr` writes its output's sidecar; the pointer records are hashed into the provenance row. |
| `scmd/lean/v5e_verify.py` | Ruling R-LP-3 (`Base.presented`, `cites_outside_base`); `VerdictMap.lookup` falls back to the two-part key for a record with no `base`; `paths_lines`; `n_unique` keeps its pre-S50 meaning (distinct (target, text) pairs) and the per-BASE row count is the new `n_verdict_rows`; the verdict meta records `citations`, `citation_lines` and `n_verdict_rows`; the sidecar functions delegate to `scmd.common.sidecar`. |
| `scmd/common/sidecar.py` | New: the ONE sidecar contract and reader (bare hex, `sha256sum`, or JSON `{"sha256": …}`; anything else malformed), used by the verifier and the scorer. |
| `scmd/eval/v5e_tree_print.py` | A printed tree job's `draws.jsonl`, `prints.jsonl` and `manifest.json` get sidecars. |
| `doc/v6-gates-draft-2026-10-19.toml` | Header (1) rewritten to match the code; new (5); `verify_citations = "on"` (a rule key, not a threshold). |

**Round-8 review fixes (2026-10-24), on top of round 7:**

| file | change |
|---|---|
| `scmd/eval/v5e_draw.py` | `tree_record` writes `base` (`v5e_verify.base_digest` of the target, the record's slots and the arm's whole core — the digest `base_fields` writes on a flat record and `BaseResolver` re-derives), so the scorer answers a tree (a4) draw under its own BASE instead of the two-part fallback (§7). |
| `scmd/eval/v5e_cli.py` | `load_bridge_reference` records `reference_rule` (the reference `.meta.json`'s `citations`, else `BRIDGE_RULE_PRE_S50`). |
| `scmd/eval/v5e_score.py` | `bridge_check` carries `reference_rule`; the scorer emits `eval.s50_bridge_reference_rule` (report-only), which says when the bridge mixes accept rules (§7). |
| `doc/v6-gates-draft-2026-10-19.toml` | Header (1): tree records are looked up per BASE; the bridge's rule mix is disclosed with its measured bound. |

---

## 1. The plan row and the stage id

**Needed.** A `plan/plan.md` phase row that lists the stage, plus a stage id from the orchestrator. "S50" is the
draft's provisional id.

Without the row, `tests/unit/test_plan_tree.py::test_every_pre_registered_stage_is_claimed_by_exactly_one_phase`
refuses any `[S50]` block in `config/gates.toml`. That is the first of the two reasons the draft lives in `doc/`
(draft header, lines 5–13).

Also needed: the commit-msg hook's subject regex must admit the id. The hook runs from the main checkout's
`.githooks` and caps at S39 (session memory). Commit with `git -c core.hooksPath=.githooks` from the worktree.

**Lean:**
- `Scmd.Score.External.s50_not_in_default` and `stanzaAt_default_none`: no S50 stanza in the gates file at
  `47b70ba`.
- `default_gates_refused`: `v5e-score --stage S50` without `--gates` exits 1.
- `ScmdReal.Gpu.stageDrawHosts_S50` and `draw_refused_stage_S50` (`Gpu/Launch.lean:1065, 1242`): every
  `--stage S50` draw is refused.
- `ScmdReal.Pipeline.gen1_default_gates_fails` and `no_cert_under_draft`: no headline certificate under the
  draft.

**Each of these flips the day the stanza lands, and is then restated against the signed block.**

## 2. The stanza move into `config/gates.toml`, and what is still a placeholder

The orchestrator moves the `[S50]` / `[S50.thresholds]` block, with the plan row and stage id, and the
maintainer signs it. Remove the `DRAFT — UNSIGNED` markers. Keep the 2026-10-20 rulings block and the WP-O
header items (1) and (3) **verbatim in the signed block**: the signer must have read the accept-rule change.

**Placeholders left in the draft (each must be a value, or explicitly ruled to stay, before signing):**

| key | now | what is needed |
|---|---|---|
| `arms_by_tier."PLACEHOLDER:pilot40m-v6-tree"` | a4's key | `configs/pilot40m-v6-tree.toml`'s `run.tier` once that file exists (§6). Until then a4 cannot be scored: any a4 job's tier is refused by `label_jobs`. `test_arms_by_tier_keys_are_real_tiers` turns red when a v6 tree config lands and the placeholder is still there. |
| `draw_hosts` | `["node1"]` | The cards the draws run on. The scorer requires one card per (checkpoint epoch, seed) group, every card in `draw_hosts` (GAP-M7-008). `v5e-draw`'s CUDA guard reads the same key. |
| `epochs`, `checkpoint_epochs` | `24`, `[24]` (WP-C's stand-in: 252,300 × 64 / ~676k rows) | The launch's value on the **encode view**: 552,219 trainable rows → 8,629 steps/epoch → the 756,900-step trunk is ~88 epochs, and the 1× endpoint (252,300 steps) is **29.24 epochs, not an epoch boundary** [d]. The scorer takes a headline job iff `run_epochs ∈ {epochs, epochs_fallback}` and `epochs_completed == run_epochs`. So the signer must state how a 1× branch checkpoint's `run_epochs`/`epochs_completed` read, or key the headline by step. **Not chosen here.** |
| the stop-clause checkpoint | `…_epoch16` keys; `cmd_v5e_score` filters `epochs_completed == 16` | The deck's "~16% of steps" needs a `pointer_emission_epoch` key and renamed rows (impl doc §WP-C "Not done"). |
| `tt.gold_control` | one key for five slices | tt-score emits it once per run, and each slice is a separate run. Decide how the five land in one report: per-slice keys, or the scorer's `eval.s50_tree_gold_accept_frac.<slice>` (added on this branch) as the gated rows with `tt.gold_control` report-only. **Not chosen.** |
| `population_fixture` | `final = false` | Finality is the orchestrator's (`eval.s50_population_sha` fails until it is final). |
| `min_abs_gain` | `0.02` | **FLAGGED, NOT CHOSEN.** The draft and impl doc §WP-F carry 0.02 (r4, review F3: the paired-gain seed spread). Impl doc §WP-C (`doc/v6-gen1-implementation-2026-10-19.md:168`) still says 0.012 (r3's level spread, `MIN_ABS_GAIN_R3`). The test pins the draft to `MIN_ABS_GAIN_DECK`, so moving it needs that constant moved too. |

When the block moves, `tests/unit/test_v6_gates_draft.py` must be **retargeted** to read `config/gates.toml`'s
`[S50]`, or retired in favour of the gates file's own guards. Otherwise it keeps guarding a stale draft.

**Lean:**
- `Scmd.Score.External.s50DraftStanza` (`Score/External.lean:1578`) now models this branch's `arms_by_tier`,
  `control_tier` and `tree_arms`; the `47b70ba` draft is kept as `s50DraftStanza47b70ba`. Its
  `verify_citations = "on"` is `θ.verifyCitations` (`Scmd.Score.s50Draft`, `Score.lean:316`, the value `some "on"` at `:320`; §7).
- `Scmd.Score.s50Draft_drawsMin`, `Scmd.Pressures.s50Draft_bounds` (`Pressures.lean:635`) and
  `Scmd.Score.singleRead_small_gain` (`Score.lean:446`, the `min_abs_gain` floor). `s50Better_sound` and
  `s50Read_invalid` re-check the decision rule against whichever value is signed.
- `ScmdReal.Gpu.s50_sequential` covers the l1seq pin.
- `ScmdReal.Pipeline.s50Slices_eq` covers the five slices.

## 3. `tools/measure/gate_key_producers.py`: extend the rename rule to S50

At `47b70ba` the scanner renames `eval.<stage>_x` → `eval.s43f_x` only for stages whose id starts with `s43`
(`gate_key_producers.py:97`: `low.startswith("s43")`). That is the second reason the draft is in `doc/`.
`test_every_required_measurement_of_the_draft_has_a_producer` applies the rename by hand. **Rule to add:** the
rename applies to every stage `v5e-score` scores, i.e. `low.startswith(("s43", "s50"))` or, better, a stage
whose `[thresholds]` declare `arms` and `draws_min`. It must land **in the same commit as the stanza move**, or
`tests/unit/test_gate_key_producers.py` goes red on every `eval.s50_*` key.

On this branch every draft key clears the hand-applied rule, including the five new
`eval.s50_tree_gold_accept_frac.<slice>` keys, which come from the f-string template in
`v5e_score.tree_control_rows`. `eval.s50_input_sha256` is emitted but deliberately **not** required.

**Lean:** `ScmdReal.Pipeline.stanzaRead_47b70ba` and `stanzaRead_eq` check which stanza a command reads. There is
no Lean statement of the producer scan; it is a source-text heuristic and stays one.

## 4. Host admission per placed arm, and narrowing the guard test

**At `47b70ba` no host admits a v6 tier.** The guard is
`tests/unit/test_train_v6_configs.py::test_no_host_admits_a_v6_pilot_tier_yet` (line 341). Placement is the
orchestrator's: it edits `config/hosts/<card>.toml` `[gpu].tiers_allowed` to admit **exactly the arm placed on
that card**.

**Precedent: `8d89663` ([S43f] re-signed, 2026-10-07).** In the same commit that placed the arms, it replaced
`test_no_host_allows_a_v5e_pilot_tier_yet` with `test_each_host_admits_exactly_its_placed_pilot_arm_and_the_queues_agree`.
That test asserts the placement, and that the queue files agree with it. Do the same here:
- narrow `test_no_host_admits_a_v6_pilot_tier_yet` to the v6 tiers **not** placed;
- add the per-card assertion for the placed ones;
- keep `draw_hosts` (§2) consistent with the cards that will draw.

A launch whose host does not list its tier is refused before step 1.

**Lean:**
- `ScmdReal.Gpu.no_host_admits_v6` (`Gpu/Launch.lean:714`; `v6TierLabels` × `hostTiers`).
- `ScmdReal.Pipeline.pilotV6_refused_on_every_card`, `gen1_refused_on_cards` and `refused_on_host_without_tier`.
- `pilotLaunch_admitted` (on a host listing `pilot40m-v6-none`, every guard admits it) and
  `pilotLaunch_refused_on_node1`.

**`no_host_admits_v6` and `pilotV6_refused_on_every_card` become FALSE at placement.** Restate them per placed
card, as `8d89663` did for the test. `hostTiers` is transcribed from `config/hosts/*.toml:68-80`, so it moves with
the host files.

## 5. The `view_code_same` gate-run ruling (owed)

`plan/EXPERIMENTS.md:242-245`: a `--gate` launch on the v6 encode view is refused today by `identity`'s
`view_code_same` check (`scmd/train/v5e.py:726-768`). The view was built from `b3e32eb`'s view code. A6's
additive modules moved the code sha since, with no assembly change.

Every v6 arm row in EXPERIMENTS (X-080, X-081, X-084, X-088, X-089) lists this as shared and "Missing". **A ruling
is owed: it is the maintainer's, and this note does not choose.** The options are those the register names:
- accept a non-gate run;
- adopt an additive-tolerant code sha;
- rebuild the view at the current code (which moves `view_id`, and with it the fixture's `populations_sha` and
  every pinned count).

**Lean:**
- `ScmdReal.Pipeline.Config.view_code_not_head` (`Pipeline/Config.lean:434`): the view's recorded `code_sha` is
  not the code at `47b70ba`.
- `ScmdReal.Gpu.pilotLaunch_view_code_moved` (`Gpu/Launch.lean:787`).
- `pilotLaunch_gate_refused` (`:795`): every gate variant of the pinned A0 launch is refused on every host.

## 6. The A4 critical path

A4 (X-082, tree proofs on v6) is the only arm with no config. Its path is strictly sequential:
1. **The tree dump over the whole v6a release.** This is `syntax_shard run corpora/v6a.toml` on scmd-bench
   `v6/wp-d` (`~/scmd-bench-lead/v6-wpd`), estimated at **≥ ~335 CPU-h** and dominated by P2M
   (`doc/v6-gen1-briefs/M7-eval-tree-dv.md:146`; the 1,293 heavy P2M modules were not priced). Under R1 it runs on
   original text, with tree ident leaves renamed through the compaction map (`python -m scmd.lean.v5e_dense
   tree-maps`). Under R4: light modules first, then the 36 heavy ones one at a time at 64 GB on a quiet node1.
2. **The tree sidecar on the v6 encode view:** `scmd.data.tree.build --dense-maps` with multi-population pins.
   `TreeShard` load-guards it against the view, its splits and each slice's population sha.
3. **`configs/pilot40m-v6-tree.toml`.** Its `run.tier` replaces the draft's `PLACEHOLDER:pilot40m-v6-tree`
   key (§2). `test_arms_by_tier_keys_are_real_tiers` then requires the replacement.
4. **The tree gold control per slice:** `tools/measure/tree_gold_control.py --source sidecar --population
   tests/fixtures/eval_populations_v6.json --population-key <slice> --out <campaign>/controls/<slice>/tree_gold`,
   with no `--limit`, ≤ 4 Lean workers. The default (`--citations auto`) runs the citation check on every gold
   print under its row's BASE. Its `control.json` is what `v5e-score` now reads (§8).
   - tt-score's default is `<campaign>/controls/tree_gold/control.json` (no slice). For a v6 campaign, pass
     `--gold-control` per slice.

**Lean:**
- `Scmd.Tree.Launch.a4_has_no_config` (`Tree/Launch.lean:62`) over `a4DraftTier` (`:57`), which now holds
  `"PLACEHOLDER:pilot40m-v6-tree"` (= `Score.External.a4PlaceholderTier`), with `a4DraftTier_placeholder`; the
  `47b70ba` key is kept as `a4DraftTier47b70ba` / `a4_47b70ba_had_no_config`.
- `tree_gate_refused`, `tree_eval_refused` and `ScmdReal.Tree.tree_gold_job_refused` (a flat `--gold` job on a
  tree run is refused; the control is the measure tool's).
- `Scmd.Tree.Sidecar.refused_on_foreign_population`, `rebuilt_sidecar_refused` and
  `flat_checkpoint_refused_as_tree`.
- `Scmd.Tree.GoldControl.passAt_is_s50` (the control's `PASS_AT` is the draft's `gold_accept_frac_min`) and
  `gold_refused_bad_pins`.
- `ScmdReal.Pipeline.a4_gpu_ideal_premise` (`Pipeline.lean:1881`; `a4_gpu_link_open` is gone since `f1ad999`:
  the A4 draw's GPU obligation is the permanent premise `TreeGpuIdeal` (R-LP-2, confirmed for the tree decoder
  by R-LP-3), not an open claim; at `15d48f4` it is one of the package's three premises, with `GpuLinkIdeal` and
  `Sha256CollisionResistant`), `a4_draw_uncovered` (`:1888`) and
  `a4_draw_refused_third` (`:1902`).

## 7. The accept-rule change: the verifier citation check (#20)

**Ruling #20 (2026-10-24) changes what `accepted` means under this stanza, and the draft says so in its header
(WP-O (1)) and pre-registers it as `verify_citations = "on"` in `[S50.thresholds]`.** The signer signs the bounds
against the new rule. Every sentence below is checked against the code on this branch (`scmd/lean/v5e_verify.py`,
`scmd/eval/v5e_score.py`, `scmd/eval/v5e_cli.py`); `doc/s50-citation-check-2026-10-24.md` is the measurement.

- **Where the check lives.** `v5e_verify.citation_verdict`, called from `v5e_verify.verify` for each candidate
  that was drawn with a `Base` and that `classify` answered `accepted`. `classify` itself is unchanged; a
  candidate without a `Base` is checked exactly as before S50.
- **What it reads.** The oracle's `R` and `U` reference records whose UTF-8 byte span lies inside the candidate's
  proof as sent: `[proof_off, proof_off + len(text))` of the oracle's `src`. The command index is NOT used, so a
  `universe` line the oracle prepends and the appended axiom-audit `#eval` (which carries every `U` record's
  command index) never count, and neither does the injected statement. Locals (`fvar`) are skipped. Each kept
  reference is classified by `scmd.data.view.source.occurrence_kind` (the classifier that defines W), with
  case-label spans from the `T` records, and only the DENOTING kinds (`term`, `field_notation`, `leading_dot`,
  `alias`) count.
- **The permission set.** By user name parts (`norm_parts(user_parts(.))`, so a private constant compares as its
  user name): the target, the record's `slot_consts`, the arm's **whole** core (the job manifest's `core`, not the
  record's `core_consts`, which only names the core rows one draw used), and the release's ambient constants
  (`ambient.jsonl`: 500 on v6a, none on the v5e release-b5).
- **Internal-detail names (ruling R-LP-3, 2026-10-24, "Exempt shown slots").** A name Lean calls an internal
  detail (`T._proof_1`, a `_`-prefixed or numeric component, a last component `match_N` / `proof_N` / `eq_N`) is
  outside BASE unless it is itself a slot or core row of that candidate's BASE (`Base.presented`;
  `v5e_verify.cites_outside_base`). One reached only through the target or the ambient list stays outside.
- **Search tactics.** Refused for a candidate with a `Base` only: before Lean by a whole, undotted token
  (`SEARCH_TACTIC_TOKENS`: `exact?`, `apply?`, `rw?`, `simp?`, `simpa?`, `aesop?`, `hint`, `says`, `rw_search`,
  `observe?`, …), and after Lean by a `T` record inside the proof span (`SEARCH_TACTIC_KINDS`, or any kind whose
  last component ends in `?`). They are not added to `FORBIDDEN_TOKENS`, so no other caller's verdicts move.
- **The verdicts.** A violation is `refused_citation`; a result with no `src` / `proof_off` / `refs` is
  `unverified`, never accepted. Both are failures everywhere `c` counts `accepted` only.
- **Gold does not pass by construction.** W is built by the same span classifier, but the check also depends on
  name resolution, the BASE assembly and the internal-detail rule. Measured on [S43f]'s gold controls (1,000
  targets × 3 arms, the real oracle): **996 / 1,000 per arm** under the rule as first built (the one new refusal,
  `Polynomial.Chebyshev.S_add_two`, cites its own slots `S.eq_3` / `S.eq_4`), and **997 / 1,000 per arm** after
  R-LP-3, which is the [S43f] figure (citation-check doc §2). `gold_accept_frac_min = 0.99` and
  `corrupt_accepted_max = 0` must be **re-run per slice under the new rule**.
- **The verdict key and the scorer.** Verdict lines carry a BASE digest (`base_digest`: the target, the slots and
  the arm's core, as sets). The scorer looks each draw record up under its **own** `base`
  (`v5e_score.verdict_of` → `VerdictMap.lookup`), in `join` and in `v5e_cli.load_controls`, so one text
  verified under two BASEs (an `a0+deps_removed` job beside the a0 headline) is answered per BASE. This holds
  for **tree (a4) records too**: `v5e_draw.tree_record` writes the same `base` a flat record's `base_fields`
  writes (round-8 fix — before it, a tree record carried `slot_consts` but no `base`, so a4 was scored by the
  two-part fallback), and `v5e_tree_print` copies each record through, so a printed tree draw keeps it
  (`tests/unit/test_eval_v5e_draw_tree.py::test_a_tree_record_carries_its_base_and_the_scorer_looks_it_up_per_base`).
  A record without `base` (drawn before S50) falls back to the two-part key, which refuses where two BASEs disagree; that
  refusal, like a verdict file whose sidecar disagrees with its bytes, is a `SystemExit` from `v5e-score`, not a
  traceback. **This was a scorer change, made on this branch** (an earlier version of this note said none was
  needed).
- **Evidence produced under another rule is refused.** Under `verify_citations = "on"`, `v5e-score` reads the
  meta of every verdict file it reads (the campaign's `verdicts/**` and the slice's `controls/<slice>/{gold,
  corrupt}.verdicts.jsonl`). A meta that is absent, or whose `citations` is not `on`, or a file with any line
  carrying no BASE digest, fails `eval.s50_accept_rule` (validity: every arm UNREAD); the rows are written and
  the command exits 1 with a `SystemExit` naming the files. The R11 tree control must record `citations = "on"`
  too (§8). Re-verify with `v5e-verify --citations on` (and `--reassemble-base` for draws written before S50).
  `eval.s50_accept_rule` is emitted, not added to `required_measurements`; the signer decides whether to require
  it.
- **Reported, not tuned.** The S43f regression (citation-check doc §2): 0 of 396 previously-accepted candidates
  become `refused_citation` (rule of three: below ~0.76% pooled). It is quoted at signing beside the bounds and
  not used to move them.
- **The A1 bridge mixes accept rules, and says so.** The bridge compares a1, verified under the citation check,
  with the v5e `none` reference column of a `per_target.jsonl` scored before S50, i.e. without it. A
  `per_target.jsonl` records no rule; `v5e_cli.load_bridge_reference` records the reference's rule as its
  `.meta.json`'s `citations` when present, else `BRIDGE_RULE_PRE_S50` ("off (pre-S50 …)"), and the scorer emits
  `eval.s50_bridge_reference_rule` (`{"arm", "reference", "mixed"}`, report-only), whose source says **THE BRIDGE
  MIXES ACCEPT RULES** when the two differ. The mix is disclosed, not corrected: the arm counts a draw citing
  outside its BASE as a failure and the reference does not. Its measured bound is the regression's
  `none`/epoch100 stratum (44 of 44 sampled former accepts still accepted: below ~6.8% at 95%) — a bound, not
  zero. Like `eval.s50_accept_rule`, the row is emitted and not added to `required_measurements`; the signer
  decides. (The alternative — re-verifying the reference campaign under `--citations on --reassemble-base` and
  re-scoring it — removes the mix and is not done here.)

**Lean** (`~/LeanDLLM-lp2/lean/scmd-lp`, branch `lean/lp2-surface`, at commit `15d48f4` (2026-10-24 18:52 UTC);
every Lean line number in this package is checked against that commit by a script, and the names are authoritative. At
`15d48f4`, per its commit record: 1,364 theorems checked by `Check.lean`; registers 12 open / 19 evidenced / 14
closed / 2 refuted; 3 premises (`GpuLinkIdeal`, `Sha256CollisionResistant`, `TreeGpuIdeal`). #22's text guard at
Python's own Unicode classes, `Scmd.Evidence.DiffTextGuardU`, is replayed two-sided on the same 2,694,712 texts
(2,694,712 corroborating, 0 refuting). It is reported beside #22 and folded into no register.)
- **The Python this section describes is pinned.** `Scmd.Verify.wpoCommit` (`Verify.lean:76`) is this branch's
  `590cf20`. `wpoVerifySha256` (`:80`), `wpoScoreSha256` (`:83`) and `wpoDraftSha256` (`:86`) are the sha256 of
  `scmd/lean/v5e_verify.py`, `scmd/eval/v5e_score.py` and the draft at that commit. `tools/check-pins.sh` §5 checks
  that the commit exists, checks the 3 digests, and checks 66 anchors: each cited definition must sit at its cited
  line at `590cf20`. Re-run on node1 2026-10-24: EXIT 0, 91/91 ok. **A change to those three files on this branch
  breaks the pin**, so it must be re-pinned in Lean as well as here.
- `Scmd.Verify.refOk` (`Verify.lean:551`, the negation of `cites_outside_base`, with R-LP-3's `shown` exemption),
  `citesOk` (`:567`), `citesOk_iff` (`:598`), `citesOk_refuses` (`:609`), `citesOk_refuses_unshown_internal`
  (`:620`), `citesOk_of_shown` (`:633`) and `CitesOk` (`:995`).
- `BaseBoundedClaim` (`:1209`) and `baseBounded` (`:1234`), `accepted_base_bounded` (`:1242`),
  `unpresented_not_accepted` (`:1257`), `citesOk_shown` (`:1288`), `search_not_accepted` (`:1296`).
- `accepted_sound` (`:1175`), `accepted_checks` (`:1197`) and `classify_accepted` (`:388`), with
  `Verdict.refusedCitation` (`inductive Verdict` `:91`, the constructor `refusedCitation` `:96`).
- **Modelled:** the stanza key `verify_citations` (`S50Thresholds.verifyCitations`, `Score.lean:311`;
  the draft's `some "on"`, `:320`) and the scorer's `eval.s50_accept_rule` refusal (`acceptRuleOk`,
  `Score/External.lean:512`; `validity_accept_rule`, `:1384`: every arm unread, the score failed).
- **The base-aware lookup is modelled (new at `15d48f4`).** `Scmd.Score.External.lookup3`
  (`Score/External.lean:250`) is `VerdictMap.lookup` / `verdict_of`: a draw carrying a `base` (flat or tree) is
  answered under its own BASE. `lookupRefused` (`:262`): only a base-less draw is refused, and only where two BASEs
  disagree. `drawRefused` (`:279`) applies the refusal to a draw. `twoBase_lookup` (`:461`) computes the draft's
  `a0` / `a0+deps_removed` case: one text, answered per BASE; a base-less draw refused; a third BASE unverified.
  At `f1ad999` the model refused based draws too.
- **Not modelled:** the A1 bridge's reference-side rule (`eval.s50_bridge_reference_rule`, round 8; report-only).

## 8. R11 at the scorer (#33): done on this branch

`v5e_score.s43f_measurements` decides which arms are tree arms: the stanza's `tree_arms`, plus any arm whose job
was drawn by a `TreeSampler`. A declared tree arm outside `arms` is a stanza error. When tree arms exist, it reads
the slice's tree gold control and emits `eval.s50_tree_gold_accept_frac.<slice>` = accepted / n_targets, bounded
by `gold_accept_frac_min`.

**A tree arm is UNREAD on the slice** (single-run verdict `undecided`; in the two-seed rule it cannot qualify, and
D7 is re-picked) when the control is any of:
- absent, or under a stanza with no `gold_accept_frac_min`;
- of another slice (`population_key`), another view (`view_id` vs the fixture entry's) or another population
  (`names_sha256` vs the slice's) — each compared when both sides record it; the row says which it could not
  compare (a control written before `names_sha256` was recorded is checked by key and size only);
- verified under another accept rule than the stanza's `verify_citations` (`citations` absent or not `on`);
- `source != "sidecar"`;
- a `--limit` sample, or not covering the slice;
- one whose own print-failure refusal fired (`refuse_tree_comparisons`, > 1% unprintable);
- below the bar.

**The text arms are untouched.** A tree *control* arm being unread does make every arm unread. Its numbers are
still emitted: an unread arm is unread, not unmeasured. The unread arm stays in the Holm family, which only raises
the others' adjusted p.

**Lean:**
- `Scmd.Tree.GoldControl.validity_tree_needs_control` and `validity_tree_below_bar` (`GoldControl.lean:342, 347`,
  over `Scmd.Score.Validity.ok`'s `isTree` conjunct).
- `ttGoldRow_pass_iff` (`:409`).
- **`R11ScorerClaim` (`:369`) is proved** (since `f1ad999`; `r11Scorer`, the theorem after it), through
  `Score.External.declared_tree_arm_decided_needs_control` (`Score/External.lean:1503`); `treeControlOk`
  (`:935`) carries the accept-rule and population refusals (`treeControlOk_needs_rule` `:970`,
  `treeControlOk_needs_population` `:976`).
- **Modelling note (discharged).** The Python refuses on eight conditions beyond `fracAtLeast` (slice, view,
  population sha, accept rule, source, sample, coverage, print refusal). `treeControlOk` models all eight
  (`populationKey`, `viewId`, `namesSha256`, `citations`, `source`, `limit`, `nTargets` against the population,
  `refuseTreeComparisons`), and `Score.External.validity` reads it. So the model does not predict a decided A4
  where the Python says unread.

## 9. Input provenance (#23): done on this branch, coordinated by name

`cmd_v5e_score` hashes every input it reads: verdict files, each read job's `draws.jsonl` + `manifest.json`, the
slice's control draws/manifests/verdicts, the floor, the tree control, the pointer-emission records (`ptr/*.json`)
and the bridge reference. It emits
`eval.s50_input_sha256` (`measured`: counts by status plus per-file `{sha256, sidecar}`, paths relative to the
campaign).

**The sidecar contract — one contract, one reader** (`scmd/common/sidecar.py`, used by the verifier's
`check_sha256_sidecar` and the scorer's `provenance_of` alike):
- the sidecar is `<file>.sha256`, written by the file's writer right after it closes the file
  (`write_sha256_sidecar`, `sha256sum` format: `<hex>  <basename>`);
- its stripped text is either a JSON object whose `sha256` field is the digest, or text whose first whitespace
  token is the digest — so a bare hex line and `sha256sum` output are both accepted;
- the digest is the 64-character hex sha256 of the file's bytes (upper case is folded); anything else (an empty
  file, `{}`, a short or non-hex token) is **malformed**.

Statuses:
- `verified` and `absent` pass. An absent sidecar is recorded, because sidecars postdate most files.
- `mismatch` and `malformed` **fail validity, so every arm is UNREAD**: a file rewritten after its writer hashed
  it is not the measured file.
- A sidecar `x.jsonl.sha256` is never globbed as a verdict file: `verdicts/**/*.jsonl` does not match it.

**Writers that record a sidecar:**
- `write_verdicts`, for the verdict file and its meta (every `v5e-verify`, `v5e-floor` and tree-control verdict
  file);
- `v5e-draw`, for `draws.jsonl` and `manifest.json` (`run_draws`, `v5e_draw.py:696, 708`; the gold/corrupt
  controls, `v5e_cli.py:619, 623`);
- `v5e-print-trees` (`v5e_tree_print.write_printed_job`), for the printed layer's `draws.jsonl`, `prints.jsonl`
  and `manifest.json`;
- `v5e-floor`, for `floor.json`; `v5e-ptr`, for its output; `tree_gold_control.py`, for `control.json`.

**One difference in the reading path.** `v5e_verify.read_verdicts` REFUSES a verdict file whose sidecar disagrees
or is malformed (`VerifyError`), so for verdict files the scorer stops before it writes the provenance row;
`v5e-score` turns that into a `SystemExit` with the message (no traceback). For every other input the mismatch
reaches the row and fails validity, as above.

**Lean:**
- `Scmd.Score.External.CampaignIsObservedClaim` (`Score/External.lean:1821`), the premise of
  `accepted_is_observed` (`:1834`). Its `LineObserved sha` coupling is what a replay of these hashes would discharge.
- The row is the card-side record the plan's C3 "Provenance" step (#32 TtLink, #15 StepCoupling, #23) replays.

## 10. Follow-up, not built: kernel-level `term_refs` (report-only)

Add an opt-in `term_refs` to the oracle in scmd-bench `v6/wp-d`'s `ScmdOracle/RowCheck.lean`, beside `audit`.
It touches the other repo's branch, so it is listed here rather than built.

**It is never the accept rule.** On 3,000 release rows, 65.6% of gold proofs reference, at kernel level, a
premise-role constant outside W ∪ ambient500, because simp/omega/decide lemmas appear in no text span. The
constitution does not claim kernel sufficiency for a source-level BASE (`Certified`'s docstring, `Constitution.lean:1026-1030`, in
the `scmd-spec` package under `lean/scmd-lp/.lake/packages/scmd-spec/spec/`, at `ed45d7f`, the rev that
`15d48f4`'s `lake-manifest.json` pins).

The Lean surface already names its row `eval.s50_kernel_cites_outside_frac` (`kernelOutsideKey`,
`Verify.lean:1337`) and has **no
Python producer**. **Do not add it to `required_measurements` until one exists.** The draft's producer test would
refuse it, correctly.

**Lean:**
- `Scmd.Verify.KernelBaseBoundedReading` (`:1318`, explicitly NOT a claim); `Sufficient` is not claimed of an
  accepted candidate.
- `kernelOutside` (`:1334`) and `kernelOutside_le` (`:1339`).

## 11. Lean theorems this branch made stale, and where the restatement stands

These modelled the draft at `47b70ba`, whose `arms_by_tier` keys were `pilot40m-v6-{a0,a1,a4,a8}`. The Lean owner
has restated them on `lean/lp2-surface` (since commit `f1ad999`; the lines are at `15d48f4`):
- **Restated.** The `47b70ba` statements are kept under a `_47b70ba` suffix over `s50DraftStanza47b70ba`
  (`a0RunTier_not_in_draft_47b70ba` `Score/External.lean:1688`, `labelOf_a0_47b70ba` `:1691`,
  `a0_handoff_refused_47b70ba` `:1735`, `a0_handoff_exit_47b70ba` `:1743`, `a0_handoff_exit_any_gates_47b70ba`
  `:1778`; `Scmd.Pressures.headline_unresolved_under_draft_47b70ba` `Pressures.lean:795`), and the current draft
  has `a0RunTier_in_draft` (`Score/External.lean:1643`), `a0_handoff_label` (`:1652`), `labelOf_a0` (`:1658`),
  `a0_handoff_control` (`:1666`), `s50Draft_a4_placeholder` (`:1599`), `s50Draft_control` (`:1603`) and
  `a1RunTier_in_draft` (`:1647`).
- **The train → score boundary now holds for A0, A1 and A8** (`ScmdReal.Pipeline`): `gen1_beta_score_fails`
  (`Pipeline.lean:1038`), `a1_handoff_fails_provenance` (`:1048`) and `a8_handoff_score_fails` (`:1055`) each fail at
  the provenance check alone (the names are round 7's). `Pipeline.lean:1160-1167` cites
  `headline_unresolved_under_draft_47b70ba` by its new name.
- **Restated too:** `Scmd.Tree.Launch.a4DraftTier` (`Tree/Launch.lean:57`) holds the placeholder string, and
  `a4_has_no_config` (`:62`) is stated over it.
- **Modelled (since `f1ad999`):** the stanza key `verify_citations`, the scorer's `eval.s50_accept_rule` refusal
  (§7) and the tree control's `citations` / `names_sha256` refusals (§8). **New at `15d48f4`:** the scorer's
  base-aware draw lookup (`lookup3`, `lookupRefused`, `drawRefused`, `twoBase_lookup`; §7), and the pin of the
  Python to this branch's `590cf20` (`wpoCommit`; §7). **Not modelled:** round 8's
  `eval.s50_bridge_reference_rule` (§7, report-only).

## 12. Verification on this branch

```
cd ~/LeanDLLM-s50pkg
PYTHONNOUSERSITE=1 nice -n 10 ~/miniconda3/envs/scmd/bin/python -m pytest -q \
  tests/unit/test_v6_gates_draft.py tests/unit/test_v5e_score_r11.py tests/unit/test_eval_v5e_score.py \
  tests/unit/test_eval_tt_score.py tests/unit/test_gate_key_producers.py tests/unit/test_lean_v5e_verify.py \
  tests/unit/test_lean_v5e_verify_oracle.py tests/unit/test_train_v6_configs.py \
  tests/unit/test_v5e_verify_citations.py tests/unit/test_tree_lean_drivers.py tests/unit/test_lean_tree_print.py
# the round's gate: every v5e / v6-gates / tree-gold test
PYTHONNOUSERSITE=1 nice -n 10 ~/miniconda3/envs/scmd/bin/python -m pytest tests/unit -q -k "v5e or v6_gates or tree_gold or sidecar or common_imports"
```

The scorer-side paths need no Lean, REPL or GPU: R11, the accept-rule refusal and provenance are pure functions of
the files a campaign holds. The one oracle run of this round is the gold control re-run under R-LP-3
(citation-check doc §2). The R11 and provenance paths' real-data exercise is still the first per-slice tree gold
control (§6.4) and the first verify job that writes sidecars (§9).
