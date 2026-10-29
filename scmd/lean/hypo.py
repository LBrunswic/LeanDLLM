"""A premise rendered as a BINDER TYPE — the substrate S7b's `paraphrase` tier needs.

WHY THIS MODULE EXISTS
──────────────────────
Hypothesis-style verification writes an instance as one Lean declaration::

    theorem τ (p₁ : β₁) … (p_K : β_K) : target := proof

so every `BASE` slot's text `βᵢ` has to be a **well-formed type in the scope the verifier
elaborates in**. That is a strictly stronger requirement than "a string that describes a premise",
and GAP-M2-006 records what happened when it was assumed rather than measured: the `pp_type` S2
stored elaborates as a hypothesis for **6.7%** of cited premises as-is, 43.5% once universes are
bound. The substrate was chosen on soundness grounds and then had no rendering to stand on.

THE CAUSE, AND WHY THE FIX IS FREE
──────────────────────────────────
S2 dumped each type while elaborating its own module, so `ppExpr` printed it **relative to the
namespaces that module had open** — `Lp` for `MeasureTheory.Lp`, `Iic` for `Set.Iic`. Read back in
a bare `import Mathlib` scope those names resolve to nothing. This is S7's own lesson one layer up:
a mathlib source signature is not self-contained (7.7% standalone), and neither is its
pretty-printed type.

The fix is not `pp.fullNames true`. Lean's pretty-printer shortens names **against the open scope**,
so a type printed in the root scope is by construction printed with names that resolve in the root
scope — the same scope that will parse it back. Measured over 150 cited premises at ms16k:

| rendering | elaborates standalone | mean tokens |
|---|---|---|
| stored `pp_type`, as S2 dumped it | 0.050 | 60.6 |
| stored `pp_type` + `universe` binders | 0.450 | 60.6 |
| **re-printed in the root scope** | **0.807** | 70.4 |
| root scope + `pp.fullNames true` | 0.783 | 63.0 |

`pp.fullNames` buys nothing over the root scope and the 106.4-token figure GAP-M2-006 quoted for it
was `pp.fullNames` *plus* `pp.universes` — it is the universes that cost, not the names.

THE LADDER
──────────
The 19% the root scope misses is not one problem, and no single option set fixes it, so the rendering
is a **ladder**: try the cheapest rung, and fall back only for the premises that need it. Every rung's
output is verified before it is accepted, so a rung that produces an unparseable or wrong type is not
silently taken — it fails and the next rung runs. First-ok counts over 400 cited premises:

| rung | first-ok | cumulative | why it exists |
|---|---|---|---|
| `root` | 342 | 0.8550 | the scope fix alone |
| `fix` | 14 | 0.8900 | `↑x` and `s.sum f` need an expected type a binder position does not give |
| `analyze` | 16 | 0.9300 | `pp.analyze` inserts the *minimum* ascriptions that round-trip |
| `analyzeI` | 10 | 0.9550 | …and checks instances resolve while doing it |
| `explicit` | 15 | **0.9925** | `@`-form, every implicit written out. Correct and enormous |

`explicit` is last because it is a rendering of last resort, not because it is unreliable: it is the
most reliable rung and the least readable — mean 518 tokens against `root`'s 70, and 1,882 for the
worst — and a premise that needs 1,882 tokens does not fit a slot at any `Lp` this project can
afford. The ladder therefore reports coverage and length separately: "renderable" and "renderable
within `Lp`" are different gates and the second is the binding one.

THE CHECK IS DEFEQ, NOT PARSE
─────────────────────────────
A rung is accepted only if `noncomputable example : β := @name` elaborates — the premise's own
constant inhabiting the rendered type. The weaker `example (h : β) : True := trivial` asks only
whether `β` is *a* type, and that is the check a shadowed rebinding, a dropped coercion or a
silently different instance walks straight through. A type that is a type is not the gate; a type
that is THE type is.

`noncomputable` is not decoration: a premise may be a `def`, and a plain `example` compiles its
body — 9 of the first 200 sampled failed the check with "consider marking it as 'noncomputable'",
which says nothing about whether the rendering was right. Nor is `@`: without it the implicit
arguments are instantiated with metavariables and the check becomes vacuous.

`pp.funBinderTypes true` is in the base set because Lean omits the binder types of `∃ s b, …` when
it judges them inferable — inferable *in the goal they came from*, and there is nothing to infer
from once the statement stands alone.

**`pp.sanitizeNames false` is NOT in the base set, and the reason is measured rather than argued.**
It was added on the plausible hypothesis that it would rescue types mentioning an inaccessible
binder. Over the same 400 premises it changes coverage by nothing at all — 397 either way, the same
three failures — because what it actually prints is `w.21` rather than `w✝` (probe
`T-pp-sanitizes-shadowed-names-with-a-dagger`), and a dotted numeric suffix is a qualified name, not
a local binder. Neither form round-trips, so the option only changes which unparseable string you
get.

WHAT `drop_instance_names` IS, AND WHY IT IS NOT A GUESS
───────────────────────────────────────────────────────
Lean names instance binders `inst`, `inst_1`, … when printing, and `[inst : AddCommMonoid M]` and
`[AddCommMonoid M]` are the same binder — anonymous instance binders are ordinary Lean. Dropping the
name saves a mean of **13.44 tokens** on the 107 of 150 premises that have instance binders, and in
that sample it changed the elaboration outcome for **none** of them (88 of 107 elaborated either
way). It is applied as a *candidate* and verified like any rung, so the 5.4-style claim GAP-M2-007
flagged as unverified — "stripping `{α : Type u_1}` is exactly what `autoImplicit false` refuses" —
cannot be made here by accident: an unsound compaction fails its own elaboration check and the
uncompacted form is used.

K PREMISES IN ONE SCOPE
───────────────────────
A premise that elaborates alone need not elaborate *beside K-1 others*, and this is the part
hypothesis-style adds that no previous stage faced: the bank S7 built needed one premise well-formed
in its own file's context, and this needs K premises from K different files well-formed in one.
The collision is universe variables — mathlib's printer names them `u_1, u_2, …` per declaration, so
two slots both say `Type u_1` while meaning different universes, and a single shared `universe u_1`
silently identifies them. `renumber_universes` gives each slot its own, rewriting **only inside
universe positions** (a `Type`/`Sort` argument or a `.{…}` blob) so a term variable that happens to
be called `u` is not touched — `WeierstrassCurve.VariableChange.mk.inj` binds `{u_1 : Rˣ}` beside
`Type u_1`, and a name-based rename would rewrite both. `joint_scope` then builds the declaration
the verifier would.

What that check is NOT is a test of the renumbering: a shared `universe` line elaborates too, 8/8 at
every K tried, because the collision costs *generality* and not well-formedness and `True := trivial`
uses no hypothesis. The renumbering is justified by `references/lean/notes/hypothesis-style.md`, and
the string property is asserted directly in `tests/integration/test_int_data_hyp.py` rather than
inferred from a green elaboration.

Two things the gate did catch, both in the level scanner and both invisible to a 59-premise fixture:
`Sort` matched inside `pqr.SortedLE` (331 of 109,344 renderings renamed `edLE`), and `\\([^()]*\\)`
cannot span `Type (max (max u_2 u_3) u_1)` — `Action`'s real type — which left three universes
undeclared and rejected 8 premises outright. `_level_spans` is a scanner with a depth counter for
that reason, and both callers read its spans rather than re-deriving them.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Final, Iterable, Mapping, Sequence

#: Applied to every rung. `pp.proofs`/`pp.deepTerms` default to FALSE in Lean v4.31 and print `⋯`
#: for anything they elide, which is a parse error rather than a shorter type. The other three are
#: `env_cache.MATHLIB_LEAN_OPTIONS`, which S3 established a mathlib declaration needs.
HYP_BASE_OPTIONS: Final[str] = (
    "set_option autoImplicit false\n"
    "set_option maxSynthPendingDepth 3\n"
    "set_option pp.unicode.fun true\n"
    "set_option pp.proofs true\n"
    "set_option pp.deepTerms true\n"
    "set_option pp.funBinderTypes true\n"
)

#: `↑x` and `s.sum f` are printed forms that need an expected type to elaborate, and a binder
#: position supplies none. Writing the coercion and the projection out is what makes them re-parse.
_FIX: Final[str] = (
    "set_option pp.fieldNotation false\n"
    "set_option pp.coercions false\n"
    "set_option pp.numericTypes true\n"
)

#: `(rung name, extra options)`, cheapest-to-read first. Order is the ladder.
LADDER: Final[tuple[tuple[str, str], ...]] = (
    ("root", ""),
    ("fix", _FIX),
    ("analyze", _FIX + "set_option pp.analyze true\n"),
    ("analyzeI", _FIX + "set_option pp.analyze true\nset_option pp.analyze.checkInstances true\n"),
    ("explicit", _FIX + "set_option pp.explicit true\n"),
    # corpus_v5c (2026-09-26): the same three printings, VERIFIED at explicit universe levels. A
    # constant whose levels its type cannot determine — `Rep.{u_1, u_2, u_3}`, `Small.{u_1, u_2}`,
    # `CategoryTheory.Category.{u_1, u_2}`, where a level occurs only in the result sort or only in
    # the body — fails every rung above with "stuck at solving universe constraint" or "`_example`
    # contains universe level metavariables": `@Rep` alone leaves a level metavariable the probe
    # cannot solve. Lean prints exactly those levels on the `#check` head, and the probe then
    # checks `@Rep.{u_1, u_2, u_3}` — the SAME defeq question, asked of a fully determined constant.
    # Appended, never interleaved, so every rendering an earlier rung accepted is unchanged. A level
    # rung whose head carries no levels is skipped: it would be its base rung asked twice.
    ("rootL", ""),
    ("fixL", _FIX),
    ("explicitL", _FIX + "set_option pp.explicit true\n"),
)
RUNGS: Final[tuple[str, ...]] = tuple(name for name, _ in LADDER)
#: Rungs whose probe instantiates the constant's universe levels from the `#check` head.
LEVEL_RUNGS: Final[frozenset[str]] = frozenset({"rootL", "fixL", "explicitL"})

#: Where a level blob can START: the sort former `Type`/`Sort`, or the `.{…}` level-application
#: syntax. Both are bounded by an identifier boundary, and the lookarounds are not decoration —
#: without them `Sort` matches inside `pqr.SortedLE` and `Type` inside `TypeCat.ofHom`, which
#: renamed `edLE` and `Cat` as if they were universes in 331 of 109,344 real renderings.
_LVL_START: Final[re.Pattern[str]] = re.compile(
    r"(?<![A-Za-z0-9_'₀-₉.])(?:Type|Sort)(?![A-Za-z0-9_'₀-₉])\s*|\.\{")
_IDENT: Final[re.Pattern[str]] = re.compile(r"[A-Za-z_][A-Za-z0-9_₀-₉']*")
#: `max`/`imax` are level operators, not variables. `u+1` yields `u` and drops the literal.
_LVL_KW: Final[frozenset[str]] = frozenset({"max", "imax"})


def _level_spans(ty: str) -> list[tuple[int, int]]:
    """`(start, end)` of every LEVEL EXPRESSION in a printed type. The one definition.

    A regex cannot do this. `Type (max (max u_2 u_3) u_1)` is real mathlib — `Action`'s type — and
    `\\([^()]*\\)` stops at the first inner `)`, which left `u_2`, `u_3` and `u_1` uncollected in 49
    of 109,344 renderings: undeclared in the `universe` line, and unrenamed in a joint scope. So the
    parenthesised form is scanned with a depth counter instead.

    Both callers read the spans rather than re-deriving them, because "which characters are a level"
    is exactly the question `universe_vars` and `rename_universes` must not answer differently.
    """
    spans: list[tuple[int, int]] = []
    i = 0
    n = len(ty)
    while i < n:
        m = _LVL_START.search(ty, i)
        if not m:
            break
        j = m.end()
        if m.group(0).endswith("{"):          # `.{u, v}` — levels never nest braces
            k = ty.find("}", j)
            if k < 0:
                break
            spans.append((j, k))
            i = k + 1
            continue
        if j < n and ty[j] == "(":            # `Type (max (max u v) w)` — balanced
            depth, k = 0, j
            while k < n:
                if ty[k] == "(":
                    depth += 1
                elif ty[k] == ")":
                    depth -= 1
                    if depth == 0:
                        break
                k += 1
            if depth != 0:
                break
            spans.append((j + 1, k))
            i = k + 1
            continue
        im = _IDENT.match(ty, j)              # `Type u_1`
        if im:
            spans.append(im.span())
            i = im.end()
        else:                                  # `Type` with a literal level, or `Type*`
            i = j if j > i else i + 1
    return spans

#: `[inst : C α]` → `[C α]`. Lean's own name for an anonymous instance binder, given back.
_INST: Final[re.Pattern[str]] = re.compile(r"\[inst(?:_\d+)?\s*:\s*")

#: The binder name a standalone probe uses. Deliberately not a name mathlib could collide with.
PROBE_BINDER: Final[str] = "scmd_h"
#: The declaration `joint_scope` builds.
JOINT_DECL: Final[str] = "scmd_joint"


def universe_vars(ty: str) -> list[str]:
    """Every universe variable a printed type mentions, sorted.

    Read out of universe POSITIONS only. The extractor GAP-M2-006 reported a 43.5% floor from missed
    the `.{v_1, u_1}` application syntax `pp.universes` produces, so that blob is a matched
    alternative here rather than an afterthought.
    """
    out: set[str] = set()
    for a, b in _level_spans(ty):
        out.update(i for i in _IDENT.findall(ty[a:b]) if i not in _LVL_KW)
    return sorted(out)


def rename_universes(ty: str, mapping: Mapping[str, str]) -> str:
    """Rewrite universe variables, touching universe positions only.

    A global word-boundary substitution would rename the `u` in `∀ {u : ℕ}, u = u`. The spans `_LVL`
    matches are the only places a level variable can appear in a printed type, so the rewrite is
    confined to them.
    """
    if not mapping:
        return ty
    out: list[str] = []
    last = 0
    for a, b in _level_spans(ty):
        out.append(ty[last:a])
        out.append(_IDENT.sub(lambda m: mapping.get(m.group(0), m.group(0)), ty[a:b]))
        last = b
    out.append(ty[last:])
    return "".join(out)


def renumber_universes(ty: str, slot: int, *, prefix: str = "su") -> tuple[str, list[str]]:
    """Give one slot's universe variables names no other slot can be holding.

    Returns `(rewritten type, the new names in order)`. `su` rather than `u`: mathlib declares
    universes called `u`, `v` and `w`, and a fresh name that could itself be a mathlib universe
    would reintroduce exactly the collision this removes.
    """
    old = universe_vars(ty)
    mapping = {u: f"{prefix}_{slot}_{i}" for i, u in enumerate(old)}
    return rename_universes(ty, mapping), [mapping[u] for u in old]


def drop_instance_names(ty: str) -> str:
    """`[inst : C α]` → `[C α]`. A candidate, never a conclusion — the caller verifies it."""
    return _INST.sub("[", ty)


def probe_command(ty: str, name: str = "", *, binder: str = PROBE_BINDER,
                  levels: Sequence[str] = ()) -> str:
    """The check a rendering has to pass. With `name`, it is a DEFEQ check and not a parse check.

    `example : β := @name` asks Lean whether the premise's own constant inhabits the rendered type —
    which is true only if `β` parses, elaborates, *and* means what the premise means. The weaker
    `example (h : β) : True := trivial` establishes only that `β` is some type, and the difference is
    not academic: `pp.sanitizeNames false` is what stops a type mentioning an auxiliary `_proof_101✝`
    from being unprintable, and under the weak check it would also let a SHADOWED binder print as
    `x` twice and silently rebind the body to the wrong one. A type that is a type is not the gate;
    a type that is THE type is.

    The universes the type mentions are bound ahead of it, because a printed type carries `Type u_1`
    and nothing in a bare scope declares `u_1`.

    `noncomputable` is not decoration. A premise may be a `def` — 9 of the first 200 sampled are —
    and a plain `example` COMPILES its body, so `Polynomial.Chebyshev.C` failed the check with
    "failed to compile definition, consider marking it as 'noncomputable'", which says nothing
    whatever about whether the rendering was right. The modifier stops the code generator; the
    elaborator, which is what is being asked, runs either way.

    With `levels` (the `LEVEL_RUNGS`), the constant is written `@name.{l₁, …}` and every level is
    declared too — a level the type never mentions (`Small.{u_1, u_2} : Type u_2 → Prop`) still has
    to be bound for the instantiation to name it.
    """
    us = universe_vars(ty)
    us = us + [lv for lv in levels if lv not in us]
    head = f"universe {' '.join(us)}\n" if us else ""
    if name:
        inst = f".{{{', '.join(levels)}}}" if levels else ""
        return f"{head}noncomputable example : {ty} := @{name}{inst}"
    return f"{head}example ({binder} : {ty}) : True := trivial"


def joint_scope(types: Sequence[str], *, decl: str = JOINT_DECL,
                target: str = "True", proof: str = "trivial") -> str:
    """The declaration hypothesis-style verification actually elaborates, for K slots at once.

    Each slot's universes are renumbered first, so `Type u_1` in slot 3 and `Type u_1` in slot 7 stay
    two universes. `universe` then declares the union, which after renumbering is a disjoint union.
    """
    binders, us_all = [], []
    for i, ty in enumerate(types):
        rewritten, us = renumber_universes(ty, i)
        binders.append(f"(scmd_p{i} : {rewritten})")
        us_all.extend(us)
    head = f"universe {' '.join(us_all)}\n" if us_all else ""
    sep = "\n    " if binders else ""
    return f"{head}theorem {decl}{sep}{sep.join(binders)} :\n    {target} := {proof}"


@dataclass(frozen=True)
class HypRendering:
    """One premise's binder type, and which rung produced it."""

    name: str
    rung: str
    hyp_type: str
    universes: tuple[str, ...] = ()
    #: True when `[inst : …]` names were dropped and the result still elaborated.
    compact: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {"name": self.name, "rung": self.rung, "hyp_type": self.hyp_type,
                "universes": list(self.universes), "compact": self.compact}

    @classmethod
    def from_dict(cls, d: Mapping[str, Any]) -> HypRendering:
        return cls(name=str(d["name"]), rung=str(d["rung"]), hyp_type=str(d["hyp_type"]),
                   universes=tuple(d.get("universes") or ()), compact=bool(d.get("compact")))


