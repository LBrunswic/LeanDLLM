# P6 — caveats · do / don't

Not yet run. Each item is a named failure the design exists to prevent.

---

### 1. `immutable=1` on a live WAL database silently freezes the view

It would show a stale run as a healthy one, **with no error anywhere**. Use `mode=ro` plus
`PRAGMA query_only=1`.

> **Do** make the read-only property testable: a write attempt must **fail**, not be avoided by
> convention.

---

### 2. A mean-downsampled grad-norm chart erases R8

R8's precursor is **spikes**. Downsample to a **min/max band plus mean**, never mean alone. The gate
key is `downsample_preserves_envelope`.

The same argument applies to `loss_by_t`: it is 10 buckets end to end, and small-multiples rather
than an aggregate. See `../P5-train/caveats.md` §7.

---

### 3. A golden blob tells you the output changed, not that it is right

So the primary test **parses numbers back out of the rendered HTML and compares them to a direct SQL
query**. The golden file is the second defence.

> **Don't** let a golden-file test be the only one. It converts every intentional change into a
> re-accept, and after two re-accepts nobody reads the diff.

---

### 4. A timestamp anywhere in the output makes every committed report churn

Byte-identical across two processes, with timestamps confined to **one excluded field**. Otherwise
the audit trail is destroyed by noise, and `scoreboard.py verify` becomes something people learn to
ignore.

---

### 5. A green badge for an INCOMPLETE manifest is the worst possible bug in this module

`INCOMPLETE` means a required capability did not run. Rendering it as green would defeat the entire
honesty scheme that P0 built — the dashboard is the surface most people will actually read.

It is gated (`do_not_proceed_if`) and it should also be **structurally impossible**, not merely
tested: derive the badge from the computed status, never from a boolean the caller passes in.

---

### 6. Two renderers will disagree

This is the reason for static HTML with inline SVG. If the live page and the committed report come
from different code, they are two claims about one run and nothing adjudicates. `freeze()` calls
**the same `render()`** with `live=False`.

---

### 7. A naive `n=k` pass@k is not an estimator, and must not be allowed to look like one

Render it with a **warning badge** and suppress the word "unbiased". P7 enforces the same rule at
the source (`pass_at_k_naive` is separately named and labelled in the store); this is the second
place it must hold, because the dashboard is where a number gets quoted from.

---

### 8. "Skipped because `needs_lean`" is not "passed"

Render them **distinctly**, per module, **with the host they ran on**. A module page that shows 184
green ticks without saying they came from a host with no Lean is the exact failure the tier system
exists to prevent — reintroduced at the presentation layer.

---

### 9. Zero external URLs

Not a privacy preference. A report that fetches a CDN is a report that renders differently in a year,
and the committed artifact stops being evidence.

---

### 10. Empty and degenerate stores are the common case during development

Zero rows, one row, a step gap, an in-progress run, NaN, zero variance — all must render and exit 0.
A dashboard that crashes on the first 30 seconds of a run is a dashboard nobody opens during the
window when it matters most.

---

## Do / don't, condensed

| do | don't |
|---|---|
| One `render()`, `live` as a parameter | Build a second renderer for the committed artifact |
| Parse numbers back out of the HTML and compare to SQL | Rely on a golden blob |
| Min/max band + mean | Mean alone, anywhere |
| `mode=ro` + `query_only=1` | `immutable=1` |
| Derive the badge from computed status | Accept a `green: bool` from a caller |
| Show the host beside every test count | Aggregate across hosts |
| Inline every asset | Reference a CDN |
