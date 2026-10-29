"""Premises a gold proof CITES but BASE does not carry — measured two ways, with no Lean.

WHY THIS MODULE EXISTS (2026-09-25)
───────────────────────────────────
Measured over the whole of corpus_v5b on node1: **22.5% of rows have a gold proof that names a
premise-universe constant with no BASE slot** (FLT flagship solutions 57.8%, P2M helpers 28.9%,
mathlib 8.1%). Such a name reaches the model as vocabulary tokens, never as a pointer, so the row
trains it to spell a library name from memory — the exact shortcut the randomised-name design exists
to remove. On the `file` split, 70% of the affected held-out rows had every missing name spelled out
in some TRAIN row, so held-out pass@k rewards recall.

The root cause is a BOUNDARY, not a lexer: `canon_v9/deps.jsonl` was resolved with
`premise_prefixes = (Mathlib., P2M.)` — the declarations it records agree with that boundary at 0.89
against 0.625 for the four-prefix union the build declares — so every `Theorems.*`/`Definitions.*`
citation was classified AMBIENT and never occupied a slot. Two secondary mechanisms add to it:

  * `resolve_deps` sends a same-module PRIVATE hit to `ambient`, because `NameUniverse.is_premise`
    reads only the public table (`scmd/lean/ambient.py:281`). "Private is never a premise" is true
    across modules and false inside one — and FLT solution files are built from private helpers.
  * `build_examples` reads `deps_by_name.get(name, ())` (`scmd/data/build.py:428`), so a row with NO
    deps record ships with an empty BASE whatever its proof cites.

TWO INSTRUMENTS, BECAUSE THEY ANSWER DIFFERENT QUESTIONS
────────────────────────────────────────────────────────
  `reresolve_decl`       RECORD level. `lean_atoms` over the declaration's own `proof_source`, then
                         M1's own `resolve_deps` with exact scopes (namespace, `open`s, module) under
                         the boundary the caller hands it. Answers "what SHOULD deps have been",
                         which is what a patch needs. `boundary_agreement` runs it under several
                         boundaries and reports which one reproduces a recorded deps file — the
                         check that pinned the root cause, kept as a standing instrument.
  `literal_outside_base` SHARD level. Decodes a row's proof with every pointer replaced by a
                         sentinel and reports premise-universe names still written in it. Answers
                         "what does the MODEL actually see spelled out", on any shard, from the
                         arrays alone — v2, v5b and v5c alike, before and after a repair.

Neither is the elaborator. The lexer has no `isBinder`, so binders are approximated with
`local_binders` (over-collecting, which can only UNDER-count here) and tactic words at a tactic head
are skipped. Calibrated 2026-09-25: re-resolution reproduces the recorded deps exactly on 90.5% of
mathlib declarations (precision 0.988, recall 0.952 at the name level), and every hand-checked
`Theorems`/`Definitions` addition was a real citation while about half the MATHLIB-class additions
were noise — which is why the class split is the interface, not a total.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Final, Iterable, Mapping, Sequence

from scmd.lean.ambient import (AUTOMATION_TACTICS, LEAN_KEYWORDS, NON_IDENTIFIER_TOKENS,
                               STRUCTURAL_TACTICS, NameUniverse)
from scmd.lean.deps import (Atom, Scopes, is_tactic_head, lean_atoms, local_binders, namespace_of,
                            resolve, resolve_deps)

#: The class of a constant that must NOT be ambient but was, the private class, and the rest.
#: A class is the premise prefix the constant's module starts with, minus its dot — so a
#: mathlib-only universe yields only `Mathlib`, and the four-source v5 universe yields the four
#: source names. `private` is reported apart because the fix for it is a POLICY (may a same-module
#: private helper occupy a slot?), where the other classes are a boundary defect.
PRIVATE: Final[str] = "private"
#: The classes the 2026-09-25 hand-check found to be real citations without exception.
FLT_BOUNDARY: Final[tuple[str, ...]] = ("Theorems", "Definitions")

#: Words that are TACTICS when they head a tactic, and that also name a root-level constant, so a
#: lexer resolves them. Measured: `symm` alone was the 5th most frequent "missing premise" in the
#: first v5b pass (1,568 rows) and is the tactic every time it heads a line. Skipped ONLY at a tactic
#: head (`is_tactic_head(paren_heads=False)`), so `exact symm h` still counts.
TACTIC_WORDS: Final[frozenset[str]] = frozenset(STRUCTURAL_TACTICS | AUTOMATION_TACTICS | {
    "symm", "trans", "refl", "exfalso", "congr", "ext", "left", "right", "use", "exists", "lift",
    "push_neg", "contrapose", "contrapose!", "nontriviality", "classical", "infer_instance",
    "module", "peel", "absurd", "subsingleton", "zify", "qify", "lift_lets", "norm_num1",
    "ring_nf", "noncomm_ring", "linear_combination", "filter_upwards", "wlog", "inhabit",
    "split_ifs", "simp_rw", "erw", "rw_mod_cast", "assumption_mod_cast", "fin_cases",
    "mod_cases", "compute_degree", "monicity", "algebraize", "tfae_have", "tfae_finish",
    "choose", "borelize", "field_simp", "grind", "order", "cancel_denoms",
})

#: What `literal_outside_base` puts where a pointer was. Not an identifier to `lean_atoms`, and
#: spaced so it can never fuse with a neighbouring token into a name.
SENTINEL: Final[str] = " ⟪⟫ "


def premise_class(name: str, universe: NameUniverse) -> str | None:
    """Which premise class `name` belongs to under `universe`'s boundary; `None` when ambient/absent.

    Public names are classed by the premise prefix their module starts with. A private name is
    `PRIVATE` when its module is inside the boundary — the caller decides separately whether it was
    reachable (same module), because `resolve` already only returns a private hit from its own
    module.
    """
    m = universe.modules.get(name)
    if m is not None:
        for p in universe.premise_prefixes:
            if m.startswith(p):
                return p.rstrip(".")
        return None
    pm = universe.private_modules.get(name)
    if pm is not None and pm.startswith(universe.premise_prefixes):
        return PRIVATE
    return None


_PRIVATE_MANGLED = re.compile(r"^_private\.(?:.*?\.)?0\.(.+)$")


def demangle_private(name: str) -> str:
    """`_private.0.Foo.bar` (and `_private.<Module>.0.Foo.bar`) -> `Foo.bar`; anything else as is.

    `spans[].used_constants` carries a private constant in Lean's MANGLED form — measured on
    canon_v9, e.g. `_private.0.AlgebraicCurve.Place.ord_nonneg_of_mem` — while the name table keys
    it by user name. Without this a private helper the elaborator charged is invisible to every
    charge count."""
    m = _PRIVATE_MANGLED.match(name)
    return m.group(1) if m else name


def premise_predicate(universe: NameUniverse):
    """`is_premise` that also admits an in-boundary PRIVATE name, mangled or not. For charge counts
    over `used_constants`; `NameUniverse.is_premise` alone reads only the public table."""
    def pred(name: str) -> bool:
        return premise_class(demangle_private(name), universe) is not None
    return pred


def outside_counts(decl: Mapping[str, Any], recorded: Iterable[str] | None,
                   universe: NameUniverse, *, module: str | None = None) -> tuple[int, int, int]:
    """`(n_resolved_outside_base, n_resolved_outside_base_flt, n_private_cited)` for one record —
    the atlas's v3 columns, from `reresolve_decl` and `delta`."""
    rr = reresolve_decl(decl, universe, module=module)
    d = delta(recorded, rr)
    public = sum(len(v) for k, v in d.added.items() if k != PRIVATE)
    flt = sum(len(d.added.get(k, ())) for k in FLT_BOUNDARY)
    return public, flt, len(d.added.get(PRIVATE, ()))


