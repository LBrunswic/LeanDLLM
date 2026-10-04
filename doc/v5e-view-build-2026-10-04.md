# corpus v5e view: what is built and what it measures (running note, 2026-10-04)

**Branch** `corpus/v5e-view2` (worktree `~/LeanDLLM-v5e-view`), cut from `corpus/v5e` @ `d3fd612`.
**Contract** `doc/v5e-view-design-2026-10-04.md`; **plan** Phase 5 ("The example format", "Index
tokens", "Code"); **gate keys** the `[S43e]` draft (`~/LeanDLLM-v5e/doc/v5e-S43e-draft-2026-10-04.md`,
not registered). The v5d builder (`build.py`, `source.py`, `encode.py`, `decode.py`, `splits.py`, …)
is untouched; v5e is new modules beside it.

## 1. What is built

| module | what | design § |
|---|---|---|
| `scmd/data/view/term.py` | the term family: a port of scmd-bench gtok `SExpr(named, backref)` (`v5e/lean-batch` `d03d7db`) over the database DAG, every constant a `Hole(const_id)`, canonical binder names (header binders take the print's names), `%colon` at the header split (`after_colon`), universe parameters `uᵢ`; a store with FORMAT.md's merkle/alpha digests and a parser | §2 target, Q1, D10 |
| `scmd/data/view/source2.py` | a scmdb/5 release: numpy columns for constants, renders by byte offset, the vendored reader for proof references; features, and the weaker source a spec may accept for each (counted) | §1 |
| `scmd/data/view/standin.py` | the cst2k **stand-in** (§3's interface: `base`, `symbolise`, `symbolise_term`, `encode`, `decode`) | §3 |
| `scmd/data/view/roles.py` | row kinds as the model's role ids (0 pad, 1 target, 2…10 kinds; coordinator's correction) | §5 |
| `scmd/data/view/cutoff.py` | cutoff_v1 = SYM-total@64 (E3b); P5@K (target-first) for ablation | §2 context, NC-20 |
| `scmd/data/view/distract.py` | per-load distractors: F (popularity-matched, default), U, and the retrieval-hard tier H_match/H_top (BM25 over type references), strata = (role, ⌊log₂ slot length⌋) | §2 BASE, Q6 |
| `scmd/data/view/index.py` | the per-load injection π into `[0, H)`, shown constants first, `⟨c⟩` on overflow only; D1's rule | §4, D1, NC-17/18 |
| `scmd/data/view/core.py` | the D7 arms' core lists (recipes), resolved at assembly by name + decl_uid | §4, D7 |
| `scmd/data/view/shard2.py` | format `scmd-view/2`: pre-assembly streams (ids with HOLE −1, holes' const ids), W, tactic spans, D1 lists; the universe of slot streams | §3–§4 |
| `scmd/data/view/build2.py` | the builder: rows → examples (Article 7 accounting), the universe with companions (D4) | §2 |
| `scmd/data/view/assemble2.py` | assembly per load (distractors, context, K bucket, slot order, π, hole filling) and `collate_v5e` | §4, §6 |
| `scmd/data/view/splits2.py` | α-classes on the alpha digest; the novel-premises effect size (Q5) | plan "splits.py" |
| `scmd/data/view/audit2.py`, `probes2.py` | the `[S43e]` keys, by paths the builder does not take | §7, gate draft |
| `scmd/data/view/cli2.py` | `build`, `splits`, `cores`, `audit`, `probes` | — |
| `config/views/v5e-mathlibonly-4a.toml` | the development view spec of the 4A release | — |

The vendored reader moved to scmd-bench `45a8084` (`v5e/builder`), which reads scmdb/5 and is
unchanged for scmdb/4 (its diff is additive; the v5d view tests pass on it).

## 2. Decisions taken here, and deviations from the contract

- **Distractors and context are drawn per LOAD, not stored.** The shard stores what does not depend on
  the arm or the load (streams, W, D1 lists, the universe). BASE = W \ core(arm) + F-drawn
  distractors (`max(8, |G|)`, at most `k_max − |G|`), and the context is dealt from target + BASE at
  assembly, so one shard serves the three arms and every epoch (the C2 argument's per-epoch resampling).
- **The K bucket is the smallest of {16, 32, 64, 128} that holds BASE ∪ context**, not a uniform draw:
  a uniform K = 16 would cut the 64-row context and break the coverage rule. Over 128, context rows are
  cut from the end of the deal and counted (D8).
- **The popularity of a distractor candidate is counted over the TRAIN rows the loader serves**
  (W minus the arm's core), so a test row's gold never weights a training draw.
- **The term family keeps `mdata` and `autoParam`'s syntax** (the two lossy transforms exist, named,
  off by default): the gate wants identity 1.0, and a stripped term is not the statement of record.
- **Slots in the term family show the full telescope before `%colon`**; a target's colon follows its
  author (`after_colon`).
- **Binder names in the term family.** Header binders take the names the print gives them (a
  hygienic instance binder no print names is `_`; an explicit L6 print's `inst_scmdbₖ` is also `_`).
  Every other binder is numbered after the header's, x/h by an approximate is-a-proposition test
  (counted: `targets_binders_numbered_here`). A target whose print does not name its header one for
  one is refused (`target_header_unaligned`).
- **Universe names in the print family stay as printed** (`u_1`, `v`): the database records no span
  for a level parameter, and an `alpha_univ` print's names need not be the kernel's. The term family
  renames them `uᵢ`. An open question for cst2k (its `u₀…u₇` rows).
- **Roles.** The model's table (pad 0, target 1, kinds 2…10, `n_roles = 11`), per the coordinator's
  correction of §5.

## 3. The build on the 4A release

In progress: `/data/scmd/scratch/v5e/view/v5e-ml-4a-dev` (stand-in, `--stage symbols`), log
`/data/scmd/scratch/v5e/view/logs/build-4a.log`. Figures are added here as they are measured.
