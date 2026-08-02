# P0 — gate details

> **`config/gates.toml` `[S0]` and `[S0b]` are authoritative.** Everything below is a reader's
> guide: what each key is *for*, and what a firing means. Values are snapshots.

## How `green` is computed

`tools/scoreboard.py` reads `gates.toml` and never decides for itself:

```
green  ⟺  required_tiers ⊆ executed_tiers
        ∧  zero failures
        ∧  zero XPASS
        ∧  every capability attestation validates
```

Anything else is `INCOMPLETE` or `RED`. **`INCOMPLETE` is not a milder green** — it means a required
capability did not run, and it is rendered distinctly for that reason.

`SCOREBOARD.md`'s `dev` column counts the `DEVIATION` blocks `gates.toml` discloses for the stage —
a plan criterion substituted or moved rather than met as written. A row's green is green *against
the criterion as disclosed there*, so read the block before trusting the row.

---

## `[S0]`

| | |
|---|---|
| required tiers | `unit` |
| required measurements | none |

**`do_not_proceed_if`** — three clauses, each naming its test, and all three are about the harness
failing correctly rather than passing:

1. `scoreboard.py verify` does not reject a hand-edited report
   (`test_verify_rejects_an_edited_status`);
2. a missing required dependency produces a skip instead of a collection error
   (`test_missing_dep_in_a_required_tier_is_reported`);
3. `import scmd` pulls in a non-stdlib package (`test_no_heavy_import_at_package_scope`).

**Meaning of a firing:** stop. There is no partial credit — if the judge can be fooled, no later
stage's evidence is worth reading.

---

## `[S0b]`

| | |
|---|---|
| required tiers | `unit` |
| required measurements | `env.torch_version`, `env.torch_location`, `env.gpu_vram_gb`, `env.data_free_tb` |

| key | role |
|---|---|
| `torch_version` | the exact build §2.2/§5.4 were measured against |
| `torch_owned_by_env` | true — the env must own its torch, not inherit it |
| `torch_from_user_site` | false — the orphaned-tree failure mode, gated directly |
| `gpu_vram_gb_min` | separates the desktop 4090 from the laptop part; this is what makes `gpu24` node1-only |
| `data_free_tb_min` | the run budget |
| `unit_counts_match_across_hosts` | true — otherwise the two hosts are not running the same code |

**`do_not_proceed_if`** — node1 does not resolve torch 2.10.0+cu128 from an environment it owns, or
the unit tier does not produce identical counts on both hosts.

**Meaning of a firing:** stop, and fix the environment rather than the gate. This threshold was
revised once (venv → conda) and the revision **strengthened** it; `gates.toml` records the full
sequence in a comment beside the key. That comment is the template for any future revision — state
what moved, why, and why the new form is not weaker.

---

## Gates this phase *creates* for everyone else

P0's real deliverable is not its own two gate blocks; it is the machinery every other block is
evaluated by.

- **`required_tiers`** is declared, never inferred from what happened to run.
- **`required_measurements`** names the keys a report must carry, so a stage cannot go green while
  quietly not measuring something.
- **`do_not_proceed_if`** is prose with test names in it, and since WR-38 closed, a clause naming no
  live instrument is a **red test** (`test_every_stop_condition_names_a_live_instrument`).
- **`[S*.thresholds]`** carries every number, each citing the whitepaper section it comes from. A
  threshold with no citation and no recorded justification is a threshold someone will quietly move.
- **`*_report_only = true`** marks a measurement that is required to be *taken and reported* but
  does not gate. Use it when the objective is not yet the right one to optimise — not as a way to
  avoid a red row.
