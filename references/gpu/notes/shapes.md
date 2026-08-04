# shapes — width, depth and why `Lp = 80` is the only badly-shaped number in SCMD

**Consumer:** §5.2's `d`/`h`/`n_enc`/`n_dec` and §5.4's geometry; `[S8b]`'s `Lp` ladder; and any
future width or depth change, which on this card is a *tiling* question before it is a quality one.

> **THE HEAD DIM IS THE CONSTRAINT, NOT `Lp`. See [headdim](headdim.md), 2026-08-03/04.**
> This note reads "a head dim of exactly 64" as one of the dimensions SCMD gets *right*, which is
> true but understates it: leaving 64 costs **17–31% of the step** and **6.4–10.4× in the attention
> kernel**, and a head dim that is not a multiple of 8 is catastrophic rather than merely
> suboptimal. Meanwhile `d` itself is nearly free — off the 64-grid costs **2–3%** **[m]**.
>
> And `Lp = 80`'s tile violation, §3's 1.69×, **does not surface in the step**: normalising each
> `Lp` rung by its memory positions gives 673k → 772k positions/s monotonically from `Lp` 48 to 128,
> with no discontinuity at the tile-aligned values **[m]**. That corroborates finding 11's narrowing
> — `Lp` is a *sequence* length, not a GEMM reduction dim. What `Lp` actually costs is padding
> ([packing](packing.md), 1.866×), not tiling.

## The one sentence

**Checked against the published hardware-shape rules, SCMD is well-formed on every dimension it has
— `d`, the FFN width, both vocabularies, `Ly`, `Lt`, `K`, and a head dim of exactly 64 — and
`Lp = 80` is the single violation**, which is also the one dimension the measurements flag.

## 1. The rules

