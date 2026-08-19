"""The Lean knowledge base's evidence layer: claims about Lean, pinned by a REPL that answers them.

WHY THIS EXISTS
───────────────
Every stage so far learned Lean the hard way and paid for it. S2 lost 9,636 theorem headers (5.2%)
to `set_option … in` nesting the declaration it wraps. S3 mis-resolved 16.2% of mathlib because a
dotted declaration NAME opens its own namespace. S7 lost 54 of 158 mutants in a file because an
unknown tactic is a PARSE error `first` cannot catch. None of it was unknowable in advance — it is
in the pinned toolchain's own source, on disk, or one REPL command away.

`references/lean/` is the place to look before rediscovering. This module is what keeps it true: a
claim in a note is either a `file:line` quote from the v4.31.0 source (structural — it cannot drift
without the pin moving) or a **probe** (behavioural — it can), and a probe is a Lean command whose
reply is recorded, committed, and re-run.

WHAT MAKES A RECORDED REPLY A USEFUL FIXTURE, AND WHAT WOULD RUIN IT
───────────────────────────────────────────────────────────────────
Not the raw reply. A raw reply carries `env` ids that increment per command in a session — so the
same probe records a different number depending on what ran before it — plus elapsed times and, with
`infotree`, megabytes. Recording that verbatim gives a fixture that churns on every run and proves
nothing.

So each probe declares an OBSERVER: a pure, named projection of the reply down to the fact the probe
is about. `messages` keeps severities, positions and message text; `counts` keeps only the shape;
`infotree_kinds` keeps a sorted histogram of node kinds and not one node. Nothing time-dependent and
nothing session-dependent survives the projection, which is what makes "regenerate twice, diff must
be empty" a real check rather than a hope.

WHY ONE SESSION AND NOT A POOL
──────────────────────────────
`ReplPool` pays `import Mathlib` per worker (~14 s measured). At this probe count that is a loss:
the whole sweep is a few dozen commands, each milliseconds once the environment exists. So the
runner opens ONE session and establishes one environment per distinct header, which is the same
grouping a pool would give without paying for it N times. If the registry ever grows past a few
hundred probes, revisit — the interface (`run_probes`) does not change.

THE HEADER IS PART OF THE CLAIM, NOT SETUP
──────────────────────────────────────────
S7 measured this the expensive way: `norm_num`, `tauto`, `aesop`, `positivity`, `linarith` and
`ring` are unavailable in a file with a small import closure, while `rfl assumption trivial omega
decide simp simp_all exact?` are not — and one absent member poisons a whole `first` block at parse
time. A probe that silently ran under `import Mathlib` would therefore answer a question nobody
asked. `Probe.header` is the literal text elaborated to build the environment, it is part of the
probe's identity, and `""` means a bare REPL command with no imports at all.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from typing import Any, Callable, Final, Sequence

from scmd.common.ids import sha256_obj
from scmd.common.schemas import (
    PINNED_LEAN_TOOLCHAIN,
    PINNED_MATHLIB_REV,
    PINNED_REPL_COMMIT,
)

#: Bumped when the recorded shape changes in a way that makes an old fixture unreadable rather than
#: merely out of date. The observers' output shape is the thing this versions.
PROBE_SCHEMA: Final[str] = "lean_probes/1"

#: The header every probe gets unless it declares otherwise.
MATHLIB: Final[str] = "import Mathlib"


@dataclass(frozen=True)
class Probe:
    """One Lean question, and the command that answers it.

    `id` is `<AREA>-<topic>-<what>`; the AREA letter matches `references/lean/` (K kernel, E
    environment, T tactics/syntax, N mathlib conventions). `note` is the note stem that must cite
    it — `tests/unit/test_lean_kb.py` asserts the citation exists in both directions, so a probe
    nobody explains and a note citing a probe that does not exist are both red.
    """

    id: str
    note: str
    asks: str
    source: str
    header: str = MATHLIB
    observe: str = "messages"
    all_tactics: bool = False
    infotree: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


# ── observers: ReplResult -> a small, deterministic, JSON-able fact ─────────────────────────────
#
# Every one of these must be a pure function of the reply's CONTENT. Anything that depends on when
# the probe ran, or on what ran before it in the session, does not belong in a fixture that a later
# run has to reproduce byte for byte.

#: Absolute paths in a recorded reply would pin the fixture to the host that generated it. node1's
#: REPL lives at a different path from the laptop's, and either host may regenerate — so a message
#: carrying one is scrubbed rather than recorded. This is not hypothetical: the first run of
#: `K-elaborator-introduces-unwritten-constants` hit a `panic!` and wrote 90 lines of backtrace, every
#: frame prefixed with this host's `/home/maxbrain/LeanAI/deps/tools/repl/...`.
_ABS_PATH = re.compile(r"/(?:home|data|usr|nix|root)/[^\s:)\]]*")


def _scrub(s: str) -> str:
    return _ABS_PATH.sub("<abs>", s)


def _msg(m: dict, *, pos: bool = True) -> dict[str, Any]:
    out: dict[str, Any] = {"severity": m.get("severity", ""),
                           "data": _scrub((m.get("data") or "").strip())}
    if pos and isinstance(m.get("pos"), dict):
        out["pos"] = {"line": m["pos"].get("line"), "column": m["pos"].get("column")}
    return out


def _obs_messages(r: Any) -> dict[str, Any]:
    """Severity, position and text of every message. The default, and the most informative."""
    return {
        "outcome": r.outcome.value,
        "messages": [_msg(m) for m in r.messages],
        "n_sorries": len(r.sorries),
    }


def _obs_messages_no_pos(r: Any) -> dict[str, Any]:
    """As above without positions — for probes whose answer is the text and whose layout is noise."""
    return {
        "outcome": r.outcome.value,
        "messages": [_msg(m, pos=False) for m in r.messages],
        "n_sorries": len(r.sorries),
    }


def _obs_counts(r: Any) -> dict[str, Any]:
    """Only the shape. For probes where the QUESTION is whether it elaborates at all.

    `n_warnings` is here for the probes whose claim is "warnings only, no error" — recording 64
    identical unused-variable messages verbatim would be noise, but recording that there WERE 64
    of them and zero errors is exactly the claim.
    """
    return {
        "outcome": r.outcome.value,
        "n_errors": len(r.errors),
        "n_warnings": len([m for m in r.messages if m.get("severity") == "warning"]),
        "n_infos": len(r.infos),
        "n_sorries": len(r.sorries),
    }


def _walk_infotree(nodes: Sequence[dict], depth: int = 0):
    for n in nodes or []:
        if not isinstance(n, dict):
            continue
        node = n.get("node") or {}
        yield depth, str(node.get("kind") or n.get("kind") or "?")
        yield from _walk_infotree(node.get("children") or n.get("children") or [], depth + 1)


def _obs_infotree_kinds(r: Any) -> dict[str, Any]:
    """A histogram of node kinds and the root count — never a node.

    S2's most expensive finding was that `infotree: "original"` returns ZERO declarations because it
    filters out the `CommandInfo` roots. That is a claim about which kinds appear at which depth, so
    the histogram is exactly the right projection: it settles the question and is three lines long,
    where the tree itself is megabytes.
    """
    hist: dict[str, int] = {}
    for _, kind in _walk_infotree(r.infotree):
        hist[kind] = hist.get(kind, 0) + 1
    return {
        "outcome": r.outcome.value,
        "n_roots": len(r.infotree),
        "root_kinds": sorted({k for d, k in _walk_infotree(r.infotree) if d == 0}),
        "kinds": dict(sorted(hist.items())),
    }


def _obs_tactics(r: Any) -> dict[str, Any]:
    """The `tactics` array reduced to text and span shape (GAP-M1-002's wire format)."""
    return {
        "outcome": r.outcome.value,
        "n_tactics": len(r.tactics),
        "tactics": [
            {
                "tactic": (t.get("tactic") or "").strip(),
                "pos": t.get("pos"),
                "endPos": t.get("endPos"),
                "usedConstants": sorted(t.get("usedConstants") or []),
            }
            for t in r.tactics
        ],
    }


OBSERVERS: Final[dict[str, Callable[[Any], dict[str, Any]]]] = {
    "messages": _obs_messages,
    "messages_no_pos": _obs_messages_no_pos,
    "counts": _obs_counts,
    "infotree_kinds": _obs_infotree_kinds,
    "tactics": _obs_tactics,
}


# ── the registry ────────────────────────────────────────────────────────────────────────────────
#
# Grouped by note. Order within the tuple is irrelevant — the digest sorts by id — but keeping a
# note's probes together is how a reader checks that a note's claims are all actually pinned.

PROBES: Final[tuple[Probe, ...]] = (

    # ── E: environment and declarations ─────────────────────────────────────────────────────────

    Probe(
        id="E-constantinfo-variants",
        note="constantinfo",
        asks="Which ConstantInfo variants exist, and what does the environment call each kind?",
        source="#print Lean.ConstantInfo",
        observe="messages_no_pos",
    ),
    Probe(
        id="E-constantinfo-census",
        note="constantinfo",
        asks="How is the whole `import Mathlib` environment distributed over those variants?",
        source=(
            "open Lean in\n"
            "#eval show CoreM Unit from do\n"
            "  let env ← getEnv\n"
            "  let mut h : Std.HashMap String Nat := {}\n"
            "  for (_, ci) in env.constants.toList do\n"
            "    let k := match ci with\n"
            "      | .axiomInfo _ => \"axiom\" | .defnInfo _ => \"defn\" | .thmInfo _ => \"thm\"\n"
            "      | .opaqueInfo _ => \"opaque\" | .quotInfo _ => \"quot\"\n"
            "      | .inductInfo _ => \"induct\" | .ctorInfo _ => \"ctor\" | .recInfo _ => \"rec\"\n"
            "    h := h.insert k (h.getD k 0 + 1)\n"
            "  for (k, v) in h.toList.mergeSort (fun a b => a.1 < b.1) do\n"
            "    IO.println s!\"{k} {v}\""
        ),
        observe="messages_no_pos",
    ),

    Probe(
        id="E-generated-recursor-has-no-source",
        note="generated-declarations",
        asks="Does a recursor exist as a constant with a type, while having no source declaration?",
        source=(
            "open Lean in\n"
            "#eval show CoreM Unit from do\n"
            "  let env ← getEnv\n"
            "  for n in [`Nat.rec, `Nat.casesOn, `Nat.noConfusion, `Prod.fst, `Nat.add.eq_def] do\n"
            "    match env.find? n with\n"
            "    | none    => IO.println s!\"{n} ABSENT\"\n"
            "    | some ci =>\n"
            "      let kind := match ci with\n"
            "        | .recInfo _ => \"rec\" | .defnInfo _ => \"defn\" | .thmInfo _ => \"thm\"\n"
            "        | .ctorInfo _ => \"ctor\" | .inductInfo _ => \"induct\" | _ => \"other\"\n"
            "      IO.println s!\"{n} {kind} ranges={(← findDeclarationRanges? n).isSome}\""
        ),
        observe="messages_no_pos",
    ),
    Probe(
        id="E-equation-lemmas-are-lazy",
        note="generated-declarations",
        asks="Do equation lemmas exist in the environment before something asks for them?",
        source=(
            "open Lean Meta in\n"
            "#eval show MetaM Unit from do\n"
            "  IO.println s!\"before={((← getEnv).find? `Nat.add.eq_1).isSome}\"\n"
            "  let e ← getEqnsFor? `Nat.add\n"
            "  IO.println s!\"getEqnsFor?={e.map (·.toList)}\"\n"
            "  IO.println s!\"after={((← getEnv).find? `Nat.add.eq_1).isSome}\""
        ),
        observe="messages_no_pos",
    ),
    Probe(
        id="E-private-name-mangling",
        note="names-and-visibility",
        asks="What does a `private` declaration look like in the constant table?",
        source=(
            "private theorem scmd_probe_priv : True := trivial\n"
            "open Lean in\n"
            "#eval show CoreM Unit from do\n"
            "  for (n, _) in (← getEnv).constants.toList do\n"
            "    if (n.toString.splitOn \"scmd_probe_priv\").length > 1 then\n"
            "      IO.println s!\"raw={n}\"\n"
            "      IO.println s!\"  isPrivateName={isPrivateName n}\"\n"
            "      IO.println s!\"  privateToUserName?={privateToUserName? n}\""
        ),
        observe="messages_no_pos",
    ),
    Probe(
        id="E-to-additive-pair",
        note="to-additive",
        asks="Is the additive image a real constant, and does it carry a declaration range?",
        source=(
            "open Lean in\n"
            "#eval show CoreM Unit from do\n"
            "  for n in [`mul_comm, `add_comm, `mul_one, `add_zero] do\n"
            "    let r ← findDeclarationRanges? n\n"
            "    IO.println s!\"{n} exists={((← getEnv).find? n).isSome} ranges={r.isSome}\""
        ),
        observe="messages_no_pos",
    ),

    # ── the signature-as-token-sequence question: Lean's own answer is DiscrTree ────────────────
    # `Lean/Meta/DiscrTree/Types.lean:16-24` flattens any type into a flat sequence over seven
    # symbols, for exactly one query: which stored declaration's conclusion could match this hole.
    # `simp`, `exact?` and `aesop` all run on it. These three probes pin what that sequence does and
    # does not carry, because every property below changes what a signature channel could encode.
    Probe(
        id="E-discr-tree-key-is-conclusion-only",
        note="signature-keys",
        asks="Does the built-in `#discr_tree_key` index a theorem's HYPOTHESES, or only its "
             "conclusion? (the A_1..A_p side of the signature)",
        source="#discr_tree_key mul_le_mul",
        observe="messages_no_pos",
    ),
    Probe(
        id="E-discr-tree-key-is-mostly-wildcard",
        note="signature-keys",
        asks="What is a key path actually made of — how much of it is a real head symbol and how "
             "much is `star`?",
        source=(
            "open Lean Meta DiscrTree in\n"
            "#eval show MetaM Unit from do\n"
            "  for n in [`Nat.add_comm, `mul_le_mul, `List.length_append] do\n"
            "    let (mvars, _, concl) ← withReducible <| "
            "forallMetaTelescopeReducing (← getConstInfo n).type\n"
            "    let ks ← mkPath concl\n"
            "    let mut star := 0\n"
            "    let mut cst := 0\n"
            "    for k in ks do\n"
            "      match k with\n"
            "      | .star => star := star + 1\n"
            "      | .const _ _ => cst := cst + 1\n"
            "      | _ => pure ()\n"
            "    IO.println s!\"{n} binders={mvars.size} keys={ks.size} "
            "star={star} const={cst}\""
        ),
        observe="messages_no_pos",
    ),
    Probe(
        id="E-discr-tree-key-drops-universes-but-the-rendering-shows-them",
        note="signature-keys",
        asks="`DiscrTree` ignores universe levels — but does `keysAsPattern` print them anyway, "
             "i.e. is the rendered pattern a faithful serialisation of the key sequence?",
        source=(
            "open Lean Meta DiscrTree in\n"
            "#eval show MetaM Unit from do\n"
            "  let (_, _, concl) ← withReducible <| "
            "forallMetaTelescopeReducing (← getConstInfo `List.length_append).type\n"
            "  let ks ← mkPath concl\n"
            "  IO.println s!\"n_keys={ks.size}\"\n"
            "  for k in ks do\n"
            "    match k with\n"
            "    | .const c a => IO.println s!\"  const {c} arity={a}\"\n"
            "    | .star => IO.println \"  star\"\n"
            "    | .arrow => IO.println \"  arrow\"\n"
            "    | .other => IO.println \"  other\"\n"
            "    | _ => IO.println \"  lit/fvar/proj\"\n"
            "  IO.println s!\"pattern={(← (← keysAsPattern ks).format).pretty}\""
        ),
        observe="messages_no_pos",
    ),

    Probe(
        id="E-protected-open",
        note="names-and-visibility",
        asks="Does `open Nat` bring the protected `Nat.add_comm` into scope as `add_comm`?",
        source="open Nat in\n#check @add_comm",
        observe="messages_no_pos",
    ),
    # ── the S15 pair: the SAME source, the SAME scopes, two different environments ──────────────
    # These two probes are one claim and must be read together. `Sigma.desc` is written by
    # `CategoryTheory.PreGaloisCategory.exists_lift_of_mono` in
    # `Mathlib/CategoryTheory/Galois/Full.lean`, whose only import is `...Galois.Action`. Under that
    # closure the name means the COPRODUCT `CategoryTheory.Limits.Sigma.desc`; under `import
    # Mathlib` a nearer namespace match exists and wins. Resolution is not a property of the name
    # and the scopes — it is a property of the ENVIRONMENT, and SCMD extracts in one and verifies in
    # another. This is the mechanism behind `[S15]`'s fired stop clause.
    Probe(
        id="E-resolution-is-relative-to-the-import-closure",
        note="syntax-and-parsing",
        header="import Mathlib.CategoryTheory.Galois.Action",
        asks="In the target's OWN closure, what does `Sigma.desc` mean, and does "
             "`CategoryTheory.Sigma.desc` exist at all?",
        source=(
            "namespace CategoryTheory\n"
            "namespace PreGaloisCategory\n"
            "open Limits Functor\n"
            "#check @Sigma.desc\n"
            "end PreGaloisCategory\n"
            "end CategoryTheory\n"
            "#check @CategoryTheory.Sigma.desc"
        ),
        observe="messages_no_pos",
    ),
    Probe(
        id="E-import-mathlib-offers-a-nearer-namespace-match",
        note="syntax-and-parsing",
        asks="Under `import Mathlib`, does the same source pick a DIFFERENT constant?",
        source=(
            "namespace CategoryTheory\n"
            "namespace PreGaloisCategory\n"
            "open Limits Functor\n"
            "#check @Sigma.desc\n"
            "end PreGaloisCategory\n"
            "end CategoryTheory\n"
            "#check @CategoryTheory.Sigma.desc"
        ),
        observe="messages_no_pos",
    ),
    Probe(
        id="E-open-ambiguity-is-resolved-by-elaboration",
        note="syntax-and-parsing",
        asks=("When an `open` puts a second constant of the same suffix in scope, does the OPENED "
              "one win by scope rank — or does Lean try both and keep what elaborates?"),
        source=(
            "open ENNReal in\n"
            "example (a b c : ℝ) (h : a - b = a - c) : True := by\n"
            "  have := sub_right_inj.mp h\n"
            "  trivial\n"
            "#check @ENNReal.sub_right_inj\n"
            "#check @sub_right_inj"
        ),
        observe="messages_no_pos",
    ),
    Probe(
        id="E-dotted-decl-opens-namespace",
        note="names-and-visibility",
        asks="Does a dotted declaration NAME open its own namespace for the body? (S3's rule)",
        source=(
            "namespace ScmdProbe\n"
            "theorem a : True := trivial\n"
            "end ScmdProbe\n"
            "theorem ScmdProbe.b : True := a\n"
            "theorem scmd_probe_c : True := a"
        ),
        observe="messages",
    ),

    # ── T: tactics, syntax, infotrees ───────────────────────────────────────────────────────────

    Probe(
        id="T-infotree-original-drops-roots",
        note="infotrees",
        asks="Does `infotree: \"original\"` return the CommandInfo declaration roots? (S2's finding)",
        source="theorem scmd_probe_it (n : Nat) : n + 0 = n := by simp",
        infotree="original",
        observe="infotree_kinds",
    ),
    Probe(
        id="T-infotree-full-keeps-roots",
        note="infotrees",
        asks="And does `infotree: \"full\"` keep them?",
        source="theorem scmd_probe_it2 (n : Nat) : n + 0 = n := by simp",
        infotree="full",
        observe="infotree_kinds",
    ),

    Probe(
        id="T-first-commits-on-progress",
        note="tactic-framework",
        asks="Does `first | simp | exact?` ever reach `exact?` when `simp` makes progress? (S7)",
        source=(
            "theorem scmd_probe_first (n : Nat) : n + 0 = n := by\n"
            "  first\n"
            "  | simp\n"
            "  | exact?"
        ),
        observe="messages_no_pos",
    ),
    # The pair below is one claim in two halves, and neither half proves it alone. `simp` makes
    # progress on this goal and cannot close it, so the first probe must FAIL; the second wraps every
    # alternative in `(tac; done)` and must SUCCEED. Read together they show `done` forcing the
    # backtrack that bare `first` refuses. A single "it closed" observation would be ambiguous —
    # `T-first-commits-on-progress` closes too, for the opposite reason.
    Probe(
        id="T-simp-alone-cannot-close-it",
        note="tactic-framework",
        asks="Control: does plain `simp` leave this goal open? (it must, or the next probe is vacuous)",
        source="theorem scmd_probe_simp_open (a b : Nat) (h : a = b) : a + 0 = b := by simp",
        observe="messages_no_pos",
    ),
    Probe(
        id="T-first-with-done-backtracks",
        note="tactic-framework",
        asks="Does `(tac; done)` per alternative force the backtrack? (the S7 battery's shape)",
        source=(
            "theorem scmd_probe_first_done (a b : Nat) (h : a = b) : a + 0 = b := by\n"
            "  first\n"
            "  | (simp; done)\n"
            "  | (simp [h]; done)\n"
            "  | sorry"
        ),
        observe="messages_no_pos",
    ),
    Probe(
        id="T-unknown-tactic-is-a-parse-error",
        note="tactic-framework",
        asks="Is an unavailable tactic inside `first` a parse error the combinator cannot catch?",
        source=(
            "theorem scmd_probe_unknown (n : Nat) : n + 0 = n := by\n"
            "  first\n"
            "  | (scmd_no_such_tactic; done)\n"
            "  | (simp; done)"
        ),
        header="",
        observe="messages",
    ),

    Probe(
        id="T-tactic-spans-are-nested",
        note="infotrees",
        asks="Do the reported tactic spans nest, so they do not tile the proof? (GAP-M1-002)",
        source=(
            "theorem scmd_probe_nested (a b : Nat) : a + b = b + a := by\n"
            "  induction a with\n"
            "  | zero => simp\n"
            "  | succ n ih => omega"
        ),
        all_tactics=True,
        observe="tactics",
    ),

    # ── K: kernel and axioms ────────────────────────────────────────────────────────────────────

    Probe(
        id="K-native-decide-axioms",
        note="kernel-and-axioms",
        asks="Which axioms does a clean, sorry-free `native_decide` proof rest on?",
        source=(
            "theorem scmd_probe_nd : (2 : Nat) + 2 = 4 := by native_decide\n"
            "#print axioms scmd_probe_nd"
        ),
        observe="messages_no_pos",
    ),
    Probe(
        id="K-sorry-axioms",
        note="kernel-and-axioms",
        asks="And a `sorry` proof — is sorryAx visible to `#print axioms` as well as to `sorries`?",
        source=(
            "theorem scmd_probe_sorry : (2 : Nat) + 2 = 4 := by sorry\n"
            "#print axioms scmd_probe_sorry"
        ),
        observe="messages_no_pos",
    ),
    Probe(
        id="K-print-axioms-is-not-a-constant-closure",
        note="sufficiency-source-vs-kernel",
        asks="Does `#print axioms` report the CONSTANTS a proof used, or only its axioms? (R7)",
        source=(
            "theorem scmd_probe_uses (a b : Nat) : a + b = b + a := Nat.add_comm a b\n"
            "#print axioms scmd_probe_uses"
        ),
        observe="messages_no_pos",
    ),
    Probe(
        id="K-default-simp-set-size",
        note="ambient-reach",
        asks="How many lemmas can one admissible `simp` reach without occupying a BASE slot?",
        source=(
            "open Lean Meta in\n"
            "#eval show MetaM Unit from do\n"
            "  let s ← simpExtension.getTheorems\n"
            "  IO.println s!\"default_simp={s.lemmaNames.toList.length}\"\n"
            "  IO.println s!\"post={s.post.size} pre={s.pre.size}\""
        ),
        observe="messages_no_pos",
    ),
    Probe(
        id="K-decide-constant-use",
        note="ambient-reach",
        asks="And how many constants does a `decide` proof of a two-token goal name?",
        source=(
            "theorem scmd_probe_dec : (2 : Nat) + 2 = 4 := by decide\n"
            "open Lean in\n"
            "#eval show CoreM Unit from do\n"
            "  let some ci := (← getEnv).find? `scmd_probe_dec | IO.println \"ABSENT\"\n"
            "  let some v := ci.value? (allowOpaque := true) | IO.println \"NO VALUE\"\n"
            "  IO.println s!\"n_used={v.getUsedConstants.size}\""
        ),
        observe="messages_no_pos",
    ),
    Probe(
        id="K-theorem-values-are-opaque-by-default",
        note="sufficiency-source-vs-kernel",
        asks="Can you read a theorem's proof term without asking for it explicitly?",
        source=(
            "theorem scmd_probe_op (a b : Nat) : a + b = b + a := Nat.add_comm a b\n"
            "open Lean in\n"
            "#eval show CoreM Unit from do\n"
            "  let some ci := (← getEnv).find? `scmd_probe_op | IO.println \"ABSENT\"\n"
            "  IO.println s!\"value? default={(ci.value? ).isSome} \"\n"
            "  IO.println s!\"value? allowOpaque={(ci.value? (allowOpaque := true)).isSome}\""
        ),
        observe="messages_no_pos",
    ),
    Probe(
        id="K-elaborator-introduces-unwritten-constants",
        note="sufficiency-source-vs-kernel",
        asks="How many constants does a proof term name that its SOURCE never wrote? (R7)",
        source=(
            "theorem scmd_probe_simp (n : Nat) : n + 0 = n := by simp\n"
            "theorem scmd_probe_exact (a b : Nat) : a + b = b + a := Nat.add_comm a b\n"
            "open Lean in\n"
            "#eval show CoreM Unit from do\n"
            "  for n in [`scmd_probe_simp, `scmd_probe_exact] do\n"
            "    let some ci := (← getEnv).find? n | IO.println s!\"{n} ABSENT\"\n"
            "    let some v := ci.value? (allowOpaque := true) | IO.println s!\"{n} NO VALUE\"\n"
            "    let cs := v.getUsedConstants\n"
            "    IO.println s!\"{n} n_used={cs.size}\"\n"
            "    for c in cs.qsort (fun a b => a.toString < b.toString) do IO.println s!\"    {c}\""
        ),
        observe="messages_no_pos",
    ),

    # ── T: pretty-printing, and whether its output is input ─────────────────────────────────────

    Probe(
        id="T-pp-is-namespace-relative",
        note="pretty-printing",
        asks="Does a printed type depend on which namespaces are open where it was printed?",
        source=(
            "#check @Set.Iic\n"
            "open Set in\n"
            "#check @Set.Iic"
        ),
        observe="messages_no_pos",
    ),
    Probe(
        id="T-pp-proofs-elides-to-an-unparseable-marker",
        note="pretty-printing",
        asks="What does the printer emit for a proof term, and does turning the elision off help?",
        source=(
            "#check (⟨1, by omega⟩ : {n : Nat // 0 < n})\n"
            "set_option pp.proofs true in\n"
            "#check (⟨1, by omega⟩ : {n : Nat // 0 < n})"
        ),
        observe="messages_no_pos",
    ),
    Probe(
        id="T-pp-omits-binder-types-it-thinks-are-inferable",
        note="pretty-printing",
        asks="Are `∃` binder types printed? They are not inferable once the statement stands alone.",
        source=(
            "#check @Nat.exists_eq_add_of_le\n"
            "set_option pp.funBinderTypes true in\n"
            "#check @Nat.exists_eq_add_of_le"
        ),
        observe="messages_no_pos",
    ),
    Probe(
        id="K-hypothesis-universes-are-rigid",
        note="hypothesis-style",
        asks="Can a premise presented as a HYPOTHESIS be used at two different universes?",
        source=(
            "universe scmd_u\n"
            "def scmd_probe_rigid (p : ∀ {α : Type scmd_u}, α → α) :\n"
            "    (Nat → Nat) × (Type → Type) := (fun n => p n, fun t => p t)"
        ),
        observe="messages_no_pos",
    ),
    Probe(
        id="K-a-global-premise-is-polymorphic",
        note="hypothesis-style",
        asks="…and does the same premise used as a GLOBAL constant manage it?",
        source=(
            "def scmd_probe_id {α : Type u} (a : α) : α := a\n"
            "def scmd_probe_poly :\n"
            "    (Nat → Nat) × (Type → Type) := (fun n => scmd_probe_id n, "
            "fun t => scmd_probe_id t)"
        ),
        header="",
        observe="messages_no_pos",
    ),
    Probe(
        id="K-mathlib-is-in-scope-so-admissibility-is-not-structural",
        note="hypothesis-style",
        asks="With `import Mathlib` in scope, can a hypothesis-style proof ignore every slot?",
        source=(
            "theorem scmd_probe_bypass (p : ∀ (a b : Nat), a + b = b + a) (x y : Nat) :\n"
            "    x + y = y + x := Nat.add_comm x y"
        ),
        observe="messages_no_pos",
    ),

    Probe(
        id="T-pp-sanitizes-shadowed-names-with-a-dagger",
        note="pretty-printing",
        asks="How is an inaccessible binder printed, and does turning sanitizing off give an ident?",
        source=(
            "example (h : ∃ n : Nat, 0 < n) : True := by\n"
            "  obtain ⟨_, _⟩ := h\n"
            "  trace_state\n"
            "  trivial\n"
            "set_option pp.sanitizeNames false in\n"
            "example (h : ∃ n : Nat, 0 < n) : True := by\n"
            "  obtain ⟨_, _⟩ := h\n"
            "  trace_state\n"
            "  trivial"
        ),
        observe="messages_no_pos",
    ),

    # ── T: what a binder may legally be called (S7b's name randomiser) ──────────────────────────

    Probe(
        id="T-a-dotted-name-is-not-a-binder",
        note="binder-names",
        asks="Is a dotted identifier (`Foo.bar`) a legal binder name? (S3's rule read backwards)",
        source="theorem scmd_probe_dotted_binder (Foo.bar : Nat) : True := trivial",
        observe="messages",
    ),
    Probe(
        id="T-a-keyword-is-not-a-binder",
        note="binder-names",
        asks="Is a Lean keyword (`from`, `at`, `have`) a legal binder name?",
        source=(
            "theorem scmd_probe_kw_from (from : Nat) : True := trivial\n"
            "theorem scmd_probe_kw_at (at : Nat) : True := trivial\n"
            "theorem scmd_probe_kw_have (have : Nat) : True := trivial"
        ),
        observe="messages",
    ),
    # The pair below is one claim in two halves. The binder's type is chosen so that only the LOCAL
    # reading closes the goal: the global `add_comm` is commutativity over an `AddCommMagma` and can
    # prove neither `x + 0 = x` directly nor survive `simp only` here, so a clean outcome IS the
    # observation that the binder shadowed it. `trace_state` records the resolved type verbatim.
    Probe(
        id="T-a-binder-shadows-the-global-lemma",
        note="binder-names",
        asks="Does a binder named after a mathlib lemma shadow it for `exact` and `simp` alike?",
        source=(
            "theorem scmd_probe_shadow (add_comm : ∀ (n : Nat), n + 0 = n) (x : Nat) :\n"
            "    x + 0 = x := by\n"
            "  have h := add_comm\n"
            "  trace_state\n"
            "  exact h x\n"
            "theorem scmd_probe_shadow_simp (add_comm : ∀ (n : Nat), n + 0 = n) (x : Nat) :\n"
            "    x + 0 = x := by simp only [add_comm]"
        ),
        observe="messages_no_pos",
    ),
    Probe(
        id="T-shadowing-under-open-is-not-ambiguous",
        note="binder-names",
        asks="When an `open` scope supplies the same name, does the binder win or is it ambiguous?",
        source=(
            "namespace ScmdShadowNs\n"
            "theorem scmd_shadow_fact : True := trivial\n"
            "end ScmdShadowNs\n"
            "open ScmdShadowNs in\n"
            "theorem scmd_probe_shadow_open (scmd_shadow_fact : 1 + 1 = 2) : 1 + 1 = 2 :=\n"
            "  scmd_shadow_fact"
        ),
        observe="messages_no_pos",
    ),

    # ── K: hypothesis-style, continued — the substrate's remaining unprobed assumptions ─────────

    # The type `0 ≤ Fintype.card α` forces instance synthesis for `Fintype α`, `α` is a variable so
    # no global instance can answer, and the ONLY candidate is the binder. The `#check` under
    # `pp.explicit` records WHICH term filled the instance argument (`@Fintype.card α p`), so the
    # reply shows the mechanism rather than leaving a clean outcome to be interpreted. The design
    # expectation was the opposite — that only `[inst : …]` binders join the local instance set —
    # and the probe refuted it, which is why the id states the measured fact.
    Probe(
        id="K-an-explicit-class-binder-is-a-local-instance",
        note="hypothesis-style",
        asks="Is a class-typed premise usable when presented as an EXPLICIT binder `(p : C α)`?",
        source=(
            "theorem scmd_probe_inst_explicit {α : Type} (p : Fintype α) :\n"
            "    0 ≤ Fintype.card α := Nat.zero_le _\n"
            "theorem scmd_probe_inst_implicit {α : Type} [inst : Fintype α] :\n"
            "    0 ≤ Fintype.card α := Nat.zero_le _\n"
            "set_option pp.explicit true in\n"
            "#check @scmd_probe_inst_explicit"
        ),
        observe="messages",
    ),
    Probe(
        id="K-sixty-four-unused-binders-are-warnings-only",
        note="hypothesis-style",
        asks="Do K_MAX = 64 unused slots elaborate without error under mathlib's own option set?",
        source=(
            "set_option autoImplicit false\n"
            "set_option maxSynthPendingDepth 3\n"
            "set_option pp.unicode.fun true\n"
            "theorem scmd_probe_many_binders "
            + " ".join(f"(p{i} : {i} + 0 = {i})" for i in range(64))
            + " : True := trivial"
        ),
        observe="counts",
    ),

    # ── K: minted private globals — the GAP-M2-008 fork's candidate substrate ───────────────────
    #
    # GAP-M2-008 measured the hypothesis substrate at 0.0721 gold-elaboration, 66x the universe
    # bound, because a binder freezes its universes as rigid parameters. The candidate that
    # replaces it emits each slot as a fresh PRIVATE DECLARATION in a prelude before the target —
    # `private theorem s.{u} : β := @real_name` — with the slot text β unchanged (the soundness
    # property `paraphrase` needs) and the witness being the bank's own defeq check reused as a
    # proof. These probes pin which of the measured failure mechanisms that shape dissolves.

    Probe(
        id="K-a-minted-private-theorem-is-polymorphic",
        note="minted-globals",
        asks="Does a Prop premise MINTED as a private theorem (witness: the real lemma) "
             "instantiate freshly at two universes in one proof?",
        source=(
            "private theorem scmd_mint_symm.{sw} : ∀ {α : Sort sw} {a b : α}, a = b → b = a :=\n"
            "  @Eq.symm\n"
            "theorem scmd_mint_symm_use (h1 : (1 : Nat) = 1) (h2 : Nat = Nat) :\n"
            "    ((1 : Nat) = 1) ∧ (Nat = Nat) := ⟨scmd_mint_symm h1, scmd_mint_symm h2⟩"
        ),
        observe="messages_no_pos",
    ),
    Probe(
        id="K-a-minted-def-premise-is-polymorphic",
        note="minted-globals",
        asks="…and the exact shape `K-hypothesis-universes-are-rigid` fails on, minted instead?",
        source=(
            "private noncomputable def scmd_mint_id.{sv} : ∀ {α : Type sv}, α → α := @id\n"
            "noncomputable def scmd_mint_id_use : (Nat → Nat) × (Type → Type) :=\n"
            "  (fun n => scmd_mint_id n, fun t => scmd_mint_id t)"
        ),
        observe="messages_no_pos",
    ),
    Probe(
        id="K-a-section-variable-is-a-binder-and-as-rigid",
        note="minted-globals",
        asks="Is a section `variable` an escape from binder rigidity, or the same binder again?",
        source=(
            "universe scmd_vu\n"
            "section\n"
            "variable (scmd_var_id : ∀ {α : Type scmd_vu}, α → α)\n"
            "def scmd_var_use : (Nat → Nat) × (Type → Type) :=\n"
            "  (fun n => scmd_var_id n, fun t => scmd_var_id t)\n"
            "end"
        ),
        observe="messages_no_pos",
    ),
    Probe(
        id="K-a-minted-def-is-the-def-not-an-opaque-variable",
        note="minted-globals",
        asks="Is a def premise minted as a private def defeq-transparent and legal in `simp […]`?",
        source=(
            "private noncomputable def scmd_mint_sinh : ℂ → ℂ := Complex.sinh\n"
            "example : scmd_mint_sinh = Complex.sinh := rfl\n"
            "example (z : ℂ) : scmd_mint_sinh z = Complex.sinh z := by simp [scmd_mint_sinh]"
        ),
        observe="messages_no_pos",
    ),
    Probe(
        id="K-the-minted-name-does-not-reach-the-real-name-in-a-goal",
        note="minted-globals",
        asks="With the goal in REAL-name form, does `simp`/`rw` through the minted name make "
             "progress — at any reducibility?",
        source=(
            "private noncomputable def scmd_mint_dir : ℂ → ℂ := Complex.sinh\n"
            "private noncomputable abbrev scmd_mint_dira : ℂ → ℂ := Complex.sinh\n"
            "example (z : ℂ) : Complex.sinh z = (Complex.exp z - Complex.exp (-z)) / 2 := by\n"
            "  simp [Complex.sinh]\n"
            "example (z : ℂ) : Complex.sinh z = (Complex.exp z - Complex.exp (-z)) / 2 := by\n"
            "  simp [scmd_mint_dir]\n"
            "example (z : ℂ) : Complex.sinh z = (Complex.exp z - Complex.exp (-z)) / 2 := by\n"
            "  simp [scmd_mint_dira]\n"
            "example : scmd_mint_dir 0 = 0 := by rw [Complex.sinh_zero]"
        ),
        observe="messages",
    ),
    Probe(
        id="K-a-paraphrase-minted-theorem-carries-the-paraphrase-form",
        note="minted-globals",
        asks="Does `rw` through a minted paraphrase use the PARAPHRASE's form, where the real "
             "lemma's form does not fire?",
        source=(
            "private theorem scmd_mint_para : ∀ (n : Nat), n + 1 = Nat.succ n :=\n"
            "  fun n => (Nat.succ_eq_add_one n).symm\n"
            "example (n : Nat) (h : 0 < Nat.succ n) : 0 < n + 1 := by\n"
            "  rw [scmd_mint_para]\n"
            "  exact h\n"
            "example (n : Nat) (h : 0 < Nat.succ n) : 0 < n + 1 := by\n"
            "  rw [Nat.succ_eq_add_one]\n"
            "  exact h"
        ),
        observe="messages",
    ),
    Probe(
        id="K-minted-universes-must-be-declared-under-autoimplicit-false",
        note="minted-globals",
        asks="Under `autoImplicit false`, must a minted declaration bind its universes, and do "
             "both binding syntaxes work?",
        source=(
            "set_option autoImplicit false\n"
            "private theorem scmd_mint_bare : ∀ {α : Sort sx} {a b : α}, a = b → b = a := @Eq.symm\n"
            "private theorem scmd_mint_ann.{sx} : ∀ {α : Sort sx} {a b : α}, a = b → b = a :=\n"
            "  @Eq.symm\n"
            "universe sy\n"
            "private theorem scmd_mint_cmd : ∀ {α : Sort sy} {a b : α}, a = b → b = a := @Eq.symm"
        ),
        observe="messages",
    ),
    Probe(
        id="K-a-minted-slot-may-always-be-a-def-and-not-always-a-theorem",
        note="minted-globals",
        asks="Which keyword can a minting builder emit without knowing whether the slot is a Prop?",
        source=(
            "theorem scmd_mint_nonprop : Nat → Nat := @id\n"
            "private noncomputable def scmd_mint_propdef : ∀ (n : Nat), n + 1 = Nat.succ n :=\n"
            "  fun n => (Nat.succ_eq_add_one n).symm\n"
            "example (n : Nat) (h : 0 < Nat.succ n) : 0 < n + 1 := by\n"
            "  rw [scmd_mint_propdef]\n"
            "  exact h\n"
            "private noncomputable def scmd_mint_nc : Nat := 1"
        ),
        observe="messages",
    ),
    Probe(
        id="K-a-minted-def-of-class-type-is-not-an-instance",
        note="minted-globals",
        asks="Does a class-typed premise keep its instance-ness when minted as a def, and does "
             "the `instance` keyword restore it?",
        source=(
            "structure ScmdMintT where x : Nat\n"
            "private noncomputable def scmd_mint_i1 : Inhabited ScmdMintT := ⟨⟨0⟩⟩\n"
            "example : ScmdMintT := default\n"
            "private instance scmd_mint_i2 : Inhabited ScmdMintT := ⟨⟨0⟩⟩\n"
            "example : ScmdMintT := default"
        ),
        observe="messages",
    ),
    Probe(
        id="K-a-let-slot-in-the-statement-is-simp-unfoldable",
        note="minted-globals",
        asks="Is a `let`-bound slot in the STATEMENT unfoldable by `simp only [slot]`, as the "
             "def-premise error message implies?",
        source=(
            "example : let s := Complex.sinh; ∀ z : ℂ, s z = Complex.sinh z := by\n"
            "  intro s z\n"
            "  simp only [s]"
        ),
        observe="messages_no_pos",
    ),
    Probe(
        id="K-a-sixty-four-declaration-minted-prelude-is-warning-free",
        note="minted-globals",
        asks="Does a K_MAX = 64 minted prelude plus a target citing one slot elaborate clean — "
             "with not even the unused-slot warnings binders cost?",
        source=(
            "\n".join(f"private theorem scmd_mk{i} : {i} + 0 = {i} := Nat.add_zero {i}"
                      for i in range(64))
            + "\ntheorem scmd_mk_target : (5 : Nat) + 0 = 5 := scmd_mk5"
        ),
        observe="counts",
    ),
)


def probe_by_id(pid: str) -> Probe:
    for p in PROBES:
        if p.id == pid:
            return p
    raise KeyError(f"no probe {pid!r}; registry has {len(PROBES)}")


def registry_digest(probes: Sequence[Probe] = PROBES) -> str:
    """Stable over the registry's CONTENT, id-sorted so declaration order is not part of it."""
    return sha256_obj([p.as_dict() for p in sorted(probes, key=lambda p: p.id)])


# ── the runner ──────────────────────────────────────────────────────────────────────────────────

def run_probes(session: Any, probes: Sequence[Probe] = PROBES, *,
               timeout_s: int = 300, import_timeout_s: int = 900,
               on_progress: Callable[[str, str], None] | None = None) -> dict[str, Any]:
    """Elaborate every probe and return `{probe id: observation}`.

    One environment per distinct header, established once and reused. A header that fails to
    elaborate is NOT silently skipped — every probe under it records `{"error": …}`, because a
    missing observation and a failing one are different facts and only one of them is a bug here.
    """
    envs: dict[str, Any] = {}
    out: dict[str, Any] = {}

    for probe in sorted(probes, key=lambda p: (p.header, p.id)):
        if probe.header not in envs:
            if probe.header == "":
                envs[probe.header] = None
            else:
                r = session.send({"cmd": probe.header}, timeout_s=import_timeout_s)
                envs[probe.header] = r.env if (r.ok and r.env is not None) else {"error": r.error or "header failed"}
        env = envs[probe.header]
        if isinstance(env, dict):
            out[probe.id] = dict(env)
            continue

        payload: dict[str, Any] = {"cmd": probe.source}
        if env is not None:
            payload["env"] = env
        if probe.all_tactics:
            payload["allTactics"] = True
        if probe.infotree is not None:
            payload["infotree"] = probe.infotree

        reply = session.send(payload, timeout_s=timeout_s)
        if not reply.ok:
            out[probe.id] = {"error": reply.error, "outcome": reply.outcome.value}
        else:
            out[probe.id] = OBSERVERS[probe.observe](reply)
        if on_progress:
            on_progress(probe.id, out[probe.id].get("outcome", "error"))

    return out


def fixture(observations: dict[str, Any], *, probes: Sequence[Probe] = PROBES) -> dict[str, Any]:
    """The committed record. No timestamp and no host — this file must be byte-stable on a re-run."""
    return {
        "schema": PROBE_SCHEMA,
        "pins": {
            "toolchain": PINNED_LEAN_TOOLCHAIN,
            "mathlib_rev": PINNED_MATHLIB_REV,
            "repl_commit": PINNED_REPL_COMMIT,
        },
        "registry_digest": registry_digest(probes),
        "n_probes": len(probes),
        "observations": {k: observations[k] for k in sorted(observations)},
    }


def dumps(fx: dict[str, Any]) -> str:
    return json.dumps(fx, indent=1, sort_keys=True, ensure_ascii=False) + "\n"