@dataclass
class HypStats:
    """Counts for one hypothesis pass, foldable from the artifact alone."""

    n_requested: int = 0
    n_rendered: int = 0
    n_no_check: int = 0
    n_failed: int = 0
    n_compact: int = 0
    by_rung: dict[str, int] = field(default_factory=dict)
    errors: dict[str, int] = field(default_factory=dict)

    @property
    def standalone_frac(self) -> float:
        return round(self.n_rendered / self.n_requested, 6) if self.n_requested else 0.0

    @property
    def compact_frac(self) -> float:
        return round(self.n_compact / self.n_rendered, 6) if self.n_rendered else 0.0

    def as_dict(self) -> dict[str, Any]:
        d = dict(self.__dict__)
        d["standalone_frac"] = self.standalone_frac
        d["compact_frac"] = self.compact_frac
        d["errors"] = dict(sorted(self.errors.items(), key=lambda kv: -kv[1])[:20])
        return d


def _first_type(result: Any, name: str) -> str:
    return _check_reply(result, name)[0]


#: A universe level NAME on a `#check` head (`u_1`, `v`, `u'`); anything else — `0`, `u+1`,
#: `max u v` — is not a parameter list and the head is not instantiated from it.
_LEVEL_NAME: Final[re.Pattern[str]] = re.compile(r"^[A-Za-z_][A-Za-z0-9_₀-₉']*$")


