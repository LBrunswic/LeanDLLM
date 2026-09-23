# The fleet — seven cards, five machines, and what each one may claim

**2026-09-06, node1. Report-only.** `git diff config/gates.toml` over the commit carrying this is
empty. Every hardware figure below was measured on the day, not quoted: `free -g`, `nvidia-smi`,
`df -h`, and a reachability probe from each box. Where this document and
`config/hosts/<host>.toml` disagree, the host file wins for how a card is CONFIGURED and
`config/fleet.toml` wins for what hardware EXISTS — and `scmd.bench.fleet check` refuses the
disagreement rather than leaving it for a reader.

**Why it exists.** There was no fleet inventory anywhere in the tree. `HANDOFF.md` §1 documents a
two-machine world (node1 + the laptop) and mentions none of the `ws-*` boxes; the multi-host
reality lived only in five host TOMLs, `doc/xhost-control.md`, `doc/eval-backfill-2026-08-29.md`,
the `[S33]`/`[S34]` clauses and the headers of 36 queue files. On 2026-09-06 that cost 23 commits
of drift (`HANDOFF.md` §2), and the same review found two idle cards nobody had listed.

---

## 1 · The inventory

| host id (`SCMD_HOST`) | machine | ssh alias | GPU | VRAM | perf class | Lean | provisioned |
|---|---|---|---|---|---|---|---|
| `node1` | node1 **(hub)** | — | RTX 4090 | 24 GB | `ada-24g` | yes | yes |
| `jiaming-US-Desktop-Infinite-RS` | ws-rtx4090 | `ws-rtx4090` | RTX 4090 | 24 GB | `ada-24g` | **no** | yes |
| `ws-rtx5080-bottom` | ws-rtx5080-bottom | `ws-rtx5080-bottom` | RTX 5080 #0 | 16 GB | `blackwell-16g` | yes | yes |
| `ws-rtx5080-gpu1` | ws-rtx5080-bottom | *(same box)* | RTX 5080 #1 | 16 GB | `blackwell-16g` | yes | yes |
| `ws-rtx5080-top` | ws-rtx5080-top | `ws-rtx5080-top` | RTX 5080 #0 | 16 GB | `blackwell-16g` | no | yes |
| `ws-rtx5080-top-gpu1` | ws-rtx5080-top | *(same box)* | RTX 5080 #1 | 16 GB | `blackwell-16g` | no | yes |
| `hyperlolipop` | hyperlolipop | `hyperlolipop` | RTX 4090 Laptop | 16 GB | `ada-laptop-16g` | yes | yes |

Per machine, measured 2026-09-06:

| machine | RAM | disk avail | `data_root` | user | address |
|---|---|---|---|---|---|
| node1 | 94 GB | 48 TB | `/data/scmd` | `maxbrain` | `10.224.72.162` |
| ws-rtx4090 | **31 GB** | 753 GB | `/home/jiaming/scmd` | `jiaming` | `10.224.72.122` |
| ws-rtx5080-bottom | **62 GB** | 5.5 TB | `/home/jiaming/scmd` | `jiaming` | `10.224.72.57` |
| ws-rtx5080-top | **125 GB** | 3.8 TB | `/home/ladmin/scmd` | **`ladmin`** | `10.224.72.2` |
| hyperlolipop | 45 GB | 1.8 TB | `/media/maxbrain/DATA/scmd` | `maxbrain` | roams |

**Three things in that table that had been wrong or absent.**

1. **`ws-rtx5080-bottom` is 62 GB, not 125.** Its host TOML declared `ram_gb = 125` while its own
   `[lean]` prose sized the REPL pool against "62 GB total here against node1's 94", and its
   same-box sibling `ws-rtx5080-gpu1.toml` declared 62. `free -g` measures 62; 125 is
   `ws-rtx5080-top`'s figure, copied across. Corrected in this commit. It is not cosmetic: two
   cards share that memory, and GAP-RUNS-014 measured one malformed candidate taking a single
   verification worker from 4.5 to 40 GB in 45 s.
