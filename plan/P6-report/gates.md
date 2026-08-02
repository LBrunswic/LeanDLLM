# P6 — gate details

> **`config/gates.toml` `[S13]` is authoritative.** Values below are snapshots.

## `[S13]` — dashboard: static generator + read-only server

| | |
|---|---|
| required tiers | `unit`, `cpu` |
| required measurements | `dash.render_ms_3m_rows`, `dash.byte_stable` |

| key | role |
|---|---|
| `byte_stable` | true. Every committed report would churn otherwise, **and the audit trail is destroyed** — `scoreboard.py verify` stops meaning anything if its diffs are always noisy. |
| `render_ms_3m_rows_max` | 5,000 ms |
| `external_urls_max` | 0 — a report that fetches a CDN renders differently in a year and stops being evidence |
| `downsample_preserves_envelope` | true — R8's precursor is spikes, and a mean-downsampled chart erases them |

**`do_not_proceed_if`** — output is not byte-stable for a fixed store; or **a green badge renders for
an INCOMPLETE evidence manifest**.

---

## Why this phase's gates are so few, and so absolute

M6 produces no measurements of its own. It is a *presentation* of other phases' measurements, so its
gates are all about not corrupting them in transit:

| the corruption | the gate |
|---|---|
| the report drifts from the run | `byte_stable` |
| a chart hides the signal a risk depends on | `downsample_preserves_envelope` |
| the artifact stops being self-contained | `external_urls_max` |
| the honesty scheme is defeated at the surface most people read | the INCOMPLETE clause |

Two more properties are exit criteria rather than threshold keys, and are worth the same weight:

- **Numbers parsed back out of the HTML equal a direct SQL query.** A golden blob tells you the
  output changed, not that it is right.
- **The store is opened read-only and a write attempt must fail** — tested as a failure, not
  asserted as a convention.

---

## The one row this phase owns that decides the project

`compare.html` **is** the R4 gate's presentation: three panels (equal params, equal FLOPs, equal
epochs), x-axis in **token-presentations rather than steps**, and a verdict box that reads the
**pre-registered** rule out of the `comparison` table P5 built with `declared_at` set before the runs
finished.

The verdict box must be able to render **`inconclusive`**. It is a first-class verdict, not a
failure to decide, and a UI that offers only pass/fail will quietly convert one into the other.
