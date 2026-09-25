"""CORPUS ATLAS — what one extracted declaration IS, as a row of numbers.

WHAT THIS MODULE IS FOR
───────────────────────
Every question this project asks of a corpus — is a target worth training on, is its `BASE` big
enough to matter, is its gold proof solvable at all, is it the same *kind* of mathematics as the
next one — has been answered so far either by a corpus-wide scalar (`31.50% zero-gold`) or by one
pinned 200-target sample. `tools/measure/example_quality.py` fixed half of that by writing per-row
flags, but it reads a SHARD: tokenised, budget-truncated, post-`build`. Everything a shard cannot
tell you — where a declaration comes from, how big the statement's term is, how long the premises
it cites are, how deep its tactic tree goes — is thrown away before `write_shard` runs.

This module computes those from the EXTRACTION artifacts (`records.jsonl` + `deps.jsonl`), which is
the only place they still exist, and it computes them as fixed-width numeric columns so 722,918
declarations fit in ~200 MB and a stratification is one numpy mask.

NOT A GATED MEASUREMENT, AND IT CANNOT BECOME ONE. Nothing here spawns Lean, so nothing here is the
elaborator's opinion: every structural figure below is a reading of the PRETTY-PRINTED type and of
the extractor's own span records. Where that matters the column name says so (`*_pp_*`), and
`CHARGE_BASIS` records which of the two bases a row's charged-constant counts came from.

THE SEVEN AXES, AND WHICH FIELD ANSWERS EACH
────────────────────────────────────────────
  origin            `library`, `theory`, `topic`, `is_standalone`, and the four premise-locality
                    counters — a declaration's theory is its module's first segment below the
                    library root, which is the coarsest split mathlib itself asserts.
  gold validity     `n_charged_outside_base`: constants the gold proof's own spans charge that are
                    premises and are NOT in `BASE`. That is C2' from `doc/corpus-quality-criteria.md`
                    §3, which until now existed only as "12 of 200, Wilson [3.0%, 9.7%]" measured by
                    a 200-target gold-control campaign. Here it is a column over every row.
  gold quality      `is_degenerate` (reusing the build's own screen, so the two agree by
                    construction), `has_sorry`, `n_deps_uncharged`, `n_unresolved`, `n_ambiguous`.
  gold complexity   `n_tactics`, `tactic_max_depth`, the tactic-family counters, `proof_atoms`.
  n premises        `n_deps`, and `n_prem_indexed` beside it — a cited name the corpus does not
                    itself declare has no length and must not be averaged as zero.
  premise length    `prem_chars_sum` / `_max` / `_mean`, same for atoms.
  target lengths    `type_chars`/`_atoms`, `proof_chars`/`_atoms`, plus the telescope split
                    (`n_binder_*`, `n_arrows`, `concl_chars`).
  term complexity   `type_depth`, `type_nodes`, `type_dag_nodes`, `type_sharing`.

WHY `type_sharing` IS THE ONE WORTH EXPLAINING
──────────────────────────────────────────────
A pretty-printed type is a tree of bracket groups. Count its subterms two ways — once as written
(`type_nodes`) and once after identifying subterms with equal normalised text (`type_dag_nodes`) —
and the ratio is how much of the statement is REPEATED structure. That is the quantity a
structure-aware tokenizer converts into compression and a flat BPE cannot see, so it is the corpus
statistic GraphTokennizer's premise predicts should matter; measuring it here costs one pass and
commits the project to nothing.

It is a reading of the PRINTED term, not of the `Expr`. Instantiated implicit arguments are not
shown, `pp.deepTerms` elides, and two alpha-equivalent subterms with different binder names count as
distinct. So it is a LOWER bound on sharing in the real term, and an honest one only relative to
other rows read the same way.

THE INDEX IS A JOIN, AND JOINS ARE WHERE THIS KIND OF PASS GOES WRONG
─────────────────────────────────────────────────────────────────────
Premise lengths need each cited name's own declaration, which lives in a DIFFERENT record — usually
a different file, often a different library. `tools/measure/example_quality.py`'s docstring records
the trap: `decls.txt` is not unique, so a `{name: row}` map silently loses rows. Here the index maps
name -> the FIRST declaration of that name, the count of collisions is reported
(`n_index_collisions`), and a cited name that is absent is counted (`n_prem_unindexed`) rather than
contributing a zero to a mean. A mean premise length that silently averages in the 40% of citations
whose target is a core-library constant is not a premise length.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Final, Iterable, Mapping, Sequence

#: Bumped whenever a column changes meaning. Written into `META.json`; a report refuses a mismatch.
ATLAS_VERSION: Final[int] = 3

#: Analysis of a pretty-printed type stops here. Mathlib's longest `pp_type` is tens of kilobytes
#: of elaborated instance arguments, the structural scan is O(chars), and a handful of rows would
#: otherwise dominate the pass. A truncated row sets `type_truncated` and its structural columns
#: describe the prefix — which is why the flag is a column rather than a log line.
TYPE_SCAN_CAP: Final[int] = 20_000
#: The same bound for a proof body.
PROOF_SCAN_CAP: Final[int] = 60_000

_OPEN: Final[str] = "([{⦃⟨"
_CLOSE: Final[str] = ")]}⦄⟩"
_CLOSE_OF: Final[dict[str, str]] = dict(zip(_OPEN, _CLOSE))

#: Binder-group opener -> the `BinderInfo` it prints. Lean prints exactly these four.
_BINDER_KIND: Final[dict[str, str]] = {"(": "explicit", "{": "implicit", "[": "instance",
                                       "⦃": "strict_implicit"}

#: Tokens that end a `∀`/`Π` telescope in printed output.
_FORALL_HEADS: Final[frozenset[str]] = frozenset({"∀", "Π", "∃", "λ", "fun"})

#: Tactic families counted per row. The point is not a taxonomy — `tools/measure/proof_anatomy.py`
#: has one — but a handful of axes that separate *kinds* of proof: a `simp`-only proof, a
#: `have`-chain, a case split, a rewrite sequence, an automation call. Anything else lands in
#: `n_tac_other`, which is reported so the residue is visible rather than implied.
TACTIC_FAMILIES: Final[dict[str, tuple[str, ...]]] = {
    "have": ("have", "suffices", "obtain", "set", "let"),
    "rw": ("rw", "rewrite", "simp_rw", "erw", "subst", "conv"),
    "simp": ("simp", "simpa", "norm_num", "push_cast", "norm_cast", "field_simp", "ring_nf"),
    "auto": ("aesop", "decide", "omega", "linarith", "nlinarith", "positivity", "polyrith",
             "tauto", "gcongr", "bound", "fun_prop", "measurability", "continuity"),
    "case": ("cases", "rcases", "rintro", "induction", "match", "interval_cases", "by_cases",
             "constructor", "refine", "obtain_cases", "fin_cases"),
    "close": ("exact", "apply", "refine'", "assumption", "rfl", "trivial", "ring", "linear_combination"),
    "intro": ("intro", "intros", "ext", "funext", "use", "exists", "left", "right"),
}
#: family -> the tactic keywords in it, inverted once at import.
_FAMILY_OF: Final[dict[str, str]] = {
    kw: fam for fam, kws in TACTIC_FAMILIES.items() for kw in kws}

#: A gold proof containing one of these is not a proof. `sorry` is the obvious one; `admit` is its
#: deprecated alias and `stop` truncates elaboration. Matched as whole tokens — `sorryAx` in a
#: printed term and a lemma named `sorry_free` must not trip it.
_SORRY_RE: Final[re.Pattern[str]] = re.compile(r"(?<![A-Za-z0-9_'.])(sorry|admit|stop)(?![A-Za-z0-9_'])")

#: `native_decide` closes a goal by compiling it, so the proof is trusted rather than checked. It is
#: not invalid, but it is a different kind of evidence and every corpus paper that mixes the two
#: without saying so is making a claim it did not measure.
_NATIVE_RE: Final[re.Pattern[str]] = re.compile(r"(?<![A-Za-z0-9_'.])native_decide(?![A-Za-z0-9_'])")


# ══ origin ═══════════════════════════════════════════════════════════════════════════════════════

def theory_of(module: str) -> str:
    """The coarsest topic split the library itself asserts: the first segment below its root.

    `Mathlib.Analysis.Calculus.FDeriv.Add` -> `Analysis`; `P2M.Sol.S_Foo` -> `Sol`;
    a single-segment module is its own theory. Mathlib's top level is a curated taxonomy — Algebra,
    Analysis, CategoryTheory, … — maintained by the library rather than by us, which is the whole
    reason to use it instead of inventing one.
    """
    parts = module.split(".")
    return parts[1] if len(parts) > 1 else (parts[0] if parts else "")


def topic_of(module: str) -> str:
    """One level finer than the theory: `Analysis.Calculus`. Falls back to the theory."""
    parts = module.split(".")
    if len(parts) > 2:
        return f"{parts[1]}.{parts[2]}"
    return theory_of(module)


def module_distance(a: str, b: str) -> int:
    """Segments of `a` not shared as a prefix with `b`, plus the same for `b` — 0 iff equal.

    A crude but monotone "how far away did this premise come from": same module 0, sibling module 2,
    different theory ≥ 4. Used only to summarise premise locality, never to decide anything.
    """
    if a == b:
        return 0
    pa, pb = a.split("."), b.split(".")
    i = 0
    while i < len(pa) and i < len(pb) and pa[i] == pb[i]:
        i += 1
    return (len(pa) - i) + (len(pb) - i)


#: A module path -> the SUBJECT it develops, and which rule said so. `theory_of` is right for
#: mathlib and useless for FLT: it reads the first segment below the root, and 29,294 of the 29,295
#: `P2M.*` modules have `Sol` there — one bucket over ~60% of the corpus. FLT's real subject axis is
#: the SOLUTION FILE's own name, which is what these patterns read. Ordered by specificity; the
#: first match wins. All pure functions of the module path, so nothing here needs Lean or a join.
#:
#: Read them against the MODULE, never the declaration name: inside `P2M.Sol.S_ModularCurve_foo`
#: every declaration is namespaced `P2MW.S_ModularCurve_foo.…`, so the name carries a different
#: prefix from the module and a regex aimed at one will silently miss on the other.
SUBJECT_RULES: Final[tuple[tuple[str, int], ...]] = (
    (r"^P2M\.(?:Sol|Derive)\.[SD]_([A-Za-z0-9]+)", 1),
    (r"^Theorems\.Thm_([A-Za-z0-9]+)", 2),
    (r"^Definitions\.Def_([A-Za-z0-9]+)", 3),
    (r"^Mathlib\.([A-Za-z0-9]+)", 4),
)
_SUBJECT_RE: Final[tuple[tuple[re.Pattern[str], int], ...]] = tuple(
    (re.compile(pat), kind) for pat, kind in SUBJECT_RULES)

#: What produced a row's `subject`. A column rather than an implicit convention, because the values
#: are not commensurable: a `Def_` subject is an OBJECT's name (`AbstractHeckeOperator`) while a
#: mathlib subject is a library NAMESPACE (`Analysis`). Grouping the two together is a category
#: error, and this is the column that makes it visible instead of silent.
SUBJECT_KIND: Final[dict[int, str]] = {
    0: "unknown — no rule matched, and the subject is the empty string",
    1: "solution_file — the FLT subject area, from the `P2M.Sol.S_<Area>_…` module",
    2: "theorem_shim — the same area, from `Theorems.Thm_<Area>_…`",
    3: "definition_file — an OBJECT name, not a namespace, from `Definitions.Def_<Object>_…`",
    4: "mathlib_top — mathlib's own curated top level; equals `theory_of` by construction",
}


def subject_of(module: str) -> tuple[str, int]:
    """`(subject, subject_kind)` — the finest subject axis a module path asserts.

    `P2M.Sol.S_ModularCurve_foo` -> `("ModularCurve", 1)`, where `theory_of` returns `"Sol"`.
    Measured over corpus_v5's module table: 370 distinct subjects over 29,294 `P2M.Sol` modules
    (`ModularCurve` 7,680, `AlgebraicGeometry` 3,321, `CerednikDrinfeld` 2,373), one unmatched.
    """
    for rx, kind in _SUBJECT_RE:
        m = rx.match(module)
        if m:
            return m.group(1), kind
    return "", 0


def solution_key_of(module: str) -> str:
    """The FLT PROBLEM a module belongs to — the stem shared by a solution and its shim.

    `P2M.Sol.S_<stem>` and `Theorems.Thm_<stem>` carry the same stem, so this joins a solution, the
    shim stating it, and every local helper inside that solution's file under one id. Checked over
    the v5 module table: all 29,294 `Sol` stems are also `Theorems` stems, 0 Sol-only, 217
    shim-only. Empty for anything with no solution-file structure, mathlib included.

    It is the unit "one FLT problem", which is what a leakage check needs and what a per-FILE split
    does not have: a shim's statement IS the theorem its sibling proves, so the two must not
    straddle a split, and they live in different files.
    """
    for pre in ("P2M.Sol.S_", "P2M.Derive.D_", "Theorems.Thm_"):
        if module.startswith(pre):
            return module[len(pre):]
    return ""


#: A declaration's structural ROLE. The `.solution` test is not invented here — it is the project's
#: committed definition, the one `[S41]` uses when it subtracts "the 29,511 `theorem solution`" from
#: P2M's declarations to get the local helpers (`config/gates.toml`, `sol_targets`).
ROLES: Final[dict[int, str]] = {
    0: "unknown — no rule matched",
    1: "solution — the flagship target of a solution file",
    2: "solution_helper — a local lemma inside a solution file",
    3: "theorem_shim — the statement a solution proves",
    4: "definition_support — an object and its API",
    5: "library — mathlib, or anything with no solution-file structure",
}


def role_of(module: str, full_name: str) -> int:
    """The row's `ROLES` code, from the module path and the declaration name alone."""
    if module.startswith("P2M.Sol.") or module.startswith("P2M.Derive."):
        return 1 if full_name.endswith(".solution") else 2
    if module.startswith("Theorems."):
        return 3
    if module.startswith("Definitions."):
        return 4
    if module.startswith("P2M."):
        return 0
    return 5


