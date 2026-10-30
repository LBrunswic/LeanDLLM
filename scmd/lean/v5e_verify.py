"""The v5e verifier's Lean half: candidate proofs, checked as database rows in KERNEL mode.

WHAT IS CHECKED (ruling G3; `doc/v5e-view-design-2026-10-04.md` §7). A candidate is a target row
and a decoded proof text. scmd-bench's `scmdb rowcheck` elaborates
`theorem <written> <the row's STORED kernel type><sep><proof>` in the declaration's own scope, just
before the declaration, and compares the type it gets with the kernel's. Requests carry
`"mode": "kernel"` and no `stmt`: the kernel term is the statement of record (Q1), so no view text
is ever re-elaborated, and a candidate cannot restate its own target. The process spawning is
`scmd.lean.v5d_oracle.rowcheck`'s, reused unchanged, so this module and the view's gold oracle run
the same checkout the same way.

ACCEPTED MEANS `exact` OR `alpha`, and nothing else the oracle can say. `alpha_norm`, `alpha_univ`,
`alpha_aux`, `defeq_inst`, `binder_info_mismatch` and `mismatch` are the comparison's weaker
verdicts; under kernel mode the header IS the stored type, so a weaker verdict says the injection
and the declaration disagree, and a candidate is not credited with that.

TWO GUARDS, BECAUSE THE ORACLE HAS NONE (measured, node1, 2026-10-04, scmd-bench 1ca1aef).
`ScmdOracle/RowCheck.lean` fails a row on an elaboration ERROR only. `sorry` is a warning, and
`native_decide` is no message at all, so on `Bool.and_elim_left` (Mathlib.Data.Bool.Basic) the
oracle answered `alpha` to `:= sorry`, `:= by sorry`, `:= by admit`, `:= by native_decide`,
`:= by decide +native` and `:= by exact sorryAx _ false`, exactly as it answered the gold
`:= by decide`. Every one of those would have been scored as a proof. So:
- `text_guard` refuses, before Lean, a proof whose identifier tokens include an escape hatch
  (`FORBIDDEN_TOKENS`) or that spells the `native` decide option (`NATIVE_OPTION`). It is a lexical
  over-approximation and errs toward refusing.
- `audit_command` appends one command after the theorem: it finds the constant the row just
  declared (public, or private as a module-system file declares it) and throws, tagged
  `AUDIT_TAG`, if `Lean.collectAxioms` reaches any axiom outside `STANDARD_AXIOMS` — the database's
  own `[targets].standard_axioms`. The oracle reports a thrown error as `elab_error` with the
  message as `detail`, which is how the refusal comes back. This is the check of record for
  axioms; the text guard is the cheap first line, and for a spelling it cannot see (a positional
  `DecideConfig.mk`, a tactic that evaluates natively under another name) the only one.
Both refusals count as FAILURES in scoring.

A FAILED WORKER IS BISECTED, NEVER SCORED. `rowcheck` gives every request of a module whose worker
died the status `module_failed` (after its own one retry alone under the heavy cap). One candidate
that exhausts memory would otherwise fail its 63 neighbours. A failed module's requests are halved
and re-checked until each failing request is alone; a singleton that still fails is UNVERIFIED. An
unverified candidate is a failure in scoring and is counted against `[S43f]`'s
`unverified_frac_max`. A whole `rowcheck` call that raises is split by module first, then halved.

IDENTICAL TEXTS ARE CHECKED ONCE PER TARGET. Verification is the deterministic half (GAP-M7-008):
two draws with the same text for the same target get one verdict, by construction.

CORPUS v6a (V6 generation WP-D, `doc/v6-gen1-briefs/M7-eval-tree-dv.md` Part 1). Three things a
multi-package release at v4.34.0 adds, each keyed on the target's module FAMILY (`family_of_module`):
- MEMORY. A verification worker's need differs by family: the v6a elab (`_RUNINFO.json` of
  elab-0dc9add9b3ac69f4, 10,624 modules, node1) measured maxrss p99/max in GB of mathlib 1.6/2.0,
  Init and Std 1.1/1.1, NS/Euler 7.1/7.1, and P2M (with Definitions) 61.6/62.1 at the spec's 60 GB
  heavy cap, where twenty modules were OOM-killed. `MemoryPolicy` gives each family its default caps
  (`FAMILY_CAPS`) bounded by the run's own maxima (the CLI's `--cap-gb/--heavy-cap-gb/--slice-cap-gb`),
  and REFUSES UP FRONT, as `module_too_heavy` naming the module, a candidate whose family needs more
  than the heavy cap the run can give it (`FAMILY_NEED_GB`): a P2M module cannot be bisected into
  `unverified` on a box that cannot give it 64 GB (R22 / WP-M V11-03 B: need and cap 64/64, R4's
  figure for the same heavy modules), it is refused before any worker starts.
- THE AXIOM AUDIT. `audit_command` is a `#eval` in `Lean.Elab.Command.CommandElabM`, which exists
  only where the module's import closure contains `Lean`. No Init or Std module imports it, so
  under those families the command is an elaboration error and every candidate, gold included,
  would be rejected (blocker 2). `audit_mode = "oracle"` asks the ORACLE to collect the declared
  constant's axioms itself (scmd-bench `"audit": true`, `ScmdOracle/RowCheck.lean`, a pure
  `CollectAxioms.collect` over the elaborated environment, independent of what the module imports)
  and the verifier reads them off the result (`axioms`). `audit_mode_for` picks `oracle` for Init
  and Std and keeps the `command` audit everywhere else, so no committed mathlib verdict moves.
- DENSE NAMES (blocker 1, behind `--dense-names`). v6a's text stage renumbers locals after the
  build's kernel check (`locals_dense`); kernel mode injects the stored type with the ORIGINAL
  canonical names, so a candidate written in the served (dense) names cites binders the header does
  not bind. `verify(rewrite=…)` applies a batch rewrite to every distinct candidate before the
  guard and the request (`scmd.lean.v5e_dense`: the unit's compaction map inverted); `reject`
  applies none and the candidate is checked as written.

THE CITATION CHECK (S50 #20, `doc/s50-citation-check-2026-10-24.md`). The oracle's `accepted` says
the text proves the stored type; it does not say the proof used only what the model was SHOWN. A
candidate given a `Base` (the example's slots, the arm's core, the release's ambient constants and
the target) is credited only when every constant its proof text DENOTES is in that set. The reading
is the view's own: the oracle's `refs` (`R`/`U` records, UTF-8 byte offsets in `src`) inside the
candidate's proof span (`proof_off` to the end of the text as sent, so the axiom audit's `#eval`
never counts), each classified by `scmd.data.view.source.occurrence_kind` — the classifier that
defines the view's write set W — and only the DENOTING kinds kept. Names are compared by parts after
`user_parts`; an internal-detail name (`T._proof_1`, `match_1`, `S.eq_3`, a numeric component) is
outside BASE unless it is one of the example's slots or core rows (ruling R-LP-3,
`cites_outside_base`). A search tactic (`exact?`, `apply?`, `rw?`, `simp?`, `hint`, `says`, …) is
refused too: by its token before Lean, and by its `T` record after. Either refusal is
`refused_citation`, a FAILURE in scoring; `Checked.cites_outside` names the first few constants.
Source level, never the kernel term: a gold `simp` proof reaches lemmas its text never names, and a
kernel-term rule would refuse most gold proofs (the plan's design note). A candidate without a
`Base` is checked exactly as before, and its verdict line keeps its old shape.

THE VERDICT KEY gains the BASE digest (`base_digest`: the target, its slots, the arm's core — the
release's ambient list is pinned by the release itself). Two arms that present one target
differently can now answer one text differently, so `verify` dedups on (target, digest, text) — the
LEAN request is still made once per (target, text) and fans out to every base — and
`read_verdicts` keys on (target, proof_sha, digest). A two-part key `(target, proof_sha)` still
resolves wherever the files agree, so a scorer that has not learnt the digest reads old campaigns
unchanged, and is REFUSED (`VerifyError`) where two bases disagree, never answered silently.

WRITE-TIME PROVENANCE. `write_verdicts` records the verdict file's sha256 in its meta and in a
`<file>.sha256` sidecar (`sha256sum` format), so a scorer can prove which bytes it read.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
import tomllib
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Final, Iterable, Mapping, Sequence

#: The oracle's verdicts this verifier credits. Everything else is a failure.
ACCEPTED: frozenset[str] = frozenset({"exact", "alpha"})
#: The database's `[targets].standard_axioms`; the audit refuses any other axiom.
STANDARD_AXIOMS: tuple[str, ...] = ("propext", "Classical.choice", "Quot.sound")
#: The audit's error prefix, so its refusal is told apart from any other elaboration error.
AUDIT_TAG = "SCMD_AXIOM_AUDIT"
#: Whole identifier tokens a candidate may not contain. `sorry`/`admit`/`sorryAx` close any goal;
#: `native_decide`, `ofReduceBool`, `ofReduceNat`, `trustCompiler` reach the compiler's axioms;
#: `skipKernelTC` turns the kernel off; `axiom`, `opaque`, `implemented_by`, `extern` declare what a
#: proof of a fixed statement never needs; `#exit` would stop Lean before the axiom audit runs; the
#: `run_*`, `#eval`, `elab`, `macro` and `syntax` families run meta code or change how the text after
#: them (the audit) parses. Not listed, because gold proofs use them legitimately: `unsafe` (16,
#: aesop's `(add unsafe r)`), `set_option` (4, `set_option ... in`), `prefix`/`infix` (8, field names).
#:
#: `native` IS NOT A TOKEN HERE (R22 / WP-M V11-05 option B, 2026-10-25). As a bare identifier piece it
#: refused NavierStokesAndEuler's own field (`x₁₀.native.toDomain`): 26 v6a gold proofs, one of them
#: (const 600680) in the committed ns_euler population, whose gold control was then `refused_text` by
#: construction. What smuggles the compiler is the decide OPTION, and that is `NATIVE_OPTION` below.
#:
#: CALIBRATED on the v6a release's 846,326 `ok` gold proofs (node1, 2026-10-25,
#: `tools/measure/v6_text_guard_calib.py`): ONE is refused — Mathlib.NumberTheory.Bertrand's `run_tac
#: do` — and per family mathlib 1 / init 0 / std 0 / ns_euler 0 / p2m 0 (the v5e-era rule refused 30
#: there: mathlib 1, ns_euler 29 = 26 `native` pieces + 3 `0 + nativeLinear` arithmetic, V11-04). The
#: v5e release's 186,012 gave the same single refusal (2026-10-04). The audit is the check of record.
#:
#: WP-M V11-06 (2026-10-25): `bv_decide`/`bv_decide?`/`bv_check` (they reach `Lean.ofReduceBool`) and
#: `byAsSorry` (`set_option debug.byAsSorry`, reaching `sorryAx`) passed this guard, leaving the audit
#: as their only line; 0 v6a gold proofs use them, so they are tokens now (counted in the calibration).
FORBIDDEN_TOKENS: frozenset[str] = frozenset({
    "sorry", "admit", "sorryAx", "native_decide", "ofReduceBool", "ofReduceNat",
    "trustCompiler", "skipKernelTC", "axiom", "opaque", "implemented_by", "extern",
    "#exit", "#eval", "run_cmd", "run_tac", "run_elab", "run_meta", "elab", "elab_rules",
    "macro", "macro_rules", "syntax", "bv_decide", "bv_decide?", "bv_check", "byAsSorry"})
#: The `native` decide option, every spelling the oracle would take as one (V11-05 B): the config item
#: `+native` (whitespace tolerated, `«native»` too, never `0 + nativeLinear x`: the piece must END there
#: — WP-M V11-04, the old whitespace-stripped substring check refused that arithmetic), and `native :=`
#: as a named config item (`(native := true)`) or a `DecideConfig` field (`{ native := true }`,
#: `{ c with native := true }`) — a WHOLE token only, so a projection `x.native` is never read as one.
#: Anything it cannot see (a positional `DecideConfig.mk …`) reaches `Lean.ofReduceBool`, outside
#: STANDARD_AXIOMS, and is refused by the axiom audit.
NATIVE_OPTION = re.compile(r"\+\s*«?native»?(?![\w'!?.»])|(?<![\w'!?.«])«?native»?\s*:=")

# A Lean identifier, `#`-commands included, split into its dot-separated components. Guillemets
# keep their content whole (`«sorry»` is still `sorry`).
_IDENT = re.compile(r"#?[^\W\d][\w'!?₀-₉ₐ-ₜᵢ-ᵪⱼ]*|«[^»]*»", re.UNICODE)

# The oracle's verdicts.
V_ACCEPTED = "accepted"
V_REJECTED = "rejected"
V_REFUSED_TEXT = "refused_text"
V_REFUSED_AXIOM = "refused_axiom"
V_UNVERIFIED = "unverified"
#: What a candidate the sampler could not decode to text is (counted a failure, never sent to Lean).
V_DECODE_ERROR = "decode_error"
#: A candidate whose module's family needs more memory than this run can give a worker (v6a P2M):
#: refused BEFORE Lean, the module named, never bisected into `unverified`. A failure in scoring
#: that says nothing about the candidate — the same row's gold proof gets the same answer.
V_MODULE_TOO_HEAVY = "module_too_heavy"
#: An oracle-accepted candidate whose proof text DENOTES a constant outside its `Base`, or that ran
#: a search tactic (the citation check, S50 #20). A failure in scoring.
V_REFUSED_CITATION = "refused_citation"
VERDICTS = (V_ACCEPTED, V_REJECTED, V_REFUSED_TEXT, V_REFUSED_AXIOM, V_UNVERIFIED, V_DECODE_ERROR,
            V_MODULE_TOO_HEAVY, V_REFUSED_CITATION)

# ══ the citation check (S50 #20) ═════════════════════════════════════════════════════════════════
#: Tactic syntax kinds that SEARCH for a proof (`T` records' kind), at the v5e/v6 pins: Lean's
#: `Init/Tactics.lean` (`exact?`, `apply?`, `rewrites?` = `rw?`, the `simp?`/`simp_all?`/`dsimp?`
#: traces, their conv forms), Mathlib's `hint` and `says`, Aesop's `aesop?`. A kind whose last
#: component ends with `?` is refused too (`_search_kind`).
SEARCH_TACTIC_KINDS: frozenset[str] = frozenset({
    "Lean.Parser.Tactic.exact?", "Lean.Parser.Tactic.apply?", "Lean.Parser.Tactic.rewrites?",
    "Lean.Parser.Tactic.simpTrace", "Lean.Parser.Tactic.simpAllTrace", "Lean.Parser.Tactic.dsimpTrace",
    "Lean.Parser.Tactic.Conv.simpTrace", "Lean.Parser.Tactic.Conv.dsimpTrace",
    "Lean.Parser.Syntax.exact?", "Mathlib.Tactic.Hint.hintStx", "Mathlib.Tactic.Says.says",
    "Aesop.Frontend.Parser.aesopTactic?"})
#: The same tactics as whole identifier tokens (`_IDENT`), refused before Lean when a candidate has a
#: `Base`; the macro-only forms (`simpa?`, `observe?`, `rw_search`), whose `T` kind is generated, are
#: caught here alone. A whole token, never a dotted piece: `h.hint` is a field, not the tactic.
SEARCH_TACTIC_TOKENS: frozenset[str] = frozenset({
    "exact?", "apply?", "rw?", "simp?", "simp?!", "simp_all?", "simp_all?!", "dsimp?", "dsimp?!",
    "simpa?", "simpa?!", "aesop?", "hint", "says", "rw_search", "observe?", "library_search"})


def _search_kind(kind: str) -> bool:
    return kind in SEARCH_TACTIC_KINDS or kind.rpartition(".")[2].endswith("?")


def search_token(proof: str) -> str | None:
    """The first search-tactic token in `proof` (`SEARCH_TACTIC_TOKENS`), or None. A token that is a
    piece of a dotted name (`h.hint`, `hint.foo`) is not a tactic and is skipped."""
    for m in _IDENT.finditer(proof):
        a, b = m.span()
        if (a > 0 and proof[a - 1] == ".") or proof[b:b + 1] == ".":
            continue
        if m.group(0) in SEARCH_TACTIC_TOKENS:
            return m.group(0)
    return None


def norm_parts(parts: Sequence[Sequence[Any]]) -> tuple:
    """Name components as one hashable shape: `(("s", str), ("n", int), ...)`."""
    return tuple((str(k), int(p) if str(k) == "n" else str(p)) for k, p in parts)


def _num_suffix(s: str, pre: str) -> bool:
    return s.startswith(pre) and len(s) > len(pre) and s[len(pre):].isdigit()


def is_internal_detail(parts: Sequence[Sequence[Any]]) -> bool:
    """Lean's `Name.isInternalDetail` on a name's USER parts: a numeric component, a component that
    starts with `_` (`_proof_1`, `_auxLemma`, `_eq_1`), or a last component `match_N`/`proof_N`/
    `eq_N`. Such a name is outside a BASE unless the example PRESENTED it as a slot or a core row
    (ruling R-LP-3: the view serves equation lemmas `*.eq_N` as premises; `cites_outside_base`)."""
    ps = norm_parts(user_parts(parts))
    if not ps:
        return True
    for k, p in ps:
        if k == "n" or str(p).startswith("_"):
            return True
    last = ps[-1][1]
    return any(_num_suffix(str(last), pre) for pre in ("match_", "proof_", "eq_"))


def _display(parts: Sequence[Sequence[Any]]) -> str:
    from scmd.data.vendor.scmdb_reader import display_parts
    return display_parts(norm_parts(user_parts(parts)))


def base_digest(c: int, slot_consts: Iterable[int], core: Iterable[int | None]) -> str:
    """The BASE a candidate was shown, as one key: the target, its slots and the arm's core, each a
    SET of database const ids (slot ORDER is the load's, not the permission). The release's ambient
    constants are not in it: a verdict file is already pinned to its release (`OraclePins`)."""
    doc = {"c": int(c), "slots": sorted({int(x) for x in slot_consts}),
           "core": sorted({int(x) for x in core if x is not None})}
    return hashlib.sha256(json.dumps(doc, separators=(",", ":")).encode("utf-8")).hexdigest()[:16]


@dataclass(frozen=True)
class Base:
    """What one candidate may cite: `allowed`, user name parts (`norm_parts(user_parts(.))`) of the
    target, its slots, the arm's core and the release's ambient constants; `presented`, the same
    parts of the slots and the core alone (what the example SHOWED the model: ruling R-LP-3 exempts
    an internal-detail name in it, `proof_citations`); `digest` is `base_digest` (the verdict key's
    third part)."""

    digest: str
    allowed: frozenset
    n_slots: int = 0
    n_core: int = 0
    n_ambient: int = 0
    presented: frozenset = frozenset()

    @classmethod
    def build(cls, c: int, slot_consts: Sequence[int], core: Sequence[int | None], *,
              name_parts: Callable[[int], Sequence[Sequence[Any]]],
              ambient: Iterable[int] = ()) -> "Base":
        core_ids = [int(x) for x in core if x is not None]
        amb = [int(x) for x in ambient]
        shown = {*(int(x) for x in slot_consts), *core_ids}
        parts = {i: norm_parts(user_parts(name_parts(i))) for i in {int(c), *shown, *amb}}
        return cls(base_digest(c, slot_consts, core_ids), frozenset(parts.values()),
                   n_slots=len(set(slot_consts)), n_core=len(set(core_ids)), n_ambient=len(set(amb)),
                   presented=frozenset(parts[i] for i in shown))


def _cp_map(src: str) -> dict[int, int]:
    """UTF-8 byte offset -> code point offset, at every character boundary of `src`."""
    m, b = {}, 0
    for i, ch in enumerate(src):
        m[b] = i
        b += len(ch.encode("utf-8"))
    m[b] = len(src)
    return m


@dataclass(frozen=True)
class Citations:
    """What the citation check read off one oracle result: every DENOTED constant (display names,
    in text order, deduplicated), those outside BASE, and the first search tactic met."""

    cites: tuple[str, ...]
    outside: tuple[str, ...]
    search: str | None
    n_refs: int


#: How many outside names a verdict line carries.
CITES_OUTSIDE_MAX = 8


def proof_citations(res: Mapping[str, Any], proof: str, base: Base) -> Citations | None:
    """The DENOTING references of `proof` in one oracle result, against `base`. None when the result
    carries no `src`/`proof_off`/`refs` (an oracle without them): the check cannot be made, and the
    caller answers UNVERIFIED rather than accept. Only references inside the candidate's own proof
    span count — `[proof_off, proof_off + len(proof))` in UTF-8 bytes of `src` — so the statement
    (the injected kernel type), a `universe` line and the appended axiom audit never do."""
    from scmd.data.view.source import DENOTING, case_label_spans, occurrence_kind

    src = res.get("src")
    if not src or res.get("proof_off") is None or res.get("refs") is None:
        return None
    pb = int(res["proof_off"])
    pe = pb + len(proof.encode("utf-8"))
    cm = _cp_map(src)
    if pb not in cm or pe not in cm:
        return None
    po = cm[pb]
    text = src[po:cm[pe]]
    tacs = []
    search = None
    for t in res.get("tactics") or ():
        if len(t) < 5 or not (pb <= int(t[2]) and int(t[3]) <= pe):
            continue
        tacs.append((cm[int(t[2])] - po, cm[int(t[3])] - po, str(t[4])))
        if search is None and _search_kind(str(t[4])):
            search = str(t[4])
    alts = case_label_spans(text, tacs)
    cites: list[str] = []
    outside: list[str] = []
    n = 0
    for r in res.get("refs") or ():
        if not r:
            continue
        if r[0] == "U":
            _, _, s, e, tgt = r[:5]
            prov, binder, head, kind = "syntax", False, "original", "ident"
        elif r[0] == "R":
            _, _, s, e, prov, tgt, binder, head, kind = r[:9]
        else:
            continue
        if prov == "fvar" or isinstance(tgt, str) or not (pb <= int(s) and int(e) <= pe):
            continue
        a, b = cm[int(s)] - po, cm[int(e)] - po
        parts = norm_parts(tgt)
        o = {"const": 0, "prov": prov, "binder": binder, "original": head == "original", "kind": kind}
        k = occurrence_kind(o, _display(parts), text[a:b], before=text[max(0, a - 2):a],
                            after=text[b:b + 4], case_label=any(x <= a and b <= y for x, y in alts))
        if k not in DENOTING:
            continue
        n += 1
        name = _display(parts)
        if name not in cites:
            cites.append(name)
        if cites_outside_base(parts, base) and name not in outside:
            outside.append(name)
    return Citations(tuple(cites), tuple(outside), search, n)


def cites_outside_base(parts: Sequence[Sequence[Any]], base: Base) -> bool:
    """Is a DENOTED constant (its name `parts`) outside `base`? Outside when its user name parts are
    not in `base.allowed`; and, for an internal-detail name (`is_internal_detail`: `T._proof_1`,
    `match_1`, `S.eq_3`), outside unless it is one of the constants the example PRESENTED — a slot
    or a core row (`base.presented`). Maintainer ruling R-LP-3 (2026-10-24): the view serves
    equation lemmas (`*.eq_N`) as premises, and a proof citing a premise it was shown is not citing
    outside its BASE; an internal-detail name reached only through the target or the ambient list
    stays outside."""
    up = norm_parts(user_parts(parts))
    if up not in base.allowed:
        return True
    return is_internal_detail(parts) and up not in base.presented


def citation_verdict(res: Mapping[str, Any], proof: str, base: Base) -> tuple[str, str, Citations | None]:
    """`(verdict, reason, citations)` for a result the oracle ACCEPTED: `accepted`, or
    `refused_citation` (a search tactic, or a constant outside BASE), or `unverified` when the
    result carries no references to read."""
    ci = proof_citations(res, proof, base)
    if ci is None:
        return V_UNVERIFIED, "the oracle answered no src/proof_off/refs (citation check)", None
    if ci.search is not None:
        return V_REFUSED_CITATION, f"search tactic {ci.search}", ci
    if ci.outside:
        return (V_REFUSED_CITATION,
                f"cites {len(ci.outside)} constant(s) outside BASE: {list(ci.outside[:CITES_OUTSIDE_MAX])}"[:300],
                ci)
    return V_ACCEPTED, str(res.get("status")), ci

# ══ module families (corpus v6a) ═════════════════════════════════════════════════════════════════
#: Module-name prefix -> family. The five v6 slices (`schemas.V6_SLICES`); FLT's three roots are one
#: family because Definitions and P2M.Sol share the memory profile (both reach 62 GB) and Theorems
#: are the per-solution shims. A module outside every prefix is `other`.
FAMILY_PREFIXES: tuple[tuple[str, str], ...] = (
    ("Mathlib.", "mathlib"), ("Init.", "init"), ("Std.", "std"),
    ("NavierStokes", "ns_euler"), ("Euler", "ns_euler"),
    ("P2M.", "p2m"), ("Definitions.", "p2m"), ("Theorems.", "p2m"),
)
FAMILIES: tuple[str, ...] = ("mathlib", "init", "std", "ns_euler", "p2m", "other")


def family_of_module(module: str) -> str:
    for prefix, fam in FAMILY_PREFIXES:
        if module == prefix.rstrip(".") or module.startswith(prefix):
            return fam
    return "other"


#: Default (cap, heavy, slice) GB per family, before the run's maxima bound them. mathlib's are the
#: [S43f] verifier's (`bound_rowcheck`'s 8/16/24); Init/Std are a quarter-GB environment; NS/Euler
#: measured 7.1 GB max; P2M's light cap is the v6a spec's own elab light cap (`corpora/v6a.toml
#: [run]` elab_light_cap_gb 24) and its heavy and slice caps are 64 GB (R22 / WP-M V11-03 option B,
#: 2026-10-25): the spec's elab heavy cap of 60 GB is the cap twenty P2M/Definitions modules were
#: OOM-killed at, and R4 ruled 64 GB for the same heavy modules in the tree dump.
FAMILY_CAPS: Mapping[str, tuple[int, int, int]] = {
    "mathlib": (8, 16, 24), "init": (4, 8, 16), "std": (4, 8, 16), "ns_euler": (8, 16, 24),
    "p2m": (24, 64, 64), "other": (8, 16, 24),
}
#: The HEAVY cap a family's modules are known to need, in GB: the v6a elab's measured per-module
#: maxrss ceiling rounded up (node1, elab-0dc9add9b3ac69f4 `_RUNINFO.json`: mathlib max 2.0,
#: Init/Std 1.1 -> 1.2, NS/Euler 7.1 -> 7.2), and P2M/Definitions' 62.1 GB ceiling taken to R4's
#: 64 GB (R22 / V11-03 B; until 2026-10-25 it read 60.0, the CAP the twenty modules died at, not
#: their need, so `--heavy-cap-gb 60` admitted them). A family whose need exceeds the heavy cap a
#: run can give it is refused up front.
FAMILY_NEED_GB: Mapping[str, float] = {
    "mathlib": 2.0, "init": 1.2, "std": 1.2, "ns_euler": 7.2, "p2m": 64.0, "other": 0.0,
}


@dataclass(frozen=True)
class MemoryPolicy:
    """The run's memory maxima (what the CLI passed; the box's budget) over the per-family table.
    `caps_for(family)` is the family's defaults bounded by the maxima — never more than either —
    and `too_heavy(module)` is the up-front refusal: the family needs more than the heavy cap this
    run can give it."""

    cap_gb: int = 8
    heavy_cap_gb: int = 16
    slice_cap_gb: int = 24
    family_caps: Mapping[str, tuple[int, int, int]] = field(default_factory=lambda: dict(FAMILY_CAPS))
    family_need_gb: Mapping[str, float] = field(default_factory=lambda: dict(FAMILY_NEED_GB))

    def __post_init__(self) -> None:
        # WP-M V11-02: a heavy worker cannot be given more than the slice all workers share; without
        # this, `--heavy-cap-gb 64` alone lifted the P2M refusal and ran 64 GB workers in a 24 GB slice
        if self.heavy_cap_gb > self.slice_cap_gb:
            raise VerifyError(f"--heavy-cap-gb {self.heavy_cap_gb} is above --slice-cap-gb "
                              f"{self.slice_cap_gb}: a heavy worker would be killed by its own slice; "
                              "raise the slice cap with it (P2M: --heavy-cap-gb 64 --slice-cap-gb 64)")

    def caps_for(self, family: str) -> tuple[int, int, int]:
        c, h, s = self.family_caps.get(family, self.family_caps["other"])
        return min(c, self.cap_gb), min(h, self.heavy_cap_gb), min(s, self.slice_cap_gb)

    def too_heavy(self, module: str) -> str | None:
        fam = family_of_module(module)
        need = float(self.family_need_gb.get(fam, 0.0))
        heavy = self.caps_for(fam)[1]
        if need > heavy:
            return (f"module {module} ({fam}) needs a {need:g} GB heavy cap; this run gives "
                    f"{fam} {heavy} GB (--heavy-cap-gb {self.heavy_cap_gb})")
        return None

    def as_dict(self) -> dict[str, Any]:
        return {"cap_gb": self.cap_gb, "heavy_cap_gb": self.heavy_cap_gb, "slice_cap_gb": self.slice_cap_gb,
                "family_caps": {f: list(self.caps_for(f)) for f in FAMILIES},
                "family_need_gb": dict(self.family_need_gb),
                "refused_families": [f for f in FAMILIES
                                     if float(self.family_need_gb.get(f, 0.0)) > self.caps_for(f)[1]]}


#: How the axiom audit runs: `command` appends `audit_command` (needs `Lean` in the module's import
#: closure); `oracle` asks scmd-bench's oracle for the declared constant's axioms (`"audit": true`,
#: result key `axioms`) and reads them here; `auto` picks per family (`audit_mode_for`).
AUDIT_MODES: tuple[str, ...] = ("auto", "command", "oracle")
ORACLE_AUDIT_FAMILIES: frozenset[str] = frozenset({"init", "std"})


def audit_mode_for(family: str, audit_mode: str = "auto") -> str:
    if audit_mode not in AUDIT_MODES:
        raise VerifyError(f"audit_mode {audit_mode!r} must be one of {AUDIT_MODES}")
    if audit_mode != "auto":
        return audit_mode
    return "oracle" if family in ORACLE_AUDIT_FAMILIES else "command"

#: Oracle statuses that say nothing about the CANDIDATE: the target itself could not be located or
#: checked. Unverified, never rejected — a gold proof of the same row would get the same answer.
TARGET_STATUSES = frozenset({"chain_misaligned", "no_command", "not_a_theorem", "no_declId",
                             "no_command_state", "not_in_env", "no_context", "canon_error",
                             "aux_proof_not_standalone", "exception", "module_failed"})
#: X-094 WP-X4 (scmd-bench x094/hammer-v6b / x094/hammer-v5e): the oracle's per-request wall-clock
#: limit (`scmdb rowcheck --request-limit-s`, or a profile's `request_limit_s`) answers a request it CUT
#: `time_limit`, after re-running it once alone. UNJUDGED: unverified, never accepted, and never scored
#: as a rejection (a limit is not a verdict; X-094 pre-registration, the U-3 / hammer rows). Its verdict
#: row keeps the status, so a scoring rule can count it apart from the other unverified rows. Inert
#: everywhere else: the status cannot occur without the limit, which no earlier campaign set.
UNJUDGED_STATUSES = frozenset({"time_limit"})

FORMAT = "scmd-v5e-verdicts/1"
SEP = "\n"


class VerifyError(RuntimeError):
    pass


@dataclass(frozen=True)
class Target:
    """One target row as the verifier names it: the population key (its display name), its
    database constant, the module that declares it and the constant's name components (the
    database's, `((kind, part), ...)`, private mangling included)."""

    key: str
    const_id: int
    module: str
    parts: tuple

    def const_json(self) -> list[list[Any]]:
        return [[k, p] for k, p in self.parts]