2. **`ws-rtx5080-top` existed and was doing nothing — now provisioned (2026-09-06).** Two RTX
   5080s, the largest RAM in the fleet and 3.8 TB free, and on the day this file was written
   nothing was installed on it: miniconda3 with zero envs, no repo, no `data_root`, no Lean. It sat
   in the manifest at `provisioned = false` for a few hours so the dispatcher would report it as
   capacity we were NOT using, rather than being omitted so nobody asked — which is the whole
   reason that is a field and not an absence. It is now torch 2.11.0+cu128 with
   `get_device_capability(0) == (12, 0)`, a checkout at `/home/ladmin/LeanDLLM`, and
   corpus_v2/v2s/v3 under `/home/ladmin/scmd`. **`lean` stays false**, so it may train and may not
   verify.
3. **`ws-rtx5080-top` is `ladmin`, not `jiaming`.** The only box in the fleet on a different
   account, so every path on it differs from its sibling's for that reason alone. A provisioning
   script that assumes `/home/jiaming` silently targets a home directory that does not exist.

---

## 2 · How a card is selected — the whole of it

```bash
SCMD_HOST=<host id> CUDA_VISIBLE_DEVICES=<n> python -m scmd.pm.supervisor run --queue <file>
```

`SCMD_HOST` picks the TOML (`scmd/common/paths.py`), `CUDA_VISIBLE_DEVICES` picks the silicon, and
`scmd.pm.supervisor` passes its own environment to every child, so the whole subtree inherits both.
`python -m scmd.bench.fleet show` prints the exact prefix per card; copy it rather than retyping it.

**Multi-GPU is modelled as multiple HOSTS, not as a plural `[gpu]` block.** One host id per card,
one `config/hosts/*.toml` per card, one flock per card. `ws-rtx5080-gpu1.toml` proved the
convention in production on 2026-08-30 with no code change anywhere.

**`[gpu] index = 0` on a masked card is correct and looks wrong.** Under `CUDA_VISIBLE_DEVICES=1`
the second card is the only device the process can see, so torch numbers it 0. Writing `index = 1`
resolves to a device that does not exist inside the mask. `config/fleet.toml` records the PHYSICAL
index and the mask separately and `fleet check` asserts the pairing, so the trap is now a failing
check rather than a comment someone has to read.

---

## 3 · What each card may CLAIM — the capability matrix

| claim | where it may be made | why |
|---|---|---|
| throughput / MFU / peak VRAM (`[m]`, `gpu24`) | **node1 only** | every §5.4 figure was measured there; a stage gate refuses an attestation from a card under 23.5 GB, and a borrowed card's row must carry a `_ws4090`-style suffix as its own disclosure |
| a VERIFIED pass@k number | any Lean-capable card | verification is the deterministic half: 12,800 candidates cross-verified on two hosts, identical `verified` flag 12,800/12,800 |
| one model at one seed, re-derived | **the card that drew it** | GAP-M7-008: the same checkpoint at the same seed flips 11 of 200 targets across machines; `doc/xhost-control.md` reproduces it at 48× the scale (0.417 of `(decl, draw)` keys identical). A re-draw elsewhere is a new sample, not a replication |
| a SAMPLED number compared against another | **any cards** — maintainer decision 2026-09-23 | GAP-M7-008 is about one model at one seed, and says nothing against the two things a fleet needs: a model's seeds split across cards and pooled, and two models drawn on two cards at one seed and compared. Until that day this row read "one card only, per contrast" (R-4). The one measured host term — node1 vs the 4090 at pass@32, +0.0039, CI [−0.008, +0.016] — goes beside a cross-card delta |
| the DRAW half of a pass@k campaign | any GPU host (`HostConfig.is_gpu_host`: `role` `train` or `borrowed-gpu`) | the sampling drivers refused CUDA off node1 **by name** until 2026-09-23 — a guard written for the laptop's thermal reboots, when it was the only other card. Maintainer decision 2026-09-23: `ws-rtx4090` takes evaluation work while node1 trains |
| the VERIFY half | a Lean host — `node1` (CPU pool, 8 workers, `needs_gpu = false`, runs beside a training arm), `hyperlolipop` | **`ws-rtx4090` and the 5080 boxes have no mathlib**, so their candidates rsync to node1 — the split `2026-09-11-ws4090-corpus-eval.toml` → `2026-09-11-node1-corpus-verify.toml` ran. (`ws-rtx5080-bottom`, which had Lean, is retired since 2026-09-21) |
| a `pilot40m`-tier arm | the 24 GB cards | pilot is 20.3 GB adopted-stack; it does not fit on a 16 GB 5080 |

