"""Per-repository `.lean` snapshots at each quarter end.

Two back ends produce the same record, {date: {"commit", "blobs": {sha: size}, "n_paths"}}:

* `snap_clone`  — a bare clone under WORK/clones; `git rev-list -1 --before` + `git ls-tree -r -l`.
* `snap_api`    — REST: `commits?sha=<branch>&until=<date>&per_page=1`, then the recursive tree;
                  a truncated tree is walked directory by directory, never descending into an
                  excluded directory.

Paths are kept only if they end in `.lean` and no component is excluded (`.lake`,
`lake-packages`, `build`, `_target`). A repository contributes nothing before its public date.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from ghapi import WORK, get, graphql

QUARTERS = [
    ("2024-12-31", "2024-Q4"), ("2025-03-31", "2025-Q1"), ("2025-06-30", "2025-Q2"),
    ("2025-09-30", "2025-Q3"), ("2025-12-31", "2025-Q4"), ("2026-03-31", "2026-Q1"),
    ("2026-06-30", "2026-Q2"), ("2026-09-30", "2026-Q3"), ("2026-12-23", "2026-Q4 (to 23 Dec)"),
]
DATES = [d for d, _ in QUARTERS]
EXCLUDED_DIRS = {".lake", "lake-packages", "build", "_target", ".git"}
SNAP = WORK / "snap"
CLONES = WORK / "clones"


def keep(path: str) -> bool:
    if not path.endswith(".lean"):
        return False
    parts = path.split("/")
    return not any(p in EXCLUDED_DIRS for p in parts[:-1])


def end_of(date: str) -> str:
    return f"{date}T23:59:59Z"


def _snap_path(name: str, branch: str) -> Path:
    return SNAP / f"{name.replace('/', '__')}@{branch.replace('/', '_')}.json"


def load(name: str, branch: str):
    p = _snap_path(name, branch)
    return json.loads(p.read_text()) if p.exists() else None


def save(name: str, branch: str, rec: dict):
    p = _snap_path(name, branch)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(rec))


# ---------------------------------------------------------------- clone back end
def _git(d: Path, *args) -> str:
    return subprocess.check_output(["git", "-C", str(d), *args], text=True)


def snap_clone(name: str, branch: str, public_from: str, force: bool = False) -> dict:
    rec = None if force else load(name, branch)
    if rec:
        return rec
    d = CLONES / (name.replace("/", "_") + ".git")
    rec = {"repo": name, "branch": branch, "public_from": public_from, "backend": "clone",
           "dates": {}}
    prev = None
    for date in DATES:
        if end_of(date) < public_from:
            continue
        c = _git(d, "rev-list", "-1", f"--before={end_of(date)}", branch).strip()
        if not c:
            continue
        if prev and prev[0] == c:
            rec["dates"][date] = {"commit": c, "same_as": prev[1]}
            continue
        blobs, n = {}, 0
        out = subprocess.run(["git", "-C", str(d), "ls-tree", "-r", "-l", "-z", c],
                             capture_output=True, check=True).stdout
        for ent in out.split(b"\0"):
            if not ent:
                continue
            meta, path = ent.split(b"\t", 1)
            mode, typ, sha, size = meta.split()
            path = path.decode("utf-8", "replace")
            if typ != b"blob" or not keep(path):
                continue
            blobs[sha.decode()] = int(size)
            n += 1
        rec["dates"][date] = {"commit": c, "blobs": blobs, "n_paths": n}
        prev = (c, date)
    save(name, branch, rec)
    return rec


def clone_lines(name: str, shas: list[str]) -> dict[str, int]:
    """Exact newline counts (a final line without '\\n' counts as one) via cat-file --batch."""
    d = CLONES / (name.replace("/", "_") + ".git")
    p = subprocess.Popen(["git", "-C", str(d), "cat-file", "--batch"], stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE)
    import threading

    def feed():
        for s in shas:
            p.stdin.write((s + "\n").encode())
        p.stdin.close()

    threading.Thread(target=feed, daemon=True).start()
    out = {}
    for s in shas:
        hdr = p.stdout.readline().split()
        size = int(hdr[2])
        data = p.stdout.read(size)
        p.stdout.read(1)
        out[s] = data.count(b"\n") + (1 if data and not data.endswith(b"\n") else 0)
    p.wait()
    return out


def read_blobs(name: str, shas: list[str]):
    """Yield (sha, bytes) from a clone."""
    d = CLONES / (name.replace("/", "_") + ".git")
    p = subprocess.Popen(["git", "-C", str(d), "cat-file", "--batch"], stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE)
    p.stdin.write("".join(s + "\n" for s in shas).encode())
    p.stdin.close()
    for s in shas:
        hdr = p.stdout.readline().split()
        data = p.stdout.read(int(hdr[2]))
        p.stdout.read(1)
        yield s, data
    p.wait()


# ---------------------------------------------------------------- API back end
def _walk_tree(name: str, tree_sha: str, prefix: str, blobs: dict, counter: list):
    """Recursive REST listing. A truncated recursive response is a depth-first PREFIX of the
    tree, so everything it lists is kept, and only the directories it may have cut short (the
    ancestors of its last entry) are re-listed, recursing into children it never reached."""
    t = get(f"/repos/{name}/git/trees/{tree_sha}", {"recursive": 1})
    if t is None:
        return
    entries = t["tree"]
    seen_paths = set()
    for e in entries:
        if e["type"] == "blob" and keep(prefix + e["path"]):
            blobs[e["sha"]] = e.get("size", 0)
            counter[0] += 1
        seen_paths.add(e["path"])
    if not t.get("truncated"):
        return
    by_path = {e["path"]: e for e in entries}
    last = entries[-1]["path"] if entries else ""
    parts = last.split("/")
    cut = [("", tree_sha)]
    for k in range(1, len(parts) + 1):
        d = "/".join(parts[:k])
        e = by_path.get(d)
        if e is not None and e["type"] == "tree":
            cut.append((d, e["sha"]))
    for d, sha in cut:
        if d and any(x in EXCLUDED_DIRS for x in d.split("/")):
            continue
        lst = get(f"/repos/{name}/git/trees/{sha}")
        if lst is None:
            continue
        for e in lst["tree"]:
            rel = (d + "/" if d else "") + e["path"]
            if rel in seen_paths:
                continue
            if e["type"] == "blob":
                if keep(prefix + rel):
                    blobs[e["sha"]] = e.get("size", 0)
                    counter[0] += 1
            elif e["type"] == "tree" and e["path"] not in EXCLUDED_DIRS:
                if any(c[0] == rel for c in cut):
                    continue  # re-listed in its own turn
                _walk_tree(name, e["sha"], prefix + rel + "/", blobs, counter)


GQL_DEPTH = 9
FETCH_ON_GQL_FAIL = True
# REST has the larger idle budget for whole trees; GraphQL is kept for commit-history lookups
USE_GQL_TREES = False
# walk a truncated REST tree (smart DFS-prefix walk) instead of shallow-fetching the repo
WALK_TRUNCATED = False


def _gql_sel(depth: int) -> str:
    inner = "" if depth == 1 else " object { ... on Tree { " + _gql_sel(depth - 1) + " } }"
    return "entries { name type oid size" + inner + " }"


def _gql_flat(entries, prefix, blobs, counter, inc):
    for e in entries or []:
        p = prefix + e["name"]
        if e["type"] == "blob":
            if keep(p):
                blobs[e["oid"]] = e.get("size") or 0
                counter[0] += 1
        elif e["type"] == "tree" and e["name"] not in EXCLUDED_DIRS:
            obj = e.get("object")
            if obj is None or "entries" not in obj:
                inc.append(p)
            else:
                _gql_flat(obj["entries"], p + "/", blobs, counter, inc)


def gql_tree(name: str, expr: str | None = None, oid: str | None = None):
    """(tree_oid, blobs, n_paths) via one GraphQL query, or None if it fails/is incomplete."""
    o, n = name.split("/", 1)
    target = f"object(expression: {json.dumps(expr)})" if expr else f"object(oid: {json.dumps(oid)})"
    q = (f"query {{ r: repository(owner: {json.dumps(o)}, name: {json.dumps(n)}) {{ {target} "
         f"{{ ... on Tree {{ oid {_gql_sel(GQL_DEPTH)} }} }} }} }}")
    try:
        data, errs = graphql(q)
    except Exception:  # noqa: BLE001
        return None
    if not data or not data.get("r") or not data["r"].get("object") or errs:
        return None
    t = data["r"]["object"]
    blobs, counter, inc = {}, [0], []
    _gql_flat(t.get("entries"), "", blobs, counter, inc)
    if inc:
        return None
    return t["oid"], blobs, counter[0]


def gql_tree_at(name: str, branch: str, until: str):
    """Tree oid of the last commit on `branch` at or before `until`, via GraphQL; None on failure,
    "" if no such commit."""
    o, n = name.split("/", 1)
    q = (f"query {{ r: repository(owner: {json.dumps(o)}, name: {json.dumps(n)}) {{ "
         f"ref(qualifiedName: {json.dumps('refs/heads/' + branch)}) {{ target {{ ... on Commit {{ "
         f"history(first: 1, until: {json.dumps(until)}) {{ nodes {{ oid tree {{ oid }} }} }} }} }} }} }} }}")
    try:
        data, errs = graphql(q)
    except Exception:  # noqa: BLE001
        return None
    try:
        nodes = data["r"]["ref"]["target"]["history"]["nodes"]
    except (TypeError, KeyError):
        return None
    return nodes[0]["tree"]["oid"] if nodes else ""


def gql_commit_at(name: str, branch: str, until: str):
    """Commit oid (same query as gql_tree_at, so one cache entry serves both)."""
    o, n = name.split("/", 1)
    q = (f"query {{ r: repository(owner: {json.dumps(o)}, name: {json.dumps(n)}) {{ "
         f"ref(qualifiedName: {json.dumps('refs/heads/' + branch)}) {{ target {{ ... on Commit {{ "
         f"history(first: 1, until: {json.dumps(until)}) {{ nodes {{ oid tree {{ oid }} }} }} }} }} }} }} }}")
    try:
        data, errs = graphql(q)
        nodes = data["r"]["ref"]["target"]["history"]["nodes"]
    except Exception:  # noqa: BLE001
        return None
    return nodes[0]["oid"] if nodes else ""


def snap_api(name: str, branch: str, public_from: str, force: bool = False,
             pushed_at: str | None = None) -> dict:
    """Quota-frugal: GraphQL first (separate budget), REST trees as fallback. The last date reads
    the branch's tree directly; an earlier date costs a commit lookup only if the repo was pushed
    after it. A tree REST truncates at the last date hands the repo to `snap_fetch`."""
    rec = None if force else load(name, branch)
    if rec:
        return rec
    rec = {"repo": name, "branch": branch, "public_from": public_from, "backend": "api",
           "dates": {}}
    trees = {}  # tree sha -> date first measured
    for date in reversed(DATES):
        if end_of(date) < public_from:
            continue
        pre = None
        if date == DATES[-1]:
            g = gql_tree(name, expr=f"{branch}:") if USE_GQL_TREES else None
            if g:
                tree, pre = g[0], g
            else:
                if not (USE_GQL_TREES and FETCH_ON_GQL_FAIL):
                    t = get(f"/repos/{name}/git/trees/{branch}", {"recursive": 1})
                else:  # too big for one GraphQL query: shallow-fetch, no REST quota spent
                    t = {"truncated": True}
                if not t:
                    break
                if t.get("truncated") and not WALK_TRUNCATED:
                    return snap_fetch(name, branch, public_from, pushed_at=pushed_at)
                tree = t["sha"]
                if t.get("truncated"):
                    bl, cc = {}, [0]
                    _walk_tree(name, tree, "", bl, cc)
                    pre = (tree, bl, cc[0])
                else:
                    bl, c = {}, 0
                    for e in t["tree"]:
                        if e["type"] == "blob" and keep(e["path"]):
                            bl[e["sha"]] = e.get("size", 0)
                            c += 1
                    pre = (tree, bl, c)
        elif pushed_at and pushed_at <= end_of(date) and trees:
            tree = next(iter(trees))  # unchanged since: same tree as the latest snapshot
        else:
            tree = gql_tree_at(name, branch, end_of(date))
            if tree is None:
                cs = get(f"/repos/{name}/commits", {"sha": branch, "until": end_of(date), "per_page": 1})
                tree = cs[0]["commit"]["tree"]["sha"] if cs else ""
            if not tree:
                break
        if tree in trees:
            rec["dates"][date] = {"tree": tree, "same_as": trees[tree]}
            continue
        if pre is None and USE_GQL_TREES:
            pre = gql_tree(name, oid=tree)
        if pre is not None:
            blobs, n = pre[1], pre[2]
        else:
            blobs, counter = {}, [0]
            _walk_tree(name, tree, "", blobs, counter)
            n = counter[0]
        rec["dates"][date] = {"tree": tree, "blobs": blobs, "n_paths": n}
        trees.setdefault(tree, date)
    save(name, branch, rec)
    return rec


# ---------------------------------------------------------------- shallow-fetch back end
SHALLOW = WORK / "shallow"
FETCH_TIMEOUT_S = 3600


def snap_fetch(name: str, branch: str, public_from: str, force: bool = False,
               pushed_at: str | None = None, keep_clone: bool = False) -> dict:
    """For repos whose tree the REST API truncates: `git fetch --depth=1 <commit>` of exactly the
    quarter-end commits into a scratch bare repo, `ls-tree -r -l`, exact line counts, then delete
    the scratch repo (only the snapshot and the per-blob line counts are kept)."""
    import shutil
    rec = None if force else load(name, branch)
    if rec:
        return rec
    rec = {"repo": name, "branch": branch, "public_from": public_from, "backend": "fetch",
           "dates": {}, "lines": {}}
    d = SHALLOW / (name.replace("/", "_") + ".git")
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    subprocess.run(["git", "init", "--bare", "-q", str(d)], check=True)
    commits = {}
    for date in reversed(DATES):
        if end_of(date) < public_from:
            continue
        if date != DATES[-1] and pushed_at and pushed_at <= end_of(date) and commits:
            c = next(iter(commits))
        else:
            c = gql_commit_at(name, branch, end_of(date))
            if c is None:
                cs = get(f"/repos/{name}/commits", {"sha": branch, "until": end_of(date), "per_page": 1})
                c = cs[0]["sha"] if cs else ""
            if not c:
                break
        if c in commits:
            rec["dates"][date] = {"commit": c, "same_as": commits[c]}
            continue
        subprocess.run(["ionice", "-c2", "-n7", "git", "-C", str(d), "fetch", "-q", "--depth=1",
                        "--no-tags", f"https://github.com/{name}.git", c], check=True,
                       timeout=FETCH_TIMEOUT_S)
        blobs, n = {}, 0
        out = subprocess.run(["git", "-C", str(d), "ls-tree", "-r", "-l", "-z", c],
                             capture_output=True, check=True).stdout
        for ent in out.split(b"\0"):
            if not ent:
                continue
            meta, path = ent.split(b"\t", 1)
            mode, typ, sha, size = meta.split()
            path = path.decode("utf-8", "replace")
            if typ != b"blob" or not keep(path):
                continue
            blobs[sha.decode()] = int(size)
            n += 1
        todo = [x for x in blobs if x not in rec["lines"]]
        for sha, data in _read(d, todo):
            rec["lines"][sha] = data.count(b"\n") + (1 if data and not data.endswith(b"\n") else 0)
        rec["dates"][date] = {"commit": c, "blobs": blobs, "n_paths": n}
        commits.setdefault(c, date)
    save(name, branch, rec)
    if not keep_clone:
        shutil.rmtree(d)
    return rec


def _read(d: Path, shas):
    p = subprocess.Popen(["git", "-C", str(d), "cat-file", "--batch"], stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE)
    import threading

    def feed():
        for s in shas:
            p.stdin.write((s + "\n").encode())
        p.stdin.close()

    threading.Thread(target=feed, daemon=True).start()
    for s in shas:
        hdr = p.stdout.readline().split()
        data = p.stdout.read(int(hdr[2]))
        p.stdout.read(1)
        yield s, data
    p.wait()


def root_truncated(name: str, branch: str) -> bool:
    t = get(f"/repos/{name}/git/trees/{branch}", {"recursive": 1})
    return bool(t and t.get("truncated"))


def blobs_at(rec: dict, date: str) -> dict:
    e = rec["dates"].get(date)
    if e is None:
        return {}
    if "same_as" in e:
        e = rec["dates"][e["same_as"]]
    return e["blobs"]


def n_paths_at(rec: dict, date: str) -> int:
    e = rec["dates"].get(date)
    if e is None:
        return 0
    if "same_as" in e:
        e = rec["dates"][e["same_as"]]
    return e["n_paths"]
