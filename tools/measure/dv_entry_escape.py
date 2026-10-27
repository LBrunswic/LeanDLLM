"""X-092 — A6's entry-pointer escape across seeds on the DV toy, read by its pre-registration.

    PYTHONNOUSERSITE=1 python tools/measure/dv_entry_escape.py \\
        --prereg tests/fixtures/dv_entry_escape_prereg.json --out <dir> [--workers 8]

NOT A GATED MEASUREMENT. Every number (arms, seeds, steps, reads, the escape floor, the reliability
bar, the decision read) comes from the pre-registration, committed before any run; nothing here is a
parameter. It runs each (arm, seed) through `tests/unit/test_model_dv_smoke.py::run_smoke` — the toy
GAP-M3-006 was found and closed on, one thread per run — with the pre-registered reads, appends one
JSON line per run to `<out>/runs.jsonl` (a run already there is not re-run, so a cut sweep resumes),
then writes `<out>/summary.json` and `<out>/verdict.json`: `decide()`, the pre-registered decision
rule, applied to the summary. The verdict is a RECOMMENDATION; the DV tier's init is a ruling.

WHY THE TOY'S OWN FUNCTION, NOT A COPY. The sweep must measure what the smoke test measures, at the
same task, R9 solve, optimiser and held-out batch; importing `run_smoke` makes a second definition
impossible. Its intermediate reads draw nothing (tested: a run with reads is bitwise the run without).
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
UNREADABLE, KEEP, PROPOSE, RETURN = "unreadable", "keep_r21", "propose_0.2", "return_to_maintainer"


def _toy():
    for p in (REPO, REPO / "tests" / "unit"):
        if str(p) not in sys.path:
            sys.path.insert(0, str(p))
    import test_model_dv_smoke as T
    return T


def _one(job: tuple[str, str, int, int, tuple[int, ...]]) -> dict[str, Any]:
    arm, case, seed, steps, reads = job
    r = _toy().run_smoke(case, seed=seed, steps=steps, reads=reads)
    keep = ("entry", "proof_binder", "target_binder", "all")
    return {"arm": arm, "case": case, "seed": seed, "steps": steps,
            "reads": {str(k): {f: v[f] for f in keep} for k, v in sorted(r["reads"].items())},
            "loss_first": r["loss_first"], "loss_last": r["loss_last"], "r9": r["r9"],
            "seconds": r["seconds"]}


def summarize(runs: list[dict], prereg: dict) -> dict[str, dict]:
    """Per arm: seeds escaped (entry >= floor) at each read, the minimum binder accuracy at the last
    read, whether every run's loss fell by the smoke test's bar, the runs present, and the seeds that
    never escaped by the last read."""
    floor, last = float(prereg["escape_floor"]), str(prereg["reads"][-1])
    out: dict[str, dict] = {}
    for arm in prereg["arms"]:
        rs = sorted((r for r in runs if r["arm"] == arm), key=lambda r: r["seed"])
        out[arm] = {
            "n_runs": len(rs),
            "escaped": {str(t): sum(1 for r in rs if r["reads"][str(t)]["entry"] >= floor)
                        for t in prereg["reads"]},
            "entry": {str(t): [round(r["reads"][str(t)]["entry"], 4) for r in rs] for t in prereg["reads"]},
            "binder_min": min((min(r["reads"][last]["proof_binder"], r["reads"][last]["target_binder"])
                               for r in rs), default=None),
            "loss_ok": all(r["loss_last"] < 0.25 * r["loss_first"] for r in rs),
            "loss_last_median": (sorted(r["loss_last"] for r in rs)[len(rs) // 2] if rs else None),
            "never": [r["seed"] for r in rs if r["reads"][last]["entry"] < floor],
        }
    return out


def decide(summary: dict[str, dict], prereg: dict) -> dict[str, Any]:
    """The pre-registered `decision_rule`, in its order."""
    d = str(prereg["decision_read"])
    need, of = int(prereg["reliable"]["min_escaped"]), int(prereg["reliable"]["of"])
    why: list[str] = []
    for arm, s in summary.items():
        if s["n_runs"] != of:
            why.append(f"{arm}: {s['n_runs']} of {of} runs present")
        if s["binder_min"] is None or s["binder_min"] < 0.95:
            why.append(f"{arm}: a binder pointer at {s['binder_min']} < 0.95 at the last read")
        if not s["loss_ok"]:
            why.append(f"{arm}: a run whose loss did not fall below 0.25 x its first")
    if summary["pre_r21"]["escaped"][d] >= 2:
        why.append(f"pre_r21 escaped in {summary['pre_r21']['escaped'][d]} of {of} at {d}: the toy no longer "
                   "shows GAP-M3-006's saddle")
    if why:
        return {"outcome": UNREADABLE, "reasons": why}
    sh, x2 = summary["shipped"]["escaped"][d], summary["xatt_0.2"]["escaped"][d]
    counts = f"at {d}: shipped {sh} of {of}, xatt_0.2 {x2} of {of} (bar {need})"
    if sh >= need:
        return {"outcome": KEEP, "reasons": [f"R21's 0.1 escapes reliably {counts}"]}
    if x2 >= need:
        return {"outcome": PROPOSE, "reasons": [f"0.2 escapes reliably and 0.1 does not {counts} — "
                                                "a recommendation to amend R21's value, the maintainer's ruling"]}
    last = str(prereg["reads"][-1])
    return {"outcome": RETURN, "reasons": [
        f"neither arm reaches the bar {counts}; at {last}: shipped "
        f"{summary['shipped']['escaped'][last]}, xatt_0.2 {summary['xatt_0.2']['escaped'][last]}; never "
        f"escaped: shipped {summary['shipped']['never']}, xatt_0.2 {summary['xatt_0.2']['never']}"]}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--prereg", default=str(REPO / "tests/fixtures/dv_entry_escape_prereg.json"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=8, help="single-thread processes (each run pins one thread)")
    a = ap.parse_args(argv)
    prereg = json.loads(Path(a.prereg).read_text(encoding="utf-8"))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    log = out / "runs.jsonl"
    done = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines() if x.strip()] if log.is_file() else []
    have = {(r["arm"], r["seed"]) for r in done}
    reads = tuple(int(t) for t in prereg["reads"])
    jobs = [(arm, spec["case"], int(s), int(prereg["steps"]), reads)
            for arm, spec in prereg["arms"].items() for s in prereg["seeds"] if (arm, int(s)) not in have]
    print(f"{len(have)} runs present, {len(jobs)} to run, {a.workers} workers", flush=True)
    with ProcessPoolExecutor(max_workers=max(1, a.workers)) as ex, log.open("a", encoding="utf-8") as fh:
        for r in ex.map(_one, jobs):
            fh.write(json.dumps(r) + "\n")
            fh.flush()
            done.append(r)
            print(f"{r['arm']} seed {r['seed']}: entry {[v['entry'] for v in r['reads'].values()]} "
                  f"({r['seconds']} s)", flush=True)
    summary = summarize(done, prereg)
    verdict = decide(summary, prereg)
    (out / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    (out / "verdict.json").write_text(json.dumps({**verdict, "prereg": a.prereg}, indent=1), encoding="utf-8")
    print(json.dumps(verdict, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
