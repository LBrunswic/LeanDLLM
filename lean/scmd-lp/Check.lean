import Core
import Core.Instances
import Scmd
import ScmdReal
/-!
# Check — `#print axioms` of every theorem of `Core/`, `Scmd/` and `ScmdReal/`

Not part of a library. Build the libraries, then run from the package root:

    lake env lean Check.lean

The list is GENERATED, not written: a metaprogram run over the environment of `Core`, `Scmd` and `ScmdReal` (the
library roots, which import every module under those directories) lists every constant that is a theorem, was
declared in one of those modules, carries a source range (so it is written in the source, not an auxiliary such as
`mk.inj` or an equation lemma), and is not private. Prop-valued structure fields (`Draws.Lawful.inject_shown`, …)
are theorems by that test and are listed too. Re-generate after adding a theorem:

    lake env lean gen.lean     # writes /tmp/lp2gen/{theorems,private}.tsv, from which this file is written

where `gen.lean` is (one `#print axioms` line per `theorems.tsv` row, grouped by module):

```
import Lean
import Core
import Scmd
import ScmdReal
open Lean

def ours (m : Name) : Bool :=
  let r := m.getRoot
  r == `Core || r == `Scmd || r == `ScmdReal

#eval show CoreM Unit from do
  let env ← getEnv
  let mut out : Array (String × String) := #[]
  let mut priv : Array (String × String) := #[]
  for (n, ci) in env.constants.map₁.toList do
    match ci with
    | .thmInfo _ =>
      match env.getModuleIdxFor? n with
      | some idx =>
        let m := env.header.moduleNames[idx.toNat]!
        if ours m && m != `Scmd && m != `ScmdReal then
          let hasRange := (← findDeclarationRanges? n).isSome
          if !hasRange then pure ()
          else if isPrivateName n then priv := priv.push (m.toString, n.toString)
          else if n.isInternalDetail then pure ()
          else out := out.push (m.toString, n.toString)
      | none => pure ()
    | _ => pure ()
  let sorted := out.qsort (fun a b => a.1 < b.1 || (a.1 == b.1 && a.2 < b.2))
  IO.FS.writeFile "/tmp/lp2gen/theorems.tsv" (String.intercalate "\n" (sorted.toList.map (fun (m, n) => m ++ "\t" ++ n)) ++ "\n")
  let ps := priv.qsort (fun a b => a.1 < b.1 || (a.1 == b.1 && a.2 < b.2))
  IO.FS.writeFile "/tmp/lp2gen/private.tsv" (String.intercalate "\n" (ps.toList.map (fun (m, n) => m ++ "\t" ++ n)) ++ "\n")
  IO.println s!"{sorted.size} public theorems, {ps.size} private"
```

A theorem may depend on `propext`, `Classical.choice` and `Quot.sound` and nothing else; any other axiom in the
output is a defect. The file ends with the open-claim check (`claimApps` and the `#eval` after it): every entry of the
open-claim lists names its own declaration, and every `…Claim` definition is on a list; it raises an error otherwise. Private theorems cannot be named from here and are covered through the public theorems that use
them:
  `Core.Core` _private.Core.Core.0.Core.foldl_failed
  `Core.Core` _private.Core.Core.0.Core.join_status_ne_kernel
  `Scmd.Assembly.External` _private.Scmd.Assembly.External.0.Scmd.Assembly.External.mapM_ok
  `Scmd.Assembly.External` _private.Scmd.Assembly.External.0.Scmd.Assembly.External.spe_bounds
  `Scmd.Score.External` _private.Scmd.Score.External.0.Scmd.Score.External.readVerdicts_foldl
-/


-- Core/Core.lean
#print axioms Core.blame_never_optimizer_or_checker
#print axioms Core.effectiveTier_kernel_iff
#print axioms Core.effectiveTier_refuted
#print axioms Core.link_sound
#print axioms Core.resolve_sound
#print axioms Core.status_refuted_sticky

-- Scmd/Assembly.lean
#print axioms Scmd.Assembly.Draws.Lawful.distractors_count
#print axioms Scmd.Assembly.Draws.Lawful.distractors_fresh
#print axioms Scmd.Assembly.Draws.Lawful.distractors_limit
#print axioms Scmd.Assembly.Draws.Lawful.distractors_nodup
#print axioms Scmd.Assembly.Draws.Lawful.inject_distinct
#print axioms Scmd.Assembly.Draws.Lawful.inject_shown
#print axioms Scmd.Assembly.Draws.PoolLawful.member
#print axioms Scmd.Assembly.Draws.PoolLawful.stratumFirst
#print axioms Scmd.Assembly.buckets_le_canvas
#print axioms Scmd.Assembly.collateAt_rows
#print axioms Scmd.Assembly.companionsOf_inductive_le
#print axioms Scmd.Assembly.content_le_lpBucket
#print axioms Scmd.Assembly.content_le_ltBucket
#print axioms Scmd.Assembly.content_le_lyBucket
#print axioms Scmd.Assembly.fallbackChain_length
#print axioms Scmd.Assembly.kBucket_spec
#print axioms Scmd.Assembly.le_pow2
#print axioms Scmd.Assembly.lpBucket_shape
#print axioms Scmd.Assembly.ltBucket_shape
#print axioms Scmd.Assembly.lyBucket_shape
#print axioms Scmd.Assembly.min_mul_pow
#print axioms Scmd.Assembly.padTo_length
#print axioms Scmd.Assembly.plan_gold_distractors_le
#print axioms Scmd.Assembly.plan_k
#print axioms Scmd.Assembly.pow2Go_ge
#print axioms Scmd.Assembly.pow2Go_pow
#print axioms Scmd.Assembly.pow2_le_hi
#print axioms Scmd.Assembly.pow2_shape
#print axioms Scmd.Assembly.slotStream_own_prefix

-- Scmd/Assembly/External.lean
#print axioms Scmd.Assembly.External.batchOf_fits
#print axioms Scmd.Assembly.External.batch_real_fits
#print axioms Scmd.Assembly.External.collate_le_canvas
#print axioms Scmd.Assembly.External.decodedFiles_pinned
#print axioms Scmd.Assembly.External.examplesSeen_succ
#print axioms Scmd.Assembly.External.gen1_steps
#print axioms Scmd.Assembly.External.load_real
#print axioms Scmd.Assembly.External.log20261024_status
#print axioms Scmd.Assembly.External.model_exact
#print axioms Scmd.Assembly.External.pinnedHeader_matches_manifest
#print axioms Scmd.Assembly.External.positionAfter_counters
#print axioms Scmd.Assembly.External.stepBatches_from_assembly
#print axioms Scmd.Assembly.External.subModelStatus_untested
#print axioms Scmd.Assembly.External.tokensPerExample_gen1
#print axioms Scmd.Assembly.External.tokens_sum_examplesSeen

-- Scmd/Assembly/Shard.lean
#print axioms Scmd.Assembly.Shard.cells_example
#print axioms Scmd.Assembly.Shard.i32At_hole
#print axioms Scmd.Assembly.Shard.uLE_example

-- Scmd/Corpus.lean
#print axioms Scmd.Corpus.allPass_articles
#print axioms Scmd.Corpus.articleKeys_nodup
#print axioms Scmd.Corpus.articleVerdicts_keys
#print axioms Scmd.Corpus.betaDatabaseId_wellFormed
#print axioms Scmd.Corpus.beta_counts_eq_pinned
#print axioms Scmd.Corpus.certGreen_iff
#print axioms Scmd.Corpus.certifyPinned_in_domain
#print axioms Scmd.Corpus.certify_green_transfers
#print axioms Scmd.Corpus.constitutional_fragment
#print axioms Scmd.Corpus.gen1View_not_v6b
#print axioms Scmd.Corpus.inspectBeta_in_domain
#print axioms Scmd.Corpus.inspectPinned_in_domain
#print axioms Scmd.Corpus.pinnedDatabaseId_wellFormed
#print axioms Scmd.Corpus.pinned_accounting_identity
#print axioms Scmd.Corpus.pinned_unjudged_within_tolerance
#print axioms Scmd.Corpus.predict_inspectBeta
#print axioms Scmd.Corpus.row_sufficient
#print axioms Scmd.Corpus.v6bArticles_keys
#print axioms Scmd.Corpus.v6bCertObservation_in_domain
#print axioms Scmd.Corpus.v6bCert_allPass
#print axioms Scmd.Corpus.v6bCert_corroborates

