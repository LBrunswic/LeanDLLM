"""Calibrate the verifier's text guard on a release's `ok` gold proofs, per module family.

WHY (R22 / WP-M V11-05 option B, 2026-10-25). `scmd.lean.v5e_verify.text_guard` refuses a candidate
BEFORE Lean when its text names an escape hatch. Every refusal of a GOLD proof is a false refusal: the
gold control loses a row it cannot get back, and no candidate for that target can ever be accepted.
The guard's docstring carried v5e's calibration (186,012 mathlib proofs, one refused); on the v6a
release the old rule refused 30 (mathlib 1, ns_euler 29 — 26 through NavierStokesAndEuler's field
`x.native`, 3 through the whitespace-stripped `+native` substring reading `0 + nativeLinear x`). This
re-measures the CURRENT guard per family, beside the frozen v5e-era rule (`legacy_guard`), so the
docstring's numbers are re-derivable from the bytes of a release.

    python tools/measure/v6_text_guard_calib.py --release /data/scmd-bench/releases/v6a-59a84fd0825ec6e1 \
        [--population tests/fixtures/eval_populations_v6.json] [--out <json>]

READ-ONLY and CPU-cheap: one streaming pass over `<release>/text/rows.jsonl` (~2.5 GB on v6a, ~1 min,
~40 MB RSS on node1). A row counts when `status == "ok"` and it carries a `proof`. `--population`
marks every refused gold row that is in a committed eval population (a refused population row is a
gold-control failure by construction). Nothing is written except `--out`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from scmd.lean import v5e_verify as VV  # noqa: E402

#: The text guard as it stood before 2026-10-25 (v5e calibration; `scmd/lean/v5e_verify.py` at
#: ca3d5ef): the bare piece `native` forbidden, and `+native` refused as a whitespace-stripped
#: substring. Frozen here so the recalibration states what moved; never used to verify anything.
LEGACY_TOKENS = frozenset({
    "sorry", "admit", "sorryAx", "native_decide", "native", "ofReduceBool", "ofReduceNat",
    "trustCompiler", "skipKernelTC", "axiom", "opaque", "implemented_by", "extern",
    "#exit", "#eval", "run_cmd", "run_tac", "run_elab", "run_meta", "elab", "elab_rules",
    "macro", "macro_rules", "syntax"})


def legacy_guard(proof: str) -> str | None:
    for m in VV._IDENT.finditer(proof):
        tok = m.group(0)
        for p in ([tok[1:-1]] if tok.startswith("«") else tok.split(".")):
            if p in LEGACY_TOKENS:
                return p
    if "+native" in proof.replace(" ", ""):
        return "+native"
    return None


def _context(proof: str, reason: str) -> str:
    i = proof.find(reason.split()[0]) if reason else -1
    if reason == "+native":
        m = re.search(r"\+\s*native", proof)
        i = m.start() if m else -1
    return proof[max(0, i - 50): i + 60] if i >= 0 else proof[:110]


def calibrate(rows: Iterable[Mapping[str, Any]], *, population: Mapping[int, str] | None = None,
              samples_per: int = 3) -> dict[str, Any]:
    """Per family: `ok` gold rows, refused by the current guard (by reason) and by the legacy rule,
    with up to `samples_per` samples per (family, reason) and every refused row in `population`
    (const id -> population key)."""
    pop = dict(population or {})
    n: Counter = Counter()
    cur: dict[str, Counter] = defaultdict(Counter)
    old: dict[str, Counter] = defaultdict(Counter)
    samples: dict[str, list] = defaultdict(list)
    in_pop: list[dict[str, Any]] = []
    for o in rows:
        if o.get("status") != "ok" or "proof" not in o:
            continue
        fam = VV.family_of_module(str(o["module"]))
        n[fam] += 1
        proof = str(o["proof"])
        bad = VV.text_guard(proof)
        was = legacy_guard(proof)
        if was is not None:
            old[fam][was] += 1
        if bad is None:
            continue
        cur[fam][bad] += 1
        key = f"{fam}:{bad}"
        if len(samples[key]) < samples_per:
            samples[key].append({"module": o["module"], "c": o.get("c"),
                                 "context": _context(proof, bad)})
        c = o.get("c")
        if c is not None and int(c) in pop:
            in_pop.append({"c": int(c), "module": o["module"], "population": pop[int(c)],
                           "reason": bad})
    fams = sorted(n)
    return {"n_ok": {f: n[f] for f in fams}, "n_ok_total": sum(n.values()),
            "refused": {f: sum(cur[f].values()) for f in fams},
            "refused_total": sum(sum(v.values()) for v in cur.values()),
            "refused_by_reason": {f: dict(sorted(cur[f].items())) for f in fams if cur[f]},
            "legacy_refused": {f: sum(old[f].values()) for f in fams},
            "legacy_refused_total": sum(sum(v.values()) for v in old.values()),
            "legacy_refused_by_reason": {f: dict(sorted(old[f].items())) for f in fams if old[f]},
            "refused_in_population": in_pop, "samples": dict(sorted(samples.items()))}


def _rows(path: Path) -> Iterable[dict[str, Any]]:
    with open(path, "rb") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def _population(path: str) -> dict[int, str]:
    if not path:
        return {}
    doc = json.loads(Path(path).read_text("utf-8"))
    return {int(c): k for k, e in (doc.get("populations") or {}).items()
            for c in (e.get("const_ids") or [])}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--release", required=True, help="an scmdb/5 release directory (reads text/rows.jsonl)")
    ap.add_argument("--population", default="", help="a committed population fixture (const_ids per key)")
    ap.add_argument("--out", default="", help="write the result as JSON here")
    a = ap.parse_args(argv)
    rel = Path(a.release)
    rows_p = rel / "text" / "rows.jsonl"
    t0 = time.time()
    res = calibrate(_rows(rows_p), population=_population(a.population))
    meta = json.loads((rel / "RELEASE.json").read_text("utf-8")) if (rel / "RELEASE.json").is_file() else {}
    try:
        head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True,
                              text=True, check=False).stdout.strip()
    except OSError:
        head = ""
    res = {"format": "scmd-text-guard-calib/1", "release": str(rel),
           "database_id": meta.get("database_id"), "rows": str(rows_p),
           "guard": {"forbidden_tokens": sorted(VV.FORBIDDEN_TOKENS),
                     "native_option": VV.NATIVE_OPTION.pattern,
                     "v5e_verify_sha256": hashlib.sha256(
                         (REPO / "scmd/lean/v5e_verify.py").read_bytes()).hexdigest()},
           "git_head": head, "population": a.population or None,
           "wall_s": round(time.time() - t0, 1), **res}
    print(f"{res['n_ok_total']:,} ok gold proofs in {res['wall_s']} s ({rel.name})")
    print(f"{'family':10s} {'ok':>9s} {'refused':>8s} {'legacy':>7s}  reasons (current | legacy)")
    for f in res["n_ok"]:
        print(f"{f:10s} {res['n_ok'][f]:9,d} {res['refused'][f]:8d} {res['legacy_refused'][f]:7d}  "
              f"{res['refused_by_reason'].get(f, {})} | {res['legacy_refused_by_reason'].get(f, {})}")
    print(f"{'all':10s} {res['n_ok_total']:9,d} {res['refused_total']:8d} {res['legacy_refused_total']:7d}")
    print(f"refused rows in a committed population: {res['refused_in_population']}")
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False, sort_keys=True) + "\n", "utf-8")
        print(f"-> {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
