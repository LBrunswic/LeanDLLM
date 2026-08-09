# node1 — hardware operations

Everything about the box that is not in the code and that has cost time at least once. Written
2026-08-09 from operational notes that had never left the maintainer's laptop, at the point where a
second maintainer got ssh access to node1.

**Read §1 before you enter the BIOS.** `HANDOFF.md` §1 recommends a Memtest86+ pass and a DRAM
downclock, which means entering the BIOS, and a BIOS reset silently destroys access to `/data`.

The hardware, for reference:

| | |
|---|---|
| board / BIOS | ROG MAXIMUS Z790 DARK HERO, **2107** (2025-11-28) |
| CPU | **i9-14900K**, microcode **0x133** (the BIOS itself carries 0x12F) |
| RAPL PL1 / PL2 / peak | **253 / 253 / 380 W** — Intel defaults, *not* ASUS-unlimited |
| RAM | 2× 48 GB Micron `CP48G56C46U5.M16B1`, dual-rank, Controller{0,1}-DIMM1 (A2/B2) |
| memory speed | **5600 MT/s @ 1.1 V** — its JEDEC rating, **not** an XMP overclock |
| ECC | `EDAC ie31200: No ECC support` — **no runtime detection of bit errors** |
| GPU | RTX 4090 (AD102, 128 SM), 25.281 GB as the card reports it, 161 TFLOPS BF16 measured |
| PCIe link | **x8, not x16** — pre-existing and deliberate, *not* crash damage (see §3) |
| `/data` | Intel RST (IMSM) **RAID 0** over 3× 18.2 TB SATA, `/dev/md126`, XFS, 55 T |

---

## 1 · Any BIOS reset breaks two things, and neither announces itself

Confirmed 2026-08-03 flashing BIOS 1704 → 2107. A flash, a CMOS clear or "Load Optimized Defaults"
all do this.

### 1.1 `/data` silently detaches

Defaults put the storage controller back to **AHCI**, so the array members appear as bare
`sda/sdb/sdc` (`isw_raid_member`) and **`mdadm` refuses to assemble** — without RST mode the
platform advertises no IMSM capability. `/etc/fstab` has `nofail`, so **the box boots normally and
simply has no `/data`.** Nothing fails loudly. Every run, the corpus, the metric store and the git
origin live there.

**Emergency recovery without a reboot** — safe, because `--assemble` never creates or initialises,
and RAID 0 has no resync:

```bash
sudo env IMSM_NO_PLATFORM=1 mdadm --assemble --scan --verbose
sudo mount /data
```

`mdadm.conf` already carries both entries (container `imsm0`, volume `Volume1_0`). **This is not
persistent** — it lasts until reboot.

**The real fix, and the exact menu path (verified 2026-08-03):**
`Advanced → PCH Storage Configuration → SATA Mode Selection` →
**`Intel RST Premium With Intel Optane System Acceleration`**. Press **F7 first** — EZ Mode does not
show these menus. **There is no VMD setup menu on this board** for the SATA array; looking for one
wastes time.

Confirm with `mdadm --detail-platform`: `imsm capabilities not found` when wrong,
`Platform : Intel(R) Rapid Storage Technology` when right. After the change `/data` auto-mounts at
boot with no manual step.

**Rules, in order of how expensive they are to break:**

- **Never** let the BIOS create, initialise or repair an array.
- **Never** write to `sda`/`sdb`/`sdc` individually while they are exposed. That is the one action
  that actually destroys the data.
- **`sudo umount /data` before any reboot.** RAID 0 across three disks has no redundancy, and a
  dirty XFS log on 55 T is not a place to be.

Healthy metadata reads `Map State : normal`, `Dirty State : clean`, `Slots : [UUU]`.

### 1.2 The GPU stops working

Defaults **re-enable Secure Boot**, which blocks the out-of-tree NVIDIA module —
`modprobe: ERROR: could not insert 'nvidia': Key was rejected by service` — and `nvidia-smi` fails
even though `lspci` still shows the AD102. **Fix: disable Secure Boot.** The `gpu24` tier is
node1-only, so this silently blocks S9/S11/S12 emission and every training run.

