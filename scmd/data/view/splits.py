"""The v5d view's splits, as ruled by the maintainer on 2026-10-01 (A4), keyed by database const_id.

- Two splits, `file` and `novel_premises`. `temporal` is dropped for v5d: FLT is a single commit and
  mathlib is pinned, so no time order spans the corpus.
- `file` holds out whole FAMILIES. An FLT family is a proof module `P2M.Sol.S_X` with its shim
  `Theorems.Thm_X`, which states the same theorem, so splitting the pair would leak a held-out
  statement. Any other module (mathlib, `Definitions.*`) is its own family. 5% of the families are
  held out, drawn by a seeded hash, never by name.
- `novel_premises` holds out 5% of the rows. The draw is pre-registered in `[S43d]`: a seeded draw on
  a RARITY signal with a seeded-hash tie-break, never the name. Premises (gold constants of role
  `premise`) are taken in order of increasing citation count, ties broken by the seeded hash. Every
  row citing a taken premise goes test-side, until the test rows reach the fraction. A held-out
  premise is then never gold in a training row. v5c and corpus_v2 took an A–E alphabetical slice,
  and `novel_premises_lexicographic_p` is the rank test that this draw is not one.
- Two closures, applied last and to both splits:
  - α-classes never straddle a split. Rows sharing a statement key (the statement text plus the
    constant each span names) go test-side together;
  - the frozen evaluation populations (`tests/fixtures/eval_populations.json`, every population but
    the train-side control `train400`) are forced test-side. They are joined by MODULE-QUALIFIED key:
    a frozen name matches only a row of a `Mathlib.*` module. A row whose statement key equals a
    frozen row's (an α-equal rename) goes with it.

The assignment is `{const_id: {"file": side, "novel_premises": side}}`, written as `splits.json` beside
the shard. Name-keyed code reads `decls.txt`, whose names are not unique across FLT, so view
consumers read `ShardReader.const_ids()` instead.
"""
from __future__ import annotations

import collections
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

SPLITS = ("file", "novel_premises")
FORMAT = "scmd-view-splits/1"


def family_of(module: str) -> str:
    for pre in ("P2M.Sol.S_", "Theorems.Thm_"):
        if module.startswith(pre):
            return "flt:" + module[len(pre):]
    return "mod:" + module


def _h(seed: int, key: str) -> int:
    return int.from_bytes(hashlib.blake2b(f"{seed}\0{key}".encode(), digest_size=8).digest(), "big")


def rank_test_p(held: Sequence[str], rest: Sequence[str]) -> float | None:
    """Two-sided Mann-Whitney test, normal approximation: are the held-out names' lexicographic ranks
    distributed like the rest's? A lexicographic slice gives p ~ 0, and a seeded hash draw a uniform p."""
    n1, n2 = len(held), len(rest)
    if not n1 or not n2:
        return None
    allv = sorted([(s, 1) for s in held] + [(s, 0) for s in rest])
    r1 = 0.0
    i = 0
    while i < len(allv):
        j = i
        while j < len(allv) and allv[j][0] == allv[i][0]:
            j += 1
        r1 += (i + 1 + j) / 2.0 * sum(1 for k in range(i, j) if allv[k][1])
        i = j
    u = r1 - n1 * (n1 + 1) / 2.0
    mu, sd = n1 * n2 / 2.0, math.sqrt(n1 * n2 * (n1 + n2 + 1) / 12.0)
    z = (u - mu) / sd if sd else 0.0
    return math.erfc(abs(z) / math.sqrt(2.0))


def assign(rows: Sequence[Mapping[str, Any]], *, seed: int, frac_file: float = 0.05,
           frac_novel: float = 0.05, frozen_names: Iterable[str] = ()) -> dict[str, Any]:
    """`rows`: one per view row, `{c, module, name, gold, gold_roles, stmt_key, gold_names}`."""
    ids = [int(r["c"]) for r in rows]
    by_id = {int(r["c"]): r for r in rows}
    side = {c: {"file": "train", "novel_premises": "train"} for c in ids}
    # file: whole families, seeded
    fams = sorted({family_of(r["module"]) for r in rows}, key=lambda f: (_h(seed, "file:" + f), f))
    held_fams = set(fams[:math.ceil(frac_file * len(fams))])
    for r in rows:
        if family_of(r["module"]) in held_fams:
            side[int(r["c"])]["file"] = "test"
    # novel_premises: rarity first, seeded hash among equals
    cites: dict[int, list[int]] = collections.defaultdict(list)
    names: dict[int, str] = {}
    for r in rows:
        for g, role, nm in zip(r["gold"], r["gold_roles"], r["gold_names"]):
            if role == "premise":
                cites[int(g)].append(int(r["c"]))
                names[int(g)] = nm
    order = sorted(cites, key=lambda p: (len(cites[p]), _h(seed, f"premise:{p}"), p))
    want = math.ceil(frac_novel * len(rows))
    held_prem: list[int] = []
    test_rows: set[int] = set()
    for p in order:
        if len(test_rows) >= want:
            break
        held_prem.append(p)
        test_rows.update(cites[p])
    for c in test_rows:
        side[c]["novel_premises"] = "test"
    # closures: alpha-classes together, and the frozen populations test-side
    by_key: dict[bytes, list[int]] = collections.defaultdict(list)
    for r in rows:
        by_key[r["stmt_key"]].append(int(r["c"]))
    frozen = set(frozen_names)
    frozen_rows = {int(r["c"]) for r in rows if r["module"].startswith("Mathlib.") and r["name"] in frozen}
    frozen_keys = {by_id[c]["stmt_key"] for c in frozen_rows}
    for c in ids:
        if by_id[c]["stmt_key"] in frozen_keys:
            side[c] = {"file": "test", "novel_premises": "test"}
    n_closed = 0
    for members in by_key.values():
        for s in SPLITS:
            if len(members) > 1 and any(side[c][s] == "test" for c in members):
                for c in members:
                    if side[c][s] != "test":
                        side[c][s] = "test"
                        n_closed += 1
    held_names = sorted(names[p] for p in held_prem)
    rest_names = sorted(names[p] for p in cites if p not in set(held_prem))
    return {"format": FORMAT, "seed": seed, "splits": list(SPLITS),
            "frac": {"file": frac_file, "novel_premises": frac_novel},
            "assignment_by_id": {str(c): side[c] for c in ids},
            "held_out_families": sorted(held_fams), "held_out_premises": held_prem,
            "frozen_rows": sorted(frozen_rows),
            "stats": {"n_rows": len(rows), "n_families": len(fams), "n_held_families": len(held_fams),
                      "n_candidate_premises": len(cites), "n_held_premises": len(held_prem),
                      "test_rows": {s: sum(1 for c in ids if side[c][s] == "test") for s in SPLITS},
                      "train_rows": sum(1 for c in ids if all(side[c][s] == "train" for s in SPLITS)),
                      "closed_by_alpha_class": n_closed, "frozen_rows": len(frozen_rows),
                      "novel_premises_lexicographic_p": rank_test_p(held_names, rest_names)}}