def proof_sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:32]


# ══ the guards ═══════════════════════════════════════════════════════════════════════════════════
def text_guard(proof: str) -> str | None:
    """The first forbidden token in `proof`, else the `native` option spelling (`+native` or
    `native :=`), else `/-` for an unterminated block comment, or None. Tokens are Lean identifiers split at dots, so `Lean.ofReduceBool` and
    `«sorry»` are caught and `sorry_free_lemma` is not."""
    for m in _IDENT.finditer(proof):
        tok = m.group(0)
        if tok.startswith("«"):
            pieces = [tok[1:-1]]
        else:
            pieces = tok.split(".")
        for p in pieces:
            if p in FORBIDDEN_TOKENS:
                return p
    # `decide +native`, `(native := true)`, `{ native := true }`: the option, never the field `x.native`
    # (V11-05 B) nor `0 + nativeLinear x` (V11-04); `NATIVE_OPTION`
    m = NATIVE_OPTION.search(proof)
    if m is not None:
        return "+native" if m.group(0).startswith("+") else "native :="
    # V11-06: an unterminated block comment could swallow what is appended after the proof (the
    # `#eval` axiom audit); counted, so nesting balances (0 of 846,326 v6a gold proofs are unbalanced)
    if proof.count("/-") > proof.count("-/"):
        return "/-"
    return None


