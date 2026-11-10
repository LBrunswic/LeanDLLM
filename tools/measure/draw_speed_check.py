"""perf/draw-speed's checks on REAL draws (doc/draw-speed-2026-11-02.md §4), run after the jobs.

  identity  --a A --b B          every (target, draw) record of job A equals job B's, key for key:
                                 the exact fixes (`_categorical`'s race, `_burn_draws`, the settle
                                 skip) must leave a default job's draws bitwise what they were
  censor    --uncapped U --capped C --cap P
                                 C (drawn with --abort-after-step P) is U (the same job uncapped,
                                 with `done_step` recorded) censored at P: a row of U done by step P
                                 is the same record in C (but for the keys that read the batch or the
                                 canvas past the first <eos>), every other row of U is an aborted
                                 failure in C
  rates     MANIFEST...          s_per_candidate per job, and each against the first
  verdicts  --a A.jsonl --b B.jsonl
                                 two verifiers' verdicts on the (target, proof_sha) keys they share:
                                 agreement, and a confusion table of the disagreements (a verifier-drift
                                 control: the same draws, today's verifier against an older one's file)

Each check prints one JSON line and exits 1 on any mismatch. A job argument is a directory holding
`draws.jsonl` (and `manifest.json`), or the `draws.jsonl` itself.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

#: keys a capped kept row may differ in from its uncapped twin: the batch's step count, and the two
#: that read the canvas right of the first <eos> (which the cap's exit pads instead of sampling)
CAP_FREE = {"steps_taken", "n_eos", "content_after_eos"}


def _draws(p: str) -> dict[tuple[str, int], dict]:
    path = Path(p)
    path = path / "draws.jsonl" if path.is_dir() else path
    out = {}
    for line in path.open(encoding="utf-8"):
        r = json.loads(line)
        key = (str(r["target"]), int(r["draw"]))
        if key in out:
            raise SystemExit(f"{path}: {key} appears twice")
        out[key] = r
    return out


def identity(a: str, b: str) -> dict:
    da, db = _draws(a), _draws(b)
    keys = sorted(set(da) | set(db))
    diff = [k for k in keys if da.get(k) != db.get(k)]
    return {"check": "identity", "a": a, "b": b, "n_a": len(da), "n_b": len(db),
            "n_equal": len(keys) - len(diff), "first_diffs": [list(k) for k in diff[:5]],
            "ok": not diff and len(da) == len(db)}


def censor(uncapped: str, capped: str, cap: int) -> dict:
    du, dc = _draws(uncapped), _draws(capped)
    if any("done_step" not in r for r in du.values()):
        raise SystemExit(f"{uncapped}: records carry no done_step (draw it non-default with --record-ids)")
    bad: list[list] = []
    kept = aborted = 0
    for k, u in sorted(du.items()):
        c = dc.get(k)
        ds = u["done_step"]
        if c is None:
            bad.append([*k, "missing in capped"])
        elif ds is not None and ds <= cap:
            kept += 1
            if c.get("aborted") or {x: v for x, v in c.items() if x not in CAP_FREE} != \
                    {x: v for x, v in u.items() if x not in CAP_FREE}:
                bad.append([*k, "kept row differs"])
        else:
            aborted += 1
            if not (c.get("aborted") and c.get("text") is None
                    and c.get("decode_error") == f"aborted_at_step_{cap}"):
                bad.append([*k, "not aborted"])
    extra = sorted(set(dc) - set(du))
    return {"check": "censor", "cap": cap, "n": len(du), "kept": kept, "aborted": aborted,
            "n_bad": len(bad) + len(extra), "first_bad": bad[:5] + [list(x) for x in extra[:5]],
            "ok": not bad and not extra}


def rates(manifests: list[str]) -> dict:
    rows = []
    for m in manifests:
        p = Path(m)
        p = p / "manifest.json" if p.is_dir() else p
        man = json.loads(p.read_text("utf-8"))
        rows.append({"job": m, "s_per_candidate": man.get("s_per_candidate"), "wall_s": man.get("wall_s"),
                     "n_candidates": man.get("n_candidates"), "n_aborted": man.get("n_aborted"),
                     "sampler": man.get("sampler"), "draw_identity": man.get("draw_identity")})
    base = rows[0]["s_per_candidate"] if rows else None
    for r in rows:
        r["speedup_vs_first"] = (round(base / r["s_per_candidate"], 3)
                                 if base and r["s_per_candidate"] else None)
    return {"check": "rates", "jobs": rows, "ok": True}


def verdicts(a: str, b: str) -> dict:
    def load(p: str) -> dict[tuple[str, str], str]:
        out: dict[tuple[str, str], str] = {}
        for line in Path(p).open(encoding="utf-8"):
            r = json.loads(line)
            out[(str(r["target"]), str(r["proof_sha"]))] = str(r.get("verdict"))
        return out
    va, vb = load(a), load(b)
    shared = sorted(set(va) & set(vb))
    conf: dict[str, int] = {}
    for k in shared:
        if va[k] != vb[k]:
            key = f"{va[k]} -> {vb[k]}"
            conf[key] = conf.get(key, 0) + 1
    acc = lambda v: v == "accepted"
    flips = sum(1 for k in shared if acc(va[k]) != acc(vb[k]))
    return {"check": "verdicts", "a": a, "b": b, "n_a": len(va), "n_b": len(vb), "shared": len(shared),
            "agree": len(shared) - sum(conf.values()), "disagreements": dict(sorted(conf.items())),
            "accepted_flips": flips, "ok": flips == 0}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("identity")
    p.add_argument("--a", required=True)
    p.add_argument("--b", required=True)
    p = sub.add_parser("censor")
    p.add_argument("--uncapped", required=True)
    p.add_argument("--capped", required=True)
    p.add_argument("--cap", type=int, required=True)
    p = sub.add_parser("rates")
    p.add_argument("manifests", nargs="+")
    p = sub.add_parser("verdicts")
    p.add_argument("--a", required=True)
    p.add_argument("--b", required=True)
    a = ap.parse_args(argv)
    out = (identity(a.a, a.b) if a.cmd == "identity" else
           censor(a.uncapped, a.capped, a.cap) if a.cmd == "censor" else
           verdicts(a.a, a.b) if a.cmd == "verdicts" else rates(a.manifests))
    print(json.dumps(out, sort_keys=True))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
