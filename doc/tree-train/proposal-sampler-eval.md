# Proposal: the sampler and the output-correctness evaluator (both paths)

*Analysis, not evidence.* Written on node1, 2026-10-12, by reading only; nothing was run. Every number names
its source artifact. **[est]** marks an estimate.

## 1. Path A: `TreeSampler`

**State.** Each row of the batch holds a node canvas of capacity `Ln`. A node records:

- `id` (−1 means a hole);
- `parent`, `child_idx` and `depth`;
- `slot_cat`, the syntactic category from C1's legality table;
- a status: revealed, available, or blocked.

A hole is **available** when its parent is revealed. A tactic-chain item `tᵢ₊₁` additionally waits until
`subtree(tᵢ)` is complete. Focus-block holes are unordered. Choosing a constructor allocates its children:

- a list allocates `k` children, from its `null/k` bucket;
- `⟨other/L⟩` allocates `L` chained span positions;
- the **determined slots** (keyword atoms, separators) are filled from C1's table with no model call.

**Policies.** A policy chooses which available holes to fill at each step:

| policy | holes per step | role |
|---|---|---|
| `frontier-random` | 1, uniform over `A(S)` | the only sampler that the `frontier` loss bounds exactly |
| `sequential` | 1, the most confident | the analogue of M0's `seq` |
| `confidence-topq` | `ceil(\|A\|/steps_left)` | budgeted parallelism |
| `parallel` | all of `A(S)` | steps ≥ depth (p50 10, max 64; `m1.json`) |
| `preorder` | the leftmost in pre-order | the K8 tree-AR control; must mirror `TreeArObjective` |

**Legality mask.**

- A hole's logits outside its `slot_cat` are `-inf`. Pointers may target only real slots, as in `view_grammar`.
- A **budget term** makes a constructor legal only if `used + pending_min + min_size(c) − 1 ≤ Ln`. Here
  `min_size` is a static fixed point over the grammar, so overflow cannot happen.
- One step commits several holes at once, and those commits interact only through the budget. They are therefore
  settled one by one in rank order, as `ViewGrammar.settle` does.
- `illegal` and `canvas_overflow` thus become counters that must be 0. A non-zero count is a bug.

**Caps and temperature.**

- The node cap `Ln` comes from C1's p99, measured.
- The step cap is `Ln` for the one-per-step policies and `64 + chain length` for `parallel`.
- Reaching the cap with holes still open records the draw as **`step_cap`** (a failure). Nothing is force-filled.
- Temperature is 0.7, the same as `DRAW_TEMPERATURE` on the flat path. No top-k or top-p.

**RNG.** The flat sampler keeps early exit and compaction bitwise by replaying `torch.multinomial` shapes
(`doc/seq-early-exit.md`). Tree step shapes depend on the data, so that does not transfer. Instead, draw a
counter-based uniform `u = H(target_seed(draw_seed,key), draw_index, step, node)` (a splitmix-style hash in 32-bit
limbs, so int64 never overflows), followed by an inverse-CDF categorical draw.

- A draw no longer depends on batch size, other rows, compaction or `--oom-halve`, so early exit and compaction
  are exact with no replay.
- The hash is integer-exact on every card but the logits are not, so comparisons stay **within one card**
  (GAP-M7-008: seq agrees 64/128 between node1 and the 5080).

**Plug-in.** `sample(model, batch, generator=None, **extra)` returns a `Sampled`-compatible object:

- `.y` is the (B, Ln) canvas;
- `.trees` is `[{tree, status, n_nodes, n_steps}]`.

The encoding is computed once through `SharedMemDecoder`; that path must accept the tree positional encoding and
the padding mask. `v5e_draw.draw_target` (:260-275) gets one branch, `if getattr(res, "trees", None) is not None`,
which writes:

```
{target,row,c,draw,n_real=n_nodes,n_ptr,n_core,tree_status,tree_sha,tree,
 text:null,proof_sha:null,decode_error:<status unless ok>}
```

The flat branch is untouched. `v5e_cli:241` hard-codes `ConfidenceSampler`, so it needs a `--sampler tree` flag.

## 2. Rendering: Lean `tree_print`

**What the code has today.**

- **Pipeline: exists.** `Mutate.lean` (ce5f085) `evalMutant` already runs, for a `strip_paren` mutant:
  parenthesize → `normTacParen`/`normHyg` → printer v2 → `parseProof` in the declaration's scope → `structEq`
  modulo `stripW{paren}` → `guardTree` on failure. Measured R1 is **0.998607** (`m2_mutants.json`).