def user_parts(parts: Sequence[Sequence[Any]]) -> tuple:
    """A private name's user-facing components: `_private.<module>.0.<rest>` -> `<rest>`."""
    ps = tuple((str(k), p) for k, p in parts)
    if ps and ps[0] == ("s", "_private"):
        for i, (k, _p) in enumerate(ps):
            if k == "n":
                return ps[i + 1:]
    return ps


def name_literal(parts: Sequence[Sequence[Any]]) -> str:
    """A Lean term building the `Name` with these components, independent of any `open`."""
    s = "Lean.Name.anonymous"
    for k, p in parts:
        s = f"({s}).str {json.dumps(str(p), ensure_ascii=False)}" if k == "s" else f"({s}).num {int(p)}"
    return s


def audit_command(parts: Sequence[Sequence[Any]]) -> str:
    """The command appended after a candidate: refuse, with `AUDIT_TAG`, any axiom outside
    `STANDARD_AXIOMS` the declared constant reaches. Under the module system (Mathlib at v4.33.1)
    the oracle's row is declared PRIVATE (`_private.<module>.0.<name>`, measured), so the constant
    is looked up both ways; not finding it is itself a refusal, never a silent pass.

    The pattern is `.some n`, resolved by the discriminant's type, never a bare `some`: the command
    runs in the declaration's own scope, and a module that opens `Finsupp`, `WithTop`, `Part` or
    `OnePoint` makes `some` ambiguous ("ambiguous pattern ... [@Finsupp.some, @Option.some]"). With the
    bare `some`, 35 of the view's 1,816 pinned gold proofs were rejected for the audit's own text
    (node1, 2026-10-05, the [S43e] oracle)."""
    u = name_literal(user_parts(parts))
    std = ", ".join(f"``{a}" for a in STANDARD_AXIOMS)
    return ("\n\n#eval show Lean.Elab.Command.CommandElabM Unit from do\n"
            "  let env ← Lean.getEnv\n"
            f"  let u : Lean.Name := {u}\n"
            "  let .some n := [u, Lean.mkPrivateName env u].find? env.contains\n"
            f"    | throwError m!\"{AUDIT_TAG} no constant {{u}} was declared\"\n"
            "  let axs ← Lean.Elab.Command.liftCoreM (Lean.collectAxioms n)\n"
            f"  let bad := axs.filter (fun a => !([{std}].contains a))\n"
            f"  unless bad.isEmpty do throwError m!\"{AUDIT_TAG} nonstandard axioms {{bad}}\"\n")


