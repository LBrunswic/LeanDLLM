# scmd-explore helper (`helper/helper.py`)

A persistent JSON-lines process the Lean server (`scmd-explore`) spawns once. It owns everything
that is cheapest to do with the project's own Python: the per-load **assembly** of an example
(BASE slots, π, K, collated arrays), the **noise** mask of the training objective, the exact
**oracle request** the verifier would build (plus the module worker's argv/env so Lean can drive
`scmd-oracle rowcheck` itself), and Python's **verdict** on an oracle result (for parity with the
Lean verifier model). It never writes anything a gate reads; its only artifacts are the release
index under `/data/scmd/explorer/helper/` and (for its own `verify` op) the oracle's temp files.

## Running it

```sh
PYTHONNOUSERSITE=1 PYTHONPATH=/home/maxbrain/LeanDLLM-s50pkg \
  nice -n 10 ~/miniconda3/envs/scmd/bin/python \
  /home/maxbrain/LeanDLLM-lp2/lean/scmd-explore/helper/helper.py --dataset v6     # or --dataset v5e
```

| flag | default | meaning |
|---|---|---|
| `--dataset` | `v6` | `v6`: the gen-1 encode view `/data/scmd/shards/corpus_v6_ml_view` on release `v6a-59a84fd0825ec6e1` (the v6b release shares its row ordinals and const ids); `v5e`: the [S43f] view `/data/scmd/shards/corpus_v5e_ml_view` on `/data/scmd/scratch/v5e/ml/release-b5` |
| `--release`, `--scmd-bench`, `--spec` | per dataset | override the release / oracle checkout / oracle spec |
| `--cap-gb`, `--heavy-cap-gb`, `--slice-cap-gb`, `--reserve-gb` | v6 6/12/16/8 (the gold-control runs'), v5e 8/16/24/12 (`bound_rowcheck`'s) | the memory policy (`v5e_verify.MemoryPolicy`): P2M modules (60 GB) are refused up front as `module_too_heavy` under these |
| `--max-arms` | 2 | arm sources kept loaded (LRU, the default arm never evicted) |
| `--cache-loads` | 512 | assembled loads kept (LRU) per (arm, view, seed, epoch) |
| `--verify-threads` | 1 | worker threads for the `verify` op |
| `--cache-dir` | `/data/scmd/explorer/helper` | where the release index lives |

Pins per dataset (checked at start by `v5e_verify.check_pins`, refusing any mismatch):

| dataset | default arm (config) | other arms | oracle checkout / spec | dense names |
|---|---|---|---|---|
| v6 | `pilot40m-v6` (`configs/pilot40m-v6.toml`, ambient500 core shown) | any `configs/pilot40m-v6*.toml` basename | `~/scmd-bench-lead/v6-wpd` (a2233c6), `corpora/v6a.toml`, Lean v4.34.0 | `derive` (R1, release default) |
| v5e | `none` (`pilot40m-v5e-none.toml`) | `lean_core`, `top100`, any `configs/pilot40m-v5e*.toml` | `~/scmd-bench-probe` (9491050), `corpora/v5e-mathlibonly.toml`, Lean v4.33.1 | `reject` |

Startup (measured on node1, 2026-10-24, under load average ~8): v6 **~23 s** with the index
cached (source 5.6–7.2 s, `constants.jsonl` as columns 15–16 s, layer/pins/oracle ~1 s), RSS
**~4.7 GB**; v5e **~7 s**, RSS ~1.7 GB. The very first start on a release also builds the index
(v6: 1.9 s text-row scan + 21.5 s display-name hashes; v5e: 0.2 s + 5.0 s) — once.

## Protocol

* One JSON object per stdin line, one JSON object per stdout line, flushed. Logs go to **stderr**
  only; nothing unsolicited is ever written to stdout.
* Every request may carry `"id"` (any JSON value) and every response echoes `"id"` and `"op"`.
  All ops are answered **in order** except `verify`, which runs on a worker thread and may answer
  after later requests — match on `id`.