def _term_atoms(proof: str) -> list[Atom]:
    """`lean_atoms` minus what cannot be a constant reference: dot-on-term atoms, keyword-shaped
    tokens, and a tactic word standing at a tactic head. The same exclusions `align.dep_occurrences`
    applies before it will label an atom, so both instruments and the builder agree on what counts."""
    out = []
    for a in lean_atoms(proof):
        if a.dot_on_term or a.text in NON_IDENTIFIER_TOKENS or a.text in LEAN_KEYWORDS:
            continue
        if a.text in TACTIC_WORDS and is_tactic_head(proof, a.char_start, paren_heads=False):
            continue
        out.append(a)
    return out


# ══ record level ═════════════════════════════════════════════════════════════════════════════════


@dataclass(frozen=True)
class Reresolution:
    """One declaration re-resolved offline. `cats` classes every name in `deps` and `private`."""

    full_name: str
    deps: tuple[str, ...]
    private: tuple[str, ...]
    cats: Mapping[str, str]
    confirmed: frozenset[str] = field(default_factory=frozenset)


def used_constants_of(decl: Mapping[str, Any]) -> frozenset[str]:
    """The elaborator's own charge for a record: the union of `spans[].used_constants`, with every
    private constant DEMANGLED (`_private.0.X` -> `X`) so it compares against the name table's user
    names. Without the demangling the private class confirmed at 0.0 on canon_v9 (2026-09-25) — a
    comparison defect, not a finding."""
    return frozenset(demangle_private(c) for sp in decl.get("spans") or ()
                     for c in sp.get("used_constants") or ())


