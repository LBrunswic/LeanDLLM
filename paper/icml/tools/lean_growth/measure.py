"""Entry point: public Lean 4 source on GitHub, quarter by quarter.

    python3 measure.py enumerate      # all non-fork primary-language-Lean repos (search API)
    python3 measure.py languages      # linguist bytes for repos >= 10 MB pack
    bash clone_big.sh                 # bare clones of mathlib4 + the big landmarks
    python3 measure.py head [K]       # landmarks + top-K by Lean bytes, exact quarterly snapshots
    python3 measure.py history        # library + landmark blob histories (stale-copy dedup)
    python3 measure.py tail           # stratified sample of the rest (HEAD trees)
    python3 measure.py tailhistory    # exact quarterly snapshots of sampled tail repos
    python3 measure.py lines          # exact line counts for clone blobs; sample for API blobs
    python3 measure.py tokens         # bytes/token: curated + population-weighted (scmd-hf env)
    python3 measure.py aggregate      # -> paper/icml/data/lean_growth.json
    python3 measure.py all [K]

Raw API responses are cached under $LEAN_GROWTH_WORK (default /data/scmd/scratch/lean-growth),
so `aggregate` (and any re-run) replays from disk.
"""
from __future__ import annotations

import base64
import json
import random
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from ghapi import WORK, get  # noqa: E402
from snapshot import (CLONES, DATES, QUARTERS, blobs_at, clone_lines, end_of, load,  # noqa: E402
                      n_paths_at)

OUT = HERE.parent.parent / "data" / "lean_growth.json"
LINES = WORK / "lines.json"
BIG = 1_000_000  # a .lean blob above 1 MB is almost always generated data (certificates, tables)


def ts(s: str) -> float:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()


def head_records():
    head = json.loads((WORK / "head.json").read_text())
    recs = []
    for h in head:
        if h["lean3"]:
            continue
        for b in h["branches"]:
            r = load(h["full_name"], b)
            if r is not None:
                recs.append((h, b, r))
    # attribution order: earliest public first, then name
    recs.sort(key=lambda x: (x[0]["created_at"], x[0]["full_name"], x[1]))
    return head, recs


# ------------------------------------------------------------------------------- lines
def cmd_lines():
    _, recs = head_records()
    lines = json.loads(LINES.read_text()) if LINES.exists() else {"exact": {}, "api_sample": {}}
    for h, b, r in recs:
        if r["backend"] != "clone":
            continue
        shas = set()
        for d in DATES:
            shas |= set(blobs_at(r, d))
        todo = sorted(s for s in shas if s not in lines["exact"])
        if todo:
            lines["exact"].update(clone_lines(h["full_name"], todo))
            print(h["full_name"], b, len(todo), flush=True)
    # API blobs: a byte-weighted random sample of distinct blobs, fetched raw, giving a
    # lines-per-byte ratio that is unbiased for the API-measured BYTES (dominated by big files)
    api = {}
    for h, b, r in recs:
        if r["backend"] == "api":
            for d in DATES:
                for s, sz in blobs_at(r, d).items():
                    api.setdefault(s, (h["full_name"], sz))
    keys = sorted(api)
    weights = [api[k][1] for k in keys]
    rng = random.Random(0)
    pick = rng.choices(keys, weights=weights, k=300) if keys else []
    for s in pick:
        if s in lines["api_sample"]:
            continue
        name, sz = api[s]
        if sz > 60_000_000:
            continue
        bl = get(f"/repos/{name}/git/blobs/{s}")
        if not bl or bl.get("encoding") != "base64":
            continue
        data = base64.b64decode(bl["content"])
        lines["api_sample"][s] = [len(data), data.count(b"\n") + (1 if data and not data.endswith(b"\n") else 0)]
    lines["api_pick"] = pick
    LINES.write_text(json.dumps(lines))
    print("exact", len(lines["exact"]), "api sample", len(lines["api_sample"]))


