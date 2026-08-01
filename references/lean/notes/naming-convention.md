# naming-convention — mathlib's scheme, as rates rather than as a style guide

**Consumer:** **GAP-M2-003** — near-miss names were 82.9% suffixed against mathlib's 7.44%, an 11×
gap that is a free classifier for the fake slot. The gap is **superseded at S7b** (2026-08-01): the
near-miss tier is withdrawn and every slot name is randomised, so nothing derives a name from an
original any more. These rates now bind the **randomised-name generator** — a generated name's
suffix distribution must match the cited-premise population below, or the suffix becomes the tell
with the opposite sign. Also `scmd/data/nearmiss.py`'s `DISAMBIGUATORS`.

## Why rates and not the contributor guide

A model does not read the style guide. It reads 64 slot strings and looks for the one shaped
differently, so "does this name look real?" is a distributional question. The guide says what a name
*should* be; this note says what mathlib's names *are*.

Re-derive with `python tools/measure/naming_rates.py` — no Lean toolchain, reads S3's `deps.jsonl`
and the `env_names_v1.tsv` name table. Every figure below is from that script at
`mathlib fabf563a`.

## The two populations are not the same, and the difference is the finding

| | **cited** (n = 110,181) | **declared** (n = 379,233) |
|---|---|---|
| suffixed (`'`, `''`, `₂`, `_aux`, `_left`, `_right`) | **0.0735** | 0.0550 |
| last component starts uppercase | 0.0339 | 0.0284 |
| mean underscores in last component | **1.888** | 1.378 |
| `_of_` | **0.1248** | 0.0718 |
| `_iff` | **0.1044** | 0.0584 |
| `_eq_` | 0.0958 | 0.0523 |
| `_le_` | 0.0380 | 0.0205 |
| `_mul_` | 0.0276 | 0.0153 |

**cited** is every distinct name appearing in some proof's resolved `deps` — the population a `BASE`
slot is actually drawn from. **declared** is every public `Mathlib.`-defined name in the
environment.

The names proofs *cite* are systematically longer, more connective-rich and more suffixed than the
names mathlib *declares*: 1.888 underscores against 1.378, `_of_` at 12.5% against 7.2%, suffixes at
7.35% against 5.50%. That is not noise — it is 110,181 against 379,233 names, and every rate moves
the same way. Frequently-cited lemmas are the ones with enough siblings to need a discriminating
name.

**Consequence for GAP-M2-003:** the comparison population for a generated name is **cited**, not
declared. Measuring the near-miss bank against the declared 5.50% would set the target 1.85 pp too
low and make a compliant tier look non-compliant. The number to beat is **7.35%** (this script,
distinct cited names) — consistent with the 7.44% already recorded, which counts per target row
rather than per distinct name.

## Namespace depth

Dots in the full name:

| depth | cited | declared |
|---|---|---|
| 0 (root) | 16,715 (15.2%) | 32,432 (8.6%) |
| 1 | 67,653 (61.4%) | 187,778 (49.5%) |
| 2 | 20,284 (18.4%) | 100,270 (26.4%) |
| 3+ | 5,529 (5.0%) | 58,433 (15.4%) |

Cited names are **shallower**. 76.6% sit at depth 0 or 1 against declared's 58.1%. A generated name
that inherits its original's namespace inherits a plausible depth for free, which is one thing the
current scheme gets right and a from-scratch generator would have to reproduce.

## The scheme itself

The convention is descriptive: a name reads as the statement. `add_comm` is `a + b = b + a`;
`le_of_lt` is `a < b → a ≤ b`, conclusion first and hypothesis after `_of_`; `mul_le_mul_left` names
the operation, the relation, and which side. Head symbols are spelled out (`add`, `mul`, `le`, `lt`,
`sub`, `div`, `ne`), `_iff` marks an `↔`, and `'` marks "the other version of this" — a variant with
different binders or hypotheses.

That last one is exactly why `DISAMBIGUATORS` reaches for a prime, and exactly why doing so at 82.9%
is a leak: the prime is mathlib's own idiom for a *near variant*, so a slot ending in `'` is
plausible in isolation and a tier where five slots in six end in one is not.

## What the fix needs, and what is still missing

The 7.35% target and the connective rates give a generator something to hit, but a rate is a
constraint and not a construction. **What is not measured here:** whether a name built from the
mutation's own semantics — `lt` where the original had `le`, `_of_` reordered — lands in mathlib's
name space at all, and how often such a name collides with a real constant. Both are cheap against
the environment's name table. Logged in `OPEN.md`.
