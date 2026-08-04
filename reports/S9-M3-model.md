# S9 · M3 (model) — Architecture: padding masks, masked-mean pooling, pointer head, AR arm

**Status: RED** · evidence_id `b14d2d537e3fab72` · git `d788b62a869c` (parent of the commit carrying this report)

> Tree was dirty at generation time. Expected for a stage report: the code this report describes is staged, not yet committed. A *training* run refuses a dirty tree instead, since its numbers would be attributable to no commit.

Plan item: Architecture: padding masks, masked-mean pooling, pointer head, AR arm

## Why not green

- measurement model.main_bf16_argmax_agree failed: 0.99546875 vs 1.0 (tol >=)

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 1754 | 0 | 0 | 0 | 41.8 |
| cpu | 200 | 0 | 0 | 0 | 37.3 |
| gpu | 10 | 0 | 1 | 0 | 74.8 |
| gpu24 | 6 | 0 | 0 | 0 | 175.0 |
| **total** | **1970** | **0** | 1 | 0 | |

Required tiers (gates.toml): `['unit', 'cpu', 'gpu', 'gpu24']`

### Attested on `node1`

- tiers executed: `['unit', 'cpu', 'gpu', 'gpu24']` (declared `['unit', 'cpu', 'gpu', 'gpu24']`)
- python 3.13.14 · Linux-7.0.0-28-generic-x86_64-with-glibc2.43
- pytest -q · 332.4s
- gpu: NVIDIA GeForce RTX 4090 · 25.28 GB · 150.7 TFLOPS bf16 4096² · torch 2.10.0+cu128+cu12.8
- cpu: 14 fixture(s) hashed

### Known gaps (xfail-strict)

- `tests/unit/test_model_scmd.py::test_bf16_joint_argmax_agreement_at_the_shipped_tier[main]` → GAP-M3-003

### Not run

Deselected by tier, not skipped. A not-run test is never a pass.

- lean/tier-not-selected: 127
- measure/tier-not-selected: 25

## Measurements