-- Scmd/Corpus/Parity.lean
#print axioms Scmd.Corpus.Parity.budgetExceptions_length
#print axioms Scmd.Corpus.Parity.certInputs_agree
#print axioms Scmd.Corpus.Parity.certInputs_touched
#print axioms Scmd.Corpus.Parity.dB5Ruling_corroborates
#print axioms Scmd.Corpus.Parity.fileExceptions_length
#print axioms Scmd.Corpus.Parity.fileExceptions_text
#print axioms Scmd.Corpus.Parity.files_agree_off_exceptions
#print axioms Scmd.Corpus.Parity.gen1CorpusTier_evidence
#print axioms Scmd.Corpus.Parity.gen1_database_rests_on
#print axioms Scmd.Corpus.Parity.manifestCmd_in_domain
#print axioms Scmd.Corpus.Parity.mem_diffTables
#print axioms Scmd.Corpus.Parity.mem_keys_of_tlookup
#print axioms Scmd.Corpus.Parity.parityLog_accepted
#print axioms Scmd.Corpus.Parity.parityLog_corroborates
#print axioms Scmd.Corpus.Parity.parityPressure_tolerant
#print axioms Scmd.Corpus.Parity.sameEntries_sub
#print axioms Scmd.Corpus.Parity.sameEntries_sup
#print axioms Scmd.Corpus.Parity.sufficiencyCmd_in_domain
#print axioms Scmd.Corpus.Parity.sufficiency_agree_off_exceptions

-- Scmd/Geometry.lean
#print axioms Scmd.Geometry.heads_divide
#print axioms Scmd.Geometry.inDim_eq
#print axioms Scmd.Geometry.inDim_fits_uint16
#print axioms Scmd.Geometry.indexBase_eq
#print axioms Scmd.Geometry.index_after_output
#print axioms Scmd.Geometry.kBuckets_max
#print axioms Scmd.Geometry.output_inside_input
#print axioms Scmd.Geometry.overflowId_eq
#print axioms Scmd.Geometry.specials_inside
#print axioms Scmd.Geometry.vOut_eq

-- Scmd/Pressures.lean
#print axioms Scmd.Pressures.corpusGreen_source
#print axioms Scmd.Pressures.corrupt_real
#print axioms Scmd.Pressures.corrupt_tolerant
#print axioms Scmd.Pressures.decided_near
#print axioms Scmd.Pressures.draws_resolves
#print axioms Scmd.Pressures.draws_tolerant
#print axioms Scmd.Pressures.gold_not_tolerant_round2
#print axioms Scmd.Pressures.gold_real
#print axioms Scmd.Pressures.gold_tolerant
#print axioms Scmd.Pressures.headlineDecided_tolerant
#print axioms Scmd.Pressures.headline_real
#print axioms Scmd.Pressures.headline_unresolved_default_gates
#print axioms Scmd.Pressures.headline_unresolved_under_draft
#print axioms Scmd.Pressures.inputsOf_run
#print axioms Scmd.Pressures.key_of_matchesIn
#print axioms Scmd.Pressures.le_foldl_min
#print axioms Scmd.Pressures.length_eq_counts
#print axioms Scmd.Pressures.mem_replaySteps
#print axioms Scmd.Pressures.mem_run
#print axioms Scmd.Pressures.mem_run_const
#print axioms Scmd.Pressures.mem_run_input
#print axioms Scmd.Pressures.nAccepted_eq_counts
#print axioms Scmd.Pressures.nAccepted_near
#print axioms Scmd.Pressures.nAccepted_near_eq
#print axioms Scmd.Pressures.nUnverified_near_eq
#print axioms Scmd.Pressures.nUnverified_run
#print axioms Scmd.Pressures.nearTrace_eq_of_exact
#print axioms Scmd.Pressures.nearTrace_inputs
#print axioms Scmd.Pressures.nearTrace_length
#print axioms Scmd.Pressures.near_accepted
#print axioms Scmd.Pressures.near_unverified
#print axioms Scmd.Pressures.parity_source
#print axioms Scmd.Pressures.preLean_ne_unverified
#print axioms Scmd.Pressures.ptrGuard_prefix
#print axioms Scmd.Pressures.ptrGuard_short
#print axioms Scmd.Pressures.ptrNotBlind_resolves
#print axioms Scmd.Pressures.round6_at_bar
#print axioms Scmd.Pressures.round6_tie_even
#print axioms Scmd.Pressures.runTokenizerHandoff_fails
#print axioms Scmd.Pressures.run_inputs
#print axioms Scmd.Pressures.s50Draft_bounds
#print axioms Scmd.Pressures.semVerdict_ne_unverified
#print axioms Scmd.Pressures.shardVocab_pilot_real
#print axioms Scmd.Pressures.shardVocab_pilot_resolves
#print axioms Scmd.Pressures.shardVocab_tolerant
#print axioms Scmd.Pressures.sources_known
#print axioms Scmd.Pressures.unverified_real
#print axioms Scmd.Pressures.unverified_resolves
#print axioms Scmd.Pressures.unverified_tolerant
#print axioms Scmd.Pressures.verdictOfName_name

-- Scmd/Pressures/Rulings.lean
#print axioms Scmd.Pressures.dB5_in_log
#print axioms Scmd.Pressures.eq_listen_of_isListen
#print axioms Scmd.Pressures.pending_not_rulings
#print axioms Scmd.Pressures.pending_untested
#print axioms Scmd.Pressures.rGpuEps_cites_block
#print axioms Scmd.Pressures.replay_listen
#print axioms Scmd.Pressures.ruling_sources_corroborated
#print axioms Scmd.Pressures.rulings_listen
#print axioms Scmd.Pressures.rulings_numbered
#print axioms Scmd.Pressures.rulings_status
#print axioms Scmd.Pressures.sourceObservations_ruling
#print axioms Scmd.Pressures.status_listen

-- Scmd/Score.lean
#print axioms Scmd.Score.Verdict.decodeError_not_success
#print axioms Scmd.Score.Verdict.ofTag?_eq_ofName?
#print axioms Scmd.Score.Verdict.ofTag?_tag
#print axioms Scmd.Score.Verdict.success_eq_credited
#print axioms Scmd.Score.Verdict.success_iff
#print axioms Scmd.Score.Verdict.tag_eq_name
#print axioms Scmd.Score.Verdict.unverified_not_success
#print axioms Scmd.Score.choose_eq_zero_of_lt
#print axioms Scmd.Score.choose_le_succ
#print axioms Scmd.Score.choose_mono
#print axioms Scmd.Score.choose_pos
#print axioms Scmd.Score.choose_succ_succ
#print axioms Scmd.Score.choose_zero_right
#print axioms Scmd.Score.choose_zero_succ
#print axioms Scmd.Score.counts_c_le_n
#print axioms Scmd.Score.length_pascalRow
#print axioms Scmd.Score.passAtK?_isSome
#print axioms Scmd.Score.passAtK?_mem_unit
#print axioms Scmd.Score.passAtK?_mono_c
#print axioms Scmd.Score.passAtK?_one
#print axioms Scmd.Score.passAtK?_refuses
#print axioms Scmd.Score.passAtK?_zero
#print axioms Scmd.Score.round6_at_bar
#print axioms Scmd.Score.s50Better_sound
#print axioms Scmd.Score.s50Draft_drawsMin
#print axioms Scmd.Score.s50Read_invalid
#print axioms Scmd.Score.singleRead_small_gain

