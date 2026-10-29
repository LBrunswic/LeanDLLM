"""X-094 WP-X6: the dated stratum (doc §6) — a first-added date per target. NOT A GATED MEASUREMENT.

    python tools/x094/date_targets.py --pops v5e_test1000,v6b_mathlib [--jobs 8] \\
        [--out /data/scmd/data/x094/dates.jsonl]

RULES (doc §6 and D8, pre-registered; one line per (population, target), `rule` names which applied):
- mathlib: the first commit that adds the declaration's name in its file —
  `git -C /data/scmd/import-eval/mathlib4 log --format=%cs --follow -S<name> <pin> -- <file>`, the LAST
  (earliest) line. `<name>` is the declaration's name as WRITTEN in its source (the prompt record's
  `name`: the declId the verifier writes), the file is the module's path, and the log starts at the
  population's own mathlib pin (v5e db584cd6, v6b 5ed2965; both ancestors of that checkout's HEAD), so
  the path is the one the pin had. `git log` only: that checkout's working tree has staged deletions.
  Error modes, stated: a rename or a move across files reads NEWER (`--follow` follows one path's
  renames, not a copy); `-S` is a substring pickaxe, so a longer name containing this one reads OLDER —
  which only ever moves a target to the "before" (contaminated) side. mathlib4's own history starts
  2021-05-09: a theorem ported from mathlib3 is dated by its port.
- p2m: per FILE through flt_e2e's `ATTRIBUTION.md`: a file it lists (§§1–4, material copied from
  ImperialCollegeLondon/FLT, flt-regular or Mathlib) is dated `2026-05-21` with `bound: "<="` (the date the
  upstream copies were taken); any other file is the release's own text, dated `2026-09-03` (flt_e2e's
  first commit) with `precision: "month"`.
- ns_euler: `2026-09-08` (NavierStokesAndEuler's first commit), `precision: "month"`.
- init / std: `"core"` — no lean4 history is checked out; treated as fully contaminated.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import importlib.util as _ilu  # noqa: E402

C = sys.modules.get("x094_contract")
if C is None:
    _spec = _ilu.spec_from_file_location("x094_contract", REPO / "tools" / "x094" / "contract.py")
    C = _ilu.module_from_spec(_spec)
    sys.modules["x094_contract"] = C
    _spec.loader.exec_module(C)

MATHLIB_GIT = "/data/scmd/import-eval/mathlib4"
#: the populations' mathlib pins (`x094_prereg.json` populations[*].pin.mathlib, full shas)
PIN_REV = {"v5e": "db584cd6d46c92f209a44c0f1c829460d327499d",
           "v6b": "5ed2965256430c3649e86755f9576b54eca72435"}
ATTRIBUTION = "/data/scmd/lean/library-v4.34.0/v6/.lake/packages/flt_e2e/ATTRIBUTION.md"
UPSTREAM_COPY_DATE = "2026-05-21"
FLT_E2E_FIRST = "2026-09-03"
NS_EULER_FIRST = "2026-09-08"
PROMPTS = Path("/data/scmd/data/x094/prompts")
OUT = Path("/data/scmd/data/x094/dates.jsonl")


def module_file(module: str) -> str:
    """`Mathlib.Topology.Algebra.Affine` -> `Mathlib/Topology/Algebra/Affine.lean`."""
    return module.replace(".", "/") + ".lean"


_ROW = re.compile(r"^\|\s*`([^`]+\.lean)`\s*\|", re.M)


def parse_attribution(md: str) -> set[str]:
    """Every repository file ATTRIBUTION.md's tables list (a table row `| \\`path.lean\\` | …`)."""
    return set(_ROW.findall(md))


def earliest(log: str) -> str | None:
    """`git log --format=%cs` (newest first) -> the earliest date, or None for no commit."""
    lines = [ln.strip() for ln in log.splitlines() if ln.strip()]
    return lines[-1] if lines else None


