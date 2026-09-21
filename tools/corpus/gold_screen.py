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

#: Below this, another shard costs more in REPL start-up than it saves in scoring.
MIN_PER_SHARD = 200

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


def partition_by_source(names: dict[tuple[str, str], str], cfg: object
                        ) -> list[tuple[str, dict[tuple[str, str], str]]]:
    """Split the repaired population by the `[[lean.sources]]` entry that OWNS each file.

    THE POPULATION IS NOT MATHLIB AND THAT IS WHY THIS EXISTS. The screen's first run put all
    16,791 rows through one `gold-fixtures` rooted at `mathlib_root`; 14,031 of them are `Mathlib/`
    and the other 2,760 span 41 further libraries, so the first `ArkLib/...` path raised
    `FileNotFoundError` and killed the shard. All eight died that way and the tool refused, which
    is the design working — but the drop list it refused to write is corpus_v4's gate.

    ONE WORKSPACE AT A TIME, SEQUENTIALLY, because `[S21]`'s stop clause says so: each source's
    oleans are its own ~GBs sharing no page with any other, and holding 42 at once is the S15 OOM.
    Parallelism stays WITHIN a source, where every shard reads the same workspace.

    The key is the file's first path component, which is the source's `subdir` by construction
    (`module_root = package_root / subdir`). A file under no configured source is a hard error: it
    would otherwise be screened against the wrong ambient `A`, which reads as a pass.
    """
    by_subdir = {s.subdir: s.name for s in cfg.lean.sources}
    out: dict[str, dict[tuple[str, str], str]] = defaultdict(dict)
    unknown: set[str] = set()
    for k, f in names.items():
        src = by_subdir.get(f.split("/")[0])
        if src is None:
            unknown.add(f.split("/")[0])
            continue
        out[src][k] = f
    if unknown:
        raise SystemExit(
            f"these path roots belong to no [[lean.sources]] entry: {sorted(unknown)}. "
            "A row screened under another source's workspace is verified against the wrong "
            "ambient `A` ([S21]), which reads as a pass rather than as an error.")
    return sorted(out.items(), key=lambda kv: (-len(kv[1]), kv[0]))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--old", type=Path, required=True, help="the NARROW deps.jsonl (v3d)")
    ap.add_argument("--new", type=Path, required=True, help="the WIDENED deps.jsonl (deps_v4)")
    ap.add_argument("--records", type=Path, required=True)
    ap.add_argument("--names", type=Path, help="a SINGLE env-names table (one-source use)")
    ap.add_argument("--names-dir", type=Path,
                    help="the per-source tables, `env_names_v1.<source>.tsv`. `A` is "
                         "per-source and cannot be merged ([S21]), so a multi-source "
                         "population needs this rather than --names")
    ap.add_argument("--out", type=Path, help="working directory; the drop list lands here")
    ap.add_argument("--shards", type=int, default=8)
    ap.add_argument("--rss-gb", type=float, default=6.0)
    ap.add_argument("--host", default="node1")
    ap.add_argument("--plan-only", action="store_true", help="enumerate and shard; run no Lean")
    args = ap.parse_args()

    t0 = time.time()
    rep = repaired_names(args.old, args.new)

    from scmd.common.paths import load_host_config
    cfg = load_host_config(args.host or None)
    groups = partition_by_source(rep, cfg)
    # Shards are capped by SIZE as well as by `--shards`: a shard pays a REPL start and a
    # workspace load before it scores anything, so eight of them over a 17-name source is
    # all overhead. `MIN_PER_SHARD` keeps the parallelism where the names actually are.
    plan = [(src, shard_by_module(
                sub, max(1, min(args.shards, -(-len(sub) // MIN_PER_SHARD)))))
            for src, sub in groups]
    n_sh = sum(len(sh) for _, sh in plan)
    print(f"repaired rows {len(rep):,} over {len(set(rep.values())):,} files "
          f"in {len(plan)} source(s) -> {n_sh} shard(s)")
    for src, sh in plan:
        print(f"  {src:<18} {sum(len(x) for x in sh):>6,} names in {len(sh)} shard(s)")
    # Wall clock is the SUM over sources, because the workspaces are held one at a time.
    est = sum(sum(len(x) for x in sh) * 2.605 / max(1, len(sh)) for _, sh in plan) / 3600
    print(f"estimated {est:.1f} h wall, sources run SEQUENTIALLY (2.605 s/target measured)")
    if args.plan_only:
        return 0
    if not args.out:
        raise SystemExit("--out is required unless --plan-only")
    if not args.names and not args.names_dir:
        raise SystemExit("--names-dir is required for a multi-source population: `A` is per-source "
                         "and the host default table is mathlib's ([S21]).")

    args.out.mkdir(parents=True, exist_ok=True)
    drop: list[str] = []
    scored = 0
    failed_shards: list[str] = []
    for src, shards in plan:
        table = args.names if args.names else args.names_dir / f"env_names_v1.{src}.tsv"
        if not Path(table).is_file():
            raise SystemExit(f"source {src!r}: no name table at {table}. Run `env-names --source "
                             f"{src}` first — screening it against another source's `A` reads as "
                             "a pass.")
        procs, meta = [], []
        for i, names in enumerate(shards):
            tag = f"{src}-{i:02d}"
            npath = args.out / f"shard_{tag}_names.jsonl"
            # `{"file", "full_name"}` is the shape `gold-fixtures --names-from` reads, and the FILE
            # is not decoration: it is what pins a duplicated name to the declaration whose proof
            # is being verified. Writing the name twice, as an earlier draft did, silently verifies
            # whichever one the re-extraction happens to find first.
            npath.write_text("".join(json.dumps({"file": f, "full_name": n}) + "\n"
                                     for f, n in names), encoding="utf-8")
            gold = args.out / f"shard_{tag}_gold.jsonl"
            detail = args.out / f"shard_{tag}_oracle.json"
            # gold-fixtures re-extracts EXACTLY these declarations with today's code -- the S15
            # lesson: a fixture whose membership moves with the code cannot separate the two.
            fx = [sys.executable, "-m", "scmd.lean.cli", "--host", args.host, "gold-fixtures",
                  "--names-from", str(npath), "--out", str(gold), "--population", "elaborator",
                  "--source", src, "--names", str(table)]
            sc = [sys.executable, "-m", "scmd.lean.cli", "--host", args.host, "s3-measure",
                  "--gold", str(gold), "--detail", str(detail), "--rss-gb", str(args.rss_gb),
                  "--source", src, "--names", str(table)]
            log = (args.out / f"shard_{tag}.log").open("w", encoding="utf-8")
            procs.append(subprocess.Popen(f"{' '.join(fx)} && {' '.join(sc)}", shell=True,
                                          stdout=log, stderr=subprocess.STDOUT, cwd=str(REPO)))
            meta.append((tag, detail, len(names)))
        codes = [q.wait() for q in procs]
        for (tag, detail, n), code in zip(meta, codes):
            if code != 0 or not detail.is_file():
                failed_shards.append(tag)
                continue
            d = json.loads(detail.read_text(encoding="utf-8"))
            scored += int(d.get("n", 0))
            drop.extend(f["full_name"] for f in (d.get("failures") or ()))
        print(f"  {src:<18} done · scored {scored:,} cumulative · {(time.time()-t0)/3600:.2f} h")

    out = {"repaired": len(rep), "scored": scored, "drop": sorted(set(drop)),
           "n_drop": len(set(drop)), "shards": n_sh, "sources": [k for k, _ in plan],
           "failed_shards": failed_shards,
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
