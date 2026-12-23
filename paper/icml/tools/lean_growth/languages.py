"""Fetch GitHub linguist byte counts (/languages) for every enumerated repo above a pack size.

Used to rank the head by current Lean bytes and as the auxiliary variable of the tail's ratio
estimator. Output: WORK/languages.jsonl ({full_name, lean_bytes, languages}).
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor

from ghapi import WORK, get

MIN_KB = int(sys.argv[1]) if len(sys.argv) > 1 else 10_000


def one(name):
    langs = get(f"/repos/{name}/languages") or {}
    return {"full_name": name, "lean_bytes": langs.get("Lean", 0), "languages": langs}


def main():
    repos = [json.loads(l) for l in (WORK / "repos.jsonl").open()]
    todo = sorted((r for r in repos if r["size"] >= MIN_KB), key=lambda r: -r["size"])
    print(f"{len(todo)} repos with size >= {MIN_KB} KB", flush=True)
    with ThreadPoolExecutor(6) as ex, (WORK / "languages.jsonl").open("w") as f:
        for i, rec in enumerate(ex.map(one, (r["full_name"] for r in todo))):
            f.write(json.dumps(rec) + "\n")
            if i % 500 == 0:
                print(i, flush=True)


if __name__ == "__main__":
    main()
