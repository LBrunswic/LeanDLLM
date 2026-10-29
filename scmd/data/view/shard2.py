"""The v5e view's shard, format `scmd-view/2`: PRE-ASSEMBLY streams (design §3–§4).

A v5d shard stored token ids with pointers already written. A v5e shard cannot: whether a constant is
a pointer, a core token, an index token or `⟨self⟩` depends on the arm (D7: three arms share one shard)
and on the load (the injection π is drawn per load, D1). So every stream is stored as the tokenizer's
ids with a HOLE at each reference, and each hole carries its constant's id; assembly fills them
(`scmd.data.view.assemble2`).

Layout (all ragged arrays are `<name>.i32` + `<name>.off`, int64 offsets; ids are int32 because a
const id is):

    examples/  target, target_holes   the target stream; HOLE_ID at each hole; the hole's const ids
               proof, proof_holes      the proof stream, likewise
               proof_links, stmt_links OPTIONAL (v6, `[fields] binder_links`): the binder links of the
                                       proof and of a print-family target as token ranges over `proof`
                                       / `target`, flattened `[first, last, binder_idx, is_binder]`
                                       quadruples (`Shard2.ex_links`); a term-family target has none
               stmt_term_links         OPTIONAL (A6, `[fields] stmt_term_links`, V-2): a TERM-family target's
                                       links over `target`, quadruples: spine binders carry the database's
                                       statement binder id (the proof's links use the same), inner ones
                                       ids below `dvlinks.TERM_INNER_BASE`; a print target has none
               w                       the write-set W: the constants the proof's denoting spans name
               spans                   tactic steps as [first, last) token pairs over `proof`, flattened
               d1, trefs               the target's D1 list (cutoff_v1) and kernel type references
               const.i64 row.i64 module.i32 family.u8 (0 print, 1 term) alpha.b16 (statement digest)
    universe/  ids.i64                 every constant a slot may show, ascending
               view, view_holes        its slot stream: its own handle (a hole), its view, its companions
               segs                    each segment of the stream as (start, end, family, const): the
                                       own view first, then each companion (after its marker, handle)
               view_links              OPTIONAL (A6, `[fields] view_links`, V-1): binder links over `view`,
                                       quadruples, for every segment (a print's from its render's
                                       `locals`, a term's structural); `binder_idx` is unique within its
                                       segment only (the allocator scopes it by segment)
               role.u8 family.u8 ncomp.i32 comp.u8 (bit 0: carries equations, bit 1: constructors)
               d1, trefs               its D1 list and type references
    deep/      late_ex, late_u          OPTIONAL (a view whose spec sets `[universe] late`, arm 3): per
                                       example and per universe entry, the `late` list `cutoff.sym_deep`
                                       deals in its phase 2 — the instances, projections and parent
                                       structures the row's OWN stream references (an example's from
                                       its target stream only, NC-20). Ragged over examples / universe.
               len0.i32                per universe entry, its slot length WITHOUT the companions the
                                       deep extensions added: the length the distractor strata are
                                       matched on, so the extensions move no draw
    consts.jsonl                       every constant any hole or slot names: name, decl_uid, module,
                                       package, role (decoding, core lists, audits)
    manifest.json                      format, ids, tokenizer, spec, accounting, every file's sha256
"""
from __future__ import annotations

import hashlib
import json
from array import array
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

FORMAT = "scmd-view/2"
HOLE_ID = -1
EX_RAGGED = ("target", "target_holes", "proof", "proof_holes", "w", "spans", "d1", "trefs")
#: the optional v6 binder-link arrays (`examples/`), each a ragged array of quadruples
LINKS = ("proof_links", "stmt_links")
#: A6's optional link arrays (X-083 phase 2, R15): V-2 over examples, V-1 over the universe
TERM_LINKS = "stmt_term_links"
VIEW_LINKS = "view_links"
U_RAGGED = ("view", "view_holes", "d1", "trefs", "segs")
#: the optional arm-3 directory (`deep/`); a shard without it reads as before
DEEP = "deep"


