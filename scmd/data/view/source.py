"""A v5d database as a view reads it: rows of TEXT whose every constant occurrence is a typed REFERENCE.

The database is scmd-bench's (`scmdb/4` with a text layer), read through the vendored one-file reader
(`scmd/data/vendor/scmdb_reader.py`, pinned in `SCMDB_READER.json`). Nothing here matches text to
find a constant. A statement's references are its render's spans, which the delaborator tagged with
a declaration id. A proof's are the elaborator's info-tree occurrences, which the reader moves into
the proof's own coordinates. That is the whole difference from corpus_v5c: v5c found references by
re-matching names in text (`scmd/tok/align.py` `dep_occurrences`), and 60,675 of its pointers came
from that fallback.

REFERENCE KINDS (amendment row 7's draft, Definitions). A span either DENOTES a constant, so a view
must write it as one reference token, or it is syntax and stays text:
- denoting: `term` (an identifier naming the constant), `field_notation` (`h.trans`: the `trans`
  piece), `leading_dot` (`.mk`), `alias` (an identifier the constant is reached through by an
  `export` or alias, so its text is not the constant's own name);
- non-denoting: `label` (a structure-instance field name), `notation` (`ℂ`, `∑ i, f i`: syntax the
  elaborator expanded to the constant), `option` (`set_option` names), `auxlocal` (a `where` or
  `let rec` helper the proof itself defines). Row 7 also lists `pattern`, `named_arg` and `tactic_arg`.
  Lean's info trees record no constant occurrence for those (`(n := e)` names the callee's binder; a
  pattern `rfl` is no node), so none reaches this module, and the kinds exist only to say so.
`option` and `auxlocal` are finer than the draft's list. Both are syntax, and the draft's
non-denoting class covers them.

A row without proof text (`not_written` twins, `refused`, `elab_failed`, `not_elaborated`) is
yielded with `proof=None`, and the view's accounting counts it. It is never dropped here.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator, Mapping, Protocol, Sequence

DENOTING: frozenset[str] = frozenset({"term", "field_notation", "leading_dot", "alias"})
NON_DENOTING: frozenset[str] = frozenset({"label", "notation", "option", "auxlocal",
                                          "pattern", "named_arg", "tactic_arg"})

#: The render statuses a database counts as faithful (scmd-bench docs/FORMAT.md, "Renders").
ACCEPTED: frozenset[str] = frozenset({"exact", "alpha", "alpha_norm", "alpha_univ", "alpha_aux",
                                      "defeq_inst"})

#: An `occ` record's syntax kind for the two shapes that are not a plain identifier.
_FIELD_PIECE = "Lean.Parser.Term.identProj"
_LEADING_DOT = "Lean.Parser.Term.dotIdent"


@dataclass(frozen=True)
class Ref:
    """One reference span `[start, end)` of a text, in code points, naming `const_id` as `kind`."""

    start: int
    end: int
    const_id: int
    kind: str

    @property
    def denotes(self) -> bool:
        return self.kind in DENOTING


@dataclass(frozen=True)
class TextWithRefs:
    text: str
    refs: tuple[Ref, ...]

    def denoting(self) -> tuple[Ref, ...]:
        return tuple(r for r in self.refs if r.denotes)


@dataclass(frozen=True)
class DbRow:
    """One database row: a target theorem, its text and its kernel facts.

    `premises`/`references` are the kernel row's (premise rule v2: every constant the proof TERM
    reaches, `(const_id, role, side)`); `statement`/`proof` are the TEXT the model reads. The two
    differ by design. A `simp` proof reaches lemmas its text never names, and a view decides which
    of them BASE must carry."""

    row: int
    const_id: int
    module: str
    status: str
    statement: TextWithRefs | None
    proof: TextWithRefs | None
    premises: tuple[int, ...]
    references: tuple[tuple[int, str, int], ...]
    #: the proof's tactic records `(start, end, syntax kind)`, in the proof's code points
    tactics: tuple[tuple[int, int, str], ...] = ()

    def depth1(self) -> frozenset[int]:
        """The constants the row's TEXT denotes: every denoting reference of its statement and proof,
        the target itself excepted (a recursive proof names its own theorem)."""
        out = set()
        for t in (self.statement, self.proof):
            if t is not None:
                out.update(r.const_id for r in t.refs if r.denotes)
        out.discard(self.const_id)
        return frozenset(out)


@dataclass(frozen=True)
class Constant:
    const_id: int
    name: str
    kind: str
    module: str
    role: str


class TextLayer(Protocol):
    """What a view builder reads. `ScmdbTextLayer` is a real database; `FixtureLayer` a hand-built one."""

    @property
    def database_id(self) -> str: ...

    def rows(self) -> Iterator[DbRow]: ...

    def constant(self, const_id: int) -> Constant: ...

    def signature(self, const_id: int) -> TextWithRefs | None: ...

    def all_names(self) -> Iterator[str]: ...


# ---- classification ------------------------------------------------------------------------------

def occurrence_kind(o: Mapping[str, Any], const_name: str | None, text: str) -> str | None:
    """The reference kind of one reader proof occurrence (`proof_refs_of`), or None when it names no
    constant at all (a local, or a definition site).

    `const_name` is the constant's name as Lean prints it, and `text` the occurrence's text in the
    proof. They separate a plain identifier (`term`: the name, or a dotted suffix of it that an
    `open` or the current namespace shortens) from one reached through an alias (`alias`)."""
    if "const" not in o or o.get("binder"):
        return None
    prov = o.get("prov")
    if prov == "field":
        return "label"
    if prov == "option":
        return "option"
    if prov == "auxlocal":
        return "auxlocal"
    if prov != "term":
        return None                               # `docelab`: inside a docstring, never in the text
    if not o.get("original"):
        return "notation"                         # a macro or notation made it: it spans syntax
    kind = o.get("kind")
    if kind == _FIELD_PIECE:
        return "field_notation"
    if kind == _LEADING_DOT:
        return "leading_dot"
    if kind != "ident":
        return "notation"                         # a notation atom (`ℂ`, `𝓞`) the elaborator expanded
    if const_name is None:
        return "term"
    t = text[1:] if text.startswith("@") else text
    t = t.split(".{")[0]
    if t == const_name or const_name.endswith("." + t) or t.startswith("_root_."):
        return "term"
    return "alias"


def span_kind(kind: str) -> str | None:
    """The reference kind of one render span (`statement_refs_of`)."""
    if kind in ("head", "head_abbrev"):
        return "term"
    if kind == "notation":
        return "notation"
    if kind == "label":
        return "label"
    return None


# ---- the real database ---------------------------------------------------------------------------

def _reader():
    from scmd.data.vendor import scmdb_reader
    return scmdb_reader


class ScmdbTextLayer:
    """A released v5d database (or a build's `database-*` directory) through the vendored reader."""

    def __init__(self, path: str | Path, expect_database_id: str | None = None):
        R = _reader()
        self.db = R.Database(path)
        if self.db.manifest.get("format") != "scmdb/4" or not self.db.has_text:
            raise ValueError(f"{path}: not a scmdb/4 database with a text layer")
        if expect_database_id is not None and self.db.database_id != expect_database_id:
            raise ValueError(f"{path}: database_id {self.db.database_id[:16]} is not the pinned "
                             f"{expect_database_id[:16]} (a view refuses every database but its own)")
        self._names: dict[int, str] = {}

    @property
    def database_id(self) -> str:
        return self.db.database_id

    def name(self, const_id: int) -> str:
        n = self._names.get(const_id)
        if n is None:
            R = _reader()
            c = self.db.constants[const_id]
            n = self._names[const_id] = R.display_parts(R.user_parts(self.db.parts(c["name"])))
        return n

    def constant(self, const_id: int) -> Constant:
        c = self.db.constants[const_id]
        return Constant(const_id, self.name(const_id), c["kind"], c["module"], self.db.role(c))

    def all_names(self) -> Iterator[str]:
        """Every constant's name as Lean prints it: the table a slot name must never collide with."""
        for i in range(len(self.db.constants)):
            yield self.name(i)

    def signature(self, const_id: int) -> TextWithRefs | None:
        """The constant's slot text: its `sig` render, or else its `stmt` render (a theorem its
        module's source writes has only that one), when the render was accepted. None otherwise."""
        for form in ("sig", "stmt"):
            r = self.db.render(const_id, form)
            if r is not None:
                if r.get("text") is None or r.get("status") not in ACCEPTED:
                    return None
                return _render_refs(r)
        return None

    def _statement(self, t: Mapping[str, Any]) -> TextWithRefs | None:
        r = self.db.render(t["c"], t["stmt"]) if t.get("stmt") else None
        return None if r is None or r.get("text") is None else _render_refs(r)

    def _proof(self, t: Mapping[str, Any]) -> tuple[TextWithRefs | None, tuple]:
        recs = self.db.proof_records_of(t, ("occ", "tactic"))
        if recs is None:
            return None, ()
        text = t["proof"]
        refs, tactics = [], []
        for o in recs:
            if o["t"] == "tactic":
                tactics.append((o["s"], o["e"], str(o.get("kind", ""))))
                continue
            if "const" not in o:
                continue
            k = occurrence_kind(o, self.name(o["const"]), text[o["s"]:o["e"]])
            if k is not None:
                refs.append(Ref(o["s"], o["e"], int(o["const"]), k))
        return (TextWithRefs(text, tuple(sorted(refs, key=lambda r: (r.start, -r.end)))),
                tuple(sorted(tactics)))

    def rows(self) -> Iterator[DbRow]:
        for i, (k, t) in enumerate(zip(self.db.rows(), self.db.text_rows())):
            if t["row"] != i or t["c"] != k["const"]:
                raise ValueError(f"text row {i} is not aligned with its kernel row")
            proof, tactics = self._proof(t) if t["status"] == "ok" else (None, ())
            yield DbRow(row=i, const_id=k["const"], module=t["module"], status=t["status"],
                        statement=self._statement(t), proof=proof,
                        premises=tuple(k.get("premises") or ()),
                        references=tuple(tuple(x) for x in (k.get("references") or ())),
                        tactics=tactics)


def _render_refs(r: Mapping[str, Any]) -> TextWithRefs:
    refs = []
    for s, e, kind, c, _ in r["spans"]:
        k = span_kind(kind)
        if c is not None and k is not None:
            refs.append(Ref(s, e, int(c), k))
    return TextWithRefs(r["text"], tuple(sorted(refs, key=lambda x: (x.start, -x.end))))


# ---- a hand-built database, for tests --------------------------------------------------------------

class FixtureLayer:
    """A database written by hand as JSON:
    `{"database_id", "constants": {id: {name, kind, module, role, sig?: {text, refs}}},
      "rows": [{row, const_id, module, status, statement?, proof?, premises, references, tactics?}]}`,
    where a text is `{"text": str, "refs": [[start, end, const_id, kind], ...]}`."""

    def __init__(self, doc: Mapping[str, Any] | str | Path):
        if not isinstance(doc, Mapping):
            doc = json.loads(Path(doc).read_text(encoding="utf-8"))
        self.doc = doc
        self._consts = {int(k): v for k, v in doc["constants"].items()}

    @property
    def database_id(self) -> str:
        return str(self.doc["database_id"])

    def constant(self, const_id: int) -> Constant:
        c = self._consts[const_id]
        return Constant(const_id, c["name"], c.get("kind", "thm"), c.get("module", ""), c.get("role", "premise"))

    def signature(self, const_id: int) -> TextWithRefs | None:
        s = self._consts[const_id].get("sig")
        return None if s is None else _fixture_text(s)

    def all_names(self) -> Iterator[str]:
        for c in self._consts.values():
            yield c["name"]

    def rows(self) -> Iterator[DbRow]:
        for r in self.doc["rows"]:
            yield DbRow(row=int(r["row"]), const_id=int(r["const_id"]), module=r.get("module", ""),
                        status=r.get("status", "ok"),
                        statement=_fixture_text(r["statement"]) if r.get("statement") else None,
                        proof=_fixture_text(r["proof"]) if r.get("proof") else None,
                        premises=tuple(r.get("premises") or ()),
                        references=tuple(tuple(x) for x in (r.get("references") or ())),
                        tactics=tuple((int(a), int(b), str(k)) for a, b, k in (r.get("tactics") or ())))


def _fixture_text(t: Mapping[str, Any]) -> TextWithRefs:
    return TextWithRefs(t["text"], tuple(Ref(int(a), int(b), int(c), str(k)) for a, b, c, k in t["refs"]))


def check_refs(t: TextWithRefs, known: Sequence[int] | None = None) -> list[str]:
    """Row 7's span well-formedness on one text (NC-12): every span inside the text, non-empty, of a
    known kind, naming a known constant when `known` is given, and no two DENOTING spans overlapping.
    A notation span may contain denoting ones (`∑ i, f i` around `f`), so only denoting pairs count."""
    bad = []
    ids = None if known is None else set(known)
    for r in t.refs:
        if not 0 <= r.start < r.end <= len(t.text):
            bad.append(f"span [{r.start}, {r.end}) outside a text of {len(t.text)}")
        if r.kind not in DENOTING | NON_DENOTING:
            bad.append(f"unknown kind {r.kind!r}")
        if ids is not None and r.const_id not in ids:
            bad.append(f"unknown constant {r.const_id}")
    den = sorted((r for r in t.refs if r.denotes), key=lambda r: (r.start, r.end))
    for a, b in zip(den, den[1:]):
        if b.start < a.end:
            bad.append(f"denoting spans overlap: [{a.start}, {a.end}) and [{b.start}, {b.end})")
    return bad