def reresolve_decl(decl: Mapping[str, Any], universe: NameUniverse, *,
                   module: str | None = None) -> Reresolution:
    """Re-resolve one `records.jsonl` declaration under `universe`'s boundary, with no Lean.

    `resolve_deps` is M1's own resolver, called with the record's exact scopes; the only inputs this
    module supplies are the atoms (lexer, not infotree) and the binders (`local_binders` over the
    statement and proof, passed as `extra_binders` — which can only REMOVE candidates). It runs with
    `stop_at_colon=True`, the label builder's own setting: the default over-collects the TYPE of a
    `have h : T := …` and with it every constant `T` names, which on canon_v9 dropped recorded deps
    from 187,733 rows' re-resolution (2026-09-25). Private
    same-module hits come back in `ambient` from `resolve_deps` (see the module docstring) and are
    separated here into `private`. `confirmed` is the subset the elaborator's `used_constants`
    charges — the precision signal a patch ledger reports.
    """
    proof = decl.get("proof_source") or ""
    stmt = decl.get("stmt_source") or ""
    full = decl["full_name"]
    mod = module if module is not None else decl.get("module", "")
    used = used_constants_of(decl)
    res = resolve_deps(full_name=full, source_name=decl.get("source_name") or full, module=mod,
                       atoms=_term_atoms(proof), universe=universe,
                       opens=tuple(decl.get("opens") or ()),
                       prefix_source=decl.get("prefix_source") or "", used_constants=used,
                       extra_binders=local_binders(stmt, proof, stop_at_colon=True))
    private = tuple(a for a in res.ambient if premise_class(a, universe) == PRIVATE)
    cats = {n: premise_class(n, universe) or "?" for n in (*res.deps, *private)}
    confirmed = frozenset(n for n in cats if n in used)
    return Reresolution(full_name=full, deps=tuple(res.deps), private=private, cats=cats,
                        confirmed=confirmed)


@dataclass(frozen=True)
class Delta:
    """Re-resolved minus recorded, by class. `lost` is recorded-but-not-re-resolved: instrument
    disagreement, reported so a calibration is never read off `added` alone."""

    added: Mapping[str, tuple[str, ...]]
    lost: tuple[str, ...]


def delta(recorded: Iterable[str] | None, rr: Reresolution) -> Delta:
    rec = set(recorded or ())
    added: dict[str, list[str]] = {}
    for n in (*rr.deps, *rr.private):
        if n not in rec:
            added.setdefault(rr.cats.get(n, "?"), []).append(n)
    return Delta(added={k: tuple(v) for k, v in added.items()},
                 lost=tuple(n for n in rec if n not in set(rr.deps)))


