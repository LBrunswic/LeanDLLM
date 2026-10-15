"""Turn `lean_pass_profile.py` rows into per-stratum figures and a corpus projection with intervals.

NOT A GATED MEASUREMENT. Every projection is a stratified estimator — per-file means within the
size strata `lean_pass_profile.STRATA`, weighted by each stratum's population — and every interval
is a bootstrap over files WITHIN strata, so a figure's width says how much the draw can move it.

TWO PROJECTIONS, AND WHY THE PER-TARGET BASELINE IS THE GENEROUS ONE
────────────────────────────────────────────────────────────────────
1. Per-target passes (verification, canonicalisation, goldhyp, eval over corpus_v5 targets): chain
   per file against one header per target. A header's CPU is reconstructed from the chain's own
   per-step CPU as `c + k * cumulative_chain_cpu(cut)`, with `(c, k)` fitted on `pt_probe`'s direct
   fresh-process headers — and the fit's residual is printed, because that reconstruction is the
   step a reader should doubt first. The baseline is a FRESH process per header, which is cheaper
   than what `EnvCache` does today (a later header in a long session re-imports: 9.07 s against
   2.96 s median, and retains ~8.75 GB). So the ratio printed is a LOWER bound on the gain over
   the shipped path.
2. Extraction + deps: today two whole-file `run_file(allTactics, infotree="full")` per file
   (`extract_one`, `deps_one`); fused, one. Post-processing is measured, not assumed away.

Target populations come from `perfile.json` — `.ilean`-derived `theorem`/`lemma` start offsets per
Sol file (arm e) and the `solution` declaration alone (arms a-d).
"""

from __future__ import annotations

import argparse
import json
import random
import statistics as st
from collections import defaultdict
from pathlib import Path

import numpy as np


def load(path: str) -> list[dict]:
    return [json.loads(l) for l in open(path)] if Path(path).exists() else []