-- Scmd/Score/External.lean
#print axioms Scmd.Score.External.FloorCmd.argv_required
#print axioms Scmd.Score.External.a0RunTier_not_in_draft
#print axioms Scmd.Score.External.a0_handoff_exit
#print axioms Scmd.Score.External.a0_handoff_exit_any_gates
#print axioms Scmd.Score.External.a0_handoff_refused
#print axioms Scmd.Score.External.a1RunTier_in_draft
#print axioms Scmd.Score.External.accepted_is_observed
#print axioms Scmd.Score.External.battery_length
#print axioms Scmd.Score.External.controls_observed
#print axioms Scmd.Score.External.defaultGatesStages_length
#print axioms Scmd.Score.External.default_gates_refused
#print axioms Scmd.Score.External.default_s50_in_domain
#print axioms Scmd.Score.External.drawVerdict_accepted
#print axioms Scmd.Score.External.exit_observed
#print axioms Scmd.Score.External.floor_refuses_incomplete
#print axioms Scmd.Score.External.gain_row_exact
#print axioms Scmd.Score.External.jobs_not_controls
#print axioms Scmd.Score.External.labelOf_a0
#print axioms Scmd.Score.External.mapM_none
#print axioms Scmd.Score.External.mem_floorReach
#print axioms Scmd.Score.External.mem_of_lookup
#print axioms Scmd.Score.External.mem_of_lookup_gen
#print axioms Scmd.Score.External.no_stanza_refused
#print axioms Scmd.Score.External.predict_exit
#print axioms Scmd.Score.External.readVerdicts_mem
#print axioms Scmd.Score.External.rows_observed
#print axioms Scmd.Score.External.s50Draft_control
#print axioms Scmd.Score.External.s50_not_in_default
#print axioms Scmd.Score.External.stanzaAt_default_none
#print axioms Scmd.Score.External.stanzaAt_mem
#print axioms Scmd.Score.External.stanza_depends_on_gates
#print axioms Scmd.Score.External.stanza_eq_draft
#print axioms Scmd.Score.External.textLayer_refuses_raw_tree
#print axioms Scmd.Score.External.unread_undecided

-- Scmd/Store.lean
#print axioms Scmd.Store.CheckpointMeta.schema_zero_ok
#print axioms Scmd.Store.CheckpointMeta.validWithPt_validWith
#print axioms Scmd.Store.replayEvalsChecked_eq
#print axioms Scmd.Store.replayRun_identity
#print axioms Scmd.Store.replayStepsChecked_eq
#print axioms Scmd.Store.replaySteps_append
#print axioms Scmd.Store.replaySteps_resume
#print axioms Scmd.Store.run_tokenizer_observed
#print axioms Scmd.Store.stepColumns_length
#print axioms Scmd.Store.storeLink_wf
#print axioms Scmd.Store.tokenizerIdentity_cst2k

-- Scmd/Tok.lean
#print axioms Scmd.Tok.Tokenizer.cpEncode_cps
#print axioms Scmd.Tok.Tokenizer.cp_roundTrip
#print axioms Scmd.Tok.cutEos_append_eos
#print axioms Scmd.Tok.decodeProof_eos_blind
#print axioms Scmd.Tok.decodeProof_index_errors
#print axioms Scmd.Tok.kept_clean
#print axioms Scmd.Tok.named_index
#print axioms Scmd.Tok.named_overflow
#print axioms Scmd.Tok.resolveAll_error_of_mem
#print axioms Scmd.Tok.roundTrip_rate
#print axioms Scmd.Tok.v08_of_roundTrip

-- Scmd/Tok/Codec.lean
#print axioms Scmd.Tok.Codec.measure_real
#print axioms Scmd.Tok.Codec.predict_noUnk
#print axioms Scmd.Tok.Codec.predict_roundTrip
#print axioms Scmd.Tok.Codec.rtOf_true_of_roundTripOn
#print axioms Scmd.Tok.Codec.unkOf_zero

-- Scmd/Tok/Fit.lean
#print axioms Scmd.Tok.Fit.card_real
#print axioms Scmd.Tok.Fit.domain_eq
#print axioms Scmd.Tok.Fit.fitLink_status
#print axioms Scmd.Tok.Fit.fit_observed
#print axioms Scmd.Tok.Fit.fit_real
#print axioms Scmd.Tok.Fit.log20261024_exact
#print axioms Scmd.Tok.Fit.log20261024_status
#print axioms Scmd.Tok.Fit.model_exact
#print axioms Scmd.Tok.Fit.pinnedCard_facts
#print axioms Scmd.Tok.Fit.pinnedCard_handoffFields
#print axioms Scmd.Tok.Fit.pinnedCard_isCst2kV6
#print axioms Scmd.Tok.Fit.readBack_status
#print axioms Scmd.Tok.Fit.replay_exactLog
#print axioms Scmd.Tok.Fit.status_exactLog
#print axioms Scmd.Tok.Fit.vRule_large

-- Scmd/Tree.lean
#print axioms Scmd.Tree.PartialTree.available_sub_openHoles
#print axioms Scmd.Tree.PartialTree.pathAux_length
#print axioms Scmd.Tree.PartialTree.path_length
#print axioms Scmd.Tree.Policy.name_index
#print axioms Scmd.Tree.TreeLayout.consBase_gt
#print axioms Scmd.Tree.TreeLayout.consOutput_ge
#print axioms Scmd.Tree.TreeLayout.consOutput_lt
#print axioms Scmd.Tree.estimator_exact_toy_fork
#print axioms Scmd.Tree.estimator_mixed_biased
#print axioms Scmd.Tree.features_hole_mask
#print axioms Scmd.Tree.idClasses_specials_not_token
#print axioms Scmd.Tree.legalMask_length
#print axioms Scmd.Tree.pilotLayout_ids
#print axioms Scmd.Tree.toy_features_parity
#print axioms Scmd.Tree.toy_order
#print axioms Scmd.Tree.toy_valid
#print axioms Scmd.Tree.toy_weights
#print axioms Scmd.Tree.treeInputKeys_sub

-- Scmd/Tree/GoldControl.lean
#print axioms Scmd.Tree.GoldControl.gold_refused_bad_pins
#print axioms Scmd.Tree.GoldControl.passAt_is_s50
#print axioms Scmd.Tree.GoldControl.reduce_empty
#print axioms Scmd.Tree.GoldControl.reduce_pass
#print axioms Scmd.Tree.GoldControl.ttGoldRow_missing
#print axioms Scmd.Tree.GoldControl.ttGoldRow_pass_iff
#print axioms Scmd.Tree.GoldControl.tt_refusal_predicted
#print axioms Scmd.Tree.GoldControl.validity_tree_below_bar
#print axioms Scmd.Tree.GoldControl.validity_tree_needs_control

-- Scmd/Tree/Launch.lean
#print axioms Scmd.Tree.Launch.a4Draw_admitted
#print axioms Scmd.Tree.Launch.a4_has_no_config
#print axioms Scmd.Tree.Launch.flat_draw_tree_flag_refused
#print axioms Scmd.Tree.Launch.treeRunTiers_wf
#print axioms Scmd.Tree.Launch.tree_ar_pairing
#print axioms Scmd.Tree.Launch.tree_draw_gold_refused
#print axioms Scmd.Tree.Launch.tree_draw_needs_sidecar
#print axioms Scmd.Tree.Launch.tree_eval_refused
#print axioms Scmd.Tree.Launch.tree_gate_refused
#print axioms Scmd.Tree.Launch.x067_x068_checkTree

-- Scmd/Tree/Sampler.lean
#print axioms Scmd.Tree.Sampler.counter_parity
#print axioms Scmd.Tree.Sampler.drawAt_frontierRandom_one
#print axioms Scmd.Tree.Sampler.holeMask_padded
#print axioms Scmd.Tree.Sampler.selfId_geometry
#print axioms Scmd.Tree.Sampler.toy_grammarOk

-- Scmd/Tree/Sidecar.lean
#print axioms Scmd.Tree.Sidecar.flat_checkpoint_refused_as_tree
#print axioms Scmd.Tree.Sidecar.loadProblems_own_view
#print axioms Scmd.Tree.Sidecar.rebuilt_sidecar_refused
#print axioms Scmd.Tree.Sidecar.refused_on_foreign_population

-- Scmd/Verify.lean
#print axioms Scmd.Verify.Harness.verdict_classify
#print axioms Scmd.Verify.Harness.verdict_ne_accepted
#print axioms Scmd.Verify.OraclePins.forRelease_ok
#print axioms Scmd.Verify.Verdict.ofName_name
#print axioms Scmd.Verify.accepted_checks
#print axioms Scmd.Verify.accepted_sound
#print axioms Scmd.Verify.admits_pins
#print axioms Scmd.Verify.classify_accepted
#print axioms Scmd.Verify.domain_refuses_split_release
#print axioms Scmd.Verify.gold_proves
#print axioms Scmd.Verify.near_accepted_iff
#print axioms Scmd.Verify.near_unverified_iff
#print axioms Scmd.Verify.preLean_ne_accepted
#print axioms Scmd.Verify.preLean_noGuard
#print axioms Scmd.Verify.preLean_refusedText
#print axioms Scmd.Verify.semVerdict_accepted
#print axioms Scmd.Verify.semVerdict_credited
#print axioms Scmd.Verify.semVerdict_unverified
#print axioms Scmd.Verify.textGuard_clean
#print axioms Scmd.Verify.textGuard_guillemet
#print axioms Scmd.Verify.textGuard_native
#print axioms Scmd.Verify.textGuard_sorry
#print axioms Scmd.Verify.unverified_predicted

