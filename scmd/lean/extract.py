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
from typing import Any, Callable, Final, Iterator, Sequence

from scmd.lean.repl import ReplResult, ReplSession
from scmd.lean.tactics import LineIndex, Pos, SpanStats, TacticSpan, tactic_spans

#: `stx.kind` values that introduce a declaration. `lemma` is a mathlib macro and reports under its
#: own kind rather than under `Lean.Parser.Command.declaration`, which is exactly the kind of
#: difference a regex over the source would paper over.
DECL_STX_KINDS: frozenset[str] = frozenset({
    "Lean.Parser.Command.declaration", "lemma",
})

#: Command wrappers that PRECEDE a declaration and nest it rather than sitting beside it:
#: `set_option ... in`, `open ... in`, `variable ... in`, `attribute ... in`. The infotree root is the
#: wrapper, and the real declaration is a `CommandInfo` one `MacroExpansionInfo` level below it.
#:
#: Treating only ROOT kinds as declarations lost **9,636 theorem/lemma headers corpus-wide — 5.2% of
#: §3.2's 183,683** — and that is why the loss was invisible for so long: it was spread over 2,855
#: files at a mean of 3.4 headers each, so no single file looked wrong. Measured on
#: `Mathlib/CategoryTheory/Shift/Basic.lean`, 42 of 149 roots are `in` wrappers and the file reported
#: 20 headers against a source count of 56.
DECL_WRAPPER_KINDS: frozenset[str] = frozenset({"Lean.Parser.Command.in"})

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
#: The fallback dump, for a module whose OWN environment cannot run a metaprogram. See that file's
#: header for the measurement; the short version is that a module not reaching `Lean` has no
#: `Lean.CoreM` — and no `Lean.Environment.const2ModIdx` either, so no amount of qualifying helps.
_DUMP_IMPORTED_SRC = Path(__file__).resolve().parent / "lean_src" / "DumpImportedModuleDecls.lean"
#: Marks a problem line that records a RECOVERY rather than a failure. The line is kept — a summary
#: showing only the recovery cannot tell a repaired module from one that never needed repairing —
#: but `ok` must not read it as a defect, or 376 repaired modules report as 376 broken ones.
DUMP_RECOVERED = "decl dump recovered via import path"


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
    #: `private`, with `full_name` already the user-facing name rather than
    #: `_private.<Module>.0.<name>`. A private theorem is a legitimate TARGET — 1,550 of them in
    #: mathlib, 0.84% of §3.2's headers — but never a premise, because no other module can cite it.
    is_private: bool = False

    @property
    def stmt_canonical(self) -> str:
        """`name : type` as a premise slot should render it (§5.2, F2).

        Not sliced from source: source carries the `theorem` keyword, attributes, docstrings and
        layout, all of which are pure overhead in a 32-token slot and none of which the model needs in
        order to select the premise.
        """
        return f"{self.full_name} : {self.pp_type}"


def dump_module_decls(session: ReplSession, env: int, *, module: str | None = None,
                      timeout_s: int = 600) -> tuple[list[ModuleDecl], list[str]]:
    """Ask the elaborator for every declaration THIS MODULE added. Returns `(decls, problems)`.

    Falls back to `DumpImportedModuleDecls.lean` when the module's own environment cannot run the
    snippet at all. THE FALLBACK IS NOT A RETRY OF THE SAME THING: it builds a fresh
    `import Lean` + `import <module>` environment and selects by module index, because the primary
    path's failure is that the environment contains no `Lean.*` whatever — measured on node1
    2026-08-15, `Lean.CoreM` and `Lean.Environment.const2ModIdx` are both "Unknown identifier" in the
    environment of `Batteries.Control.AlternativeMonad`.

    **The trigger is "produced nothing AND complained", never "produced nothing".** A module whose
    body is `import`s and re-exports legitimately adds no declaration and must not pay for a second
    environment; the same distinction `zero_yield` draws one layer up. So a clean empty module takes
    the cheap path and a broken one takes the expensive one, which is the only ordering that does not
    make the common case pay for the rare one.
    """
    out, problems, n_declared = _run_decl_dump(session, _DUMP_SRC.read_text(encoding="utf-8"),
                                               env, timeout_s=timeout_s)
    if not out and problems and module:
        recovered, fb_problems = _dump_via_import(session, module, timeout_s=timeout_s)
        if recovered:
            # The original complaint is KEPT. It is the evidence that this module took the fallback,
            # and a summary that shows only the recovery cannot tell a repaired module from one that
            # never needed repairing.
            return recovered, [f"{DUMP_RECOVERED} ({len(recovered)} decls) "
                               f"after: {problems[0][:160]}"]
        problems = problems + fb_problems
    if n_declared is not None and n_declared != len(out):
        # The snippet counts what it emitted; a mismatch means the message body was truncated, which
        # would silently drop declarations from the corpus.
        problems.append(f"decl dump emitted {n_declared} records but {len(out)} were parsed — "
                        "the REPL message was probably truncated")
    return out, problems


