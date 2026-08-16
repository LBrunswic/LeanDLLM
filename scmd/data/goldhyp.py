"""GAP-M2-008: the gold proofs re-elaborated against HYPOTHESIS-STYLE targets.

WHY THIS MODULE EXISTS
──────────────────────
A hypothesis cannot be universe-polymorphic. A universe parameter is rigid inside its own
declaration, so a target whose gold proof applies one premise at two universes cannot be POSED in
the v1.2 substrate at all — not rendered badly, not verified slowly: not expressible
(`K-hypothesis-universes-are-rigid`). The rate cannot be estimated from the rendering pass, because
a premise renders fine and still cannot be used twice — so the measurement is the gold proofs
themselves, re-elaborated as the substrate would pose them:

    theorem <name> (scmd_p0 : β₀) … (scmd_p{K-1} : β_{K-1}) <own binders> : goal := π′

with each βᵢ a DEFEQ-verified rendering from `scmd.lean.hypo`'s bank (universes renumbered per
slot, exactly as `joint_scope` does) and π′ the gold proof with every dep occurrence rewritten to
its slot's name through the position-aware occurrence filter (GAP-M4-001). The same pass settles
three subsidiary questions nobody has measured: whether `rw` fires when the premise is a binder
whose type is defeq-but-not-syntactically-identical to the source form the proof was written
against; whether instance synthesis under `maxSynthPendingDepth 3` copes with K slots' worth of
local candidates (an explicit class binder IS a local instance —
`K-an-explicit-class-binder-is-a-local-instance`); and whether the occurrence filter can do the
substitution at all.

THE SCOPE IS THE DECLARATION'S OWN CONTEXT, AND THAT IS THE MEASUREMENT'S CONTROL
─────────────────────────────────────────────────────────────────────────────────
Every elaboration runs in `env_cache.declaration_context` — the scope where S3's oracle measured
these same proofs at **1.000**, and the project's own verification substrate (the target must not
exist in its own environment). A bare `import Mathlib` root pass would charge the substrate for the
target STATEMENT's context dependence (a mathlib source signature elaborates standalone at 7.7%),
which is a target-side rendering question and not this one. Because the baseline is 1.000 in this
exact scope, every failure this pass records is attributable to the substrate transformation alone:
the inserted binders, the renamed occurrences, or the harness that did the inserting.

ATTRIBUTION IS A COMMITTED CLASSIFIER, PINNED TO RECORDED ERROR STRINGS
───────────────────────────────────────────────────────────────────────
Only the `universe` class is substrate-INEXPRESSIBILITY, and `[S7b.thresholds]` gates it at
`hyp_gold_universe_frac_max`; the other classes are report-only because they are repairable in
principle and their split is the thing being measured. Per the pre-registration, the classifier
over-includes into `universe` on ambiguity (`of sort` in a type mismatch — the shape
`K-hypothesis-universes-are-rigid` recorded), EXCEPT for parse-shaped errors, which cannot be a
universe failure because Lean never reached elaboration: a parse error poisons the whole
declaration (S7's lesson) and is always the harness's fault.

BINDER NAMES ARE NEUTRAL `scmd_p{i}`, AS THE JOINT GATE RAN
───────────────────────────────────────────────────────────
The randomised-name interaction (collision, shadowing, morphology) is gated by the randomiser's own
checks; a collision failure here would be attribution noise. The CONTROL arm inverts this on the
sample tier: for a target whose every dep occurrence is written as its full atomic (undotted) name,
the slots are bound under the REAL names with the proof UNMODIFIED — the shadowing probe
(`T-a-binder-shadows-the-global-lemma`) guarantees the proof's references then resolve to the
binders — so that arm exercises the substrate with the substitution harness out of the loop, and
the difference between the arms over the same targets is the harness's measured contribution.

M1 REMAINS THE ONLY MODULE THAT SPAWNS LEAN. This driver asks `scmd.lean.pool` for sessions,
`scmd.lean.env_cache` for the context cut and `scmd.lean.corpus` for the chain discipline — one
prefix per chunk plus a small delta per target, never one full prefix per target (the S3 lesson
that took node1 from 90 GB to 2). It lives here and not in `scmd/lean/` for `nearmiss.py`'s
reason: this is M2's deliverable, and M1 must not import M2.
"""

from __future__ import annotations

import json
import re
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Final

#: Neutral slot binder names — deliberately not names mathlib could collide with, and the same
#: prefix `hypo.joint_scope` used, so the joint gate's scope note covers this pass too.
BINDER_PREFIX: Final[str] = "scmd_p"

MAIN_ARM: Final[str] = "main"
CONTROL_ARM: Final[str] = "control"
#: The DIAGNOSTIC arm, added 2026-08-02 after the fixture shakeout and clearly post-hoc: the main
#: arm renumbers each slot's universes (`joint_scope`'s committed assembly rule), which makes every
#: slot universe a DISTINCT rigid parameter from the target's own — so a premise applied at the
#: target's `Type u_2` fails `su_i_j =?= u_2` BY CONSTRUCTION, whatever the premise. The shakeout
#: measured that construction at 29 universe-classified failures plus `su_`-marked mismatches in
#: the rw class. This arm keeps the PRINTED universe names instead (slots may identify with each
#: other and with the target — the generality cost `renumber_universes` exists to avoid for
#: CALLERS), so main − shared decomposes the headline into "the committed assembly's rigidity"
#: and "rigidity no universe assembly can remove". Report-only; the gated keys read the main arm.
SHARED_ARM: Final[str] = "shared"

