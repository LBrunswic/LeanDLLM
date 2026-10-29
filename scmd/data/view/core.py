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

import hashlib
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


#: [S43h] arm 2's list (`init_shown`, maintainer ruling 2026-10-13). Not in `ARMS`: that is the set of
#: lists `build_lists` builds and `cmd_cores` rewrites; this one is built by its own recipe, as X-062's
#: `foundation` was, and written alone.
INIT_ARM: str = "init_core"
INIT_ROOTS: tuple[str, ...] = ("Init", "Std")


def build_init_list(train_rows: Iterable[Mapping[str, Any]], *, lean_core: Mapping[str, Any],
                    name_of: Mapping[int, str], uid_of: Mapping[int, str],
                    package_of: Mapping[int, str], module_of: Mapping[int, str], n_train: int,
                    source: Mapping[str, Any], n_extra: int = 1000) -> dict:
    """`lean_core`'s list, IN ITS ORDER (so core ids 0..163 are the same constants in arms 1 and 2),
    then the next `n_extra` constants of package lean4 whose module root is Init or Std, by train-row
    REFERENCE frequency (a hole of the row's target or proof — `lean_core`'s own measure), ties by
    name. Refused if `lean_core` does not resolve here by name and uid, or if the pool is short."""
    ref_freq: Counter = Counter()
    for r in train_rows:
        ref_freq.update(set(r["holes"]))
    by_name = {n: c for c, n in name_of.items()}
    head = []
    for e in lean_core["constants"]:
        c = by_name.get(e["name"])
        if c is None or uid_of.get(c) != e["decl_uid"]:
            raise ValueError(f"lean_core's {e['name']!r} does not resolve in this view by name and uid")
        head.append({"name": e["name"], "decl_uid": e["decl_uid"], "rows": int(ref_freq.get(c, 0))})
    taken = {e["name"] for e in head}
    pool = [(c, n) for c, n in ref_freq.items()
            if package_of.get(c) == "lean4" and str(module_of.get(c, "")).split(".")[0] in INIT_ROOTS
            and name_of[c] not in taken]
    pool.sort(key=lambda kv: (-kv[1], name_of[kv[0]]))
    if len(pool) < n_extra:
        raise ValueError(f"only {len(pool)} Init/Std constants beyond lean_core are referenced by a "
                         f"train row; {n_extra} were asked for")
    extra = [{"name": name_of[c], "decl_uid": uid_of[c], "rows": int(n)} for c, n in pool[:n_extra]]
    recipe = (f"lean_core's {len(head)} constants in lean_core's order, then the next {n_extra} "
              "constants of package lean4 with module root Init or Std, by the number of train rows "
              "that reference them (a hole of the row's target or proof), ties by name")
    return {"format": FORMAT, "arm": INIT_ARM, "recipe": recipe, "source": dict(source),
            "n_train_rows": n_train, "floor_rows": int(extra[-1]["rows"]) if extra else None,
            "lean_core_sha_of_head": hashlib.sha256(json.dumps(
                [[e["name"], e["decl_uid"]] for e in head]).encode()).hexdigest(),
            "constants": head + extra}


#: v6 (corpus v6a, option C): the release's 500 ambient constants as ONE static core, SHOWN
#: (`ScmdConfig.core_shown`) in every v6 arm. Built by its own recipe and written alone, as
#: `init_core` is.
AMBIENT_ARM: str = "ambient500"


def build_ambient_list(release: str | Path, consts: Mapping[int, Mapping[str, Any]], *, n_train: int,
                       source: Mapping[str, Any]) -> dict:
    """The release's `ambient.jsonl` (its 500 ambient constants, `{id, name, module, package, kind}`
    in AMBIENT order), each resolved against the view's `consts.jsonl` by const id — the view's
    `name` and `decl_uid` are what the list carries, so `Core.resolve` finds it by name and uid. A
    constant the view's consts do not hold (no hole and no slot names it) keeps the release's name
    with an EMPTY uid and is reported: it then resolves by name alone, or keeps an unused core row.
    The order is AMBIENT's (the release's own, `AMBIENT.json` and `ambient.jsonl` agree), so core id
    `V + j` is the j-th ambient constant in every v6 arm."""
    release = Path(release)
    amb = [json.loads(line) for line in (release / "ambient.jsonl").read_text(encoding="utf-8").splitlines() if line]
    names_json = json.loads((release / "AMBIENT.json").read_text(encoding="utf-8")).get("ambient_constants") or []
    if [a["name"] for a in amb] != list(names_json):
        raise ValueError("ambient.jsonl and AMBIENT.json disagree on the ambient constants or their order")
    out, unresolved = [], []
    for a in amb:
        c = int(a["id"])
        v = consts.get(c)
        if v is None:
            unresolved.append(a["name"])
            out.append({"name": str(a["name"]), "decl_uid": "", "rows": 0, "const_id_in_release": c,
                        "module": a.get("module"), "in_view_consts": False})
        else:
            if str(v["name"]) != str(a["name"]):
                raise ValueError(f"ambient constant {c} is {a['name']!r} in the release and {v['name']!r} in the view")
            out.append({"name": str(v["name"]), "decl_uid": str(v.get("uid") or ""), "rows": 0,
                        "const_id_in_release": c, "module": v.get("module", a.get("module")), "in_view_consts": True})
    return {"format": FORMAT, "arm": AMBIENT_ARM,
            "recipe": "the release's 500 ambient constants (MANIFEST boundary.ambient_constants, ambient.jsonl), "
                      "in AMBIENT order, each by the view's name and decl_uid; shown (core_shown) in every v6 arm",
            "source": dict(source), "n_train_rows": int(n_train), "n_unresolved": len(unresolved),
            "unresolved": unresolved, "n_in_view_consts": sum(1 for e in out if e["in_view_consts"]),
            "constants": out}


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
