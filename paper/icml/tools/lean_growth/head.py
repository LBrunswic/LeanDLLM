"""The head of the distribution: landmarks plus the top-K repositories by current Lean bytes,
each snapshotted exactly at every quarter end (clone back end if a clone exists, else REST).

Output: WORK/snap/*.json (one per repo@branch) and WORK/head.json (the list, with flags).
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor

from ghapi import WORK, get
from snapshot import CLONES, root_truncated, snap_api, snap_clone, snap_fetch

# repo -> (branches, landmark_2026). A landmark is a 2026 machine-written release named in the
# paper's introduction; its marginal (deduplicated) bytes form the `bytes_landmarks_2026` series.
LANDMARKS = {
    "leanprover-community/mathlib4": (["master"], False),
    "leanprover/lean4": (["master"], False),
    "leanprover-community/batteries": (["main"], False),
    "AlexKontorovich/PrimeNumberTheoremAnd": (["main"], False),
    "ImperialCollegeLondon/FLT": (["main"], False),
    "anthropics/fermats-last-theorem": (["main"], True),
    "leanprover-community/riemann-hypothesis": (["main", "original"], True),
    "lsernau/grh-lean": (["main"], True),
    "anthropics/formal-math": (["main"], True),
    "openai/math": (["main"], True),
    "openai/NavierStokesAndEuler": (["main"], True),
    "AxiomMath/Stacks": (["main"], True),
}


def repo_meta(name: str) -> dict:
    r = get(f"/repos/{name}") or {}
    return {k: r.get(k) for k in ("full_name", "size", "created_at", "pushed_at", "default_branch",
                                   "fork", "archived", "language")}


def is_lean3(name: str, branch: str) -> bool:
    """Lean 3 project: a leanpkg.toml at the root and no lakefile / Lean 4 toolchain."""
    t = get(f"/repos/{name}/git/trees/{branch}")
    if not t:
        return False
    names = {e["path"] for e in t["tree"]}
    lean4 = {"lakefile.lean", "lakefile.toml", "lake-manifest.json"} & names
    if lean4:
        return False
    if "leanpkg.toml" in names:
        return True
    if "lean-toolchain" in names:
        tc = get(f"/repos/{name}/contents/lean-toolchain", {"ref": branch})
        import base64
        txt = base64.b64decode(tc["content"]).decode() if tc and tc.get("content") else ""
        return "lean:3" in txt or "lean3" in txt
    return False


def build_head(k: int) -> list[dict]:
    langs = [json.loads(l) for l in (WORK / "languages.jsonl").open()]
    langs.sort(key=lambda r: -r["lean_bytes"])
    head, seen = [], set()
    for name, (branches, lm) in LANDMARKS.items():
        m = repo_meta(name)
        head.append({**m, "branches": branches, "landmark_2026": lm, "lean3": False,
                     "lean_bytes_linguist": (get(f"/repos/{name}/languages") or {}).get("Lean", 0),
                     "why": "landmark/core"})
        seen.add(name)
    meta = {r["full_name"]: r for r in (json.loads(l) for l in (WORK / "repos.jsonl").open())}
    cand = [r for r in langs if r["full_name"] not in seen][: k + 200]

    def info(r):
        m = meta.get(r["full_name"])
        if m is None or m["fork"]:
            return None
        # Lean 3 projects predate mid-2023; only those need the (quota-costing) root check
        l3 = m["created_at"] < "2023-07-01" and is_lean3(m["full_name"], m["default_branch"])
        return {**m, "branches": [m["default_branch"]], "landmark_2026": False, "lean3": l3,
                "lean_bytes_linguist": r["lean_bytes"], "why": f"top-{k} by linguist Lean bytes"}

    with ThreadPoolExecutor(8) as ex:
        infos = list(ex.map(info, cand))
    for h in infos:
        if len(head) - len(LANDMARKS) >= k:
            break
        if h is None or h["full_name"] in seen:
            continue
        head.append(h)
        seen.add(h["full_name"])
    return head


def snap_one(h: dict):
    out = []
    for b in h["branches"]:
        if h["lean3"]:
            continue
        clone = CLONES / (h["full_name"].replace("/", "_") + ".git")
        try:
            if clone.exists():
                snap_clone(h["full_name"], b, h["created_at"])
            else:
                pa = h.get("pushed_at") if b == h["default_branch"] else None
                snap_api(h["full_name"], b, h["created_at"], pushed_at=pa)
            out.append(b)
        except Exception as e:  # noqa: BLE001 — recorded, not hidden
            print("FAILED", h["full_name"], b, repr(e), flush=True)
    return h["full_name"], out


def main():
    k = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    p = WORK / "head.json"
    if p.exists() and "--rebuild" not in sys.argv:
        head = json.loads(p.read_text())
    else:
        head = build_head(k)
        p.write_text(json.dumps(head, indent=1))
    print(f"head: {len(head)} repos ({sum(h['lean3'] for h in head)} Lean 3, excluded)", flush=True)
    with ThreadPoolExecutor(16) as ex:
        for i, (name, bs) in enumerate(ex.map(snap_one, head)):
            if i % 25 == 0:
                print(i, name, bs, flush=True)
    print("done")


if __name__ == "__main__":
    main()