def build_request(rid: int, target: Target, proof: str, *, sep: str = SEP,
                  audit: bool = True, audit_mode: str = "command") -> dict[str, Any]:
    """One kernel-mode `scmdb rowcheck` request. No `stmt`: the oracle injects the stored type.
    `audit_mode` is `command` (the `#eval` appended to the proof) or `oracle` (`"audit": true`: the
    oracle collects the axioms and answers `axioms`); `audit=False` sends neither."""
    if audit_mode not in ("command", "oracle"):
        raise VerifyError(f"build_request: audit_mode {audit_mode!r} must be command or oracle")
    req = {"id": rid, "module": target.module, "const": target.const_json(), "mode": "kernel",
           "sep": sep, "proof": proof}
    if audit and audit_mode == "command":
        req["proof"] = proof + audit_command(target.parts)
    elif audit:
        req["audit"] = True
    return req


#: What a SINGLETON whose module worker timed out scores (`--timeout-verdict`). At the signed kernel
#: pins (scmd-bench-probe 9491050) there is no per-request limit, so a candidate that hangs Lean
#: (`repeat refine ?_`) kills its module's worker at `3w+600` s; scmd-bench answers every request of
#: that module `module_failed` with the detail `timeout`, `check_bisect` narrows it to the one
#: candidate, and that singleton timed out ALONE. `unverified` is the [S43f] reading and stays the
#: default, so no campaign already scored or running changes. `rejected` is the maintainer's ruling
#: of 2026-10-13 for code-tree training (tree_train_prereg.json amendment A2): a hang within the
#: wall-clock limit is not a proof. A `module_failed` with any other detail (OOM `signal_9`, a crash,
#: `rowcheck raised`) is a harness failure and stays unverified under either setting.
TIMEOUT_VERDICTS: tuple[str, ...] = ("unverified", "rejected")
MODULE_TIMEOUT_DETAIL = "timeout"


def classify(res: Mapping[str, Any], *, timeout_verdict: str = "unverified",
             audit_mode: str = "command") -> tuple[str, str]:
    """`(verdict, reason)` for one oracle result. `timeout_verdict` decides a singleton module timeout
    (see `TIMEOUT_VERDICTS`); scmd-bench's per-request `timeout` status (K10) is rejected either way.
    Under `audit_mode = "oracle"` an ACCEPTED status is credited only with the oracle's `axioms` in
    hand and all of them standard: a result without the key (an oracle without the feature) is
    UNVERIFIED, never accepted, and a nonstandard axiom is `refused_axiom` exactly as the command
    audit's refusal is. X-094's `time_limit` (`UNJUDGED_STATUSES`) is UNVERIFIED under either
    `timeout_verdict`: the per-request limit of the hammer oracle is not K10's `timeout`."""
    if timeout_verdict not in TIMEOUT_VERDICTS:
        raise VerifyError(f"timeout_verdict {timeout_verdict!r} must be one of {TIMEOUT_VERDICTS}")
    st = str(res.get("status", ""))
    detail = str(res.get("detail") or "")
    if st in ACCEPTED:
        if audit_mode == "oracle":
            axs = res.get("axioms")
            if axs is None:
                return V_UNVERIFIED, f"{st}: the oracle answered no `axioms` (audit_mode oracle)"
            bad = sorted(str(a) for a in axs if str(a) not in STANDARD_AXIOMS)
            if bad:
                return V_REFUSED_AXIOM, f"{AUDIT_TAG} nonstandard axioms {bad}"[:200]
        return V_ACCEPTED, st
    if st == "elab_error" and detail.startswith(AUDIT_TAG):
        return V_REFUSED_AXIOM, detail[:200]
    if (st == "module_failed" and detail == MODULE_TIMEOUT_DETAIL
            and timeout_verdict == "rejected"):
        return V_REJECTED, "timeout: the candidate's module worker timed out with it alone"
    if st in UNJUDGED_STATUSES:
        return V_UNVERIFIED, f"{st}: {detail[:200]}"
    if st in TARGET_STATUSES:
        return V_UNVERIFIED, f"{st}: {detail[:200]}"
    return V_REJECTED, f"{st}: {detail[:200]}"


# ══ the bisect ═══════════════════════════════════════════════════════════════════════════════════
CheckFn = Callable[[list[dict]], tuple[list[dict], dict]]


#: What a rowcheck call's summary is recorded with (`CheckLog.summaries`, the verdict meta's `summaries`).
SUMMARY_KEYS: tuple[str, ...] = ("n_requests", "n_modules", "status", "modules_failed", "modules_retried",
                                 "wall_s", "scmd_bench_commit", "spec", "caps_gb")
#: X-094 WP-X4: the keys the hammer oracle's summary adds (scmd-bench `scmdb/rowcheck.py`, `scmdb/extra.py`):
#: the extra imports and every artifact's sha256, the profile, the per-request limit, the load, the
#: unjudged counts and the message capture. Kept WHEN PRESENT, so a hammer verdict file carries its own
#: U-2/U-3 provenance; absent (every oracle without a profile), the record is the one before.
SUMMARY_KEYS_OPTIONAL: tuple[str, ...] = ("extra_imports", "profile", "request_limit", "load", "unjudged",
                                          "capture_messages")


def summary_record(summary: Mapping[str, Any]) -> dict[str, Any]:
    """One call's summary as `CheckLog` records it: `SUMMARY_KEYS` always, `SUMMARY_KEYS_OPTIONAL` present."""
    rec = {k: summary.get(k) for k in SUMMARY_KEYS}
    rec.update({k: summary[k] for k in SUMMARY_KEYS_OPTIONAL if k in summary})
    return rec


#: X-094 WP-X4: the oracle row fields kept in the verdict file's `.messages.jsonl` sidecar, when a row
#: carries them (scmd-bench's `capture_messages`; the cut record of a `time_limit`): every message the
#: check logged, verbatim (a hammer's "Try this" script among them), apart from the verdict. A sidecar row
#: also keeps the oracle's `request_ms` when it has one (scmd-bench v6 lineage), never on its own: an oracle
#: that times every request does not make a sidecar appear.
ORACLE_EXTRA_FIELDS: tuple[str, ...] = ("messages", "cut", "rerun_alone", "time_limit_first", "time_limit_s")


@dataclass
class CheckLog:
    calls: int = 0
    bisect_calls: int = 0
    raised: int = 0
    summaries: list[dict] = field(default_factory=list)


def _halves(xs: list) -> tuple[list, list]:
    m = len(xs) // 2
    return xs[:m], xs[m:]


def _parts(xs: list, k: int) -> list[list]:
    """`xs` in `min(k, len(xs))` contiguous parts of near-equal size (`k == 2` is `_halves`)."""
    k = max(2, min(int(k), len(xs)))
    q, r = divmod(len(xs), k)
    out, i = [], 0
    for j in range(k):
        n = q + (1 if j >= k - r else 0)
        out.append(xs[i:i + n])
        i += n
    return [x for x in out if x]


