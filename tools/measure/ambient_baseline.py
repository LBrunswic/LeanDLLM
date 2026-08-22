"""AMBIENT REACHABILITY: what fraction of held-out targets a CONSTANT proof closes.

    python tools/measure/ambient_baseline.py --names-from <pinned.jsonl> --out <dir>/ambient.jsonl
    python tools/measure/ambient_baseline.py --names-from <pinned.jsonl> --out … --resume

NOT A GATED MEASUREMENT and it cannot become one — nothing here reads a checkpoint, so no row it
produces can satisfy a `required_measurement` for either R4 arm. It is the CONTROL those rows are
read against.

WHY IT EXISTS. A pass@1 with no ambient control cannot separate "the model selected the right
premises" from "the goal was reachable by one token of automation". The whitepaper names the risk
twice — R3 (a model can score without using `BASE`) and R7 (the elaborator consumes constants the
proof never wrote) — and until this pass both were arguments. Measured on the S17 pilot's own 200
`file`-split targets, with the identical verifier and the identical `BASE`: `by aesop` alone closes
45 of 200 against the 47.2M-parameter checkpoint's 27, so a ZERO-PARAMETER policy outscores the
model on the metric R4 is decided by. That does not invalidate R4 — a paired comparison over the
same targets cancels a common floor — but it does mean the headline sits on top of an ambient floor
nobody had measured, and a gap of 2.0 pp read against a 22.5 pp floor means something different
from the same gap read against zero.

THE VERDICT RULE IS THE HARNESS'S, NOT A SECOND ONE. `scmd.lean.verify.verify` is called with the
same `Target`, the same `BASE` (the shard's K slots, as the probe presents them), the same
`universe` and `check_axioms=True`, so `verified = admissible and correct and axioms_ok` is computed
by the code the arms are scored by. In particular the constant proofs are ADMISSIBLE by
construction and that is a fact about the design rather than a leniency here: every battery member
is a single atom at a tactic head, `_challengeable` defers such atoms (`verify.py:536`), and
`usedConstants` is never charged to `outside_base`. That is R7 stated as a code path.

EACH TACTIC IS TRIED SEPARATELY, NEVER INSIDE `first | … | …`. S7 paid for this: `first` commits to
the first alternative that succeeds AS A TACTIC (so `simp` making progress hides `aesop`), and an
alternative naming a tactic outside the file's import closure is a PARSE error that poisons the
whole block rather than failing one branch.

THE BATTERY IS `ambient.py`'S OWN TWO SETS, and the split is what the pass also measures.
`AUTOMATION_TACTICS` is defined as "discharge goals from global state rather than from `BASE`"
(`ambient.py:80`) and `STRUCTURAL_TACTICS` as "shape a proof but never name a library fact"
(`ambient.py:87`) — but `references/lean/OPEN.md` L-1 records that at least eleven members of the
second set discharge from global state too, and nothing consumes the distinction (`deps.py:629`
drops the union). The per-tactic column says which side each one actually behaves like.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

# The 7 AUTOMATION members, verbatim from `scmd.lean.ambient.AUTOMATION_TACTICS`; the 6
# STRUCTURAL members `references/lean/OPEN.md` L-1 names as behaving like automation; and 2 floor
# tactics that close only what is already closed. `rfl` is bare because that is how mathlib writes
# it and how the anchor measured it — `by rfl` is a different string and would not reproduce 25.
BATTERY: tuple[str, ...] = (
    "rfl", "by simp", "by aesop",                                   # the pinned anchor, in order
    "by decide", "by omega", "by norm_num", "by ring",
    "by positivity", "by linarith",                                 # ← rest of AUTOMATION
    "by simp_all", "by simpa", "by tauto", "by field_simp",         # ← the L-1 "wrong side"
    "by trivial", "by assumption",                                  # ← the floor
)

# The three the S17 pilot audit measured first, and the counts they returned over the pinned 200.
# A widened pass that does not reproduce them is a finding about this tool, not about mathlib.
ANCHOR: dict[str, int] = {"rfl": 25, "by simp": 14, "by aesop": 45}

# `verify`'s default is 300 s and `ReplSession` POISONS ITSELF on a timeout (`repl.py:524`), which
# costs a process respawn AND a re-elaboration of the header env. At 15 tactics x 200 targets a
# 300 s tail is unbounded; 30 s is longer than any successful call measured here and turns a hang
# into a counted bucket instead of an hour.
TIMEOUT_S = 30


def _pinned(path: Path) -> list[str]:
    """The committed target list. An INPUT, never a re-draw — the gold-oracle lesson.

    Regenerating a draw from a seed after any code change silently re-partitions it; the committed
    file is the only thing that makes "the same 200 targets" checkable.
    """
    out: list[str] = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if not ln:
            continue
        row = json.loads(ln)
        out.append(row["decl"] if isinstance(row, dict) else str(row))
    return out


def _done(path: Path) -> set[str]:
    """Decls already in the output, so `--resume` costs nothing after a reboot."""
    if not path.is_file():
        return set()
    seen = set()
    for ln in path.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            try:
                seen.add(json.loads(ln)["decl"])
            except (json.JSONDecodeError, KeyError):
                continue                                    # a torn last line; it will be redone
    return seen


def summarise(rows: list[dict[str, Any]], battery: tuple[str, ...]) -> dict[str, Any]:
    """Per-tactic close counts, the best-of, and the anchor check — pure, so it is unit-testable."""
    n = len(rows)
    per = {t: sum(1 for r in rows if r["closed"].get(t)) for t in battery}
    reach = {r["decl"] for r in rows if any(r["closed"].values())}
    timeouts = {t: sum(1 for r in rows if r["timeout"].get(t)) for t in battery}
    return {
        "n_targets": n,
        "per_tactic": per,
        "per_tactic_frac": {t: (per[t] / n if n else 0.0) for t in battery},
        "best_of_battery": len(reach),
        "best_of_battery_frac": len(reach) / n if n else 0.0,
        "reachable_decls": sorted(reach),
        "timeouts": {t: v for t, v in timeouts.items() if v},
        "n_timeouts": sum(timeouts.values()),
        "anchor": {t: {"expected": v, "measured": per.get(t)} for t, v in ANCHOR.items()
                   if t in battery},
        "anchor_reproduced": all(per.get(t) == v for t, v in ANCHOR.items() if t in battery),
    }


def main() -> int:                                          # noqa: PLR0915 — one linear driver
    from scmd.common.paths import load_host_config

    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--names-from", required=True,
                    help="JSONL of {\"decl\": …} — the PINNED target list, an input not a draw")
    ap.add_argument("--out", required=True, help="per-target JSONL; the summary goes beside it")
    ap.add_argument("--resume", action="store_true",
                    help="skip decls already in --out rather than starting over")
    ap.add_argument("--config", default="configs/pilot40m.toml",
                    help="only for the shard the BASE slots are read from")
    ap.add_argument("--rss-gb", type=float, default=6.0)
    ap.add_argument("--timeout-s", type=int, default=TIMEOUT_S)
    ap.add_argument("--tactic", action="append", default=[],
                    help="override the battery; repeat. Default is the 15 in BATTERY")
    args = ap.parse_args()

    from scmd.data.cli import _corpus_inputs                          # noqa: PLC2701
    from scmd.eval.cli import _lean_bits                              # noqa: PLC2701
    from scmd.eval.smoke import contexts_for
    from scmd.lean.corpus import SessionCycler
    from scmd.lean.verify import Target, verify as m1_verify
    from scmd.train.run import RunSpec, ShardSource

    battery = tuple(args.tactic) if args.tactic else BATTERY
    cfg = load_host_config()
    paths, mathlib_root, universe = _lean_bits(cfg)
    names = _pinned(Path(args.names_from))
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = _done(out_path) if args.resume else set()
    todo = [d for d in names if d not in done]
    print(f"{len(names)} pinned targets, {len(done)} already done, {len(todo)} to run "
          f"x {len(battery)} tactics = {len(todo) * len(battery)} verifications",
          file=sys.stderr)

    # THE SAME `BASE` THE PROBE PRESENTS — the shard's K slots, not the gold dep set. A constant
    # proof cites nothing either way, so this cannot change a verdict; it is passed because the
    # rule must be the harness's rule, and a control that quietly simplifies its inputs is not one.
    spec = RunSpec.load(args.config)
    src = ShardSource.from_host(cfg, spec, device="cpu")
    reader, ds = src.base.reader, src.base.epoch(0)
    want, base_of = set(names), {}
    for i, d in enumerate(reader.decls):
        if d in want and d not in base_of:
            base_of[d] = tuple(ds[i].names)

    # A11: the SHARD names its own inputs. Passing it is what stops this pass reading
    # corpus_v2's artifacts under another shard, exit 0, with the error invisible in the
    # headline figures (`doc/corpus-review-2026-08-19.md` §8, five instruments).
    _c, records, _d = _corpus_inputs(
        argparse.Namespace(host=cfg.name, records="", deps="", shard=spec.shard))
    contexts = contexts_for(names, records=records, mathlib_root=mathlib_root)

    t0 = time.time()
    n_recycles = 0
    with out_path.open("a" if done else "w", encoding="utf-8") as fh, \
            SessionCycler(paths, rss_gb=args.rss_gb) as cyc:
        for i, d in enumerate(todo):
            ctx = contexts.get(d)
            if ctx is None:
                print(f"  no context for {d} — skipped", file=sys.stderr)
                continue
            # `opens` arrives from JSON as a list; `Target` is hashed by `EnvCache` through its
            # header, but the field is declared a tuple and a list here would be a silent type drift.
            target = Target(**{**ctx, "opens": tuple(ctx.get("opens", ()))})
            base = list(base_of.get(d, ()))
            closed: dict[str, bool] = {}
            timeout: dict[str, bool] = {}
            status: dict[str, str] = {}
            for tac in battery:
                # `fresh()` before EVERY call, not once per target: a timeout poisons the session
                # mid-battery and every later tactic on that target would report `error` for a
                # reason having nothing to do with the tactic. It is a cheap check when healthy.
                cyc.fresh()
                v = m1_verify(tac, target, base, session=cyc.session, cache=cyc.cache,
                              universe=universe, timeout_s=args.timeout_s)
                closed[tac] = bool(v.verified)
                status[tac] = str(v.status)
                timeout[tac] = any("timeout" in e for e in (v.errors or ()))
            fh.write(json.dumps({"decl": d, "closed": closed, "status": status,
                                 "timeout": timeout, "k": len(base)}, sort_keys=True) + "\n")
            fh.flush()
            n_recycles = cyc.n_recycles
            if (i + 1) % 10 == 0:
                el = time.time() - t0
                rate = el / (i + 1)
                print(f"  {i + 1}/{len(todo)} · {el / 60:.1f} min · {rate:.1f} s/target · "
                      f"eta {(len(todo) - i - 1) * rate / 60:.0f} min · {n_recycles} recycles",
                      file=sys.stderr)

    rows = [json.loads(ln) for ln in out_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    summary = summarise(rows, battery)
    summary |= {
        "host": cfg.name,
        "mathlib_rev": cfg.lean.mathlib_rev,
        "battery": list(battery),
        "timeout_s": args.timeout_s,
        "names_from": str(args.names_from),
        "n_recycles": n_recycles,
        "wall_s": round(time.time() - t0, 1),
        "rule": "scmd.lean.verify.verify — the harness's own three conjuncts "
                "(admissible and correct and axioms_ok), same Target, same BASE (the shard's K "
                "slots), check_axioms=True; each tactic tried SEPARATELY, never inside `first`",
    }
    dest = out_path.with_suffix(".summary.json")
    dest.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "reachable_decls"},
                     indent=2, sort_keys=True), file=sys.stderr)
    print(f"wrote {out_path} and {dest}", file=sys.stderr)
    if not summary["anchor_reproduced"]:
        print("ANCHOR NOT REPRODUCED — read this before any number here is quoted.",
              file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
