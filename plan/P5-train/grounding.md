# P5 — grounding

## Whitepaper sections that bind

| § | what it constrains |
|---|---|
| §2.1 | the software row — **amended at S12**: split per-figure, because as written it describes no host that exists |
| §2.2 | the MFU definition and table; the reference line the dashboard draws |
| §5.4 | ms/step, epochs/day, peak VRAM — re-measured at P4 (2026-08-03), confirmed here, and re-pinned again on 2026-08-04 for the adopted stack. The 2.39-day headline is now **pilot-40M's** at `Lp = 80` unoptimised; under the adopted stack the pilot is **1.57 days** and main-150M **4.52** |
| §8.1 | the optimiser spec. **Its omission is pinned here**: no weight decay on LayerNorm, bias or embeddings, recorded as a deviation. |
| §9 | the matched comparison — which rests on content-addressed identity being in every checkpoint and run row |
| §10 | **R8** (length-driven instability) — `loss_by_t` and the pre-clip grad norm are its only detectors |

## External references

| key | binds | local |
|---|---|---|
| `chowdhery2022palm` | §2.2's MFU definition — the reason MFU is checked against a hand-written FLOP count | [notes](../../references/notes/chowdhery2022palm.md) · [pdf](../../references/pdf/2204.02311.pdf) |
| `muennighoff2023scaling` | **C2** — the origin of R_D\*, and the reason the AR arm's **best-epoch** checkpoint is reported beside its epoch-100 one (AR saturation is near 4 epochs) | [notes](../../references/notes/muennighoff2023scaling.md) · [pdf](../../references/pdf/2305.16264.pdf) |
| `prabhudesai2025diffusion` | **C2**, §2.3, §7.2 — the 100-epoch repetition tolerance the schedule assumes | [notes](../../references/notes/prabhudesai2025diffusion.md) · [pdf](../../references/pdf/2507.15857.pdf) |
| `hoffmann2022chinchilla` | §2.3's optimal-N arithmetic | [notes](../../references/notes/hoffmann2022chinchilla.md) · [pdf](../../references/pdf/2203.15556.pdf) |
| `arriola2025blockdiffusion` | **R8**'s mechanism | [notes](../../references/notes/arriola2025blockdiffusion.md) · [pdf](../../references/pdf/2503.09573.pdf) |

**Two logged-but-unapplied audit items bear on this phase** (`references/DISCREPANCIES.md`,
"Unsourced risks"): `C_crit` is a **validation-loss crossover** while R4's gate is pass@1; and C2's
repetition tolerance was fitted on **natural language**, not Lean. Neither invalidates the schedule;
both belong in the report that quotes the schedule.

## Gap ledger

No gaps open against this phase yet. Two inherited constraints:

- `steps_per_epoch` / `total_steps` are derived from 182,250 and must be re-derived against the
  shipped `corpus_id` — see `gates.md`.
- Every `Lp`-derived §5.4 figure is PENDING until P4 re-measures.

## Environment facts that bind operationally

- node1: `~/miniconda3/envs/scmd`, python 3.13.14, torch **2.10.0+cu128**. `PYTHONNOUSERSITE=1` is
  mandatory.
- `origin` is a **bare repo on node1** at `/data/git/LeanDLLM.git`, so a 57-hour run records its own
  results with **no network** — laptop sleep and ISP outage cannot stop it.
- Runs are annotated tags `run/<run_id>`.
- `$data_root` layout: `runs/<run_id>/{ckpt,ema,eval,metrics.jsonl,*.log}`, `metrics.sqlite3`,
  `locks/`, `dashboard/`. Budget ~272 GB, allocated 413 GB of 48 TB.
- Ports 8100/8101/8200/8300/8400 and 80/5432-5435/11434 are taken by a root docker stack. The
  dashboard is `127.0.0.1:8787`, loopback only — node1 has a public IP.
- `systemd --user` with `Linger=yes`; `cpu memory pids` delegated, **`cpuset` not**.

## Re-derivation

```bash
python -m scmd.train.run --config configs/smoke.toml --steps 200
ssh node1 'cd ~/LeanDLLM && SCMD_TIERS=all make test'
python tools/scoreboard.py emit --module M5 --stage S12
```

Fixtures this phase must commit: `ckpt_tiny`, `metrics_sample.sqlite` — both consumed by P6 and P7.