**Until 2026-09-23 the rule that bound hardest was R-4**: a campaign was placed **whole** onto one
card, because every arm, twin and control of one contrast had to draw on the same GPU, so seven
cards bought seven concurrent campaigns rather than one campaign seven times faster, and lifting it
was said to need a measurement (§6). **The maintainer lifted it by reading the gap instead**:
GAP-M7-008 measured one model at one seed failing to reproduce across cards, and the reasoning
stops there. A campaign may now spread its seeds, and its arms, over as many cards as are free.

---

## 4 · Code and data sync — corrected, and narrower than it looked

`HANDOFF.md` §2 is the authority and it says **node1 PULLS**; nothing here overrides it. What this
section adds is *why*, measured, because the reason changes what a fix would cost.

The borrowed hosts cannot push to node1's bare repo today. Probed from each box, 2026-09-06:

| box | `ssh node1` | TCP to `10.224.72.162:22` | `git ls-remote ssh://…@10.224.72.162/data/git/LeanDLLM.git` |
|---|---|---|---|
| ws-rtx4090 | name resolution fails | **OK** | `Permission denied` |
| ws-rtx5080-bottom | name resolution fails | **OK** | `Host key verification failed` |
| ws-rtx5080-top | name resolution fails | **OK** | `Host key verification failed` |

So the blocker is **not routing**. Every box reaches node1's ssh port. It is three separate and
individually cheap things: the name `node1` does not resolve there, node1's host key is not in
their `known_hosts`, and no key of theirs is authorised on node1. Push-based sync is therefore
*available* rather than impossible — it is unprovisioned.

**That matters because pull-only makes the sync a human action, and the human action has already
failed twice.** `HANDOFF.md` §2 records 23 commits of drift on 2026-09-06 and notes the sixteenth
WORK_REVIEW edition recording the same shape once before. A worker that pushes at end-of-job cannot
forget. Until that is provisioned — which means writing to two machines this project borrows and is
a maintainer's call, not a script's — **fetch both remotes before any session that will commit**:

```bash
git fetch host-4090 && git fetch host-5080b
```

`config/fleet.toml` records each machine's `address`, `user` and `repo_dir` so the provisioning, if
taken, has nothing left to rediscover.

**One trap worth repeating from `HANDOFF.md`:** a checkpoint's `git_sha` is not necessarily a commit
you can check out. `s34-pilot-cdepth-dual`'s meta names `8be6e675`, which lived only on
`ws-rtx4090` for a week. `git_dirty: false` and unreachable are not mutually exclusive.

**Sizes, for anyone planning a transfer.** A shard set is ~80 MB and the tokenizer artifacts ~5 MB —
the corpus is cheap to move and there is no reason for a card to be idle for want of it. A
checkpoint triple is ~940 MB and must move as `.pt` + `.meta.json` + `.done` together, because
`ckpt.latest_valid` silently redefines "terminal" from whatever is on that disk. mathlib plus the
toolchain is ~10 GB, one-time, per Lean host.

---

## 5 · Throughput — the cards are not interchangeable, and the 5080 is the slower one

Measured, both at the pilot tier, micro-batch 16, `compile` + flex on:

| card | `SCMD_HOST` | ms / micro-16 | peak VRAM | of the card | 100-epoch arm |
|---|---|---|---|---|---|
| RTX 4090 | `jiaming-US-Desktop-Infinite-RS` | **115.08** | 10.87 GB | 43% of 25.28 | **1.405 d** |
| RTX 5080 bottom 0 | `ws-rtx5080-bottom` | 156.498 | 10.485958144 | 63% of 16.57 | 1.911 d |
| RTX 5080 bottom 1 | `ws-rtx5080-gpu1` | **156.009** | 10.485958144 | 63% | 1.905 d |
| RTX 5080 top 0 | `ws-rtx5080-top` | 158.355 | 10.485958144 | 63% | 1.933 d |
| RTX 5080 top 1 | `ws-rtx5080-top-gpu1` | 156.244 | 10.485958144 | 63% | 1.908 d |

