"""The frozen constants and the four schema versions — the repo's stability contract.

WHY THIS FILE EXISTS AND WHY IT IS FROZEN FIRST
───────────────────────────────────────────────
Four artifacts are each consumed by three or more modules: the token shards, the run config, the
metric store, and the checkpoints. Each has a plausible hundred-hour cost of churn — change the
shard dtype after the corpus is built and you rebuild the corpus; change the metric schema
mid-run and the dashboard reads a table that no longer exists. So all four version constants are
declared here, before any code that reads them, and a committed golden of every schema's field
list pins them (`tests/unit/test_common_schemas.py`).

THE THREE VERSIONING RULES, ENFORCED BY TESTS RATHER THAN DISCIPLINE
────────────────────────────────────────────────────────────────────
1. ADDITIVE-ONLY within a major. A new optional field with a default, a new `metrics.key`, a new
   manifest key: no bump. Anything that changes the meaning or dtype of an existing field: bump.
   The golden-file test fails on any field-list change, which forces the author to bump
   deliberately instead of discovering the incompatibility from a wrong number six weeks later.
2. READERS REFUSE UNKNOWN MAJORS. There is no best-effort path. A `uint16` shard misread as
   `uint32` produces a model that trains on garbage and looks completely fine — that failure mode
   is why `require_schema` raises instead of warning.
3. CONTENT-ADDRESSED IDENTITY EVERYWHERE. `tokenizer_id`, `corpus_id`, `config_hash`,
   `shard_manifest_sha` (see `scmd.common.ids`). Whitepaper §9's central argument is that the AR
   baseline saw the same data as the diffusion arm; carrying these hashes in every checkpoint and
   every run row is what makes that claim *checkable* rather than promised.

WHERE THE NUMBERS COME FROM
───────────────────────────
Every constant below is traceable to a measured `[m]` figure or an explicit design decision in
`whitepaper.md`. The `# §x` comments are load-bearing: they are how a reader checks a constant
against the document instead of trusting it.
"""

from __future__ import annotations

from typing import Any, Final, Mapping, Sequence

# ══ schema versions ══════════════════════════════════════════════════════════════════════════════
#: v2 (2026-08-02, S8b): `DISTRACTOR_TIERS` goes 4 -> 3 — the `near_miss` tier is withdrawn, and
#: every `BASE` slot now carries a TRUE statement. That is a MAJOR bump, not an additive one: the
#: curriculum vectors change arity, so a v1 shard read by a v2 build is a corpus whose mixture has
#: been silently reweighted — the one failure mode that looks healthy in every log line. Readers
#: refuse it outright (`require_schema`), with no best-effort path, which is the versioning rule as
#: written rather than as intended.
SHARD_SCHEMA: Final[int] = 2
#: v2 (2026-08-02, S8b): same bump, same reason — a run config carries the curriculum endpoints.
CONFIG_SCHEMA: Final[int] = 2
METRIC_SCHEMA: Final[int] = 1
CKPT_SCHEMA: Final[int] = 1
#: v2 (2026-08-01, WR-30): a report whose `measure` tier executed must carry a `measure`
#: capability attestation — host + sha256 of every `$data_root` artifact read through the
#: `artifact_sha` helper, the `cpu` tier's `fixture_sha` pattern applied to corpus artifacts.
#: Reports emitted at v1 predate the contract and are exempt, so committed evidence stays green.
REPORT_SCHEMA: Final[int] = 2

# ══ upstream pins ════════════════════════════════════════════════════════════════════════════════
#: mathlib4 revision every corpus figure in §3.2 was measured against.
PINNED_MATHLIB_REV: Final[str] = "fabf563a7c95a166b8d7b6efca11c8b4dc9d911f"
PINNED_LEAN_TOOLCHAIN: Final[str] = "leanprover/lean4:v4.31.0"
#: `leanprover-community/repl` @ this commit. `master` targets v4.33.0-rc1 and does NOT compile at
#: our v4.31.0 pin — it fails with "REPL/Main.lean:430: cannot lift (<- ...) over a binder". A
#: silent drift back to master surfaces as a confusing Lean error, so the pin is asserted, not
#: documented in a README.
PINNED_REPL_COMMIT: Final[str] = "0cc6026"
#: `scmd.lean.ambient.AMBIENT_V1` version. Bumping it changes `corpus_id`, which is correct: a
#: different ambient theory `A` is a different task (§3).
AMBIENT_VERSION: Final[int] = 1

