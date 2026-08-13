#!/usr/bin/env python3
"""Acquire the admitted sources: check out the pinned revision, build it as committed, audit what landed.

WHY THIS EXISTS
───────────────
`source_audit.py` measures a shallow checkout and throws it away; `source_admit.py` applies
`[S19.thresholds]` to those measurements and emits the admitted list. Neither produces anything the
REPL can read. This is the missing third pass: 78 admitted sources become 78 lake WORKSPACES on
disk, each at its own pin, each with a `[[lean.sources]]` entry naming a module tree the extraction
pass can enumerate.

**The port is a checkout** (`plan/P10-corpus/objective.md`). Nothing here ports anything, because
extraction only READS: `ReplSession.run_file` hands the REPL an absolute path, the file supplies its
own imports, and `LEAN_PATH` comes from `lake env printenv` in whatever workspace the source names
(`LeanPaths.from_source`). The one-mathlib-per-workspace rule binds a project that PROVES on top of
several libraries at once. It does not bind one that reads them one at a time.

THE FOUR REFUSALS, EACH PAID FOR ONCE ALREADY
─────────────────────────────────────────────
  * **No `lake update`, ever.** P10 caveat 2: `requiredUpdate = true` means Reservoir's build only
    succeeded after re-resolving dependencies, so the named revision is not self-consistent with its
    own `lake-manifest.json` — checking it out reproduces the manifest, not the build. The admitted
    list is as-committed by construction; a source whose build needs an update is recorded FAILED
    rather than repaired, because a repaired build is a provenance hole.
  * **The toolchain must match, exactly.** `lean-toolchain` is read from the checkout and compared
    to the toolchain the audit recorded. elan installs a missing toolchain silently on first `lake`
    invocation, so without this check a v4.31.0-rc2 source would quietly acquire a second toolchain
    and then be extracted by a REPL built against neither. The 8 rc2 sources are DEFERRED by
    `--require-toolchain` with their decl count recorded (7,363, 5.8% of the new material), not
    adapted to.
  * **Bytes are measured on the checkout** (caveat 3), and the audit is re-run at the revision
    actually acquired (caveat 13) rather than trusting the cohort's numbers. The two are reported
    side by side: drift between them is one release of the source, and it is data, not an error.
  * **One workspace at a time downstream.** This pass may run its builds back to back, but nothing
    here extracts. `[S21]`'s stop clause forbids extraction concurrent across pins — two mathlib
    revisions are ~5.8 GB of oleans EACH and share no page (caveat 7, the S15 OOM one module along).

WHAT MAKES IT AFFORDABLE
────────────────────────
`lake exe cache get` unpacks mathlib's oleans from a LOCAL cache keyed by content hash, so the
second workspace at a given mathlib revision costs disk and unpack time rather than a download. The
per-source record carries `cache_s` and `build_s` separately precisely so that the first source
prices the rest instead of the sweep being estimated from fear (caveat 11: the deps pass was priced
as "an overnight job" and the committed SUMMARY said 99 minutes).

ORDERING IS BY YIELD, AND THE ORDER IS THE TIME BOX
───────────────────────────────────────────────────
Sources are acquired in descending `usable_proof_decls`: the top 20 of the 77 non-mathlib admitted
carry 100,745 of 127,798. A window that ends early therefore ends holding the material that matters,
and `--out` is append-only so the tail resumes with no rework. What this pass must NOT do is choose
a subset and call it the corpus — `[S21]`'s closing block is explicit that the corpus's size is the
admission rubric's OUTCOME, so an unfinished sweep is reported as unfinished, with the names and
yields it did not reach.

    python tools/corpus/acquire.py --limit 2 --dry-run          # what would be done, in order
    python tools/corpus/acquire.py --out config/sources/v4.31-acquired.json
    python tools/corpus/acquire.py --emit-sources /tmp/sources.toml   # the [[lean.sources]] blocks

Nothing here is a gate. `[S21]`'s rows are produced by the extraction and the shard build; this pass
emits the artifact those read, and a summary of what it could not acquire.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, asdict, field
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from source_audit import audit_tree, fetch  # noqa: E402  (sibling tool, not a package)

#: `[S19.thresholds].source_file_bytes_max`, restated as a default exactly as `source_audit.py`
#: restates it: the gate is the authority and the record says which value it used.
DEFAULT_FILE_BYTES_MAX = 262_144

#: The toolchain the pinned REPL (`repl_commit 0cc6026`) is built against. A source pinning anything
#: else is deferred rather than acquired — see the second refusal above.
DEFAULT_REQUIRE_TOOLCHAIN = "leanprover/lean4:v4.31.0"

#: Directory names that are never a library's module tree. `lake build` produces `.lake`; the rest
#: are the conventional non-library trees of a mathlib-shaped repo.
NOT_A_MODULE_TREE = frozenset({
    ".lake", ".git", ".github", ".vscode", "scripts", "test", "tests", "docs", "doc",
    "archive", "Archive", "Counterexamples", "images", "data",
})

#: Declared `lean_lib`s that are not corpus material, matched case-insensitively on the whole name.
#: A package's own test library is admitted by `lakefile.toml` exactly like its mathematics —
#: `ISTA-PLV/Coinductive` declares `Test` beside `Coinductive` — and admitting it would put its
#: declarations in the premise universe, which MOVES THE AMBIENT BOUNDARY for every other source
#: (`CorpusSource`'s docstring). Dropped here rather than filtered downstream, and recorded in
#: `libs_dropped` so the decision is visible in the artifact rather than only in this constant.
NOT_A_CORPUS_LIB = frozenset({"test", "tests", "testing", "example", "examples", "benchmark",
                              "benchmarks", "bench", "scripts", "script", "docs", "doc"})

TERMINAL_STATUSES = frozenset({"built", "deferred_toolchain", "in_workspace"})


@dataclass
class Acquired:
    """One source's acquisition record. Append-only; `status` is what resume reads."""

    full_name: str
    repo_url: str
    revision: str
    toolchain: str
    status: str = "pending"
    error: str = ""
    #: The lake workspace = the package root for a first-party checkout. Both are recorded because
    #: `CorpusSource` distinguishes them and a dependency-shaped source would differ.
    workspace: str = ""
    package_root: str = ""
    #: One entry per `lean_lib` — the module trees `[[lean.sources]].subdir` names.
    libs: list[str] = field(default_factory=list)
    libs_from: str = ""
    #: Declared libs excluded by `NOT_A_CORPUS_LIB` — a package's own test tree is not corpus.
    libs_dropped: list[str] = field(default_factory=list)
    #: `lake exe cache get`'s outcome when it is not fatal. A package with no mathlib dependency has
    #: no `cache` exe at all, and that is not a failure — the build below is the arbiter — so it is
    #: recorded here rather than in `error`, which means "why this source is not built".
    cache_note: str = ""
    #: What lake actually resolved, read from the acquired workspace's own manifest. This is the
    #: figure that makes "which mathlib was this source built against" checkable rather than assumed.
    manifest: dict[str, str] = field(default_factory=dict)
    clone_s: float = 0.0
    cache_s: float = 0.0
    build_s: float = 0.0
    audit_s: float = 0.0
    disk_bytes: int = 0
    #: The cohort's figures, carried so drift is visible without a second file open.
    cohort_usable_proof_decls: int = 0
    #: `audit_tree` re-run at the revision actually acquired.
    audit: dict[str, Any] = field(default_factory=dict)

    @property
    def audited_usable(self) -> int:
        a = self.audit
        return int(a.get("proof_decls", 0)) - int(a.get("sorry_proof_decls", 0))


