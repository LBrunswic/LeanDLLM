# X-064 M3 + M4: goals at every tactic, and goals at `?_` holes (2026-10-12)

**Not a gated measurement.** Nothing here moves a `config/gates.toml` threshold or edits an `[m]` figure.
The guides (plan `encapsulated-weaving-lollipop`: M3 coverage >= 0.99; M4 >= 0.95 elaborate, and the
median latency prices the feedback loop) are report-only.

- **Oracle:** scmd-bench-tree `exp/proof-syntax` @ `7121862`, unmodified. It is `scmd-oracle rowcheck`
  with `"mode": "syntax"` and `goals: "orig"`, as specified in `docs/proof-syntax.md`.
- **Driver:** `scmdb.syntax_shard`, which runs one capped worker per module.
- **Reducer:** `tools/measure/tree_goals.py`, which writes **`/data/scmd/data/x064/m3.json`**
  (sha256 `a4a5e2fc5cc207a4…`) and **`/data/scmd/data/x064/m4.json`** (`bb1c56de9afae0b6…`).
- **Raw outputs, requests and logs:** `/data/scmd/data/x064/m34/` (on the NVMe disk; `/data/scmd/data/x064`
  is a symlink).

**Hosts.**
- **node1:** CPUs 16-31, `scmdtree.slice` capped at 24 GB, at most 6 workers. The spec is
  `~/ssd-scmd/v5e-mathlibonly-ssd.toml` with an absolute `elab_weights` path, copied to `m34/req/spec.node1.toml`.
  An `strace` of the smoke run shows that every `.olean` it opened was under `~/ssd-scmd` and none under `/data`.
- **hyperlolipop:** 8 workers. The package peaked at 97 °C during these runs (`m34/logs/laptop/mon.log`).

## Population

All figures below come from `m34/req/population.json`.

- **test:** the 1,000 [S43f] `test1000` constants (`eval_populations_v5e.json`). All 1,000 are `ok` rows
  of release-b5.
- **train:** `random.Random(20261011).sample(sorted(pool), 20000)`. The pool has 161,461 constants: the
  `ok` rows that are train-side in every split of `v5e-ml-b5-cst2k-encode3/splits.json`, which are `file`
  and `novel_premises`. No train constant is in test.

21,000 gold requests over 4,977 modules: node1 ran 1,182 and hyperlolipop 3,795. No module failed. All
21,000 gold proofs were accepted: 20,771 `alpha` and 229 `exact`.

## M3: goals at every tactic

Source: `m3.json`, `populations.{test,train,all}`.

**Coverage**

| | test | train | all |
|---|---|---|---|
| proofs | 1,000 | 20,000 | 21,000 |
| proofs with >= 1 TacticInfo (the rest are term-mode) | 624 | 10,737 | 11,361 |
| **coverage: every TacticInfo has goalsBefore + goalsAfter, 0 pp failures** | **624/624 = 1.0** | **10,737/10,737 = 1.0** | **1.0** |
| stronger: every tactic-sequence item has a goals entry at its range | 1.0 | 0.999534 (5 proofs, 6 `positivity` items) | 0.99956 |
| `goals_pp_failed` (TacticInfo) | 0 | 0 | 0 |

**Goals per proof and per tactic**

| | test | train |
|---|---|---|
| TacticInfo per proof, p50 / mean / p99 | 10 / 17.98 / 92 | 9 / 13.67 / 72 |
| written tactics (sequence items) per proof, p50 / mean | 3 / 5.43 | 2 / 3.88 |
| distinct goal strings per proof, p50 / mean / p99 | 4 / 7.22 / 41 | 3 / 5.21 / 31 |
| goals open before a tactic, mean (share with 1 goal) | 1.098 (3,136/3,389 = 0.925) | 1.073 (39,069/41,622 = 0.939) |

**Goal size**

Sizes are measured over each proof's distinct goal strings. The "main" figures are the first goal before
each written tactic.

| | test | train |
|---|---|---|
| characters, p50 / p90 / p99 / max | 261 / 728 / 1,392 / 2,249 | 239 / 550 / 1,077 / 15,492 |
| **cst2k ids, p50 / p90 / p99 / max** | **89 / 235 / 436 / 591** | **82 / 182 / 337 / 5,091** |
| cst2k ids of the main goal, p50 / p90 / p99 | 89 / 234 / 387 | 81 / 178 / 327 |
| characters per cst2k id | 3.00 | 2.97 |
| cst2k ids, summed over a proof's distinct goals, p50 / p90 / p99 | 254 / 1,868 / 8,975 | 195 / 1,183 / 5,027 |
| goals not tokenized (counted in characters only) | 71/4,507 | 168/55,972 |
| goals that contain `⋯` (a proof term the printer elides) | 0.098 | 0.069 |

The cst2k counts come from the repo's own `Cst2k.symbolise`/`encode` (`~/LeanDLLM-v5e-train`, artifact
`scmd/tok/artifacts/cst2k`, V = 2,560, read-only), run **on the goal text without the view**. Three
substitutions make that possible:
- every identifier that is not a canonical local is a name slot, costing 1 id as a constant's hole does;
- an inaccessible name (`n✝`, `inst✝⁵`) is given a spare canonical local row, also 1 id. Such names are
  outside the alphabet because no proof contains one;