# ══ sequence budget (§5.2, sized from the measured percentiles in §3.2) ══════════════════════════
#: TARGET statement slot. §3.2 p99 = 89 tokens, so 128 covers >99.7%.
LT: Final[int] = 128
#: proof slot. §3.2 p99 = 336 tokens. Measured exclusion rate above 384: 0.740% at the legacy 32k
#: tokenizer, and at S5 over all 196,929 parsed blocks **0.5814% at ms32k / 0.6901% at ms16k** —
#: the shipped artifacts, whose tokenisation is 3.40% longer than the codec-only one. (The 0.94% /
#: 1.13% this comment carried before S5 were planning estimates against an artifact that was never
#: built.) R6 tracks the excluded tail; `ms16k_over_ly_frac_max = 0.02` gates it.
LY: Final[int] = 384
#: per-premise slot. RESOLVED at S6, and it moved: 32 -> 64.
#:
#: §5.2 sized 32 from the *mean* statement length (28.9), which is the wrong statistic for a
#: truncation budget — half of everything is above the mean by construction. GAP-F2-001 recorded
#: that; the measurement is worse than the gap estimated. Over the 100,853 distinct premises any
#: dep set cites, rendered as mathlib's own signature and tokenised at ms16k [m]:
#:
#:     Lp        24     32     40     48     56     64     80
#:     distinct  .400   .611   .755   .844   .896   .928   .962
#:     weighted  .592   .772   .869   .921   .949   .965   .981
#:
#: `premise_under_lp_frac_min = 0.90` on the distinct population, so 64 is the first value that
#: clears it — and the fallback `gates.toml` named, 40, reaches 0.755. §5.3's claim is that "the
#: only route to the right slot is through the type", and a truncated type fails silently, as a
#: model that learns to guess.
#:
#: WHAT IT COSTS, STATED HERE BECAUSE IT IS NOT SMALL. Encoder length is `Lt + K x Lp`, so the
#: dominant term doubles: 2,048 -> 4,096 tokens per example, 2,176 -> 4,224 total. §5.4's ms/step,
#: epochs/day and peak-VRAM figures were measured at 2,176 and are PENDING RE-MEASUREMENT at S9 on
#: node1; nothing here can re-take them, and they are marked in §5.2/§5.4 rather than left standing.
#:
#: No `*_SCHEMA` bump: `LP` was declared PROVISIONAL at S0 with S6 named as the deciding stage, so
#: this is the pre-registration resolving rather than a frozen constant moving. No shard has ever
#: been written. What protects a reader is stronger than a version anyway — the shard manifest
#: carries `lp`, and `scmd.data.shard` refuses a manifest whose `lp` is not this one.
#:
#: ── 64 -> 80 AT S8b, BY THE RULE AND NOT BY THE NUMBER ──────────────────────────────────────────
#: `[S8b]` pre-registered the RULE before the measurement: `lp_resolved` is the smallest rung of
#: `lp_ladder = [64, 80, 96, 112, 128]` clearing `premise_under_lp_frac_min = 0.90` on the MIXED
#: population — S2's SOURCE records plus S7b's verified bank where S2 has none (GAP-M2-001's join)
#: — with the randomised slot name charged at `NAME_LP` rather than the mathlib name's 7.193-token
#: mean. Measured at ms16k over 110,116 of the 110,181 cited premises (100,853 source + 9,263 bank,
#: 65 absent) [m]:
#:
#:     Lp        32     40     48     56     64     80     96    112    128
#:     distinct  .512   .687   .794   .858   .899   .944   .964   .976   .983
#:     weighted  .652   .798   .872   .913   .941   .967   .981   .987   .992
#:
#: **64 gives 0.8994 against 0.90.** A miss by 0.0006 is exactly the shape that invites rounding,
#: and the rule was written first so that it could not be: the next rung is taken. Nothing here is
#: a judgement call, which is the whole value of having pre-registered a rule rather than a value.
#:
#: THE COST, AGAIN NOT SMALL. `Lt + K x Lp` goes 4,224 -> 5,248 tokens per example, +24% on a
#: dominant term that had already doubled at S6. §5.4's throughput figures were already PENDING
#: re-measurement; they are re-pinned at P4 against `corpus_v2`, and this is the value they are
#: re-pinned at.
LP: Final[int] = 80
#: §3.2 measured dependency coverage at K=64 is 99.614% — the design point, at a quarter the
#: cross-attention cost of K=128 (which reaches 99.978%, not 100%).
K_MAX: Final[int] = 64
#: max |deps| observed over 182,250 parsed blocks is 207 (§3.2). Proof labels are dep-indexed
#: (see `scmd.data.shard`), so this bounds the label alphabet above `V`.
D_MAX: Final[int] = 208

