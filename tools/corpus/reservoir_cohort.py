#!/usr/bin/env python3
"""The corpus_v3 acquisition list, derived from Reservoir's known-good build matrix.

WHY THIS EXISTS
───────────────
corpus_v2 is one library at one revision: 8,169 files under `mathlib_root/Mathlib`, mathlib
`fabf563a`. Extending it means answering "which other Lean libraries, at which revision?" — and the
expensive way to answer that is to clone each candidate, install its toolchain, and find out whether
it builds. That is days of wall-clock spent discovering something somebody else already measured
three times a week.

Reservoir (the Lean package index) runs exactly that experiment on a rota and publishes the result.
The index is mirrored as a plain git repo — `github.com/leanprover/reservoir-index`, laid out
`<owner>/<pkg>/{metadata,versions,builds}.json` — and each `builds.json` entry records

    {built, tested, toolchain, requiredUpdate, archiveSize, archiveHash, runAt, url, revision}

so a successful entry is a `(package, toolchain, revision)` triple that is KNOWN to build. That is
the whole trick behind corpus_v3's pin strategy:

    THE PORT BECOMES A CHECKOUT.

A package whose HEAD today targets v4.33 may still have a revision that built at v4.31.0 — compfiles
is on `v4.33.0-rc2` at HEAD and built at `v4.31.0` at rev `2e459e115484`. Checking out the older
revision costs a slightly staler snapshot of that project, which for a training corpus is
irrelevant, and it costs ZERO migration work. There is no Lean 4 -> Lean 4 porting tool (mathlib's
`@[deprecated] alias` mechanism has a six-month deletion policy and no machine-readable rename map),
so avoiding the port entirely is worth a great deal more than automating it.

WHAT `requiredUpdate` MEANS, AND WHY THE COHORT IS SPLIT ON IT
─────────────────────────────────────────────────────────────
Reservoir builds a package twice over: once as committed, and once after re-resolving its
dependencies. `requiredUpdate = true` means the build only succeeded AFTER `lake update` moved its
deps — so the revision named is NOT self-consistent with its own `lake-manifest.json`, and checking
it out reproduces the manifest, not the build. `requiredUpdate = false` is the one we want: the
committed manifest builds as it stands. Both are emitted, and `as_committed` is the default filter,
because a corpus built from a manifest that needed rescuing is a corpus whose provenance has a hole
in it.

WHAT THIS TOOL IS NOT
─────────────────────
It is enumeration, not measurement: it decides which repos are CANDIDATES, and nothing about
whether a candidate is worth having. The three properties that decide that — `sorry` density,
`ForMathlib/`-shaped staging subtrees that duplicate mathlib, and generated data dumped as Lean —
are unmeasured across the whole ecosystem and are S19's content audit, gated against thresholds
pre-registered in `config/gates.toml` before this list existed. `teorth/analysis` builds fine and is
2.07 MB of deliberately incomplete textbook exercises; this tool cannot tell you that and does not
try.

No Lean toolchain, no network beyond the index clone, and no `$data_root`.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterator

INDEX_URL = "https://github.com/leanprover/reservoir-index.git"

#: SCMD's pin (`scmd/common/schemas.py:PINNED_LEAN_TOOLCHAIN`). Matched as a PREFIX so that
#: `v4.31.0`, `v4.31.0-rc1` and a hypothetical `v4.31.1` all count as "at our pin" — they share a
#: mathlib window, which is the property that bounds cross-version premise drift.
DEFAULT_TOOLCHAIN_PREFIX = "leanprover/lean4:v4.31"


@dataclass(frozen=True)
class Build:
    """One row of a package's `builds.json`."""

    toolchain: str
    revision: str
    run_at: str
    required_update: bool
    tested: bool | None
    archive_size: int | None


