# P0 — harness · M0 `scmd.common`

> **Objective.** The repo can **judge itself**. Four frozen schemas, a test-tier system that
> distinguishes *did not run* from *passed*, capability attestation that makes "green on the laptop"
> impossible to mistake for green, a report generator no human can hand-edit past, and two hosts
> provably running the same code.
>
> **Stages:** S0, S0b · **Depends on:** nothing · **State:** green

Everything downstream is measured by this machinery. If it can be fooled, every later report is a
claim about nothing — which is why P0 is the one phase whose acceptance criteria are all about
*failing correctly*.

---

## Module contract — M0 `scmd.common`

**Owns:** path resolution, config loading and hashing, the four frozen schemas, seeded RNG,
content-addressed ids, logging.

**Must not own:** anything heavy. `import scmd` must work on a bare interpreter — **zero non-stdlib
imports at package scope**, on both hosts. This is asserted
(`test_no_heavy_import_at_package_scope`) and it is what lets `tools/scoreboard.py` and
`conftest.py` run before any dependency is installed.

**Nothing environmental comes from `__file__` and nothing is hardcoded.** Paths resolve through
`config/hosts/<hostname>.toml`. An unknown host is a hard error listing what it looked for —
deliberately, because a fallback would silently point at the wrong mathlib. Only two environment
variables exist: `SCMD_HOST`, `SCMD_CONFIG_DIR`.

---

## S0 — skeleton, frozen schemas, test harness, report generator

**Builds.** `git init -b main`; bare origin on node1 + working clone; `.githooks/{pre-commit,
commit-msg,large-allowlist}`; `scmd/common/*`; `conftest.py` with the tier system and attestation;
`config/hosts/*.toml`; `config/gates.toml`; `tools/scoreboard.py`; **all four schemas frozen**.

**The four schemas** — `SHARD`, `METRIC`, `CKPT`, `CONFIG`, all at major 1. Frozen here rather than
when first needed, because a schema invented at the point of use is a schema shaped by one caller.

**Exit criteria.**

- `import scmd` with zero non-stdlib imports at package scope, on both hosts.
- `make test` < 20 s.
- `scoreboard.py verify` **rejects a hand-edited report**.
- A missing required dependency **errors rather than skips**.
- Sync round-trip laptop ↔ node1 verified.

**Design decisions already taken, with the reason:**

| decision | why |
|---|---|
| `status` is **computed, never authored** | `green` = required tiers executed ∧ zero failures ∧ zero XPASS ∧ every attestation validates. A status a human can type is a status a human will type optimistically. |
| Report generator **runs the suite itself** | `tools/scoreboard.py emit` is the only producer. No code path writes a report from anything but a live pytest session; raw per-test results come from a stdlib `pytest_runtest_logreport` hook (no plugin — node1 has bare pytest). |
| Three outcome states, not two | `pass` / `fail` / `not_run(reason, fault_domain)`. Two states force a skip to look like a pass. |
| Gate thresholds live in **committed TOML**, not in test code | `config/gates.toml` is read by the scoreboard, which never decides for itself. Moving a threshold becomes a diff with a reason attached. |
| Artifact isolation is **structural** | All generated data lives at `$data_root`, outside the repo tree — not a `.gitignore` entry (which `git add -f` defeats) but a path that cannot be committed. The pre-commit hook additionally rejects blobs > 2 MB outside an allowlist, and `.pt .npz .olean .sqlite3`. |
| `Host:` trailer checked against `hostname` | Twelve lines of shell, and it is the honesty control the whole scheme rests on. |

---

## S0b — node1 bootstrap

**Builds.** Bare origin at `/data/git/LeanDLLM.git`; working clone `~/LeanDLLM`; the `$data_root`
layout; the project **conda** environment.

**Exit criteria.**

- node1 resolves **torch 2.10.0+cu128 from the environment it owns** (`torch_owned_by_env`, and
  `torch_from_user_site` false).
- GPU ≥ 23 GB, `/data` ≥ 1 TB free.
- The unit tier produces **identical counts on both hosts** — otherwise the two are not running the
  same code.

**Why the torch pin is a gate and not a preference.** §2.2's MFU table and §5.4's ms/step,
epochs/day and the wall-clock headline were all measured against that exact build — and re-measured
against it again at P4 on 2026-08-03, which is what makes the two comparable. A different one
moves ms/step by 5–20% and makes every downstream `[m]`/`[d]` figure unfalsifiable.

**The environment moved once, and the revision strengthened the gate.** The original threshold
required torch to come *from* the shared user site, because node1's venv inherited it with
`--system-site-packages`. A workstation update then replaced the system python (3.13 → 3.14) and
removed 3.13, destroying the venv and leaving that torch reachable by no interpreter at all. node1
now runs a conda env that **owns** its torch: the interpreter is pinned by the project rather than
by apt, and an OS upgrade can no longer move it. See `caveats.md` §2.
