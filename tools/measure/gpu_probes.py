"""GPU probes — the instrument behind `references/gpu/`, pinned to node1's RTX 4090.

    python -m tools.measure.gpu_probes --list
    python -m tools.measure.gpu_probes                       # every probe, ~4 min
    python -m tools.measure.gpu_probes --only B,C            # one group
    python -m tools.measure.gpu_probes --json out.json       # record a fixture

WHAT THIS IS
────────────
`references/lean/` pins a behavioural claim with a **probe**: a command whose reply is recorded, so
a note makes a claim about a version somebody runs rather than about a version somebody remembers.
`references/gpu/` needs the same thing for a different reason — every number in it is a property of
ONE card under ONE driver, and the failure mode is not staleness but *transfer*: a figure taken on
`hyperlolipop`'s RTX 4090 **Laptop** is a different die (AD103, 16 GB, ~150 W) and is wrong here in
a way that reads as right. So each probe records `host`, `gpu`, `driver`, `torch`, and the KB
refuses a reply whose `gpu` is not node1's desktop AD102.

This is NOT a gate. It cannot satisfy a `required_measurement`, exactly as `arch_bench.py` cannot —
`scmd/model/cli.py throughput` remains the only gated throughput pass. A figure produced while
characterising a card must never land in a report by accident.

THE PEAKS ARE MEASURED, NOT LOOKED UP
─────────────────────────────────────
Published TFLOPS for a consumer card are marketing-clock dense-tensor numbers, and the ratios
between dtypes are the whole point (they decide whether TF32 is ever worth taking). So every rate
here is a GEMM this script ran, at the same 8192² shape node1's 161.4 was taken at (§2.1 [m]),
under the same `measure_peak_tflops` recipe `arch_bench.py` uses.

SUSTAINED IS NOT BURST
──────────────────────
R4's main run is **6.19 days** of continuous load. A 20-iteration benchmark measures a cold, boosting
card; the clock a 4090 holds at minute 90 under a 450 W cap in a desktop case is a different number,
and it is the one that multiplies out to the calendar. Probe group E measures the decay rather than
assuming it away.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import socket
import subprocess
import sys
import time
from typing import Any, Callable

import torch

PROBES: dict[str, Callable[[], dict[str, Any]]] = {}
DOC: dict[str, str] = {}


def probe(name: str, doc: str) -> Callable[[Callable[[], dict[str, Any]]], Callable[[], dict[str, Any]]]:
    def deco(fn: Callable[[], dict[str, Any]]) -> Callable[[], dict[str, Any]]:
        PROBES[name] = fn
        DOC[name] = doc
        return fn
    return deco


# ══ helpers ══════════════════════════════════════════════════════════════════════════════════════
def _sync_time(fn: Callable[[], Any], iters: int, warmup: int = 5) -> float:
    """Median-of-`iters` seconds per call, with the device synchronised around the whole loop."""
    for _ in range(warmup):
        fn()
    torch.cuda.synchronize()
    t0 = time.perf_counter()
    for _ in range(iters):
        fn()
    torch.cuda.synchronize()
    return (time.perf_counter() - t0) / iters


def _gemm_tflops(dtype: torch.dtype, n: int = 8192, iters: int = 20,
                 tf32: bool | None = None) -> float:
    """Dense square GEMM rate. `tf32` toggles the fp32 path's tensor-core mode explicitly."""
    old = torch.backends.cuda.matmul.allow_tf32
    if tf32 is not None:
        torch.backends.cuda.matmul.allow_tf32 = tf32
    try:
        a = torch.randn(n, n, device="cuda", dtype=dtype)
        b = torch.randn(n, n, device="cuda", dtype=dtype)
        el = _sync_time(lambda: a @ b, iters, warmup=3)
        del a, b
        torch.cuda.empty_cache()
        return 2.0 * n ** 3 / el / 1e12
    finally:
        torch.backends.cuda.matmul.allow_tf32 = old


def _smi(*fields: str) -> list[str]:
    out = subprocess.run(
        ["nvidia-smi", f"--query-gpu={','.join(fields)}", "--format=csv,noheader,nounits"],
        capture_output=True, text=True, timeout=20)
    return [c.strip() for c in out.stdout.strip().split("\n")[0].split(",")]