def check_bisect(requests: list[dict], check: CheckFn, *, log: CheckLog | None = None,
                 _depth: int = 0) -> list[dict]:
    """Every request's oracle result, in order, with each `module_failed` bisected away.

    A call that raises is split by module (several modules) or halved (one module); a failing
    singleton is answered `module_failed` with the reason, which `classify` makes UNVERIFIED."""
    log = log if log is not None else CheckLog()
    if not requests:
        return []
    log.calls += 1
    if _depth:
        log.bisect_calls += 1
    try:
        res, summary = check(list(requests))
        log.summaries.append(summary_record(summary))
    except Exception as e:  # noqa: BLE001 — a dead call is bisected, never scored
        log.raised += 1
        if len(requests) == 1:
            return [{"id": requests[0]["id"], "module": requests[0]["module"],
                     "status": "module_failed", "detail": f"rowcheck raised: {str(e)[:300]}"}]
        mods = sorted({r["module"] for r in requests})
        if len(mods) > 1:
            parts = [[r for r in requests if r["module"] == m] for m in mods]
        else:
            parts = list(_halves(list(requests)))
        out_by_id: dict[Any, dict] = {}
        for part in parts:
            for r in check_bisect(part, check, log=log, _depth=_depth + 1):
                out_by_id[r["id"]] = r
        return [out_by_id[r["id"]] for r in requests]
    if len(res) != len(requests):
        raise VerifyError(f"rowcheck answered {len(res)} of {len(requests)} requests")
    by_id = {r["id"]: o for r, o in zip(requests, res)}
    failed = defaultdict(list)
    for r, o in zip(requests, res):
        if o.get("id") != r["id"]:
            raise VerifyError(f"rowcheck answered id {o.get('id')!r} for request {r['id']!r}")
        if o.get("status") == "module_failed":
            failed[r["module"]].append(r)
    for _m, reqs in failed.items():
        if len(reqs) == 1 and len(requests) == 1:
            continue                        # a singleton that failed alone: final
        if len(reqs) == 1:
            again = check_bisect(reqs, check, log=log, _depth=_depth + 1)
        else:
            a, b = _halves(reqs)
            again = check_bisect(a, check, log=log, _depth=_depth + 1) + \
                check_bisect(b, check, log=log, _depth=_depth + 1)
        for o in again:
            by_id[o["id"]] = o
    return [by_id[r["id"]] for r in requests]


#: How a call's failed modules are narrowed (WP-S4, 2026-10-27).
#:   * `sequential` (the default, unchanged): `check_bisect`. Each failed module is narrowed in calls of its
#:     own, one module after another.
#:   * `shared`: `check_bisect_shared`. The halves of DIFFERENT failed modules are narrowed in the same
#:     calls, level by level (one group per module per call, one family, at most `max_requests`), so their
#:     worker timeouts overlap across the call's workers.
#: Both keep the same bound. There is ONE `rowcheck` process per call, so its admission and its `--jobs`
#: worker bound are those of a normal call.
#: Both keep the same finality. A candidate is `module_failed` for good only after failing ALONE (a call
#: holding only it). So a failure that sharing a call could have caused is re-checked alone, exactly as
#: `check_bisect` re-checks a singleton that failed beside other requests.
#: A call that raises is split exactly as `check_bisect` splits one.
#: Why: the K7 tree/seed1 verify spent 63,022 of 77,255 s in `check_bisect`, narrowing six modules'
#: kernel-hanging candidates one module after another (each hang costs its worker 3w+600 s per level).
#: What shared buys:
#:   * Its cost does NOT fall to the slowest module's. A module's two halves cannot share a call, so each
#:     level takes two calls, and either may carry a hang. Each hang also pays one more re-check alone.
#:   * Simulated (`test_lean_v5e_verify_bisect.py`). The fake charges a hanging module's full worker budget
#:     (1,200 s) for every failing check, a few seconds for a passing one; one hang per module in a
#:     64-candidate chunk:
#:
#:       hanging modules   sequential   shared, arity 2   shared, arity 16
#:       1                 8,419 s      8,419 s           3,655 s
#:       2                 15,637 s     14,409 s          8,449 s
#:       4                 30,075 s     19,203 s          15,636 s
#:       6                 44,512 s     22,800 s          20,430 s
#:
#:   * So side by side helps as more modules hang, and a wide split helps even one module.
#: `arity` (WP-S4 option (ii)) splits a failed group in k parts instead of two.
#:   * Why: scmd-bench gives a module's worker `3 * w + 600` s, where `w` is the MODULE's elaboration weight,
#:     not the number of candidates (`scmdb/rowcheck.py:121-122` at the pinned 9491050). So EVERY failing
#:     check of a hanging module costs that full budget whatever its size: tree/seed1's SkewPolynomial.Basic
#:     paid ~1,257 s for each of its failing checks of 45, 23, 12, 6, 3, 2 and 1 candidates. Its passing
#:     checks took 3-45 s.
#:   * Fewer, cheaper-to-pass levels therefore win. log_k(n) failing levels replace log_2(n); each level adds
#:     k-1 cheap passing checks.
#:   * Finality and the worker bound are unchanged.
BISECTS: Final[tuple[str, ...]] = ("sequential", "shared")


def _pack_groups(groups: list[list[dict]], max_requests: int) -> list[list[list[dict]]]:
    """Calls made of whole single-module groups: at most one group of a module, one family, and at most
    `max_requests` requests per call (first fit, in the given order; a group larger than `max_requests`
    gets a call of its own)."""
    calls: list[list[Any]] = []        # [family, modules, n, groups]
    for g in groups:
        fam, mod = family_of_module(g[0]["module"]), g[0]["module"]
        for c in calls:
            if c[0] == fam and mod not in c[1] and c[2] + len(g) <= max_requests:
                c[1].add(mod)
                c[2] += len(g)
                c[3].append(g)
                break
        else:
            calls.append([fam, {mod}, len(g), [g]])
    return [c[3] for c in calls]


def check_bisect_shared(requests: list[dict], check: CheckFn, *, log: CheckLog | None = None,
                        max_requests: int = 20000, arity: int = 2) -> list[dict]:
    """`check_bisect`'s answers, with the failed modules narrowed SIDE BY SIDE (`BISECTS`). Round by
    round, a round's calls run and their module failures become the next round's work:
    - a failed group of more than one request is split in `arity` parts (2: halved), and the parts of
      every failed module are packed into shared calls (`_pack_groups`);
    - a failed single request is re-checked ALONE, in a call holding only it, as `check_bisect` re-checks
      a singleton that failed beside other requests;
    - a singleton that failed alone is final;
    - a call that RAISES is split as `check_bisect` splits one: a single request is final
      (`module_failed`, "rowcheck raised: …"); otherwise it splits by module (or halves one module), and
      each part is narrowed by `check_bisect`.
    Answers come back in `requests` order."""
    log = log if log is not None else CheckLog()
    if not requests:
        return []
    by_id: dict[Any, dict] = {}
    #: one round's calls, each a list of groups (one group per module), and whether it is the top call
    rnd: list[tuple[list[list[dict]], bool]] = [([list(requests)], True)]
    while rnd:
        nxt_groups: list[list[dict]] = []
        solos: list[dict] = []
        for groups, top in rnd:
            call = [r for g in groups for r in g]
            log.calls += 1
            if not top:
                log.bisect_calls += 1
            try:
                res, summary = check(list(call))
            except Exception as e:  # noqa: BLE001 — a dead call is narrowed, never scored
                log.raised += 1
                if len(call) == 1:
                    by_id[call[0]["id"]] = {"id": call[0]["id"], "module": call[0]["module"],
                                            "status": "module_failed",
                                            "detail": f"rowcheck raised: {str(e)[:300]}"}
                    continue
                mods = sorted({r["module"] for r in call})
                parts = ([[r for r in call if r["module"] == m] for m in mods] if len(mods) > 1
                         else list(_halves(list(call))))
                for part in parts:
                    for o in check_bisect(part, check, log=log, _depth=1):
                        by_id[o["id"]] = o
                continue
            log.summaries.append(summary_record(summary))
            if len(res) != len(call):
                raise VerifyError(f"rowcheck answered {len(res)} of {len(call)} requests")
            failed: dict[str, list[dict]] = defaultdict(list)
            for r, o in zip(call, res):
                if o.get("id") != r["id"]:
                    raise VerifyError(f"rowcheck answered id {o.get('id')!r} for request {r['id']!r}")
                by_id[r["id"]] = o
                if o.get("status") == "module_failed":
                    failed[r["module"]].append(r)
            for _m, reqs in failed.items():
                if len(reqs) == 1 and len(call) == 1:
                    continue                    # a singleton that failed alone: final
                if len(reqs) == 1:
                    solos.append(reqs[0])
                else:
                    nxt_groups += (list(_halves(reqs)) if arity == 2 else _parts(reqs, arity))
        rnd = [([[r]], False) for r in solos] + [(gs, False) for gs in _pack_groups(nxt_groups, max_requests)]
    return [by_id[r["id"]] for r in requests]


# ══ the pass ═════════════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class Checked:
    """One distinct (target, text): its verdict and why."""

    target: str
    const_id: int
    module: str
    proof_sha: str
    verdict: str
    reason: str
    status: str | None = None
    #: what a `rewrite` (dense-name inversion) did to the text before the check: `None` when none ran
    rewrite: Mapping[str, Any] | None = None
    #: the citation check (S50 #20): the candidate's `Base.digest` (None: no check, the old shape),
    #: the constants its proof text denotes (None: Lean was not reached, or the oracle refused it),
    #: and the first `CITES_OUTSIDE_MAX` of them outside BASE
    base: str | None = None
    cites: tuple[str, ...] | None = None
    cites_outside: tuple[str, ...] | None = None
    #: X-094 WP-X4: the oracle row's `ORACLE_EXTRA_FIELDS` (None: none), written to the `.messages.jsonl`
    #: sidecar and NEVER into the verdict row, whose bytes stay what they were
    oracle_extra: Mapping[str, Any] | None = field(default=None, compare=False)

    def as_dict(self) -> dict[str, Any]:
        d = {"target": self.target, "const": self.const_id, "module": self.module,
             "proof_sha": self.proof_sha, "verdict": self.verdict, "reason": self.reason,
             "status": self.status}
        if self.rewrite is not None:
            d["rewrite"] = dict(self.rewrite)
        if self.base is not None:
            d["base"] = self.base
            d["cites"] = None if self.cites is None else list(self.cites)
            d["cites_outside"] = None if self.cites_outside is None else list(self.cites_outside)
        return d

    def key(self) -> tuple[str, str, str | None]:
        """The verdict key: (target, proof_sha, BASE digest or None)."""
        return (self.target, self.proof_sha, self.base)


#: A batch rewrite of candidates before the check: `[(target, text)] -> [(text', info)]`, in order.
RewriteFn = Callable[[list[tuple["Target", str]]], list[tuple[str, dict]]]


