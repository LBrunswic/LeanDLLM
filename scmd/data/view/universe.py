"""A view shard's UNIVERSE sidecar: every constant a slot may show, keyed by the database's const_id.

The shard holds each row's GOLD slots and their ids (`gold.u16`). Distractors are drawn per epoch
(`scmd.data.assemble`) from this universe, and their slot text has to be the SAME encoding the gold
slots were built with. So the builder writes both from one cache (`ViewBuilder.slot_rest`), and
`gold_slot_universe_equal_frac` compares them byte for byte.

Files, under `<shard>/universe/`:
- `ids.i64`: the const_ids, ascending;
- `rest.u16` + `rest.off`: each constant's slot rest tokens (empty for a target that is not drawable);
- `drawable.u8`: 1 when the constant may be drawn as a slot. Targets are present too, because the
  sibling tier looks up a TARGET's module and namespace (GAP-M2-012's lesson: a target no row cites
  must still have a module);
- `meta.jsonl`: `{"c", "name", "module", "role"}` per id, in the same order;
- `names.txt`: EVERY constant name of the database, sorted and unique. A randomised slot name must
  collide with none of them, and the run-time pool is built against this table, not against a
  name table from another toolchain (v4.31's `env_names_v1.tsv` knows no FLT name);
- `manifest.json`: the format, the database_id, the counts and every file's sha256.

Keys are the const_id as a STRING everywhere they meet name-keyed code (`PremisePools`, the slot-token
map, `deps`), never a mix: a str target against an int universe would let a theorem be drawn as its
own distractor.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

FORMAT = "scmd-view-universe/1"
DIR = "universe"


@dataclass(frozen=True)
class Entry:
    const_id: int
    rest: Sequence[int]
    name: str
    module: str
    role: str
    drawable: bool


@dataclass
class Universe:
    database_id: str
    rests: dict[str, list[int]]
    module_of: dict[str, str]
    namespace_of: dict[str, str]
    name_of: dict[str, str]
    role_of: dict[str, str]
    drawable: frozenset[str]
    #: every constant name of the database (`names.txt`)
    taken: frozenset[str] = frozenset()


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(shard_dir: str | Path, entries: Iterable[Entry], *, database_id: str,
          all_names: Iterable[str] = ()) -> dict:
    import numpy as np

    out = Path(shard_dir) / DIR
    out.mkdir(parents=True, exist_ok=True)
    es = sorted(entries, key=lambda e: e.const_id)
    if len({e.const_id for e in es}) != len(es):
        raise ValueError("a const_id appears twice in the universe")
    np.asarray([e.const_id for e in es], dtype=np.int64).tofile(out / "ids.i64")
    flat, off = [], [0]
    for e in es:
        flat.extend(int(t) for t in e.rest)
        off.append(len(flat))
    np.asarray(flat, dtype=np.uint16).tofile(out / "rest.u16")
    np.asarray(off, dtype=np.int64).tofile(out / "rest.off")
    np.asarray([1 if e.drawable else 0 for e in es], dtype=np.uint8).tofile(out / "drawable.u8")
    (out / "meta.jsonl").write_text("".join(
        json.dumps({"c": e.const_id, "name": e.name, "module": e.module, "role": e.role},
                   ensure_ascii=False) + "\n" for e in es), encoding="utf-8")
    (out / "names.txt").write_text("".join(n + "\n" for n in sorted(set(all_names))), encoding="utf-8")
    files = ("ids.i64", "rest.u16", "rest.off", "drawable.u8", "meta.jsonl", "names.txt")
    man = {"format": FORMAT, "database_id": database_id, "n": len(es),
           "n_drawable": sum(e.drawable for e in es),
           "sha256": {f: _sha(out / f) for f in files}}
    (out / "manifest.json").write_text(json.dumps(man, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return man


def manifest_sha(shard_dir: str | Path) -> str:
    return _sha(Path(shard_dir) / DIR / "manifest.json")


def load(shard_dir: str | Path, *, expect_database_id: str | None = None) -> Universe:
    import numpy as np

    d = Path(shard_dir) / DIR
    man = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    if man.get("format") != FORMAT:
        raise ValueError(f"{d}: universe format {man.get('format')!r}, this reader reads {FORMAT}")
    if expect_database_id is not None and man["database_id"] != expect_database_id:
        raise ValueError(f"{d}: universe of database {man['database_id'][:16]}, the shard pins "
                         f"{expect_database_id[:16]}")
    for f, want in man["sha256"].items():
        if _sha(d / f) != want:
            raise ValueError(f"{d / f}: sha256 differs from the universe manifest")
    ids = np.fromfile(d / "ids.i64", dtype=np.int64)
    off = np.fromfile(d / "rest.off", dtype=np.int64)
    flat = np.fromfile(d / "rest.u16", dtype=np.uint16)
    drawable = np.fromfile(d / "drawable.u8", dtype=np.uint8)
    meta = [json.loads(l) for l in (d / "meta.jsonl").read_text(encoding="utf-8").splitlines()]
    if not (len(ids) == len(drawable) == len(meta) == len(off) - 1 == man["n"]):
        raise ValueError(f"{d}: the universe's columns disagree on its size")
    rests, mod, ns, name, role, draw = {}, {}, {}, {}, {}, set()
    for i, c in enumerate(ids.tolist()):
        k = str(c)
        if meta[i]["c"] != c:
            raise ValueError(f"{d}: meta.jsonl line {i} is constant {meta[i]['c']}, ids.i64 says {c}")
        mod[k] = meta[i]["module"]
        name[k] = meta[i]["name"]
        role[k] = meta[i]["role"]
        ns[k] = meta[i]["name"].rpartition(".")[0]
        if drawable[i]:
            draw.add(k)
            rests[k] = flat[off[i]:off[i + 1]].tolist()
    taken = frozenset((d / "names.txt").read_text(encoding="utf-8").split("\n")[:-1]) \
        if (d / "names.txt").is_file() else frozenset()
    return Universe(man["database_id"], rests, mod, ns, name, role, frozenset(draw), taken)