- **Input path: gold text only.** Mutate gets its trees by parsing gold text.
- **No reader in this package.** `Syntax.lean` only writes `posSyntaxJson`. Its kinds are `Name.toString`, which
  does not round-trip a kind containing `«…»`.
- **The one JSON→`Syntax` reader is unusable as is.** It is `private syntaxOfJson` in scmd-export
  (`Verify.lean:49`), positionless, with kinds as name components. Editing scmd-export moves the database's stage
  keys, so it must be **copied**, not changed.

**Conclusion: the tree cannot be rendered today.** Three things must be written:

1. **`ScmdOracle/TreeIn.lean`.** The copied reader, plus a `bad_tree` status for any kind the environment's parser
   tables lack. C1's vocabulary must therefore store kinds as components.
2. **A `"mode": "tree_print"` branch in `checkOne`.** It builds `pm`/`ctx` as `mutateProbe` does, then calls an
   `evalMutant` refactored to return the **final** print. Today the print is emitted only on change, as
   `p_printed`/`g_printed`.
3. **The request and response formats:**

```
→ {"id","module","const","mode":"tree_print","sep":"\n","tree":<positionless>,"width":100}
← {"id","status":"printed"|"bad_tree"|"print_error"|"parse_back_error","printed","eq_p","guards","print_ms"}
```

**Escapes (amendment, 2026-10-12, lean builder; the adversarial review of `tt/lean` found the reader refused
them).** The data builder writes a subtree the K = 500 vocabulary does not cover as
`["node", [["s","scmd"],["s","escape"]], [["atom", <category>], ["atom", <text>]]]` (`scmd.data.tree.render`,
`ESCAPE_KIND`; 3,491 of 178,717 sidecar rows, 33 of test1000). The oracle accepts that kind and, before anything
prints, PARSES each escape's text in the declaration's scope and splices the parse in
(`ScmdOracle/TreeEscape.lean`): `proof` (a root escape, the text from `:=`) as a declaration's proof,
`term`/`tactic`/`conv` with the category's parser, and a slot key (`<owner>#<path>`) with the owner's own
sub-parsers, then the text as a bare token, then every syntax category; a multi-line text is retried with its
first line re-indented; identical escapes take one parse. `eq_p` then compares against the spliced tree. A text
nothing parses is a fifth status, **`escape_parse_error`** (never `bad_tree`), with `escape_error` naming the
escape; a printed line carries `escapes`, `escape_via`, `escape_alts`, `escape_groups`, `escape_combos`. The
shape is pinned on both sides (`scmd.lean.tree_print.escape`, `test_lean_tree_print.py`; scmd-bench
`scmdb.tree_json.escape`). `scmd.lean.tree_print.oracle_json` converts the builder's plain tree with
`name_parts`, which reads a re-inflated `hygieneInfo`'s `[anonymous]` as the empty name; `render.to_lean_json`
makes it `«[anonymous]»`, which costs `eq_p` (never the text) — integration's choice.

**Before the request is sent, Python** re-inflates `hygieneInfo`, empty `optConfig` and empty `null` (K6), so Lean
receives exactly a `strip_paren` mutant. It also renders each global leaf: `name_parts`, then `render_pointer`'s
rule, then `bare_resolver` (`v5e_draw.bare_resolvers`). Field positions are structural in the tree.

**Batching:** one call per module, with each identical `tree_sha` printed once per target.

**Verification:** the printed text goes to **unchanged** kernel-mode `v5e_verify`, which is R2's path (1.0 over
186,012; `full-v2/summary.json`). A print with `eq_p=false` is still verified, and its share is reported.

**Fusing print and verify** would save a reload pass (653 modules, 1.84 CPU-h; `m4.json`). It is allowed only
once it reproduces the two-pass verdicts.

## 3. Evaluator

**The per-request wall-clock limit (K10).**

*The problem.* `rowcheckModule` buffers every result and writes once through `withAtomicFile`. The only bound is
the module's `3w+600` s (`rowcheck.py:128-129`), and the command line has no timeout flag. One
`repeat refine ?_` (`m34/out/hang/`) therefore loses the whole module, and `v5e_verify` then bisects and pays the
hang again at each level.

*The fix, on `exp/tree-print`.*

1. **Lean.** Write `{"begin":id}` before each request and append and flush its result line to `.partial`. The
   atomic `out` stays.