### 1.3 Settings to re-set after any BIOS reset

- **Secure Boot → Disabled** (NVIDIA module)
- **SATA Mode → Intel RST Premium** (`/data`)
- **Above 4G Decoding → Enabled**, **Re-Size BAR → Enabled** (RTX 4090)
- **Leave XMP off.** Memory trains at 5600 MT/s at its JEDEC rating without it.

If POST won't appear to let you into the BIOS, that is **Fast Boot** skipping USB init, not a fault:
`systemctl reboot --firmware-setup` from Linux gets in without needing a keypress.

BIOS FlashBack file for this board is **`A5469.CAP`** (ASUS's own `BIOSRenamer.exe` output — the
conventional guess `MZ790DH.CAP` is wrong). LED: three blinks = armed, continuous = writing,
**out = done**; flashes ~5 s then solid = failed to start, almost always the wrong rear USB port.

---

## 2 · `ssh node1` failing does not mean node1 is down

**`/etc/hosts` maps `node1` to the LAN's own public IPv4.** From inside the LAN there is no hairpin
NAT: the router answers ICMP for its own WAN address — ping "works" at 1.5 ms, TTL 64 — and rejects
TCP/22. So `ssh node1` dies with **"No route to host"** while the box is perfectly healthy.

node1's real LAN address is **192.168.1.200** (`eno2`). `ssh maxbrain@192.168.1.200` works. The
`node1-local` entry in that file is stale.

---

## 3 · The 2026-08-07 fault, and how to read it

Two deaths in five days. **The first, 2026-08-03, was the maintainer tinkering with the machine**
and is not a fault. **The second was real and is still unexplained.**

```
Aug 07 06:58:30 node1 kernel: NVRM: Xid (PCI:0000:01:00): 79, GPU has fallen off the bus.
Aug 07 06:58:30 node1 kernel: NVRM: Xid (PCI:0000:01:00): 154, GPU recovery action changed
                              from 0x0 (None) to 0x2 (OS Reboot)
```

It killed `s17-pilot40m-scmd` — R4's diffusion arm — after **32.59 h** of sustained load at step
253,248 of 263,800 (**96.0%**, epoch 95).

**Then the reboot itself failed**, at Q-Code **52**, which the AMI Aptio 5.x reference defines as
*"Memory initialization error. Invalid memory size or memory modules do not match."* It cleared only
after a full shutdown and **cutting the PSU switch** — a warm reboot never drops the rails, so
needing an AC cut points at the power path or at DRAM/IMC training state. That is the **second
memory-detection failure in five days**, which is what retires "tinkering" as a general account.

**Everything is at stock, and that is the worrying part rather than a reassurance** — see the table
at the top. There is no misconfiguration to blame.

**Ranked causes:**

1. **PSU** — one story explains all three symptoms: the GPU dropping off the bus under 32 h of load,
   the memory-init failure, and the AC-cut requirement.
2. **i9-14900K Vmin-shift degradation** — the exact affected part; POST memory-training failure is a
   documented late symptom, and the CPU hosts the PEG root port (`0000:00:01.0`) the 4090 hangs off,
   so it explains the Xid too. Microcode 0x133 prevents further degradation but **does not reverse**
   damage already done.
3. **DIMM/slot contact** — fits 08-03, does not explain the Xid alone.

**Cheapest discriminators, in order:** overnight Memtest86+; drop DRAM a notch to 5200/4800 (2×
dual-rank 48 GB is the demanding end for a Raptor Lake IMC, which is where a degraded one fails
first); reseat/replace the 12VHPWR and PSU cabling, then the PSU itself. **Read §1 first** — those
last two mean opening the box, and the first two mean entering the BIOS.

### Four things this taught that generalise