- `⋯` is spelled `_`.

The remaining refusals are unseen characters such as `⤏` and 5 literals.

**BASE mentions**

BASE is release `rows.jsonl` `premises`. 87 % of the BASE premises are theorems: 143,396 of 165,532 in
`all`.
- **strict match:** 72 of 60,479 distinct goals (0.0012) contain a BASE premise's full name, in 14 proofs.
- **suffix match:** 1,565 goals (0.026, in 324 of 11,361 proofs) contain a dotted suffix of a BASE premise
  name. This matches the pretty-printer, which shortens names under the declaration's open namespaces.
- **test:** 0.0002 strict and 0.056 suffix.

Goals state propositions about definitions. They almost never name the lemmas BASE carries, so **a goal
embedding is not a substitute for BASE pointers.**

Gold-proof latency with the module loaded (`gold_latency_ms.elab_ms`): test p50 45 ms / p99 1,464 ms;
train p50 30 / p99 563.

## M4: partial proofs with `?_` holes

Source: `m4.json`.

**Selection.** The 1,000 accepted test proofs were sorted by `shape.nodes` and cut into thirds by rank:
7-27, 27-68 and 69-997 nodes. `random.Random(20261012)` drew 100 from each third, 300 targets in 255
modules (`selection`). From each target the cut rules (`tree_goals.py` docstring) produced 1,650 partial
proofs. All 1,650 were run on both hosts, plus 639 `_` twins.

**Determinism.** All 2,289 outputs are identical across node1 and hyperlolipop: status, every error's
class and text, and every hole and its goal.

**Cut families**

| family | what | n | **strict** | lax | holes inserted -> returned with a goal | goal == gold goalsBefore (whitespace-normalised; no `case` line) |
|---|---|---|---|---|---|---|
| `tac_tail` | the tail of a tactic sequence -> `refine ?_` (one `· refine ?_` per goal when >1 goal is open) | 389 | **0.9923** | 0.9923 | 422 -> 422 | 0.9953 / 0.9953 (422) |
| | whole block / mid tail / last tactic only | 183 / 87 / 119 | 0.984 / 1.0 / 1.0 | | | |
| `tac2` | two tails in different sequences | 61 | 0.9508 | 0.9508 | 123 -> 122 | 0.9918 (122) |
| `term` | one elaborated term range -> `?_` | 639 | 0.4742 | 0.5587 | 639 -> 628 | 0.891 / 1.0 (46: `exact`/`refine` arguments) |
| `term2`, `term3` | 2 or 3 disjoint term ranges | 187, 160 | 0.471, 0.463 | 0.492, 0.513 | 854 -> 552 | (8 compared) |
| `mixed` | one term + one tail | 95 | 0.4947 | 0.5263 | 194 -> 159 | 0.611 / 0.694 (72) |
| **headline (the six above)** | | **1,531** | **0.6244** | **0.6695** | 2,232 -> 1,883 | **0.940 / 0.960 (670)** |
| `tac_mid` (diagnostic) | ONE non-last tactic -> `refine ?_`, the rest kept | 119 | 0.0 | 0.0 | 119 -> 119 | 0.9916 (119) |

**Against the guide (>= 0.95 elaborate).**

**Tactic-level holes pass:** `tac_tail` 0.992 and `tac2` 0.951 strict, and their hole goals equal the
gold's goalsBefore at the cut in 0.995 / 0.992 of holes.

