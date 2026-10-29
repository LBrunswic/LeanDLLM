"""P17's pre-registered rules: Phase-0 diagnostics in, Phase-1/2 settings out.

    python tools/p17_rules.py --diag-root /data/scmd/data/grad_diag [--out decisions.json]

Every threshold is READ from `tests/fixtures/p17_prereg.json`, never restated here, so the rule the
campaign runs is the rule that was committed before the measurements existed.
`tests/unit/test_p17_prereg.py` exercises every branch on synthetic records.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
PREREG = REPO / "tests" / "fixtures" / "p17_prereg.json"

Records = Mapping[tuple[str, int], Mapping[str, Any]]


class RuleError(ValueError):
    """A rule whose inputs are missing. Refused rather than defaulted."""


def load_prereg(path: Path = PREREG) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_records(root: Path) -> dict[tuple[str, int], dict[str, Any]]:
    out: dict[tuple[str, int], dict[str, Any]] = {}
    for f in sorted(root.glob("*/step_*.json")):
        rec = json.loads(f.read_text(encoding="utf-8"))
        key = (str(rec["run"]), int(rec["step"]))
        prev = out.get(key, {})
        merged = {**prev, **rec}
        for k in ("curvature", "schemes", "noise_scale"):
            if k in prev and k in rec and isinstance(prev[k], dict):
                merged[k] = {**prev[k], **rec[k]}
        out[key] = merged
    return out


def _median(xs: Sequence[float]) -> float:
    xs = [x for x in xs if x is not None and not (isinstance(x, float) and math.isnan(x))]
    if not xs:
        raise RuleError("no finite values to take a median over")
    return float(statistics.median(xs))


def _at(records: Records, points: Sequence[Sequence[Any]], get: Callable[[Mapping[str, Any]], float],
        what: str) -> list[float]:
    vals = []
    for run, step in points:
        rec = records.get((str(run), int(step)))
        if rec is None:
            raise RuleError(f"{what}: no diagnostics for {run} @ {step}")
        vals.append(get(rec))
    return vals


def _scheme(rec: Mapping[str, Any], name: str, key: str) -> float:
    try:
        return float(rec["schemes"][name][key])
    except KeyError as e:
        raise RuleError(f"scheme {name!r} has no {key!r} in {rec.get('run')} @ {rec.get('step')}") from e


def _w(w: float) -> str:
    return f"pad:w={w:g}"


def _precond_S(rec: Mapping[str, Any], at: str) -> float:
    curv = rec.get("curvature") or {}
    kind = "autograd" if "autograd" in curv else "fd" if "fd" in curv else None
    if kind is None:
        raise RuleError(f"no curvature in {rec.get('run')} @ {rec.get('step')}")
    return float(curv[kind][f"S_over_adam_threshold_at_{at}"])


# ══ the rules ════════════════════════════════════════════════════════════════════════════════════
def pad_grid(records: Records, pre: Mapping[str, Any]) -> dict[str, Any]:
    r = pre["rules"]
    g = r["pad_grid"]
    ref = r["reference_checkpoints"]
    delta = {w: _median(_at(records, ref, lambda rec, w=w: 1.0 - _scheme(rec, _w(w), "cos_update_vs_base"),
                            f"pad_grid w={w}")) for w in g["candidates"]}
    base_content = _median(_at(records, ref, lambda rec: _scheme(rec, "base", "cos_update_vs_content"),
                               "pad_grid base"))
    w_min = min(g["candidates"])
    gain_min = _median(_at(records, ref, lambda rec: _scheme(rec, _w(w_min), "cos_update_vs_content"),
                           "pad_grid gain")) - base_content
    null = delta[w_min] < g["null_delta"] and gain_min < g["null_content_gain"]

    def largest(th: float) -> float | None:
        ok = [w for w in g["candidates"] if delta[w] >= th]
        return max(ok) if ok else None

    if null:
        w_a, w_b = float(g["fallback_weights"][0]), None
    else:
        w_a = largest(g["delta_a"])
        w_b = largest(g["delta_b"])
        if w_a is None:
            w_a = float(g["fallback_weights"][0])
        if w_b is not None and w_b == w_a:
            w_b = None
    return {"delta": delta, "content_gain_at_min": gain_min, "predicted_null": null,
            "w_a": w_a, "w_b": w_b}


def pad_norm(records: Records, pre: Mapping[str, Any], w: float) -> dict[str, Any]:
    r = pre["rules"]
    norms = _at(records, r["reference_checkpoints"],
                lambda rec: _scheme(rec, f"{_w(w)}:weighted", "grad_norm_mean_big"), "pad_norm")
    clip = float(r["pad_norm"]["clip_norm"])
    return {"weighted_preclip_norms": norms,
            "pad_norm": "weighted" if all(n < clip for n in norms) else "base"}


def eps_rule(records: Records, pre: Mapping[str, Any], scheme: str) -> dict[str, Any]:
    r = pre["rules"]
    rises = _at(records, r["reference_checkpoints"],
                lambda rec: _scheme(rec, scheme, "frac_coords_eps_dominated")
                - _scheme(rec, "base", "frac_coords_eps_dominated"), "eps")
    low = max(rises) > float(r["eps"]["max_rise"])
    return {"eps_dominated_rise": rises, "eps": float(r["eps"]["low_eps"]) if low else 1e-8}


def cart_p(records: Records, pre: Mapping[str, Any]) -> dict[str, Any]:
    r = pre["rules"]
    c = r["cart_p"]
    ref = r["reference_checkpoints"]
    base_c = _median(_at(records, ref, lambda rec: _scheme(rec, "base", "cos_update_vs_content"), "cart"))
    base_p = _median(_at(records, ref, lambda rec: _scheme(rec, "base", "cos_update_vs_pointer"), "cart"))
    gains, ok = {}, []
    for p in c["candidates"]:
        name = f"cart:p={p:g}"
        gains[p] = _median(_at(records, ref, lambda rec, n=name: _scheme(rec, n, "cos_update_vs_content"),
                               "cart")) - base_c
        drop = base_p - _median(_at(records, ref,
                                    lambda rec, n=name: _scheme(rec, n, "cos_update_vs_pointer"), "cart"))
        if drop <= c["max_pointer_drop"]:
            ok.append(p)
    if not ok:
        raise RuleError("every CART p drops pointer alignment beyond max_pointer_drop")
    best = max(ok, key=lambda p: (gains[p], p))
    return {"gain": gains, "eligible": ok, "cart_p": best}


def peak_lr(records: Records, pre: Mapping[str, Any]) -> dict[str, Any]:
    r = pre["rules"]
    lr = r["peak_lr"]
    S = _median(_at(records, r["peak_checkpoints"], lambda rec: _precond_S(rec, "peak"), "peak_lr S"))
    B = _median(_at(records, r["reference_checkpoints"],
                    lambda rec: float(rec["noise_scale"]["base"]["__all__"]["B_simple"]), "peak_lr B"))
    A = _median(_at(records, r["peak_checkpoints"],
                    lambda rec: float(rec["line_probe"]["alpha_star_over_lr"]), "peak_lr A"))
    base = float(lr["base_peak"])
    if S >= lr["edge"]:
        regime, peak = "at_edge", base
    elif S <= lr["headroom"] and B >= lr["batch_multiple"] * 64:
        a_mult = math.sqrt(A) if math.isfinite(A) and A > 1 else 1.0
        peak = base * min(a_mult, math.sqrt(B / 64.0), float(lr["max_multiplier"]))
        regime = "headroom"
    else:
        regime, peak = "neither", base
    return {"S": S, "B_simple": B, "alpha_star_over_lr": A, "regime": regime, "peak_lr": peak}


def phase2_admission(records: Records, pre: Mapping[str, Any]) -> dict[str, Any]:
    r = pre["rules"]
    adm = r["phase2_admission"]
    ref = r["reference_checkpoints"]
    out: dict[str, Any] = {}

    m = adm["muon_hybrid"]
    gsnr_hit = False
    for run, step in ref:
        g = records[(run, step)]["gsnr"]
        for grp in ("ptr", "dec_mat"):
            others = [v["median"] for k, v in g.items() if k != grp]
            if grp in g and others and g[grp]["median"] <= m["gsnr_ratio"] * statistics.median(others):
                gsnr_hit = True
    early = _scheme(records[("s17-pilot40m-scmd", 21104)], "class:pointer", "grad_norm_share_vs_base")
    late = _scheme(records[("s17-pilot40m-scmd", 263800)], "class:pointer", "grad_norm_share_vs_base")
    collapse = late < m["pointer_share_collapse"] * early
    out["muon_hybrid"] = {"admitted": gsnr_hit or collapse, "gsnr_hit": gsnr_hit,
                          "pointer_share": [early, late]}

    S = peak_lr(records, pre)["S"]
    out["wsd_cooldown_beta2"] = {"admitted": S >= adm["wsd_cooldown_beta2"]["edge"], "S": S}

    s = adm["sam"]
    g_mid = float(records[("s37-v2-control", 26380)]["sam_gap"]["train"]["gap_rho=0.05"])
    g_late = float(records[("s37-v2-control", 216316)]["sam_gap"]["train"]["gap_rho=0.05"])
    S_mid = _precond_S(records[("s37-v2-control", 131900)], "step")
    out["sam"] = {"admitted": g_late > s["growth"] * g_mid or S_mid >= s["edge"],
                  "gap": [g_mid, g_late], "S_mid": S_mid}

    b = adm["batch_x4_malladi"]
    Bs = _at(records, ref, lambda rec: float(rec["noise_scale"]["base"]["__all__"]["B_simple"]), "batch")
    out["batch_x4_malladi"] = {"admitted": all(x >= b["multiple"] * 64 for x in Bs), "B_simple": Bs}
    out["order"] = [k for k in adm["priority"] if out[k]["admitted"]]
    return out


def spread_from_branches(readout: Mapping[str, Any], pre: Mapping[str, Any]) -> dict[str, Any]:
    """Phase 0b's spread rule (amendment 2) over `lr_branches_read.reduce` output.

    UNCHANGED as a decision: this rule was pre-registered, it fired, and re-cutting a fired rule
    after seeing what it produced is the move WR-20 refuses. What is added is `classified_at_t` —
    the SDE-time each verdict was actually read at. Phase 0c found that beta_S depends on t = m*n
    rather than on m, so "m is not classical" is a statement about the t that m reached in this
    design, not a property of that multiplier, and the readout should not let the two be confused.
    """
    rule = next(a for a in pre["amendments"] if "phase0b" in a)["phase0b"]["rule_spread"]
    classical: dict[float, bool] = {}
    at_t: dict[float, float | None] = {}
    ns = readout.get("ns") or []
    for m in readout["mults"]:
        betas = readout["beta_S"].get(f"{m:g}") or []
        last = betas[-1] if betas else None
        if last is None:
            raise RuleError(f"no beta_S for multiplier {m}")
        classical[float(m)] = last <= rule["classical_beta"]
        # the last segment spans ns[-2]..ns[-1]; its SDE-time is m * their geometric mean
        at_t[float(m)] = m * math.sqrt(ns[-2] * ns[-1]) if len(ns) >= 2 else None
    out = {"classical": classical, "classified_at_t": at_t}
    if classical.get(1.0, False):
        return {**out, "train_spread_arms": False, "spread_ratio": None, "spread_block": None}
    below = [m for m, ok in classical.items() if ok and m < 1.0]
    ratio = max(below) if below else float(rule["fallback_ratio"])
    return {**out, "train_spread_arms": True, "spread_ratio": ratio,
            "spread_block": int(rule["block_steps"])}


def sde_valid_from_branches(readout: Mapping[str, Any], pre: Mapping[str, Any]) -> dict[str, Any]:
    """Phase 0c's rule (amendment 4): where does the continuous description stop holding?

    Phase 0b's data says m and n act only through SDE-time t = m*n — S/m and drift^2 each collapse
    onto a function of t alone. That is a property of a discretisation fine enough to track some
    continuous process, and it must fail at large enough m, where the step stops resolving the
    curvature it is stepping over (`cohen2022adaptive`, `andreyev2024eoss`). This rule reads where.

    `m_star` is the largest multiplier whose whole prefix still collapses: the boundary estimate.
    It is NOT a recommended learning rate — it is the edge of the regime in which any SDE-derived
    reasoning about the learning rate is licensed at all.
    """
    rule = next(a for a in reversed(pre["amendments"]) if "phase0c_revised" in a) \
        ["phase0c_revised"]["rule_sde"]
    for key in ("max_collapse_ratio", "max_identity_residual", "min_replicas", "min_m_range"):
        if key not in rule:
            raise RuleError(f"rule_sde has no {key!r} — refused rather than defaulted")

    groups = readout.get("collapse") or {}
    if not groups:
        raise RuleError("readout has no collapse table — reduce() predates Phase 0c")
    resid = readout.get("sde_residual_rms")
    if resid is None:
        raise RuleError("readout has no sde_residual_rms")

    diverged = sorted({float(k.split("|")[0]) for k in (readout.get("diverged") or {})})
    cells = readout.get("cells") or {}

    def probative(entry: Mapping[str, Any]) -> bool:
        """A group only bounds anything if its multipliers are far enough apart AND every cell in
        it kept enough replicas — at the boundary, S over the survivors of a partly-diverged cell
        is conditioned on survival and biased low exactly where the break is being read."""
        if entry["m_range"] < rule["min_m_range"]:
            return False
        return all(cells.get(f"{c['m']:g}|{c['n']}", {}).get("replicas_S", 0)
                   >= rule["min_replicas"] for c in entry["cells"])

    per_m: dict[float, bool] = {}
    for m in readout["mults"]:
        touching = [g for g in groups.values()
                    if probative(g) and any(c["m"] == m for c in g["cells"])]
        # no probative group reaching this m is UNKNOWN, not OK — and a diverged m is not valid
        per_m[float(m)] = bool(touching) and float(m) not in diverged and all(
            g["S_over_m_spread"] is not None and g["S_over_m_spread"] <= rule["max_collapse_ratio"]
            for g in touching)

    m_star = None
    for m in sorted(per_m):
        if not per_m[m]:
            break
        m_star = m
    return {"sde_ok": per_m, "m_star": m_star, "diverged_mults": diverged,
            "collapse_max_spread": readout.get("collapse_max_spread"),
            "identity_residual_rms": resid,
            "identity_ok": resid <= rule["max_identity_residual"],
            "groups_used": sorted(k for k, g in groups.items() if probative(g))}


def sde_valid_v2_from_branches(readout: Mapping[str, Any], pre: Mapping[str, Any]) -> dict[str, Any]:
    """Phase 0d's rule (amendment 6): the same question as `sde_valid_from_branches`, but able to
    say WHICH multiplier broke a group.

    v1 fails every member of a group that exceeds the threshold, because a group statistic cannot
    name a culprit. On Phase 0c's data that returned `m_star = 0.3` while m=1/3/10 agreed with each
    other to 1.094x and failed only by sharing the t=3000 group with m=30. v1 is left exactly as it
    fired; this adds leave-one-out attribution beside it.

    A group over threshold is retried with each member removed in turn. EXACTLY ONE removal bringing
    it inside means that member is the outlier and the others are spared. Zero or several such
    removals means the group cannot attribute blame, and it is reported UNINFORMATIVE rather than
    failing everyone in it — the failure mode v1 had, one level up.
    """
    rule = next(a for a in reversed(pre["amendments"]) if "phase0d" in a)["phase0d"]["rule_sde_v2"]
    for key in ("max_collapse_ratio", "max_identity_residual", "min_replicas", "min_m_range",
                "min_group_for_loo"):
        if key not in rule:
            raise RuleError(f"rule_sde_v2 has no {key!r} — refused rather than defaulted")
    groups = readout.get("collapse") or {}
    if not groups:
        raise RuleError("readout has no collapse table — reduce() predates Phase 0c")
    resid = readout.get("sde_residual_rms")
    if resid is None:
        raise RuleError("readout has no sde_residual_rms")
    cells = readout.get("cells") or {}
    cap = float(rule["max_collapse_ratio"])

    def spread(entries: Sequence[Mapping[str, Any]]) -> float | None:
        vals = [e["S_over_m"] for e in entries if e.get("S_over_m")]
        return (max(vals) / min(vals)) if len(vals) >= 2 and min(vals) > 0 else None

    def probative(entry: Mapping[str, Any]) -> bool:
        if entry["m_range"] < rule["min_m_range"]:
            return False
        return all(cells.get(f"{c['m']:g}|{c['n']}", {}).get("replicas_S", 0)
                   >= rule["min_replicas"] for c in entry["cells"])

    outliers: dict[str, float] = {}
    uninformative: list[str] = []
    verdicts: dict[str, dict[str, Any]] = {}
    for key, g in groups.items():
        if not probative(g):
            continue
        sp = g.get("S_over_m_spread")
        if sp is not None and sp <= cap:
            verdicts[key] = {"ok": True, "spread": sp, "outlier": None}
            continue
        members = g["cells"]
        if len(members) < rule["min_group_for_loo"]:
            # too small to attribute: keep v1's pass/fail-as-a-pair semantics
            verdicts[key] = {"ok": False, "spread": sp, "outlier": None, "too_small": True}
            continue
        fixed = [c["m"] for c in members
                 if (s := spread([e for e in members if e["m"] != c["m"]])) is not None and s <= cap]
        if len(fixed) == 1:
            outliers[key] = fixed[0]
            verdicts[key] = {"ok": True, "spread": sp, "outlier": fixed[0]}
        else:
            uninformative.append(key)
            verdicts[key] = {"ok": None, "spread": sp, "outlier": None,
                             "reason": f"{len(fixed)} single removals bring it inside; cannot attribute"}

    diverged = sorted({float(k.split("|")[0]) for k in (readout.get("diverged") or {})})
    per_m: dict[float, bool] = {}
    for m in readout["mults"]:
        m = float(m)
        touching = [(k, g) for k, g in groups.items()
                    if probative(g) and any(c["m"] == m for c in g["cells"]) and k in verdicts]
        if not touching or m in diverged:
            per_m[m] = False           # unknown is not ok, and a diverged multiplier is not valid
            continue
        per_m[m] = all(verdicts[k]["ok"] is True and outliers.get(k) != m for k, _ in touching)

    m_star = None
    for m in sorted(per_m):
        if not per_m[m]:
            break
        m_star = m
    return {"sde_ok": per_m, "m_star": m_star, "outliers": outliers,
            "uninformative_groups": sorted(uninformative), "group_verdicts": verdicts,
            "diverged_mults": diverged, "identity_residual_rms": resid,
            "identity_ok": resid <= rule["max_identity_residual"]}


def decide(records: Records, pre: Mapping[str, Any]) -> dict[str, Any]:
    grid = pad_grid(records, pre)
    norm = pad_norm(records, pre, grid["w_a"])
    # The scheme name carries the denominator as a suffix for every norm but `base`
    # (`scmd.eval.graddiag.default_schemes`: `:weighted`, `:content`).
    scheme = _w(grid["w_a"]) + ("" if norm["pad_norm"] == "base" else ":" + str(norm["pad_norm"]))
    return {"pad_grid": grid, "pad_norm": norm, "eps": eps_rule(records, pre, scheme),
            "cart": cart_p(records, pre), "peak_lr": peak_lr(records, pre),
            "phase2": phase2_admission(records, pre)}


def sanity(records: Records, pre: Mapping[str, Any]) -> dict[str, Any]:
    s = pre["phase0"]["sanity"]
    lo, hi = s["tail_mass_frac_band"]
    tails = {f"{run}@{step}": rec["class_split"]["tail"]["mass_frac"]
             for (run, step), rec in records.items() if "class_split" in rec}
    fd = records.get(("s17-pilot40m-scmd", 21104), {}).get("curvature", {})
    fd_rel = None
    if "autograd" in fd and "fd" in fd:
        a = fd["autograd"]["raw"]["lambda_max"]
        f = fd["fd"]["raw"]["lambda_max"]
        fd_rel = abs(f - a) / abs(a) if a else None
    return {"tail_mass_frac": tails,
            "tail_mass_in_band": all(lo <= v <= hi for v in tails.values()) if tails else None,
            "fd_vs_autograd_rel": fd_rel,
            "fd_ok": None if fd_rel is None else fd_rel <= s["fd_vs_autograd_rel_max"]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--diag-root", required=True)
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    pre = load_prereg()
    recs = load_records(Path(args.diag_root))
    out = {"sanity": sanity(recs, pre), "decisions": decide(recs, pre),
           "records": sorted(f"{r}@{s}" for r, s in recs)}
    text = json.dumps(out, indent=1, default=float)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
