#!/usr/bin/env python3
"""Discovery beyond Reservoir: the GitHub sweep, the index refresh, and the agent-lead merge.

WHY THIS EXISTS
───────────────
`reservoir_cohort.py`'s discovery boundary is Reservoir index membership — 796 packages at the
committed head, which is what a *registry* sees: packages that registered. GitHub's own language
index sees 28,078 repos reporting Lean as primary language (2026-08-11), 6,215 of them at
`size >= 64 KB`, the recall-safe floor for the `usable_proof_decls >= 100` rubric (a repo with 100
provable declarations is tens of Lean files; 64 KB under-shoots it deliberately). So Reservoir
covers ~13% of the sizeable pool, and everything this tool emits is the other 87% — candidates for
exactly the same `source_audit.py` → `source_admit.py` rubric S19 pre-registered. Discovery adds no
new decision; it widens the pool the existing rule runs over.

FOUR CHANNELS, ONE OUTPUT
─────────────────────────
* **`github-language`** — `search/repositories` over `language:Lean size:>=64`, sharded by
  `created:` date ranges because the search API caps any one query at 1,000 rows. The sharding is
  recursive bisection on the date range, so it is total by construction: a shard either fits under
  the cap or splits. Forks are excluded (the API's default); archived repos are KEPT — content is
  content, per the standing scope decision (all proofs are admitted: certification, mathematics,
  logic, exercises).
* **`github-codesearch`** — one `search/code` pass for `lean-toolchain` files, because a repo where
  Lean is not the PRIMARY language never matches `language:Lean` (monorepos, doc-heavy artifacts,
  Lean-under-Python). Code search caps at 1,000 results and cannot be sharded by date, so this
  channel is explicitly TRUNCATED and says so in the output rather than reading as coverage.
* **`reservoir-refresh`** — the index re-cloned at today's HEAD: new v4.31 as-committed candidates
  that entered Reservoir after the committed cohort's head are listed for the S19 pipeline (they are
  Reservoir's, not this sweep's — they appear under `refresh`, never under `candidates`).
* **`agent-web`** — leads from parallel web-search agents (community indexes, academic artifacts,
  non-GitHub forges, teaching repos), merged from JSON files. A lead is a POINTER, not a
  measurement: it enters the same classify/dedup/audit path as every API row.

WHAT "CLASSIFIED" MEANS, AND WHY IT HAPPENS BEFORE ANY CLONE
────────────────────────────────────────────────────────────
Stage 1 fetches each candidate's `lean-toolchain` raw (one HTTPS request, no clone) and buckets it:
`pin_v431` (joins cohort A's sweep), `other_pin` (sizes the cohort-B decision — the evidence the
deferred "two more pins, two more ambient tables" call needs), `lean3_or_none` (no Lean 4 Lake
project at HEAD; excluded from audit, counted). Only Lean-4 buckets are worth a shallow clone, and
the bucket sizes are the funnel the output records.

Everything network-dependent is cached in `--state` keyed by query/name, so a re-run is incremental
and the committed artifact records what the sweep could and could not have seen: the full query
set, per-query totals, retrieval timestamp, and every truncation by name (no silent caps).

Provenance, not measurement: content properties stay `source_audit.py`'s job. No Lean toolchain,
no `$data_root`.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reservoir_cohort as rc  # noqa: E402

#: `language:Lean` alone matches 28k repos, most under a kilobyte of actual Lean. 64 KB is the
#: recall-safe floor for the 100-usable-decl rubric: mathlib averages ~4.4 KB/theorem-bearing file,
#: so 100 provable decls is comfortably above 64 KB in every corpus measured so far, and the floor
#: is recorded here precisely because it IS a cap — anything under it is invisible to this channel.
REPO_QUERY = "language:Lean size:>=64"
CODE_QUERY = "leanprover filename:lean-toolchain"  # content term required by the code-search API

SEARCH_SLEEP_S = 2.2  # 30 requests/min on search/repositories
CODE_SLEEP_S = 6.5    # 10 requests/min on search/code
GITHUB_EPOCH = date(2008, 1, 1)


def _gh(path: str, params: list[tuple[str, str]], tries: int = 3) -> dict:
    cmd = ["gh", "api", "-X", "GET", path]
    for k, v in params:
        cmd += ["-f" if not v.isdigit() else "-F", f"{k}={v}"]
    for attempt in range(tries):
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode == 0:
            return json.loads(r.stdout)
        err = (r.stderr or "").strip()
        if attempt + 1 < tries:
            # Secondary rate limits answer 403 with a retry hint; a flat sleep covers both.
            time.sleep(35 if "rate limit" in err.lower() or "403" in err else 5)
            continue
        raise RuntimeError(f"gh api {path} failed: {err[:300]}")
    raise AssertionError("unreachable")


def _total(q: str) -> int:
    n = _gh("search/repositories", [("q", q), ("per_page", "1")])["total_count"]
    time.sleep(SEARCH_SLEEP_S)
    return int(n)


def _repo_row(item: dict, channel: str) -> dict:
    lic = item.get("license") or {}
    return {
        "full_name": item["full_name"],
        "repo_url": item.get("html_url") or f"https://github.com/{item['full_name']}",
        "host": "github",
        "channel": channel,
        "default_branch": item.get("default_branch") or "HEAD",
        "size_kb": item.get("size"),
        "stars": item.get("stargazers_count"),
        "created_at": item.get("created_at"),
        "pushed_at": item.get("pushed_at"),
        "archived": bool(item.get("archived")),
        "license": lic.get("spdx_id"),
        "description": (item.get("description") or "")[:300] or None,
    }


def shard_repo_search(state: Path) -> tuple[list[dict], dict[str, dict]]:
    """Enumerate `REPO_QUERY` completely by bisecting `created:` ranges under the 1,000-row cap."""
    cache_path = state / "repo_search.json"
    cache: dict = json.loads(cache_path.read_text()) if cache_path.exists() else {"queries": {}, "rows": {}}

    def paginate(q: str, total: int) -> None:
        got: list[dict] = []
        for page in range(1, min((min(total, 1000) + 99) // 100, 10) + 1):
            data = _gh("search/repositories",
                       [("q", q), ("per_page", "100"), ("page", str(page))])
            items = data.get("items") or []
            got.extend(items)
            time.sleep(SEARCH_SLEEP_S)
            if len(items) < 100:
                break
        for it in got:
            cache["rows"][it["full_name"]] = _repo_row(it, "github-language")
        entry = {"total_count": total, "retrieved": len(got)}
        if total > 1000:
            entry["truncated"] = True  # a single day over the cap — named, never silent
        cache["queries"][q] = entry
        cache_path.write_text(json.dumps(cache))
        print(f"  {q}  total {total}  retrieved {len(got)}", flush=True)

    def sweep(lo: date, hi: date) -> None:
        q = f"{REPO_QUERY} created:{lo.isoformat()}..{hi.isoformat()}"
        if q in cache["queries"]:
            return
        n = _total(q)
        if n <= 1000 or lo == hi:
            paginate(q, n)
            return
        mid = lo + timedelta(days=(hi - lo).days // 2)
        sweep(lo, mid)
        sweep(mid + timedelta(days=1), hi)

    sweep(GITHUB_EPOCH, date.today())
    return list(cache["rows"].values()), cache["queries"]


def code_search(state: Path) -> tuple[list[dict], dict]:
    cache_path = state / "code_search.json"
    if cache_path.exists():
        c = json.loads(cache_path.read_text())
        return list(c["rows"].values()), c["meta"]
    rows: dict[str, dict] = {}
    total = 0
    for page in range(1, 11):
        data = _gh("search/code", [("q", CODE_QUERY), ("per_page", "100"), ("page", str(page))])
        total = data.get("total_count", total)
        items = data.get("items") or []
        for it in items:
            repo = it.get("repository") or {}
            if repo.get("fork"):
                continue
            name = repo.get("full_name")
            if name and name not in rows:
                rows[name] = {
                    "full_name": name,
                    "repo_url": repo.get("html_url") or f"https://github.com/{name}",
                    "host": "github",
                    "channel": "github-codesearch",
                    "default_branch": "HEAD",  # code search omits it; the raw fetch falls back
                    "size_kb": None, "stars": None, "created_at": None, "pushed_at": None,
                    "archived": False, "license": None,
                    "description": (repo.get("description") or "")[:300] or None,
                }
        time.sleep(CODE_SLEEP_S)
        if len(items) < 100:
            break
    meta = {"q": CODE_QUERY, "total_count": total, "retrieved": len(rows),
            "truncated": total > 1000}
    cache_path.write_text(json.dumps({"rows": rows, "meta": meta}))
    return list(rows.values()), meta


def reservoir_known(index_root: Path) -> tuple[set[str], str]:
    """Every package's github `owner/name` (lowercased) at the index's current head."""
    known: set[str] = set()
    for pkg_dir, meta in rc.iter_packages(index_root):
        url = rc._repo_url(meta)
        tail = url.split("github.com/")[-1].removesuffix(".git").strip("/").lower()
        if url and "github.com/" in url and tail:
            known.add(tail)
        full = meta.get("fullName")
        if isinstance(full, str) and full:
            known.add(full.lower())
    head = subprocess.run(["git", "-C", str(index_root), "rev-parse", "HEAD"],
                          capture_output=True, text=True).stdout.strip()
    return known, head


def refresh_diff(index_root: Path, committed_cohort: Path, prefix: str) -> dict:
    """New v4.31 as-committed candidates that entered Reservoir after the committed head."""
    fresh, _ = rc.select(index_root, prefix)
    old = {c["full_name"].lower() for c in json.loads(committed_cohort.read_text())["candidates"]}
    new = [rc.asdict(c) if hasattr(rc, "asdict") else c.__dict__ for c in fresh
           if c.as_committed and c.full_name.lower() not in old]
    return {"new_as_committed_candidates": sorted((dict(c) for c in new),
                                                  key=lambda c: c["full_name"]),
            "committed_cohort_head": json.loads(committed_cohort.read_text())["index_head"]}


def classify_toolchain(tc: str | None) -> str:
    if not tc:
        return "lean3_or_none"
    tc = tc.strip()
    if tc.startswith("leanprover/lean4:v4.31"):
        return "pin_v431"
    if tc.startswith("leanprover/lean4:") or "lean4" in tc:
        return "other_pin"
    return "lean3_or_none"  # leanprover-community/lean:3.x, or not a toolchain at all


def _raw_toolchain(full_name: str, branch: str) -> tuple[str, str | None]:
    for ref in dict.fromkeys([branch, "HEAD"]):
        url = f"https://raw.githubusercontent.com/{full_name}/{ref}/lean-toolchain"
        try:
            with urllib.request.urlopen(url, timeout=15) as resp:
                return full_name, resp.read(200).decode("utf-8", errors="replace").strip()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                continue
            return full_name, None
        except (urllib.error.URLError, TimeoutError, OSError):
            return full_name, None
    return full_name, ""


def fetch_toolchains(rows: list[dict], state: Path, workers: int) -> dict[str, str | None]:
    """`full_name -> lean-toolchain content` ("" = confirmed absent, None = fetch error).

    Errors are retried on the next run rather than classified: an unreachable repo bucketed as
    `lean3_or_none` would be a skip reading as a measurement — the S16 guard lesson.
    """
    cache_path = state / "toolchains.json"
    cache: dict[str, str | None] = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    todo = [r for r in rows if cache.get(r["full_name"], None) is None
            and r["host"] == "github"]
    done = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for name, tc in ex.map(lambda r: _raw_toolchain(r["full_name"], r["default_branch"]), todo):
            cache[name] = tc
            done += 1
            if done % 500 == 0:
                cache_path.write_text(json.dumps(cache))
                print(f"  toolchains {done}/{len(todo)}", flush=True)
    cache_path.write_text(json.dumps(cache))
    return cache


def load_leads(paths: list[Path]) -> list[dict]:
    rows: list[dict] = []
    for p in paths:
        for lead in json.loads(p.read_text()):
            ref = str(lead.get("full_name_or_url") or "").strip().rstrip("/")
            if not ref:
                continue
            host = str(lead.get("host") or "other").lower()
            if "github.com/" in ref or (host == "github" and ref.count("/") == 1):
                tail = ref.split("github.com/")[-1].removesuffix(".git")
                parts = [x for x in tail.split("/") if x]
                if len(parts) < 2:
                    continue
                full_name = "/".join(parts[:2])
                rows.append({"full_name": full_name,
                             "repo_url": f"https://github.com/{full_name}", "host": "github",
                             "channel": "agent-web", "default_branch": "HEAD", "size_kb": None,
                             "stars": None, "created_at": None, "pushed_at": None,
                             "archived": False, "license": None,
                             "description": (lead.get("scale_hint") or "")[:300] or None,
                             "evidence_url": lead.get("evidence_url")})
            else:
                rows.append({"full_name": ref, "repo_url": ref, "host": host,
                             "channel": "agent-web", "default_branch": "HEAD", "size_kb": None,
                             "stars": None, "created_at": None, "pushed_at": None,
                             "archived": False, "license": None,
                             "description": (lead.get("scale_hint") or "")[:300] or None,
                             "evidence_url": lead.get("evidence_url")})
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    repo = Path(__file__).resolve().parents[2]
    ap.add_argument("--state", type=Path, required=True, help="cache dir for API results (resumable)")
    ap.add_argument("--reservoir-index", type=Path, required=True,
                    help="path to a reservoir-index clone (created if --clone)")
    ap.add_argument("--clone", action="store_true")
    ap.add_argument("--committed-cohort", type=Path,
                    default=repo / "config/sources/v4.31-cohort.json")
    ap.add_argument("--controls", type=Path,
                    default=repo / "config/sources/negative-controls.json")
    ap.add_argument("--leads", type=Path, nargs="*", default=[],
                    help="agent-lead JSON files (arrays of {full_name_or_url, host, ...})")
    ap.add_argument("--skip-code-search", action="store_true")
    ap.add_argument("--toolchain-workers", type=int, default=16)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    args.state.mkdir(parents=True, exist_ok=True)

    index = rc.clone_index(args.reservoir_index) if args.clone else args.reservoir_index
    known, index_head = reservoir_known(index)
    controls = {s["full_name"].lower()
                for s in json.loads(args.controls.read_text()).get("sources", [])}
    print(f"reservoir @ {index_head[:12]}: {len(known)} known names; {len(controls)} controls")

    print("channel github-language:")
    lang_rows, queries = shard_repo_search(args.state)
    code_rows: list[dict] = []
    code_meta: dict = {"skipped": True}
    if not args.skip_code_search:
        print("channel github-codesearch:")
        code_rows, code_meta = code_search(args.state)
        print(f"  total {code_meta['total_count']}  retrieved {code_meta['retrieved']}"
              f"  truncated {code_meta['truncated']}")
    lead_rows = load_leads(args.leads)

    merged: dict[str, dict] = {}
    dropped_reservoir = dropped_controls = 0
    for row in lang_rows + code_rows + lead_rows:
        key = row["full_name"].lower()
        if key in known:
            dropped_reservoir += 1
            continue
        if key in controls:
            dropped_controls += 1
            continue
        if key not in merged:  # first channel wins; channel order above is the precedence
            merged[key] = row

    print(f"toolchain classification over {len(merged)} candidates:")
    tcs = fetch_toolchains(list(merged.values()), args.state, args.toolchain_workers)
    counts: dict[str, int] = {}
    for row in merged.values():
        if row["host"] != "github":
            # A forge URL is a candidate at an unclassified pin; a paper/DOI/archive page is a
            # POINTER — recorded with its evidence so the lead is not lost, never fed to a git
            # fetch. The split is what keeps "we could not classify it" distinct from "it is not
            # a repository", which are different facts about recall.
            u = row["repo_url"].lower()
            # NOT a bare ".git" substring test: "beyondthelibrary.github.io" contains ".git", and
            # that one match sent a website to `git ls-remote` in the 2026-08-11 sweep (one
            # recorded failure row). A cloneable URL names a forge host or ends in .git.
            cloneable = u.endswith(".git") or any(
                h in u for h in ("gitlab", "codeberg.org", "bitbucket.org", "gitee.com", "sr.ht"))
            row["toolchain"] = None
            row["pin_class"] = "unclassified_host" if cloneable else "paper_pointer"
        else:
            tc = tcs.get(row["full_name"])
            row["toolchain"] = tc or None
            row["pin_class"] = "fetch_error" if tc is None else classify_toolchain(tc)
        counts[row["pin_class"]] = counts.get(row["pin_class"], 0) + 1

    refresh = refresh_diff(index, args.committed_cohort, rc.DEFAULT_TOOLCHAIN_PREFIX)
    candidates = sorted(merged.values(), key=lambda r: r["full_name"].lower())
    out = {
        "retrieved_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "reservoir_index_head": index_head,
        "repo_query": REPO_QUERY,
        "queries": dict(sorted(queries.items())),
        "code_search": code_meta,
        "lead_files": [p.name for p in args.leads],
        "counters": {
            "github_language_rows": len(lang_rows),
            "github_codesearch_rows": len(code_rows),
            "agent_lead_rows": len(lead_rows),
            "dropped_reservoir_known": dropped_reservoir,
            "dropped_controls": dropped_controls,
            "candidates": len(candidates),
            **{f"pin.{k}": v for k, v in sorted(counts.items())},
        },
        "refresh": refresh,
        "candidates": candidates,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"\nfunnel: {json.dumps(out['counters'], indent=1)}")
    print(f"refresh: {len(refresh['new_as_committed_candidates'])} new v4.31 as-committed "
          f"candidates since {refresh['committed_cohort_head'][:12]}")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