**Term-level holes do not:** `term` 0.474 strict / 0.559 lax. The 711 `other` errors of the headline
(`other_error_location`) fall into three groups:
- **265 downstream of the holes.** A later tactic consumed the term the hole stands for. Single-term cuts
  are split by `safe` (no tactic runs after the hole's tactic) in `term_by_safety`: safe 0.555, with
  downstream consumers 0.242.
- **124 where the hole's type is undetermined:**
  - "typeclass instance problem is stuck";
  - "Invalid field notation: Type of ?m is not known";
  - `cases ?_`.
- **322 at or before the hole.** These are mostly "Type mismatch … ?m". A `?_` is a synthetic-opaque
  metavariable, which unification never assigns, so any implicit argument that was to be inferred
  *through* the cut subtree stays open.

The `_` twin (`term_nat`) tests that last reading. With a natural metavariable at the same site:
- **120/639 elaborate with no error at all**: the subtree is determined by unification, and a generator
  need not emit it;
- **106 of those failed with `?_`**;
- the better of the two spellings gets **0.640** (409/639), and **0.732 on safe sites** (347/474).

Term holes elaborate much more often at a function head (`?_ x y`; 0.943, n = 35) and at shallow depth
(depth <= 6, all families: 0.881; deeper: 0.43-0.49).

**Holes are returned.** 2,185 of the 2,232 inserted `?_` are found at their offsets. 1,883 of them carry a
goal; the rest were never reached, because an earlier error in the same block stopped elaboration. In
multi-hole term cuts that is the common case: 552 of 854 returned.

**By size:** strict 0.758 / 0.685 / 0.551 over the three node-count thirds; 0.664 / 0.581 / 0.470 with
1 / 2 / 3 holes.

**Two cuts never finish.** `repeat refine ?_` and `repeat apply ?_` loop, because the body never fails. Each
held a worker past the 600 s module timeout twice: `out/hang/` and `out/diag-ordset/summary.jsonl`, where
`m4:438223:term:2` was killed at 150 s and the 15 sibling requests took 1-3 s each. No heartbeat bounds
them. The cut set therefore excludes sequences and terms under `repeat`/`iterate` (`loop_seqs`), and the
16 requests of `Mathlib.Data.Ordmap.Ordset` were re-run on both hosts (`out/m4sup-*`). **A sampling loop
must put its own wall-clock bound on every check.**

## Latency, amortisation, memory

**Per check, module already loaded** (headline, 1,531 checks; `hosts.<h>.headline`):

| | node1 (CPUs 16-31, shared with v6a P5) | hyperlolipop |
|---|---|---|
| `elab_ms`, p50 / p90 / p99 / mean | **31** / 296 / 17,607 / 504 | **25** / 261 / 15,746 / 423 |
| `request_ms` (+ goals of every tactic and holes), p50 / p90 / p99 / mean | **90** / 742 / 17,653 / 681 | **73** / 659 / 16,272 / 585 |
| `elab_ms` when strict-clean, p50 / p99 | 24 / 1,092 | 20 / 954 |
| `elab_ms` when not, p50 / p99 | 51 / 22,853 | 38 / 20,024 |
| module load, wall s, p50 / mean / p99 | 6.0 / 10.1 / 75.6 | 4.0 / 7.6 / 67.3 |
| worker peak RSS, MB, p50 / p90 / max | 1,091 / 1,474 / 1,818 | 1,100 / 1,477 / 1,810 |

The p99 is the failing tail: whnf timeouts of 200,000 heartbeats under a term hole. A loop that caps
heartbeats or wall-clock per check pays roughly the clean distribution.

**Amortisation** (`amortisation`): 12 modules × 1 / 10 / 100 requests in one loaded worker. The 12 modules
were drawn with `random.Random(20261012)` from the M4 modules with >= 10 cuts, and run on the
pre-ident-fix cut set (`req/cutsv2/`).

| requests per loaded module | 1 | 10 | 100 |
|---|---|---|---|
| node1: wall per request, median over modules / pooled (ms) | 5,100 / 6,542 | 820 / 1,248 | **295** / 762 |
| hyperlolipop: the same | 2,600 / 3,667 | 470 / 627 | **183** / 394 |
| module load, p50 ms (node1 / laptop) | 4,719 / 2,250 | 4,290 / 2,373 | 4,123 / 2,355 |
| peak RSS, p50 / max MB (node1) | 1,158 / 1,736 | 1,120 / 1,723 | 1,121 / 1,777 |

**Memory does not grow with requests.** 100 holed checks in one worker peak at the same RSS as 1.

**Cost model** (`cost_model`). A check is one partial proof with its module loaded. Its latency is the
headline mean `request_ms`, failing tail included: 681 ms on node1, 585 ms on the laptop. Module loads are
paid once per module per pass: 653 modules, 1.84 CPU-h on node1. The worker count is
`min(cpus, floor(cap / p90 RSS))`.

| pool | workers | checks/s | 1,000 targets × 32 draws × 1 / 4 / 16 rounds | × 128 draws × 1 / 4 / 16 |
|---|---|---|---|---|
| node1 CPUs 16-31, 24 GB | 16 | 23.5 | 0.49 / 1.63 / 6.2 h | 1.63 / 6.2 / 24.3 h |
| one 24-CPU remote (ws-rtx5080-bottom), 56 GB | 24 | 35.2 | 0.33 / 1.09 / 4.1 h | 1.09 / 4.1 / 16.2 h |
| hyperlolipop, 8 workers, 20 GB | 8 | 13.7 | 0.82 / 2.77 / 10.6 h | 2.77 / 10.6 / 41.8 h |

At the clean median (~25-30 ms elab, ~75-90 ms with goals) the same pools sustain 6-10× more. The tail,
not the median, prices the loop.

## Caveats

- Hole goals at a term site are compared with the gold only where the term is the whole proof argument
  of `exact`/`refine`/`refine'` (46 comparisons). An `induction ?_`/`change ?_`/`apply ?_` hole stands for
  a target, a type or a function, so its goal is not the tactic's goal.
- The M4 requests carry `goals: "orig"`, so `request_ms` includes printing every tactic's goals. A
  holes-only loop pays between `elab_ms` and `request_ms`.
- node1's CPUs 16-31 were shared with the v6a P5 build throughout, and its latencies run 15-25 % above the
  laptop's. No GPU was used.
- The `make-holes` site filter dropped every identifier that is a node's direct child (`exact h`,
  `apply foo`). This reducer keeps those sites (`ancestors`), so its term population is not
  `syntax_probe make-holes`'s.
