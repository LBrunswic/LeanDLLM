# P6 — report · M6 `scmd.report`

> **Objective.** The live dashboard and the committed report are **the same renderer** — byte-stable,
> read-only, with no external URLs, and structurally unable to show a green badge for an INCOMPLETE
> manifest.
>
> **Stage:** S13 · **Depends on:** P5 · **State:** **done** (2026-08-03) — S13 green,
> `9344630aac701f19`, 933.7 ms on 3M rows

---

## Module contract — M6 `scmd.report`

**Read-only by design.** A dashboard that can launch runs can corrupt runs.

**A stdlib static-HTML generator with inline Python-generated SVG**, served by
`ThreadingHTTPServer` on `127.0.0.1:8787`. Live pages carry
`<meta http-equiv="refresh" content="15">` — **that one line is the entire live mechanism.**

### Why static HTML rather than a JS dashboard

The decisive argument is not the missing installs. It is the requirement that **the rendered output
*become* the committed report**. A JS-rendered dashboard has no artifact, so you would build a
second renderer — and the two could disagree. Then "the report" and "the dashboard" are two claims
about one run, and nothing says which is right.

`freeze()` runs **the same `render()`** with `live=False` → `report.html` + `report.md` +
`manifest.json` + `metrics-summary.csv`. `verify` re-renders and diffs.

---

## S13 — the dashboard

**Builds.** `queries.py`, `charts.py`, `render.py`, `freeze.py`, `serve.py`.

### Views

| view | what it must show |
|---|---|
| run registry | runs, GPU lease, **heartbeat age** |
| live training | loss; **`loss_by_t` small-multiples**; grad norm with the **R8 band**; MFU with **§5.4's measured value as a reference line** |
| **`compare.html` — the R4 gate** | three panels for equal-params / equal-FLOPs / equal-epochs; x-axis in **token-presentations, not steps**; a verdict box reading the **pre-registered** rule |
| scoreboard | pass@k × splits × arms, each cell labelled with `n` and `estimator`. A naive `n=k` pass@32 renders **with a warning badge and the word "unbiased" suppressed**. The five §9 ablations as a fixed table, deps-removed at the top, red if it fails. |
| risks | R1–R11 (R12–R14 added in v1.2) |
| modules | per-module test counts **and the host they ran on**, with skipped-because-`needs_lean` rendered **distinctly** from passed |
| env | the attestation record |

### Exit criteria

- Zero-row / single-row / step-gap / in-progress / NaN / zero-variance stores **all render, exit 0**.
- **Numbers parsed back out of the HTML equal a direct SQL query** — a golden blob alone tells you
  it changed, not that it is right. The golden file is the *second* defence, not the first.
- **Byte-identical across two processes**, with timestamps confined to one excluded field, so
  committed reports do not churn.
- **Zero external URLs** in the HTML.
- The store is opened read-only, and a write attempt must **fail**.
- Downsampling **preserves min/max envelopes**.
- **A green badge is impossible for an INCOMPLETE manifest.**
- R8 / R9 / R10 panels populated.
- 3M rows render in < 5 s.

---

## Two design rules that are not obvious

**Downsample to a min/max band plus mean, never mean alone.** R8's precursor is *spikes*, and a
mean-downsampled grad-norm chart erases exactly the signal the risk register depends on.

**`mode=ro` plus `PRAGMA query_only=1` — never `immutable=1`** on a live WAL database. `immutable=1`
would silently freeze the view at the mtime it opened, and the dashboard would show a stale run as a
healthy one with no error anywhere.