class Ragged:
    """An appendable ragged int32 array."""

    def __init__(self):
        self.flat = array("i")
        self.off = array("q", [0])

    def append(self, xs: Iterable[int]) -> None:
        self.flat.extend(int(x) for x in xs)
        self.off.append(len(self.flat))

    def __len__(self) -> int:
        return len(self.off) - 1

    def write(self, d: Path, name: str) -> None:
        import numpy as np
        np.frombuffer(self.flat, dtype=np.int32).tofile(d / f"{name}.i32") if len(self.flat) else \
            (d / f"{name}.i32").write_bytes(b"")
        np.frombuffer(self.off, dtype=np.int64).tofile(d / f"{name}.off")


def _read_ragged(d: Path, name: str):
    import numpy as np
    p = d / f"{name}.i32"
    flat = np.memmap(p, dtype=np.int32, mode="r") if p.stat().st_size else np.empty(0, dtype=np.int32)
    off = np.fromfile(d / f"{name}.off", dtype=np.int64)
    return flat, off


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


@dataclass
class ExampleRec:
    const_id: int
    row: int
    module: int
    family: int
    alpha: bytes
    target: Sequence[int]
    target_holes: Sequence[int]
    proof: Sequence[int]
    proof_holes: Sequence[int]
    w: Sequence[int]
    spans: Sequence[int]
    d1: Sequence[int]
    trefs: Sequence[int]
    #: the `late` list (`deep/late_ex`), None when the view keeps none
    late: Sequence[int] | None = None
    #: v6 binder links, flattened quadruples (`examples/proof_links`, `stmt_links`); None when the
    #: view keeps none
    proof_links: Sequence[int] | None = None
    stmt_links: Sequence[int] | None = None
    #: A6's V-2 links over a term target (`examples/stmt_term_links`); None when the view keeps none
    stmt_term_links: Sequence[int] | None = None


@dataclass
class UniverseRec:
    const_id: int
    view: Sequence[int]
    view_holes: Sequence[int]
    role: int
    family: int
    ncomp: int
    comp: int
    d1: Sequence[int]
    trefs: Sequence[int]
    #: (start, end, family, constant) per segment of `view`: the own view, then each companion
    segs: Sequence[int] = ()
    #: the `late` list (`deep/late_u`) and the length without the deep companions (`deep/len0`)
    late: Sequence[int] | None = None
    len0: int | None = None
    #: A6's V-1 links over `view` (`universe/view_links`); None when the view keeps none
    view_links: Sequence[int] | None = None