-- Scmd/Verify/Observable.lean
#print axioms Scmd.Verify.Observable.read_eq
#print axioms Scmd.Verify.Observable.verdictOf_name

-- Scmd/View.lean
#print axioms Scmd.View.buildLog20261024_status
#print axioms Scmd.View.build_v6aEncode
#print axioms Scmd.View.classifyRows_identity
#print axioms Scmd.View.classifyRows_length
#print axioms Scmd.View.contractTok_refuses_key
#print axioms Scmd.View.contract_eq_contractTok
#print axioms Scmd.View.contract_refuses_hidden_core
#print axioms Scmd.View.decodedFiles_pinned
#print axioms Scmd.View.kind_pointer
#print axioms Scmd.View.model_exact
#print axioms Scmd.View.options_split
#print axioms Scmd.View.ownView_print
#print axioms Scmd.View.ownView_spelled
#print axioms Scmd.View.pinned_tokHandoff
#print axioms Scmd.View.pointer_named_iff_presented
#print axioms Scmd.View.pointer_ne_self
#print axioms Scmd.View.predict_v6aEncode
#print axioms Scmd.View.slotStream_head
#print axioms Scmd.View.steps_per_epoch
#print axioms Scmd.View.tokHandoff_ok_ids
#print axioms Scmd.View.trainable_eq
#print axioms Scmd.View.v6aEncode_contract
#print axioms Scmd.View.v6aEncode_geometry
#print axioms Scmd.View.v6aEncode_identity
#print axioms Scmd.View.v6aEncode_markers
#print axioms Scmd.View.v6aEncode_toConstitution
#print axioms Scmd.View.v6aEncode_valid
#print axioms Scmd.View.valid_refuses_absolute_artifact
#print axioms Scmd.View.valid_refuses_empty_artifact
#print axioms Scmd.View.viewTok_pointer

-- Scmd/View/PostBuild.lean
#print axioms Scmd.View.PostBuild.ambient500_real
#print axioms Scmd.View.PostBuild.commandLog_status
#print axioms Scmd.View.PostBuild.commands_corroborate
#print axioms Scmd.View.PostBuild.domain_split
#print axioms Scmd.View.PostBuild.log20261024_status
#print axioms Scmd.View.PostBuild.model_exact
#print axioms Scmd.View.PostBuild.observed_eq_predicted
#print axioms Scmd.View.PostBuild.pinnedAmbient500_counts
#print axioms Scmd.View.PostBuild.pinnedSplits_counts
#print axioms Scmd.View.PostBuild.pinnedSplits_names
#print axioms Scmd.View.PostBuild.pinned_guards
#print axioms Scmd.View.PostBuild.readBack_status
#print axioms Scmd.View.PostBuild.splits_real

-- ScmdReal/Arch.lean
#print axioms ScmdReal.Arch.Attn.apply_congr_keys
#print axioms ScmdReal.Arch.Attn.apply_perm_keys
#print axioms ScmdReal.Arch.PrefixDet.comp
#print axioms ScmdReal.Arch.PrefixDet.pointwise
#print axioms ScmdReal.Arch.PrefixDet.residual
#print axioms ScmdReal.Arch.Shape.hK
#print axioms ScmdReal.Arch.Shape.hLp
#print axioms ScmdReal.Arch.Shape.hLt
#print axioms ScmdReal.Arch.Shape.hLy
#print axioms ScmdReal.Arch.anchorH_permute
#print axioms ScmdReal.Arch.anchorTerm_permute
#print axioms ScmdReal.Arch.anchorVec_permute
#print axioms ScmdReal.Arch.coreAnchor_permute
#print axioms ScmdReal.Arch.crossAttn_prefixDet
#print axioms ScmdReal.Arch.decHidden_permute
#print axioms ScmdReal.Arch.decIn_permute
#print axioms ScmdReal.Arch.decLayer_prefixDet
#print axioms ScmdReal.Arch.decays_iff
#print axioms ScmdReal.Arch.exchangeableMass_v6
#print axioms ScmdReal.Arch.forward_causal
#print axioms ScmdReal.Arch.forward_equivariant
#print axioms ScmdReal.Arch.handleOf_isSome_iff
#print axioms ScmdReal.Arch.iterLayers_prefixDet
#print axioms ScmdReal.Arch.jointLogits_permute
#print axioms ScmdReal.Arch.lp_le_lt
#print axioms ScmdReal.Arch.memKeep_permute
#print axioms ScmdReal.Arch.memory_permute
#print axioms ScmdReal.Arch.pointer_equivariant
#print axioms ScmdReal.Arch.pooled_absent
#print axioms ScmdReal.Arch.pooled_permute
#print axioms ScmdReal.Arch.probs_absent
#print axioms ScmdReal.Arch.probs_mask
#print axioms ScmdReal.Arch.ptrAuxSum_nonneg
#print axioms ScmdReal.Arch.selfAttn_prefixDet
#print axioms ScmdReal.Arch.slotLen_le
#print axioms ScmdReal.Arch.slotMem_permute
#print axioms ScmdReal.Arch.softmaxOn_congr
#print axioms ScmdReal.Arch.softmaxOn_out
#print axioms ScmdReal.Arch.softmaxOn_perm
#print axioms ScmdReal.Arch.support_absent
#print axioms ScmdReal.Arch.support_mask
#print axioms ScmdReal.Arch.support_permute
#print axioms ScmdReal.Arch.targetEnc_permute
#print axioms ScmdReal.Arch.tier_width
#print axioms ScmdReal.Arch.vocab_invariant

-- ScmdReal/Arch/Tiers.lean
#print axioms ScmdReal.Arch.Tiers.expectedParams_v6
#print axioms ScmdReal.Arch.Tiers.init_noise_seed_coupled
#print axioms ScmdReal.Arch.Tiers.microV6_geometry
#print axioms ScmdReal.Arch.Tiers.modelled_registry
#print axioms ScmdReal.Arch.Tiers.numScalars_eq
#print axioms ScmdReal.Arch.Tiers.pilot40m_v6_tiers
#print axioms ScmdReal.Arch.Tiers.pilotTree_switches
#print axioms ScmdReal.Arch.Tiers.pilotV6Dv_not_modelled
#print axioms ScmdReal.Arch.Tiers.pilotV6Dv_switches
#print axioms ScmdReal.Arch.Tiers.pilotV6_geometry
#print axioms ScmdReal.Arch.Tiers.pilotV6_switches
#print axioms ScmdReal.Arch.Tiers.registry_length
#print axioms ScmdReal.Arch.Tiers.smallV6_geometry
#print axioms ScmdReal.Arch.Tiers.tierKey_ignores_H
#print axioms ScmdReal.Arch.Tiers.tierParams_dims
#print axioms ScmdReal.Arch.Tiers.undecidable_pairs
#print axioms ScmdReal.Arch.Tiers.v6_keys_unique
#print axioms ScmdReal.Arch.Tiers.v6_modelled

