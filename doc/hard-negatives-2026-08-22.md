# The `retrieval_hard` tier never reached a training run — and GAP-M2-019 is not about Python

**2026-08-22 · node1 · HEAD `5fc6e55` · found while diagnosing GAP-M2-019 under the corpus_v4 plan**

**This document reports measurements and the repair they forced.** No threshold moves; `git diff
config/gates.toml` over the commits it describes is empty. Every figure was re-derived on node1 with
the command shown, and the two claims it refutes are this project's own.

---

## 1 · What was being looked for

GAP-M2-019 says *"the corpus is not reproducible across Python versions, and `corpus_id` cannot see
it"*: the same shard rebuilds a different distractor slot under 3.12 than under 3.13 — golden 1468,
rebuilt 7048 at `premise[0][1][2]` — with the same `corpus_id` and the same `array_sha` for every
array. Its fix clause prescribes the method: *"Bisect the draw rather than the test — build the same
example's distractor set under both interpreters with the pool dumped, and diff the pool before
diffing the draw."*

That is what ran, and it was cheap because `py312bare` (3.12.13) sits beside `scmd` (3.13.14) **on
one machine** — which removes the host as a variable the original laptop-vs-node1 comparison could
not.

---

## 2 · The interpreter is exonerated, on both halves

### 2.1 · The draw mechanism is identical

`random.Random(seed).sample` over an `_EligibleView`, with the pool held identical **by
construction** (generated, not read), so anything differing is the mechanism and not the input. Four
seeds × four probes: the view path, the `list(view)` path, the small-pool branch that
`random.sample`'s `setsize` heuristic selects, and raw `_randbelow` draws.

> **cases that DIFFER: none — the draw mechanism is identical**

The suspect `scmd/data/distractors.py:352` names explicitly — *"CPython's selection-set branch,
taken whenever the pool is larger than its `setsize` heuristic"* — is exonerated.

### 2.2 · The pool is identical

Built from the real corpus_v2 artifacts under both interpreters, every stage hashed:

| | 3.13.14 | 3.12.13 |
|---|---|---|
| `premise_universe` keys (100,853) | `272975b3e2d48ebc` | `272975b3e2d48ebc` |
| rendered slot text | `0363c56fd84ae85c` | `0363c56fd84ae85c` |
| `_modules_of` (209,009) | `60b341d17d72de4c` | `60b341d17d72de4c` |
| `PremisePools.universe` | `f342de54fab32a9f` | `f342de54fab32a9f` |

There is no set-iteration path for a version to move: `build` sorts
(`universe = tuple(sorted(draw))`, `scmd/data/distractors.py:238`).

---

## 3 · What the golden batch actually depends on, and it is attested nowhere

`tests/unit/test_data_assemble_measure.py:107-110`:

```python
hard_path = measure_dir("assemble", host_cfg.data_root) / "hard_negatives.json"
hard = {}
if hard_path.is_file():
    hard = json.loads(hard_path.read_text(encoding="utf-8")).get("lists", {})
```

A 395 MB host-local artifact, loaded **only if it happens to exist**, defaulting to `{}` in silence.
It appears in no shard manifest, in no `corpus_id`, and under no `artifact_sha`. Measured
consequence on node1:

| | `premise[0][1][2]` | whole array |
|---|---:|---|
| with the cache | **1468** | **equals the committed golden** |
| without it | 2171 | 4,183 cells differ |

The committed golden reads 1468, so node1 with its cache reproduces it exactly. The laptop's
reported 7048 is a **third** value — so its cache differed rather than being absent. The class is
established even though that specific comparison is not yet re-run: a silent `is_file()` default on
an unattested artifact that determines thousands of cells. It is the `EvalHarness._draw` shape —
*"a defensive guard that SKIPS is indistinguishable from one that succeeded"* — with `is_file()` in
place of `getattr`.

---

## 4 · And then the larger finding: no training run ever used it

Chasing the cache's callers produced something bigger than the gap being diagnosed.

**`scmd.train.run.ShardSource.from_host` constructed `ScmdDataset` without `hard_by_decl`.** The
parameter defaults to `None → {}` (`scmd/data/dataset.py:73,81`), so `__getitem__` passed
`hard=self.hard_by_decl.get(decl, ())` = `()` for every example (`:121`). `draw` then finds
`retrieval_hard` unable to supply and `_redistribute` hands its share hardest-first to the tiers
that can — **working exactly as designed**, which is what made it invisible.