# ══ failure classes — the taxonomy `[S7b.thresholds]` pre-registered ═════════════════════════════
#: substrate-inexpressible: universe rigidity. THE GATED CLASS (`hyp_gold_universe_frac_max`).
CLASS_UNIVERSE: Final[str] = "universe"
#: instance synthesis through binders at K-scale (`hyp_gold_fail_instance_report_only`).
CLASS_INSTANCE: Final[str] = "instance"
#: `rw`/`simp only`/motive failures — form-sensitivity of a defeq-but-not-identical binder type
#: (`hyp_gold_fail_rw_motive_report_only`).
CLASS_RW_MOTIVE: Final[str] = "rw_motive"
#: ours: substitution defects, parse errors, names that stopped resolving
#: (`hyp_gold_fail_harness_report_only`).
CLASS_HARNESS: Final[str] = "harness"
#: a DEF premise bound as a hypothesis — added 2026-08-02 after the shakeout surfaced it as the
#: bulk of `other` (21 of 36): a binder of a def's TYPE is an opaque variable, not the def, so
#: `simp [slot]`/unfolding fails with "is not a proposition or let-declaration". Report-only
#: (`hyp_gold_fail_def_premise_report_only`), and arguably a SECOND inexpressibility class beside
#: the gated universe one — a Prop-typed hypothesis is as good as the constant by proof
#: irrelevance, a def-typed one is a different object. The gated class is NOT widened by this:
#: the fork fired on the pre-registered keys before this class existed.
CLASS_DEF_PREMISE: Final[str] = "def_premise"
#: what the classifier could not place (`hyp_gold_fail_other_report_only`).
CLASS_OTHER: Final[str] = "other"
FAILURE_CLASSES: Final[tuple[str, ...]] = (
    CLASS_UNIVERSE, CLASS_INSTANCE, CLASS_RW_MOTIVE, CLASS_HARNESS, CLASS_DEF_PREMISE,
    CLASS_OTHER)

# ══ skip reasons — rows that never reached the REPL, counted rather than silent ══════════════════
#: no deps: a zero-slot instance cannot fail the substrate, and including it would water the gate.
#: Excluded from the denominator and counted, so the rate can also be recomputed WITH them.
SKIP_ZERO_DEP: Final[str] = "zero_dep"
#: a dep has no bank rendering — already priced by `hyp_standalone_frac_min`
#: (`hyp_gold_excluded_no_rendering_report_only`; the double-counting guard).
SKIP_NO_RENDERING: Final[str] = "no_rendering"
#: `stmt_source` opens with neither `theorem` nor `lemma` — `Target.render` swaps names for
#: exactly these two, so anything else is outside the oracle's own machinery.
SKIP_NO_KEYWORD: Final[str] = "no_theorem_keyword"
#: control arm only: a dep's name is dotted, so it cannot legally be a binder name
#: (`T-a-dotted-name-is-not-a-binder`).
SKIP_CONTROL_INELIGIBLE: Final[str] = "control_ineligible"
SKIP_REASONS: Final[tuple[str, ...]] = (
    SKIP_ZERO_DEP, SKIP_NO_RENDERING, SKIP_NO_KEYWORD, SKIP_CONTROL_INELIGIBLE)


# ══ the classifier ═══════════════════════════════════════════════════════════════════════════════
#: Parse-shaped: Lean never reached elaboration, so nothing downstream of the string is measured.
#: Checked FIRST — a parse error cannot be a universe failure and is always ours.
_PARSE_MARKERS: Final[tuple[str, ...]] = (
    "unexpected token", "unexpected end of input", "invalid binder name",
    "invalid alternative name", "invalid 'universe'", "unknown tactic")
#: The gated class, over-inclusive by pre-registration. "of sort" is the shape
#: `K-hypothesis-universes-are-rigid` recorded; "universe" catches "stuck at solving universe
#: constraint" and "universe level metavariable" outright.
_UNIVERSE_MARKERS: Final[tuple[str, ...]] = ("universe", "of sort")
#: Instance synthesis. Deliberately NOT the bare substring "instance": `rw`'s "did not find
#: instance of the pattern" contains it and is a different failure.
_INSTANCE_MARKERS: Final[tuple[str, ...]] = (
    "failed to synthesize", "maxsynthpendingdepth", "typeclass")
_RW_MARKERS: Final[tuple[str, ...]] = (
    "motive is not type correct", "did not find instance of the pattern",
    "did not find an occurrence of the pattern", "could not unify",
    "simp made no progress", "`simp` made no progress", "type mismatch", "rewrite", "unfold")
_NAME_MARKERS: Final[tuple[str, ...]] = (
    "unknown identifier", "unknown constant", "ambiguous")