* Errors: `{"id", "op", "error": msg}`. Nothing a request does kills the helper (a malformed line,
  an unknown op, an op that raised). A startup failure prints one `{"error": "startup failed: …"}`
  line and exits 2.
* Addressing, every op that takes an example: `{"view": i}` (an index into the view's examples) or
  `{"row": r}` (a release row; for a row the view does not serve, `c` is read from the release
  index, or pass `"c"`). Ops that assemble (`assemble`, `noise`, `base: "eval"`) need a row the
  view serves. **[S43f] draw records' `row` is a v5e VIEW index → send it as `"view"`.**

## Ops

### `ping`
`{op:"ping"}` → `{ok, dataset, pid, host, uptime_s, rss_mb, index:{dir,n_rows,n_display_names},
arms_loaded, cached_loads, verify_pending}`.

### `info`
`{op:"info"[, arm]}` → dataset label, repo + rev, view `{dir, view_id, n_examples, format,
n_universe}`, release (and its v6b text twin), `database_id`, the arm (config, `core_n`,
`core_sha256`, `core_shown`, cutoff, `c_max`, `k_max`, `H`, buckets, draw, model tier), the id
layout (`V_tok`, `V_out` = pointer base, `index_base`, `overflow_id`, `self_id`, `lt`/`ly`/`lp`),
the tokenizer (where it was resolved, id), `ambient_n`, the eval load (20261004 / 0), the oracle
pins, the dense-name policy, the memory policy, the oracle binary (githash checked against the
workspace toolchain's `lean --githash`), startup timings.

### `locate`
`{op:"locate", view|row[, c]}` → `{view|null, row, c, name, module, parts, kind, in_universe}`.

### `assemble`
`{op:"assemble", view|row, seed=20261004, epoch=0, arm, texts=true, collated=true, allowed=true,
core_ids=false}` → the load `V5eAssembler.plan` + `assemble(i, seed, epoch, plan=…)` makes (cached):

* `k_bucket`; `plan` `{n_gold, n_distractors, n_context, context_cut, context_unshowable,
  n_context_deep, draw, cutoff, c_max, ablation, n_slots}`.
* `slots`, in **slot order** (pointer id `V_out + j` is slot `j`): `{j, c, name, role, kind_role,
  kind, module, handle, pointer_id, len, own_len, family, core, view_text, segments}`.
  `role` is the plan's tier — `gold` (the proof's write set W minus the hidden core),
  `distractor` (`DrawPool` draw, popularity-matched), `context` (the cutoff policy, `sym_total`
  SYM-total@64), or `replacement` (only under the `deps_removed` control). `kind_role` is the slot's
  model role (`roles.NAMES`); `handle` is π(c) (−1 for a shown core constant); `len` the slot
  stream's length (handle + own view + companions), `own_len` `V5eSource.own_len` (handle + own
  view). `segments` is the slot view decoded segment by segment (own view, then each companion,
  e.g. a definition's `eq_1`), print-family through `tok.decode`, term-family (`%pi …`) through
  `tok.term_text`, holes filled with display names.
* `core` `{n, sha, shown[, ids]}`; `base` `{digest, allowed_count, n_slots, n_core, n_ambient,
  allowed}` — `v5e_verify.base_digest` and `Base.build(c, slots, core, ambient=release ambient)`,
  `allowed` the display names a proof may cite (target + slots + core + ambient).
* `pi` `{H, n_handled, overflow, handle:{c: h}, target_consts, other_consts_n, seed}` — π re-drawn
  exactly as `assemble` draws it (`draw_injection(slots∖core, target holes∖core, slot-view
  holes∖core, H, derive("v5e/pi", seed, epoch, i))`) and checked against the example's slot
  handles (a mismatch is an error, never silently reported).
* `diag` (the assembler's counters), `target {ids, text, family}`, `proof {ids, classes (token /
  special / core / pointer / self / index / overflow per id), spans, gold {text, proof_sha, names,
  bare}}` — the gold proof decoded by the view's decoder (`V5eSource.decode`) with the bare-name
  resolver, i.e. what the gold oracle checks (full names, `_root_.` where needed — not the served
  short names).
* `collated` — `V5eSource.collate([a])` (the **training** batch: length-bucketed `Lt`/`Ly`, `K`
  bucket) as `{shapes, sampling_shapes (collate(sampling=True): the full-Ly canvas a draw uses),
  dtypes, target, target_len, proof, proof_len, premise (each real slot to its premise_len),
  premise_len, premise_mask_real, premise_role, slot_handle, k, spans, truncated, target_cut,
  proof_cut, premise_cut, premise_full_len, premise_own_len?}`; every mask is a prefix mask of the
  stated length.
* `timing_ms {assemble, total}`.

### `noise`
`{op:"noise", view|row, t?, seed=0, arm, canvas="train"|"full", load_seed, load_epoch}` →
`{t, t_given, canvas, ly, proof_len, real_len, mask, masked_frac, masked_frac_real, n_masked,
tactic, y0, y_noisy, block, objective{class,p_tac,p_block,eos_terminator,mask_id}, rng}`.

The mask is the arm's **own training objective** (`scmd.train.run._objective_for(spec)` →
`MdlmObjective.draw`) on the one-example training batch, with the objective's generator replaced
by a fresh `torch.Generator("cpu").manual_seed(seed)`. The RNG calls reproduced, in order:

1. if `t` is omitted: `Schedule.sample_t(1)` = one `torch.rand((1,))`, `t = 0.001 + 0.998·u`;
2. `noise.corrupt`: `torch.rand((1,))` (the `p_tac` coin), `torch.rand((1, Ly))` (token
   uniforms — position `j` is masked iff `u[j] < mask_prob(t) = t` under the linear schedule), then
   at `p_tac = 0` (every v5e/v6 config) `torch.rand((1, 1))` drawn and discarded;
3. `block_ar` only when the arm's `p_block > 0`.

`y0` is `objective.target(batch)` (the proof with `<eos>` written at its end under
`eos_terminator`); `Ly` is the training collate's bucketed proof axis (`canvas="train"`) or the
model's full `Ly` (`"full"`). Training advances ONE generator across all steps, so this is the
draw a freshly seeded objective makes for this example alone — not a replay of a training step.
Verified: the mask equals `rand(1); u=rand(1,Ly); u<t` recomputed independently, bit for bit.

### `request`
`{op:"request", view|row, text, mode="kernel"|"syntax", base="eval"|"none", dense?, dense_impl=
"inproc"|"subprocess", audit_mode="auto", no_audit=false, goals="orig", roundtrip=false, width?,
strip?, rid=0, arm, load_seed, load_epoch}` → everything the Lean server needs to check `text`
(the proof including its separator, e.g. `":= by\n  simp"`) exactly as `v5e-verify` would:

* `target {key, c, module, parts}`, `family` (`family_of_module`), `audit_mode`
  (`audit_mode_for`: `oracle` for Init/Std, `command` elsewhere).
* `drawn` (as given), `sent` (after the dense-name rewrite — **pass `sent` back to `citation`**),
  `proof_sha` (of `drawn`: the verdict key), `dense {mode, impl, info{kind,n_subst,n_fresh…}, ms}`.
  `dense_impl="inproc"` calls `scmdb.dense_invert.run` in-process with the example's own served
  proof as `proof_served` (one seek); `"subprocess"` is `v5e_dense.invert_candidates` itself (it
  scans all text rows: ~15 s). The two agreed on all 200 gold-control candidates.
* `pre {too_heavy, guard, search}` and `refused` (`{verdict, reason}` or null): the pre-Lean
  refusals in `verify`'s order — `module_too_heavy`, `refused_text` (`text_guard`),
  `refused_citation` (`search_token`, only under a BASE). A refused candidate is never sent.
* `base` (`eval`: the eval load's `Base`, `{digest, allowed_count, n_slots, n_core, n_ambient,
  slot_consts}`; `none`: no citation check, the pre-S50 rule).
* `request` — `v5e_verify.build_request(rid, target, sent, audit_mode=…)` (`mode: "kernel"`, no
  `stmt`, the `#eval` audit appended under `command`, `"audit": true` under `oracle`); under
  `mode: "syntax"` the same plus `mode: "syntax"`, `goals`, `roundtrip` (default **false**: the
  canonical-print re-check doubles the cost), `width`, `strip`.