def _check_reply(result: Any, name: str) -> tuple[str, tuple[str, ...]]:
    """The type out of a `#check @name` reply.

    Scans every message rather than taking the first: a deprecated declaration answers with a
    warning *before* the info line, and reading message[0] would drop the type and report the
    deprecation as the failure.

    The head is not always `@name`. When a constant's universe levels cannot be inferred from its
    type — `Cardinal.{u_1} : Type (u_1 + 1)`, where the level appears only in the result — Lean
    prints them on the head and drops the `@`. Refusing that head cost 47 of 110,181 cited premises
    on the first full pass, recorded as "not in the environment" when they were nothing of the kind.

    Nor is the head always the name asked for: an `export`ed constant prints under its alias —
    `#check @MeasureTheory.MeasureSpace.volume` answers `@MeasureTheory.volume : …`, and
    `Lean.Meta.MetaM` answers `Lean.MetaM : …`. Requiring the exact name refused those replies and
    recorded "no #check reply" for 111 names over 4,479 corpus_v5c rows (2026-09-26, pass 2) that
    Lean had answered at once. The head is accepted when its LAST piece is the name's: the command
    asked about one constant and the reply is about it, and nothing is trusted on that basis — the
    type is still verified by `probe_command` against `@name`, the real name.

    Returns `(type, head levels)`; the levels are what `LEVEL_RUNGS` instantiate.
    """
    for m in (getattr(result, "messages", None) or ()):
        data = " ".join(str(m.get("data", "")).split())
        head, sep, rest = data.partition(" : ")
        if not sep:
            continue
        head = head.lstrip("@").strip()
        levels: tuple[str, ...] = ()
        # The level list is stripped BEFORE the no-spaces check, because a multi-level head is
        # written `Cardinal.lift.{u_1, u_2}` — the space after the comma is inside the head.
        if head.endswith("}") and ".{" in head:
            blob = head[head.rindex(".{") + 2:-1]
            head = head[:head.rindex(".{")]
            parts = tuple(x.strip() for x in blob.split(","))
            if all(_LEVEL_NAME.match(x) for x in parts):
                levels = parts
        if " " in head:
            continue
        if head == name or head.split(".")[-1] == name.split(".")[-1]:
            return rest.strip(), levels
    return "", ()