#: A def premise bound as a hypothesis, used where only the DEF would do (a simp set, an unfold).
_DEF_MARKERS: Final[tuple[str, ...]] = (
    "is not a proposition or let-declaration",)
#: A renumbered slot universe named in the message is universe rigidity whatever tactic surfaced
#: it — the shakeout measured `Eq.{su_0_0 + 1}` mismatches landing in the rw class. Added
#: 2026-08-02: a widening of the GATED class in its pre-registered over-inclusion direction.
_SU_VAR: Final[re.Pattern[str]] = re.compile(r"\bsu_\d+_\d+\b")


def classify_errors(messages: Sequence[str]) -> str:
    """One class for one failed elaboration, from every error message it produced.

    Priority: parse (harness) → def-premise → universe → instance → rw/motive → name (harness) →
    other. The universe checks run before the tactic-shaped ones because the pre-registration
    commits to over-including the gated class on ambiguity — mis-attribution then fires the fork
    early rather than never, which is the conservative direction. A message naming a renumbered
    `su_*` universe is the gated class whatever tactic surfaced it.
    """
    low = [" ".join(m.split()).lower() for m in messages]

    def has(markers: tuple[str, ...]) -> bool:
        return any(s in m for m in low for s in markers)

    if has(_PARSE_MARKERS):
        return CLASS_HARNESS
    if has(_DEF_MARKERS):
        return CLASS_DEF_PREMISE
    if has(_UNIVERSE_MARKERS) or any(_SU_VAR.search(m) for m in low):
        return CLASS_UNIVERSE
    if has(_INSTANCE_MARKERS):
        return CLASS_INSTANCE
    if has(_RW_MARKERS):
        return CLASS_RW_MOTIVE
    if has(_NAME_MARKERS):
        return CLASS_HARNESS
    return CLASS_OTHER


# ══ building one case ════════════════════════════════════════════════════════════════════════════
def insert_binders(stmt_source: str, binder_text: str) -> str | None:
    """The statement with the slot telescope inserted after the declaration's name.

    Mirrors `Target.render`'s own name scan so the two agree on where the name ends — including
    the swap `render` performs afterwards, which this insertion must not disturb. One extension:
    an explicit universe annotation (`theorem foo.{u}`) attaches `{` directly to the name's dot,
    where `render`'s scan stops; the annotation is stepped over so the binders land after it
    rather than inside it. Returns None when the statement opens with neither `theorem` nor
    `lemma` — those are the only keywords `Target.render` renames, so anything else is outside
    the oracle machinery this pass reuses.
    """
    from scmd.lean.verify import strip_attributes

    stmt = strip_attributes(stmt_source).strip()
    for kw in ("theorem ", "lemma "):
        i = stmt.find(kw)
        if i < 0:
            continue
        k = i + len(kw)
        while k < len(stmt) and not stmt[k].isspace() and stmt[k] not in "(:{[":
            k += 1
        # `theorem foo.{u}` — the universe annotation is part of the head, not a binder.
        if k < len(stmt) and stmt[k] == "{" and k > 0 and stmt[k - 1] == ".":
            close = stmt.find("}", k)
            if close < 0:
                return None
            k = close + 1
        return f"{stmt[:k]} {binder_text}{stmt[k:]}"
    return None


def control_eligible(deps: Sequence[str]) -> bool:
    """Whether the control arm can bind these deps under their REAL names.

    A dotted name is not a legal binder (`T-a-dotted-name-is-not-a-binder`), so eligibility is
    every dep atomic. Atomic names have no abbreviated spelling, so the unmodified proof's
    references are the names themselves and the shadowing probe guarantees they resolve to the
    binders.
    """
    return bool(deps) and all("." not in d for d in deps)


@dataclass(frozen=True)
class GoldHypCase:
    """One declaration this pass elaborates, and the accounting of how it was built."""

    full_name: str
    arm: str
    code: str
    n_deps: int
    #: occurrences rewritten to slot names (0 in the control arm — the proof is unmodified).
    n_occurrences: int = 0
    #: deps named by no atom — their slots go unused, which is warnings only.
    n_unwritten: int = 0
    #: atoms matching two deps — left in their original spelling, resolving to the global.
    n_ambiguous: int = 0
    #: matched atoms excluded for syntactic position (GAP-M4-001's classes) — never rewritten.
    n_non_term: int = 0