def is_standalone_of(role: int, is_private: bool) -> int:
    """A TOP-LEVEL RESULT, which is NOT the same thing as a declaration citing no premise.

    `role != 2 and not is_private`. The maintainer's definition, literally: a solution, a shim, a
    definition-file lemma and a mathlib theorem are all standalone; a local helper inside a solution
    file is not. `is_private` is folded in because a private declaration is file-local by Lean's own
    scoping — no other module can cite it — so it is a helper whatever its module says.

    The definition this deliberately is NOT: `n_deps == 0`. A solution with an empty `BASE` is still
    a top-level result, and a helper citing fifty premises is still a helper. Both consumers of an
    earlier draft recomputed `n_deps == 0` under this name; `test_is_standalone_is_not_the_absence
    _of_premises` pins the difference so it cannot drift back.
    """
    return int(role != 2 and not is_private)


def occurrence_chars(proof_source: str, deps, *, used_constants=None,
                     stmt_source: str = "") -> tuple[int, int, int]:
    """`(prem_occ_chars, n_occurrences, n_non_term)` — the characters premise CITATIONS occupy.

    The size question this answers is "how big is the proof once the premise names are not being
    charged for", so `proof_chars_skeleton = len(proof_source) - prem_occ_chars` measures the proof
    SKELETON and is invariant to how long the cited names happen to be.

    Character arithmetic on the source, with no tokenizer and no re-tokenisation:
    `scmd.tok.align.dep_occurrences` already returns each occurrence's `char_start`/`char_end` into
    `proof_source`. The occurrences are lexer atoms and `_occurrence_cuts` refuses an overlap
    upstream, so the sum cannot double-count.

    Called exactly as `scmd.data.build.build_examples` calls it, so the two agree by construction
    rather than by care. Note the consequence: this is the SOURCE-level count, and it is not
    `n_prem_uses` (the pointer count on an emitted row), because the build canonicalises an
    abbreviated occurrence to its full name and then drops the `non_term` and `uncertain` ones. The
    difference between the two is informative — it is the position filter's price per row — which is
    why both ship. `uncertain` is passed as absent here, so `n_non_term` mixes position-demotions
    and binder-demotions.
    """
    from scmd.tok.align import dep_occurrences  # noqa: PLC0415

    deps = list(deps or ())
    if not proof_source or not deps:
        return 0, 0, 0
    try:
        al = dep_occurrences(proof_source, deps, used_constants=used_constants or None,
                             stmt_source=stmt_source or "")
    except Exception:  # noqa: BLE001 - an alignment refusal is a row property, not a pass failure
        return -1, -1, -1
    total = sum(int(o.char_end) - int(o.char_start) for o in al.occurrences)
    return total, len(al.occurrences), len(getattr(al, "non_term", ()) or ())


