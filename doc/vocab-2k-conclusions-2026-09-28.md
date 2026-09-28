# A ~2k vocabulary: what the analyses conclude for tokenizer training and network configuration

**2026-09-28, node1. NOT A GATED MEASUREMENT, and nothing is adopted.** Nothing moves: no
`gates.toml` key, config, tier, `VOCAB_SIZES` entry, plan row or `[m]` figure.

This document measures nothing. It brings together the analyses of 2026-09-23 to 2026-09-27 that
bear on a vocabulary of about 2,048 rows. Each conclusion is stated once, with its evidence, and
what is still open is listed. The only figures computed here are marked `[d★]`. They come from the
repo's own formulas (`ScmdConfig.expected_params` and `scmd.train.run.flops_per_example`), and
Appendix A re-derives them.

**Check a source's state (§2) before quoting it.**
- Three sources are on unpushed branches.
- One is an uncommitted fixture.
- Two are untracked literature knowledge bases (KBs) in another session's worktree.

One of those KBs, the architecture KB behind `COMPARISON.md`, is **still being written**. It is
cited as it stood at its last write, 2026-09-27 12:04:59Z. Its claim-by-claim section,
`PROPOSALS.md`, `SYNTHESIS.md` and round 2 did not exist then. When that KB closes, §6 and §7 are
the parts to revisit.

**§11 was added the same day.** It reviews the Emergent Mind topic page on dynamic tokenization
and changes no conclusion.

**Evidence tags.**

| tag | meaning |
|---|---|
| `[m]` | measured by the source |
| `[d]` | derived by the source |
| `[d★]` | derived here |
| `[lit Tn, conf]` | a literature finding, with the KB's trust tier and confidence |
| `[r]` | a ruling or a constitutional article |
| `[c]` | a fact about the code |
| `[x]` | this document's synthesis; not a finding |
| `[abs]` | read in the primary paper's abstract only; the body was not read (§11) |
| `[web]` | only in a secondary web summary; not verified against the primary paper (§11) |

Citations have the form `ALIAS:line`, with the aliases defined in §2.

## 1. Summary

1. **Three different vocabularies are called "2k".** The analyses disagree only because each
   measures a different one (§3).
   - A plain BPE that still spells names is refuted at V≈2k on this corpus.
   - The vocabulary the evidence supports is the **constitutional** one. Constants become slot
     pointers outside V, locals become index tokens, and about 2k rows are left for Lean syntax
     plus templates that never cross a line.
2. **The constitutional vocabulary has about 1.1k syntax rows plus about 900 template merges, for
   2,025 rows** [m] (SYN:46-49, TT:3-6, TT:44-45).
   - The merges shorten statements by about 30% and proofs by about 26% relative to that base [m]
     (TT:54-56).
   - In the model's own units, a row is 0.52× as long (statements) and 0.65× as long (proofs) as
     under ms16k [m] (CMP:46-47).
3. **Measurements have settled most of the recipe** (§5):
   - Lean's own lexer as the pre-tokenizer;
   - merges that absorb only lone names and never cross a line break;
   - an explicit alphabet, counted on the corpus itself and charged to V;
   - digits spelled out, and layout as tokens;
   - one joint table, fitted on the corpus's own rendered text;
   - pointers decoded as a sentinel.
4. **What is unsettled about the tokenizer is mostly rulings, not measurements** (§9):
   - whether a template such as `exact (P` satisfies "one token, one tactic";
   - the hole-order convention;
   - how locals are indexed (Article 4 is deferred to corpus_v5d);
   - how slot names are shown;
   - which population the table is fitted to.
5. **At V = 2,048 the vocabulary no longer shapes the network** [d★].
   - The tied table is 2.63% of the pilot's parameters, freeing 7,340,032 parameters, about 1.75
     decoder layers.
   - The vocabulary logits are 0.38% of the pilot's forward FLOPs.
   - So a small V is not about compute. It is about learning:
     - the merge rows are trained often (only 32 of 899 are rare), though the closed-class base
       rows are the exception (T5);
     - the tied table is small;
     - the pointer head competes with far fewer logits.

     Shorter sequences are a gain only for the constitutional arm (§6: N1, N2).
6. **Compute sits in the padded premise memory, not in the vocabulary.**
   - 63.9% of the pilot's compute is the encoder over 5,248 memory positions, of which 2.4% hold
     the target and its gold premises [m] (CMP:117-134).
   - Packing and length bucketing are the first lever, before any layer changes. Computing only
     real tokens would cost 0.27× the shipped geometry [d] (CMP:136-139). The packed-equivalent
     shape measured 1.866× [m] (PACK:9-11).
7. **No single canvas fits the data** (CMP:159).
   - In target units, a 256/256/32×128 canvas keeps 90.5% of rows but only 39.7% of proof tokens
     [m] (CMPj `geometries_units_truncating`).
   - The longest 2% of rows hold 35.3% of proof tokens [m] (CMP:76-77).
   - The answer is length buckets plus a separate treatment of the tail, not a bigger canvas.
8. **Half the output becomes references.**
   - 50.3% of proof tokens are slot pointers or local indices, against 5.4% pointers under ms16k
     [m] (CMP:81-82).
   - R9's exchangeable pointer mass `K/(V+K)` goes from 0.0039 to 0.0303 [d★], so the
     pointer-calibration bands must be re-derived.
   - The pointer must stay a score against the slot's representation.
9. **Depth versus width is open, and a 2k vocabulary is what makes the question readable.**
   - V/d ≈ 2.7–4 means there is no vocabulary bottleneck [lit T2, medium] (KB:97-104).
   - The depth ladder's embedding-share confound shrinks from 27.6–42.5% to 5.5–10.1% [d★].
   - No evidence yet picks a shape. The ladder's one-commit re-run finished and has not been read
     (EXP:132).
10. **Nothing here shows that a model proves more.** The only test is a matched training pair, and
    the constitutional 2k arm has not yet been built on a shard (§10).
11. **Dynamic tokenization (§11) changes nothing, and it points in one direction.**
    - SCMD's pointer tokens are already a per-example vocabulary whose embeddings are computed from
      the premises.
    - Any further adaptive segmentation belongs on the side the model reads, the encoder memory.
      There, packing is the cheaper lever.

## 2. Sources

Branch heads were re-read on 2026-09-28 at 07:22Z and had not moved since 2026-09-27. Line numbers
refer to the file at the stated revision.

