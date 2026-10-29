"""Wall-clock benchmark of architecture and implementation variants: N fwd+bwd, steps/second.

    python -m tools.measure.arch_bench --list
    python -m tools.measure.arch_bench --batch batch1 --iters 20
    python -m tools.measure.arch_bench --variants baseline,enc8_ffn228 --micro 8

WHAT THIS IS AND IS NOT
───────────────────────
It is a LOOP TOOL: name a batch of variants, get a sorted table of ms/step and steps/s, read it,
write the next batch. It is deliberately not a gate — `scmd/model/cli.py throughput` is the gated
pass that emits `[S9]`'s four rows, and nothing here can satisfy a `required_measurement`. Keeping
them separate is the same rule `--advisory-throughput` already encodes: a figure produced while
sweeping must never be able to land in a report by accident.

Every run writes one JSON line per variant to `$out/arch_bench.jsonl`, so batches accumulate and a
later variant is comparable to an earlier one **only if the host, torch build and peak line up** —
all three are recorded per row, and the table prints a warning when it is mixing them.

THE PEAK IS MEASURED, NOT LOOKED UP
───────────────────────────────────
MFU needs a denominator, and node1's 161.4 TFLOPS was itself measured at 8192² (§2.1 [m]). So this
does the same thing at startup rather than carrying a table of card names that would be wrong on
any host but one. ~1 s. `--peak-tflops` overrides it when you want MFU against node1's pinned
number from another card.

CEILING VARIANTS
────────────────
Some rows exist to bound a prize, not to be adopted: `drop_masks` removes the padding masks
entirely, which changes what the model computes and is therefore not a candidate for anything. They
print with a `!` and their `ceiling` flag is in the JSON. Reading a ceiling row as a result is the
one way to misuse this tool.
"""

from __future__ import annotations

import argparse
import json
import platform
import socket
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Final

LT, LY, LP, K_MAX = 128, 384, 80, 64

#: Carries the per-step cross-attention BlockMask into the patched `MultiHeadAttention.forward`.
#: Module-level because the memory mask is assembled inside `encode()`.
_XA: dict[str, Any] = {"bm": None, "kopts": None, "bs": 128}


# ══ variant specification ════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class Variant:
    """One benchmark point. `cfg` overrides `ScmdConfig` fields; the rest are implementation knobs.

    `ffn_mult` is not a `ScmdConfig` field — `layers.FeedForward` takes it as a constructor default
    that nothing threads through. It is applied here by patching that default before the model is
    built, which keeps `scmd/model/` untouched while the sweep is still deciding whether the knob is
    worth having. If a variant using it wins, the knob becomes a real config field in the commit
    that adopts it, not before.
    """

    name: str
    cfg: dict[str, Any] = field(default_factory=dict)
    ffn_mult: float = 4.0
    compile_mode: str | None = None          # None | "default" | "reduce-overhead" | "max-autotune"
    matmul_prec: str | None = None           # None | "high" | "highest"
    sdpa: tuple[str, ...] | None = None      # ("flash",) | ("mem_eff",) | ("math",)
    drop_masks: str = ""                     # CEILING ONLY: "" | "all" | "enc" | "dec"
    xattn: str = ""                          # cross-attention impl: "" | "flex32|64|128"
    env: tuple[tuple[str, str], ...] = ()    # child env vars; needs isolation (pre-CUDA-init)
    real_lens: bool = False                  # draw premise_len from corpus_v2, not U[Lp/2, Lp]
    fp8: bool = False                        # CEILING: e4m3 for every nn.Linear, all 3 GEMMs
    ceiling: bool = False
    note: str = ""


def _v(name: str, **kw: Any) -> Variant:
    cfg = {k: kw.pop(k) for k in ("d", "h", "n_enc", "n_dec", "vocab_size", "lp", "ly", "k_max",
                                  "causal") if k in kw}
    return Variant(name=name, cfg=cfg, **kw)