def run(cmd: list[str], cwd: Path, timeout_s: int, env: dict[str, str] | None = None) -> tuple[int, str]:
    """Run a command, returning `(rc, tail)`. The TAIL is what a record can afford to keep.

    A failed `lake build` prints megabytes; the record keeps the last 2,000 characters, which is
    where Lean puts the error, and the full log stays in the workspace beside the checkout.
    """
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout_s, env=env)
    except subprocess.TimeoutExpired:
        return 124, f"timeout after {timeout_s}s: {' '.join(cmd)}"
    tail = (p.stdout or "") + (p.stderr or "")
    return p.returncode, tail[-2000:]


def read_toolchain(root: Path) -> str:
    try:
        return root.joinpath("lean-toolchain").read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def lean_libs(root: Path) -> tuple[list[str], list[str], str]:
    """The module trees this package declares, and how we know.

    Lexical, like everything else in this lane: `lakefile.toml`'s `[[lean_lib]] name =`, or
    `lakefile.lean`'s `lean_lib Foo` / `lean_lib «Foo»`. A name is kept only if the directory
    actually exists in the checkout, because a declared lib with no tree is a lib whose `srcDir`
    points somewhere this parse does not model — and enumerating a directory that is not there
    would silently contribute zero files to the corpus, which is the failure mode that reads as
    success.

    The fallback is the checkout's own top-level directories containing `.lean` files. It is
    recorded as `heuristic` so a source admitted on it can be read differently from one whose
    lakefile said so.
    """
    names: list[str] = []
    how = ""
    toml_path = root / "lakefile.toml"
    lean_path = root / "lakefile.lean"
    if toml_path.exists():
        how = "lakefile.toml"
        import tomllib
        try:
            doc = tomllib.loads(toml_path.read_text(encoding="utf-8"))
            for lib in doc.get("lean_lib", ()) or ():
                n = str(lib.get("name") or "").strip().strip("«»")
                if n:
                    names.append(n)
        except (OSError, tomllib.TOMLDecodeError, AttributeError):
            names = []
    elif lean_path.exists():
        how = "lakefile.lean"
        import re
        try:
            src = lean_path.read_text(encoding="utf-8")
        except OSError:
            src = ""
        for m in re.finditer(r"^\s*lean_lib\s+«?([A-Za-z_][A-Za-z0-9_.']*)»?", src, re.MULTILINE):
            names.append(m.group(1))

    # A declared lib whose tree is absent is dropped here rather than downstream: `subdir` is
    # `package_root / subdir` and a missing one enumerates zero files without complaining.
    present = [n for n in dict.fromkeys(names) if (root / n).is_dir()]
    if present:
        keep = [n for n in present if n.lower() not in NOT_A_CORPUS_LIB]
        return keep, [n for n in present if n not in keep], how

    found = sorted(d.name for d in root.iterdir()
                   if d.is_dir() and d.name not in NOT_A_MODULE_TREE
                   and d.name.lower() not in NOT_A_CORPUS_LIB
                   and not d.name.startswith(".")
                   and any(d.rglob("*.lean")))
    return found, [], "heuristic"