# ══ the structural scan ══════════════════════════════════════════════════════════════════════════

def _strip_line_noise(text: str) -> str:
    """Lean comments out of a proof body. `scmd.lean.corpus.strip_lean_comments` is the authority on
    nesting `/- -/`; this module imports it lazily so `import scmd.data.atlas` stays cheap."""
    from scmd.lean.corpus import strip_lean_comments  # noqa: PLC0415
    return strip_lean_comments(text)


@dataclass(frozen=True)
class TermShape:
    """What one printed type looks like, structurally. Every field is a count, never a name."""

    chars: int = 0
    lines: int = 0
    atoms: int = 0
    distinct_atoms: int = 0
    depth: int = 0
    nodes: int = 0
    dag_nodes: int = 0
    n_binder_explicit: int = 0
    n_binder_implicit: int = 0
    n_binder_instance: int = 0
    n_binder_strict_implicit: int = 0
    #: Top-level arrow components that are ANONYMOUS — `0 < n → …`. A `(R : Type) → …` component is
    #: a named binder and is counted in `n_binder_explicit` instead, so `n_hyps` below can add the
    #: two without double-counting the printed-as-arrow telescope `def`s use.
    n_arrows: int = 0
    concl_chars: int = 0
    concl_depth: int = 0
    truncated: bool = False

    @property
    def n_binders(self) -> int:
        return (self.n_binder_explicit + self.n_binder_implicit
                + self.n_binder_instance + self.n_binder_strict_implicit)

    @property
    def n_hyps(self) -> int:
        """Arguments a proof must supply: named explicit binders plus anonymous arrow hypotheses.

        Implicit and instance binders are excluded deliberately — unification and typeclass search
        supply those, and counting them would make every mathlib statement look like it has a dozen
        hypotheses when it has one.
        """
        return self.n_binder_explicit + self.n_arrows

    @property
    def sharing(self) -> float:
        """`1 - dag_nodes/nodes`: the fraction of written subterms that repeat one already written.

        0.0 for a type with no repeated subterm; approaches 1.0 for one that says the same thing
        many times, which is what a large instance telescope looks like.
        """
        return 0.0 if self.nodes <= 0 else 1.0 - (self.dag_nodes / self.nodes)