#: §7.1 mandates varying K per example so the model generalises across BASE sizes rather than
#: overfitting one arity.
K_CHOICES: Final[tuple[int, ...]] = (8, 16, 32, 64)

#: ── `LT`, `K_MAX` AND `K_CHOICES` ARE THE PRE-v5e SHARD GEOMETRY, AND STAY SO (2026-10-04) ────────
#: corpus v5e's tiers read `Lt` 256, `k_max` 128 and K buckets {16, 32, 64, 128}
#: (`scmd.model.scmd.PILOT_V5E`; `doc/v5e-model-2026-10-04.md` §7 lists the contradiction). They are
#: NOT raised here, because every pre-v5e artifact is pinned by these values: a v1-v5d shard records
#: `lt`/`k_max` in its manifest and `scmd.data.shard` refuses it at any other value, `collate`'s
#: defaults pad every pre-v5e batch to them, and the model's defaults golden is taken at them. A v5e
#: run never reads them: its geometry is the MODEL TIER's, checked equal to the geometry the view
#: was built at (the view's manifest records its spec) by `scmd.train.v5e.contract`, and its
#: collate is handed that geometry explicitly. A v5e example's `K` is not drawn from `K_CHOICES`
#: either: it is the bucket of its own slot count (`scmd.data.view.assemble2.k_bucket`).

# ══ vocabulary ═══════════════════════════════════════════════════════════════════════════════════
#: The trained vocab sizes: 16,384 for pilot-40M (§8.2), 32,768 for main-150M (§8.1), and — since
#: corpus v5e, 2026-10-04 — 2,560, cst2k's V. WHY 2,560 AND NOT 2,048: the plan pre-registered
#: cst2k's rule as "2,048, or 2,560 if the base exceeds 1,536 rows", and the base measured 1,846 rows
#: on the v5e-mathlibonly 4A release (`doc/v5e-cst2k-adaptation-2026-10-04.md`; the artifact's
#: `CARD.json` says `V = 2560`). Only the measured branch is admitted: a 2,048-row table is the
#: rule's other branch, which the measurement did not take, so it stays refused. Both readers of
#: this tuple (`scmd.data.shard.ShardGeometry`, `scmd.tok.artifacts.check_vocab_layout`) keep
#: refusing every other size; `V + K_MAX` and `V + D_MAX` still fit uint16.
VOCAB_SIZES: Final[tuple[int, ...]] = (2560, 16384, 32768)

#: The eight special tokens occupy ids 0..7 INSIDE the vocabulary — verified against the shipped
#: artifact, whose `model.vocab` is exactly 32,768 entries spanning ids 0..32767 with these eight
#: among them. So `V` is the total, not `total + 8`; the model's output dimension is `V + K_MAX`
#: with no off-by-eight anywhere.
PAD_ID: Final[int] = 0
MASK_ID: Final[int] = 1
TARGET_ID: Final[int] = 2
BASE_ID: Final[int] = 3
PREMISE_ID: Final[int] = 4
PROOF_ID: Final[int] = 5
EOS_ID: Final[int] = 6
UNK_ID: Final[int] = 7

SPECIAL_TOKENS: Final[tuple[str, ...]] = (
    "<pad>", "<mask>", "<target>", "<base>", "<premise>", "<proof>", "<eos>", "<unk>",
)
N_SPECIAL: Final[int] = len(SPECIAL_TOKENS)

#: There are deliberately NO `<ptr:i>` tokens in any vocabulary. §5.3 puts the K pointer slots in
#: the OUTPUT space only: the joint softmax is over `[vocab logits ; K pointer logits]`, and a
#: resolved pointer is fed back to the decoder as `emb(PREMISE_ID) + ptr_in(pooled[k])` rather than
#: as a token id. Asserted by `tests/unit/test_tok_artifacts.py`.
PTR_IN_VOCAB: Final[bool] = False