| key | measured | target | tol | source | verdict |
|---|---|---|---|---|---|
| `model.perm_rel_err_fp64` | 2.4783951603235704e-14 | 1e-12 | < | §5.1 over 200 seeded slot permutations at K=64 x seeds [0, 1, 2] (WORST case, never the first: the figure straddles its bound, and one seed would let whoever runs it choose the answer — per seed {0: 0.0, 1: 0.0, 2: 0.0}), tier pilot, fp64 on cuda [node1]. Max |Δ| over max |ref|, the pointer half compared against the reference GATHERED through the same permutation — a model that ignored BASE would pass a naive equality check and fail this one, and the identity permutation rides in every chunk so the reference goes through the same kernel. Split by half: vocab 4.313e-15 (scale 1.841), pointer 2.949e-14 (scale 1.835) — essentially ALL of it is in the pointer half. That is fix 6 becoming visible rather than a regression: the pointer half's OWN relative error is a 512-term dot product with ~22x cancellation and was always this size, but the skeleton's 4.4e-7 divided it by the vocab scale while the pointer logits maxed near 0.06. The R9 solve makes them competitive (max ~1.5), so the same global metric now sees them | pass |
| `model.perm_rel_err_fp32` | 8.546772243476562e-06 | 1e-05 | < | §5.1 over 200 seeded slot permutations at K=64 x seeds [0, 1, 2] (WORST case, never the first: the figure straddles its bound, and one seed would let whoever runs it choose the answer — per seed {0: 7.847809e-06, 1: 7.691276e-06, 2: 8.546772e-06}), tier pilot, fp32 on cuda [node1]. Max |Δ| over max |ref|, the pointer half compared against the reference GATHERED through the same permutation — a model that ignored BASE would pass a naive equality check and fail this one, and the identity permutation rides in every chunk so the reference goes through the same kernel. Split by half: vocab 1.686e-06 (scale 1.841), pointer 9.906e-06 (scale 1.835) — essentially ALL of it is in the pointer half. That is fix 6 becoming visible rather than a regression: the pointer half's OWN relative error is a 512-term dot product with ~22x cancellation and was always this size, but the skeleton's 4.4e-7 divided it by the vocab scale while the pointer logits maxed near 0.06. The R9 solve makes them competitive (max ~1.5), so the same global metric now sees them | pass |
| `model.bf16_argmax_agree` | 1.0 | 1.0 | >= | joint-argmax agreement over 200 permutations x seeds [0, 1, 2] under AUTOCAST bf16 (fp32 master weights — what §5.4's benchmark and P5's training actually run; a full parameter cast is a different model) on cuda [node1], tier pilot. Relative error 5.462e-02, three to four orders above what fp32 gives, which is why the property is restated as argmax stability rather than dropped. This is the form §9's shuffled-BASE ablation needs: sampling reads an argmax, not a logit. 0 disagreeing positions; agreement modulo exact ties 1.000000; worst top1-top2 gap at a disagreeing position 0.00000 against an absolute logit deviation of 0.1016 — every disagreement is inside the bf16 noise floor at an UNTRAINED init, where the logits are near-uniform by construction. Reported, never substituted: the pre-registered row is the strict one | pass |
| `model.bf16_argmax_agree_modulo_ties` | 1.0 | 1.0 | report-only | the same comparison counting a disagreement as agreement when the permuted run's choice is ALSO a maximiser of the reference logits — i.e. the two runs picked different members of a tie, which `argmax` resolves by index and permuting slots reorders. A DIAGNOSTIC of why the strict row reads what it reads, chosen after seeing the result and therefore report-only | pass |
| `model.main_perm_rel_err_fp64` | 2.288099802931055e-14 | 1e-12 | < | §5.1 over 200 seeded slot permutations at K=64 x seeds [0, 1, 2] (WORST case, never the first: the figure straddles its bound, and one seed would let whoever runs it choose the answer — per seed {0: 0.0, 1: 0.0, 2: 0.0}), tier main, fp64 on cuda [node1]. Max |Δ| over max |ref|, the pointer half compared against the reference GATHERED through the same permutation — a model that ignored BASE would pass a naive equality check and fail this one, and the identity permutation rides in every chunk so the reference goes through the same kernel. Split by half: vocab 4.914e-15 (scale 2.357), pointer 2.288e-14 (scale 3.600) — essentially ALL of it is in the pointer half. That is fix 6 becoming visible rather than a regression: the pointer half's OWN relative error is a 512-term dot product with ~22x cancellation and was always this size, but the skeleton's 4.4e-7 divided it by the vocab scale while the pointer logits maxed near 0.06. The R9 solve makes them competitive (max ~1.5), so the same global metric now sees them | pass |
| `model.main_perm_rel_err_fp32` | 9.507264312863645e-06 | 1e-05 | < | §5.1 over 200 seeded slot permutations at K=64 x seeds [0, 1, 2] (WORST case, never the first: the figure straddles its bound, and one seed would let whoever runs it choose the answer — per seed {0: 8.53504e-06, 1: 9.502853e-06, 2: 9.507264e-06}), tier main, fp32 on cuda [node1]. Max |Δ| over max |ref|, the pointer half compared against the reference GATHERED through the same permutation — a model that ignored BASE would pass a naive equality check and fail this one, and the identity permutation rides in every chunk so the reference goes through the same kernel. Split by half: vocab 2.074e-06 (scale 2.350), pointer 9.507e-06 (scale 4.063) — essentially ALL of it is in the pointer half. That is fix 6 becoming visible rather than a regression: the pointer half's OWN relative error is a 512-term dot product with ~22x cancellation and was always this size, but the skeleton's 4.4e-7 divided it by the vocab scale while the pointer logits maxed near 0.06. The R9 solve makes them competitive (max ~1.5), so the same global metric now sees them | pass |
| `model.main_bf16_argmax_agree` | 0.99546875 | 1.0 | >= | joint-argmax agreement over 200 permutations x seeds [0, 1, 2] under AUTOCAST bf16 (fp32 master weights — what §5.4's benchmark and P5's training actually run; a full parameter cast is a different model) on cuda [node1], tier main. Relative error 4.329e-02, three to four orders above what fp32 gives, which is why the property is restated as argmax stability rather than dropped. This is the form §9's shuffled-BASE ablation needs: sampling reads an argmax, not a logit. 598 disagreeing positions; agreement modulo exact ties 0.996810; worst top1-top2 gap at a disagreeing position 0.03125 against an absolute logit deviation of 0.1562 — every disagreement is inside the bf16 noise floor at an UNTRAINED init, where the logits are near-uniform by construction. Reported, never substituted: the pre-registered row is the strict one | fail |
| `model.main_bf16_argmax_agree_modulo_ties` | 0.9968098958333333 | 1.0 | report-only | the same comparison counting a disagreement as agreement when the permuted run's choice is ALSO a maximiser of the reference logits — i.e. the two runs picked different members of a tie, which `argmax` resolves by index and permuting slots reorders. A DIAGNOSTIC of why the strict row reads what it reads, chosen after seeing the result and therefore report-only | pass |
| `model.pilot_params_m` | 47.215617 | 47.0 | +/-1.5 | 47,215,617 parameters, tied embedding counted once, against the skeleton's 46.95 M. The delta is +265,617: fix 4's `ptr_in` d² = 262,144 (pre-registered — '`ptr_in` adds d²; the delta must be explained in the report'), the encoder's final LayerNorm 2d = 1,024 (a DISCLOSED seventh deviation: without it the pooled pointer key's scale is a function of n_enc, so R9's init band would be a property of encoder depth), and R9's scalar `balance` = 1. Formula-checked against `ScmdConfig.expected_params()` [node1] | pass |
| `model.pilot_params_breakdown` | {"encoder": 21047296, "pos_dec": 196608, "dec": 25184256, "nf": 1024, "ptr": 786433, "total": 47215617} | — | report-only | parameters by top-level submodule — [S9]'s exit criterion asks for the counts 'with a per-submodule breakdown', because a headline moving by 0.6 M means nothing and 0.6 M moving IN `ptr` is fix 4 landing where it was predicted to | pass |
| `model.main_params_m` | 145.353217 | 144.8 | +/-1.5 | 145,353,217 parameters, tied embedding counted once, against the skeleton's 144.76 M. The delta is +593,217: fix 4's `ptr_in` d² = 589,824 (pre-registered — '`ptr_in` adds d²; the delta must be explained in the report'), the encoder's final LayerNorm 2d = 1,536 (a DISCLOSED seventh deviation: without it the pooled pointer key's scale is a function of n_enc, so R9's init band would be a property of encoder depth), and R9's scalar `balance` = 1. Formula-checked against `ScmdConfig.expected_params()` [node1] | pass |
| `model.main_params_breakdown` | {"encoder": 67752960, "pos_dec": 294912, "dec": 75534336, "nf": 1536, "ptr": 1769473, "total": 145353217} | — | report-only | parameters by top-level submodule — [S9]'s exit criterion asks for the counts 'with a per-submodule breakdown', because a headline moving by 0.6 M means nothing and 0.6 M moving IN `ptr` is fix 4 landing where it was predicted to | pass |
| `model.r9_init_ptr_mass` | 0.003535047871991992 | 0.0038910505836575876 | x[0.5, 2.0] | mean softmax mass on the K pointer logits at init, over 32 fresh examples / 12288 positions at the pilot tier on cuda [node1] — ratio 0.9085 to the exchangeable point K/(V+K) = 0.003891. Solved for at construction by `heads.r9_calibrate`: a scale on `ptr_q` and the scalar `balance`, because a scale ALONE moves the mass the wrong way whenever the bilinear form's rank-1 common term is negative | pass |
| `model.r9_init_ptr_argmax` | 0.07364908854166667 | 0.0038910505836575876 | [0.0002, 0.3] | fraction of the same 12288 positions whose argmax is a pointer. R9's two named failures are ~0 and ~100% and both are outside the band. Per-example median 0.0000, max 0.9219 — the rate is an EXAMPLE-level property at init, which is why the calibration batch holds several examples and why the pooled figure is the one reported | pass |
| `model.pilot_step_ms` | 226.05043119983748 | 225.533 | +25% | forward + backward + fused AdamW at batch 32, 141.6 ex/s, 63.4 epochs/day over corpus_v2's 192,836 examples [node1]. Pin re-taken at Lp = 80 (5248 encoder positions) — the DEVIATION block in `[S9.thresholds]`, against the skeleton's 135.7 ms at Lp = 32 (2,176). Pre-registered by plan/P4-model/gates.md as stale by construction, so it was re-pinned whichever side the new measurement fell on. | pass |
| `model.pilot_peak_vram_gb` | 20.28880128 | 22.318 | <= | `torch.cuda.max_memory_allocated` over the timed steps at batch 32 [node1]. Pin re-taken at Lp = 80 (5248 encoder positions) — the DEVIATION block in `[S9.thresholds]`, against the skeleton's 135.7 ms at Lp = 32 (2,176). Pre-registered by plan/P4-model/gates.md as stale by construction, so it was re-pinned whichever side the new measurement fell on. | pass |
| `model.main_step_ms` | 161.7959046998294 | 161.995 | +25% | forward + backward + fused AdamW at batch 8, 49.4 ex/s, 22.2 epochs/day over corpus_v2's 192,836 examples [node1]. Pin re-taken at Lp = 80 (5248 encoder positions) — the DEVIATION block in `[S9.thresholds]`, against the skeleton's 181.1 ms at Lp = 32 (2,176). Pre-registered by plan/P4-model/gates.md as stale by construction, so it was re-pinned whichever side the new measurement fell on. | pass |
| `model.main_peak_vram_gb` | 12.620368384 | 13.87 | <= | `torch.cuda.max_memory_allocated` over the timed steps at batch 8 [node1]. Pin re-taken at Lp = 80 (5248 encoder positions) — the DEVIATION block in `[S9.thresholds]`, against the skeleton's 181.1 ms at Lp = 32 (2,176). Pre-registered by plan/P4-model/gates.md as stale by construction, so it was re-pinned whichever side the new measurement fell on. | pass |
| `model.pad_slot_rel_err` | 4.675977794041233e-06 | 0.0 | report-only | GAP-M3-001 as a number: worst relative deviation between K_eff real slots padded to K_MAX and the same K_eff slots alone, over K_eff in [8, 16, 32] [node1]. Not gated by [S9.thresholds] and reported because it is the gap's own statement — K ~ U{8, 16, 32, 64} is unsound at anything above float noise | pass |
| `model.k_axis_params` | 0 | 0 | == | fix 5, reflectively over named_parameters() and named_buffers() at both tiers: none. A K-indexed parameter trains fine at K=64 and silently breaks padding invariance at K=8, and it is invisible in a forward pass | pass |
| `model.ar_arm_params_match` | True | True | == | §9's matched baseline: `ScmdConfig.causal` reaches a mask and never a shape, so the diffusion and AR arms have identical parameter counts. `xue2025anyorder` is why this is checked rather than asserted — the AR/MDM comparison is architecturally confounded unless the arms match | pass |