- 4090: `[m]` `[S34.promotion].epochs_per_day_ws4090 = 71.16`, from `s34-pilot-{d8-dual,cdepth-tok,cdepth-dual}`'s `step_metric` rows — 263,800 steps at a mean 459.5 ms/optimizer step over 4 micro-batches.
- 5080s: `[m]` advisory, all four cards, 2026-09-06, torch 2.11.0+cu128, `scmd.model.cli throughput --tier pilot --advisory --batches 16 --compile-model --flex-cross-attention`. `gpu24_eligible: false`, and any row quoting one carries a `_ws5080` suffix on the `_ws4090` precedent.

**The four 5080s span 1.5% and the slow one is not slow silicon.** `ws-rtx5080-top` card 0 is
158.355 against its own sibling's 156.244 — and that box was carrying 13 login sessions at a load
average of 7.0 when it was measured. Contention, not part variation, which is why paired contrasts
go to the quiet cards and single arms go there.

**All four peaked at 10.485958144 GB — identical to the byte, on four cards in two chassis.** That
is a stronger result than the earlier node1 coincidence and it says something specific: peak VRAM
here is a property of the *shape schedule*, not of the device. Every allocation is static because
`torch.compile` requires it, so the allocator replays the same sequence everywhere. Worth holding
onto, because it is exactly what real `cu_seqlens` packing would take away — the GPU KB rates
packing the largest unclaimed win at 1.866×, and its one unmeasured risk is that `compile` is
contributing 1.19× *because* every shape is static. This table is four independent measurements of
that dependency.

**The 5080 is 0.727–0.738× the 4090.** Sixteen GB of Blackwell is *slower* per step than 24 GB of
Ada here, which inverts the intuition that the newer part is the faster one. The consequence is the
week's size: summing the six training cards at their own measured rates, 7 days is
**24.6 hundred-epoch arm-slots** (2 × 4.98 + 3.66 + 3.68 + 3.62 + 3.67), against the **≈ 30** a
uniform-card assumption gives. Planning a round on "six cards" over-books it by a fifth.

**And the trap in reading those two `epochs_per_day` figures: they are on different denominators.**
71.16 is per epoch of the **three-way train intersection** (168,807 rows — what a pilot arm with
`data.split` actually trains on); 45.807, as `throughput` prints it, is per epoch of the **whole
shard** (192,836). Dividing one by the other gives **0.644** and reads as a 36% penalty. On one
basis it is 0.735 either way — 45.807/62.293 and 52.328/71.16 both. The table above is on the
intersection throughout. `epochs_per_day` is not a card property; it is a card property divided by
a corpus size, and the corpus size moved when GAP-RUNS-004's hold-out landed.

**What this does NOT license.** The two VRAM figures agreeing to within 1 MB is the same allocator
running the same static shapes under `compile`, not evidence that memory transfers across kernel
selection. The same 10.486 GB is 41% of a 4090 and **63% of a 5080**, so the headroom that absorbed
node1's `[S16]` overshoot from 10.485 to 11.533 is a much smaller fraction here. Fine at micro-16
on this measurement; re-measure before any larger micro-batch.

---

## 6 · What would let a campaign use more than one card

**Answered on 2026-09-23 by decision, not by the measurement this section asks for.** The maintainer
read GAP-M7-008 as what it measured — one model at one seed — and ruled that splitting seeds across
cards is fine and that two models evaluated on two cards at one seed may be compared. The fan-out
arithmetic below is therefore available now. `xcard_control.py` remains the way to put a number on
the host term a cross-card delta carries; it no longer gates anything. The section as written:

R-4 (one card per contrast) is not a preference; it is GAP-M7-008 read literally. But it was
measured on *sampled* numbers — pass@1 draws — and the screens this project actually ranks on are
**held-out loss** and **held-out gold-premise pointer MRR**, which are forward passes rather than
draws. Whether those are card-stable within one perf class has never been measured.

It is worth measuring because the arithmetic is large. A 7-arm × 4-seed screen at 25,000 steps is
28 sequential arms. At node1's measured micro-tier 115.806 ms/step that is **22.5 h pinned to one
4090**; on a 5080, scaled by §5's 0.735×, **30.6 h**. Fanned out across the four 5080s it is
**7.7 h**, and across all six training cards about **4.5 h**. `config/fleet.toml`'s
`[fanout] ok = []` is empty and stays empty until `tools/measure/xcard_control.py` says otherwise,
per perf class, naming its artifact.

