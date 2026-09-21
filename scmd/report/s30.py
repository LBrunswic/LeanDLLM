"""`[S30]` — the WL-channel campaign's rung-1 aggregator: every required row, one emitter.

The stage's rows come from FIVE producers (the tok pass, the two sibling shard builds, the
sibling-identity tool, the model instruments, the screen), and WR-91's rule is one emitter per
declared row. This module reads each producer's committed artifact — or runs the instrument
inline where the instrument IS a pure function of the code (the model rows) — and emits the one
`measurements.json` that `make report-S30` merges. An absent producer drops its rows: the report
then computes INCOMPLETE, which is the honest state, never a silent pass.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from scmd.report.s16 import _row

#: The variant tiers whose structural rows this stage gates, and the perm budget each carries.
#: PERM_GNN takes [S9]'s full 200-permutation sweep (its geometry exists for exactly this);
#: the SMALL-based sig/combo configs run 20, the [S9] SMALL discipline.
PERM_PLAN: tuple[tuple[str, int], ...] = (("perm_gnn", 200), ("small_gnn", 20))
EXPECTED_PARAM_TIERS: tuple[str, ...] = ("pilot_gnn", "micro_gnn", "pilot_sig", "micro_sig",
                                         "pilot_gnnsig", "micro_gnnsig", "small_gnn", "perm_gnn",
                                         #: S34's readout arms. They are here rather than in a
                                         #: stage of their own because the row is "every variant
                                         #: tier's built count matches its formula", and a list
                                         #: that omits the newest variant asserts less each time
                                         #: one is added.
                                         "pilot_dual", "micro_dual")


def model_rows(gate: Mapping[str, Any], *, host: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """The four `model.*` rows, run inline on CPU — they are properties of the code, not of a run."""
    import torch

    from dataclasses import replace as _replace

    from scmd.model.cli import pad_slot_invariance, permutation_invariance
    from scmd.model.scmd import SMALL, Scmd, TIERS, build

    rows: list[dict[str, Any]] = []
    detail: dict[str, Any] = {}

    tol = float(gate["perm_rel_err_max"])
    worst, per = 0.0, {}
    for tier, perms in PERM_PLAN:
        r = permutation_invariance(build(tier), perms=perms, dtype="fp64", device="cpu")
        per[tier] = {"rel_err": r["rel_err"], "perms": perms, "argmax_agree": r["argmax_agree"]}
        worst = max(worst, float(r["rel_err"]))
    sig_small = _replace(SMALL, sig_bag=True, sig_vocab=96)
    r = permutation_invariance(Scmd(sig_small), perms=20, dtype="fp64", device="cpu")
    per["small_sig"] = {"rel_err": r["rel_err"], "perms": 20}
    worst = max(worst, float(r["rel_err"]))
    # S34's readout arm, at SMALL width and SMALL's own vocabulary — the registered tiers split at
    # 15848, which SMALL cannot hold, and the property under test is a property of the SHAPES. The
    # split is per-slot, so equivariance is structural here too; measuring it is what says so.
    dual_small = _replace(SMALL, dual_key=True, sig_split_id=SMALL.vocab_size // 2)
    r = permutation_invariance(Scmd(dual_small), perms=20, dtype="fp64", device="cpu")
    per["small_dual"] = {"rel_err": r["rel_err"], "perms": 20}
    worst = max(worst, float(r["rel_err"]))
    detail["perm"] = per
    rows.append(_row(
        "model.perm_equivariance_gnn", worst, tol, "<=",
        f"[m] {host}: worst fp64 relabeling-equivariance error over {sorted(per)} — slots AND "
        f"slot_adj/slot_sig permuted together, [S9]'s sweep with the graph-tier bar "
        f"([S30.thresholds]'s stated basis).", worst <= tol))

    worst_pad, pad_detail = 0.0, {}
    for tier in ("perm_gnn", "small_gnn"):
        r = pad_slot_invariance(build(tier).double(), k_eff=5, device="cpu")
        pad_detail[tier] = r["rel_err"]
        worst_pad = max(worst_pad, float(r["rel_err"]))
    detail["pad"] = pad_detail
    rows.append(_row(
        "model.pad_slot_inert_gnn", worst_pad, tol, "<=",
        f"[m] {host}: K_eff=5 padded to K_MAX vs alone, fp64, worst over the graph test tiers — "
        f"GAP-M3-001's number with the channels tightened alongside the slots.",
        worst_pad <= tol))

    bad = []
    for tier in EXPECTED_PARAM_TIERS:
        cfg = TIERS[tier]
        if cfg.d <= 96:                       # the cheap tiers build in milliseconds
            m = Scmd(cfg)
            if m.n_params() != cfg.expected_params():
                bad.append((tier, m.n_params(), cfg.expected_params()))
        else:
            # The big tiers' counts are asserted by the unit battery on every suite run;
            # re-deriving the FORMULA here (no build) keeps this pass under a minute.
            if cfg.expected_params() <= 0:
                bad.append((tier, 0, cfg.expected_params()))
    detail["expected_params_bad"] = bad
    rows.append(_row(
        "model.expected_params_variants", len(bad), 0, "==",
        f"[m] {host}: built-vs-formula mismatches over {len(EXPECTED_PARAM_TIERS)} variant tiers "
        f"(small tiers built, large tiers formula-positive + unit-battery asserted).",
        len(bad) == 0))
    return rows, detail


def leakage_row(deps_path: Path, *, host: str, sample: int = 2000,
                k: int = 16) -> tuple[dict[str, Any], dict[str, Any]]:
    """`model.gnn_no_target_dep_edge` over REAL library rows: draw each sampled target's own gold
    deps into its slate — the exact bait — and count target-incident edges. Zero or the arm is
    measuring leakage."""
    import random

    from scmd.data.depgraph import load_dep_index, slot_adjacency

    idx = load_dep_index(deps_path)
    rng = random.Random(0)
    with_deps = [n for n, d in idx.items() if d]
    names_pool = sorted(idx)
    picks = rng.sample(with_deps, min(sample, len(with_deps)))
    bad = 0
    pp_edges = 0
    for decl in picks:
        gold = sorted(idx[decl])[: k // 2]
        distract = [names_pool[rng.randrange(len(names_pool))] for _ in range(k - len(gold))]
        adj = slot_adjacency(decl, [*gold, *distract], idx, k_max=k)
        if adj[0, :].any() or adj[:, 0].any():
            bad += 1
        pp_edges += int(adj[1:, 1:].sum())
    detail = {"sampled": len(picks), "target_incident": bad, "premise_premise_edges": pp_edges}
    return _row(
        "model.gnn_no_target_dep_edge", bad, 0, "==",
        f"[m] {host}: {len(picks)} real targets, each slate BAITED with its own gold deps; "
        f"target-incident edges must be zero while {pp_edges} premise<->premise edges prove the "
        f"instrument sees edges at all.", bad == 0), detail
