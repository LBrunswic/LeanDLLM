"""The named core of a D7 arm: constants that are CORE tokens everywhere and never a slot (design §4).

The three pre-registered pilot arms share one shard; their lists are committed under
`config/views/cores/{none,lean_core,top100}.json` and resolved at assembly. A list is built from the
TRAIN side of a view's split, with its recipe written into it:
- `none`: the empty list;
- `top100`: the 100 constants that the most train rows' proofs write (row frequency over each train
  row's write-set W), ties by name;
- `lean_core`: the constants of the core package (`lean4`) that at least 0.1% of train rows reference,
  where a row references what its target or proof shows as a hole (what the model reads or writes),
  at most 256, most frequent first, ties by name.

A list names constants by NAME and `decl_uid` (scmdb/4: the join across databases), never by const id,
so the same list resolves against the Phase B database. A name the view does not know is reported,
never dropped silently: it keeps its core id, which the model's table then has as an unused row.
"""
from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

FORMAT = "scmd-view-core/1"
ARMS = ("none", "lean_core", "top100")


@dataclass(frozen=True)
class Core:
    arm: str
    names: tuple[str, ...]
    decl_uids: tuple[str, ...]

    def __len__(self) -> int:
        return len(self.names)

    @classmethod
    def load(cls, path: str | Path) -> "Core":
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
        if doc.get("format") != FORMAT:
            raise ValueError(f"{path}: not a core list ({doc.get('format')!r})")
        cs = doc["constants"]
        return cls(doc["arm"], tuple(c["name"] for c in cs), tuple(c.get("decl_uid", "") for c in cs))

    def resolve(self, const_of_name: Mapping[str, int], uid_of: Mapping[int, str] | None = None
                ) -> tuple[list[int | None], list[str]]:
        """Const ids in list order (None where the view lacks the name), and the names missing or
        resolving to a constant whose `decl_uid` differs."""
        out: list[int | None] = []
        bad: list[str] = []
        for nm, uid in zip(self.names, self.decl_uids):
            c = const_of_name.get(nm)
            if c is not None and uid and uid_of is not None and uid_of.get(c) not in (None, uid):
                c = None
            if c is None:
                bad.append(nm)
            out.append(c)
        return out, bad


def load_arm(arm: str, root: str | Path | None = None) -> Core:
    root = Path(root) if root else Path(__file__).resolve().parents[3] / "config" / "views" / "cores"
    return Core.load(root / f"{arm}.json")


def build_lists(train_rows: Iterable[Mapping[str, Any]], *, name_of: Mapping[int, str],
                uid_of: Mapping[int, str], package_of: Mapping[int, str], n_train: int,
                source: Mapping[str, Any]) -> dict[str, dict]:
    """The three lists from train rows `{"w": [...], "holes": [...]}` (W, and every hole const of the
    target and proof)."""
    w_freq: Counter = Counter()
    ref_freq: Counter = Counter()
    for r in train_rows:
        w_freq.update(set(r["w"]))
        ref_freq.update(set(r["holes"]))

    def entry(c: int, n: int) -> dict:
        return {"name": name_of[c], "decl_uid": uid_of[c], "rows": n}
    top = sorted(w_freq.items(), key=lambda kv: (-kv[1], name_of[kv[0]]))[:100]
    floor = 0.001 * n_train
    lean = sorted(((c, n) for c, n in ref_freq.items() if package_of.get(c) == "lean4" and n >= floor),
                  key=lambda kv: (-kv[1], name_of[kv[0]]))[:256]
    recipes = {
        "none": "the empty list",
        "top100": "the 100 constants the most train rows' proofs write (row frequency over each train "
                  "row's write-set W), ties by name",
        "lean_core": "constants of package lean4 that >= 0.1% of train rows reference (a hole of the "
                     "row's target or proof), at most 256, most frequent first, ties by name",
    }
    lists = {"none": [], "top100": [entry(c, n) for c, n in top],
             "lean_core": [entry(c, n) for c, n in lean]}
    return {arm: {"format": FORMAT, "arm": arm, "recipe": recipes[arm], "source": dict(source),
                  "n_train_rows": n_train, "constants": lists[arm]} for arm in ARMS}


def write_lists(lists: Mapping[str, dict], out_dir: str | Path) -> list[Path]:
    d = Path(out_dir)
    d.mkdir(parents=True, exist_ok=True)
    out = []
    for arm, doc in lists.items():
        p = d / f"{arm}.json"
        p.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        out.append(p)
    return out


def core_ids(core: Sequence[int | None], vocab_size: int) -> dict[int, int]:
    """Constant → its core token id, `V + j` for list position `j` (unresolved entries keep theirs)."""
    return {int(c): vocab_size + j for j, c in enumerate(core) if c is not None}
