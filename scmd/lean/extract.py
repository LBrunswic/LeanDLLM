"""Declaration extraction from the parser's own syntax tree. No regex, no bracket-depth scan.

HOW, AND WHY IT IS NOT A HEURISTIC
──────────────────────────────────
`ReplSession.run_file(infotree="full")` processes a whole `.lean` file in its true prefix environment
and returns a forest of `CommandInfo` roots. Verified against the real REPL at `0cc6026` on
`Mathlib/Logic/Lemmas.lean`: 11 roots with `stx.kind == "Lean.Parser.Command.declaration"` plus 2 with
`"lemma"` — exactly the 13 `theorem`/`lemma` headers in that file. Each root carries the declaration's
exact source range; a `Lean.Parser.Command.declId` child carries the name; and the value node
(`Lean.Parser.Term.byTactic` for a tactic proof) carries the proof range.

So every boundary comes from the parser. The measurement scripts this project inherited used a regex
plus a bracket-depth scan and reached 182,250 of 183,683 headers (99.2%); that figure is a FLOOR this
path must beat, not a target, and it is why `final_budget.py` stays under `tools/measure/` as the
baseline rather than being imported.

NAMES COME FROM THE ELABORATOR, NOT FROM A NAMESPACE STACK
─────────────────────────────────────────────────────────
`declId` gives the name **as written** — `iff_assoc` — while the premise universe is keyed by full
name — `Nat.iff_assoc`. An earlier version of this module reconstructed the prefix by tracking
`namespace`/`section`/`end` as they appeared among the infotree roots. That was **impossible, not
merely fragile**: measured against the real REPL, `end` produces **no `CommandInfo` node at all**, so
the stack pushed and never popped. Every declaration after a file's first `section` would have carried
a wrong full name — silently — and dependency resolution would then have failed on exactly the
declarations written inside a namespace, which is most of mathlib.

The division of labour that replaces it:

  * the **parser** is authoritative for BOUNDARIES — declaration range, value range, tactic spans,
    all from the infotree;
  * the **elaborator** is authoritative for NAMES AND TYPES — `lean_src/DumpModuleDecls.lean` walks
    `env.constants.map₂` (this module's additions) and emits full name, pretty-printed type and
    `DeclarationRanges` per declaration.

They are joined on the **selection range**, which is the name's own position and which both report
identically (verified: `iff_right_comm` at `27:8` from both sides).

`open` directives are still recorded, unused until S3: resolving a bare `succ_le_iff` under `open Nat`
needs them, and re-parsing the file later would be a second source of truth.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator, Sequence

from scmd.lean.repl import ReplResult, ReplSession
from scmd.lean.tactics import LineIndex, Pos, SpanStats, TacticSpan, tactic_spans

#: `stx.kind` values that introduce a declaration. `lemma` is a mathlib macro and reports under its
#: own kind rather than under `Lean.Parser.Command.declaration`, which is exactly the kind of
#: difference a regex over the source would paper over.
DECL_STX_KINDS: frozenset[str] = frozenset({
    "Lean.Parser.Command.declaration", "lemma",
})

#: Declaration keywords we treat as proof-carrying. `example` is excluded: it is anonymous, so it can
#: never be a premise and can never be a TARGET.
THEOREM_KEYWORDS: frozenset[str] = frozenset({"theorem", "lemma"})
_DECL_KEYWORD = re.compile(
    r"\b(theorem|lemma|def|abbrev|instance|structure|class|inductive|opaque|axiom|example)\b")


#: Prefix the Lean snippet puts on each record, so its output can be found in a message body that
#: may also contain unrelated `info` text.
_DUMP_PREFIX = "SCMD_DECL "
_DUMP_DONE = "SCMD_DONE "
_DUMP_SRC = Path(__file__).resolve().parent / "lean_src" / "DumpModuleDecls.lean"


@dataclass(frozen=True)
class ModuleDecl:
    """What the ELABORATOR knows about one declaration: full name, type, and its ranges."""

    full_name: str
    pp_type: str                    # canonical type, pretty-printed. This is `stmt_canonical`'s type.
    is_thm: bool
    has_value: bool
    decl_start: Pos
    decl_end: Pos
    sel: Pos                        # the name's own position — the join key

    @property
    def stmt_canonical(self) -> str:
        """`name : type` as a premise slot should render it (§5.2, F2).

        Not sliced from source: source carries the `theorem` keyword, attributes, docstrings and
        layout, all of which are pure overhead in a 32-token slot and none of which the model needs in
        order to select the premise.
        """
        return f"{self.full_name} : {self.pp_type}"


def dump_module_decls(session: ReplSession, env: int, *,
                      timeout_s: int = 600) -> tuple[list[ModuleDecl], list[str]]:
    """Ask the elaborator for every declaration THIS MODULE added. Returns `(decls, problems)`."""
    code = _DUMP_SRC.read_text(encoding="utf-8")
    r = session.run(code, env=env, timeout_s=timeout_s)
    problems: list[str] = []
    if not r.ok:
        return [], [f"decl dump {r.outcome.value}: {r.error[:200]}"]
    for m in r.errors:
        problems.append(f"decl dump error: {str(m.get('data'))[:200]}")

    out: list[ModuleDecl] = []
    n_declared: int | None = None
    for m in r.messages:
        for line in str(m.get("data") or "").splitlines():
            line = line.strip()
            if line.startswith(_DUMP_DONE):
                try:
                    n_declared = int(line[len(_DUMP_DONE):].strip())
                except ValueError:
                    pass
                continue
            if not line.startswith(_DUMP_PREFIX):
                continue
            try:
                d = json.loads(line[len(_DUMP_PREFIX):])
            except ValueError as exc:
                problems.append(f"unparseable decl record: {exc}")
                continue
            out.append(ModuleDecl(
                full_name=d["name"], pp_type=d["type"], is_thm=bool(d["is_thm"]),
                has_value=bool(d["has_value"]),
                decl_start=Pos(int(d["decl_start_line"]), int(d["decl_start_col"])),
                decl_end=Pos(int(d["decl_end_line"]), int(d["decl_end_col"])),
                sel=Pos(int(d["sel_line"]), int(d["sel_col"]))))
    if n_declared is not None and n_declared != len(out):
        # The snippet counts what it emitted; a mismatch means the message body was truncated, which
        # would silently drop declarations from the corpus.
        problems.append(f"decl dump emitted {n_declared} records but {len(out)} were parsed — "
                        "the REPL message was probably truncated")
    return out, problems


@dataclass(frozen=True)
class Decl:
    """One extracted declaration. Positions are Lean's (1-indexed line, 0-indexed codepoint column)."""

    full_name: str                  # FULL name, from the elaborator
    source_name: str                # as written in `declId`, without the namespace prefix
    pp_type: str                    # pretty-printed type, from the elaborator
    is_thm: bool                    # ConstantInfo.isThm — authoritative, unlike the source keyword
    keyword: str                    # theorem | lemma | def | instance | ...
    stx_kind: str
    module: str
    file: Path
    decl_start: Pos
    decl_end: Pos
    name_pos: Pos | None
    char_start: int
    char_end: int
    stmt_source: str                # signature only, `:=` stripped
    proof_source: str | None        # None when no value node was found (structure, class, axiom)
    value_char_start: int | None
    has_tactic_proof: bool
    opens: tuple[str, ...] = ()     # `open` directives in scope, for S3 name resolution
    spans: tuple[TacticSpan, ...] = field(default_factory=tuple)

    @property
    def stmt_canonical(self) -> str:
        """`name : type` for a premise slot (§5.2, F2). Rendered, never sliced from source."""
        return f"{self.full_name} : {self.pp_type}"

    @property
    def is_theorem(self) -> bool:
        """Is this a training TARGET? The SOURCE keyword decides.

        Not `ConstantInfo.isThm`, which is broader than intended: measured on
        `Mathlib/Algebra/Group/Nat/Defs.lean`, `instance instIsMulTorsionFree : IsMulTorsionFree ℕ`
        reports `isThm = true`, because `IsMulTorsionFree` is a Prop-valued class and so the instance
        genuinely *is* a theorem to the kernel. Including it would put `instance`/`structure` bodies
        into the corpus as targets, and whitepaper §3.2 counts "theorem/lemma headers | 183,683" —
        the source form. `is_thm` is still recorded, and `isThm_disagrees` makes the gap auditable
        rather than invisible.
        """
        return self.keyword in THEOREM_KEYWORDS

    @property
    def isThm_disagrees(self) -> bool:
        """The elaborator and the source keyword classify this differently. Reported per stage."""
        return self.is_thm != (self.keyword in THEOREM_KEYWORDS)

    @property
    def decl_source(self) -> str:
        """The declaration exactly as it appears, statement and proof together."""
        if self.proof_source is None:
            return self.stmt_source
        return f"{self.stmt_source} := {self.proof_source}"

    def to_json(self) -> dict[str, Any]:
        return {
            "full_name": self.full_name, "source_name": self.source_name,
            "pp_type": self.pp_type, "is_thm": self.is_thm,
            "keyword": self.keyword, "stx_kind": self.stx_kind,
            "module": self.module, "file": str(self.file),
            "decl_start": list(self.decl_start), "decl_end": list(self.decl_end),
            "name_pos": list(self.name_pos) if self.name_pos else None,
            "char_start": self.char_start, "char_end": self.char_end,
            "stmt_source": self.stmt_source, "proof_source": self.proof_source,
            "has_tactic_proof": self.has_tactic_proof, "opens": list(self.opens),
            "n_spans": len(self.spans),
        }