def boundary_agreement(decls: Iterable[tuple[Mapping[str, Any], Sequence[str]]],
                       arms: Mapping[str, NameUniverse]) -> dict[str, Any]:
    """Which boundary reproduces a recorded deps file? Per arm, the fraction of declarations whose
    re-resolved `deps` EQUAL the recorded set.

    The instrument's own ceiling is ~0.9 (lexer vs infotree), so the reading is comparative: the
    arm at the ceiling is the boundary the file was resolved under. On canon_v9's P2M sample
    (8,460 declarations, 2026-09-25): `(Mathlib., P2M.)` 0.89, the four-prefix union 0.625.
    """
    n = 0
    eq: Counter[str] = Counter()
    for decl, recorded in decls:
        n += 1
        rec = set(recorded)
        for arm, u in arms.items():
            eq[arm] += set(reresolve_decl(decl, u).deps) == rec
    return {"n": n, "agreement": {arm: (eq[arm] / n if n else 0.0) for arm in arms}}


# ══ the patch ════════════════════════════════════════════════════════════════════════════════════

#: Why an addition was NOT written. Each is a rule `build_examples` would otherwise apply to the
#: WHOLE ROW — an unrenderable or position-impossible dep drops the block, not the dep — so a patch
#: that skipped these checks would silently delete the rows it set out to repair.
REFUSE_UNRENDERABLE: Final[str] = "unrenderable"        # no `pp_type` record and not in the bank
REFUSE_POSITION: Final[str] = "position_impossible"    # self, or declared at/after the target
REFUSE_COLLISION: Final[str] = "suffix_collision"      # would take pointers from an existing dep
REFUSE_KMAX: Final[str] = "over_k_max"


@dataclass(frozen=True)
class PatchDecision:
    accepted: tuple[str, ...]
    refused: Mapping[str, str]            # name -> reason
    unpointed: tuple[str, ...]            # accepted, but no occurrence the label builder would point


def _pointer_counts(proof: str, deps: Sequence[str], stmt: str,
                    uncertain: Sequence[str]) -> Counter[str]:
    from scmd.tok.align import dep_occurrences
    al = dep_occurrences(proof, deps, stmt_source=stmt, uncertain=uncertain)
    return Counter(o.dep for o in al.occurrences)


def plan_patch(*, target: str, module: str, char_start: Any, proof: str, stmt: str,
               recorded: Sequence[str], additions: Sequence[str], uncertain: Sequence[str] = (),
               typed: Any, bank: Any, positions: Mapping[str, tuple[str, int]],
               k_max: int) -> PatchDecision:
    """Decide which `additions` may join a declaration's deps, applying the builder's own rules.

    Reuses `scmd.data.build.position_impossible` (the rule `build_examples` drops a row by) and
    `scmd.tok.align.dep_occurrences` (the rule that makes pointers), so a patched deps file cannot
    disagree with the build about what an addition does. Additions are considered in order and each
    is checked against the deps accepted so far, which is what makes `over_k_max` and
    `suffix_collision` well defined.
    """
    from scmd.data.build import position_impossible

    deps = list(recorded)
    base_counts = _pointer_counts(proof, deps, stmt, uncertain) if additions else Counter()
    accepted: list[str] = []
    refused: dict[str, str] = {}
    for name in additions:
        if name in deps:
            continue
        if name not in typed and name not in bank:
            refused[name] = REFUSE_UNRENDERABLE
            continue
        if position_impossible(target, module, char_start, [name], positions):
            refused[name] = REFUSE_POSITION
            continue
        if len(deps) + 1 > k_max:
            refused[name] = REFUSE_KMAX
            continue
        trial = _pointer_counts(proof, [*deps, name], stmt, uncertain)
        if any(trial[d] < base_counts[d] for d in deps):
            refused[name] = REFUSE_COLLISION
            continue
        deps.append(name)
        accepted.append(name)
        base_counts = trial
    unpointed = tuple(n for n in accepted if base_counts[n] == 0)
    return PatchDecision(accepted=tuple(accepted), refused=refused, unpointed=unpointed)


