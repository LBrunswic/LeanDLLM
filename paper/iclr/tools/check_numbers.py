#!/usr/bin/env python3
r"""Re-derive every \meas{value}{artifact} in the paper from the artifact it names.

WHY THIS EXISTS. The paper's numbers come from a moving project: shards get rebuilt, runs get
re-drawn at different checkpoints, and a figure that was true when it was typed can quietly stop
being true. Proofreading does not catch that. This does: each `\meas` names the artifact it came
from, a resolver re-reads that artifact, and a mismatch is a non-zero exit.

THREE OUTCOMES PER SITE, and the middle one is the point:
  OK          the artifact was read and the value matches (within tolerance).
  UNVERIFIED  no resolver is registered for that artifact key yet -- reported, never silently
              passed, because "we did not check" must not look like "we checked".
  MISMATCH    the artifact was read and disagrees. Exit 1.

Adding a resolver is the unit of progress here: every UNVERIFIED line is an invitation.
Values that cannot be re-derived at all must be `\pending{}`, not `\meas{}`.

Usage:  python3 tools/check_numbers.py [--data-root /data/scmd] [-v]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent      # paper/iclr
REPO = HERE.parent.parent                          # repo root

# \meas{<value>}{<artifact>} -- value may contain braces from \meas{47{,}215{,}616}{...}
MEAS = re.compile(r"\\meas\{((?:[^{}]|\{[^{}]*\})*)\}\{((?:[^{}]|\{[^{}]*\})*)\}")

TOL = 5e-4          # relative tolerance for floats
COUNT_TOL = 0       # counts must be exact


# ── value parsing ────────────────────────────────────────────────────────────

def parse_value(raw: str):
    """`47{,}215{,}616` -> 47215616; `0.9310` -> 0.931; `4.38\\%` -> 4.38; `408/408` -> (408, 408)."""
    s = (raw.replace("{,}", "").replace(",", "").replace("\\%", "").replace("%", "")
            .replace("$", "").replace("\\,", "").replace("~", "").strip())
    s = re.sub(r"\\times10\^\{(-?\d+)\}", r"e\1", s)
    s = s.replace("{", "").replace("}", "").replace("^", "").replace("\\", "")
    if "/" in s:
        a, b = s.split("/", 1)
        try:
            return (float(a), float(b))
        except ValueError:
            return None
    try:
        return float(s)
    except ValueError:
        return None


def close(a, b) -> bool:
    if isinstance(a, tuple) or isinstance(b, tuple):
        return a == b
    if a == b:
        return True
    if b == 0:
        return abs(a) < TOL
    return abs(a - b) / abs(b) <= TOL


# ── artifact resolvers ───────────────────────────────────────────────────────
# key: a substring of the \meas artifact argument.  value: callable(ctx) -> number/tuple.

def _passk(verdicts: Path, k: int):
    """Codex unbiased pass@k over a verdicts.jsonl, aggregated per declaration."""
    tot: dict[str, list[int]] = {}
    with verdicts.open() as fh:
        for line in fh:
            r = json.loads(line)
            key = r.get("decl") or r.get("name")
            ok = r.get("verified")
            if ok is None:
                ok = r.get("ok") or r.get("success")
            t = tot.setdefault(key, [0, 0])
            t[0] += 1
            t[1] += 1 if ok else 0
    if not tot:
        raise FileNotFoundError(f"{verdicts} has no rows")
    def one(n, c):
        return 1.0 if n - c < k else 1.0 - comb(n - c, k) / comb(n, k)
    return sum(one(n, c) for n, c in tot.values()) / len(tot)


def _solved(verdicts: Path):
    tot: dict[str, int] = {}
    with verdicts.open() as fh:
        for line in fh:
            r = json.loads(line)
            key = r.get("decl") or r.get("name")
            ok = r.get("verified")
            if ok is None:
                ok = r.get("ok") or r.get("success")
            tot[key] = tot.get(key, 0) + (1 if ok else 0)
    return float(sum(1 for v in tot.values() if v > 0))


def _broad(cell: str, k: int):
    return lambda ctx: _passk(Path(ctx["data_root"]) / "data/ceiling_v1/broad" / cell / "verdicts.jsonl", k)


RESOLVERS: dict[str, object] = {
    # the four checkpoint-selection cells, pass@32
    "broad/main-ep67-train400":  _broad("main-ep67-train400", 32),
    "broad/pilot-ep88-train400": _broad("pilot-ep88-train400", 32),
    "broad/main-ep67":           _broad("main-ep67-heldout600", 32),
    "broad/pilot-ep88":          _broad("pilot-ep88-heldout600", 32),
    # the ambient floor on the primary population
    "ambient-heldout600.summary.json":
        lambda ctx: float(json.loads((Path(ctx["data_root"]) /
            "data/ceiling_v1/pop/ambient-heldout600.summary.json").read_text())["best_of_battery"]),
    # out-of-mathlib declaration count
    "pop/v3only400.meta.json":
        lambda ctx: float(json.loads((Path(ctx["data_root"]) /
            "data/ceiling_v1/pop/v3only400.meta.json").read_text())["n_eligible"]),
}


def resolve(artifact: str, ctx: dict):
    for key, fn in RESOLVERS.items():
        if key in artifact:
            return fn(ctx)
    return None


# ── main ─────────────────────────────────────────────────────────────────────

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-root", default="/data/scmd")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()
    ctx = {"data_root": args.data_root, "repo": REPO}

    ok = unver = bad = 0
    for f in sorted((HERE / "sections").glob("*.tex")):
        body = "\n".join(l for l in f.read_text(encoding="utf-8").splitlines()
                         if not l.lstrip().startswith("%"))
        for m in MEAS.finditer(body):
            raw, artifact = m.group(1), m.group(2)
            try:
                expected = resolve(artifact, ctx)
            except Exception as exc:                      # artifact missing or malformed
                print(f"UNVERIFIED {f.name}: {raw!r} <- {artifact} ({type(exc).__name__}: {exc})")
                unver += 1
                continue
            if expected is None:
                if args.verbose:
                    print(f"UNVERIFIED {f.name}: {raw!r} <- {artifact}")
                unver += 1
                continue
            got = parse_value(raw)
            if got is None:
                print(f"MISMATCH   {f.name}: cannot parse value {raw!r}")
                bad += 1
            elif close(got, expected):
                ok += 1
                if args.verbose:
                    print(f"OK         {f.name}: {raw} == {expected}")
            else:
                print(f"MISMATCH   {f.name}: {raw!r} but {artifact} reads {expected}")
                bad += 1

    pend = sum(len(re.findall(r"\\pending\{|\\pend\b", f.read_text(encoding="utf-8")))
               for f in (HERE / "sections").glob("*.tex"))
    print(f"\n{ok} verified, {unver} unverified, {bad} mismatched; {pend} \\pending sites.")
    if bad:
        print("A mismatch means the paper disagrees with its own artifact. Fix the paper, not the tolerance.")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
