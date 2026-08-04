# card — the die node1 actually has, and the four places its numbers differ from the ones you know

**Consumer:** the `gpu24` tier's 23 GB floor (`tools/scoreboard.py:245`); every `peak_vram_gb` row
in `config/gates.toml`; §2.3's *"VRAM — not binding"*, which is refuted at the `Lp = 80` geometry;
and any occupancy or block-size reasoning imported from an A100/H100 recipe.

## The one sentence

**This is AD102 with consumer limits, and three of its numbers are not the ones a datacentre recipe
assumes** — 1,536 threads per SM instead of 2,048, 72 MiB of L2 instead of 40 or 50, and 25.281 GB
of VRAM that is 23.545 **GiB**, so the same card is "24 GB" or "23.5 GB" depending on a unit nobody
states.

## 1. What the driver reports

`A-device-properties`, node1, 2026-08-03T16:45Z **[m]**:

| property | value |
|---|---|
| name / compute capability | `NVIDIA GeForce RTX 4090` · **8.9** (`sm_89`, Ada Lovelace) |
| SMs | **128** |
| total memory | **25,280,839,680 B** = **25.281 GB** = **23.545 GiB** |
| L2 cache | **75,497,472 B** = **72 MiB** |
| registers per SM | **65,536** |
| shared memory per SM | **102,400 B** (100 KiB); per block opt-in **101,376 B** (99 KiB) |
| max threads per SM | **1,536** (48 warps) |
| SM boost clock | **2,565 MHz** |
| memory clock / bus | **10,501 MHz** / **384 bit** → **1,008.1 GB/s** theoretical |
| driver / VBIOS | **610.43.02** / **95.02.18.80.95** |
| power limit | **450.00 W** |

## 2. The VRAM figure is a unit trap, and WR-54 was right

`p.total_memory` is **25,280,839,680 bytes**. In the decimal unit every `peak_vram_gb` row in this
repo is measured in, that is **25.281 GB**; in binary it is **23.545 GiB**; and `nvidia-smi` prints
**24,564 MiB**, which is a third presentation of the same number.

This is why `pilot_peak_vram_gb_max = 24.141` is **not** "a bound the card cannot reach" — under the
row's own unit the card has 25.281, so 24.141 leaves 1.14 GB of headroom. Nothing about the card
changed; the reading did.

**The usable figure is smaller than any of them.** The CUDA context, the driver's own reservation and
allocator fragmentation are not in `total_memory`'s gift. Measured free memory on an idle node1 is
what a run actually gets, and `torch.cuda.mem_get_info()` is the only honest source.

## 3. 1,536 threads per SM — every occupancy rule you know is 0.75× wrong

`A-occupancy-ceiling` **[m]**:

| | RTX 4090 (Ada consumer) | A100/H100 |
|---|---|---|
| max threads / SM | **1,536** | 2,048 |
| max warps / SM | **48** | 64 |
| registers / SM | 65,536 | 65,536 |
| **registers / thread at 100% occupancy** | **42** | 32 |
| resident threads, whole GPU | **196,608** | — |

The register file did **not** shrink with the thread count. So this card gives each thread 42
registers at full occupancy where Ampere gives 32 — it *prefers* fewer, fatter threads, and a kernel
tuned to sit exactly at 32 registers to hit 100% occupancy on an A100 is leaving a third of the
register file unused here.

The practical consequence is narrow but real: **"100% occupancy" is 1,536, and a block size of 1,024
can never reach it** (1,536 is not a multiple of 1,024 — one block fits, and 512 threads' worth of
slots sit idle). 256 and 512 divide it; 1,024 does not.

## 4. What this card does not have

Worth stating because their absence is what makes a datacentre recipe untransferable:

- **No NVLink.** The two R4 arms cannot be split across cards, and there is only one card.
- **No FP64 to speak of** — 1/64 rate. Nothing in SCMD wants it, but a numerical check written in
  fp64 will be slow enough to look broken.
- **Consumer power management.** 450 W is a *board* limit that the card will hold against thermals
  by dropping clocks rather than by dropping work — see [sustained](sustained.md), which is the note
  that matters for a 6.19-day run.
- **24 GB is the whole budget.** §2.3's "VRAM — not binding" was written at `Lp = 32`; at `Lp = 80`
  main-150M OOMs at micro-batch 16 and runs at 8, which is the refutation.

## 5. The laptop is a different part, and this is why the KB refuses it

`hyperlolipop` also reports "RTX 4090". It is **AD103**: 76 SMs against 128, 16 GB against 25.281,
64 MiB L2 against 72, and a ~150 W board against 450. Every ratio in [arithmetic](arithmetic.md) and
every cliff in [memory](memory.md) moves. `gpu24` refuses it by VRAM; this KB refuses it by name, and
`gpu_probes.py` records `host`/`gpu`/`driver` on every reply so a mis-filed figure is visible rather
than plausible.