@dataclass(frozen=True)
class Candidate:
    """A package with a build that succeeded at the requested toolchain."""

    owner: str
    name: str
    full_name: str
    repo_url: str
    revision: str
    toolchain: str
    run_at: str
    as_committed: bool
    tested: bool | None
    stars: int | None
    license: str | None
    description: str | None

    def sort_key(self) -> tuple:
        # as-committed first, then by stars descending, then by name so the file is stable.
        return (not self.as_committed, -(self.stars or 0), self.full_name)


def _load(path: Path) -> object | None:
    try:
        return json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return None


def _builds_of(pkg_dir: Path) -> list[Build]:
    raw = _load(pkg_dir / "builds.json")
    rows = raw.get("data") if isinstance(raw, dict) else raw
    if not isinstance(rows, list):
        return []
    out: list[Build] = []
    for r in rows:
        if not isinstance(r, dict) or not r.get("built"):
            continue
        tc, rev = r.get("toolchain"), r.get("revision")
        if not isinstance(tc, str) or not isinstance(rev, str):
            continue
        out.append(
            Build(
                toolchain=tc,
                revision=rev,
                run_at=str(r.get("runAt") or ""),
                # Absent is treated as "needed an update": the conservative reading, since the
                # field was added in a later schema version and we must not admit an unknown
                # as if it were a clean committed build.
                required_update=bool(r.get("requiredUpdate", True)),
                tested=r.get("tested") if isinstance(r.get("tested"), bool) else None,
                archive_size=r.get("archiveSize") if isinstance(r.get("archiveSize"), int) else None,
            )
        )
    return out


def iter_packages(index_root: Path) -> Iterator[tuple[Path, dict]]:
    """Yield `(package_dir, metadata)` for every package in the index, in path order."""
    for meta_path in sorted(index_root.glob("*/*/metadata.json")):
        meta = _load(meta_path)
        if isinstance(meta, dict):
            yield meta_path.parent, meta


def _repo_url(meta: dict) -> str:
    for src in meta.get("sources") or []:
        if isinstance(src, dict) and src.get("gitUrl"):
            return str(src["gitUrl"])
    return ""


def select(index_root: Path, prefix: str) -> tuple[list[Candidate], dict[str, int]]:
    """Return the candidates at `prefix`, plus the coverage counters that re-derive the table.

    A package contributes at most one candidate: **the most recent AS-COMMITTED build at the
    prefix, and only if there is none does it fall back to the most recent updated build.**

    The ordering matters and getting it backwards is not cosmetic. `compfiles` has four v4.31.0
    builds with `requiredUpdate = true` (the newest 2026-07-11, `2e459e115484`) sitting on top of a
    clean one from 2026-06-17 (`2beb53ba0…`); `pfr` has the same shape. "Most recent wins" picks the
    revision whose committed manifest does NOT build — so checking it out and building it as
    committed reproduces the manifest, not the build. Preferring as-committed costs a snapshot a few
    weeks older, which for a training corpus is nothing, and buys a provenance chain that closes.
    """
    candidates: list[Candidate] = []
    counters: Counter[str] = Counter()

    for pkg_dir, meta in iter_packages(index_root):
        counters["packages"] += 1
        builds = _builds_of(pkg_dir)
        if not builds:
            continue
        counters["ever_built"] += 1

        at_pin = [b for b in builds if b.toolchain.startswith(prefix)]
        if not at_pin:
            continue
        counters["built_at_pin"] += 1
        if any(not b.required_update for b in at_pin):
            counters["as_committed"] += 1
        if any(b.tested for b in at_pin):
            counters["tested"] += 1

        # As-committed first, then most recent within that class. `run_at` is ISO-8601 Zulu in a
        # fixed-width form, so lexicographic order is chronological order.
        best = max(at_pin, key=lambda b: (not b.required_update, b.run_at))
        candidates.append(
            Candidate(
                owner=pkg_dir.parent.name,
                name=pkg_dir.name,
                full_name=str(meta.get("fullName") or f"{pkg_dir.parent.name}/{pkg_dir.name}"),
                repo_url=_repo_url(meta),
                revision=best.revision,
                toolchain=best.toolchain,
                run_at=best.run_at,
                as_committed=not best.required_update,
                tested=best.tested,
                stars=meta.get("stars") if isinstance(meta.get("stars"), int) else None,
                license=meta.get("license") if isinstance(meta.get("license"), str) else None,
                description=meta.get("description") if isinstance(meta.get("description"), str) else None,
            )
        )

    candidates.sort(key=Candidate.sort_key)
    return candidates, dict(counters)


