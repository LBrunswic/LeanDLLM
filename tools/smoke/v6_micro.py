"""The v6 real-view CPU micro smoke (WP-P2, 2026-10-25): WP-L's throwaway `v6_smoke.py`, committed.

    systemd-run --user --scope -q -p MemoryMax=16G -- nice -n 15 \\
        env PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES= TMPDIR=/home/maxbrain/nvme/tmp/v6-smoke \\
        ~/miniconda3/envs/scmd/bin/python tools/smoke/v6_micro.py --arm a0 \\
        [--stages fit,kill-resume,branch] [--fit-steps N] --out /data/scmd/scratch/v6/smoke/<stamp>

    # re-enter a smoke directory: a stage whose <out>/<arm>/<stage>.json exists is not re-run

WHAT IT RUNS, PER ARM, THROUGH `python -m scmd.train.run` (subprocesses of this file's `_train`
worker, see THE ONE OVERRIDE), each stage printing ONE JSON verdict line on stdout and writing its
detail to `<out>/<arm>/<stage>.json`:

  fit          run A, `--stop-at-step --fit-steps` (default: the micro 1x read): the loss falls (mean of
               the last third below the first, every value finite), and the in-loop eval wrote the
               five-slice `heldout_content_loss/<slice>` rows (an arm whose eval is refused — a tree
               arm — reads none);
  kill-resume  run B, the same argv, SIGKILLed (its process group) once its record is past a
               checkpoint (`--kill-after`, default 1.5 epochs), then `--resume --run-id B`; A and B at
               the last step compared tensor by tensor (the whole `.pt`: model, optimizer, EMA) and
               their loss and pre-clip grad-norm rows step by step;
  branch       the 1x read at micro scale: `--branch-from` A's checkpoint at `branch_source`
               (`EpochSchedule.branch_source_stem`), `--set` `branch_overrides()`, `--stop-at-step
               read_1x`, `--run-id <A>-cd1x` — the launch kit's exact recipe — then the branch's
               first step(s) bitwise equal to the trunk's (loss and pre-clip grad norm; the leading
               equal prefix is reported: equal until the cooldown has moved the weights) and its
               last checkpoint read through the scorer's own record (`v5e_cli._checkpoint`):
               `epochs_completed == run_epochs == E1`.

THE MICRO SCALE IS `epoch_schedule`'s (R19). The branch is on an EPOCH boundary only if the run's
`derived.steps_per_epoch` is the micro epoch, so `data.n_examples` IS the subset (default 160 rows;
at micro 4 x accum 2 that is 20 steps/epoch) and `epoch_schedule(subset, 8, base_steps=80)` gives
E1 = 4, c1 = 1, E3 = 12: the trunk config carries `run.epochs = E3`, `optim.schedule_total_steps =
E3 spe` (WSD), `decay_frac = c1/E1` and one checkpoint per epoch (kept), exactly the pilot's R19
shape on a 20-step epoch. The CPU keys are WP-L's (`run.device = cpu`, no compile / flex,
`fp32`, warmup 10, micro 4 x accum 2).

THE ONE OVERRIDE (`_train`). `data.n_examples` is checked against the view's trainable count
(`micro-v6.toml`'s pin) by `v5e.identity`, deliberately; a micro epoch needs it to be the subset. The worker
wraps two functions and then calls `scmd.train.run.main` unchanged: `V5eSource.from_host` (the
source's STREAM universe becomes a seeded `--subset`-row sample of the train universe — the
distractor pool, the ambient core and the held-out slices stay the view's, as in
`tools/smoke/tree_micro.py`), and `v5e.identity` (run against the view's own count, which it still
checks, then reporting the subset). The subset's rows and sha are written beside each run. Nothing
here is a gated measurement and no `[m]` figure moves.

ARMS. `a0` is `configs/micro-v6.toml` at the micro schedule. `a1`, `a1b`, `a8` and `a5` are micro-a0
plus their pilot arm's ONE KNOB, read from the pilot arm's own config (its raw table minus `include`
and the tier, so the micro arm cannot drift from it): `data.train_families` (A1);
`data.train_subsample` with `n` scaled to the subset (A1b); A8's `[curriculum]` with its step
windows scaled to the micro 1x budget (phase floors/caps at 1/8, 3/8 and 1/2, 3/4 of it, the eval
every 5 steps on 16 rows so each window holds the `patience + 1` reads V09-05 requires; the table's
families, rule, watch, delta and patience are A8's); and A5's causal twin (`run.arm = "ar"`, natural
AR, the diffusion knobs restored), the way `ar40m-v6.toml` derives from `-none`.

`a4` (WP-P3, 2026-10-25) is micro-a0 plus A4's tree keys read from `configs/pilot40m-v6-tree.toml`
(source, sidecar, frontier policy, the flat objective knobs at their defaults, `[eval]` off), its
pilot model tier swapped for the micro rung `micro_v6_tree` (`_scale_a4`); `heldout=False` (the
in-loop eval has no tree path), and `TreeSource` builds through `V5eSource.from_host`, so the subset
patch applies as is. Its sidecar is the config's `data.tree_sidecar`, linked into the box by
`make_box` (`a4_sidecar_rel`) — the v6 sidecar the integrator builds after the v6b view; until then
the run refuses by name.

`mgraph` and `mgraph-attend` (WP-S2, 2026-10-26) are micro-a0 plus V-C3a's one knob — the model tier,
`pilot_v6_mgraph` / `pilot_v6_mgraph_attend` swapped for the micro rung (`_scale_mgraph`) — and their
`fit` verdict also needs the five `mgraph_*` rows (`mgraph_verdict`): at step 0 with
`mgraph_out_ratio` exactly 0, and off 0 at a later read.

HOOKS. `a6` (`micro-v6-dv`, WP-P4) is registered in `HOOKS` and refused by name until its package
adds an `ARMS` entry: a base config, whether its eval writes the held-out rows, and — for a source
that is not `V5eSource` (`DvSource`) — the subset patch for that source.

ISOLATION. `tools/smoke/tree_micro.py`'s throwaway host (`make_box`: `<out>/cfg/hosts/smokebox.toml`,
`data_root = <out>/box`, a symlink to the real view), so no production store is written.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import signal
import statistics
import subprocess
import sys
import time
import tomllib
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable, Mapping, NamedTuple, Sequence

REPO = Path(__file__).resolve().parents[2]
for p in (REPO, REPO / "tools" / "smoke"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

#: The view the box links: `configs/micro-v6.toml`'s `data.shard` — the shard the micro arm configs
#: inherit — read from the config, never restated, so the v6b re-pin (WP-P7) moves it with the pin.
VIEW = tomllib.loads((REPO / "configs" / "micro-v6.toml").read_text(encoding="utf-8"))["data"]["shard"]
V6_SLICES = ("mathlib", "p2m", "ns_euler", "init", "std")
#: WP-L's CPU keys (every one a key micro-v6.toml already resolves).
CPU = {"run": {"device": "cpu"}, "perf": {"compile_model": False, "flex_cross_attention": False},
       "precision": {"autocast": "fp32"}, "optim": {"warmup_steps": 10, "micro_batch": 4, "accum_steps": 2}}
DEFAULTS = {"subset": 160, "subset_seed": 20261025, "base_steps": 80, "eval_limit": 64,
            "a8_eval_every": 5, "a8_eval_limit": 16}
MODEL_PREFIX = "model/"


def micro_schedule(subset: int, base_steps: int) -> Any:
    from scmd.train.loop import epoch_schedule
    b = CPU["optim"]["micro_batch"] * CPU["optim"]["accum_steps"]
    return epoch_schedule(subset, b, base_steps=base_steps)


# ══ the arm configs ══════════════════════════════════════════════════════════════════════════════
def _knob(pilot: str) -> dict[str, Any]:
    """A pilot arm's ONE KNOB: its raw TOML minus `include` and the run tier."""
    raw = tomllib.loads((REPO / "configs" / pilot).read_text(encoding="utf-8"))
    raw.pop("include", None)
    run = dict(raw.pop("run", {}))
    run.pop("tier", None)
    if run:
        raw["run"] = run
    return raw