| alias | what | where (ref @ sha : path) | state |
|---|---|---|---|
| **CMP** | `COMPARISON.md`: corpus_v5b measured in 2,025-row units, compute split, candidate canvases | `/home/maxbrain/LeanDLLM/.claude/worktrees/bridge-cse_01HXxywqLMCQGAzCZLL1UHZu/literature/scmd-architecture/COMPARISON.md` | **untracked, in progress** (mtime 2026-09-27 11:52:39Z; §4 is `ARCHITECTURE-ROWS-PENDING`) |
| **CMPj** | CMP's measurement outputs, cited by key | same KB, `measure/out/{measure,extra}.json` | untracked (06:12Z / 06:19Z) |
| **ARN** | the architecture KB's ten round-1 notes, cited as `ARN:<key>:line` | same KB, `notes/<key>.md` | untracked (11:59–12:04Z); tiers are on line 6 of each note |
| **KB** | tokenizer-geometry review, `SYNTHESIS.md`: 49 notes (3 T1 / 26 T2 / 18 T3 / 2 T4), 1,178 quotes verified | same worktree, `literature/tokenizer-geometry/SYNTHESIS.md` | untracked, complete (2026-09-25 22:45Z) |
| **BENCH** | plain BPE at 8k/4k/2k/1k on corpus_v5c's `mini_B3` | `tok/v5c-small-vocab` @ `3bcebbd` : `doc/tok-vocab-bench-v5c-2026-09-25.md` | pushed |
| **SYN** | the names-free (syntax) vocabulary; references per row; type lengths | same branch : `doc/syntax-budget-2026-09-25.md` | pushed |
| **TT** | templates over the constitutional base: arms S/T/T2/T2L, 2,025 rows | same branch : `doc/type-tok-2026-09-25.md` | pushed |
| **CONST** | the corpus constitution: Articles 1–12, amendment rows 1–4 | `corpus/constitution` @ `f5cab92` : `doc/corpus-constitution.md` | pushed |
| **V5B** | corpus_v5b vocabulary study (names stay spelled): 12,405 under rule A | `worktree-bridge-cse_014CamU76GWGL7zw8X3pW2cw` @ `99fc1dc` : `doc/vocab-size-study-2026-09-24.md` (identical at `11f8750`) | **not pushed** |
| **V5Bfx** | V5B re-targeted under `99fc1dc`'s operative rule, key `selection_v5b` | that worktree's `tests/fixtures/vocab_study_v5b.json` | **uncommitted** (mtime 2026-09-25 00:45Z) |
| **ARCH** | the corpus_v5b architecture family: G0–G3 × C1–C4, K-bucketing, analytic cost | `worktree-bridge-cse_011T8FpNDxvBqdHPiFJvz3eR` @ `441a895` : `doc/arch-family-v5b-2026-09-23.md` | **not pushed** |
| **CAN** | canvas ladder results | `origin/p15/canvas-ladder` @ `9afd8fd` : `doc/canvas-ladder-results-2026-09-11.md` | pushed |
| **V5C** | corpus_v5c design notes: pointers in TARGET, depth-1 BASE | `corpus/v5c-premise-boundary` @ `2ed70f9` : `doc/corpus-v5-releases.md` | head **not pushed** (origin at `164f248`) |
| **MG**, **UB** | v5c mini gate (2026-09-27); v5c unblocking plan (2026-09-26) | `/data/scmd/handoff/v5c-mini-gate-2026-09-27.md`, `/data/scmd/handoff/v5c-unblocked-plan-2026-09-26.md` | node1 data, outside git |
| **PACK**, **VAR**, **LAP** | the GPU KB's packing note; the corpus_v5 variants (K dose, K pricing); the laptop architecture track | `origin/main` @ `856e3a4` : `references/gpu/notes/packing.md`, `doc/corpus-v5-variants-2026-09-11.md`, `plan/laptop-architecture-track.md` | pushed |
| **EXP**, **OVW** | the experiment register and the overview | `origin/worktree-bridge-cse_01MWnr7P9aoG8FtaARUVwBjy` @ `15bf879` : `plan/EXPERIMENTS.md`, `doc/experiments-overview.md` | pushed, not merged |
| **GT** | GraphTokennizer's tokenizer grounding: alphabet trap, NFKC, lexer pre-tokenization | `/home/maxbrain/GraphTokennizer/doc/tokenizer-grounding.md` | untracked (2026-09-13) |
| **M** | model code, schemas and FLOP model | `origin/main` @ `856e3a4` (this document's base) | pushed |
| **EM** | "Dynamic Tokenization Strategies", an AI-generated Emergent Mind topic page summarising 12 papers (§11) | https://www.emergentmind.com/topics/dynamic-tokenization-strategies | web, updated 2026-01-26, fetched 2026-09-28 |
| **arXiv** | primary abstracts checked for §11: 2411.18553, 2507.12720, 2505.14178, 2105.12410, 2010.02534 | `https://arxiv.org/abs/<id>` | read 2026-09-28 |

## 3. Three meanings of "2k", plus the v5b refit

| vocabulary | what is in it | measured on | headline | verdict |
|---|---|---|---|---|
| **Plain BPE, names spelled**: ms16k's recipe at V = 2,048 | characters and subwords. Constants and slot names are spelled; 1,459 of its 2,048 rows (71%) are single characters (BENCH:61-65) | `mini_B3`: 4,859 corpus_v5c rows (BENCH:10-13) | 1.574× ms16k's tokens (targets 1.703×) [m] (BENCH:43-55). 581 merges. 35.8% of slot names exceed `name_lp = 8` [m] (BENCH:79). A spelled constant costs 12.21 tokens and is a single token 3.8% of the time [m] (BENCH:113-114) | **refuted**: "bpe4k and bpe2k cost more than they save" (BENCH:145-148) |
| **The literature's ~2k** | subword vocabularies for MT and code | no Lean, no diffusion (KB:16-17) | "On small data a ~2k vocabulary is at or near the optimum". Confidence high for the direction, medium for 2k itself (KB:130-136) | **supports the size, not the scheme**. Its rule "spend the remaining ~2k budget on BPE *inside* ambient constant names only" (KB:266-269) predates the ambient list being cut to `[inferInstance]` (MG:6) |
| **Constitutional, 2,025 rows** (`both-T2L-900`) | 1,125 base symbols (syntax lexemes, scoped-notation characters, layout, digits, placeholder) plus 899 T2L merges. Every name is one reference | corpus_v5's records: 849,937 declarations, 10% of modules held out (TT:13-19) | statements 0.703× and proofs 0.735× of the base [m] (TT:45); 0.52× and 0.65× of ms16k [m] (CMP:46-47) | **the supported arm**. Not yet built on a shard |
| **v5b refit**: plain BPE fitted to v5b's own text, names spelled | characters and subwords, alphabet repaired | corpus_v5b, three held-out sets (V5B:155-161) | 12,405 under rule A (V5B:60-66). **6,261** under the operative rule of `99fc1dc` (V5Bfx `selection_v5b.bal-pall.V_paid`) | **the contrast**: if names stay spelled, the population fitted is the lever and V lands at about 6–12k |

The rows answer different questions, so they do not contradict each other.
- **BENCH asks what shrinking V costs if names stay spelled.** Every lost merge is paid for in
  spelled constants and slot names.
- **TT asks what about 900 rows buy once names have left the stream.** The answer is templates.
- **The KB's "~2k is right" is evidence about subword vocabularies on small data.** It supports the
  size and transfers only loosely to the constitutional scheme, where about half of the output is
  references rather than rows (N7).
- **KB:150-152 predicted that "sequence length is the unpriced cost" at 2k.** That holds for plain
  BPE (1.574×) and is reversed for the constitutional arm (0.52× / 0.65×).

Even for plain BPE the population matters. A 2,048-row fit to v5b's own balanced text reads 2.593
characters per token on the training mix, against ms16k's 2.985 (V5B:233, V5B:239). That is about
1.15× the tokens [d★], far milder than BENCH's 1.574× from the mathlib-fitted recipe. The two
figures come from different corpora (v5b vs v5c `mini_B3`) and cover text tokens only.

## 4. The data, in target units

These are corpus_v5b rows, re-measured in the 2,025-row units (CMP:20-27). Two caveats apply.
- **22.5% of the rows cite a premise outside BASE**, so premise counts are lower bounds (CMP:16-18).
- **17% of gold premises have no source statement**, and are charged the mean slot length
  (CMP:28-29).

| quantity | ms16k p50 / p90 / p99 / mean | target units p50 / p90 / p99 / mean |
|---|---|---|
| target statement | 70 / 190 / 1,311 / 128 | 28 / 106 / 799 / 67 |
| proof | 31 / 269 / 1,751 / 130 | 18 / 181 / 1,130 / 85 |
| one gold premise | 20 / 56 / 243 / 29 | 15 / 40 / 162 / 25 |
| gold premises per row | 2 / 12 / 41 / 4.9 | same |
| tactics per row | 2 / 18 / 91 / 7.8 | same |

(CMP:35-44)

**The mix is skewed** [m] (CMP:51-59).
- The P2M solutions are 65.9% of rows and 91.6% of proof tokens.
- mathlib is 27.6% of rows and 7.0% of proof tokens.
- The FLT theorem shims are 4.2% of rows and hold 20.9% of target tokens. Each is a one-reference
  `exact` proof, so each teaches exactly one pointer.

**The tail carries the mass** [m] (CMP:63-77).
- 18.3% of rows have proofs of ≤ 4 units, holding 0.5% of proof tokens.
- 1.2% have proofs over 1,024 units, holding 27.0%.
- 47.8% of proofs are ≤ 16 units and 32.8% are ≤ 8 (CMPj `objective`).

**What the output is made of** [m] (CMP:81-89).
- 50.3% of proof tokens and 59.0% of statement tokens are references. The share is 48–51% in every
  length bucket.
- 9.5% of proof tokens are layout.
- 4.1% of proofs contain no reference, and 9.7% are a single reference.
- The split between slot pointers and local indices is **not measured**.

**How the 2,025 rows are used** [m] (CMP:91-100).
- 988 rows cover 99% of the 76.9M training tokens, and 1,213 cover 99.9%.
- 534 of the 1,126 base-alphabet rows occur fewer than 100 times, against 32 of the 899 merges.
  Together those rare rows carry 0.016% of tokens.
- Token entropy is 6.46 bits.

**Premises and BASE.** The count depends on the view (SYN:70-77).

| view | BASE per row, p50 / p90 / p99 / max |
|---|---|
| source | 3 / 14 / 47 / 244 |
| kernel term | 27 / 89 / 254 / 577 |
| v5c view: depth-1 references on `mini_B3` (V5C:369-373) | 7 / 33 / 96 / 171 |

In the v5c view, 141 of 4,848 rows exceed 64 slots, nearly all of them flagships, and none exceeds
208.

Once names cost one unit, a declaration's type is 39 lexemes at p50. A budget of 256 fits 94.8% of
all 849,937 statement types (SYN:86-101). Premises are included in that count, because a premise's
type is its own statement.

## 5. Tokenizer training: conclusions

**T1. Do not shrink a plain, name-spelling BPE below about 8k.**
- At 2k, a plain BPE costs +57.4% tokens overall and +70.3% on targets (BENCH:43-52).
- 35.8% of randomised slot names exceed `name_lp = 8` (BENCH:79).
- A spelled constant costs 12.21 tokens and is atomic 3.8% of the time (BENCH:113-114). "A smaller
  plain vocabulary moves every corpus further from Art. 1, never closer" (BENCH:122).
- 8k is the only cheap plain arm, at +8.2% (BENCH:141-144). [m] on `mini_B3` only.
- The literature agrees that gross under-compression hurts small models most [lit, medium]
  (KB:119-121).

**T2. Train the constitutional vocabulary, so that names leave the stream.** [r] Sources:
CONST:90-92, 120-125 and 143-155, and amendment row 3 (CONST:488).
- A constant is a slot pointer `V + j`, outside the vocabulary.
- A local is an index token.
- Only a *declared* ambient constant gets a vocabulary row, and it must be **spliced** in: "No plain
  BPE arm at any V makes the 165 bank failures atomic" (BENCH:134-137).

What is left is about 1,080 names-free entries [m] (SYN:37-49): 979 syntax lexemes by Lean's own
lexer, 87 scoped-notation characters, 10 digits, the specials and layout. The declared ambient
list is now just `[inferInstance]` (MG:6), so one row is spliced.

**T3. Pre-tokenize with Lean's lexer.** [m] (SYN:24-35)
- Identifier characters follow `isIdFirst`/`isIdRest`.
- Tokens take the longest match against `getTokenTable` (1,159 reserved tokens). A keyword wins
  over an identifier at equal length.
- A tactic word counts as syntax only at a tactic head.

Pre-tokenization matters more than the merge algorithm or V [lit T2, high] (KB:21-23).

The shipped whitespace-only split leaves 844 of 4,096 vocabulary entries (a fifth) gluing a binder
bracket to a name. Splitting with the Lean lexer first leaves 0, at the cost of +32% length on
statement text [m] (GT:180-193).

**T4. Constrain the merges: a template may absorb a name only when it stands alone, `P P` is never
merged, and no merge crosses a line break (arm T2L).** [m]
- Under the cost accounting (tokens plus holes), unconstrained merges spent 50+ rows on `P P`,
  `P P P`, …, which make the stream *longer* (TT:65-70).
- T2 beats pure syntax n-grams by 5–6 points on statements (TT:69).
- T2L costs about 4 points on proofs (0.697 → 0.735). In exchange every tactic line starts a
  token, as span masking requires: "T2L is the arm consistent with the masking design" (TT:73-76).
- The literature agrees that merges across syntactic units generalise worse, while merging only
  punctuation is free [lit T2/T4, medium] (KB:24-27, KB:161-164).

**T5. Use about 900 merges over the base (2,025 rows), padded to 2,048.**
- Returns diminish: 256, 512 and 900 merges give 22%, 26% and 29% [m] (TT:56).
- The small-data literature puts the optimum near 2k [lit T2, high for the direction, medium for
  the value] (KB:128-136).
- The GPU KB wants the vocabulary divisible by 64 [c] (M `references/gpu/notes/shapes.md:39`).

Gowda's F95%@100 rule (KB:66-68) is **not met**.
- 72.0% of the 2,025 types occur at least 100 times (CMPj `token_frequency_t2l_900`).
- The misses sit in the base alphabet the constitution fixes (534 of 1,126 rows) and carry 0.016%
  of tokens (CMP:95-99).
- Nobody has argued whether closed-class rows are exempt. With a tied table, rare output rows are
  the ones the literature says degrade the whole embedding [lit T2, medium] (KB:33-36).

**T6. Fit one joint statement+proof table, on the corpus's own rendered text, held out by module.**
- A statement-only table gains about 1.5 points on types and loses about 10 on proofs: "The lever is
  not *which text* the merges are fitted to; it is *what a merge may contain*" (TT:58-63) [m].
- Fit on the rendered corpus, not on mathlib files. ms16k's long tail is a fit mismatch: 95% of its
  rare entries are structural (V5B:98, V5B:111-113) [m].
- A tokenizer trained on different data from the model is the main cause of under-trained tokens
  [lit T2, medium-high] (KB:28-32, KB:238-242).
- The maintainer corrected this on 2026-09-25: the tokenizer's training data and target are the
  corpus, "not mathlib's files" (`99fc1dc`'s commit message) [r].

**T7. Make the alphabet explicit, count it on the corpus's own train half, and charge it to V.**
- HF's trainer keeps every character it sees. Every uncapped arm has 1,459 single-character rows,
  and no V below 1,467 is expressible (BENCH:61-65, BENCH:172-176) [m].
- `limit_alphabet` must keep the codec markers. Otherwise every boundary becomes `<unk>` and
  training raises no error (GT:123-131) [m].
- An alphabet counted on mathlib turns 42 FLT/P2M glyphs into `<unk>` in 236 rows (4.9%), which
  Article 6 drops (BENCH:197-200) [m].
  - Counting over the v5 sources' train half costs about 42 rows (BENCH:201-204) [d].
  - V5B charges the repair as vocabulary (V5B:180-183).
- Do not normalise Unicode: NFKC merges 352 classes of distinct Lean lexemes (GT:151-167) [m].

**T8. Layout is tokens, and a detokenizer is still owed.**
- `↵<indent>` symbols are 6.8% of proof lexemes and 9.5% of proof tokens in target units [m]
  (TT:16-17, CMP:84).
- The study dropped whitespace within lines. A detokenizer needs spacing rules, and its output must
  re-elaborate in the REPL "before any length here counts as a claim about Lean" (TT:101-103).

**T9. Spell numerals by digit, and keep indices atomic.**
- There are 4,936 distinct numerals; 61 cover 99% of occurrences, and spelling by digit costs 10
  rows [m] (SYN:44).
- Never BPE-merge digits or index values [lit T3, medium] (KB:158-160, KB:243-247).
- The study collapsed strings and characters to placeholders. How their contents are encoded is
  **unmeasured**.

**T10. Decode a pointer as a sentinel, never drop it, and validate every arm against a byte-exact
control.**
- `3bcebbd` makes the target pass decode pointers as a sentinel [c].
- BENCH's recipe check: a 16,384-row control reproduces ms16k byte for byte (BENCH:14-18) [m].
- Scoring must assert full coverage. HF's BPE with no `unk` "silently drops" symbols (TT:121-124)
  [m].

**T11. Keep absorbing (mask) noise at V≈2k.** Uniform noise matches masking only at V ≤ 40 [lit T2,
medium] (KB:145-146).

**T12. Mask whole constituents; alignment survives any V under this pre-tokenizer.**
- Tactic spans are exact and separable at 1.000 in every plain arm. BPE never merges across a
  pre-token boundary, so "any vocabulary size under this pre-tokenizer preserves alignment"
  (BENCH:98-102) [m].
- T2L makes the same true of the template table by construction (TT:73-76).
- Subtree masking beats contiguous spans on formal terms [lit T2, medium] (KB:147-149).

**T13. What adoption costs.** `VOCAB_SIZES` is `(16384, 32768)` (M `scmd/common/schemas.py:137`)
[c]. The path is (V5B:398-409):
- a new artifact key;
- `pure.py` parity;
- S4/S5-style gates;
- a re-encoded corpus with a new `corpus_id`;
- a tier carrying the new `vocab_size`;
- a matched training pair.

The constitutional arm adds three more:
- the template-arity table (TT:97-100);
- the detokenizer (T8);
- the target-pointer shard schema (V5C:382-397).

**T14. Where it stands.**
- corpus_v5c keeps ms16k (UB:29-30).
- The constitutional arm has never been built on a shard. `mini_C` now exists to build it on (4,984
  rows, 4,713 with target pointers), but its gate is **not green** (MG:3, MG:12-21).
- The arm needs locals to be index tokens, and Article 4 (canonical locals) is deferred to
  corpus_v5d (CONST:389).

## 6. Network configuration: conclusions

**N1. At V = 2,048 the embedding stops being a design variable.** [d★]

| tier | parameters at 16k (or 32k) | at 2,048 | V·d share |
|---|---:|---:|---|
| pilot 512 / 4+6 | 47,215,617 | 39,875,585 | 17.77% → 2.63% |
| main 768 / 6+8 (V = 32,768) | 145,353,217 | 121,760,257 | 17.31% → 1.29% |
| `pilot_g2` 512 / 4+6, 256×640 | 47,412,225 | 40,072,193 | 17.69% → 2.62% |
| `deep85_g2` 512 / 8+12 | 85,187,585 | 77,847,553 | 9.85% → 1.35% |
| `mid94_g2` 640 / 6+8 | 94,257,921 | 85,082,881 | 11.12% → 1.54% |
| `big133_g2` 768 / 6+8 | 133,065,217 | 122,055,169 | 9.46% → 1.29% |

- At d = 512 the freed 7,340,032 parameters equal 1.75 decoder layers (4,197,376 each) or 2.33
  encoder layers (3,147,776 each).
- The micro depth ladder's embedding shares, counting positional tables as the ladder does, go
  from 27.6–42.5% to 5.5–10.1%.
- At a fixed small budget, an embedding parameter is worth much less than a body parameter [lit
  T1/T2, medium-high] (KB:82-90).
- With V ≥ d (V/d = 4 at d = 512, 2.7 at 768) there is no vocabulary bottleneck [lit T2, medium]
  (KB:97-104, KB:137-139).

**N2. The output head is not where compute goes, so V is chosen for learning, not for FLOPs.**
- The vocabulary logits are 2.94% of the pilot's forward FLOPs at 16,384 and 0.38% at 2,048 [d★].
  The whole head goes from 3.15% to 0.59%, and the forward pass shrinks 2.6%.
- CMP measures the head at 3.0% (CMP:123).
- The literature's head-FLOP argument does not transfer: the head is 42% of compute at 57M with
  v = 50k [lit T1, high] (KB:77-81).

What a small V buys here:
- merge rows each trained often, with the closed-class base rows as the exception (KB:66-68, T5);
- fewer rarely-updated rows dragging a tied table (KB:33-36);
- a pointer head competing with fewer logits (N7);
- shorter sequences, for the constitutional arm only (CMP:46-47). "Compression is where compute
  comes from" (V5B:293).

The logits buffer at micro-batch 16 × 640 shrinks from 337 MB to 43 MB [d★].

**N3. Compute sits in the padded premise memory, so packing and bucketing come first.**
- The pilot's compute splits into:
  - encoder, 63.9%;
  - decoder re-projecting the memory, 15.6%;
  - cross-attention scores, 11.7%;
  - decoder self-attention and feed-forward, 8.8%.

  (CMP:117-122 [d]; the cost model reproduces measured step time to 0.985, CMP:106-110.)
- The encoder memory is 67.3% padding and 30.3% distractors. The target and its gold premises are
  2.4% [m] (CMP:127-134).
- Computing only real tokens would cost 0.27× the shipped geometry [d] (CMP:136-139).
- The packed-equivalent shape measured 1.866× on the whole step [m] (PACK:9-11, PACK:26-30).
- K-bucketing is worth 1.58–1.83× analytically (ARCH:233). "Without bucketing not even the 47M model
  fits the slot at G1 or wider" (ARCH:238).
- **The risk is unmeasured.** `torch.compile` contributes about 1.19× *because* every shape is
  static; K-bucketing makes four shapes, and packing makes them dynamic (ARCH:248, LAP:174-178).
- The literature supports the mechanism with conditions [lit T3, extrapolation] (ARN:krell2021efficient:21,
  ARN:krell2021efficient:150):
  - positions reset per packed sequence;
  - the loss unpacked per sequence, because MDLM weights each example by its own noise level;
  - packs derived from the epoch seed.
- The laptop track orders packing first (LAP:174-178).

**N4. No single canvas works: bucket by length, and treat the tail separately.** In target units
[m] (CMP:146-157):

| target / proof / slots / slot length | memory keys | rows kept | proof tokens kept | slots truncated |
|---|---:|---:|---:|---:|
| 128 / 128 / 32 / 64 | 2,176 | 81.5% | 25.2% | 3.8% |
| 256 / 256 / 32 / 128 | 4,352 [d★] | 90.5% | 39.7% | 1.3% |
| 256 / 512 / 48 / 128 | 6,400 | 94.1% | 54.8% | 1.3% |
| 512 / 1,024 / 64 / 256 | 16,896 | 97.4% | 70.6% | 0.6% |

- The 256/256/32/128 row is CMPj `geometries_units_truncating` (geometry "D").
- CMP's own table carries the same canvas at slot length 96: 90.5% / 39.7%, with 2.1% of slots
  truncated.
- Slot length changes only truncation. It does not change which rows fit.
- Padding each row only to the next power of two (cap 1,024) leaves 32% padding in proofs and 30%
  in targets, against 94% on a fixed 1,024 canvas. 98.8% of proofs and 99.3% of targets fit the cap
  [m] (CMP:162-163; CMPj `bucketing`).
- The tail's candidate treatments are extrapolations in the KB [x]: block diffusion, a length head,
  insertion models (ARN:gu2019levenshtein:136, ARN:havasi2025edit:107).

**N5. Shortening the canvas is neither free nor the lever.**
- On the pilot, shortening `Ly` re-weights the objective: content is 5.12% of the masked positions
  at 384 and 20.49% at 96. So the ladder's differences "are not attributable to the canvas". The
  seed floor is 0.0734 (CAN:14-22, CAN:78-99) [m].
- A 4× canvas cut buys 12% at best and then reverses (CAN:125).
- `LT` is free: 128 → 1,024 at `Ly` 768 moves 18.11 → 18.10 ms/example. The analytic model
  over-prices `LY` growth by 2.0–2.7× (CAN:148-154) [m].
- For any geometry in target units, this means:
  - price it by measurement, not by `flops_per_example` (ARCH's table is analytic, ARCH:302);
  - to compare canvases, hold the content share of the loss denominator fixed (CAN:107-111).

**N6. Slots: keep `k_max` at 64 for comparability, bucket it, and read the K-dose evidence as a
separate question.**
- The maintainer held `k_max` at 64 (ARCH:26-27) [r].
  - At 384×1024, raising it to 208 adds 11 rows (ARCH:52-54) [m].
  - Lowering it to 32 costs 3,340 rows [d★ from ARCH:53].
- Eval-time K dose: pass@32 goes 0.111 (K = 8), 0.091 (16), 0.059 (32), 0.063 (64). It saturates by
  about 32 at both 47M and 145M (VAR:190-197) [m].
- K = 32 runs 1.660× faster at equal data (VAR:279-288) [m, ratios on an RTX 5080].
- In target units, ≤ 32 gold premises keeps 98.3% of rows (CMP:156-157).
- **Slot length.**
  - One gold premise is 15 / 40 / 162 units at p50 / p90 / p99 (CMP:42).
  - A slot length of 128 truncates 1.3% of slots, and 96 truncates 2.1% (CMP:146-155) [m].
  - The kernel view would make BASE far larger (p99 254, SYN:72). Which view a training set
    presents is Article 12's view choice (CONST:349-353).

**N7. Half the output becomes references: re-derive R9, and keep the pointer a score.**
- In target units, 50.3% of proof tokens and 59.0% of statement tokens are references, 48–51% in
  every length bucket. Under ms16k pointers are 5.4% (CMP:81-83) [m].
  - CMPj's `reference_share_t2l` (26.3% / 28.9%) counts only names absorbed into template holes
    (`measure.py:162`).
  - The 50.3% counts every name (`measure.py:192`).
- R9's exchangeable mass `K/(V+K)` is 0.0039 at 16k and 0.0303 at 2,048 with K = 64. At K = 208 it
  is 0.092 [d★].
- The `[S9]` calibration bands are stated relative to that mass (V5B:298-300; M
  `scmd/model/heads.py:54`, `scmd/model/heads.py:239-240`), so they must move.
- The pointer must remain a score against the slot's representation: "an index vocabulary would
  break **permutation invariance over slots**" (ARN:shrivastava2021span:126) [lit T3].
- Local indices are canonical per row (CONST:232-235) and can be ordinary vocabulary rows [x]. The
  output is then three-way: syntax row, slot pointer, local index.
- The split between pointers and local indices is unmeasured (CMP:88-89).
- Target pointers are encoder input; they do not widen the head (V5C:388-390).

**N8. Depth versus width becomes answerable, but is not yet answered.**
- With V ≥ d there is no vocabulary-driven reason to go deeper [lit T2, medium] (KB:102-104).
- The micro ladder favoured its shallowest rung: l5 0.431710 against 0.489 / 0.490 for l14 / l20.
  But that run was split across three commits (OVW:204-207), and micro-tier rankings "do not
  transfer to pilot" (OVW:208-209).
- The one-commit re-run (`-r3`) is complete and **unread** (EXP:132) [m, low confidence].
- Carry the null from the closest published setting. `narang2021modifications` finds that depth
  from 6 to 24 layers spans "0.026 nats, non-monotone" at iso-parameters (LAP:82).
- The literature splits on where layers go:
  - a shallow decoder suffices over a strong encoder (E2D2);
  - a balanced 6/6 split is best and an encoder-heavy 10/2 worst (PGM)

  [lit T2, extrapolation] (ARN:arriola2025encoder:195, ARN:deschenaux2025partition:35).
- At V = 2,048 the freed 7.34M parameters are exactly this question's budget [d★].

**N9. The premise encoder never sees the target.**
- SCMD encodes each slot alone (M `scmd/train/run.py:252`). That is LUMEN's
  unconditioned arm, which "incurs a severe quality penalty" (ARN:jong2023pre:70).
- The smallest models need the largest live, question-conditioned fraction (ARN:jong2023pre:29).
- The cheapest documented repair is a last encoder layer that runs jointly over the target and the
  premise (ARN:jong2023pre:24) [lit T2, extrapolation from pretrained T5 Base–XXL,
  ARN:jong2023pre:112].

**N10. Scale has not paid on the old corpus.**
- On the complement set, main-150M solves 42 targets against the pilot's 41: "Scale buys nothing
  measurable at this data size" (OVW:174-176).
- A 3.08× larger model saturates at the same K (VAR:196-197) [m].
- Whether corpus_v5 changes that is ARCH's capacity probe, which has not run (ARCH:5).

**N11. At this scale, hyperparameters outrank architecture.**
- LTG-BERT (98M parameters, 131M tokens): "The largest single effect is a hyperparameter, not
  architecture" (ARN:samuel2023trained:22). NormFormer-style layer norm helps (ARN:samuel2023trained:17).
- This is comparable to SCMD on two axes of three [lit T2] (ARN:samuel2023trained:132).
- The `warmup = 2000` / `β2 = 0.95` inconsistency is still owed (ARCH:289-290).

**N12. Positions: learned absolute, reset per packed sequence.**
- Relative-position attention cost 27.6% of wall-clock for a mixed result (ARN:samuel2023trained:19-20).
- Packing requires resetting positions per sequence (ARN:krell2021efficient:71).
- Mask-aware position encoding is T4; "Nothing here justifies GPU-days" (ARN:ling2026mdlmpe:128).

**N13. Keep the AR arm matched.**
- Any change to the output head applies to both arms (ARN:shrivastava2021span:126).
- At this data scale a causal-only model was not the best causal model (ARN:charpentier2024gpt:21).
  That is a disclosure to carry beside the AR arm [lit T3].

**N14. Encoder–decoder diffusion variants and cheaper denoising steps are not SCMD's lever.**
- E2D2's training saving "does not transfer" (ARN:arriola2025encoder:195).
- PGM cuts sampling cost at L = 128, while SCMD's cost is the premise encoder and padding. Its
  transferable idea is derived, not measured: two complementary masks sharing one encoder pass, for
  about +36% step cost (ARN:deschenaux2025partition:184-193) [lit T2].
- Edit Flows' gain is "equal-compute, not equal-data" (ARN:havasi2025edit:107).

## 7. A candidate configuration — a synthesis, not adopted `[x]`

Each line rests on the conclusions named in the third column. The fourth column says what must
still be decided or measured.

| component | candidate | rests on | open |
|---|---|---|---|
| vocabulary | constitutional base (~1,125 symbols) + 899 T2L merges = 2,025 rows, padded to 2,048 | T2, T4, T5 | ruling on templates vs Art. 1(a); hole order (§9 D1, D4) |
| pre-tokenizer | Lean lexer over the environment's token table, tactic words at a head | T3 | — |
| fit | one joint table on the corpus's own rendered text, held out by module; cost-aware (tokens + holes); coverage asserted | T6, T10 | population (D6) |
| alphabet | counted on the train half of every source, FLT included, and charged to V; codec markers kept; no NFKC | T7 | — |
| layout, numerals, strings | `↵<indent>` tokens; digits; string contents to be decided | T8, T9 | detokenizer; strings |
| references | constants as pointers `V + j`; locals as index rows; declared ambient spliced (today `inferInstance`) | T2, N7 | local index scheme and cap (D2) |
| model | the pilot shape 512 / 4+6 at V = 2,048, about 39.9M parameters, tied embedding | N1, N2 | how to spend the freed 7.34M (D13); untying (D15) |
| output | joint softmax over V + K; pointer scored against the slot representation; R9 bands re-derived at `K/(V+K)` ≈ 0.03 | N7, N13 | D16 |
| encoder | per-slot as shipped; a joint last layer as a candidate arm | N9 | D14 |
| geometry | power-of-two length buckets up to 1,024 on target and proof (~30–32% padding); `k_max` 64 K-bucketed; slot length 128; premise slots packed | N3, N4, N6 | tail beyond the cap (D10); compile under dynamic shapes (§10 item 5) |
| objective | absorbing noise; whole tactic-line spans (T2L boundaries); per-epoch slot permutation; if canvases change, content share of the denominator held fixed | T11, T12, N5 | — |

## 8. Tensions and contradictions

| # | one source | another | reading |
|---|---|---|---|
| 1 | "bpe4k and bpe2k cost more than they save" (BENCH:145-148) | "~2k is at or near the optimum" (KB:130); the 2,025-row arm (TT) | different vocabularies (§3). Resolved |
| 2 | 12,405 entries (V5B:60-66, committed, rule A) | 6,261 (V5Bfx, `99fc1dc`'s operative rule) | V5B says "where the two disagree, the fixture wins" (V5B:7-8), and its text was never revised. Both keep names spelled |
| 3 | "Sequence length is the unpriced cost… `Lp` and `Ly` in tokens grow" (KB:150-152) | 0.52× / 0.65× of ms16k (CMP:46-47) | true for plain BPE (BENCH 1.574×), reversed for the constitutional arm |
| 4 | the head is 42% of compute at 57M (KB:77-81) | 3.0% of the pilot's forward (CMP:123) | SCMD's cost is the memory, so the compute argument for a small V does not transfer (N2) |
| 5 | embedding "about 2.6% … about 1.2%" (KB:261-263) | 3.29% / 1.62% (CMPj `shapes`) | V·d only vs V·d plus positional tables. This document quotes V·d. The same split explains ARCH:218's "8.6% of C4" against the 9.46% its own formula gives [d★] |
| 6 | "spend the remaining ~2k budget on BPE *inside* ambient constant names only" (KB:266-269) | ambient = `[inferInstance]` (MG:6); line templates (TT) | superseded by the rulings that followed. The budget now goes to templates |
| 7 | Gowda's F95%@100 (KB:66-68) | 72.0% of types ≥ 100 occurrences (CMPj) | the misses are closed-class base rows; whether they are exempt is unargued (T5) |
| 8 | target binders as de Bruijn indices (KB:230-233) | canonical first-binding names `x₀, h₀` (CONST:232-235) | two index schemes. The KB's "relative indices change with depth" cost (KB:251-255) applies only to de Bruijn. A ruling is open (D2) |
| 9 | 50.3% of proof tokens are references (CMP:81) | `reference_share_t2l` = 0.263 (CMPj) | all names vs names in template holes only (N7). Quote 50.3% |
| 10 | pre-registration row 37 = `[S44]` (ARCH branch, `config/gates.toml:582`) | row 37 = the S30 amendment (V5C branch, same line) | the two branches will collide at merge |
| 11 | PILOT is 512 / 8 / **6** / 6 (LAP:49) | 512 / 8 / **4** / 6 (M `scmd/model/scmd.py:331`) | the code wins |
| 12 | the K8/K16 null credited to "X-020, X-021" (OVW:33) | X-021's held-out losses are "unread" (OVW:66) | the null is X-020's corpus_v3 pair |
| 13 | ARCH's cost table (ARCH:229-236) | `LY` over-priced 2.0–2.7× (CAN:152-154) | ARCH's analytic days are pessimistic for long canvases |

## 9. Open decisions for the maintainer

**Tokenizer**

| # | decision | evidence that bears on it |
|---|---|---|
| D1 | Does a template such as `exact (P` or `simp only [` count as one tactic token under Article 1(a)? | TT:93-96 |
| D2 | How are locals indexed: Article 4's first-binding names, or de Bruijn? This sets the index cap and the overflow policy | CONST:232-235; KB:243-255 |
| D3 | Should constants and locals be distinct placeholders inside templates? | TT:104-105 |
| D4 | The hole-order convention, and the arity table the sampler needs | TT:97-100 |
| D5 | How randomised slot names are presented once names are out of the stream, and whether `name_lp` survives | BENCH:86-88, BENCH:209-212 |
| D6 | Which population the table is fitted to: the view as trained, or mathlib/FLT balanced. This is V5B's decision at 2k | V5B:51-54 |
| D7 | The declared-ambient list, including a ruling on `inferInstanceAs`. Each entry is one spliced row | MG:27 |
| D8 | The flagship tail: a cap, or a DAG/back-reference encoding | SYN:116-117; TT:80-86 |
| D9 | One joint table (2,025 rows) or two tables over one base (about 2.9k) | TT:58-63 |

**Geometry**

| # | decision | evidence |
|---|---|---|
| D10 | The bucket set and cap, and whether rows beyond 1,024 are dropped, capped or given their own arm | CMP:159-163 |
| D11 | Hold `k_max` at 64, or take K = 32 | ARCH:26-27; VAR:195-197, VAR:286-288 |
| D12 | Carried from the v5b family: which "3×", and whether to dedup re-proved helpers | ARCH:291-292 |

**Architecture**

| # | decision | evidence |
|---|---|---|
| D13 | Spend the freed 7.34M on depth, or keep 39.9M? Decide it with a ladder at pilot scale, not by default | N1, N8 |
| D14 | Test a joint last encoder layer (LUMEN) as a candidate arm? | N9 |
| D15 | Untie the input and output embeddings? A separate input (read-side) table is also where adaptive segmentation could act (§11) | V5B:417-420; KB:91-94; §11 |
| D16 | Re-derive the R9 bands at `K/(V+K)` ≈ 0.03 | N7 |

**Housekeeping**

| # | item |
|---|---|
| H1 | The tokenizer-geometry KB (49 notes, 1,178 verified quotes) is untracked in another session's worktree. Its conclusions are committed nowhere except here, in summary |
| H2 | `99fc1dc`'s re-targeted result lives only in an uncommitted fixture, and V5B's committed recommendation predates it |
| H3 | Three sources are unpushed: ARCH (`441a895`), V5B (`99fc1dc`), and V5C's head (`2ed70f9`) |
| H4 | Two results are unread: X-027's `-r3` depth ladder and X-021's held-out losses |
| H5 | Pre-registration row 37 is claimed twice (§8 item 10) |

## 10. What would test these conclusions (cheapest first)

None of these is registered in `plan/EXPERIMENTS.md`. The instrument column is this document's
reading `[x]`. Rows 1–7 run cheapest first; rows 8–9 come from §11.

| # | measurement | host | instrument |
|---|---|---|---|
| 1 | Build the constitutional arm on `mini_C`: real sequence lengths in a shard, not in a lexer stream | CPU | partial: `tools/measure/type_tok.py` trains and scores the table on lexer streams; target pointers exist on `corpus/v5c-premise-boundary` (`mini_C`, MG:21); nothing writes a shard in the constitutional vocabulary |
| 2 | Detokenize a sample of T2L rows and re-elaborate it in the REPL (T8) | REPL | none |
| 3 | The split between slot pointers and local indices, and the largest local index per row (D2) | CPU | partial: CMP's `units.py` has the streams; Article 4's renaming does not exist |
| 4 | F95%@100 over distinct lines and over exposures, per class of row; an audit of rarely-updated rows (T5) | CPU | partial: CMPj holds the counts |
| 5 | Throughput of premise packing plus length and K bucketing under `torch.compile` (N3's open risk) | node1 GPU | partial: `arch_bench` has the packed-equivalent shape; real `cu_seqlens` packing does not exist |
| 6 | A depth ladder at pilot scale, V = 2,048, iso-parameter (D13) | node1 GPU | partial: `tools/sweep.py`'s `arch` batch runs at micro scale |
| 7 | **A matched training pair**: constitutional 2,048 against ms16k, at equal geometry and budget, on verified pass@32. The only test of whether any of this proves more | node1 GPU | none: needs `VOCAB_SIZES`, the artifact and a shard (T13) |
| 8 | Extend TT's merge ladder beyond 900 on a statement-only (read-side) table, to 2k / 4k / 8k merges, and measure whether target and premise lengths keep falling (§11) | CPU | probably ready: `tools/measure/type_tok.py bpe --train-on stmt --merges …` (TT:113-118); never run above 900 |
| 9 | Permute order-free spans in proofs every epoch (for example a `simp only […]` list), as SCMD already permutes slots (§11) | node1 GPU | none |

## 11. Addendum: dynamic tokenization (the Emergent Mind topic page)

**The source.** EM is an AI-generated summary of 12 papers, so it is a secondary source. Two rules
follow:
- A figure is quoted below only if the primary abstract carries it (`[abs]`). Anything else is
  marked `[web]`.
- Five primary abstracts were read on arXiv on 2026-09-28 (§2).

One of the twelve papers is already in the project's libraries: `singh2024tokenization` (arXiv
2402.14903, KB T3). The other eleven are new to the project. Venues are as the arXiv comments
state them.

**Language-model methods, and what transfers to SCMD**

**Retrofitting LMs with dynamic tokenization** (Feher, Vulić and Minixhofer, arXiv 2411.18553, v3
2025-06-11).
- What it does: merges subwords per batch in the manner of BPE, and computes each merged token's
  embedding with a pre-trained hypernetwork.
- Primary abstract `[abs]`: ">20%" shorter sequences over 14 languages while "degrading
  performance by less than 2%" with XLM-R; "up to 17%" with Mistral-7B, applied to "pre-filling
  and scoring" — **not to generation**.
  EM's "20–40%" and "∼1.7× attention speedup" are `[web]`.
- For SCMD: SCMD already does this where it matters most.
  - A pointer token is a per-example vocabulary entry. Its input embedding is computed from its
    premise, `emb(PREMISE_ID) + ptr_in(pooled[k])` (M `scmd/model/scmd.py:778`), and its logit is
    a score against that premise (M `scmd/model/scmd.py:824-825`).
  - Half the output is such tokens (N7).
  - The paper stops at pre-filling, which is the line SCMD's design also draws. Dynamic entries
    are safe on what the model reads. What it writes needs a fixed table or a scored candidate
    set.

**FLEXITOKENS** (Owodunni, Ahia and Kumar, arXiv 2507.12720, ACL Findings 2026).
- What it does: byte-level LMs with a learned boundary predictor, trained without a fixed
  compression rate.
- Primary abstract `[abs]`: "up to 10% point improvements" over BPE on token classification and
  generative tasks, with less over-fragmentation. EM's "20–50% vs BPE" is `[web]`.
- For SCMD: it does not transfer to the constitutional arm. There, token boundaries are fixed by
  rule: Article 1's one token per constant, and T2L's line boundaries for span masking (T4, T12).
  Learned boundaries would produce a different corpus.

**Joint optimisation of tokenization and the downstream model** (Hiraoka et al., arXiv 2105.12410,
Findings of ACL 2021).
- What it does: trains the tokenizer on the downstream model's loss.
- Primary abstract `[abs]`: it improves text classification in 3 languages and MT on 8 language
  pairs. The abstract gives no figures.
- For SCMD: a lead for choosing the ~900 templates by model loss instead of frequency. TT found the
  lever is "what a merge may contain" (TT:62-63). Choosing merges by loss is untested.

**Tokenization constraints on symbolic reasoning** (Zhang et al., arXiv 2505.14178).
- What it claims: BPE merges obscure "atomic reasoning units", and "atomically-aligned formats
  unlock strong generalization".
- Primary abstract `[abs]`: prompt-format experiments on GPT-4o-mini and o1. The abstract gives no
  figures.
- For SCMD: weak support for T3 and T9 (atomic lexemes, digits spelled). It is also a caution on
  D1: a template fuses a tactic word with the syntax after it, though it never splits a name or
  crosses a line. The evidence is prompting of frontier API models, not tokenizer training.

**Korean tokenization study** (Park et al., arXiv 2010.02534, AACL-IJCNLP 2020).
- What it does: compares segmentations for Korean.
- Primary abstract `[abs]`: morphological segmentation followed by BPE works best on MT and four
  NLU sets; plain BPE wins on KorQuAD.
- For SCMD: the analogue of T3's order, the language's own lexer first and merges second.

**Other modalities** (ElasticTok, MSViT and LaVIT in vision; MergeDNA in genomics; EHR; Todyformer
on graphs). These vary the token count per example or per region. They were not checked. The
shared idea, spending tokens where the content is, is SCMD's length bucketing and packing (N3, N4).
For SCMD that is a batching change, not a tokenizer change.

**What EM leaves out that the project already holds.** The two dynamic-tokenization results with
the closest SCMD transfer are in the tokenizer-geometry KB, not on the page. EM cites neither.
- **Stochastic segmentation.** BPE-dropout (`provilkov2020bpe`, arXiv 1910.13267) helps most on
  small data. Applied to input and target together it hurts at large data, and it is untested in
  diffusion or repeated-data settings [lit T1, low] (KB:45-47). A masked denoiser's input and
  target share one segmentation, so SCMD is the unfavourable case.
- **Per-epoch re-segmentation of a set-valued context.** Removing it costs ActionPiece
  (`hou2025actionpiece`) 27% NDCG@10 [lit T2, 4–13M parameters, ≤ 200 epochs] (KB:181-184).
  SCMD's per-epoch slot permutation is the same idea. The transferable move is to extend it to
  order-free spans inside proofs.

**Net effect on the conclusions.** No conclusion changes. Three things are added `[x]`.
1. **Adaptive segmentation belongs on the read side.**
   - The retrofitting paper applies dynamic merges only where the model reads. SCMD's pointer
     tokens already make the most frequent output entries per-example.
   - The one place a coarser, adaptive segmentation could still pay is the encoder memory. The
     target and the premise types are read, never generated, and the encoder is 63.9% of the
     pilot's compute (N3). Acting there needs an input table separate from the output one (D15).
   - TT's measurements bound the gain. A type-specific table at 900 merges beats the joint one by
     about 1.5 points on types (TT:58-59), and returns are already diminishing at 900 (TT:56).
   - Packing attacks the same cost without touching the vocabulary.
   - §10 item 8 is the cheap measurement of how far merges on the read side keep paying.
2. **Two leads are worth an arm, and both are unmeasured:** templates chosen by model loss
   (Hiraoka), and per-epoch permutation of order-free spans (ActionPiece; §10 item 9).
3. **EM is not evidence by itself.** Its headline figures for the two language-model methods are
   not in the primary abstracts. Cite the primary papers, not the page.

## Appendix A — re-deriving the `[d★]` figures

```bash
PYTHONNOUSERSITE=1 ~/miniconda3/envs/scmd/bin/python - <<'EOF'
import dataclasses as dc
from scmd.model.scmd import PILOT, MAIN, MICRO, MICRO_L5, MICRO_L14, MICRO_L20
from scmd.train.run import flops_per_example
G2 = dict(lt=256, ly=640)
tiers = {"pilot": PILOT, "main": MAIN,
         "pilot_g2": dc.replace(PILOT, **G2),
         "deep85_g2": dc.replace(PILOT, n_enc=8, n_dec=12, **G2),
         "mid94_g2": dc.replace(PILOT, d=640, h=10, n_enc=6, n_dec=8, **G2),
         "big133_g2": dc.replace(PILOT, d=768, h=12, n_enc=6, n_dec=8, **G2),
         "micro": MICRO, "micro_l5": MICRO_L5, "micro_l14": MICRO_L14, "micro_l20": MICRO_L20}
for name, c in tiers.items():
    for V in (c.vocab_size, 2048):
        cc = dc.replace(c, vocab_size=V); p = cc.expected_params()
        pos = cc.d * (max(cc.lt, cc.lp) + cc.ly + 2)
        f = flops_per_example(cc)
        print(f"{name:10s} V={V:6d} params={p:,} Vd={V*cc.d/p:.4f} Vd+pos={(V*cc.d+pos)/p:.4f} "
              f"logits/fwd={2*cc.d*V*cc.ly/f.forward:.4f} head/fwd={f.out_head/f.forward:.4f}")
print("K/(V+K):", 64/(16384+64), 64/(2048+64), 208/(2048+208))
print("logits MB (16 x 640 x (V+64) x 2 B):", 16*640*16448*2/1e6, 16*640*2112*2/1e6)
EOF
```

Output on node1, 2026-09-28, at `856e3a4`:

| tier | parameters at 16k → 2,048 | V·d | logits / forward |
|---|---|---|---|
| pilot | 47,215,617 → 39,875,585 | 0.1777 → 0.0263 | 0.0294 → 0.0038 |
| main (32k) | 145,353,217 → 121,760,257 | 0.1731 → 0.0129 | — |
| micro rungs, positional tables included | — | 0.2759–0.4253 → 0.0546–0.1009 | — |

The other two figures from this snippet:
- `K/(V+K)` is 0.0039 at 16k, 0.0303 at 2,048, and 0.0922 at 2,048 with K = 208.
- The logits buffer is 336.9 MB at 16k and 43.3 MB at 2,048.

Two ratios come from other sources:
- 1.15× plain-BPE tokens (§3) = 2.985 / 2.593 (V5B:239, V5B:233).
- 3,340 rows lost at K = 32 (N6) = 660,200 − 656,860 (ARCH:44, ARCH:53).
