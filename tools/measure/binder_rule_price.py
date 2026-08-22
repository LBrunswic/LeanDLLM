#!/usr/bin/env python3
"""What `scmd.tok.align`'s binder demotion costs in pointer supervision, priced per rule.

    python tools/measure/binder_rule_price.py --shard corpus_v2 \
        --records /data/scmd/corpus/extract_v2/records.jsonl \
        --deps    /data/scmd/corpus/deps_v3/deps.jsonl
    python tools/measure/binder_rule_price.py --shard corpus_v3          # sha-resolved

WHY THIS EXISTS. `doc/corpus-review-2026-08-19.md` §5 measured that one branch — `align.py`'s
`if a.text in binders:` — costs 6,382 gold slots on corpus_v3, 75.6% of the v2->v3 unpointed
regression, and proposed three repairs without a way to choose between them. This prices all four
settings of the `(binder_rule, binder_stop_at_colon)` pair over the real corpus so the choice is a
measurement rather than a preference, and it does it WITHOUT rebuilding a shard: the quantity that
separates the rules is whether a gold dep gets any occurrence at all, which is decided inside
`dep_occurrences` and nowhere later.

WHAT IT IS NOT. It is a `tools/measure/` instrument, so it cannot satisfy a `required_measurement`
(WR-45) and nothing here moves a threshold. The authoritative unpointed figure is the SHARD's, read
by `tools/measure/example_quality.py` off the emitted arrays; this pass counts occurrences one step
upstream, so its absolute number is close to but not identical with that one, and only the DELTAS
between rules are what it is for. It reports the calibration gap rather than hiding it.

THE POPULATION IS THE SHARD'S EMITTED ROWS, taken from `example_quality.py --rows`' `decl` vector
when `--rows` is given, and otherwise every block with at least one dep. Restricting it matters:
the unrestricted population includes blocks the build drops for `K_MAX`, `Ly`, codec and premise
renderability, and a rule change scored over rows that never ship is a number about nothing.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.tok.align import BINDER_RULE, BINDER_STOP_AT_COLON, dep_occurrences  # noqa: E402
from scmd.tok.corpus import load_uncertain  # noqa: E402

#: The four settings, live one first so the baseline is row 0 whatever the constants say.
SETTINGS: tuple[tuple[str, bool], ...] = (
    (BINDER_RULE, BINDER_STOP_AT_COLON),
    ("dotted", False),
    ("all", True),
    ("dotted", True),
    ("abbreviated", True),
)


def _dedup(settings: tuple[tuple[str, bool], ...]) -> list[tuple[str, bool]]:
    seen: set[tuple[str, bool]] = set()
    out: list[tuple[str, bool]] = []
    for s in settings:
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out


def _deps_by_name(path: Path) -> dict[str, tuple[str, ...]]:
    out: dict[str, tuple[str, ...]] = {}
    with path.open() as fh:
        for line in fh:
            for d in (json.loads(line).get("decls") or ()):
                name = d.get("full_name") or d.get("name")
                if name:
                    out[name] = tuple(d.get("deps") or ())
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shard", default="corpus_v2")
    ap.add_argument("--records", required=True, type=Path)
    ap.add_argument("--deps", required=True, type=Path)
    ap.add_argument("--rows", type=Path, default=None,
                    help="example_quality.py --rows npz; restricts to the shard's emitted decls")
    ap.add_argument("--limit", type=int, default=0, help="stop after N scored blocks (0 = all)")
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()

    keep: set[str] | None = None
    if args.rows:
        import numpy as np
        keep = {str(x) for x in np.load(args.rows, allow_pickle=True)["decl"]}

    deps_by_name = _deps_by_name(args.deps)
    uncertain = load_uncertain(str(args.deps))
    settings = _dedup(SETTINGS)

    t0 = time.time()
    n_blocks = n_scored = n_gold = 0
    # unpointed[i] — gold deps with zero occurrence under settings[i]
    unpointed = [0] * len(settings)
    rows_hit = [0] * len(settings)
    # the two classes the review named, counted only for the rows the baseline demotes
    recovered_dotted = [0] * len(settings)
    recovered_fullname = [0] * len(settings)

    with args.records.open() as fh:
        for line in fh:
            rec = json.loads(line)
            for decl in (rec.get("decls") or ()):
                n_blocks += 1
                name = decl.get("full_name")
                proof = decl.get("proof_source")
                if not name or not proof:
                    continue
                if keep is not None and name not in keep:
                    continue
                gold = deps_by_name.get(name) or ()
                if not gold:
                    continue
                n_scored += 1
                n_gold += len(gold)
                spans = decl.get("spans") or ()
                used = {c for sp in spans
                        for c in (sp.get("used_constants") or ())} if spans else None
                stmt = decl.get("stmt_source") or ""
                unsure = uncertain.get(name)
                base_missing: set[str] | None = None
                for i, (rule, colon) in enumerate(settings):
                    al = dep_occurrences(proof, gold, used_constants=used, stmt_source=stmt,
                                         uncertain=unsure, binder_rule=rule,
                                         binder_stop_at_colon=colon)
                    pointed = {o.dep for o in al.occurrences}
                    missing = {d for d in gold if d not in pointed}
                    unpointed[i] += len(missing)
                    rows_hit[i] += 1 if missing else 0
                    if i == 0:
                        base_missing = missing
                        continue
                    # what this setting recovered relative to the live one, split by how the
                    # occurrence was WRITTEN — a dotted spelling cannot be a Lean local binder
                    for d in (base_missing or set()) - missing:
                        for o in al.occurrences:
                            if o.dep != d:
                                continue
                            if "." in o.written:
                                recovered_dotted[i] += 1
                            if o.written == d:
                                recovered_fullname[i] += 1
                            break
                if args.limit and n_scored >= args.limit:
                    break
            if args.limit and n_scored >= args.limit:
                break

    out: dict[str, Any] = {
        "shard": args.shard,
        "records": str(args.records),
        "deps": str(args.deps),
        "population": ("shard emitted decls" if keep is not None else "every block with >= 1 dep"),
        "n_blocks_seen": n_blocks,
        "n_blocks_scored": n_scored,
        "n_gold_deps": n_gold,
        "live_setting": {"binder_rule": BINDER_RULE, "binder_stop_at_colon": BINDER_STOP_AT_COLON},
        "wall_s": round(time.time() - t0, 1),
        "settings": [],
    }
    base = unpointed[0]
    for i, (rule, colon) in enumerate(settings):
        out["settings"].append({
            "binder_rule": rule,
            "binder_stop_at_colon": colon,
            "unpointed_gold_deps": unpointed[i],
            "unpointed_frac": round(unpointed[i] / n_gold, 6) if n_gold else 0.0,
            "rows_with_an_unpointed_dep": rows_hit[i],
            "recovered_vs_live": base - unpointed[i],
            "recovered_written_dotted": recovered_dotted[i],
            "recovered_written_as_full_name": recovered_fullname[i],
        })
    text = json.dumps(out, indent=1)
    print(text)
    if args.out:
        args.out.write_text(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