@dataclass
class VerifyResult:
    checked: list[Checked]
    n_candidates: int
    #: distinct (target, text) pairs — what Lean was asked about, as before S50 (one request each,
    #: unless refused before Lean); NOT the verdict rows, which are one per (target, text, BASE)
    #: (`n_verdict_rows`)
    n_unique: int
    log: CheckLog
    wall_s: float
    #: CPU seconds: the oracle workers' (their slice's cgroup), and every descendant process's (`getrusage`: the `rowcheck` driver, its build check and the workers)
    cpu: dict = field(default_factory=dict)

    def counts(self) -> dict[str, int]:
        return dict(sorted(Counter(c.verdict for c in self.checked).items()))

    @property
    def n_verdict_rows(self) -> int:
        """Verdict lines: one per (target, text, BASE digest) — `n_unique` fanned out to the BASEs
        each text was drawn under (equal to `n_unique` without the citation check)."""
        return len(self.checked)

    def index(self, *, with_base: bool = False) -> dict[tuple, Checked]:
        """`(target, proof_sha) -> Checked`, or `(target, proof_sha, base)` with `with_base`. The
        two-part index is REFUSED when one (target, text) was checked under two bases that answered
        differently (it would have to pick one)."""
        if with_base:
            return {c.key(): c for c in self.checked}
        out: dict[tuple, Checked] = {}
        for c in self.checked:
            k = (c.target, c.proof_sha)
            if k in out and out[k].verdict != c.verdict:
                raise VerifyError(f"{k}: checked under two BASEs with different verdicts; "
                                  "use index(with_base=True)")
            out.setdefault(k, c)
        return out


#: How `verify` packs module chunks into `rowcheck` calls (WP-S3, 2026-10-26). In EVERY mode a chunk is
#: at most `max_per_module` requests of one module (so its worker's 3w+600 s budget is unchanged), a call
#: holds ONE family (`bound_rowcheck` gives it that family's caps), at most one chunk of a module, and at
#: most `max_requests` requests; and the verdicts are emitted in the `module` plan's order, so a verdict
#: file's bytes do not depend on the mode. Only WHICH chunks share a call differs:
#:   * `module` (the default, unchanged): chunks in (family, module) order, a new call whenever the next
#:     chunk's module is already in the current call. A module with k chunks fills k consecutive calls,
#:     and a call ends with its slowest module, so the other job slots can idle behind one chunk. Measured
#:     (WP-S3 E1): [S43f]'s lean_core seed-1 e100 job, which needed no bisect, verifies in 71 calls /
#:     3,494 s under `module` and 5 calls / 1,857 s under `heavy`, verdict files byte-identical.
#:     ERRATUM (2026-10-27): WP-S3 first attributed the K7 tree/seed1 verify's long calls (102,216
#:     distinct, 107 calls, 77,255 s) to slow modules. They were not: 63,022 s of that job was
#:     `check_bisect` narrowing six modules' kernel-HANGING candidates (a hang costs its worker's 3w+600 s
#:     at every bisect level), which no packing changes; its 107 top-level calls took 13,851 s in all.
#:   * `heavy`: first-fit decreasing by chunk size — each chunk, largest first (ties in `module` order),
#:     joins the first call of its family that holds no chunk of its module and has room. Big chunks of
#:     DIFFERENT modules share calls, so their slow stretches overlap across the job's worker slots, and
#:     the number of calls falls to about the largest module's chunk count.
#: Calls stay strictly sequential in both modes: more calls in flight would multiply workers past what
#: the shared worker slice admits by its current usage (not by reservation), and CPU contention can push a
#: candidate near its worker budget into a timeout — a verdict change, so it is not offered here.
PACKINGS: Final[tuple[str, ...]] = ("module", "heavy")


def plan_calls(reqs: Sequence[dict], *, max_requests: int = 20000, max_per_module: int = 256,
               packing: str = "module") -> tuple[list[list[dict]], list[list[dict]]]:
    """`(groups, calls)`: the module chunks in (family, module) order — the order `verify` EMITS its
    verdicts in, whatever the mode — and the `rowcheck` calls `packing` builds from them (`PACKINGS`)."""
    if packing not in PACKINGS:
        raise VerifyError(f"packing {packing!r} must be one of {PACKINGS}")
    by_mod: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in reqs:
        by_mod[(family_of_module(r["module"]), r["module"])].append(r)
    groups = [rs[i:i + max_per_module] for fm in sorted(by_mod)
              for rs in [by_mod[fm]] for i in range(0, len(rs), max_per_module)]
    if packing == "module":
        calls: list[list[dict]] = [[]]
        for g in groups:
            if calls[-1] and (len(calls[-1]) + len(g) > max_requests
                              or any(r["module"] == g[0]["module"] for r in calls[-1])
                              or family_of_module(calls[-1][0]["module"]) != family_of_module(g[0]["module"])):
                calls.append([])
            calls[-1].extend(g)
        return groups, [c for c in calls if c]
    # heavy: first-fit decreasing; a call is (family, its modules, its requests)
    packed: list[tuple[str, set[str], list[dict]]] = []
    for gi in sorted(range(len(groups)), key=lambda i: (-len(groups[i]), i)):
        g = groups[gi]
        fam, mod = family_of_module(g[0]["module"]), g[0]["module"]
        for cf, mods, rs in packed:
            if cf == fam and mod not in mods and len(rs) + len(g) <= max_requests:
                mods.add(mod)
                rs.extend(g)
                break
        else:
            packed.append((fam, {mod}, list(g)))
    return groups, [rs for _f, _m, rs in packed]


def verify(candidates: Iterable[tuple], *, check: CheckFn, sep: str = SEP,
           audit: bool = True, guard: bool = True, max_requests: int = 20000,
           max_per_module: int = 256, timeout_verdict: str = "unverified",
           progress: Callable[[str], None] | None = None, memory: MemoryPolicy | None = None,
           audit_mode: str = "command", rewrite: RewriteFn | None = None,
           packing: str = "module", bisect: str = "sequential", bisect_arity: int = 2) -> VerifyResult:
    """Check every distinct (target, text) once. `check` is a `rowcheck` bound to its checkout,
    spec and caps (`bound_rowcheck`). Requests are packed into calls by module, at most
    `max_requests` per call, so a module is elaborated once per call however many candidates it
    carries — and at most `max_per_module` of them per call: scmd-bench gives a module's worker
    `3 * weight + 600` seconds, which a few hundred slow candidates could exceed, and a timed-out
    worker is bisected rather than lost, but only after paying for it. `audit=False` and
    `guard=False` exist for the negative controls and nothing else. `timeout_verdict` is
    `classify`'s.

    Corpus v6a: with `memory`, a candidate whose module's family the policy refuses is answered
    `module_too_heavy` before anything runs, and every call holds ONE family, so `bound_rowcheck`
    can give it that family's caps. `audit_mode` is `audit_mode_for`'s argument (`auto` picks per
    family). `rewrite`, when given, maps every distinct candidate's text (in a batch) before the
    guard and the request — the dense-name inversion — and what it did is recorded per verdict.

    S50 #20: a candidate is `(target, text)` or `(target, text, base)`. With a `Base` it is credited
    only through the citation check (`citation_verdict`) and its verdict is keyed by the base's
    digest; a search-tactic token refuses it before Lean. One (target, text) under several bases is
    sent to Lean ONCE and judged per base.

    WP-S3: `packing` (`PACKINGS`, `plan_calls`) chooses which module chunks share a call; the verdicts
    are emitted in the `module` plan's order in every mode, so the verdict file is the same bytes.
    WP-S4: `bisect` (`BISECTS`) chooses how a call's failed modules are narrowed — one after another
    (`check_bisect`) or side by side (`check_bisect_shared`); same bound, same finality, same bytes."""
    if packing not in PACKINGS:
        raise VerifyError(f"packing {packing!r} must be one of {PACKINGS}")
    if bisect not in BISECTS:
        raise VerifyError(f"bisect {bisect!r} must be one of {BISECTS}")
    if int(bisect_arity) < 2 or (bisect == "sequential" and int(bisect_arity) != 2):
        raise VerifyError(f"bisect_arity {bisect_arity!r}: 2 or more, and 2 under the sequential bisect")
    if timeout_verdict not in TIMEOUT_VERDICTS:
        raise VerifyError(f"timeout_verdict {timeout_verdict!r} must be one of {TIMEOUT_VERDICTS}")
    if audit_mode not in AUDIT_MODES:
        raise VerifyError(f"audit_mode {audit_mode!r} must be one of {AUDIT_MODES}")
    t0 = time.time()
    uniq: dict[tuple[str, str], tuple[Target, str]] = {}
    #: S50 #20: the BASEs each (target, text) was drawn under, in first-seen order; `None` is "no
    #: citation check" (a two-element candidate), checked exactly as before
    bases: dict[tuple[str, str], dict[str | None, Base | None]] = {}
    n = 0
    for cand in candidates:
        tgt, text = cand[0], cand[1]
        base = cand[2] if len(cand) > 2 else None
        n += 1
        uniq.setdefault((tgt.key, text), (tgt, text))
        bases.setdefault((tgt.key, text), {}).setdefault(None if base is None else base.digest, base)
    rewritten: dict[tuple[str, str], tuple[str, dict]] = {}
    if rewrite is not None and uniq:
        items = list(uniq.items())
        out = rewrite([tt for _k, tt in items])
        if len(out) != len(items):
            raise VerifyError(f"rewrite answered {len(out)} of {len(items)} candidates")
        rewritten = {k: o for (k, _tt), o in zip(items, out)}
    checked: list[Checked] = []
    reqs: list[dict] = []
    meta: dict[int, tuple[Target, str, str, dict | None, str]] = {}
    def every_base(tgt: Target, key: str, text: str, sha: str, verdict: str, reason: str,
                   info: dict | None, status: str | None = None) -> None:
        for dg in bases[(key, text)]:
            checked.append(Checked(key, tgt.const_id, tgt.module, sha, verdict, reason, status,
                                   rewrite=info, base=dg))

    for (key, text), (tgt, _t) in uniq.items():
        sha = proof_sha(text)                   # the verdict is keyed by the text AS DRAWN
        sent, info = rewritten.get((key, text), (text, None))
        heavy = memory.too_heavy(tgt.module) if memory is not None else None
        if heavy is not None:
            every_base(tgt, key, text, sha, V_MODULE_TOO_HEAVY, heavy, info)
            continue
        bad = text_guard(sent) if guard else None
        if bad is not None:
            every_base(tgt, key, text, sha, V_REFUSED_TEXT, f"forbidden token {bad!r}", info)
            continue
        srch = search_token(sent) if any(d is not None for d in bases[(key, text)]) else None
        if srch is not None:
            # refused before Lean under every BASE; a base-less copy (no citation check) still goes
            for dg in bases[(key, text)]:
                if dg is not None:
                    checked.append(Checked(key, tgt.const_id, tgt.module, sha, V_REFUSED_CITATION,
                                           f"search tactic token {srch!r}", rewrite=info, base=dg))
            if None not in bases[(key, text)]:
                continue
            bases[(key, text)] = {None: None}
        rid = len(meta)
        mode = audit_mode_for(family_of_module(tgt.module), audit_mode)
        meta[rid] = (tgt, text, mode, info, sent)
        reqs.append(build_request(rid, tgt, sent, sep=sep, audit=audit, audit_mode=mode))
    groups, calls = plan_calls(reqs, max_requests=max_requests, max_per_module=max_per_module,
                               packing=packing)
    log = CheckLog()
    import resource
    cpu0 = slice_cpu_s()
    ch0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    answers: dict[Any, dict] = {}
    for i, call in enumerate(calls):
        if progress:
            progress(f"rowcheck call {i + 1}/{len(calls)}: {len(call)} requests, "
                     f"{len({r['module'] for r in call})} modules "
                     f"({family_of_module(call[0]['module'])})"
                     + ("" if packing == "module" else f" [{packing}]"))
        narrowed = (check_bisect(call, check, log=log) if bisect == "sequential"
                    else check_bisect_shared(call, check, log=log, max_requests=max_requests,
                                             arity=int(bisect_arity)))
        for o in narrowed:
            answers[o["id"]] = o
    # emitted in the `module` plan's order (`groups` flattened) whatever the packing: under `module`
    # that IS the call order, so the file is byte-identical to the pre-WP-S3 one
    for r in (r for g in groups for r in g):
        o = answers[r["id"]]
        tgt, text, mode, info, sent = meta[int(o["id"])]
        v, why = classify(o, timeout_verdict=timeout_verdict, audit_mode=mode)
        for dg, base in bases[(tgt.key, text)].items():
            vb, whyb, ci = v, why, None
            if base is not None and v == V_ACCEPTED:
                vb, whyb, ci = citation_verdict(o, sent, base)
            extra = {k: o[k] for k in ORACLE_EXTRA_FIELDS if k in o} or None
            if extra is not None and "request_ms" in o:
                extra["request_ms"] = o["request_ms"]   # the request's own wall time, when the oracle gives it
            checked.append(Checked(tgt.key, tgt.const_id, tgt.module, proof_sha(text), vb, whyb,
                                   str(o.get("status")), rewrite=info, base=dg,
                                   cites=None if ci is None else ci.cites,
                                   cites_outside=(None if ci is None
                                                  else ci.outside[:CITES_OUTSIDE_MAX]),
                                   oracle_extra=extra))
    cpu1 = slice_cpu_s()
    ch1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    # A slice that did not exist before the first call had used nothing; one this process cannot
    # read at the end (no cgroup v2) leaves the figure unmeasured, never estimated.
    cpu = {"workers_s": None if cpu1 is None else round(cpu1 - (cpu0 or 0.0), 1),
           "descendants_s": round((ch1.ru_utime + ch1.ru_stime) - (ch0.ru_utime + ch0.ru_stime), 1)}
    return VerifyResult(checked, n, len(uniq), log, round(time.time() - t0, 1), cpu)