# ══ shard level ══════════════════════════════════════════════════════════════════════════════════


def _in_case_header(text: str, start: int) -> bool:
    """`case h2.cons => …`: everything between `case` and `=>` on that line is a goal TAG."""
    ls = text.rfind("\n", 0, start) + 1
    line_end = text.find("\n", start)
    line = text[ls:line_end if line_end >= 0 else len(text)]
    head = line.lstrip()
    if not head.startswith("case "):
        return False
    arrow = line.find("=>")
    return arrow >= 0 and start - ls < arrow


def _heads_a_tactic_block(text: str, a: Atom) -> bool:
    """The atom stands where a TACTIC begins AND the text around it is tactic syntax.

    `is_tactic_head` alone calls position 0 a head, which is right for a `by` block and wrong for a
    term-mode proof whose first token is the constant it applies (`lift_lt_aleph_natCast`). So a
    head counts only inside a proof that opens with `by`, or right after a `by` word."""
    if not is_tactic_head(text, a.char_start, paren_heads=False):
        return False
    if text.lstrip().startswith("by"):
        return True
    i = a.char_start - 1
    while i >= 0 and text[i] in " \t":
        i -= 1
    return text[max(0, i - 1):i + 1] == "by" and (i < 2 or not text[i - 2].isalnum())


def _not_a_term_reference(text: str, a: Atom) -> bool:
    """Positions where a resolvable identifier is SYNTAX, not a citation (corpus-master's fix C,
    2026-09-25; 3 of 30 hand-classified mathlib `in_base_unpointed` findings on mini_B2 were these):
    a case-alternative label (`| zero =>`, the label builder's own `_is_alternative_label`), a
    `case tag =>` header, and an undotted atom heading a tactic (`by cat_disch` — a tactic macro that
    shares its name with a constant). The label builder already leaves all three unpointed; this
    stops the AUDIT from counting them as premises it failed to point."""
    from scmd.tok.align import _is_alternative_label
    if _is_alternative_label(text, a.char_start, a.char_end):
        return True
    if _in_case_header(text, a.char_start):
        return True
    return "." not in a.text and _heads_a_tactic_block(text, a)


def decode_with_sentinel(ids: Sequence[int], tok: Any, vocab_size: int) -> tuple[str, int]:
    """A shard proof as text, every pointer (`id >= vocab_size`) replaced by `SENTINEL`.

    Decodes each maximal run of vocabulary ids in ONE call, never id by id: the layout codec's
    markers span tokens, and a per-id decode drops the spaces between words — which fuses two names
    into one atom and silently changes what is counted. Returns `(text, n_pointers)`.
    """
    parts: list[str] = []
    run: list[int] = []
    n_ptr = 0
    for x in ids:
        x = int(x)
        if x >= vocab_size:
            n_ptr += 1
            if run:
                parts.append(tok.decode(run))
                run = []
            parts.append(SENTINEL)
        else:
            run.append(x)
    if run:
        parts.append(tok.decode(run))
    return "".join(parts), n_ptr


@dataclass(frozen=True)
class LiteralFinding:
    """A premise-universe constant written as vocabulary in a shard proof."""

    written: str
    name: str
    cls: str
    in_base: bool      # the row's deps DO carry it — a slot exists, the occurrence is unpointed


