"""Step 6 of code-tree training: the CPU micro smoke (`doc/tree-train/workload-2026-10-12.md` §5).

    # both paths, everything, under the stage-2 grant (treetrain.slice, E-cores 16-27, no GPU):
    systemd-run --user --quiet --scope --slice=treetrain.slice -- \\
        env TMPDIR=/home/maxbrain/nvme/tree-train-tmp nice -n 10 taskset -c 16-27 \\
        env PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES= ~/miniconda3/envs/scmd/bin/python \\
        tools/smoke/tree_micro.py --path tree,flat

    # re-enter an existing smoke directory (each finished stage's JSON is reused, never recomputed):
    ... tools/smoke/tree_micro.py --path tree --out /data/scmd/scratch/tree-train/smoke/<stamp>

    # RE-DRAW from an earlier smoke's trained checkpoint, into a NEW directory: (a)+(b) and the
    # targets are that smoke's (its `train.json`, its run directory linked into the new box,
    # read-only), everything from (c) on is re-run at this commit:
    ... tools/smoke/tree_micro.py --path tree --reuse-train /data/scmd/scratch/tree-train/smoke/<stamp> \
        --out /data/scmd/scratch/tree-train/smoke/<stamp>-redraw

WHAT IT DRIVES, IN ORDER, THROUGH THE REAL ENTRY POINTS ((a)-(c), (f) and the gold control are
subprocesses of their CLIs; (d) and (e) run here, on the library functions those CLIs call):

  (a) TRAIN  `python -m scmd.train.run --config <config> --steps N` (A, uninterrupted) — ms/step and
             the loss trajectory are read back from the run's own metric record;
  (b) RESUME the same config again (B), SIGKILLed once its record shows a step past `--kill-after`,
             then `--resume --run-id <B> --steps N-s` from the newest valid checkpoint `s`; A and B
             at step N are compared tensor by tensor (model, optimizer, EMA: the whole `.pt`) and
             their loss rows step by step;
  (c) DRAW   `python -m scmd.eval.cli v5e-draw` on A's step-N checkpoint (EMA), on 8 targets of the
             committed population x `--n` draws: tree path `--sampler tree` under `sequential` and
             `parallel`; flat path the ConfidenceSampler at l1 + seq (`--syntax l1 --steps 512
             --max-take-per-step 1`, with `--early-exit`, which is exact);
  (d) PRINT + VERIFY  tree path: every `ok` tree rendered (`scmd.data.tree.render`, names by
             `NameResolver` at the draw's own load), printed by Lean (`scmd.lean.tree_print`,
             scmd-bench `exp/tree-print`), and every print kernel-checked (`scmd.lean.v5e_verify`,
             the [S43f] verifier's checkout and commit); flat path: the decoded texts kernel-checked;
  (e) SCORE  `scmd.eval.v5e_score.join` + `scmd.eval.passk.pass_at_k` at k < n per job;
  (f) CLASSIFY every draw with `tools/measure/x064_m0.py classify` (`classify_tree` for a tree
             record, X-064's `classify` for a flat one), one call per draw job.
  POSITIVE CONTROL  tree path: `tools/measure/tree_gold_control.py --source sidecar --limit 8` on the
             same 8 targets (the gold trees through the SAME render -> print -> verify path); flat
             path: `v5e-draw --gold` on the same 8, verified the same way.

THE ONE OVERRIDE, AND WHY IT IS AN OVERRIDE. `scmd.train.run` has no subset flag: `data.n_examples`
is checked against the view's trainable count (161,461) and refused otherwise, deliberately. The
smoke trains on `--subset` rows (256) by running `scmd.train.run.main` in a worker (`_train`) that
first wraps `scmd.train.v5e.V5eSource.from_host` — the one constructor both the flat source and
`TreeSource` call — so the source it returns draws from a seeded `--subset`-row sample of the train
universe (`random.Random(--subset-seed).sample`, sorted). Everything else is the shipped path: the
view and sidecar guards, the distractor pool (still the whole train universe), K-bucketing, the
config's `n_examples` check, provenance, the store, checkpoints, resume. The epoch is the subset's
(`IndexStream` wraps at 64 steps of a 2 x 2 batch), while the LR schedule keeps the config's
full-epoch length (warmup 10, so 100 steps run at ~peak LR). The subset's row ids and their sha are
written beside each run (`subset.json`). Not a property of any real run: nothing here is a gated
measurement and no `[m]` figure moves.

ISOLATION. A throwaway host `smokebox` (`<out>/cfg/hosts/smokebox.toml`, `SCMD_CONFIG_DIR` /
`SCMD_HOST`) whose `data_root` is `<out>/box`, holding SYMLINKS to the real view and sidecar, so the
metric store, the run directories and the checkpoints are the smoke's and no production record is
written — `tests/unit/test_train_tree_measure.py`'s testbox, on disk.

LEAN. At most `--jobs` (default 2, the grant) workers, each joining `treetrain.slice` under a 6 GB
cap — `tree_gold_control.bind_oracles`, the same binding the gold control uses. The verifier is
called as `v5e-verify` calls it (`v5e_verify.verify` on a `bound_rowcheck`), with the slice moved
from `scmdv5everify.slice` to the stage-2 grant's.

Accepted draws are NOT expected after 100 CPU steps of an 11M-parameter model; the smoke's pass
criteria are about the pipeline (`criteria` in `summary.json`), not about proving anything.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import importlib.util
import json
import os
import random
import signal
import socket
import statistics
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Mapping, Sequence

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

DATA = Path("/data/scmd")
SMOKE_ROOT = DATA / "scratch" / "tree-train" / "smoke"
VIEW = "corpus_v5e_ml_view"
SIDECAR_REL = Path("scratch") / "tree-train" / "sidecar"
RELEASE = DATA / "scratch" / "v5e" / "ml" / "release-b5"
POPULATION = REPO / "tests" / "fixtures" / "eval_populations_v5e.json"
HOST = "smokebox"
#: `scmd.train.ckpt._MODEL`: the model half of a checkpoint's flat tensor dict
MODEL_PREFIX = "model/"

PATHS: dict[str, dict[str, Any]] = {
    "tree": {"config": "configs/micro-tree.toml",
             "draws": {"sequential": ["--sampler", "tree", "--tree-policy", "sequential"],
                       "parallel": ["--sampler", "tree", "--tree-policy", "parallel"]}},
    "flat": {"config": "configs/micro-v5e-blockar.toml",
             "draws": {"l1seq": ["--syntax", "l1", "--steps", "512", "--max-take-per-step", "1",
                                 "--early-exit"]}},
}


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", file=sys.stderr, flush=True)


def wjson(p: Path, doc: Any) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False, default=str) + "\n",
                 encoding="utf-8")


def rjson(p: Path) -> Any:
    return json.loads(p.read_text(encoding="utf-8"))


def _load_tool(name: str) -> Any:
    key = f"_smoke_{name}"
    if key in sys.modules:
        return sys.modules[key]
    p = REPO / "tools" / "measure" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(key, p)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[key] = mod          # a dataclass resolves its module through sys.modules
    spec.loader.exec_module(mod)
    return mod


# ══ the throwaway host ═══════════════════════════════════════════════════════════════════════════
def make_box(out: Path) -> dict[str, str]:
    """`<out>/cfg/hosts/smokebox.toml` and `<out>/box` (symlinks to the real view and sidecar);
    returns the environment every subprocess and this process run under."""
    data = out / "box"
    d = out / "cfg" / "hosts"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{HOST}.toml").write_text(
        f'[host]\nname = "{HOST}"\nrole = "dev"\n'
        f'[paths]\ndata_root = "{data}"\n[lean]\nenabled = false\n'
        '[gpu]\nindex = 0\nname = "NVIDIA GeForce RTX 4090"\nvram_gb = 24\ntiers_allowed = []\n'
        f'lock_path = "{data / "locks" / "gpu0.lock"}"\n', encoding="utf-8")
    (data / "shards").mkdir(parents=True, exist_ok=True)
    (data / SIDECAR_REL).parent.mkdir(parents=True, exist_ok=True)
    for link, real in ((data / "shards" / VIEW, DATA / "shards" / VIEW),
                       (data / SIDECAR_REL, DATA / SIDECAR_REL)):
        if not link.is_symlink():
            link.symlink_to(real.resolve())
    env = {"SCMD_CONFIG_DIR": str(out / "cfg"), "SCMD_HOST": HOST, "PYTHONNOUSERSITE": "1",
           "CUDA_VISIBLE_DEVICES": ""}
    os.environ.update(env)
    return {**os.environ, **env}


def reuse_train(out: Path, prev: Path, paths: Sequence[str]) -> dict[str, Any]:
    """Seed a NEW smoke directory with an earlier smoke's training: its targets, each path's
    `train.json`, and run A's directory SYMLINKED into this box (its checkpoints are read, never
    written: `v5e-draw` only loads). Refuses to overwrite anything this directory already has, so a
    re-draw cannot silently mix two smokes' stages."""
    prev = prev.resolve()
    done: dict[str, Any] = {"from": str(prev), "paths": {}}
    for f in ("targets.json", "targets.txt"):
        dst = out / f
        if not dst.exists():
            dst.write_bytes((prev / f).read_bytes())
        elif dst.read_bytes() != (prev / f).read_bytes():
            raise SystemExit(f"{dst} differs from {prev / f}: not a re-draw of that smoke")
    for path in paths:
        tj = prev / path / "train.json"
        tr = rjson(tj)
        (out / path).mkdir(parents=True, exist_ok=True)
        if (out / path / "train.json").exists():
            if rjson(out / path / "train.json") != tr:
                raise SystemExit(f"{out / path / 'train.json'} is not {tj}")
        else:
            wjson(out / path / "train.json", tr)
        runs = out / "box" / "runs"
        runs.mkdir(parents=True, exist_ok=True)
        link = runs / tr["A_run"]
        if not link.is_symlink():
            link.symlink_to(prev / "box" / "runs" / tr["A_run"])
        done["paths"][path] = {"A_run": tr["A_run"], "train_json": str(tj),
                               "train_json_sha256": hashlib.sha256(tj.read_bytes()).hexdigest()}
    return done