# ------------------------------------------------------------------------------- tail estimator
ERAS = [("2024-12-31", "<=2024"), ("2025-12-31", "2025"), ("2026-06-30", "2026H1"),
        ("2099-12-31", "2026H2")]


def era(created_at: str) -> str:
    for cut, name in ERAS:
        if created_at <= end_of(cut):
            return name
    return ERAS[-1][1]


def tail_estimate(head_union_all: set, langs: dict, n_boot: int = 1000):
    """Post-stratified ratio estimator for the tail.

    Cells = pack-size stratum x creation era (simple random sampling within a size stratum makes
    each era sub-sample a random sample of its cell). Per cell and date:
        tail_cell(d) = [sum_i novel_i(d) / sum_i aux_i] * sum_{j in cell} aux_j
    where aux is linguist Lean bytes (stratum A) or pack KB (B-D), and novel_i(d) is the sampled
    repo's .lean bytes at d not already in the head (any date) or in the library histories —
    MEASURED at d from an exact snapshot for repos created by 2026-09-30, the HEAD tree otherwise.
    """
    from tail import N_PER_STRATUM, population, stratum
    sample = [json.loads(l) for l in (WORK / "tail_sample.jsonl").open()]
    pop = population()
    occ = {}
    for s in sample:
        for sha in s["blobs"]:
            occ[sha] = occ.get(sha, 0) + 1

    def aux(r):
        return langs.get(r["full_name"], 0) if stratum(r["size"]) == "A" else r["size"]

    n_measured = 0
    for s in sample:
        rec = load(s["full_name"], s["default_branch"]) if s["created_at"] <= end_of("2026-09-30") else None
        s["by_date"] = {}
        for d in DATES:
            if s["lean3"] or s["empty"] or s["created_at"] > end_of(d):
                bl = {}
            elif rec is not None:
                bl = blobs_at(rec, d)
            elif d == DATES[-1]:
                bl = s["blobs"]
            else:
                bl = {}
            nov = {k: v for k, v in bl.items() if k not in head_union_all}
            s["by_date"][d] = (sum(nov.values()),
                               sum(v for k, v in nov.items() if occ.get(k, 1) <= 1),
                               sum(v for v in nov.values() if v <= BIG),
                               len(nov), 1 if bl else 0)
        n_measured += rec is not None
    cells = {}
    for s in sample:
        cells.setdefault((s["stratum"], era(s["created_at"])), [[], []])[0].append(s)
    for r in pop:
        key = (stratum(r["size"]), era(r["created_at"]))
        cells.setdefault(key, [[], []])[1].append(r)
    rng = random.Random(0)
    out = {d: {"central": 0.0, "low": 0.0, "high": 0.0, "low_dupfree": 0.0, "central_small": 0.0,
               "files_central": 0.0, "repos_central": 0.0} for d in DATES}
    diag = {"n_sample": len(sample), "n_sample_with_measured_history": n_measured, "cells": {}}
    for (st, er), (smp, pp) in sorted(cells.items()):
        AUX = sum(aux(r) for r in pp)
        if not smp:
            # an unsampled cell: borrow the stratum's pooled ratio (recorded in diag)
            smp = [s for s in sample if s["stratum"] == st]
        xs = sum(aux(s) for s in smp) or 1
        boots = [[rng.choice(smp) for _ in smp] for _ in range(n_boot)]
        cd = {"population": len(pp), "sample": len(smp), "aux_total": AUX,
              "aux": "linguist Lean bytes" if st == "A" else "pack KB",
              "tail_bytes_by_date": {}}
        for d in DATES:
            nov = sum(s["by_date"][d][0] for s in smp)
            R = nov / xs
            rb = sorted(sum(s["by_date"][d][0] for s in b) / (sum(aux(s) for s in b) or 1)
                        for b in boots)
            lo, hi = rb[int(0.05 * n_boot)], rb[int(0.95 * n_boot)]
            R_unsh = sum(s["by_date"][d][1] for s in smp) / xs
            out[d]["central"] += R * AUX
            out[d]["low"] += lo * AUX
            out[d]["low_dupfree"] += min(lo, R_unsh) * AUX
            out[d]["high"] += hi * AUX
            out[d]["central_small"] += sum(s["by_date"][d][2] for s in smp) / xs * AUX
            out[d]["files_central"] += sum(s["by_date"][d][3] for s in smp) / xs * AUX
            frac = sum(s["by_date"][d][4] for s in smp) / len(smp)
            out[d]["repos_central"] += frac * len(pp)
            cd["tail_bytes_by_date"][d] = [round(R * AUX), round(lo * AUX), round(hi * AUX)]
        diag["cells"][f"{st}/{er}"] = cd
    diag["strata_sample_sizes"] = N_PER_STRATUM
    return out, diag