def literal_outside_base(proof_text: str, target_text: str, decl: str, universe: NameUniverse, *,
                         module: str = "", deps: Iterable[str] = ()) -> list[LiteralFinding]:
    """Premise-universe constants still WRITTEN in a decoded shard proof.

    Each atom is resolved with M1's `resolve` in the declaration's namespace (from `decl`) and, when
    given, its module (private visibility). A shard row carries no `open` list, so a name written
    relative to an `open` is not found: this is a LOWER bound, and says so in every report.

    Not counted: locals (`local_binders` over target and proof), dot-on-term atoms, keyword-shaped
    tokens, a tactic word at a tactic head, the declaration's own name, and a name also written in
    the TARGET — the model can copy that one, so it is not memorisation. `deps`, when given, splits the findings into "no slot
    at all" and "slot exists, occurrence left unpointed" (`in_base`), which are different defects:
    the first is BASE, the second is the label builder.
    """
    scopes = Scopes(namespace=namespace_of(decl), opens=(), module=module)
    binders = local_binders(target_text, proof_text)
    in_target = {a.text for a in lean_atoms(target_text)}
    base = set(deps)
    out: list[LiteralFinding] = []
    for a in _term_atoms(proof_text):
        if a.text in binders or a.text in in_target:
            continue
        if _not_a_term_reference(proof_text, a):
            continue
        head = a.text.split(".", 1)[0]
        if "." in a.text and head in binders:
            continue                      # `h.symm`: field notation on a local
        r = resolve(a.text, scopes, universe, blocked=frozenset(binders))
        if r is None:
            continue
        # The declaration's OWN name is never a premise of itself: a statement names it in its
        # header and a recursive proof calls it. The target audit flagged 995 of 997 sampled mini_C
        # rows for this alone (2026-09-27), which is the instrument talking, not the corpus.
        if r.name == decl:
            continue
        cls = premise_class(r.name, universe)
        if cls is None:
            continue
        if r.name in in_target:
            continue
        out.append(LiteralFinding(written=a.text, name=r.name, cls=cls, in_base=r.name in base))
    return out


def summarise_findings(findings: Sequence[LiteralFinding]) -> dict[str, int]:
    """Per-class counts of DISTINCT names, excluding `in_base` (reported under its own key)."""
    by: Counter[str] = Counter()
    seen: set[str] = set()
    for f in findings:
        if f.name in seen:
            continue
        seen.add(f.name)
        by["in_base_unpointed" if f.in_base else f.cls] += 1
    return dict(by)


# ══ a whole shard ════════════════════════════════════════════════════════════════════════════════


def tokenizer_key_for(tokenizer_id: str) -> str:
    """The artifact key whose bytes hash to a shard's `tokenizer_id`. Never a guess: a shard is only
    decodable by the tokenizer it was built with, and no other artifact is substituted."""
    from scmd.tok.artifacts import ARTIFACTS
    from scmd.tok.artifacts import tokenizer_id as _tid
    for key in ARTIFACTS:
        try:
            if _tid(key) == tokenizer_id:
                return key
        except FileNotFoundError:
            continue
    raise KeyError(f"no committed tokenizer artifact hashes to {tokenizer_id}")


@dataclass(frozen=True)
class RowContext:
    """What the audit knows about a shard row beyond its arrays. Every field is optional: a shard
    without an atlas is still auditable, only coarser (no module => no private class)."""

    module: str = ""
    group: str = "ALL"
    split_file: int = -1              # 0 train, 1 held out, -1 unknown
    deps: tuple[str, ...] = ()


def audit_row(reader: Any, i: int, tok: Any, universe: NameUniverse,
              ctx: RowContext = RowContext()) -> tuple[int, list[LiteralFinding]]:
    """`(n_pointers, findings)` for shard row `i`."""
    ex = reader.example(i)
    v = reader.manifest.geometry.vocab_size
    proof, n_ptr = decode_with_sentinel(ex["proof"], tok, v)
    # Sentinel-decoded, like the proof: a target-pointer shard (corpus_v5c) carries ids >= V in the
    # target, and a plain decode silently writes `<unk>` for each of them.
    target, _n = decode_with_sentinel(ex["target"], tok, v)
    return n_ptr, literal_outside_base(proof, target, ex["decl"], universe, module=ctx.module,
                                       deps=ctx.deps)


