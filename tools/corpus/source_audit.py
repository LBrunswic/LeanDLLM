#!/usr/bin/env python3
"""Is a candidate repository a CORPUS or a SKELETON? The cheap pre-filter that decides acquisition.

WHY THIS EXISTS
───────────────
`reservoir_cohort.py` answers "which packages build at our pin" — 249 of them, with a verified
revision each. It says nothing about whether a package contains mathematics. Most of that cohort is
tooling: `aesop` is 137 files and **5** theorem-shaped declarations, `Cli` is a command-line parser,
`LSpec` is a test framework. Extracting them would cost REPL-hours and yield nothing.

Three properties decide the question and NONE of them is published anywhere in the ecosystem:

  * **`sorry` density.** `teorth/analysis` is 2.07 MB of deliberately incomplete textbook
    exercises; `google-deepmind/formal-conjectures` is statements with no proofs at all. Both build
    perfectly. A repo whose theorems are mostly `sorry` is a skeleton — and its unproved statements
    are the thing a prover is supposed to PRODUCE, not read.
  * **Generated data dumped as Lean.** `CBirkbeck/LeanBridge` would inject 1.57 GB of LMFDB
    modular-form tables, single files at 56.4 MB, zero proof content. GitHub's `/languages` API
    cannot be used to detect this: it silently EXCLUDES files marked `linguist-generated`, so
    `equational_theories` reports 2.65 MB against 9.94 MB in the raw tree. The measurement has to
    happen on a checkout.
  * **`ForMathlib/`-shaped staging subtrees**, which are the cross-source duplicate vector `[S21]`
    gates. Carleson self-reports 9.6k of its 35.6k lines are destined for upstreaming; a lemma
    proved there AND already upstreamed is two examples with one name and two proofs.

WHAT THIS TOOL IS, PRECISELY
────────────────────────────
**A lexical approximation, and it says so rather than implying otherwise.** It strips comments and
counts declaration heads with a regex. It does NOT elaborate anything — that is what the S21
extraction pass does through the REPL, exactly, at a cost of REPL-hours per source. The point of
being approximate here is that the decision this feeds is *which repos are worth those hours*, and
an instrument that costs what it is triaging is not a triage.

Two consequences to keep in view when reading its output. It cannot see declarations produced by
elaboration (`to_additive` derivations, structure projections, recursors) — the same ~110k-name blind
spot that made GAP-M2-001, so its counts are a FLOOR. And a `sorry` inside a `macro` or an
`example` is counted like any other; `example`s are tallied separately so that a teaching repo full
of worked exercises does not read as a proof corpus.

Nothing here is a gate. `[S19.thresholds]` holds the bounds, `source_admit.py` applies them, and
this pass emits only the raw fields. `fetch` and `resolve_head` are the only parts that touch the
network.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, asdict, field
from pathlib import Path

#: `[S19.thresholds].source_file_bytes_max`. Restated as a default rather than imported so this tool
#: runs standalone; the gate is the authority and the report records which value was used.
DEFAULT_FILE_BYTES_MAX = 262_144

#: Path components that mark a staging subtree destined for upstreaming into mathlib. Matched
#: case-insensitively against every path part, so `Carleson/ForMathlib/…` and
#: `FormalConjecturesForMathlib/…` both hit.
STAGING_MARKERS = ("formathlib", "tomathlib", "mathlibextras")

#: Declaration heads. Lean permits a stack of modifiers and an attribute block before the keyword,
#: and `attribute`/`variable`/`open` are deliberately absent — they declare nothing citable.
_MODIFIERS = r"(?:@\[[^\]]*\]\s*|private\s+|protected\s+|nonrec\s+|noncomputable\s+|partial\s+|unsafe\s+|scoped\s+|local\s+)*"
DECL_RE = re.compile(
    rf"^\s*{_MODIFIERS}(?P<kw>theorem|lemma|def|abbrev|instance|example|axiom|structure|inductive|class)\b",
    re.MULTILINE,
)

#: `sorry` as a whole token: not `sorryAx`, not `my_sorry`, not `Sorry`.
SORRY_RE = re.compile(r"(?<![A-Za-z0-9_.'])sorry(?![A-Za-z0-9_'])")

#: Declarations that carry a proof obligation. `def`/`structure`/`instance` can contain `sorry` too,
#: but a `sorry`'d THEOREM is the one that makes a repo a skeleton, so the rate is reported over
#: these and the rest are counted separately.
PROOF_KINDS = frozenset({"theorem", "lemma"})


def strip_comments(src: str) -> str:
    """Remove Lean comments, preserving length is NOT required — only token content matters here.

    Handles nested `/- -/` (Lean nests them, unlike C) and `--` to end of line, and skips over
    string literals so that a `--` inside `"…"` does not eat the rest of the line. Char literals are
    not special-cased: `'-'` cannot start a comment because `--` needs two.
    """
    out: list[str] = []
    i, n, depth = 0, len(src), 0
    in_str = False
    while i < n:
        c = src[i]
        nxt = src[i + 1] if i + 1 < n else ""
        if depth:
            if c == "/" and nxt == "-":
                depth += 1
                i += 2
                continue
            if c == "-" and nxt == "/":
                depth -= 1
                i += 2
                continue
            # Keep newlines so line-oriented regexes still see the right structure.
            out.append("\n" if c == "\n" else " ")
            i += 1
            continue
        if in_str:
            out.append(c)
            if c == "\\":
                if i + 1 < n:
                    out.append(src[i + 1])
                i += 2
                continue
            if c == '"':
                in_str = False
            i += 1
            continue
        if c == '"':
            in_str = True
            out.append(c)
            i += 1
            continue
        if c == "/" and nxt == "-":
            depth = 1
            i += 2
            continue
        if c == "-" and nxt == "-":
            while i < n and src[i] != "\n":
                i += 1
            continue
        out.append(c)
        i += 1
    return "".join(out)


@dataclass
class FileStat:
    path: str
    bytes: int
    decls: dict[str, int] = field(default_factory=dict)
    sorry_decls: int = 0
    sorry_tokens: int = 0


@dataclass
class SourceAudit:
    full_name: str
    revision: str
    ok: bool
    error: str | None = None
    lean_files: int = 0
    lean_bytes: int = 0
    counted_files: int = 0
    counted_bytes: int = 0
    oversize_files: list[str] = field(default_factory=list)
    oversize_bytes: int = 0
    generated_files: int = 0
    generated_bytes: int = 0
    staging_files: int = 0
    staging_bytes: int = 0
    decls: dict[str, int] = field(default_factory=dict)
    proof_decls: int = 0
    sorry_proof_decls: int = 0
    sorry_frac: float = 0.0
    axiom_count: int = 0
    largest_file: str | None = None
    largest_bytes: int = 0
    #: The checkout's own `lean-toolchain` and its manifest's mathlib rev, populated since the S21d web discovery
    #: (2026-08-11). The cohort path never needed them — Reservoir names the toolchain — but a
    #: web-discovered repo's pin is otherwise known only from a raw-file fetch made BEFORE the
    #: checkout existed, and the checkout is the authority. `None` = file absent, not "unknown".
    toolchain: str | None = None
    manifest_mathlib_rev: str | None = None
    #: Counted files living under a top-level `Mathlib/`, `Batteries/` or `Std/` directory. The
    #: S21d web-discovery pricing checkpoint's top rows were mathlib4 COPIES — fresh re-uploads GitHub's fork
    #: filter cannot see, plus projects vendoring mathlib source inside their own tree — each
    #: reading ~188k "usable" declarations that are not new content. This field is the cheap
    #: measurement that lets the admit pass CLASSIFY them instead of headline-ing them; the
    #: admission rule itself does not move.
    vendored_lib_files: int = 0


def linguist_generated_globs(root: Path) -> list[re.Pattern]:
    """Patterns from `.gitattributes` marking generated trees.

    This is the measurement trap that changes every byte count: GitHub's `/languages` API applies
    these silently, so a figure taken from that API is not the figure a checkout produces.
    """
    pats: list[re.Pattern] = []
    for ga in root.rglob(".gitattributes"):
        try:
            lines = ga.read_text(errors="replace").splitlines()
        except OSError:
            continue
        rel_dir = ga.parent.relative_to(root)
        for line in lines:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if len(parts) < 2:
                continue
            attrs = " ".join(parts[1:])
            if "linguist-generated" not in attrs or "-linguist-generated" in attrs:
                continue
            glob = parts[0]
            prefix = "" if rel_dir == Path(".") else f"{rel_dir.as_posix()}/"
            rx = re.escape(prefix + glob.lstrip("/")).replace(r"\*\*", ".*").replace(r"\*", "[^/]*")
            pats.append(re.compile("^" + rx + "$"))
    return pats


def audit_tree(root: Path, full_name: str, revision: str, file_bytes_max: int) -> SourceAudit:
    a = SourceAudit(full_name=full_name, revision=revision, ok=True)
    try:
        a.toolchain = (root / "lean-toolchain").read_text(errors="replace").strip() or None
    except OSError:
        pass
    try:
        pkgs = json.loads((root / "lake-manifest.json").read_text(errors="replace")).get("packages")
        a.manifest_mathlib_rev = next((p.get("rev") for p in pkgs or []
                                       if isinstance(p, dict) and p.get("name") == "mathlib"), None)
    except (OSError, json.JSONDecodeError, AttributeError):
        pass
    gen_pats = linguist_generated_globs(root)
    totals: dict[str, int] = {}

    for p in sorted(root.rglob("*.lean")):
        rel_parts = p.relative_to(root).parts
        # RELATIVE to the audited root, never the absolute path. The original tested `p.parts`,
        # which contains the whole path — so auditing a tree that itself lives under a `.lake`
        # directory (every package in a lake workspace: `.lake/packages/batteries/...`) skipped
        # EVERY file and returned all-zero counts with `ok: true`. A skip indistinguishable from
        # an empty repo, found when the batteries re-audit at the workspace rev read 0 files for a
        # package with 175. What the guard is for — a checkout's own nested `.lake` build tree and
        # `.git` — is exactly the relative test.
        if ".lake" in rel_parts or ".git" in rel_parts:
            continue
        rel = p.relative_to(root).as_posix()
        try:
            size = p.stat().st_size
        except OSError:
            continue
        a.lean_files += 1
        a.lean_bytes += size
        if size > a.largest_bytes:
            a.largest_bytes, a.largest_file = size, rel

        if any(rx.match(rel) for rx in gen_pats):
            a.generated_files += 1
            a.generated_bytes += size
            continue
        if size > file_bytes_max:
            a.oversize_files.append(f"{rel} ({size:,} B)")
            a.oversize_bytes += size
            continue

        is_staging = any(m in part.lower() for part in p.relative_to(root).parts for m in STAGING_MARKERS)
        if is_staging:
            a.staging_files += 1
            a.staging_bytes += size
        if rel_parts[0] in ("Mathlib", "Batteries", "Std"):
            a.vendored_lib_files += 1

        try:
            src = strip_comments(p.read_text(errors="replace"))
        except OSError:
            continue
        a.counted_files += 1
        a.counted_bytes += size

        # One pass: every declaration head, then the body up to the next head.
        heads = [(m.start(), m.group("kw")) for m in DECL_RE.finditer(src)]
        for idx, (pos, kw) in enumerate(heads):
            totals[kw] = totals.get(kw, 0) + 1
            end = heads[idx + 1][0] if idx + 1 < len(heads) else len(src)
            if kw in PROOF_KINDS:
                a.proof_decls += 1
                if SORRY_RE.search(src, pos, end):
                    a.sorry_proof_decls += 1

    a.decls = dict(sorted(totals.items()))
    a.axiom_count = totals.get("axiom", 0)
    a.sorry_frac = (a.sorry_proof_decls / a.proof_decls) if a.proof_decls else 0.0
    return a


def resolve_head(url: str, timeout_s: int) -> str:
    """The default-branch sha of a repo we have no cohort record for.

    `[S19]`'s negative controls are named by the stop clause and are all OUTSIDE the cohort — none of
    the four builds as-committed at v4.31.x, which is why the first sweep never drew them. They still
    have to go through the same `audit_tree`, so they need a revision, and HEAD is the only one that
    exists for them. Recorded in the output like any other, so the control is re-runnable at the
    revision it actually measured rather than at whatever HEAD becomes.
    """
    out = subprocess.run(["git", "ls-remote", url, "HEAD"], capture_output=True, text=True,
                         timeout=timeout_s, check=True)
    line = out.stdout.strip().split("\n")[0]
    sha = line.split()[0] if line else ""
    if len(sha) != 40 or any(c not in "0123456789abcdef" for c in sha):
        raise ValueError(f"{url}: ls-remote HEAD returned {line!r}")
    return sha


def fetch(work: Path, url: str, revision: str, timeout_s: int) -> None:
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    run = lambda *c: subprocess.run(c, cwd=work, check=True, capture_output=True, timeout=timeout_s)
    run("git", "init", "-q", ".")
    run("git", "remote", "add", "origin", url)
    # A pinned SHA, not a branch: the cohort's whole value is that Reservoir named a revision that
    # built. GitHub serves arbitrary reachable SHAs to `fetch`, so --depth 1 is enough.
    run("git", "fetch", "-q", "--depth", "1", "origin", revision)
    run("git", "checkout", "-q", "FETCH_HEAD")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cohort", type=Path, help="JSON from reservoir_cohort.py")
    ap.add_argument("--candidates", type=Path,
                    help="JSON from github_discovery.py — the S21d web-discovery sweep. Rows are audited at "
                         "their resolved HEAD (a web candidate has no Reservoir-named revision, "
                         "the same situation as the negative controls), and the file's "
                         "`retrieved_at` is copied into the output so the admit pass can refuse a "
                         "candidates/audit pair that never belonged together")
    ap.add_argument("--pin-classes", nargs="*", default=["pin_v431", "other_pin"],
                    help="with --candidates: audit only these `pin_class` buckets. The default "
                         "excludes `lean3_or_none` (nothing to acquire) but keeps both Lean-4 "
                         "buckets — `other_pin` is what SIZES the cohort-B decision")
    ap.add_argument("--repos", nargs="*", default=[],
                    help="audit these `owner/name[@rev]` outside any cohort (rev defaults to HEAD). "
                         "This is how [S19]'s negative controls are drawn: they are named by the "
                         "stop clause and none of them is IN the cohort")
    ap.add_argument("--resume", action="store_true",
                    help="reuse `ok` rows already present in --out and audit only the rest. A "
                         "failed row is always re-audited: a transient fetch failure frozen into "
                         "the artifact would be a skip reading as a measurement")
    ap.add_argument("--work", type=Path, required=True, help="scratch dir for shallow checkouts")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--file-bytes-max", type=int, default=DEFAULT_FILE_BYTES_MAX)
    ap.add_argument("--timeout-s", type=int, default=600)
    ap.add_argument("--limit", type=int, default=0, help="audit only the first N (0 = all)")
    ap.add_argument("--only", nargs="*", help="audit only these full_names")
    ap.add_argument("--keep", action="store_true", help="do not delete each checkout after auditing")
    ap.add_argument("--workers", type=int, default=1,
                    help="concurrent fetch+audit threads. 1 preserves the historical serial "
                         "behaviour; the S21d web-discovery sweep runs 12 because ~4,000 shallow fetches "
                         "serially is a wall-clock cost with no accuracy return")
    args = ap.parse_args()
    if not args.cohort and not args.repos and not args.candidates:
        ap.error("one of --cohort, --candidates or --repos is required")

    cohort: dict = {}
    web: dict = {}
    cands: list[dict] = []
    if args.cohort:
        cohort = json.loads(args.cohort.read_text())
        cands = [c for c in cohort["candidates"] if c["as_committed"]]
    if args.candidates:
        web = json.loads(args.candidates.read_text())
        # `revision: ""` = resolve HEAD at fetch time and record what it was — the same contract
        # `--repos` uses for the negative controls. Ordered by descending size so the sweep's most
        # informative rows land first and an interrupted run still measured something.
        cands += sorted((({"full_name": c["full_name"], "repo_url": c["repo_url"], "revision": "",
                           "as_committed": False, "size_kb": c.get("size_kb") or 0})
                         for c in web["candidates"] if c.get("pin_class") in set(args.pin_classes)),
                        key=lambda c: (-c["size_kb"], c["full_name"]))
    if args.only:
        want = {s.lower() for s in args.only}
        cands = [c for c in cands if c["full_name"].lower() in want]
    if args.limit:
        cands = cands[: args.limit]
    for spec in args.repos:
        full_name, _, rev = spec.partition("@")
        url = f"https://github.com/{full_name}"
        cands.append({"full_name": full_name, "repo_url": url, "as_committed": False,
                      "revision": rev or resolve_head(url, args.timeout_s)})

    done: dict[str, dict] = {}
    if args.resume and args.out.exists():
        done = {s["full_name"]: s for s in json.loads(args.out.read_text())["sources"]
                if s.get("ok")}

    args.work.mkdir(parents=True, exist_ok=True)

    def audit_one(c: dict) -> SourceAudit:
        name, rev, url = c["full_name"], c["revision"], c["repo_url"]
        dest = args.work / name.replace("/", "__").replace(":", "_")
        try:
            if not rev:
                rev = resolve_head(url, args.timeout_s)
            fetch(dest, url, rev, args.timeout_s)
        except subprocess.TimeoutExpired:
            return SourceAudit(name, rev, ok=False, error=f"fetch timeout >{args.timeout_s}s")
        except subprocess.CalledProcessError as e:
            # `resolve_head` captures with text=True (str stderr); `fetch` without (bytes). The
            # first dead repo whose ls-remote failed hit `.decode` on a str, the exception escaped
            # the worker and ended a 2,400-row sweep — the exact failure the per-repo isolation
            # exists to prevent, one layer up from where it was pointing.
            raw = e.stderr or b""
            text = raw.decode(errors="replace") if isinstance(raw, bytes) else raw
            msg = text.strip().splitlines()
            return SourceAudit(name, rev, ok=False, error=(msg[-1] if msg else "fetch failed")[:200])
        except Exception as e:  # noqa: BLE001 — one bad repo must not end the sweep
            return SourceAudit(name, rev, ok=False, error=f"{type(e).__name__}: {e}"[:200])
        try:
            a = audit_tree(dest, name, rev, args.file_bytes_max)
        except Exception as e:  # noqa: BLE001 — one bad repo must not end the sweep
            a = SourceAudit(name, rev, ok=False, error=f"{type(e).__name__}: {e}"[:200])
        finally:
            if not args.keep:
                shutil.rmtree(dest, ignore_errors=True)
        return a

    # Threads, not processes: `fetch` is a subprocess and `audit_tree` is file IO plus a small
    # regex pass, so the GIL is idle for most of each repo. Batched so results land in CANDS
    # ORDER whatever the completion order — the artifact must not encode scheduling noise — and
    # the checkpoint after each batch is what makes --resume worth having at this scale.
    results: list[SourceAudit] = []
    for c in cands:
        if c["full_name"] in done:
            results.append(SourceAudit(**done[c["full_name"]]))
    todo = [c for c in cands if c["full_name"] not in done]
    n_done = 0
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
        for lo in range(0, len(todo), 25):
            batch = todo[lo:lo + 25]
            for a in ex.map(audit_one, batch):
                results.append(a)
                n_done += 1
                tag = (f"{a.lean_files:>5} files  {a.counted_bytes/1e6:>7.2f} MB  "
                       f"{a.proof_decls:>6} thm  sorry {a.sorry_frac:.3f}") if a.ok \
                    else f"FAILED: {a.error}"
                print(f"[{n_done:>4}/{len(todo)}] {a.full_name:50s} {tag}", flush=True)
            _write(args, cohort, web, cands, results)

    _write(args, cohort, web, cands, results)
    print(f"\nwrote {args.out}  ({len(results)} audited, {sum(1 for r in results if not r.ok)} failed)")
    return 0


def _write(args, cohort: dict, web: dict, cands: list[dict], results: list[SourceAudit]) -> None:
    args.out.parent.mkdir(parents=True, exist_ok=True)
    out = {
        "cohort_index_head": cohort.get("index_head"),
        "toolchain_prefix": cohort.get("toolchain_prefix"),
        "off_cohort": sorted(c["full_name"] for c in cands if not c["as_committed"]),
        "file_bytes_max": args.file_bytes_max,
        "audited": len(results),
        "sources": [asdict(r) for r in results],
    }
    if web:
        # The pairing key `source_admit.py --web` refuses to run without: an audit belongs to
        # exactly the candidate sweep it drew from, same discipline as `cohort_index_head`.
        out["web_retrieved_at"] = web.get("retrieved_at")
    args.out.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
