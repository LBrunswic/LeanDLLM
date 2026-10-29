"""RV-03: the index-token shares R9's calibration batch assumes, measured on the training view.

`scmd.model.scmd._CAL_INDEX_SHARE = 0.25` (half anchored, half unanchored) and
`_CAL_OVERFLOW_SHARE = 0.005` were ASSUMED before any v5e view existed. This reads what real
assembled examples carry, per arm (a core arm turns core constants into core rows, so its index
share differs) and per K bucket, over a seeded sample of train rows at epoch 0:

  * positions: non-pad tokens of the target and of every real slot view, the slot's opening
    handle token excluded (the calibration batch writes that one deterministically);
  * index   = an id in [index_base, index_base + H);  anchored = its handle is one of the
    example's own slots;  unanchored = any other handle;  overflow = `<c>`.

    python tools/measure/v5e_r9_shares.py --n 4000 --out shares.json
"""

from __future__ import annotations

import argparse
import json
import random
import socket
import subprocess
from collections import defaultdict
from pathlib import Path

ARMS = {"none": "configs/pilot40m-v5e-none.toml", "lean_core": "configs/pilot40m-v5e-leancore.toml",
        "top100": "configs/pilot40m-v5e-top100.toml"}


def measure(config: str, n: int, seed: int) -> dict:
    from scmd.common.paths import load_host_config
    from scmd.train.run import RunSpec
    from scmd.train.v5e import V5eSource

    spec = RunSpec.load(Path(config), [])
    src = V5eSource.from_host(load_host_config(), spec, device="cpu")
    lay = src.layout
    lo, hi, ov = lay.index_base, lay.index_base + lay.H, lay.overflow_id
    rows = list(src.universe) if src.universe is not None else list(range(len(src.shard)))
    rows = random.Random(seed).sample(rows, min(n, len(rows)))
    acc = defaultdict(lambda: defaultdict(int))
    for r in rows:
        a = src.asm.assemble(int(r), seed=seed, epoch=0)
        hs = {int(h) for h in a.slot_handle if int(h) >= 0}
        for part, seqs in (("target", [a.target]), ("slot", a.premises)):
            for j, s in enumerate(seqs):
                s = [int(x) for x in s if int(x) != 0]          # pad id 0
                if part == "slot" and s:
                    acc[a.k]["handle_first"] += int(s[0] - lo == a.slot_handle[j])
                    acc[a.k]["slots"] += 1
                    s = s[1:]
                for x in s:
                    c = acc[a.k]
                    c[f"{part}_pos"] += 1
                    if lo <= x < hi:
                        c[f"{part}_{'anchored' if (x - lo) in hs else 'unanchored'}"] += 1
                    elif x == ov:
                        c[f"{part}_overflow"] += 1
        acc[a.k]["rows"] += 1
    out = {}
    tot = defaultdict(int)
    for k in sorted(acc):
        c = acc[k]
        for kk, v in c.items():
            tot[kk] += v
        out[str(k)] = summarise(c)
    out["all"] = summarise(tot)
    return out


def summarise(c: dict) -> dict:
    pos = c["target_pos"] + c["slot_pos"]
    anc = c["target_anchored"] + c["slot_anchored"]
    una = c["target_unanchored"] + c["slot_unanchored"]
    ovf = c["target_overflow"] + c["slot_overflow"]
    f = lambda a, b: round(a / b, 5) if b else None  # noqa: E731
    return {"rows": c["rows"], "positions": pos, "index_share": f(anc + una, pos),
            "anchored_share": f(anc, pos), "unanchored_share": f(una, pos), "overflow_share": f(ovf, pos),
            "target_index_share": f(c["target_anchored"] + c["target_unanchored"], c["target_pos"]),
            "slot_index_share": f(c["slot_anchored"] + c["slot_unanchored"], c["slot_pos"]),
            "handle_opens_slot": f(c["handle_first"], c["slots"])}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=4000)
    ap.add_argument("--seed", type=int, default=20261004)
    ap.add_argument("--arms", default=",".join(ARMS))
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    sha = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    rep = {"tool": "tools/measure/v5e_r9_shares.py", "git": sha, "host": socket.gethostname(),
           "n": a.n, "seed": a.seed, "assumed": {"index_share": 0.25, "overflow_share": 0.005},
           "arms": {arm: measure(ARMS[arm], a.n, a.seed) for arm in a.arms.split(",")}}
    Path(a.out).write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    for arm, r in rep["arms"].items():
        print(arm, json.dumps(r["all"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