-- ScmdReal/Gpu.lean
#print axioms ScmdReal.Gpu.Checkpoint.close_zero
#print axioms ScmdReal.Gpu.EvalRow.close_zero
#print axioms ScmdReal.Gpu.GpuLink.mono
#print axioms ScmdReal.Gpu.Obs.close_mono
#print axioms ScmdReal.Gpu.Obs.close_refl
#print axioms ScmdReal.Gpu.Obs.close_zero
#print axioms ScmdReal.Gpu.Setup.denAt_flat
#print axioms ScmdReal.Gpu.Setup.dvOf_none
#print axioms ScmdReal.Gpu.Setup.numAt_flat
#print axioms ScmdReal.Gpu.StepRow.close_zero
#print axioms ScmdReal.Gpu.arDraw_in_domain
#print axioms ScmdReal.Gpu.arDraw_predict
#print axioms ScmdReal.Gpu.baseLr_eq_peak
#print axioms ScmdReal.Gpu.cdecide_eq_true
#print axioms ScmdReal.Gpu.classify_corroborating_iff
#print axioms ScmdReal.Gpu.classify_refuting_of_ne
#print axioms ScmdReal.Gpu.closeO_mono
#print axioms ScmdReal.Gpu.closeO_zero
#print axioms ScmdReal.Gpu.closeR_mono
#print axioms ScmdReal.Gpu.closeR_zero
#print axioms ScmdReal.Gpu.control_domain_iff
#print axioms ScmdReal.Gpu.control_observed
#print axioms ScmdReal.Gpu.control_predict
#print axioms ScmdReal.Gpu.control_reads_no_checkpoint
#print axioms ScmdReal.Gpu.corruptIdsAt_moves
#print axioms ScmdReal.Gpu.corruptIds_moves
#print axioms ScmdReal.Gpu.corrupt_controlTarget
#print axioms ScmdReal.Gpu.corrupt_others_length
#print axioms ScmdReal.Gpu.corrupt_pick_mem
#print axioms ScmdReal.Gpu.decayShape_f_zero
#print axioms ScmdReal.Gpu.dvDraw_predicted
#print axioms ScmdReal.Gpu.dvLaunch_predicted
#print axioms ScmdReal.Gpu.forall₂_eq
#print axioms ScmdReal.Gpu.gen1Setup_matches
#print axioms ScmdReal.Gpu.gold_controlTarget
#print axioms ScmdReal.Gpu.gpuLink_tier_open
#print axioms ScmdReal.Gpu.gpuLink_untested
#print axioms ScmdReal.Gpu.gpu_link_sound
#print axioms ScmdReal.Gpu.gpu_link_sound_exact
#print axioms ScmdReal.Gpu.heldout_gen1
#print axioms ScmdReal.Gpu.lrPrefix_sound
#print axioms ScmdReal.Gpu.lt_vOut_add
#print axioms ScmdReal.Gpu.model0_exact
#print axioms ScmdReal.Gpu.near0_iff
#print axioms ScmdReal.Gpu.nearTrace_zero
#print axioms ScmdReal.Gpu.near_iff
#print axioms ScmdReal.Gpu.observed_eq_predict
#print axioms ScmdReal.Gpu.pilotLaunch_proofEos
#print axioms ScmdReal.Gpu.pilotLaunch_schedR
#print axioms ScmdReal.Gpu.proofEos_not_enforced
#print axioms ScmdReal.Gpu.refuting_of_step_loss_ne
#print axioms ScmdReal.Gpu.replay_head_refuted
#print axioms ScmdReal.Gpu.replay_refuted_of_ne
#print axioms ScmdReal.Gpu.runSteps_rows
#print axioms ScmdReal.Gpu.s50_toSampler
#print axioms ScmdReal.Gpu.specials_le
#print axioms ScmdReal.Gpu.stepRow_loss
#print axioms ScmdReal.Gpu.targetRecords_depsRemoved
#print axioms ScmdReal.Gpu.trainStep_loss_exact
#print axioms ScmdReal.Gpu.tryStep_row

-- ScmdReal/Gpu/Discrete.lean
#print axioms ScmdReal.Gpu.Discrete.Agrees.batches
#print axioms ScmdReal.Gpu.Discrete.Agrees.controlLoads
#print axioms ScmdReal.Gpu.Discrete.Agrees.controlOk
#print axioms ScmdReal.Gpu.Discrete.Agrees.corruptDecodes
#print axioms ScmdReal.Gpu.Discrete.Agrees.corruptExcluded
#print axioms ScmdReal.Gpu.Discrete.Agrees.evalN
#print axioms ScmdReal.Gpu.Discrete.Agrees.finite
#print axioms ScmdReal.Gpu.Discrete.Agrees.models
#print axioms ScmdReal.Gpu.Discrete.Agrees.position
#print axioms ScmdReal.Gpu.Discrete.Agrees.rng
#print axioms ScmdReal.Gpu.Discrete.Agrees.rowOf
#print axioms ScmdReal.Gpu.Discrete.Agrees.sampler
#print axioms ScmdReal.Gpu.Discrete.Agrees.stepOk
#print axioms ScmdReal.Gpu.Discrete.Agrees.target
#print axioms ScmdReal.Gpu.Discrete.DSetup.tryStep_nonfinite
#print axioms ScmdReal.Gpu.Discrete.DSetup.tryStep_nonfinite_diverges
#print axioms ScmdReal.Gpu.Discrete.ckptOf_D
#print axioms ScmdReal.Gpu.Discrete.controlRecords_D
#print axioms ScmdReal.Gpu.Discrete.discrete_of_ideal
#print axioms ScmdReal.Gpu.Discrete.domain_le
#print axioms ScmdReal.Gpu.Discrete.drawRecords_D
#print axioms ScmdReal.Gpu.Discrete.evalRows_D
#print axioms ScmdReal.Gpu.Discrete.modelDiscrete_exact
#print axioms ScmdReal.Gpu.Discrete.next_step
#print axioms ScmdReal.Gpu.Discrete.predict_obsD
#print axioms ScmdReal.Gpu.Discrete.runLaunch_D
#print axioms ScmdReal.Gpu.Discrete.runSteps_D
#print axioms ScmdReal.Gpu.Discrete.startOf_step
#print axioms ScmdReal.Gpu.Discrete.trainStepOrSkip_step
#print axioms ScmdReal.Gpu.Discrete.triedD_skip
#print axioms ScmdReal.Gpu.Discrete.tryStep_D
#print axioms ScmdReal.Gpu.Discrete.tryStep_stepped

-- ScmdReal/Gpu/Launch.lean
#print axioms ScmdReal.Gpu.arDraw_admitted
#print axioms ScmdReal.Gpu.armLaunches_admitted
#print axioms ScmdReal.Gpu.branchSchedule_start
#print axioms ScmdReal.Gpu.control_ablation_refused
#print axioms ScmdReal.Gpu.corrupt_skips_samplerCfg
#print axioms ScmdReal.Gpu.draw_hostOk_cpu
#print axioms ScmdReal.Gpu.draw_refusalExit_cases
#print axioms ScmdReal.Gpu.draw_refused_earlyExit
#print axioms ScmdReal.Gpu.draw_refused_off_draw_hosts
#print axioms ScmdReal.Gpu.draw_refused_on_third
#print axioms ScmdReal.Gpu.draw_refused_stage_S50
#print axioms ScmdReal.Gpu.draw_refused_unknown_ablation
#print axioms ScmdReal.Gpu.draw_refused_unknown_policy
#print axioms ScmdReal.Gpu.dvDraw_refused
#print axioms ScmdReal.Gpu.dvLaunch_refused
#print axioms ScmdReal.Gpu.gold_skips_samplerCfg
#print axioms ScmdReal.Gpu.no_host_admits_v6
#print axioms ScmdReal.Gpu.pilotLaunch_admitted
#print axioms ScmdReal.Gpu.pilotLaunch_ckpt
#print axioms ScmdReal.Gpu.pilotLaunch_gate_refused
#print axioms ScmdReal.Gpu.pilotLaunch_refused_on_node1
#print axioms ScmdReal.Gpu.pilotLaunch_refused_without_label
#print axioms ScmdReal.Gpu.pilotLaunch_schedule
#print axioms ScmdReal.Gpu.pilotLaunch_view_code_moved
#print axioms ScmdReal.Gpu.refusalExit_cases
#print axioms ScmdReal.Gpu.refusalExit_eval
#print axioms ScmdReal.Gpu.refusalExit_two
#print axioms ScmdReal.Gpu.refused_gate_on_cpu
#print axioms ScmdReal.Gpu.refused_on_host_without_tier
#print axioms ScmdReal.Gpu.refused_requireCuda_on_cpu
#print axioms ScmdReal.Gpu.s50_sequential
#print axioms ScmdReal.Gpu.stageDrawHosts_S43f
#print axioms ScmdReal.Gpu.stageDrawHosts_S50
#print axioms ScmdReal.Gpu.tree_draw_not_control