# ══ the oracle, bound to its checkout, spec and release ══════════════════════════════════════════
@dataclass(frozen=True)
class OraclePins:
    """What a verdict is a function of, recorded with every verdict file."""

    scmd_bench: str
    scmd_bench_commit: str
    spec: str
    spec_sha256: str
    workspace: str
    toolchain: str
    mathlib_rev: str
    release: str
    database_id: str
    #: every `expect_revs` entry of a multi-package spec (v6a), checked against the workspace and the
    #: release: `((package, rev), ...)`; empty for a single-package spec (v5e)
    package_revs: tuple[tuple[str, str], ...] = ()

    def as_dict(self) -> dict[str, Any]:
        d = dict(self.__dict__)
        d["package_revs"] = dict(self.package_revs)
        return d


def _sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check_pins(scmd_bench: str | Path, spec: str | Path, release: str | Path, *,
               expect_database_id: str | None = None) -> OraclePins:
    """The checkout, the spec and the release, cross-checked. REFUSES a spec whose workspace is
    not at the release's toolchain and package revision, and a release whose database_id is not
    the expected one: a check against another pin is another measurement."""
    from scmd.lean.v5d_oracle import scmd_bench_commit

    spec, release = Path(spec), Path(release)
    sp = tomllib.loads(spec.read_text(encoding="utf-8"))
    ws = Path(sp["source"]["workspace"])
    man = json.loads((release / "MANIFEST.json").read_text(encoding="utf-8"))
    rel = json.loads((release / "RELEASE.json").read_text(encoding="utf-8"))
    db = str(rel.get("database_id") or man.get("database_id"))
    if man.get("database_id") != db:
        raise VerifyError(f"{release}: RELEASE.json and MANIFEST.json disagree on database_id")
    if expect_database_id and db != expect_database_id:
        raise VerifyError(f"{release}: database_id {db[:16]} is not the expected "
                          f"{expect_database_id[:16]}")
    src = man.get("source") or {}
    tc = (ws / "lean-toolchain").read_text(encoding="utf-8").strip()
    if tc != src.get("toolchain") or tc != sp["source"].get("expect_toolchain"):
        raise VerifyError(f"workspace {ws} is at {tc}; the release was built at "
                          f"{src.get('toolchain')} and the spec expects "
                          f"{sp['source'].get('expect_toolchain')}")
    lake = json.loads((ws / "lake-manifest.json").read_text(encoding="utf-8"))
    pkg = str(sp["source"]["package"])
    revs = {p["name"]: p.get("rev") for p in lake.get("packages", [])}
    rev = revs.get(pkg)
    if rev != src.get("package_rev") or rev != sp["source"].get("expect_rev"):
        raise VerifyError(f"workspace {ws}: {pkg} at {rev}; the release was built at "
                          f"{src.get('package_rev')} and the spec expects {sp['source'].get('expect_rev')}")
    # A multi-package spec (v6a: mathlib, flt_e2e, NavierStokesAndEuler, lean4) pins every
    # contributing package in `expect_revs`; none is `package` (the unpinned root), so the check
    # above sees none of them. Each must be what the WORKSPACE has (its lake-manifest rev; for the
    # toolchain's own library `lean4`, not a Lake package, the release's `githash`, which is what
    # `lean --githash` reports for the toolchain already matched above) AND what the RELEASE was
    # built at (`source.packages`). A package the spec pins and the release does not record, or
    # vice versa, is a mismatch too.
    expect = {str(k): str(v) for k, v in (sp["source"].get("expect_revs") or {}).items()}
    built = {str(k): v for k, v in (src.get("packages") or {}).items() if v is not None}
    for name, want in sorted(expect.items()):
        have = revs.get(name) if name in revs else (src.get("githash") if name == "lean4" else None)
        if have != want:
            raise VerifyError(f"workspace {ws}: {name} at {have}; the spec expects {want}")
        if built.get(name) != want:
            raise VerifyError(f"{release}: built with {name} at {built.get(name)}; the spec expects {want}")
    missing = sorted(set(built) - set(expect) - {pkg})
    if expect and missing:
        raise VerifyError(f"{release}: built with {missing}, which the spec's expect_revs does not pin")
    return OraclePins(scmd_bench=str(Path(scmd_bench)), scmd_bench_commit=scmd_bench_commit(scmd_bench),
                      spec=str(spec.resolve()), spec_sha256=_sha256(spec), workspace=str(ws),
                      toolchain=tc, mathlib_rev=str(rev if rev is not None else expect.get("mathlib")),
                      release=str(release), database_id=db,
                      package_revs=tuple(sorted(expect.items())))


#: The user slice the verifier's workers join: its own, so its cgroup's CPU is the verifier's alone.
SLICE = "scmdv5everify.slice"


def slice_cpu_s(slice_name: str = SLICE) -> float | None:
    """CPU seconds the slice's cgroup has used (user + system), or None where cgroup v2 is not
    readable. The oracle's workers run in systemd scopes under it, outside this process tree, so
    `getrusage` cannot see them; the slice can."""
    import os

    uid = os.getuid()
    p = Path(f"/sys/fs/cgroup/user.slice/user-{uid}.slice/user@{uid}.service/{slice_name}/cpu.stat")
    try:
        for line in p.read_text().splitlines():
            k, v = line.split()
            if k == "usage_usec":
                return int(v) / 1e6
    except (OSError, ValueError):
        return None
    return None


def bound_rowcheck(pins: OraclePins, *, jobs: int = 2, cap_gb: int | None = 8,
                   heavy_cap_gb: int | None = 16, slice_cap_gb: int | None = 24,
                   reserve_gb: int = 12, python: str | None = None,
                   timeout_s: float | None = None, slice_name: str = SLICE,
                   memory: MemoryPolicy | None = None) -> CheckFn:
    """`v5d_oracle.rowcheck` with everything but the requests fixed. The caps default far below the
    spec's own (12/24/64 GB): node1 runs a 60 GB build beside this, and a candidate that needs more
    than the heavy cap is bisected to a singleton and counted unverified, not given more memory.
    With `memory`, each call's caps are its modules' family's (`MemoryPolicy.caps_for`, the largest
    over the families in the call, never above the policy's maxima) and the three cap arguments are
    ignored; `verify` packs one family per call."""
    from scmd.lean.v5d_oracle import rowcheck

    def check(reqs: list[dict]) -> tuple[list[dict], dict]:
        caps = (cap_gb, heavy_cap_gb, slice_cap_gb)
        if memory is not None:
            fams = sorted({family_of_module(r["module"]) for r in reqs})
            per = [memory.caps_for(f) for f in fams] or [memory.caps_for("other")]
            caps = tuple(max(c[i] for c in per) for i in range(3))
        res, summary = rowcheck(reqs, scmd_bench=pins.scmd_bench, spec=pins.spec, jobs=jobs,
                                cap_gb=caps[0], heavy_cap_gb=caps[1], slice_cap_gb=caps[2],
                                reserve_gb=reserve_gb, python=python, timeout_s=timeout_s,
                                slice_name=slice_name)
        summary = {**summary, "caps_gb": list(caps)}
        if summary.get("scmd_bench_commit") != pins.scmd_bench_commit:
            raise VerifyError(f"the checkout moved during the pass: {summary.get('scmd_bench_commit')} "
                              f"!= {pins.scmd_bench_commit}")
        return res, summary
    return check


def file_sha256(path: str | Path) -> str:
    """`scmd.common.sidecar.file_sha256` (one definition)."""
    from scmd.common.sidecar import file_sha256 as _f
    return _f(path)


def write_sha256_sidecar(path: str | Path) -> str:
    """`<path>.sha256` beside `path`, in `sha256sum` format (`<hex>  <basename>`), written by the
    WRITER of `path` right after it closes it: the provenance a scorer cites to prove which bytes it
    read (`check_sha256_sidecar`). Returns the hex digest. The contract is `scmd.common.sidecar`'s."""
    from scmd.common.sidecar import write_sha256_sidecar as _w
    return _w(path)