def dir_bytes(root: Path) -> int:
    total = 0
    for p in root.rglob("*"):
        try:
            if p.is_file() and not p.is_symlink():
                total += p.stat().st_size
        except OSError:
            continue
    return total


def acquire_one(rec: Acquired, workspace: Path, *, require_toolchain: str,
                file_bytes_max: int, clone_timeout_s: int, build_timeout_s: int,
                env: dict[str, str], skip_build: bool = False) -> Acquired:
    """Check out, build as committed, audit. Every failure is a recorded status, never an exception."""
    t0 = time.perf_counter()
    try:
        fetch(workspace, rec.repo_url, rec.revision, clone_timeout_s)
    except Exception as exc:                                   # noqa: BLE001 — status, not a raise
        rec.status, rec.error = "clone_failed", str(exc)[-2000:]
        return rec
    rec.clone_s = round(time.perf_counter() - t0, 2)
    rec.workspace = str(workspace)
    rec.package_root = str(workspace)

    got = read_toolchain(workspace)
    if got != require_toolchain:
        # Refused rather than adapted. elan would install `got` on the first `lake` call, and the
        # REPL is built against `require_toolchain`; the mismatch has to stop here, where it is
        # still one line in a record.
        rec.status = "toolchain_mismatch"
        rec.error = f"lean-toolchain is {got!r}, this pass requires {require_toolchain!r}"
        return rec

    if not skip_build:
        t0 = time.perf_counter()
        rc, tail = run(["lake", "exe", "cache", "get"], workspace, build_timeout_s, env)
        rec.cache_s = round(time.perf_counter() - t0, 2)
        # A package with no mathlib dependency has no `cache` exe. That is not a failure — the build
        # below is the arbiter — so the outcome is recorded and the pass continues.
        if rc != 0:
            rec.cache_note = f"[cache get rc={rc}] {tail[-400:]}"

        t0 = time.perf_counter()
        rc, tail = run(["lake", "build"], workspace, build_timeout_s, env)
        rec.build_s = round(time.perf_counter() - t0, 2)
        if rc != 0:
            rec.status = "build_failed"
            rec.error = f"[build rc={rc}] {tail}"
            (workspace / "acquire-build.log").write_text(tail, encoding="utf-8")
            return rec

    from scmd.common.paths import read_lake_manifest
    rec.manifest = read_lake_manifest(workspace)

    rec.libs, rec.libs_dropped, rec.libs_from = lean_libs(workspace)
    if not rec.libs:
        rec.status = "no_module_tree"
        rec.error = "no lean_lib directory found; nothing to enumerate"
        return rec

    t0 = time.perf_counter()
    a = audit_tree(workspace, rec.full_name, rec.revision, file_bytes_max)
    rec.audit_s = round(time.perf_counter() - t0, 2)
    rec.audit = {k: v for k, v in asdict(a).items() if k != "oversize_files"}
    rec.audit["oversize_files"] = len(a.oversize_files)
    rec.disk_bytes = dir_bytes(workspace)
    rec.status = "built"
    return rec