#: Named batches. Add a batch, run it, read the table, add the next one — that is the whole loop.
BATCHES: dict[str, list[Variant]] = {
    # ── batch1: is the shipped implementation leaving anything on the table, and what do the two
    # cheapest knobs (matmul precision, torch.compile) do? Plus two ceilings that bound the attention
    # prize without writing a kernel.
    "batch1": [
        _v("baseline", note="shipped pilot geometry, shipped code path"),
        _v("tf32_high", matmul_prec="high", note="set_float32_matmul_precision — fp32 ops only"),
        _v("compile", compile_mode="default", note="torch.compile, static shapes"),
        _v("compile_maxauto", compile_mode="max-autotune",
           note="Triton templates + cuBLAS candidates, autotuned per shape"),
        _v("compile_graphs", compile_mode="reduce-overhead", note="CUDA graphs; 95 kernels/step"),
        _v("CEIL_nomask", drop_masks="all", ceiling=True,
           note="!! padding masks removed: bounds the flash-vs-mem_eff prize. NOT a candidate"),
        _v("CEIL_nomask_compile", drop_masks="all", compile_mode="default", ceiling=True,
           note="!! the two composed"),
    ],
    # ── batch1b: batch1 said the mask prize is 1.211x and composes with compile to 1.473x. WHICH
    # attention is it? `enc` = the (B*K, Lp) fold, `dec` = cross-attention over the 5,248-key
    # memory. The answer decides which kernel gets written first, and they are different kernels.
    "batch1b": [
        _v("compile", compile_mode="default", note="the new reference: compile, masks intact"),
        _v("CEIL_nomask_enc_c", drop_masks="enc", compile_mode="default", ceiling=True,
           note="!! encoder self-attn mask only"),
        _v("CEIL_nomask_dec_c", drop_masks="dec", compile_mode="default", ceiling=True,
           note="!! cross-attn mask only"),
        _v("CEIL_nomask_compile", drop_masks="all", compile_mode="default", ceiling=True,
           note="!! both, for additivity"),
    ],
    # ── batch1c: batch1b localised the whole 65 ms attention prize to the DECODER CROSS-ATTENTION
    # (1.294x on top of compile) and showed the encoder mask is better left alone (0.964x). These are
    # the real, function-preserving candidates for that one call site: a FlexAttention BlockMask
    # built from `premise_len`, at three block sizes. The block grid runs over the 5,248-key memory
    # axis where each slot is 80 contiguous positions, 80 does not divide 128, and the block size is
    # therefore an empirical question rather than a default.
    "batch1c": [
        _v("compile", compile_mode="default", note="reference: dense bool mask, compiled"),
        _v("flex128_c", xattn="flex128", compile_mode="default", note="BlockMask, BLOCK_SIZE 128"),
        _v("flex64_c", xattn="flex64", compile_mode="default", note="BlockMask, BLOCK_SIZE 64"),
        _v("flex32_c", xattn="flex32", compile_mode="default", note="BlockMask, BLOCK_SIZE 32"),
        _v("CEIL_nomask_dec_c", drop_masks="dec", compile_mode="default", ceiling=True,
           note="!! anchor: the 1.294x prize this batch is trying to realise"),
    ],
    # ── batch4_wlp: WIDTH x Lp at the shipped depth (4+6), on the best known implementation
    # (compile + flex128 cross-attention). Two axes with very different standing:
    #
    #   Lp IS A REAL OPTIMISATION, because the price has a matching benefit curve. S8b measured
    #   premise coverage at every rung (CLAUDE.md, mixed SOURCE/pp_type population, ms16k [m]):
    #       Lp        48     64     80     96    112    128
    #       distinct .794   .899   .944   .964   .976   .983
    #       weighted .872   .941   .967   .981   .987   .992
    #   so this batch turns that into cost-per-coverage-point. Note Lp does NOT move the parameter
    #   count while Lp <= Lt = 128: the positional table is `max(Lt, Lp)`. At Lp > 128 it would, and
    #   the grid stops there for that reason. Changing Lp DOES change `corpus_id` — nothing here
    #   proposes to; this prices a decision, it does not take one.
    #
    #   WIDTH IS A TRADE CURVE, NOT AN OPTIMUM, at fixed depth and fixed everything else: smaller d
    #   is always faster and always worse. The one thing here that could be a genuine optimum is
    #   MFU — if the card is markedly more efficient at one width, a larger model is cheaper per
    #   parameter than the FLOP count suggests, which changes what the pilot->main step costs.
    #   Read the MFU column, not the ms/step column, for that question.
    #
    # Run with `--micro auto`: at d=768/Lp=128 the memory is 8,320 positions and micro-32 cannot
    # fit, so a fixed micro-batch would just delete the corner of the grid that matters most. The
    # comparable metric across differing batch sizes is examples/s, which is what epochs/day is
    # derived from anyway.
    "batch4_wlp": [
        _v("compile", xattn="flex128", compile_mode="default", note="reference: shipped d=512 Lp=80"),
        _v("w384_lp48", d=384, h=6, lp=48, xattn="flex128", compile_mode="default",
           note="d=384 h=6 Lp=48"),
        _v("w384_lp64", d=384, h=6, lp=64, xattn="flex128", compile_mode="default",
           note="d=384 h=6 Lp=64"),
        _v("w384_lp80", d=384, h=6, lp=80, xattn="flex128", compile_mode="default",
           note="d=384 h=6 Lp=80"),
        _v("w384_lp96", d=384, h=6, lp=96, xattn="flex128", compile_mode="default",
           note="d=384 h=6 Lp=96"),
        _v("w384_lp128", d=384, h=6, lp=128, xattn="flex128", compile_mode="default",
           note="d=384 h=6 Lp=128"),
        _v("w512_lp48", d=512, h=8, lp=48, xattn="flex128", compile_mode="default",
           note="d=512 h=8 Lp=48"),
        _v("w512_lp64", d=512, h=8, lp=64, xattn="flex128", compile_mode="default",
           note="d=512 h=8 Lp=64"),
        _v("w512_lp80", d=512, h=8, lp=80, xattn="flex128", compile_mode="default",
           note="d=512 h=8 Lp=80"),
        _v("w512_lp96", d=512, h=8, lp=96, xattn="flex128", compile_mode="default",
           note="d=512 h=8 Lp=96"),
        _v("w512_lp128", d=512, h=8, lp=128, xattn="flex128", compile_mode="default",
           note="d=512 h=8 Lp=128"),
        _v("w640_lp48", d=640, h=10, lp=48, xattn="flex128", compile_mode="default",
           note="d=640 h=10 Lp=48"),
        _v("w640_lp64", d=640, h=10, lp=64, xattn="flex128", compile_mode="default",
           note="d=640 h=10 Lp=64"),
        _v("w640_lp80", d=640, h=10, lp=80, xattn="flex128", compile_mode="default",
           note="d=640 h=10 Lp=80"),
        _v("w640_lp96", d=640, h=10, lp=96, xattn="flex128", compile_mode="default",
           note="d=640 h=10 Lp=96"),
        _v("w640_lp128", d=640, h=10, lp=128, xattn="flex128", compile_mode="default",
           note="d=640 h=10 Lp=128"),
        _v("w768_lp48", d=768, h=12, lp=48, xattn="flex128", compile_mode="default",
           note="d=768 h=12 Lp=48"),
        _v("w768_lp64", d=768, h=12, lp=64, xattn="flex128", compile_mode="default",
           note="d=768 h=12 Lp=64"),
        _v("w768_lp80", d=768, h=12, lp=80, xattn="flex128", compile_mode="default",
           note="d=768 h=12 Lp=80"),
        _v("w768_lp96", d=768, h=12, lp=96, xattn="flex128", compile_mode="default",
           note="d=768 h=12 Lp=96"),
        _v("w768_lp128", d=768, h=12, lp=128, xattn="flex128", compile_mode="default",
           note="d=768 h=12 Lp=128"),
    ],
    # ── batch5: the GPU knowledge base's own named open questions (references/gpu/OPEN.md).
    #
    # G-4 is the one it calls "the single largest uncontested speedup on the board": compile's win
    # was measured only at pilot / micro-32, and main-150M runs at micro-8, where launch-overhead
    # amortisation works differently. 6.19 -> 5.06 days if it holds. It also extends the flex128
    # cross-attention result to the tier that actually costs six days.
    "batch5_main": [
        _v("main_base", note="G-4: main-150M as shipped, micro-8"),
        _v("main_compile", compile_mode="default", note="G-4: does 1.20x survive at micro-8?"),
        _v("main_flex", xattn="flex128", compile_mode="default",
           note="G-4+: the full adopted stack at the tier that costs 6.19 days"),
    ],
    # KB finding 3: achieved copy bandwidth is 3,758 GB/s at a 64 MiB working set and 919 GB/s at
    # 128 MiB — a 4.09x cliff located exactly at the 72 MiB L2. SCMD's encoder activation is
    # 5.37 MB/example (pilot), so the working set crosses that cliff somewhere between micro-8 and
    # micro-32 and NOTHING has looked. If it bites, the micro-batch is not purely a VRAM knob and
    # GAP-M5-006 is choosing it on the wrong axis. Read examples/s and MFU, not ms/step.
    "batch5_l2": [
        _v("l2_mb4", xattn="flex128", compile_mode="default", note="~21 MB activation working set"),
        _v("l2_mb8", xattn="flex128", compile_mode="default", note="~43 MB — inside 72 MiB L2"),
        _v("l2_mb16", xattn="flex128", compile_mode="default", note="~86 MB — past the cliff"),
        _v("l2_mb32", xattn="flex128", compile_mode="default", note="~172 MB — shipped"),
    ],
    # G-5: the pilot peaks at 87% of the card and a 6-day run fragments. An OOM at hour 100 of 149
    # costs the run. Free to enable, untested.
    "batch5_alloc": [
        _v("alloc_default", xattn="flex128", compile_mode="default", note="G-5: allocator as shipped"),
        _v("alloc_expandable", xattn="flex128", compile_mode="default",
           env=(("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True"),),
           note="G-5: expandable_segments — peak and fragmentation"),
    ],
    # ── batch6: the encoder's padding, which the batch4 grid says is the biggest prize left.
    #
    # Normalised by memory positions the encoder runs at ~673k positions/s, and a PACKED encoder
    # would carry 128 + 64*34.483 = 2,336 positions instead of 5,248 — so the ceiling is ~2x on the
    # whole step, larger than everything found so far combined. `CEIL_pack35` measures that shape
    # directly (mem_len 2,368) instead of extrapolating it.
    #
    # And a control that is not a ceiling at all: every number in this campaign was taken on
    # `synthetic_batch`'s U[40, 80] lengths, whose FLOOR is above the corpus's 34.483 mean. The
    # dense path is indifferent to that, but flex128's BlockMask is not — it has been measured at
    # 75% slot fill against a corpus that is ~43% full, so its win is understated by an unknown
    # amount. `*_reallen` draws from S8b's committed coverage curve instead.
    "batch6_pack": [
        _v("compile", xattn="flex128", compile_mode="default", note="reference: U[40,80] lengths"),
        _v("flex_reallen", xattn="flex128", compile_mode="default", real_lens=True,
           note="same model, corpus_v2 lengths — NOT a ceiling, a corrected input"),
        _v("dense_reallen", compile_mode="default", real_lens=True,
           note="control: dense mask at corpus lengths (should be indifferent)"),
        _v("CEIL_pack35", lp=35, xattn="flex128", compile_mode="default", ceiling=True,
           note="!! packed-equivalent shape: mem_len 2,368 vs 5,248"),
        _v("CEIL_pack48", lp=48, xattn="flex128", compile_mode="default", ceiling=True,
           note="!! Lp=48 rung, for the curve"),
    ],
    # ── batch7: FP8 CEILING. Every row here changes what the model computes and none is adoptable.
    "batch7_fp8": [
        _v("compile", xattn="flex128", compile_mode="default", note="reference: the adopted stack"),
        _v("CEIL_fp8", fp8=True, xattn="flex128", compile_mode="default", ceiling=True,
           note="!! e4m3 all 3 GEMMs, scales=1.0, numerics UNCHECKED"),
        _v("CEIL_fp8_nc", fp8=True, ceiling=True, note="!! e4m3 uncompiled, dense mask"),
        _v("CEIL_fp8_naive", fp8=True, ceiling=True,
           note="!! e4m3, weight re-quantised per call — the cost of getting it wrong"),
        _v("bf16_nc", note="control: uncompiled bf16 dense, same micro-batch"),
    ],
    # ── batch8: WIDTH at fine granularity, hunting hardware thresholds. Two sub-sweeps, because
    # `d` and head dim cannot both be swept at once without confounding them.
    #
    #   8a holds head dim at exactly 64 — the value KB finding 11 says the co-design literature
    #   calls the point of no further benefit — so `d` moves in steps of 64 and `h` with it. It asks
    #   whether an ODD multiple of 64 (448, 576, 704) costs anything against an even one (512, 640,
    #   768), i.e. whether the 128-wide tensor-core tile shows up in the step.
    "batch8a_width": [
        _v(f"d{d}_h{d // 64}", d=d, h=d // 64, xattn="flex128", compile_mode="default",
           note=f"d={d} h={d // 64} head_dim=64" + (" (odd x64)" if (d // 64) % 2 else ""))
        for d in (384, 448, 512, 576, 640, 704, 768)
    ],
    #   8b holds `d` and moves the HEAD DIM off 64, which nothing in this repo has ever measured.
    #   SDPA and flash kernels are written for head dims 64 and 128; 56, 60, 68 and 72 are legal and
    #   may fall off a cliff. If they do, head dim is a hard constraint rather than a preference,
    #   and `[S9]`'s "head dimension 64" stops being a convention and becomes a requirement.
    "batch8b_headdim": [
        _v(f"hd{d // 8}", d=d, h=8, xattn="flex128", compile_mode="default",
           note=f"d={d} h=8 head_dim={d // 8}")
        for d in (448, 480, 512, 544, 576)
    ],
    # ── batch9: DISENTANGLING batch8b, which moved two variables and was read as one.
    #
    # batch8b swept d = 448,480,512,544,576 at h=8, so head_dim went 56,60,64,68,72 — but 480 and
    # 544 are ALSO the only two `d` off the 64-grid, and they carry the two largest penalties (19%,
    # 34%) while the on-grid rows with off-64 head dims cost 3.5% and 16%. Grid alignment and head
    # dim were confounded. These two sweeps hold one fixed while moving the other.
    #
    # 9a — PURE head_dim, `d` fixed and on-grid. Attention parameters are 4d^2 whatever `h` is, so
    # every row here has an IDENTICAL parameter count and MFU differences are pure kernel effects.
    "batch9a_headdim": [
        _v(f"d{d}_hd{d // h}", d=d, h=h, xattn="flex128", compile_mode="default",
           note=f"d={d} h={h} head_dim={d // h}" + ("  <- shipped" if (d, h) == (512, 8) else ""))
        # d=576/h=16 gives head_dim 36 = 4x9: a multiple of 4 but NOT of 8, at an ON-GRID `d`. It is
        # the only cell in this design that can test the 16-byte-load hypothesis, because 512's
        # divisors are all powers of two and so every head_dim it can produce is already a multiple
        # of 8. Without it 9a tests the hypothesis nowhere.
        for d, hs in ((512, (4, 8, 16, 32)), (576, (6, 8, 9, 12, 16, 24)))
        for h in hs
    ],
    # 9b — PURE grid alignment, head_dim pinned at 32 so it cannot vary. If `d` off the 64-grid is
    # what costs, 480 and 544 stay expensive here; if head_dim was the whole story, this is flat.
    "batch9b_grid": [
        _v(f"g{d}_hd32", d=d, h=d // 32, xattn="flex128", compile_mode="default",
           note=f"d={d} h={d // 32} head_dim=32" + ("" if d % 64 == 0 else "  <- OFF the 64-grid"))
        for d in (448, 480, 512, 544, 576)
    ],
    # 9c — WHERE does the penalty live? The worst case (d=544, head_dim 68) with the cross-attention
    # on flex vs the dense mask. If the gap tracks the reference pair's 1.25x, attention is innocent
    # and the cost is in the projections; if it collapses, it is the attention kernel.
    "batch9c_where": [
        _v("w544_flex", d=544, h=8, xattn="flex128", compile_mode="default", note="d=544 hd=68 flex"),
        _v("w544_dense", d=544, h=8, compile_mode="default", note="d=544 hd=68 dense mask"),
        _v("w512_flex", d=512, h=8, xattn="flex128", compile_mode="default", note="d=512 hd=64 flex"),
        _v("w512_dense", d=512, h=8, compile_mode="default", note="d=512 hd=64 dense mask"),
    ],
    # ── batch2: iso-parameter depth, F-9's own recipe (n_enc up, FFN narrowed). Pure geometry;
    # these are PRICED, not chosen — pass@1 decides, this only says what they cost.
    "batch2": [
        _v("baseline", note="4+6, ffn 4.0"),
        _v("enc6_ffn300", n_enc=6, ffn_mult=3.00, note="F-9 rung 1, params re-matched"),
        _v("enc8_ffn228", n_enc=8, ffn_mult=2.28, note="F-9 rung 2"),
        _v("enc10_ffn175", n_enc=10, ffn_mult=1.75, note="F-9 rung 3"),
        _v("enc12_ffn133", n_enc=12, ffn_mult=1.33, note="F-9 rung 4"),
        _v("d384_8_11", d=384, h=6, n_enc=8, n_dec=11, note="narrow-and-deep, ~20 layers at 47M"),
        _v("d384_12_8", d=384, h=6, n_enc=12, n_dec=8, note="narrow, encoder-heavy"),
    ],
    # ── batch3: the decoder/encoder depth split at roughly constant depth, and the width ladder.
    "batch3": [
        _v("baseline", note="4+6"),
        _v("split_5_5", n_enc=5, n_dec=5),
        _v("split_6_4", n_enc=6, n_dec=4, note="xu2021tradinglayers' 8-4 direction"),
        _v("split_3_7", n_enc=3, n_dec=7, note="the direction kasai2021deepshallow warns about"),
        _v("d640", d=640, h=10, n_enc=2, n_dec=4, note="wide-and-shallow at ~48M"),
    ],
}


# ══ FP8 — a CEILING, and the numerics are deliberately not checked ═══════════════════════════════
def _fp8_linear_cls(cached: bool = True):
    """`nn.Linear` with all three GEMMs in e4m3 via `torch._scaled_mm`. Returns the patch/unpatch.

    KB finding 10 measures e4m3 at **329.09 TFLOPS = 2.013x bf16** on this card *while keeping fp32
    accumulate* (NVIDIA mandates `CUBLAS_COMPUTE_32F` for FP8, so it already pays the GeForce
    half-rate penalty that caps bf16 at 164.7). Encoder projections are 60-66% of forward FLOPs.

    THIS IS A CEILING AND MUST NOT BE READ AS ANYTHING ELSE. Scales are fixed at 1.0 — no
    calibration, no amax history, no per-tensor tuning — so the arithmetic is wrong and only the
    *timing* is meaningful. The KB is explicit that FP8 must never ride on the R4 pair: a matched
    comparison cannot carry an unmeasured numerics change on one arm.

    All THREE GEMMs are converted (output, dgrad, wgrad), because doing only the forward would
    measure a third of the work and report it as the whole prize. `use_fast_accum` is left False:
    KB finding 10 measures it 10% SLOWER on this card, against its name.
    """
    import torch
    from torch import nn

    E4M3 = torch.float8_e4m3fn
    ONE = None

    def mm8(a, b_t):
        """`a @ b_t` in e4m3. `b_t` must already be column-major, which `_scaled_mm` requires."""
        nonlocal ONE
        if ONE is None:
            ONE = torch.ones((), dtype=torch.float32, device=a.device)
        out = torch._scaled_mm(a.to(E4M3), b_t.to(E4M3), scale_a=ONE, scale_b=ONE,
                               out_dtype=torch.bfloat16)
        return out[0] if isinstance(out, tuple) else out

    class Fn(torch.autograd.Function):
        @staticmethod
        def forward(ctx, x, w):                       # x (M,K)  w (N,K)
            ctx.save_for_backward(x, w)
            return mm8(x, w.t())                      # (M,K)@(K,N) -> (M,N)

        @staticmethod
        def backward(ctx, g):
            # `_scaled_mm` needs operand A row-major and operand B COLUMN-major, and the two
            # backward GEMMs need different things transposed. Spelled out because getting it wrong
            # produces "shapes cannot be multiplied" with two identical-looking shapes, which reads
            # like a reshape bug and is not one. `col(t)` is "same shape, column-major".
            x, w = ctx.saved_tensors                   # x (M,K)   w (N,K)
            g = g.contiguous()                         # g (M,N)

            def col(t):                                # (P,Q) row-major -> (P,Q) stride (1,P)
                return t.t().contiguous().t()

            gx = mm8(g, col(w))                        # (M,N) @ (N,K) -> (M,K)
            gw = mm8(g.t().contiguous(), col(x))       # (N,M) @ (M,K) -> (N,K)
            return gx, gw

    class FnC(torch.autograd.Function):
        """Same three GEMMs, with the weight's two layouts supplied rather than rebuilt per call."""

        @staticmethod
        def forward(ctx, x, w, wb, wb_col):
            ctx.save_for_backward(x, wb_col)
            ctx.wb = wb
            return mm8(x, wb.t())

        @staticmethod
        def backward(ctx, g):
            x, wb_col = ctx.saved_tensors
            g = g.contiguous()
            gx = mm8(g, wb_col)
            gw = mm8(g.t().contiguous(), x.t().contiguous().t())
            return gx, gw, None, None

    orig = nn.Linear.forward

    def fwd(self, x):
        # 16-alignment is a hard `_scaled_mm` requirement; anything else keeps the bf16 path, and
        # the row records how much of the model was actually converted.
        if self.weight.shape[0] % 16 or self.weight.shape[1] % 16 or self.bias is not None:
            return orig(self, x)
        sh = x.shape
        y = Fn.apply(x.reshape(-1, sh[-1]).to(torch.bfloat16), self.weight.to(torch.bfloat16))
        return y.reshape(*sh[:-1], y.shape[-1])

    def fwd_cached(self, x):
        """As `fwd`, but the weight's e4m3 cast and its column-major copy are hoisted out.

        The naive path re-quantises the weight and re-transposes it on every call. A real FP8
        implementation does not: the weight changes once per optimiser step, not once per layer
        call, and TransformerEngine-style trainers keep both layouts resident. Hoisting them is what
        separates "FP8 is slow" from "this loop is slow", and the difference is the whole point of
        running the variant. The ACTIVATION transpose in `gw` stays, because it is genuinely
        per-step and every real FP8 trainer pays it — which is a large part of why published
        end-to-end FP8 gains are well below the raw GEMM ratio.
        """
        if self.weight.shape[0] % 16 or self.weight.shape[1] % 16 or self.bias is not None:
            return orig(self, x)
        w = self.weight
        cache = getattr(self, "_fp8_cache", None)
        if cache is None or cache[0] is not w._version:
            wb = w.detach().to(torch.bfloat16)
            self._fp8_cache = (w._version, wb, wb.t().contiguous().t())
            cache = self._fp8_cache
        sh = x.shape
        y = FnC.apply(x.reshape(-1, sh[-1]).to(torch.bfloat16), w, cache[1], cache[2])
        return y.reshape(*sh[:-1], y.shape[-1])

    nn.Linear.forward = fwd_cached if cached else fwd  # type: ignore[method-assign]
    return lambda: setattr(nn.Linear, "forward", orig)


# ══ the corpus's real premise-length distribution ════════════════════════════════════════════════
#: S8b's committed `lp_ladder` coverage curve IS the CDF of rendered premise length over the mixed
#: SOURCE/pp_type population (CLAUDE.md, ms16k [m]): the fraction of premises "fitting" within `Lp`
#: is the fraction shorter than it. Reproduced here as (length, cumulative fraction) so a benchmark
#: can draw the lengths the corpus actually has.
_LEN_CDF: Final = ((0, 0.0), (32, .512), (40, .687), (48, .794), (56, .858),
                   (64, .899), (80, .944), (96, .964), (112, .976), (128, .983), (256, 1.0))


def real_premise_lens(shape: tuple[int, ...], lp: int, seed: int, device: str):
    """Sample premise lengths from S8b's curve, clamped to `Lp`. Mean ~32.7 at `Lp = 80`.

    WHY THIS MATTERS AND IS NOT COSMETIC. `synthetic_batch` draws `premise_len ~ U[Lp//2, Lp]`,
    i.e. U[40, 80] with mean 60 — a FLOOR that sits above the corpus's 34.483-token mean [m]. Every
    padding-sensitive measurement taken on it is therefore conservative, and the sparsity-exploiting
    variants (flex128's BlockMask) are penalised the most: they were measured at 75% slot fill
    against a corpus that is ~43% full. The dense path does not care, so this changes the
    COMPARISON, not just the numbers.
    """
    import torch

    g = torch.Generator(device="cpu").manual_seed(seed)
    u = torch.rand(shape, generator=g)
    xs = torch.tensor([c for _, c in _LEN_CDF])
    ys = torch.tensor([float(v) for v, _ in _LEN_CDF])
    idx = torch.searchsorted(xs, u.clamp(0, 1 - 1e-9), right=True).clamp(1, len(xs) - 1)
    x0, x1 = xs[idx - 1], xs[idx]
    y0, y1 = ys[idx - 1], ys[idx]
    lens = y0 + (u - x0) / (x1 - x0).clamp_min(1e-12) * (y1 - y0)
    return lens.round().clamp(1, lp).long().to(device)


# ══ FLOPs ════════════════════════════════════════════════════════════════════════════════════════
def flops_fwd(cfg: Any, ffn_mult: float = 4.0) -> float:
    """Forward FLOPs per example, with the FFN multiplier free.

    `scmd.train.run.flops_per_example` is the authority and hardcodes `mult = 4` inside its `12·d²`
    and `14·d²` constants. This generalises it rather than replacing it, and `_check_flops_agree`
    asserts the two produce the same number at `mult = 4` — so this is not a second unverified
    implementation of the project's own FLOP count.
    """
    d, dd = int(cfg.d), int(cfg.d) ** 2
    lt, ly, lp, k = int(cfg.lt), int(cfg.ly), int(cfg.lp), int(cfg.k_max)
    mem = lt + k * lp
    ne, nd, v, m = int(cfg.n_enc), int(cfg.n_dec), int(cfg.vocab_size), float(ffn_mult)
    return (2.0 * (4 + 2 * m) * dd * mem * ne                    # enc_proj  (attn 4d² + ffn 2m·d²)
            + 4.0 * d * (lt * lt + k * lp * lp) * ne             # enc_attn
            + 2.0 * ((6 + 2 * m) * dd * ly + 2 * dd * mem) * nd  # dec_proj  (+ cross K/V over mem)
            + 4.0 * ly * ly * d * nd                             # dec_self_attn
            + 4.0 * ly * mem * d * nd                            # dec_cross_attn
            + 2.0 * d * v * ly + 2.0 * dd * (2 * ly + k) + 2.0 * ly * k * d)   # out_head


def _check_flops_agree(cfg: Any) -> None:
    from scmd.train.run import flops_per_example
    ref = flops_per_example(cfg)
    mine = flops_fwd(cfg, 4.0)
    got = sum(v for k, v in ref.as_dict().items()
              if k in ("enc_proj", "enc_attn", "dec_proj", "dec_self_attn", "dec_cross_attn",
                       "out_head"))
    if abs(mine - got) / got > 1e-12:
        raise AssertionError(f"local FLOP count disagrees with run.flops_per_example: "
                             f"{mine:.6g} vs {got:.6g}")


# ══ the card must be OURS, and it must be steady ═══════════════════════════════════════════════════
def gpu_procs(exclude_self: bool = True) -> list[tuple[int, str, str]]:
    """Compute processes currently holding GPU memory, from `nvidia-smi`."""
    import os
    import subprocess
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-compute-apps=pid,process_name,used_memory",
             "--format=csv,noheader"], capture_output=True, text=True, timeout=15).stdout
    except Exception:                                              # noqa: BLE001
        return []
    # The PARENT is excluded too, not just self: with `--isolate` the parent has already built a
    # CUDA context (measuring the peak at 8192^2) and holds ~0.5 GB for the whole sweep, so a child
    # that only excluded itself would flag its own launcher as contention on every single row.
    mine = {os.getpid(), os.getppid()} if exclude_self else set()
    rows = []
    for ln in out.splitlines():
        parts = [c.strip() for c in ln.split(",")]
        if len(parts) >= 3 and parts[0].isdigit():
            pid = int(parts[0])
            if pid in mine:
                continue
            rows.append((pid, parts[1], parts[2]))
    return rows


def gpu_telemetry() -> dict[str, Any]:
    """SM clock, temperature, power and throttle reasons — one sample."""
    import subprocess
    q = ("clocks.sm,clocks.max.sm,temperature.gpu,power.draw,power.limit,"
         "utilization.gpu,clocks_throttle_reasons.active")
    try:
        out = subprocess.run(["nvidia-smi", f"--query-gpu={q}", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=15).stdout.strip()
        f = [c.strip() for c in out.split(",")]
        return {"sm_mhz": int(f[0]), "sm_max_mhz": int(f[1]), "temp_c": int(f[2]),
                "power_w": float(f[3]), "power_limit_w": float(f[4]), "util_pct": int(f[5]),
                "throttle": f[6]}
    except Exception:                                              # noqa: BLE001
        return {}


# ══ host / peak ══════════════════════════════════════════════════════════════════════════════════
def measure_peak_tflops(iters: int = 20, n: int = 8192) -> float:
    """Dense bf16 GEMM at 8192², the same way node1's 161.4 was taken (§2.1 [m])."""
    import torch
    a = torch.randn(n, n, device="cuda", dtype=torch.bfloat16)
    b = torch.randn(n, n, device="cuda", dtype=torch.bfloat16)
    for _ in range(3):
        a @ b
    torch.cuda.synchronize()
    t0 = time.perf_counter()
    for _ in range(iters):
        a @ b
    torch.cuda.synchronize()
    el = (time.perf_counter() - t0) / iters
    del a, b
    torch.cuda.empty_cache()
    return 2.0 * n ** 3 / el / 1e12


def host_info() -> dict[str, Any]:
    import torch
    p = torch.cuda.get_device_properties(0)
    return {"host": socket.gethostname(), "gpu": p.name, "vram_gb": round(p.total_memory / 1e9, 3),
            "sm_count": p.multi_processor_count, "torch": torch.__version__,
            "cuda": torch.version.cuda, "python": platform.python_version()}


# ══ one variant ══════════════════════════════════════════════════════════════════════════════════
def build(var: Variant, tier: str):
    """Construct the model for a variant. FFN patch goes on before construction, off after."""
    import scmd.model.layers as L
    from scmd.model.scmd import Scmd, ScmdConfig

    base = dict(vocab_size=16384, d=512, h=8, n_enc=4, n_dec=6) if tier == "pilot" else \
        dict(vocab_size=32768, d=768, h=12, n_enc=6, n_dec=8)
    cfg = ScmdConfig(**{**base, **var.cfg})

    orig = L.FeedForward.__init__
    if var.ffn_mult != 4.0:
        def patched(self, d: int, mult: int = 4, _m: float = var.ffn_mult, _o=orig) -> None:
            # `mult` is an int in the shipped signature and the sweep needs fractional widths, so
            # the two Linears are rebuilt at the real hidden size after the normal construction.
            import torch.nn as nn
            _o(self, d, mult)
            hid = int(round(_m * d))
            self.f1 = nn.Linear(d, hid, bias=False)
            self.f2 = nn.Linear(hid, d, bias=False)
        L.FeedForward.__init__ = patched          # type: ignore[method-assign]
    try:
        model = Scmd(cfg)
    finally:
        L.FeedForward.__init__ = orig             # type: ignore[method-assign]
    return model, cfg


def _install_patches(var: Variant, cfg: Any):
    """Install a variant's monkeypatches; return a callable that removes them.

    Extracted from `run_variant` so `equiv_check` exercises the SAME patches the benchmark times.
    Two functions installing "the same" patch separately is how a fast path and a checked path
    drift apart, and the whole value of the check is that they cannot.
    """
    import scmd.model.layers as L

    # CEILING: bypass the padding masks at the kernel boundary. Setting `premise_len = Lp` is NOT
    # enough — `_sdpa_mask` still materialises an all-True bool tensor and a materialised
    # `attn_mask` is precisely what disqualifies the flash backend. So the mask construction itself
    # is what has to go, and this is the measurement of what that would be worth.
    import scmd.model.layers as L
    orig_mask = L._sdpa_mask
    if var.drop_masks:
        # The call site is identifiable from `k_len` alone and nothing else needs to know: cross-
        # attention is the only site whose keys are the `Lt + K*Lp` memory, decoder self-attention
        # passes no mask at all, so everything else is encoder self-attention (target `Lt` or
        # premise `Lp`). Splitting the ceiling this way is what says WHICH kernel to write.
        _mem, _which = cfg.mem_len, var.drop_masks

        def no_mask(kpm, *, causal, q_len, k_len, device, _o=orig_mask):
            if causal:                                  # the AR arm still needs its triangle
                return _o(None, causal=True, q_len=q_len, k_len=k_len, device=device)
            site = "dec" if k_len == _mem else "enc"
            if _which in ("all", site):
                return None, None
            return _o(kpm, causal=causal, q_len=q_len, k_len=k_len, device=device)
        L._sdpa_mask = no_mask                          # type: ignore[assignment]

    # ── FlexAttention for the cross-attention only ───────────────────────────────────────────────
    # The BlockMask is built ONCE PER STEP and shared across all `n_dec` decoder layers, which is
    # what a real implementation would do: the memory mask does not change between layers. Building
    # it per layer would price a cost no sane version pays; caching it across steps would hide a
    # cost every version pays. `_XA` carries it from the step function into the patched forward,
    # because the mask is assembled inside `encode()` and is not otherwise reachable from here.
    orig_fwd = L.MultiHeadAttention.forward
    _bs = 0
    if var.xattn:
        from torch.nn.attention.flex_attention import create_block_mask, flex_attention
        _bs = _XA["bs"] = int(var.xattn.removeprefix("flex"))
        # BLOCK_N (forward) and BLOCK_N1 (backward) walk the KV axis and must divide the KV mask
        # block. Everything on the Q side already divides 128 at its default.
        _XA["kopts"] = None if _bs >= 128 else {"BLOCK_N": _bs, "BLOCK_N1": _bs}

        # `block_mask=None` is accepted and IGNORED. The shipped `MultiHeadAttention.forward` grew
        # that keyword when this measurement was ported into `scmd/model/` — `DecoderLayer` now
        # passes it unconditionally — so a patch whose signature does not accept it dies with a
        # TypeError on the first cross-attention call. It is ignored rather than honoured because
        # this patch IS the reference implementation of the same thing: `_XA["bm"]` is the mask the
        # sweep built, and reading the model's would measure the port instead of the patch.
        def flex_fwd(self, x, *, mem=None, key_padding_mask, block_mask=None, _o=orig_fwd):
            if not self.cross or _XA.get("bm") is None:
                return _o(self, x, mem=mem, key_padding_mask=key_padding_mask)
            b_, t_, c_ = x.shape
            s_, hh = mem.shape[1], self.h
            q = self.q(x).view(b_, t_, hh, c_ // hh).transpose(1, 2)
            k, v = self.kv(mem).split(c_, dim=2)
            k = k.view(b_, s_, hh, c_ // hh).transpose(1, 2)
            v = v.view(b_, s_, hh, c_ // hh).transpose(1, 2)
            y = flex_attention(q, k, v, block_mask=_XA["bm"], kernel_options=_XA["kopts"])
            return self.o(y.transpose(1, 2).reshape(b_, t_, c_))

        L.MultiHeadAttention.forward = flex_fwd         # type: ignore[method-assign]

    def undo() -> None:
        L._sdpa_mask = orig_mask                        # type: ignore[assignment]
        L.MultiHeadAttention.forward = orig_fwd         # type: ignore[method-assign]
        _XA["bm"] = None

    return undo


def run_variant(var: Variant, *, tier: str, micro: int | str, iters: int, warmup: int,
                peak_tflops: float, n_examples: int) -> dict[str, Any]:
    import torch
    import torch.nn.functional as F
    from scmd.model.cli import synthetic_batch

    if var.matmul_prec:
        torch.set_float32_matmul_precision(var.matmul_prec)
    else:
        torch.set_float32_matmul_precision("highest")

    model, cfg = build(var, tier)
    n_params = sum(p.numel() for p in model.parameters())
    if var.ffn_mult == 4.0:
        _check_flops_agree(cfg)
    fl = flops_fwd(cfg, var.ffn_mult)
    model = model.to("cuda").train()

    runner: Any = model
    if var.compile_mode:
        runner = torch.compile(model, mode=var.compile_mode)

    # The ladder starts at 32, not 64: every rung that OOMs under `torch.compile` has already paid
    # a full compilation for a shape it will never use, and nothing in the grid fits at 64.
    ladder = (32, 16, 8, 4, 2, 1) if micro == "auto" else (int(micro),)
    ctx = None
    if var.sdpa:
        from torch.nn.attention import SDPBackend, sdpa_kernel
        names = {"flash": SDPBackend.FLASH_ATTENTION, "mem_eff": SDPBackend.EFFICIENT_ATTENTION,
                 "math": SDPBackend.MATH}
        ctx = sdpa_kernel([names[s] for s in var.sdpa])

    undo_patches = _install_patches(var, cfg)
    undo_fp8 = _fp8_linear_cls(cached=("naive" not in var.name)) if var.fp8 \
        else (lambda: None)

    try:
        last_err = ""
        for b in ladder:
            try:
                torch.cuda.empty_cache()
                torch.cuda.reset_peak_memory_stats()
                batch = synthetic_batch(cfg, examples=b, seed=0, device="cuda")
                if var.real_lens:
                    batch["premise_len"] = real_premise_lens((b, cfg.k_max), cfg.lp, 0, "cuda")
                    batch["premise_mask"] = batch["premise_len"] > 0
                labels = torch.randint(0, cfg.out_dim, (b, cfg.ly), device="cuda")
                opt: Any = torch.optim.AdamW(model.parameters(), lr=3e-4, fused=True)

                def build_block_mask() -> None:
                    """One `create_block_mask` per step, from the mask `encode()` will build."""
                    if not var.xattn:
                        return
                    from torch.nn.attention.flex_attention import create_block_mask
                    tok = (torch.arange(cfg.lp, device="cuda")[None, None, :]
                           < batch["premise_len"][:, :, None])
                    mm = torch.cat([batch["target_mask"],
                                    tok.reshape(b, cfg.k_max * cfg.lp)], dim=1)

                    def mask_mod(bi, hi, qi, ki):
                        return mm[bi, ki]

                    # Q blocks stay at 128 and only the MEMORY axis gets the swept size: the
                    # sparsity is entirely on the key side (`Ly = 384 = 3 x 128` is dense), and a
                    # narrow Q block would just make the kernel worse for no sparsity gain.
                    # FlexAttention's Triton kernel additionally requires each mask block to be
                    # divisible by its own BLOCK_M/BLOCK_N, whose defaults are 128 — so a 32- or
                    # 64-wide KV block must carry matching `kernel_options` or Inductor refuses to
                    # lower it (smoke-caught, 2026-08-03).
                    _XA["bm"] = create_block_mask(mask_mod, b, None, cfg.ly, cfg.mem_len,
                                                  device="cuda", BLOCK_SIZE=(128, _XA["bs"]))

                def step() -> None:
                    build_block_mask()
                    with torch.autocast("cuda", dtype=torch.bfloat16):
                        logits = runner(batch["target"], batch["premise"], batch["y_noisy"],
                                        target_mask=batch["target_mask"],
                                        premise_len=batch["premise_len"],
                                        premise_mask=batch["premise_mask"])
                        loss = F.cross_entropy(logits.reshape(-1, cfg.out_dim).float(),
                                               labels.reshape(-1))
                    loss.backward()
                    opt.step()
                    opt.zero_grad(set_to_none=True)

                if ctx is not None:
                    ctx.__enter__()
                tel_before = gpu_telemetry()
                try:
                    for _ in range(warmup):
                        step()
                    torch.cuda.synchronize()
                    # three repeats so the spread is visible; the median is what the table reports.
                    reps = []
                    for _ in range(3):
                        t0 = time.perf_counter()
                        for _ in range(iters):
                            step()
                        torch.cuda.synchronize()
                        reps.append((time.perf_counter() - t0) / iters)
                finally:
                    if ctx is not None:
                        ctx.__exit__(None, None, None)

                tel_after = gpu_telemetry()
                reps_in_order = list(reps)      # G-1 needs the ORDER; the median needs the sort
                reps.sort()
                el = reps[1]
                spread = (reps[2] - reps[0]) / el
                peak = torch.cuda.max_memory_allocated() / 1e9
                del opt, batch, labels
                torch.cuda.empty_cache()
                achieved = fl * 3 * b / el / 1e12
                return {"name": var.name, "ok": True, "ceiling": var.ceiling, "micro": b,
                        "params_m": n_params / 1e6, "ms_step": el * 1e3, "steps_s": 1.0 / el,
                        "examples_s": b / el, "gflop_step": fl * 3 * b / 1e9, "tflops": achieved,
                        "mfu": achieved / peak_tflops, "peak_vram_gb": peak, "spread": spread,
                        "epochs_day": 86400.0 / (n_examples / (b / el)),
                        "ffn_mult": var.ffn_mult, "compile": var.compile_mode,
                        "matmul_prec": var.matmul_prec, "sdpa": var.sdpa, "note": var.note,
                    "reps_ms": [r * 1e3 for r in reps_in_order],
                    "drift": (reps_in_order[-1] / reps_in_order[0]) if reps_in_order[0] else 0.0,
                    "tel_before": tel_before, "tel_after": tel_after,
                    "sm_mhz": tel_after.get("sm_mhz"), "temp_c": tel_after.get("temp_c"),
                    "throttle": tel_after.get("throttle"),
                    "foreign_procs": gpu_procs()}
            except torch.OutOfMemoryError:
                last_err = f"OOM at micro={b}"
                torch.cuda.empty_cache()
                continue
            except Exception as exc:                              # noqa: BLE001
                last_err = f"{type(exc).__name__}: {exc}"[:160]
                torch.cuda.empty_cache()
                # NOT EVERY OUT-OF-MEMORY IS A `torch.OutOfMemoryError`. Under `torch.compile` a
                # too-large shape surfaces as `InductorError: RuntimeError: No valid triton configs.
                # OutOfMemoryError: out of resource ...` — Triton failing to fit a kernel's working
                # set in shared memory or registers, raised at LOWERING time, wrapped twice. It is
                # still "this batch does not fit", so the ladder must step down rather than record
                # the whole geometry as broken. (d=768/Lp=128 at micro-32, node1 2026-08-03.)
                if any(t in str(exc) for t in ("out of resource", "OutOfMemory",
                                               "out of memory", "No valid triton configs")):
                    continue
                break
    finally:
        undo_patches()
        undo_fp8()
    return {"name": var.name, "ok": False, "ceiling": var.ceiling, "params_m": n_params / 1e6,
            "error": last_err, "note": var.note}


# ══ G-1: does a TRAINING STEP decay the way a back-to-back GEMM does? ════════════════════════════
def sustained(var: Variant, *, tier: str, micro: int, minutes: float,
              window: int = 50) -> dict[str, Any]:
    """Run one config continuously and report the drift, in windows of `window` steps.

    `references/gpu/OPEN.md` G-1 states the experiment exactly: "run the pilot config for 30 minutes
    on an idle card, logging ms/step, and compare the first 50 steps to the last 50." Its GEMM half
    is settled at `sustained/burst = 0.9506` over 420 s, and it says plainly that a back-to-back
    8192^2 GEMM is a HARDER duty cycle than a training step -- optimiser work, launch gaps and
    memory-bound epilogues all lower average power -- so 4.9% is an upper bound on what a real run
    loses, not an estimate of it. This measures the thing R4's calendar actually rests on.

    Windowed rather than first/last only, because a monotone settle and a mid-run excursion are
    different failures and the KB's own finding 2 is that a shared card imitates a thermal curve.
    Telemetry travels with every window so that reading stays available afterwards.
    """
    import torch
    import torch.nn.functional as F
    from scmd.model.cli import synthetic_batch

    model, cfg = build(var, tier)
    model = model.to("cuda").train()
    runner: Any = torch.compile(model, mode=var.compile_mode) if var.compile_mode else model
    undo = _install_patches(var, cfg)
    try:
        batch = synthetic_batch(cfg, examples=micro, seed=0, device="cuda")
        labels = torch.randint(0, cfg.out_dim, (micro, cfg.ly), device="cuda")
        opt: Any = torch.optim.AdamW(model.parameters(), lr=3e-4, fused=True)

        def step() -> None:
            if var.xattn:
                from torch.nn.attention.flex_attention import create_block_mask
                tok = (torch.arange(cfg.lp, device="cuda")[None, None, :]
                       < batch["premise_len"][:, :, None])
                mm = torch.cat([batch["target_mask"],
                                tok.reshape(micro, cfg.k_max * cfg.lp)], dim=1)
                _XA["bm"] = create_block_mask(lambda b, h, q, kk: mm[b, kk], micro, None,
                                              cfg.ly, cfg.mem_len, device="cuda",
                                              BLOCK_SIZE=(128, _XA["bs"]))
            with torch.autocast("cuda", dtype=torch.bfloat16):
                logits = runner(batch["target"], batch["premise"], batch["y_noisy"],
                                target_mask=batch["target_mask"],
                                premise_len=batch["premise_len"],
                                premise_mask=batch["premise_mask"])
                loss = F.cross_entropy(logits.reshape(-1, cfg.out_dim).float(),
                                       labels.reshape(-1))
            loss.backward()
            opt.step()
            opt.zero_grad(set_to_none=True)

        for _ in range(10):
            step()
        torch.cuda.synchronize()

        deadline, wins = minutes * 60.0, []
        t_start = time.perf_counter()
        while time.perf_counter() - t_start < deadline:
            t0 = time.perf_counter()
            for _ in range(window):
                step()
            torch.cuda.synchronize()
            ms = (time.perf_counter() - t0) / window * 1e3
            wins.append({"t_s": round(time.perf_counter() - t_start, 1), "ms": ms,
                         **gpu_telemetry(), "foreign": gpu_procs()})
        first, last = wins[0]["ms"], wins[-1]["ms"]
        return {"name": var.name, "tier": tier, "micro": micro, "minutes": minutes,
                "windows": wins, "n_windows": len(wins), "window_steps": window,
                "first_ms": first, "last_ms": last, "drift": last / first,
                "sustained_over_burst": first / last,
                "best_ms": min(w["ms"] for w in wins), "worst_ms": max(w["ms"] for w in wins),
                "contended": any(w["foreign"] for w in wins), **host_info()}
    finally:
        undo()


# ══ the head_dim effect, WITHOUT a model around it ═══════════════════════════════════════════════
def sdpa_sweep(*, d: int = 576, examples: int = 16, k: int = 64, lp: int = 80,
               ly: int = 384, iters: int = 30) -> list[dict[str, Any]]:
    """SDPA alone at SCMD's two self-attention shapes, sweeping head_dim at fixed `d`.

    K1d leaves one thing unexplained: head_dim 56 costs 3.5% and 72 costs 16.3% in the full step,
    despite the same divisibility class. A full step confounds that with everything else in the
    model. This is the same `d`, the same total attention work, and nothing but `F.sdpa` — so if the
    pattern reproduces here it IS the attention kernel, and if it does not, the model sweep was
    measuring something else.
    """
    import torch
    import torch.nn.functional as F

    out = []
    hds = [hd for hd in (16, 18, 24, 32, 36, 48, 64, 72, 96, 144, 192) if d % hd == 0]
    for hd in hds:
        h = d // hd
        row: dict[str, Any] = {"head_dim": hd, "heads": h, "d": d,
                               "div8": hd % 8 == 0, "div16": hd % 16 == 0}
        for site, (b, s_len) in (("enc", (examples * k, lp)), ("dec_self", (examples, ly))):
            q = torch.randn(b, h, s_len, hd, device="cuda", dtype=torch.bfloat16,
                            requires_grad=True)
            kk = torch.randn_like(q, requires_grad=True)
            v = torch.randn_like(q, requires_grad=True)
            # the encoder is the site that carries a key-padding mask in the shipped model
            m = (torch.rand(b, 1, 1, s_len, device="cuda") > 0.4) if site == "enc" else None
            g = torch.randn(b, h, s_len, hd, device="cuda", dtype=torch.bfloat16)

            def one() -> None:
                y = F.scaled_dot_product_attention(q, kk, v, attn_mask=m)
                y.backward(g, retain_graph=True)

            for _ in range(5):
                one()
            torch.cuda.synchronize()
            t0 = time.perf_counter()
            for _ in range(iters):
                one()
            torch.cuda.synchronize()
            row[f"{site}_ms"] = (time.perf_counter() - t0) / iters * 1e3
            del q, kk, v, g
            torch.cuda.empty_cache()
        out.append(row)
    return out


# ══ equivalence: is the variant the SAME FUNCTION? ══════════════════════════════════════════════
def equiv_check(var: Variant, *, tier: str, examples: int = 4) -> dict[str, Any]:
    """Shipped path vs variant path on one seeded batch, in fp32. The gate on adoption.

    A speed-up is not a result until this passes: `[S9.thresholds].perm_rel_err_fp32_max` is 1e-5
    and that is the bar the project already defends for "same model, different reduction order".
    Run in fp32 rather than under bf16 autocast, because a bf16 comparison cannot resolve 1e-5 and
    would pass anything.

    Two things are checked, not one. The output must match; and PERMUTATION INVARIANCE must survive
    the new path, because §5.1 is the architecture's central structural claim and a cross-attention
    rewrite is exactly the kind of change that could quietly break it while the loss still falls.
    """
    import torch
    from scmd.model.cli import synthetic_batch

    model, cfg = build(var, tier)
    model = model.to("cuda").eval()
    batch = synthetic_batch(cfg, examples=examples, seed=7, device="cuda")

    def fwd() -> Any:
        with torch.no_grad():
            return model(batch["target"], batch["premise"], batch["y_noisy"],
                         target_mask=batch["target_mask"], premise_len=batch["premise_len"],
                         premise_mask=batch["premise_mask"]).to(torch.float64)

    ref = fwd()
    undo = _install_patches(var, cfg)
    try:
        # The variant's BlockMask is normally built by the benchmark's step function. Without this
        # the patched forward falls through to the shipped path and the check compares the shipped
        # path to ITSELF — which reports a flawless 0.000e+00 and verifies nothing. That is what
        # this check did on its first run (2026-08-03); a zero here means "not exercised", never
        # "perfect".
        if var.xattn:
            from torch.nn.attention.flex_attention import create_block_mask
            tok = (torch.arange(cfg.lp, device="cuda")[None, None, :]
                   < batch["premise_len"][:, :, None])
            mm = torch.cat([batch["target_mask"],
                            tok.reshape(examples, cfg.k_max * cfg.lp)], dim=1)
            _XA["bm"] = create_block_mask(lambda bi, hi, qi, ki: mm[bi, ki], examples, None,
                                          cfg.ly, cfg.mem_len, device="cuda",
                                          BLOCK_SIZE=(128, _XA["bs"]))
        got = fwd()
        # permutation invariance UNDER THE VARIANT PATH: reverse the slot order, re-run, compare.
        perm = torch.arange(cfg.k_max - 1, -1, -1, device="cuda")
        if var.xattn:
            mmp = torch.cat([batch["target_mask"],
                             tok[:, perm].reshape(examples, cfg.k_max * cfg.lp)], dim=1)
            _XA["bm"] = create_block_mask(lambda bi, hi, qi, ki: mmp[bi, ki], examples, None,
                                          cfg.ly, cfg.mem_len, device="cuda",
                                          BLOCK_SIZE=(128, _XA["bs"]))
        # A target pointer (corpus_v5c) follows its slot: reversal is its own inverse.
        vt = cfg.vocab_size
        tgt_p = torch.where(batch["target"] >= vt,
                            vt + (cfg.k_max - 1 - (batch["target"] - vt).clamp(min=0)),
                            batch["target"])
        with torch.no_grad():
            permuted = model(tgt_p, batch["premise"][:, perm], batch["y_noisy"],
                             target_mask=batch["target_mask"],
                             premise_len=batch["premise_len"][:, perm],
                             premise_mask=batch["premise_mask"][:, perm]).to(torch.float64)
        # The output is invariant on the VOCAB half and EQUIVARIANT on the pointer half — slot i's
        # pointer logit moves with slot i. Comparing the raw tensors makes an exactly-correct model
        # look catastrophically broken (measured 3.4e+04 before this was fixed), so the pointer half
        # is un-permuted before the comparison and both halves are then required to match.
        vsz = cfg.vocab_size
        permuted = torch.cat([permuted[..., :vsz], permuted[..., vsz:][..., perm]], dim=-1)
    finally:
        undo()

    # `apply_output_constraints` pins the <mask> logit to -inf on every position, so the output
    # legitimately contains non-finite entries and a raw difference is `inf - inf = NaN`. Compare on
    # the finite support, and check the non-finite PATTERN separately: preserving exactly which
    # logits are -inf is part of being the same function, and is the S10 constraint the objective
    # depends on. (Found by running this check, 2026-08-03.)
    # THE METRIC IS S9's, TRANSCRIBED, NOT INVENTED. `scmd/model/cli.py:199` defines
    #     rel_err = max|got - ref| / max(|ref_vocab|_max, |ref_ptr|_max)
    # i.e. a max absolute error normalised by a GLOBAL reference scale — not an elementwise ratio.
    # The distinction is not cosmetic: an elementwise ratio divides by logits that are near zero and
    # reports 3.7e+01 for a path whose worst absolute disagreement is 1.8e-05 on a scale of 2.07.
    # Using the project's own definition is also what makes the 1e-5 bar mean what `[S9.thresholds]`
    # calibrated it to mean.
    vsz = cfg.vocab_size

    def rel_to(a: Any, b: Any) -> tuple[float, float]:
        fa, fb = torch.isfinite(a), torch.isfinite(b)
        mm_ = fa & fb
        worst = float((b[mm_] - a[mm_]).abs().max())
        sv = float(a[..., :vsz][fa[..., :vsz]].abs().max())
        sp = float(a[..., vsz:][fa[..., vsz:]].abs().max())
        den = max(sv, sp)
        return (worst / den if den else worst), worst

    fin_ref, fin_got = torch.isfinite(ref), torch.isfinite(got)
    pattern_ok = bool((fin_ref == fin_got).all())
    m = fin_ref & fin_got
    rel, abs_err = rel_to(ref, got)
    perm_rel, _ = rel_to(got, permuted)
    return {"name": var.name, "rel_err_max": rel, "perm_rel_err_max": perm_rel,
            "abs_err_max": abs_err,
            "ref_absmax": ref[m].abs().max().item(),
            "nonfinite_pattern_identical": pattern_ok,
            "n_nonfinite": int((~fin_ref).sum()), "n_compared": int(m.sum()),
            "passes_1e-5": rel <= 1e-5 and pattern_ok,
            "perm_passes_1e-5": perm_rel <= 1e-5}


# ══ table ════════════════════════════════════════════════════════════════════════════════════════
def render(rows: list[dict[str, Any]], info: dict[str, Any], peak: float) -> str:
    ok = [r for r in rows if r.get("ok")]
    base = next((r for r in ok if r["name"] == "baseline"), ok[0] if ok else None)
    out = [f"host {info['host']} · {info['gpu']} · {info['sm_count']} SM · {info['vram_gb']} GB · "
           f"torch {info['torch']}+cu{info['cuda']} · measured peak {peak:.1f} TFLOPS bf16", ""]
    hdr = (f"{'variant':22s} {'par M':>7s} {'mb':>3s} {'ms/step':>9s} {'steps/s':>8s} "
           f"{'MFU':>6s} {'VRAM':>6s} {'SM':>6s} {'°C':>4s} {'vs base':>8s}  note")
    out += [hdr, "─" * len(hdr)]
    for r in sorted(ok, key=lambda r: r["ms_step"]):
        rel = f"{base['ms_step'] / r['ms_step']:.3f}x" if base else "—"
        flag = "!" if r["ceiling"] else " "
        warn = " ⚠spread" if r["spread"] > 0.03 else ""
        busy = " ⚠SHARED" if r.get("foreign_procs") else ""
        out.append(f"{flag}{r['name']:21s} {r['params_m']:7.2f} {r['micro']:3d} "
                   f"{r['ms_step']:9.3f} {r['steps_s']:8.2f} "
                   f"{r['mfu']:6.3f} {r['peak_vram_gb']:6.2f} "
                   f"{(r.get('sm_mhz') or 0):6d} {(r.get('temp_c') or 0):4d} {rel:>8s}  "
                   f"{r['note'][:34]}{warn}{busy}")
    for r in rows:
        if not r.get("ok"):
            out.append(f" {r['name']:21s} {r['params_m']:7.2f}  ——  {r.get('error', 'failed')}")
    if any(r["ceiling"] for r in ok):
        out += ["", "! = CEILING: changes what the model computes. Bounds a prize; never a result."]
    return "\n".join(out)


# ══ main ═════════════════════════════════════════════════════════════════════════════════════════
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--batch", help=f"named batch: {', '.join(BATCHES)}")
    ap.add_argument("--variants", help="comma-separated variant names from any batch")
    ap.add_argument("--tier", default="pilot", choices=("pilot", "main"))
    ap.add_argument("--micro", default="8", help="micro-batch, or 'auto' for the largest that fits")
    ap.add_argument("--iters", type=int, default=20)
    ap.add_argument("--warmup", type=int, default=5)
    ap.add_argument("--peak-tflops", type=float, default=None, help="default: measure it at 8192²")
    ap.add_argument("--n-examples", type=int, default=192_836, help="corpus_v2, for epochs/day")
    ap.add_argument("--out", default=None, help="JSONL to append to")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--one", help="internal: run exactly this variant and print one JSON line")
    ap.add_argument("--equiv", help="equivalence-check this variant against the shipped path")
    ap.add_argument("--sustain-min", type=float, default=0.0, metavar="MIN",
                    help="G-1: run one variant continuously for MIN minutes and report the drift")
    ap.add_argument("--sdpa-sweep", action="store_true",
                    help="head_dim sweep over F.sdpa alone, no model")
    ap.add_argument("--allow-shared", action="store_true",
                    help="benchmark even though another process holds the GPU (numbers are void)")
    ap.add_argument("--wait-for-idle", type=int, default=0, metavar="SEC",
                    help="poll until the GPU is free (up to SEC), re-checked before every variant")
    ap.add_argument("--settle-c", type=int, default=None,
                    help="wait for GPU temperature <= this before each variant, up to 5 min")
    ap.add_argument("--no-isolate", action="store_true",
                    help="run every variant in THIS process (fast, but see the note below)")
    a = ap.parse_args(argv)

    if a.list:
        for name, vs in BATCHES.items():
            print(f"\n{name}:")
            for v in vs:
                print(f"  {'!' if v.ceiling else ' '}{v.name:22s} {v.note}")
        return 0

    pool = {v.name: v for vs in BATCHES.values() for v in vs}

    # The idle guard lives further down, after batch resolution — but these two modes return before
    # reaching it, and `--sustain-min 30` is the single longest thing this tool can start. A guard
    # that every mode except the longest one honours is not a guard.
    def _idle_or_die() -> int:
        busy = gpu_procs()
        waited = 0
        while busy and waited < a.wait_for_idle:
            time.sleep(15)
            waited += 15
            busy = gpu_procs()
        if busy and not a.allow_shared:
            for st in (sys.stdout, sys.stderr):
                for pid, name, mem in busy:
                    print(f"GPU is busy: pid {pid} {name} ({mem})", file=st)
                print("refusing. Use --wait-for-idle SEC or --allow-shared.", file=st)
            return 3
        return 0

    if a.sdpa_sweep:
        import torch
        if (rc := _idle_or_die()):
            return rc
        rows = sdpa_sweep()
        base = next(r for r in rows if r["head_dim"] == 64)
        print(f"F.sdpa alone, fwd+bwd, d={rows[0]['d']}, bf16, node1. "
              f"enc = (B*K={16 * 64}, h, Lp=80, hd) with a key-padding mask; "
              f"dec_self = (16, h, Ly=384, hd), no mask.\n")
        print(f"{'head_dim':>8} {'heads':>6} {'/8':>3} {'/16':>4} {'enc ms':>9} {'vs 64':>7} "
              f"{'dec ms':>9} {'vs 64':>7}")
        for r in rows:
            print(f"{r['head_dim']:>8} {r['heads']:>6} {'y' if r['div8'] else 'n':>3} "
                  f"{'y' if r['div16'] else 'n':>4} {r['enc_ms']:>9.4f} "
                  f"{r['enc_ms'] / base['enc_ms']:>7.3f} {r['dec_self_ms']:>9.4f} "
                  f"{r['dec_self_ms'] / base['dec_self_ms']:>7.3f}")
        if a.out:
            with Path(a.out).open("a") as fh:
                for r in rows:
                    fh.write(json.dumps({"probe": "sdpa_sweep", **r, **host_info()}) + "\n")
        return 0

    if a.sustain_min:
        import torch
        if (rc := _idle_or_die()):
            return rc
        v = pool[a.variants or a.one or "compile"]
        r = sustained(v, tier=a.tier, micro=int(a.micro), minutes=a.sustain_min)
        print(f"G-1 sustained: {v.name}, tier {a.tier}, micro {a.micro}, "
              f"{r['n_windows']} windows x {r['window_steps']} steps over {a.sustain_min:g} min\n")
        print(f"{'t (s)':>7} {'ms/step':>9} {'vs first':>9} {'SM MHz':>7} {'degC':>5} {'W':>6}")
        for w in r["windows"]:
            print(f"{w['t_s']:>7.0f} {w['ms']:>9.3f} {w['ms'] / r['first_ms']:>9.4f} "
                  f"{w.get('sm_mhz', 0):>7} {w.get('temp_c', 0):>5} {w.get('power_w', 0):>6.0f}")
        print(f"\nfirst {r['first_ms']:.3f} ms   last {r['last_ms']:.3f} ms   "
              f"drift {r['drift']:.4f}   sustained/burst {r['sustained_over_burst']:.4f}")
        print(f"best {r['best_ms']:.3f}  worst {r['worst_ms']:.3f}  "
              f"contended: {r['contended']}")
        if a.out:
            with Path(a.out).open("a") as fh:
                fh.write(json.dumps(r, default=str) + "\n")
        return 0

    if a.equiv:
        r = equiv_check(pool[a.equiv], tier=a.tier)
        bar = "PASS" if r["passes_1e-5"] else "FAIL"
        pbar = "PASS" if r["perm_passes_1e-5"] else "FAIL"
        print(f"{a.equiv} vs shipped path, fp32, tier {a.tier}")
        print(f"  max relative error   {r['rel_err_max']:.3e}   bar 1e-5   {bar}")
        print(f"  max absolute error   {r['abs_err_max']:.3e}   (|ref| max {r['ref_absmax']:.3e})")
        print(f"  -inf pattern         {'identical' if r['nonfinite_pattern_identical'] else 'DIFFERS'}"
              f"   ({r['n_nonfinite']} non-finite, {r['n_compared']} compared)")
        print(f"  permutation inv.     {r['perm_rel_err_max']:.3e}   bar 1e-5   {pbar}")
        return 0 if (r["passes_1e-5"] and r["perm_passes_1e-5"]) else 1

    if a.one:
        # Child mode: one variant, one JSON line on stdout, then exit. See `--no-isolate`.
        import torch
        peak = a.peak_tflops or measure_peak_tflops()
        r = run_variant(pool[a.one], tier=a.tier, micro=a.micro, iters=a.iters, warmup=a.warmup,
                        peak_tflops=peak, n_examples=a.n_examples)
        print("@@ROW@@" + json.dumps(r | {"tier": a.tier, "iters": a.iters, "peak_tflops": peak,
                                          **host_info()}, default=str))
        return 0

    if a.variants:
        want = a.variants.split(",")
        missing = [w for w in want if w not in pool]
        if missing:
            print(f"unknown variant(s): {missing}", file=sys.stderr)
            return 2
        variants = [pool[w] for w in want]
    elif a.batch:
        if a.batch not in BATCHES:
            print(f"unknown batch {a.batch!r}; have {list(BATCHES)}", file=sys.stderr)
            return 2
        variants = BATCHES[a.batch]
    else:
        print("need --batch or --variants (or --list)", file=sys.stderr)
        return 2

    import torch
    if not torch.cuda.is_available():
        print("no CUDA device", file=sys.stderr)
        return 2

    # NODE1 IS NOT EXCLUSIVELY OURS, AND THE SWEEP HAS NO WAY TO FEEL IT.
    # batch1b (2026-08-03) ran three of its four rows while `tools/measure/gpu_probes.py --only E
    # --sustain-seconds 300` held the card: 82 C, SM 2595 of 3105 MHz, SW power cap active. Every
    # contaminated row came back 1.6-2.0x slow and the run "showed" that removing a padding mask
    # makes the model slower, which is not a thing that can happen. A benchmark that cannot tell
    # contention from a result will publish contention as a result, so this refuses instead.
    # WAITING IS PART OF THE TOOL, NOT OF THE SHELL WRAPPER AROUND IT. node1 is shared with
    # `gpu_probes.py` and the test suite, and a wrapper that checks once then launches loses the
    # race: batch6 was refused because the card went busy between the wrapper's check and the run.
    # Re-checked before EVERY variant, so a long sweep yields to a job that arrives mid-sweep
    # instead of interleaving with it.
    def wait_idle(budget: int) -> list[tuple[int, str, str]]:
        waited = 0
        busy = gpu_procs()
        while busy and waited < budget:
            if waited == 0 or waited % 120 == 0:
                print(f"  waiting for GPU ({waited}s): "
                      + "; ".join(f"pid {p_} {n_} {m_}" for p_, n_, m_ in busy), file=sys.stderr,
                      flush=True)
            time.sleep(15)
            waited += 15
            busy = gpu_procs()
        return busy

    foreign = wait_idle(a.wait_for_idle) if a.wait_for_idle else gpu_procs()
    if foreign and not a.allow_shared:
        # stdout as well as stderr: a refusal that only goes to stderr vanishes under `2>/dev/null`
        # and reads as a silent crash, which is how batch6's refusal was first misread.
        for stream in (sys.stdout, sys.stderr):
            for pid, name, mem in foreign:
                print(f"GPU is busy: pid {pid} {name} ({mem})", file=stream)
            print("refusing to benchmark against a shared card. Use --wait-for-idle SEC, or "
                  "--allow-shared and treat every number as void.", file=stream)
        return 3

    info = host_info()
    peak = a.peak_tflops or measure_peak_tflops()
    rows = []

    # ONE PROCESS PER VARIANT, BY DEFAULT, AND THE REASON IS MEASURED.
    # batch1's first run (node1, 2026-08-03) put all seven variants in one process, and both
    # mask-free CEILING rows came back `OOM at micro=32` — after three `torch.compile` variants had
    # run ahead of them. Removing a mask cannot raise peak memory; what raised it was Inductor's
    # autotuning workspaces and allocator fragmentation surviving `empty_cache()`. A sweep whose
    # later rows are contaminated by its earlier rows measures the ORDER, and the order is not a
    # property of any variant. `--no-isolate` keeps the old behaviour for a quick single-variant
    # poke, and says so rather than being the silent default.
    for v in variants:
        if a.wait_for_idle and wait_idle(a.wait_for_idle) and not a.allow_shared:
            rows.append({"name": v.name, "ok": False, "ceiling": v.ceiling,
                         "params_m": float("nan"),
                         "error": "GPU still busy after --wait-for-idle", "note": v.note})
            continue
        if a.settle_c is not None:
            waited = 0.0
            while waited < 300:
                t = gpu_telemetry().get("temp_c")
                if t is None or t <= a.settle_c:
                    break
                time.sleep(5.0)
                waited += 5.0
            if waited:
                print(f"  (settled {waited:.0f}s to {gpu_telemetry().get('temp_c')}C)",
                      file=sys.stderr, flush=True)
        print(f"  … {v.name}", file=sys.stderr, flush=True)
        if a.no_isolate and v.env:
            print(f"  !! {v.name} sets env {dict(v.env)} but --no-isolate reuses this process, "
                  f"where CUDA is already initialised. Skipping rather than reporting a variant "
                  f"whose knob never took effect.", file=sys.stderr)
            rows.append({"name": v.name, "ok": False, "ceiling": v.ceiling,
                         "params_m": float("nan"), "error": "env var needs --isolate",
                         "note": v.note})
            continue
        if a.no_isolate:
            r = run_variant(v, tier=a.tier, micro=a.micro, iters=a.iters, warmup=a.warmup,
                            peak_tflops=peak, n_examples=a.n_examples)
            r |= {"tier": a.tier, "iters": a.iters, "peak_tflops": peak, **info}
        else:
            import subprocess
            # THE BATCH LADDER IS ISOLATED TOO, ONE PROCESS PER RUNG. A rung that fails under
            # `torch.compile` leaves Inductor and allocator state behind, and every smaller rung
            # tried afterwards in the same process then fails as well: d=768/Lp=128 walked the whole
            # ladder down to micro-1 in-process, yet runs at micro-8 in 163.5 ms with MFU 0.635 in a
            # fresh one. An in-process ladder does not measure the largest batch that FITS, it
            # measures the largest batch that fits after every larger one has already failed.
            rungs = ((32, 16, 8, 4, 2, 1) if a.micro == "auto" else (int(a.micro),))
            r, tried = None, []
            for b in rungs:
                cmd = [sys.executable, "-m", "tools.measure.arch_bench", "--one", v.name,
                       "--tier", a.tier, "--micro", str(b), "--iters", str(a.iters),
                       "--warmup", str(a.warmup), "--peak-tflops", str(peak),
                       "--n-examples", str(a.n_examples)]
                cenv = None
                if v.env:
                    import os
                    cenv = {**os.environ, **dict(v.env)}
                pr = subprocess.run(cmd, capture_output=True, text=True, env=cenv)
                line = next((ln for ln in pr.stdout.splitlines()
                             if ln.startswith("@@ROW@@")), None)
                cand = json.loads(line[len("@@ROW@@"):]) if line else None
                if cand and cand.get("ok"):
                    r = cand
                    break
                tried.append(f"micro={b}")
                if cand is None and pr.returncode not in (0, 1):
                    break                       # a real crash, not a size problem: stop laddering
            if r is None:
                tail = (pr.stderr or pr.stdout).strip().splitlines()[-2:]
                r = {"name": v.name, "ok": False, "ceiling": v.ceiling, "params_m": float("nan"),
                     "error": f"none of {','.join(tried)} ran: {' | '.join(tail)}"[:200],
                     "note": v.note}
        rows.append(r)

    print()
    print(render(rows, info, peak))

    out = Path(a.out) if a.out else Path("arch_bench.jsonl")
    with out.open("a") as fh:
        for r in rows:
            fh.write(json.dumps(r, default=str) + "\n")
    print(f"\nappended {len(rows)} rows to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