def _scale_a1b(knob: dict[str, Any], s: Any, subset: int) -> dict[str, Any]:
    from scmd.train.run import RunSpec
    view_n = RunSpec.load(REPO / "configs" / "micro-v6.toml", ()).n_examples
    sub = dict(knob["data"]["train_subsample"])
    sub["n"] = max(1, round(int(sub["n"]) * subset / view_n))
    return {**knob, "data": {**knob["data"], "train_subsample": sub}}


def _scale_a8(knob: dict[str, Any], s: Any, subset: int) -> dict[str, Any]:
    cur = dict(knob["curriculum"])
    one = s.read_1x
    windows = [(one // 8, 3 * one // 8), (one // 2, 3 * one // 4)]
    phases = [dict(p) for p in cur["phases"]]
    if len(phases) != 3:
        raise SystemExit(f"A8's [curriculum] has {len(phases)} phases; the micro windows are written for 3")
    for p, (lo, hi) in zip(phases[1:], windows):
        p["floor_step"], p["cap_step"] = lo, hi
    cur.update(total_steps=s.read_3x, phases=phases)
    return {**knob, "curriculum": cur,
            "eval": {**knob.get("eval", {}), "every_steps": DEFAULTS["a8_eval_every"],
                     "limit": DEFAULTS["a8_eval_limit"]}}


def _scale_a4(knob: dict[str, Any], s: Any, subset: int) -> dict[str, Any]:
    """A4's knob at micro scale: its tree keys as written, the PILOT model tier (`pilot_v6_tree`)
    swapped for the micro rung (`micro_v6_tree`: `MICRO_V6` + the tree decoder), refused if the pilot
    config ever names another tier (the swap would then be a guess)."""
    run = dict(knob.get("run", {}))
    if run.get("model_tier") != "pilot_v6_tree":
        raise SystemExit(f"configs/pilot40m-v6-tree.toml's run.model_tier is {run.get('model_tier')!r}, "
                         "not 'pilot_v6_tree': the micro rung's tier cannot be derived from it")
    run["model_tier"] = "micro_v6_tree"
    return {**knob, "run": run}


#: V-C3a (WP-S2): each pilot mgraph tier and its micro rung.
MGRAPH_MICRO = {"pilot_v6_mgraph": "micro_v6_mgraph", "pilot_v6_mgraph_attend": "micro_v6_mgraph_attend"}


def _scale_mgraph(knob: dict[str, Any], s: Any, subset: int) -> dict[str, Any]:
    """V-C3a's knob (the model tier alone) at micro scale: the pilot tier swapped for its micro rung
    (`MGRAPH_MICRO`: `MICRO_V6` + the block), refused if the pilot config names another tier."""
    run = dict(knob.get("run", {}))
    if run.get("model_tier") not in MGRAPH_MICRO or set(knob) != {"run"} or set(run) != {"model_tier"}:
        raise SystemExit(f"a V-C3a pilot config's knob is {knob!r}: not one model tier in "
                         f"{sorted(MGRAPH_MICRO)}, so the micro rung cannot be derived from it")
    return {"run": {"model_tier": MGRAPH_MICRO[run["model_tier"]]}}


def a4_sidecar_rel() -> Path:
    """A4's `data.tree_sidecar` (relative to `data_root`), from its committed config."""
    rel = Path(str(_knob("pilot40m-v6-tree.toml")["data"]["tree_sidecar"]))
    if rel.is_absolute():
        raise SystemExit(f"configs/pilot40m-v6-tree.toml's data.tree_sidecar {rel} is absolute: the "
                         "smoke box links a path under data_root")
    return rel


class Arm(NamedTuple):
    pilot: str | None                                   # the pilot arm config the knob is read from
    scale: Callable[[dict, Any, int], dict] | None      # scaling of the knob to the micro run
    heldout: bool = True                                # does its in-loop eval write the five slices
    #: which per-slice row its eval writes: the class split (`heldout_content_loss/<slice>`) is the
    #: diffusion estimator's; the AR twin's estimator (`ar_nll_allpos_v1`) writes `heldout_loss/<slice>`
    heldout_key: str = "heldout_content_loss"
    mgraph: bool = False                                # V-C3a: does its run write the mgraph_* rows


#: The runnable arms. WP-P4 adds `a6` here (see HOOKS).
ARMS: dict[str, Arm] = {
    "a0": Arm(None, None),
    "a1": Arm("pilot40m-v6-a1.toml", None),
    "a1b": Arm("pilot40m-v6-a1b.toml", _scale_a1b),
    "a8": Arm("pilot40m-v6-curriculum.toml", _scale_a8),
    "a5": Arm("ar40m-v6.toml", None, heldout_key="heldout_loss"),
    "a4": Arm("pilot40m-v6-tree.toml", _scale_a4, heldout=False),
    # WP-S2: V-C3a and its graph-blind twin (the model tier alone, swapped for the micro rung)
    "mgraph": Arm("pilot40m-v6-mgraph.toml", _scale_mgraph, mgraph=True),
    "mgraph-attend": Arm("pilot40m-v6-mgraph-attend.toml", _scale_mgraph, mgraph=True),
}
RUNNABLE = tuple(ARMS)
HOOKS: dict[str, str] = {
    "a6": ("WP-P4 registers A6 here: `configs/micro-v6-dv.toml` on A6's DV view (not built yet) and a "
           "subset patch for DvSource, which does not build through V5eSource.from_host"),
}


def _val(v: Any) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, list) and all(not isinstance(x, dict) for x in v):
        return "[" + ", ".join(_val(x) for x in v) + "]"
    raise SystemExit(f"cannot write {v!r} as a TOML value")


def _toml(d: Mapping[str, Any], prefix: tuple[str, ...] = ()) -> list[str]:
    """The small TOML the arm configs need: scalars, scalar lists, tables, arrays of flat tables."""
    out: list[str] = []
    scal = {k: v for k, v in d.items() if not isinstance(v, dict)
            and not (isinstance(v, list) and v and isinstance(v[0], dict))}
    if prefix:
        out.append(f"[{'.'.join(prefix)}]")
    out += [f"{k} = {_val(v)}" for k, v in scal.items()]
    for k, v in d.items():
        if isinstance(v, dict):
            out += ["", *_toml(v, (*prefix, k))]
    for k, v in d.items():
        if isinstance(v, list) and v and isinstance(v[0], dict):
            for item in v:
                out += ["", f"[[{'.'.join((*prefix, k))}]]", *(f"{a} = {_val(b)}" for a, b in item.items())]
    return out


def write_arm_config(out: Path, arm: str, s: Any, *, subset: int,
                     eval_limit: int = DEFAULTS["eval_limit"]) -> Path:
    """`<out>/configs/micro-<arm>.toml`: micro-a0 (micro-v6 + CPU + the micro R19 schedule + the
    subset as `data.n_examples`) for `a0`, and micro-a0 + the arm's pilot knob for the others."""
    if arm in HOOKS:
        raise SystemExit(f"arm {arm} is not registered yet: {HOOKS[arm]}")
    if arm not in ARMS:
        raise SystemExit(f"unknown arm {arm!r}; runnable: {list(ARMS)}, hooks: {list(HOOKS)}")
    d = Path(out) / "configs"
    d.mkdir(parents=True, exist_ok=True)
    a0 = d / "micro-a0.toml"
    body = {"run": {**CPU["run"], "epochs": s.e3}, "data": {"n_examples": subset},
            "perf": CPU["perf"], "precision": CPU["precision"],
            "optim": {**CPU["optim"], "schedule_shape": "wsd", "schedule_total_steps": s.read_3x,
                      "decay_frac": s.decay_frac},
            "eval": {"every_steps": s.spe, "limit": eval_limit, "at_step_zero": True},
            "ckpt": {"every_steps": s.spe, "keep_all": True, "retain": 0, "pin_first": 0}}
    a0.write_text("\n".join([
        "# v6 micro smoke, arm a0 (written by tools/smoke/v6_micro.py; not a run config): micro-v6 on",
        f"# the CPU at epoch_schedule({subset}, 8, base_steps={s.read_1x}): spe {s.spe}, E1 {s.e1}, "
        f"E3 {s.e3}, c1 {s.c1}.",
        f'include = {json.dumps(str(REPO / "configs" / "micro-v6.toml"))}', "", *_toml(body), ""]),
        encoding="utf-8")
    if arm == "a0":
        return a0
    spec = ARMS[arm]
    knob = _knob(spec.pilot)
    if spec.scale is not None:
        knob = spec.scale(knob, s, subset)
    knob = {**knob, "run": {**knob.get("run", {}), "tier": f"micro-v6-{arm}"}}
    p = d / f"micro-{arm}.toml"
    p.write_text("\n".join([
        f"# v6 micro smoke, arm {arm}: micro-a0 + configs/{spec.pilot}'s one knob"
        + (" (scaled)" if spec.scale else "") + " (tools/smoke/v6_micro.py; not a run config)",
        f"include = {json.dumps(str(a0))}", "", *_toml(knob), ""]), encoding="utf-8")
    return p


# ══ the worker: the one override ═════════════════════════════════════════════════════════════════
def _train_worker(argv: Sequence[str]) -> int:
    """`_train --subset N --subset-seed S --view-n V --subset-out P -- <scmd.train.run argv>`."""
    import dataclasses

    ap = argparse.ArgumentParser(prog="v6_micro _train")
    ap.add_argument("--subset", type=int, required=True)
    ap.add_argument("--subset-seed", type=int, required=True)
    ap.add_argument("--view-n", type=int, required=True)
    ap.add_argument("--subset-out", required=True)
    ap.add_argument("rest", nargs=argparse.REMAINDER)
    a = ap.parse_args(argv)
    rest = a.rest[1:] if a.rest and a.rest[0] == "--" else a.rest
    from scmd.train import run as R
    from scmd.train import v5e as V

    orig_from_host = V.V5eSource.from_host.__func__
    orig_identity = V.identity

    def from_host(cls: Any, cfg: Any, spec: Any, **kw: Any) -> Any:
        src = orig_from_host(cls, cfg, spec, **kw)
        if src.universe is None:
            raise SystemExit("the subset override needs a split (a train universe)")
        pick = tuple(sorted(random.Random(a.subset_seed).sample(sorted(src.universe), a.subset)))
        src.universe, src.n_examples = pick, len(pick)
        doc = {"n": len(pick), "seed": a.subset_seed, "of": a.view_n,
               "rows": list(pick), "sha256": hashlib.sha256(",".join(map(str, pick)).encode()).hexdigest()}
        src.info["smoke_subset"] = {k: doc[k] for k in ("n", "seed", "of", "sha256")}
        Path(a.subset_out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.subset_out).write_text(json.dumps(doc), encoding="utf-8")
        return src

    def identity(cfg: Any, spec: Any, **kw: Any) -> dict[str, Any]:
        if int(spec.n_examples) != a.subset:
            raise SystemExit(f"smoke: data.n_examples {spec.n_examples} is not --subset {a.subset}")
        ident = orig_identity(cfg, dataclasses.replace(spec, n_examples=a.view_n), **kw)
        return {**ident, "n_examples": a.subset, "smoke_view_n_examples": ident["n_examples"]}

    V.V5eSource.from_host = classmethod(from_host)
    V.identity = identity
    return R.main(rest)


# ══ records ═══════════════════════════════════════════════════════════════════════════════════════
def _records(box: Path, run_id: str) -> list[dict]:
    from scmd.train import metrics as M
    p = box / "runs" / run_id / "metrics.jsonl"
    return M.read_jsonl(p).records if p.exists() else []


def _steps(recs: Sequence[dict]) -> dict[int, dict]:
    """step -> its LAST row, honouring the index rollbacks (`resume` records) the store replays."""
    out: dict[int, dict] = {}
    for r in recs:
        if r.get("kind") == "step":
            out[int(r["step"])] = r
        elif r.get("kind") == "resume":
            for k in [k for k in out if k > int(r["at_step"])]:
                del out[k]
    return out


def _evals(recs: Sequence[dict]) -> list[dict]:
    return [r for r in recs if r.get("kind") == "eval"]


#: V-C3a's five diagnostics rows (`scmd.train.slot_graph_probe.ROW_NAMES`, restated: this tool's
#: verdicts import nothing from the run's code; `test_smoke_v6_micro.py` pins the two equal).
MGRAPH_ROWS = ("mgraph_out_ratio", "mgraph_bias_ratio", "mgraph_edge_lift", "mgraph_edge_density",
               "mgraph_ex_with_edge")


def mgraph_verdict(evals: Sequence[dict]) -> tuple[list[str], dict[str, Any]]:
    """V-C3a: every `mgraph_*` row at step 0 and at a later read; `mgraph_out_ratio` exactly 0 at step
    0 (the block's out projection is zero) and above 0 at some later read (training moved it)."""
    rows = [e for e in evals if str(e.get("name", "")) in MGRAPH_ROWS]
    by_step: dict[int, set] = {}
    for e in rows:
        by_step.setdefault(int(e["step"]), set()).add(str(e["name"]))
    out = {int(e["step"]): float(e["value"]) for e in rows if e["name"] == "mgraph_out_ratio"}
    reasons = []
    full = sorted(st for st, names in by_step.items() if names == set(MGRAPH_ROWS))
    if 0 not in full or len(full) < 2:
        reasons.append(f"the five mgraph_* rows at steps {full}: need step 0 and a later read")
    if out.get(0) != 0.0:
        reasons.append(f"mgraph_out_ratio at step 0 is {out.get(0)}, not 0.0 (the block is not inert at init)")
    if not any(v > 0.0 for st, v in out.items() if st > 0):
        reasons.append(f"mgraph_out_ratio never moved off 0 after step 0 ({out})")
    return reasons, {"steps": sorted(by_step), "out_ratio": dict(sorted(out.items())),
                     "last": {e["name"]: e["value"] for e in rows if int(e["step"]) == max(by_step, default=-1)}}


def fit_verdict(steps: Mapping[int, dict], evals: Sequence[dict], *, n: int, heldout: bool,
                mgraph: bool = False, heldout_key: str = "heldout_content_loss") -> dict[str, Any]:
    ls = [float(steps[i]["loss"]) for i in sorted(steps) if i <= n]
    third = max(1, len(ls) // 3)
    finite = bool(ls) and all(math.isfinite(x) for x in ls)
    first, last = (statistics.fmean(ls[:third]), statistics.fmean(ls[-third:])) if ls else (None, None)
    slices = sorted({str(e["name"]).split("/", 1)[1] for e in evals
                     if str(e.get("name", "")).startswith(f"{heldout_key}/")})
    reasons = []
    if sorted(steps)[-1:] != [n]:
        reasons.append(f"the run reached step {max(steps) if steps else 0}, not {n}")
    if not finite:
        reasons.append("a non-finite (or no) loss")
    elif not last < first:
        reasons.append(f"the loss did not fall ({first:.4f} -> {last:.4f})")
    if heldout and slices != sorted(V6_SLICES):
        reasons.append(f"{heldout_key}/<slice> rows for {slices}, not the five slices")
    mg: dict[str, Any] = {}
    if mgraph:
        why, mg = mgraph_verdict(evals)
        reasons += why
    return {"ok": not reasons, "reasons": reasons, "steps": len(ls),
            **({"mgraph": mg} if mgraph else {}),
            "loss": {"step1": ls[0] if ls else None, "last": ls[-1] if ls else None,
                     "mean_first_third": first, "mean_last_third": last, "falls": bool(ls) and last < first},
            "heldout_slices": slices, "eval_steps": sorted({int(e["step"]) for e in evals}),
            "ms_per_step_median": round(statistics.median(float(steps[i]["step_ms"]) for i in steps), 1)
            if steps else None}


def branch_verdict(trunk: Mapping[int, dict], branch: Mapping[int, dict], *, source: int, end: int,
                   record: Mapping[str, Any]) -> dict[str, Any]:
    prefix = 0
    for k in range(source + 1, end + 1):
        a, b = trunk.get(k), branch.get(k)
        if a is None or b is None or (a["loss"], a.get("grad_norm_preclip")) != (b["loss"], b.get("grad_norm_preclip")):
            break
        prefix += 1
    reasons = []
    if not branch or min(branch) != source + 1 or max(branch) != end:
        reasons.append(f"the branch ran steps {min(branch, default=None)}..{max(branch, default=None)}, "
                       f"not {source + 1}..{end}")
    if prefix < 1:
        reasons.append(f"the branch's first step ({source + 1}) is not the trunk's bitwise")
    if not (record.get("epochs_completed") is not None and record.get("epochs_completed") == record.get("run_epochs")):
        reasons.append(f"its last checkpoint reads epochs_completed {record.get('epochs_completed')} vs "
                       f"run_epochs {record.get('run_epochs')}: not the whole-epoch headline")
    return {"ok": not reasons, "reasons": reasons, "equal_prefix": prefix,
            "first_step": min(branch, default=None), "last_step": max(branch, default=None),
            "lr": {k: branch[k].get("lr") for k in sorted(branch)[:3]},
            "trunk_lr": {k: trunk[k].get("lr") for k in range(source + 1, source + 4) if k in trunk},
            "record": dict(record)}


def checkpoint_record(cfg: Any, run_id: str, step: int, spec: Any) -> dict[str, Any]:
    """The scorer's own record of a checkpoint (`v5e_cli._checkpoint`): whole epochs and all."""
    from scmd.eval import v5e_cli
    return v5e_cli._checkpoint(cfg, SimpleNamespace(run=run_id, step=step), spec, "cpu")[3]


# ══ the stages ═══════════════════════════════════════════════════════════════════════════════════
def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", file=sys.stderr, flush=True)


class Ctx(NamedTuple):
    out: Path
    box: Path
    env: dict[str, str]
    arm: str
    cfg: Path
    s: Any
    a: argparse.Namespace


def _launch(c: Ctx, d: Path, tag: str, run_args: Sequence[str]) -> subprocess.Popen:
    from scmd.train.run import RunSpec
    view_n = RunSpec.load(REPO / "configs" / "micro-v6.toml", ()).n_examples
    d.mkdir(parents=True, exist_ok=True)
    argv = [sys.executable, str(Path(__file__).resolve()), "_train", "--subset", str(c.a.subset),
            "--subset-seed", str(c.a.subset_seed), "--view-n", str(view_n),
            "--subset-out", str(d / f"subset.{tag}.json"), "--", "--config", str(c.cfg), *run_args]
    fh = open(d / f"{tag}.log", "w")
    return subprocess.Popen(argv, cwd=REPO, env=c.env, stdout=fh, stderr=subprocess.STDOUT,
                            start_new_session=True)


def _run(c: Ctx, d: Path, tag: str, run_args: Sequence[str]) -> None:
    rc = _launch(c, d, tag, run_args).wait()
    if rc:
        raise SystemExit(f"{c.arm} {tag}: scmd.train.run exited {rc} ({d / f'{tag}.log'})")


def _run_id(p: Path, timeout_s: float = 3600) -> str:
    t0 = time.time()
    while not (p.exists() and p.read_text().strip()):
        if time.time() - t0 > timeout_s:
            raise SystemExit(f"{p} never appeared")
        time.sleep(1)
    return p.read_text().strip()


def stage_fit(c: Ctx) -> dict[str, Any]:
    d = c.out / c.arm / "A"
    t0 = time.time()
    _run(c, d, "fit", ["--run-id-file", str(d / "run_id"), "--stop-at-step", str(c.a.fit_steps)])
    rid = _run_id(d / "run_id")
    recs = _records(c.box, rid)
    v = fit_verdict(_steps(recs), _evals(recs), n=c.a.fit_steps, heldout=ARMS[c.arm].heldout,
                    heldout_key=ARMS[c.arm].heldout_key,
                    mgraph=ARMS[c.arm].mgraph)
    return {**v, "run": rid, "wall_s": round(time.time() - t0, 1), "config": str(c.cfg)}


def stage_kill_resume(c: Ctx) -> dict[str, Any]:
    import torch

    from scmd.train import ckpt as C

    fit = json.loads((c.out / c.arm / "fit.json").read_text())
    n, rid_a = int(c.a.fit_steps), fit["run"]
    if c.a.kill_after >= n:
        raise SystemExit(f"--kill-after {c.a.kill_after} must be below --fit-steps {n}")
    d = c.out / c.arm / "B"
    t0 = time.time()
    proc = _launch(c, d, "killed", ["--run-id-file", str(d / "run_id"), "--stop-at-step", str(n)])
    rid_b = _run_id(d / "run_id")
    killed_at = None
    while proc.poll() is None:
        st = _steps(_records(c.box, rid_b))
        if st and max(st) >= c.a.kill_after:
            killed_at = max(st)
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
            break
        time.sleep(0.5)
    if killed_at is None:
        raise SystemExit(f"run B finished (rc {proc.returncode}) before step {c.a.kill_after}: nothing killed")
    stem = C.latest_valid(c.box / "runs" / rid_b / "ckpt")
    s0 = 0 if stem is None else int(C.load(stem).meta.step)
    _run(c, d, "resumed", ["--resume", "--run-id", rid_b, "--stop-at-step", str(n)])
    la = C.load(C.stem_for(c.box / "runs" / rid_a / "ckpt", n))
    lb = C.load(C.stem_for(c.box / "runs" / rid_b / "ckpt", n))
    keys_same = sorted(la.tensors) == sorted(lb.tensors)
    diff = [k for k in sorted(set(la.tensors) & set(lb.tensors))
            if not (la.tensors[k].dtype == lb.tensors[k].dtype and la.tensors[k].shape == lb.tensors[k].shape
                    and torch.equal(la.tensors[k], lb.tensors[k]))]
    sa, sb = _steps(_records(c.box, rid_a)), _steps(_records(c.box, rid_b))
    mism = [i for i in range(1, n + 1) if i not in sa or i not in sb
            or (sa[i]["loss"], sa[i].get("grad_norm_preclip")) != (sb[i]["loss"], sb[i].get("grad_norm_preclip"))]
    ok = keys_same and not diff and not mism and s0 > 0
    return {"ok": ok, "reasons": [] if ok else [f"keys_same {keys_same}, {len(diff)} tensors differ, "
                                               f"{len(mism)} rows differ, resumed from step {s0}"],
            "A_run": rid_a, "B_run": rid_b, "B_killed_after_step": killed_at, "B_resume_from_step": s0,
            "ckpt_n_tensors": len(la.tensors), "ckpt_tensors_differing": diff[:20],
            "loss_rows_compared": n, "loss_rows_mismatched": mism[:20], "wall_s": round(time.time() - t0, 1)}


def stage_branch(c: Ctx) -> dict[str, Any]:
    from scmd.common.paths import load_host_config
    from scmd.train.run import RunSpec

    s = c.s
    fit = json.loads((c.out / c.arm / "fit.json").read_text())
    rid_a = fit["run"]
    if c.a.fit_steps < s.branch_source + 1:
        raise SystemExit(f"--fit-steps {c.a.fit_steps}: the trunk must pass the branch source "
                         f"{s.branch_source} (run fit to at least {s.branch_source + 1})")
    stem = s.branch_source_stem(c.box / "runs" / rid_a / "ckpt")
    rid = f"{rid_a}-cd1x"
    sets = [x for o in s.branch_overrides() for x in ("--set", o)]
    d = c.out / c.arm / "branch"
    t0 = time.time()
    _run(c, d, "branch", ["--run-id", rid, *sets, "--branch-from", str(stem),
                          "--stop-at-step", str(s.read_1x)])
    spec = RunSpec.load(c.cfg, s.branch_overrides())
    record = checkpoint_record(load_host_config(), rid, s.read_1x, spec)
    v = branch_verdict(_steps(_records(c.box, rid_a)), _steps(_records(c.box, rid)),
                       source=s.branch_source, end=s.read_1x, record=record)
    return {**v, "run": rid, "from": str(stem), "wall_s": round(time.time() - t0, 1)}


STAGES = {"fit": stage_fit, "kill-resume": stage_kill_resume, "branch": stage_branch}


def make_box(out: Path) -> dict[str, str]:
    """tree_micro's throwaway host, pointed at the v6 view (its `make_box` links `VIEW`) and at A4's
    sidecar path (`a4_sidecar_rel`, linked to the real one under `/data/scmd`, dangling until built)."""
    import tree_micro as T

    T.VIEW = VIEW
    T.SIDECAR_REL = a4_sidecar_rel()
    return T.make_box(out)


def main(argv: Sequence[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["_train"]:
        return _train_worker(argv[1:])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--arm", required=True, help=f"one of {list(ARMS)} (hooks: {list(HOOKS)})")
    ap.add_argument("--stages", default="fit,kill-resume,branch")
    ap.add_argument("--out", required=True)
    ap.add_argument("--subset", type=int, default=DEFAULTS["subset"])
    ap.add_argument("--subset-seed", type=int, default=DEFAULTS["subset_seed"])
    ap.add_argument("--base-steps", type=int, default=DEFAULTS["base_steps"],
                    help="the micro 1x budget epoch_schedule rounds to whole epochs")
    ap.add_argument("--fit-steps", type=int, default=0, help="0 = the micro 1x read")
    ap.add_argument("--kill-after", type=int, default=0, help="0 = 1.5 micro epochs")
    ap.add_argument("--eval-limit", type=int, default=DEFAULTS["eval_limit"])
    a = ap.parse_args(argv)
    s = micro_schedule(a.subset, a.base_steps)
    a.fit_steps = a.fit_steps or s.read_1x
    a.kill_after = a.kill_after or (s.spe + s.spe // 2)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cfg = write_arm_config(out, a.arm, s, subset=a.subset, eval_limit=a.eval_limit)
    env = make_box(out)
    c = Ctx(out=out, box=out / "box", env=env, arm=a.arm, cfg=cfg, s=s, a=a)
    rc = 0
    for st in [x.strip() for x in a.stages.split(",") if x.strip()]:
        if st not in STAGES:
            raise SystemExit(f"unknown stage {st!r}; stages: {list(STAGES)}")
        p = out / a.arm / f"{st}.json"
        if p.exists():
            doc = json.loads(p.read_text())
            log(f"{a.arm} {st}: reusing {p}")
        else:
            log(f"{a.arm} {st}: running")
            doc = {"arm": a.arm, "stage": st, "schedule": {k: getattr(s, k) for k in (
                "spe", "e1", "e3", "c1", "branch_source", "read_1x", "read_3x")}, **STAGES[st](c)}
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(doc, indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8")
        print(json.dumps({"arm": a.arm, "stage": st, "ok": doc["ok"], "reasons": doc.get("reasons", []),
                          "detail": str(p)}), flush=True)
        rc |= 0 if doc["ok"] else 1
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
