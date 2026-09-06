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
| `ws-rtx5080-top` | ws-rtx5080-top | `ws-rtx5080-top` | RTX 5080 #0 | 16 GB | `blackwell-16g` | no | **NO** |
| `ws-rtx5080-top-gpu1` | ws-rtx5080-top | *(same box)* | RTX 5080 #1 | 16 GB | `blackwell-16g` | no | **NO** |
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
2. **`ws-rtx5080-top` exists and is doing nothing.** Two idle RTX 5080s, the largest RAM in the
   fleet and 3.8 TB free. Nothing is installed on it — miniconda3 with zero envs, no repo, no
   `data_root`, no Lean. It is `provisioned = false` in the manifest so the dispatcher reports it
   as capacity we are NOT using, rather than omitting it so nobody asks.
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
| a SAMPLED number compared against another | **one card only, per contrast** | GAP-M7-008: the same checkpoint at the same seed flips 11 of 200 targets across machines; `doc/xhost-control.md` reproduces it at 48× the scale (0.417 of `(decl, draw)` keys identical) |
| any pass@k campaign at all | `node1`, `ws-rtx5080-bottom`, `ws-rtx5080-gpu1`, `hyperlolipop` | **`ws-rtx4090` has no mathlib** — only `lean/env_names_v1.tsv`. A pass@k job placed there samples for hours and then finds nothing to verify with |
| a `pilot40m`-tier arm | the 24 GB cards | pilot is 20.3 GB adopted-stack; it does not fit on a 16 GB 5080 |

**The rule that binds hardest is the third**, and it is what decides the fleet's shape: a campaign
is placed **whole** onto one card, because every arm, twin and control of one contrast must draw on
the same GPU. Seven cards therefore buy **seven concurrent campaigns**, not one campaign seven times
faster. Lifting that needs a measurement, not a decision — see §5.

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

## 5 · What would let a campaign use more than one card

R-4 (one card per contrast) is not a preference; it is GAP-M7-008 read literally. But it was
measured on *sampled* numbers — pass@1 draws — and the screens this project actually ranks on are
**held-out loss** and **held-out gold-premise pointer MRR**, which are forward passes rather than
draws. Whether those are card-stable within one perf class has never been measured.

It is worth measuring because the arithmetic is large. A 7-arm × 4-seed screen at 25,000 steps is
28 sequential arms; at the micro tier's ~116 ms/step that is roughly 22 hours pinned to one card,
or about 3 hours if it may fan out across the four 5080s. `config/fleet.toml`'s `[fanout] ok = []`
is empty and stays empty until `tools/measure/xcard_control.py` says otherwise, per perf class,
naming its artifact. A default of "yes" would void every delta it touched with nothing saying so.

---

## 6 · What `scmd.bench.fleet` refuses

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
