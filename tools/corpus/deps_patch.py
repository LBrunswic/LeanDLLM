"""Apply a `deps_reresolve.py` delta to a `deps.jsonl`, by class, under the builder's own rules.

    python tools/corpus/deps_patch.py --deps D --delta-dir DIR --hypo-bank B \
        --classes Theorems,Definitions,private --k-max 208 --out D2

Writes `D2` (the patched deps file), `D2.patch.json` (the ledger) and nothing else. A class not
named in `--classes` is never written — on 2026-09-25 the maintainer chose `Theorems`,
`Definitions` and same-module `private`, and left the `Mathlib` class measured but unpatched
because about half of it is lexer noise.

Every addition passes `scmd.data.premise_audit.plan_patch` first, which applies the rules that would
otherwise drop the WHOLE ROW at build time (unrenderable, position-impossible, over `k_max`) and the
one that would take pointers away from a dep already there (suffix collision). A refused addition is
counted in the ledger by reason and never written. Rows with NO deps record are not given deps: the
policy for them is to drop them at build time (`build --require-deps-record`).

A patched declaration carries `"patched": {"by": "deps_patch_v1", "added": [...]}`, so the provenance
is inside the bytes `deps_sha` hashes, and every other field of the record — `ambiguous`,
`unconfirmed`, the counters — is preserved, because `deps_carry_uncertainty` samples them.
Idempotent: re-applying the same delta to its own output adds nothing.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.data import premise_audit as pa        # noqa: E402

PATCH_VERSION = "deps_patch_v1"


def decide_all(delta_rows, classes, *, typed, bank, positions, k_max):
    """`(module, full_name) -> PatchDecision` plus the ledger. Pure over its inputs (tested)."""
    decisions = {}
    led: dict[str, Counter] = defaultdict(Counter)
    rows_touched = Counter()
    for r in delta_rows:
        if not r.get("has_rec") or not r.get("added"):
            continue
        adds = [n for cls in classes for n in r["added"].get(cls, ())]
        if not adds:
            continue
        cls_of = {n: cls for cls in classes for n in r["added"].get(cls, ())}
        d = pa.plan_patch(target=r["n"], module=r["mod"], char_start=r.get("char_start"),
                          proof=r.get("proof", ""), stmt=r.get("stmt", ""),
                          recorded=r.get("rec_deps", []), additions=adds,
                          uncertain=r.get("uncertain", []), typed=typed, bank=bank,
                          positions=positions, k_max=k_max)
        decisions[(r["mod"], r["n"])] = d
        for n in adds:
            led[cls_of[n]]["proposed"] += 1
        for n in d.accepted:
            led[cls_of[n]]["accepted"] += 1
        for n in d.unpointed:
            led[cls_of[n]]["accepted_unpointed"] += 1
        for n, why in d.refused.items():
            led[cls_of[n]][f"refused:{why}"] += 1
        rows_touched[r["lib"]] += bool(d.accepted)
        rows_touched["ALL"] += bool(d.accepted)
    return decisions, {"by_class": {k: dict(v) for k, v in led.items()},
                       "rows_patched": dict(rows_touched)}


def rewrite(deps_in: Path, deps_out: Path, decisions) -> int:
    """Stream `deps_in` to `deps_out`, extending the decided declarations. Returns decls patched."""
    n = 0
    with deps_in.open(encoding="utf-8") as fi, deps_out.open("w", encoding="utf-8") as fo:
        for line in fi:
            rec = json.loads(line)
            mod = rec.get("module", "")
            changed = False
            for d in rec.get("decls") or ():
                dec = decisions.get((d.get("module") or mod, d["full_name"]))
                if dec is None or not dec.accepted:
                    continue
                have = list(d.get("deps") or ())
                add = [x for x in dec.accepted if x not in have]
                if not add:
                    continue
                d["deps"] = have + add
                d["n_deps"] = len(d["deps"])
                prev = (d.get("patched") or {}).get("added", [])
                d["patched"] = {"by": PATCH_VERSION, "added": prev + add}
                changed = True
                n += 1
            fo.write(json.dumps(rec, ensure_ascii=False) + "\n" if changed else line)
    return n


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--deps", type=Path, required=True)
    ap.add_argument("--delta-dir", type=Path, required=True, help="deps_reresolve.py's --out")
    ap.add_argument("--hypo-bank", type=Path, help="the bank the build will join (renderability)")
    ap.add_argument("--classes", default="Theorems,Definitions,private")
    ap.add_argument("--k-max", type=int, required=True, help="the geometry the build will use")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    t0 = time.time()
    classes = [c for c in a.classes.split(",") if c]
    idx = json.loads((a.delta_dir / "index.json").read_text())
    positions = {k: (v[0], int(v[1])) for k, v in idx["pos"].items()}
    typed = frozenset(idx["typed"])
    bank: frozenset[str] = frozenset()
    if a.hypo_bank:
        from scmd.lean.hypo import load_bank
        bank = frozenset(load_bank(a.hypo_bank))

    def rows():
        with (a.delta_dir / "delta.jsonl").open(encoding="utf-8") as fh:
            for line in fh:
                yield json.loads(line)

    decisions, ledger = decide_all(rows(), classes, typed=typed, bank=bank,
                                   positions=positions, k_max=a.k_max)
    n = rewrite(a.deps, a.out, decisions)
    import hashlib
    meta = {"by": PATCH_VERSION, "deps_in": str(a.deps),
            "deps_in_sha256": hashlib.sha256(a.deps.read_bytes()).hexdigest(),
            "deps_out_sha256": hashlib.sha256(a.out.read_bytes()).hexdigest(),
            "delta_summary": json.loads((a.delta_dir / "SUMMARY.json").read_text()).get("prefixes"),
            "classes": classes, "k_max": a.k_max, "hypo_bank": str(a.hypo_bank or ""),
            "decls_patched": n, **ledger, "elapsed_s": round(time.time() - t0, 1)}
    Path(str(a.out) + ".patch.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
