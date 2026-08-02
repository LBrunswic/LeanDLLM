# P6 — grounding

## Whitepaper sections that bind

| § | what it constrains |
|---|---|
| §2.2 | §5.4's measured MFU is drawn as a **reference line** on the live chart — a smoke run below it is an environment problem, and finding that in hour 1 rather than hour 21 is the entire point |
| §9 | the scoreboard view: pass@k × splits × arms, the five ablations as a fixed table, the pass@k estimator labelling |
| §10 | the risks view — R1–R11, plus R12–R14 added in v1.2 |
| §5.4 | the reference values every live chart is read against |

## External references

| key | binds | local |
|---|---|---|
| `chen2021codex` | §9's pass@k estimator — the source of the "unbiased" claim that must be **suppressed** for a naive `n=k` cell | [notes](../../references/notes/chen2021codex.md) · [pdf](../../references/pdf/2107.03374.pdf) |
| `zhong2026parallelism` | the AFP / Kendall's τ diagnostics the panels display; **R5** | [notes](../../references/notes/zhong2026parallelism.md) · [pdf](../../references/pdf/2601.15593.pdf) |
| `arriola2025blockdiffusion` | **R8**'s band on the grad-norm chart | [notes](../../references/notes/arriola2025blockdiffusion.md) · [pdf](../../references/pdf/2503.09573.pdf) |
| `nie2025llada` | **R10** — the `<pad>` early-termination panel | [notes](../../references/notes/nie2025llada.md) · [pdf](../../references/pdf/2502.09992.pdf) |
| `see2017pointergen`, `merity2017pointersentinel` | **R9** — the pointer-fraction panel and its band | [see](../../references/notes/see2017pointergen.md) · [merity](../../references/notes/merity2017pointersentinel.md) |
| `du2026a3`, `xue2025anyorder` | the caveat text `compare.html` must carry: a PASS is a pass against the **weaker** of the two available tests | [du](../../references/notes/du2026a3.md) · [xue](../../references/notes/xue2025anyorder.md) |

## In-repo dependencies

| what | where |
|---|---|
| the metric store contract (read-only) | `scmd/train/metrics.py`, built at S12 |
| `metrics_sample.sqlite` fixture | committed at S12 |
| the computed status the badge derives from | `tools/scoreboard.py` |
| the same `render()` that produces the committed report | `scmd/report/render.py` |

M6's tests need only `METRIC_SCHEMA = 1` and a fixture sqlite, so it is the one phase buildable any
time after P0. Under strict staging it is still built in DAG order — the value of strict order is
that a green phase means its predecessors were green **when it ran**.

## Gap ledger

No gaps open against this phase.

## Re-derivation

```bash
SCMD_TIERS=unit,cpu make test
python -m scmd.report.cli freeze --run <run_id>
python -m scmd.report.cli verify reports/runs/<run_id>
python tools/scoreboard.py emit --module M6 --stage S13
```

**Live viewing** (during S16–S18):

```bash
ssh -N -L 8787:127.0.0.1:8787 node1     # node1 has a public IP; the server is loopback-only
# → http://localhost:8787
```

Watch `tok/s` and `mfu` against §5.4's reference line, `vram_peak_gb` against 11.7 GB, `grad_norm`
past warm-up, `loss_by_t[0]`, and `ptr_frac_pred` against `ptr_frac_gold`.