def _split_top_level(text: str, seps: Sequence[str]) -> list[str]:
    """Split on any of `seps` occurring at bracket depth 0. Separators may be multi-char."""
    out: list[str] = []
    depth = 0
    start = 0
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch in _OPEN:
            depth += 1
        elif ch in _CLOSE:
            depth = max(0, depth - 1)
        elif depth == 0:
            for s in seps:
                if text.startswith(s, i):
                    out.append(text[start:i])
                    i += len(s)
                    start = i
                    break
            else:
                i += 1
                continue
            continue
        i += 1
    out.append(text[start:])
    return out


def _top_groups(text: str) -> list[tuple[int, int, str]]:
    """Only the DEPTH-1 bracket groups. A telescope's binders are these and nothing else: counting
    every group instead makes `[inst : Fact (0 < n)]` look like two binders, which is how a binder
    census silently inflates on exactly the instance-heavy statements mathlib is full of."""
    out: list[tuple[int, int, str]] = []
    depth = 0
    start = -1
    opener = ""
    for i, ch in enumerate(text):
        if ch in _OPEN:
            depth += 1
            if depth == 1:
                start, opener = i, ch
        elif ch in _CLOSE:
            if depth == 1 and start >= 0 and _CLOSE_OF[opener] == ch:
                out.append((start, i + 1, opener))
            depth = max(0, depth - 1)
    return out


def _bracket_groups(text: str) -> list[tuple[int, int, str]]:
    """`(start, end, opener)` of every bracket group, innermost-last. Malformed input is tolerated —
    a `pp_type` truncated mid-term is exactly what `TYPE_SCAN_CAP` produces, and it must still
    yield numbers rather than raise."""
    stack: list[tuple[int, str]] = []
    out: list[tuple[int, int, str]] = []
    for i, ch in enumerate(text):
        if ch in _OPEN:
            stack.append((i, ch))
        elif ch in _CLOSE and stack:
            j, opener = stack.pop()
            if _CLOSE_OF[opener] == ch:
                out.append((j, i + 1, opener))
    return out


_WS_RE: Final[re.Pattern[str]] = re.compile(r"\s+")


def _norm(s: str) -> str:
    return _WS_RE.sub(" ", s).strip()


def term_shape(pp_type: str | None, *, cap: int = TYPE_SCAN_CAP) -> TermShape:
    """The structural reading of one printed type. Pure, total, and O(len(text)).

    THE TREE, AND WHAT COUNTS AS A NODE. Subterms are bracket groups plus the maximal token runs
    between them; `nodes` counts both. `dag_nodes` counts distinct normalised texts among them, so
    `(a + b) * (a + b)` has 2 group nodes and 1 distinct one. Neither is the `Expr` node count —
    application spine and operator precedence are invisible in printed text — and both are stable
    under the one transformation that matters here, namely reprinting the same term.

    THE TELESCOPE. Lean prints a dependent function type two ways: `∀ {x : T} [inst : C], body` for
    theorems and `(R : Type) → [inst : C] → body` for definitions. Both are peeled: binder groups
    are counted by their bracket kind and the remainder after the last top-level `→` (or after the
    telescope comma) is the conclusion.
    """
    if not pp_type:
        return TermShape()
    raw = pp_type
    truncated = len(raw) > cap
    text = raw[:cap]

    from scmd.lean.deps import lean_atoms  # noqa: PLC0415
    try:
        atoms = [a.text for a in lean_atoms(text)]
    except Exception:  # a stalled lexer is a defect in the input, not a reason to lose the row
        atoms = []

    groups = _bracket_groups(text)
    depth = 0
    if groups:
        # Depth is the maximum nesting, which is the stack height — recomputed rather than tracked,
        # because `_bracket_groups` discards unmatched openers and the two must agree.
        d = best = 0
        for ch in text:
            if ch in _OPEN:
                d += 1
                best = max(best, d)
            elif ch in _CLOSE:
                d = max(0, d - 1)
        depth = best

    # Nodes: every bracket group, plus every maximal run of text at depth 0 between them.
    pieces = [_norm(text[a:b]) for a, b, _ in groups]
    top_runs = [_norm(s) for s in _split_top_level(text, ("→", ",")) if _norm(s)]
    seen: set[str] = set()
    nodes = 0
    for p in pieces + top_runs:
        if not p:
            continue
        nodes += 1
        seen.add(p)

    # Telescope.
    n_exp = n_imp = n_inst = n_strict = 0
    body = text
    head = text.lstrip()
    if head[:1] in ("∀", "Π") or head.startswith("fun"):
        # `∀ <binder groups>, body` — the comma at depth 0 ends the telescope.
        parts = _split_top_level(head, (",",))
        tele, body = parts[0], ",".join(parts[1:]) if len(parts) > 1 else ""
        for _, _, opener in _top_groups(tele):
            kind = _BINDER_KIND.get(opener)
            if kind == "explicit":
                n_exp += 1
            elif kind == "implicit":
                n_imp += 1
            elif kind == "instance":
                n_inst += 1
            elif kind == "strict_implicit":
                n_strict += 1

    arrow_parts = _split_top_level(body, ("→",))
    concl = arrow_parts[-1] if arrow_parts else ""
    n_arrow_binders = 0
    for part in arrow_parts[:-1]:
        stripped = part.strip()
        opener = stripped[:1]
        kind = _BINDER_KIND.get(opener)
        # `(R : Type) → …` is a binder; `0 < n → …` is a hypothesis. The difference is whether the
        # whole arrow component IS one bracket group carrying a `:`.
        if kind and stripped.endswith(_CLOSE_OF[opener]) and ":" in stripped:
            n_arrow_binders += 1
            if kind == "explicit":
                n_exp += 1
            elif kind == "implicit":
                n_imp += 1
            elif kind == "instance":
                n_inst += 1
            else:
                n_strict += 1

    concl_depth = 0
    d = 0
    for ch in concl:
        if ch in _OPEN:
            d += 1
            concl_depth = max(concl_depth, d)
        elif ch in _CLOSE:
            d = max(0, d - 1)

    return TermShape(
        chars=len(raw), lines=raw.count("\n") + 1, atoms=len(atoms),
        distinct_atoms=len(set(atoms)), depth=depth, nodes=nodes, dag_nodes=len(seen),
        n_binder_explicit=n_exp, n_binder_implicit=n_imp, n_binder_instance=n_inst,
        n_binder_strict_implicit=n_strict,
        n_arrows=max(0, len(arrow_parts) - 1 - n_arrow_binders),
        concl_chars=len(concl.strip()), concl_depth=concl_depth, truncated=truncated,
    )


