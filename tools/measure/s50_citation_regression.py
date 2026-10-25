"""S50 #20's regression: how many of [S43f]'s ACCEPTED candidates the citation check refuses.

REPORT, DO NOT TUNE (`doc/s50-citation-check-2026-10-24.md`). Two subcommands:

    sample  --campaign <s43f_v1> --out <scratch> [--per-stratum 44] [--seed 20261024]
        A stratified sample of previously-accepted candidates: strata are (arm, epoch), both seeds
        pooled; within a stratum, distinct (target, proof_sha) accepted lines drawn uniformly by a
        seeded RNG. Each sampled candidate's draw record is copied (text, row, c — the BASE is NOT on
        an [S43f] record, so `v5e-verify --reassemble-base` re-assembles it) into
        `<out>/jobs/<arm>/seed<s>/epoch<e>/{draws.jsonl,manifest.json}` (the job's manifest copied
        verbatim, `argv` included, so the re-assembly reads the job's own config), and each sampled
        target's GOLD control record into `<out>/jobs/<arm>/gold/`. `<out>/sample.json` records the
        sample and the sha256 of every [S43f] file read.

    report  --sample <out>/sample.json --verdicts <out>/verdicts/<arm>.jsonl ...
        Joins the new verdicts to the sample: per stratum, how many former `accepted` are now
        `accepted` / `refused_citation` / anything else, the gold control's accept rate per arm (the
        gold job is verified in the same call as the arm's candidates, so a module elaborates once), and
        the outside constants named. Writes `<out>/report.json`.

    stripped --sample <out>/sample.json --arm <arm> <oracle pins>
        The instrument's control: the arm's accepted texts re-verified under a stripped BASE (the
        target alone); the check must refuse exactly those whose `cites` name anything else.

Nothing under the campaign is written. The verifier is `python -m scmd.eval.cli v5e-verify
--citations on --reassemble-base`, one call per arm (the doc gives the exact command lines).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _lines(p: Path):
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def cmd_sample(args: argparse.Namespace) -> int:
    camp, out = Path(args.campaign), Path(args.out)
    if (out / "sample.json").exists():
        raise SystemExit(f"{out}/sample.json exists: a sample is write-once")
    read: dict[str, str] = {}
    strata: dict[tuple[str, str], list[tuple[str, str, str]]] = defaultdict(list)   # -> (seed, target, sha)
    for vf in sorted((camp / "verdicts").glob("*/seed*/epoch*.jsonl")):
        arm, seed, epoch = vf.parts[-3], vf.parts[-2], vf.stem
        read[str(vf)] = _sha(vf)
        seen = set()
        for o in _lines(vf):
            if o["verdict"] == "accepted" and (o["target"], o["proof_sha"]) not in seen:
                seen.add((o["target"], o["proof_sha"]))
                strata[(arm, epoch)].append((seed, o["target"], o["proof_sha"]))
    rng = random.Random(int(args.seed))
    picked: dict[tuple[str, str], list] = {}
    for k in sorted(strata):
        pool = sorted(strata[k])
        picked[k] = sorted(rng.sample(pool, min(int(args.per_stratum), len(pool))))
    total = sum(len(v) for v in picked.values())
    if total > int(args.max_total):
        raise SystemExit(f"{total} sampled > --max-total {args.max_total}")
    jobs: dict[tuple[str, str, str], dict] = {}
    for (arm, epoch), xs in picked.items():
        for seed, t, sha in xs:
            jobs.setdefault((arm, seed, epoch), {})[(t, sha)] = None
    sample_rows = []
    gold_targets: dict[str, set] = defaultdict(set)
    for (arm, seed, epoch), want in sorted(jobs.items()):
        jd = camp / "draws" / arm / seed / epoch
        df, mf = jd / "draws.jsonl", jd / "manifest.json"
        read[str(df)], read[str(mf)] = _sha(df), _sha(mf)
        recs = {}
        for r in _lines(df):
            k = (r["target"], r.get("proof_sha"))
            if k in want and k not in recs:
                recs[k] = r
        missing = [k for k in want if k not in recs]
        if missing:
            raise SystemExit(f"{df}: {len(missing)} sampled candidates have no draw record, e.g. {missing[:2]}")
        od = out / "jobs" / arm / seed / epoch
        od.mkdir(parents=True, exist_ok=True)
        with open(od / "draws.jsonl", "w", encoding="utf-8") as fh:
            for k in sorted(recs):
                fh.write(json.dumps(recs[k], ensure_ascii=False, sort_keys=True) + "\n")
        (od / "manifest.json").write_bytes(mf.read_bytes())
        for (t, sha), r in sorted(recs.items()):
            sample_rows.append({"arm": arm, "seed": seed, "epoch": epoch, "target": t, "proof_sha": sha,
                                "row": r["row"], "c": r["c"]})
            gold_targets[arm].add(t)
    for arm, ts in sorted(gold_targets.items()):
        gd = camp / "controls" / arm / "gold"
        df, mf = gd / "draws.jsonl", gd / "manifest.json"
        read[str(df)], read[str(mf)] = _sha(df), _sha(mf)
        od = out / "jobs" / arm / "gold"
        od.mkdir(parents=True, exist_ok=True)
        n = 0
        with open(od / "draws.jsonl", "w", encoding="utf-8") as fh:
            for r in _lines(df):
                if r["target"] in ts and r.get("text") is not None:
                    fh.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
                    n += 1
        (od / "manifest.json").write_bytes(mf.read_bytes())
        print(f"{arm}: {n} gold records for {len(ts)} sampled targets", file=sys.stderr)
    doc = {"campaign": str(camp), "seed": int(args.seed), "per_stratum": int(args.per_stratum),
           "rule": "strata (arm, epoch), seeds pooled; distinct accepted (target, proof_sha) per verdict "
                   "file, sampled uniformly without replacement by random.Random(seed) over the sorted pool",
           "strata_sizes": {f"{a}/{e}": len(v) for (a, e), v in sorted(strata.items())},
           "sampled": {f"{a}/{e}": len(v) for (a, e), v in sorted(picked.items())}, "n_sampled": total,
           "rows": sample_rows, "inputs_sha256": read}
    (out / "sample.json").write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", "utf-8")
    print(f"{total} candidates in {len(picked)} strata -> {out}", file=sys.stderr)
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    sample = json.loads(Path(args.sample).read_text("utf-8"))
    vmap: dict[tuple[str, str], dict] = {}
    for vf in args.verdicts:
        arm = Path(vf).stem
        for o in _lines(Path(vf)):
            vmap[(arm, o["target"], o["proof_sha"])] = o
    per: dict[str, Counter] = defaultdict(Counter)
    outside: Counter = Counter()
    examples = []
    for r in sample["rows"]:
        o = vmap.get((r["arm"], r["target"], r["proof_sha"]))
        v = "missing" if o is None else o["verdict"]
        k = f"{r['arm']}/{r['epoch']}"
        per[k]["n"] += 1
        per[k][v] += 1
        per[r["arm"]]["n"] += 1
        per[r["arm"]][v] += 1
        per["ALL"]["n"] += 1
        per["ALL"][v] += 1
        if v == "refused_citation":
            for nm in o.get("cites_outside") or ():
                outside[nm] += 1
            if len(examples) < int(args.examples):
                examples.append({"stratum": k, "target": r["target"], "proof_sha": r["proof_sha"],
                                 "reason": o["reason"], "cites_outside": o.get("cites_outside")})
    gold: dict[str, Counter] = defaultdict(Counter)
    gold_refused = []
    root = Path(args.sample).parent
    for vf in args.verdicts:
        arm = Path(vf).stem
        gf = root / "jobs" / arm / "gold" / "draws.jsonl"
        if not gf.is_file():
            continue
        for g in _lines(gf):
            o = vmap.get((arm, g["target"], g["proof_sha"]))
            if o is None:
                gold[arm]["n"] += 1
                gold[arm]["missing"] += 1
                continue
            gold[arm]["n"] += 1
            gold[arm][o["verdict"]] += 1
            if o["verdict"] != "accepted" and len(gold_refused) < int(args.examples):
                gold_refused.append({"arm": arm, "target": o["target"], "verdict": o["verdict"],
                                     "reason": o["reason"], "cites_outside": o.get("cites_outside")})

    def rate(c: Counter, k: str) -> float | None:
        return round(c[k] / c["n"], 6) if c["n"] else None
    doc = {"sample": str(args.sample), "n_sampled": sample["n_sampled"],
           "per_stratum": {k: {**dict(sorted(c.items())), "refused_citation_frac": rate(c, "refused_citation")}
                           for k, c in sorted(per.items())},
           "gold": {k: {**dict(sorted(c.items())), "accept_frac": rate(c, "accepted")}
                    for k, c in sorted(gold.items())},
           "outside_constants_top": outside.most_common(40), "examples": examples,
           "gold_not_accepted_examples": gold_refused,
           "verdict_files_sha256": {str(v): _sha(Path(v)) for v in args.verdicts}}
    out = Path(args.out or Path(args.sample).with_name("report.json"))
    out.write_text(json.dumps(doc, indent=1, sort_keys=False) + "\n", "utf-8")
    print(json.dumps(doc["per_stratum"], indent=1), file=sys.stderr)
    print(json.dumps(doc["gold"], indent=1), file=sys.stderr)
    return 0


def cmd_stripped(args: argparse.Namespace) -> int:
    """The instrument's own control: re-verify every distinct (target, text) of an arm's regression
    verdicts under a STRIPPED base — the target alone, no slot, no core (and the release's ambient)
    — through the real oracle. The citation check must then refuse exactly the texts whose recorded
    `cites` name anything but the target, and accept the rest: a check that read no refs, or the
    wrong span, would accept them all. Report: agreement with that prediction."""
    from scmd.eval import v5e_cli as C
    from scmd.lean import v5e_verify as VV

    root = Path(args.sample).parent
    arm = str(args.arm)
    lines = list(_lines(root / "verdicts" / f"{arm}.jsonl"))
    texts: dict[tuple[str, str], str] = {}
    for jd in sorted((root / "jobs" / arm).rglob("draws.jsonl")):
        for r in _lines(jd):
            if r.get("text") is not None:
                texts[(r["target"], r["proof_sha"])] = r["text"]
    pins = VV.check_pins(args.scmd_bench, args.spec, args.release, expect_database_id=args.database_id or None)
    memory = VV.MemoryPolicy(cap_gb=int(args.cap_gb), heavy_cap_gb=int(args.heavy_cap_gb),
                             slice_cap_gb=int(args.slice_cap_gb))
    check = VV.bound_rowcheck(pins, jobs=int(args.jobs), reserve_gb=int(args.reserve_gb),
                              python=sys.executable, memory=memory)
    layer = C._layer(args.release, pins.database_id)
    amb = C.release_ambient(args.release)
    want = [o for o in lines if o["verdict"] == "accepted" and (o["target"], o["proof_sha"]) in texts]
    tg = C._targets(layer, sorted({(o["target"], int(o["const"])) for o in want}))
    seen, cands, pred = set(), [], {}
    for o in want:
        k = (o["target"], o["proof_sha"])
        if k in seen:
            continue
        seen.add(k)
        t = tg[o["target"]]
        b = VV.Base.build(t.const_id, [], [], name_parts=layer.parts, ambient=amb)
        cands.append((t, texts[k], b))
        own = VV._display(VV.user_parts(t.parts))
        pred[k] = ("refused_citation" if any(c != own for c in (o.get("cites") or ())) else "accepted")
    res = VV.verify(cands, check=check, memory=memory, progress=lambda m: print(m, file=sys.stderr))
    agree, cnt, bad = 0, Counter(), []
    for c in res.checked:
        k = (c.target, c.proof_sha)
        cnt[(pred[k], c.verdict)] += 1
        if pred[k] == c.verdict:
            agree += 1
        elif len(bad) < 10:
            bad.append({"target": c.target, "pred": pred[k], "got": c.verdict, "reason": c.reason})
    doc = {"arm": arm, "n": len(res.checked), "agree": agree,
           "table": {f"{p}->{g}": n for (p, g), n in sorted(cnt.items())}, "disagreements": bad,
           "wall_s": res.wall_s}
    out = root / f"stripped-{arm}.json"
    out.write_text(json.dumps(doc, indent=1) + "\n", "utf-8")
    print(json.dumps(doc, indent=1), file=sys.stderr)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sample")
    s.add_argument("--campaign", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--per-stratum", type=int, default=44)
    s.add_argument("--max-total", type=int, default=400)
    s.add_argument("--seed", type=int, default=20261024)
    s.set_defaults(func=cmd_sample)
    r = sub.add_parser("report")
    r.add_argument("--sample", required=True)
    r.add_argument("--verdicts", nargs="+", required=True, help="<arm>.jsonl per arm")
    r.add_argument("--examples", type=int, default=25)
    r.add_argument("--out", default="")
    r.set_defaults(func=cmd_report)
    c = sub.add_parser("stripped", help="the instrument's control: a stripped BASE must refuse what cites")
    c.add_argument("--sample", required=True)
    c.add_argument("--arm", required=True)
    for k, d in (("--release", None), ("--database-id", ""), ("--scmd-bench", None), ("--spec", None)):
        c.add_argument(k, required=d is None, default=d)
    for k, d in (("--jobs", 4), ("--cap-gb", 4), ("--heavy-cap-gb", 8), ("--slice-cap-gb", 16),
                 ("--reserve-gb", 12)):
        c.add_argument(k, type=int, default=d)
    c.set_defaults(func=cmd_stripped)
    args = ap.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