def build_case(row: Mapping[str, Any], bank: Mapping[str, Any], *,
               arm: str = MAIN_ARM) -> tuple[GoldHypCase | None, str]:
    """`(case, "")` or `(None, skip reason)`. Pure — no Lean, no I/O.

    The declaration is assembled through the same machinery the pipeline uses: the binder type is
    the bank's rendering routed through `render_premise(style=HYP)` (the only route a bank slot may
    take — `_from_source` would mangle it), universes renumbered per slot as `joint_scope` does,
    the occurrence rewrite is `align.canonical_text` over `align.dep_occurrences`, and the final
    source is `Target.render` — prefix re-emitted, name swapped to `scmd_target`, `value_sep`
    preserved — with the `universe` declaration ahead of it all.
    """
    from scmd.data.premise import HYP, render_premise
    from scmd.lean.hypo import renumber_universes, universe_vars
    from scmd.lean.verify import Target
    from scmd.tok.align import canonical_text, dep_occurrences

    deps = list(dict.fromkeys(row["deps"]))
    if not deps:
        return None, SKIP_ZERO_DEP
    if any(d not in bank for d in deps):
        return None, SKIP_NO_RENDERING
    if arm == CONTROL_ARM and not control_eligible(deps):
        return None, SKIP_CONTROL_INELIGIBLE

    names = list(deps) if arm == CONTROL_ARM else \
        [f"{BINDER_PREFIX}{i}" for i in range(len(deps))]
    binders: list[str] = []
    universes: list[str] = []
    for i, d in enumerate(deps):
        rendering = bank[d]
        hyp_type = rendering.hyp_type if hasattr(rendering, "hyp_type") else str(rendering)
        if arm == SHARED_ARM:
            # The diagnostic: keep the PRINTED names, so slot universes may identify with each
            # other and with the target's own — see `SHARED_ARM`'s comment.
            ty, us = hyp_type, universe_vars(hyp_type)
        else:
            ty, us = renumber_universes(hyp_type, i)
        binders.append(f"({render_premise(names[i], ty, style=HYP)})")
        universes.extend(us)
    universes = list(dict.fromkeys(universes))

    stmt = insert_binders(row["stmt_source"], " ".join(binders))
    if stmt is None:
        return None, SKIP_NO_KEYWORD

    if arm == CONTROL_ARM:
        proof = row["proof_source"]
        n_occ = n_unwritten = n_ambiguous = n_non_term = 0
    else:
        al = dep_occurrences(row["proof_source"], deps)
        slots = {d: i for i, d in enumerate(deps)}
        proof = canonical_text(row["proof_source"], al.occurrences, names, slots)
        n_occ, n_unwritten = len(al.occurrences), len(al.unwritten)
        n_ambiguous, n_non_term = len(al.ambiguous), len(al.non_term)

    target = Target(full_name=row["full_name"], source_name=row["source_name"],
                    module=row["module"], stmt_source=stmt, header="",
                    prefix_source=row.get("prefix_source") or "",
                    value_sep=row.get("value_sep") or " := ",
                    opens=tuple(row.get("opens") or ()))
    head = f"universe {' '.join(universes)}\n" if universes else ""
    return GoldHypCase(full_name=row["full_name"], arm=arm, code=head + target.render(proof),
                       n_deps=len(deps), n_occurrences=n_occ, n_unwritten=n_unwritten,
                       n_ambiguous=n_ambiguous, n_non_term=n_non_term), ""


# ══ stats — foldable from the artifact alone, as every corpus pass requires ══════════════════════
@dataclass
class GoldHypStats:
    """Counts for one pass. Denominator discipline: `n_attempted` is MAIN-arm elaborations that
    reached the REPL; context failures and skips are outside it and counted beside it."""

    n_rows: int = 0
    n_attempted: int = 0
    n_ok: int = 0
    n_failed: int = 0
    n_context_failed: int = 0
    by_class: dict[str, int] = field(default_factory=dict)
    skips: dict[str, int] = field(default_factory=dict)
    n_control: int = 0
    n_control_ok: int = 0
    by_class_control: dict[str, int] = field(default_factory=dict)
    n_shared: int = 0
    n_shared_ok: int = 0
    by_class_shared: dict[str, int] = field(default_factory=dict)
    errors: dict[str, int] = field(default_factory=dict)

    @property
    def gold_elab_frac(self) -> float:
        return round(self.n_ok / self.n_attempted, 6) if self.n_attempted else 0.0

    @property
    def universe_frac(self) -> float:
        return round(self.by_class.get(CLASS_UNIVERSE, 0) / self.n_attempted, 6) \
            if self.n_attempted else 0.0

    def class_frac(self, cls: str) -> float:
        return round(self.by_class.get(cls, 0) / self.n_attempted, 6) if self.n_attempted else 0.0

    @property
    def control_ok_frac(self) -> float:
        return round(self.n_control_ok / self.n_control, 6) if self.n_control else 0.0

    @property
    def shared_ok_frac(self) -> float:
        return round(self.n_shared_ok / self.n_shared, 6) if self.n_shared else 0.0

    def as_dict(self) -> dict[str, Any]:
        d = dict(self.__dict__)
        d["gold_elab_frac"] = self.gold_elab_frac
        d["universe_frac"] = self.universe_frac
        d["control_ok_frac"] = self.control_ok_frac
        d["shared_ok_frac"] = self.shared_ok_frac
        d["errors"] = dict(sorted(self.errors.items(), key=lambda kv: -kv[1])[:20])
        return d