def foreign_compute_apps() -> list[tuple[str, str, str]]:
    """Every compute process on the GPU that is not this one. Empty means the card is ours.

    This exists because the first `E-thermal-sustain` taken in this repo was contaminated by a
    concurrent `arch_bench` sweep and read as a 2× thermal ramp — see
    `references/gpu/notes/sustained.md` §2. Contention and throttling are trivially separable when
    you look (power UP while throughput DOWN is contention, never throttling) and indistinguishable
    when you do not, so the tool looks rather than trusting the operator to remember.
    """
    out = subprocess.run(
        ["nvidia-smi", "--query-compute-apps=pid,used_memory,process_name",
         "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=20)
    mine = str(os.getpid())
    apps = []
    for line in out.stdout.strip().splitlines():
        if not line.strip():
            continue
        pid, mem, *name = [c.strip() for c in line.split(",")]
        if pid != mine:
            apps.append((pid, mem, ",".join(name)))
    return apps


# ══ A — the card ═════════════════════════════════════════════════════════════════════════════════
@probe("A-device-properties",
       "What the driver reports about the die: SMs, L2, shared memory, register file, clocks.")
def a_device_properties() -> dict[str, Any]:
    p = torch.cuda.get_device_properties(0)
    name, drv, pcap, vbios = _smi("name", "driver_version", "power.limit", "vbios_version")
    return {
        "name": p.name, "compute_capability": f"{p.major}.{p.minor}",
        "sm_count": p.multi_processor_count,
        "total_memory_bytes": p.total_memory,
        "total_memory_gb_decimal": round(p.total_memory / 1e9, 3),
        "total_memory_gib": round(p.total_memory / 2 ** 30, 3),
        "l2_cache_bytes": p.L2_cache_size, "l2_cache_mib": p.L2_cache_size / 2 ** 20,
        "regs_per_sm": p.regs_per_multiprocessor,
        "shared_mem_per_sm_bytes": p.shared_memory_per_multiprocessor,
        "shared_mem_per_block_optin_bytes": p.shared_memory_per_block_optin,
        "max_threads_per_sm": p.max_threads_per_multi_processor,
        "warp_size": p.warp_size,
        "sm_clock_khz": p.clock_rate, "mem_clock_khz": p.memory_clock_rate,
        "mem_bus_width_bits": p.memory_bus_width,
        "theoretical_bandwidth_gb_s": round(
            p.memory_clock_rate * 1e3 * 2 * p.memory_bus_width / 8 / 1e9, 1),
        "driver": drv, "power_limit_w": pcap, "vbios": vbios,
    }


@probe("A-occupancy-ceiling",
       "Threads per SM. Ada consumer is 1536, not the 2048 every A100-era occupancy rule assumes.")
def a_occupancy_ceiling() -> dict[str, Any]:
    p = torch.cuda.get_device_properties(0)
    return {
        "max_threads_per_sm": p.max_threads_per_multi_processor,
        "max_warps_per_sm": p.max_threads_per_multi_processor // p.warp_size,
        "a100_max_threads_per_sm": 2048,
        "ratio_vs_a100": round(p.max_threads_per_multi_processor / 2048, 4),
        "regs_per_thread_at_full_occupancy": p.regs_per_multiprocessor
        // p.max_threads_per_multi_processor,
        "resident_threads_whole_gpu": p.max_threads_per_multi_processor * p.multi_processor_count,
    }


# ══ B — arithmetic ═══════════════════════════════════════════════════════════════════════════════
@probe("B-gemm-peaks",
       "Measured dense GEMM rate per dtype at 8192². The RATIOS are the usable output.")
def b_gemm_peaks() -> dict[str, Any]:
    bf16 = _gemm_tflops(torch.bfloat16)
    fp16 = _gemm_tflops(torch.float16)
    tf32 = _gemm_tflops(torch.float32, tf32=True)
    fp32 = _gemm_tflops(torch.float32, tf32=False, iters=8)
    return {
        "bf16_tflops": round(bf16, 2), "fp16_tflops": round(fp16, 2),
        "tf32_tflops": round(tf32, 2), "fp32_tflops": round(fp32, 2),
        "fp16_over_bf16": round(fp16 / bf16, 4),
        "bf16_over_tf32": round(bf16 / tf32, 4),
        "tf32_over_fp32": round(tf32 / fp32, 4),
        "bf16_over_fp32": round(bf16 / fp32, 4),
        "shape": 8192,
    }


@probe("B-gemm-size-curve",
       "Rate against matrix size — where the tensor cores actually reach their peak.")
def b_gemm_size_curve() -> dict[str, Any]:
    return {"bf16_tflops_by_n": {str(n): round(_gemm_tflops(torch.bfloat16, n=n, iters=20), 2)
                                 for n in (512, 1024, 2048, 4096, 8192, 16384)}}


@probe("B-alignment",
       "A GEMM whose inner dim is not a multiple of 8 loses the tensor-core path. Lp = 80 is.")
def b_alignment() -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k in (80, 81, 96, 127, 128):
        a = torch.randn(8192, k, device="cuda", dtype=torch.bfloat16)
        b = torch.randn(k, 8192, device="cuda", dtype=torch.bfloat16)
        el = _sync_time(lambda: a @ b, 30, warmup=5)
        out[str(k)] = round(2.0 * 8192 * 8192 * k / el / 1e12, 2)
        del a, b
    torch.cuda.empty_cache()
    return {"bf16_tflops_by_inner_dim": out, "lp": 80, "lp_mod_8": 80 % 8}


# ══ C — memory ═══════════════════════════════════════════════════════════════════════════════════
@probe("C-hbm-bandwidth",
       "Achieved device-to-device bandwidth on a working set far larger than L2.")
def c_hbm_bandwidth() -> dict[str, Any]:
    n = 1 << 29                                   # 512 Mi elements = 1 GiB in bf16
    a = torch.empty(n, device="cuda", dtype=torch.bfloat16)
    b = torch.empty(n, device="cuda", dtype=torch.bfloat16)
    el = _sync_time(lambda: b.copy_(a), 20, warmup=5)
    gb = 2 * n * 2 / 1e9                          # read + write
    p = torch.cuda.get_device_properties(0)
    theo = p.memory_clock_rate * 1e3 * 2 * p.memory_bus_width / 8 / 1e9
    del a, b
    torch.cuda.empty_cache()
    return {"achieved_gb_s": round(gb / el, 1), "theoretical_gb_s": round(theo, 1),
            "efficiency": round((gb / el) / theo, 4), "working_set_mib": n * 2 / 2 ** 20}


@probe("C-l2-cliff",
       "72 MiB of L2 is Ada's real change. Bandwidth against working-set size finds the edge.")
def c_l2_cliff() -> dict[str, Any]:
    out: dict[str, Any] = {}
    for mib in (8, 16, 32, 48, 64, 72, 96, 128, 256, 1024):
        n = mib * 2 ** 20 // 2 // 2               # halve: two buffers, bf16
        a = torch.empty(n, device="cuda", dtype=torch.bfloat16)
        b = torch.empty(n, device="cuda", dtype=torch.bfloat16)
        el = _sync_time(lambda: b.copy_(a), 50, warmup=10)
        out[str(mib)] = round((2 * n * 2 / 1e9) / el, 1)
        del a, b
        torch.cuda.empty_cache()
    return {"gb_s_by_total_working_set_mib": out,
            "l2_mib": torch.cuda.get_device_properties(0).L2_cache_size / 2 ** 20}


# ══ D — attention at SCMD's shapes ═══════════════════════════════════════════════════════════════
_SDPA = {"flash": torch.nn.attention.SDPBackend.FLASH_ATTENTION,
         "mem_eff": torch.nn.attention.SDPBackend.EFFICIENT_ATTENTION,
         "math": torch.nn.attention.SDPBackend.MATH}


def _sdpa_ms(b: int, h: int, s_q: int, s_kv: int, d: int, backend: str,
             mask: torch.Tensor | None = None) -> float | None:
    from torch.nn.attention import sdpa_kernel
    q = torch.randn(b, h, s_q, d, device="cuda", dtype=torch.bfloat16)
    k = torch.randn(b, h, s_kv, d, device="cuda", dtype=torch.bfloat16)
    v = torch.randn(b, h, s_kv, d, device="cuda", dtype=torch.bfloat16)
    try:
        with sdpa_kernel(_SDPA[backend]):
            fn = lambda: torch.nn.functional.scaled_dot_product_attention(q, k, v, attn_mask=mask)
            fn()
            return _sync_time(fn, 30, warmup=5) * 1e3
    except (RuntimeError, ValueError):
        return None
    finally:
        del q, k, v
        torch.cuda.empty_cache()


@probe("D-sdpa-backends",
       "Which SDPA backend serves SCMD's three real attention shapes, and at what cost.")
def d_sdpa_backends() -> dict[str, Any]:
    #  encoder self-attn per slot after the (B·K, Lp) reshape · decoder self-attn · cross-attn
    shapes = {
        "encoder_slot_reshaped_B32K64_Lp80": (32 * 64, 8, 80, 80, 64),
        "decoder_self_B32_Ly384": (32, 8, 384, 384, 64),
        "cross_B32_Ly384_to_5120": (32, 8, 384, 64 * 80, 64),
    }
    out: dict[str, Any] = {}
    for label, (b, h, sq, skv, d) in shapes.items():
        out[label] = {be: (None if (ms := _sdpa_ms(b, h, sq, skv, d, be)) is None
                           else round(ms, 4)) for be in _SDPA}
    return {"ms_by_shape_and_backend": out, "dtype": "bfloat16", "head_dim": 64}


@probe("D-mask-cost",
       "The claim behind the (B·K, Lp) reshape: a materialised boolean mask against a batched shape.")
def d_mask_cost() -> dict[str, Any]:
    B, K, LP, H, D = 8, 64, 80, 8, 64
    reshaped = _sdpa_ms(B * K, H, LP, LP, D, "flash")
    flat_mask = torch.zeros(B, 1, K * LP, K * LP, device="cuda", dtype=torch.bool)
    for i in range(K):
        flat_mask[:, :, i * LP:(i + 1) * LP, i * LP:(i + 1) * LP] = True
    flat = _sdpa_ms(B, H, K * LP, K * LP, D, "mem_eff", mask=flat_mask)
    mask_mib = flat_mask.numel() / 2 ** 20
    del flat_mask
    torch.cuda.empty_cache()
    return {"reshaped_flash_ms": None if reshaped is None else round(reshaped, 4),
            "flat_masked_mem_eff_ms": None if flat is None else round(flat, 4),
            "speedup": None if (reshaped is None or flat is None) else round(flat / reshaped, 3),
            "mask_bytes_mib": round(mask_mib, 2),
            "ideal_ratio_dense_over_blockdiag": K,
            "batch": B, "k": K, "lp": LP}


# ══ E — sustained behaviour ══════════════════════════════════════════════════════════════════════
@probe("E-thermal-sustain",
       "Clock, power and achieved TFLOPS over a continuous load. R4's main run is 6.19 days.")
def e_thermal_sustain(seconds: int = 120) -> dict[str, Any]:
    n = 8192
    a = torch.randn(n, n, device="cuda", dtype=torch.bfloat16)
    b = torch.randn(n, n, device="cuda", dtype=torch.bfloat16)
    samples: list[dict[str, Any]] = []
    t_start = time.perf_counter()
    while (elapsed := time.perf_counter() - t_start) < seconds:
        el = _sync_time(lambda: a @ b, 20, warmup=0)
        sm_clk, temp, pwr, thr = _smi(
            "clocks.sm", "temperature.gpu", "power.draw", "clocks_throttle_reasons.active")
        samples.append({"t_s": round(elapsed, 1), "tflops": round(2.0 * n ** 3 / el / 1e12, 2),
                        "sm_clock_mhz": sm_clk, "temp_c": temp, "power_w": pwr,
                        "throttle_bits": thr})
    del a, b
    torch.cuda.empty_cache()

    # Window medians, NOT first-vs-last. The first sample is a cold-start artifact (it includes the
    # allocator's first touch and a non-boosting clock), so `last/first` reported 2.65 on a run whose
    # real answer was "contaminated" — a ratio against a bogus denominator that flattered the card.
    def med(lo: float, hi: float, key: str = "tflops") -> float | None:
        w = [float(s[key]) for s in samples if lo <= s["t_s"] < hi]
        return round(sorted(w)[len(w) // 2], 2) if w else None

    burst, steady = med(0, 10), med(max(0, seconds - 60), seconds)
    return {"samples": samples, "duration_s": seconds, "n_samples": len(samples),
            "tflops_median_first_10s": burst,
            "tflops_median_last_60s": steady,
            "sustained_over_burst": None if not (burst and steady) else round(steady / burst, 4),
            "power_w_median_first_10s": med(0, 10, "power_w"),
            "power_w_median_last_60s": med(max(0, seconds - 60), seconds, "power_w"),
            "tflops_min": min(s["tflops"] for s in samples),
            "tflops_max": max(s["tflops"] for s in samples),
            "contention_suspected": bool(
                burst and steady and steady > burst * 1.25
                and (med(0, 10, "power_w") or 0) >= (med(max(0, seconds - 60), seconds, "power_w") or 0)),
            "foreign_compute_apps_at_end": foreign_compute_apps()}


# ══ F — the accumulate-rate question ═════════════════════════════════════════════════════════════
@probe("F-fp16-accumulate",
       "GeForce halves FP32-accumulate tensor throughput. Does fp16 accumulate recover the 2×?")
def f_fp16_accumulate() -> dict[str, Any]:
    flag = "allow_fp16_accumulation"
    if not hasattr(torch.backends.cuda.matmul, flag):
        return {"available": False, "torch": torch.__version__,
                "note": f"torch.backends.cuda.matmul.{flag} absent in this build"}
    old = getattr(torch.backends.cuda.matmul, flag)
    try:
        out = {}
        for state in (False, True):
            setattr(torch.backends.cuda.matmul, flag, state)
            out[f"fp16_accum_{state}"] = round(_gemm_tflops(torch.float16), 2)
        setattr(torch.backends.cuda.matmul, flag, False)
        bf16 = round(_gemm_tflops(torch.bfloat16), 2)
        lo, hi = out["fp16_accum_False"], out["fp16_accum_True"]
        return {"available": True, **out, "bf16_fp32accum_tflops": bf16,
                "speedup_from_fp16_accum": round(hi / lo, 4),
                "vendor_dense_fp16_fp16accum_tflops": 330.3,
                "vendor_dense_fp16_fp32accum_tflops": 165.15}
    finally:
        setattr(torch.backends.cuda.matmul, flag, old)


@probe("F-fp8-scaled-mm",
       "FP8 is spec'd at 2× bf16 for training-grade accumulate. Does torch._scaled_mm deliver it?")
def f_fp8_scaled_mm(n: int = 8192) -> dict[str, Any]:
    if not hasattr(torch, "float8_e4m3fn"):
        return {"available": False, "note": "no float8_e4m3fn in this torch"}
    try:
        a = torch.randn(n, n, device="cuda").to(torch.float8_e4m3fn)
        b = torch.randn(n, n, device="cuda").to(torch.float8_e4m3fn).t()   # column-major operand
        s = torch.tensor(1.0, device="cuda")
        out: dict[str, Any] = {"available": True}
        for fast in (False, True):
            fn = lambda: torch._scaled_mm(a, b, scale_a=s, scale_b=s,
                                          out_dtype=torch.bfloat16, use_fast_accum=fast)
            fn()
            el = _sync_time(fn, 20, warmup=3)
            out[f"fp8_tflops_fast_accum_{fast}"] = round(2.0 * n ** 3 / el / 1e12, 2)
        del a, b
        torch.cuda.empty_cache()
        bf16 = round(_gemm_tflops(torch.bfloat16, n=n), 2)
        best = max(out["fp8_tflops_fast_accum_False"], out["fp8_tflops_fast_accum_True"])
        return {**out, "bf16_tflops": bf16, "fp8_over_bf16": round(best / bf16, 4),
                "vendor_dense_fp8_tflops": 660.6, "vendor_sparse_fp8_tflops": 1321.2, "shape": n}
    except Exception as exc:                                              # noqa: BLE001
        return {"available": False, "error": f"{type(exc).__name__}: {exc}"}


@probe("F-l2-persistence",
       "How much of the 72 MiB L2 can be reserved for persisting accesses.")
def f_l2_persistence() -> dict[str, Any]:
    p = torch.cuda.get_device_properties(0)
    import ctypes
    out: dict[str, Any] = {"l2_total_bytes": p.L2_cache_size}
    rt = None
    for so in ("libcudart.so", "libcudart.so.13", "libcudart.so.12", "libcudart.so.11.0"):
        try:
            rt = ctypes.CDLL(so)
            out["libcudart"] = so
            break
        except OSError:
            continue
    if rt is None:
        return {**out, "error": "libcudart not loadable under any known soname"}
    try:                                                    # cudaDevAttrMaxPersistingL2CacheSize=108
        for label, attr in (("persisting_l2_max_bytes", 108), ("access_policy_max_window_bytes", 109)):
            v = ctypes.c_int(0)
            if rt.cudaDeviceGetAttribute(ctypes.byref(v), attr, 0) == 0:
                out[label] = v.value
        if "persisting_l2_max_bytes" in out and p.L2_cache_size:
            out["persisting_frac_of_l2"] = round(out["persisting_l2_max_bytes"] / p.L2_cache_size, 4)
    except OSError as exc:
        out["error"] = f"{type(exc).__name__}: {exc}"
    return out


# ══ driver ═══════════════════════════════════════════════════════════════════════════════════════
def host_info() -> dict[str, Any]:
    p = torch.cuda.get_device_properties(0)
    drv, = _smi("driver_version")
    return {"host": socket.gethostname(), "gpu": p.name,
            "vram_gb_decimal": round(p.total_memory / 1e9, 3), "driver": drv,
            "torch": torch.__version__, "cuda": torch.version.cuda,
            "python": platform.python_version(),
            "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--only", default=None, help="comma-separated probe names or group letters")
    ap.add_argument("--json", default=None, help="write the full reply set here")
    ap.add_argument("--sustain-seconds", type=int, default=120)
    ap.add_argument("--allow-shared", action="store_true",
                    help="run even though another process holds the GPU — the rows will be wrong")
    a = ap.parse_args()

    if a.list:
        for k, v in PROBES.items():
            print(f"{k:24s} {DOC[k]}")
        return 0

    names = list(PROBES)
    if a.only:
        sel = [s.strip() for s in a.only.split(",")]
        names = [n for n in names if n in sel or any(n.startswith(f"{s}-") for s in sel)]

    if not torch.cuda.is_available():
        print("no CUDA device — this tool is node1's", file=sys.stderr)
        return 2

    foreign = foreign_compute_apps()
    if foreign and not a.allow_shared:
        print("REFUSING: another process is on the GPU. Every figure here assumes the card is "
              "idle.\n", file=sys.stderr)
        for pid, mem, name in foreign:
            print(f"  pid {pid}  {mem} MiB  {name}", file=sys.stderr)
        print("\nWait for it, or pass --allow-shared to record deliberately contaminated rows.",
              file=sys.stderr)
        return 3

    info = host_info()
    info["foreign_compute_apps"] = foreign
    print(f"# {info['host']} · {info['gpu']} · driver {info['driver']} · "
          f"torch {info['torch']}+cu{info['cuda']} · {info['utc']}\n")

    replies: dict[str, Any] = {}
    for n in names:
        t0 = time.perf_counter()
        try:
            r = (e_thermal_sustain(a.sustain_seconds) if n == "E-thermal-sustain"
                 else PROBES[n]())
        except Exception as exc:                                    # noqa: BLE001
            r = {"error": f"{type(exc).__name__}: {exc}"}
        replies[n] = r
        print(f"── {n}  ({time.perf_counter() - t0:.1f}s)")
        print(json.dumps(r, indent=2)[:4000])
        print()

    if a.json:
        with open(a.json, "w") as fh:
            json.dump({"_host": info, "probes": replies}, fh, indent=2)
        print(f"wrote {a.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