#: How much of `Lp` a slot's randomised NAME may cost (S8b). A slot is `<name><rest>`: the rest is
#: cached per premise, the name is drawn per example from `scmd.data.names`, and the two are
#: concatenated at assembly. Splitting the budget at build time is what makes the concatenation
#: fit `Lp` by construction rather than by truncating a slot after the fact — and 8 is generous,
#: since a three-word name from the generator's vocabulary costs 3-6 tokens at ms16k.
NAME_LP: Final[int] = 8


def out_dim(vocab_size: int, k_max: int = K_MAX) -> int:
    """The model's output dimension: `[vocab ; pointer]` concatenated (§5.3).

    32,768 + 64 = 32,832 and 16,384 + 64 = 16,448. Both are below 65,536, which is what lets every
    label array in the shards be `uint16` (`scmd.data.shard`).
    """
    return vocab_size + k_max


# ══ distractor curriculum (§7.1, v1.2) ═══════════════════════════════════════════════════════════
#: Tier order is fixed here because the shard manifest, the curriculum weights and the per-epoch
#: tier-mix diagnostics all index by it, and a reordering would silently relabel every report.
#:
#: THREE TIERS SINCE S8b (2026-08-02), and the fourth is withdrawn rather than disabled.
#: `near_miss` — a true dependency mutated into a FALSE statement — was built, measured (128,911
#: verified mutants over 45,300 premises, 69.7 REPL-hours) and withdrawn for three reasons,
#: ascending: the deployment distribution has no false premises, so a false distractor trains the
#: shortcut "reject the one that looks wrong" that deployment never offers; a false statement has no
#: slot semantics, because the non-theorems of real Lean practice (`by_contra`, `suffices`, a
#: `sorry`-backed conjecture) always arrive in a STRUCTURAL role; and under a hypothesis-style
#: substrate a false premise lets a model derive `False`, close any goal, and score on verified
#: pass@1 without selecting anything — which corrupts R4 itself. `wu2025alchemy` is the same
#: mutation with the inverse filter: it keeps the mutants that remain PROVABLE.
#:
#: The tier's withdrawal is what makes this a schema MAJOR bump; `scmd/data/nearmiss.py` and its
#: 109 MB bank are kept, because the bank's equivalent pairs are the paraphrase tier's raw material.
DISTRACTOR_TIERS: Final[tuple[str, ...]] = ("random", "sibling", "retrieval_hard")
#: §7.1 v1.1 annealed `(0.70, 0.25, 0.05, 0.00)` to `(0.10, 0.25, 0.35, 0.30)`. v1.2 drops the
#: fourth component — it was 0.00 at the start anyway — and moves its 0.30 endpoint weight onto
#: `retrieval_hard`, leaving the other two where §7.1's anneal ended them. The endpoint is
#: pre-registered in `config/gates.toml` `[S7b].mixture_endpoint` and gated at `[S8b]`.
CURRICULUM_START: Final[tuple[float, ...]] = (0.70, 0.25, 0.05)
CURRICULUM_END: Final[tuple[float, ...]] = (0.10, 0.25, 0.65)

# ══ splits (§7.3) ════════════════════════════════════════════════════════════════════════════════
#: All three are reported. `novel_premises` is the sharpest for SCMD: the pointer head's failure
#: mode is memorising premise<->goal associations, and the file and temporal splits both permit a
#: held-out theorem to be closed with entirely familiar premises.
SPLITS: Final[tuple[str, ...]] = ("file", "temporal", "novel_premises")
#: Corpus v6 (2026-10-19, `doc/v6-gen1-implementation-2026-10-19.md` WP-0): the FIVE held-out slices of
#: a v6 view, one per sub-corpus, each a named split in the view's `splits.json` (a row is test-side
#: in its own slice only). Kept SEPARATE from `SPLITS` — those three are corpus_v2's three-way
#: intersection and are iterated by the v2 writers — and admitted beside them wherever a split
#: name is checked (`RunSpec.check`, `split_indices`, `EvalKey`). The maintainer's ruling of
#: 2026-10-19 (round 2, item 5): held-out Init and Std rows carry pass@k as well as the in-loop loss.
V6_SLICES: Final[tuple[str, ...]] = ("mathlib", "p2m", "ns_euler", "init", "std")
#: Every split name a config, a splits file or an eval key may carry.
SPLIT_NAMES_ALL: Final[tuple[str, ...]] = SPLITS + V6_SLICES
#: §7.3 holds out 5% of files: 408 of 8,169, matching the tokenizer's split exactly. Reproducing
#: the *same procedure* (seed-0 shuffle of the sorted glob) is what makes "the tokenizer never saw
#: a held-out file" checkable rather than asserted.
HOLDOUT_FILE_COUNT: Final[int] = 408
TOTAL_LEAN_FILES: Final[int] = 8169
SPLIT_SEED: Final[int] = 0

