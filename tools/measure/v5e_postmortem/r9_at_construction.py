"""Post-mortem [S43f]: R9 at construction per arm, recomputed on CPU (no training, no checkpoint).

Scmd.__init__ -> _init_parameters -> _calibrate_pointer is deterministic (explicit CPU generator
seeded by cfg.init_seed; the run seed is not an input to build_model in scmd/train/run.py), so the
value each [S43f] run saw at construction is a property of its model tier alone.
Band: [S9.thresholds] r9_init_ptr_mass_lo/hi (x K/(V_out+K)) and r9_init_ptr_argmax_lo/hi, as
tests/unit/test_model_v5e_tiers.py::test_each_pilot_arm_builds_counts_its_parameters_and_lands_r9_in_its_own_band reads them.
"""
import json, socket, subprocess, sys, time, tomllib
from pathlib import Path
import torch
torch.set_num_threads(8)
from scmd.model.scmd import Scmd, TIERS
from scmd.model.heads import exchangeable_pointer_mass

repo = Path.cwd()
g = tomllib.loads((repo / "config/gates.toml").read_text())
th = g["S9"]["thresholds"]
lo, hi = float(th["r9_init_ptr_mass_lo"]), float(th["r9_init_ptr_mass_hi"])
alo, ahi = float(th["r9_init_ptr_argmax_lo"]), float(th["r9_init_ptr_argmax_hi"])
ARMS = {"none": "pilot_v5e", "lean_core": "pilot_v5e_leancore", "top100": "pilot_v5e_top100"}
RUN_PARAMS = {"none": 47488513, "lean_core": 47572481, "top100": 47539713}  # metrics.jsonl run rows
out = {}
for arm, tier in ARMS.items():
    t0 = time.time()
    m = Scmd(TIERS[tier]); c = m.cfg; r = dict(m.r9_calibration)
    exch = exchangeable_pointer_mass(c.v_out, c.k_max)
    mass_ok = lo * exch <= r["mass_after"] <= hi * exch
    arg_ok = alo <= r["argmax_rate"] <= ahi
    out[arm] = {"tier": tier, "v_out": c.v_out, "k_max": c.k_max, "n_core": getattr(c, "n_core", None),
                "init_seed": c.init_seed, "n_params": m.n_params(), "n_params_run": RUN_PARAMS[arm],
                "n_params_match": m.n_params() == RUN_PARAMS[arm], "exchangeable": exch,
                "mass_band": [lo * exch, hi * exch], "argmax_band": [alo, ahi],
                "calibration": r, "mass_in_band": mass_ok, "argmax_in_band": arg_ok,
                "bracketed": r["bracketed"] == 1.0, "in_band": bool(mass_ok and arg_ok and r["bracketed"] == 1.0),
                "wall_s": round(time.time() - t0, 1)}
    print(arm, json.dumps(out[arm]), flush=True)
sha = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
doc = {arm: v["in_band"] for arm, v in out.items()}
prov = {"what": "R9 at construction per [S43f] arm, recomputed post hoc (2026-10-12) on CPU",
        "tool": "/data/scmd/data/s43f_v1/postmortem/r9_at_construction.py", "git": sha,
        "launch_git": "8d89663545124cad244fc1be5b315bcbed884f97",
        "model_code_diff_launch_to_head": "empty (git diff --stat 8d89663 HEAD -- scmd/model)",
        "host": socket.gethostname(), "torch": torch.__version__, "detail": out,
        "caveat": "NOT the launch's own record: no R9 value was logged by any [S43f] run or launcher; "
                  "this re-derives it from the same deterministic construction at a commit whose "
                  "scmd/model is byte-identical to the launch commit's."}
Path(sys.argv[1]).write_text(json.dumps(doc, indent=1) + "\n")
Path(sys.argv[2]).write_text(json.dumps(prov, indent=1, default=str) + "\n")