def _dump_via_import(session: ReplSession, module: str, *,
                     timeout_s: int) -> tuple[list[ModuleDecl], list[str]]:
    """Re-ask for `module`'s declarations from an `import Lean` + `import <module>` environment."""
    r = session.header_env(f"import Lean\nimport {module}", timeout_s=timeout_s)
    if not r.ok or r.env is None:
        return [], [f"decl dump fallback header failed: {r.error[:200]}"]
    code = _DUMP_IMPORTED_SRC.read_text(encoding="utf-8").replace("{MODULE}", module)
    out, problems, _ = _run_decl_dump(session, code, r.env, timeout_s=timeout_s)
    return out, [f"decl dump fallback: {p}" for p in problems]


def _run_decl_dump(session: ReplSession, code: str, env: int, *,
                   timeout_s: int) -> tuple[list[ModuleDecl], list[str], int | None]:
    """Send one dump snippet and parse its `SCMD_DECL` / `SCMD_DONE` lines."""
    r = session.run(code, env=env, timeout_s=timeout_s)
    problems: list[str] = []
    if not r.ok:
        return [], [f"decl dump {r.outcome.value}: {r.error[:200]}"], None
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
                has_value=bool(d["has_value"]), is_private=bool(d.get("is_private")),
                decl_start=Pos(int(d["decl_start_line"]), int(d["decl_start_col"])),
                decl_end=Pos(int(d["decl_end_line"]), int(d["decl_end_col"])),
                sel=Pos(int(d["sel_line"]), int(d["sel_col"]))))
    return out, problems, n_declared