# ══ the five sufficiency ablations (§9) ══════════════════════════════════════════════════════════
#: `deps_removed` is the load-bearing one: if performance does not collapse when the true
#: dependencies are withheld, the model is reciting mathlib and every other number is meaningless.
#: It is therefore evaluated FIRST in the R4 gate, before any SCMD-vs-AR comparison.
ABLATIONS: Final[tuple[str, ...]] = (
    "headline", "gold_only", "deps_removed", "base_shuffled", "names_opaque",
)

# ══ pass@k (§9) ══════════════════════════════════════════════════════════════════════════════════
#: §9 leaves `n` open while requiring `n > k` for the Chen et al. unbiased estimator and warning
#: "Do not quote an unbiased pass@32 computed at n = k". Pinned: n = 64, k in {1, 8, 32}.
PASSK_N: Final[int] = 64
PASSK_KS: Final[tuple[int, ...]] = (1, 8, 32)

# ══ measured reference values, as assertion targets ══════════════════════════════════════════════
#: Every entry is an `[m]` figure from `whitepaper.md` §3.2/§4/§5.4, independently re-derived from
#: the committed artifacts. Tests assert against these rather than against inline literals, so a
#: whitepaper amendment and the test suite cannot drift apart silently.
MEASURED: Final[Mapping[str, float]] = {
    # §3.2 corpus
    "corpus.lean_files": 8169,
    "corpus.declarations": 221262,
    "corpus.distinct_full_names": 186442,
    "corpus.theorem_headers": 183683,
    "corpus.parsed_blocks": 182250,
    # §3.2 v2, measured at S2 by running the SAME regex per file and by parsing the same files.
    # The v1 rows above are untouched — no `[m]` figure is ever altered — but they are now known to be
    # a regex over source lines rather than a count of declarations, and the difference is measured:
    #
    #   corpus.theorem_headers          183,683  published; a same-shaped regex here gives 183,730
    #   corpus.theorem_headers_v1_uncommented   183,482  that regex, Lean's NESTING comments removed
    #   corpus.theorem_headers_v2       183,524  the parser
    #
    # 248 of the baseline's matches are inside comments — mathlib disables whole regions with nested
    # `/- ... -/` and puts example code in module docstrings. The parser is 42 ABOVE the corrected
    # baseline because it also sees `open X in theorem ...` on one line, which the regex cannot, and
    # excludes macro-template text, which the regex counts.
    "corpus.theorem_headers_v1_uncommented": 183482,
    "corpus.theorem_headers_v2": 183524,
    "corpus.parsed_blocks_v2": 182904,
    "corpus.declarations_v2": 248902,
    "corpus.distinct_full_names_v2": 248885,
    # §3.2 dependency distribution (source-regex baseline == `measured-v1`)
    "deps.mean_v1": 7.785,
    "deps.p50_v1": 4,
    "deps.p75_v1": 10,
    "deps.p90_v1": 19,
    "deps.p95_v1": 26,
    "deps.p99_v1": 48,
    "deps.max_v1": 207,
    "deps.zero_frac_v1": 0.112093,
    "deps.k8_coverage_v1": 0.69587,
    "deps.k16_coverage_v1": 0.86835,
    "deps.k32_coverage_v1": 0.97040,
    "deps.k64_coverage_v1": 0.99614,
    "deps.k128_coverage_v1": 0.99978,
    # §3.2 token lengths under the legacy tokenizer
    "stmt.mean_tok_v1": 28.948,
    "stmt.p99_tok_v1": 89,
    "proof.mean_tok_v1": 39.197,
    "proof.p99_tok_v1": 336,
    "proof.over_ly_frac_v1": 0.00740,
    # §4 tokenizer. The three rows below `legacy` were PRE-REGISTERED — the plan's exploratory
    # retrain, frozen here and in `[S4.thresholds]` before S4 ran so the stage had a target it could
    # miss. They are left untouched, as every v1 row is; S4's own measurements are the `_s4` rows.
    "tok.legacy_chars_per_token": 4.8094,
    "tok.ms32k_chars_per_token": 4.238,
    "tok.ms16k_chars_per_token": 3.941,
    "tok.initial_alphabet": 456,
    "tok.distinct_codepoints": 1457,
    # §4 v1.2, measured at S4 on the same seed-0 408-file holdout. Both land inside the
    # pre-registered +/-0.01, which is the useful part: the layout codec reconstructed from the
    # plan's description reproduces the compression the plan predicted for it.
    "tok.ms32k_chars_per_token_s4": 4.2326,
    "tok.ms16k_chars_per_token_s4": 3.9370,
    #: What decodability costs at 32k, against the legacy artifact on the same holdout.
    "tok.compression_cost_pct_s4": 11.99,
    #: GAP-TOK-001 as a number: the legacy artifact recovers no holdout file at all.
    "tok.legacy_holdout_roundtrip_s4": 0,
    #: The corpus round-trip population — 196,929 parsed blocks, two texts each, every one exact.
    "tok.corpus_texts_s4": 393857,
    "tok.corpus_parsed_blocks_s4": 196929,
    # §4 v1.2 again, after S5 changed the PRE-TOKENIZER. The `_s4` rows above describe the
    # codec-plus-Metaspace artifact, which met its pre-registration and was then superseded; these
    # describe the shipped one, which isolates a pre-token-final `;`, `)` or `⟩`. Both are kept —
    # the intermediate figure is the evidence that the pre-registration was met before it moved.
    "tok.ms32k_chars_per_token_s5": 4.0888,
    "tok.ms16k_chars_per_token_s5": 3.8206,
    "tok.compression_cost_pct_s5": 14.98,
    #: What the trailing-delimiter split bought and what it cost, on the same 47,065-span sample.
    "tok.span_alignment_frac_s5": 0.996722,
    "tok.span_alignment_frac_before_split_s5": 0.960935,
    "tok.span_separable_frac_s5": 1.0,
    #: §5.2's tail, re-measured on the shipped artifacts. §3.2's legacy figure was 0.00740.
    "tok.ms16k_over_ly_frac_s5": 0.006901,
    "tok.ms32k_over_ly_frac_s5": 0.005814,
    #: How often mathlib writes a premise's RESOLVED full name rather than an abbreviation. The
    #: size of S6's choice between training the model on the written form and on the resolved one.
    "tok.dep_written_full_frac_s5": 0.514843,
    "tok.canonicalised_proof_frac_s5": 0.691064,
    # §5.2's F2 gate, measured at S6 over the 100,853 distinct premises any dep set cites,
    # rendered as mathlib's own signature and tokenised at ms16k. GAP-F2-001 estimated 0.668 at
    # Lp=32; the measurement is 0.611, and the plan's fallback of 40 reaches 0.755. `LP` moved to 64.
    "premise.universe_cited_s6": 110181,
    "premise.universe_typed_s6": 100853,
    "premise.mean_tok_ms16k_s6": 34.564,
    "premise.under_lp32_frac_s6": 0.610582,
    "premise.under_lp40_frac_s6": 0.755089,
    "premise.under_lp48_frac_s6": 0.843634,
    "premise.under_lp64_frac_s6": 0.928054,
    #: the same, weighted by how often each premise is cited — the training-example view.
    "premise.under_lp32_weighted_s6": 0.772363,
    "premise.under_lp64_weighted_s6": 0.965436,
    #: the elaborator's `pp_type` rendering instead of the source signature, at Lp=32. A factor of
    #: two worse, because it makes every implicit and every instance binder explicit.
    "premise.under_lp32_frac_pptype_s6": 0.201095,
    # §5.4 model tiers on node1
    "model.pilot_params_m": 46.95,
    "model.main_params_m": 144.76,
    "model.pilot_step_ms": 135.7,
    "model.main_step_ms": 181.1,
    "model.pilot_peak_vram_gb": 11.7,
    "model.main_peak_vram_gb": 13.8,
    "model.pilot_epochs_per_day": 111.8,
    "model.main_epochs_per_day": 41.9,
    # §5.4 again, re-measured at P4 on node1 at `Lp = 80` (2026-08-03, `reports/S9-M3-model.json`).
    # The `Lp = 32` rows above are kept exactly as the `_s4`/`_s5` pairs above are kept: they are the
    # provenance of §5.4's committed table and of every headline derived from it, and the project
    # does not edit an `[m]` figure. What changed underneath them is the geometry — the encoder went
    # 2,176 -> 5,248 positions — and the examples/epoch denominator, 182,250 -> corpus_v2's 192,836.
    #
    # READ THE BATCH BEFORE COMPARING A VRAM ROW. `throughput()` takes the largest batch in
    # (32, 16, 8, 4, 2, 1) that fits. The pilot still fits at 32; main-150M no longer fits at 16 and
    # was measured at **8**, so `main_peak_vram_gb_p4` being LOWER than the `Lp = 32` row is the same
    # card holding half as much work, not a cheaper model.
    #
    # The two `epochs_per_day_p4` rows are `[d]`, not `[m]`: 86,400 * batch / (step_s * 192,836),
    # evaluated on the two `step_ms_p4` measurements beside them. They are here rather than derived
    # at read time because `[S16]` and `[S18]` gate against them and
    # `test_gate_thresholds_reference_the_measured_values` is what keeps a gate pin and its
    # provenance from drifting apart.
    "model.pilot_step_ms_p4": 341.5931969999974,
    "model.main_step_ms_p4": 221.84751199999937,
    "model.pilot_peak_vram_gb_p4": 21.946239488,
    "model.main_peak_vram_gb_p4": 13.51159808,
    "model.pilot_epochs_per_day_p4": 42.0,
    "model.main_epochs_per_day_p4": 16.2,
    # Re-measured 2026-08-04 on node1 with the ADOPTED STACK — `[perf].compile_model` and
    # `[perf].flex_cross_attention`, both defaulted ON in that commit under the rule pre-registered
    # at `[S9.thresholds].impl_*`. Third pair of rows for the same four quantities, and the `Lp = 32`
    # and `_p4` sets above are untouched for the same reason they always are: an `[m]` figure is
    # never edited, and each set is the provenance of a different published headline.
    #
    # WHAT MOVED IS THE CODE, NOT THE MEASUREMENT. The `_p4` rows describe the unoptimised path and
    # remain exactly right about it — the same pass re-run with both flags OFF returned 341.906 ms
    # against `_p4`'s 341.593, i.e. the port itself changed nothing. These rows describe the path
    # with the flags on: 1.516x at the pilot, 1.370x at main, and peak VRAM back on both tiers.
    #
    # READ THE BATCH, and this time it is pinned rather than inherited. `throughput()` times the
    # largest batch in its ladder that FITS, and `compile` returning 1.66 GB made the ladder reach
    # micro-16 at the main tier — where `configs/main150m.toml` ships 8 and `[S18]` derives from 8.
    # Both rows below are taken at their own config's split via `--batches` (pilot 32, main 8), so
    # old and new describe the same work rather than the same tier.
    "model.pilot_step_ms_adopted": 225.53251030039974,
    "model.main_step_ms_adopted": 161.99485899996944,
    "model.pilot_peak_vram_gb_adopted": 20.288932352,
    "model.main_peak_vram_gb_adopted": 12.609096192,
    "model.pilot_epochs_per_day_adopted": 63.57,
    "model.main_epochs_per_day_adopted": 22.13,
    # ── the same two over the SPLIT corpus, 2026-08-05 ────────────────────────────────────────────
    # [d], no new measurement: `epochs_per_day` is inversely proportional to the epoch's row count
    # and GAP-RUNS-004's three-way train-side hold-out makes an epoch 168,807 rows rather than the
    # shard's 192,836. The model did not get faster; the epoch got smaller.
    #
    #     pilot  63.57 x 192,836 / 168,807 = 72.62      main  22.13 x ... = 25.28
    #
    # A FOURTH set rather than an edit of the third, for the reason the block above gives: the
    # `_adopted` figures are what §5.4 and `[S9]`'s committed report published over the whole shard,
    # and a re-pin that overwrote them would leave that headline with no provenance. `[S16]`'s
    # committed report embeds 63.57 and stays valid — `verify` re-derives from the embedded gate.
    "model.pilot_epochs_per_day_split": 72.62,
    "model.main_epochs_per_day_split": 25.28,
    # Report-only, and it settles a row that had been carrying a PROJECTION. `[S16]`'s
    # `pilot_micro16_peak_vram_gb_projected = 12.595` was 11.45 + 10%, arithmetic from the micro-32
    # measurement on the assumption that activations are linear in the micro-batch. Measured under
    # the adopted stack the pilot at micro-16 peaks at 10.485 GB and steps in 115.806 ms, i.e. the
    # projection was 1.20x high and micro-16 costs 2.6% per example against micro-32 (138.16 vs
    # 141.89 examples/s) rather than nothing. GAP-M5-006 asked for this measurement.
    "model.pilot_micro16_step_ms_adopted": 115.80644310015487,
    "model.pilot_micro16_peak_vram_gb_adopted": 10.484909568,
    # §8.1 derived schedule
    "sched.steps_per_epoch": 2848,
    "sched.total_steps": 284800,
    # §9 external calibration — LeanHammer given ground-truth premises. Carry BOTH qualifications
    # whenever this is quoted: it is a reported *upper bound*, not a realised score (realised:
    # 33.3% / 37.3%), and its premise sets are kernel-level while SCMD's are source-level.
    "extern.leanhammer_gt_premises": 0.430,
}