def observe_result(stats: GoldHypStats, res: Mapping[str, Any]) -> None:
    """Fold one per-target result row into the stats — a pure function of the artifact."""
    arm = res.get("arm") or MAIN_ARM
    if res.get("context_failed"):
        stats.n_rows += 1
        stats.n_context_failed += 1
        return
    skip = res.get("skip")
    if skip:
        if arm == MAIN_ARM:
            stats.n_rows += 1
            stats.skips[skip] = stats.skips.get(skip, 0) + 1
        return
    if arm == CONTROL_ARM:
        stats.n_control += 1
        if res.get("ok"):
            stats.n_control_ok += 1
        else:
            cls = str(res.get("class") or CLASS_OTHER)
            stats.by_class_control[cls] = stats.by_class_control.get(cls, 0) + 1
        return
    if arm == SHARED_ARM:
        stats.n_shared += 1
        if res.get("ok"):
            stats.n_shared_ok += 1
        else:
            cls = str(res.get("class") or CLASS_OTHER)
            stats.by_class_shared[cls] = stats.by_class_shared.get(cls, 0) + 1
        return
    stats.n_rows += 1
    stats.n_attempted += 1
    if res.get("ok"):
        stats.n_ok += 1
        return
    stats.n_failed += 1
    cls = str(res.get("class") or CLASS_OTHER)
    stats.by_class[cls] = stats.by_class.get(cls, 0) + 1
    err = " ".join(str(res.get("detail") or "?").split())[:70]
    stats.errors[err] = stats.errors.get(err, 0) + 1


def observe_record(stats: GoldHypStats, rec: Mapping[str, Any]) -> None:
    for res in (rec.get("results") or ()):
        observe_result(stats, res)