def date_of(rec: Mapping[str, Any], *, attributed: set[str] | None = None,
            git: Callable[[str, str, str], tuple[str | None, int, str | None]] | None = None) -> dict[str, Any]:
    """One target's date record. `git(rev, file, name)` -> (earliest date, n commits, error)."""
    pop, fam = rec["pop"], rec["family"]
    out: dict[str, Any] = {"pop": pop, "pin": rec["pin"], "target": rec["target"], "module": rec["module"],
                           "family": fam}
    if fam == "mathlib":
        f = module_file(rec["module"])
        d, n, err = git(PIN_REV[rec["pin"]], f, rec["name"]) if git else (None, 0, "no git")
        out.update({"rule": "mathlib: first commit adding the written name in its file (git log --follow -S, "
                            "from the pin)", "file": f, "name": rec["name"], "rev": PIN_REV[rec["pin"]],
                    "date": d, "n_commits": n, "error": err})
    elif fam == "p2m":
        f = module_file(rec["module"])
        listed = f in (attributed or set())
        out.update({"rule": "p2m: ATTRIBUTION.md per file", "file": f, "attributed": listed,
                    "date": UPSTREAM_COPY_DATE if listed else FLT_E2E_FIRST,
                    "bound": "<=" if listed else "=", "precision": "day" if listed else "month"})
    elif fam == "ns_euler":
        out.update({"rule": "ns_euler: the release (first commit)", "date": NS_EULER_FIRST, "precision": "month"})
    elif fam in ("init", "std"):
        out.update({"rule": "core: undated (no lean4 history), fully contaminated", "date": "core"})
    else:
        out.update({"rule": f"unknown family {fam}", "date": None, "error": "family"})
    return out


def git_pickaxe(repo: str = MATHLIB_GIT) -> Callable[[str, str, str], tuple[str | None, int, str | None]]:
    def run(rev: str, file: str, name: str) -> tuple[str | None, int, str | None]:
        p = subprocess.run(["ionice", "-c2", "-n7", "git", "-C", repo, "log", "--format=%cs", "--follow",
                            f"-S{name}", rev, "--", file], capture_output=True, text=True)
        if p.returncode != 0:
            return None, 0, (p.stderr.strip().splitlines() or ["git failed"])[-1][:200]
        lines = [ln for ln in p.stdout.splitlines() if ln.strip()]
        return earliest(p.stdout), len(lines), (None if lines else "no commit")
    return run


def run(pops: Sequence[str], *, jobs: int = 8, prompts: Path = PROMPTS, out: Path = OUT,
        repo: str = MATHLIB_GIT) -> dict[str, Any]:
    recs: list[dict] = []
    for pop in pops:
        recs.extend(C.read_jsonl(prompts / pop / "OPEN.jsonl"))
    attributed = parse_attribution(Path(ATTRIBUTION).read_text("utf-8")) if Path(ATTRIBUTION).is_file() else set()
    git = git_pickaxe(repo)
    # one git call per distinct (rev, file, name): the statement-identical targets share most
    keys = sorted({(PIN_REV[r["pin"]], module_file(r["module"]), r["name"]) for r in recs if r["family"] == "mathlib"})
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=int(jobs)) as ex:
        res = dict(zip(keys, ex.map(lambda k: git(*k), keys)))
    wall = time.time() - t0

    def cached(rev: str, f: str, name: str) -> tuple[str | None, int, str | None]:
        return res[(rev, f, name)]

    lines = [date_of(r, attributed=attributed, git=cached) for r in recs]
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        for ln in lines:
            fh.write(json.dumps(ln, ensure_ascii=False, sort_keys=True) + "\n")
    undated = [ln for ln in lines if not ln.get("date")]
    summary = {"out": str(out), "pops": list(pops), "n_targets": len(lines), "git_calls": len(keys),
               "git_wall_s": round(wall, 1), "jobs": jobs, "n_undated": len(undated),
               "undated_reasons": dict(sorted(_count(ln.get("error") or "none" for ln in undated).items())),
               "by_year": dict(sorted(_count((ln.get("date") or "none")[:4] for ln in lines).items()))}
    Path(str(out) + ".summary.json").write_text(json.dumps(summary, indent=1) + "\n", "utf-8")
    return summary


def _count(xs: Iterable[str]) -> dict[str, int]:
    out: dict[str, int] = {}
    for x in xs:
        out[x] = out.get(x, 0) + 1
    return out


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pops", default="v5e_test1000,v6b_mathlib")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--prompts", default=str(PROMPTS))
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    if a.jobs > 8:
        raise SystemExit("--jobs: at most 8 parallel git processes on node1's RAID")
    print(json.dumps(run([p for p in a.pops.split(",") if p], jobs=a.jobs, prompts=Path(a.prompts),
                         out=Path(a.out)), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