def strat_total(per_file: dict[str, dict[str, float]], meta: dict[str, tuple[str, int]], key: str,
                n_boot: int = 2000, seed: int = 0) -> tuple[float, float, float, dict[str, int]]:
    """Stratified total of `key` over the population, with a 90% bootstrap interval."""
    by = defaultdict(list)
    pop = {}
    for f, v in per_file.items():
        if v.get(key) is None:
            continue
        s, n = meta[f]
        by[s].append(v[key])
        pop[s] = n

    def total(samples: dict[str, list[float]]) -> float:
        return sum(pop[s] * st.mean(xs) for s, xs in samples.items() if xs)

    point = total(by)
    rng = random.Random(seed)
    boots = sorted(total({s: [rng.choice(xs) for _ in xs] for s, xs in by.items()}) for _ in range(n_boot))
    return point, boots[int(0.05 * n_boot)], boots[int(0.95 * n_boot)], {s: len(xs) for s, xs in by.items()}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--chain", required=True, help="rows with chain_plain + pt_probe")
    ap.add_argument("--extract", default="", help="rows with file_full / file_plain / chain_full")
    ap.add_argument("--skel", default="", help="skel_pair rows from a stratified draw (comma-separated files)")
    ap.add_argument("--skel-heavy", default="", help="skel_pair rows whose strata cover the >=40 KB tail")
    ap.add_argument("--perfile", default="/data/scmd/tmp_leancost/perfile.json")
    ap.add_argument("--options-shift", type=int, default=-1,
                    help="chars elaboration_path appends to the last import line (-1: derive from the host config)")
    a = ap.parse_args()

    rows = load(a.chain)
    perfile = json.load(open(a.perfile))
    arm_e = perfile["v5_P2M_all_thms (arm e)"]
    arm_ad = perfile["v5_solution_only (arms a-d)"]
    shift = a.options_shift
    if shift < 0:
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from scmd.common.paths import load_host_config
        src = next(s for s in load_host_config("node1-v5").lean.sources if s.name == "flt_p2m")
        shift = len("".join(f" set_option {o}" for o in src.lean_options))

    meta = {r["file"]: (r["stratum"], r["stratum_population"]) for r in rows}
    chains = {r["file"]: r for r in rows if r["mode"] == "chain_plain" and r.get("ok")}
    probes = {r["file"]: r for r in rows if r["mode"] == "pt_probe" and r.get("ok")}

    def cum_at(ch: dict, cut: int) -> float:
        ends = [s["end"] for s in ch["steps"]]
        cum = np.cumsum([s["cpu_s"] or 0.0 for s in ch["steps"]])
        return float(np.interp(cut, ends, cum))

    # (c, k) from direct fresh-process headers against the chain's cumulative CPU at the same cut.
    pts = [(cum_at(chains[f], p["cut"]), p["cpu_s"]) for f, pr in probes.items() if f in chains
           for p in pr["probes"] if p.get("cpu_s") is not None]
    x, y = np.array([p[0] for p in pts]), np.array([p[1] for p in pts])
    c, k = np.linalg.lstsq(np.vstack([np.ones_like(x), x]).T, y, rcond=None)[0]
    res = y - (c + k * x)
    print(f"# per-target header CPU (fresh process) = {c:.2f} s + {k:.3f} x cumulative chain CPU   "
          f"[n={len(pts)} probes, residual sd {res.std():.2f} s, R2 {1 - res.var() / y.var():.3f}]")

    per_file: dict[str, dict[str, float]] = {}
    for f, ch in chains.items():
        e = arm_e.get(f)
        ad = arm_ad.get(f)
        per_file[f] = {
            "chain_cpu": ch["cpu_s"],
            "chain_peak_anon": ch["peak_anon_gb"],
            "arm_e_targets": len(e[1]) if e else 0,
            "arm_e_per_target_cpu": sum(c + k * cum_at(ch, s + shift) for s in e[1]) if e else 0.0,
            "arm_e_chain_cpu": ch["cpu_s"] if e else 0.0,
            "arm_ad_per_target_cpu": sum(c + k * cum_at(ch, s + shift) for s in ad[1]) if ad else 0.0,
        }
    print("\n# per stratum (per-file means over the draw)")
    by = defaultdict(list)
    for f, v in per_file.items():
        by[meta[f]].append(v)
    print(f"{'stratum':>16} {'pop':>6} {'n':>3} {'chain CPU s':>11} {'arm-e tgts':>10} {'arm-e per-tgt CPU s':>19} {'ratio':>6} {'chain peak anon GB':>18}")
    for (s, n), vs in sorted(by.items(), key=lambda t: int(t[0][0].split("-")[0])):
        ch = st.mean(v["chain_cpu"] for v in vs)
        pt = st.mean(v["arm_e_per_target_cpu"] for v in vs)
        print(f"{s:>16} {n:>6} {len(vs):>3} {ch:>11.1f} {st.mean(v['arm_e_targets'] for v in vs):>10.1f} "
              f"{pt:>19.1f} {pt / ch if ch else float('nan'):>6.1f} {max(v['chain_peak_anon'] for v in vs):>18.2f}")

    print("\n# corpus projection over P2M/Sol (CPU-hours, stratified, 90% bootstrap interval)")
    for label, key in (("chain per file (all Sol files)", "chain_cpu"),
                       ("arm e: per-target headers, fresh process", "arm_e_per_target_cpu"),
                       ("arm e: chain per file", "arm_e_chain_cpu"),
                       ("arms a-d: per-target header for `solution`", "arm_ad_per_target_cpu")):
        p, lo, hi, n = strat_total(per_file, meta, key)
        print(f"  {label:48s} {p / 3600:9.1f}  [{lo / 3600:.1f}, {hi / 3600:.1f}]   n={sum(n.values())}")
    pe = strat_total(per_file, meta, "arm_e_per_target_cpu")
    ce = strat_total(per_file, meta, "arm_e_chain_cpu")
    print(f"  arm e gain, per-target (fresh) / chain: {pe[0] / ce[0]:.1f}x "
          f"(interval ends paired naively: {pe[1] / ce[2]:.1f}x - {pe[2] / ce[1]:.1f}x)")

    ex = load(a.extract) if a.extract else []
    if ex:
        print("\n# extraction + deps profile (per file)")
        g = defaultdict(dict)
        for r in ex:
            g[r["file"]][r["mode"]] = r
            meta.setdefault(r["file"], (r["stratum"], r["stratum_population"]))
        pf2: dict[str, dict[str, float]] = {}
        print(f"{'bytes':>7} {'full CPU':>8} {'plain CPU':>9} {'post ext':>8} {'post deps':>9} {'full anon':>9} "
              f"{'chainfull CPU':>13} {'chainfull anon':>14} {'atoms f/c':>11} {'tactics f/c':>11}")
        for f, m in sorted(g.items(), key=lambda t: next(iter(t[1].values()))["bytes"]):
            ff, fp, cf = m.get("file_full", {}), m.get("file_plain", {}), m.get("chain_full", {})
            b = next(iter(m.values()))["bytes"]
            print(f"{b:>7} {str(ff.get('cpu_s')):>8} {str(fp.get('cpu_s')):>9} {str(ff.get('post_extract_s')):>8} "
                  f"{str(ff.get('post_deps_s')):>9} {str(ff.get('peak_anon_gb')):>9} {str(cf.get('cpu_s')):>13} "
                  f"{str(cf.get('peak_anon_gb')):>14} {str(ff.get('n_atoms'))+'/'+str(cf.get('n_atoms')):>11} "
                  f"{str(ff.get('n_tactics'))+'/'+str(cf.get('n_tactics')):>11}"
                  + ("  KILLED" if ff.get("killed_over_budget") or cf.get("killed_over_budget") else ""))
            if ff.get("ok") and ff.get("cpu_s") is not None:
                post = (ff.get("post_extract_s") or 0) + (ff.get("post_deps_s") or 0)
                pf2[f] = {"today": 2 * ff["cpu_s"] + post, "fused": ff["cpu_s"] + post,
                          "plain": fp.get("cpu_s"), "chain_full": cf.get("cpu_s") if cf.get("ok") else None}
        print("\n# extraction + deps projection over P2M/Sol (CPU-hours, stratified, 90% bootstrap)")
        for label, key in (("today: extract_one + deps_one (2 elaborations)", "today"),
                           ("fused: one elaboration, both post-processings", "fused"),
                           ("elaboration alone, no infotree / tactics", "plain"),
                           ("chain_full (per-declaration extraction)", "chain_full")):
            p, lo, hi, n = strat_total(pf2, meta, key)
            print(f"  {label:50s} {p / 3600:9.1f}  [{lo / 3600:.1f}, {hi / 3600:.1f}]   n={sum(n.values())}")
    for path, label in ((a.skel, "all P2M/Sol, stratified draw"), (a.skel_heavy, "the >=40 KB tail, decile draw")):
        if not path:
            continue
        sk = [r for p_ in path.split(",") for r in load(p_) if r.get("mode") == "skel_pair"]
        n_diff = sum(1 for r in sk if r.get("extract_equal") is False or r.get("deps_equal") is False)
        n_eq = sum(1 for r in sk if r.get("extract_equal") and r.get("deps_equal"))
        cens = [r for r in sk if (r.get("stock") or {}).get("outcome") == "timeout"]
        print(f"\n# skeleton REPL — {label}: {len(sk)} files, {n_eq} records identical, {n_diff} differing, "
              f"{len(cens)} stock timeouts (stock CPU there is a LOWER bound)")
        m3 = {r["file"]: (r["stratum"], r["stratum_population"]) for r in sk}
        pf3 = {r["file"]: {"stock": (r.get("stock") or {}).get("cpu_s"), "skeleton": (r.get("skeleton") or {}).get("cpu_s")}
               for r in sk if (r.get("skeleton") or {}).get("ok")}
        for key in ("stock", "skeleton"):
            p_, lo, hi, n = strat_total(pf3, m3, key)
            print(f"  fused extraction on the {key:8s} REPL {p_ / 3600:9.1f} CPU-h  [{lo / 3600:.1f}, {hi / 3600:.1f}]   n={sum(n.values())}")
        st_ = strat_total(pf3, m3, "stock")[0]; sk_ = strat_total(pf3, m3, "skeleton")[0]
        print(f"  ratio {st_ / sk_:.1f}x (a lower bound where stock timed out); peak anon stock max "
              f"{max((r.get('stock') or {}).get('peak_anon_gb') or 0 for r in sk):.2f} GB, skeleton max "
              f"{max((r.get('skeleton') or {}).get('peak_anon_gb') or 0 for r in sk):.2f} GB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
