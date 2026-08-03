# P4 — grounding

## Whitepaper sections that bind

| § | what it constrains |
|---|---|
| §5.1 | permutation invariance — the architecture's central structural claim; `pos_enc` shared, no K-indexed parameter |
| §5.2 | **the `Lp` decision**, taken here |
| §5.3 | the pointer head; "the only route to the right slot is through the type". **Amended at S9**: the pointer-input embedding is pinned (§5.3 never states it), and "exact" becomes exact-in-fp32 / argmax-stable-in-bf16. |
| §5.4 | throughput, VRAM, epochs/day — **re-measured here 2026-08-03**; §5.4 now carries an `Lp = 80` table beside the `Lp = 32` one |
| §6 | the `1/t` forward process, tactic-granular masking, SUBS re-verification, carry-over unmasking |
| §8.1 | the optimiser spec, and its omission of the no-weight-decay rule (pinned at P5) |
| §9 | the matched AR arm: same premise encoder, same parameter count |
| §10 | **R5, R6, R8, R9, R10, R11** all land on this module |

## External references

| key | binds | local |
|---|---|---|
| `sahoo2024mdlm` | §6's forward process and the `1/t` NELBO — the closed form S10 checks against | [notes](../../references/notes/sahoo2024mdlm.md) · [pdf](../../references/pdf/2406.07524.pdf) |
| `ye2025beyond` | **C1** — MGDM, the any-order result the whole thesis rests on | [notes](../../references/notes/ye2025beyond.md) · [pdf](../../references/pdf/2410.14157.pdf) |
| `zaheer2017deepsets` | §5.1's invariance | [notes](../../references/notes/zaheer2017deepsets.md) · [pdf](../../references/pdf/1703.06114.pdf) |
| `lee2019settransformer` | §5.1's mechanism and its cost | [notes](../../references/notes/lee2019settransformer.md) · [pdf](../../references/pdf/1810.00825.pdf) |
| `vinyals2015pointer` | §5.3's pointer head | [notes](../../references/notes/vinyals2015pointer.md) · [pdf](../../references/pdf/1506.03134.pdf) |
| `sun2023difusco` | §5.3's subset-selection precedent | [notes](../../references/notes/sun2023difusco.md) · [pdf](../../references/pdf/2302.08224.pdf) |
| `see2017pointergen`, `merity2017pointersentinel` | **R9** — the `p_gen` soft switch and the sentinel gate | [see](../../references/notes/see2017pointergen.md) · [merity](../../references/notes/merity2017pointersentinel.md) |
| `nie2025llada` | §6 sampling; **R10** | [notes](../../references/notes/nie2025llada.md) · [pdf](../../references/pdf/2502.09992.pdf) |
| `wu2025fastdllm` | §6 parallel decoding | [notes](../../references/notes/wu2025fastdllm.md) · [pdf](../../references/pdf/2505.22618.pdf) |
| `arriola2025blockdiffusion` | §6 length; **R6/R8** | [notes](../../references/notes/arriola2025blockdiffusion.md) · [pdf](../../references/pdf/2503.09573.pdf) |
| `kim2025flexmdm` | **R6** — variable length by insertion | [notes](../../references/notes/kim2025flexmdm.md) · [pdf](../../references/pdf/2509.01025.pdf) |
| `wang2025remdm` | §6's remasking sampler; **C3** | [notes](../../references/notes/wang2025remdm.md) · [pdf](../../references/pdf/2503.00307.pdf) |
| `zhang2026reflective` | **C3** — the local-edit mechanism | [notes](../../references/notes/zhang2026reflective.md) · [pdf](../../references/pdf/2606.16700.pdf) |
| `yu2026revise` | §6 repair — **bounds C3** via *preservation bias*, measured at S10 | [notes](../../references/notes/yu2026revise.md) · [pdf](../../references/pdf/2606.01026.pdf) |
| `first2023baldur` | §6 repair — **bounds C3** | [notes](../../references/notes/first2023baldur.md) · [pdf](../../references/pdf/2303.04910.pdf) |
| `xue2025anyorder` | **R4** — the AR/MDM comparison is architecturally confounded; this is why the arms differ in one flag | [notes](../../references/notes/xue2025anyorder.md) · [pdf](../../references/pdf/2506.19935.pdf) |
| `leang2026pythagoras` | §6's masking granularity; the source of `tactic_atomic_frac` | [notes](../../references/notes/leang2026pythagoras.md) · [pdf](../../references/pdf/2606.12594.pdf) |
| `chowdhery2022palm` | §2.2's MFU definition, checked at P5 against a hand-written FLOP count | [notes](../../references/notes/chowdhery2022palm.md) · [pdf](../../references/pdf/2204.02311.pdf) |

**R9 has been searched twice and still has no precedent.** Every published copy/pointer mechanism is
autoregressive, one pointer per step. The *gate* has precedent (`see2017pointergen`,
`merity2017pointersentinel`); **parallel pointer emission under a `1/t` masked objective does not.**
Recorded in `references/SOLUTIONS.md`'s third table so the search is not repeated.

## Gap ledger

| gap | state | note |
|---|---|---|
| **GAP-M3-001** | open, closed by S9 | recorded in `reports/S0-M0-harness.md`. Pooling over `<pad>` + `kpm=None` at every call site. |
| **GAP-M2-007** | open | `Lp` measured against the verified rendering; **the decision is taken here** |

Contingent: if P3's substrate fork lands on minted private globals, the premise surface changes and
`Lp` is measured against a minted prelude. **Do not freeze `Lp` before the substrate is decided.**

## Re-derivation

```bash
SCMD_TIERS=unit,cpu,gpu make test                        # laptop
ssh node1 'cd ~/LeanDLLM && SCMD_TIERS=all make test'    # gpu24 lives here only
python -m scmd.model.cli invariance --tier pilot --dtype fp64,fp32,bf16
python tools/scoreboard.py emit --module M3 --stage S9
```

## Reuse provenance

`/home/maxbrain/LeanAI/research/scmd/model.py` — the M3 skeleton. It carries GAP-M3-001 and the
46.95M / 144.76M counts to assert against. **It is a source of defects to fix, not a source of
truth**; the six fixes are enumerated in `objective.md`.