## Open gaps

- **GAP-M3-002** (medium) blocks ['S9'] — `perm_rel_err_fp32_max = 1e-5` no longer has the ~20x margin it was pre-registered with, and how close it sits depends on the CARD. On this laptop's RTX 4090 Laptop the worst over 200 permutations x seeds {0,1,2} is 1.081e-5 at the pilot tier — outside. On node1's desktop 4090 the same code measures 8.547e-6 pilot and 9.507e-6 main — inside, and that is the host the gate is taken on. The split says where the error is: vocab half 2.0e-6, pointer half 1.08e-5. fp64 is 2.5e-14 on both hosts, so §5.1's structural claim is intact and this is arithmetic conditioning, not a coupling between slots.
- **GAP-M3-003** (medium) blocks ['S9'] — `bf16_argmax_agree_min = 1.0` holds at the pilot tier and FAILS at the main tier on BOTH hosts: 0.994401 on the laptop, 0.995469 on node1, over 200 permutations x seeds {0,1,2}. Every disagreement is inside the bf16 noise floor at an UNTRAINED init — the worst top1-top2 gap at a disagreeing position is 0.03125 against an absolute logit deviation of 0.156, and agreement counting exact ties as agreement is 0.99681. S9 is RED on this row.

## Gaps closed at this stage