@dataclass
class FileExtract:
    path: Path
    module: str
    decls: list[Decl] = field(default_factory=list)
    n_infotree_roots: int = 0
    n_tactics: int = 0
    n_unjoined: int = 0                 # parser roots with no elaborator record
    n_unmatched_elaborator: int = 0     # elaborator records with no parser root (auxiliary consts)
    n_elaborator_decls: int = 0
    span_stats: SpanStats = field(default_factory=SpanStats)
    problems: list[str] = field(default_factory=list)
    ok: bool = True

    @property
    def theorems(self) -> list[Decl]:
        return [d for d in self.decls if d.is_theorem]

    @property
    def parsed_pairs(self) -> list[Decl]:
        """Theorems for which BOTH a statement and a proof were recovered — the §3.2 count."""
        return [d for d in self.theorems if d.proof_source]


def module_name_of(path: Path, mathlib_root: Path | None = None) -> str:
    """`.../Mathlib/Logic/Lemmas.lean` -> `Mathlib.Logic.Lemmas`."""
    p = Path(path).resolve()
    parts = list(p.with_suffix("").parts)
    for anchor in ("Mathlib", "Batteries", "Std", "Aesop", "Qq", "Plausible"):
        if anchor in parts:
            return ".".join(parts[parts.index(anchor):])
    if mathlib_root is not None:
        try:
            return ".".join(p.with_suffix("").relative_to(Path(mathlib_root).resolve()).parts)
        except ValueError:
            pass
    return p.stem


