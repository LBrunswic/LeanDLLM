"""M3's measurement passes. `[S9]`'s ten required rows, and nothing that reads a corpus artifact.

    python -m scmd.model.cli params                                  # the two tiers' counts
    python -m scmd.model.cli invariance --tier pilot --dtypes fp64,fp32,bf16
    python -m scmd.model.cli r9-init --tier pilot
    python -m scmd.model.cli throughput --tier pilot                 # node1 only
    python -m scmd.model.cli s9-gate                                 # all of the above, merged

WHY S9 HAS A MEASUREMENT PASS AT ALL, WHEN ITS TESTS ASSERT THE SAME PROPERTIES
──────────────────────────────────────────────────────────────────────────────
`gates.toml` declares `required_measurements` per stage and `tools/scoreboard.py` refuses `green`
without them, so a stage's headline figures have to arrive as measurement ROWS and not only as green
tests. The two are not redundant: a test says permutation invariance held, a row says the relative
error WAS 3e-16 in fp64 and 4e-7 in fp32 — and the second is what tells a later reader that the
tolerance discriminates rather than merely passes.

This pass reads no `$data_root` artifact and spawns no Lean. It needs a host config only to name the
host in the provenance string and to resolve where the pass writes.

WHAT CAN AND CANNOT BE MEASURED OFF node1
─────────────────────────────────────────
Six of the ten rows are host-independent — the two parameter counts, the three invariance figures,
and the R9 init mass. The other four (`*_step_ms`, `*_peak_vram_gb`) are **node1-only by design**:
`plan/P4-model/caveats.md` §7 refuses a throughput or peak-VRAM figure from a different GPU part
with a different power cap and a different torch build, and the `gpu24` tier refuses an attestation
from a card under 23 GB. So on any other host `s9-gate` emits SIX rows and the report renders
INCOMPLETE, which is the designed behaviour — "the stage is INCOMPLETE until they are measured", not
a stage that renders green while saying nothing about the numbers it exists to produce.

`--advisory-throughput` runs the benchmark anyway and emits it under `model.advisory_*` keys, which
`required_measurements` can never match. That is a deliberate dead end: an advisory figure is for
sizing a batch on a laptop, and it must not be able to satisfy a gate by accident.

⚠ THE FOUR THROUGHPUT/VRAM THRESHOLDS ARE STALE BY CONSTRUCTION
───────────────────────────────────────────────────────────────
`[S9.thresholds]`'s `pilot_step_ms`/`main_step_ms` (via `schemas.MEASURED`) and the two VRAM caps
were measured at **`Lp = 32`**. `Lp` is 80 as of S8b, so the encoder is 5,248 memory positions per
example against 2,176 — the dominant term more than doubled. `plan/P4-model/gates.md` pre-registers
the supersession: they must be re-pinned in the commit that takes them, as a `DEVIATION` block with
the old and new values both visible. This pass computes the verdict against the CURRENT pin and will
therefore report `fail` until that commit lands. It does not soften the comparison, because a gate
that quietly widens to fit its first measurement is not a gate.
"""

from __future__ import annotations

import argparse
import json
import platform
import socket
import sys
import time
from pathlib import Path
from typing import Any

from scmd.common.paths import load_host_config, repo_root

#: Under `$data_root/data/`. One definition, resolved through `data-path` — the WR-21 lesson.
S9_DIR = "s9_v1"
#: S10's four rows write here. Its own directory, because the two passes share no harness and
#: a report merging them would otherwise depend on which ran last.
S10_DIR = "s10_v1"
#: `corpus_v2`'s example count (S8b). Used only to turn ms/step into epochs/day; `--n-examples`
#: overrides it. Named rather than inlined so the derived figure says which corpus it describes.
N_EXAMPLES_CORPUS_V2 = 192_836
#: The `gpu24` tier's rule, restated here because this CLI is not pytest: `conftest._probe_gpu`
#: refuses a card whose VRAM + 0.5 is below 24. Duplicating the *number* would be the defect
#: `MIN_SIBLING_POOL` documents, so the arithmetic is duplicated and the 24 is not.
GPU24_MIN_VRAM_GB = 24.0

DTYPES = ("fp64", "fp32", "bf16")
#: A6's `[S9]` restated on REAL entries with their anchors (WP-P4): `dv-invariance` writes here.
S9_DV_DIR = "s9_dv_v1"
#: Its rows, `[S9]`'s three invariance keys under a DV prefix. REPORT-ONLY: `[S9]`'s bounds are named
#: in each row's source, not judged against — the restatement on a different input space is a
#: reading for the maintainer, listed report-only in the S50 draft (`doc/v6-gates-draft-2026-10-19.toml`).
DV_S9_KEYS = ("model.dv_perm_rel_err_fp64", "model.dv_perm_rel_err_fp32",
              "model.dv_bf16_argmax_agree")


def _torch_dtype(name: str):
    import torch

    return {"fp64": torch.float64, "fp32": torch.float32, "bf16": torch.bfloat16}[name]


def _gate_thresholds(stage: str = "S9") -> dict[str, Any]:
    import tomllib

    with (repo_root() / "config" / "gates.toml").open("rb") as fh:
        return tomllib.load(fh)[stage].get("thresholds", {})


def _resolve_device(name: str) -> str:
    import torch

    if name and name != "auto":
        return name
    return "cuda" if torch.cuda.is_available() else "cpu"


def _gpu_info(device: str) -> dict[str, Any]:
    import torch

    if not device.startswith("cuda"):
        return {"device": device, "torch": torch.__version__}
    p = torch.cuda.get_device_properties(0)
    return {"device": device, "torch": torch.__version__, "torch_cuda": torch.version.cuda,
            "gpu": p.name, "vram_gb": round(p.total_memory / 1e9, 2),
            "gpu24_eligible": p.total_memory / 1e9 + 0.5 >= GPU24_MIN_VRAM_GB}