#: The marker Lean prints for a name the current scope cannot write.
INACCESSIBLE: Final[str] = "\u271d"


def render_one(session: Any, envs: Mapping[str, int], name: str, *, compact: bool = True,
               timeout_s: int = 120) -> tuple[HypRendering | None, str]:
    """Walk the ladder for one premise. Returns `(rendering, last error)`.

    `envs` maps a rung name to the env id its option block was applied in — built once per session
    by `build_envs`, because applying five option blocks per premise would cost more than the checks.
    """
    last = "no rung attempted"
    for rung in RUNGS:
        env = envs.get(rung)
        if env is None:
            continue
        rr = session.run(f"#check @{name}", env=env, timeout_s=timeout_s)
        ty, levels = _check_reply(rr, name)
        if not ty:
            last = "no #check reply"
            continue
        if rung in LEVEL_RUNGS:
            if not levels:
                continue
        else:
            levels = ()
        # The compacted form is tried FIRST because it is the one we would rather ship; if it does
        # not elaborate the printed form is used, so compaction can never cost coverage.
        cands = ([(drop_instance_names(ty), True)] if compact and _INST.search(ty) else [])
        cands.append((ty, False))
        if INACCESSIBLE in ty:
            # `✝` is an inaccessible name — a private sibling the scope did not open, or an
            # auto-bound one. It never re-parses, so it is refused HERE, by name, rather than left to
            # fail inside the probe with an error that looks like a type mismatch (corpus_v5c's
            # private-helper pass, 2026-09-25: a type that names an unopened private prints `x✝`).
            last = "inaccessible name (✝) in the printed type"
            continue
        for cand, is_compact in cands:
            r2 = session.run(probe_command(cand, name, levels=levels), env=env,
                             timeout_s=timeout_s)
            if r2.ok and not r2.errors:
                return (HypRendering(name=name, rung=rung, hyp_type=cand,
                                     universes=tuple(universe_vars(cand)), compact=is_compact), "")
            errs = getattr(r2, "errors", None) or [{}]
            last = " ".join(str(errs[0].get("data", getattr(r2, "error", "") or "?")).split())[:160]
    return None, last


