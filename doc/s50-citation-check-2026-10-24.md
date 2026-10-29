# S50 #20 — the verifier's citation check (2026-10-24)

Branch `v6/wp-o-s50pkg` (off `v6/gen1` @ `47b70ba`), node1, uncommitted. Ruling: *"#20 (verifier
citations): add a citation check to the verifier"* (maintainer, 2026-10-24); design in the approved
plan's section "Design of the verifier citation check". **The accept rule changed** — the S50
signing package must say so before the stanza is signed.

## 1. What the verifier now does

An oracle-accepted candidate (`exact`/`alpha`, both guards passed) that was given a `Base` is
credited only if every constant its proof text denotes is in that BASE and it runs no search
tactic. Otherwise its verdict is **`refused_citation`**, which counts as a failure in scoring
(`v5e_score` credits `accepted` only).

| piece | where | what |
|---|---|---|
| BASE | `v5e_verify.Base.build` | user name parts of the target, the record's `slot_consts`, the arm's **whole** core (job manifest `core`), and the release's ambient constants (`ambient.jsonl`: 500 on v6a, 0 on the v5e release-b5) |
| the reading | `v5e_verify.proof_citations` | the oracle's `refs` (`R` and `U` records). Only those inside `[proof_off, proof_off + len(proof as sent))`, in UTF-8 bytes of `src`, are read. Each is classified by `scmd.data.view.source.occurrence_kind` (the classifier that defines W), with case-label spans taken from the `T` records, and only DENOTING kinds are kept (`term`, `field_notation`, `leading_dot`, `alias`). Locals (`fvar`) never count |
| comparison | `norm_parts(user_parts(.))`, `cites_outside_base` | by name parts. A private constant compares as its user name. An `is_internal_detail` name (Lean's rule: a numeric component, a `_`-prefixed component, or a last component `match_N` / `proof_N` / `eq_N`) is outside unless it is itself a slot or core row of the candidate's BASE (`Base.presented`; maintainer ruling **R-LP-3**, 2026-10-24, "Exempt shown slots"). One reached only through the target or the ambient list stays outside |
| search tactics | `SEARCH_TACTIC_KINDS` (`T` records, after Lean); `SEARCH_TACTIC_TOKENS` (whole, undotted tokens, before Lean) | `exact?`, `apply?`, `rw?` (`rewrites?`), `simp?`/`simp_all?`/`dsimp?` (+ conv forms), `simpa?`, `aesop?`, `hint`, `says`, `rw_search`, `observe?`. A `T` kind whose last component ends in `?` is refused too |
| no refs | `citation_verdict` | a result without `src`/`proof_off`/`refs` is `unverified`, never accepted |
| record | `Checked.base` / `.cites` / `.cites_outside` | a based verdict line also carries `base`, `cites` (every denoted constant) and `cites_outside` (first 8) |

**Key and dedup.** The verdict key is now `(target, proof_sha, base)`. `base_digest` is computed
from the sets of the target, its slots and the arm's core. The ambient list is not in it, because
a verdict file is already pinned to its release.
- `verify` sends one Lean request per (target, text) and judges the result under every BASE it was
  drawn with.
- `read_verdicts` returns a `VerdictMap` keyed on three parts.
- Pre-S50 scorers that look up the two-part key `(target, proof_sha)` keep working:
  - the lookup resolves when every BASE agrees;
  - it raises `VerifyError` when two BASEs disagree, rather than picking one.
- `VerdictMap.lookup(target, sha, base)` is the base-aware lookup. Given a `base`, it falls back
  to a pre-S50 line only when that text has no based line at all; given `base = None` (a record
  drawn before S50), it reads the two-part key, which refuses where BASEs disagree. The scorer uses
  it (`v5e_score.verdict_of`, in `join` and `v5e_cli.load_controls`).
- A conflict is now "same three-part key, two verdicts". Two BASEs answering one text differently
  is not a conflict.

**Draw records.**
- Flat draw records (and the `--gold` / `--gold-corrupt` control records) gain `slot_consts`,
  `core_consts` (only the core rows this draw used, `{id: const}`, as tree records already carry),
  `load` and `base` (`v5e_draw.BASE_FIELDS`).
- With those four keys removed, the records are still byte-identical to `01d3d35`
  (`test_flat_draw_records_are_bitwise_the_pre_tree_records`, updated to strip them).
- Flat and tree job manifests gain `core`, the arm's whole core list.
- DV (A6) records are unchanged. A6 has no slot BASE, and `--citations on` refuses an A6 job.

**Old draws.** A record with no `slot_consts`, or a job manifest with no `core`, is **refused**
unless `--reassemble-base` is given. With the flag:
- the BASE is re-assembled with `assemble(row, seed=load_seed, epoch=load_epoch)` (manifest
  `draw`, i.e. 20261004 / 0);
- the source used is the one the job's own `argv` names (`--config` / `--set` / `--ablation`), or
  `--base-config` / `--base-set` if given;
- the re-assembly must reproduce the job's `view_id`, its `core_sha256` and the row's constant.
  A re-derived digest must also equal any `base` the record carries.

**CLI.** `v5e-verify --citations {on,off}` defaults to **on** in the parser. A programmatic
`Namespace` that lacks the field keeps the pre-S50 rule, so existing callers and tests do not move.
The meta records:
- `citations` (the rule; `write_verdicts` also derives it from the lines when no caller states it:
  `on` iff every line carries a BASE) and `citation_lines` (`{based, unbased}`);
- `n_unique` — distinct (target, text) pairs, what Lean was asked about, its pre-S50 meaning — and
  `n_verdict_rows`, the lines written (one per (target, text, BASE));
- `citation_base` (counts recorded vs re-assembled, the number of ambient constants);
- `citation_check` (the rule, kinds, tokens);
- `inputs` (each draws file's sha256, and whether it has a sidecar).

### Write-time provenance (#23 / #15)

Every writer now records a `<file>.sha256` sidecar in `sha256sum` format, after it closes the file:
- `run_draws` and the gold/corrupt controls write `draws.jsonl.sha256` and `manifest.json.sha256`.
  The manifest's `draws_sha256` is the sidecar's digest.
- `write_verdicts` writes `<verdicts>.sha256` and `<verdicts>.meta.json.sha256`, and records
  `verdicts_sha256` in the meta.
- `read_verdicts` and `v5e-verify` both refuse a file whose bytes moved since its writer hashed it,
  or whose sidecar is malformed (`check_sha256_sidecar`). A file with no sidecar (older than this
  change) is read and hashed.
- `v5e-print-trees`, `v5e-floor` (`floor.json`), `v5e-ptr` and `tree_gold_control.py`
  (`control.json`) write sidecars too.

The contract and its one reader are `scmd/common/sidecar.py` (bare hex, `sha256sum`, or JSON
`{"sha256": …}`; anything else malformed), used by this verifier and by the scorer's
`provenance_of` alike.

### Three places where this departs from the plan's wording, and why

1. **The proof span, not "the first command".** The plan says "refs in the first command at
   s ≥ proof_off". In the oracle source (`ScmdOracle/RowCheck.lean`), command 0 is not reliably
   the theorem:
   - `elabText` prepends `universe u …` as a separate command whenever the row has universe
     parameters;
   - `unattributed` stamps every `U` record with the **last** command index (`trees.size - 1`),
     which is the appended axiom-audit `#eval` in `command` audit mode.

   The byte span `[proof_off, proof_off + len(candidate))` is exact in both cases. Any statement
   ref, `universe` line or audit-command ref falls outside it, and this is tested.
2. **Search tactics are refused only for candidates given a BASE.** They are not added to
   `FORBIDDEN_TOKENS`, which every caller's text guard uses: the floor battery, the tree printer,
   and the view's gold oracle. Adding them there would move verdicts outside S50.
   - When a BASE is given, a candidate is refused either by its token before Lean or by its `T`
     record after.
   - Tokens must be whole and undotted, so `h.hint` is a field and is not refused.
3. **"core_consts" in the BASE is the arm's whole core** (manifest `core`), not only the rows one
   draw used. The core is presented to the model in every example. The per-record `core_consts`
   is the tree record's naming aid, and the verifier does not use it as the permission set.

## 2. The regression on [S43f] (report, not tuned)

Setup:
- **Inputs.** `/data/scmd/data/s43f_v1/verdicts/**`: 18 files, the arms `none` / `lean_core` /
  `top100`, seeds 1–2, epochs 16 / 50 / 100. This directory was only read.
- **Strata.** (arm, epoch), with seeds pooled.
- **Sample.** 44 distinct previously-`accepted` (target, proof_sha) per stratum, drawn uniformly by
  `random.Random(20261024)`: **396 candidates** in total. Strata sizes run from 399 (`none`/16) to
  1,094 (`none`/100). The sample file (`sample.json`) records the sha256 of every [S43f] file read.
- **BASE.** None of the [S43f] records carries `slot_consts`, so every BASE was re-assembled from
  the job's own config (`--reassemble-base`): 654 records, 0 refusals.
- **Gold.** The gold control of every sampled target was verified in the same call.
- **Oracle.** The pins [S43f] scored under: scmd-bench-probe `9491050`, `v5e-mathlibonly.toml`,
  release-b5 `0b031c70…`, toolchain v4.33.1.
- **Resources.** `--jobs 4 --cap-gb 4 --heavy-cap-gb 8 --slice-cap-gb 16`, `nice -n 10`.

| stratum | sampled | still `accepted` | `refused_citation` | other |
|---|---:|---:|---:|---:|
| none / epoch16 | 44 | 44 | 0 | 0 |
| none / epoch50 | 44 | 44 | 0 | 0 |
| none / epoch100 | 44 | 44 | 0 | 0 |
| lean_core / epoch16 | 44 | 44 | 0 | 0 |
| lean_core / epoch50 | 44 | 44 | 0 | 0 |
| lean_core / epoch100 | 44 | 44 | 0 | 0 |
| top100 / epoch16 | 44 | 44 | 0 | 0 |
| top100 / epoch50 | 44 | 44 | 0 | 0 |
| top100 / epoch100 | 44 | 44 | 0 | 0 |
| **all** | **396** | **396** | **0 (0.000)** | **0** |

**Rate: 0 of 396 previously-accepted candidates become `refused_citation`.** By the rule of three
this bounds the pooled rate below about 0.76% (95%), and each stratum below about 6.8%. That is a
bound, not a measurement of zero. No other verdict moved either: every former `accepted` is still
`accepted`, so the oracle was deterministic on this sample.

**Search tactics, over the whole population (lexical, no Lean).** 0 search-tactic tokens appear in:
- the 7,337 previously-accepted texts (distinct per verdict file, all 18 files);
- the 3,000 gold texts.

**Why zero, and why that is the expected answer here.** A flat v5e draw can only write a constant
name through one of three tokens: a pointer (a slot), a core token, or `⟨self⟩`. The decoder
(`decode2.decode_proof`) writes nothing else as a name. So on these arms "cites only BASE" was a
property of the construction, and the check turns it into a measured property. Two observations
support that reading:
- every cited name occurs in its text (531/531);
- the only pointer- or core-bearing candidates that cite nothing are `:= by rfl`: 18 in
  `lean_core`, 22 in `top100`. There the core token `rfl` decodes to the *tactic* `rfl`, which
  Lean records no constant reference for.

The check can bite where a name is not a token:
- tree prints (`tree_print`), and the dense-name rewrite;
- a decoder bare name that resolves to a different constant in the row's scope;
- a local name that resolves to a global;
- a template that spells an identifier;
- any future decoder.

### Controls

**Gold**, all 1,000 targets × 3 arms, one oracle call (1,000 distinct texts fanned out to 3,000
BASEs; 555.8 s wall, 3,198 worker-CPU-s), **under the rule as first built** (before R-LP-3;
superseded by the re-run below):

| arm | accepted | rejected | refused_citation | accept frac | [S43f] |
|---|---:|---:|---:|---:|---:|
| none | 996 | 3 | 1 | 0.996 | 997 / 3 |
| lean_core | 996 | 3 | 1 | 0.996 | 997 / 3 |
| top100 | 996 | 3 | 1 | 0.996 | 997 / 3 |

All three arms stay at or above `gold_accept_frac_min = 0.99` even then. On the sampled targets alone
it is 258/258.

**The one new refusal per arm was the internal-detail rule, on a gold proof, and ruling R-LP-3
removed it.** `Polynomial.Chebyshev.S_add_two`'s gold proof cites `Polynomial.Chebyshev.S.eq_3` and
`S.eq_4` (and `Int.negSucc_eq`). **Both equation lemmas are slots of its BASE**: the view serves
them as premises, and Lean's `isInternalDetail` calls an `eq_N` last component internal, so the rule
as first built refused the proof (0.996 per arm). The maintainer ruled (**R-LP-3**, 2026-10-24,
"Exempt shown slots"): an internal-detail name is outside BASE unless it is itself a slot or core
constant of the candidate's BASE.

**Re-run under R-LP-3** (same inputs, pins and caps, `verdicts/gold-full-rlp3.jsonl`; 399.3 s wall,
2,462 worker-CPU-s):

| arm | accepted | rejected | refused_citation | accept frac | [S43f] |
|---|---:|---:|---:|---:|---:|
| none | 997 | 3 | 0 | 0.997 | 997 / 3 |
| lean_core | 997 | 3 | 0 | 0.997 | 997 / 3 |
| top100 | 997 | 3 | 0 | 0.997 | 997 / 3 |

Against the first gold run, exactly three of the 3,000 verdict lines moved — the three
`S_add_two` lines, `refused_citation` → `accepted` — and the other 2,997 are identical (same keys,
same verdicts). The gold control is back at the [S43f] figure on every arm.

The 9 `rejected` gold verdicts are [S43f]'s own 3 per arm, unchanged: an ambiguous `trans`,
`expected '|'`, and an unknown universe `w`.

**Corrupt (near misses): 0 accepted under [S43f]** (3,870 / 3,648 / 3,647 rejected). It was not
re-run. The citation check only acts on a result the oracle already accepted
(`citation_verdict` is called only when `classify` returns `accepted`), so it cannot raise an
acceptance count, and 0 stays 0 by construction.

**The instrument's own control (stripped BASE).** Each arm's accepted texts were re-verified
through the real oracle with a BASE of the target alone: no slots, no core. The prediction is that
exactly the texts whose recorded `cites` name anything else must be refused.
- Result: **531/531 agree**. 446 were refused, as predicted, and 85 accepted, as predicted (texts
  that cite nothing, e.g. `:= by simp`, `:= by decide`).
- By arm: none 147 + 27, lean_core 145 + 29, top100 154 + 29.
- A check that read no refs, or the wrong span, would have accepted all 531.

### Cost

| pass | candidates → distinct keys | wall | worker CPU |
|---|---|---:|---:|
| none (+gold) | 222 → 174 | 109.9 s (cold) | 286.9 s |
| lean_core (+gold) | 216 → 174 | 44.9 s | 279.8 s |
| top100 (+gold) | 216 → 183 | 51.0 s | 305.0 s |
| gold, all three arms | 3,000 → 1,000 distinct (3,000 verdict rows) | 555.8 s | 3,197.7 s |
| gold, all three arms, R-LP-3 re-run | 3,000 → 1,000 distinct (3,000 verdict rows) | 399.3 s | 2,462.4 s |
| stripped controls | 174 / 174 / 183 | 46 / 54 / 64 s | — |

That is about 15.6 minutes of oracle wall time for the first pass, and 6.7 more for the R-LP-3
re-run. ("distinct" is `n_unique`, the (target, text) pairs Lean was asked about; the first
version of this table printed the per-BASE row count under that name.) The citation check adds no Lean time: it
reads fields the oracle already returns.

### Reproduce

The scratch output is `/data/scmd/scratch/s50-citecheck-2026-10-24/`; nothing is written under
`s43f_v1`.
- `sample.json` sha256 `e9119c3f9fe8eb08…`; `report.json` `3c863d827844d69d…`.
- Verdict files: none `92bcd9767e1ed717…`, lean_core `15d64d52822a06bf…`, top100
  `9ab765c92d3b61cf…`, gold-full `1c9882dd76019fd1…`, gold-full-rlp3 (R-LP-3) `dcbfde76b8386b2f…`.
  Each also has its own `.sha256` sidecar.

```bash
cd ~/LeanDLLM-s50pkg; export PYTHONNOUSERSITE=1; PY=~/miniconda3/envs/scmd/bin/python
OUT=/data/scmd/scratch/s50-citecheck-2026-10-24
PINS="--release /data/scmd/scratch/v5e/ml/release-b5 --database-id 0b031c70b0ae2a672cf2dfcaa2d08dba827eb858b5475e24741334b4cddaed0a \
  --scmd-bench /home/maxbrain/scmd-bench-probe --spec /home/maxbrain/scmd-bench-probe/corpora/v5e-mathlibonly.toml"
CAPS="--jobs 4 --cap-gb 4 --heavy-cap-gb 8 --slice-cap-gb 16 --reserve-gb 12"
$PY tools/measure/s50_citation_regression.py sample --campaign /data/scmd/data/s43f_v1 --out $OUT
for arm in none lean_core top100; do      # $OUT/run.sh
  nice -n 10 $PY -m scmd.eval.cli v5e-verify $PINS $CAPS --citations on --reassemble-base \
    --draws $OUT/jobs/$arm/seed*/epoch* $OUT/jobs/$arm/gold --out $OUT/verdicts/$arm.jsonl
done
$PY tools/measure/s50_citation_regression.py report --sample $OUT/sample.json \
  --verdicts $OUT/verdicts/{none,lean_core,top100}.jsonl
C=/data/scmd/data/s43f_v1/controls
nice -n 10 $PY -m scmd.eval.cli v5e-verify $PINS $CAPS --citations on --reassemble-base \
  --draws $C/none/gold $C/lean_core/gold $C/top100/gold --out $OUT/verdicts/gold-full.jsonl
# (R-LP-3: the same command, --out $OUT/verdicts/gold-full-rlp3.jsonl)
for arm in none lean_core top100; do
  nice -n 10 $PY tools/measure/s50_citation_regression.py stripped --sample $OUT/sample.json --arm $arm $PINS
done
```

## 3. What this does not do, and what is owed

- **The kernel-level reading stays report-only and unbuilt.** It needs opt-in `term_refs` from
  scmd-bench `v6/wp-d`'s `RowCheck.lean`, which is the other repo's branch. A kernel-term accept
  rule would refuse most gold `simp` proofs (the plan's 65.6%). `Sufficient` is not claimed.
- **The scorer is base-aware (done, round-7 review).** `v5e_score.join` and
  `v5e_cli.load_controls` look each draw record up under its own `base`
  (`v5e_score.verdict_of` → `VerdictMap.lookup`), so one text verified under two BASEs is answered
  per BASE; a record without `base` reads the two-part key, which refuses where BASEs disagree,
  and `v5e-score` turns that `VerifyError` into a `SystemExit`. A stanza that sets
  `verify_citations = "on"` (the S50 draft) refuses verdict files whose meta does not record
  `citations = "on"` or that carry a line without a BASE (`eval.s50_accept_rule`, exit 1).
- **The R11 tree gold control runs the check (done, round-7 review).**
  `tools/measure/tree_gold_control.py --source sidecar` verifies each gold print under its gold
  row's BASE and records `citations`; the scorer refuses a tree control of another rule.
- **`v5e-floor` runs no citation check.** Its battery has no BASE; its verdict meta records
  `citations = "off"`. The floor is an ambient bound, not S50 evidence, so it is not read by the
  accept-rule row.
- **The Lean model** (`Verify.Verdict.refusedCitation`, `refOk` / `citesOk` with R-LP-3's
  shown-slot exemption, `BaseBoundedClaim` at source level) is the Lean owner's and already models
  the rule on `lean/lp2-surface`; the stanza key `verify_citations` and the scorer's refusal are
  not modelled yet. Verdict lines carry `base`, `cites` and `cites_outside` for the replay.
- **Placement.** `config/gates.toml`, the host configs and `plan/plan.md` are untouched. The S50
  draft states the changed accept rule (header WP-O (1), `verify_citations = "on"`) including the
  internal-detail ruling R-LP-3; it is signed with the stanza.

## Files

- `scmd/lean/v5e_verify.py`: `V_REFUSED_CITATION`, `Base`, `base_digest`, `proof_citations`,
  `citation_verdict`, `SEARCH_TACTIC_*`, `search_token`, `is_internal_detail`, `norm_parts`;
  `verify` with 3-tuple candidates; `Checked.base` / `cites` / `cites_outside`;
  `VerdictMap` and `read_verdicts`; `verdict_key`; `write_sha256_sidecar` / `check_sha256_sidecar`
  / `file_sha256`.
- `scmd/eval/v5e_draw.py`: `BASE_FIELDS`, `base_fields`, `core_list`; flat records carry the base;
  manifest `core`; sidecars.
- `scmd/eval/v5e_cli.py`: `v5e-verify --citations / --reassemble-base / --base-config / --base-set
  / --host`; `BaseResolver`, `release_ambient`; control records with base fields; sidecars.
- `tools/measure/s50_citation_regression.py`: `sample` / `report` / `stripped`.
- Round-7 review fixes: `scmd/common/sidecar.py` (the one sidecar contract and reader);
  `scmd/eval/v5e_score.py` (`verdict_of`, `accept_rule_row`, the tree control's rule and population
  checks); `scmd/eval/v5e_cli.py` (`verdict_rule`, the refusal, `VerifyError` → `SystemExit`,
  floor / ptr sidecars); `tools/measure/tree_gold_control.py` (BASE per gold item, `--citations`);
  `scmd/eval/v5e_tree_print.py` (printed-layer sidecars).
- Tests:
  - `tests/unit/test_v5e_verify_citations.py` (22 tests at first build; 26 after round 7);
  - `tests/unit/test_eval_v5e_draw_base.py` (7 tests);
  - `tests/unit/test_eval_v5e_draw_tree.py` (the bitwise pin, with the base keys stripped);
  - round-7: `test_v5e_verify_citations.py` (+R-LP-3, the sidecar contract, the meta, the lookup),
    `test_v6_gates_draft.py` (the accept-rule refusal, base-aware scoring, `VerifyError` as a
    refusal, the tree control's rule/population), `test_tree_lean_drivers.py` (the tree control
    under the citation check), `test_eval_v5e_print_trees.py` (sidecars).