# ══ the proof ════════════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class ProofShape:
    """What one gold proof looks like, from its source text and the extractor's tactic spans."""

    chars: int = 0
    lines: int = 0
    atoms: int = 0
    max_indent: int = 0
    is_term_mode: bool = False
    is_degenerate: bool = False
    has_sorry: bool = False
    has_native_decide: bool = False
    n_tactics: int = 0
    max_depth: int = 0
    n_distinct_kinds: int = 0
    family_counts: Mapping[str, int] = None  # type: ignore[assignment]
    n_span_constants: int = 0
    truncated: bool = False

    def family(self, name: str) -> int:
        return 0 if self.family_counts is None else int(self.family_counts.get(name, 0))


def proof_shape(proof_source: str | None, spans: Sequence[Mapping[str, Any]] = (), *,
                cap: int = PROOF_SCAN_CAP) -> ProofShape:
    """Lengths and tactic structure. `spans` is the extractor's own list, never re-parsed here.

    `is_degenerate` calls `scmd.lean.corpus.is_degenerate_proof` rather than reimplementing the
    screen, so this column and the build's drop counts cannot drift apart — the one thing a second
    implementation of a screen reliably does.
    """
    from scmd.lean.corpus import is_degenerate_proof  # noqa: PLC0415

    if not proof_source:
        return ProofShape(family_counts={})
    raw = proof_source
    truncated = len(raw) > cap
    text = raw[:cap]
    stripped = _strip_line_noise(text)
    body = stripped.strip()
    # The extractor stores the value node as written, so some rows arrive with the `:=` separator
    # attached and some without — `value_sep` carries it in the newer records and not in the ones
    # the v5 GCP pass produced. Stripping it here is what keeps `is_term_mode` the complement of
    # `has_tactic_proof` instead of 0.4% short of it.
    if body.startswith(":="):
        body = body[2:].lstrip()

    from scmd.lean.deps import lean_atoms  # noqa: PLC0415
    try:
        atoms = [a.text for a in lean_atoms(stripped)]
    except Exception:
        atoms = []

    families: dict[str, int] = {k: 0 for k in TACTIC_FAMILIES}
    families["other"] = 0
    kinds: set[str] = set()
    max_depth = 0
    constants: set[str] = set()
    for sp in spans:
        kind = str(sp.get("kind", ""))
        kinds.add(kind)
        max_depth = max(max_depth, int(sp.get("depth", 0)))
        families[_FAMILY_OF.get(kind, "other")] += 1
        for c in sp.get("used_constants", ()) or ():
            constants.add(c)

    indents = [len(ln) - len(ln.lstrip(" ")) for ln in stripped.splitlines() if ln.strip()]
    return ProofShape(
        chars=len(raw), lines=raw.count("\n") + 1, atoms=len(atoms),
        max_indent=max(indents) if indents else 0,
        is_term_mode=not (body.startswith("by ") or body.startswith("by\n") or body == "by"),
        is_degenerate=is_degenerate_proof(raw),
        has_sorry=bool(_SORRY_RE.search(stripped)),
        has_native_decide=bool(_NATIVE_RE.search(stripped)),
        n_tactics=len(spans), max_depth=max_depth, n_distinct_kinds=len(kinds),
        family_counts=families, n_span_constants=len(constants), truncated=truncated,
    )


# ══ premises ═════════════════════════════════════════════════════════════════════════════════════

@dataclass
class PremiseIndexEntry:
    """The part of a declaration another declaration's row needs when it cites it."""

    library: int
    module: int
    type_chars: int
    type_atoms: int
    is_thm: bool


@dataclass
class PremiseStats:
    """Aggregates over one target's `BASE`. Missing premises are COUNTED, never averaged as zero."""

    n_indexed: int = 0
    n_unindexed: int = 0
    chars_sum: int = 0
    chars_max: int = 0
    atoms_sum: int = 0
    atoms_max: int = 0
    n_thm: int = 0
    n_same_module: int = 0
    n_same_theory: int = 0
    n_same_library: int = 0
    n_cross_library: int = 0
    max_distance: int = 0

    @property
    def chars_mean(self) -> float:
        return 0.0 if self.n_indexed == 0 else self.chars_sum / self.n_indexed


def premise_stats(deps: Iterable[str], *, index: Mapping[str, PremiseIndexEntry],
                  modules: Sequence[str], self_library: int, self_module: str) -> PremiseStats:
    """Join each cited name against the corpus index and summarise what came back."""
    st = PremiseStats()
    self_theory = theory_of(self_module)
    for name in deps:
        ent = index.get(name)
        if ent is None:
            st.n_unindexed += 1
            continue
        st.n_indexed += 1
        st.chars_sum += ent.type_chars
        st.chars_max = max(st.chars_max, ent.type_chars)
        st.atoms_sum += ent.type_atoms
        st.atoms_max = max(st.atoms_max, ent.type_atoms)
        st.n_thm += int(ent.is_thm)
        mod = modules[ent.module]
        if ent.library != self_library:
            st.n_cross_library += 1
        else:
            st.n_same_library += 1
        if mod == self_module:
            st.n_same_module += 1
        if theory_of(mod) == self_theory:
            st.n_same_theory += 1
        st.max_distance = max(st.max_distance, module_distance(mod, self_module))
    return st