# ══ validation ═══════════════════════════════════════════════════════════════════════════════════
_SCHEMA_NAMES: Final[Mapping[str, int]] = {
    "shard": SHARD_SCHEMA,
    "config": CONFIG_SCHEMA,
    "metric": METRIC_SCHEMA,
    "ckpt": CKPT_SCHEMA,
    "report": REPORT_SCHEMA,
}


class SchemaMismatch(ValueError):
    """A reader met a schema version it does not implement.

    Raised, never warned. The failure this prevents is silent: a shard written under a different
    dtype convention and read anyway yields a model that trains on garbage while every log line
    looks healthy. There is deliberately no `strict=False` escape hatch.
    """


def require_schema(kind: str, found: Any, *, where: str = "") -> int:
    """Assert `found` is exactly the version this build implements. Returns it for convenience."""
    if kind not in _SCHEMA_NAMES:
        raise KeyError(f"unknown schema kind {kind!r}; known: {sorted(_SCHEMA_NAMES)}")
    expected = _SCHEMA_NAMES[kind]
    if found is None:
        raise SchemaMismatch(
            f"{kind} schema version missing{f' in {where}' if where else ''}; "
            f"this build implements v{expected}. An artifact with no version cannot be "
            f"safely read — it predates the versioning contract."
        )
    if not isinstance(found, int) or isinstance(found, bool):
        raise SchemaMismatch(f"{kind} schema version must be an int, got {found!r}")
    if found != expected:
        raise SchemaMismatch(
            f"{kind} schema v{found}{f' in {where}' if where else ''} but this build implements "
            f"v{expected}. Readers refuse unknown majors by design — there is no best-effort "
            f"path, because a mis-read artifact fails silently rather than loudly."
        )
    return found


