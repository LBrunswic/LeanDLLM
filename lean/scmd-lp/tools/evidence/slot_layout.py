"""#5 SlotLayoutClaim: check every universe row's slot stream against the layout, from the arrays.

`slot` (scmd/data/view/build2.py:584-660) writes, for universe constant `c`: `[HOLE] + own` with hole constants
`[c] + own_holes`, the segment `[1, len, fam, c]`, then per companion `e` (marker `mk`): `mk + [HOLE] + view(e)`
with hole `e` first, and the segment `[start, end, fam, e]`. The Lean claim is `stored c = slotStream c (own c)
(comps c)`. This script reads `own c`/`comps c` off the build's own segment table (`universe/segs`) and checks,
for EVERY row: the stream decodes (one hole constant per `-1`), the first cell is the hole on `c`, the segments
tile the stream with exactly one marker id and one handle hole between consecutive segments, the markers are the
manifest's `%eqn`/`%ctor` ids with every equation before every constructor and at most `ctors_max` constructors,
`ncomp` counts the companions, and — where the companion `e` is itself a universe constant — the companion's
view in `c`'s slot is `e`'s own view (cells equal). Read-only.

    PYTHONNOUSERSITE=1 PYTHONPATH=/home/maxbrain/LeanDLLM-lp2 ~/miniconda3/envs/scmd/bin/python \
        lean/scmd-lp/tools/evidence/slot_layout.py --out /data/scmd/scratch/v6/lp-evidence/slot_layout.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


def ragged(root: Path, name: str):
    return (np.fromfile(root / f"{name}.i32", dtype=np.int32), np.fromfile(root / f"{name}.off", dtype=np.int64))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--view", default="/data/scmd/shards/corpus_v6_ml_view")
    ap.add_argument("--out", default="", help="write the document here too (stdout always)")
    a = ap.parse_args()
    R = Path(a.view)
    man = json.loads((R / "manifest.json").read_text(encoding="utf-8"))
    mk = man["companions"]["marker_ids"]
    eqn, ctor = mk["%eqn"], mk["%ctor"]
    assert len(eqn) == 1 and len(ctor) == 1, mk
    eqn, ctor = eqn[0], ctor[0]
    ctors_max = man["view"]["spec"]["companions"]["ctors_max"]
    U = R / "universe"
    ids = np.fromfile(U / "ids.i64", dtype=np.int64)
    view, vo = ragged(U, "view")
    holes, ho = ragged(U, "view_holes")
    segs, so = ragged(U, "segs")
    ncomp = np.fromfile(U / "ncomp.i32", dtype=np.int32)
    pos = {int(c): j for j, c in enumerate(ids.tolist())}
    n = len(ids)

    def cells(j):
        v = view[vo[j]:vo[j + 1]].tolist()
        h = holes[ho[j]:ho[j + 1]].tolist()
        if sum(1 for x in v if x == -1) != len(h) or any(x < -1 for x in v):
            return None
        it = iter(h)
        return [("h", next(it)) if x == -1 else ("t", x) for x in v]

    def own(j):
        cs = cells(j)
        sg = segs[so[j]:so[j + 1]].tolist()
        return None if cs is None or len(sg) < 4 else cs[sg[0]:sg[1]]

    bad = {"decode": 0, "head": 0, "tiling": 0, "marker": 0, "order": 0, "ctors_max": 0, "ncomp": 0,
           "companion_view": 0}
    n_ok = n_comp = n_comp_in_universe = n_eqn = n_ctor = 0
    first_bad: list[int] = []
    for j in range(n):
        c = int(ids[j])
        cs = cells(j)
        ok = True
        if cs is None:
            bad["decode"] += 1
            ok = False
        else:
            sg = segs[so[j]:so[j + 1]].tolist()
            quads = [sg[k:k + 4] for k in range(0, len(sg), 4)]
            if len(sg) % 4 or not quads or cs[0] != ("h", c) or quads[0][0] != 1 or quads[0][3] != c:
                bad["head"] += 1
                ok = False
            else:
                prev = quads[0][1]
                kinds = []
                for s, e, _fam, e_c in quads[1:]:
                    if s != prev + 2 or e < s:
                        bad["tiling"] += 1
                        ok = False
                        break
                    m = cs[prev]
                    if m not in (("t", eqn), ("t", ctor)) or cs[prev + 1] != ("h", e_c):
                        bad["marker"] += 1
                        ok = False
                        break
                    kinds.append(m[1])
                    jj = pos.get(int(e_c))
                    if jj is not None:
                        n_comp_in_universe += 1
                        if own(jj) != cs[s:e]:
                            bad["companion_view"] += 1
                            ok = False
                    prev = e
                if ok and prev != len(cs):
                    bad["tiling"] += 1
                    ok = False
                if ok:
                    if kinds != sorted(kinds, key=lambda x: 0 if x == eqn else 1):
                        bad["order"] += 1
                        ok = False
                    if sum(1 for x in kinds if x == ctor) > ctors_max:
                        bad["ctors_max"] += 1
                        ok = False
                    if len(kinds) != int(ncomp[j]):
                        bad["ncomp"] += 1
                        ok = False
                    n_comp += len(kinds)
                    n_eqn += sum(1 for x in kinds if x == eqn)
                    n_ctor += sum(1 for x in kinds if x == ctor)
        if ok:
            n_ok += 1
        elif len(first_bad) < 20:
            first_bad.append(j)
    out = {"format": "scmd-lp-evidence/slot-layout/1", "view": a.view, "n_universe": n, "n_layout_ok": n_ok,
           "bad": bad, "first_bad_rows": first_bad, "n_companions": n_comp, "n_eqn": n_eqn, "n_ctor": n_ctor,
           "n_companions_in_universe": n_comp_in_universe, "eqn_marker": eqn, "ctor_marker": ctor,
           "ctors_max": ctors_max}
    if a.out:
        Path(a.out).write_text(json.dumps(out, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, sort_keys=True))


if __name__ == "__main__":
    main()