- **GAP-M3-001** (high) — The inherited M3 skeleton pooled premises with `xp.mean(1)` over all `K_MAX` slots including `<pad>`, and passed `kpm=None` at every one of its four attention call sites. At K=8 that is 56 of 64 pointer keys made of the padding embedding, competing for probability mass against 8 real premises — so `K ~ U{8, 16, 32, 64}` was not a curriculum over BASE sizes but a curriculum over how much padding to ignore.
  - closed by: —
- **GAP-M3-004** (low) — The four throughput/VRAM rows were UNMEASURED at the laptop: the `gpu24` tier refuses a card under 23.5 GB. Taken on node1 2026-08-03 and re-pinned as the DEVIATION `plan/P4-model/gates.md` pre-registers: pilot 341.916 ms/step and 21.946 GB at batch 32, main 221.936 ms/step and 13.509 GB at batch 8, all at Lp = 80 against pins taken at Lp = 32.
  - closed by: —

## Do not proceed if

> Permutation invariance fails (`perm_rel_err_fp64_max`, `perm_rel_err_fp32_max`) — §5.1 is the
> architecture's central structural claim, and a failure means the implementation is not what the
> paper describes; or GAP-M3-001 is unresolved, since K ~ U{8,16,32,64} is unsound without a
> cross-attention key-padding mask.

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.