def toolchain_coverage(index_root: Path) -> list[tuple[str, int]]:
    """Packages with at least one successful build, per `vX.Y` minor line.

    Reported because the shape is the argument: coverage is a flat plateau across every minor line,
    which says the ~31% at our pin is not the ecosystem having moved past us. It is that only about
    a third of Reservoir builds at ANY pin — the rest are abandoned course repos and one-offs.
    """
    per_minor: dict[str, set[str]] = {}
    for pkg_dir, _ in iter_packages(index_root):
        for b in _builds_of(pkg_dir):
            tag = b.toolchain.rsplit(":", 1)[-1]  # "v4.31.0-rc1"
            parts = tag.lstrip("v").split(".")
            if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
                per_minor.setdefault(f"v{parts[0]}.{parts[1]}", set()).add(str(pkg_dir))
    return sorted(
        ((k, len(v)) for k, v in per_minor.items()),
        key=lambda kv: [int(x) for x in kv[0].lstrip("v").split(".")],
    )


def clone_index(dest: Path) -> Path:
    if (dest / ".git").is_dir():
        subprocess.run(["git", "-C", str(dest), "pull", "--ff-only"], check=True)
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "clone", "--depth", "1", INDEX_URL, str(dest)], check=True)
    return dest


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--index", type=Path, required=True,
                    help="path to a reservoir-index clone (created if --clone is passed)")
    ap.add_argument("--clone", action="store_true", help="clone or fast-forward the index first")
    ap.add_argument("--toolchain-prefix", default=DEFAULT_TOOLCHAIN_PREFIX)
    ap.add_argument("--as-committed", action="store_true",
                    help="keep only packages whose committed manifest built (requiredUpdate=false)")
    ap.add_argument("--out", type=Path, help="write the cohort as JSON here")
    ap.add_argument("--coverage", action="store_true", help="also print the per-minor coverage table")
    args = ap.parse_args()

    index = clone_index(args.index) if args.clone else args.index
    if not index.is_dir():
        print(f"no such index: {index}  (pass --clone to fetch it)", file=sys.stderr)
        return 2

    candidates, counters = select(index, args.toolchain_prefix)
    if args.as_committed:
        candidates = [c for c in candidates if c.as_committed]

    head = subprocess.run(["git", "-C", str(index), "rev-parse", "HEAD"],
                          capture_output=True, text=True).stdout.strip()

    print(f"index {index}  @ {head or '(unknown)'}")
    print(f"toolchain prefix: {args.toolchain_prefix}\n")
    n = counters.get("packages", 0)
    for key, label in (("packages", "packages in the index"),
                       ("ever_built", "ever built successfully"),
                       ("built_at_pin", "built OK at the prefix"),
                       ("as_committed", "...as committed (requiredUpdate=false)"),
                       ("tested", "...and passed their own tests")):
        v = counters.get(key, 0)
        print(f"  {label:<46} {v:>5}   {v / n:>6.1%}" if n else f"  {label:<46} {v:>5}")
    print(f"\nemitted: {len(candidates)} candidates")

    if args.coverage:
        print("\nsuccessful-build coverage per minor line:")
        for tag, cnt in toolchain_coverage(index):
            print(f"  {tag:<8} {cnt:>5}   {cnt / n:>6.1%}" if n else f"  {tag:<8} {cnt:>5}")

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps({
            "index_head": head,
            "toolchain_prefix": args.toolchain_prefix,
            "as_committed_only": bool(args.as_committed),
            "counters": counters,
            "coverage_per_minor": dict(toolchain_coverage(index)),
            "candidates": [asdict(c) for c in candidates],
        }, indent=1, sort_keys=True) + "\n")
        print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