@dataclass
class ShardWriter:
    out: Path
    ex: dict[str, Ragged] = field(default_factory=lambda: {k: Ragged() for k in EX_RAGGED})
    ex_const: array = field(default_factory=lambda: array("q"))
    ex_row: array = field(default_factory=lambda: array("q"))
    ex_module: array = field(default_factory=lambda: array("i"))
    ex_family: bytearray = field(default_factory=bytearray)
    ex_alpha: bytearray = field(default_factory=bytearray)
    #: write `deep/` (the arm-3 `late` lists and `len0`); off, the shard is byte-identical to before
    deep: bool = False
    ex_late: Ragged = field(default_factory=Ragged)
    #: write the v6 binder-link arrays (`LINKS`); off, the shard is byte-identical to before
    links: bool = False
    ex_links: dict[str, Ragged] = field(default_factory=lambda: {k: Ragged() for k in LINKS})
    #: A6 (R15): write `examples/stmt_term_links` (V-2) / `universe/view_links` (V-1); off, unchanged
    term_links: bool = False
    view_links: bool = False
    ex_term_links: Ragged = field(default_factory=Ragged)

    def add(self, e: ExampleRec) -> None:
        for k in EX_RAGGED:
            self.ex[k].append(getattr(e, k))
        if self.deep:
            self.ex_late.append(e.late or ())
        if self.links:
            for k in LINKS:
                xs = getattr(e, k) or ()
                if len(xs) % 4:
                    raise ValueError(f"{k}: binder links are quadruples, got {len(xs)} ints")
                self.ex_links[k].append(xs)
        if self.term_links:
            xs = e.stmt_term_links or ()
            if len(xs) % 4:
                raise ValueError(f"{TERM_LINKS}: binder links are quadruples, got {len(xs)} ints")
            self.ex_term_links.append(xs)
        self.ex_const.append(int(e.const_id))
        self.ex_row.append(int(e.row))
        self.ex_module.append(int(e.module))
        self.ex_family.append(int(e.family))
        if len(e.alpha) != 16:
            raise ValueError("a statement digest is 16 bytes")
        self.ex_alpha.extend(e.alpha)

    def __len__(self) -> int:
        return len(self.ex_const)

    def finish(self, universe: Sequence[UniverseRec], consts: Mapping[int, Mapping[str, Any]],
               modules: Sequence[str], manifest: dict[str, Any]) -> dict[str, Any]:
        import numpy as np
        out = Path(self.out)
        de, du = out / "examples", out / "universe"
        de.mkdir(parents=True, exist_ok=True)
        du.mkdir(parents=True, exist_ok=True)
        for k, r in self.ex.items():
            r.write(de, k)
        if self.links:
            for k, r in self.ex_links.items():
                r.write(de, k)
        if self.term_links:
            self.ex_term_links.write(de, TERM_LINKS)
        np.frombuffer(self.ex_const, dtype=np.int64).tofile(de / "const.i64")
        np.frombuffer(self.ex_row, dtype=np.int64).tofile(de / "row.i64")
        np.frombuffer(self.ex_module, dtype=np.int32).tofile(de / "module.i32")
        (de / "family.u8").write_bytes(bytes(self.ex_family))
        (de / "alpha.b16").write_bytes(bytes(self.ex_alpha))
        us = sorted(universe, key=lambda u: u.const_id)
        if len({u.const_id for u in us}) != len(us):
            raise ValueError("a constant appears twice in the universe")
        ur = {k: Ragged() for k in U_RAGGED}
        for u in us:
            for k in U_RAGGED:
                ur[k].append(getattr(u, k))
        for k, r in ur.items():
            r.write(du, k)
        if self.view_links:
            vl = Ragged()
            for u in us:
                xs = u.view_links or ()
                if len(xs) % 4:
                    raise ValueError(f"{VIEW_LINKS}: binder links are quadruples, got {len(xs)} ints")
                vl.append(xs)
            vl.write(du, VIEW_LINKS)
        np.asarray([u.const_id for u in us], dtype=np.int64).tofile(du / "ids.i64")
        (du / "role.u8").write_bytes(bytes(u.role for u in us))
        (du / "family.u8").write_bytes(bytes(u.family for u in us))
        np.asarray([u.ncomp for u in us], dtype=np.int32).tofile(du / "ncomp.i32")
        (du / "comp.u8").write_bytes(bytes(u.comp for u in us))
        if self.deep:
            dd = out / DEEP
            dd.mkdir(parents=True, exist_ok=True)
            self.ex_late.write(dd, "late_ex")
            ul = Ragged()
            for u in us:
                ul.append(u.late or ())
            ul.write(dd, "late_u")
            np.asarray([len(u.view) if u.len0 is None else int(u.len0) for u in us],
                       dtype=np.int32).tofile(dd / "len0.i32")
        (out / "consts.jsonl").write_text("".join(
            json.dumps({"c": int(c), **dict(v)}, ensure_ascii=False, sort_keys=True) + "\n"
            for c, v in sorted(consts.items())), encoding="utf-8")
        (out / "modules.txt").write_text("".join(m + "\n" for m in modules), encoding="utf-8")
        files = sorted(str(p.relative_to(out)) for p in out.rglob("*")
                       if p.is_file() and p.name != "manifest.json" and p.parent.name in ("examples", "universe", DEEP)
                       or p.name in ("consts.jsonl", "modules.txt"))
        manifest = dict(manifest)
        manifest.update({"format": FORMAT, "hole_id": HOLE_ID, "n_examples": len(self),
                         "n_universe": len(us), "files": {f: sha256_file(out / f) for f in files}})
        (out / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True, ensure_ascii=False)
                                           + "\n", encoding="utf-8")
        return manifest


