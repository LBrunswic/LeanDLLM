"""`[S42]`'s control: does the resolver agree with FLT's machine-checked imports?

FLT's imports are a ground truth `lake build` has checked: a Sol file can only cite what its
import closure contains. So every resolved dependency of a target must live in a module the
target's file imports, transitively — and a resolver that disagrees with that at scale is
reporting a defect in itself (`[S42].do_not_proceed_if`). Two populations, because 22,540 of the
29,511 Sol files `import Mathlib` and cannot disagree about the mathlib half:

  strong  targets whose header has NO `import Mathlib` — the imports delimit the whole presented
          set, so EVERY resolved dep must resolve to a module in the closure;
  weak    targets with >= 1 `import Theorems.Thm_*` — only the FLT-internal deps (modules under
          `P2M.`, `Theorems.`, `Definitions.`) are tested against the closure.

"Agree" is per TARGET: the `theorem solution` declaration's whole dep set is in the closure. A
dep whose module is core Lean (`Init.`, `Lean.`, `Std.`, `Lake.`) is always in the closure — the
toolchain ships it, no file imports it. A dep name the name table does not carry is counted as
UNRESOLVED and reported beside the fraction rather than folded into it either way.

Reads `deps.jsonl` (last row per module), the FLT workspace's sources for the module graph, and
the `env-names` table (`name \\t module \\t ...`). No Lean. Writes a JSON with the two
measurement rows in the shape `scoreboard.py emit --measurements` reads.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

# Lean 4.33's module system: a header may open with `module  -- shake: …` and its imports may read
# `public import X` or `public meta import X`. mathlib's own root file does exactly that at
# `db584cd6`, and a parser that expected bare `import` read the 8,176-line import list as EMPTY —
# which made every `import Mathlib` closure four modules long and the first run of this tool
# report 21% of resolved deps off-closure. The rule is measured, not assumed: see the docstring.
IMPORT_RE = re.compile(r"^\s*(?:public\s+)?(?:meta\s+)?import\s+(?:all\s+)?(?P<mod>[\w.«»]+)")
CORE = ("Init.", "Lean.", "Std.", "Lake.")
FLT_INTERNAL = ("P2M.", "Theorems.", "Definitions.")


def read_imports(text: str) -> list[str]:
    """Imports from the module HEADER only — the rule `tools/measure/slot_closure.py` uses."""
    out: list[str] = []
    depth = 0
    for line in text.splitlines():
        s = line.strip()
        if depth:
            depth += s.count("/-") - s.count("-/")
            continue
        if not s:
            continue
        if s.startswith("/-"):
            depth = max(1 + s.count("/-") - 1 - s.count("-/"), 0)
            continue
        if s.startswith("--") or s == "module" or s.startswith("module "):
            continue
        m = IMPORT_RE.match(line)
        if not m:
            break
        out.append(m.group("mod"))
    return out


def module_graph(root: Path) -> dict[str, list[str]]:
    """`module -> direct imports` over the workspace's own trees and every `.lake/packages/*`."""
    graph: dict[str, list[str]] = {}
    roots: list[tuple[Path, str]] = [(root, "")]
    for pkg in sorted((root / ".lake" / "packages").glob("*")):
        if pkg.is_dir():
            roots.append((pkg, pkg.name))
    for base, _name in roots:
        for p in base.rglob("*.lean"):
            rel = p.relative_to(base)
            if ".lake" in rel.parts or rel.parts[0] in ("test", "tests", "scripts", "docs", "examples"):
                continue
            mod = ".".join(rel.with_suffix("").parts)
            if mod in graph:
                continue
            try:
                graph[mod] = read_imports(p.read_text(encoding="utf-8", errors="replace"))
            except OSError:
                continue
    return graph