* `worker_request_line` — the line `scmdb rowcheck` writes into the module worker's request file
  (`{"id", …REQUEST_KEYS}`); write one per candidate (distinct `id`s) for one module.
* `worker` — the module's worker as `scmdb/rowcheck.py` runs it: `{module, family, package,
  setup, src, built_under_ci, exe, oracle_githash, oracle_ok, argv, argv_scoped, cwd, env,
  env_unset, env_set, cap_gb, heavy, weight_s, timeout_s, slice, slice_cap_gb, too_heavy, output}`.
  `argv` is `scmd-oracle rowcheck <setup.json> <src.lean> {requests} {out}`; `argv_scoped` wraps it
  in `systemd-run --user --scope -p MemoryMax=<cap>G -p MemorySwapMax=0 --slice=scmdexplore.slice`;
  replace the `{requests}`/`{out}` placeholders. `env` is the COMPLETE hermetic environment
  (`lean.elab_env` + `lean.module_env`: `LEAN_PATH` = the toolchain library alone, `TZ=UTC`, no
  `LEAN*`/`TRY_AT_EACH_STEP_*`, `CI` exactly as the module's build had it); spawn with it whole.
  Output: line 1 `{module, n_errors, aligned, elab_ms, check_ms}`, then one line per request
  `{id, const, status, detail, src, stmt_off, proof_off, refs, tactics, request_ms[, axioms]
  [, syntax-mode: goals, errors{s,line,col,cls,n_goals,text}, holes, term_ranges, printed, …]}`;
  `scmdb rowcheck` merges each as `{**line, id, module, module_errors: n_errors}`, and a module
  with no output file answers every request `{"status": "module_failed", "detail": reason}`.
  The cap/timeout rule is `rowcheck`'s: heavy when the module's elab weight ≥ `[run].elab_heavy_s`,
  timeout `3·w + 600` s; caps bounded by this helper's memory policy for the module's family.

### `citation`
`{op:"citation", view|row, oracle_response, text, base="eval"|"none", audit_mode="auto",
timeout_verdict="unverified", arm, load_seed, load_epoch}` → Python's verdict for one oracle
result, composed exactly as `v5e_verify.verify` composes it: `classify(res, timeout_verdict,
audit_mode)`, then for an ACCEPTED result under a BASE `citation_verdict(res, text, base)` (the
oracle's `R`/`U` refs inside `[proof_off, proof_off + len(text))`, `occurrence_kind` ∈ DENOTING,
`cites_outside_base` with the R-LP-3 internal-detail rule, search-tactic `T` records).
`text` = the `request` op's `sent`. → `{verdict, reason, status, classified{verdict,reason},
audit_mode, family, citations{cites, outside, cites_outside, search, n_refs}|null, base, pre}`.
Pre-Lean refusals are NOT applied here (they are reported in `pre`); a caller that sends a
refused candidate anyway gets the oracle's verdict.

### `verify` (asynchronous)
`{op:"verify", view|row, text, mode="kernel"|"syntax", base, dense?, dense_impl="subprocess",
timeout_verdict, goals, roundtrip, full_src}` → the Python reference, end to end:
`v5e_verify.verify([(target, text, base)], check=bound_rowcheck(pins, jobs=1, memory, slice
scmdexplore.slice), audit_mode="auto", rewrite=<the release's dense policy>)` →
`{verdict, reason, status, proof_sha, base, cites, cites_outside, rewrite, dense, mode, oracle
(the raw result), rowcheck{calls, bisect_calls, summaries}, timing_ms}`. Runs `python -m scmdb
rowcheck` in the oracle checkout (which first runs a no-op `lake build` of the oracle), so it is
slow (~3–5 s with `dense_impl: inproc`, ~17–19 s with the default subprocess inversion); use it
for `parity.python_verdict`, not for the interactive path.

## Measured (node1, 2026-10-24, nice 10, load average ~8)

Parity — the Lean-server path this helper prescribes (`request` → write `worker_request_line`s per
module → spawn `worker.argv_scoped` with `worker.env` → `citation`) against committed verdict files:

| set | candidates | agree | notes |
|---|---|---|---|
| v6 `renamed50` (`verify-derive`) | 50 | **50 / 50** | dense `derive`; rewrite info `{kind,n_subst,n_fresh}` identical on 50/50 (in-process inversion vs the committed subprocess run) |
| v6 `gold150` (`verify-auto`) | 150 | **150 / 150** | dense `reject`, audit `auto` (Init/Std `oracle`, mathlib `command`); includes the one rejected (`Array.mapFinIdx_induction`) |
| v5e [S43f] `none/seed1/epoch100` | 60 (30 accepted, 30 rejected) | **60 / 60** | Lean v4.33.1 oracle, `--dataset v5e`, base none (S43f was pre-S50) |

`base: "eval"` (S50 citation check) on v6: gold proofs accepted with `cites_outside = []`;
`refused_citation` produced for a proof naming a constant outside BASE (see `latency-v6.json`).
The bare-name resolver (`_root_.` rule) matches `v5e_draw.bare_resolvers` on 40/40 sampled gold
decodes. Raw logs: `/data/scmd/explorer/helper-tests/`.

Latencies (warm helper, v6, 40 random view examples each; ms, p50 / p90 / max; raw:
`/data/scmd/explorer/helper-tests/latency-v6.json`):

| op | p50 | p90 | max | notes |
|---|---|---|---|---|
| `locate` (view or row) | 0.03 | 0.05 | 0.23 | |
| `assemble` full, first load of an example | 174 | 332 | 795 | dominated by the bare resolver's first read of the module's text records and the slot-view decodes |
| `assemble` full, cached load | 17 | 22 | 41 | JSON of ~150 KB (slots, allowed names, collated arrays) |
| `assemble` new seed, `texts/collated/allowed: false` | 2.9 | 3.6 | 4.6 | the assembly itself |
| `assemble` epoch 3, full | 18 | 25 | 40 | |
| `noise` (`t` given / drawn) | 1.0 | 1.2 | 2.0 | mask reproduced bit for bit by an independent `torch.rand` replay |
| `request` (base eval, dense derive in-process) | 50 | 271 | 464 | first touch of a module's `text/modules/<M>.jsonl` |
| `request` (`dense: reject`, `base: none`) | 0.26 | 0.31 | 0.36 | |
| first `request` on a new package | ~0.3–20 s, once | | | `ci_decisions` over the package's traces (mathlib 0.3 s); Init/Std: `lean --deps-json` over core (`core_headers`) |
| `citation` | 0.1–0.6 | | | |
| Lean worker (the caller's spawn), one mathlib module, 1 request | 640–2,100 | | | `elab_ms` 530–1,800 + `check_ms` 40–280 |
| `verify` (Python reference, `dense_impl: inproc`) | 1,700–2,060 | | | kernel or syntax; `scmdb rowcheck` subprocess incl. its no-op `lake build` |
| `verify` (default `dense_impl: subprocess`) | 16,000–19,000 | | | `v5e_dense.invert_candidates` scans all 981,826 text rows |

Memory: v6 RSS 3.6 GB after start, 3.8 GB after the runs above (index cached); the one-time index
build peaks ~4.7 GB. v5e ~1.7 GB. Every Lean worker runs in its own scope under its cap.
