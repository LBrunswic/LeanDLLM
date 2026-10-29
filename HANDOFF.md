# HANDOFF — starting work on SCMD

> **2026-10-29: read `README.md` and `RESULTS.md` first.** This file is the August hand-over, kept
> for its hardware, setup and data-location detail; its branch table (§2) predates `main`
> integrating `v6/gen1` on that date.

Written 2026-08-09 for a second maintainer joining the project. It is an orientation document, not
an authority: where it disagrees with `config/gates.toml`, `reports/SCOREBOARD.md` or a
`reports/*.json`, **those win** and this file is stale. `plan/plan.md` carries the full authority
table.

Read in this order. The first three are short.

1. `reports/SCOREBOARD.md` — one row per stage, what is green and what is RED. Read it first,
   every session.
2. `plan/plan.md` — ten phases along the module dependency DAG, and the authority table.
3. This file — how to get on the hardware and what will bite you.
4. `CLAUDE.md` — ~100 KB and the real briefing. Not a first-hour read; it is what you grep when a
   stage surprises you. Everything in it is there because someone paid for it once.
5. `WORK_REVIEW.md` — the audit of the built work against the plan. Open findings are the live
   list.

---

## 1 · The hardware, and why it decides where you work

**SEVEN GPUs ON FIVE MACHINES, and `doc/fleet.md` is the inventory — read it before placing any
work.** This section describes the two machines the project had when it was written and they are
still the two that matter for what may be CLAIMED; it is no longer the list of where work RUNS.
The other three are borrowed workstations (`ws-rtx4090`, `ws-rtx5080-bottom` ×2 cards,
`ws-rtx5080-top` ×2 cards), and three things about them bind immediately:

- **`python -m scmd.bench.fleet status`** answers "is each card ready to take work" in one
  read-only line — checkout, torch, shard count, Lean, and whether a card is busy. The three
  training hosts have run on three different commits and two different torch builds at once.