class Closure:
    """Transitive import closure as a bitmask over module ids, memoised per module."""

    def __init__(self, graph: dict[str, list[str]]):
        self.graph = graph
        self.ids = {m: i for i, m in enumerate(sorted(graph))}
        self.memo: dict[str, int] = {}

    def of(self, mod: str) -> int:
        if mod in self.memo:
            return self.memo[mod]
        # iterative DFS so a 5,000-module mathlib chain does not hit the recursion limit
        stack = [mod]
        seen: set[str] = set()
        order: list[str] = []
        while stack:
            m = stack.pop()
            if m in seen or m in self.memo:
                continue
            seen.add(m)
            order.append(m)
            stack.extend(self.graph.get(m, ()))
        # resolve in reverse discovery order; cycles are absent in a built tree
        for m in reversed(order):
            bits = 1 << self.ids[m] if m in self.ids else 0
            for imp in self.graph.get(m, ()):
                if imp in self.memo:
                    bits |= self.memo[imp]
                elif imp in self.ids:
                    bits |= 1 << self.ids[imp]     # partial — its own closure is filled when visited
            self.memo[m] = bits
        # second pass makes the partial entries exact (a dep visited after its importer)
        changed = True
        while changed:
            changed = False
            for m in order:
                bits = self.memo[m]
                for imp in self.graph.get(m, ()):
                    b = self.memo.get(imp, 0)
                    if b & ~bits:
                        bits |= b
                        changed = True
                self.memo[m] = bits
        return self.memo[mod]

    def contains(self, closure: int, mod: str) -> bool:
        i = self.ids.get(mod)
        return i is not None and bool(closure >> i & 1)