2. **`rowcheck.py` `one()`.** Replace `run_process` with a supervised `Popen` plus a watcher thread that tails
   `.partial`. When a `begin` is older than `--request-timeout-s`:
   - kill the process (`systemd-run --scope` execs, so the pid is the oracle itself);
   - answer that request `{"status":"timeout"}`;
   - respawn the worker on the remainder (a reload costs p50 6.0 s / p99 75.6 s; `m4.json`), with a capped number
     of respawns, after which the module is `module_failed`.

   The module bound becomes `load + n·T`.

*What it covers.* The mechanism is mode-agnostic, so **kernel mode is covered too**. `v5e_verify.classify` already
maps an unknown status to `rejected: timeout`, so it needs no code change. Set `T ≥ 3×` the slowest gold
`request_ms` on the 1,000-target positive control.

**Classifier.** `x064_m0.classify` gains new classes, keyed by the prefix of `decode_error`. Precedence:

1. `illegal`, `canvas_overflow` (both bugs), `step_cap`;
2. `tree_print_failed:{bad_tree,escape_parse_error,print_error,parse_back_error}`;
3. `decode_error`;
4. `unverified`, `timeout` (taken from the `reason` prefix), `accepted`, `parse_error`, `other_rejection`.

Flat records never carry the new prefixes.

**Scoring.**

- `v5e_score` is unchanged. Codex pass@k needs `n > k`, so draw `n = 160`.
- Bootstrap: paired per target, 10,000 resamples, seed 20261004, on the 881-target complement.

Refuse to read a comparison when:

- the comparison does not have exactly one `draw_identity`;
- `population_sha` mismatches;
- `illegal + canvas_overflow > 0`;
- gold `tree_print_failed > 0.01`.

**Comparators.** [S43f] `none` e100 (seeds 1 and 2 share `init_seed = 0`, so their spread understates variance),
drawn with the incumbent on the **tree pilot's card**.

**`l1seq160` has no result yet.** Its key is **absent** from `passk_variants.json`, which holds only `l1`,
`m0-*` and smoke sets and was last written at 03:02Z. The job is still verifying: 11,741 keys were pending at
16:19Z, after the count sat at 35,741 from 12:03Z to 15:22Z (`l1seq160/wait200.log`). Its draws come from
ws-rtx5080-top, so K7 can pair with them only if the tree draws are made there; otherwise the incumbent is
redrawn on the tree's card.

## 4. Path B

**(a) Flat Lean-feedback repair (X-072, no training).** Each round runs on a decodable draw that the verifier
rejected:

1. **Find the error.** A syntax-mode check gives the first non-hole error position and the tactic ranges. Kernel
   mode returns only `detail`.
2. **Cut.** Cut at the sequence item that holds or precedes the error, and replace it and every later item by
   `refine ?_`. This is M4's `tac_tail`: 0.9923 clean, goal correct in 0.9953.
3. **Check the cut.** A syntax-mode check must report `only_hole_errors`. If it does not, step back one item. With
   no item left, stop as `no-clean-prefix`.
4. **Remask and re-denoise.** Map the cut offset to a token index (`decode2` needs a per-id offset map; it keeps
   offsets only for `names`), remask, and re-denoise with the incumbent.

**Length.** Under `eos_mode=cut` an interior `<pad>` is `-inf`, so a nested span would have to be refilled at
exactly its old length. Two arms follow:

- **F1** remasks the whole tail `[a, Ly)`, whose length is free;
- **F2** remasks the nested span and allows `<pad>` inside it.

**Reuse from `repair.py`.** `remask`, `enclosing_span`, `RepairRecord`, `stalled` and the bitwise locality check
carry over unchanged. Two changes are needed:

- `_round` must pass `generator` and `grammar` through to the sampler;
- per-example `verify_fn` becomes a round-batched `scmd/eval/v5e_repair.py`, with one Lean call per module per
  round.

The model has **no error or goal channel** (S10's gap). Repair is therefore prefix-conditioned resampling, and
its control is **matched-compute fresh draws**.

**Cost.** Two syntax checks and one kernel check per round. At 681 ms mean and 23.5 checks/s (M4, node1 CPUs
16-31), 1,000 targets × 32 draws × 4 rounds is ≈ **4.5 h [est]**, plus at most 1 tail draw per round on the GPU.

**(b) The matched AR control.** `ArSampler` (`sample.py:987`) has no KV cache, and `done` never breaks its loop,
so it always runs 512 full-canvas passes. That is the pass count of seq without early exit:

- **cost:** ≈ 2.70 s/candidate on node1, ≈ 18× [S43f]'s 0.151 (`m0_equal_compute.json`; equating AR with seq is
  **[est]**);