def check_curriculum(weights: Sequence[float], *, tol: float = 1e-9) -> None:
    """Distractor mixture weights must be a probability vector over `DISTRACTOR_TIERS`.

    The `sum == 1` check matters at *every* interpolation point, not just the endpoints: the
    classic bug is interpolating each component independently against a mis-typed endpoint, which
    stays plausible-looking while quietly reweighting the corpus.
    """
    if len(weights) != len(DISTRACTOR_TIERS):
        raise ValueError(f"expected {len(DISTRACTOR_TIERS)} tier weights, got {len(weights)}")
    if any(w < 0.0 for w in weights):
        raise ValueError(f"negative tier weight in {tuple(weights)}")
    total = float(sum(weights))
    if abs(total - 1.0) > tol:
        raise ValueError(f"tier weights sum to {total!r}, not 1.0 (tol {tol}): {tuple(weights)}")


def measured(key: str) -> float:
    """Look up a whitepaper `[m]`/`[d]` reference value, failing loudly on a typo.

    Tests assert against these rather than inline literals so that a stale expectation shows up as
    a missing key rather than as a passing test comparing two copies of the same wrong number.
    """
    try:
        return float(MEASURED[key])
    except KeyError:
        raise KeyError(
            f"no measured reference {key!r}. Known prefixes: "
            f"{sorted({k.split('.')[0] for k in MEASURED})}"
        ) from None
