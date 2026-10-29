"""Build corpus_v5c's deps from Lean's own references (`scmd.data.ilean_deps`, ruling 1 + 5).

    python tools/corpus/deps_from_ilean.py --occurrences DIR/occurrences.jsonl \
        --ambient config/sources/v5c-ambient.json --out D --typed-index IDX [--bank B ...] \
        [--names T ...]

Writes `D` (one line per module, `load_deps`-compatible, every record stamped), `D.meta.json` (the
stamp, the exclusion counts, the deps size distribution) and `D.unrendered.json` — every dep that has
no rendering yet (no `pp_type` record in `--typed-index`, not in any `--bank`), mapped to its module
through the `--names` env tables. That second file is the input of the rendering pass (C2): a dep
that stays unrendered and is not in the declared ambient list makes the build REFUSE its row.

No Lean, no records: the occurrences artifact carries each reference's constant and the first-piece /
label flags `ilean_occurrences.py` computed from the source text.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.data import ilean_deps as ild      # noqa: E402


def _code_rev() -> str:
    here = Path(__file__).resolve().parent
    rev = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=here)
    dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"],
                           capture_output=True, text=True, cwd=here).stdout.strip()
    return rev.stdout.strip() + ("+dirty" if dirty else "")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--occurrences", type=Path, required=True)
    ap.add_argument("--ambient", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--typed-index", type=Path, help="deps_reresolve.py's index.json (typed names)")
    ap.add_argument("--bank", type=Path, action="append", default=[], help="hypo bank(s), repeatable")
    ap.add_argument("--names", type=Path, action="append", default=[], help="env-names TSVs")
    a = ap.parse_args()
    t0 = time.time()
    ambient, a_sha = ild.load_ambient(a.ambient)
    occ_sha = hashlib.sha256(a.occurrences.read_bytes()).hexdigest()
    stamp = ild.Stamp(occurrences_sha=occ_sha, ambient_sha=a_sha, code_rev=_code_rev()).as_dict()

    dropped: Counter = Counter()
    sizes: list[int] = []
    cited: Counter = Counter()
    n = 0
    with a.occurrences.open(encoding="utf-8") as fi, a.out.open("w", encoding="utf-8") as fo:
        cur_mod, decls = None, []

        def flush():
            if cur_mod is not None:
                fo.write(json.dumps({"module": cur_mod, "deps_stamp": stamp, "decls": decls},
                                    ensure_ascii=False) + "\n")

        for line in fi:
            row = json.loads(line)
            if row["mod"] != cur_mod:
                flush()
                cur_mod, decls = row["mod"], []
            deps, d = ild.decl_deps(row, ambient)
            dropped.update(d)
            sizes.append(len(deps))
            cited.update(deps)
            n += 1
            decls.append({"full_name": row["n"], "module": row["mod"], "deps": deps,
                          "n_deps": len(deps), "source": ild.DEPS_RULE})
        flush()

    typed: set[str] = set()
    if a.typed_index:
        typed = set(json.loads(a.typed_index.read_text())["typed"])
    if a.bank:
        from scmd.lean.hypo import load_bank
        for b in a.bank:
            typed |= set(load_bank(b))
    mod_of: dict[str, str] = {}
    private: set[str] = set()
    for t in a.names:
        with t.open(encoding="utf-8") as fh:
            for ln in fh:
                p = ln.rstrip("\n").split("\t")
                if len(p) == 3:
                    if "p" in p[2]:
                        private.add(p[0])
                        mod_of.setdefault(p[0], p[1])
                    else:
                        mod_of[p[0]] = p[1]
    unrendered = {c: mod_of.get(c, "") for c in cited if c not in typed}
    keyed = {(f"_private.{m}.0.{c}" if c in private and m else c): m for c, m in unrendered.items()}
    Path(str(a.out) + ".unrendered.json").write_text(json.dumps(keyed, indent=0, sort_keys=True))
    sizes.sort()
    q = lambda f: sizes[min(len(sizes) - 1, int(f * len(sizes)))] if sizes else 0
    meta = {"stamp": stamp, "occurrences": str(a.occurrences), "ambient": str(a.ambient),
            "n_decls": n, "dropped": dict(dropped), "distinct_cited": len(cited),
            "unrendered": len(unrendered),
            "unrendered_by_prefix": dict(Counter((m.split(".")[0] if m else "?")
                                                 for m in unrendered.values()).most_common()),
            "deps_p50_p90_p99_max": [q(.5), q(.9), q(.99), sizes[-1] if sizes else 0],
            "sha256": hashlib.sha256(a.out.read_bytes()).hexdigest(),
            "elapsed_s": round(time.time() - t0, 1)}
    Path(str(a.out) + ".meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
