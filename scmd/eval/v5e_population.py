"""`[S43f]`'s headline population: 1,000 rows of the v5e view's TEST split, drawn by seed, by family.

THE POPULATION IS THE SIGNED BLOCK'S. `[S43f]` (signed 2026-10-04) names it: "the headline population
is 1,000 seeded rows of v5e's test split; heldout600 ∩ test is reported for continuity". The plan's
U2.5 fixes the rest: seed 20261004, stratified by target family (print or term) in the split's own
proportions. The draw is committed (`tests/fixtures/eval_populations_v5e.json`) and its sha is
`[S43f.thresholds].test1000_population_sha`, filled before launch; a draw recomputed later from code
is a draw that moves when the code does (the S15 gold-oracle lesson, `test_eval_populations.py`).

WHAT "THE TEST SPLIT" IS. A v5e pilot trains on the rows that are train-side in EVERY split it names
(`data.split = "file,novel_premises"`, `scmd.train.v5e.train_universe`). Its held-out rows are the
complement: test-side in at least one split (`scmd.train.v5e.heldout_rows`). That complement is the
pool, so no target is a row any arm trained on. Keys are the view's constant names
(`consts.jsonl`); a name two view rows share is keyed `<name>@<module>` instead, so a key is never
ambiguous (none did on build 5).

THE RULE, EXACTLY. Families in the order (print, term). Quotas by the largest-remainder rule over
the pool's family counts (ties to the earlier family), summing to `n`. One `random.Random(seed)`;
for each family in order, `sample(sorted(pool keys of that family), quota)`. The population is the
sorted union; its sha is sha256 of the sorted keys joined by newlines.
"""
from __future__ import annotations

import hashlib
import json
import random
from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

FAMILIES: tuple[str, ...] = ("print", "term")      # `examples/family.u8`: 0 print, 1 term
POPULATION_SEED = 20261004
POPULATION_N = 1000
FORMAT = "scmd-v5e-population/1"
FIXTURE = "tests/fixtures/eval_populations_v5e.json"
RULE = ("pool = view rows test-side in >= 1 of the view's splits (by const id, assignment_by_id); "
        "keys = consts.jsonl name (name@module where two rows share a name); quotas by largest "
        "remainder over families (print, term); random.Random(seed).sample(sorted(keys of family), "
        "quota) family by family in that order; population = sorted union; sha = sha256('\\n'.join)")


class PopulationError(ValueError):
    pass


def names_sha(names: Iterable[str]) -> str:
    return hashlib.sha256("\n".join(sorted(names)).encode("utf-8")).hexdigest()


def quotas(counts: Mapping[str, int], n: int, order: Sequence[str] = FAMILIES) -> dict[str, int]:
    """Largest-remainder apportionment of `n` over `counts` (in `order`; ties to the earlier)."""
    total = sum(int(counts.get(f, 0)) for f in order)
    if n > total:
        raise PopulationError(f"cannot draw {n} rows from a pool of {total}")
    if total == 0:
        return {f: 0 for f in order}
    exact = {f: n * int(counts.get(f, 0)) / total for f in order}
    q = {f: int(exact[f]) for f in order}
    rest = n - sum(q.values())
    by_rem = sorted(order, key=lambda f: (-(exact[f] - q[f]), order.index(f)))
    for f in by_rem[:rest]:
        q[f] += 1
    return q


def stratified_draw(pool: Mapping[str, Sequence[str]], n: int = POPULATION_N,
                    seed: int = POPULATION_SEED) -> dict[str, list[str]]:
    """`family -> drawn keys` (each sorted). `pool` maps each family to its keys."""
    q = quotas({f: len(pool.get(f, ())) for f in FAMILIES}, n)
    rng = random.Random(int(seed))
    out = {}
    for f in FAMILIES:
        keys = sorted(pool.get(f, ()))
        if len(set(keys)) != len(keys):
            raise PopulationError(f"family {f}: duplicate keys in the pool")
        out[f] = sorted(rng.sample(keys, q[f]))
    return out


def view_rows(view_dir: str | Path) -> list[dict[str, Any]]:
    """Every view row: `{row, c, key, name, module, family, side}` with `side[split]` from the view's
    `splits.json`. Reads the view's arrays, never the database."""
    from scmd.data.view.shard2 import Shard2

    shard = Shard2(view_dir)
    doc = json.loads((Path(view_dir) / "splits.json").read_text(encoding="utf-8"))
    side = doc["assignment_by_id"]
    consts = shard.consts
    rows = []
    for i, c in enumerate(shard.const.tolist()):
        k = consts[int(c)]
        rows.append({"row": i, "c": int(c), "name": str(k["name"]), "module": str(k["module"]),
                     "family": FAMILIES[int(shard.family[i])], "side": dict(side[str(int(c))])})
    dup = Counter(r["name"] for r in rows)
    for r in rows:
        r["key"] = r["name"] if dup[r["name"]] == 1 else f"{r['name']}@{r['module']}"
    if len({r["key"] for r in rows}) != len(rows):
        raise PopulationError(f"{view_dir}: two rows share a name AND a module; no key is unambiguous")
    return rows