def load_previous(path: Path) -> dict[str, Acquired]:
    if not path.exists():
        return {}
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    out: dict[str, Acquired] = {}
    for row in doc.get("acquired", ()):
        row = dict(row)
        row.pop("audited_usable", None)
        try:
            out[row["full_name"]] = Acquired(**row)
        except TypeError:
            continue
    return out


#: The committed enumeration screens, keyed by repo `full_name`. Read here rather than spelled into
#: the emitted TOML by hand, so regenerating the source list cannot lose an exclusion — the failure
#: shape this whole pass exists to prevent, one level up.
#:
#: Anchored to the REPO ROOT via this module's own location, never a bare relative path: a relative
#: `Path` resolves against whatever cwd the operator happens to be in, and `config/sources/...`
#: from anywhere but the repo root is a `FileNotFoundError` wearing the right filename — or, worse,
#: a stale copy in a second checkout.
SCREENS_PATH = Path(__file__).resolve().parents[2] / "config" / "sources" / "generated-subtrees.json"


def load_screens(path: Path = SCREENS_PATH) -> tuple[dict[str, Any], dict[str, Any]]:
    """`(defaults, per-repo screens)` from `config/sources/generated-subtrees.json`.

    A MISSING FILE IS AN ERROR, not an empty screen. Silently emitting a source list with no
    exclusions would put `CBirkbeck/LeanBridge`'s 1.57 GB of LMFDB tables back into the corpus and
    nothing downstream would say why the file count moved — the same class of silent-filter defect
    the screen was built against.
    """
    doc = json.loads(path.read_text(encoding="utf-8"))
    return dict(doc.get("defaults") or {}), dict(doc.get("screens") or {})


