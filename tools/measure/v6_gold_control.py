"""The v6a verifier's GOLD CONTROL (V6 generation WP-D, M7 brief Part 1 blockers 1 and 2).

    # 50 ok rows per family, straight from the release, as a draw file `v5e-verify` reads
    python tools/measure/v6_gold_control.py draw --release /data/scmd-bench/releases/v6a-<id> \
        --per-family init=50,std=50,mathlib=50 --seed 0 --out /data/scmd/scratch/v6/verify/gold150

    # the renamed-row study: N ok rows per family whose `renamed` is non-empty, annotated with
    # whether the compaction CHANGED their proof (text/modules/<M>.jsonl `row` records), then
    # `--changed-only N` keeps N of the changed ones for the --dense-names reject/derive comparison
    python tools/measure/v6_gold_control.py draw --release … --per-family mathlib=300,init=150,std=150 \
        --renamed-only --annotate-changed --changed-only 50 --seed 1 --out …/renamed50

WHAT IT BUILDS. No view and no model: each selected text row's served `proof` becomes one draw
record `{target, row, c, draw, text, proof_sha}` (the `v5e-draw` record shape `read_draws`
consumers read), keyed by the constant's display name (`Scmdb5Layer.name`, `name@module` on a
collision), so `v5e-verify --draws <out>` and `v5e-floor --targets-from-draws <out>` run on them
unchanged. Beside it: `rows.jsonl` (the selected rows' metadata: family, module, `renamed`, stmt form,
and the annotation), `manifest.json` (counts, seed, the release's database_id), and
`modules.json` (every module's family and ok-row count, which the tree smoke uses to pick modules).

FAMILIES are module-prefix families (`scmd.lean.v5e_verify.family_of_module`): init, std, mathlib,
ns_euler, p2m (P2M.*, Definitions.*, Theorems.*). Sampling is a seeded reservoir per family over ONE
stream of `text/rows.jsonl` (2.4 GB on v6a; nothing is held but the reservoirs), so a draw is
reproducible from (release, seed, quotas) and the file is read once.

A gold row is ACCEPTED by construction only if the verifier can see it: the control's accepted rate
per family is what the brief's blockers 1 (dense names) and 2 (the Init/Std axiom audit) predict to
fall, and the verdict reasons are what says which.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import random
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from scmd.lean.v5e_verify import family_of_module, proof_sha  # noqa: E402


def _lines(path: Path):
    with open(path, "rb") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def stream_sample(release: Path, quotas: dict[str, int], *, seed: int, renamed_only: bool,
                  log=print) -> tuple[dict[str, list[dict]], dict, dict]:
    """Reservoir-sample `quotas[family]` ok rows (with a proof) per family over one pass of
    `text/rows.jsonl`. Returns the samples, per-family counts and the per-module index."""
    rng = random.Random(seed)
    res: dict[str, list[dict]] = {f: [] for f in quotas}
    seen: dict[str, int] = collections.Counter()
    counts: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    modules: dict[str, dict] = {}
    t0 = time.time()
    n = 0
    for t in _lines(release / "text" / "rows.jsonl"):
        n += 1
        if n % 200000 == 0:
            log(f"  {n} rows, {time.time() - t0:.0f} s")
        fam = family_of_module(t["module"])
        c = counts[fam]
        c["rows"] += 1
        m = modules.setdefault(t["module"], {"family": fam, "n_rows": 0, "n_ok": 0, "n_ok_renamed": 0})
        m["n_rows"] += 1
        if t.get("status") != "ok" or "proof" not in t:
            continue
        c["ok"] += 1
        m["n_ok"] += 1
        if t.get("renamed"):
            c["ok_renamed"] += 1
            m["n_ok_renamed"] += 1
        if fam not in quotas:
            continue
        if renamed_only and not t.get("renamed"):
            continue
        seen[fam] += 1
        k = quotas[fam]
        rec = {"row": t["row"], "c": t["c"], "module": t["module"], "family": fam, "status": t["status"],
               "check": t.get("check"), "stmt": t.get("stmt"), "renamed": t.get("renamed") or [],
               "n_renamed": len(t.get("renamed") or []), "proof": t["proof"],
               "n_proof_locals": len(t.get("proof_locals") or [])}
        if len(res[fam]) < k:
            res[fam].append(rec)
        else:
            j = rng.randrange(seen[fam])
            if j < k:
                res[fam][j] = rec
    log(f"  {n} rows in {time.time() - t0:.0f} s")
    return res, {f: dict(c) for f, c in sorted(counts.items())}, modules


def annotate_changed(release: Path, rows: list[dict], log=print) -> dict:
    """For each sampled row, whether the text stage's compaction changed its PROOF (the served proof
    differs from the `row` record in `text/modules/<M>.jsonl`), and its statement render's original
    text. Reads only the sampled rows' modules."""
    by_mod: dict[str, list[dict]] = collections.defaultdict(list)
    for r in rows:
        by_mod[r["module"]].append(r)
    n = collections.Counter()
    for m, rs in sorted(by_mod.items()):
        want = {r["c"] for r in rs}
        orig: dict[int, dict] = {}
        rend: dict[tuple[int, str], dict] = {}
        p = release / "text" / "modules" / f"{m}.jsonl"
        if p.exists():
            for o in _lines(p):
                if o["t"] == "row" and o["const"] in want:
                    orig[o["const"]] = o
                elif o["t"] == "render" and o["const"] in want:
                    rend[(o["const"], o["form"])] = o
        for r in rs:
            o = orig.get(r["c"])
            if o is None:
                r["orig"] = "missing"
                n["orig_missing"] += 1
                continue
            r["proof_changed"] = o["proof"] != r["proof"]
            r["renamed_changed"] = (o.get("renamed") or []) != r["renamed"]
            sr = rend.get((r["c"], r["stmt"])) if r.get("stmt") else None
            r["stmt_orig"] = None if sr is None else sr.get("text")
            r["orig"] = "found"
            n["proof_changed" if r["proof_changed"] else "proof_unchanged"] += 1
    return dict(n)