@dataclass(frozen=True)
class Decl:
    """One extracted declaration. Positions are Lean's (1-indexed line, 0-indexed codepoint column)."""

    full_name: str                  # FULL name, from the elaborator
    source_name: str                # as written in `declId`, without the namespace prefix
    pp_type: str                    # pretty-printed type, from the elaborator
    is_thm: bool                    # ConstantInfo.isThm — authoritative, unlike the source keyword
    is_private: bool                # `private`: a valid TARGET, never a premise (no other module
                                    # can cite it). Recorded so §7 can exclude it from `BASE`.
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
    #: `set_option ... in` / `open ... in` / `variable ... in` preceding this declaration, verbatim.
    #: Empty for the common case. Load-bearing for S3's verifier: a proof that only elaborates
    #: under `set_option maxHeartbeats 400000 in` does not verify without its prefix.
    prefix_source: str = ""
    #: The text between `stmt_source` and `proof_source`, verbatim — usually ` := `, but `=>` or
    #: `<|` when the value node sits under an arrow or an operator. `stmt_source + value_sep +
    #: proof_source` reproduces the declaration byte for byte.
    value_sep: str = " := "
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
            "pp_type": self.pp_type, "is_thm": self.is_thm, "is_private": self.is_private,
            "keyword": self.keyword, "stx_kind": self.stx_kind,
            "module": self.module, "file": str(self.file),
            "decl_start": list(self.decl_start), "decl_end": list(self.decl_end),
            "name_pos": list(self.name_pos) if self.name_pos else None,
            "char_start": self.char_start, "char_end": self.char_end,
            "stmt_source": self.stmt_source, "proof_source": self.proof_source,
            "has_tactic_proof": self.has_tactic_proof, "opens": list(self.opens),
            "prefix_source": self.prefix_source, "value_sep": self.value_sep,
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
    # ── PRE-JOIN parser counts. §3.2's "theorem/lemma headers | 183,683" is a property of the
    # SOURCE as the parser reads it, so it must not depend on the elaborator join succeeding: a file
    # whose `#eval` decl dump fails would otherwise report zero headers and silently deflate the
    # corpus-wide figure by a whole module. `n_theorem_headers - n_unjoined_theorem` is what
    # survives into `decls`, and both halves are reported.
    n_decl_roots: int = 0               # CommandInfo roots of a declaration kind, joined or not
    n_theorem_headers: int = 0          # of those, source keyword `theorem` or `lemma`
    n_unjoined_theorem: int = 0         # theorem/lemma headers that found no elaborator record
    n_unjoined_private: int = 0         # of those, `private` — the elaborator hides them as internal
    n_example: int = 0                  # anonymous `example` commands: never a premise, never a TARGET
    n_wrapped_decls: int = 0            # declarations reached by unwrapping a `... in` command
    n_no_declid: int = 0                # declaration roots with no `declId` child
    keyword_counts: dict[str, int] = field(default_factory=dict)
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

    @property
    def elaborated_pairs(self) -> list[Decl]:
        """`is_thm ∧ proof_source` — the ELABORATOR's population, a superset of `parsed_pairs`.

        The corpus build has always selected on this (`scmd.tok.corpus.iter_blocks`) while the
        dependency extraction selected on `parsed_pairs`, and nothing named the difference: 14,025
        blocks over corpus_v2 reached the builder with no `deps.jsonl` row and shipped as zero-gold
        rows whose proofs still cite real premises (GAP-RUNS-009). This property exists so the two
        consumers can be pointed at ONE definition instead of spelling the predicate twice — the
        WR-21 lesson, applied to the thing that produced the gap.

        The extra members are `instance` declarations of Prop-valued classes plus one empty-keyword
        block. `is_theorem`'s docstring explains why they are NOT `parsed_pairs`, and that reasoning
        is unchanged: this is a second, named population, not a redefinition of the first.

        THE UNION IS LOAD-BEARING AND IT WAS `is_thm` ALONE UNTIL S32, WHICH MADE THIS DOCSTRING
        FALSE. `parsed_pairs` selects on the SOURCE KEYWORD (`is_theorem`) and this selected on the
        ELABORATOR (`ConstantInfo.isThm`) — and those disagree in BOTH directions, which this file
        already knows: `isThm_disagrees` is `is_thm != (keyword in THEOREM_KEYWORDS)`. So a
        declaration written `theorem` or `lemma` whose `isThm` is False was in `parsed_pairs` and
        NOT here, and "widening" the population SILENTLY DROPPED it.

        Measured by `tools/corpus/deps_population_control.py` over the whole corpus_v4 sweep
        (2026-08-23): **8 declarations lost** out of 245,259 shared — 5 `Mertens.E*` in
        `primenumbertheoremand`, 2 `SSet.Quasicategory₂.*` in `infinitycosmos`, and mathlib's
        `expandLemma`; every one `keyword theorem|lemma, is_thm False, proof_source present`. A
        re-run of one affected source reproduced the loss exactly, so it is systematic and not
        GAP-M1-013's non-determinism.

        The union restores the property the name and the docstring both promise, and the
        pre-registered control assumes: **a widened population is purely additive**.
        `test_elaborated_pairs_is_really_a_superset_of_parsed_pairs` is what holds it.
        """
        return [d for d in self.decls if (d.is_thm or d.is_theorem) and d.proof_source]


#: The two populations by name, so a caller states which one it means and a reader can find both.
#:
#: `"source_keyword"` is `parsed_pairs` and is the DEFAULT everywhere, because it is what `deps_v3`,
#: `tests/fixtures/gold_oracle.jsonl` and every committed S2/S3 figure were measured over.
#: `"elaborator"` is `elaborated_pairs` — GAP-RUNS-009's repair, which widens the extraction to the
#: population the corpus build was already using rather than narrowing the corpus to match.
TARGET_POPULATIONS: Final[dict[str, Callable[[FileExtract], list[Decl]]]] = {
    "source_keyword": lambda ex: ex.parsed_pairs,
    "elaborator": lambda ex: ex.elaborated_pairs,
}
DEFAULT_TARGET_POPULATION: Final[str] = "source_keyword"