def build_envs(session: Any, *, timeout_s: int = 600,
               extra_options: str = "") -> dict[str, int]:
    """One env per rung, on a session that has already imported Mathlib.

    A rung whose option block does not apply is OMITTED rather than aliased to the root env: a rung
    silently running under the previous rung's options would report coverage for a rendering nobody
    can reproduce.
    """
    envs: dict[str, int] = {}
    root = session.import_mathlib(timeout_s=timeout_s).env
    for rung, extra in LADDER:
        r = session.run(HYP_BASE_OPTIONS + extra + extra_options, env=root, timeout_s=timeout_s)
        if r.ok and not r.errors and r.env is not None:
            envs[rung] = r.env
    return envs


def render_chunk(session: Any, names: Sequence[str], *, compact: bool = True,
                 timeout_s: int = 120, envs: Mapping[str, int] | None = None) -> dict[str, Any]:
    """One pool job: render every premise in a chunk on one warm session."""
    use = dict(envs) if envs is not None else build_envs(session)
    rows: list[dict[str, Any]] = []
    failed: list[dict[str, str]] = []
    for name in names:
        rendering, err = render_one(session, use, name, compact=compact, timeout_s=timeout_s)
        if rendering is not None:
            rows.append(rendering.as_dict())
        else:
            failed.append({"name": name, "error": err})
    return {"n_requested": len(names), "rows": rows, "failed": failed,
            "rungs": sorted(use)}


