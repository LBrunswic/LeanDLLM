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
    ap.add_argument("--repos", nargs="*", default=[],
                    help="audit these `owner/name[@rev]` outside any cohort (rev defaults to HEAD). "
                         "This is how [S19]'s negative controls are drawn: they are named by the "
                         "stop clause and none of them is IN the cohort")
    ap.add_argument("--work", type=Path, required=True, help="scratch dir for shallow checkouts")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--file-bytes-max", type=int, default=DEFAULT_FILE_BYTES_MAX)
    ap.add_argument("--timeout-s", type=int, default=600)
    ap.add_argument("--limit", type=int, default=0, help="audit only the first N (0 = all)")
    ap.add_argument("--only", nargs="*", help="audit only these full_names")
    ap.add_argument("--keep", action="store_true", help="do not delete each checkout after auditing")
    args = ap.parse_args()
    if not args.cohort and not args.repos:
        ap.error("one of --cohort or --repos is required")

    cohort: dict = {}
    cands: list[dict] = []
    if args.cohort:
        cohort = json.loads(args.cohort.read_text())
        cands = [c for c in cohort["candidates"] if c["as_committed"]]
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

    args.work.mkdir(parents=True, exist_ok=True)
    results: list[SourceAudit] = []
    for i, c in enumerate(cands, 1):
        name, rev, url = c["full_name"], c["revision"], c["repo_url"]
        dest = args.work / name.replace("/", "__")
        print(f"[{i:>3}/{len(cands)}] {name} @ {rev[:9]}", flush=True)
        try:
            fetch(dest, url, rev, args.timeout_s)
        except subprocess.TimeoutExpired:
            results.append(SourceAudit(name, rev, ok=False, error=f"fetch timeout >{args.timeout_s}s"))
            continue
        except subprocess.CalledProcessError as e:
            msg = (e.stderr or b"").decode(errors="replace").strip().splitlines()
            results.append(SourceAudit(name, rev, ok=False, error=(msg[-1] if msg else "fetch failed")[:200]))
            continue
        try:
            a = audit_tree(dest, name, rev, args.file_bytes_max)
        except Exception as e:  # noqa: BLE001 — one bad repo must not end the sweep
            a = SourceAudit(name, rev, ok=False, error=f"{type(e).__name__}: {e}"[:200])
        results.append(a)
        print(f"        {a.lean_files:>5} files  {a.counted_bytes/1e6:>7.2f} MB  "
              f"{a.proof_decls:>6} thm  sorry {a.sorry_frac:.3f}"
              f"{'  OVERSIZE ' + str(len(a.oversize_files)) if a.oversize_files else ''}", flush=True)
        if not args.keep:
            shutil.rmtree(dest, ignore_errors=True)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps({
        "cohort_index_head": cohort.get("index_head"),
        "toolchain_prefix": cohort.get("toolchain_prefix"),
        "off_cohort": sorted(c["full_name"] for c in cands if not c["as_committed"]),
        "file_bytes_max": args.file_bytes_max,
        "audited": len(results),
        "sources": [asdict(r) for r in results],
    }, indent=1, sort_keys=True) + "\n")
    print(f"\nwrote {args.out}  ({len(results)} audited, {sum(1 for r in results if not r.ok)} failed)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