-- ScmdReal/Gpu/Observable.lean
#print axioms ScmdReal.Gpu.Observable.f32_half
#print axioms ScmdReal.Gpu.Observable.f32_inf
#print axioms ScmdReal.Gpu.Observable.f32_inf_refused
#print axioms ScmdReal.Gpu.Observable.f32_max_finite
#print axioms ScmdReal.Gpu.Observable.f32_min_subnormal
#print axioms ScmdReal.Gpu.Observable.f32_nan
#print axioms ScmdReal.Gpu.Observable.f32_neg_inf
#print axioms ScmdReal.Gpu.Observable.f32_neg_two
#print axioms ScmdReal.Gpu.Observable.f32_neg_zero
#print axioms ScmdReal.Gpu.Observable.f32_one
#print axioms ScmdReal.Gpu.Observable.f64_min_subnormal
#print axioms ScmdReal.Gpu.Observable.f64_one
#print axioms ScmdReal.Gpu.Observable.f64_tenth
#print axioms ScmdReal.Gpu.Observable.mapM_toCkpt_D
#print axioms ScmdReal.Gpu.Observable.readRaw_control_needs_manifest
#print axioms ScmdReal.Gpu.Observable.readRaw_exampleControl
#print axioms ScmdReal.Gpu.Observable.readRaw_exampleDraws
#print axioms ScmdReal.Gpu.Observable.readRaw_exampleLogits
#print axioms ScmdReal.Gpu.Observable.readRaw_exampleLoss
#print axioms ScmdReal.Gpu.Observable.readRaw_nan
#print axioms ScmdReal.Gpu.Observable.readRaw_trailing
#print axioms ScmdReal.Gpu.Observable.readWith_discrete
#print axioms ScmdReal.Gpu.Observable.read_exampleLoss
#print axioms ScmdReal.Gpu.Observable.replay_discrete_control
#print axioms ScmdReal.Gpu.Observable.replay_discrete_control_gold_refutes
#print axioms ScmdReal.Gpu.Observable.replay_discrete_eval_refusal
#print axioms ScmdReal.Gpu.Observable.replay_discrete_refusal
#print axioms ScmdReal.Gpu.Observable.toCkpt_D

-- ScmdReal/Objective.lean
#print axioms ScmdReal.Objective.Draw.scored_none
#print axioms ScmdReal.Objective.Example.hn
#print axioms ScmdReal.Objective.ObjConfig.Valid.weightOk
#print axioms ScmdReal.Objective.a2_stepLoss_nonneg
#print axioms ScmdReal.Objective.arCe_prefix
#print axioms ScmdReal.Objective.arStepLoss_nonneg
#print axioms ScmdReal.Objective.baseWeight_flat
#print axioms ScmdReal.Objective.baseWeight_invT
#print axioms ScmdReal.Objective.baseWeight_nonneg
#print axioms ScmdReal.Objective.baseWeight_pos_invT
#print axioms ScmdReal.Objective.cartWeight_nonneg
#print axioms ScmdReal.Objective.ce_of_goldSupported
#print axioms ScmdReal.Objective.classWeight_nonneg
#print axioms ScmdReal.Objective.crossEntropyOn_nonneg
#print axioms ScmdReal.Objective.den_nonneg
#print axioms ScmdReal.Objective.denomWeight_nonneg
#print axioms ScmdReal.Objective.gen1_padW_nonneg
#print axioms ScmdReal.Objective.gen1_stepLoss_nonneg
#print axioms ScmdReal.Objective.gen1_valid
#print axioms ScmdReal.Objective.gen1_weightOk
#print axioms ScmdReal.Objective.heldoutCfg_gen1
#print axioms ScmdReal.Objective.heldoutCfg_not_reweighted
#print axioms ScmdReal.Objective.maskProb_eq
#print axioms ScmdReal.Objective.noisy_none
#print axioms ScmdReal.Objective.num_nonneg
#print axioms ScmdReal.Objective.sampleT_ok
#print axioms ScmdReal.Objective.softmaxOn_le_one
#print axioms ScmdReal.Objective.softmaxOn_sum_eq_one
#print axioms ScmdReal.Objective.stepAdmitted_of_masked
#print axioms ScmdReal.Objective.stepLoss_a2
#print axioms ScmdReal.Objective.stepLoss_nonneg
#print axioms ScmdReal.Objective.stepLoss_weightedMean
#print axioms ScmdReal.Objective.stepNumMicro_noAux
#print axioms ScmdReal.Objective.stepNum_a2
#print axioms ScmdReal.Objective.sum_bucketNum
#print axioms ScmdReal.Objective.weight_eq
#print axioms ScmdReal.Objective.weight_le
#print axioms ScmdReal.Objective.weight_pos
#print axioms ScmdReal.Objective.withEos_full
#print axioms ScmdReal.Objective.withEos_prefix

-- ScmdReal/Objective/Variants.lean
#print axioms ScmdReal.Objective.blockCutOf_off
#print axioms ScmdReal.Objective.coupledMaskBits_shared
#print axioms ScmdReal.Objective.dvCfg_gen1
#print axioms ScmdReal.Objective.tacticMaskBits_atomic
#print axioms ScmdReal.Objective.tacticMaskBits_off
#print axioms ScmdReal.Objective.treeDen_nonneg
#print axioms ScmdReal.Objective.treeNum_nonneg

-- ScmdReal/Optim.lean
#print axioms ScmdReal.Optim.TrainHyper.adamAt_off
#print axioms ScmdReal.Optim.WSD.decay_frac_mem
#print axioms ScmdReal.Optim.WSD.floor_le_lr
#print axioms ScmdReal.Optim.WSD.lr_eq_floor
#print axioms ScmdReal.Optim.WSD.lr_mem
#print axioms ScmdReal.Optim.adamW_textbook
#print axioms ScmdReal.Optim.beta2At_off
#print axioms ScmdReal.Optim.clip_eq_min_smul
#print axioms ScmdReal.Optim.emaUpdate_between
#print axioms ScmdReal.Optim.emaUpdate_iterate
#print axioms ScmdReal.Optim.eq_zero_of_l2_eq_zero
#print axioms ScmdReal.Optim.gen1_clip_le
#print axioms ScmdReal.Optim.gen1_epochs_cover
#print axioms ScmdReal.Optim.l2_clip
#print axioms ScmdReal.Optim.l2_clip_le
#print axioms ScmdReal.Optim.l2_nonneg
#print axioms ScmdReal.Optim.l2_samPerturb
#print axioms ScmdReal.Optim.l2_smul
#print axioms ScmdReal.Optim.lrGen1_ge_floor
#print axioms ScmdReal.Optim.lrGen1_mem
#print axioms ScmdReal.Optim.lrGen1_pos
#print axioms ScmdReal.Optim.lrGen1_start_round
#print axioms ScmdReal.Optim.lrGen1_tail
#print axioms ScmdReal.Optim.lrGen1_warmup_end
#print axioms ScmdReal.Optim.schedGen1_decayStart
#print axioms ScmdReal.Optim.schedGen1_lr
#print axioms ScmdReal.Optim.stepGrad_eq_grad
#print axioms ScmdReal.Optim.trainHyperGen1_lr
#print axioms ScmdReal.Optim.trainStepOrSkip_noSam
#print axioms ScmdReal.Optim.trainStep_ema_between

