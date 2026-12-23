"""Stratified random sample of the tail (every enumerated repo not in the head).

Strata by GitHub pack size (KB): A >= 10,000 (linguist bytes known for all), B 1,000-10,000,
C 100-1,000, D < 100. For each sampled repo the HEAD tree of the default branch is listed
(walked if truncated) and its `.lean` blobs recorded, with a Lean 3 flag from the root entries.
Output: WORK/tail_sample.jsonl. Estimation happens in measure.py.
"""
from __future__ import annotations

import json
import random
import sys
from concurrent.futures import ThreadPoolExecutor

from ghapi import WORK, get, graphql
from snapshot import EXCLUDED_DIRS, _walk_tree, keep

N_PER_STRATUM = {"A": 250, "B": 250, "C": 200, "D": 150}


def stratum(size_kb: int) -> str:
    return "A" if size_kb >= 10_000 else "B" if size_kb >= 1_000 else "C" if size_kb >= 100 else "D"


def population() -> list[dict]:
    head = {h["full_name"] for h in json.loads((WORK / "head.json").read_text())}
    return [r for r in (json.loads(l) for l in (WORK / "repos.jsonl").open())
            if r["full_name"] not in head and not r["fork"]]


DEPTH = 9


def _tree_sel(depth: int) -> str:
    inner = "" if depth == 1 else " object { ... on Tree { " + _tree_sel(depth - 1) + " } }"
    return "entries { name type oid size" + inner + " }"


def _flatten(entries, prefix, blobs, names, depth, incomplete):
    for e in entries or []:
        p = prefix + e["name"]
        if prefix == "":
            names.add(e["name"])
        if e["type"] == "blob":
            if keep(p):
                blobs[e["oid"]] = e.get("size") or 0
        elif e["type"] == "tree":
            if e["name"] in EXCLUDED_DIRS:
                continue
            obj = e.get("object")
            if obj is None or "entries" not in obj:
                incomplete.append(p)
            else:
                _flatten(obj["entries"], p + "/", blobs, names, depth + 1, incomplete)


def graphql_batch(repos: list[dict]) -> dict:
    """HEAD trees of several repos in one GraphQL query; returns {full_name: rec or None}."""
    parts = []
    for i, r in enumerate(repos):
        o, n = r["full_name"].split("/", 1)
        parts.append(f'r{i}: repository(owner: {json.dumps(o)}, name: {json.dumps(n)}) '
                     f'{{ object(expression: {json.dumps(r["default_branch"] + ":")}) '
                     f'{{ ... on Tree {{ {_tree_sel(DEPTH)} }} }} }}')
    data, errs = graphql("query { " + " ".join(parts) + " }")
    out = {}
    if data is None:
        return {r["full_name"]: None for r in repos}
    for i, r in enumerate(repos):
        node = data.get(f"r{i}")
        if node is None or node.get("object") is None:
            out[r["full_name"]] = {"empty": True}
            continue
        blobs, names, inc = {}, set(), []
        _flatten(node["object"]["entries"], "", blobs, names, 1, inc)
        out[r["full_name"]] = None if inc else {"blobs": blobs, "names": names, "empty": False}
    return out


def finish(r: dict, g: dict | None) -> dict:
    out = {**r, "stratum": stratum(r["size"]), "blobs": {}, "lean3": False, "empty": False}
    if g is None:
        return one(r)
    if g.get("empty"):
        out["empty"] = True
        out["raw_lean_bytes"] = 0
        return out
    out["blobs"] = g["blobs"]
    names = g["names"]
    lean4 = {"lakefile.lean", "lakefile.toml", "lake-manifest.json"} & names
    out["lean3"] = (not lean4) and "leanpkg.toml" in names
    out["raw_lean_bytes"] = sum(out["blobs"].values())
    out["via"] = "graphql"
    return out


def one(r: dict) -> dict:
    name, br = r["full_name"], r["default_branch"]
    out = {**r, "stratum": stratum(r["size"]), "blobs": {}, "lean3": False, "empty": False}
    t = get(f"/repos/{name}/git/trees/{br}", {"recursive": 1})
    if t is None:
        out["empty"] = True
        return out
    if t.get("truncated"):
        root = get(f"/repos/{name}/git/trees/{br}")
        names = {e["path"] for e in root["tree"]}
        blobs, c = {}, [0]
        _walk_tree(name, t["sha"], "", blobs, c)
        out["blobs"] = blobs
    else:
        names = {e["path"] for e in t["tree"] if "/" not in e["path"]}
        out["blobs"] = {e["sha"]: e.get("size", 0) for e in t["tree"]
                        if e["type"] == "blob" and keep(e["path"])}
    lean4 = {"lakefile.lean", "lakefile.toml", "lake-manifest.json"} & names
    out["lean3"] = (not lean4) and "leanpkg.toml" in names
    out["raw_lean_bytes"] = sum(out["blobs"].values())
    return out


def main():
    pop = population()
    by = {}
    for r in pop:
        by.setdefault(stratum(r["size"]), []).append(r)
    rng = random.Random(0)
    sample = []
    for s, n in N_PER_STRATUM.items():
        members = sorted(by.get(s, []), key=lambda r: r["full_name"])
        pick = rng.sample(members, min(n, len(members)))
        print(f"stratum {s}: population {len(members)}, sample {len(pick)}", flush=True)
        sample += pick
    batches, cur = [], []
    for r in sample:
        cur.append(r)
        if stratum(r["size"]) == "A" or len(cur) >= 4:
            batches.append(cur)
            cur = []
    if cur:
        batches.append(cur)

    def run(batch):
        try:
            g = graphql_batch(batch)
        except Exception:  # noqa: BLE001 — fall back to REST per repo
            g = {}
        if len(batch) > 1 and all(v is None for v in g.values()):
            g = {}
            for r in batch:  # retry singly (one oversized repo can fail the batch)
                g.update(graphql_batch([r]))
        return [finish(r, g.get(r["full_name"])) for r in batch]

    n = 0
    with ThreadPoolExecutor(4) as ex, (WORK / "tail_sample.jsonl").open("w") as f:
        for recs in ex.map(run, batches):
            for rec in recs:
                rec["names"] = None
                f.write(json.dumps(rec) + "\n")
                n += 1
            if n % 100 < len(recs):
                print(n, flush=True)
    print("done")


def history_main():
    """Exact quarterly snapshots of every sampled tail repo created on or before 2026-09-30, so the
    tail's time profile is measured rather than interpolated (later repos only exist at the last
    date, where their HEAD tree is the measurement)."""
    from snapshot import snap_api
    sample = [json.loads(l) for l in (WORK / "tail_sample.jsonl").open()]
    todo = [s for s in sample if s["created_at"] <= "2026-09-30T23:59:59Z" and not s["lean3"]
            and not s["empty"]]
    print(f"{len(todo)} sampled tail repos need history", flush=True)

    def run(s):
        try:
            snap_api(s["full_name"], s["default_branch"], s["created_at"], pushed_at=s["pushed_at"])
            return None
        except Exception as e:  # noqa: BLE001 — recorded
            return f"FAILED {s['full_name']} {e!r}"

    with ThreadPoolExecutor(12) as ex:
        for i, err in enumerate(ex.map(run, todo)):
            if err:
                print(err, flush=True)
            if i % 50 == 0:
                print(i, flush=True)
    print("done")


if __name__ == "__main__":
    history_main() if sys.argv[1:] == ["history"] else main()