def walk_info(nodes: Sequence[dict[str, Any]], depth: int = 0,
              max_depth: int = 40) -> Iterator[tuple[int, str, str, dict[str, Any], str]]:
    """Depth-first over an infotree, yielding `(depth, info_kind, stx_kind, range, pp)`.

    `max_depth` is a guard, not a limit: mathlib has deeply nested terms and a malformed tree would
    otherwise recurse until the stack dies with a traceback that says nothing useful.
    """
    if depth > max_depth:
        return
    for n in nodes:
        node = n.get("node") or {}
        stx = node.get("stx") or {}
        yield (depth, str(n.get("kind") or ""), str(stx.get("kind") or ""),
               stx.get("range") or {}, str(stx.get("pp") or ""))
        yield from walk_info(n.get("children") or (), depth + 1, max_depth)


def _rng(r: dict[str, Any]) -> tuple[Pos, Pos] | None:
    try:
        return Pos.from_json(r["start"]), Pos.from_json(r["finish"])
    except (KeyError, TypeError, ValueError):
        return None


def _keyword_of(text: str) -> str:
    """The declaration keyword, from the source prefix before the name.

    Modifiers (`@[simp]`, `private`, `protected`, `noncomputable`, `nonrec`, docstrings) precede it, so
    this looks for the first keyword token rather than assuming position zero.
    """
    m = _DECL_KEYWORD.search(text)
    return m.group(1) if m else ""