A default of "yes" would void every delta it touched with nothing saying so — and the reason to
expect it might pass where pass@1 did not is mechanical rather than hopeful: `doc/xhost-control.md`
found candidates DIVERGENT (0.417 of `(decl, draw)` keys identical) while **every distributional
statistic agreed to ~1%**. Sampling amplifies a kernel difference through a `argmax` over 16,384
logits and then through 32 sequential commitments; a held-out loss is a mean over ~10^6 scored
positions with no argmax in it at all. Those are different sensitivities to the same perturbation,
so the answer is genuinely unknown rather than obviously no.

---

## 7 · What `scmd.bench.fleet` refuses

`python -m scmd.bench.fleet check` compares `config/fleet.toml` against every
`config/hosts/*.toml`. It ssh's nowhere and reads no `$data_root`, so it runs in the `unit` tier on
any machine — including one that owns none of these cards, which is the point: the check must fail
on the box that can fix it, not on the one about to run the work.

- a host file whose `ram_gb`, `role`, `data_root`, `gpu.name`, `gpu.vram_gb`, `lock_path`,
  `dashboard.port` or `lean.enabled` disagrees with the manifest
- a masked card whose host file does not say `index = 0`, or an unmasked one that does not name its
  physical index
- a provisioned card with no host file, or a host file no card claims
- two cards **of one machine** sharing a lock path or a dashboard port (the same lock path on two
  *different* machines is fine — `flock` locks an inode on one box, and `ws-rtx4090` and
  `ws-rtx5080-bottom` genuinely both use `/home/jiaming/scmd/locks/gpu0.lock`)
- a second card on a machine with no `CUDA_VISIBLE_DEVICES` mask — without it both resolve to
  device 0 and two trainers land on one GPU, which reads as a thermal problem rather than a
  scheduling one
- a lock outside its machine's own `data_root`; an unknown `perf_class`; a typo'd key; two hubs

`python -m scmd.bench.fleet probe` is the separate, opt-in command that ssh's to each box and
compares declared hardware against measured. It allocates nothing on any GPU and is not run by any
test — it needs the network and other people's machines. Run it when `check` is green and a
placement still behaves as though it landed somewhere else.

---

## 7b · Provisioning a new host — the two things that are not obvious

Both found the hard way on `ws-rtx5080-top`, 2026-09-06, and both cost a launch cycle.

**The PM layer cannot start on a machine that has never trained.** `jobs.connect_readonly` refuses
when `$data_root/metrics.sqlite3` is absent — correctly, since it is created by the first run that
logs a step and that module never creates one — which makes the supervisor unbootstrappable on a
fresh box. The bootstrap is one CPU command, seconds:

```bash
python -m scmd.train.run --config configs/smoke.toml --steps 5
```

**`make doctor` used to warn where a training host needed it to fail — fixed 2026-09-07.**
`tokenizers not importable` was a warning and `$data_root/lean/env_names_v1.tsv` was not checked at
all, yet a host missing either kills every training arm in about 15 seconds: twelve arms went to
the first and twelve to the second, across two launch cycles, both read past because `doctor`
exited 0 and said "no problems." Now a host whose `tiers_allowed` names a tier exits **non-zero**
on either. A host declaring no tier — a pure verification box — still only warns, because the rule
is about what the host says it may *do*.

`fleet status` carries the same two probes remotely, so the answer arrives **before a queue is
written** rather than at launch. `env_names_v1.tsv` is `lean/`-prefixed and is not the Lean
toolchain: a 37 MB TSV of names that a Lean-*disabled* host still needs, because `_name_pool`
checks the randomised slot names against the whole public name table and a pool built against
nothing would collide silently.

---

## 7c · A card can vanish mid-round, and what that costs is a design choice

**Measured, 2026-09-07.** `ws-rtx5080-bottom` dropped off the network at ~01:20Z carrying seeds 1
and 2 of a six-card screen. From node1: no ping, no TCP 22, `ip neigh` **INCOMPLETE**, while the
other boxes answered normally.