From `S-6` (arXiv:2401.14489), which states them as hardware constraints rather than as quality
trade-offs, and `S-4` (NVIDIA's Matrix Multiplication Background guide):

- **Tile quantization.** *"Ensure the inner and outer dimension of the GEMM is divisible by 128
  bytes (64 FP16 elements)"*. A dimension that is not divisible by the thread-block tile runs a
  partly-empty tile: S-4's worked case *"executes 1.5x as many arithmetic operations … despite
  needing only 0.39% more operations algorithmically"*.
- **Wave quantization.** *"Ensure that the number of blocks that the output matrix is divided into
  is divisible by the number of streaming multiprocessors."* S-6 lists 80 / 108 / 144 for
  V100 / A100 / H100. **For node1 the number is 128.** Crossing a wave boundary makes *"GFLOPS
  roughly halve and duration roughly double"*.
- **Heads.** `h/a` — hidden per head — *"divisible by a power of two, though there is no further
  benefit to going beyond 64"*.
- **Vocabulary** *"divisible by 64"*.
- Reported payoff: *"up to 39% higher"* throughput at matched parameter count, and reshaping GPT-3
  2.7B from 32 heads to 20 is *"almost 20% faster"*.

## 2. SCMD against them

Computed from the shipped `ScmdConfig` bases and `LT, LY, LP, K_MAX = 128, 384, 80, 64` **[m]**:

| dimension | pilot | main | ÷64 | ÷128 |
|---|---|---|---|---|
| `d` | 512 | 768 | ✓ | ✓ |
| FFN hidden (4·d) | 2,048 | 3,072 | ✓ | ✓ |
| vocab | 16,384 | 32,768 | ✓ | ✓ |
| `Lt` (target) | 128 | 128 | ✓ | ✓ |
| `Ly` (proof) | 384 | 384 | ✓ | ✓ |
| `K_MAX` | 64 | 64 | ✓ | — |
| `K · Lp` (encoder tokens) | 5,120 | 5,120 | ✓ | ✓ |
| encoder total (`+Lt`) | 5,248 | 5,248 | ✓ | ✓ |
| **`Lp`** | **80** | **80** | **✗ (1.25)** | **✗** |
| **head dim** (`d/h`) | **64** | **64** | ✓ — *exactly the recommended value* |

**Both tiers land head dim on 64 — the value S-6 says there is "no further benefit to going
beyond".** That was not chosen for this reason and it is right anyway. Nothing about width or depth
in SCMD needs changing on hardware grounds.

## 3. Where `Lp = 80` actually costs — and where it does not

This corrects the reading in [arithmetic](arithmetic.md) §3, which measured `Lp` as a GEMM
*reduction* dimension and got 1.69× against 128. That probe is a **bound, not SCMD's layer**, and
the distinction matters:

- **In the projections, `Lp` is not a reduction dimension at all.** The `Linear`s reduce over `d`
  (512 / 768, both ✓), and the row count they see is `B · K · Lp` = 32 · 5,120 = **163,840**, which
  is divisible by 128. **Tiles: 163,840/128 × 2,048/128 = 1,280 × 16 = 20,480 = 160 exact waves of
  128 SMs.** The projections are clean, and `Lp = 80` is invisible to them because 64 · 80 = 5,120
  is itself a multiple of 128.
- **In attention, `Lp` is the sequence length**, and the score matrix is 80 × 80 per head. A flash
  kernel tiling by 64 runs `ceil(80/64) = 2` tiles for 80 useful rows — **62.5% of the tile grid is
  real work**. That is where the cost is, and it is why `D-sdpa-backends` shows flash and
  memory-efficient **tied** at the reshaped slot shape (1.6050 vs 1.6033 ms): at `Lp = 80` there is
  no long score matrix for flash's algorithm to win on, only a badly-tiled short one.

So the honest statement is narrower and better-founded than the one in `arithmetic`: **`Lp = 80`
costs in the slot-attention kernel's sequence tiling, not in the model's GEMMs.** The 1.69× is an
upper bound on a shape SCMD does not run.

**And if `Lp` is ever reopened, 96 is not the rung — 128 is.** 96 is not divisible by 64 either, and
the measurement agrees: 80 → 71.17, 96 → 83.22 (**1.17×**), 128 → 120.21 (**1.69×**). Against
`[S8b]`'s coverage ladder (0.944 at 80, 0.964 at 96, 0.983 at 128), the arithmetic and the coverage
point the same way for once — but this stays [OPEN.md](../OPEN.md) G-2, because `Lp = 80` was taken
by a pre-registered rule and re-opening it after seeing a throughput number is what WR-20 refuses.

## 4. Wave quantization, and the one place to watch it

128 SMs is an unusually friendly number — every power of two from 128 up divides it. SCMD's
projection GEMMs land on exact waves (§3). The exposure is elsewhere:

- **Micro-batch is the free variable.** `B · K · Lp` scales with `B`, so tile counts stay
  wave-aligned for any `B`; but `B · Ly` = 32 · 384 = 12,288 → 96 × 16 = **1,536 tiles = 12 exact
  waves**. At micro-batch **8** — what main-150M is forced to — that is 3 waves, still exact.
- **The danger is a partial final wave on a small tensor.** Anything whose tile count lands just
  *above* a multiple of 128 pays for a nearly-empty wave. That is invisible in a FLOP count and is
  the mechanism behind S-4's "GFLOPS roughly halve".
- `configs/main150m.toml` still reads `micro_batch = 16`, which CLAUDE.md records as needing to
  become 8 × 8 because 16 OOMs at `Lp = 80`. That is a VRAM fact, not a tiling one, but the config
  has not moved and both are true at once.

## 4b. Width is measured, and it dominates everything else on this card

The `w*_lp*` sweep holds head dim at **64** and varies `d` and `Lp` — 24 rows, pilot tier, node1
**[m]**:

| `d` (heads) | MFU across `Lp` 48 → 128 | mean |
|---|---|---|
| 384 (6) | 0.472 … 0.511 | **0.492** |
| 512 (8) — *shipped pilot* | 0.546 … 0.566 | **0.558** |
| 640 (10) | 0.587 … 0.598 | **0.592** |
| 768 (12) — *shipped main* | 0.628 … 0.638 | **0.632** |

**MFU rises monotonically with width and the effect is large — 0.492 → 0.632, a 28% efficiency gain
from width alone**, at constant head dim and constant rules-compliance (every `d` here divides 64
and 128). This is §1's tile story measured end-to-end and [arithmetic](arithmetic.md) §2's
size-curve at model scale: `d = 384` gives GEMMs whose tiles do not fill 128 SMs as well as
`d = 768`'s do.

**And the `Lp` spread narrows as width grows** — 0.039 at `d = 384`, **0.010** at `d = 640` and
`d = 768`. At the widths anyone would ship, `Lp` is worth one point of MFU. It buys premise coverage
and costs *tokens* (wall-clock ∝ sequence length); it does not cost efficiency.

**Read this as an efficiency measurement, not a recommendation to widen.** MFU is work-per-second,
not quality-per-parameter, and the depth/width quality argument lives entirely in Tier G
(`raffel2020t5`, `tay2022scale`, `narang2021modifications`'s five-seed null). A wider model that
trains at 0.63 MFU and needs more epochs to reach the same pass@1 is not a win. What the table
licenses is narrower: **if two shapes are quality-equivalent, take the wider one**, and **do not
shrink below `d = 512` for throughput reasons** — `d = 384` costs 12% of MFU on top of being smaller.

## 5. Depth, from the hardware side only

Tile and wave quantization are **indifferent to depth** — layers are sequential, so `n_enc`/`n_dec`
change the number of kernel launches, not the shape of any GEMM. The hardware cost of depth is
**launch and pipeline overhead**, which is exactly what `torch.compile` amortises (1.22×,
[sustained](sustained.md) §4) and what `cudagraphs` targets specifically (and, measured, adds nothing
further at this step size).

**So the hardware has no opinion on SCMD's depth**, and the depth argument stays where Tier G
already put it: `raffel2020t5`'s +1.93 GLUE for depth at equal parameters under a denoising
objective, `tay2022scale`'s encoder-scaled `Small 32EL`, and `narang2021modifications`'s
five-seed null spanning 0.026 nats over 6→24 layers. **Nothing in this KB argues for or against
going deeper**; it only says that if you do, the cost is launch overhead and the compiler already
collects most of it.

The one hardware caveat: deeper at fixed parameter count means *narrower*, and narrow is where the
tile rules bite. `d = 512` is 8 tiles of 64; halving it to 256 would still divide, but the GEMMs get
smaller, and [arithmetic](arithmetic.md) §2 measured 512² at **13% of peak**. **Depth is free;
narrowness is not.**