def target_blocks(ex: FileExtract, population: str = DEFAULT_TARGET_POPULATION) -> list[Decl]:
    """The declarations one pass treats as TARGETs. An unknown name is a hard error, not a default.

    Silently falling back would reproduce this gap's failure mode one level up — a pass that
    believes it widened the population and did not.
    """
    try:
        select = TARGET_POPULATIONS[population]
    except KeyError:
        raise ValueError(
            f"unknown target population {population!r}; expected one of "
            f"{sorted(TARGET_POPULATIONS)}") from None
    return select(ex)


#: Module-tree roots for the packages of the pinned workspace, tried when no source list is given.
#: A CLOSED, HAND-WRITTEN ENUMERATION and that is the problem with it: the workspace also contains
#: `SLT`, `Cli`, `ProofWidgets`, `ImportGraph` and `LeanSearchClient`, none of which is here, and a
#: path it cannot anchor falls through to `p.stem` — a BARE FILENAME with no namespace, which is a
#: plausible-looking module name that resolves to nothing. It is kept only because every record in
#: `extract_v2/records.jsonl` was written through it, so changing what it returns for a mathlib path
#: would move artifacts `[S20]` asserts cannot move. `sources` is the way out: see below.
_LEGACY_ANCHORS: Final[tuple[str, ...]] = ("Mathlib", "Batteries", "Std", "Aesop", "Qq", "Plausible")


def module_name_of(path: Path, mathlib_root: Path | None = None, *,
                   sources: Sequence[Any] = ()) -> str:
    """`.../Mathlib/Logic/Lemmas.lean` -> `Mathlib.Logic.Lemmas`.

    WITH `sources`, THE ANSWER COMES FROM THE CONFIGURED PACKAGE ROOTS AND NOT FROM A NAME LIST.
    A `CorpusSource` knows its `package_root` and its `subdir`, so the module name is just the path
    relative to that root — which is correct for every package by construction, including the ones
    whose directory differs in case from their lake package name (`batteries` ships `Batteries/`,
    `proofwidgets` ships `ProofWidgets/`). Roots are tried longest-first so a package vendored
    underneath another does not get claimed by the outer one.

    WITHOUT `sources` the behaviour is byte-identical to what it has always been, which is why this
    lands inert: every existing call site passes no sources and gets the legacy anchor walk.
    """
    p = Path(path).resolve()
    for s in sorted(sources, key=lambda s: len(str(s.package_root)), reverse=True):
        try:
            return ".".join(p.with_suffix("").relative_to(Path(s.package_root).resolve()).parts)
        except ValueError:
            continue
    parts = list(p.with_suffix("").parts)
    for anchor in _LEGACY_ANCHORS:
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


def _first_command(root: dict[str, Any], kinds: frozenset[str],
                   max_depth: int) -> dict[str, Any] | None:
    """The shallowest `CommandInfo` descendant whose `stx.kind` is in `kinds`.

    BREADTH-first deliberately: a genuine wrapped declaration is always shallower than one nested
    inside a term, so the shallowest match is the one the wrapper applies to. A depth-first walk would
    happily attribute the wrapper to a declaration inside somebody's proof.
    """
    frontier: list[tuple[dict[str, Any], int]] = [(c, 1) for c in (root.get("children") or ())]
    while frontier:
        node, depth = frontier.pop(0)
        stx = (node.get("node") or {}).get("stx") or {}
        if str(stx.get("kind") or "") in kinds and str(node.get("kind")) == "CommandInfo":
            return node
        if depth < max_depth:
            frontier.extend((c, depth + 1) for c in (node.get("children") or ()))
    return None


def wrapped_decl(root: dict[str, Any], max_wrappers: int = 6,
                 max_depth: int = 4) -> dict[str, Any] | None:
    """The declaration a `... in` command wraps, or `None` if it wraps something else.

    Wrappers STACK, and mathlib stacks them freely:

        set_option backward.defeqAttrib.useBackward true in
        include hc in
        /-- ... -/
        @[stacks 01Z3]
        lemma exists_mem_of_isClosed_of_nonempty' ...

    Each level costs two nodes (`in` → `MacroExpansionInfo` → …), so a single depth bound is the wrong
    shape: pick it small and stacked wrappers are missed, pick it large and the search reaches
    declarations nested inside terms. Unwrapping ONE level at a time bounds the search by wrapper
    nesting, which is what actually varies — measured at 2 in
    `Mathlib/AlgebraicGeometry/AffineTransitionLimit.lean`, where a 4-deep flat search still lost 14
    of 29 headers.
    """
    node = root
    for _ in range(max_wrappers):
        found = _first_command(node, DECL_STX_KINDS | DECL_WRAPPER_KINDS, max_depth)
        if found is None:
            return None
        kind = str(((found.get("node") or {}).get("stx") or {}).get("kind") or "")
        if kind in DECL_STX_KINDS:
            return found
        node = found                    # another `... in`: unwrap again
    return None


