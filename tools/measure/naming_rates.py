"""mathlib's naming convention, as RATES over the premise universe rather than as a style guide.

`references/lean/notes/naming-convention.md` needs numbers, not intent. The contributor docs say what
a name SHOULD look like; GAP-M2-003 is about what a generated name must look like to be
indistinguishable from a real one, and "indistinguishable" is a distributional claim. A model does
not read the style guide — it reads 64 slot strings and looks for the one that is shaped differently.

Two populations, and the difference between them is the point:

  * **cited** — every distinct name that appears in some proof's resolved `deps` (S3's `deps.jsonl`).
    This is the population a `BASE` slot is drawn from, so it is the one a near-miss must imitate.
  * **declared** — every public Mathlib-defined name in the `import Mathlib` environment
    (S3's `env_names_v1.tsv`). Strictly larger, and the gap between the two is itself informative:
    a convention that holds over what mathlib DECLARES need not hold over what mathlib CITES.

Every rate here is over `full_name.rsplit('.', 1)[-1]` — the last component — because that is the
part a mutation renames and the part a suffix lands on. Namespace depth is reported separately.

Usage:
    python tools/measure/naming_rates.py                       # both populations
    python tools/measure/naming_rates.py --json out.json       # machine-readable

No Lean toolchain. Reads `$data_root` artifacts only, so it re-derives on any host that has them.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from scmd.common.paths import load_host_config  # noqa: E402
from scmd.lean.corpus import ARTIFACT_DIRS  # noqa: E402

#: The connectives mathlib's convention is built from. `_of_` (conclusion of hypothesis), `_iff_`,
#: and the relation words that name a conclusion's head symbol.
CONNECTIVES = ("_of_", "_iff", "_eq_", "_ne_", "_lt_", "_le_", "_add_", "_mul_", "_sub_", "_div_")

#: The same suffix set `scmd.data.nearmiss.DISAMBIGUATORS` appends, so the two rates compare like
#: with like. Counting only `'` on the mathlib side would flatter the tier.
SUFFIXES = ("'", "''", "₂", "_aux", "_left", "_right")

WORD = re.compile(r"[a-z0-9]+")


def _last(name: str) -> str:
    return name.rsplit(".", 1)[-1]


def rates(names: list[str]) -> dict[str, object]:
    n = len(names)
    if not n:
        return {"n": 0}
    lasts = [_last(x) for x in names]
    suffixed = sum(1 for s in lasts if s.endswith(SUFFIXES))
    conn = Counter()
    for s in lasts:
        for c in CONNECTIVES:
            if c in s:
                conn[c] += 1
    depth = Counter(x.count(".") for x in names)
    upper = sum(1 for s in lasts if s[:1].isupper())
    underscores = Counter(min(s.count("_"), 6) for s in lasts)
    words = Counter()
    for s in lasts:
        for w in WORD.findall(s):
            words[w] += 1
    return {
        "n": n,
        "suffixed_frac": round(suffixed / n, 4),
        "suffixed_n": suffixed,
        "leading_upper_frac": round(upper / n, 4),
        "connective_frac": {c: round(conn[c] / n, 4) for c in CONNECTIVES},
        "namespace_depth": {str(k): v for k, v in sorted(depth.items())},
        "underscores_in_last": {str(k): v for k, v in sorted(underscores.items())},
        "mean_underscores": round(sum(s.count("_") for s in lasts) / n, 3),
        "top_words": [[w, c] for w, c in words.most_common(25)],
    }


def cited_names(deps_path: Path) -> list[str]:
    seen: set[str] = set()
    with deps_path.open(encoding="utf-8") as f:
        for line in f:
            for d in json.loads(line).get("decls") or []:
                for name in d.get("deps") or []:
                    seen.add(name)
    return sorted(seen)


def declared_names(tsv: Path, *, prefix: str = "Mathlib.") -> list[str]:
    out: list[str] = []
    with tsv.open(encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 2:
                continue
            name, module = parts[0], parts[1]
            if module.startswith(prefix) and not name.startswith("_private"):
                out.append(name)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--deps", default="", help="deps.jsonl (default: S3's artifact under $data_root)")
    ap.add_argument("--names", default="", help="env_names_v1.tsv")
    ap.add_argument("--json", default="", help="also write the full result here")
    args = ap.parse_args(argv)

    cfg = load_host_config()
    corpus = Path(cfg.corpus_root)
    # The versioned dir name lives in `scmd.lean.corpus` and nowhere else — a second copy is a
    # copy waiting to go stale, which `test_no_versioned_artifact_dir_is_written_twice_in_the_source`
    # enforces. It caught this file.
    deps = Path(args.deps) if args.deps else corpus / ARTIFACT_DIRS["deps"] / "deps.jsonl"
    names = Path(args.names) if args.names else Path(cfg.data_root) / "lean" / "env_names_v1.tsv"

    out: dict[str, object] = {}
    if deps.is_file():
        out["cited"] = rates(cited_names(deps))
    else:
        print(f"missing {deps}", file=sys.stderr)
    if names.is_file():
        out["declared"] = rates(declared_names(names))
    else:
        print(f"missing {names}", file=sys.stderr)

    for pop, r in out.items():
        print(f"\n── {pop}: n={r['n']}")
        print(f"  suffixed (', '', ₂, _aux, _left, _right) : {r['suffixed_frac']:.4f} "
              f"({r['suffixed_n']})")
        print(f"  last component starts uppercase          : {r['leading_upper_frac']:.4f}")
        print(f"  mean underscores in last component       : {r['mean_underscores']}")
        print("  connectives:")
        for c, v in r["connective_frac"].items():
            print(f"    {c:8s} {v:.4f}")
        print("  namespace depth (dots in full name):")
        for k, v in list(r["namespace_depth"].items())[:6]:
            print(f"    {k}: {v}")
    if args.json:
        Path(args.json).write_text(json.dumps(out, indent=1, sort_keys=True) + "\n",
                                   encoding="utf-8")
        print(f"\nwrote {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