def text_key(*texts: Any) -> bytes:
    """The text plus the constant each span names: the duplicate key of `scmd.data.view.build`."""
    h = hashlib.blake2b(digest_size=16)
    for t in texts:
        h.update(t.text.encode() + b"\0" + repr([(x.start, x.end, x.const_id) for x in t.refs]).encode() + b"\0")
    return h.digest()


def split_rows(shard_dir: str | Path, layer: Any) -> list[dict[str, Any]]:
    """The rows `assign` needs, from a built view shard and its database."""
    from scmd.data.shard import ShardReader
    from scmd.data.view import universe as U

    r = ShardReader(shard_dir)
    uni = U.load(shard_dir, expect_database_id=layer.database_id)
    pos = {int(c): i for i, c in enumerate(r.const_ids())}
    out = []
    for row in layer.rows():
        i = pos.get(row.const_id)
        if i is None:
            continue
        gold = [int(c) for c in r.example(i)["gold"]]
        out.append({"c": row.const_id, "module": row.module, "name": layer.constant(row.const_id).name,
                    "gold": gold, "gold_roles": [uni.role_of.get(str(g), "?") for g in gold],
                    "gold_names": [uni.name_of.get(str(g), str(g)) for g in gold],
                    "stmt_key": text_key(row.statement), "exact_key": text_key(row.statement, row.proof)})
    return out


def frozen_names(path: str | Path, *, exclude: Sequence[str] = ("train400",)) -> list[str]:
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    pops = doc.get("populations", doc)
    return sorted({n for k, v in pops.items() if k not in exclude
                   for n in (v.get("names") if isinstance(v, dict) else v)})


def audit(rows: Sequence[Mapping[str, Any]], splits: Mapping[str, Any],
          frozen: Iterable[str]) -> dict[str, Any]:
    """`[S43d]`'s split rows over an assignment: exact twins across a split, the frozen leak, and
    the rank test (re-read from the assignment's stats)."""
    side = {int(c): s for c, s in splits["assignment_by_id"].items()}
    exact_key = {int(r["c"]): r["exact_key"] for r in rows}
    twins = 0
    for s in SPLITS:
        train = {exact_key[c] for c in side if side[c][s] == "train"}
        twins += sum(1 for c in side if side[c][s] == "test" and exact_key[c] in train)
    frozen = set(frozen)
    leak = sum(1 for r in rows if r["module"].startswith("Mathlib.") and r["name"] in frozen
               and any(side[int(r["c"])][s] == "train" for s in SPLITS))
    return {"cross_split_exact_twins": twins, "frozen_eval_population_leak": leak,
            "novel_premises_lexicographic_p": splits["stats"]["novel_premises_lexicographic_p"]}


def write(shard_dir: str | Path, splits: Mapping[str, Any]) -> Path:
    p = Path(shard_dir) / "splits.json"
    p.write_text(json.dumps(splits, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return p


def train_rows(shard_dir: str | Path, split_names: Sequence[str]) -> tuple[int, ...]:
    """A view shard's row indices that are train-side in EVERY named split, by const_id.

    Positional over the shard's `prov` const_ids, and `splits.json` must be a view assignment (it
    is refused otherwise): the name-keyed `scmd.data.splits.split_indices` reads `decls.txt`, whose
    names repeat across FLT, so a view must not go through it."""
    from scmd.data.shard import ShardReader

    doc = json.loads((Path(shard_dir) / "splits.json").read_text(encoding="utf-8"))
    if doc.get("format") != FORMAT:
        raise ValueError(f"{shard_dir}/splits.json is not a view assignment ({doc.get('format')!r})")
    unknown = [s for s in split_names if s not in doc["splits"]]
    if unknown:
        raise ValueError(f"split(s) {unknown} are not in this view's assignment {doc['splits']}")
    side = doc["assignment_by_id"]
    ids = ShardReader(shard_dir, check_geometry=False).const_ids()
    return tuple(i for i, c in enumerate(ids.tolist())
                 if all(side[str(c)][s] == "train" for s in split_names))