**The fleet is a ZeroTier overlay, not a LAN** — the interface is `ztdhgb6lhh`, node1 is
`10.224.72.162/24` on it, and `zerotier-cli peers` shows LEAF nodes at public addresses
(`206.172.182.118`, `70.28.108.233`), two peers per address, i.e. each two-card box behind one NAT.
These machines are geographically distributed and every hop crosses the internet. So an unreachable
peer has **four** explanations — powered off, ZeroTier daemon down, site internet dropped, NAT path
lost — and **in three of them the machine is up and the trainers are running, just unobservable**.
Do not write arms off on unreachability alone.

Here it resolved to the one case that loses work: `who -b` read `2026-09-07T01:22:44Z`, so the box
**rebooted** at the moment it disappeared. Nothing restarted itself — supervisors are launched with
`setsid nohup … &`, which does not survive a reboot, and there is no scmd systemd unit on a
borrowed box.

**Two things this measured, both worth keeping.**

**One-seed-per-card paid for itself the first time it was tested.** Losing a card lost two whole
*seeds* cleanly, leaving four intact and comparable. Under arms-spread-across-cards the same
outage would have left a partial contrast at *every* seed, and the round would have been
unsalvageable rather than four-sixths done. That is the property the design was chosen for (§8),
and this is the first evidence for it rather than an argument.

**A checkpoint cadence longer than the arm is no checkpoint at all.** The screen config carried
`ckpt.every_steps = 42208` on a 21,104-step arm, so both killed seeds had **zero** `.done`
checkpoints and restart from step 0. And it could not be fixed mid-round: `ckpt.*` is inside
`config_hash`, so changing it would break `--resume` on the four arms still running. This belongs
beside GAP-RUNS-012's `ckpt.retain` note as the other way a retention policy silently decides what
is recoverable — retention decides which epochs you can *score*, cadence decides whether you can
*resume at all*, and both are set before anyone knows which will matter.

---

## 8 · Where a campaign's results live — the ledger

Seven cards keep seven `metrics.sqlite3` files. `MetricStore` keeps owning the per-step series;
what it cannot answer is "which card produced this number", because a campaign spread over six
cards has its results in six places joined by nothing.

`$data_root/bench/ledger.jsonl` on the hub is one append-only row per
`(campaign, arm, seed, metric)` — the headline a comparison reads, plus the attribution that says
which card made it. `host_id` is **required**: GAP-M7-008 means one model at one seed reproduces
only on the card that drew it, so the card is part of the number's provenance rather than a label.

```bash
python -m scmd.bench.ledger show --campaign s37 --metric heldout_loss   # rows + card spread
python -m scmd.bench.ledger merge --from /path/to/worker/scmd           # idempotent
python -m scmd.bench.ledger reindex                                     # index from the record
```

**The card rules, as of the maintainer's 2026-09-23 decision.** The unit is still the seed, which the
first version of the checker got wrong; what changed is the third row, which R-4 refused:

| shape | acceptable? | why |
|---|---|---|
| all arms of one seed on one card | **yes** | card is confounded with *seed*, a nuisance factor the between-seed statistic (R-3) already integrates over — and §7c measured it losing whole seeds cleanly when a box rebooted |
| one arm's seeds spread over several cards | **yes** | "splitting seeds accros remote is perfectly fine" (the maintainer, verbatim) |
| one seed's arms spread over several cards | **yes, disclosed** | two different models at one seed on two cards may be compared; the delta carries a host term, so `ledger show` names the spread. Until 2026-09-23 this row was **no** and `show` exited 1 on it |
| one arm at one seed scored on two cards | **not a replication** | the case GAP-M7-008 measured. `host_id` is not in the row identity, so the second row collides with the first in `append`/`merge` and is reported with both numbers |

`cross_card_seeds()` (formerly `one_card_per_contrast()`) names the third row's spread for a
write-up; `cards_used()` reports an arm's spread. Neither is a violation.

**Merging is idempotent and loud.** `row_id` hashes a row's *identity* and not its value, precisely
so that a re-scored arm collides — and the collision is reported with both numbers rather than
resolved to either. Two rows with one identity and different values are a re-scored arm or a
re-used run id, and both are things a person must see.