# ══ synthetic batches ════════════════════════════════════════════════════════════════════════════
def synthetic_batch(cfg: Any, *, examples: int, ly: int | None = None, seed: int = 0,
                    device: str = "cpu", k: int | None = None,
                    target_pointers: int = 0) -> dict[str, Any]:
    """A batch at the shipped geometry with `k` real slots per example (default: all of them).

    Synthetic rather than the golden batch because these measurements are about the ARCHITECTURE:
    permutation invariance and the R9 init band are properties of the shapes and the weights, not of
    mathlib's token distribution, and a synthetic batch can hold `K` fixed at 64 — which the golden
    batch cannot, since `choose_k` draws it. The golden batch is what the TESTS use, so both are
    exercised and neither is the only input.
    """
    import torch

    from scmd.common.schemas import MASK_ID, N_SPECIAL
    from scmd.model.heads import output_vocab

    g = torch.Generator(device="cpu").manual_seed(seed)
    b, kk = examples, (cfg.k_max if k is None else k)
    ly = cfg.ly if ly is None else ly

    def ids(*shape: int):
        return torch.randint(N_SPECIAL, output_vocab(cfg), shape, generator=g, dtype=torch.long)

    lens = torch.zeros(b, cfg.k_max, dtype=torch.long)
    lens[:, :kk] = torch.randint(max(1, cfg.lp // 2), cfg.lp + 1, (b, kk), generator=g)
    prem = torch.zeros(b, cfg.k_max, cfg.lp, dtype=torch.long)
    prem[:, :kk] = ids(b, kk, cfg.lp)
    target = ids(b, cfg.lt)
    if target_pointers:
        # corpus_v5c's target pointers (ruling 2): the first `target_pointers` positions name random
        # REAL slots, so the permutation check exercises the target-pointer embedding path.
        target[:, :target_pointers] = output_vocab(cfg) + torch.randint(
            0, kk, (b, target_pointers), generator=g)
    out = {
        "target": target,
        "target_mask": torch.ones(b, cfg.lt, dtype=torch.bool),
        "premise": prem,
        "premise_len": lens,
        "premise_mask": lens > 0,
        "y_noisy": torch.full((b, ly), MASK_ID, dtype=torch.long),
    }
    # S30's channels ride on capability, exactly as `collate` ships them: only for a config that
    # declares the channel, pad slots all-False/all-pad, node 0 edgeless (the leakage rule holds
    # even synthetically), no self-edges.
    if getattr(cfg, "encoder_kind", "set") == "gnn_mp":
        from scmd.model.premise_graph import R9_CAL_EDGE_DENSITY

        adj = torch.rand(b, cfg.k_max + 1, cfg.k_max + 1, generator=g) < R9_CAL_EDGE_DENSITY
        adj[:, 0, :] = False
        adj[:, :, 0] = False
        diag = torch.arange(cfg.k_max + 1)
        adj[:, diag, diag] = False
        real = torch.cat([torch.ones(b, 1, dtype=torch.bool), lens > 0], dim=1)
        adj &= real.unsqueeze(1) & real.unsqueeze(2)
        out["slot_adj"] = adj
    if getattr(cfg, "sig_bag", False):
        sig = torch.randint(1, cfg.sig_vocab, (b, cfg.k_max + 1, 6), generator=g, dtype=torch.long)
        sig[:, 1:][~(lens > 0)] = 0
        out["slot_sig"] = sig
    # corpus v5e, drawn AFTER every pre-v5e channel so an older config's batch is unchanged. Each
    # real slot gets its own handle (a per-batch injection into H) and opens with its handle token;
    # a quarter of the other target and slot positions name another slot's constant or one no slot
    # shows. Pad slots carry handle −1 and `ROLE_PAD`.
    if getattr(cfg, "index_pool", 0):
        out.update(_synthetic_indices(cfg, g, out["target"], out["premise"], kk))
    if getattr(cfg, "n_roles", 0):
        from scmd.model.encoder import ROLE_FIRST_KIND, ROLE_PAD

        role = torch.full((b, cfg.k_max), ROLE_PAD, dtype=torch.long)
        role[:, :kk] = torch.randint(ROLE_FIRST_KIND, cfg.n_roles, (b, kk), generator=g)
        out["premise_role"] = role
    # corpus v5e, `pool_own` (every v5e / v6 tier): a synthetic slot has no companions, so its own
    # statement is the whole slot — as `Scmd._calibration_batch` builds it. Copied, never drawn, so
    # every other channel is byte-identical (WP-M V14-02: without it the encoder refused the batch).
    if cfg.pool_own:
        out["premise_own_len"] = lens.clone()
    return {name: t.to(device) for name, t in out.items()}


#: The synthetic batch's index-token share outside each slot's own handle — the R9 calibration
#: batch's assumption (`scmd.model.scmd._CAL_INDEX_SHARE`), so the CLI measures what was solved.
SYNTH_INDEX_SHARE = 0.25


def _synthetic_indices(cfg: Any, g: Any, target: Any, premise: Any, kk: int) -> dict[str, Any]:
    """`slot_handle` for the first `kk` slots, with index tokens written into `target`/`premise`
    in place: every real slot opens with its own handle, and `SYNTH_INDEX_SHARE` of the other
    positions carry one — half another real slot's handle (anchored), half a handle no slot
    carries (unanchored)."""
    import torch

    b = target.shape[0]
    perm = torch.argsort(torch.rand(b, cfg.index_pool, generator=g), dim=1)
    shown, free = perm[:, :kk], perm[:, kk:]

    def plant(ids: Any) -> Any:
        flat = ids.reshape(b, -1)
        n = flat.shape[1]
        u = torch.rand(b, n, generator=g)
        anchored = cfg.index_base + shown.gather(1, torch.randint(0, kk, (b, n), generator=g))
        unanchored = anchored if free.shape[1] == 0 else cfg.index_base + free.gather(
            1, torch.randint(0, free.shape[1], (b, n), generator=g))
        half = SYNTH_INDEX_SHARE / 2
        return torch.where(u < half, anchored,
                           torch.where(u < 2 * half, unanchored, flat)).view_as(ids)

    target.copy_(plant(target))
    premise[:, :kk] = plant(premise[:, :kk].contiguous())
    premise[:, :kk, 0] = cfg.index_base + shown
    handle = torch.full((b, cfg.k_max), -1, dtype=torch.long)
    handle[:, :kk] = shown
    return {"slot_handle": handle}


def _forward(model: Any, batch: dict[str, Any]):
    if "premise_own_len" in batch:
        # `Scmd.forward` takes no `premise_own_len`; a `pool_own` batch goes through the two halves
        # `forward` composes, as the objective calls them (`encode_batch`), so a compiled model runs
        # the same compiled methods. Every other batch takes the call it always took.
        enc = model.encode(batch["target"], batch["premise"], target_mask=batch["target_mask"],
                           premise_len=batch["premise_len"], premise_mask=batch["premise_mask"],
                           slot_adj=batch.get("slot_adj"), slot_sig=batch.get("slot_sig"),
                           slot_handle=batch.get("slot_handle"),
                           premise_role=batch.get("premise_role"),
                           premise_own_len=batch["premise_own_len"])
        return model.decode(enc, batch["y_noisy"])
    return model(batch["target"], batch["premise"], batch["y_noisy"],
                 target_mask=batch["target_mask"], premise_len=batch["premise_len"],
                 premise_mask=batch["premise_mask"],
                 slot_adj=batch.get("slot_adj"), slot_sig=batch.get("slot_sig"),
                 slot_handle=batch.get("slot_handle"), premise_role=batch.get("premise_role"))


# ══ permutation invariance (§5.1) ════════════════════════════════════════════════════════════════
def permutation_invariance(model: Any, *, perms: int, dtype: str, device: str, seed: int = 0,
                           chunk: int = 8, examples: int = 1,
                           target_pointers: int = 0) -> dict[str, Any]:
    """§5.1's structural claim, measured over `perms` seeded slot permutations.

    Returns the relative error (max absolute deviation over max absolute reference, both restricted
    to finite entries) and the joint-argmax agreement. BOTH are reported at every dtype, because
    `plan/P4-model/caveats.md` §2 restates the claim per precision rather than dropping it: fp64 is
    the real claim, fp32 is what training sees, and bf16 cannot meet an fp32 bound so the property
    becomes argmax stability — which is what §9's shuffled-`BASE` ablation actually needs.

    The comparison is not "the outputs are equal". Permuting the slots MUST permute the pointer
    logits, so the vocab half is compared directly and the pointer half is compared against the
    reference GATHERED through the same permutation. A model that ignored `BASE` entirely would pass
    a naive equality check and fail this one.

    THE TWO HALVES ARE REPORTED SEPARATELY AS WELL AS TOGETHER, and the reason is fix 6. The
    headline `rel_err` normalises by the global maximum logit, which the vocab half sets; the
    skeleton's 4.4e-7 was measured with an UNCALIBRATED pointer head whose logits maxed out around
    0.06, so its numerical error was invisible in that metric. After the R9 solve the pointer logits
    max out near 1.5 — a 21x rescale of both the logit and its rounding error — so the same global
    metric now sees it. `rel_err_ptr` normalises the pointer half by its own scale, which is the
    figure comparable across calibrations.
    """
    import contextlib

    import torch

    from scmd.model.heads import output_vocab

    cfg = model.cfg
    if target_pointers and not getattr(cfg, "target_pointers", False):
        raise ValueError("target_pointers > 0 needs a model built with target_pointers=True "
                         "(corpus_v5c) — without it the encoder reads a pointer id as a token")
    # bf16 means AUTOCAST, not a parameter cast, because that is what bf16 means everywhere else in
    # this project: §5.4's benchmark runs under `torch.autocast(dtype=bfloat16)` with fp32 master
    # weights, and P5 will train that way. A model whose LayerNorms and residual adds are also bf16
    # is a different model, and restating the invariance claim for it would answer a question
    # nothing downstream asks.
    autocast = dtype == "bf16"
    model = model.to(device=device, dtype=torch.float32 if autocast else _torch_dtype(dtype)).eval()
    ctx: Any = (torch.autocast(device.split(":")[0], dtype=torch.bfloat16) if autocast
                else contextlib.nullcontext())
    base = synthetic_batch(cfg, examples=examples, seed=seed, device=device,
                           target_pointers=target_pointers)
    g = torch.Generator(device="cpu").manual_seed(seed + 1)
    perm_list = [torch.randperm(cfg.k_max, generator=g).to(device) for _ in range(perms)]

    with torch.no_grad(), ctx:
        ref = _forward(model, base).to(torch.float64)
    v = output_vocab(cfg)
    # `MASK_ID` is -inf in both, so it is excluded rather than producing `inf - inf = nan`.
    fin_v = torch.isfinite(ref[..., :v])
    fin_p = torch.isfinite(ref[..., v:])
    scale_v = float(ref[..., :v][fin_v].abs().max())
    scale_p = float(ref[..., v:][fin_p].abs().max())
    denom = max(scale_v, scale_p)
    ref_argmax = ref.argmax(-1)

    # `top2` is only used to characterise the bf16 disagreements below: at bf16 an argmax
    # disagreement is almost always an exact TIE broken by index, and a tie broken differently is not
    # an invariance failure. Reported, never substituted for the strict figure.
    top2 = ref[0].topk(2, dim=-1).values
    ref_gap = top2[:, 0] - top2[:, 1]
    ref_max = ref[0].max(-1).values

    worst = worst_v = worst_p = 0.0
    agree_num = agree_den = tie_agree = 0
    tie_gaps: list[float] = []
    for start in range(0, perms, chunk):
        block = perm_list[start:start + chunk]
        n = len(block)
        # The identity permutation rides in every chunk as row 0, so the reference and the permuted
        # outputs go through the SAME batch shape and therefore the same kernel. Without it the
        # figure would also carry whatever a B=1 GEMM does differently from a B=8 one, which is a
        # fact about cuBLAS tiling and not about §5.1.
        idx = torch.arange(cfg.k_max, device=device)
        batch = {key: val.repeat(n + 1, *([1] * (val.dim() - 1))) for key, val in base.items()}
        for i, p in enumerate([idx, *block]):
            batch["premise"][i] = base["premise"][0][p]
            batch["premise_len"][i] = base["premise_len"][0][p]
            batch["premise_mask"][i] = base["premise_mask"][0][p]
            # A target POINTER follows its slot (corpus_v5c): new slot j holds old slot p[j], so
            # old slot s is now at inv[s]. Without this the permuted run's target would name other
            # premises and an exactly-invariant model would read as broken.
            inv = torch.empty_like(p)
            inv[p] = torch.arange(p.numel(), device=p.device)
            t0 = base["target"][0]
            # An INDEX token does not follow its slot: it names a constant by handle, and the
            # handle travels with the slot (`slot_handle` below), so the target's ids stay put.
            tp = (t0 >= v) & (t0 < v + cfg.k_max)
            batch["target"][i] = torch.where(tp, v + inv[(t0 - v).clamp(0, cfg.k_max - 1)], t0)
            # The channels relabel WITH the slots — node 0 (the target) is fixed, nodes 1..K
            # follow p. Equivariance is exactly "conjugate the adjacency, permute the bags".
            node_p = torch.cat([torch.zeros(1, dtype=torch.long, device=device), 1 + p])
            if "slot_adj" in batch:
                batch["slot_adj"][i] = base["slot_adj"][0][node_p][:, node_p]
            if "slot_sig" in batch:
                batch["slot_sig"][i] = base["slot_sig"][0][node_p]
            # corpus v5e: a slot's handle, row kind and own length are properties of the slot.
            for key in ("slot_handle", "premise_role", "premise_own_len"):
                if key in batch:
                    batch[key][i] = base[key][0][p]
        with torch.no_grad(), ctx:
            out = _forward(model, batch).to(torch.float64)
        local = out[0]
        for i, p in enumerate(block, start=1):
            # new slot j holds old slot p[j], so the reference pointer logits are gathered through p
            want = torch.cat([local[:, :v], local[:, v:][:, p]], dim=-1)
            got = out[i]
            m = torch.isfinite(want) & torch.isfinite(got)
            d = (got - want).abs()
            worst = max(worst, float(d[m].max()))
            worst_v = max(worst_v, float(d[..., :v][m[..., :v]].max()))
            worst_p = max(worst_p, float(d[..., v:][m[..., v:]].max()))
            canon = got.argmax(-1)
            canon = torch.where(canon >= v, v + p[(canon - v).clamp(min=0)], canon)
            same = canon == ref_argmax[0]
            agree_num += int(same.sum())
            agree_den += int(canon.numel())
            # A disagreement is "modulo ties" if the token the permuted run chose is ALSO a
            # maximiser of the reference logits — i.e. the two runs picked different members of a
            # tie, which `argmax` resolves by index and permuting slots reorders.
            chosen = ref[0].gather(-1, canon.unsqueeze(-1)).squeeze(-1)
            tie_agree += int((same | (chosen == ref_max)).sum())
            tie_gaps += ref_gap[~same].tolist()
    return {"dtype": dtype, "perms": perms, "device": device, "k": cfg.k_max,
            "autocast": autocast,
            "rel_err": worst / denom if denom else worst, "abs_err": worst, "ref_scale": denom,
            "rel_err_vocab": worst_v / scale_v if scale_v else worst_v,
            "rel_err_ptr": worst_p / scale_p if scale_p else worst_p,
            "scale_vocab": scale_v, "scale_ptr": scale_p,
            "argmax_agree": agree_num / agree_den if agree_den else float("nan"),
            "argmax_agree_modulo_ties": tie_agree / agree_den if agree_den else float("nan"),
            "disagreement_top_gap_max": max(tie_gaps) if tie_gaps else 0.0,
            "disagreements": agree_den - agree_num}


# ══ A6: [S9] on entries with their anchors (WP-P4) ═══════════════════════════════════════════════
#: The entry-axis batch keys a permutation moves (`scmd.train.dv.collate_dv`'s `(B, K, …)` keys).
_DV_ENTRY_KEYS = ("premise", "premise_len", "premise_mask", "entry_stub", "p_kind", "p_decl",
                  "p_first", "p_entry")


def permute_dv_entries(batch: dict[str, Any], perm: Any) -> dict[str, Any]:
    """Entry `j'` of the result is entry `perm[j']` of `batch`, and EVERY reference to an entry —
    `p_entry` (an entry body's use of another entry), `t_entry` (the target's), and the proof's entry
    columns `[entry_base, target_base)` — is relabelled by the same bijection, so the permuted batch
    is the same example with its entries presented in another order (`allocate`'s Q4 property makes
    every permutation the per-load shuffle can produce one of these). Moved from
    `tests/unit/test_model_dv.py` (WP-E2-model) so the measurement pass and the test share it."""
    import torch

    from scmd.model.dv import DvLayout

    k = int(batch["premise"].shape[1])
    perm = perm.to(batch["premise"].device)
    inv = torch.empty(k, dtype=torch.long, device=perm.device)
    inv[perm] = torch.arange(k, device=perm.device)
    out = dict(batch)
    for f in _DV_ENTRY_KEYS:
        out[f] = batch[f][:, perm]

    def relabel(e: Any) -> Any:
        return torch.where(e >= 0, inv[e.clamp(min=0)], e)

    out["p_entry"] = relabel(out["p_entry"])
    out["t_entry"] = relabel(batch["t_entry"])
    lay = DvLayout(*batch["dv_layout"])
    y = batch["proof"]
    is_e = (y >= lay.entry_base) & (y < lay.target_base)
    out["proof"] = torch.where(is_e, lay.entry_base + inv[(y - lay.entry_base).clamp(0, k - 1)], y)
    return out


def dv_permutation_invariance(model: Any, batch: dict[str, Any], *, perms: int, dtype: str,
                              device: str, seed: int = 0, relabel: bool = True) -> dict[str, Any]:
    """`[S9]`'s structural claim under A6, measured: for `perms` seeded permutations of the batch's
    entries (stubs included), the joint output equals the reference with the ENTRY block permuted.

    The canvas is the gold proof with every third position masked (`y[:, 2::3] = <mask>`, the
    stand-in test's), so both a masked position's prediction and a visible pointer's read-back are
    exercised. Reported as `permutation_invariance` reports: `rel_err` (max |out − expected| over max
    |expected|, finite entries only — the `-inf` pattern must match exactly, refused otherwise),
    `rel_err_entries` (the entry block on its own scale), and the joint-argmax agreement with a
    permuted argmax canonicalised back through the permutation (bf16's operational form). `relabel =
    False` is the negative control: the proof keeps naming the OLD entry numbers, an O(1) change.
    Same dtype rule as `permutation_invariance`: bf16 is autocast over fp32 weights."""
    import contextlib

    import torch

    from scmd.common.schemas import MASK_ID
    from scmd.model.dv import DvLayout

    if not getattr(model.cfg, "dv", False):
        raise SystemExit("dv-invariance needs a dv=True model (an A6 tier)")
    autocast = dtype == "bf16"
    model = model.to(device=device, dtype=torch.float32 if autocast else _torch_dtype(dtype)).eval()
    ctx: Any = (torch.autocast(device.split(":")[0], dtype=torch.bfloat16) if autocast
                else contextlib.nullcontext())
    b = {key: (v.to(device) if hasattr(v, "to") else v) for key, v in batch.items()}
    lay = DvLayout(*b["dv_layout"])
    k = lay.k
    e0, e1 = lay.entry_base, lay.entry_base + k

    def canvas(y: Any) -> Any:
        y = y.clone()
        y[:, 2::3] = MASK_ID
        return y

    with torch.no_grad(), ctx:
        ref = model.decode_dv(model.encode_dv(b), canvas(b["proof"])).to(torch.float64)
    ref_arg = ref.argmax(-1)
    ref_max = ref.max(-1).values
    g = torch.Generator(device="cpu").manual_seed(int(seed) + 1)
    worst = worst_e = 0.0
    agree = ties = n = 0
    for _ in range(int(perms)):
        perm = torch.randperm(k, generator=g)
        bp = permute_dv_entries(b, perm)
        y = canvas(bp["proof"] if relabel else b["proof"])
        with torch.no_grad(), ctx:
            out = model.decode_dv(model.encode_dv(bp), y).to(torch.float64)
        expect = ref.clone()
        expect[..., e0:e1] = ref[..., e0:e1][..., perm.to(ref.device)]
        fin = torch.isfinite(expect)
        if not torch.equal(fin, torch.isfinite(out)):
            if relabel:
                raise SystemExit("dv-invariance: the -inf pattern moved under an entry permutation — "
                                 "an admissibility rule reads entry ORDER, which §5.1 forbids")
            fin = fin & torch.isfinite(out)
        d = (out - expect).abs()
        scale = float(expect[fin].abs().max())
        worst = max(worst, float(d[fin].max()) / scale if scale else float(d[fin].max()))
        fe = fin[..., e0:e1]
        if bool(fe.any()):
            se = float(expect[..., e0:e1][fe].abs().max())
            de = float(d[..., e0:e1][fe].max())
            worst_e = max(worst_e, de / se if se else de)
        arg = out.argmax(-1)
        pm = perm.to(arg.device)
        canon = torch.where((arg >= e0) & (arg < e1), e0 + pm[(arg - e0).clamp(0, k - 1)], arg)
        same = canon == ref_arg
        agree += int(same.sum())
        ties += int((same | (ref.gather(-1, canon.unsqueeze(-1)).squeeze(-1) == ref_max)).sum())
        n += int(same.numel())
    return {"dtype": dtype, "perms": int(perms), "device": device, "k": int(k),
            "autocast": autocast, "relabel": bool(relabel), "rel_err": worst,
            "rel_err_entries": worst_e,
            "argmax_agree": agree / n if n else float("nan"),
            "argmax_agree_modulo_ties": ties / n if n else float("nan"),
            "disagreements": n - agree}


def dv_invariance_pass(cfg_host: Any, spec: Any, *, n_rows: int, perms: int,
                       seeds: tuple[int, ...], dtypes: tuple[str, ...], device: str,
                       tokens: Any = None) -> dict[str, Any]:
    """`[S9]` on REAL A6 rows: the first `n_rows` SERVED examples of the run's train universe at epoch
    0 (`scmd.train.dv_source.calibration_rows`, the sample R9's real-row solve reads), collated by the
    view's `DvSource` at the run's DV tier, the model `build(tier)` (the construction `[S9]` measures,
    R9's DV solve included), `dv_permutation_invariance` per dtype, worst over `seeds`.

    The source is M5's and the view M2's; imported here, inside the pass, because this is a
    measurement CLI reading a host artifact, and `scmd.model`'s modules themselves never do."""
    from scmd.model.scmd import TIERS, build
    from scmd.train.dv_source import DvSource, calibration_rows

    tier = str(spec.model_tier)
    if not getattr(TIERS.get(tier), "dv", False):
        raise SystemExit(f"dv-invariance: model tier {tier!r} is not a DV tier (A6); run the flat "
                         "[S9] pass (`invariance` / `s9-gate`) on it instead")
    src = DvSource.from_host(cfg_host, spec, device="cpu", tokens=tokens)
    exs = calibration_rows(src, int(n_rows), epoch=0, scan=max(256, 8 * int(n_rows)))
    batch = src.collate(exs)
    model = build(tier)
    detail: dict[str, Any] = {
        "tier": tier, "source": "DvSource", "view_id": src.info.get("view_id"),
        "n_rows": len(exs), "k": int(batch["premise"].shape[1]),
        "stubs": int(batch["entry_stub"].sum()), "entries": int(batch["premise_mask"].sum()),
        "r9": dict(model.r9_calibration), "invariance": {}}
    for dt in dtypes:
        runs = []
        for sd in seeds:
            r = dv_permutation_invariance(build(tier), batch, perms=perms, dtype=dt, device=device,
                                          seed=int(sd))
            r["seed"] = int(sd)
            runs.append(r)
        out = dict(max(runs, key=lambda r: r["rel_err"]))
        out["seeds"] = [int(sd) for sd in seeds]
        out["rel_err"] = max(r["rel_err"] for r in runs)
        out["rel_err_entries"] = max(r["rel_err_entries"] for r in runs)
        out["argmax_agree"] = min(r["argmax_agree"] for r in runs)
        out["argmax_agree_modulo_ties"] = min(r["argmax_agree_modulo_ties"] for r in runs)
        out["disagreements"] = sum(r["disagreements"] for r in runs)
        detail["invariance"][dt] = out
    return detail


def dv_s9_measurements(detail: dict[str, Any], gate: dict[str, Any]) -> list[dict[str, Any]]:
    """`DV_S9_KEYS`, report-only, each naming `[S9]`'s bound and whether the reading sits inside it."""
    on = f" [{detail['host']}]" if detail.get("host") else ""
    where = (f"{detail.get('n_rows')} real rows of view {str(detail.get('view_id'))[:16]} at tier "
             f"{detail.get('tier')!r}")
    rows: list[dict[str, Any]] = []
    inv = detail.get("invariance") or {}
    for dt, key, bound, op in (("fp64", DV_S9_KEYS[0], "perm_rel_err_fp64_max", "<="),
                               ("fp32", DV_S9_KEYS[1], "perm_rel_err_fp32_max", "<="),
                               ("bf16", DV_S9_KEYS[2], "bf16_argmax_agree_min", ">=")):
        r = inv.get(dt)
        if r is None:
            continue
        val = r["argmax_agree"] if dt == "bf16" else r["rel_err"]
        lim = float(gate[bound])
        inside = val <= lim if op == "<=" else val >= lim
        rows.append(_row(key, val, None, "report-only",
                         f"[m] A6's [S9] on entries with their anchors{on}: {where}, {r['perms']} "
                         f"seeded entry permutations x seeds {r.get('seeds')}, every reference to an "
                         f"entry relabelled by the same bijection; worst over seeds. [S9]'s "
                         f"`{bound}` = {lim:g} is the flat model's bound, named and not judged here: "
                         f"{'inside' if inside else 'OUTSIDE'} it ({val:.6g} {op} {lim:g} is "
                         f"{inside}). REPORT-ONLY (WP-P4; the S50 draft)"))
    return rows


def pad_slot_invariance(model: Any, *, k_eff: int, device: str, seed: int = 0) -> dict[str, Any]:
    """GAP-M3-001 as a number: `K_eff` real slots padded to `K_MAX` must equal `K_eff` slots alone.

    The two calls differ ONLY in how many `<pad>` slots trail the real ones — same premises, same
    lengths, same target, same proof. Without a cross-attention key-padding mask and a masked-mean
    pool they differ by O(1), which is what makes `K ~ U{8, 16, 32, 64}` unsound: an example drawn at
    `K = 8` would be a different example depending on the padding it happens to carry.
    """
    import torch

    from scmd.model.heads import output_vocab

    cfg = model.cfg
    model = model.to(device=device).eval()
    padded = synthetic_batch(cfg, examples=1, seed=seed, device=device, k=k_eff)
    tight = {key: val.clone() for key, val in padded.items()}
    tight["premise"] = padded["premise"][:, :k_eff]
    tight["premise_len"] = padded["premise_len"][:, :k_eff]
    tight["premise_mask"] = padded["premise_mask"][:, :k_eff]
    # The channels tighten with the slots: node 0 plus the k_eff real nodes.
    if "slot_adj" in padded:
        tight["slot_adj"] = padded["slot_adj"][:, : 1 + k_eff, : 1 + k_eff]
    if "slot_sig" in padded:
        tight["slot_sig"] = padded["slot_sig"][:, : 1 + k_eff]
    for key in ("slot_handle", "premise_role", "premise_own_len"):
        if key in padded:
            tight[key] = padded[key][:, :k_eff]
    with torch.no_grad():
        a = _forward(model, padded).to(torch.float64)
        b = _forward(model, tight).to(torch.float64)
    v = output_vocab(cfg)
    a = torch.cat([a[..., :v], a[..., v:v + k_eff]], -1)
    m = torch.isfinite(a) & torch.isfinite(b)
    denom = float(b[m].abs().max())
    err = float((a[m] - b[m]).abs().max())
    return {"k_eff": k_eff, "abs_err": err, "rel_err": err / denom if denom else err,
            "device": device}


# ══ R9 (fix 6) ═══════════════════════════════════════════════════════════════════════════════════
def r9_init(model: Any, *, examples: int, device: str, seed: int = 0,
            chunk: int = 4) -> dict[str, Any]:
    """The realised init pointer mass and argmax rate, pooled over `examples` fresh examples.

    POOLED OVER EXAMPLES, and that is the whole design of this measurement. The per-example argmax
    rate at init has median 0.0000 and maximum 0.1198 over 32 pilot examples **[m]**: the rank-1
    common term in the bilinear form shifts an example's pointer logits together, so one example
    answers "is this example competitive", not "does the head compete". The per-example quantiles are
    reported beside the pooled figure for exactly that reason.
    """
    import torch

    from scmd.model.heads import exchangeable_pointer_mass, output_vocab, pointer_mass

    cfg = model.cfg
    model = model.to(device=device).eval()
    mass_sum, argmax_sum, n = 0.0, 0, 0
    per_example: list[float] = []
    for start in range(0, examples, chunk):
        b = min(chunk, examples - start)
        batch = synthetic_batch(cfg, examples=b, seed=seed + start, device=device)
        with torch.no_grad():
            joint = _forward(model, batch)
        mass_sum += float(pointer_mass(joint, output_vocab(cfg)).sum())
        hit = joint.argmax(-1) >= output_vocab(cfg)
        argmax_sum += int(hit.sum())
        per_example += [float(row.to(torch.float64).mean()) for row in hit]
        n += int(hit.numel())
    per_example.sort()
    exch = exchangeable_pointer_mass(output_vocab(cfg), cfg.k_max)
    return {
        "examples": examples, "positions": n, "device": device,
        "ptr_mass": mass_sum / n, "ptr_mass_ratio": (mass_sum / n) / exch,
        "ptr_argmax_rate": argmax_sum / n, "exchangeable": exch,
        "per_example_median": per_example[len(per_example) // 2],
        "per_example_max": per_example[-1],
        "calibration": dict(model.r9_calibration),
    }


# ══ throughput (node1 only) ══════════════════════════════════════════════════════════════════════
def throughput(model: Any, *, batches: tuple[int, ...] = (32, 16, 8, 4, 2, 1), iters: int = 10,
               warmup: int = 3, n_examples: int = N_EXAMPLES_CORPUS_V2) -> dict[str, Any]:
    """One optimiser step, timed, at the largest batch that fits. §5.4's table, re-measured.

    The same shape as the skeleton's benchmark — AdamW, autocast bf16, forward + backward + step —
    so the new number and the superseded one describe the same work. What changed underneath is
    `Lp`: 32 -> 80, so the encoder is 5,248 memory positions per example against 2,176.
    """
    import torch
    import torch.nn.functional as F

    cfg = model.cfg
    model = model.to(device="cuda").train()
    for b in batches:
        try:
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats()
            batch = synthetic_batch(cfg, examples=b, seed=0, device="cuda")
            labels = torch.randint(0, cfg.out_dim, (b, cfg.ly), device="cuda")
            opt: Any = torch.optim.AdamW(model.parameters(), lr=3e-4, fused=True)

            def step(opt: Any = opt, batch: Any = batch, labels: Any = labels) -> None:
                with torch.autocast("cuda", dtype=torch.bfloat16):
                    logits = _forward(model, batch)
                    loss = F.cross_entropy(logits.reshape(-1, cfg.out_dim).float(),
                                           labels.reshape(-1))
                loss.backward()
                opt.step()
                opt.zero_grad(set_to_none=True)

            for _ in range(warmup):
                step()
            torch.cuda.synchronize()
            t0 = time.perf_counter()
            for _ in range(iters):
                step()
            torch.cuda.synchronize()
            el = (time.perf_counter() - t0) / iters
            peak = torch.cuda.max_memory_allocated() / 1e9
            del opt
            torch.cuda.empty_cache()
            return {"batch": b, "step_ms": el * 1e3, "examples_per_s": b / el,
                    "peak_vram_gb": peak, "epochs_per_day": 86400.0 / (n_examples / (b / el)),
                    "epoch_min": (n_examples / (b / el)) / 60.0, "n_examples": n_examples,
                    "mem_len": cfg.mem_len}
        except torch.OutOfMemoryError:
            torch.cuda.empty_cache()
            continue
    raise RuntimeError(f"no batch size in {batches} fit on this card")


# ══ rows ═════════════════════════════════════════════════════════════════════════════════════════
def _row(key: str, measured: Any, target: Any, tol: Any, source: str,
         ok: bool | None = None) -> dict[str, Any]:
    return {"key": key, "measured": measured, "target": target, "tol": tol, "source": source,
            "verdict": "pass" if (ok is None or ok) else "fail"}


def _perf_provenance(detail: dict[str, Any]) -> str:
    """Which `[perf]` switches the timed model was built with — IN THE ROW, not in a commit message.

    WORK_REVIEW WR-63. The 2026-08-04 re-pin moved `[S9]`'s four throughput/VRAM rows to the adopted
    stack (225.533 / 161.995 ms), and the committed source strings said only *"Pin re-taken at
    Lp = 80"* — they named the PREVIOUS re-pin and not the one that produced the number. A reader of
    `reports/S9-M3-model.md` therefore saw a 226 ms figure with nothing to say it is unreachable
    under `configs/base.toml`'s defaults, and `verify` cannot help: it re-renders the report from its
    own JSON, so a provenance the measurement never recorded is one no re-derivation can recover.

    Stated for BOTH settings rather than only when a switch is on: "unoptimised" is as much a fact
    about a number as "adopted stack" is, and a row that is silent when the flags are off makes the
    silence ambiguous the next time someone forgets to pass them.
    """
    perf = detail.get("perf") or {}
    c, f = bool(perf.get("compile_model")), bool(perf.get("flex_cross_attention"))
    if c and f:
        return (f"ADOPTED STACK — `[perf].compile_model` (mode {perf.get('compile_mode', 'default')!r}) "
                "+ `[perf].flex_cross_attention`, the pair `configs/{pilot40m,main150m}.toml` ship")
    if c or f:
        return (f"PARTIAL perf configuration — compile_model={c}, flex_cross_attention={f}; no run "
                "config ships this pair, so this row describes a path nothing runs")
    return ("UNOPTIMISED path — both `[perf]` switches OFF, i.e. `configs/base.toml`'s defaults and "
            "NOT what `configs/{pilot40m,main150m}.toml` run")


def s9_measurements(detail: dict[str, Any], gate: dict[str, Any]) -> list[dict[str, Any]]:
    """Every row `[S9]` requires that this run could take, plus the report-only ones it should."""
    from scmd.common.schemas import measured as ref

    on = f" [{detail['host']}]" if detail.get("host") else ""
    rows: list[dict[str, Any]] = []

    inv_all = detail.get("invariance", {})
    primary = detail.get("invariance_tiers", ["pilot"])[0]
    for tier, inv in inv_all.items():
        lead = tier == primary
        pre = "model." if lead else f"model.{tier}_"
        for dt, key, bound in (("fp64", "perm_rel_err_fp64", "perm_rel_err_fp64_max"),
                               ("fp32", "perm_rel_err_fp32", "perm_rel_err_fp32_max")):
            if dt not in inv:
                continue
            r = inv[dt]
            want = float(gate[bound])
            rows.append(_row(
                pre + key, r["rel_err"], want, "<",
                f"§5.1 over {r['perms']} seeded slot permutations at K={r['k']} x seeds "
                f"{r['seeds']} (WORST case, never the first: the figure straddles its bound, and "
                f"one seed would let whoever runs it choose the answer — per seed "
                f"{ {k: round(v['rel_err'], 12) for k, v in r['per_seed'].items()} }), tier {tier}, "
                f"{dt} on {r['device']}{on}. Max |Δ| over max |ref|, the pointer half compared "
                "against the reference GATHERED through the same permutation — a model that ignored "
                "BASE would pass a naive equality check and fail this one, and the identity "
                "permutation rides in every chunk so the reference goes through the same kernel. "
                f"Split by half: vocab {r['rel_err_vocab']:.3e} (scale {r['scale_vocab']:.3f}), "
                f"pointer {r['rel_err_ptr']:.3e} (scale {r['scale_ptr']:.3f}) — essentially ALL of "
                "it is in the pointer half. That is fix 6 becoming visible rather than a "
                "regression: the pointer half's OWN relative error is a 512-term dot product with "
                "~22x cancellation and was always this size, but the skeleton's 4.4e-7 divided it "
                "by the vocab scale while the pointer logits maxed near 0.06. The R9 solve makes "
                "them competitive (max ~1.5), so the same global metric now sees them",
                r["rel_err"] < want))
        if "bf16" in inv:
            r, want = inv["bf16"], float(gate["bf16_argmax_agree_min"])
            rows.append(_row(
                pre + "bf16_argmax_agree", r["argmax_agree"], want, ">=",
                f"joint-argmax agreement over {r['perms']} permutations x seeds {r['seeds']} under "
                f"AUTOCAST bf16 (fp32 master weights — what §5.4's benchmark and P5's training "
                f"actually run; a full parameter cast is a different model) on {r['device']}{on}, "
                f"tier {tier}. Relative error {r['rel_err']:.3e}, three to four orders above what "
                "fp32 gives, which is why the property is restated as argmax stability rather than "
                "dropped. This is the form §9's shuffled-BASE ablation needs: sampling reads an "
                f"argmax, not a logit. {r['disagreements']} disagreeing positions; agreement modulo "
                f"exact ties {r['argmax_agree_modulo_ties']:.6f}; worst top1-top2 gap at a "
                f"disagreeing position {r['disagreement_top_gap_max']:.5f} against an absolute "
                f"logit deviation of {r['abs_err']:.4f} — every disagreement is inside the bf16 "
                "noise floor at an UNTRAINED init, where the logits are near-uniform by "
                "construction. Reported, never substituted: the pre-registered row is the strict one",
                r["argmax_agree"] >= want))
            rows.append(_row(
                pre + "bf16_argmax_agree_modulo_ties", r["argmax_agree_modulo_ties"], 1.0,
                "report-only",
                "the same comparison counting a disagreement as agreement when the permuted run's "
                "choice is ALSO a maximiser of the reference logits — i.e. the two runs picked "
                "different members of a tie, which `argmax` resolves by index and permuting slots "
                "reorders. A DIAGNOSTIC of why the strict row reads what it reads, chosen after "
                "seeing the result and therefore report-only"))
    tol_m = float(gate["params_tol_m"])
    for tier in ("pilot", "main"):
        p = detail.get("params", {}).get(tier)
        if not p:
            continue
        want = float(gate[f"{tier}_params_m"])
        skel = ref(f"model.{tier}_params_m")
        got = p["params_m"]
        rows.append(_row(
            f"model.{tier}_params_m", got, want, f"+/-{tol_m}",
            f"{p['params']:,} parameters, tied embedding counted once, against the skeleton's "
            f"{skel} M. The delta is +{(got - skel) * 1e6:,.0f}: fix 4's `ptr_in` d² = "
            f"{p['breakdown_delta']['ptr_in']:,} (pre-registered — '`ptr_in` adds d²; the delta must "
            f"be explained in the report'), the encoder's final LayerNorm 2d = "
            f"{p['breakdown_delta']['enc_final_norm']:,} (a DISCLOSED seventh deviation: without it "
            "the pooled pointer key's scale is a function of n_enc, so R9's init band would be a "
            "property of encoder depth), and R9's scalar `balance` = 1. Formula-checked against "
            f"`ScmdConfig.expected_params()`{on}",
            abs(got - want) <= tol_m))
        rows.append(_row(f"model.{tier}_params_breakdown", json.dumps(p["breakdown"]), "—",
                         "report-only",
                         "parameters by top-level submodule — [S9]'s exit criterion asks for the "
                         "counts 'with a per-submodule breakdown', because a headline moving by "
                         "0.6 M means nothing and 0.6 M moving IN `ptr` is fix 4 landing where it "
                         "was predicted to"))

    r9 = detail.get("r9")
    if r9:
        exch = r9["exchangeable"]
        lo, hi = float(gate["r9_init_ptr_mass_lo"]), float(gate["r9_init_ptr_mass_hi"])
        alo, ahi = float(gate["r9_init_ptr_argmax_lo"]), float(gate["r9_init_ptr_argmax_hi"])
        rows.append(_row(
            "model.r9_init_ptr_mass", r9["ptr_mass"], exch, f"x[{lo}, {hi}]",
            f"mean softmax mass on the K pointer logits at init, over {r9['examples']} fresh "
            f"examples / {r9['positions']} positions at the {detail['r9_tier']} tier on "
            f"{r9['device']}{on} — ratio {r9['ptr_mass_ratio']:.4f} to the exchangeable point "
            f"K/(V+K) = {exch:.6f}. Solved for at construction by `heads.r9_calibrate`: a scale on "
            "`ptr_q` and the scalar `balance`, because a scale ALONE moves the mass the wrong way "
            "whenever the bilinear form's rank-1 common term is negative",
            lo * exch <= r9["ptr_mass"] <= hi * exch))
        rows.append(_row(
            "model.r9_init_ptr_argmax", r9["ptr_argmax_rate"], exch, f"[{alo}, {ahi}]",
            f"fraction of the same {r9['positions']} positions whose argmax is a pointer. R9's two "
            "named failures are ~0 and ~100% and both are outside the band. Per-example median "
            f"{r9['per_example_median']:.4f}, max {r9['per_example_max']:.4f} — the rate is an "
            "EXAMPLE-level property at init, which is why the calibration batch holds several "
            "examples and why the pooled figure is the one reported",
            alo <= r9["ptr_argmax_rate"] <= ahi))

    for tier in ("pilot", "main"):
        t = detail.get("throughput", {}).get(tier)
        if not t:
            continue
        advisory = bool(detail.get("advisory"))
        pre = "model.advisory_" if advisory else "model."
        frac = float(gate["step_ms_tol_frac"])
        # `gates.toml` FIRST, `schemas.MEASURED` only as the pre-S9 fallback. The plan's authority
        # table says a gate threshold is `config/gates.toml` and nothing else; `MEASURED` is a
        # record of what a run measured, which is a different kind of claim and was never meant to
        # be the bound. Until the DEVIATION block landed there was no key here to read, so the
        # skeleton's figure served as both — that is exactly the conflation the fallback ends.
        repinned = f"{tier}_step_ms" in gate
        want_ms = float(gate[f"{tier}_step_ms"]) if repinned else ref(f"model.{tier}_step_ms")
        want_gb = float(gate[f"{tier}_peak_vram_gb_max"])
        stale = (
            f"Pin re-taken at Lp = {detail['lp']} ({t['mem_len']} encoder positions) — the "
            f"DEVIATION block in `[S9.thresholds]`, against the skeleton's "
            f"{ref(f'model.{tier}_step_ms')} ms at Lp = 32 (2,176). Pre-registered by "
            "plan/P4-model/gates.md as stale by construction, so it was re-pinned whichever side "
            "the new measurement fell on."
            if repinned else
            "⚠ THE PIN IS STALE BY CONSTRUCTION: it was measured at Lp = 32 (2,176 encoder "
            f"positions) and this run is at Lp = {detail['lp']} ({t['mem_len']} positions). "
            "plan/P4-model/gates.md pre-registers the supersession — re-pin in the commit that "
            "takes these, as a DEVIATION block with the old and new values both visible. The "
            "comparison is not softened here, because a gate that widens to fit its first "
            "measurement is not a gate.")
        rows.append(_row(
            f"{pre}{tier}_step_ms", t["step_ms"], want_ms, f"+{frac:.0%}",
            f"forward + backward + fused AdamW at batch {t['batch']}, {t['examples_per_s']:.1f} "
            f"ex/s, {t['epochs_per_day']:.1f} epochs/day over corpus_v2's {t['n_examples']:,} "
            f"examples{on}, {_perf_provenance(detail)}. {stale}",
            None if advisory else t["step_ms"] <= want_ms * (1 + frac)))
        rows.append(_row(
            f"{pre}{tier}_peak_vram_gb", t["peak_vram_gb"], want_gb, "<=",
            f"`torch.cuda.max_memory_allocated` over the timed steps at batch {t['batch']}{on}, "
            f"{_perf_provenance(detail)}. {stale}",
            None if advisory else t["peak_vram_gb"] <= want_gb))

    pad = detail.get("pad_slot")
    if pad:
        rows.append(_row(
            "model.pad_slot_rel_err", max(p["rel_err"] for p in pad), 0.0, "report-only",
            "GAP-M3-001 as a number: worst relative deviation between K_eff real slots padded to "
            f"K_MAX and the same K_eff slots alone, over K_eff in {[p['k_eff'] for p in pad]}{on}. "
            "Not gated by [S9.thresholds] and reported because it is the gap's own statement — "
            "K ~ U{8, 16, 32, 64} is unsound at anything above float noise"))
    if "k_axis_offenders" in detail:
        bad = detail["k_axis_offenders"]
        rows.append(_row("model.k_axis_params", len(bad), 0, "==",
                         "fix 5, reflectively over named_parameters() and named_buffers() at both "
                         f"tiers: {bad if bad else 'none'}. A K-indexed parameter trains fine at "
                         "K=64 and silently breaks padding invariance at K=8, and it is invisible "
                         "in a forward pass", not bad))
    if "arms_match" in detail:
        rows.append(_row("model.ar_arm_params_match", detail["arms_match"], True, "==",
                         "§9's matched baseline: `ScmdConfig.causal` reaches a mask and never a "
                         "shape, so the diffusion and AR arms have identical parameter counts. "
                         "`xue2025anyorder` is why this is checked rather than asserted — the "
                         "AR/MDM comparison is architecturally confounded unless the arms match",
                         bool(detail["arms_match"])))
    return rows


# ══ commands ═════════════════════════════════════════════════════════════════════════════════════
def _params_detail(tier: str) -> dict[str, Any]:
    from dataclasses import replace

    from scmd.model.scmd import TIERS, Scmd

    cfg = TIERS[tier]
    model = Scmd(replace(cfg, r9_calibrate=False))       # counts do not depend on the calibration
    d = cfg.d
    return {"params": model.n_params(), "params_m": round(model.n_params() / 1e6, 6),
            "expected": cfg.expected_params(), "breakdown": model.param_breakdown(),
            "breakdown_delta": {"ptr_in": d * d,
                                "enc_final_norm": 2 * d if cfg.enc_final_norm else 0,
                                "r9_balance": 1},
            "k_axis_offenders": model.k_axis_offenders(), "mem_len": cfg.mem_len}


def cmd_params(args: argparse.Namespace) -> int:
    detail = {t: _params_detail(t) for t in args.tiers.split(",")}
    for tier, d in detail.items():
        print(f"{tier:6s} {d['params']:>12,}  ({d['params_m']:.4f} M)  "
              f"formula {'OK' if d['params'] == d['expected'] else 'MISMATCH'}  "
              f"mem_len {d['mem_len']}")
        for name, n in sorted(d["breakdown"].items(), key=lambda kv: -kv[1]):
            print(f"         {name:<12s} {n:>12,}")
    return 0


def invariance_over_seeds(tier: str, *, dtype: str, perms: int, device: str,
                          seeds: tuple[int, ...], chunk: int,
                          compile_model: bool = False, flex_cross_attention: bool = False,
                          compile_mode: str = "default") -> dict[str, Any]:
    """`permutation_invariance` at each seed, reduced to the WORST case.

    Worst rather than first, and the reason is the measurement's own marginality: at the pilot tier
    the fp32 figure is 9.745e-6 at seed 0 and 1.081e-5 at seed 2, straddling the pre-registered
    1e-5. A single seed would let whoever runs it choose the answer, which is the move WR-20 refuses
    even when nobody intends it. The figure is already a max over 200 permutations and 6.3M logits,
    so taking a max over seeds too is the same statistic on a larger sample rather than a new one.

    THE TWO `[perf]` SWITCHES REACH THIS PASS, AND UNTIL 2026-08-04 THEY DID NOT — which meant
    `[S9.thresholds].impl_must_pass_s9_invariance` ("the WHOLE suite under the new path, not a
    subset") could not be satisfied by any invocation. `cmd_s9_gate` gave the flags to the
    throughput pass and built this one with a bare `build(tier)`, so the committed invariance rows
    came back byte-identical across the flip — positive evidence they were taken on the unoptimised
    path, since the flex-vs-dense difference is 1.276e-06 and not zero. WORK_REVIEW WR-64.

    It is not a formality at this tolerance. `main_perm_rel_err_fp32` is 9.507264e-06 against a bar
    of 1e-5, i.e. **4.93e-07 of headroom against a 1.276e-06 perturbation**, on a row named in
    `[S9]`'s own `do_not_proceed_if`. Whichever way that measurement falls, it has to be taken
    rather than assumed — and the figure belongs BESIDE the existing rows, not over them.

    Off by default, exactly as `[perf]` is, so an invocation that passes nothing reproduces the
    committed rows.
    """
    from scmd.model.scmd import build, compile_model as compile_model_fn

    runs = []
    for seed in seeds:
        model = build(tier)
        if flex_cross_attention:
            # Same pairing rule `RunSpec.check` and `_built_for_throughput` enforce, for the same
            # reason: uncompiled, `flex_attention` materialises the full score matrix, so the
            # combination measures a path nothing runs.
            if not compile_model:
                raise SystemExit("--flex-cross-attention requires --compile-model; uncompiled flex "
                                 "materialises the full score matrix and is not the adopted path.")
            model = model.use_flex_cross_attention(True)
        if compile_model:
            model = compile_model_fn(model, mode=compile_mode)
        t0 = time.perf_counter()
        r = permutation_invariance(model, perms=perms, dtype=dtype, device=device, seed=seed,
                                   chunk=chunk)
        r["seed"] = seed
        r["wall_s"] = round(time.perf_counter() - t0, 2)
        runs.append(r)
        del model
    worst = max(runs, key=lambda r: r["rel_err"])
    out = dict(worst)
    out["seeds"] = list(seeds)
    out["rel_err"] = max(r["rel_err"] for r in runs)
    out["rel_err_vocab"] = max(r["rel_err_vocab"] for r in runs)
    out["rel_err_ptr"] = max(r["rel_err_ptr"] for r in runs)
    out["argmax_agree"] = min(r["argmax_agree"] for r in runs)
    out["argmax_agree_modulo_ties"] = min(r["argmax_agree_modulo_ties"] for r in runs)
    out["disagreements"] = sum(r["disagreements"] for r in runs)
    out["disagreement_top_gap_max"] = max(r["disagreement_top_gap_max"] for r in runs)
    out["per_seed"] = {r["seed"]: {"rel_err": r["rel_err"], "argmax_agree": r["argmax_agree"]}
                       for r in runs}
    out["wall_s"] = round(sum(r["wall_s"] for r in runs), 2)
    return out


def _seeds(spec: str) -> tuple[int, ...]:
    return tuple(int(x) for x in spec.split(",") if x.strip())


def cmd_invariance(args: argparse.Namespace) -> int:
    device = _resolve_device(args.device)
    out: dict[str, Any] = {}
    for dt in args.dtypes.split(","):
        out[dt] = invariance_over_seeds(args.tier, dtype=dt, perms=args.perms, device=device,
                                        seeds=_seeds(args.seeds), chunk=args.chunk)
        r = out[dt]
        print(f"{dt:5s} perms={r['perms']:<4d} rel_err={r['rel_err']:.3e} "
              f"(vocab {r['rel_err_vocab']:.2e} / ptr {r['rel_err_ptr']:.2e}) "
              f"argmax_agree={r['argmax_agree']:.6f} "
              f"(mod ties {r['argmax_agree_modulo_ties']:.6f}, "
              f"{r['disagreements']} disagreeing, worst top1-top2 gap "
              f"{r['disagreement_top_gap_max']:.5f}) [{r['wall_s']}s on {device}]")
    print(json.dumps(out, indent=2, sort_keys=True), file=sys.stderr)
    return 0


def cmd_r9_init(args: argparse.Namespace) -> int:
    from scmd.model.scmd import build

    model = build(args.tier)
    r = r9_init(model, examples=args.examples, device=_resolve_device(args.device), seed=args.seed)
    print(json.dumps(r, indent=2, sort_keys=True))
    return 0


def _built_for_throughput(tier: str, args: argparse.Namespace) -> Any:
    """`build(tier)`, then whatever `[perf]` switches the caller asked for.

    THE GAP THIS CLOSES. `[perf].compile_model` and `[perf].flex_cross_attention` are read by
    `scmd.train.run.build_runner`, which is the RUN path. `throughput()` below is the only pass that
    can satisfy `[S9]`'s `model.*_step_ms` and `model.*_peak_vram_gb` rows, and it takes a model — so
    until this function existed the gate's own instrument could not see the switches at all, and
    `make s9-measure` timed the unoptimised path no matter what any config said. A speedup the
    measurement pass cannot express is a speedup that can never be pinned.

    Off by default, exactly as `[perf]` is: passing neither flag reproduces the committed rows.
    """
    from dataclasses import replace as _replace

    from scmd.model.scmd import TIERS, Scmd, build, compile_model

    # ── GEOMETRY OVERRIDES, added 2026-09-11 for P16's variant ladder ──────────────────────────
    # WHY THE PASS NEEDS THEM. `throughput` prices a TIER, and the ladder's arm b is `pilot` with
    # `k_max = 32` — a geometry that deliberately CANNOT be a registered tier, because `K_MAX`
    # materialises no parameter ([S9]'s `k_axis_params = 0`), so it is shape-identical to `pilot`
    # and registering it would force the production tier onto `UNDECIDABLE_FROM_WEIGHTS`. Without
    # an override the highest-value arm of the ladder is the one arm that cannot be measured —
    # which is the `[perf]` lesson one function up, in a new place: a measurement pass that cannot
    # see a switch can never pin it.
    #
    # THEY ARE ON `throughput` ONLY, NOT ON `_perf_flags`. `s9-gate` shares that helper and PINS
    # gate rows from both tiers in one pass; a geometry override reachable from there could move a
    # pinned row onto a geometry nothing runs, which is WR-61's shape.
    over = {k: getattr(args, k) for k in ("k_max", "lt", "ly")
            if getattr(args, k, 0)}
    if over:
        if tier not in TIERS:
            raise SystemExit(f"--k-max/--lt/--ly override a registered tier; {tier!r} is not one")
        model = Scmd(_replace(TIERS[tier], **over))
    else:
        model = build(tier)
    if getattr(args, "flex_cross_attention", False):
        # Same pairing rule `RunSpec.check` enforces, for the same reason: uncompiled,
        # `flex_attention` falls back to an unfused implementation that materialises the full score
        # matrix, so timing that combination would measure the cost the flag exists to delete.
        if not getattr(args, "compile_model", False):
            raise SystemExit("--flex-cross-attention requires --compile-model; uncompiled flex "
                             "materialises the full score matrix and is slower than the dense path.")
        model = model.use_flex_cross_attention(True)
    if getattr(args, "compile_model", False):
        model = compile_model(model, mode=args.compile_mode)
    return model


#: Each tier's SHIPPED micro-batch — `configs/{pilot40m,main150m}.toml` `[optim].micro_batch`, except
#: that the pilot's `[S9]`/`[S16]` rows were taken at the ladder's 32 and derive from 32. A tier
#: absent here keeps `throughput()`'s free ladder.
PINNED_BATCH: dict[str, tuple[int, ...]] = {"pilot": (32,), "main": (8,),
                                             # corpus v5e: `configs/pilot40m-v5e.toml` ships 8 x 8.
                                             "pilot_v5e": (8,), "pilot_v5e_leancore": (8,),
                                             "pilot_v5e_top100": (8,),
                                             # X-075's rungs ship the same 8 x 8 (their configs
                                             # include pilot40m-v5e.toml's [optim]).
                                             "pilot_v5e_e4d7": (8,), "pilot_v5e_e3d4": (8,),
                                             "pilot_v5e_e6d5": (8,),
                                             "pilot_v5e_foundation": (8,),
                                             "pilot_v5e_leancore_shown": (8,),
                                             "pilot_v5e_init_shown": (8,), "pilot_v5e_deep": (8,)}


def _batch_ladder(tier: str, args: argparse.Namespace) -> dict[str, tuple[int, ...]]:
    """The micro-batch ladder for `tier`: `--batches` if given, else the tier's pinned split.

    WHY THIS IS NOT COSMETIC. `throughput()` walks its ladder and times the LARGEST MICRO-BATCH THAT
    FITS, which is not the same thing as the micro-batch the run config declares. The two agreed
    while memory was tight and stopped agreeing the moment `--compile-model` returned 1.66 GB: at the
    main tier the ladder then reaches 16 (23.104 GB, 91.4% of the card), while
    `configs/main150m.toml` ships 8 and `[S18].peak_vram_gb_max` is derived from 8. A row pinned from
    the free ladder would describe a configuration nothing runs — which is exactly the shape of
    WR-61, where four documents said 8 and the config said 16.

    AND IT HAS TO BE PER TIER, which one draft of this got wrong: `s9-gate` measures BOTH tiers in
    one pass, so a single `--batches` would force one split on two tiers whose pins were taken at
    different ones. `--batches` therefore overrides for every tier in the pass and is for probing;
    the default is each tier's own.
    """
    if getattr(args, "batches", ""):
        return {"batches": tuple(int(b) for b in args.batches.split(",") if b)}
    if tier in PINNED_BATCH:
        return {"batches": PINNED_BATCH[tier]}
    return {}


def _perf_flags(p: Any) -> None:
    """The two `[perf]` switches, as flags, on any subcommand that times a step."""
    p.add_argument("--compile-model", action="store_true",
                   help="[perf].compile_model — torch.compile the encode/decode entry points")
    p.add_argument("--compile-mode", default="default", help="'default' or 'reduce-overhead'")
    p.add_argument("--flex-cross-attention", action="store_true",
                   help="[perf].flex_cross_attention — BlockMask on the decoder cross-attention; "
                        "requires --compile-model")
    p.add_argument("--batches", default="",
                   help="comma-separated micro-batch ladder; the largest that FITS is timed. "
                        "Default 32,16,8,4,2,1 — which measures whatever fits, NOT what the run "
                        "config declares. Pass the config's own micro_batch to pin a row against it")


def cmd_throughput(args: argparse.Namespace) -> int:
    info = _gpu_info(_resolve_device(args.device))
    if not info.get("gpu24_eligible") and not args.advisory:
        raise SystemExit(
            f"throughput and peak-VRAM figures are node1-only: {info}. plan/P4-model/caveats.md §7 "
            "refuses a figure from a different GPU part with a different power cap and a different "
            "torch build, and the gpu24 tier refuses an attestation from a card under 23.5 GB. "
            "Re-run with --advisory to emit it under `model.advisory_*`, which no gate can match."
        )
    m = _built_for_throughput(args.tier, args)
    r = throughput(m, n_examples=args.n_examples, **_batch_ladder(args.tier, args))
    # AN OVERRIDDEN GEOMETRY IS NOT A TIER AND THE ROW SAYS SO, rather than leaving it true but
    # invisible: `tier_effective` names what was built and `geometry_override` is a boolean a
    # reader can filter on. No `required_measurement` names a geometry, so such a figure could not
    # satisfy one anyway — this makes that legible instead of merely the case.
    over = {k: getattr(args, k) for k in ("k_max", "lt", "ly") if getattr(args, k, 0)}
    cfg = getattr(m, "cfg", None)
    eff = {k: getattr(cfg, k) for k in ("lt", "lp", "ly", "k_max") if hasattr(cfg, k)}
    suffix = "+" + ",".join(f"{k}={v}" for k, v in sorted(over.items())) if over else ""
    print(json.dumps({**r, **info,
                      "tier": args.tier,
                      "tier_effective": args.tier + suffix,
                      "geometry_override": bool(over),
                      "geometry": eff,
                      "encoder_len": eff.get("lt", 0) + eff.get("k_max", 0) * eff.get("lp", 0)},
                     indent=2, sort_keys=True))
    return 0


def cmd_s9_gate(args: argparse.Namespace) -> int:
    from scmd.common.schemas import LP
    from scmd.model.scmd import build

    t0 = time.time()
    cfg_host = load_host_config(args.host or None)
    device = _resolve_device(args.device)
    gpu = _gpu_info(device)
    inv_tiers = [t for t in args.invariance_tiers.split(",") if t]
    detail: dict[str, Any] = {
        "host": cfg_host.name, "hostname": socket.gethostname(), "python": platform.python_version(),
        "lp": LP, "device": device, "gpu": gpu, "advisory": bool(args.advisory_throughput),
        "invariance_tiers": inv_tiers, "r9_tier": args.r9_tier,
        # Recorded on the pass, not on the caller, so every row it emits can name the configuration
        # it was taken under (WR-63). The invariance pass reads the same two switches as of
        # 2026-08-04, which is what makes `impl_must_pass_s9_invariance` satisfiable at all (WR-64).
        "perf": {"compile_model": bool(args.compile_model),
                 "flex_cross_attention": bool(args.flex_cross_attention),
                 "compile_mode": args.compile_mode},
    }

    tiers = tuple(t for t in args.tiers.split(",") if t)
    detail["params"] = {t: _params_detail(t) for t in tiers}
    detail["k_axis_offenders"] = sorted(
        {o for d in detail["params"].values() for o in d["k_axis_offenders"]})
    diff = build(tiers[0])
    detail["arms_match"] = diff.n_params() == build(tiers[0], causal=True).n_params()
    del diff

    detail["invariance"] = {
        tier: {dt: invariance_over_seeds(tier, dtype=dt, perms=args.perms, device=device,
                                         seeds=_seeds(args.seeds), chunk=args.chunk,
                                         compile_model=bool(args.compile_model),
                                         flex_cross_attention=bool(args.flex_cross_attention),
                                         compile_mode=args.compile_mode)
               for dt in args.dtypes.split(",")}
        for tier in inv_tiers}

    model = build(args.r9_tier)
    detail["r9"] = r9_init(model, examples=args.r9_examples, device=device, seed=args.seed)
    detail["pad_slot"] = [pad_slot_invariance(model, k_eff=k, device=device, seed=args.seed)
                          for k in (8, 16, 32)]
    del model

    if device.startswith("cuda") and (gpu.get("gpu24_eligible") or args.advisory_throughput):
        detail["throughput"] = {t: throughput(_built_for_throughput(t, args),
                                              n_examples=args.n_examples, **_batch_ladder(t, args))
                                for t in tiers}
    else:
        print(f"NOT measuring throughput/VRAM: {gpu}. Those four rows are node1-only "
              "(plan/P4-model/caveats.md §7); the report will render INCOMPLETE, which is the "
              "designed behaviour rather than a stage that renders green saying nothing.",
              file=sys.stderr)

    detail["wall_s"] = round(time.time() - t0, 1)
    rows = s9_measurements(detail, _gate_thresholds("S9"))
    for m in rows:
        val = m["measured"]
        shown = f"{val:.6g}" if isinstance(val, float) else str(val)
        print(f"  {m['verdict'].upper():4s} {m['key']:34s} {shown[:28]:>28s} "
              f"{m['tol']} {m['target']}")

    out_dir = Path(args.out) if args.out else Path(cfg_host.data_root) / "data" / S9_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "measurements.json").write_text(json.dumps(rows, indent=2, sort_keys=True) + "\n",
                                               encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(
        json.dumps({"measurements": rows, "detail": detail}, indent=2, sort_keys=True, default=str)
        + "\n", encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'}", file=sys.stderr)
    return 1 if any(m["verdict"] == "fail" for m in rows) else 0


def _dv_spec(args: argparse.Namespace) -> Any:
    """The `RunSpec` of `--config` (+ `--set`, `--tier` as `run.model_tier`) for an A6 pass."""
    from scmd.train.run import RunSpec

    if not getattr(args, "config", ""):
        raise SystemExit("an A6 pass reads a DV view through a run config: pass --config "
                         "(configs/pilot40m-v6-dv.toml or a rung of it)")
    sets = list(getattr(args, "set", None) or ())
    if getattr(args, "tier", ""):
        sets.append(f"run.model_tier={args.tier}")
    return RunSpec.load(Path(args.config), sets)


def _write_pass(out_dir: Path, rows: list[dict[str, Any]], detail: dict[str, Any]) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "measurements.json").write_text(json.dumps(rows, indent=2, sort_keys=True) + "\n",
                                               encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(
        json.dumps({"measurements": rows, "detail": detail}, indent=2, sort_keys=True, default=str)
        + "\n", encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'}", file=sys.stderr)


def _print_rows(rows: list[dict[str, Any]]) -> None:
    for m in rows:
        val = m["measured"]
        shown = f"{val:.6g}" if isinstance(val, float) else str(val)
        print(f"  {m['verdict'].upper():4s} {m['key']:34s} {shown[:28]:>28s} {m['tol']} {m['target']}")


def cmd_dv_invariance(args: argparse.Namespace) -> int:
    """`[S9]` on A6's real entries (`dv_invariance_pass`), report-only rows (`DV_S9_KEYS`)."""
    cfg = load_host_config(args.host or None)
    spec = _dv_spec(args)
    t0 = time.time()
    detail = dv_invariance_pass(cfg, spec, n_rows=int(args.rows), perms=int(args.perms),
                                seeds=_seeds(args.seeds),
                                dtypes=tuple(d for d in args.dtypes.split(",") if d),
                                device=_resolve_device(args.device))
    detail.update(host=cfg.name, hostname=socket.gethostname(), config=str(args.config),
                  wall_s=round(time.time() - t0, 1))
    rows = dv_s9_measurements(detail, _gate_thresholds("S9"))
    _print_rows(rows)
    _write_pass(Path(args.out) if args.out else Path(cfg.data_root) / "data" / S9_DV_DIR, rows, detail)
    return 0


def cmd_s10_gate(args: argparse.Namespace) -> int:
    """`[S10]`'s four rows. Separate from `s9-gate` because they share no harness with it.

    `--dv` (WP-P4): A6's `[S10]` under R14 instead — `noise.dv_tactic_atomic_frac` and
    `noise.dv_couple_atomic_frac` over a DV view's real `proof_spans` / `couple` through
    `corrupt_coupled` (`s10_gate.dv_s10_pass`), report-only, written to `S10_DV_DIR`."""
    from scmd.model import s10_gate as g

    cfg = load_host_config(args.host or None)
    if getattr(args, "dv", False):
        spec = _dv_spec(args)
        t0 = time.time()
        detail = g.dv_s10_pass(cfg, spec, n_rows=int(args.rows), micro=int(args.micro),
                               draws=int(args.draws))
        detail.update(host=cfg.name, config=str(args.config), wall_s=round(time.time() - t0, 1))
        rows = g.s10_dv_measurements(detail, _gate_thresholds("S10"))
        _print_rows(rows)
        _write_pass(Path(args.out) if args.out else Path(cfg.data_root) / "data" / g.S10_DV_DIR,
                    rows, detail)
        return 0
    if getattr(args, "config", ""):
        raise SystemExit("s10-gate --config without --dv: the four flat rows read no view")
    t0 = time.time()
    detail: dict[str, Any] = {"host": cfg.name}
    detail["nelbo"] = g.nelbo_rel_err(samples=args.samples, chunk=args.chunk)
    detail["tactic"] = g.tactic_atomic()
    detail["overfit"] = g.overfit_loss(steps=args.steps)
    detail["repair"] = g.repair_locality()
    detail["wall_s"] = round(time.time() - t0, 1)

    rows = g.s10_measurements(detail, _gate_thresholds("S10"))
    for m in rows:
        val = m["measured"]
        shown = f"{val:.6g}" if isinstance(val, float) else str(val)
        print(f"  {m['verdict'].upper():4s} {m['key']:28s} {shown[:28]:>28s} "
              f"{m['tol']} {m['target']}")

    out_dir = Path(args.out) if args.out else Path(cfg.data_root) / "data" / S10_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "measurements.json").write_text(json.dumps(rows, indent=2, sort_keys=True) + "\n",
                                               encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(
        json.dumps({"measurements": rows, "detail": detail}, indent=2, sort_keys=True, default=str)
        + "\n", encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'}", file=sys.stderr)
    return 1 if any(m["verdict"] == "fail" for m in rows) else 0


def cmd_data_path(args: argparse.Namespace) -> int:
    """Where the pass writes. The `Makefile` asks this instead of spelling a directory (WR-21)."""
    cfg = load_host_config(args.host or None)
    out = Path(cfg.data_root) / "data" / (S10_DIR if getattr(args, "stage", "S9") == "S10"
                                          else S9_DIR)
    print(out / args.file if args.file else out)
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="python -m scmd.model.cli", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("params", help="parameter counts and per-submodule breakdown")
    p.add_argument("--tiers", default="pilot,main")
    p.set_defaults(func=cmd_params)

    i = sub.add_parser("invariance", help="§5.1 over N seeded slot permutations, per dtype")
    i.add_argument("--tier", default="pilot")
    i.add_argument("--dtypes", default=",".join(DTYPES))
    i.add_argument("--perms", type=int, default=200)
    i.add_argument("--seeds", default="0,1,2", help="worst case is reported, never the first")
    i.add_argument("--chunk", type=int, default=8)
    i.add_argument("--device", default="auto")
    i.set_defaults(func=cmd_invariance)

    r = sub.add_parser("r9-init", help="fix 6: realised init pointer mass and argmax rate")
    r.add_argument("--tier", default="pilot")
    r.add_argument("--examples", type=int, default=32)
    r.add_argument("--seed", type=int, default=100)
    r.add_argument("--device", default="auto")
    r.set_defaults(func=cmd_r9_init)

    t = sub.add_parser("throughput", help="ms/step and peak VRAM — node1 only")
    t.add_argument("--tier", default="pilot")
    t.add_argument("--device", default="auto")
    t.add_argument("--n-examples", type=int, default=N_EXAMPLES_CORPUS_V2)
    t.add_argument("--advisory", action="store_true",
                   help="emit under model.advisory_* on a card no gate accepts")
    # Geometry overrides live HERE and not in `_perf_flags`, which `s9-gate` also uses — see
    # `_built_for_throughput`.
    t.add_argument("--k-max", type=int, default=0,
                   help="override the tier's K_MAX. For a geometry that cannot be a registered "
                        "tier because K materialises no parameter; the row is marked "
                        "geometry_override and names tier_effective")
    t.add_argument("--lt", type=int, default=0, help="override the tier's LT (target budget)")
    t.add_argument("--ly", type=int, default=0, help="override the tier's LY (decoder canvas)")
    _perf_flags(t)
    t.set_defaults(func=cmd_throughput)

    g = sub.add_parser("s9-gate", help="[S9]: every row the host can take, merged")
    g.add_argument("--tiers", default="pilot,main")
    g.add_argument("--invariance-tiers", default="pilot,main",
                   help="the FIRST supplies [S9]'s unqualified rows; the rest get model.<tier>_*")
    g.add_argument("--r9-tier", default="pilot")
    g.add_argument("--dtypes", default=",".join(DTYPES))
    g.add_argument("--perms", type=int, default=200)
    g.add_argument("--r9-examples", type=int, default=32)
    g.add_argument("--seed", type=int, default=0, help="the R9 and pad-slot passes")
    g.add_argument("--seeds", default="0,1,2", help="the invariance pass; worst case is reported")
    g.add_argument("--chunk", type=int, default=8)
    g.add_argument("--device", default="auto")
    g.add_argument("--n-examples", type=int, default=N_EXAMPLES_CORPUS_V2)
    g.add_argument("--advisory-throughput", action="store_true")
    _perf_flags(g)
    g.add_argument("--out", default="")
    g.set_defaults(func=cmd_s9_gate)

    dvi = sub.add_parser("dv-invariance",
                         help="A6's [S9] on real DV entries (report-only rows, model.dv_*)")
    dvi.add_argument("--config", required=True, help="an A6 run config (its view and DV tier)")
    dvi.add_argument("--set", action="append", default=[], help="a RunSpec override, key=value")
    dvi.add_argument("--tier", default="", help="a DV tier (default: the config's run.model_tier)")
    dvi.add_argument("--rows", type=int, default=8, help="served train rows at epoch 0 (one batch)")
    dvi.add_argument("--dtypes", default=",".join(DTYPES))
    dvi.add_argument("--perms", type=int, default=24)
    dvi.add_argument("--seeds", default="0,1,2", help="worst case is reported, never the first")
    dvi.add_argument("--device", default="auto")
    dvi.add_argument("--out", default="")
    dvi.set_defaults(func=cmd_dv_invariance)

    s10 = sub.add_parser("s10-gate", help="[S10]: the four declared measurements, re-run")
    s10.add_argument("--samples", type=int, default=100_000, help="NELBO Monte-Carlo draws")
    s10.add_argument("--chunk", type=int, default=2000)
    s10.add_argument("--steps", type=int, default=400, help="the overfit budget")
    s10.add_argument("--dv", action="store_true",
                     help="A6's [S10] under R14 on a DV view's real spans/couples (needs --config)")
    s10.add_argument("--config", default="", help="--dv: an A6 run config")
    s10.add_argument("--set", action="append", default=[], help="--dv: a RunSpec override")
    s10.add_argument("--tier", default="", help="--dv: a DV tier (default: the config's)")
    s10.add_argument("--rows", type=int, default=256, help="--dv: served train rows at epoch 0")
    s10.add_argument("--micro", type=int, default=32, help="--dv: rows per collated batch")
    s10.add_argument("--draws", type=int, default=12, help="--dv: corruption draws per batch")
    s10.add_argument("--out", default="")
    s10.set_defaults(func=cmd_s10_gate)

    dp = sub.add_parser("data-path", help="resolve the pass directory (the Makefile uses this)")
    dp.add_argument("--file", default="")
    dp.add_argument("--stage", default="S9", choices=("S9", "S10"))
    dp.set_defaults(func=cmd_data_path)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