class Shard2:
    """A built `scmd-view/2` shard, memmapped and read-only."""

    def __init__(self, path: str | Path, *, verify: bool = False):
        import numpy as np
        self.dir = Path(path)
        self.manifest = json.loads((self.dir / "manifest.json").read_text(encoding="utf-8"))
        if self.manifest.get("format") != FORMAT:
            raise ValueError(f"{path}: format {self.manifest.get('format')!r}, this reader reads {FORMAT}")
        if verify:
            bad = [f for f, h in self.manifest["files"].items() if sha256_file(self.dir / f) != h]
            if bad:
                raise ValueError(f"{path}: files differ from the manifest: {bad[:5]}")
        de, du = self.dir / "examples", self.dir / "universe"
        self._ex = {k: _read_ragged(de, k) for k in EX_RAGGED}
        self.const = np.fromfile(de / "const.i64", dtype=np.int64)
        self.row = np.fromfile(de / "row.i64", dtype=np.int64)
        self.module = np.fromfile(de / "module.i32", dtype=np.int32)
        self.family = np.frombuffer((de / "family.u8").read_bytes(), dtype=np.uint8)
        self.alpha = np.frombuffer((de / "alpha.b16").read_bytes(), dtype=np.uint8).reshape(-1, 16)
        self._u = {k: _read_ragged(du, k) for k in U_RAGGED}
        self.u_ids = np.fromfile(du / "ids.i64", dtype=np.int64)
        self.u_role = np.frombuffer((du / "role.u8").read_bytes(), dtype=np.uint8)
        self.u_family = np.frombuffer((du / "family.u8").read_bytes(), dtype=np.uint8)
        self.u_ncomp = np.fromfile(du / "ncomp.i32", dtype=np.int32)
        self.u_comp = np.frombuffer((du / "comp.u8").read_bytes(), dtype=np.uint8)
        self.u_pos = {int(c): i for i, c in enumerate(self.u_ids.tolist())}
        self.modules = (self.dir / "modules.txt").read_text(encoding="utf-8").split("\n")[:-1]
        self._consts: dict[int, dict] | None = None
        #: the v6 binder-link arrays are present (`[fields] binder_links`); an older shard has none
        self.has_links = all((de / f"{k}.off").is_file() for k in LINKS)
        self._links = {k: _read_ragged(de, k) for k in LINKS} if self.has_links else None
        if self._links is not None and any(len(v[1]) != len(self.const) + 1 for v in self._links.values()):
            raise ValueError(f"{path}: examples/*_links arrays do not match the examples")
        #: A6's optional arrays (R15): V-2 over the examples, V-1 over the universe; absent, None
        self.has_term_links = (de / f"{TERM_LINKS}.off").is_file()
        self._term_links = _read_ragged(de, TERM_LINKS) if self.has_term_links else None
        self.has_view_links = (du / f"{VIEW_LINKS}.off").is_file()
        self._view_links = _read_ragged(du, VIEW_LINKS) if self.has_view_links else None
        if (self._term_links is not None and len(self._term_links[1]) != len(self.const) + 1) or \
                (self._view_links is not None and len(self._view_links[1]) != len(self.u_ids) + 1):
            raise ValueError(f"{path}: {TERM_LINKS} / {VIEW_LINKS} do not match the examples / the universe")
        dd = self.dir / DEEP
        #: the arm-3 `late` lists are present (`deep/`); an older shard has none and reads as before
        self.has_late = (dd / "late_ex.off").is_file()
        self._late = None
        self._len0 = None
        if self.has_late:
            self._late = {"ex": _read_ragged(dd, "late_ex"), "u": _read_ragged(dd, "late_u")}
            self._len0 = np.fromfile(dd / "len0.i32", dtype=np.int32)
            if len(self._late["ex"][1]) != len(self.const) + 1 or len(self._late["u"][1]) != len(self.u_ids) + 1 \
                    or len(self._len0) != len(self.u_ids):
                raise ValueError(f"{path}: deep/ arrays do not match the examples and the universe")

    def __len__(self) -> int:
        return len(self.const)

    def ex(self, key: str, i: int):
        flat, off = self._ex[key]
        return flat[off[i]:off[i + 1]]

    def ex_links(self, key: str, i: int):
        """Example `i`'s binder links (`key` in `LINKS`) as an `(n, 4)` int32 array of
        `[first, last, binder_idx, is_binder]`; empty `(0, 4)` for a shard without them."""
        import numpy as np
        if key == TERM_LINKS:
            if self._term_links is None:
                return np.empty((0, 4), dtype=np.int32)
            flat, off = self._term_links
            return np.asarray(flat[off[i]:off[i + 1]]).reshape(-1, 4)
        if self._links is None:
            return np.empty((0, 4), dtype=np.int32)
        flat, off = self._links[key]
        return np.asarray(flat[off[i]:off[i + 1]]).reshape(-1, 4)

    def u_links(self, c: int):
        """Universe constant `c`'s V-1 binder links over its `view` stream, `(n, 4)`; empty `(0, 4)`
        for a shard without them."""
        import numpy as np
        if self._view_links is None:
            return np.empty((0, 4), dtype=np.int32)
        flat, off = self._view_links
        j = self.u_pos[int(c)]
        return np.asarray(flat[off[j]:off[j + 1]]).reshape(-1, 4)

    def u(self, key: str, c: int):
        flat, off = self._u[key]
        j = self.u_pos[int(c)]
        return flat[off[j]:off[j + 1]]

    def u_len(self):
        """Every universe entry's slot length, in universe order."""
        import numpy as np
        return np.diff(self._u["view"][1])

    def u_len0(self):
        """Every universe entry's slot length WITHOUT the deep companions (`deep/len0`): what the
        distractor strata match on. An older shard has no deep companions, so it is `u_len()`."""
        return self.u_len() if self._len0 is None else self._len0

    def ex_late(self, i: int):
        """Example `i`'s `late` list (from its target stream), empty for a shard without one."""
        if self._late is None:
            return ()
        flat, off = self._late["ex"]
        return flat[off[i]:off[i + 1]]

    def u_late(self, c: int):
        """Universe constant `c`'s `late` list, empty for a shard without one."""
        if self._late is None:
            return ()
        flat, off = self._late["u"]
        j = self.u_pos[int(c)]
        return flat[off[j]:off[j + 1]]

    def role_of(self, c: int) -> int:
        return int(self.u_role[self.u_pos[int(c)]])

    def segments(self, c: int) -> list[tuple[int, int, int, int, int]]:
        """`(start, end, hole_start, family, const)` of each segment of constant `c`'s slot stream:
        its own view (after its handle), then each companion's view (after the companion's marker
        and handle). `hole_start` indexes `view_holes` at the segment's first hole."""
        import numpy as np
        ids = np.asarray(self.u("view", c))
        sg = [int(x) for x in self.u("segs", c)]
        before = np.concatenate([[0], np.cumsum(ids == HOLE_ID)])
        return [(sg[k], sg[k + 1], int(before[sg[k]]), sg[k + 2], sg[k + 3]) for k in range(0, len(sg), 4)]

    @property
    def consts(self) -> dict[int, dict]:
        if self._consts is None:
            self._consts = {}
            with open(self.dir / "consts.jsonl", encoding="utf-8") as fh:
                for line in fh:
                    o = json.loads(line)
                    self._consts[int(o["c"])] = o
        return self._consts

    def tokenizer(self):
        """The tokenizer this shard was built with: the stand-in's frozen inventory
        (`tokenizer/standin.json`), or cst2k from the artifact the manifest names, refused when its
        `tokenizer_id` is not the one the shard was encoded with."""
        from scmd.data.view.standin import StandinTokenizer
        p = self.dir / "tokenizer"
        if (p / "standin.json").is_file():
            return StandinTokenizer.load(p)
        t = self.manifest.get("tokenizer") or {}
        if t.get("name") == "cst2k":
            from scmd.tok.cst.tokenizer import Cst2k
            tok = (Cst2k.base if t.get("stage") == "base" else Cst2k.load)(t["artifact"])
            if tok.tokenizer_id != t.get("tokenizer_id"):
                raise ValueError(f"{self.dir}: encoded with cst2k {str(t.get('tokenizer_id'))[:16]}, the "
                                 f"artifact is {tok.tokenizer_id[:16]}")
            return tok
        return None
