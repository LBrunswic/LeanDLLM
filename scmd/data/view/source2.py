"""A v5e view's database: one scmdb/5 release (design §1), read through the vendored reader for the
proof text's references and through numpy columns for everything a view needs per constant.

WHY NOT THE READER'S TABLES. `scmdb_reader.Database.constants` holds every constant as a dict and
`render()` every render (1.6 GB of JSON in v5e-mathlibonly); the v5d builder peaked at 17.9 GB on
v5d-mathlibonly for that reason. Here a constant is a row of columns, a render is an offset into
`text/renders.jsonl` parsed on demand, and a name is parsed when it is asked for (`term.Names`). The
reader is still the one path to a proof's references (`proof_records_of`, the alignment the
database's own `verify` checks), and nothing here re-derives them.

FEATURES (design §1). A view reads the manifest's `features` and REFUSES a configuration that needs
one the database lacks, unless the configuration names the weaker source it accepts instead; every
use of a weaker source is then counted (`Fallbacks`), never silent:
- `eqns` (Phase B): every definition the rows use has equation lemmas (some `generated`). Without it,
  the realized equations of `relations/equations.jsonl` are what a shown definition carries
  (`realized_equations_only`), and a shown definition without any is counted. From scmd-bench
  `248efc6` a definition the `eqns` stage asked about also records, on its constant, the lemmas Lean
  answered with (`eqns`, in Lean's order, whatever their names: `irreducible_def`'s
  `Complex.exp_def`), and those are its equations (`defining_equations`).
- `structures` (Phase B, `relations/structures.jsonl`; `ctors` on each inductive): without it, a
  structure's constructors are the constants of kind `ctor` whose type CONCLUDES in that inductive
  (read off the DAG: the head of the type after its leading `∀`s), in const-id order rather than
  declaration order (`ctor_kind_dag_conclusion`).
- `row_check_kernel` (Phase B): every `ok` row's proof was checked against the stored kernel type.
  Without it a term-family target's proof was checked against its PRINT (v5d's row check), which is
  not the statement served (`print_checked_term_targets`), and each such row is counted.

The faithful verdicts are D10's identity: `exact`, `alpha`, `alpha_univ`, at level 0. v5d's
`source.ACCEPTED` (which also takes `alpha_norm`, `alpha_aux` and `defeq_inst`) is left as it is,
for the v5d builder.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Iterator, Mapping, Sequence

from scmd.data.view import term as T
from scmd.data.view.source import Constant, Ref, ScmdbTextLayer, TextWithRefs, _render_refs

#: D10: a print is faithful when it reads back as the stored term.
FAITHFUL: frozenset[str] = frozenset({"exact", "alpha", "alpha_univ"})
KINDS: tuple[str, ...] = ("thm", "def", "ctor", "rec", "induct", "opaque", "axiom", "quot")
DB_ROLES: tuple[str, ...] = ("premise", "definition", "instance", "recursor", "projection",
                             "constructor", "inductive", "class", "axiom", "quot")
#: The features a v5e view can use, and the weaker source a spec may accept for each.
FALLBACKS: Mapping[str, str] = {"eqns": "realized_equations_only",
                                "structures": "ctor_kind_dag_conclusion",
                                "row_check_kernel": "print_checked_term_targets"}
_EQN = re.compile(r"eq_[0-9]+\Z")
_RENDER_HEAD = re.compile(rb'\{"c":(\d+),"err":"(?:[^"\\]|\\.)*","form":"(\w+)"')


class FeatureError(ValueError):
    """A configuration needs a database feature the release lacks and names no weaker source."""


@dataclass
class Fallbacks:
    """Which weaker sources this build accepted, and how often each was used."""

    accepted: dict[str, str] = field(default_factory=dict)
    uses: dict[str, int] = field(default_factory=dict)

    def use(self, feature: str, n: int = 1) -> None:
        self.uses[feature] = self.uses.get(feature, 0) + n

    def as_dict(self) -> dict[str, Any]:
        return {"accepted": dict(sorted(self.accepted.items())), "uses": dict(sorted(self.uses.items()))}


@dataclass(frozen=True)
class Row5:
    """One database row as a v5e view reads it."""

    row: int
    const_id: int
    module: str
    status: str
    #: the text row's check verdict and the author's colon split (`after_colon`, scmdb/5)
    check: str | None
    after_colon: int
    #: the statement render (`stmt`), parsed, or None
    render: Mapping[str, Any] | None
    #: the render's references as text spans (`head`/`head_abbrev` denote; `notation`, `label` don't)
    statement: TextWithRefs | None
    proof: TextWithRefs | None
    tactics: tuple[tuple[int, int, str], ...] = ()
    written_out: int = 0
    #: the kernel row (`rows.jsonl`): `[const_id, role, side]`, premise rule v3's `equations`, `unfolds`
    references: tuple = ()
    equations: tuple = ()
    unfolds: tuple = ()
    #: what cst2k reads beside a proof (its note §6; `rows(cst_inputs=True)` only): the binder table
    #: (`local` records and `fvar` occurrences as `(start, end, name)`, then the names the statement
    #: binds and the rename's canonical names), and the namespaces the declaration opens
    proof_locals: tuple = ()
    scopes: frozenset = frozenset()
    #: v6 (option C): a row the spec's `[filters]` keep out, as a STUB — no text was read for it —
    #: carrying the refusal `build2.example` counts (`filter:family:<root>`, `filter:private`,
    #: `filter:uncertified`, `filter:unjudged`); None for a row the filters pass
    filtered: str | None = None
    #: v6 `[fields] binder_links` (`rows(links=True)`): the text row's `proof_locals` / `stmt_locals`,
    #: each `[start, end, binder_idx, name, is_binder]` in code points of the proof / the statement
    #: render; () when not asked for or absent
    proof_links: tuple = ()
    stmt_links: tuple = ()

    @property
    def family(self) -> str:
        r = self.render
        return "print" if (r is not None and r.get("text") is not None and int(r.get("level", -1)) == 0
                           and r.get("status") in FAITHFUL) else "term"


@dataclass(frozen=True)
class RowFilters:
    """The v6 row filters (`spec2` `[filters]`), applied in `Scmdb5Layer.rows()` BEFORE any text is
    read for the row, in this order: family (module not selected), private, uncertified (the skip
    list, keyed on `(const, module)`), unjudged (`sufficiency.jsonl`'s `"unjudged": true` rows,
    line-aligned with `rows.jsonl` and checked by target name). A refused row is a stub `Row5` whose
    `filtered` names the reason, so Article 7's identity closes on the builder's side."""

    modules: tuple[str, ...] | None = None
    exclude_private: bool = False
    skip: frozenset = frozenset()
    skip_record: Mapping[str, Any] | None = None
    exclude_unjudged: bool = False

    @classmethod
    def from_spec(cls, spec: Any, *, repo_root: Path | None = None) -> "RowFilters | None":
        """None when the spec sets no row filter (a v5e spec)."""
        import hashlib
        if not getattr(spec, "row_filters_on", False):
            return None
        skip: set[tuple[int, str]] = set()
        rec = None
        if spec.skip is not None:
            path = Path(spec.skip["path"])
            if not path.is_absolute():
                path = (repo_root or Path.cwd()) / path
            data = path.read_bytes()
            got = hashlib.sha256(data).hexdigest()
            if got != spec.skip["sha256"]:
                raise ValueError(f"[filters] skip {path}: sha256 {got[:16]} is not the spec's "
                                 f"{spec.skip['sha256'][:16]}")
            for line in data.decode("utf-8").splitlines():
                if line.strip():
                    o = json.loads(line)
                    skip.add((int(o["c"]), str(o["module"])))
            rec = {"path": str(path), "sha256": got, "n_lines": len(skip), "note": spec.skip.get("note")}
        return cls(modules=tuple(spec.modules) if spec.modules is not None else None,
                   exclude_private=bool(spec.exclude_private), skip=frozenset(skip), skip_record=rec,
                   exclude_unjudged=bool(spec.exclude_unjudged))

    def refusal(self, k: Mapping[str, Any], t: Mapping[str, Any], unjudged: bool) -> str | None:
        from scmd.data.view.spec2 import module_selected
        module = str(t["module"])
        if self.modules is not None and not module_selected(self.modules, module):
            return f"filter:family:{module.split('.')[0]}"
        if self.exclude_private and bool((k.get("flags") or {}).get("private")):
            return "filter:private"
        if self.skip and (int(k["const"]), module) in self.skip:
            return "filter:uncertified"
        if self.exclude_unjudged and unjudged:
            return "filter:unjudged"
        return None

    def as_dict(self) -> dict[str, Any]:
        return {"modules": list(self.modules) if self.modules is not None else None,
                "exclude_private": self.exclude_private,
                "skip": dict(self.skip_record) if self.skip_record else None,
                "exclude_unjudged": self.exclude_unjudged}


class Constants:
    """`constants.jsonl` as columns (one JSON pass)."""

    def __init__(self, path: Path):
        import numpy as np
        from array import array
        kind = bytearray()
        role = bytearray()
        flags = bytearray()
        type_root, name, mod, pkg = array("q"), array("q"), array("i"), array("h")
        toff, tflat = array("q", [0]), array("i")
        self.modules: list[str] = []
        self.packages: list[str] = []
        midx: dict[str, int] = {}
        pidx: dict[str, int] = {}
        self.lparams: list[tuple[int, ...]] = []
        uid = bytearray()
        self.ctors: dict[int, list[int]] = {}
        #: Phase B (scmd-bench 248efc6): the equation lemmas Lean answered with, per definition asked
        self.eqns: dict[int, list[int]] = {}
        self.generated: set[int] = set()
        self.has_ctors_field = False
        self.has_eqns_field = False
        flags2 = bytearray()
        kc = {k: i for i, k in enumerate(KINDS)}
        rc = {r: i for i, r in enumerate(DB_ROLES)}
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                o = json.loads(line)
                i = len(kind)
                if o["id"] != i:
                    raise ValueError(f"{path}: line {i} holds constant {o['id']}")
                kind.append(kc[o["kind"]])
                role.append(rc[o["role"]])
                flags.append((o["is_instance"] << 0) | (o["is_projection"] << 1) | (o["is_class"] << 2)
                             | (o["is_internal"] << 3) | (o["is_reserved"] << 4)
                             | (o["is_prop_type"] << 5) | (bool(o.get("generated")) << 6)
                             | (o.get("private", False) << 7))
                flags2.append((bool(o.get("is_matcher")) << 0) | (bool(o.get("is_no_confusion")) << 1)
                              | (bool(o.get("is_aux_recursor")) << 2))
                type_root.append(-1 if o["type"] is None else o["type"])
                name.append(o["name"])
                m = o["module"]
                if m not in midx:
                    midx[m] = len(self.modules)
                    self.modules.append(m)
                mod.append(midx[m])
                p = o.get("package") or ""
                if p not in pidx:
                    pidx[p] = len(self.packages)
                    self.packages.append(p)
                pkg.append(pidx[p])
                self.lparams.append(tuple(o["lparams"]))
                uid.extend(bytes.fromhex(o["decl_uid"]))
                tflat.extend(o["type_refs"])
                toff.append(len(tflat))
                if "ctors" in o:
                    self.has_ctors_field = True
                    if o["ctors"]:
                        self.ctors[i] = list(o["ctors"])
                if "eqns" in o:
                    self.has_eqns_field = True
                    if o["eqns"]:
                        self.eqns[i] = [int(x) for x in o["eqns"]]
                if o.get("generated"):
                    self.generated.add(i)
        self.n = len(kind)
        self.flags2 = np.frombuffer(bytes(flags2), dtype=np.uint8)
        self.kind = np.frombuffer(bytes(kind), dtype=np.uint8)
        self.role = np.frombuffer(bytes(role), dtype=np.uint8)
        self.flags = np.frombuffer(bytes(flags), dtype=np.uint8)
        self.type_root = np.frombuffer(type_root, dtype=np.int64)
        self.name = np.frombuffer(name, dtype=np.int64)
        self.module = np.frombuffer(mod, dtype=np.int32)
        self.package = np.frombuffer(pkg, dtype=np.int16)
        self.decl_uid = np.frombuffer(bytes(uid), dtype=np.uint8).reshape(-1, 16)
        self.toff = np.frombuffer(toff, dtype=np.int64)
        self.tflat = np.frombuffer(tflat, dtype=np.int32)

    def flag(self, c: int, bit: int) -> bool:
        return bool(self.flags[c] >> bit & 1)

    def is_instance(self, c: int) -> bool:
        return self.flag(c, 0)

    def is_projection(self, c: int) -> bool:
        return self.flag(c, 1)

    def is_class(self, c: int) -> bool:
        return self.flag(c, 2)

    def is_internal(self, c: int) -> bool:
        return self.flag(c, 3)

    def kind_of(self, c: int) -> str:
        return KINDS[int(self.kind[c])]

    def showable_definition(self, c: int) -> bool:
        """A definition a reader could be shown, as scmd-bench's `eqns` stage asks and its reader's
        `referenced_definitions_have_equations` counts (`248efc6`): kind `def`, and not an internal
        detail, a matcher, a no-confusion, a reserved name or an auxiliary recursor."""
        return (self.kind_of(c) == "def" and not (self.flag(c, 3) or self.flag(c, 4))
                and not int(self.flags2[c]) & 0b111)

    def asks_equations(self, c: int) -> bool:
        """D4's population: a showable definition whose role is `definition` (not a Prop-typed
        `def` such as `rfl`, whose role is `premise`), as the reader's equations check reads it."""
        return self.showable_definition(c) and self.db_role(c) == "definition"

    def db_role(self, c: int) -> str:
        return DB_ROLES[int(self.role[c])]

    def type_refs(self, c: int):
        return self.tflat[self.toff[c]:self.toff[c + 1]]