def check_sha256_sidecar(path: str | Path) -> str | None:
    """The file's sha256 when its sidecar exists and agrees; None when there is no sidecar (a file
    written before the sidecar existed); RAISES `VerifyError` when the bytes moved since writing or
    the sidecar is malformed. The sidecar is read by `scmd.common.sidecar.sidecar_status` — the one
    reader the scorer's provenance row uses too (bare hex, `sha256sum`, or JSON `{"sha256": …}`)."""
    from scmd.common.sidecar import (SIDECAR_MALFORMED, SIDECAR_MISMATCH, read_sha256_sidecar,
                                     sidecar_status)

    if read_sha256_sidecar(path) is None:
        return None                     # no sidecar: nothing to check (the file is not even read)
    have, status, want = sidecar_status(path)
    if status == SIDECAR_MALFORMED:
        raise VerifyError(f"{path}: its .sha256 sidecar carries no well-formed sha256")
    if status == SIDECAR_MISMATCH:
        raise VerifyError(f"{path}: sha256 {have[:16]} is not the {str(want)[:16]} its writer recorded")
    return have


def write_verdicts(path: str | Path, result: VerifyResult, pins: Mapping[str, Any] | None,
                   *, extra: Mapping[str, Any] | None = None) -> Path:
    """`<path>` (JSONL, one distinct (target, text[, base]) per line), `<path>.sha256` and
    `<path>.meta.json` (which also records the sha256 as `verdicts_sha256`) beside it."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        for c in result.checked:
            fh.write(json.dumps(c.as_dict(), ensure_ascii=False, sort_keys=True) + "\n")
    digest = write_sha256_sidecar(path)
    # X-094 WP-X4: the oracle's messages (and a cut's record), one line per verdict row that has any,
    # beside the verdicts and never in them; no such row, no file and no meta key
    with_extra = [c for c in result.checked if c.oracle_extra]
    side_meta: dict[str, Any] = {}
    if with_extra:
        mpath = Path(str(path) + ".messages.jsonl")
        with open(mpath, "w", encoding="utf-8") as fh:
            for c in with_extra:
                fh.write(json.dumps({"target": c.target, "const": c.const_id, "proof_sha": c.proof_sha,
                                     "base": c.base, "status": c.status, "verdict": c.verdict,
                                     **dict(c.oracle_extra)}, ensure_ascii=False, sort_keys=True) + "\n")
        side_meta = {"messages_sidecar": {"path": mpath.name, "n_rows": len(with_extra),
                                          "sha256": write_sha256_sidecar(mpath)}}
    based = [c for c in result.checked if c.base is not None]
    cite_meta = ({} if not based else
                 {"citation_check": {"n_based": len(based), "n_bases": len({c.base for c in based}),
                                     "search_tactic_kinds": sorted(SEARCH_TACTIC_KINDS),
                                     "search_tactic_tokens": sorted(SEARCH_TACTIC_TOKENS),
                                     "rule": "source level: the oracle's R/U refs in the proof span, "
                                             "occurrence_kind DENOTING, user name parts in "
                                             "slots ∪ core ∪ ambient ∪ {target}; an internal-detail "
                                             "name outside unless it is a slot or core row (R-LP-3)"}})
    meta = {"format": FORMAT, "pins": dict(pins or {}), "n_candidates": result.n_candidates,
            "verdicts_sha256": digest, **cite_meta,
            # the accept rule this file was written under: `on` iff every line carries a BASE (the
            # citation check ran on it); a caller's `extra` (v5e-verify's `--citations`) states it
            "citations": ("on" if based and len(based) == len(result.checked) else
                          "off" if not based else "mixed"),
            "citation_lines": {"based": len(based), "unbased": len(result.checked) - len(based)},
            "n_unique": result.n_unique, "n_verdict_rows": result.n_verdict_rows, "counts": result.counts(), "wall_s": result.wall_s,
            "rowcheck_calls": result.log.calls, "bisect_calls": result.log.bisect_calls,
            "rowcheck_raised": result.log.raised, "summaries": result.log.summaries,
            "cpu_s": result.cpu,
            "accepted_statuses": sorted(ACCEPTED), "standard_axioms": list(STANDARD_AXIOMS),
            "forbidden_tokens": sorted(FORBIDDEN_TOKENS), "native_option": NATIVE_OPTION.pattern,
            **side_meta, **dict(extra or {})}
    mp = Path(str(path) + ".meta.json")
    mp.write_text(json.dumps(meta, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    write_sha256_sidecar(mp)
    return path


_AMBIGUOUS = object()


class VerdictMap(dict):
    """`(target, proof_sha, base) -> verdict` (`base` None for a line without a citation check).
    A TWO-part key `(target, proof_sha)` — the shape every scorer written before S50 looks up —
    resolves when every base that answered it agrees, and is REFUSED (`VerifyError`) when two
    bases answered it differently: a scorer that cannot say which BASE its draw was shown must not
    be handed one of them. `paths_sha256` is each file's sha256 as read (its sidecar checked)."""

    def __init__(self) -> None:
        super().__init__()
        self._two: dict[tuple[str, str], Any] = {}
        self._has_based: set[tuple[str, str]] = set()
        self.paths_sha256: dict[str, str] = {}
        #: per file read: `{"based": n, "unbased": m}` verdict lines (a line with / without a `base`
        #: digest — the citation check ran / did not run on it), counted off the bytes
        self.paths_lines: dict[str, dict[str, int]] = {}

    def _put(self, k3: tuple[str, str, str | None], v: str) -> None:
        dict.__setitem__(self, k3, v)
        k2 = k3[:2]
        if k3[2] is not None:
            self._has_based.add(k2)
        prev = self._two.get(k2)
        self._two[k2] = v if prev is None or prev == v else _AMBIGUOUS

    def _resolve(self, key: Any) -> Any:
        if isinstance(key, tuple) and len(key) == 2:
            v = self._two.get(key)
            if v is _AMBIGUOUS:
                raise VerifyError(f"verdict {key}: two BASEs answered this (target, text) differently; "
                                  "look it up with its BASE digest (target, proof_sha, base)")
            return v
        return dict.get(self, key)

    def __getitem__(self, key: Any) -> str:
        v = self._resolve(key)
        if v is None:
            raise KeyError(key)
        return v

    def get(self, key: Any, default: Any = None) -> Any:
        v = self._resolve(key)
        return default if v is None else v

    def __contains__(self, key: Any) -> bool:
        if isinstance(key, tuple) and len(key) == 2:
            return key in self._two
        return dict.__contains__(self, key)

    def lookup(self, target: str, proof_sha: str, base: str | None, default: Any = None) -> Any:
        """The verdict of a draw record carrying BASE digest `base` (the scorer's lookup: the
        record's `base`, or None for a record written before S50).
          * `base` given: the line under that digest; a line written without a citation check
            (`base` None) answers only when NO based line exists for the (target, text) — an old
            campaign. A based line under ANOTHER digest never answers.
          * `base` None (the record does not say what it was shown — a pre-S50 draw verified with
            `--reassemble-base`, or a pre-S50 verdict file): the base-less line if there is one, else
            the two-part key, which RAISES `VerifyError` where two BASEs answered differently."""
        v = dict.get(self, (target, proof_sha, base))
        if v is None and base is not None and (target, proof_sha) not in self._has_based:
            v = dict.get(self, (target, proof_sha, None))
        if v is None and base is None:
            v = self._resolve((target, proof_sha))
        return default if v is None else v


def verdict_key(rec: Mapping[str, Any]) -> tuple[str, str, str | None]:
    """A verdict or draw record's key: (target, proof_sha, `base` or None)."""
    return (str(rec["target"]), str(rec["proof_sha"]), rec.get("base"))


def read_verdicts(paths: Iterable[str | Path]) -> tuple[VerdictMap, int, list]:
    """`(target, proof_sha, base) -> verdict` over several verdict files (a `VerdictMap`, which also
    answers the two-part key of every pre-S50 scorer), the number of keys two files answer
    differently (verdict CONFLICTS: verification must be a function of (target, text, BASE)), and
    the conflicts. Two BASEs answering one text differently is not a conflict. A file whose
    `.sha256` sidecar disagrees with its bytes is refused."""
    seen = VerdictMap()
    conflicts: list[tuple] = []
    for p in paths:
        d = check_sha256_sidecar(p)
        seen.paths_sha256[str(p)] = d if d is not None else file_sha256(p)
        lines = seen.paths_lines.setdefault(str(p), {"based": 0, "unbased": 0})
        for line in Path(p).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            o = json.loads(line)
            k = verdict_key(o)
            lines["unbased" if k[2] is None else "based"] += 1
            v = o["verdict"]
            prev = dict.get(seen, k)
            if prev is not None and prev != v:
                conflicts.append((k[0], k[1], prev, v) if k[2] is None else (k[0], k[1], prev, v, k[2]))
            elif prev is None:
                seen._put(k, v)
    return seen, len({c[:2] + c[4:] for c in conflicts}), conflicts


__all__ = ["ACCEPTED", "AUDIT_MODES", "AUDIT_TAG", "CheckLog", "Checked", "FAMILIES", "FAMILY_CAPS",
           "FAMILY_NEED_GB", "FAMILY_PREFIXES", "FORBIDDEN_TOKENS", "MemoryPolicy", "NATIVE_OPTION",
           "ORACLE_AUDIT_FAMILIES", "OraclePins", "RewriteFn",
           "SLICE", "STANDARD_AXIOMS", "Target", "VERDICTS", "V_ACCEPTED", "V_DECODE_ERROR",
           "V_MODULE_TOO_HEAVY", "V_REFUSED_AXIOM", "V_REFUSED_TEXT", "V_REJECTED", "V_UNVERIFIED",
           "VerifyError", "VerifyResult", "audit_command", "audit_mode_for", "bound_rowcheck",
           "build_request", "check_bisect", "family_of_module",
           "MODULE_TIMEOUT_DETAIL", "ORACLE_EXTRA_FIELDS", "SUMMARY_KEYS", "SUMMARY_KEYS_OPTIONAL",
           "TIMEOUT_VERDICTS", "UNJUDGED_STATUSES", "summary_record", "check_pins", "classify", "name_literal", "proof_sha", "read_verdicts", "slice_cpu_s", "text_guard",
           "user_parts", "verify", "write_verdicts",
           "Base", "CITES_OUTSIDE_MAX", "Citations", "SEARCH_TACTIC_KINDS", "SEARCH_TACTIC_TOKENS",
           "V_REFUSED_CITATION", "VerdictMap", "base_digest", "check_sha256_sidecar",
           "citation_verdict", "cites_outside_base", "file_sha256", "is_internal_detail", "norm_parts", "proof_citations",
           "search_token", "verdict_key", "write_sha256_sidecar"]