- **No metric was a precursor.** Over the last 3,967 step rows: `step_ms` mean **458.68** with no
  trend, `vram_peak_gb` flat at **10.843** to three decimals, loss and grad-norm in band, **77 °C**
  against a throttle near 83–88, MFU 0.569. Nominal on every column this project measures, right up
  to the last step. Consumer parts report `ECC: N/A`, so there is no correctable-error counter to
  consult either. **A flat sustain curve is not evidence that a multi-day run will complete.**
- **The card was undamaged.** 63 s of sustained bf16 GEMM after the reboot returned **159.5
  TFLOPS** against the KB's pinned 161, and the resumed run reached MFU **0.5697** against a
  pre-fault 0.5694. Plan a restart, not a distrust of the measured figures.
- **The checkpoint cadence bounded the damage; nothing bounded the wall time.** ~20-minute
  checkpoints held the loss to **11.4 minutes** out of 32.58 h. But **3 h 48 m** of dead time passed
  before a human looked, and that would have been the same at epoch 3, because `Xid 154` means the
  driver declares in-process recovery impossible. `daemon.py` handles a *shared* card, not a *lost*
  one; the fix is systemd-unit-shaped and is not built.
- **n = 1.** One fault in one 4.3-day uptime is an existence proof, not a failure rate. Do not quote
  a rate.

Not the cause, and already checked: the board power limit had been raised by hand to 600 W and
reverted to the 450 W default on reboot, but the card was drawing **402 W** — below even the
default — so the raised cap was never exercised. The **x8 PCIe link is pre-existing and
deliberate**, identical at the 08-03 and 08-07 boots; `references/gpu/notes/optimizations.md` O-12
rejects restoring x16 because the data path uses 0.03% of x8. Do not file either as a symptom.

---

## 4 · Resuming a killed run

```bash
python -m scmd.train.run --config configs/<tier>.toml --run-id <id> --resume
```

Recovered the 4 remaining epochs in ~80 minutes on 2026-08-07. `require_same_config` compares
`config_hash`, so a checkout that has moved by commits touching only tests and docs resumes
cleanly — **verify first** that `git diff <old>..HEAD -- configs/ scmd/ config/gates.toml` is empty.

Before resuming, confirm the checkpoint: `step_00253248.pt` was verified intact by sha256 matching
in all three of the `.done` marker, `meta.pt_sha256` and the file itself. Do the same for whatever
you resume from.

### The silent-CPU trap

**`resolve_device` (`scmd/train/run.py`) falls back to CPU silently** —
`return "cuda" if torch.cuda.is_available() else "cpu"`. After the Xid, the chain started the
matched-AR arm, CUDA init failed, the run resolved to `cpu`, and the only thing that stopped it
training R4's baseline on CPU was the *unrelated* `perf.flex_cross_attention` guard downstream.
**With flex off, that arm runs — slowly — and produces a garbage baseline.** A real GPU
precondition belongs before the device fallback, not downstream of a perf flag. Not yet fixed;
check `device` in the run's own config record before trusting a resumed arm.

---

## 5 · Two standing facts about the software environment

- **Reboots on node1 are a human decision, not `unattended-upgrades`.**
  `/etc/apt/apt.conf.d/50unattended-upgrades` has `Automatic-Reboot` commented out. Do not treat apt
  as a threat to a multi-day run; schedule human reboots around one instead.
- **`conda activate scmd`, never a venv.** The 2026-07-30 system update moved python 3.13 → 3.14 and
  removed 3.13; the previous `--system-site-packages` venv's interpreter resolved to 3.14, its
  `lib/python3.13` tree became unreachable, and its inherited torch was left serving no interpreter
  at all. **A venv does not own its python; a conda env does.** `PYTHONNOUSERSITE=1` is mandatory —
  a conda interpreter puts the user site *ahead* of its own site-packages and the orphaned 3.13 tree
  is still on the box.

---

## Where this is recorded elsewhere

`references/gpu/notes/sustained.md` §5 (KB finding 24) · `references/gpu/OPEN.md` **G-11** (the four
design decisions an unattended restart needs) · `plan/TO-PLAN.md` §5 · `CLAUDE.md`'s Track A
paragraph.