def extract_from_reply(reply: ReplResult, source: str, path: Path, module: str, *,
                       module_decls: Sequence[ModuleDecl] = (),
                       strict_spans: bool = True) -> FileExtract:
    """The PURE half: everything downstream of the REPL call.

    Split out so `tests/fixtures/corpus_mini/` can carry verbatim replies and exercise the whole
    extractor — namespace tracking, statement/proof splitting, span resolution — in the `cpu` tier
    with no Lean at all.
    """
    out = FileExtract(path=path, module=module)
    idx = LineIndex(source)
    out.n_infotree_roots = len(reply.infotree)
    out.n_tactics = len(reply.tactics)

    all_spans = tactic_spans(reply.tactics, source, index=idx, strict=strict_spans)

    # The join key is the NAME's position, reported identically by the parser (`declId` range start)
    # and the elaborator (`DeclarationRanges.selectionRange.pos`).
    by_sel: dict[Pos, ModuleDecl] = {m.sel: m for m in module_decls}
    matched: set[Pos] = set()
    opens: list[str] = []

    for root in reply.infotree:
        node = root.get("node") or {}
        stx = node.get("stx") or {}
        stx_kind = str(stx.get("kind") or "")
        rr = _rng(stx.get("range") or {})
        if rr is None:
            continue
        start, end = rr
        try:
            a, b = idx.offset(start), idx.offset(end)
        except Exception as exc:  # noqa: BLE001
            out.problems.append(f"root {stx_kind} at {start}: {exc}")
            continue
        text = source[a:b]

        if stx_kind == "Lean.Parser.Command.open":
            m = re.match(r"\s*open\s+(?:scoped\s+)?([^\n]+?)(?:\s+in\b|$)", text)
            if m:
                opens.extend(m.group(1).split())
            continue
        if str(root.get("kind")) != "CommandInfo" or stx_kind not in DECL_STX_KINDS:
            continue

        # ── the declaration's own children: name, and the value node ────────────────────────────
        name_pos: Pos | None = None
        source_name = ""
        value_start: int | None = None
        has_tactic = False
        for _d, _ik, child_kind, child_range, _pp in walk_info(root.get("children") or ()):
            cr = _rng(child_range)
            if cr is None:
                continue
            cs, ce = cr
            try:
                ca, cb = idx.offset(cs), idx.offset(ce)
            except Exception:  # noqa: BLE001
                continue
            if child_kind == "Lean.Parser.Command.declId" and name_pos is None:
                name_pos = cs
                source_name = source[ca:cb].strip()
            # The value node is the descendant whose range ENDS with the declaration and starts
            # latest-but-earliest among those — i.e. the widest node flush against the decl end.
            # `byTactic` is the common case; a term-mode proof is a TermInfo with the same property.
            if cb == b and ca > a:
                if value_start is None or ca < value_start:
                    value_start = ca
            if child_kind == "Lean.Parser.Term.byTactic" and cb == b:
                has_tactic = True
                value_start = ca

        if not source_name:
            out.problems.append(f"declaration at {start} has no declId; skipped")
            continue

        md = by_sel.get(name_pos) if name_pos is not None else None
        if md is None:
            # No elaborator record for this name position. Legitimate for `example` (anonymous) and
            # for declarations a macro expands into something with a different selection range;
            # counted rather than guessed at, because inventing a full name here is exactly the
            # silent-wrong-name failure this design removed.
            out.n_unjoined += 1
            if len(out.problems) < 40:
                out.problems.append(
                    f"no elaborator record at {name_pos} for source name {source_name!r} "
                    f"(kind {stx_kind}); skipped")
            continue
        matched.add(md.sel)
        full_name, pp_type, is_thm = md.full_name, md.pp_type, md.is_thm

        if value_start is not None:
            stmt = source[a:value_start].rstrip()
            if stmt.endswith(":="):
                stmt = stmt[:-2].rstrip()
            proof: str | None = source[value_start:b]
        else:
            stmt, proof = text, None

        spans = tuple(s for s in all_spans
                      if value_start is not None and value_start <= s.char_start and s.char_end <= b)
        out.decls.append(Decl(
            full_name=full_name, source_name=source_name, pp_type=pp_type, is_thm=is_thm,
            keyword=_keyword_of(text), stx_kind=stx_kind, module=module, file=path,
            decl_start=start, decl_end=end, name_pos=name_pos,
            char_start=a, char_end=b, stmt_source=stmt, proof_source=proof,
            value_char_start=value_start, has_tactic_proof=has_tactic,
            opens=tuple(opens), spans=spans))

    out.span_stats.observe(all_spans, source)
    out.n_elaborator_decls = len(module_decls)
    # Elaborator records with no parser root: auxiliary constants (`.eq_def`, equation lemmas,
    # instances generated by `deriving`). Expected and counted, never an error.
    out.n_unmatched_elaborator = len(by_sel) - len(matched)
    return out


