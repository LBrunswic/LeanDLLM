"""X-094 WP-X2 (second half): verdicts -> per-target [n, c], pass@k with CIs, paired reads against SCMD,
strata, complementarity and R-5's diagnostics. NOT A GATED MEASUREMENT (doc §0.5, D5): every number here is
a pre-registered READ (doc §7 R-1…R-5), descriptive.

    python tools/x094/score.py --job /data/scmd/data/x094/jobs/<arm>/<pop>/<cond> \\
        --verdicts <job>.verdicts.jsonl [--verdicts …] [--label <arm>] \\
        [--ref none.s1=/data/scmd/data/s43f_v1/score/per_target.jsonl:none.seed1.e100 …] \\
        [--ks 1,8,32] [--out <dir>]

THE JOIN AND THE ESTIMATOR ARE THE PROJECT'S: `v5e_verify.read_verdicts` (base-aware), `v5e_score.join`
(an undecodable draw — here an extraction failure — is `decode_error`; a decodable draw with no verdict is
UNVERIFIED; both failures), `passk.pass_at_k` (Codex; RAISES at n <= k, so a k the arm's n cannot carry is
reported `n/a`, never estimated). The per-target file is `[S43f]`'s shape: one line per target,
`{"target": key, "<label>": [n, c]}` (`/data/scmd/data/s43f_v1/score/per_target.jsonl`).

INTERVALS: the target bootstrap of `scmd.eval.contract` (`v5e_score.bootstrap_means`, 10,000 resamples,
`default_rng(20261004)`, percentile), and on the module-drawn slices init / std / ns_euler the
module-cluster bootstrap (`contract.cluster_gain`). PAIRED reads (R-2) are per target arm − reference at
the same k, on the targets both carry, through `contract.paired` (the same resample stream for every
pair); complementarity (R-3) is solved-ever on the same targets.

STRATA (R-4): WP-S1's M1 cells (gold-length bucket x D0/NEAR1 twin status, `contract.cells`) from the
prompt records' `strata` (copied from the campaign strata file by the exporter), the v5e floor
complement, and the dated stratum when `--dates` names `date_targets.py`'s output.

R-5 DIAGNOSTICS, report-only: extraction rate and reasons, truncation rate, mean generated tokens, the
toolchain-drift share of failures (a failure whose verdict reason says `unknown identifier` / `unknown
constant`), the closed-but-`refused_citation` share (BASE/ANON), the verbatim-gold rate (accepted draws
whose whitespace-free text equals the gold proof's), and the ANON back-translation counts.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import importlib.util as _ilu  # noqa: E402

C = sys.modules.get("x094_contract")
if C is None:
    _spec = _ilu.spec_from_file_location("x094_contract", REPO / "tools" / "x094" / "contract.py")
    C = _ilu.module_from_spec(_spec)
    sys.modules["x094_contract"] = C
    _spec.loader.exec_module(C)

FORMAT = "x094-score/1"
KS = (1, 8, 32)
RESAMPLES, BOOT_SEED, CI = 10000, 20261004, 0.95
CLUSTER_POPS = ("v6b_init", "v6b_std", "v6b_ns_euler")
DRIFT = re.compile(r"[Uu]nknown (identifier|constant)")
ACCEPTED = "accepted"
REFUSED_CITATION = "refused_citation"


class ScoreError(ValueError):
    pass


# ══ the join ══════════════════════════════════════════════════════════════════════════════════════
def per_target_verdicts(draws: Sequence[Mapping[str, Any]], verdicts: Any) -> tuple[dict[str, list[str]], Counter]:
    """`v5e_score.join`: target -> [verdict per draw, in draw order], and the verdict counts."""
    from scmd.eval.v5e_score import join
    return join(draws, verdicts)


def nc_of(per: Mapping[str, Sequence[str]]) -> dict[str, list[int]]:
    """target -> [n, c] ([S43f]'s per-target shape): n draws, c accepted."""
    return {t: [len(v), sum(1 for x in v if x == ACCEPTED)] for t, v in per.items()}


def per_target_lines(nc: Mapping[str, Sequence[int]], label: str, keys: Sequence[str],
                     extra: Mapping[str, Mapping[str, Any]] | None = None) -> list[dict[str, Any]]:
    """One `{"target", label: [n, c]}` line per key, in `keys` order; a key with no draw is [0, 0]."""
    out = []
    for k in keys:
        row = {"target": k, label: [int(x) for x in nc.get(k, (0, 0))]}
        if extra and k in extra:
            row.update(extra[k])
        out.append(row)
    return out


# ══ pass@k and intervals ═════════════════════════════════════════════════════════════════════════
def pass_values(nc: Mapping[str, Sequence[int]], keys: Sequence[str], k: int) -> dict[str, float | None]:
    """target -> pass@k (Codex), None where n <= k (or the target has no draws)."""
    from scmd.eval.passk import pass_at_k
    out: dict[str, float | None] = {}
    for t in keys:
        n, c = (int(x) for x in nc.get(t, (0, 0)))
        out[t] = pass_at_k(n, c, k) if n > k else None
    return out


def pass_row(nc: Mapping[str, Sequence[int]], keys: Sequence[str], k: int, *,
             module_of: Mapping[str, str] | None = None, resamples: int = RESAMPLES,
             seed: int = BOOT_SEED, ci: float = CI) -> dict[str, Any] | str:
    """pass@k over `keys` with the target-bootstrap interval, and the module-cluster one when
    `module_of` is given. `n/a` (disclosed) when ANY target cannot carry k: U-5's rule is the reader's."""
    from scmd.eval.contract import cluster_gain
    from scmd.eval.v5e_score import bootstrap_means, ci_of

    if not keys:
        return "n/a: no targets"
    pv = pass_values(nc, keys, k)
    short = [t for t in keys if pv[t] is None]
    if short:
        return f"n/a: {len(short)} of {len(keys)} targets have n <= {k} (n >= k+1 is the estimator's rule)"
    v = [float(pv[t]) for t in keys]
    st = bootstrap_means(v, resamples=resamples, seed=seed)
    lo, hi = ci_of(st, ci)
    row: dict[str, Any] = {"k": k, "n_targets": len(keys), "pass": round(sum(v) / len(v), 6),
                           "ci95": [round(lo, 6), round(hi, 6)],
                           "ever_solved": sum(1 for t in keys if int(nc[t][1]) > 0)}
    if module_of is not None:
        cg = cluster_gain({t: pv[t] for t in keys}, module_of, keys, resamples=resamples, seed=seed, ci=ci)
        row["cluster"] = {"n_clusters": cg.get("n_clusters"), "ci95": cg.get("ci95")}
    return row


def solved_any_row(nc: Mapping[str, Sequence[int]], keys: Sequence[str], *,
                   module_of: Mapping[str, str] | None = None, resamples: int = RESAMPLES,
                   seed: int = BOOT_SEED, ci: float = CI) -> dict[str, Any] | str:
    """The share of targets with c > 0 ("ever solved", any n), with the target (and module-cluster)
    bootstrap. The ONLY read for a deterministic arm (floor, hammer: n = 1), doc §4.6 B2: "budget = wall
    time", never pass@k; beside pass@k for every other arm."""
    from scmd.eval.contract import cluster_gain
    from scmd.eval.v5e_score import bootstrap_means, ci_of

    if not keys:
        return "n/a: no targets"
    v = [1.0 if int(nc.get(t, (0, 0))[1]) > 0 else 0.0 for t in keys]
    st = bootstrap_means(v, resamples=resamples, seed=seed)
    lo, hi = ci_of(st, ci)
    row: dict[str, Any] = {"n_targets": len(keys), "solved_any": round(sum(v) / len(v), 6),
                           "ci95": [round(lo, 6), round(hi, 6)],
                           "draws_per_target": dict(sorted(Counter(int(nc.get(t, (0, 0))[0]) for t in keys).items()))}
    if module_of is not None:
        cg = cluster_gain(dict(zip(keys, v)), module_of, keys, resamples=resamples, seed=seed, ci=ci)
        row["cluster"] = {"n_clusters": cg.get("n_clusters"), "ci95": cg.get("ci95")}
    return row


def paired_row(arm: Mapping[str, Sequence[int]], ref: Mapping[str, Sequence[int]], keys: Sequence[str],
               k: int, *, module_of: Mapping[str, str] | None = None, resamples: int = RESAMPLES,
               seed: int = BOOT_SEED, ci: float = CI) -> dict[str, Any] | str:
    """R-2: arm − reference pass@k per target on the targets BOTH carry at k (n > k each side)."""
    from scmd.eval.contract import cluster_gain, paired

    a = pass_values(arm, keys, k)
    r = pass_values(ref, keys, k)
    both = [t for t in keys if a.get(t) is not None and r.get(t) is not None]
    res = paired(a, r, both, resamples=resamples, seed=seed, ci=ci)
    if isinstance(res, dict):
        res["k"] = k
        res["n_keys"] = len(keys)
        res["n_dropped_n_le_k"] = len(keys) - len(both)
        if module_of is not None:
            g = {t: float(a[t]) - float(r[t]) for t in both}
            cg = cluster_gain(g, module_of, both, resamples=resamples, seed=seed, ci=ci)
            res["cluster"] = {"n_clusters": cg.get("n_clusters"), "ci95": cg.get("ci95"), "p": cg.get("p")}
    return res


def complementarity(arm: Mapping[str, Sequence[int]], ref: Mapping[str, Sequence[int]],
                    keys: Sequence[str]) -> dict[str, Any]:
    """R-3: solved-ever (c > 0) by the arm only, by the reference only, by both, and the union."""
    ks = [t for t in keys if t in arm and t in ref]
    sa = {t for t in ks if int(arm[t][1]) > 0}
    sr = {t for t in ks if int(ref[t][1]) > 0}
    return {"n_targets": len(ks), "arm_only": len(sa - sr), "ref_only": len(sr - sa), "both": len(sa & sr),
            "union": len(sa | sr), "union_frac": round(len(sa | sr) / len(ks), 6) if ks else None,
            "arm_only_targets": sorted(sa - sr)[:50]}


def strata_rows(nc: Mapping[str, Sequence[int]], strata: Mapping[str, Mapping[str, Any]],
                keys: Sequence[str], k: int, **kw: Any) -> dict[str, Any]:
    """R-4: pass@k per M1 cell (gold length x D0/NEAR1, `contract.cells`) over `keys`. Targets the
    strata do not cover are COUNTED (`n_without_strata`), never silently scored as some cell."""
    from scmd.eval.contract import cells
    have = [t for t in keys if (strata.get(t) or {}).get("gold_len") is not None]
    tg = {t: {"gold_len": int(strata[t]["gold_len"]),
              "twin": {"D0": bool(strata[t].get("D0")), "NEAR1": bool(strata[t].get("NEAR1"))}} for t in have}
    out: dict[str, Any] = {"n_without_strata": len(keys) - len(have)}
    for cell, ts in cells({"targets": tg}, have).items():
        out[cell] = pass_row(nc, ts, k, **kw) if ts else "n/a: empty cell"
    return out


def dated_rows(nc: Mapping[str, Sequence[int]], dates: Mapping[str, str | None], keys: Sequence[str],
               k: int, cutoff: str, **kw: Any) -> dict[str, Any]:
    """R-4's dated stratum against one training cutoff (`YYYY-MM-DD`): before, after, undated."""
    pre = [t for t in keys if dates.get(t) and dates[t] != "core" and dates[t] <= cutoff]
    post = [t for t in keys if dates.get(t) and dates[t] != "core" and dates[t] > cutoff]
    und = [t for t in keys if not dates.get(t) or dates[t] == "core"]
    return {"cutoff": cutoff, "before": pass_row(nc, pre, k, **kw) if pre else "n/a: empty",
            "after": pass_row(nc, post, k, **kw) if post else "n/a: empty", "n_undated_or_core": len(und)}


# ══ R-5 diagnostics ═══════════════════════════════════════════════════════════════════════════════
def _nows(s: str) -> str:
    return re.sub(r"\s+", "", s or "")


def diagnostics(draws: Sequence[Mapping[str, Any]], extracts: Sequence[Mapping[str, Any]],
                per: Mapping[str, Sequence[str]], reasons: Mapping[tuple, str],
                gold: Mapping[str, str]) -> dict[str, Any]:
    """R-5, report-only. `reasons` is (target, proof_sha, base) -> the verdict line's reason."""
    n = len(draws)
    ex = Counter(e.get("reason") for e in extracts)
    trunc = [e for e in extracts if e.get("truncated") is not None]
    toks = [int(e["tokens_out"]) for e in extracts if isinstance(e.get("tokens_out"), int)]
    vc: Counter = Counter()
    drift = closed = refused = acc = verbatim = fail = 0
    # `per[t]` is in draw order (`v5e_score.join` sorts by draw index); pair each draw with its verdict
    idx: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for d in draws:
        idx[d["target"]].append(d)
    for t, ds in idx.items():
        ds = sorted(ds, key=lambda x: int(x["draw"]))
        for d, v in zip(ds, per.get(t) or []):
            vc[v] += 1
            if v == ACCEPTED:
                acc += 1
                closed += 1
                if gold.get(t) is not None and _nows(d.get("text") or "") == _nows(gold[t]):
                    verbatim += 1
                continue
            fail += 1
            if v == REFUSED_CITATION:
                refused += 1
                closed += 1
            r = reasons.get((t, d.get("proof_sha"), d.get("base"))) or reasons.get((t, d.get("proof_sha"), None)) or ""
            if DRIFT.search(r):
                drift += 1
    withheld = Counter(w[1] for e in extracts for w in (e.get("withheld") or ()))
    return {"n_draws": n, "extraction": dict(sorted(ex.items())),
            "extraction_rate": round(ex.get("ok", 0) / n, 6) if n else None,
            "truncation_rate": (round(sum(1 for e in trunc if e["truncated"]) / len(trunc), 6) if trunc else None),
            "mean_tokens_out": round(sum(toks) / len(toks), 1) if toks else None,
            "verdicts": dict(sorted(vc.items())),
            "toolchain_drift_share_of_failures": round(drift / fail, 6) if fail else None,
            "n_toolchain_drift": drift,
            "refused_citation_share_of_closed": round(refused / closed, 6) if closed else None,
            "verbatim_gold_rate_of_accepted": round(verbatim / acc, 6) if acc else None,
            "n_verbatim_gold": verbatim,
            "anon": {"n_replaced": sum(int(e.get("n_replaced") or 0) for e in extracts),
                     "withheld": dict(withheld)},
            "name_match_rate": (round(sum(1 for e in extracts if e.get("name_match")) / n, 6) if n else None)}


# ══ reading the inputs ═══════════════════════════════════════════════════════════════════════════
def read_ref(spec: str) -> tuple[str, dict[str, list[int]]]:
    """`LABEL=path:column` -> (label, target -> [n, c]) from an [S43f]-shaped per_target file."""
    label, _, rest = spec.partition("=")
    path, _, col = rest.rpartition(":")
    if not label or not path or not col:
        raise ScoreError(f"--ref {spec!r}: LABEL=path:column")
    if not Path(path).is_file():
        raise ScoreError(f"--ref {spec!r}: no file {path}")
    out: dict[str, list[int]] = {}
    for o in C.read_jsonl(path):
        if col in o:
            out[o["target"]] = [int(x) for x in o[col]]
    if not out:
        raise ScoreError(f"--ref {spec!r}: no line carries column {col!r}")
    return label, out


def verdict_reasons(paths: Iterable[str | Path]) -> dict[tuple, str]:
    out: dict[tuple, str] = {}
    for p in paths:
        for o in C.read_jsonl(p):
            out[(o["target"], o["proof_sha"], o.get("base"))] = str(o.get("reason") or "")
    return out


def score(job: Path, verdict_files: Sequence[Path], *, label: str | None = None,
          refs: Sequence[str] = (), ks: Sequence[int] = KS, prompts_root: Path | None = None,
          dates: Path | None = None, cutoffs: Sequence[str] = ()) -> dict[str, Any]:
    from scmd.lean.v5e_verify import read_verdicts

    man = json.loads((job / "manifest.json").read_text("utf-8"))
    x = man.get("x094") or {}
    pop, cond, arm = x.get("pop"), x.get("cond"), x.get("arm")
    label = label or str(arm)
    draws = list(C.read_jsonl(job / "draws.jsonl"))
    extracts = list(C.read_jsonl(job / "extract.jsonl")) if (job / "extract.jsonl").is_file() else []
    vmap, n_conf, _conf = read_verdicts([str(p) for p in verdict_files])
    if n_conf:
        raise ScoreError(f"{n_conf} verdict conflicts across {verdict_files}")
    per, counts = per_target_verdicts(draws, vmap)
    nc = nc_of(per)
    proot = prompts_root or Path(str(x.get("prompts") or "/data/scmd/data/x094/prompts"))
    recs = {r["target"]: r for r in C.read_jsonl(proot / pop / f"{cond}.jsonl")}
    keys = list(recs)                     # the population's order; a target with no draw scores [0, 0]
    for t in keys:
        nc.setdefault(t, [0, 0])
    module_of = {t: r["module"] for t, r in recs.items()} if pop in CLUSTER_POPS else None
    strata = {t: r.get("strata") or {} for t, r in recs.items()}
    comp = [t for t in keys if strata[t].get("complement")] if any("complement" in s for s in strata.values()) else None
    kw = {"module_of": module_of}
    res: dict[str, Any] = {"format": FORMAT, "label": label, "arm": arm, "pop": pop, "cond": cond,
                           "citations": x.get("citations"), "job": str(job),
                           "verdicts": [str(p) for p in verdict_files], "n_targets": len(keys),
                           "draws_per_target": dict(sorted(Counter(n for n, _c in nc.values()).items())),
                           "verdict_counts": dict(sorted(counts.items()))}
    res["pass"] = {"all": {str(k): pass_row(nc, keys, k, **kw) for k in ks}}
    res["solved_any"] = {"all": solved_any_row(nc, keys, **kw)}
    if comp is not None:
        res["pass"]["complement"] = {str(k): pass_row(nc, comp, k, **kw) for k in ks}
        res["solved_any"]["complement"] = solved_any_row(nc, comp, **kw)
    res["strata"] = {str(k): strata_rows(nc, strata, comp if comp is not None else keys, k, **kw) for k in ks}
    if dates is not None:
        dd = {o["target"]: o.get("date") for o in C.read_jsonl(dates) if o.get("pop") == pop}
        res["dated"] = {c: {str(k): dated_rows(nc, dd, comp if comp is not None else keys, k, c, **kw)
                            for k in ks} for c in cutoffs}
    res["paired"], res["complementarity"] = {}, {}
    for spec in refs:
        rl, ref = read_ref(spec)
        for scope, ts in (("all", keys), ("complement", comp)):
            if ts is None:
                continue
            res["paired"].setdefault(rl, {})[scope] = {str(k): paired_row(nc, ref, ts, k, **kw) for k in ks}
            res["complementarity"].setdefault(rl, {})[scope] = complementarity(nc, ref, ts)
    gold = {t: r["gold_proof"] for t, r in recs.items()}
    res["diagnostics"] = diagnostics(draws, extracts, per, verdict_reasons(verdict_files), gold)
    res["per_target"] = per_target_lines(nc, label, keys)
    return res


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--job", required=True)
    ap.add_argument("--verdicts", action="append", required=True)
    ap.add_argument("--label", default=None)
    ap.add_argument("--ref", action="append", default=[], help="LABEL=per_target.jsonl:column")
    ap.add_argument("--ks", default="1,8,32")
    ap.add_argument("--prompts", default=None)
    ap.add_argument("--dates", default=None, help="date_targets.py output (dates.jsonl)")
    ap.add_argument("--cutoff", action="append", default=[], help="a training cutoff YYYY-MM-DD (repeatable)")
    ap.add_argument("--out", default=None, help="directory: score.json + per_target.jsonl (default: beside the job)")
    a = ap.parse_args(argv)
    job = Path(a.job)
    res = score(job, [Path(v) for v in a.verdicts], label=a.label, refs=a.ref,
                ks=[int(k) for k in a.ks.split(",") if k], prompts_root=Path(a.prompts) if a.prompts else None,
                dates=Path(a.dates) if a.dates else None, cutoffs=a.cutoff)
    out = Path(a.out) if a.out else job.parent / f"{job.name}.score"
    out.mkdir(parents=True, exist_ok=True)
    lines = res.pop("per_target")
    with open(out / "per_target.jsonl", "w", encoding="utf-8") as fh:
        for ln in lines:
            fh.write(json.dumps(ln, ensure_ascii=False, sort_keys=True) + "\n")
    (out / "score.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", "utf-8")
    print(json.dumps({k: res[k] for k in ("label", "pop", "cond", "n_targets", "verdict_counts", "pass",
                                          "solved_any")},
                     indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