-- ScmdReal/Pipeline.lean
#print axioms ScmdReal.Pipeline.Ext.status_nil
#print axioms ScmdReal.Pipeline.Handoff.ok_admits
#print axioms ScmdReal.Pipeline.Handoff.ok_false_of
#print axioms ScmdReal.Pipeline.HeadlineCert.nonempty
#print axioms ScmdReal.Pipeline.HeadlineCert.resolves
#print axioms ScmdReal.Pipeline.Use.mem_statuses
#print axioms ScmdReal.Pipeline.Use.status_mem
#print axioms ScmdReal.Pipeline.Use.untested_of_uncovered
#print axioms ScmdReal.Pipeline.a1_handoff_fails_provenance
#print axioms ScmdReal.Pipeline.a1_handoff_ok
#print axioms ScmdReal.Pipeline.a4_draw_refused_third
#print axioms ScmdReal.Pipeline.a4_draw_uncovered
#print axioms ScmdReal.Pipeline.a4_gpu_link_open
#print axioms ScmdReal.Pipeline.a8_handoff_score_fails
#print axioms ScmdReal.Pipeline.a8_train_uncovered
#print axioms ScmdReal.Pipeline.allClaimNames_nodup
#print axioms ScmdReal.Pipeline.answersTo_now
#print axioms ScmdReal.Pipeline.armClaims_mem
#print axioms ScmdReal.Pipeline.armClaims_untested
#print axioms ScmdReal.Pipeline.armUse_mem
#print axioms ScmdReal.Pipeline.armUses_untested_now
#print axioms ScmdReal.Pipeline.cardDomain_le
#print axioms ScmdReal.Pipeline.card_untested_now
#print axioms ScmdReal.Pipeline.chainClaims_length
#print axioms ScmdReal.Pipeline.chainClaims_untested_mem
#print axioms ScmdReal.Pipeline.controlUse_mem
#print axioms ScmdReal.Pipeline.controlUses_untested_now
#print axioms ScmdReal.Pipeline.control_observed_on_card
#print axioms ScmdReal.Pipeline.corpusLog_status
#print axioms ScmdReal.Pipeline.dcardDomain_le
#print axioms ScmdReal.Pipeline.dcardLink_of_ideal
#print axioms ScmdReal.Pipeline.dcard_untested_now
#print axioms ScmdReal.Pipeline.drawControlKind_isSome
#print axioms ScmdReal.Pipeline.effectiveTier_of_untested
#print axioms ScmdReal.Pipeline.effectiveTier_open_of
#print axioms ScmdReal.Pipeline.flatArm_topGpu1_host
#print axioms ScmdReal.Pipeline.flat_draw_on_third
#print axioms ScmdReal.Pipeline.flat_draw_on_topGpu1
#print axioms ScmdReal.Pipeline.flat_exts_mem
#print axioms ScmdReal.Pipeline.foldl_ge_init
#print axioms ScmdReal.Pipeline.foldl_ge_mem
#print axioms ScmdReal.Pipeline.foldl_le_two
#print axioms ScmdReal.Pipeline.gen1Handoff_draw
#print axioms ScmdReal.Pipeline.gen1Headline_arms
#print axioms ScmdReal.Pipeline.gen1Headline_controls
#print axioms ScmdReal.Pipeline.gen1_a4_mem
#print axioms ScmdReal.Pipeline.gen1_a8_on_card_open
#print axioms ScmdReal.Pipeline.gen1_beta_ok
#print axioms ScmdReal.Pipeline.gen1_beta_score_fails
#print axioms ScmdReal.Pipeline.gen1_breaks_at_view
#print axioms ScmdReal.Pipeline.gen1_default_gates_fails
#print axioms ScmdReal.Pipeline.gen1_headline_failed_of_parity_refuted
#print axioms ScmdReal.Pipeline.gen1_headline_rests_on_parity
#print axioms ScmdReal.Pipeline.gen1_refused_on_cards
#print axioms ScmdReal.Pipeline.gen1_rests_on_lane
#print axioms ScmdReal.Pipeline.gpuLink_restricts
#print axioms ScmdReal.Pipeline.handoff_covers_plan
#print axioms ScmdReal.Pipeline.headlinePending_pending
#print axioms ScmdReal.Pipeline.headline_failed_of_gpu_refuted
#print axioms ScmdReal.Pipeline.headline_failed_of_misrendered
#print axioms ScmdReal.Pipeline.headline_failed_of_refuted
#print axioms ScmdReal.Pipeline.headline_not_kernel
#print axioms ScmdReal.Pipeline.headline_open_now
#print axioms ScmdReal.Pipeline.headline_open_of_intent_now
#print axioms ScmdReal.Pipeline.headline_open_of_pending
#print axioms ScmdReal.Pipeline.headline_open_or_failed
#print axioms ScmdReal.Pipeline.headline_open_or_failed_now
#print axioms ScmdReal.Pipeline.headline_rests_on_release
#print axioms ScmdReal.Pipeline.headline_source_pending
#print axioms ScmdReal.Pipeline.headline_uncovered_open
#print axioms ScmdReal.Pipeline.human_corroborated
#print axioms ScmdReal.Pipeline.human_ext_mem
#print axioms ScmdReal.Pipeline.intentStatus_mem
#print axioms ScmdReal.Pipeline.intentUse_covered
#print axioms ScmdReal.Pipeline.join_ge_left
#print axioms ScmdReal.Pipeline.join_ge_right
#print axioms ScmdReal.Pipeline.lane_wired
#print axioms ScmdReal.Pipeline.launchOn_eq
#print axioms ScmdReal.Pipeline.link_restrict
#print axioms ScmdReal.Pipeline.mem_headlineStatuses_of_use
#print axioms ScmdReal.Pipeline.no_cert_under_draft
#print axioms ScmdReal.Pipeline.pendingStatus_now
#print axioms ScmdReal.Pipeline.pilotV6_refused_on_every_card
#print axioms ScmdReal.Pipeline.plan_covers
#print axioms ScmdReal.Pipeline.plan_flow
#print axioms ScmdReal.Pipeline.plan_owners
#print axioms ScmdReal.Pipeline.pressureIndex_registered
#print axioms ScmdReal.Pipeline.pressureIndex_sources
#print axioms ScmdReal.Pipeline.pressureIndex_sources_known
#print axioms ScmdReal.Pipeline.pressureSourceStatuses_now
#print axioms ScmdReal.Pipeline.proofTier_le
#print axioms ScmdReal.Pipeline.provenanceOk_pinned
#print axioms ScmdReal.Pipeline.provenanceOk_pinned_false
#print axioms ScmdReal.Pipeline.readBack_plans_covered
#print axioms ScmdReal.Pipeline.registry_length
#print axioms ScmdReal.Pipeline.registry_names
#print axioms ScmdReal.Pipeline.registry_observed
#print axioms ScmdReal.Pipeline.releaseGap_untested
#print axioms ScmdReal.Pipeline.releaseUse_mem
#print axioms ScmdReal.Pipeline.s50Control_argv
#print axioms ScmdReal.Pipeline.s50CorruptControl_admits
#print axioms ScmdReal.Pipeline.s50CorruptControl_zero_refused
#print axioms ScmdReal.Pipeline.s50GoldControl_admits
#print axioms ScmdReal.Pipeline.s50Slices_eq
#print axioms ScmdReal.Pipeline.scoreUse_covered
#print axioms ScmdReal.Pipeline.score_verdict_is_verifier_verdict
#print axioms ScmdReal.Pipeline.stage_externals_registered
#print axioms ScmdReal.Pipeline.stanzaRead_47b70ba
#print axioms ScmdReal.Pipeline.stanzaRead_eq
#print axioms ScmdReal.Pipeline.verify_score_chain

-- ScmdReal/Pipeline/Config.lean
#print axioms ScmdReal.Pipeline.Gate.gate_real
#print axioms ScmdReal.Pipeline.Gate.kvsOf_keys
#print axioms ScmdReal.Pipeline.Gate.log20261024_status
#print axioms ScmdReal.Pipeline.Hosts.hosts_refuse_pilot
#print axioms ScmdReal.Pipeline.Hosts.log20261024_status
#print axioms ScmdReal.Pipeline.Hosts.model_exact
#print axioms ScmdReal.Pipeline.Hosts.read_real
#print axioms ScmdReal.Pipeline.Repo.log20261024_status
#print axioms ScmdReal.Pipeline.Repo.model_exact
#print axioms ScmdReal.Pipeline.Repo.pinned_provenance
#print axioms ScmdReal.Pipeline.Repo.provenance_real
#print axioms ScmdReal.Pipeline.Repo.view_code_not_head
#print axioms ScmdReal.Pipeline.cards_match_launch
#print axioms ScmdReal.Pipeline.hostname_ne_host

-- ScmdReal/Pipeline/Observable.lean
#print axioms ScmdReal.Pipeline.Observable.parse_example
#print axioms ScmdReal.Pipeline.Observable.parse_inline