def audit_target(reader: Any, i: int, tok: Any, universe: NameUniverse,
                 ctx: RowContext = RowContext()) -> tuple[int, list[LiteralFinding]]:
    """`(n_target_pointers, findings)`: premise-universe names still WRITTEN in row `i`'s TARGET.

    On a target-pointer shard (corpus_v5c, ruling 2) every constant the statement names should be a
    pointer, so a finding here is either a constant with no slot (`in_base=False`) or one the target
    labeller left spelled out (`in_base=True`). On a pre-v5c shard every name is text and this is a
    census of the statement's vocabulary, not a defect."""
    ex = reader.example(i)
    v = reader.manifest.geometry.vocab_size
    target, n_ptr = decode_with_sentinel(ex["target"], tok, v)
    return n_ptr, literal_outside_base(target, "", ex["decl"], universe, module=ctx.module,
                                       deps=ctx.deps)


@dataclass
class ShardAudit:
    """Aggregates `audit_row` results. Rates are over rows; every count is kept so a report can
    re-derive any rate it quotes. `outside` excludes `in_base` findings — those have a slot and are
    the label builder's defect, counted apart as `in_base_unpointed`."""

    by_group: dict[str, Counter] = field(default_factory=dict)
    names_by_class: dict[str, Counter] = field(default_factory=dict)
    train_names: set = field(default_factory=set)
    test_rows: list = field(default_factory=list)

    def add(self, ctx: RowContext, n_ptr: int, findings: Sequence[LiteralFinding]) -> None:
        out = {f.name: f.cls for f in findings if not f.in_base}
        unp = {f.name for f in findings if f.in_base}
        classes = set(out.values())
        for g in dict.fromkeys(("ALL", ctx.group)):
            c = self.by_group.setdefault(g, Counter())
            c["rows"] += 1
            c["pointers"] += n_ptr
            c["rows_outside"] += bool(out)
            c["names_outside"] += len(out)
            c["rows_in_base_unpointed"] += bool(unp)
            for cls in classes:
                c[f"rows:{cls}"] += 1
            c["rows_flt_boundary"] += bool(classes & set(FLT_BOUNDARY))
        for n, cls in out.items():
            self.names_by_class.setdefault(cls, Counter())[n] += 1
        if ctx.split_file == 0:
            self.train_names.update(out)
        elif ctx.split_file == 1 and out:
            self.test_rows.append(tuple(out))

    def add_target(self, ctx: RowContext, n_ptr: int, findings: Sequence[LiteralFinding]) -> None:
        """The TARGET's side of the same census (`audit_target`)."""
        out = {f.name for f in findings if not f.in_base}
        unp = {f.name for f in findings if f.in_base}
        for g in dict.fromkeys(("ALL", ctx.group)):
            c = self.by_group.setdefault(g, Counter())
            c["target_pointers"] += n_ptr
            c["rows_target_outside"] += bool(out)
            c["rows_target_in_base_unpointed"] += bool(unp)

    def summary(self) -> dict[str, Any]:
        groups = {}
        for g, c in self.by_group.items():
            r = c["rows"] or 1
            groups[g] = {**dict(c), "frac_rows_outside": c["rows_outside"] / r,
                         "frac_rows_target_outside": c["rows_target_outside"] / r,
                         "frac_rows_target_in_base_unpointed":
                             c["rows_target_in_base_unpointed"] / r,
                         "frac_rows_flt_boundary": c["rows_flt_boundary"] / r,
                         "frac_rows_in_base_unpointed": c["rows_in_base_unpointed"] / r,
                         **{f"frac_{k}": c[k] / r for k in c if k.startswith("rows:")}}
        n_test = len(self.test_rows)
        all_seen = sum(all(n in self.train_names for n in row) for row in self.test_rows)
        n_names = sum(len(row) for row in self.test_rows)
        seen = sum(n in self.train_names for row in self.test_rows for n in row)
        return {"groups": groups,
                "distinct_names": {k: len(v) for k, v in self.names_by_class.items()},
                "top_names": {k: v.most_common(25) for k, v in self.names_by_class.items()},
                "test_exposure": {"test_rows_outside": n_test,
                                  "frac_rows_all_names_in_train": all_seen / n_test if n_test else None,
                                  "frac_names_in_train": seen / n_names if n_names else None},
                "lower_bound": "names written relative to an `open` are not found: a shard row "
                               "carries no open list"}