def _rng(r: dict[str, Any]) -> tuple[Pos, Pos] | None:
    try:
        return Pos.from_json(r["start"]), Pos.from_json(r["finish"])
    except (KeyError, TypeError, ValueError):
        return None


#: Doc comments, block comments and line comments. Non-greedy, so a NESTED block comment leaves its
#: outer `-/` behind — which is harmless here, because the residue contains no Lean keyword. This is
#: only ever used to decide which keyword introduces a declaration; it is never used for offsets.
_COMMENT = re.compile(r"/--.*?-/|/-.*?-/|--[^\n]*", re.DOTALL)


def _decl_prefix(text: str) -> str:
    """A declaration's text with comments removed, for keyword and modifier detection.

    `Lean.Parser.Command.declaration`'s range STARTS AT THE DOCSTRING, because `declModifiers` is part
    of the declaration. So a docstring reading ``/-- the `def` this replaces -/`` put `def` before the
    real keyword and `_keyword_of` returned `def` for a theorem — which would drop it from
    `n_theorem_headers` and therefore from §3.2's header count, silently and only on the declarations
    whose documentation happens to mention another kind. Found by the `private` variant of the same bug.
    """
    return _COMMENT.sub(" ", text)


def _keyword_of(text: str) -> str:
    """The declaration keyword, from the source prefix before the name.

    Modifiers (`@[simp]`, `private`, `protected`, `noncomputable`, `nonrec`, docstrings) precede it, so
    this looks for the first keyword token rather than assuming position zero — in the
    comment-stripped text, so a docstring cannot supply the keyword.
    """
    m = _DECL_KEYWORD.search(_decl_prefix(text))
    return m.group(1) if m else ""