- **`ws-rtx4090` has no mathlib, so it cannot VERIFY — but it DRAWS** (maintainer decision
  2026-09-23; until then this line read "no pass@k campaign may be placed there", which is what
  made evaluation look node1's). Its candidates rsync to node1 and verify on the CPU pool
  (`verify_pool.py --workers 8`, `needs_gpu = false`) beside whatever node1's card is training —
  the split the corpus contrast ran on 2026-09-11 (`plan/queue/2026-09-11-ws4090-corpus-eval.toml`
  → `2026-09-11-node1-corpus-verify.toml`). Verification is the deterministic half: 12,800 of
  12,800 verdicts identical across two hosts. `scmd.bench.fleet show` prints which cards verify.
- **One model at one seed does not reproduce on another card — and that is all GAP-M7-008 says**
  (maintainer, 2026-09-23). A re-draw elsewhere is a new sample, not a replication. Splitting a
  model's seeds across cards is fine, and two models evaluated on two cards at one seed may be
  compared, with the host term beside the delta (`doc/xhost-control.md`: node1 vs the 4090 at
  pass@32, +0.0039, CI [−0.008, +0.016]). Until that day this line said "a campaign is placed
  WHOLE onto one card or the delta is void" (R-4), which is why evaluation queued behind node1
  while other cards sat idle. `doc/fleet.md` §3 and §8 carry the rules. `config/fleet.toml`
  is the manifest, `make fleet-check` refuses a host file that disagrees with it, and a queue file
  may declare `host_id` / `cuda_visible_devices` so the supervisor refuses to run it on the wrong
  card.

The two original machines, which are not interchangeable:

| | `node1` | `hyperlolipop` (laptop) |
|---|---|---|
| role | **the** compute host | development only |
| GPU | 1× RTX 4090, 25.281 GB as the card reports it | RTX 4090 **Laptop**, 16 GB |
| `$data_root` | `/data/scmd` (55 TB array) | `/media/maxbrain/DATA/scmd` |
| git origin | `/data/git/LeanDLLM.git` (bare, local to node1) | pushes over ssh |
| tiers it may attest | all, including `gpu24` | `unit`, `cpu`, `lean`, `measure`, and GPU only at `tiny`/`micro` |

**Run everything on node1.** Not only the gated `gpu24` rows: the laptop reboots thermally under a
sustained suite and loses the run silently. The laptop is for editing, dispatch, and host-independent
work.

A laptop attestation can never satisfy a `gpu24` `required_measurement` — the gate refuses a card
under 23.5 GB, deliberately, so a well-meaning `--tier pilot40m` there cannot produce a number that
looks comparable. The parts differ (150 W vs 450 W cap) and so do the torch builds (2.13.0+cu130 vs
node1's 2.10.0+cu128).

### node1 is not currently trustworthy for a multi-day run

It has died twice in five days and the second death is **not** explained.

- **2026-08-03** — the maintainer's own tinkering. Withdrawn as a fault.
- **2026-08-07** — the R4 SCMD pilot arm took `Xid 79, GPU has fallen off the bus` then
  `Xid 154 … recovery action changed to 0x2 (OS Reboot)` at epoch 96 of 100, after 32.58 h. The card
  measures **undamaged** afterwards (159.5 TFLOPS on a bf16 GEMM; the run resumed at MFU 0.5697
  against a pre-fault 0.5694) — but **the reboot then failed at Q-Code 52, "Memory initialization
  error"**, and cleared only after cutting the PSU switch. That is the second memory-detection
  failure in five days on a box at JEDEC 5600 / 1.1 V with stock RAPL.

Ranked causes: **PSU** (one story covers all three symptoms), then **i9-14900K Vmin-shift
degradation** (POST memory-training failure is a documented late symptom, and the CPU hosts the PEG
root port the 4090 hangs off), then DIMM contact. **Memory is non-ECC, so a marginal period corrupts
silently.**

**Before committing the ~76 h an R4 pair needs: overnight Memtest86+, then DRAM down a notch to
5200/4800, then the 12VHPWR/PSU cabling and the PSU.** `references/gpu/notes/sustained.md` §5 /
finding 24 and `references/gpu/OPEN.md` G-11 carry it. n = 1 — this is an existence proof, not a
failure rate.

**Read `doc/node1-hardware-ops.md` §1 before you enter that BIOS.** Those first two steps mean going
into it, and **any** BIOS reset — a flash, a CMOS clear, "Load Optimized Defaults" — silently
detaches `/data` (the storage controller reverts to AHCI and `mdadm` refuses the IMSM array, while
`nofail` in `/etc/fstab` lets the box boot normally with no `/data` at all) and blocks the NVIDIA
module (Secure Boot comes back on). That file has the rescue commands, the exact menu path, and the
list of settings to re-set. It is also where the `ssh node1` "No route to host" trap is written
down — that failure does **not** mean the box is down.

Note also what bounded the damage and what did not: the checkpoint cadence held the loss to 11.4
minutes out of 32.58 h, while **nothing** bounded the 3 h 48 m of dead wall time, because `Xid 154`
means the driver declares in-process recovery impossible.

---

## 2 · Getting set up on node1

The git origin is a **bare repo on node1** at `/data/git/LeanDLLM.git`. From node1 that path is
local, so a multi-day run records its own results with no network.

**THE BORROWED HOSTS DO NOT PUSH HERE, AND THEY CANNOT — node1 PULLS FROM THEM.** `ws-rtx4090` and
`ws-rtx5080-bottom` each carry their own clone with its own local origin (a bare repo and a
*bundle* on jiaming's disks), and neither can resolve the hostname `node1` at all
(`Temporary failure in name resolution`, tested 2026-09-06). The consequence is not theoretical: on
2026-09-06 node1 was **23 commits behind** work done on those two boxes — the whole S34/S35/S30
campaign, including the `configs/pilot40m-sig-cdepth*.toml` that three finished 100-epoch arms were
trained under — and nothing on node1 could see it. The lineage turned out to be **linear** (node1 →
`p9g` +16 → `p9j` +7, a pure fast-forward), so nothing was lost, but only because nobody had
committed on node1 in the meantime.

Two named remotes now exist in node1's clone so the URLs are not rediscovered:

```bash
git fetch host-4090     # ssh://ws-rtx4090/home/jiaming/LeanDLLM
git fetch host-5080b    # ssh://ws-rtx5080-bottom/home/jiaming/LeanDLLM
git log --oneline HEAD..host-5080b/p9j        # what the borrowed boxes have that we do not
```

**Fetch both before starting any session that will commit**, and before believing that a
checkpoint's `git_sha` is a commit you can check out — `s34-pilot-cdepth-dual`'s meta names
`8be6e675`, which lived only on `ws-rtx4090` for a week.

```bash
git clone /data/git/LeanDLLM.git ~/LeanDLLM-<yourname>   # on node1
cd ~/LeanDLLM-<yourname>
git config core.hooksPath .githooks                      # see §4 — the hooks are the contract
conda activate scmd                                      # python 3.13.14, torch 2.10.0+cu128
export PYTHONHASHSEED=0                                  # the one thing `doctor` warns about
make doctor                                              # run this FIRST whenever anything looks wrong
```

That sequence was executed on node1 on 2026-08-09 against a fresh clone of `kb/nn-pretraining`, and
`doctor` came back green on every line: host config resolved, `data_root` `/data/scmd` with 52.27 TB
free, repl revision `0cc6026` matching its pin, **8,176 mathlib oleans**, torch 2.10.0+cu128 on the
RTX 4090, and `tiers_allowed` including `pilot40m`/`main150m`. `PYTHONHASHSEED` unset is the only
`warn` it emits — it wants 0 for reproducible set ordering.

There is already a clone at `~/LeanDLLM` on node1 that the maintainer uses and that often has
uncommitted work in it. **Clone your own** rather than sharing that tree.

`conda activate scmd`, not a venv. The environment replaced a `--system-site-packages` venv on
2026-07-30 after a system update moved python 3.13 → 3.14 and left the venv's torch serving no
interpreter at all: **a venv does not own its python; a conda env does.** `PYTHONNOUSERSITE=1` is
mandatory — a conda interpreter puts the user site *ahead* of its own site-packages and the orphaned
3.13 tree is still on that box. The `Makefile` exports it and `conda activate scmd` sets it.

**Nothing environmental is hardcoded and nothing comes from `__file__`.** Paths resolve through
`config/hosts/<hostname>.toml`. An unknown host is a hard error, deliberately — a fallback would
silently point at the wrong mathlib.

### Branches you will find on the origin

| branch | what |
|---|---|
| `main` | the trunk |
| `kb/nn-pretraining` | **the active branch** — S17, the R4 gate work |
| `kb/training-review` | the training retrospective + `references/train/` (the fourth KB) |
| `wr/*` (5) | the WORK_REVIEW improvement branches, already merged; kept for their history |
| `worktree-agent-*` | tool-generated ephemera, ignore |

---

## 3 · Where the data is

`$data_root` is `/data/scmd` on node1 and is **outside the repo tree** — not a `.gitignore` entry
but a path that cannot be committed at all. That is the first line of defence; `.gitignore` and
`.githooks/pre-commit` are the second and third, because the failure mode is a 2.3 GB checkpoint in
the history that no rewrite cheaply removes.

| path | what |
|---|---|
| `/data/scmd/shards/corpus_v2` | the pretraining corpus — 192,836 examples, `corpus_id 9831f3a0501bc66a` |
| `/data/scmd/corpus/deps_v3/deps.jsonl` | S3's resolved dependencies, one line per module |
| `/data/scmd/runs/` | training runs and their checkpoints |
| `/data/scmd/data/` | per-stage measurement artifacts (`s9_v1`, `s16_v1`, `s17_v1`, …) |
| `/data/scmd/metrics.sqlite3` | node1's metric store — what the dashboard and the reports read |
| **`/data/scmd/handoff/`** | **material that lived only on the laptop until 2026-08-09 — see below** |

`corpus_v1` is kept because S6's and S8's committed reports were measured against it and
`tools/scoreboard.py verify` re-derives them from the bytes on disk.

### `/data/scmd/handoff/` — what was moved over for you

Everything the laptop held and node1 did not, copied 2026-08-09. Nothing was deleted or overwritten
on node1.

- **`techreport/`** — the built technical report PDFs (`scmd-techreport-2026-08-08.pdf` is current)
  and `scmd.bib`. `doc/techreport/build/` is gitignored, so the PDF is not in the clone; the LaTeX
  source is.
- **`plans/`** — the Claude Code plan documents. The one that matters is
  `read-the-whitepaper-design-warm-micali.md`: the **single-document predecessor plan** (19 stages,
  S0…S18) that the first six editions of `WORK_REVIEW.md` audited against. `CLAUDE.md` points at it
  by path. It is kept unmodified on purpose — rewriting it would invalidate those findings. Where it
  and `plan/` disagree, **`plan/` is current.**
- **`metrics.hyperlolipop.sqlite3`** — the laptop's metric store, holding the LR and warmup sweep
  arms. Placed **beside** node1's store, not merged into it.
- **`pm-hyperlolipop/`** — the laptop's PM queue and supervisor logs.

And, merged into the live tree rather than into `handoff/`:

- **7 sweep runs** into `/data/scmd/runs/` — `sweep-lr-{1e3,1e4,3e4,6e4}` and
  `sweep-warmup-{40,400,2000}`. These ran on the laptop's `micro` tier, which is legitimate: a
  *search* ranks configurations against each other and a ranking needs neither node1's peak VRAM nor
  its clocks to be valid. They can still never produce a gated row.
- **56 `s17-pilot40m-ar` checkpoints** into that run's `ckpt/`. **Neither host had the full
  history**: node1 had retained the last 16 (from step 224230) and the laptop the earlier 56
  (44846–189936). node1 now has all 72. Its own 16 were never overwritten.
- **7 `data/` subtrees** — `corpus_shape`, `denoise`, `holdout_contamination`, `premise_frequency`,
  `s13_v1`, `s14_v1`, `sweeps`.

---

## 4 · The rules that are enforced, not suggested

These are the ones that will reject your commit or fail your suite. They exist because each was paid
for once.

- **Tiers, not skips.** `SCMD_TIERS` selects. An unselected tier is *deselected at collection*; a
  **selected** tier whose dependency is missing is a **session error**. A skipped Lean test is
  exactly the evidence a commit claims to carry, so it must never pass silently.
- **`status` is computed.** `green` needs every tier `gates.toml` declares to have executed, zero
  failures, zero XPASS, and every capability attestation to validate. `INCOMPLETE` is **not** a
  milder green. `tools/scoreboard.py verify` re-derives each report and runs in `pre-commit`.
- **Reports are generated, never written.** `make report STAGE=S1 MODULE=M1` runs the suite itself.
- **Commit messages need real trailers.** `.githooks/commit-msg` requires `Plan item:`, `Tests:`,
  `Host:` and `Report:`. `Host:` is checked against `hostname` — you cannot commit `Host: node1`
  from the laptop. **Commit from the host that ran the tests.** `Report:` must name a path that is
  tracked or staged.
- **`xfail(strict=True)` with a GAP id is the only way to record a known gap** — fixing it turns the
  suite red, which forces the report update.
- **No `[m]` figure is ever altered.** `[m]` marks this repo's own measurements of mathlib/node1;
  `[d]` marks derived quantities. A new measurement is added as a **new row with its own
  provenance**, never as an edit. That is why `schemas.MEASURED` carries three sets of throughput
  numbers rather than one.
- **Moving a threshold in `config/gates.toml` needs a commit that says why.** Thresholds are
  pre-registered. Picking a metric after seeing it disagree with the pre-registered one is the move
  the review explicitly refuses.

---

## 5 · Where the project actually is

**Before building or reading any corpus, read `doc/corpus-constitution.md`.** It is the authority on what a corpus row is: constants are references, never names; `A` is tactic syntax; BASE carries every constant the target's kernel term uses. No corpus built before 2026-09-25 complies with it, and it says which Articles each one breaks.

Track A's build is complete — P0…P6 all have every stage on the board. Three stages are RED and
**each is RED on purpose**, with its red rows named and routed: S7 gates a construction that has
since been withdrawn by design, S8b has two rows whose rules `[S8b]` §1b pre-registered, and S9 has
one `xfail(strict)` row whose pilot tier reads 1.000000.

**R4 is the gate, and R4 kills the project.** Do not start the 3.96-day main run until pilot-40M
beats a matched autoregressive baseline on verified pass@1. Everything else is downstream.

Three things about the gate that a newcomer would otherwise read wrong:

- **The pilot pair costs 2.81 days and that is now a measurement, not an estimate** — the SCMD arm
  cost 33.67 h. The arms cannot co-reside on the card, so it is sequential.
- **The headline the gate reads sits on an ambient floor nobody had measured (GAP-M7-007).** A
  **zero-parameter** policy — emit one tactic word — closes 53 of the pilot's own 200 held-out
  targets (0.2650), `by aesop` alone 45, against the checkpoint's pass@1 of 0.10375. The mechanism is
  a code path, not an accident: a one-word tactic is a single atom at a tactic head,
  `verify.py:536`'s `_challengeable` defers it, `usedConstants` is never charged to `outside_base`,
  so it is **admissible by construction** and reaches the 97,393-lemma default simp set without
  occupying a `BASE` slot. It does **not** invalidate the gate — a floor common to both arms cancels
  in a discordant-cell test — but a 2 pp margin read against a 26.5 pp floor means something
  different from the same margin read against zero. `doc/pass1-audit.md` is the reading.
- **There is no validation loss anywhere in this project.** `eval_metric` has 0 rows across all 8
  runs and `Runner.fit` has no eval branch, so every loss figure you will see is *training* loss on
  168,807 examples seen 100 times. `MetricStore.log_eval` exists, is tested, and has never been
  called.

---

## 6 · Four knowledge bases — read the index before searching

Each exists because a stage learned something the hard way and the next one would otherwise
re-derive it. Claims are **pinned**: behavioural ones by a probe whose reply is a committed fixture
and is re-run live, structural ones by a `file:line` quote of pinned source.

| KB | read first | the one thing it will save you |
|---|---|---|
| `references/lean/` | `INDEX.md` | Lean's pretty-printer prints for a reader, not for a parser. 22 probes, `make lean-probes` (~8 s). |
| `references/gpu/` | `INDEX.md`, then `notes/optimizations.md` — **the register** | every proposed speedup is scored on four axes, of which **three are not speed**. Its failure mode is *transfer*, not staleness: a laptop-GPU figure is wrong here in a way that reads as right. |
| `references/train/` | `INDEX.md` | the training retrospective; new on `kb/training-review`. |
| `references/` (library) | `INDEX.md`, then `SOLUTIONS.md` | **256 entries, 250 archived PDFs.** Prefer `references/pdf/` over re-searching the web. |

**Before searching for a library, read `references/SOLUTIONS.md`.** Four of this project's open
problems have no external solution because the work is already in-repo, and that file names the
`file:line` that does it.

**A failing probe is a fact about Lean or the GPU having changed, not a stale fixture.** Read the
diff, fix the note, *then* re-record.

---

## 7 · Two audit skills live in the repo

Both are Claude Code skills under `.claude/skills/`, and both are procedures a human can follow by
reading them.

- **`stage-audit`** — re-audits the built work against the plan and refreshes `WORK_REVIEW.md`. It
  re-runs every `Verify` command and checks each `Close by` clause was really satisfied rather than
  merely claimed. **Run it before claiming a stage green.** A previous edition shipped still marking
  two findings `IN FLIGHT` after its own parent had closed them, which is why a re-audit precedes
  any stage claim.
- **`techreport-sync`** — reconciles `doc/techreport/` against what the project has become, then
  re-stamps and rebuilds. Its contract is *transcribing, not measuring*: every number in the report
  belongs to an authority elsewhere in the repo.

---

## 8 · Open decisions that are the maintainer's, not yours

Do not resolve these by picking the convenient branch — that is precisely the move the review
process refuses.

- **The substrate fork.** GAP-M2-008 measured hypothesis-style gold re-elaboration at **0.0721**
  against a 0.95 bar, with universe rigidity alone at 0.6633 against 0.01. The harness is exonerated
  (0.0155). Substitute-back does not face the rigidity but forfeits the `paraphrase` tier (R12). It
  is a fork, not a fix, and `paraphrase.py` stays unwritten until it is re-decided.
- **The 16 ranked architecture proposals** in `doc/techreport/` §7–§8. By the report's own framing
  rule these are the maintainer's.
- **`doc/gpu-efficiency-bench.md`** — an unrun two-stage kernel program. Stage A adopts
  function-preserving work under an fp32 1e-5 equivalence check; Stage B **prices** geometry and
  chooses nothing.