def held_out(r: Mapping[str, Any]) -> bool:
    return any(s == "test" for s in r["side"].values())


def draw_population(view_dir: str | Path, *, n: int = POPULATION_N, seed: int = POPULATION_SEED,
                    heldout600: Sequence[str] = ()) -> dict[str, Any]:
    """The fixture's `test1000` entry and the `heldout600 ∩ test` continuity block, from a built view."""
    view_dir = Path(view_dir)
    man = json.loads((view_dir / "manifest.json").read_text(encoding="utf-8"))
    rows = view_rows(view_dir)
    pool: dict[str, list[str]] = {f: [] for f in FAMILIES}
    for r in rows:
        if held_out(r):
            pool[r["family"]].append(r["key"])
    drawn = stratified_draw(pool, n, seed)
    names = sorted(k for f in FAMILIES for k in drawn[f])
    by_key = {r["key"]: r for r in rows}
    splits_sha = hashlib.sha256((view_dir / "splits.json").read_bytes()).hexdigest()
    entry = {
        "n": len(names), "seed": int(seed), "rule": RULE,
        "names": names, "names_sha256": names_sha(names),
        "const_ids": [by_key[k]["c"] for k in names],
        "by_family": {f: {"pool": len(pool[f]), "drawn": len(drawn[f])} for f in FAMILIES},
        "n_pool": sum(len(v) for v in pool.values()), "n_view_rows": len(rows),
        "view_id": man["view"]["view_id"], "database_id": man["view"]["database_id"],
        "view_stage": man.get("stage"), "tokenizer_id": (man.get("tokenizer") or {}).get("tokenizer_id"),
        "splits": sorted({s for r in rows for s in r["side"]}), "splits_sha256": splits_sha,
        "view_dir_name": view_dir.name,
    }
    cont = continuity(rows, heldout600, names) if heldout600 else None
    return {"test1000": entry, "heldout600_continuity": cont}


def continuity(rows: Sequence[Mapping[str, Any]], heldout600: Sequence[str],
               population: Sequence[str]) -> dict[str, Any]:
    """`heldout600 ∩ test`: where each of the frozen 600 lands in this view."""
    by_name: dict[str, list[Mapping[str, Any]]] = {}
    for r in rows:
        by_name.setdefault(r["name"], []).append(r)
    pop = set(population)
    in_view = [n for n in heldout600 if n in by_name]
    test = [n for n in in_view if any(held_out(r) for r in by_name[n])]
    train = [n for n in in_view if not any(held_out(r) for r in by_name[n])]
    return {"n_heldout600": len(heldout600), "in_view": len(in_view), "test_side": len(test),
            "train_side": len(train), "not_in_view": len(heldout600) - len(in_view),
            "in_test1000": sum(1 for n in test if any(r["key"] in pop for r in by_name[n])),
            "test_side_names_sha256": names_sha(test), "train_side_names": sorted(train)}


def fixture_doc(entry: Mapping[str, Any], cont: Mapping[str, Any] | None, *,
                final: bool) -> dict[str, Any]:
    return {
        "_doc": ("[S43f]'s headline population, committed so membership is re-derivable from the "
                 "REPO. `final` is false until the orchestrator commits the draw on the view the "
                 "arms train on (the encode-stage build); a non-final draw names a development "
                 "view and is NOT the population any [S43f] row may be read on. "
                 "`tests/unit/test_eval_v5e_population.py` re-derives it."),
        "format": FORMAT, "final": bool(final),
        "populations": {"test1000": dict(entry)},
        "heldout600_continuity": dict(cont) if cont else None,
    }


def load_fixture(path: str | Path) -> dict[str, Any]:
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    if doc.get("format") != FORMAT:
        raise PopulationError(f"{path}: format {doc.get('format')!r}, expected {FORMAT}")
    e = doc["populations"]["test1000"]
    if names_sha(e["names"]) != e["names_sha256"]:
        raise PopulationError(f"{path}: the names do not hash to the committed sha")
    return doc


__all__ = ["FAMILIES", "FIXTURE", "FORMAT", "POPULATION_N", "POPULATION_SEED", "PopulationError",
           "RULE", "continuity", "draw_population", "fixture_doc", "held_out", "load_fixture",
           "names_sha", "quotas", "stratified_draw", "view_rows"]