# ══ sufficiency: is the gold proof provable from `BASE` at all? ══════════════════════════════════

@dataclass(frozen=True)
class ChargeCounts:
    """What the gold proof CHARGES, against what `BASE` OFFERS.

    `doc/corpus-quality-criteria.md` §3 C2' states the defect this measures: the build's own
    `sufficiency_frac` compares slot count to dep count — "did every dep the extractor found get a
    slot" — so it is 1.0 substantially by construction, and a corpus can be green on it while
    shipping rows whose gold proof cites a premise that was never put in `BASE`. No rule-abiding
    model can solve those. The gold-control campaign measured **12 of 200 = 6.0%** that way, at the
    cost of 200 REPL sessions.

    The same question is answerable from the extraction artifacts alone, for every row, because the
    elaborator already recorded `spans[].used_constants` — the constants the proof term really
    mentions. `n_outside_base` is the count of those that are PREMISES (so they would need a slot)
    and are not among the resolved deps. It is a PROXY for the gold-control, sharper in one
    direction and blunter in another, and both directions must travel with the number:

      * sharper — it sees every row, not 200, and it uses the elaborator's own charge rather than
        the source's written identifiers, so `simp` closing a goal with a lemma nobody typed is
        visible here and invisible to a source-level dep scan.
      * blunter — `used_constants` includes constants reached through instances, projections and
        `decide`, which a human would not call a premise of the theorem. So this OVER-counts, and
        the calibration against the 200 gold-control rows is what turns it into an estimate. Until
        that calibration exists, read it as a ranking, not as a rate.

    `n_deps_uncharged` is the mirror: deps the extractor put in `BASE` that the proof term never
    mentions. Expected non-zero and legitimate — a `simp [foo]` argument that never fires leaves no
    trace — and it is what separates a slot budget from a slot NEED.
    """

    basis: int = 0
    n_charged: int = 0
    n_charged_premise: int = 0
    n_outside_base: int = 0
    n_deps_uncharged: int = 0
    #: The same two counts restricted to constants the name table marks as THEOREMS. This is the
    #: sharper reading and the one to quote: `used_constants` on a mathlib span routinely names 40+
    #: premises, almost all of them type vocabulary, instances and projections that arrive through
    #: elaboration rather than through a citation. Restricting to proof-carrying constants is what
    #: makes the residue resemble the thing the gold-control measures.
    n_charged_thm: int = 0
    n_thm_outside_base: int = 0
    #: The sharpest rung: theorems charged outside `BASE` by spans that are NOT automation calls.
    #: A `simp` or `aesop` step charges its whole default set, and the default set is part of the
    #: ambient theory `A` by §3's own definition — so counting those as missing premises measures
    #: the automation, not the extraction. Dropping the automation spans leaves the steps a human
    #: wrote, and a theorem missing there is the defect C2' names.
    n_thm_outside_base_manual: int = 0


#: Span kinds whose charge is the automation's, not the author's. Union of two `TACTIC_FAMILIES`
#: entries, named here so the two definitions cannot drift.
AUTOMATION_KINDS: Final[frozenset[str]] = frozenset(
    TACTIC_FAMILIES["simp"] + TACTIC_FAMILIES["auto"])


def charge_counts(spans: Sequence[Mapping[str, Any]], deps: Iterable[str], *,
                  is_premise, is_theorem=None) -> ChargeCounts | None:
    """`None` when the row has no span record at all — a term-mode proof, or a `def`.

    `is_premise` is a predicate, normally `NameUniverse.is_premise`. Passing one that answers
    `False` for everything degrades this to a pure charge count rather than to a wrong sufficiency
    figure, which is the only safe degradation: a missing name table must not make every row look
    sufficient.
    """
    if not spans:
        return None
    charged: set[str] = set()
    manual: set[str] = set()
    for sp in spans:
        auto = str(sp.get("kind", "")) in AUTOMATION_KINDS
        for c in sp.get("used_constants", ()) or ():
            charged.add(c)
            if not auto:
                manual.add(c)
    base = set(deps)
    premise_charged = {c for c in charged if is_premise(c)}
    thm_charged = ({c for c in premise_charged if is_theorem(c)}
                   if is_theorem is not None else set())
    return ChargeCounts(
        basis=1,
        n_charged=len(charged),
        n_charged_premise=len(premise_charged),
        n_outside_base=len(premise_charged - base),
        n_deps_uncharged=len(base - charged),
        n_charged_thm=len(thm_charged),
        n_thm_outside_base=len(thm_charged - base),
        n_thm_outside_base_manual=len((thm_charged & manual) - base),
    )


# ══ the row schema ═══════════════════════════════════════════════════════════════════════════════