-- ScmdReal/Sampler.lean
#print axioms ScmdReal.Sampler.arGo_done_mono
#print axioms ScmdReal.Sampler.arGo_future
#print axioms ScmdReal.Sampler.arGo_stable
#print axioms ScmdReal.Sampler.arGo_stable_le
#print axioms ScmdReal.Sampler.arSample_eq
#print axioms ScmdReal.Sampler.arSample_greedy_indep
#print axioms ScmdReal.Sampler.arSample_pad_after_eos
#print axioms ScmdReal.Sampler.argmaxFirst_max
#print axioms ScmdReal.Sampler.argmaxFirst_support
#print axioms ScmdReal.Sampler.campaignDraw_valid
#print axioms ScmdReal.Sampler.catSample_support
#print axioms ScmdReal.Sampler.cdf_succ
#print axioms ScmdReal.Sampler.commit_pad_of_greedy_pad
#print axioms ScmdReal.Sampler.commit_support
#print axioms ScmdReal.Sampler.earlyExit_exact
#print axioms ScmdReal.Sampler.elig_masked
#print axioms ScmdReal.Sampler.elig_nonempty
#print axioms ScmdReal.Sampler.exists_max
#print axioms ScmdReal.Sampler.fillPad_keeps
#print axioms ScmdReal.Sampler.fillPad_total
#print axioms ScmdReal.Sampler.goG_eq_go
#print axioms ScmdReal.Sampler.go_complete
#print axioms ScmdReal.Sampler.go_exit_cases
#print axioms ScmdReal.Sampler.go_keeps
#print axioms ScmdReal.Sampler.instNeZeroNatOutDim
#print axioms ScmdReal.Sampler.pickTop_mem
#print axioms ScmdReal.Sampler.pred_greedy
#print axioms ScmdReal.Sampler.quota_last
#print axioms ScmdReal.Sampler.quota_pos
#print axioms ScmdReal.Sampler.remaining_allMask
#print axioms ScmdReal.Sampler.remaining_step_lt
#print axioms ScmdReal.Sampler.s50Draw_settleExact
#print axioms ScmdReal.Sampler.s50Draw_steps
#print axioms ScmdReal.Sampler.s50Draw_valid
#print axioms ScmdReal.Sampler.sampleG_allMask_eq
#print axioms ScmdReal.Sampler.sampleG_eq_sample
#print axioms ScmdReal.Sampler.sample_keeps
#print axioms ScmdReal.Sampler.sample_loop_complete
#print axioms ScmdReal.Sampler.settleExact_iff
#print axioms ScmdReal.Sampler.settleGo_empty
#print axioms ScmdReal.Sampler.settle_of_card_le_one
#print axioms ScmdReal.Sampler.softmaxOn_pos
#print axioms ScmdReal.Sampler.stepCanvasG_eq
#print axioms ScmdReal.Sampler.stepCanvas_keeps
#print axioms ScmdReal.Sampler.support_of_softmaxOn_pos
#print axioms ScmdReal.Sampler.take_card_le
#print axioms ScmdReal.Sampler.take_card_le_one
#print axioms ScmdReal.Sampler.take_exists
#print axioms ScmdReal.Sampler.take_masked
#print axioms ScmdReal.Sampler.valid_of_validNat

-- ScmdReal/Tensor.lean
#print axioms ScmdReal.bceWithLogits_nonneg
#print axioms ScmdReal.softmaxOn_nonneg

-- ScmdReal/Tree.lean
#print axioms ScmdReal.Tree.attnB_zero
#print axioms ScmdReal.Tree.decodeId_cons
#print axioms ScmdReal.Tree.drawDist_masked
#print axioms ScmdReal.Tree.frontier_weights_sum
#print axioms ScmdReal.Tree.hidden_anc_zero
#print axioms ScmdReal.Tree.treeLayer_flat

-- ScmdReal/Tree/Lane.lean
#print axioms ScmdReal.Tree.expectedParams_tree
#print axioms ScmdReal.Tree.laneClaims_length
#print axioms ScmdReal.Tree.laneOf_readable_iff
#print axioms ScmdReal.Tree.laneOf_readable_missing
#print axioms ScmdReal.Tree.lane_readable_iff
#print axioms ScmdReal.Tree.lane_readable_missing
#print axioms ScmdReal.Tree.lane_tier_open
#print axioms ScmdReal.Tree.pilotLayout_is_pilotTree
#print axioms ScmdReal.Tree.pilotTree_not_v6
#print axioms ScmdReal.Tree.treeTiers_registry
#print axioms ScmdReal.Tree.tree_draw_out_of_gpu_domain

-- ScmdReal/Tree/Launch.lean
#print axioms ScmdReal.Tree.TreeLaunch.refused_off_host
#print axioms ScmdReal.Tree.a4DrawLaunch_admits
#print axioms ScmdReal.Tree.a4DrawLaunch_admitted
#print axioms ScmdReal.Tree.a4DrawLaunch_budget
#print axioms ScmdReal.Tree.a4_draw_refused_on_third
#print axioms ScmdReal.Tree.flat_draw_tree_flag_refused_gpu
#print axioms ScmdReal.Tree.l1seq_tree_refused
#print axioms ScmdReal.Tree.treeAr_draw
#print axioms ScmdReal.Tree.tree_gold_corrupt_job_refused
#print axioms ScmdReal.Tree.tree_gold_job_refused
#print axioms ScmdReal.Tree.tree_n_zero_admitted
#print axioms ScmdReal.Tree.tree_steps_zero_admitted
#print axioms ScmdReal.Tree.tree_tiers_placement
#print axioms ScmdReal.Tree.withTree_treeArgs

/-! ## The open-claim lists, checked against the environment

`ScmdReal.Pipeline.chainClaims`, `ScmdReal.Tree.laneClaims`, `ScmdReal.Pipeline.depsRemovedClaim` and
`ScmdReal.Pipeline.offChainClaims` carry each claim as its declaration (`ScmdReal.Pipeline.OpenClaim.of name decl`), so
a renamed or deleted claim already breaks the build. This check adds the other two directions: every entry's `name` is
its declaration's own name, and every `…Claim` definition of `Scmd`/`ScmdReal` is in one of the lists (a new claim
cannot be silently left off the chain). It fails (an error, non-zero exit) on any mismatch. -/

open Lean Meta in
/-- The `OpenClaim.of` applications in an expression, by structural descent bounded by `fuel`. -/
def claimApps : Nat → Expr → Array Expr
  | 0, _ => #[]
  | fuel + 1, e =>
    if e.isAppOfArity ``ScmdReal.Pipeline.OpenClaim.of 3 then #[e]
    else match e with
      | .app f a => claimApps fuel f ++ claimApps fuel a
      | .mdata _ b => claimApps fuel b
      | .lam _ t b _ => claimApps fuel t ++ claimApps fuel b
      | .letE _ t v b _ => claimApps fuel t ++ claimApps fuel v ++ claimApps fuel b
      | _ => #[]

open Lean Meta in
#eval show MetaM Unit from do
  let env ← getEnv
  let lists := [``ScmdReal.Pipeline.chainClaims, ``ScmdReal.Tree.laneClaims, ``ScmdReal.Pipeline.depsRemovedClaim,
    ``ScmdReal.Pipeline.offChainClaims]
  let mut listed : Array String := #[]
  for l in lists do
    let some ci := env.find? l | throwError m!"no constant {l}"
    let some v := ci.value? | throwError m!"{l} has no value"
    for e in claimApps 10000 v do
      let args := e.getAppArgs
      let .lit (.strVal name) := (args[1]!).consumeMData | throwError m!"{l}: an entry's name is not a literal"
      let some decl := (args[2]!).getAppFn.consumeMData.constName? | throwError m!"{l}: {name} carries no constant"
      unless decl.toString == name do throwError m!"{l}: entry named {name} carries {decl}"
      listed := listed.push name
  let mut missing : Array String := #[]
  for (n, ci) in env.constants.map₁.toList do
    if let .defnInfo _ := ci then
      if let some idx := env.getModuleIdxFor? n then
        let r := (env.header.moduleNames[idx.toNat]!).getRoot
        if (r == `Scmd || r == `ScmdReal) && !n.isInternalDetail && !isPrivateName n then
          if let .str _ s := n then
            if s.endsWith "Claim" && !lists.contains n && !listed.contains n.toString then
              missing := missing.push n.toString
  unless missing.isEmpty do throwError m!"…Claim definitions on no list: {missing.toList}"
  IO.println s!"open claims: {listed.size} listed, every name its declaration's, every …Claim listed"