- **proposal:** an exact early exit on `<eos>` plus compaction, tested bitwise as seq was, rather than a cache;
- **blocker:** it needs the eos/pad ruling (`run.py:694`).

**(c) The incumbent.**

- **Configuration:** `l1` + seq (512 steps, take 1 per step) + `early_exit` + `compact` + `shared_memory`,
  temperature 0.7, `--oom-halve`.
- **Cost on the 5080:** 0.329 s/candidate on 4 easy targets; 1.294 s/candidate on the heavy chunk c00
  (`doc/seq-early-exit.md`).

## 5. Goal-conditioned feedback (K9): the follow-on

What it needs:

- **A goal channel**, holding each hole's goal: p50 82 / p99 345 cst2k ids (`m3.json`).
- **Goals at corpus scale.** The full-corpus syntax run stored **no goals** (the `full-stripon` rows have no
  `goals` key). It took 18.7 CPU-h (`full-v2/summary.json`); adding goals costs about +177 ms per request (M4 mean
  `request_ms` 681 against `elab_ms` 504). Total ≈ **25–30 CPU-h [est]**.
- **A Lean round per chain step at sampling** (test mean 5.43 tactics per proof). For 1,000 × 32 draws on node1,
  M4 prices 4 rounds at 1.63 h and 16 rounds at 6.2 h.

It is gated on X-066 because K9's baseline is that same tree model *without* feedback. If K7 or K8 kills the tree,
the goal channel goes to the flat path in §4(a) instead.

## 6. Open questions

1. Tactic count: a `null/k` bucket decides it upfront, while a per-item stop atom would let "no goals" decide it.
   This belongs to the vocab block.
2. Does `IO.CancelToken`/`checkInterrupted` bound `repeat refine ?_`? If it does, it is cheaper than a respawn.
   Test it on `m34/out/hang/`.
3. Should `timeout` be scored `rejected` or `unverified`? The choice moves the meaning of `unverified_frac_max`.
   **Ruled 2026-10-13: `rejected`** — pre-registration amendment A2; `v5e-verify --timeout-verdict rejected`.
4. Matched compute is GPU-seconds. `tree_print` CPU should be reported beside it.
5. Does `SharedMemDecoder` need changes for tree mode?
6. Should a print with `eq_p=false` be credited?

## 7. Arms (one knob each)

| arm | knob | comparator |
|---|---|---|
| E0 (X-065) | none; gold `tree_print`→kernel ≥ 0.99, K6, the K10 hang fixture, RNG batch-independence | — |
| P1 | `sequential` vs `frontier-random` | same X-066 checkpoint, same card |
| P2 | `parallel` vs `sequential` | same |
| P3 (X-067) | `preorder` on the K8 model | X-066 under its best policy |
| F1 (X-072) | tail repair, r = 4 | matched-compute fresh incumbent draws |
| F2 | nested span with `<pad>` allowed inside | F1 |
| A1 (X-073) | `ArSampler` early exit on vs off (must be bitwise) | itself |

## 8. Costs and kill conditions

Per arm and seed, at 1,000 targets × `n = 160`:

| item | rate (source) | cost |
|---|---|---|
| [S43f] sampler, node1 | 0.151 s/cand | 6.7 GPU-h |
| seq without early exit, node1 | 2.70 s/cand (M0 manifests) | 120 GPU-h |
| incumbent, 5080 | 0.329–1.294 s/cand | 14.6–57.5 GPU-h |
| tree sampler | 1.3–2.0× the incumbent (1.29 decisions/token, `m1.json`; `Ln` 1.3–1.6× `Ly`) | 19–115 GPU-h **[est]**; `parallel` ≈ half |
| kernel verify | 0.0874 CPU-s/unique ([S43f] none s2 e100: 72,597 unique, 1,789 s wall) | ≤ 3.9 CPU-h |
| `tree_print` | M2 corpus run, 18.7 CPU-h / 186,012 as an upper bound | ≤ 16 CPU-h **[est]** |

**Kill conditions.**

| id | kill if |
|---|---|
| **K6** | re-inflation + parenthesizer gives R1 < 0.99 on `strip_all`, or the gold control < 0.99 |
| **K10** | the hang fixture does not return `timeout` within `T` + reload, with sibling verdicts identical |
| **K7** | the tree does not beat the incumbent: same checkpoint family, same card, matched GPU-s, pass@32 on 881, paired 95% |
| **K8** | the tree does not beat `preorder` |

Always refuse a comparison that is cross-card, uses a shared `init_seed`, has a `population_sha` mismatch, or has a
non-zero bug counter.