class Scmdb5Layer:
    """A scmdb/5 release with its text layer (`design §1`)."""

    def __init__(self, path: str | Path, expect_database_id: str | None = None):
        from scmd.data.vendor import scmdb_reader as R
        self.path = Path(path)
        self.manifest = json.loads((self.path / "MANIFEST.json").read_text(encoding="utf-8"))
        if self.manifest.get("format") != "scmdb/5":
            raise ValueError(f"{path}: format {self.manifest.get('format')!r}, a v5e view reads scmdb/5")
        if not (self.manifest.get("text") or {}).get("text_layer"):
            raise ValueError(f"{path}: no text layer")
        if expect_database_id is not None and self.manifest["database_id"] != expect_database_id:
            raise ValueError(f"{path}: database_id {self.manifest['database_id'][:16]} is not the pinned "
                             f"{expect_database_id[:16]} (NC-14: a view refuses every other database)")
        rel = self.path / "RELEASE.json"
        if rel.is_file():
            r = json.loads(rel.read_text(encoding="utf-8"))
            if r.get("database_id") != self.manifest["database_id"]:
                raise ValueError(f"{rel}: binds {str(r.get('database_id'))[:16]}, the manifest says "
                                 f"{self.manifest['database_id'][:16]}")
        self.db = R.Database(self.path)
        self._R = R
        self.dag = T.Dag(self.path)
        self._consts: Constants | None = None
        self._render_off: dict[tuple[int, str], tuple[int, int]] | None = None
        self._render_fh = None
        self._display: dict[int, str] = {}
        self._const_of_name: dict[int, int] | None = None
        self._equations: dict[int, list[int]] | None = None
        self._ctors: dict[int, list[int]] | None = None
        self._structures: dict[int, dict] | None = None
        self.fallbacks = Fallbacks()
        #: v6 `exclude_unjudged`: how many targets `sufficiency.jsonl` marks unjudged, its line count
        #: and (after a full pass) how many rows matched one by name
        self.unjudged_record: dict[str, int] = {}

    # ---- identity and features ---------------------------------------------------------------
    @property
    def database_id(self) -> str:
        return self.manifest["database_id"]

    @property
    def features(self) -> frozenset[str]:
        f = set(self.manifest.get("features") or ())
        if (self.path / "relations" / "structures.jsonl").is_file():
            f.add("structures")
        return frozenset(f)

    def require(self, needs: Sequence[str], accept: Mapping[str, str]) -> Fallbacks:
        """Refuse unless every feature in `needs` is present or its weaker source is in `accept`."""
        missing = []
        for f in needs:
            if f in self.features:
                continue
            want = FALLBACKS.get(f)
            if want is not None and accept.get(f) == want:
                self.fallbacks.accepted[f] = want
                continue
            missing.append(f)
        if missing:
            raise FeatureError(
                f"the release {self.database_id[:16]} lacks {missing}; a spec may accept the weaker "
                f"source for each ([database] fallbacks: {dict((m, FALLBACKS.get(m)) for m in missing)}), "
                "and the build then counts every use")
        return self.fallbacks

    # ---- constants ----------------------------------------------------------------------------
    @property
    def consts(self) -> Constants:
        if self._consts is None:
            self._consts = Constants(self.path / "constants.jsonl")
        return self._consts

    def parts(self, c: int) -> tuple:
        return self.dag.names.parts(int(self.consts.name[c]))

    def name(self, c: int) -> str:
        """The constant's name as Lean prints it (a private name as its author wrote it)."""
        n = self._display.get(c)
        if n is None:
            n = self._display[c] = self._R.display_parts(self._R.user_parts(self.parts(c)))
        return n

    def constant(self, c: int) -> Constant:
        k = self.consts
        return Constant(c, self.name(c), k.kind_of(c), k.modules[int(k.module[c])], k.db_role(c))

    def module_of(self, c: int) -> str:
        return self.consts.modules[int(self.consts.module[c])]

    def package_of(self, c: int) -> str:
        return self.consts.packages[int(self.consts.package[c])]

    def const_of_name(self, name_id: int) -> int:
        if self._const_of_name is None:
            self._const_of_name = {int(n): i for i, n in enumerate(self.consts.name.tolist())}
        return self._const_of_name[int(name_id)]

    def name_table(self) -> Iterator[tuple[str, str]]:
        k = self.consts
        for c in range(k.n):
            yield self.name(c), k.modules[int(k.module[c])]

    def by_display(self) -> dict[str, int]:
        """Every constant by its printed name (the first of two that print alike)."""
        if getattr(self, "_by_display", None) is None:
            d: dict[str, int] = {}
            for c in range(self.consts.n):
                d.setdefault(self.name(c), c)
            self._by_display = d
        return self._by_display

    def declared_ambient(self) -> frozenset[str]:
        return frozenset((self.manifest.get("boundary") or {}).get("ambient_constants") or ())

    # ---- relations ----------------------------------------------------------------------------
    @property
    def equations(self) -> dict[int, list[int]]:
        """Each declaration's equation lemmas (`relations/equations.jsonl`), in const-id order."""
        if self._equations is None:
            self._equations = {int(o["decl"]): [int(x) for x in o["lemmas"]]
                               for o in _jsonl(self.path / "relations" / "equations.jsonl")}
        return self._equations

    def defining_equations(self, c: int) -> list[int]:
        """Row 12(i)'s equations of a definition. From Phase B (scmd-bench `248efc6`, FORMAT.md
        point 10): the lemmas Lean answered with, as the definition's own `eqns` records them, in
        Lean's order and whatever their names. Without an `eqns` record: the name rule over
        `relations/equations.jsonl`, its `eq_<n>` lemmas in order of n, else `eq_def`, else `eq_unfold`."""
        own = self.consts.eqns.get(int(c))
        if own:
            return list(own)
        lem = self.equations.get(int(c), [])
        if not lem:
            return []
        named = [(self.parts(x)[-1][1], x) for x in lem]
        num = sorted(((int(str(p)[3:]), x) for p, x in named if _EQN.match(str(p))))
        if num:
            return [x for _, x in num]
        for want in ("eq_def", "eq_unfold"):
            got = [x for p, x in named if p == want]
            if got:
                return got
        return []

    def structures(self) -> dict[int, dict]:
        if self._structures is None:
            p = self.path / "relations" / "structures.jsonl"
            self._structures = {int(o["struct"]): o for o in _jsonl(p)} if p.is_file() else {}
        return self._structures

    def ctors(self, c: int) -> list[int]:
        """An inductive's constructors: the database's `ctors` (Phase B), else the weaker source."""
        if self._ctors is None:
            k = self.consts
            if k.has_ctors_field:
                self._ctors = {int(i): list(v) for i, v in k.ctors.items()}
            else:
                self._ctors = self._ctors_from_dag()
        return self._ctors.get(int(c), [])

    def _ctors_from_dag(self) -> dict[int, list[int]]:
        """`ctor_kind_dag_conclusion`: each `ctor` constant under the inductive its type concludes in."""
        import numpy as np
        k = self.consts
        out: dict[int, list[int]] = {}
        TAG, F = self.dag.TAG, self.dag.F
        for c in np.flatnonzero(k.kind == KINDS.index("ctor")).tolist():
            v = int(k.type_root[c])
            while TAG[v] in (5, 9):
                v = F[3][v] if TAG[v] == 5 else F[1][v]
            while TAG[v] == 3:
                v = F[0][v]
            if TAG[v] != 2:
                continue
            try:
                ind = self.const_of_name(F[0][v])
            except KeyError:
                continue
            out.setdefault(ind, []).append(c)
        for v in out.values():
            v.sort()
        return out

    # ---- renders --------------------------------------------------------------------------------
    def _index_renders(self) -> None:
        off: dict[tuple[int, str], tuple[int, int]] = {}
        pos = 0
        with open(self.path / "text" / "renders.jsonl", "rb") as fh:
            for line in fh:
                m = _RENDER_HEAD.match(line)
                if m is None:
                    raise ValueError(f"renders.jsonl at byte {pos}: not a render record")
                off[(int(m.group(1)), m.group(2).decode())] = (pos, len(line))
                pos += len(line)
        self._render_off = off

    def render(self, c: int, form: str | None = None) -> dict | None:
        """A constant's render: `form` given, or `sig` before `stmt` (a slot's view, v5d's rule)."""
        if self._render_off is None:
            self._index_renders()
        forms = (form,) if form else ("sig", "stmt")
        for f in forms:
            got = self._render_off.get((int(c), f))
            if got is not None:
                if self._render_fh is None:
                    self._render_fh = open(self.path / "text" / "renders.jsonl", "rb")
                self._render_fh.seek(got[0])
                return json.loads(self._render_fh.read(got[1]))
        return None

    @staticmethod
    def faithful(r: Mapping[str, Any] | None) -> bool:
        return (r is not None and r.get("text") is not None and int(r.get("level", -1)) == 0
                and r.get("status") in FAITHFUL)

    # ---- rows ----------------------------------------------------------------------------------
    def unjudged_names(self) -> tuple[frozenset[str], int]:
        """The targets `sufficiency.jsonl` marks `"unjudged": true`, BY NAME, and the file's line
        count. The file holds one line per `rows.jsonl` row but SORTED BY TARGET NAME (measured on
        v6a: 981,826 lines, the rows' names as a multiset, 980,557 positions coinciding by accident),
        so it is joined by name — every row name is unique — never by line number."""
        names: set[str] = set()
        n = 0
        with open(self.path / "sufficiency.jsonl", encoding="utf-8") as fh:
            for line in fh:
                n += 1
                if '"unjudged"' in line and json.loads(line).get("unjudged"):
                    names.add(str(json.loads(line)["target"]))
        return frozenset(names), n

    def rows(self, *, cst_inputs: bool = False, scoped_known: Iterable[str] | None = None,
             filters: RowFilters | None = None, links: bool = False) -> Iterator[Row5]:
        """Every row, aligned with its text row. With `cst_inputs`, an `ok` row also carries its
        proof's binder table and the namespaces its declaration opens (`scoped_known`: the
        namespaces the tokenizer's table has scoped tokens for), as cst2k reads a proof. With
        `filters` (v6), a row the filters keep out is yielded as a stub before any of its text is
        read (`Row5.filtered`). With `links`, an `ok` row carries its binder links."""
        texts = self.db.text_rows()
        kinds = ("occ", "tactic", "local") if cst_inputs else ("occ", "tactic")
        unjudged: frozenset[str] = frozenset()
        seen_unjudged: set[str] = set()
        n_rows = 0
        if filters is not None and filters.exclude_unjudged:
            unjudged, n_suff = self.unjudged_names()
            self.unjudged_record = {"n_unjudged": len(unjudged), "n_sufficiency_lines": n_suff}
        for i, k in enumerate(self.db.rows()):
            n_rows += 1
            t = next(texts)
            if t["row"] != i or t["c"] != k["const"]:
                raise ValueError(f"text row {i} is not aligned with its kernel row")
            if filters is not None:
                unj = str(k["name"]) in unjudged
                if unj:
                    seen_unjudged.add(str(k["name"]))
                why = filters.refusal(k, t, unj)
                if why is not None:
                    yield Row5(row=i, const_id=int(k["const"]), module=t["module"], status=t["status"],
                               check=t.get("check"), after_colon=int(t.get("after_colon", -1)), render=None,
                               statement=None, proof=None, filtered=why)
                    continue
            recs = self.db.proof_records_of(t, kinds) if t["status"] == "ok" else None
            occ_tac = None if recs is None else [o for o in recs if o["t"] != "local"]
            proof, tactics = ScmdbTextLayer._proof(self, t, occ_tac) if recs is not None else (None, ())
            wo = ScmdbTextLayer._written_out(self, t, occ_tac) if recs is not None else 0
            r = self.render(t["c"], t["stmt"]) if t.get("stmt") else None
            st = None if r is None or r.get("text") is None else _render_refs(r)
            plocs: tuple = ()
            scopes: frozenset = frozenset()
            if cst_inputs and recs is not None:
                plocs, scopes = self._cst_inputs(t, recs, r, scoped_known)
            yield Row5(row=i, const_id=int(k["const"]), module=t["module"], status=t["status"],
                       check=t.get("check"), after_colon=int(t.get("after_colon", -1)), render=r,
                       statement=st, proof=proof, tactics=tactics, written_out=wo,
                       references=tuple(tuple(x) for x in (k.get("references") or ())),
                       equations=tuple(tuple(x) for x in (k.get("equations") or ())),
                       unfolds=tuple(k.get("unfolds") or ()), proof_locals=plocs, scopes=scopes,
                       proof_links=tuple(tuple(x) for x in (t.get("proof_locals") or ())) if links and recs is not None else (),
                       stmt_links=tuple(tuple(x) for x in (t.get("stmt_locals") or ())) if links and recs is not None else ())
        if unjudged and n_rows == self.unjudged_record["n_sufficiency_lines"]:
            # a full pass (no `--limit`): every unjudged target must have been a row, by name
            missing = unjudged - seen_unjudged
            if missing:
                raise ValueError(f"{len(missing)} sufficiency.jsonl unjudged targets name no row: "
                                 f"{sorted(missing)[:3]}")
            self.unjudged_record["n_rows_matched"] = len(seen_unjudged)

    def _cst_inputs(self, t: Mapping[str, Any], recs: Sequence[Mapping[str, Any]], r: Mapping[str, Any] | None,
                    known: Iterable[str] | None) -> tuple[tuple, frozenset]:
        """cst2k's proof inputs (its note §6; `tools/measure/cst2k_release.py: proof_inputs` is the
        reference): the binder table, and the namespaces the declaration opens."""
        from scmd.tok.cst.scopes import active_namespaces, inner_opens
        text = t["proof"]
        locs: list = []
        for o in recs:
            if o["t"] == "local" or (o["t"] == "occ" and o.get("prov") == "fvar"):
                locs.append((int(o["s"]), int(o["e"]), text[o["s"]:o["e"]]))
        bound = {"".join(str(p) for _k, p in name) for _s, _e, _i, name, _pr in (r or {}).get("locals") or ()}
        bound |= {b for _a, b in t.get("renamed") or ()}
        locs.extend(sorted(bound))
        _al, _s0, _e0, m, d = self.db.proof_alignment(t)
        cache = getattr(self, "_blanked", None)
        if cache is None or cache[0] != t["module"]:
            chars = list(m["src"])
            for a, b in m["comments"]:
                for q in range(a, min(b, len(chars))):
                    if chars[q] != "\n":
                        chars[q] = " "
            cache = self._blanked = (t["module"], "".join(chars))
        did = d["regions"].get("declId")
        dname = cache[1][did[0]:did[1]].strip() if did else ""
        kn = frozenset(known) if known is not None else None
        ns = active_namespaces(cache[1], d["s"], dname, known=kn) | inner_opens(text, known=kn)
        return tuple(locs), frozenset(ns)


def _jsonl(p: Path):
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            yield json.loads(line)