# ══ (a) + (b): train, kill, resume ═══════════════════════════════════════════════════════════════
def _worker_argv(subset: int, subset_seed: int, subset_out: Path, run_args: Sequence[str]) -> list[str]:
    return [sys.executable, str(Path(__file__).resolve()), "_train", "--subset", str(subset),
            "--subset-seed", str(subset_seed), "--subset-out", str(subset_out), "--", *run_args]


def _records(box: Path, run_id: str) -> list[dict]:
    from scmd.train import metrics as M
    p = box / "runs" / run_id / "metrics.jsonl"
    return M.read_jsonl(p).records if p.exists() else []


def _steps(box: Path, run_id: str) -> dict[int, dict]:
    """step -> its LAST step row (a resumed run's JSONL keeps the dead process's rows too)."""
    out: dict[int, dict] = {}
    for r in _records(box, run_id):
        if r.get("kind") == "step":
            out[int(r["step"])] = r
    return out


def _run_id(p: Path, timeout_s: float = 3600) -> str:
    t0 = time.time()
    while not (p.exists() and p.read_text().strip()):
        if time.time() - t0 > timeout_s:
            raise SystemExit(f"{p} never appeared")
        time.sleep(1)
    return p.read_text().strip()


def train(pdir: Path, env: dict, config: str, a: argparse.Namespace) -> dict[str, Any]:
    import torch

    from scmd.train import ckpt as C

    box = Path(env["SCMD_CONFIG_DIR"]).parent / "box"
    N = int(a.steps)
    res: dict[str, Any] = {"config": config, "steps": N, "subset": a.subset, "subset_seed": a.subset_seed,
                           "kill_after": a.kill_after}
    # A — uninterrupted
    ra = pdir / "train" / "A"
    ra.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    with open(ra / "stderr.log", "w") as fh:
        rc = subprocess.run(_worker_argv(a.subset, a.subset_seed, ra / "subset.json",
                                         ["--config", config, "--steps", str(N),
                                          "--run-id-file", str(ra / "run_id")]),
                            cwd=REPO, env=env, stderr=fh, stdout=fh).returncode
    res["A_wall_s"] = round(time.time() - t0, 1)
    if rc != 0:
        raise SystemExit(f"train A exited {rc}: {ra / 'stderr.log'}")
    rid_a = (ra / "run_id").read_text().strip()
    # B — killed past --kill-after, then resumed
    rb = pdir / "train" / "B"
    rb.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    fh = open(rb / "stderr.log", "w")
    proc = subprocess.Popen(_worker_argv(a.subset, a.subset_seed, rb / "subset.json",
                                         ["--config", config, "--steps", str(N),
                                          "--run-id-file", str(rb / "run_id")]),
                            cwd=REPO, env=env, stderr=fh, stdout=fh)
    rid_b = _run_id(rb / "run_id")
    killed_at = None
    while proc.poll() is None:
        st = _steps(box, rid_b)
        if st and max(st) >= a.kill_after:
            killed_at = max(st)
            proc.send_signal(signal.SIGKILL)
            proc.wait()
            break
        time.sleep(0.5)
    fh.close()
    if killed_at is None:
        raise SystemExit(f"run B finished (rc {proc.returncode}) before step {a.kill_after}: nothing killed")
    stem = C.latest_valid(box / "runs" / rid_b / "ckpt")
    s = 0 if stem is None else int(C.load(stem).step)
    res.update({"B_killed_after_step": killed_at, "B_resume_from_step": s, "B_rc_kill": proc.returncode})
    with open(rb / "stderr.resume.log", "w") as fh:
        rc = subprocess.run(_worker_argv(a.subset, a.subset_seed, rb / "subset.resume.json",
                                         ["--config", config, "--resume", "--run-id", rid_b,
                                          "--steps", str(N - s)]),
                            cwd=REPO, env=env, stderr=fh, stdout=fh).returncode
    res["B_wall_s"] = round(time.time() - t0, 1)
    if rc != 0:
        raise SystemExit(f"train B resume exited {rc}: {rb / 'stderr.resume.log'}")
    # the comparison
    sa, sb = _steps(box, rid_a), _steps(box, rid_b)
    la = C.load(C.stem_for(box / "runs" / rid_a / "ckpt", N))
    lb = C.load(C.stem_for(box / "runs" / rid_b / "ckpt", N))
    keys_same = sorted(la.tensors) == sorted(lb.tensors)
    diff = [k for k in sorted(set(la.tensors) & set(lb.tensors))
            if not (la.tensors[k].dtype == lb.tensors[k].dtype and la.tensors[k].shape == lb.tensors[k].shape
                    and torch.equal(la.tensors[k], lb.tensors[k]))]
    pa = (box / "runs" / rid_a / "ckpt" / f"step_{N:08d}.pt")
    pb = (box / "runs" / rid_b / "ckpt" / f"step_{N:08d}.pt")
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()  # noqa: E731

    def model_hash(t: Mapping[str, Any]) -> str:
        h = hashlib.sha256()
        for k in sorted(t):
            if k.startswith(MODEL_PREFIX):
                h.update(k.encode())
                h.update(t[k].detach().reshape(-1).contiguous().numpy().tobytes())
        return h.hexdigest()

    loss_mismatch = [i for i in range(1, N + 1)
                     if i not in sa or i not in sb or sa[i]["loss"] != sb[i]["loss"]
                     or sa[i].get("grad_norm_preclip") != sb[i].get("grad_norm_preclip")]
    losses = [float(sa[i]["loss"]) for i in range(1, N + 1)]
    ms = [float(sa[i]["step_ms"]) for i in range(1, N + 1)]
    third = max(1, N // 3)
    res.update({
        "A_run": rid_a, "B_run": rid_b,
        "ckpt_tensor_keys_same": keys_same, "ckpt_n_tensors": len(la.tensors),
        "ckpt_tensors_differing": diff[:20], "ckpt_n_differing": len(diff),
        "ckpt_pt_sha_A": sha(pa), "ckpt_pt_sha_B": sha(pb), "ckpt_pt_identical": sha(pa) == sha(pb),
        "model_hash_A": model_hash(la.tensors), "model_hash_B": model_hash(lb.tensors),
        "loss_rows_compared": N, "loss_rows_mismatched": loss_mismatch[:20],
        "resume_bitwise": keys_same and not diff and not loss_mismatch,
        "loss": {"step1": losses[0], f"step{N // 2}": losses[N // 2 - 1], f"step{N}": losses[-1],
                 "all": losses, "finite": all(x == x and abs(x) != float("inf") for x in losses),
                 "mean_first_third": statistics.fmean(losses[:third]),
                 "mean_last_third": statistics.fmean(losses[-third:]),
                 "mean_first10": statistics.fmean(losses[:10]), "mean_last10": statistics.fmean(losses[-10:])},
        "ms_per_step": {"mean": round(statistics.fmean(ms), 1), "median": round(statistics.median(ms), 1),
                        "min": round(min(ms), 1), "max": round(max(ms), 1),
                        "mean_after_step5": round(statistics.fmean(ms[5:]), 1) if N > 5 else None},
        "epochs_seen": sorted({int(sa[i]["epoch"]) for i in sa}),
        "ptr_frac_gold_steps_nonzero": sum(1 for i in sa if (sa[i].get("ptr_frac_gold") or 0) > 0),
        "subset_sha": rjson(ra / "subset.json")["sha256"],
    })
    res["loss"]["falls_on_average"] = res["loss"]["mean_last_third"] < res["loss"]["mean_first_third"]
    return res


def _train_worker(argv: Sequence[str]) -> int:
    """`_train --subset N --subset-seed S --subset-out P -- <scmd.train.run argv>`: the override."""
    ap = argparse.ArgumentParser(prog="tree_micro _train")
    ap.add_argument("--subset", type=int, required=True)
    ap.add_argument("--subset-seed", type=int, required=True)
    ap.add_argument("--subset-out", required=True)
    ap.add_argument("rest", nargs=argparse.REMAINDER)
    a = ap.parse_args(argv)
    rest = a.rest[1:] if a.rest and a.rest[0] == "--" else a.rest
    from scmd.train import run as R
    from scmd.train import v5e as V

    orig = V.V5eSource.from_host.__func__

    def from_host(cls: Any, cfg: Any, spec: Any, **kw: Any) -> Any:
        src = orig(cls, cfg, spec, **kw)
        if src.universe is None:
            raise SystemExit("the subset override needs a split (a train universe)")
        pick = tuple(sorted(random.Random(int(a.subset_seed)).sample(sorted(src.universe), int(a.subset))))
        src.universe = pick
        src.n_examples = len(pick)
        src.info["smoke_subset"] = {"n": len(pick), "seed": int(a.subset_seed),
                                    "of": int(spec.n_examples)}
        wjson(Path(a.subset_out), {"n": len(pick), "seed": int(a.subset_seed), "of": int(spec.n_examples),
                                   "rows": list(pick),
                                   "sha256": hashlib.sha256(",".join(map(str, pick)).encode()).hexdigest()})
        return src

    V.V5eSource.from_host = classmethod(from_host)
    return R.main(rest)


# ══ targets ══════════════════════════════════════════════════════════════════════════════════════
def pick_targets(out: Path, n: int, seed: int) -> list[tuple[str, int]]:
    """`tree_gold_control.spread` over the committed population: the 8 targets
    `tree_gold_control.py --limit 8 --seed <seed>` picks, so the draws and the control share them."""
    p = out / "targets.json"
    if p.exists():
        return [tuple(x) for x in rjson(p)["targets"]]
    gc = _load_tool("tree_gold_control")
    from scmd.eval.v5e_cli import _layer
    from scmd.data.view.shard2 import Shard2
    pop = gc.population(POPULATION, "test1000")
    sh = Shard2(DATA / "shards" / VIEW, verify=False)
    layer = _layer(str(RELEASE), sh.manifest["view"]["database_id"])
    t = gc.spread(pop, n, layer.module_of, seed)
    wjson(p, {"targets": t, "seed": seed, "rule": "tools/measure/tree_gold_control.py spread",
              "modules": [layer.module_of(c) for _, c in t]})
    (out / "targets.txt").write_text("".join(k + "\n" for k, _ in t), encoding="utf-8")
    return t


# ══ (c): draws ═══════════════════════════════════════════════════════════════════════════════════
def draw(pdir: Path, env: dict, config: str, run_id: str, name: str, flags: Sequence[str],
         a: argparse.Namespace, *, gold: bool = False) -> dict[str, Any]:
    out = pdir / "draws" / name
    if (out / "manifest.json").exists():
        return rjson(out / "manifest.json")
    argv = [sys.executable, "-m", "scmd.eval.cli", "v5e-draw", "--config", config,
            "--population", str(POPULATION), "--targets-file", str(pdir.parent / "targets.txt"),
            "--release", str(RELEASE), "--out", str(out), "--device", "cpu", "--threads", str(a.threads)]
    argv += ["--gold"] if gold else ["--run", run_id, "--n", str(a.n), "--batch", str(a.n), *flags]
    if "--sampler" in flags:
        argv += ["--tree-sidecar", str(DATA / SIDECAR_REL)]
    pdir.joinpath("draws").mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    with open(pdir / "draws" / f"{name}.stderr.log", "w") as fh:
        rc = subprocess.run(argv, cwd=REPO, env=env, stderr=fh, stdout=fh).returncode
    if rc != 0:
        raise SystemExit(f"v5e-draw {name} exited {rc}: {pdir / 'draws' / f'{name}.stderr.log'}")
    man = rjson(out / "manifest.json")
    man["_driver_wall_s"] = round(time.time() - t0, 1)
    wjson(out / "manifest.json", man)
    return man


def read_draws(job: Path) -> list[dict]:
    from scmd.eval.v5e_draw import read_draws as rd
    return list(rd(job / "draws.jsonl"))


# ══ (d): render -> tree_print -> verify ══════════════════════════════════════════════════════════
class Oracles:
    """The two scmd-bench checkouts bound as `tree_gold_control.bind_oracles` binds them."""

    def __init__(self, jobs: int) -> None:
        gc = _load_tool("tree_gold_control")
        ap = argparse.ArgumentParser()
        gc.add_oracle_args(ap)
        self.args = ap.parse_args(["--jobs", str(jobs), "--no-reparse"])
        self.b = gc.bind_oracles(self.args)
        self.binaries = gc.binaries(self.b)


def _layer_src(config: str) -> tuple[Any, Any, Any, Any]:
    from scmd.common.paths import load_host_config
    from scmd.eval import v5e_draw as D
    from scmd.eval.v5e_cli import _layer
    from scmd.train.run import RunSpec
    from scmd.train.v5e import V5eSource

    src = V5eSource.from_host(load_host_config(), RunSpec.load(REPO / config, []))
    layer = _layer(str(RELEASE), src.shard.manifest["view"]["database_id"])
    tok, _ = D.view_tokenizer(src.shard)
    return src, layer, tok, D.bare_resolvers(layer)


def _target(layer: Any, key: str, c: int) -> Any:
    from scmd.lean.v5e_verify import Target
    return Target(key, int(c), layer.module_of(int(c)), tuple((str(k), p) for k, p in layer.parts(int(c))))


def print_tree_jobs(pdir: Path, jobs: Mapping[str, Path], orc: Oracles, config: str) -> dict[str, Any]:
    """Every `ok` tree of every job rendered and printed in ONE `print_trees` pass (a module is
    elaborated once per call); each job's draws rewritten with `text` / `proof_sha` (printed) or a
    `decode_error` (`render_error:…`, `tree_print_failed:<status>`, or the sampler's status) into
    `<pdir>/printed/<job>/`. Returns the pass's summary."""
    from scmd.data.tree import render
    from scmd.data.tree.shard import TreeShard
    from scmd.eval import v5e_draw as D
    from scmd.lean import tree_print as TP
    from scmd.lean.v5e_verify import proof_sha

    done = pdir / "printed" / "prints.jsonl.meta.json"
    if done.exists():
        return rjson(done)
    src, layer, tok, bare_of = _layer_src(config)
    vocab = TreeShard(DATA / SIDECAR_REL, view=src.shard).vocab
    va = src.asm
    lay = src.layout
    t0 = time.time()
    recs: dict[str, list[dict]] = {}
    items: list[Any] = []
    where: list[tuple[str, int]] = []
    render_ms: list[float] = []
    for name, job in jobs.items():
        man = rjson(job / "manifest.json")
        load_seed, load_epoch = int(man["draw"]["load_seed"]), int(man["draw"]["load_epoch"])
        rs = read_draws(job)
        recs[name] = rs
        for i, r in enumerate(rs):
            if r.get("tree_status") != "ok":
                continue
            # names from the RECORD (`v5e_draw.tree_names`), the re-assembly at the manifest's load
            # only CHECKED against it: a record that cannot name its pointers, or a re-assembly
            # that disagrees with it (another epoch), is refused rather than printed
            a = va.assemble(int(r["row"]), seed=load_seed, epoch=load_epoch)
            c = int(r["c"])
            names = D.tree_names(r, layout=lay, self_id=va.self_id, name_parts=layer.parts,
                                 bare=bare_of(c), manifest=man, reassembled=a)
            t1 = time.time()
            try:
                tree = render.to_lean_json(render.to_plain(SimpleNamespace(**r["tree"]), vocab, tok=tok,
                                                           names=names))
            except Exception as e:  # noqa: BLE001 — a tree the renderer refuses is a counted failure
                r["decode_error"] = f"render_error:{type(e).__name__}: {str(e)[:160]}"
                continue
            finally:
                render_ms.append((time.time() - t1) * 1000)
            items.append(TP.PrintItem((name, i), _target(layer, r["target"], c), tree))
            where.append((name, i))
    pres = TP.print_trees(items, check=orc.b["print_check"], progress=log) if items else None
    for j, (name, i) in enumerate(where):
        p = pres.for_item(j)
        r = recs[name][i]
        r["tree_print"] = p.status
        r["eq_p"] = p.eq_p
        if p.failure:
            r["decode_error"] = p.failure
        else:
            r["text"] = p.printed
            r["proof_sha"] = proof_sha(p.printed)
    for name, rs in recs.items():
        o = pdir / "printed" / name
        o.mkdir(parents=True, exist_ok=True)
        (o / "draws.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n"
                                               for r in rs), encoding="utf-8")
        man = rjson(jobs[name] / "manifest.json")
        man["printed_by"] = "tools/smoke/tree_micro.py print_tree_jobs (render -> tree_print)"
        wjson(o / "manifest.json", man)
    summary = {"n_trees_ok": len(items) + sum(1 for rs in recs.values() for r in rs
                                              if str(r.get("decode_error") or "").startswith("render_error")),
               "n_render_error": sum(1 for rs in recs.values() for r in rs
                                     if str(r.get("decode_error") or "").startswith("render_error")),
               "render_ms_mean": round(statistics.fmean(render_ms), 2) if render_ms else None,
               "wall_s": round(time.time() - t0, 1)}
    if pres is not None:
        TP.write_prints(pdir / "printed" / "prints.jsonl", pres, pins=orc.b["tp_pins"].as_dict(), extra=summary)
    else:
        wjson(done, {**summary, "status": {}, "note": "no ok tree to print"})
    return rjson(done)


def verify_jobs(pdir: Path, jobs: Mapping[str, Path], orc: Oracles, config: str) -> dict[str, Any]:
    """Every decodable text of every job kernel-checked in ONE `v5e_verify.verify` pass, written to
    `<pdir>/verdicts.jsonl` (+ meta)."""
    from scmd.lean import v5e_verify as VV

    vf = pdir / "verdicts.jsonl"
    if Path(str(vf) + ".meta.json").exists():
        return rjson(Path(str(vf) + ".meta.json"))
    _, layer, _, _ = _layer_src(config)
    cands = []
    for job in jobs.values():
        for r in read_draws(job):
            if r.get("text") is not None and r.get("decode_error") is None:
                cands.append((_target(layer, r["target"], int(r["c"])), r["text"]))
    vcheck_fn = orc.b["verify_fn"]
    res = vcheck_fn(cands)
    res.cpu["workers_s"] = None  # the workers joined treetrain.slice, a shared slice: unmeasured
    VV.write_verdicts(vf, res, orc.b["v_pins"].as_dict(),
                      extra={"jobs": {k: str(v) for k, v in jobs.items()}, "host": socket.gethostname(),
                             "slice": orc.args.slice, "s_per_unique": round(res.wall_s / max(1, res.n_unique), 3)})
    return rjson(Path(str(vf) + ".meta.json"))


# ══ (e) + (f): score and classify ════════════════════════════════════════════════════════════════
def score(pdir: Path, jobs: Mapping[str, Path], n: int, env: dict) -> dict[str, Any]:
    """(e) `v5e_score.join` + Codex pass@k at every k < n, and (f) every draw's class through
    `tools/measure/x064_m0.py classify` (its CLI, one subprocess per job), joined back here."""
    from scmd.eval.passk import pass_at_k
    from scmd.eval.v5e_score import join

    vrecs = {}
    vf = pdir / "verdicts.jsonl"
    if vf.exists():
        for line in vf.read_text(encoding="utf-8").splitlines():
            if line.strip():
                o = json.loads(line)
                vrecs[(o["target"], o["proof_sha"])] = o
    vmap = {k: v["verdict"] for k, v in vrecs.items()}
    out: dict[str, Any] = {}
    for name, job in jobs.items():
        rs = read_draws(job)
        per, cnt = join(rs, vmap)
        # k < n per target (the estimator refuses n <= k); a gold job has n = 1 and gets none
        n_min = min((len(v) for v in per.values()), default=0)
        ks = [k for k in (1, 2, 3, 8, 16, 32) if k < min(n, n_min)]
        pk = {f"pass@{k}": statistics.fmean(pass_at_k(len(v), v.count("accepted"), k) for v in per.values())
              for k in ks}
        cf = pdir / f"classes.{name}.jsonl"
        argv = [sys.executable, str(REPO / "tools" / "measure" / "x064_m0.py"), "classify",
                "--draws", str(job), "--out", str(cf)] + (["--verdicts", str(vf)] if vf.exists() else [])
        with open(pdir / f"classes.{name}.stdout.json", "w") as fh:
            rc = subprocess.run(argv, cwd=REPO, env=env, stdout=fh).returncode
        if rc != 0:
            raise SystemExit(f"x064_m0.py classify exited {rc} on {job}")
        got = [json.loads(x) for x in cf.read_text(encoding="utf-8").splitlines() if x.strip()]
        if [(g["target"], g["draw"]) for g in got] != [(r["target"], r["draw"]) for r in rs]:
            raise SystemExit(f"{cf}: the classes are not one per draw, in draw order")
        classes = [g["class"] for g in got]
        with open(pdir / f"draw_detail.{name}.jsonl", "w", encoding="utf-8") as fh:
            for r, c in zip(rs, classes):
                fh.write(json.dumps({"target": r["target"], "draw": r["draw"], "class": c,
                                     "tree_status": r.get("tree_status"), "tree_steps": r.get("tree_steps"),
                                     "n_real": r.get("n_real"), "decode_error": r.get("decode_error"),
                                     "text": r.get("text"),
                                     "reason": (vrecs.get((r["target"], r.get("proof_sha"))) or {}).get("reason")},
                                    ensure_ascii=False, sort_keys=True) + "\n")
        out[name] = {"n_draws": len(rs), "n_targets": len(per), "join_counts": dict(cnt), **pk,
                     "classes": dict(collections.Counter(classes)), "n_classified": len(classes),
                     "tree_statuses": dict(collections.Counter(r.get("tree_status") for r in rs
                                                               if "tree_status" in r)) or None,
                     "accepted": sum(1 for c in classes if c == "accepted")}
    return out


# ══ the positive controls ════════════════════════════════════════════════════════════════════════
def tree_gold_control(pdir: Path, env: dict, config: str, n: int, seed: int, jobs: int) -> dict[str, Any]:
    out = pdir / "gold-control"
    if (out / "control.json").exists():
        return rjson(out / "control.json")
    argv = [sys.executable, str(REPO / "tools" / "measure" / "tree_gold_control.py"), "--source", "sidecar",
            "--sidecar", str(DATA / SIDECAR_REL), "--config", str(REPO / config), "--limit", str(n),
            "--seed", str(seed), "--jobs", str(jobs), "--release", str(RELEASE), "--out", str(out)]
    with open(pdir / "gold-control.stderr.log", "w") as fh:
        rc = subprocess.run(argv, cwd=REPO, env=env, stderr=fh, stdout=fh).returncode
    if rc != 0:
        raise SystemExit(f"tree_gold_control exited {rc}: {pdir / 'gold-control.stderr.log'}")
    return rjson(out / "control.json")


# ══ a path ═══════════════════════════════════════════════════════════════════════════════════════
def run_path(path: str, out: Path, env: dict, targets: Sequence[tuple[str, int]], a: argparse.Namespace,
             orc: Oracles | None) -> dict[str, Any]:
    spec = PATHS[path]
    pdir = out / path
    pdir.mkdir(parents=True, exist_ok=True)
    config = spec["config"]
    res: dict[str, Any] = {"config": config}
    # (a) + (b)
    tj = pdir / "train.json"
    if not tj.exists():
        log(f"{path}: train A ({a.steps} steps) and B (kill past {a.kill_after}, resume)")
        wjson(tj, train(pdir, env, config, a))
    res["train"] = tr = rjson(tj)
    log(f"{path}: resume_bitwise={tr['resume_bitwise']} loss {tr['loss']['step1']:.4f} -> "
        f"{tr['loss'][f'step{a.steps}']:.4f}  ms/step {tr['ms_per_step']['mean']}")
    # (c)
    jobs: dict[str, Path] = {}
    res["draws"] = {}
    for name, flags in spec["draws"].items():
        log(f"{path}: draw {name}")
        man = draw(pdir, env, config, tr["A_run"], name, flags, a)
        jobs[name] = pdir / "draws" / name
        res["draws"][name] = {k: man.get(k) for k in ("n_candidates", "n_targets", "decode_errors", "wall_s",
                                                      "s_per_candidate", "draw_identity", "sampler",
                                                      "tree_statuses", "_driver_wall_s")}
    if path == "flat":
        log("flat: gold texts (the flat positive control)")
        man = draw(pdir, env, config, "", "gold", [], a, gold=True)
        jobs["gold"] = pdir / "draws" / "gold"
        res["draws"]["gold"] = {k: man.get(k) for k in ("n_targets", "gold", "wall_s")}
    if orc is None:
        res["lean"] = "skipped (--no-lean)"
        return res
    # (d)
    if path == "tree":
        log("tree: render -> tree_print")
        res["print"] = print_tree_jobs(pdir, jobs, orc, config)
        vjobs = {name: pdir / "printed" / name for name in jobs}
    else:
        vjobs = jobs
    log(f"{path}: kernel verify")
    res["verify"] = {k: v for k, v in verify_jobs(pdir, vjobs, orc, config).items() if k != "summaries"}
    # (e) + (f)
    res["score"] = score(pdir, vjobs, a.n, env)
    if path == "tree":
        log("tree: the gold positive control")
        gc = tree_gold_control(pdir, env, config, len(targets), a.target_seed, a.jobs)
        res["gold_control"] = {k: gc.get(k) for k in ("n_targets", "accepted", "accepted_rate", "pass",
                                                      "tree_print_failed", "classes", "eq_p", "wall_s")}
        res["gold_control"]["targets_match"] = sorted(r["target"] for r in
                                                      map(json.loads, (pdir / "gold-control" / "rows.jsonl")
                                                          .read_text().splitlines())) \
            == sorted(k for k, _ in targets)
    return res


def criteria(path: str, r: Mapping[str, Any], n_targets: int, n: int) -> dict[str, Any]:
    tr = r["train"]
    c: dict[str, Any] = {
        "loss_finite": tr["loss"]["finite"],
        "loss_falls_on_average": tr["loss"]["falls_on_average"],
        "resume_bitwise": tr["resume_bitwise"],
    }
    draw_jobs = [k for k in r["draws"] if k != "gold"]
    c["every_draw_job_complete"] = all(r["draws"][k]["n_candidates"] == n_targets * n for k in draw_jobs)
    if "score" in r:
        sc = r["score"]
        c["every_draw_classified"] = all(sc[k]["n_classified"] == sc[k]["n_draws"] == n_targets * n
                                         and "unverified" not in sc[k]["classes"] for k in draw_jobs)
        if path == "tree":
            st = collections.Counter()
            for k in draw_jobs:
                st.update(sc[k]["tree_statuses"] or {})
            c["illegal_zero"] = st.get("illegal", 0) == 0
            c["canvas_overflow_zero"] = st.get("canvas_overflow", 0) == 0
            # the render-safe sampler (tt3/fix): every `ok` tree the renderer can write
            c["render_error_zero"] = int((r.get("print") or {}).get("n_render_error", 0)) == 0
            g = r.get("gold_control") or {}
            c["gold_positive_control"] = f"{g.get('accepted')}/{g.get('n_targets')}"
            c["gold_positive_control_pass"] = g.get("accepted") == n_targets and bool(g.get("targets_match"))
        else:
            c["gold_positive_control"] = f"{sc['gold']['accepted']}/{sc['gold']['n_draws']}"
            c["gold_positive_control_pass"] = sc["gold"]["accepted"] == n_targets
    c["all_pass"] = all(v for k, v in c.items() if isinstance(v, bool))
    return c


def main(argv: Sequence[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "_train":
        return _train_worker(argv[1:])
    ap = argparse.ArgumentParser(prog="tools/smoke/tree_micro.py", description=__doc__.split("\n")[0])
    ap.add_argument("--path", default="tree,flat", help="tree, flat, or both (comma-separated)")
    ap.add_argument("--out", default="", help=f"default {SMOKE_ROOT}/<UTC stamp>")
    ap.add_argument("--steps", type=int, default=100)
    ap.add_argument("--subset", type=int, default=256)
    ap.add_argument("--subset-seed", type=int, default=20261012)
    ap.add_argument("--kill-after", type=int, default=52, help="SIGKILL run B once its record passes this step")
    ap.add_argument("--targets", type=int, default=8)
    ap.add_argument("--target-seed", type=int, default=20261012, help="tree_gold_control.py's --seed default")
    ap.add_argument("--n", type=int, default=4, help="draws per target")
    ap.add_argument("--threads", type=int, default=12)
    ap.add_argument("--jobs", type=int, default=2, help="Lean workers (the grant: <= 2)")
    ap.add_argument("--no-lean", action="store_true", help="stop after the draws")
    ap.add_argument("--reuse-train", default="",
                    help="an earlier smoke directory: re-draw from ITS trained checkpoint (its "
                         "targets and train.json), into a new --out")
    a = ap.parse_args(argv)
    if not 0 < a.kill_after < a.steps:
        raise SystemExit("--kill-after must fall inside the run")
    out = Path(a.out) if a.out else SMOKE_ROOT / time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    out.mkdir(parents=True, exist_ok=True)
    env = make_box(out)
    t0 = time.time()
    reused = None
    if a.reuse_train:
        if Path(a.reuse_train).resolve() == out.resolve():
            raise SystemExit("--reuse-train names the --out directory itself")
        reused = reuse_train(out, Path(a.reuse_train),
                             [p.strip() for p in a.path.split(",") if p.strip()])
    targets = pick_targets(out, a.targets, a.target_seed)
    log(f"smoke -> {out}; targets {[k for k, _ in targets]}")
    orc = None if a.no_lean else Oracles(a.jobs)
    summary_p = out / "summary.json"
    summary = rjson(summary_p) if summary_p.exists() else {}
    summary.update({"host": socket.gethostname(), "out": str(out), "argv": argv,
                    "git_head": subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True,
                                               text=True).stdout.strip(),
                    "git_dirty": bool(subprocess.run(["git", "status", "--porcelain"], cwd=REPO,
                                                     capture_output=True, text=True).stdout.strip()),
                    "cpu_affinity": sorted(os.sched_getaffinity(0)), "targets": targets,
                    "accepted_draws_expected": "no: 100 CPU steps of an 11M-parameter model; the criteria "
                                               "are about the pipeline"})
    if reused is not None:
        summary["reused_train"] = reused
    if orc is not None:
        summary["lean"] = {"binaries": orc.binaries, "jobs": a.jobs, "slice": orc.args.slice,
                           "cap_gb": orc.args.cap_gb}
    for path in [p.strip() for p in a.path.split(",") if p.strip()]:
        r = run_path(path, out, env, targets, a, orc)
        r["criteria"] = criteria(path, r, len(targets), a.n)
        summary.setdefault("paths", {})[path] = r
        wjson(summary_p, summary)
        log(f"{path}: criteria {r['criteria']}")
    summary["wall_s"] = round(time.time() - t0, 1)
    wjson(summary_p, summary)
    ok = all(p["criteria"]["all_pass"] for p in summary["paths"].values())
    log(f"{'PASS' if ok else 'FAIL'} -> {summary_p}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
