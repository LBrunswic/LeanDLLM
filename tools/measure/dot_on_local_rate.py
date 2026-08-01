#!/usr/bin/env python3
"""Dot-notation-on-a-local as a fraction of kernel-confirmed premises (WR-25's sibling figure).

WHY THIS EXISTS
───────────────
`scmd/lean/verify.py` and whitepaper §3.2 publish: *"Measured on a 14-file sample, that is 8.6% of
the kernel-confirmed premises"* — the cost of §3.1(a)'s rule that `hp.le` reaching `LT.lt.le`
through `hp`'s type is not a premise. Like the heartbeat figures (`nonelab_audit.py`), it had no
instrument and no record of which 14 files were sampled.

Unlike them, it never needed a sample at all. Both halves of the ratio are already in the committed
artifacts, for every proof in the corpus:

  * numerator — `n_dot_on_local` per declaration in `$data_root/corpus/deps_v3/deps.jsonl`
    (`deps.resolve_deps` counts every excluded projection; corpus-wide 16,630, published beside the
    8.6% and already re-derivable via `deps-summary`);
  * denominator — each declaration's span `used_constants` in
    `$data_root/corpus/extract_v2/records.jsonl`, filtered to the premise universe
    (`NameUniverse.is_premise`): the constants the KERNEL-CHECKED term actually consumes that could
    occupy a `BASE` slot.

So this joins the two on `full_name` over the deps population and reports the corpus-wide rate — a
strictly better instrument than any 14-file draw. To show what a 14-file draw CAN say, it also
reports the rate over a seeded 14-module subsample and the per-module spread, which is the context
the published point estimate never had. No Lean toolchain is involved.

The numerator counts distinct excluded TOKENS (`hp.le`, `s.attach`) and the denominator distinct
premise CONSTANTS per proof — the same units the published sentence compares, since resolving each
token to the constant it reaches would need the receiver's elaborated type, which the extractor
deliberately never computes.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.common.paths import load_host_config          # noqa: E402
from scmd.lean.ambient import NameUniverse              # noqa: E402
from scmd.lean.corpus import DEPS_DIR, EXTRACT_DIR      # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--sample-modules", type=int, default=14)
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    cfg = load_host_config()
    deps_path = Path(cfg.corpus_root) / DEPS_DIR / "deps.jsonl"
    records_path = Path(cfg.corpus_root) / EXTRACT_DIR / "records.jsonl"
    universe = NameUniverse.load(Path(cfg.data_root) / "lean" / "env_names_v1.tsv")

    # Pass 1 — the deps population and the numerator, per module. `n_confirmed` and `n_deps` ride
    # along as CANDIDATE denominators: the published sentence's "kernel-confirmed premises" was
    # never defined by an instrument, so the fixture records every plausible reading.
    dot_by_module: dict[str, int] = {}
    proofs: set[str] = set()
    n_dot = n_confirmed_deps = n_deps = 0
    with open(deps_path, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            mod = r.get("module") or ""
            for d in r.get("decls") or []:
                proofs.add(d["full_name"])
                k = int(d.get("n_dot_on_local") or 0)
                n_dot += k
                n_confirmed_deps += int(d.get("n_confirmed") or 0)
                n_deps += int(d.get("n_deps") or 0)
                dot_by_module[mod] = dot_by_module.get(mod, 0) + k

    # Pass 2 — the denominator over the same population, per module.
    conf_by_module: dict[str, int] = {}
    n_conf = n_matched = 0
    with open(records_path, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            mod = r.get("module") or ""
            for d in r.get("decls") or []:
                if d.get("full_name") not in proofs:
                    continue
                n_matched += 1
                used = {c for sp in d.get("spans") or [] for c in sp.get("used_constants") or []}
                k = sum(1 for c in used if universe.is_premise(c))
                n_conf += k
                conf_by_module[mod] = conf_by_module.get(mod, 0) + k

    rate = n_dot / n_conf if n_conf else 0.0
    print(f"proofs {len(proofs)} (matched in records: {n_matched})")
    print(f"dot-on-local projections {n_dot}   kernel-confirmed premises {n_conf}")
    print(f"corpus-wide rate {rate:.4f}   (published, 14-file sample: 0.086)")
    print(f"candidate denominators: /confirmed-deps {n_dot / n_confirmed_deps:.4f} · "
          f"/deps {n_dot / n_deps:.4f} · /proofs {n_dot / len(proofs):.4f}")

    # What a 14-module draw can say: the same ratio over a seeded subsample, plus the spread.
    mods = sorted(m for m in conf_by_module if conf_by_module[m] > 0)
    draw = random.Random(args.seed).sample(mods, min(args.sample_modules, len(mods)))
    s_dot = sum(dot_by_module.get(m, 0) for m in draw)
    s_conf = sum(conf_by_module[m] for m in draw)
    s_rate = s_dot / s_conf if s_conf else 0.0
    per_mod = sorted(dot_by_module.get(m, 0) / conf_by_module[m] for m in mods)
    q = lambda p: per_mod[min(len(per_mod) - 1, int(p * len(per_mod)))]  # noqa: E731
    print(f"seeded {len(draw)}-module draw: {s_dot}/{s_conf} = {s_rate:.4f}")
    print(f"per-module rate quartiles: {q(0.25):.4f} / {q(0.5):.4f} / {q(0.75):.4f}")

    if args.out:
        Path(args.out).write_text(json.dumps({
            "deps": str(deps_path), "records": str(records_path),
            "n_proofs": len(proofs), "n_matched": n_matched,
            "dot_on_local_total": n_dot, "kernel_confirmed_premises_total": n_conf,
            "rate_corpus": round(rate, 6),
            "candidate_denominators": {
                "used_premise_constants": {"n": n_conf, "rate": round(rate, 6)},
                "confirmed_deps": {"n": n_confirmed_deps,
                                   "rate": round(n_dot / n_confirmed_deps, 6)},
                "deps": {"n": n_deps, "rate": round(n_dot / n_deps, 6)},
                "proofs": {"n": len(proofs), "rate": round(n_dot / len(proofs), 6)},
            },
            "sample": {"seed": args.seed, "modules": sorted(draw),
                       "dot_on_local": s_dot, "kernel_confirmed_premises": s_conf,
                       "rate": round(s_rate, 6)},
            "per_module_rate_quartiles": [round(q(0.25), 6), round(q(0.5), 6),
                                          round(q(0.75), 6)],
            "published_at_S3": {"rate": 0.086, "basis": "14-file sample, list unrecorded"},
        }, indent=2) + "\n", encoding="utf-8")
        print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
