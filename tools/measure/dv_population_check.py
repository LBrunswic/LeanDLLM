"""Is every population key A6 is read on a row of A6's view, evaluated in its own slice? (WP-P4)

A6 is scored on the SAME populations as every other v6 arm (`tests/fixtures/eval_populations_v6.json`,
re-derived from A0's v6b view), and its draw path resolves each key with `scmd.eval.v5e_draw.rows_for`'s
rule: a view row's key is its constant's name, or `name@module` when the name is not unique IN THAT
VIEW. A6's encode view is a different tokenizer's (cst2k_v6dv), so it refuses different rows for
length than A0's did, and a key it lacks would be refused at draw time — after the 3-day trunk, not
before it. This check runs after `splits-encode` (`dv_pipeline.sh`): every key of every slice must
resolve under that rule, and its row must be `test` in the population's OWN slice (A6's split reuses
A0's database-level assignment, so anything else means the two views disagree). A NAMED REFUSAL and a
JSON of the missing keys otherwise; the JSON is written either way.

    python tools/measure/dv_population_check.py --view <A6 encode view> \\
        --fixture tests/fixtures/eval_populations_v6.json --out <dir>/population_check.json

No Lean, no torch: the view's `consts.jsonl`, `examples/const.i64` and `splits.json`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

#: the side a population key must have in its own slice (`scmd.data.view.splits2.TEST`)
TEST = "test"


def view_index(view: Path) -> tuple[dict[str, int], dict[str, int], dict[str, Any]]:
    """`(key -> const id under rows_for's rule, name@module -> const id, manifest)`."""
    import numpy as np

    man = json.loads((view / "manifest.json").read_text(encoding="utf-8"))
    consts: dict[int, dict] = {}
    with open(view / "consts.jsonl", encoding="utf-8") as fh:
        for line in fh:
            o = json.loads(line)
            consts[int(o["c"])] = o
    const = np.fromfile(view / "examples" / "const.i64", dtype=np.int64).tolist()
    names = [str(consts[int(c)]["name"]) for c in const]
    dup = Counter(names)
    index: dict[str, int] = {}
    qualified: dict[str, int] = {}
    for c, nm in zip(const, names):
        q = f"{nm}@{consts[int(c)]['module']}"
        index[nm if dup[nm] == 1 else q] = int(c)
        qualified[q] = int(c)
    return index, qualified, man


def known_refusals(path: str | Path | None, view_id: str, fixture_sha256: str) -> tuple[dict[str, list[str]], dict | None]:
    """`--known-refusals`: the maintainer's ruling of 2026-11-09 (A) — keys this VIEW cannot hold, scored as A6
    failures (`scmd.eval.known_refusals`, which the draw and the scorer read). The record must be
    `scmd-known-refusals/1`, name THIS view_id and THIS fixture's sha256; it excuses exactly its keys."""
    if not path:
        return {}, None
    p = Path(path)
    raw = p.read_bytes()
    rec = json.loads(raw)
    if rec.get("format") != "scmd-known-refusals/1":
        raise SystemExit(f"--known-refusals {p}: format {rec.get('format')!r} is not scmd-known-refusals/1")
    if rec.get("view_id") != view_id:
        raise SystemExit(f"--known-refusals {p} is view {str(rec.get('view_id'))[:16]}'s, not {view_id[:16]}'s")
    if rec.get("population_fixture_sha256") != fixture_sha256:
        raise SystemExit(f"--known-refusals {p} was measured on fixture "
                         f"{str(rec.get('population_fixture_sha256'))[:16]}, not {fixture_sha256[:16]}")
    keys = {sl: [str(e["key"]) for e in v] for sl, v in rec["slices"].items()}
    return keys, {"record": str(p), "record_sha256": hashlib.sha256(raw).hexdigest(),
                  "ruling": (rec.get("ruling") or {}).get("answer")}