#: `(column, dtype)` in write order. Everything is fixed-width; the string-valued axes (name,
#: module, library, keyword) are dictionary-encoded into the `i4` id columns beside them and their
#: tables ship in the same `.npz`.
#:
#: `-1` NEVER means zero. It means *not measurable for this row*, and the three places it occurs are
#: named in the report: a charge count on a term-mode proof with no spans, a premise statistic with
#: no indexed premise, and a length on a declaration with no value node at all.
COLUMNS: Final[tuple[tuple[str, str], ...]] = (
    ("library", "i2"), ("module", "i4"), ("keyword", "i2"),
    ("is_thm", "i1"), ("is_private", "i1"), ("has_tactic_proof", "i1"), ("file_ok", "i1"),
    #: The extractor's own verdict on the FILE this declaration came from, carried per row because
    #: a declaration extracted from a file the elaborator reported errors in is weaker evidence than
    #: one from a clean file, and a corpus that mixes them without saying so is overstating itself.
    ("n_file_problems", "i2"),
    #: `open` directives in scope. A statement read under eleven opens is not the same statement as
    #: one read under none — every unqualified name in it resolves through that list.
    ("n_opens", "i2"),
    # target statement
    ("type_chars", "i4"), ("type_lines", "i4"), ("type_atoms", "i4"),
    ("type_distinct_atoms", "i4"), ("type_depth", "i2"), ("type_nodes", "i4"),
    ("type_dag_nodes", "i4"), ("type_truncated", "i1"),
    ("n_binder_explicit", "i2"), ("n_binder_implicit", "i2"), ("n_binder_instance", "i2"),
    ("n_binder_strict_implicit", "i2"), ("n_arrows", "i2"),
    ("concl_chars", "i4"), ("concl_depth", "i2"),
    # gold proof
    ("proof_chars", "i4"), ("proof_lines", "i4"), ("proof_atoms", "i4"),
    ("proof_max_indent", "i2"), ("is_term_mode", "i1"), ("is_degenerate", "i1"),
    ("has_sorry", "i1"), ("has_native_decide", "i1"),
    ("n_tactics", "i4"), ("tactic_max_depth", "i2"), ("n_tactic_kinds", "i2"),
    ("n_tac_have", "i4"), ("n_tac_rw", "i4"), ("n_tac_simp", "i4"), ("n_tac_auto", "i4"),
    ("n_tac_case", "i4"), ("n_tac_close", "i4"), ("n_tac_intro", "i4"), ("n_tac_other", "i4"),
    # BASE
    ("n_deps", "i4"), ("n_ambient", "i4"), ("n_unresolved", "i4"), ("n_confirmed", "i4"),
    ("n_unconfirmed", "i4"), ("n_ambiguous", "i4"), ("n_shadowed", "i4"),
    ("n_dot_on_local", "i4"), ("n_used_constants", "i4"), ("has_deps_record", "i1"),
    ("n_prem_indexed", "i4"), ("n_prem_unindexed", "i4"),
    ("prem_chars_sum", "i8"), ("prem_chars_max", "i4"), ("prem_atoms_sum", "i8"),
    ("prem_atoms_max", "i4"), ("n_prem_thm", "i4"),
    ("n_prem_same_module", "i4"), ("n_prem_same_theory", "i4"),
    ("n_prem_same_library", "i4"), ("n_prem_cross_library", "i4"), ("prem_max_distance", "i2"),
    # sufficiency — C2' over the whole corpus
    ("charge_basis", "i1"), ("n_charged", "i4"), ("n_charged_premise", "i4"),
    ("n_charged_outside_base", "i4"), ("n_deps_uncharged", "i4"),
    ("n_charged_thm", "i4"), ("n_thm_outside_base", "i4"),
    ("n_thm_outside_base_manual", "i4"),
    # ── v2 (ATLAS_VERSION 2) — APPENDED, so every position above is unchanged and a reader that
    # slices by `COLUMN_INDEX` keeps working. The origin axis the v1 docstring promised and did not
    # carry, plus the two size columns that make a proof's length independent of its citations.
    #
    # `theory`/`topic` are stored rather than re-derived per report run: they were a function of the
    # module STRING, so every consumer recomputed them and one of them could drift.
    ("theory", "i2"), ("topic", "i4"), ("subject", "i4"), ("subject_kind", "i1"),
    ("solution_key", "i4"),
    ("role", "i1"), ("is_standalone", "i1"),
    #: Byte offset of the declaration in its file — the ordering key a module census needs.
    ("char_start", "i8"),
    #: The declaration's index among ALL declarations of `records.jsonl`. This is the atlas's own
    #: row index, written explicitly because it is also the shard's `prov` value: a shard row and an
    #: atlas row with the same integer are the same declaration, which is what makes the join exact
    #: on a corpus whose `decls.txt` carries 995 duplicated names.
    ("decl_ord", "i8"),
    #: The TARGET as the shard encodes it (`build.target_text`), in characters. `type_chars` above
    #: measures the pretty-printed `pp_type` instead, and the two are different surfaces — the shard
    #: trains on SOURCE. Both ship because a size question can mean either.
    ("stmt_chars", "i4"),
    #: Characters occupied by premise CITATIONS, and the proof with them excised. The second is the
    #: proof SKELETON: it answers "how long is this proof" without charging for how long the cited
    #: names happen to be. `-1` across the three when the alignment refused the row.
    ("prem_occ_chars", "i4"), ("proof_chars_skeleton", "i4"),
    ("n_prem_occ_src", "i4"), ("n_prem_occ_non_term", "i4"),
    # ── v3 (ATLAS_VERSION 3, 2026-09-25) — APPENDED. Premises the proof CITES that its recorded
    # BASE does not carry, re-resolved offline under the table's own boundary
    # (`scmd.data.premise_audit.reresolve_decl`). corpus_v5b's deps were resolved under
    # `(Mathlib., P2M.)` while the build declares four prefixes; these columns are how that defect
    # is read per row, and how its repair (corpus_v5c) is shown to have landed. `-1` when the row
    # has no deps record or the pass had no name table.
    ("n_resolved_outside_base", "i4"),
    #: The FLT boundary class alone — `Theorems.*` and `Definitions.*` — the class the 2026-09-25
    #: hand-check found real without exception.
    ("n_resolved_outside_base_flt", "i4"),
    #: Same-module private helpers the proof cites. Ambient under M1's resolver by construction.
    ("n_private_cited", "i4"),
    #: The deps record was extended by `tools/corpus/deps_patch.py` (its `patched` field).
    ("has_patch", "i1"),
)

#: `charge_basis` values. A column, not a log line, because the answer to "what fraction of the
#: corpus has a measurable sufficiency figure" is itself a finding.
CHARGE_BASIS: Final[dict[int, str]] = {
    0: "none — no spans and no used-constant record; the row carries -1 for every charge column",
    1: "spans — the union of `spans[].used_constants`, the elaborator's own answer",
}

#: Column name -> position, for readers that slice by name.
COLUMN_INDEX: Final[dict[str, int]] = {name: i for i, (name, _) in enumerate(COLUMNS)}


