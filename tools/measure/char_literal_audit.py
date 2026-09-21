#!/usr/bin/env python3
"""GAP-M1-007's affected-file set: which `.lean` files change their atom set when `lean_atoms`
learns Lean's char literals, measured against the lexer the previous artifact was built with.

WHY THIS EXISTS RATHER THAN A GREP
──────────────────────────────────
`reports/gaps/S21.json`'s GAP-M1-007 entry defers the fix and names its price: *"measure the
affected-file set first (grep for quote-bearing char literals, re-resolve those files, diff dep
sets) — deps_v3b's 8,344 files went through the identical lexer, so changing char-literal semantics
mid-artifact would make it internally inconsistent."* A grep answers only the first half. The
question that decides whether the fix is safe to land is how many files and how many declarations
the change MOVES, and that is a diff of two lexers over the same bytes.

So this loads the baseline `lean_atoms` out of git (`git show <rev>:scmd/lean/deps.py`, imported
under its own module name) and runs both over every source file of every corpus source, reporting
mathlib and the acquired v3 sources SEPARATELY — the claim that the desync is inert for the
existing corpus has to be evidence, not assertion.

WHAT IS COUNTED, AND WHY THE DECLARATION FIGURE IS A LEXICAL FLOOR
──────────────────────────────────────────────────────────────────
Declaration boundaries here come from `tools/corpus/source_audit.py`'s `DECL_RE`, the same lexical
declaration-head scan S19 used to size the cohort and called a FLOOR for the same reason: a real
boundary needs the parser. It is the right instrument anyway, because the question is *how many
declarations a re-resolve would have to touch*, and a lexical block that contains a changed atom is
exactly a declaration whose dep set is at risk.

Two shapes are separated because they cost differently:

  * a QUOTE-BEARING literal (`'"'`, `'\\''`) DESYNCHRONISES — the following text is read as string
    and the next real string as code, so atoms vanish or appear far away from the literal;
  * an ordinary literal (`'a'`, `'\\n'`) merely leaked its content as a phantom atom, because the
    old lexer stepped over the opening quote and then read `a'` as an identifier.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Callable

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.common.paths import load_host_config          # noqa: E402
from scmd.lean.deps import lean_atoms                   # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from corpus.source_audit import DECL_RE                 # noqa: E402

#: The desyncing shape. Used only to CLASSIFY a diff, never to produce one — the diff is the two
#: lexers disagreeing. Deliberately a raw-text grep (this is the "grep for quote-bearing char
#: literals" the ledger entry asks for), so it also counts occurrences inside comments and strings,
#: where neither lexer ever reaches them: `verse-lab/lentil` reports 1 and changes 0 files.
_QUOTE_BEARING = re.compile(r"'(?:\"|\\')'")

_baseline: Callable[[str], list[Any]] | None = None


def _load_baseline(rev: str) -> Callable[[str], list[Any]]:
    """`lean_atoms` as of `rev`, imported as its own module so both live in one process."""
    src = subprocess.run(["git", "show", f"{rev}:scmd/lean/deps.py"],
                         check=True, capture_output=True, text=True,
                         cwd=Path(__file__).resolve().parents[2]).stdout
    # Per-process path: every worker loads its own copy, and a shared one raced — one process
    # truncating the file while another imported it produced a module with no `lean_atoms`.
    tmp = Path(tempfile.gettempdir()) / f"_scmd_deps_baseline_{os.getpid()}.py"
    tmp.write_text(src, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("scmd_deps_baseline", tmp)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    # `@dataclass` reads `sys.modules[cls.__module__]` to resolve its own annotations, so a module
    # executed before it is registered dies on `Atom`. Register first, execute second.
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod.lean_atoms


def _scan(job: tuple[str, str]) -> dict[str, Any]:
    """One file: does the atom set move, and how many declaration blocks move with it."""
    rev, path = job
    global _baseline
    if _baseline is None:                       # one import per worker process
        _baseline = _load_baseline(rev)
    text = Path(path).read_text(encoding="utf-8", errors="replace")

    new = [(a.text, a.char_start) for a in lean_atoms(text)]
    old = [(a.text, a.char_start) for a in _baseline(text)]
    row: dict[str, Any] = {
        "path": path,
        "n_quote_bearing": len(_QUOTE_BEARING.findall(text)),
        "changed": new != old,
        "n_atoms_old": len(old), "n_atoms_new": len(new),
        "n_decls_changed": 0, "n_decls": 0,
    }
    heads = [m.start() for m in DECL_RE.finditer(text)]
    row["n_decls"] = len(heads)
    if not row["changed"]:
        return row
    bounds = list(zip(heads, heads[1:] + [len(text)]))
    for lo, hi in bounds:
        if [t for t in new if lo <= t[1] < hi] != [t for t in old if lo <= t[1] < hi]:
            row["n_decls_changed"] += 1
    # Atoms outside any declaration block (the file header) still count as a changed file, so the
    # per-declaration figure can legitimately be 0 on a file the diff flags.
    row["gone"] = sorted({t[0] for t in old} - {t[0] for t in new})[:8]
    row["appeared"] = sorted({t[0] for t in new} - {t[0] for t in old})[:8]
    return row


def _corpora(cfg: Any, acquired: Path) -> list[tuple[str, str, list[Path]]]:
    """`(corpus, source, files)` — mathlib from the host config, the rest from S21d's record."""
    out: list[tuple[str, str, list[Path]]] = []
    for s in cfg.lean.sources:
        out.append(("mathlib" if s.name == "mathlib" else "acquired", s.name,
                    sorted(p for p in s.module_root.rglob("*.lean") if p.is_file())))
    if acquired.exists():
        seen = {name for _, name, _ in out}
        for r in json.loads(acquired.read_text(encoding="utf-8"))["acquired"]:
            root, libs = r.get("package_root") or "", r.get("libs") or []
            if r.get("status") != "built" or not root or r["full_name"] in seen:
                continue
            files: list[Path] = []
            for lib in libs:
                # A DIRECTORY can be named `Foo.lean` (LeanBridge/Mathlib/Units.lean is one).
                files += sorted(p for p in (Path(root) / lib).rglob("*.lean")
                                if p.is_file())
            if files:
                out.append(("acquired", r["full_name"], files))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--host", default="",
                    help="host config naming the sources. NOTE: `node1` now carries the full "
                         "79-source corpus_v3 array (node1-v3.toml retired at the freeze), so the "
                         "mathlib+batteries reading this flag once selected — deps_v3b's 8,344 "
                         "modules — is no longer available from a committed host file")
    ap.add_argument("--baseline-rev", default="HEAD",
                    help="the lexer to diff against — the rev deps_v3b was built with")
    ap.add_argument("--acquired", default="config/sources/v4.31-acquired.json")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    cfg = load_host_config(args.host or None)
    groups = _corpora(cfg, Path(args.acquired))
    per_corpus: dict[str, dict[str, int]] = {}
    per_source: list[dict[str, Any]] = []
    changed_files: list[dict[str, Any]] = []

    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for corpus, name, files in groups:
            rows = list(pool.map(_scan, [(args.baseline_rev, str(f)) for f in files],
                                 chunksize=16))
            agg = {
                "n_files": len(rows),
                "n_files_with_quote_bearing": sum(1 for r in rows if r["n_quote_bearing"]),
                "n_quote_bearing": sum(r["n_quote_bearing"] for r in rows),
                "n_files_changed": sum(1 for r in rows if r["changed"]),
                "n_decls": sum(r["n_decls"] for r in rows),
                "n_decls_changed": sum(r["n_decls_changed"] for r in rows),
            }
            per_source.append({"corpus": corpus, "source": name, **agg})
            tot = per_corpus.setdefault(corpus, {k: 0 for k in agg})
            for k, v in agg.items():
                tot[k] += v
            changed_files += [r for r in rows if r["changed"]]
            print(f"{corpus:9s} {name:44s} files {agg['n_files']:6d}  "
                  f"quote-bearing {agg['n_quote_bearing']:5d} in {agg['n_files_with_quote_bearing']:4d}  "
                  f"changed files {agg['n_files_changed']:5d}  decls {agg['n_decls_changed']:5d}",
                  flush=True)

    print("\n── totals ─────────────────────────────────────────────")
    for corpus, agg in sorted(per_corpus.items()):
        print(f"{corpus:9s} {agg}")

    if args.out:
        Path(args.out).write_text(json.dumps({
            "baseline_rev": subprocess.run(
                ["git", "rev-parse", args.baseline_rev], check=True, capture_output=True,
                text=True, cwd=Path(__file__).resolve().parents[2]).stdout.strip(),
            "per_corpus": per_corpus,
            "per_source": per_source,
            "changed_files": sorted(changed_files, key=lambda r: -r["n_decls_changed"]),
        }, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
