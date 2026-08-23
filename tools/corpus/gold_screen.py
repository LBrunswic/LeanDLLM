#!/usr/bin/env python3
"""GAP-RUNS-009 option (e): verify the rows `deps_v4` repaired, and DROP the ones it cannot justify.

    # enumerate only — no Lean, seconds
    python tools/corpus/gold_screen.py --old /data/scmd/corpus/v3d/deps/deps.jsonl \
        --new /data/scmd/corpus/deps_v4/deps/deps.jsonl \
        --records /data/scmd/corpus/v3d/extract/records.jsonl --plan-only

    # the screen itself, 8 shards
    python tools/corpus/gold_screen.py ... --shards 8 --out /data/scmd/corpus/deps_v4/screen

WHY THIS EXISTS, AND WHY IT IS NOT A FIFTH RULE. GAP-RUNS-009's pre-flight refuses at 0.9793 against
`[S3].gold_oracle_min = 1.0` even with `FIELD_HEAD_RULE` on. Its residue is 4 targets in 193 — one
genuine outside-`BASE` citation, one field-head shape the rule does not catch, and two leading-dot
resolutions against the expected type whose mechanism no ledger entry names. Chasing them with more
rules is how stage 1 stops being the cheap stage; `verify.py`'s own asymmetry (*may fail to reject,
never wrongly reject*) is what every added rule erodes.

The maintainer's option (e) instead treats the oracle as a **screen on the population** rather than
a **gate on a sample**: run it over the rows the repair creates and drop what fails. `[S3]`'s bar
then becomes a property of what SHIPS, which is stronger than it has ever been — no row of
corpus_v1/v2/v3 was ever checked this way.

WHAT IT EMITS IS A DROP LIST, NOT A VERDICT. `scmd.data.cli build --drop-list` consumes it, and the
builder verifies nothing itself — that is what keeps M2 free of M1. `[S32]` reports the realised
rate; this pass takes no decision.

THE POPULATION IS THE REPAIR'S OWN. Names with a `deps_v4` record that had none in the narrow pass:
exactly the blocks that reached the builder with `BASE = the empty set` while their gold proof cites
real premises. Screening the whole corpus instead would cost 257,349 x 2.605 s = 186 CPU-hours and
answer a different question — most of those rows were never broken.

SHARDING, AND THE ONE RULE ABOUT IT. `run_gold_oracle` is deliberately SERIAL inside one
`SessionCycler` bounded by `--rss-gb 6`, because 200 targets in one session reached the point where
the REPL closed its output stream. That stays true INSIDE a shard; the sharding is across
PROCESSES, each with its own cycler. Shards are cut on MODULE boundaries so a file's declarations
stay together and its prefix environment is built once per shard rather than once per shard-that-
happens-to-contain-it. At 2.605 s/target measured, ~16k rows is 11.6 h serial and ~1.5 h at 8.

**If any shard shows REPL instability, fall back to `--shards 1`.** The serial design has a recorded
reason and beating it is not worth a corrupt screen.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))


def repaired_names(old: Path, new: Path) -> dict[tuple[str, str], str]:
    """`(file, full_name) -> file` for every declaration the widened pass gained a record for.

    Both artifacts are read the same way `deps_population_control` reads them, so "repaired" here
    and "added" there are the same set by construction rather than by agreement.

    KEYED BY THE PAIR, NOT BY THE NAME. 188 names in v3d and 193 in deps_v4 are declared in more
    than one MODULE — `aux` in six. Keyed by name alone, a declaration the widening adds in module
    B is invisible whenever the SAME NAME already existed in module A, so the screen would leave it
    unverified while reporting full coverage. It is the hazard `scmd/data/splits.py` documents for
    `decls.txt`, and `deps_population_control` carries the same fix for the same reason.

    The pair is also what the consumer wants: `gold-fixtures --names-from` says its rows are
    "(file, full_name) pairs [that] FIX the draw", and a name alone cannot pin a duplicate to the
    file its proof is in.
    """
    def keyed(p: Path) -> dict[tuple[str, str], str]:
        out: dict[tuple[str, str], str] = {}
        with p.open("r", encoding="utf-8") as fh:
            for line in fh:
                rec = json.loads(line)
                f = str(rec.get("file") or rec.get("module") or "")
                for d in (rec.get("decls") or ()):
                    n = d.get("full_name")
                    if n:
                        out[(f, n)] = f
        return out

    before, after = keyed(old), keyed(new)
    return {k: f for k, f in after.items() if k not in before}


def shard_by_module(names: dict[tuple[str, str], str],
                    n_shards: int) -> list[list[tuple[str, str]]]:
    """`n_shards` name lists, cut on MODULE boundaries and balanced by count.

    Module boundaries because a shard pays for each file's prefix environment once; splitting a
    file across shards pays for it twice and buys nothing. Largest-first into the currently
    smallest shard — a plain round-robin puts every big module in the same place when the sizes are
    skewed, and mathlib's are.
    """
    by_mod: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for k, f in names.items():
        by_mod[f].append(k)
    shards: list[list[tuple[str, str]]] = [[] for _ in range(max(1, n_shards))]
    for _, group in sorted(by_mod.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        shards.sort(key=len)
        shards[0].extend(sorted(group))
    return [s for s in shards if s]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--old", type=Path, required=True, help="the NARROW deps.jsonl (v3d)")
    ap.add_argument("--new", type=Path, required=True, help="the WIDENED deps.jsonl (deps_v4)")
    ap.add_argument("--records", type=Path, required=True)
    ap.add_argument("--names", type=Path, help="env-names table for gold-fixtures")
    ap.add_argument("--out", type=Path, help="working directory; the drop list lands here")
    ap.add_argument("--shards", type=int, default=8)
    ap.add_argument("--rss-gb", type=float, default=6.0)
    ap.add_argument("--host", default="node1")
    ap.add_argument("--plan-only", action="store_true", help="enumerate and shard; run no Lean")
    args = ap.parse_args()

    t0 = time.time()
    rep = repaired_names(args.old, args.new)
    shards = shard_by_module(rep, args.shards)
    print(f"repaired rows {len(rep):,} over {len(set(rep.values())):,} files "
          f"-> {len(shards)} shard(s) of "
          f"{min(len(s) for s in shards):,}..{max(len(s) for s in shards):,}")
    est = len(rep) * 2.605 / max(1, len(shards)) / 3600
    print(f"estimated {est:.1f} h wall at {len(shards)} shard(s) (2.605 s/target measured)")
    if args.plan_only:
        return 0
    if not args.out:
        raise SystemExit("--out is required unless --plan-only")

    args.out.mkdir(parents=True, exist_ok=True)
    procs, meta = [], []
    for i, names in enumerate(shards):
        npath = args.out / f"shard{i:02d}_names.jsonl"
        # `{"file", "full_name"}` is the shape `gold-fixtures --names-from` reads, and the FILE is
        # not decoration: it is what pins a duplicated name to the declaration whose proof is being
        # verified. Writing the name twice, as an earlier draft did, silently verifies whichever
        # one the re-extraction happens to find first.
        npath.write_text("".join(json.dumps({"file": f, "full_name": n}) + "\n" for f, n in names),
                         encoding="utf-8")
        gold, detail = args.out / f"shard{i:02d}_gold.jsonl", args.out / f"shard{i:02d}_oracle.json"
        # gold-fixtures re-extracts EXACTLY these declarations with today's code -- the S15 lesson:
        # a fixture whose membership moves with the code cannot separate the two.
        fx = [sys.executable, "-m", "scmd.lean.cli", "--host", args.host, "gold-fixtures",
              "--names-from", str(npath), "--out", str(gold), "--population", "elaborator"]
        if args.names:
            fx += ["--names", str(args.names)]
        sc = [sys.executable, "-m", "scmd.lean.cli", "--host", args.host, "s3-measure",
              "--gold", str(gold), "--detail", str(detail), "--rss-gb", str(args.rss_gb)]
        log = (args.out / f"shard{i:02d}.log").open("w", encoding="utf-8")
        procs.append(subprocess.Popen(f"{' '.join(fx)} && {' '.join(sc)}", shell=True,
                                      stdout=log, stderr=subprocess.STDOUT, cwd=str(REPO)))
        meta.append((i, detail, len(names)))
        print(f"  shard {i:02d}: {len(names):,} names -> {detail.name}")

    codes = [p.wait() for p in procs]
    drop, scored, failed_shards = [], 0, []
    for (i, detail, n), code in zip(meta, codes):
        if code != 0 or not detail.is_file():
            failed_shards.append(i)
            continue
        d = json.loads(detail.read_text(encoding="utf-8"))
        scored += int(d.get("n", 0))
        drop.extend(f["full_name"] for f in (d.get("failures") or ()))

    out = {"repaired": len(rep), "scored": scored, "drop": sorted(set(drop)),
           "n_drop": len(set(drop)), "shards": len(shards), "failed_shards": failed_shards,
           "pass_frac": round((scored - len(set(drop))) / scored, 6) if scored else 0.0,
           "wall_s": round(time.time() - t0, 1)}
    (args.out / "drop_list.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"\nscored {scored:,} of {len(rep):,} repaired · dropped {out['n_drop']:,} · "
          f"pass {out['pass_frac']:.6f} · {out['wall_s']/3600:.2f} h")
    if failed_shards:
        # NOT a partial result. A shard that died leaves its names UNSCREENED, and a drop list that
        # silently covers less than the population would let unverified rows into the corpus under
        # a screen that claims to have checked them.
        print(f"REFUSED: shards {failed_shards} did not complete — the drop list is INCOMPLETE and "
              f"must not be passed to `build --drop-list`. Re-run, or fall back to --shards 1.",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