#: The `metrics.u16` sidecar's columns, in ORDER — the ONE definition. `tools/corpus/shard_metrics.py`
#: writes them and `tools/corpus/v5_filter.py` and `scmd.data.shard.geometry_selection` read them,
#: and until this constant existed the six-name tuple was written out as a literal in all three
#: places. Two copies of a rule are two rules.
#:
#: THE FIRST SIX ARE POSITIONAL AND FROZEN. `geometry_selection` selects rows by these names, and a
#: shard built before a widening must stay readable, so new columns APPEND and never reorder.
METRICS_U16_COLUMNS: Final[tuple[str, ...]] = (
    # ── frozen: the geometry budgets, all from the ragged offsets alone ──
    "target_len", "proof_len", "n_premises", "max_premise_len", "sum_premise_len", "n_spans",
    # ── appended: the pointer scan, equally free (one pass over `proof.u16`) ──
    #: Premise uses WITH REPETITION — every position where the proof cites a premise. A label
    #: `>= vocab_size` is a pointer (`manifest.extra.labels = "dep_indexed_v1"`).
    "n_prem_uses",
    #: How many DISTINCT premises the proof actually points at. A repeated pointer to one dep does
    #: not supervise a second slot, so the two counts answer different questions.
    "n_prem_uses_distinct",
    #: Gold slots the proof never points at — `n_premises - n_prem_uses_distinct`. GAP-M4-002's
    #: corpus-wide count, per row.
    "n_gold_unpointed",
)


def row_for(decl, dep, *, library_id: int, module_id: int, keyword_id: int, file_ok: bool,
            n_file_problems: int = 0,
            shape: TermShape, proof: ProofShape, prem: PremiseStats | None,
            charged: ChargeCounts | None,
            theory_id: int = -1, topic_id: int = -1, subject_id: int = -1,
            solution_key_id: int = -1, decl_ord: int = -1, stmt_chars: int = -1,
            occ: tuple[int, int, int] | None = None,
            outside: tuple[int, int, int] | None = None) -> tuple[int, ...]:
    """Assemble one row in `COLUMNS` order. Pure; the driver owns every id table.

    `None` for `dep`, `prem` or `charged` writes `-1` across that block rather than `0`, because a
    declaration with no `deps.jsonl` record is not a declaration with an empty `BASE` — that
    distinction is the whole of GAP-RUNS-009's 13,926-row finding, and a pass that encodes both as
    zero cannot recover it.
    """
    miss = -1
    row: list[int] = [
        library_id, module_id, keyword_id,
        int(bool(decl.get("is_thm"))), int(bool(decl.get("is_private"))),
        int(bool(decl.get("has_tactic_proof"))), int(bool(file_ok)),
        int(n_file_problems), len(decl.get("opens", ()) or ()),

        shape.chars, shape.lines, shape.atoms, shape.distinct_atoms, shape.depth,
        shape.nodes, shape.dag_nodes, int(shape.truncated),
        shape.n_binder_explicit, shape.n_binder_implicit, shape.n_binder_instance,
        shape.n_binder_strict_implicit, shape.n_arrows, shape.concl_chars, shape.concl_depth,

        proof.chars, proof.lines, proof.atoms, proof.max_indent,
        int(proof.is_term_mode), int(proof.is_degenerate),
        int(proof.has_sorry), int(proof.has_native_decide),
        proof.n_tactics, proof.max_depth, proof.n_distinct_kinds,
        proof.family("have"), proof.family("rw"), proof.family("simp"), proof.family("auto"),
        proof.family("case"), proof.family("close"), proof.family("intro"), proof.family("other"),
    ]
    if dep is None:
        row += [miss] * 9 + [0]
    else:
        row += [
            int(dep.get("n_deps", 0)), int(dep.get("n_ambient", 0)),
            int(dep.get("n_unresolved", 0)), int(dep.get("n_confirmed", 0)),
            int(dep.get("n_unconfirmed", 0)), int(dep.get("n_ambiguous", 0)),
            len(dep.get("shadowed", ()) or ()), int(dep.get("n_dot_on_local", 0)),
            int(dep.get("n_used_constants", 0)), 1,
        ]
    if prem is None:
        row += [miss] * 12
    else:
        row += [
            prem.n_indexed, prem.n_unindexed, prem.chars_sum, prem.chars_max,
            prem.atoms_sum, prem.atoms_max, prem.n_thm, prem.n_same_module,
            prem.n_same_theory, prem.n_same_library, prem.n_cross_library, prem.max_distance,
        ]
    if charged is None:
        row += [0, miss, miss, miss, miss, miss, miss, miss]
    else:
        row += [charged.basis, charged.n_charged, charged.n_charged_premise,
                charged.n_outside_base, charged.n_deps_uncharged,
                charged.n_charged_thm, charged.n_thm_outside_base,
                charged.n_thm_outside_base_manual]
    # ── v2 ────────────────────────────────────────────────────────────────────────────────────
    # Every id is the DRIVER's, as for `library`/`module`/`keyword`: this module owns the rules and
    # never a table. The rules themselves run here so that a caller cannot pass a subject computed
    # by a different regex than the one `SUBJECT_RULES` declares.
    module = str(decl.get("module") or "")
    full_name = str(decl.get("full_name") or "")
    _subject, subject_kind = subject_of(module)
    role = role_of(module, full_name)
    occ_chars, occ_n, occ_non_term = occ if occ is not None else (-1, -1, -1)
    skeleton = -1 if (occ_chars < 0 or proof.chars < 0) else max(proof.chars - occ_chars, 0)
    row += [
        theory_id, topic_id, subject_id, subject_kind, solution_key_id,
        role, is_standalone_of(role, bool(decl.get("is_private"))),
        int(decl.get("char_start") or 0), int(decl_ord),
        int(stmt_chars), occ_chars, skeleton, occ_n, occ_non_term,
    ]
    # ── v3 ────────────────────────────────────────────────────────────────────────────────────
    row += list(outside) if (outside is not None and dep is not None) else [miss, miss, miss]
    row.append(int(bool(dep is not None and dep.get("patched"))))
    if len(row) != len(COLUMNS):
        raise AssertionError(f"row has {len(row)} fields, COLUMNS declares {len(COLUMNS)}")
    return tuple(row)
