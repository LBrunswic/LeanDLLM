# P14 — gates

**This phase declares no `required_measurement` and no threshold. A sweep ranks and cannot gate.**

That sentence is the deliverable of this document, and it is a mechanism rather than a promise:

- Every arm runs at the `micro` tier. `config/hosts/node1.toml:51` lists
  `["tiny", "pilot40m", "ar40m", "main150m", "stretch372m"]` — **`micro` is not there**, and
  `hyperlolipop` is the only host that allows it. The `gpu24` tier refuses a card under 23.5 GB, so
  no figure produced here can satisfy a gated row even if someone tried to wire one.
- `tools/sweep.py` stamps `not_a_measurement` into every artifact it writes, and
  `configs/micro.toml` ships `gpu_name = ""` so no MFU denominator here describes a real card.
- `grep -rn "micro\|sweep" config/gates.toml` returns nothing, and an empty
  `git diff config/gates.toml` across this phase is one of its own acceptance checks.

**What a result from this phase may do.** It may inform a value in `configs/`, it may shortlist a
candidate for a pilot-tier confirmation, and it may be cited in a report as report-only. It may not
move a bound, and it may not be quoted as an `[m]` figure.

**What would change that, and the commit that does it must say so.** If TO-PLAN §4's idle-time
programme eventually needs `micro` on node1, enabling it is a deliberate commit that restates the
`gpu24` / empty-`gpu_name` argument — because that one line is what makes this whole phase
structurally ungateable, and removing it silently would convert every artifact here into something
that looks quotable.

---

## The one bar this phase does apply, and it is internal

Not a `gates.toml` row — a rule in `objective.md` §"The selection rule", clause 2:

> A Δ smaller than the measured seed-noise floor is not a ranking. It is reported as "unresolved at
> this budget", and the batch either grows seeds or is abandoned.

The floor is measured first, by three identical-config arms at seeds 0/1/2, and every later batch's
ranking table quotes it. It exists because the `warmup` batch already produced a spread (0.0169)
inside its own reported `se_unpaired` (0.0210) and was written down as a ranking anyway.

## Entry criteria

1. **GAP-RUNS-019 is repaired** — `optim.schedule_total_steps` reaches `LrSchedule`, verified from
   the store rather than from reading code: an arm's final LR must be at its floor, not at 99.98% of
   its peak.
2. **Every existing `config_hash` is unmoved.** `pilot40m`, `ar40m`, `main150m`, `base` and `smoke`
   must hash exactly as `tests/fixtures/r4_prereg.json` records, and the two finished arms must still
   `--resume` without `ProvenanceDrift`.
3. **The seed-noise floor is measured and committed** before any batch is read.
4. **`selection_rule_sha` is stamped** into artifacts, so the rule provably preceded the numbers.

## Exit criteria

There is no green/red verdict here. The phase ends when its questions are answered or priced, and
each answer lands as: a value in `configs/`, a row in `references/train/notes/hyperparameters.md`,
and — if it changed a shipped value — a pilot-tier confirmation on verified pass@1, read on the
ambient-decomposed slice.