Measured over 3,000 corpus_v2 targets at the curriculum endpoint, where §7.1 pre-registers
`[random 0.10, sibling 0.25, retrieval_hard 0.65]`:

| path | random | sibling | **retrieval_hard** |
|---|---:|---:|---:|
| `cmd_assemble` (cache passed) | 0.1003 | 0.2431 | **0.6566** |
| the training loop (cache absent) | 0.2100 | 0.7900 | **0.0000** |

**`[S8b]`'s `tier_mix_end` and `tier_mix_maxdev` passed throughout**, because `cmd_assemble`
computes them and `cmd_assemble` passes the cache (`scmd/data/cli.py:1154,1163,1171`). The gate
measured a path the run did not take. That is the `SyntheticSource` seam `CLAUDE.md` records —
*"where a module has a synthetic and a real source, one test must cross the seam with the real
one"* — one module along, and this time the two sources are a measurement pass and the loop itself.

**What it costs, stated plainly.** R2 — *distractors not separable by lexical score* — is untested
in every run this project has done. s17's two R4 arms, s18, s27, s28 and s29 all trained on a
mixture that is not the one their corpus pre-registers. No completed run can be corrected and **no
figure from one is withdrawn here**: what changes is that future runs draw the mixture they declare.
The paired R4 comparison is unaffected in the way that matters — both arms took the same wrong
mixture, so it cancels — but "SCMD learns to reject lexically-close non-premises" was never on trial.

The cost of the omission was not even a saving: loading the cache is **1.2 s and 1.47 GB RSS** for
192,827 lists of 64, measured before wiring it.

---

## 5 · The repair, and what it deliberately does not do

- `scmd/data/inputs.load_hard_negatives` is now the one loader, beside the three artifacts
  `resolve_corpus_inputs` already owns.
- `ShardSource.from_host` passes `hard_by_decl=`.
- `_corpus_input_check` records the provenance in the run identity, so *"trained without hard
  negatives"* is a fact the record carries.
- `tests/unit/test_data_hard_negatives.py` pins the wiring, the consequence, and that the absence
  message says what it **costs** rather than only that it happened.

**Absence stays tolerated, and that is a decision.** Exactly one cache exists on this host —
`assemble_v1/hard_negatives.json`, built against corpus_v2 — so corpus_v3 and corpus_v4 have none,
and refusing here would block the builds this repair exists to serve. Making it a refusal is a
pre-registration act and belongs in `[S32]`/`[S33]`.

**A corpus_v4 hard-negative cache is therefore owed**, and it is now on the v4 build path. Without
one, a v4 pilot reproduces this defect with the wiring correct — which is the worse failure, because
it looks fixed. `cmd_assemble --hard-k 64` is the producer; its refusal at `scmd/data/cli.py:1135`
already explains why a smaller `--hard-k` would cap the tier by the cache rather than by the corpus.

---

## 6 · What is still owed on GAP-M2-019 itself

Its ledger is `reports/gaps/S21.json`, which a committed report embeds, so editing it owes an S21
re-emission in the same commit —
`test_the_committed_report_carries_the_gap_ledger_it_was_emitted_from` enforces exactly that. The
diagnosis is therefore recorded in **GAP-M5-013** (`reports/gaps/S17.json`, which no report embeds)
and here, and GAP-M2-019's own headline is corrected at the next S21/S32 emission rather than
half-way.

Three things remain open on it:

1. attest the cache in `test_data_assemble_measure.py` and **fail** rather than default when a
   `measure`-tier test cannot find it;
2. decide whether its sha belongs in `corpus_id` or in the run identity alone — S32 put it in the
   run identity, which is the weaker of the two;
3. re-run the two-host comparison once the laptop is reachable, to confirm the cache is the whole
   difference.

Until (3), the honest statement is: **the interpreter is exonerated, and an unattested host-local
artifact is sufficient to explain a difference of this shape.**

## 7 · Re-derivation

```bash
# the draw mechanism, both interpreters, pool held identical by construction
~/miniconda3/envs/scmd/bin/python     draw_probe.py
~/miniconda3/envs/py312bare/bin/python draw_probe.py     # (probe in the S32 session scratch)

# the realised tier mixture, with and without the cache
python - <<'EOF'
from scmd.data.distractors import curriculum_weights, sample_distractors
# ... 3,000 corpus_v2 targets at progress = 1.0; see §4
EOF

# the cache's effect on the committed golden
python -c "import json;from scmd.data.inputs import load_hard_negatives;print(load_hard_negatives('/data/scmd')[1])"
```