def extract_file(path: str | Path, session: ReplSession, *, mathlib_root: Path | None = None,
                 timeout_s: int = 900, strict_spans: bool = True) -> FileExtract:
    """Run one file through the REPL and extract its declarations."""
    p = Path(path)
    source = p.read_text(encoding="utf-8")
    module = module_name_of(p, mathlib_root)
    reply = session.run_file(p, all_tactics=True, infotree="full", timeout_s=timeout_s)
    if not reply.ok:
        out = FileExtract(path=p, module=module, ok=False)
        out.problems.append(f"{reply.outcome.value}: {reply.error[:300]}")
        return out
    mods, dump_problems = ([], []) if reply.env is None else dump_module_decls(session, reply.env)
    out = extract_from_reply(reply, source, p, module, module_decls=mods,
                             strict_spans=strict_spans)
    out.problems.extend(dump_problems)
    # Errors in the file itself are recorded, not fatal: mathlib elaborates clean, so any error here
    # is our own doing (a stale olean, a wrong LEAN_PATH) and must be visible rather than swallowed.
    for m in reply.errors[:5]:
        out.problems.append(f"lean error at {m.get('pos')}: {str(m.get('data'))[:200]}")
    out.ok = not reply.errors
    return out


def reply_to_fixture(reply: ReplResult, source: str) -> dict[str, Any]:
    """The verbatim slice of a REPL reply a committed fixture needs.

    Only `tactics` and `infotree` — the goals and proof states are large and nothing in the extractor
    or the span machinery reads them, so carrying them would bloat `corpus_mini` for no assertion.
    """
    return {"tactics": reply.tactics, "infotree": reply.infotree,
            "n_source_chars": len(source)}


def prune_infotree(infotree: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep only the nodes `extract_from_reply` actually reads. For committed fixtures.

    `infotree: "full"` returns the ENTIRE elaboration tree — every `TermInfo` for every identifier,
    with goals and pretty-printed forms. Measured: the fixture set for 35 modules came to **19.5 MB**,
    which cannot be committed (and `.githooks/pre-commit` rightly refuses it).

    The extractor reads exactly three things from a root's subtree: the root's own `stx.kind` and
    range, the `declId` child, and the value node (the descendant flush against the declaration's
    end). Everything else is inert. Pruning to those keeps the fixture small while leaving
    `extract_from_reply` running on genuinely-shaped input rather than on a pre-digested summary —
    which is the difference between testing the extractor and testing a mock of it.
    """
    def keep_children(children: Sequence[dict[str, Any]], root_finish: dict[str, Any] | None,
                      depth: int = 0) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for c in children:
            stx = (c.get("node") or {}).get("stx") or {}
            kind = str(stx.get("kind") or "")
            rng = stx.get("range") or {}
            flush = bool(root_finish) and rng.get("finish") == root_finish
            wanted = kind == "Lean.Parser.Command.declId" or flush
            kids = keep_children(c.get("children") or (), root_finish, depth + 1) if depth < 12 else []
            if wanted or kids:
                out.append({"kind": c.get("kind"),
                            "node": {"stx": {"kind": kind, "range": rng}},
                            "children": kids})
        return out

    pruned: list[dict[str, Any]] = []
    for root in infotree:
        stx = (root.get("node") or {}).get("stx") or {}
        rng = stx.get("range") or {}
        pruned.append({
            "kind": root.get("kind"),
            "node": {"stx": {"kind": stx.get("kind"), "range": rng,
                             # `pp` is dropped except where the extractor needs text, which it takes
                             # from the source slice instead.
                             }},
            "children": keep_children(root.get("children") or (), rng.get("finish")),
        })
    return pruned
