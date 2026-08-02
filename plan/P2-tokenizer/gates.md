# P2 — gate details

> **`config/gates.toml` `[S4]`, `[S5]` are authoritative.** Values below are snapshots.

## `[S4]` — layout codec, ms32k + ms16k retrained, legacy pinned

| | |
|---|---|
| required tiers | `unit`, `cpu`, `measure` |
| required measurements | `tok.legacy_chars_per_token`, `tok.ms32k_chars_per_token`, `tok.ms16k_chars_per_token`, `tok.roundtrip_frac` |

| key | role |
|---|---|
| `roundtrip_frac` | **1.0, no tolerance.** This is GAP-TOK-001's closure condition. |
| `unk_rate_max` | 0.0 |
| `legacy_chars_per_token` + `legacy_tol` | the **negative** pin: the defective artifact must keep measuring 4.8094, so the defect stays a number rather than a story |
| `ms32k_chars_per_token`, `ms16k_chars_per_token` + `new_tol` | the retrained artifacts |
| `initial_alphabet` | 456 codepoints at ≥ 20 occurrences — also the alphabet the P3 name randomiser must stay inside |
| `parsed_blocks_min` | the corpus floor carried from `[S2]` |
| `lead_invariance_pct_max` | 0.0 — the leading-space effect must be *in* the artifact, not left to a call-site convention |

**`do_not_proceed_if`** — GAP-TOK-001 unresolved (`roundtrip_frac` below 1.0). A model that cannot
emit compilable multi-line Lean cannot be evaluated by verified pass@k **at all**, so P4 and
everything downstream are blocked on an exact round trip.

---

## `[S5]` — alignment, pointer rendering, corpus verification

| | |
|---|---|
| required tiers | `unit`, `cpu`, `lean`, `measure` |
| required measurements | `tok.repl_clean_frac`, `tok.span_alignment_frac`, `tok.render_exact_frac`, `tok.ms16k_over_ly_frac` |

| key | role |
|---|---|
| `repl_clean_frac_min` | 1.0 — the same blocker as S4, caught end to end through a live REPL |
| `span_alignment_frac_min` | 0.995. The residue is **not** a failure: it falls back to token masking and is counted. |
| `render_exact_frac` | 1.0 over the blocks that carry a premise |
| `span_separable_frac_min` | 1.0 — no tactic shares a token with another tactic. This is what §6's masking actually needs; alignment is the sharper, more expensive property. |
| `ms16k_over_ly_frac_max` | 0.02, or `Ly` is re-derived for the pilot |

**`do_not_proceed_if`** — detokenised proofs do not elaborate cleanly.

---

## Notes on reading these two rows

**S5 was re-emitted on node1 (`bde7564`, 2026-08-02) as a four-tier green**, which is what closed
WR-31. The 197/200 figure lives in committed evidence rather than in a session log; that was the
point of the re-emit. Two enabling changes rode with it: `bbfd88f` marked inherited pre-contract
runs historical, and `539a3a3` fixed the emit ordering.

**The `measure` tier attests host + sha256 of every `$data_root` artifact it read** (since WR-30
closed). So *where* an S4/S5 figure came from is checkable rather than host-refused — this phase's
`measure` work is corpus-scale rather than GPU-bound and has run green on both hosts.