def emit_sources_toml(records: list[Acquired], path: Path,
                      screens_path: Path = SCREENS_PATH) -> int:
    """The `[[lean.sources]]` blocks for every source that BUILT.

    `name` is the module tree lowercased, because that name keys the `library` field on every
    record and `_parse_sources` refuses a duplicate: Lean module names are globally unique across a
    workspace by construction, so two packages cannot both ship `Foo/`, and the tree name is
    therefore the one identifier that cannot collide. A collision here is a real ambiguity and is
    raised rather than suffixed away.

    `exclude_paths`, `drop_degenerate_proofs` and `degenerate_closers` come from
    `generated-subtrees.json`. Every source emitted here is an ACQUIRED one — mathlib and batteries
    live in the frozen workspace and are `in_workspace`, never `built` — so the degenerate default
    applies to all of them and to none of mathlib, which is the asymmetry the maintainer decided on
    2026-08-12 and which `_parse_sources` enforces at load rather than trusting this emitter to
    have got right. The DEFAULT screen is the narrowed decide-family + term-`rfl` set
    (2026-08-13); a repo wanting the wide closers names them in its screens entry, and closers on
    a repo whose screen is off are refused here because the emitted source would be refused at
    load anyway.

    An exclusion whose module-tree prefix belongs to no library of this repo is RAISED: a screen
    that silently matches nothing is a screen that was renamed out from under its config.
    """
    defaults, screens = load_screens(screens_path)
    default_degenerate = bool(defaults.get("drop_degenerate_proofs", False))
    blocks: list[str] = []
    seen: dict[str, str] = {}
    for r in records:
        if r.status != "built":
            continue
        screen = screens.get(r.full_name) or {}
        excludes = [str(x) for x in (screen.get("exclude_paths") or ())]
        unclaimed = [e for e in excludes if e.split("/", 1)[0] not in r.libs]
        if unclaimed:
            raise ValueError(
                f"{screens_path}: {r.full_name} excludes {unclaimed}, whose module tree is not "
                f"among this repo's libs {r.libs} at rev {r.revision[:9]}. An exclusion that "
                "matches nothing is an exclusion that was silently retired by a rename."
            )
        degenerate = bool(screen.get("drop_degenerate_proofs", default_degenerate))
        closers = [str(x) for x in (screen.get("degenerate_closers") or ())]
        if closers and not degenerate:
            raise ValueError(
                f"{screens_path}: {r.full_name} lists degenerate_closers {closers} with the "
                "degenerate screen off — the emitted source would be refused at load "
                "(scmd.common.paths._parse_sources); fix the screens file instead."
            )
        for lib in r.libs:
            name = lib.lower()
            if name in seen:
                raise ValueError(
                    f"module tree {lib!r} is claimed by both {seen[name]} and {r.full_name}. "
                    "Source names key the `library` field on every record; a duplicate makes "
                    "provenance ambiguous in exactly the direction that is unfalsifiable later."
                )
            seen[name] = r.full_name
            mine = [e for e in excludes if e.split("/", 1)[0] == lib]
            extra = ""
            if mine:
                extra += "exclude_paths = [" + ", ".join(f'"{e}"' for e in mine) + "]\n"
            if degenerate:
                extra += "drop_degenerate_proofs = true\n"
            if closers:
                extra += ("degenerate_closers = ["
                          + ", ".join(f'"{c}"' for c in closers) + "]\n")
            blocks.append(
                f"# {r.full_name} @ {r.revision[:9]} — {r.audited_usable} usable proof decls "
                f"[audited at the acquired rev]\n"
                f"[[lean.sources]]\n"
                f'name = "{name}"\n'
                f'library_root = "{r.workspace}"\n'
                f'package_root = "{r.package_root}"\n'
                f'subdir = "{lib}"\n'
                f'rev = "{r.revision}"\n'
                f'toolchain = "{r.toolchain}"\n'
                f"{extra}"
            )
    path.write_text("\n".join(blocks), encoding="utf-8")
    return len(blocks)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--admitted", type=Path, default=Path("config/sources/v4.31-admitted.json"),
                    help="source_admit.py's output — the admitted list this pass acquires")
    ap.add_argument("--out", type=Path, default=Path("config/sources/v4.31-acquired.json"),
                    help="append-only acquisition record; re-running skips terminal statuses")
    ap.add_argument("--root", type=Path, default=None,
                    help="where workspaces land (default $data_root/lean/sources-v4.31)")
    ap.add_argument("--host", default=None, help="host config to resolve data_root through")
    ap.add_argument("--require-toolchain", default=DEFAULT_REQUIRE_TOOLCHAIN)
    ap.add_argument("--file-bytes-max", type=int, default=DEFAULT_FILE_BYTES_MAX)
    ap.add_argument("--clone-timeout-s", type=int, default=1800)
    ap.add_argument("--build-timeout-s", type=int, default=10800)
    ap.add_argument("--limit", type=int, default=0, help="acquire only the first N pending (0 = all)")
    ap.add_argument("--only", nargs="*", default=[], help="acquire only these full_names")
    ap.add_argument("--skip", nargs="*",
                    default=["leanprover-community/mathlib", "leanprover-community/batteries"],
                    help="full_names already inside the frozen workspace. Batteries is here for the "
                         "reason caveat 13 records: Reservoir audited it at 9647daaa8 and the frozen "
                         "workspace holds fa08db58 — whatever mathlib v4.31.0's own manifest "
                         "resolved — and the corpus pins what it actually extracts, so acquiring a "
                         "second copy at the cohort's rev would extract a library the workspace does "
                         "not contain")
    ap.add_argument("--retry-failed", action="store_true",
                    help="re-attempt sources whose last status was a failure")
    ap.add_argument("--skip-build", action="store_true",
                    help="check out and audit without building — for pricing the sweep, not for use")
    ap.add_argument("--dry-run", action="store_true", help="print the plan in order and stop")
    ap.add_argument("--emit-sources", type=Path, default=None,
                    help="write the [[lean.sources]] blocks for everything built so far and stop")
    args = ap.parse_args()

    from scmd.common.paths import load_host_config
    cfg = load_host_config(args.host)
    root = args.root or (cfg.data_root / "lean" / "sources-v4.31")

    doc = json.loads(args.admitted.read_text(encoding="utf-8"))
    admitted = list(doc.get("admitted") or ())
    admitted.sort(key=lambda s: -int(s.get("usable_proof_decls", 0)))

    previous = load_previous(args.out)

    if args.emit_sources is not None:
        n = emit_sources_toml(list(previous.values()), args.emit_sources)
        print(f"{n} [[lean.sources]] block(s) -> {args.emit_sources}")
        return 0

    # Skip the in-workspace sources by name, and DEFER the wrong-toolchain ones before any network
    # call: the deferral is a decision with a number attached, not a failure discovered mid-sweep.
    plan: list[Acquired] = []
    deferred: list[Acquired] = []
    for s in admitted:
        full = str(s["full_name"])
        rec = Acquired(full_name=full, repo_url=str(s["repo_url"]), revision=str(s["revision"]),
                       toolchain=str(s.get("toolchain") or ""),
                       cohort_usable_proof_decls=int(s.get("usable_proof_decls", 0)))
        if full in args.skip:
            rec.status = "in_workspace"
            rec.error = "already resolved inside the frozen v4.31.0 workspace"
            deferred.append(rec)
            continue
        if rec.toolchain != args.require_toolchain:
            rec.status = "deferred_toolchain"
            rec.error = (f"pins {rec.toolchain!r}; the REPL at repl_commit 0cc6026 is built against "
                         f"{args.require_toolchain!r}. Deferred by decision, 2026-08-11.")
            deferred.append(rec)
            continue
        if args.only and full not in args.only:
            continue
        prev = previous.get(full)
        if prev is not None and (prev.status in TERMINAL_STATUSES or not args.retry_failed):
            continue
        plan.append(rec)

    if args.limit:
        plan = plan[:args.limit]

    n_def = sum(1 for d in deferred if d.status == "deferred_toolchain")
    d_decls = sum(d.cohort_usable_proof_decls for d in deferred if d.status == "deferred_toolchain")
    print(f"admitted {len(admitted)}  ·  in-workspace {len(args.skip)}  ·  "
          f"deferred (toolchain) {n_def} = {d_decls} usable decls  ·  "
          f"already recorded {len(previous)}  ·  to acquire now {len(plan)}")
    for i, r in enumerate(plan, 1):
        print(f"  {i:>3}. {r.cohort_usable_proof_decls:>7} decls  {r.full_name}  @ {r.revision[:9]}")
    if args.dry_run:
        return 0

    root.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    ln = cfg.lean
    if ln.toolchain_bin is not None:
        # node1's non-interactive PATH has no `~/.elan/bin`, so `lake` resolves to nothing there —
        # a failure that reads as a missing toolchain rather than a missing PATH (`LeanPaths.env`).
        env["PATH"] = f"{ln.toolchain_bin}:{env.get('PATH', '')}"

    records = dict(previous)
    for r in deferred:
        records.setdefault(r.full_name, r)

    def flush() -> None:
        rows = sorted(records.values(), key=lambda r: -r.cohort_usable_proof_decls)
        payload = {
            "schema": 1,
            "admitted_from": str(args.admitted),
            "require_toolchain": args.require_toolchain,
            "file_bytes_max": args.file_bytes_max,
            "root": str(root),
            "host": cfg.name,
            "counts": {
                "admitted": len(admitted),
                "built": sum(1 for r in rows if r.status == "built"),
                "deferred_toolchain": sum(1 for r in rows if r.status == "deferred_toolchain"),
                "in_workspace": sum(1 for r in rows if r.status == "in_workspace"),
                "failed": sum(1 for r in rows if r.status not in TERMINAL_STATUSES),
                "usable_proof_decls_built": sum(r.audited_usable for r in rows if r.status == "built"),
                "usable_proof_decls_deferred": d_decls,
            },
            "acquired": [dict(asdict(r), audited_usable=r.audited_usable) for r in rows],
        }
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(payload, indent=1, sort_keys=True) + "\n", encoding="utf-8")

    flush()
    for i, rec in enumerate(plan, 1):
        ws = root / rec.full_name.replace("/", "__")
        t0 = time.perf_counter()
        print(f"\n[{i}/{len(plan)}] {rec.full_name} @ {rec.revision[:9]} "
              f"({rec.cohort_usable_proof_decls} decls) -> {ws}", flush=True)
        if ws.exists() and rec.full_name not in previous:
            shutil.rmtree(ws)
        rec = acquire_one(rec, ws, require_toolchain=args.require_toolchain,
                          file_bytes_max=args.file_bytes_max,
                          clone_timeout_s=args.clone_timeout_s,
                          build_timeout_s=args.build_timeout_s,
                          env=env, skip_build=args.skip_build)
        records[rec.full_name] = rec
        flush()
        wall = time.perf_counter() - t0
        if rec.status == "built":
            print(f"      built in {wall:7.1f}s  (clone {rec.clone_s}s  cache {rec.cache_s}s  "
                  f"build {rec.build_s}s)  libs={rec.libs} [{rec.libs_from}]  "
                  f"usable {rec.audited_usable} (cohort {rec.cohort_usable_proof_decls})  "
                  f"disk {rec.disk_bytes / 1e9:.1f} GB", flush=True)
        else:
            print(f"      {rec.status.upper()} after {wall:7.1f}s: {rec.error.splitlines()[-1][:160] if rec.error else ''}",
                  flush=True)

    rows = sorted(records.values(), key=lambda r: -r.cohort_usable_proof_decls)
    built = [r for r in rows if r.status == "built"]
    print(f"\nbuilt {len(built)}  ·  failed "
          f"{sum(1 for r in rows if r.status not in TERMINAL_STATUSES)}  ·  "
          f"deferred {n_def}  ·  usable proof decls acquired "
          f"{sum(r.audited_usable for r in built)}")
    print(f"record: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