def load_names(path: Path) -> dict[str, str]:
    names: dict[str, str] = {}
    with path.open(encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 2 and parts[0] not in names:
                names[parts[0]] = parts[1]
    return names


def last_rows(deps: Path) -> dict[str, dict[str, Any]]:
    last: dict[str, dict[str, Any]] = {}
    with deps.open(encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            last[r["module"]] = r
    return last


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--deps", required=True)
    ap.add_argument("--package-root", required=True, help="the FLT workspace (holds P2M/, .lake/)")
    ap.add_argument("--names", required=True, help="env-names table for the P2M world")
    ap.add_argument("--min-agree", type=float, default=0.844, help="[S42] threshold for both forms")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    t0 = time.time()
    root = Path(args.package_root)
    graph = module_graph(root)
    clo = Closure(graph)
    names = load_names(Path(args.names))
    rows = last_rows(Path(args.deps))
    print(f"graph {len(graph)} modules · names {len(names)} · deps rows {len(rows)} · "
          f"{time.time() - t0:.0f}s", file=sys.stderr)

    strong = Counter()
    weak = Counter()
    pop = Counter()
    per_dep = Counter()
    unresolved_names: Counter = Counter()
    off_closure: Counter = Counter()
    examples: list[dict[str, Any]] = []
    for mod, r in rows.items():
        if not r.get("ok") or not mod.startswith("P2M.Sol."):
            continue
        src = root / r["file"]
        try:
            imports = read_imports(src.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            continue
        imports_mathlib = "Mathlib" in imports
        pop["targets"] += 1
        pop["import_mathlib_root"] += imports_mathlib
        pop["import_any_mathlib_module"] += any(i == "Mathlib" or i.startswith("Mathlib.") for i in imports)
        thm_imports = [i for i in imports if i.startswith("Theorems.")]
        pop["with_thm_import"] += bool(thm_imports)
        closure = 1 << clo.ids[mod] if mod in clo.ids else 0
        for imp in imports:
            closure |= clo.of(imp)
        sol = [d for d in r["decls"] if d.get("full_name", "").endswith(".solution")]
        if not sol:
            continue
        deps = sol[0].get("deps") or []
        dep_mods: list[tuple[str, str | None]] = [(n, names.get(n)) for n in deps]
        n_unres = sum(1 for _n, m in dep_mods if m is None)
        for n, m in dep_mods:
            if m is None:
                unresolved_names[n] += 1
        def in_closure(m: str) -> bool:
            return m.startswith(CORE) or m == mod or clo.contains(closure, m)
        resolved = [(n, m) for n, m in dep_mods if m is not None]
        all_ok = all(in_closure(m) for _n, m in resolved)
        for n, m in resolved:
            per_dep["in"] += in_closure(m)
            per_dep["total"] += 1
            if not in_closure(m):
                off_closure[m.split(".")[0]] += 1
                if len(examples) < 40:
                    examples.append({"target": mod, "dep": n, "dep_module": m, "imports": imports[:8]})
        if not imports_mathlib:
            strong["n"] += 1
            strong["agree"] += all_ok
            strong["with_unresolved"] += n_unres > 0
        if thm_imports:
            internal = [(n, m) for n, m in resolved if m.startswith(FLT_INTERNAL)]
            weak["n"] += 1
            weak["agree"] += all(in_closure(m) for _n, m in internal)
            weak["n_internal_deps"] += len(internal)
            weak["with_unresolved"] += n_unres > 0

    def frac(c: Counter) -> float | None:
        return round(c["agree"] / c["n"], 6) if c["n"] else None

    s_frac, w_frac = frac(strong), frac(weak)
    src_tag = f"tools/measure/v5_resolver_control.py over {args.deps} [m]"
    def row(key: str, measured: Any, target: Any, tol: str, ok: bool | None) -> dict[str, Any]:
        return {"key": key, "measured": measured, "target": target, "tol": tol, "source": src_tag,
                "verdict": "pass" if (ok is None or ok) else "fail"}
    ms = [
        row("extract.resolver_vs_imports_agree_frac", s_frac, f">= {args.min_agree}", "frac",
            None if s_frac is None else s_frac >= args.min_agree),
        row("extract.resolver_vs_flt_imports_subset_frac", w_frac, f">= {args.min_agree}", "frac",
            None if w_frac is None else w_frac >= args.min_agree),
        row("extract.resolver_vs_imports_n", strong["n"], "report-only", "count", None),
        row("extract.resolver_vs_flt_imports_n", weak["n"], "report-only", "count", None),
        row("extract.resolver_dep_in_closure_frac",
            round(per_dep["in"] / per_dep["total"], 6) if per_dep["total"] else None,
            "report-only", "frac", None),
        row("extract.resolver_unresolved_dep_names", sum(unresolved_names.values()),
            "report-only", "count", None),
        # THE STRONG POPULATION IS "NO `import Mathlib` ROOT", NOT "NO MATHLIB MODULE AT ALL".
        # `[S42.thresholds]`'s 5,491 / 21,281 were counted lexically over all 29,511 Sol files with
        # "imports Mathlib" read as any `import Mathlib…` line; a file importing three specific
        # `Mathlib.X` modules has an import list that DOES delimit its presented set, which is the
        # property the strong form needs, so it belongs in the strong population. Both counts are
        # reported so the two definitions can be reconciled rather than silently swapped.
        row("extract.resolver_targets_scored", pop["targets"], "report-only", "count", None),
        row("extract.resolver_targets_import_mathlib_root", pop["import_mathlib_root"],
            "report-only", "count", None),
        row("extract.resolver_targets_import_any_mathlib_module", pop["import_any_mathlib_module"],
            "report-only", "count", None),
        row("extract.resolver_targets_with_thm_import", pop["with_thm_import"],
            "report-only", "count", None),
    ]
    out = {"measurements": ms, "strong": dict(strong), "weak": dict(weak), "per_dep": dict(per_dep),
           "off_closure_by_head": off_closure.most_common(20),
           "unresolved_top": unresolved_names.most_common(20), "examples": examples,
           "n_graph_modules": len(graph), "elapsed_s": round(time.time() - t0, 1)}
    Path(args.out).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    for m in ms:
        print(f"  {m['verdict'].upper():4} {m['key']:48} {m['measured']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