def _is_private(text: str) -> bool:
    """Does the `private` modifier precede this declaration's keyword?

    Read from source because the elaborator side cannot tell us: a private declaration is stored under
    `_private.<Module>.0.<Namespace>.<name>`, which `Name.isInternal` reports as internal, so
    `DumpModuleDecls.lean` drops it and the join finds nothing. Measured: `private lemma
    prod_insertNth_go` in `Mathlib/Algebra/BigOperators/Fin.lean` is exactly that case — 1 of 2,300
    headers in the 80 largest modules.

    That is the right OUTCOME (a private lemma is unreachable from another module, so it can never be a
    premise in `BASE`) reached for the wrong reason, and the distinction matters: it means the
    difference between §3.2's source-level header count and the joined count is explained rather than
    unaccounted for.
    """
    prefix = _decl_prefix(text)
    m = _DECL_KEYWORD.search(prefix)
    return bool(re.search(r"\bprivate\b", prefix[:m.start()] if m else prefix))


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

        # `set_option ... in` / `open ... in` / `variable ... in` nest the declaration instead of
        # preceding it, so the ROOT is the wrapper and the declaration is a `CommandInfo` two levels
        # down. Unwrap to that node and carry the prefix separately: the declaration's own range is
        # what `stmt_source` and the spans must be measured against, but the prefix is load-bearing —
        # a proof that only elaborates under `set_option maxHeartbeats ... in` does not verify
        # without it, which is S3's problem and needs the text preserved here.
        decl_node, prefix_source = root, ""
        if stx_kind in DECL_WRAPPER_KINDS:
            inner = wrapped_decl(root)
            if inner is not None:
                inner_rr = _rng(((inner.get("node") or {}).get("stx") or {}).get("range") or {})
                if inner_rr is not None:
                    try:
                        prefix_source = source[idx.offset(rr[0]):idx.offset(inner_rr[0])].strip()
                    except Exception:  # noqa: BLE001 — a prefix we cannot slice is not fatal
                        prefix_source = ""
                    decl_node, rr = inner, inner_rr
                    stx = (inner.get("node") or {}).get("stx") or {}
                    stx_kind = str(stx.get("kind") or "")
                    out.n_wrapped_decls += 1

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
        if str(decl_node.get("kind")) != "CommandInfo" or stx_kind not in DECL_STX_KINDS:
            continue

        keyword = _keyword_of(text)
        out.n_decl_roots += 1
        out.keyword_counts[keyword or "?"] = out.keyword_counts.get(keyword or "?", 0) + 1
        is_theorem_header = keyword in THEOREM_KEYWORDS
        out.n_theorem_headers += int(is_theorem_header)
        is_private = _is_private(text)

        if keyword == "example":
            # Anonymous, so it is neither a premise nor a TARGET, and there is nothing to join to: the
            # elaborator stores it as `_example`. Counted and dropped HERE rather than falling through
            # to the join, where it produced one `problems` line per occurrence and marked otherwise
            # clean files as having problems.
            out.n_example += 1
            continue

        # ── the declaration's own children: name, and the value node ────────────────────────────
        name_pos: Pos | None = None
        source_name = ""
        value_start: int | None = None
        has_tactic = False
        for _d, _ik, child_kind, child_range, _pp in walk_info(decl_node.get("children") or ()):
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
            out.n_no_declid += 1
            if len(out.problems) < 40:
                out.problems.append(f"declaration at {start} ({keyword}) has no declId; skipped")
            continue

        md = by_sel.get(name_pos) if name_pos is not None else None
        if md is None:
            # No elaborator record for this name position. Two known causes, both counted rather than
            # guessed at — inventing a full name here is exactly the silent-wrong-name failure this
            # design removed:
            #
            #   * `private`, which the elaborator stores as `_private.<Module>.0.<name>` and
            #     `Name.isInternal` filters out of the decl dump. Correct to drop (unreachable from
            #     another module, so never a premise) but it must be attributed, because it is part of
            #     the gap between §3.2's source header count and the joined count;
            #   * a macro that expands into a declaration with a different selection range.
            out.n_unjoined += 1
            out.n_unjoined_theorem += int(is_theorem_header)
            out.n_unjoined_private += int(is_private)
            if len(out.problems) < 40:
                why = ("`private`: stored as `_private.<Module>.0.<name>`, which `Name.isInternal` "
                       "filters out of the decl dump" if is_private else f"kind {stx_kind}")
                out.problems.append(
                    f"no elaborator record at {name_pos} for {keyword} {source_name!r} "
                    f"({why}); skipped")
            continue
        matched.add(md.sel)
        full_name, pp_type, is_thm = md.full_name, md.pp_type, md.is_thm

        if value_start is not None:
            raw = source[a:value_start]
            stmt = raw.rstrip()
            if stmt.endswith(":="):
                stmt = stmt[:-2].rstrip()
            # WHAT SITS BETWEEN THE SIGNATURE AND THE VALUE, VERBATIM.
            #
            # Usually ` := ` or `:=\n  `, and a consumer that assumes so rebuilds the declaration
            # correctly for most of mathlib and corrupts the rest. The value node is not always under
            # `:=`: it is under `=>` for an equation-compiler alternative (`| m + 1, n, P => <value>`)
            # or a structure-instance field, and under `<|` for `foo.trans <| <value>`. Inserting
            # `:=` after those produces `=> := by …`, which Lean rejects with `unexpected token ':='`
            # — measured on 7 of 200 gold targets before this field existed. Keeping the separator
            # makes `verify.Target.render` exact rather than heuristic.
            value_sep = raw[len(stmt):]
            proof: str | None = source[value_start:b]
        else:
            stmt, proof, value_sep = text, None, ""

        spans = tuple(s for s in all_spans
                      if value_start is not None and value_start <= s.char_start and s.char_end <= b)
        out.decls.append(Decl(
            full_name=full_name, source_name=source_name, pp_type=pp_type, is_thm=is_thm,
            is_private=md.is_private, keyword=keyword, stx_kind=stx_kind, module=module, file=path,
            decl_start=start, decl_end=end, name_pos=name_pos,
            char_start=a, char_end=b, stmt_source=stmt, proof_source=proof,
            value_char_start=value_start, value_sep=value_sep, has_tactic_proof=has_tactic,
            prefix_source=prefix_source, opens=tuple(opens), spans=spans))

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
    mods, dump_problems = (([], []) if reply.env is None
                           else dump_module_decls(session, reply.env, module=module))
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
