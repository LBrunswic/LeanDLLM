"""The ambient theory `A` (§3), and the environment's own name table that decides what is in it.

WHAT `A` IS, AND WHY IT HAS TO BE A DATA STRUCTURE RATHER THAN A PARAGRAPH
─────────────────────────────────────────────────────────────────────────
§3 fixes an ambient theory `A` — "the Lean 4.31.0 core, the structural tactics, and a *declared,
frozen* automation set" — and says `A` never appears in `BASE`. Every downstream number depends on
where that line falls: a lemma inside `A` is free, a lemma outside it must occupy one of K=64 premise
slots. Move the line and `|deps|`, K-coverage, the sufficiency guarantee and pass@1 all move with it.
That is why `AMBIENT_VERSION` is folded into `corpus_id` (`scmd.common.ids`): a different `A` is
literally a different task, and two runs under different `A` are not comparable.

THE LINE IS DRAWN BY THE ENVIRONMENT, NOT BY A HAND-MAINTAINED LIST
──────────────────────────────────────────────────────────────────
`DumpEnvNames.lean` asks the elaborator for every constant reachable after `import Mathlib` together
with the module that defines it. Measured on this pin: **536,783 rows in 6.7 s — 488,820 public
names over 10,144 modules, 45,640 private, 41,010 carrying `protected` (39,919 of them public)**.
The module tag is the whole mechanism:

    Nat.le_add_right     Init.Data.Nat.Basic                 -> ambient (core)
    Nat.succ_le_of_lt    Init.Data.Nat.Basic                 -> ambient (core)
    rfl                  Init.Prelude                        -> ambient (core)
    le_trans             Mathlib.Order.Defs.PartialOrder     -> premise
    sq                   Mathlib.Algebra.Group.Defs          -> premise
    Finset.card_le_card  Mathlib.Data.Finset.Card            -> premise

358,640 of the 488,820 public names are Mathlib-defined and so are candidate premises; 130,180 are
ambient. The alternative considered and rejected was "is the name in `records.jsonl`" — that would
have made every declaration the S2 parser/elaborator join missed (structure projections, instances,
recursors: ~110k names) silently ambient, and a premise quietly becoming free is unfalsifiable from
the outside.

This also reproduces the universe §3.2's v1 `|deps|` figures were measured against — "source
identifiers resolved against 186,442 declared names", i.e. names declared in `Mathlib/` — so v2 is
comparable to v1 by construction rather than by coincidence. Appendix A4 predicts v2 comes out
*tighter*; `config/gates.toml` pre-registers that as a falsifiable floor.

WHY `protected` IS CARRIED
──────────────────────────
`open` does not bring a `protected` name into scope. `Nat.add_comm` is protected, so under
`open Nat` the token `add_comm` resolves to the ROOT `add_comm` (`Mathlib.Algebra.Group.Defs`) and
not to `Nat.add_comm`. A resolver that walks the `open` list without the flag picks the other
constant, silently, and the dependency set still looks entirely plausible — a wrong premise in
`BASE` is not a crash, it is a number that is quietly off. 41,010 names are affected.

WHY THE TACTIC TOKEN SET IS SMALL, AND MEASURED
───────────────────────────────────────────────
A proof's source text contains tactic names, and a tactic name that also happens to name a constant
would enter `BASE` as a bogus premise. Measured against the real name table, 8 of the 95 tactic and
keyword tokens a Lean proof can contain also name a public constant:

    absurd congr funext rfl trivial     -> Init.*  (ambient anyway; the module rule already drops them)
    measurability norm_num positivity   -> Mathlib.Tactic.*  (tactic machinery, not mathematics)

So the module rule handles 5 of 8 on its own, and `AUTOMATION_TACTICS` — which §3 requires to exist
and be declared anyway — handles the other 3. The token list is therefore *justified by a
measurement* rather than grown by hand whenever something looks wrong.

Two things this module deliberately does NOT decide. It does not filter `Mathlib.Tactic.*` out of the
premise universe wholesale: 8,486 public names live there — 2.4% of the premise universe — and some
are genuine lemmas (`Mathlib.Tactic.Linarith.Lemmas`), so that is §7's call at S6 when the premise
universe is actually built, and the count is reported rather than acted on here. It does not decide whether a private
name may be cited — it records the defining module so `scmd.lean.deps` can allow a private citation
only from inside the same module, which is the actual Lean rule.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Final, Iterable, Iterator, Mapping

from scmd.common import ids
from scmd.common.schemas import AMBIENT_VERSION, PINNED_LEAN_TOOLCHAIN

#: Modules whose declarations are candidate premises. Everything else — `Init.*`, `Std.*`, `Lean.*`,
#: `Batteries.*`, `Aesop.*`, `Qq.*`, `Plausible.*`, `ProofWidgets.*` — is part of `A`.
#:
#: A TUPLE, NOT A STRING, AND THE PLURALITY IS THE POINT. For corpus_v2 it has one element and
#: behaves exactly as the scalar did. For corpus_v3 it carries one entry per configured
#: `CorpusSource`, because a second library whose prefix is missing here does not raise — its
#: declarations quietly become part of `A`, free, never occupying one of K=64 slots, and the corpus
#: that results has empty `BASE` sets and entirely plausible numbers. That failure is silent and
#: unfalsifiable from outside, which is why the boundary is data on `NameUniverse` and
#: `AmbientTheory` rather than a module-level constant anything can read without saying which
#: library it meant.
#:
#: `str.startswith` takes a tuple natively, so every call site is the same expression it was.
DEFAULT_PREMISE_PREFIXES: Final[tuple[str, ...]] = ("Mathlib.",)


def ambient_version_of(premise_prefixes: tuple[str, ...]) -> int:
    """The ambient-theory version a corpus with this premise boundary must hash.

    COMPUTED FROM THE BOUNDARY, BECAUSE THE `AMBIENT_VERSION` CONSTANT CANNOT MOVE. `AMBIENT_V1`
    below is constructed from that constant, and its digest `0d7206a64be4000c` is frozen by test and
    baked into every S15 oracle figure and both of R4's completed arms — flipping the constant to 2
    would silently rewrite what `AMBIENT_V1` *is* while every consumer kept its name. So the
    constant stays 1 forever, `schemas_golden.json` stays byte-identical, and the version a build
    folds into `corpus_id` comes from here: 1 exactly when the boundary is the corpus_v1/v2 one,
    2 for any widening.

    Why widening is a VERSION and not a parameter: moving one name from `A` to premise changes the
    dependency set of every theorem citing it — `scmd/lean/ambient.py`'s own rule, *two runs under
    different `A` are not comparable*. Admitting `batteries` alone moves 5,556 names, so a corpus
    built with a widened boundary is a different task, and `[S21].thresholds` pre-registers exactly
    this: `ambient_version = 2`.

    Deliberately NOT one-version-per-prefix-set (a hash of the tuple, say): the tuple is already an
    input to `corpus_id` via the `sources` list, so identity is covered; this integer exists for the
    human-facing incomparability claim, and 1-vs-2 states it exactly.
    """
    return 1 if tuple(premise_prefixes) == DEFAULT_PREMISE_PREFIXES else 2

#: §3's *declared, frozen* automation set, verbatim. These discharge goals from global state (the
#: simp set, `Polyrith`'s oracle, decision procedures) rather than from `BASE`, which is precisely
#: why §3.1 records that 11.2% of mathlib proofs have no source-level dependencies at all and why
#: `scmd.lean.canon` exists.
AUTOMATION_TACTICS: Final[frozenset[str]] = frozenset({
    "rfl", "omega", "ring", "norm_num", "positivity", "decide", "linarith",
})

#: §3's structural tactics. They shape a proof but never name a library fact, so a model must know
#: them and they can never occupy a premise slot.
STRUCTURAL_TACTICS: Final[frozenset[str]] = frozenset({
    "intro", "intros", "exact", "refine", "apply", "rcases", "rintro", "obtain", "constructor",
    "calc", "induction", "cases", "use", "exists", "have", "let", "show", "suffices", "change",
    "convert", "congr", "ext", "funext", "subst", "rw", "rwa", "simp", "simpa", "simp_all",
    "unfold", "specialize", "replace", "clear", "rename", "set", "assumption", "contradiction",
    "absurd", "left", "right", "constructorm", "first", "repeat", "try", "all_goals", "any_goals",
    "focus", "swap", "skip", "done", "trivial", "conv", "split", "nth_rewrite", "nth_rw",
    "push_cast", "norm_cast", "field_simp", "aesop", "tauto", "gcongr", "bound", "abel", "group",
    "interval_cases", "fun_prop", "continuity", "measurability", "positivity", "polyrith",
    "nlinarith", "exact_mod_cast", "apply_fun", "by_cases", "by_contra", "refine'", "rfl'",
})

#: §3's allowed axioms, verbatim from the M1 contract. A proof may rest on these three and on
#: nothing else, and `verify()`'s third conjunct is what enforces it.
#:
#: WHY THIS IS NOT COVERED BY THE `sorry` CHECK
#: ────────────────────────────────────────────
#: `sorryAx` is caught independently through `Verdict.n_sorries`, so the obvious hole is already
#: shut. The one that is not is `native_decide`: the compiler asserts the answer and the kernel takes
#: its word. That is a strictly larger trusted base than the reply reports — no error, no `sorry` —
#: and a model that learns to emit it would score on §9's "verified pass@k" without proving anything.
#: `#print axioms` is the only thing that sees it. Measured at this pin, it cites a GENERATED
#: per-declaration axiom (`<decl>._native.native_decide.ax_1`) rather than `Lean.ofReduceBool` or
#: `Lean.trustCompiler` by name — which is why this is an ALLOWLIST. A denylist of the two names
#: everyone quotes would have passed it.
#:
#: These three are the standard mathlib base: `propext` (propositional extensionality),
#: `Classical.choice` (excluded middle, via `Classical.em`) and `Quot.sound` (quotient soundness).
#: Widening this set widens the task's trusted base, so it is DATA with a digest rather than a
#: constant in a function — changing it turns `test_the_declared_sets_are_frozen_by_digest` red,
#: which is the designed signal.
ALLOWED_AXIOMS: Final[frozenset[str]] = frozenset({
    "propext", "Classical.choice", "Quot.sound",
})

#: Lean syntax that lexes as an identifier but never denotes a constant. `this` is the important
#: one: it is the name of the anonymous local a `have` introduces, and Appendix A4 names exactly
#: this class of token as the v1 extractor's over-count.
LEAN_KEYWORDS: Final[frozenset[str]] = frozenset({
    "fun", "by", "do", "match", "with", "at", "in", "then", "else", "if", "from", "this", "sorry",
    "where", "deriving", "instance", "def", "theorem", "lemma", "example", "variable", "variables",
    "universe", "open", "section", "end", "namespace", "attribute", "local", "scoped", "private",
    "protected", "partial", "unsafe", "noncomputable", "mutual", "return", "for", "while",
    "generalizing", "using", "to", "and", "or", "not", "true", "false", "fun'", "λ",
})

#: Tokens `scmd.lean.deps` refuses to read as an identifier. See the module docstring for the
#: measurement that sizes this.
NON_IDENTIFIER_TOKENS: Final[frozenset[str]] = (
    AUTOMATION_TACTICS | STRUCTURAL_TACTICS | LEAN_KEYWORDS
)


@dataclass(frozen=True)
class AmbientTheory:
    """`A`, frozen. Its digest is asserted by test, so changing it without bumping is a red suite."""

    version: int
    toolchain: str
    #: One prefix per corpus source. See `DEFAULT_PREMISE_PREFIXES`.
    premise_module_prefixes: tuple[str, ...]
    automation: frozenset[str]
    structural: frozenset[str]
    keywords: frozenset[str]
    #: The only axioms a verified proof may rest on. See `ALLOWED_AXIOMS`.
    axioms: frozenset[str] = ALLOWED_AXIOMS

    @property
    def digest(self) -> str:
        """Content hash of the declared sets. `AMBIENT_VERSION` alone cannot detect an edit."""
        return ids.sha256_str("\n".join([
            f"version={self.version}",
            f"toolchain={self.toolchain}",
            # The key stays SINGULAR and the value stays comma-joined so that a one-element tuple
            # serialises byte-identically to the scalar this field replaced. `AMBIENT_V1.digest` is
            # pinned at 0d7206a64be4000c by test and describes the corpus_v2 task; the refactor must
            # not move it, and preserving the wire format rather than the type is how. Same trick as
            # `corpus_id`'s one-source encoding.
            f"premise_module_prefix={','.join(self.premise_module_prefixes)}",
            "automation=" + ",".join(sorted(self.automation)),
            "structural=" + ",".join(sorted(self.structural)),
            "keywords=" + ",".join(sorted(self.keywords)),
            "axioms=" + ",".join(sorted(self.axioms)),
        ]))[:16]

    def is_ambient_module(self, module: str) -> bool:
        return not module.startswith(self.premise_module_prefixes)


AMBIENT_V1: Final[AmbientTheory] = AmbientTheory(
    version=AMBIENT_VERSION,
    toolchain=PINNED_LEAN_TOOLCHAIN,
    premise_module_prefixes=DEFAULT_PREMISE_PREFIXES,
    automation=AUTOMATION_TACTICS,
    structural=STRUCTURAL_TACTICS,
    keywords=LEAN_KEYWORDS,
    axioms=ALLOWED_AXIOMS,
)


# ══ the environment's name table ═════════════════════════════════════════════════════════════════

#: Prefix the Lean snippet substitutes before sending. The one templated value in this repo's Lean
#: sources; the path belongs to the caller and is never derived from `__file__`.
_OUT_TOKEN: Final[str] = "SCMD_OUT_PATH"
_DUMP_SRC: Final[Path] = Path(__file__).resolve().parent / "lean_src" / "DumpEnvNames.lean"


@dataclass(frozen=True)
class NameUniverse:
    """Every constant `import Mathlib` makes reachable, with the module that defines it.

    Three tables rather than one mapping to a record: at 488,820 public names a per-name object costs
    ~100 MB of heap for three fields, and the corpus dependency pass holds this while iterating
    182,904 proofs. Module strings are interned on load — there are only 10,583 distinct ones.
    """

    #: public name -> defining module.
    modules: Mapping[str, str]
    #: public names declared `protected`. `open` does not bring these into scope.
    protected: frozenset[str]
    #: private name -> defining module. Citable ONLY from that module.
    private_modules: Mapping[str, str]
    #: public names that are THEOREMS rather than definitions, structures, classes or instances.
    #: `Set` and `MonCat` are Mathlib declarations a proof may legitimately name, but they are type
    #: vocabulary rather than facts; §7 decides at S6 whether they consume a premise slot, and this
    #: is what lets that be decided from data instead of from a hand-written exclusion list.
    theorems: frozenset[str] = frozenset()
    #: The premise/ambient boundary for THIS table. One entry per configured `CorpusSource`
    #: (`LeanConfig.premise_prefixes`), defaulting to mathlib alone so corpus_v2 is unchanged.
    #:
    #: It lives here rather than as a module constant because the table and the boundary must travel
    #: together: a name table dumped at one toolchain says which constants exist and in which module,
    #: and asking a DIFFERENT pin's boundary about it is the failure `[S21]`'s stop clause calls
    #: uncatchable-later — `sufficiency_frac` still reads 1.0, because sufficiency is checked against
    #: the ambient it was handed.
    premise_prefixes: tuple[str, ...] = DEFAULT_PREMISE_PREFIXES

    # ── identity ─────────────────────────────────────────────────────────────────────────────────
    @property
    def n_public(self) -> int:
        return len(self.modules)

    @property
    def n_premises(self) -> int:
        return sum(1 for m in self.modules.values() if m.startswith(self.premise_prefixes))

    # ── membership ───────────────────────────────────────────────────────────────────────────────
    def __contains__(self, name: object) -> bool:
        return isinstance(name, str) and name in self.modules

    def module_of(self, name: str) -> str | None:
        return self.modules.get(name)

    def is_protected(self, name: str) -> bool:
        return name in self.protected

    def is_premise(self, name: str) -> bool:
        """May this constant occupy a `BASE` slot? Anything else is part of `A` (§3)."""
        m = self.modules.get(name)
        return m is not None and m.startswith(self.premise_prefixes)

    def is_ambient(self, name: str) -> bool:
        """Known to the environment but part of `A` — free to the model, never in `BASE`."""
        m = self.modules.get(name)
        return m is not None and not m.startswith(self.premise_prefixes)

    def visible(self, name: str, *, from_module: str | None = None) -> bool:
        """Can `from_module` cite `name`? Public always; private only from its own module."""
        if name in self.modules:
            return True
        pm = self.private_modules.get(name)
        return pm is not None and pm == from_module

    # ── construction ─────────────────────────────────────────────────────────────────────────────
    @classmethod
    def from_rows(cls, rows: Iterable[tuple[str, str, str]], *,
                  premise_prefixes: tuple[str, ...] = DEFAULT_PREMISE_PREFIXES) -> NameUniverse:
        modules: dict[str, str] = {}
        private_modules: dict[str, str] = {}
        protected: set[str] = set()
        theorems: set[str] = set()
        interned: dict[str, str] = {}
        for name, module, flags in rows:
            module = interned.setdefault(module, module)
            if "p" in flags:
                # A user name can be private in one module and public in another; the public
                # binding is the one every other module sees, so it must not be shadowed here.
                private_modules.setdefault(name, module)
            else:
                modules[name] = module
                if "P" in flags:
                    protected.add(name)
                if "t" in flags:
                    theorems.add(name)
        return cls(modules=modules, protected=frozenset(protected),
                   private_modules=private_modules, theorems=frozenset(theorems),
                   premise_prefixes=premise_prefixes)

    @classmethod
    def load(cls, path: str | Path, *,
             premise_prefixes: tuple[str, ...] = DEFAULT_PREMISE_PREFIXES) -> NameUniverse:
        """Read the TSV `dump_env_names` wrote. Malformed rows are an error, never a skip."""
        p = Path(path)
        rows: list[tuple[str, str, str]] = []
        with p.open(encoding="utf-8") as fh:
            for i, line in enumerate(fh, 1):
                line = line.rstrip("\n")
                if not line:
                    continue
                parts = line.split("\t")
                if len(parts) != 3:
                    raise ValueError(f"{p}:{i}: expected 3 tab-separated fields, got {len(parts)}")
                rows.append((parts[0], parts[1], parts[2]))
        if not rows:
            raise ValueError(f"{p}: empty name table — the Lean dump did not run")
        return cls.from_rows(rows, premise_prefixes=premise_prefixes)

    def is_theorem(self, name: str) -> bool:
        """A proof of a Prop, as opposed to type vocabulary. See `theorems`."""
        return name in self.theorems

    def as_dict(self) -> dict[str, object]:
        return {"n_public": self.n_public, "n_premises": self.n_premises,
                "premise_prefixes": list(self.premise_prefixes),
                "n_protected": len(self.protected), "n_private": len(self.private_modules),
                "n_theorems": len(self.theorems),
                "n_modules": len(set(self.modules.values()))}


def dump_env_names(session: object, env: int, out_path: str | Path, *,
                   timeout_s: int = 600) -> tuple[Path, int]:
    """Run `DumpEnvNames.lean` against an `import Mathlib` environment. Returns `(path, n_rows)`.

    The snippet writes the table itself. An earlier version printed one name per line and the REPL,
    which collects `#eval` output into a single JSON message, built a ~16 MB escaped string: measured,
    it had not returned after 10 minutes. Writing the file returns in 6.7 s.
    """
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    code = _DUMP_SRC.read_text(encoding="utf-8").replace(_OUT_TOKEN, str(out))
    reply = session.run(code, env=env, timeout_s=timeout_s)  # type: ignore[attr-defined]
    if not reply.ok:
        raise RuntimeError(f"env-name dump {reply.outcome.value}: {reply.error[:300]}")
    if reply.errors:
        raise RuntimeError(f"env-name dump reported errors: {reply.errors[:2]}")
    n = -1
    for m in reply.messages:
        for line in str(m.get("data", "")).splitlines():
            if line.startswith("SCMD_DONE "):
                n = int(line.split()[1])
    if n < 0:
        raise RuntimeError("env-name dump produced no SCMD_DONE line")
    if not out.exists():
        raise RuntimeError(f"env-name dump reported {n} rows but wrote no file at {out}")
    return out, n


def iter_rows(path: str | Path) -> Iterator[tuple[str, str, str]]:
    """Stream the table without building the tables — for tests and for `corpus-summary`-style tools."""
    with Path(path).open(encoding="utf-8") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if line:
                parts = line.split("\t")
                if len(parts) == 3:
                    yield (parts[0], parts[1], parts[2])