def observe_record(stats: HypStats, rec: Mapping[str, Any]) -> None:
    """Fold one chunk record into the stats — a pure function of the artifact, as S3 requires."""
    stats.n_requested += int(rec.get("n_requested") or 0)
    for row in (rec.get("rows") or ()):
        stats.n_rendered += 1
        rung = str(row.get("rung") or "?")
        stats.by_rung[rung] = stats.by_rung.get(rung, 0) + 1
        if row.get("compact"):
            stats.n_compact += 1
    for bad in (rec.get("failed") or ()):
        err = str(bad.get("error") or "?")
        if err == "no #check reply":
            stats.n_no_check += 1
        else:
            stats.n_failed += 1
        stats.errors[err[:70]] = stats.errors.get(err[:70], 0) + 1


def summarise_bank(records_path: Any) -> HypStats:
    """The pass's figures, re-derived from `hypo.jsonl` alone. No Lean toolchain."""
    import json

    st = HypStats()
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


def load_bank(records_path: Any) -> dict[str, HypRendering]:
    """`full_name -> HypRendering` for every premise the pass rendered."""
    import json

    out: dict[str, HypRendering] = {}
    with open(records_path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            for row in (rec.get("rows") or ()):
                r = HypRendering.from_dict(row)
                out[r.name] = r
    return out


def build_bank(paths: Any, out_dir: Any, names: Iterable[str], *, workers: int = 8,
               chunk: int = 200, limit: int = 0, resume: bool = True, compact: bool = True,
               recycle_after_jobs: int = 8, pool_factory: Any = None,
               progress_every: int = 10,
               on_progress: Callable[[str], None] | None = None) -> Any:
    """The hypothesis bank over a premise universe. Same pool, resume and writer rules as S3.

    Chunked rather than one job per premise because the cost is dominated by `import Mathlib` and by
    applying five option blocks: a chunk pays that once for 200 premises. Resume is per chunk, so a
    killed run costs at most one chunk.
    """
    import time
    from pathlib import Path

    from scmd.lean.corpus import RunStats, _absorb, _RecordWriter, modules_already_done
    from scmd.lean.pool import Job, PoolConfig, ReplPool
    from scmd.lean.repl import ReplOutcome, ReplResult

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    records_path = out / "hypo.jsonl"

    ordered = sorted(set(names))
    chunks = [(f"c{i // chunk:05d}", ordered[i:i + chunk]) for i in range(0, len(ordered), chunk)]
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

    cfg = PoolConfig(n_workers=workers, warm="none", cmd_timeout_s=3600,
                     recycle_after_jobs=recycle_after_jobs, recycle_after_rss_gb=4.0)
    writer = _RecordWriter(records_path)

    def make_job(key: str, batch: list[str]) -> Job:
        def work(session: Any, timeout_s: int) -> tuple[Any, Any]:
            del timeout_s
            rec = render_chunk(session, batch, compact=compact)
            rec["module"] = key
            rec["ok"] = True
            session.retire()
            return ReplResult(ok=True, outcome=ReplOutcome.CLEAN, raw={"messages": []}), rec
        return Job(key=key, work=work, timeout_s=3600)

    jobs = [make_job(k, b) for k, b in todo]
    emit(f"{sum(len(b) for _k, b in todo)} premise(s) in {len(todo)} chunk(s) of <= {chunk}, "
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
