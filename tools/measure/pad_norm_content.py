"""`pad_norm = "content"` — the clip-rescale measurement A2 is pre-registered from (V6 generation 1).

    python tools/measure/pad_norm_content.py --run <trunk-or-control run> --config configs/<arm>.toml \
        [--step N] --pad-weight 0.1 --n-steps 32 --device cuda
    python tools/measure/pad_norm_content.py --write-config <that record>.json [--force]

It writes `$data_root/data/grad_diag/<run>/pad_norm_content.step_<n>.json` (or `--out`) and prints
the headline. It writes no stage report; its record carries ONE gate-shaped row, `A2_RATIO_KEY`
(`train.a2_clip_ratio_median`, the median `D_base / D_content` of the run checkpoint it read), which
the v6 draft block (`doc/v6-gates-draft-2026-10-19.toml`) requires under ruling R8: A2's `clip_norm`
is `1.0 x` that ratio, measured on an A0 trunk checkpoint BEFORE A2 launches.

WHAT IT MEASURES (`scmd.eval.graddiag.content_norm_report`). Under `pad_norm = "content"` the loss
is `Σ_all cw·(1/t)·CE / Σ_{content+pointer} (1/t)` — the numerator is `base`'s, the denominator
keeps only content and pointer positions (`scmd.model.objective.PAD_NORMS`). Per sampled STEP
(`--accum` micro-batches of `--micro` rows, the unit `Trainer.run_step` clips): `D_base`,
`D_content`, their ratio, and the pre-clip gradient norm `‖Σ_m ∇S_m‖ / Σ_m D_m` under both norms.
The headline is the MEDIAN ratio over steps and the two median norms.

**A2 MUST NOT LAUNCH BEFORE THIS HAS BEEN MEASURED ON ITS TRUNK / CONTROL CHECKPOINT.** Content is
a minority of the base denominator, so the norm `clip_norm` reads grows by `D_base / D_content` and
`clip_norm = 1.0` fires on most steps — a silent learning-rate change wearing a loss-normalisation's
name (the same hazard `weighted` carries at a 5x scale). The ratio is a property of the CANVAS, and
`len_bucket` sizes the canvas per micro-batch, so it depends on `micro_batch`: on real v6 encode-view
rows (CPU, no checkpoint needed for the ratio) the median was ~5.0 at the arms' 8 x 8, ~6.4 at 16 x 4
and ~8.8 on the full unbucketed 512 canvas (64 x 1, content ~11.7% — the "~11-12% / ~7x" this said
before; WP-M V06-02). So the tool measures at the config's `micro_batch` x `accum_steps` and refuses a
`--micro` / `--accum` that differs: another geometry is another arm's ratio. The deck (`doc/v6beta-arms-2026-10-19.md` r3, decision 4 of
`doc/v6-gen1-implementation-2026-10-19.md`) pre-registers EITHER a `clip_norm` scaled by the median
`D_base / D_content` reported here OR a measured decision to keep 1.0 — before the arm's first step,
with this file's JSON as the evidence.

RAW weights, never EMA: the gradient the optimiser sees belongs to the raw weights. The objective is
the arm's DEFAULT weighting (`inv_t`, no class weight) with the config's `eos_terminator`, so the
classes are the arm's; the pad weight is the scheme's.

THE RATIO DOES NOT READ THE WEIGHTS (checked 2026-10-25, WP-P2; pinned by
`test_measure_grad_diagnostics.py::test_the_content_norm_ratio_is_a_property_of_the_labels_and_the_noise_draw_not_the_weights`).
`D_base` and `D_content` are sums of `1/t` over the MASKED positions (`graddiag.Scheme.weights`),
selected by the GOLD labels' classes (`position_classes(y0, proof_mask, output_vocab(cfg))`) and
weighted by the corruption's `t`; the logits never enter either. So the ratio is a function of the
batches (rows, canvas, the epoch they were assembled at), the noise draw and the tier's vocabulary
boundary — not of the checkpoint's weights. What the checkpoint DOES feed is the noise seed
(`--seed + step`) and the assembly epoch (`set_epoch(meta.epoch)`), so two checkpoints of one run
give slightly different ratios through the draw, not through training. R8's "measured on an A0
trunk checkpoint" therefore pins a reproducible draw, not a trained property; the two pre-clip NORMS
are the part that does read the weights.

`--write-config` (WP-P2, 2026-10-25) turns a record into A2's config: `configs/
pilot40m-v6-contentnorm.toml` = `include = "pilot40m-v6-none.toml"` + `run.tier` +
`objective.pad_norm = "content"` + `optim.clip_norm = a2_clip_norm_base x the median ratio`, and
copies the record BYTE FOR BYTE to `config/measurements/a2_clip_ratio.json`, which the header cites
with its sha256 and the run/step measured. `check_contentnorm_config` is the guard a committed
`-contentnorm` config is held to (`test_measure_pad_norm_content.py`).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import re
import sys
import time
import tomllib
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


#: Ruling R8 (2026-10-20): the measured ratio A2's clip is rescaled by, as a gate-shaped row.
A2_RATIO_KEY = "train.a2_clip_ratio_median"


def a2_ratio_row(rec: dict[str, Any]) -> dict[str, Any]:
    """The record's `train.a2_clip_ratio_median` row: the median `D_base / D_content` over the
    sampled steps (None when no step had content), `report` — the draft pre-registers what it is FOR
    (`a2_clip_norm_rule`), not a bound on it."""
    ratio = rec.get("median_ratio_d_base_over_d_content")
    return {"key": A2_RATIO_KEY, "measured": ratio, "verdict": "report" if ratio is not None else "fail",
            "source": (f"[m] tools/measure/pad_norm_content.py on run {rec.get('run')} step {rec.get('step')} "
                       f"({rec.get('host')}): median D_base/D_content over {rec.get('n_steps', '?')} sampled "
                       f"steps; A2's clip_norm = {rec.get('clip_norm')} x this = "
                       f"{rec.get('clip_norm_rescaled_by_median_ratio')} (ruling R8)")}


#: A2's run tier and the file `--write-config` writes (X-086). A0's config is what it includes.
A2_TIER = "pilot40m-v6-contentnorm"
A0_CONFIG = "pilot40m-v6-none.toml"
#: Where the record is committed, relative to the repo root, and the draft whose `[S50.thresholds]`
#: carries `a2_clip_norm_base` (R8: "1.0 x median D_base/D_content").
A2_RECORD = "config/measurements/a2_clip_ratio.json"
DRAFT = "doc/v6-gates-draft-2026-10-19.toml"
DRAFT_STAGE = "S50"
#: The one header line a machine reads back (`check_contentnorm_config`).
_RECORD_LINE = re.compile(r"^# a2-record: (\S+) sha256=([0-9a-f]{64}) run=(\S+) step=(\d+)$", re.MULTILINE)
#: The resolved keys A2 may differ from A0 in — no more (R8's arm is A0 with the denominator moved
#: and the clip rescaled to match; its tier names it).
A2_DIFF = ("objective.pad_norm", "optim.clip_norm", "run.tier")
_REPO = Path(__file__).resolve().parents[2]


def _a2_base(repo: Path) -> float:
    draft = tomllib.loads((repo / DRAFT).read_text(encoding="utf-8"))
    try:
        return float(draft[DRAFT_STAGE]["thresholds"]["a2_clip_norm_base"])
    except KeyError as exc:
        raise SystemExit(f"{repo / DRAFT}: [{DRAFT_STAGE}.thresholds] carries no a2_clip_norm_base "
                         f"({exc}); R8's clip rule has no base to multiply") from exc


def _check_record(rec: dict[str, Any], *, repo: Path) -> tuple[float, float]:
    """`(base, ratio)` of a record that IS R8's measurement, or a named refusal: measured on A0's
    config at A0's geometry and pad weight, under A0's clip (= the draft's base), with a ratio."""
    from scmd.train.run import RunSpec

    a0 = RunSpec.load(repo / "configs" / A0_CONFIG, ())
    base = _a2_base(repo)
    ratio = rec.get("median_ratio_d_base_over_d_content")
    if ratio is None or not math.isfinite(float(ratio)) or float(ratio) <= 0.0:
        raise SystemExit(f"the record has no median D_base/D_content ({ratio!r}): no sampled step had "
                         "content, so there is no ratio to rescale A2's clip by (R8)")
    if Path(str(rec.get("config", ""))).name != A0_CONFIG:
        raise SystemExit(f"the record was measured under {rec.get('config')!r}; R8's ratio is the A0 "
                         f"trunk's ({A0_CONFIG}), the arm A2 includes")
    geo = (int(rec.get("micro", 0)), int(rec.get("accum", 0)))
    if geo != (a0.micro_batch, a0.accum_steps):
        raise SystemExit(f"the record was measured at {geo[0]} x {geo[1]} and A0 trains at "
                         f"{a0.micro_batch} x {a0.accum_steps}: len_bucket sizes the canvas per "
                         "micro-batch, so this is another geometry's ratio (WP-M V06-02)")
    if float(rec.get("pad_weight", float("nan"))) != a0.pad_weight:
        raise SystemExit(f"the record's pad_weight {rec.get('pad_weight')!r} is not A0's "
                         f"{a0.pad_weight}: A2 trains under A0's tail weight")
    if float(rec.get("clip_norm", float("nan"))) != base or a0.clip_norm != base:
        raise SystemExit(f"the record's clip_norm {rec.get('clip_norm')!r} / A0's {a0.clip_norm} is "
                         f"not the draft's a2_clip_norm_base {base}: R8 rescales A0's clip, and the "
                         "three must agree")
    return base, float(ratio)


def _render(*, base: float, ratio: float, clip: float, rec: dict[str, Any], sha: str) -> str:
    return f"""# X-086, arm A2 — `pad_norm = "content"` on A0 (`doc/v6beta-arms-2026-10-19.md` r4; ruling R8).
# WRITTEN by `tools/measure/pad_norm_content.py --write-config`, never by hand: to change it,
# re-measure and re-write. A0 (`{A0_CONFIG}`, included) with the loss denominator over
# content and pointer positions only, and the gradient clip rescaled so it bites where A0's does:
#     clip_norm = a2_clip_norm_base  {base!r}  ([{DRAFT_STAGE}.thresholds], {DRAFT})
#               x median D_base / D_content  {ratio!r}  (train.a2_clip_ratio_median)
#               = {clip!r}
# Measured on run {rec.get("run")} step {rec.get("step")} (epoch {rec.get("epoch")}) on {rec.get("host")}:
# {rec.get("n_steps")} sampled steps at {rec.get("micro")} x {rec.get("accum")}, pad_weight {rec.get("pad_weight")}, seed {rec.get("seed")}.
# The ratio reads the labels and the noise draw, not the weights (the tool's docstring).
# The record is committed beside this file, byte for byte:
# a2-record: {A2_RECORD} sha256={sha} run={rec.get("run")} step={int(rec.get("step", -1))}
# The resolved diff against A0 is exactly {", ".join(A2_DIFF)}
# (`check_contentnorm_config`, `tests/unit/test_measure_pad_norm_content.py`).

include = "{A0_CONFIG}"

[run]
tier = "{A2_TIER}"

[objective]
pad_norm = "content"

[optim]
clip_norm = {clip!r}
"""


def write_config(record: str | Path, *, repo: str | Path = _REPO, force: bool = False
                 ) -> tuple[Path, Path]:
    """R8 / X-086: A2's config from a measurement record. Returns `(config, committed record)`.

    Refuses (SystemExit, by name) a record that is not R8's measurement (`_check_record`), and an
    existing destination unless `force`; validates what it wrote with `check_contentnorm_config`
    before returning, so the writer and the guard cannot disagree."""
    repo, src = Path(repo), Path(record)
    raw = src.read_bytes()
    rec = json.loads(raw)
    base, ratio = _check_record(rec, repo=repo)
    clip = base * ratio
    cfg_path = repo / "configs" / f"{A2_TIER}.toml"
    rec_path = repo / A2_RECORD
    for p in (cfg_path, rec_path):
        if p.exists() and not force:
            raise SystemExit(f"{p} exists; A2's config is written once from one measurement. Pass "
                             "--force to replace it (and say why in the commit)")
    rec_path.parent.mkdir(parents=True, exist_ok=True)
    rec_path.write_bytes(raw)
    sha = hashlib.sha256(raw).hexdigest()
    cfg_path.write_text(_render(base=base, ratio=ratio, clip=clip, rec=rec, sha=sha), encoding="utf-8")
    check_contentnorm_config(cfg_path, repo=repo)
    return cfg_path, rec_path


def _flat(d: dict[str, Any], pre: str = "") -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in d.items():
        out.update(_flat(v, f"{pre}{k}.") if isinstance(v, dict) else {f"{pre}{k}": v})
    return out


def check_contentnorm_config(path: str | Path, *, repo: str | Path = _REPO) -> dict[str, Any]:
    """The guard a committed `configs/*-contentnorm.toml` is held to (R8): its header cites a
    committed record whose sha256 matches and whose run/step it names; that record is R8's
    measurement; `clip_norm == a2_clip_norm_base x ratio` EXACTLY; and its resolved diff against A0
    is exactly `A2_DIFF`. Returns the facts it checked; refuses by name."""
    from scmd.train.run import RunSpec

    path, repo = Path(path), Path(repo)
    text = path.read_text(encoding="utf-8")
    hits = _RECORD_LINE.findall(text)
    if len(hits) != 1:
        raise SystemExit(f"{path}: {len(hits)} `# a2-record:` header lines; exactly one names the "
                         "committed measurement this config was written from")
    rel, sha, run, step = hits[0]
    rec_path = repo / rel
    if not rec_path.is_file():
        raise SystemExit(f"{path}: the cited record {rel} is not committed")
    raw = rec_path.read_bytes()
    got = hashlib.sha256(raw).hexdigest()
    if got != sha:
        raise SystemExit(f"{path}: {rel} has sha256 {got}, the header cites {sha} — the record moved "
                         "after the config was written; re-write the config from it")
    rec = json.loads(raw)
    if (str(rec.get("run")), int(rec.get("step", -1))) != (run, int(step)):
        raise SystemExit(f"{path}: the header names run {run} step {step}, the record "
                         f"{rec.get('run')} step {rec.get('step')}")
    base, ratio = _check_record(rec, repo=repo)
    a0 = RunSpec.load(repo / "configs" / A0_CONFIG, ())
    a2 = RunSpec.load(path, ())
    if a2.clip_norm != base * ratio:
        raise SystemExit(f"{path}: optim.clip_norm = {a2.clip_norm!r}, and R8's rule gives "
                         f"{base!r} x {ratio!r} = {base * ratio!r}")
    x, y = _flat(a0.resolved), _flat(a2.resolved)
    diff = sorted(k for k in set(x) | set(y) if x.get(k) != y.get(k))
    if diff != sorted(A2_DIFF) or (a2.tier, a2.pad_norm) != (A2_TIER, "content"):
        raise SystemExit(f"{path}: the resolved diff against {A0_CONFIG} is {diff} (tier "
                         f"{a2.tier!r}, pad_norm {a2.pad_norm!r}); A2 is A0 with exactly "
                         f"{list(A2_DIFF)}")
    return {"record": rel, "sha256": sha, "run": run, "step": int(step), "base": base,
            "ratio": ratio, "clip_norm": a2.clip_norm}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", default="")
    ap.add_argument("--config", default="")
    ap.add_argument("--write-config", default="", metavar="RECORD",
                    help="write configs/pilot40m-v6-contentnorm.toml from this record (R8) and "
                         "commit the record to config/measurements/; measures nothing")
    ap.add_argument("--repo", default=str(_REPO), help="the tree --write-config writes into")
    ap.add_argument("--force", action="store_true", help="--write-config: replace existing files")
    ap.add_argument("--step", type=int, default=0, help="checkpoint step; 0 = newest valid")
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--pad-weight", type=float, default=0.1,
                    help="the tail weight the A2 arm trains under (the scheme's numerator)")
    ap.add_argument("--n-steps", type=int, default=32, help="sampled optimizer steps")
    ap.add_argument("--micro", type=int, default=0,
                    help="rows per micro-batch; 0 = the config's, and any other value is refused")
    ap.add_argument("--accum", type=int, default=0,
                    help="micro-batches per step; 0 = the config's, and any other value is refused")
    ap.add_argument("--seed", type=int, default=20261019)
    ap.add_argument("--set", dest="sets", action="append", default=[], metavar="KEY=VALUE")
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    if args.write_config:
        cfg_path, rec_path = write_config(args.write_config, repo=args.repo, force=args.force)
        print(f"-> {cfg_path}\n-> {rec_path}", file=sys.stderr)
        return 0
    if not (args.run and args.config):
        ap.error("--run and --config are required to measure (or give --write-config RECORD)")

    import torch

    from scmd.common.paths import load_host_config
    from scmd.eval import graddiag as gd
    from scmd.eval.smoke import load_eval_model
    from scmd.model.objective import MdlmObjective
    from scmd.train.run import RunPaths, RunSpec, ShardSource

    cfg = load_host_config()
    spec = RunSpec.load(Path(args.config), tuple(args.sets))
    dev = torch.device(args.device)
    # The ratio A2's clip is rescaled by is the ARM's (ruling R8): `len_bucket` sizes the canvas per
    # micro-batch, so a different `--micro` measures a different canvas and a different ratio
    # (WP-M V06-02: ~6.4 at 16 x 4 against ~5.0 at the arm's 8 x 8). Refused, not re-picked.
    for flag, got, key, own in (("--micro", args.micro, "micro_batch", spec.micro_batch),
                                ("--accum", args.accum, "accum_steps", spec.accum_steps)):
        if got and got != own:
            raise SystemExit(
                f"{flag} {got} is not the config's optim.{key} = {own}. D_base / D_content is a "
                "property of the canvas, and len_bucket sizes the canvas per micro-batch, so this "
                "would measure another geometry's ratio, not the arm's; drop the flag (0 = the "
                f"config's) or measure a config that trains at optim.{key} = {got}")
    micro = args.micro or spec.micro_batch
    accum = args.accum or spec.accum_steps
    t0 = time.time()
    # `v5e_ok`: the arm's view is `scmd-view/2` and is read through `V5eSource`, whose batches are
    # what the run trains on (WP-M V06-01: without it every v6 config was refused here).
    src = ShardSource.from_host(cfg, spec, device=args.device, k_choices=spec.train_k_choices,
                                v5e_ok=True)
    train_rows = list(src.universe) if src.universe is not None else list(range(src.n_examples))
    rng = random.Random(args.seed)
    rows = rng.sample(train_rows, args.n_steps * accum * micro)
    model, _ema, meta = load_eval_model(cfg, args.run, model_tier=spec.model_tier,
                                        device=args.device, step=args.step or None)
    if str(meta.config_resolved.get("arm", "scmd")) != "scmd":
        raise SystemExit("the diffusion arm's measurement; checkpoint arm is "
                         f"{meta.config_resolved.get('arm')!r}")
    model.eval()
    for p in model.parameters():
        p.requires_grad_(True)
    params = [p for _, p in gd.named_trainable(model)]
    src.set_epoch(int(meta.epoch))
    obj = MdlmObjective(p_tac=spec.p_tac, seed=args.seed + int(meta.step),
                        eos_terminator=spec.eos_terminator)
    ac = (torch.autocast(device_type=dev.type, dtype=torch.bfloat16)
          if spec.autocast == "bf16" and dev.type == "cuda" else None)
    print(f"source {time.time() - t0:.0f}s · {args.n_steps} steps x {accum} x {micro} rows · "
          f"checkpoint step {meta.step}", file=sys.stderr)

    def steps():
        per_step = accum * micro
        for i in range(args.n_steps):
            chunk = rows[i * per_step:(i + 1) * per_step]
            yield [src(chunk[j * micro:(j + 1) * micro]) for j in range(accum)]

    rep = gd.content_norm_report(model, obj, steps(), params, pad_weight=args.pad_weight,
                                 autocast=ac)
    rec: dict[str, Any] = {
        "run": args.run, "step": int(meta.step), "epoch": int(meta.epoch), "config": args.config,
        "host": __import__("socket").gethostname(), "micro": micro, "accum": accum,
        "clip_norm": spec.clip_norm, "seed": args.seed, "wall_s": round(time.time() - t0, 1),
        "clip_norm_rescaled_by_median_ratio": (
            None if rep["median_ratio_d_base_over_d_content"] is None
            else spec.clip_norm * rep["median_ratio_d_base_over_d_content"]),
        **rep}
    rec["gate_row"] = a2_ratio_row(rec)
    ckpt_dir = RunPaths(cfg.run_dir(args.run)).ckpt
    out = Path(args.out) if args.out else (Path(cfg.data_root) / "data" / "grad_diag" / args.run
                                           / f"pad_norm_content.step_{meta.step}.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=1, default=float), encoding="utf-8")
    print(f"median D_base/D_content = {rep['median_ratio_d_base_over_d_content']}  "
          f"pre-clip norm base {rep['median_grad_norm_preclip']['base']}  "
          f"content {rep['median_grad_norm_preclip']['content']}  "
          f"(clip {spec.clip_norm} -> {rec['clip_norm_rescaled_by_median_ratio']} if rescaled; "
          f"tail-only micro {rep['tail_only_micro']}; ckpt dir {ckpt_dir})", file=sys.stderr)
    print(f"-> {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