def check(view: str | Path, fixture: str | Path, *, slices: list[str] | None = None,
          known: str | Path | None = None) -> dict[str, Any]:
    view, fixture = Path(view), Path(fixture)
    raw = fixture.read_bytes()
    fx = json.loads(raw)
    side = json.loads((view / "splits.json").read_text(encoding="utf-8"))["assignment_by_id"]
    index, qualified, man = view_index(view)
    kr, kr_prov = known_refusals(known, str((man.get("view") or {}).get("view_id")),
                                 hashlib.sha256(raw).hexdigest())
    pops = fx["populations"]
    want = slices or sorted(pops)
    unknown = sorted(set(want) - set(pops))
    if unknown:
        raise SystemExit(f"dv_population_check: the fixture has no population {unknown}")
    out: dict[str, Any] = {}
    ok = True
    for sl in want:
        e = pops[sl]
        names = [str(n) for n in e["names"]]
        cids = list(e.get("const_ids") or [None] * len(names))
        missing, other_spelling, not_eval, moved = [], [], [], 0
        excused = set(kr.get(sl, []))
        stale = sorted(k for k in excused if k in index)
        known_ok = []
        for nm, cid in zip(names, cids):
            c = index.get(nm)
            if c is None and nm in excused:
                known_ok.append(nm)                     # scored as an A6 failure (the record), never missing
                continue
            if c is None:
                missing.append(nm)
                # a hint, never a match: the draw path resolves by the view's own spelling only
                base = nm.split("@", 1)[0]
                alt = ([q for q in qualified if q.split("@", 1)[0] == nm] if "@" not in nm
                       else ([base] if base in index else []))
                if alt:
                    other_spelling.append([nm, alt])
                continue
            s = (side.get(str(c)) or {}).get(sl)
            if s != TEST:
                not_eval.append([nm, s])
            if cid is not None and int(cid) != int(c):
                moved += 1
        bad = bool(missing or not_eval or stale or (excused - set(names)))
        ok = ok and not bad
        out[sl] = {"n": len(names), "names_sha256": e.get("names_sha256"), "missing": missing,
                   "missing_resolvable_as": other_spelling, "not_evaluated": not_eval,
                   "const_id_moved": moved, "known_refusals": known_ok,
                   "known_refusals_stale": stale, "known_refusals_not_in_population": sorted(excused - set(names)),
                   "ok": not bad}
    v = man.get("view") or {}
    return {"rule": "every population key resolves under scmd.eval.v5e_draw.rows_for's rule (name, or "
                    "name@module when not unique in the view) and is `test` in its own slice",
            "view": str(view), "view_id": v.get("view_id"), "view_name": v.get("name"),
            "database_id": v.get("database_id"), "fixture": str(fixture),
            "fixture_sha256": hashlib.sha256(raw).hexdigest(), "known_refusals": kr_prov, "slices": out, "ok": ok}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--view", required=True)
    ap.add_argument("--fixture", required=True)
    ap.add_argument("--slices", default="", help="comma-separated; default every population")
    ap.add_argument("--out", required=True, help="the JSON record (written whatever the verdict)")
    ap.add_argument("--known-refusals", default="",
                    help="the ruling of 2026-11-09 (A): a scmd-known-refusals/1 record naming THIS view and fixture; "
                         "its keys are excused (scored as A6 failures) and must be ABSENT from the view")
    a = ap.parse_args(argv)
    doc = check(a.view, a.fixture, slices=[s for s in a.slices.split(",") if s] or None,
                known=a.known_refusals or None)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    if not doc["ok"]:
        bad = {sl: (len(r["missing"]), len(r["not_evaluated"])) for sl, r in doc["slices"].items()
               if not r["ok"]}
        stale = {sl: r["known_refusals_stale"] + r["known_refusals_not_in_population"]
                 for sl, r in doc["slices"].items() if r["known_refusals_stale"] or r["known_refusals_not_in_population"]}
        if stale:
            print(f"REFUSED — the known-refusal record lists keys that are rows of the view or not in the "
                  f"population: {stale}", file=sys.stderr)
        print(f"REFUSED — A6's view {str(doc['view_id'])[:16]} does not hold every population key it is "
              f"read on, evaluated in its own slice: (missing, not evaluated) by slice {bad}; the keys "
              f"are in {out}", file=sys.stderr)
        return 1
    kn = {sl: len(r["known_refusals"]) for sl, r in doc["slices"].items() if r["known_refusals"]}
    print(f"every population key is a row of {str(doc['view_id'])[:16]}, test-side in its slice "
          f"({ {sl: r['n'] for sl, r in doc['slices'].items()} })"
          + (f", but the known refusals {kn} the ruling of 2026-11-09 (A) scores as A6 failures" if kn else "")
          + f" -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