# ------------------------------------------------------------------------------- aggregate
def cmd_aggregate():
    head, recs = head_records()
    lines = json.loads(LINES.read_text()) if LINES.exists() else {"exact": {}, "api_sample": {}}
    exact = lines["exact"]
    for _, _, r in recs:  # the shallow-fetch back end counts lines while the blobs are on disk
        exact.update(r.get("lines", {}))
    # byte-weighted sample: mean of lines/byte over the draws estimates lines per byte
    smp = [lines["api_sample"][k] for k in lines.get("api_pick", []) if k in lines["api_sample"]]
    lpb = (sum(n / max(1, a) for a, n in smp) / len(smp)) if smp else 1 / 40.0
    bpl_api = 1 / lpb
    langs = {}
    if (WORK / "languages.jsonl").exists():
        for l in (WORK / "languages.jsonl").open():
            r = json.loads(l)
            langs[r["full_name"]] = r["lean_bytes"]
    tok = json.loads((WORK / "tokens.json").read_text()) if (WORK / "tokens.json").exists() else None
    tp = WORK / "tokens_population.json"
    tokpop = json.loads(tp.read_text()) if tp.exists() else None
    if tokpop and "by_date" not in tokpop:
        tokpop = None

    # lines for blobs without an exact count: bytes/line by size class, pooled over exact blobs
    sb = sl = bb = bl_ = 0
    sizes = {}
    for _, _, r in recs:
        for d in DATES:
            sizes.update(blobs_at(r, d))
    for sha, n in exact.items():
        z = sizes.get(sha)
        if z is None:
            continue
        if z <= BIG:
            sb, sl = sb + z, sl + n
        else:
            bb, bl_ = bb + z, bl_ + n
    bpl_small = sb / max(1, sl)
    bpl_big = bb / max(1, bl_) if bl_ else bpl_small

    def nlines(sha, size):
        if sha in exact:
            return exact[sha]
        return size / (bpl_small if size <= BIG else bpl_big)

    # history-aware dedup: blobs mathlib4/lean4/batteries published on their main branch
    hist = json.loads((WORK / "history.json").read_text()) if (WORK / "history.json").exists() else {}
    # libraries and landmarks are attributed first, so a verbatim copy never takes their bytes
    first = {o for v in hist.values() for o in [v[1]]}
    recs.sort(key=lambda x: (x[0]["full_name"] not in first, x[0]["created_at"], x[0]["full_name"], x[1]))

    head_union_all = set(hist)
    for _, _, r in recs:
        for d in DATES:
            head_union_all |= set(blobs_at(r, d))
    tail, tail_diag = tail_estimate(head_union_all, langs)

    quarters, top_final = [], None
    for date, label in QUARTERS:
        tcut = ts(end_of(date))
        seen, strict, lm = {}, {}, {}
        stale = 0
        per_repo = {}
        raw_bytes = raw_paths = 0
        for h, b, r in recs:
            bl = blobs_at(r, date)
            if not bl:
                continue
            key = h["full_name"] + ("" if b == h["branches"][0] else f"@{b}")
            pr = per_repo.setdefault(key, {"repo": key, "landmark_2026": h["landmark_2026"],
                                           "created_at": h["created_at"], "raw_bytes": 0,
                                           "unique_bytes": 0, "unique_lines": 0.0, "unique_files": 0,
                                           "stale_library_copy_bytes": 0, "paths": 0})
            pr["raw_bytes"] += sum(bl.values())
            pr["paths"] += n_paths_at(r, date)
            raw_bytes += sum(bl.values())
            raw_paths += n_paths_at(r, date)
            for sha, sz in bl.items():
                strict.setdefault(sha, sz)
                if h["landmark_2026"]:
                    lm.setdefault(sha, sz)
                if sha in seen:
                    continue
                hv = hist.get(sha)
                if hv is not None and hv[0] <= tcut and hv[1] != h["full_name"]:
                    pr["stale_library_copy_bytes"] += sz  # an older version of a library file
                    stale += sz
                    seen[sha] = None
                    continue
                seen[sha] = sz
                pr["unique_bytes"] += sz
                pr["unique_lines"] += nlines(sha, sz)
                pr["unique_files"] += 1
        live = {k: v for k, v in seen.items() if v is not None}
        head_bytes = sum(live.values())
        head_lines = sum(nlines(k, v) for k, v in live.items())
        lm_bytes = sum(v for k, v in lm.items() if live.get(k) is not None)
        head_small = sum(z for z in live.values() if z <= BIG)
        mathlib = per_repo.get("leanprover-community/mathlib4", {}).get("raw_bytes", 0)
        t = tail[date]
        tail_lines = t["central_small"] / bpl_small + (t["central"] - t["central_small"]) / bpl_big
        q = {
            "date": date, "label": label,
            "bytes": round(head_bytes + t["central"]),
            "lines": round(head_lines + tail_lines),
            "files": round(len(live) + t["files_central"]),
            "repos": round(len(per_repo) + t["repos_central"]),
            "bytes_low": round(head_bytes + t["low_dupfree"]),
            "bytes_high": round(head_bytes + t["high"]),
            "bytes_mathlib": mathlib,
            "bytes_lean_core": per_repo.get("leanprover/lean4", {}).get("raw_bytes", 0),
            "bytes_landmarks_2026": lm_bytes,
            "bytes_except_landmarks_2026": round(head_bytes - lm_bytes + t["central"]),
            "bytes_in_files_le_1MB": round(head_small + t["central_small"]),
            "bytes_in_files_gt_1MB": round(head_bytes - head_small + t["central"] - t["central_small"]),
            "bytes_head_exact": head_bytes, "lines_head": round(head_lines),
            "files_head_distinct": len(live), "repos_head": len(per_repo),
            "bytes_tail_est": round(t["central"]),
            "bytes_tail_low": round(t["low_dupfree"]), "bytes_tail_high": round(t["high"]),
            "dedup": {
                "head_bytes_raw_before_dedup": raw_bytes, "head_paths_raw": raw_paths,
                "head_bytes_strict_blob_dedup": sum(strict.values()),
                "head_bytes_stale_library_copies_removed": stale,
            },
        }
        if tokpop and date in tokpop["by_date"]:
            q["bytes_per_token"] = tokpop["by_date"][date]["bytes_per_token"]
            for k, v in q["bytes_per_token"].items():
                q[f"tokens_{k}"] = round(q["bytes"] / v)
                q[f"tokens_{k}_low"] = round(q["bytes_low"] / v)
                q[f"tokens_{k}_high"] = round(q["bytes_high"] / v)
        if tok:
            for k, v in tok["pooled"]["bytes_per_token"].items():
                q[f"tokens_{k}_at_curated_ratio"] = round(q["bytes"] / v)
        quarters.append(q)
        top_final = sorted(per_repo.values(), key=lambda p: -p["unique_bytes"])
    for p in top_final:
        p["unique_lines"] = round(p["unique_lines"])
    # how often each landmark was re-published verbatim (>50% of its bytes) by another repo
    LANDMARK_COPIES = {}
    last = DATES[-1]
    for h0, b0, r0 in recs:
        if not h0["landmark_2026"]:
            continue
        ref = blobs_at(r0, last)
        rb = sum(ref.values())
        if not rb:
            continue
        n = cb = 0
        for h, b, r in recs:
            if h["full_name"] == h0["full_name"]:
                continue
            sh = sum(v for k, v in blobs_at(r, last).items() if k in ref)
            if sh > 0.5 * rb:
                n, cb = n + 1, cb + sh
        LANDMARK_COPIES[h0["full_name"] + ("" if b0 == h0["branches"][0] else f"@{b0}")] = {
            "landmark_bytes": rb, "head_repos_with_majority_copy": n, "copied_bytes_raw": cb}
    res = {
        "measured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "method": ("Distinct (blob-SHA-deduplicated) .lean files on public GitHub, excluding forks and "
                   "stale copies (any blob that mathlib4, lean4, batteries, Lean 3 mathlib or a cloned "
                   "2026 landmark had already published on its main branch before the date, found in "
                   "another repository), "
                   "paths under .lake/, lake-packages/, build/, _target/, and Lean 3 projects. Head "
                   "(landmarks + top repos by linguist Lean bytes) snapshotted exactly at each quarter "
                   "end on the default branch (plus named landmark branches), counted from the repo's "
                   "GitHub creation date; tail estimated from a stratified random sample of HEAD trees "
                   "with ratio estimators and created/pushed-date interpolation. See "
                   "paper/icml/tools/lean_growth/README.md."),
        "work_dir": str(WORK),
        "bytes_per_line": {"files_le_1MB_exact_pooled": bpl_small, "files_gt_1MB_exact_pooled": bpl_big,
                           "api_byte_weighted_sample_crosscheck": bpl_api,
                           "n_blobs_exact": len(exact)},
        "bytes_per_token": {
            "note": ("tokens_<tok> per quarter use that quarter's population-weighted ratio (a "
                     "byte-weighted random draw of 150 distinct blobs from the head's deduplicated "
                     "set at that date, first 256 KB of each). 'curated' is ~1 MB of whole files "
                     "from each of five named sources; it describes human/landmark source, not the "
                     "late-2026 population, which is dominated by numeral-heavy generated files "
                     "that Qwen3/DeepSeek tokenizers split digit by digit."),
            "population_by_date": ({d: v["bytes_per_token"] for d, v in tokpop["by_date"].items()}
                                   if tokpop else None),
            "curated_pooled": tok["pooled"]["bytes_per_token"] if tok else None,
            "curated_per_source": ({k: v["bytes_per_token"] for k, v in tok["per_source"].items()}
                                   if tok else None),
        },
        "tail_strata": tail_diag,
        "head": [{k: h[k] for k in ("full_name", "branches", "created_at", "landmark_2026", "lean3",
                                    "lean_bytes_linguist", "why")} for h in head],
        "quarters": quarters,
        "top_repos": top_final[:40],
        "named_repos": [p for p in top_final if p["landmark_2026"] or p["repo"].split("@")[0] in
                        {"leanprover-community/mathlib4", "leanprover/lean4",
                         "leanprover-community/batteries", "AlexKontorovich/PrimeNumberTheoremAnd",
                         "ImperialCollegeLondon/FLT"}],
        "landmark_verbatim_copies_q4": LANDMARK_COPIES,
    }
    qd = {q["date"]: q for q in quarters}
    q25, q26 = qd.get("2025-12-31"), qd.get(DATES[-1])
    if q25 and q26:
        res["verdict_on_intro_claim"] = {
            "claim": ("public Lean went from 85 MB of source at the end of 2025, essentially mathlib, "
                      "to about 9 GB in December 2026, a hundredfold in one year (1-intro.tex:44)"),
            "mathlib4_2025_12_31_bytes": q25["bytes_mathlib"],
            "all_distinct_2025_12_31_bytes": [q25["bytes_low"], q25["bytes"], q25["bytes_high"]],
            "all_distinct_2026_12_23_bytes": [q26["bytes_low"], q26["bytes"], q26["bytes_high"]],
            "growth_factor": [q26["bytes_low"] / q25["bytes_high"], q26["bytes"] / q25["bytes"],
                              q26["bytes_high"] / q25["bytes_low"]],
            "reading": ("85 MB matches mathlib4 alone at end-2025, but mathlib was ~7% of distinct public "
                        "Lean 4 then, so 'essentially mathlib' fails; '9 GB in December 2026' is ~50x "
                        "too low (it matches the 2026-Q2 level); growth was >300-fold, not 100-fold."),
        }
    res["caveats"] = [
        "GitHub only: GitLab, Codeberg, self-hosted forges, arXiv/Zenodo tarballs and private repos are not counted.",
        "Enumeration uses search language:Lean (PRIMARY language); repos with Lean as a secondary language are missed unless named.",
        "Forks excluded by GitHub's fork flag; default branches only (plus riemann-hypothesis@original).",
        "Repos count from GitHub created_at (private-then-public repos counted early); deleted repos are invisible, so past quarters are survivorship lower bounds.",
        "Blob-SHA dedup merges exact copies only; near-copies inflate the total (upper bound on semantically distinct source).",
        "Tail (16% of bytes at 2026-Q4, 42% at 2024-Q4) is a post-stratified ratio estimate from 850 sampled repos; between-tail duplication is not merged.",
        "Lean 3 excluded by root-file heuristic plus Lean 3 mathlib history; other Lean 3 inside Lean 4 repos would count.",
        "Machine- vs human-written is not measured; 2026 growth is dominated by repos created after July 2026, much of it generated (certificates, enumerations); bytes in >1 MB files are reported separately as a conservative marker.",
        "Token totals use per-quarter population-weighted bytes/token (150 byte-weighted draws, ~+-10%); Qwen3/DeepSeek split digits, so numeral-heavy generated files cost ~1 byte/token.",
    ]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1))
    for q in quarters:
        print(f"{q['label']:>20} bytes {q['bytes']/1e6:9.1f} MB  [{q['bytes_low']/1e6:8.1f}, "
              f"{q['bytes_high']/1e6:8.1f}]  head {q['bytes_head_exact']/1e6:8.1f}  tail "
              f"{q['bytes_tail_est']/1e6:7.1f}  mathlib {q['bytes_mathlib']/1e6:6.1f}  lm "
              f"{q['bytes_landmarks_2026']/1e6:7.1f}  repos {q['repos']}")
    print("wrote", OUT)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    rest = sys.argv[2:]
    py = sys.executable
    hf = str(Path.home() / "miniconda3/envs/scmd-hf/bin/python")

    def run(script, *a, interp=py):
        subprocess.run([interp, str(HERE / script), *a], check=True)

    if cmd in ("enumerate", "all"):
        run("enumerate_repos.py")
    if cmd in ("languages", "all"):
        run("languages.py")
    if cmd == "all":
        subprocess.run(["bash", str(HERE / "clone_big.sh")], check=True)
    if cmd in ("head", "all"):
        run("head.py", *rest)
    if cmd in ("history", "all"):
        run("history.py")
    if cmd in ("tail", "all"):
        run("tail.py")
    if cmd in ("tailhistory", "all"):
        run("tail.py", "history")
    if cmd in ("lines", "all"):
        cmd_lines()
    if cmd in ("tokens", "all"):
        run("tokens.py", interp=hf)
        run("tokens_population.py", interp=hf)
    if cmd in ("aggregate", "all"):
        cmd_aggregate()


if __name__ == "__main__":
    main()