def summarise(records_path: Any) -> GoldHypStats:
    """The pass's figures re-derived from `goldhyp.jsonl` alone. No Lean toolchain."""
    st = GoldHypStats()
    with open(records_path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            observe_record(st, rec)
    return st


# ══ the drivers ══════════════════════════════════════════════════════════════════════════════════
def _elaborate(session: Any, env: int | None, case: GoldHypCase, *,
               timeout_s: int, record_code: bool = False) -> dict[str, Any]:
    """One declaration through the REPL, with the verdict and its class.

    On failure the first error's POSITION and (optionally) the built source are recorded — a RED
    measurement is only actionable if a reader can see the exact string Lean rejected and where,
    which the shakeout's 200-char details were not enough for.
    """
    t0 = time.perf_counter()
    reply = session.run(case.code, env=env, timeout_s=timeout_s)
    errs = list(getattr(reply, "errors", None) or ())
    msgs = [str(m.get("data", "")) for m in errs]
    n_sorries = len(getattr(reply, "sorries", None) or ())
    ok = bool(reply.ok) and not msgs and not n_sorries
    out: dict[str, Any] = {
        "full_name": case.full_name, "arm": case.arm, "ok": ok, "n_deps": case.n_deps,
        "n_occ": case.n_occurrences, "n_unwritten": case.n_unwritten,
        "n_ambiguous": case.n_ambiguous, "n_non_term": case.n_non_term,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }
    if not ok:
        if not reply.ok:
            msgs = msgs or [f"{reply.outcome.value}: {reply.error or '?'}"]
        elif n_sorries and not msgs:
            msgs = [f"{n_sorries} sorries in a gold proof"]
        out["class"] = classify_errors(msgs)
        out["detail"] = " ".join(str(msgs[0]).split())[:400] if msgs else "?"
        out["n_errors"] = len(msgs)
        if errs and isinstance(errs[0], dict) and errs[0].get("pos"):
            out["pos"] = errs[0]["pos"]
        if record_code:
            out["code"] = case.code[:6000]
    return out


def _arms(control: bool) -> tuple[str, ...]:
    """`control=True` selects the diagnostic arms too: the real-names control (pre-registered)
    and the shared-universes decomposition (added 2026-08-02, post-shakeout, report-only)."""
    return (MAIN_ARM, CONTROL_ARM, SHARED_ARM) if control else (MAIN_ARM,)


def _case_rows(row: Mapping[str, Any], bank: Mapping[str, Any], *, control: bool,
               session: Any, env: int | None, timeout_s: int,
               record_code: bool = False) -> list[dict[str, Any]]:
    """Every arm of one target: build, elaborate, classify. One target must not cost the chunk."""
    out: list[dict[str, Any]] = []
    for arm in _arms(control):
        try:
            case, skip = build_case(row, bank, arm=arm)
        except Exception as exc:  # noqa: BLE001 — a build defect is a HARNESS failure, recorded
            out.append({"full_name": row["full_name"], "arm": arm, "ok": False,
                        "n_deps": len(set(row["deps"])), "class": CLASS_HARNESS,
                        "detail": f"build: {type(exc).__name__}: {exc}"[:200]})
            continue
        if case is None:
            out.append({"full_name": row["full_name"], "arm": arm, "skip": skip,
                        "n_deps": len(set(row["deps"]))})
            continue
        try:
            out.append(_elaborate(session, env, case, timeout_s=timeout_s,
                                  record_code=record_code))
        except Exception as exc:  # noqa: BLE001
            out.append({"full_name": row["full_name"], "arm": arm, "ok": False,
                        "n_deps": case.n_deps, "class": CLASS_HARNESS,
                        "detail": f"repl: {type(exc).__name__}: {exc}"[:200]})
    return out


def run_fixture(paths: Any, rows: Sequence[dict[str, Any]], mathlib_root: Any,
                bank: Mapping[str, Any], *, rss_gb: float = 6.0, control: bool = True,
                timeout_s: int = 300,
                on_result: Any = None) -> dict[str, Any]:
    """The 200-row oracle population, hypothesis-style — the shakeout run the protocol names first.

    Mirrors `corpus.run_gold_oracle`: same fixture, same `prepare_targets`, same `SessionCycler`,
    same per-target header env. The one difference IS the measurement — the declaration elaborated
    is the substrate's, not the source's.
    """
    from scmd.lean.corpus import SessionCycler, prepare_targets

    targets = prepare_targets(rows, mathlib_root)
    stats = GoldHypStats()
    results: list[dict[str, Any]] = []
    t0 = time.perf_counter()
    with SessionCycler(paths, rss_gb=rss_gb) as cyc:
        for row in targets:
            cyc.fresh()
            try:
                env = cyc.cache.env_for(row["header"])
            except Exception as exc:  # noqa: BLE001 — a broken header is ours, not the target's
                res_list = [{"full_name": row["full_name"], "arm": MAIN_ARM,
                             "context_failed": True,
                             "detail": f"header env: {exc}"[:200]}]
            else:
                res_list = _case_rows(row, bank, control=control, session=cyc.session,
                                      env=env, timeout_s=timeout_s, record_code=True)
            for res in res_list:
                observe_result(stats, res)
                results.append(res)
                if on_result is not None:
                    on_result(row, res)
        n_recycles = cyc.n_recycles
    return {"stats": stats.as_dict(), "results": results, "n_recycles": n_recycles,
            "wall_s": round(time.perf_counter() - t0, 1)}


def goldhyp_one(session: Any, path: Any, rows: Sequence[dict[str, Any]],
                bank: Mapping[str, Any], *, timeout_s: int = 600,
                control: bool = False, record_code: bool = False) -> dict[str, Any]:
    """Every target in one chunk, in each target's own declaration context. In a worker.

    The chain is `corpus.canon_one`'s, and its docstring is the reference for why it is a chain:
    one prefix per chunk, a small delta per target, the cut BEFORE the declaration so the target
    does not exist in its own environment.
    """
    from scmd.lean.env_cache import MATHLIB_LEAN_OPTIONS, _command_keyword, context_cut

    source = open(path, encoding="utf-8").read()
    rows = sorted(rows, key=lambda r: r["char_start"])
    results: list[dict[str, Any]] = []
    env: int | None = None
    prev_start = 0

    for n, row in enumerate(rows):
        row = dict(row)
        if "sep_width" in row and not row.get("value_sep"):
            i = row["char_start"] + len(row["stmt_source"])
            row["value_sep"] = source[i:i + row["sep_width"]] or " := "
        cut = context_cut(source, row["char_start"], row.get("prefix_source") or "")
        if n == 0:
            delta = source[:cut]
            lines = delta.splitlines(keepends=True)
            last_import = 0
            for j, ln in enumerate(lines):
                if _command_keyword(ln.strip()) == "import":
                    last_import = j + 1
            lines[last_import:last_import] = [MATHLIB_LEAN_OPTIONS]
            delta = "".join(lines)
        else:
            delta = source[prev_start:cut]
        prev_start = row["char_start"]

        if delta.strip() or env is None:
            reply = session.run(delta, env=env, timeout_s=timeout_s)
            if not reply.ok or reply.env is None or reply.errors:
                why = (reply.error or str(reply.errors[:1]))[:160]
                results.append({"full_name": row["full_name"], "arm": MAIN_ARM,
                                "context_failed": True, "detail": why})
                continue
            env = reply.env

        results.extend(_case_rows(row, bank, control=control, session=session,
                                  env=env, timeout_s=timeout_s, record_code=record_code))
    return {"file": str(path), "n_targets": len(rows), "results": results}


#: Targets per job. The same memory bound as `CANON_CHUNK`, for the same reason: each target adds
#: an environment the REPL keeps for the life of the session.
GOLDHYP_CHUNK: Final[int] = 8


def goldhyp_targets(records_path: Any, deps_path: Any, *,
                    bank_names: Any = None) -> tuple[dict[str, list[dict[str, Any]]],
                                                     dict[str, Any]]:
    """Every proof-carrying declaration with a non-empty dep set, grouped by MODULE. NO Lean.

    The same join as `corpus.canon_targets` (S2's records for the slices, S3's deps for `BASE`),
    keyed by module name for `nearmiss_targets`' host-portability reason. `bank_names` filters to
    targets whose every dep has a rendering — the pre-registered population — and the second
    return value counts everything the filter dropped, so the exclusions are rows in the report
    rather than a denominator nobody can re-derive.
    """
    deps: dict[str, list[str]] = {}
    with open(deps_path, encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            for d in (rec.get("decls") or ()):
                deps[d["full_name"]] = d.get("deps") or []

    names = None if bank_names is None else set(bank_names)
    out: dict[str, list[dict[str, Any]]] = {}
    n_proofs = n_zero = n_missing = n_kept = 0
    with open(records_path, encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            module = rec.get("module") or ""
            for d in (rec.get("decls") or ()):
                proof = d.get("proof_source")
                if not proof or d["full_name"] not in deps or not d.get("stmt_source"):
                    continue
                n_proofs += 1
                dset = list(dict.fromkeys(deps[d["full_name"]]))
                if not dset:
                    n_zero += 1
                    continue
                if names is not None and any(x not in names for x in dset):
                    n_missing += 1
                    continue
                n_kept += 1
                stmt = d["stmt_source"]
                width = d["char_end"] - d["char_start"] - len(stmt) - len(proof)
                out.setdefault(d.get("module") or module, []).append({
                    "full_name": d["full_name"], "source_name": d["source_name"],
                    "module": d.get("module") or module, "char_start": d["char_start"],
                    "stmt_source": stmt, "proof_source": proof,
                    "prefix_source": d.get("prefix_source") or "",
                    "opens": list(d.get("opens") or ()),
                    "value_sep": "" if width > 0 else " := ",
                    "sep_width": max(0, width),
                    "deps": dset,
                })
    coverage = {"n_proofs_with_deps_record": n_proofs, "n_zero_dep": n_zero,
                "n_excluded_no_rendering": n_missing, "n_kept": n_kept,
                "excluded_no_rendering_frac": round(n_missing / n_proofs, 6) if n_proofs else 0.0}
    return out, coverage


def stratified_sample(targets: Mapping[str, list[dict[str, Any]]],
                      bank: Mapping[str, Any], n: int, *,
                      seed: int = 0) -> dict[str, list[dict[str, Any]]]:
    """~n targets, stratified by |deps| bucket × whether any dep's rendering mentions a universe
    variable — the pre-registered strata, because the class the fork clause watches concentrates
    where universe-polymorphic premises are cited. Deterministic under `seed`."""
    import random

    def bucket(k: int) -> str:
        return "1" if k == 1 else "2-3" if k <= 3 else "4-7" if k <= 7 else "8+"

    def poly(row: Mapping[str, Any]) -> bool:
        for d in row["deps"]:
            r = bank.get(d)
            if r is not None and getattr(r, "universes", ()):
                return True
        return False

    strata: dict[tuple[str, bool], list[tuple[str, dict[str, Any]]]] = {}
    total = 0
    for module in sorted(targets):
        for row in sorted(targets[module], key=lambda r: r["full_name"]):
            strata.setdefault((bucket(len(row["deps"])), poly(row)), []).append((module, row))
            total += 1
    rng = random.Random(seed)
    out: dict[str, list[dict[str, Any]]] = {}
    for key in sorted(strata):
        pool = strata[key]
        want = max(1, round(n * len(pool) / total)) if total else 0
        for module, row in rng.sample(pool, min(want, len(pool))):
            out.setdefault(module, []).append(row)
    return out


def build_goldhyp(paths: Any, out_dir: Any, bank: Mapping[str, Any], *,
                  targets: Mapping[str, list[dict[str, Any]]], mathlib_root: Any,
                  sources: Sequence[Any] = (),
                  workers: int = 8, limit: int = 0, resume: bool = True,
                  recycle_after_jobs: int = 6, chunk: int = GOLDHYP_CHUNK,
                  control: bool = False, timeout_s: int = 600, record_code: bool = False,
                  pool_factory: Any = None, progress_every: int = 25,
                  on_progress: Any = None) -> Any:
    """The pass over a target population. Same pool, resume and writer rules as every corpus pass:
    resume per chunk keyed `module#i`, sessions retired after every job."""
    from pathlib import Path

    from scmd.data.nearmiss import module_path
    from scmd.lean.corpus import RunStats, _absorb, _RecordWriter, modules_already_done
    from scmd.lean.pool import Job, PoolConfig, ReplPool
    from scmd.lean.repl import ReplOutcome, ReplResult

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    records_path = out / "goldhyp.jsonl"

    chunks: list[tuple[str, str, list[dict[str, Any]]]] = []
    for module, rows in sorted(targets.items()):
        rows = sorted(rows, key=lambda r: r["char_start"])
        for i in range(0, len(rows), chunk):
            chunks.append((f"{module}#{i // chunk}", module, rows[i:i + chunk]))

    done = modules_already_done(records_path) if resume else set()
    todo = [c for c in chunks if c[0] not in done]
    stats = RunStats(n_requested=len(chunks))
    stats.n_skipped_resume = len(chunks) - len(todo)
    if limit:
        todo = todo[:limit]
    stats.n_attempted = len(todo)
    emit = on_progress or (lambda msg: None)
    if not todo:
        emit(f"nothing to do: {stats.n_skipped_resume} chunk(s) already recorded")
        return stats

    todo.sort(key=lambda c: -len(c[2]))
    cfg = PoolConfig(n_workers=workers, warm="none", cmd_timeout_s=1800,
                     recycle_after_jobs=recycle_after_jobs, recycle_after_rss_gb=3.0)
    writer = _RecordWriter(records_path)

    def make_job(key: str, module: str, rows: list[dict[str, Any]]) -> Job:
        # See `build_bank`'s call site: without `sources=` a non-mathlib module is joined onto
        # `mathlib_root` and resolves to a path under the wrong package.
        p = module_path(module, mathlib_root, sources=sources)

        def work(session: Any, job_timeout_s: int) -> tuple[Any, Any]:
            del job_timeout_s
            rec = goldhyp_one(session, p, rows, bank, control=control, timeout_s=timeout_s,
                              record_code=record_code)
            rec["module"] = key
            rec["ok"] = True
            session.retire()
            return ReplResult(ok=True, outcome=ReplOutcome.CLEAN, raw={"messages": []}), rec
        return Job(key=key, work=work, timeout_s=1800)

    jobs = [make_job(k, m, rows) for k, m, rows in todo]
    emit(f"{sum(len(r) for _k, _m, r in todo)} target(s) in {len(todo)} chunk(s) of <= {chunk}, "
         f"{workers} workers")
    pool = (pool_factory(cfg) if pool_factory is not None else ReplPool(cfg, paths))
    t0 = time.perf_counter()
    try:
        with pool:
            if hasattr(pool, "warmup"):
                stats.warmup = pool.warmup()
            for res in pool.map(jobs):
                _absorb(res, stats, writer, emit, progress_every, t0, len(jobs))
            stats.pool = pool.stats.as_dict() if hasattr(pool, "stats") else {}
    finally:
        writer.close()
    stats.wall_s = time.perf_counter() - t0
    stats.n_records = writer.n_written
    return stats


# ══ measurements — the pre-registered keys, read off the stats ═══════════════════════════════════
def goldhyp_measurements(stats: GoldHypStats, gate: Mapping[str, Any], *,
                         population: str = "", coverage: Mapping[str, Any] | None = None,
                         host: str = "") -> list[dict[str, Any]]:
    """`[S7b.thresholds]`'s GAP-M2-008 keys. The two gated rows can FAIL; a fail on either is the
    `do_not_proceed_if` fork firing, which stops the stage for the maintainer — it is never
    repaired here by moving a number."""
    on = f" [{host}]" if host else ""
    pop = f" over {population}" if population else ""
    ms: list[dict[str, Any]] = []

    want = float(gate["hyp_gold_elab_frac_min"])
    frac = stats.gold_elab_frac
    ms.append({"key": "hyp.gold_elab_frac", "measured": frac, "target": want, "tol": ">=",
               "verdict": "pass" if frac >= want else "fail",
               "source": f"gold proofs re-elaborated hypothesis-style{pop}: "
                         f"{stats.n_ok}/{stats.n_attempted} clean, "
                         f"{stats.n_context_failed} context failures outside the "
                         f"denominator{on}"})
    cap = float(gate["hyp_gold_universe_frac_max"])
    uf = stats.universe_frac
    ms.append({"key": "hyp.gold_universe_frac", "measured": uf, "target": cap, "tol": "<=",
               "verdict": "pass" if uf <= cap else "fail",
               "source": f"the substrate-inexpressible class: "
                         f"{stats.by_class.get(CLASS_UNIVERSE, 0)}/{stats.n_attempted}, "
                         f"classifier over-inclusive by pre-registration{on}"})
    for cls, key in ((CLASS_RW_MOTIVE, "hyp.gold_fail_rw_motive"),
                     (CLASS_INSTANCE, "hyp.gold_fail_instance"),
                     (CLASS_HARNESS, "hyp.gold_fail_harness"),
                     (CLASS_DEF_PREMISE, "hyp.gold_fail_def_premise"),
                     (CLASS_OTHER, "hyp.gold_fail_other")):
        ms.append({"key": key, "measured": stats.class_frac(cls), "target": "report-only",
                   "tol": "", "verdict": "pass",
                   "source": f"{stats.by_class.get(cls, 0)}/{stats.n_attempted} failures "
                             f"classified {cls}{on}"})
    n_excl = (coverage or {}).get("n_excluded_no_rendering",
                                  stats.skips.get(SKIP_NO_RENDERING, 0))
    ms.append({"key": "hyp.gold_excluded_no_rendering", "measured": n_excl,
               "target": "report-only", "tol": "", "verdict": "pass",
               "source": "targets excluded because a dep has no bank rendering — already inside "
                         f"hyp_standalone_frac_min's complement, never summed with it{on}"})
    ms.append({"key": "hyp.gold_control_real_names",
               "measured": stats.control_ok_frac, "target": "report-only", "tol": "",
               "verdict": "pass",
               "source": f"control arm: {stats.n_control_ok}/{stats.n_control} eligible targets "
                         f"clean under REAL binder names with the proof unmodified{on}"})
    if stats.n_shared:
        ms.append({"key": "hyp.gold_shared_universes",
                   "measured": stats.shared_ok_frac, "target": "report-only", "tol": "",
                   "verdict": "pass",
                   "source": f"diagnostic arm (added 2026-08-02, post-shakeout): "
                             f"{stats.n_shared_ok}/{stats.n_shared} clean with slot universes "
                             f"KEPT as printed instead of renumbered — main vs this decomposes "
                             f"the headline into the committed assembly's rigidity and rigidity "
                             f"no universe assembly removes{on}"})
    return ms
