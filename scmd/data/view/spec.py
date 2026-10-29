"""A view spec: the committed file that names everything a view decides (amendment row 7's draft, (ii)).

A view is a training set built from ONE database. The database fixes the text and its references;
the view fixes, in `config/views/<name>.toml`:
- the `database_id` it reads (`[view]`), refused against any other database;
- the tokenizer, and whether its fit is certified (`[tokenizer]`, Article 13(a)2);
- the geometry: `Lt`, `Ly`, `Lp`, the `K` choices and `k_max` (`[geometry]`);
- how each DENOTING reference kind is written, as a pointer (the default for every kind, ruling A2)
  or as text (`[references]`). A non-denoting span is syntax and is always text;
- what a reference INSIDE a slot's text becomes (`[slots] depth2`): a `handle` (the slot name of a
  BASE constant), the `anonymous` constant, or its `name`. `name` is a declared non-compliant
  control arm only;
- which database rows it keeps (`[filters]`), and its split spec (`[splits]`).

`view_id` folds all of it, the split spec's bytes, the vendored reader and the view code itself.
That closes the hole v5c's `corpus_id` left: it folded inputs, not code, so a build-code change
moved a corpus without moving its id.
"""
from __future__ import annotations

import hashlib
import json
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

from scmd.data.view.source import DENOTING

VIEW_FORMAT = "scmd-view/1"
POLICIES = ("pointer", "text")
DEPTH2 = ("handle", "anonymous", "name")


class SpecError(ValueError):
    pass


@dataclass(frozen=True)
class Geometry:
    lt: int
    ly: int
    lp: int
    k_choices: tuple[int, ...]
    k_max: int

    def check(self) -> None:
        for k in ("lt", "ly", "lp", "k_max"):
            if getattr(self, k) <= 0:
                raise SpecError(f"geometry.{k} must be positive")
        if not self.k_choices or max(self.k_choices) > self.k_max or min(self.k_choices) <= 0:
            raise SpecError(f"k_choices {self.k_choices} must be positive and at most k_max {self.k_max}")


@dataclass(frozen=True)
class ViewSpec:
    name: str
    database_id: str
    tokenizer: str
    certified: bool
    geometry: Geometry
    references: Mapping[str, str]
    depth2: str
    statuses: tuple[str, ...] = ("ok",)
    #: `text`: a row whose canonical statement and proof text equal an earlier row's is refused as a
    #: duplicate (`[S43d].train_exact_alpha_dups_max = 0`); `none` keeps every copy
    dedup: str = "text"
    split_spec: str = ""
    raw: Mapping[str, Any] = field(default_factory=dict)

    @classmethod
    def load(cls, path: str | Path) -> "ViewSpec":
        raw = tomllib.loads(Path(path).read_text(encoding="utf-8"))
        return cls.from_dict(raw)

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any]) -> "ViewSpec":
        try:
            v, t, g = raw["view"], raw["tokenizer"], raw["geometry"]
        except KeyError as ex:
            raise SpecError(f"a view spec needs [{ex.args[0]}]") from None
        db = str(v.get("database_id", ""))
        if len(db) != 64 or any(c not in "0123456789abcdef" for c in db):
            raise SpecError(f"[view] database_id must be a 64-hex scmdb database_id, got {db!r}")
        geom = Geometry(int(g["lt"]), int(g["ly"]), int(g["lp"]), tuple(int(k) for k in g["k_choices"]),
                        int(g["k_max"]))
        geom.check()
        refs = {k: str(p) for k, p in (raw.get("references") or {}).items()}
        unknown = set(refs) - DENOTING
        if unknown:
            raise SpecError(f"[references] names kinds that do not denote a constant: {sorted(unknown)}")
        # ruling A2 (maintainer, 2026-10-01): every denoting kind defaults to a pointer. Row 7 makes a
        # denoting span one reference token, so `field_notation` (`h.` + the piece's pointer),
        # `leading_dot` (the `.mk` span, dot included, as one pointer) and `alias` follow `term`. A
        # spec may still say `text` for one kind, and the view audit then counts each such span
        refs = {k: refs.get(k, "pointer") for k in sorted(DENOTING)}
        if any(p not in POLICIES for p in refs.values()):
            raise SpecError(f"[references] policies must be one of {POLICIES}: {refs}")
        depth2 = str((raw.get("slots") or {}).get("depth2", "anonymous"))
        if depth2 not in DEPTH2:
            raise SpecError(f"[slots] depth2 must be one of {DEPTH2}, got {depth2!r}")
        if depth2 == "name" and not (raw.get("slots") or {}).get("non_compliant_control_arm"):
            raise SpecError("[slots] depth2 = 'name' spells constants by name inside slots (Article 1); "
                            "it is allowed only as a declared control arm: set non_compliant_control_arm")
        return cls(name=str(v.get("name", "")), database_id=db, tokenizer=str(t["key"]),
                   certified=bool(t.get("certified", False)), geometry=geom, references=refs,
                   depth2=depth2, statuses=tuple((raw.get("filters") or {}).get("statuses", ("ok",))),
                   dedup=_dedup(raw),
                   split_spec=str((raw.get("splits") or {}).get("spec", "")), raw=raw)


def _dedup(raw: Mapping[str, Any]) -> str:
    d = str((raw.get("filters") or {}).get("dedup", "text"))
    if d not in ("text", "none"):
        raise SpecError(f"[filters] dedup must be 'text' or 'none', got {d!r}")
    return d


def _canon(o: Any) -> bytes:
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def code_sha(root: Path | None = None) -> str:
    """sha256 over the view code: every `.py` under `scmd/data/view/` and the vendored reader."""
    root = root or Path(__file__).resolve().parents[1]
    h = hashlib.sha256()
    files = sorted((root / "view").glob("*.py")) + [root / "vendor" / "scmdb_reader.py"]
    for p in files:
        h.update(p.relative_to(root).as_posix().encode() + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()


def view_id(spec: ViewSpec, tokenizer_id: str, split_spec_sha: str, code: str | None = None) -> str:
    """`sha256(canonical_json{format, database_id, tokenizer_id, spec, split_spec_sha, code_sha})`.
    Moving any one input moves the id."""
    obj = {"format": VIEW_FORMAT, "database_id": spec.database_id, "tokenizer_id": tokenizer_id,
           "spec": spec.raw, "split_spec_sha": split_spec_sha, "code_sha": code or code_sha()}
    return hashlib.sha256(_canon(obj)).hexdigest()
