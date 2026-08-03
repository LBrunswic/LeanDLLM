# S11 · M5 (training) — Train loop, EMA, checkpoints

**Status: green** · evidence_id `21ed65b768263c8a` · git `d69dc307cb55` (parent of the commit carrying this report)

Plan item: Train loop, EMA, checkpoints

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 1479 | 0 | 0 | 0 | 16.9 |
| cpu | 193 | 0 | 0 | 0 | 33.9 |
| gpu | 10 | 0 | 1 | 0 | 74.5 |
| gpu24 | 6 | 0 | 0 | 0 | 228.9 |
| **total** | **1688** | **0** | 1 | 0 | |

Required tiers (gates.toml): `['unit', 'cpu', 'gpu', 'gpu24']`

### Attested on `node1`

- tiers executed: `['unit', 'cpu', 'gpu', 'gpu24']` (declared `['unit', 'cpu', 'gpu', 'gpu24']`)
- python 3.13.14 · Linux-7.0.0-28-generic-x86_64-with-glibc2.43
- pytest -q · 357.4s
- gpu: NVIDIA GeForce RTX 4090 · 25.28 GB · 150.6 TFLOPS bf16 4096² · torch 2.10.0+cu128+cu12.8
- cpu: 13 fixture(s) hashed

### Known gaps (xfail-strict)

- `tests/unit/test_model_scmd.py::test_bf16_joint_argmax_agreement_at_the_shipped_tier[main]` → GAP-M3-003

### Not run

Deselected by tier, not skipped. A not-run test is never a pass.

- lean/tier-not-selected: 123
- measure/tier-not-selected: 24

## Measurements

| key | measured | target | tol | source | verdict |
|---|---|---|---|---|---|
| `train.accum_rel_l2` | 9.225784936006676e-08 | 1e-05 | <= | relative L2 between the accumulated gradient and the same batch taken whole, at masked counts 10 against 90 [node1], fp32, over 30 parameters. UNEQUAL by design and named that way in `[S11]`'s `do_not_proceed_if`: `loss / accum_steps` is a mean of means, exact when the denominators match and off by O(1) when they do not, so an equal-count fixture is worse than no fixture — it is green. The broken implementation measures 2.59e-01 here and 1.13e-08 at 50/50 | pass |
| `train.ema_rel_err` | 2.115110445650893e-15 | 1e-06 | <= | worst relative error of the EMA shadow against `d^n·t0 + (1-d^n)·t` in float64, at n in [50, 2000] with decay 0.9999 [node1]: {'50': '3.675e-16', '2000': '2.115e-15'}. Both n are reported because the regimes differ: an fp32 shadow's rounding decays only by `d` and plateaus near eps/(1-d), so its error GROWS with n — 3.1e-06 at 50 and 6.5e-05 at 20,000, crossing this bar around step 30 of a 284,800-step run. `ema.SHADOW_DTYPE` is float64 for that reason, at 16 -> 20 B/param on every checkpoint | pass |
| `train.resume_bitwise` | True | True | == | 40 steps straight against 20 + checkpoint + A NEW INTERPRETER + 20, on cpu [node1]: 0 of 287 tensors differ under `torch.equal`, and every meta field agrees (step, lr, ema_n_updates, data_position, rng_torch_cpu, rng_python, rng_torch_cuda, opt_scalars). Three subprocesses rather than three objects, because half the state that breaks a resume lives in interpreter-global RNG and an object re-instantiated in the same process inherits it. `torch.equal` and never `allclose`: a resume that is merely CLOSE diverges over the remaining 300,000 steps. First differing, if any: [] | pass |

## Open gaps

- **GAP-M5-001** (medium) blocks [] — `[S11.thresholds].steps_per_epoch = 2848` and `total_steps = 284800` describe a corpus that no longer ships. Both were derived in §8.1 from 182,250 examples/epoch, which is §3.2's v1 SOURCE-REGEX parse count; `corpus_v2` (`corpus_id 9831f3a0501bc66a`, `shard.n_examples` in `reports/S8b-M2-dataset.json`) is 192,836. Under the same rule the keys become ceil(192,836 / 64) = 3,014 and 3,014 x 100 = 301,400 — 5.83% more steps, and therefore 5.83% more wall-clock than every §5.4 headline derived from the old pair. `plan/P5-train/gates.md` anticipated exactly this and pre-registered the procedure: re-derive against the shipped `corpus_id` in the commit that runs this stage, as a disclosed supersession, not silently.
- **GAP-M5-002** (low) blocks [] — `[S11].ema_rel_err_max = 1e-6` is UNREACHABLE with the fp32 EMA shadow the checkpoint sizing in `plan/P5-train/objective.md` assumes. `s <- d·s + (1-d)·p` rounds twice per step and the error it injects decays only by `d`, so it accumulates to a steady state near `eps/(1-d)` — 1,000 ulp at `d = 0.999`. Measured on hyperlolipop over 1,000 values in [1, 2) converging to [3, 4) **[m]**: fp32 is 9.3e-08 at n=1, 6.6e-07 at n=10, 3.1e-06 at n=50, 3.9e-05 at n=2,000 and 6.5e-05 at n=20,000, so it crosses the pre-registered bound between step 10 and step 50 of a 284,800-step run and plateaus 65x above it. fp64 is 2.0e-16 / 4.8e-15 / 5.4e-14 over the same horizons.
- **GAP-M5-004** (low) blocks ['S11'] — `[S11].required_tiers` includes `gpu24` and the tier has not run. S11 was built on hyperlolipop (RTX 4090 Laptop, 16 GB, torch 2.13.0+cu130) and `conftest.py`'s probe refuses `gpu24` from a card under 23.5 GB, deliberately. The `gpu` arm DID run there — bitwise resume across a real process boundary on CUDA with `use_deterministic_algorithms(True)`, and the bf16 accumulation gate at `accum_rel_l2_max_bf16` with the cosine assertion beside it — so what is unmeasured is specifically the claim at the 47.0M-parameter model that will run for 21.5 hours, not the claim itself.

## Gaps closed at this stage

- **GAP-M5-003** (medium) — `[S11].required_measurements` names `train.resume_bitwise`, `train.accum_rel_l2` and `train.ema_rel_err`, and nothing emitted them: `scmd/train/` had no `cli.py`, so S11 could be suite-green and still not emittable as a stage. CLOSED — `scmd/train/cli.py` carries `s11-gate`, and all three rows PASS: accum 9.226e-08 against 1e-5, EMA 2.115e-15 against 1e-6, resume bitwise True with 0 tensors differing over 40 steps against 20 + checkpoint + a new interpreter + 20 [m] hyperlolipop.
  - closed by: —

## Do not proceed if

> Resume is not bitwise (`resume_bitwise`; or a GPU degradation is not recorded as a named gap with
> the offending kernel identified) — a resumed 100-epoch run that silently diverges invalidates every
> number produced after the first crash; or the grad-accumulation test with UNEQUAL masked-token
> counts fails (`accum_rel_l2_max_fp32`), since a `loss / accum_steps` implementation passes the
> equal-count version and silently reweights the corpus under `1/t` weighting.

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.
