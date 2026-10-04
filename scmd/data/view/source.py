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
- non-denoting: `label` (a structure-instance field name, or a case alternative's name), `notation`
  (`ℂ`, `∑ i, f i`: syntax the elaborator expanded to the constant), `option` (`set_option` names, and
  a tactic configuration option such as `simp +contextual`), `auxlocal` (a `where` or `let rec`
  helper the proof itself defines). Row 7 also lists `pattern`, `named_arg` and `tactic_arg`.
  `(n := e)` names the callee's binder and a pattern `rfl` is no node, so Lean records no constant
  occurrence for those two.
`option` and `auxlocal` are finer than the draft's list. Both are syntax, and the draft's
non-denoting class covers them.

Two non-denoting shapes look exactly like a term in an `occ` record, and the Lean gold oracle found
both (`scmd/data/view/oracle.py`, the v5d pilot, 2026-10-01). On the pilot's 831 rows, 11 decoded
rows failed to elaborate, and all 11 were one of these:
- A CASE ALTERNATIVE's name (`induction n with | zero => …`). For go-to-definition, `induction` and
  `cases` record the constant `<eliminator namespace>.<alternative>` at the name whenever one exists
  (Lean's `ElimInfo.declName?`, then `addConstInfo`). For `Nat.rec` it is the constructor. For
  `Finsupp.induction` it is the unrelated theorem `Finsupp.single_add`. Either way the name is a
  label: written as a full name, Lean answers "Invalid alternative name". The tactic records give its
  position exactly. Lean wraps each alternative's `| … =>` in a tactic-info node of kind `null`
  (`evalAlt`), so a constant occurrence inside such a span is a label.
- A tactic CONFIGURATION option (`simp +contextual`, `(contextual := true)`). The config elaborator
  records the option's projection (`Lean.Meta.Simp.Config.contextual`) at the option's name. It is
  told apart by its syntax, the bare field name right after `+` or `-` or between `(` and `:=`, AND
  by its constant, which must be a field of a `*Config` structure (`_is_config_option`). The syntax
  alone also matches a simp ERASURE (`simp [-foo]`) and a NEGATION (`-X`, `-I`), and both of those
  denote their constant: read as options, 433 occurrences of 235 real constants were written as text
  in v5d-mathlibonly, and 22 emitted rows lost a constant their kernel proof uses (VIEW-19, the
  2026-10-03 review).
A match pattern's constructor (`| Or.inl h => …`) is still a `term`. It is a real constant
occurrence (`savePatternInfo`), and its full name is a valid pattern, so it decodes and elaborates.
Row 7 lists `pattern` as non-denoting, but nothing in an `occ` record marks a pattern position, so
classifying one needs the elab pass to record the syntactic role. That is owed to scmd-bench.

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
    #: constants a WRITTEN-OUT local notation spells in the proof (`ScmdbTextLayer._written_out`):
    #: the info tree places them over the whole expansion only, so no span can stand for them
    written_out: int = 0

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

    def name_table(self) -> Iterator[tuple[str, str]]: ...

    def declared_ambient(self) -> frozenset[str]: ...


# ---- classification ------------------------------------------------------------------------------

def case_label_spans(text: str, tactics: Sequence[tuple[int, int, str]]) -> list[tuple[int, int]]:
    """The spans of a proof's case alternatives' left-hand sides, `| name x y =>`.

    `induction`/`cases` elaborate each alternative under a tactic-info node whose syntax is the
    `null` node of its left-hand sides and its `=>` (Lean's `evalAlt`). `text` and `tactics` are in
    one coordinate system (the proof's code points, `proof_records_of`)."""
    out = []
    for s, e, kind in tactics:
        if kind != "null":
            continue
        t = text[s:e].strip()
        if t.startswith("|") and t.endswith("=>"):
            out.append((s, e))
    return out


def _is_config_structure(name: str) -> bool:
    """Is `name` a tactic's configuration structure? Every one met is named `…Config`: `Simp.Config`,
    `DSimp.Config`, `Rewrite.Config`, `Push.Config`, `Grind.Config`, `ApplyConfig`, `DecideConfig`,
    `LinarithConfig`, `BacktrackConfig` (all 1,771 configuration items in v5d-mathlibonly's proofs,
    of 10 structures: the review's V-view scan, 2026-10-03)."""
    return name.rpartition(".")[2].endswith("Config")


def _is_config_option(text: str, const_name: str, before: str, after: str) -> bool:
    """A tactic configuration item's option name: `+opt`, `-opt` or `(opt := v)`, naming a field of
    the tactic's configuration structure (the occurrence's text is the field's own name).

    The constant decides as much as the syntax: it must be a field of a `*Config` structure
    (`_is_config_structure`). `-name` is also a simp erasure (`simp [-foo]`) and a negation
    (`Q.comp (-X)`, `-I`), and there the constant is a lemma or a term the proof names, so it denotes.
    The syntax alone fired on 1,323 occurrences in v5d-mathlibonly's `ok` proofs: 890 configuration
    items and 433 real constants (VIEW-19). The structure test separates the two exactly, on all
    2,732 such occurrences of every row status."""
    if not text or "." in text or not const_name.endswith("." + text):
        return False
    if not _is_config_structure(const_name[:-len(text) - 1]):
        return False
    if before[-1:] in ("+", "-") and (len(before) < 2 or before[-2] in " \n([⟨"):
        return True
    return before.rstrip().endswith("(") and after.lstrip().startswith(":=")


def occurrence_kind(o: Mapping[str, Any], const_name: str | None, text: str, *, before: str = "",
                    after: str = "", case_label: bool = False) -> str | None:
    """The reference kind of one reader proof occurrence (`proof_refs_of`), or None when it names no
    constant at all (a local, or a definition site).

    `const_name` is the constant's name as Lean prints it, and `text` the occurrence's text in the
    proof. They separate a plain identifier (`term`: the name, or a dotted suffix of it that an
    `open` or the current namespace shortens) from one reached through an alias (`alias`). `before`
    and `after` are the proof's text around the occurrence. `case_label` says the occurrence lies in
    a case alternative's left-hand side (`case_label_spans`). Both serve the two non-denoting shapes
    the module docstring describes. A `syntax` occurrence (an identifier Lean records no reference
    for, which scmd-bench resolved with Lean's resolver: GAP-M2-036) is read as a `term` one."""
    if "const" not in o or o.get("binder"):
        return None
    prov = o.get("prov")
    if prov == "field":
        return "label"
    if prov == "option":
        return "option"
    if prov == "auxlocal":
        return "auxlocal"
    if prov not in ("term", "syntax"):
        return None                               # `docelab`: inside a docstring, never in the text
    if not o.get("original"):
        return "notation"                         # a macro or notation made it: it spans syntax
    if case_label:
        return "label"                            # `| zero =>`: an alternative's name, never a term
    if const_name is not None and _is_config_option(text, const_name, before, after):
        return "option"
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

    def name_table(self) -> Iterator[tuple[str, str]]:
        """Every constant's printed name with its module: what a lexical check resolves a name in."""
        for i in range(len(self.db.constants)):
            yield self.name(i), self.db.constants[i]["module"]

    def declared_ambient(self) -> frozenset[str]:
        """The database's declared ambient constants (Article 2(a)2): none, under the constitution."""
        return frozenset((self.db.manifest.get("boundary") or {}).get("ambient_constants") or ())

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

    def _written_out(self, t: Mapping[str, Any], recs: Sequence[Mapping[str, Any]]) -> int:
        """How many constants a written-out local notation spells in row `t`'s proof with no reference
        span of their own.

        The elab pass writes a nullary local notation out as `(rhs)` where the standalone row needs
        it (scmd-bench 5b6ac22). The rhs is the notation's own text, so it can spell a constant
        (`local notation "q" => Fintype.card K` gives `(Fintype.card x₀)`). The module's elaboration
        records that constant through the macro: a synthetic occurrence whose syntax is an
        identifier, under the module's private notation, spanning the whole expansion.

        Since scmd-bench 6810eb9, the row check's own references to the written-out text come with
        the row (`row_refs`). The reader places those inside a written-out notation (`"row": true`),
        each at exactly the identifier Lean recorded, so a constant with such a reference inside its
        expansion is not counted. A database built before has none, and every such constant counts:
        three rows of the compliance subset's view had one, and the gold oracle flagged each as an
        unpointed reference."""
        al, s, e, m, d = self.db.proof_alignment(t)
        holes = set(al.holes)
        spans = {(al.pos(a - s), al.pos(b - s)) for a, b in m["notation"].get(d["cmd"], ())
                 if s <= a and b <= e and (a - s, b - s) in holes}
        covered = {(o["const"], x, y) for o in recs if o.get("row") and "const" in o
                   for x, y in spans if x <= o["s"] and o["e"] <= y}
        return sum(1 for o in recs if o["t"] == "occ" and "const" in o and not o.get("original")
                   and o.get("kind") == "ident" and str(o.get("macro", "")).startswith("_private.")
                   and (o["s"], o["e"]) in spans and (o["const"], o["s"], o["e"]) not in covered)

    def _proof(self, t: Mapping[str, Any], recs: Sequence[Mapping[str, Any]] | None = None
               ) -> tuple[TextWithRefs | None, tuple]:
        if recs is None:
            recs = self.db.proof_records_of(t, ("occ", "tactic"))
        if recs is None:
            return None, ()
        text = t["proof"]
        refs = []
        tactics = [(o["s"], o["e"], str(o.get("kind", ""))) for o in recs if o["t"] == "tactic"]
        alts = case_label_spans(text, tactics)
        for o in recs:
            # an option's name is recorded with `const: null` when no constant of the database
            # declares it (Mathlib's `set_option backward.isDefEq.respectTransparency false in`
            # inside a proof: 10,922 such occurrences over 2,621 modules of v5d-mathlibonly)
            if o["t"] == "tactic" or o.get("const") is None:
                continue
            s, e = o["s"], o["e"]
            k = occurrence_kind(o, self.name(o["const"]), text[s:e], before=text[max(0, s - 2):s],
                                after=text[e:e + 4], case_label=any(a <= s and e <= b for a, b in alts))
            if k is not None:
                refs.append(Ref(o["s"], o["e"], int(o["const"]), k))
        return (TextWithRefs(text, tuple(sorted(refs, key=lambda r: (r.start, -r.end)))),
                tuple(sorted(tactics)))

    def rows(self) -> Iterator[DbRow]:
        for i, (k, t) in enumerate(zip(self.db.rows(), self.db.text_rows())):
            if t["row"] != i or t["c"] != k["const"]:
                raise ValueError(f"text row {i} is not aligned with its kernel row")
            recs = self.db.proof_records_of(t, ("occ", "tactic")) if t["status"] == "ok" else None
            proof, tactics = self._proof(t, recs) if recs is not None else (None, ())
            wo = self._written_out(t, recs) if recs is not None else 0
            yield DbRow(row=i, const_id=k["const"], module=t["module"], status=t["status"],
                        statement=self._statement(t), proof=proof,
                        premises=tuple(k.get("premises") or ()),
                        references=tuple(tuple(x) for x in (k.get("references") or ())),
                        tactics=tactics, written_out=wo)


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

    def name_table(self) -> Iterator[tuple[str, str]]:
        for c in self._consts.values():
            yield c["name"], c.get("module", "")

    def declared_ambient(self) -> frozenset[str]:
        return frozenset(self.doc.get("declared_ambient") or ())

    def constant_ids(self) -> list[int]:
        return sorted(self._consts)

    def rows(self) -> Iterator[DbRow]:
        for r in self.doc["rows"]:
            yield DbRow(row=int(r["row"]), const_id=int(r["const_id"]), module=r.get("module", ""),
                        status=r.get("status", "ok"),
                        statement=_fixture_text(r["statement"]) if r.get("statement") else None,
                        proof=_fixture_text(r["proof"]) if r.get("proof") else None,
                        premises=tuple(r.get("premises") or ()),
                        references=tuple(tuple(x) for x in (r.get("references") or ())),
                        tactics=tuple((int(a), int(b), str(k)) for a, b, k in (r.get("tactics") or ())),
                        written_out=int(r.get("written_out", 0)))


def _fixture_text(t: Mapping[str, Any]) -> TextWithRefs:
    return TextWithRefs(t["text"], tuple(Ref(int(a), int(b), int(c), str(k)) for a, b, c, k in t["refs"]))


def check_refs(t: TextWithRefs, known: Sequence[int] | None = None) -> list[str]:
    """Row 7's span well-formedness on one text (NC-12), by the constitution's own check
    (`scmd.data.compliance.reference_violations`): every span inside the text, non-empty, of a known
    kind, naming a known constant when `known` is given, and no two DENOTING spans overlapping."""
    from scmd.data.compliance import reference_violations
    return reference_violations(t.text, t.refs, known)