def write_draws(out: Path, rows: list[dict], names: dict[int, str], *, meta: dict) -> None:
    out.mkdir(parents=True, exist_ok=True)
    used: dict[str, int] = {}
    for r in rows:
        key = names[r["c"]]
        if used.get(key, r["c"]) != r["c"]:
            key = f"{key}@{r['module']}"
        used[key] = r["c"]
        r["target"] = key
    with open(out / "draws.jsonl", "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps({"target": r["target"], "row": int(r["row"]), "c": int(r["c"]), "draw": 0,
                                 "text": r["proof"], "proof_sha": proof_sha(r["proof"]),
                                 "decode_error": None, "family": r["family"]},
                                ensure_ascii=False) + "\n")
    with open(out / "rows.jsonl", "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    keys = sorted(r["target"] for r in rows)
    meta = {**meta, "n": len(rows), "names_sha256": hashlib.sha256("\n".join(keys).encode()).hexdigest(),
            "per_family": dict(collections.Counter(r["family"] for r in rows)),
            "gold_control": True, "format": "scmd-v5e-draws/gold-control"}
    (out / "manifest.json").write_text(json.dumps(meta, indent=1, sort_keys=True) + "\n", "utf-8")


def cmd_draw(a: argparse.Namespace) -> int:
    release = Path(a.release)
    quotas = {}
    for part in a.per_family.split(","):
        f, k = part.split("=")
        quotas[f.strip()] = int(k)
    log = lambda s: print(s, file=sys.stderr, flush=True)  # noqa: E731
    log(f"streaming {release / 'text' / 'rows.jsonl'} (quotas {quotas}, seed {a.seed}, "
        f"renamed_only={a.renamed_only})")
    samples, counts, modules = stream_sample(release, quotas, seed=a.seed, renamed_only=a.renamed_only, log=log)
    rows = [r for f in quotas for r in samples[f]]
    ann = None
    if a.annotate_changed or a.changed_only:
        ann = annotate_changed(release, rows, log=log)
        log(f"annotated: {ann}")
    if a.changed_only:
        rng = random.Random(a.seed)
        changed = [r for r in rows if r.get("proof_changed")]
        rng.shuffle(changed)
        # as even a family mix as the sample allows
        by_f: dict[str, list[dict]] = collections.defaultdict(list)
        for r in changed:
            by_f[r["family"]].append(r)
        rows, i = [], 0
        fams = sorted(by_f)
        while len(rows) < a.changed_only and any(by_f.values()):
            f = fams[i % len(fams)]
            if by_f[f]:
                rows.append(by_f[f].pop())
            i += 1
    rows.sort(key=lambda r: (r["family"], r["module"], r["row"]))
    from scmd.data.view.source2 import Scmdb5Layer
    layer = Scmdb5Layer(release)
    names = {r["c"]: layer.name(r["c"]) for r in rows}
    out = Path(a.out)
    write_draws(out, rows, names, meta={"release": str(release), "database_id": layer.database_id,
                                        "seed": a.seed, "quotas": quotas, "renamed_only": a.renamed_only,
                                        "changed_only": a.changed_only, "annotation": ann,
                                        "family_counts": counts})
    (out / "modules.json").write_text(json.dumps(modules, sort_keys=True) + "\n", "utf-8")
    man = json.loads((out / "manifest.json").read_text())
    print(json.dumps({k: man[k] for k in ("n", "per_family", "names_sha256", "annotation", "family_counts")},
                     indent=1))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="v6_gold_control")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("draw", help="sample gold rows from the release into a draw file")
    p.add_argument("--release", required=True)
    p.add_argument("--per-family", required=True, help="family=N,... over init, std, mathlib, ns_euler, p2m")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--renamed-only", action="store_true", help="only rows whose `renamed` is non-empty")
    p.add_argument("--annotate-changed", action="store_true",
                   help="read each row's text/modules record: did the compaction change its proof?")
    p.add_argument("--changed-only", type=int, default=0, help="keep N compaction-changed rows (implies annotate)")
    p.add_argument("--out", required=True)
    p.set_defaults(func=cmd_draw)
    a = ap.parse_args(argv)
    return a.func(a)


if __name__ == "__main__":
    sys.exit(main())
