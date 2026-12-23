"""Enumerate every non-fork public GitHub repository whose primary language is Lean.

GitHub search returns at most 1,000 results per query, so the `created:` range is bisected until
each slice holds <= 1,000 repositories, then each slice is paged. Output: WORK/repos.jsonl.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from ghapi import WORK, get

FIELDS = ("full_name", "size", "created_at", "pushed_at", "default_branch", "fork",
          "archived", "stargazers_count", "language")
FMT = "%Y-%m-%dT%H:%M:%SZ"


def q(lo: datetime, hi: datetime) -> str:
    return f"language:Lean fork:false created:{lo.strftime(FMT)}..{hi.strftime(FMT)}"


def count(lo, hi) -> int:
    return get("/search/repositories", {"q": q(lo, hi), "per_page": 1})["total_count"]


def harvest(lo, hi, out: dict):
    n = count(lo, hi)
    if n == 0:
        return
    if n > 1000 and hi - lo > timedelta(seconds=60):
        mid = lo + (hi - lo) / 2
        harvest(lo, mid, out)
        harvest(mid + timedelta(seconds=1), hi, out)
        return
    for page in range(1, 11):
        r = get("/search/repositories", {"q": q(lo, hi), "per_page": 100, "page": page,
                                         "sort": "updated", "order": "desc"})
        for it in r["items"]:
            out[it["full_name"]] = {k: it.get(k) for k in FIELDS}
        if len(r["items"]) < 100:
            break
    print(f"{lo:%Y-%m-%d %H:%M} .. {hi:%Y-%m-%d %H:%M}: {n}  (total {len(out)})", flush=True)


def main():
    out: dict = {}
    lo = datetime(2008, 1, 1, tzinfo=timezone.utc)
    hi = datetime.now(timezone.utc)
    harvest(lo, hi, out)
    p = WORK / "repos.jsonl"
    with p.open("w") as f:
        for v in sorted(out.values(), key=lambda v: v["full_name"]):
            f.write(json.dumps(v) + "\n")
    print(f"wrote {len(out)} repos to {p}")


if __name__ == "__main__":
    main()
