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
  (`FORBIDDEN_TOKENS`). It is a lexical over-approximation and errs toward refusing.
- `audit_command` appends one command after the theorem: it finds the constant the row just
  declared (public, or private as a module-system file declares it) and throws, tagged
  `AUDIT_TAG`, if `Lean.collectAxioms` reaches any axiom outside `STANDARD_AXIOMS` — the database's
  own `[targets].standard_axioms`. The oracle reports a thrown error as `elab_error` with the
  message as `detail`, which is how the refusal comes back. This is the check of record for
  axioms; the text guard is the cheap first line and a second, independent one.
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
  heavy cap. `MemoryPolicy` gives each family its default caps (`FAMILY_CAPS`) bounded by the run's
  own maxima (the CLI's `--cap-gb/--heavy-cap-gb/--slice-cap-gb`), and REFUSES UP FRONT, as
  `module_too_heavy` naming the module, a candidate whose family needs more than the heavy cap
  the run can give it (`FAMILY_NEED_GB`): a P2M module cannot be bisected into `unverified` on a
  box that cannot give it 60 GB, it is refused before any worker starts.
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
from typing import Any, Callable, Iterable, Mapping, Sequence

#: The oracle's verdicts this verifier credits. Everything else is a failure.
ACCEPTED: frozenset[str] = frozenset({"exact", "alpha"})
#: The database's `[targets].standard_axioms`; the audit refuses any other axiom.
STANDARD_AXIOMS: tuple[str, ...] = ("propext", "Classical.choice", "Quot.sound")
#: The audit's error prefix, so its refusal is told apart from any other elaboration error.
AUDIT_TAG = "SCMD_AXIOM_AUDIT"
#: Whole identifier tokens a candidate may not contain. `sorry`/`admit`/`sorryAx` close any goal;
#: `native_decide`, `native`, `ofReduceBool`, `ofReduceNat`, `trustCompiler` reach the compiler's
#: axioms; `skipKernelTC` turns the kernel off; `axiom`, `opaque`, `implemented_by`, `extern` declare
#: what a proof of a fixed statement never needs; `#exit` would stop Lean before the axiom audit runs;
#: the `run_*`, `#eval`, `elab`, `macro` and `syntax` families run meta code or change how the text
#: after them (the audit) parses. CALIBRATED on the release's 186,012 `ok` gold proofs (node1,
#: 2026-10-04): one is refused, Mathlib.NumberTheory.Bertrand's `run_tac do`. Not listed, because
#: gold proofs use them legitimately: `unsafe` (16, aesop's `(add unsafe r)`), `set_option` (4,
#: `set_option ... in`), `prefix`/`infix` (8, field names). The audit is the check of record.
FORBIDDEN_TOKENS: frozenset[str] = frozenset({
    "sorry", "admit", "sorryAx", "native_decide", "native", "ofReduceBool", "ofReduceNat",
    "trustCompiler", "skipKernelTC", "axiom", "opaque", "implemented_by", "extern",
    "#exit", "#eval", "run_cmd", "run_tac", "run_elab", "run_meta", "elab", "elab_rules",
    "macro", "macro_rules", "syntax"})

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
VERDICTS = (V_ACCEPTED, V_REJECTED, V_REFUSED_TEXT, V_REFUSED_AXIOM, V_UNVERIFIED, V_DECODE_ERROR,
            V_MODULE_TOO_HEAVY)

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
#: measured 7.1 GB max; P2M's are the v6a spec's own elab caps (`corpora/v6a.toml [run]`
#: elab_light_cap_gb 24 / elab_heavy_cap_gb 60 / slice_cap_gb 60, rounded to the 64 GB the brief
#: names), the regime its modules were elaborated under.
FAMILY_CAPS: Mapping[str, tuple[int, int, int]] = {
    "mathlib": (8, 16, 24), "init": (4, 8, 16), "std": (4, 8, 16), "ns_euler": (8, 16, 24),
    "p2m": (24, 60, 64), "other": (8, 16, 24),
}
#: The HEAVY cap a family's modules are known to need, in GB: the v6a elab's measured per-module
#: maxrss ceiling (node1, elab-0dc9add9b3ac69f4 `_RUNINFO.json`: mathlib max 2.0, Init/Std 1.1,
#: NS/Euler 7.1, P2M/Definitions 62.1 — twenty modules were OOM-killed at the 60 GB cap and
#: re-run alone). A family whose need exceeds the heavy cap a run can give it is refused up front.
FAMILY_NEED_GB: Mapping[str, float] = {
    "mathlib": 2.0, "init": 1.2, "std": 1.2, "ns_euler": 7.2, "p2m": 60.0, "other": 0.0,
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
    """The first forbidden token in `proof`, or None. Tokens are Lean identifiers split at dots,
    so `Lean.ofReduceBool` and `«sorry»` are caught and `sorry_free_lemma` is not."""
    for m in _IDENT.finditer(proof):
        tok = m.group(0)
        if tok.startswith("«"):
            pieces = [tok[1:-1]]
        else:
            pieces = tok.split(".")
        for p in pieces:
            if p in FORBIDDEN_TOKENS:
                return p
    # `decide +native` and `(config := { native := true })` spell the option without an identifier
    # the split above would isolate in every Lean version; the substring is refused outright.
    if "+native" in proof.replace(" ", ""):
        return "+native"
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
    audit's refusal is."""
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
    if st in TARGET_STATUSES:
        return V_UNVERIFIED, f"{st}: {detail[:200]}"
    return V_REJECTED, f"{st}: {detail[:200]}"


# ══ the bisect ═══════════════════════════════════════════════════════════════════════════════════
CheckFn = Callable[[list[dict]], tuple[list[dict], dict]]


@dataclass
class CheckLog:
    calls: int = 0
    bisect_calls: int = 0
    raised: int = 0
    summaries: list[dict] = field(default_factory=list)


def _halves(xs: list) -> tuple[list, list]:
    m = len(xs) // 2
    return xs[:m], xs[m:]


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
        log.summaries.append({k: summary.get(k) for k in ("n_requests", "n_modules", "status",
                                                          "modules_failed", "modules_retried",
                                                          "wall_s", "scmd_bench_commit", "spec",
                                                          "caps_gb")})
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

    def as_dict(self) -> dict[str, Any]:
        d = {"target": self.target, "const": self.const_id, "module": self.module,
             "proof_sha": self.proof_sha, "verdict": self.verdict, "reason": self.reason,
             "status": self.status}
        if self.rewrite is not None:
            d["rewrite"] = dict(self.rewrite)
        return d


#: A batch rewrite of candidates before the check: `[(target, text)] -> [(text', info)]`, in order.
RewriteFn = Callable[[list[tuple["Target", str]]], list[tuple[str, dict]]]


@dataclass
class VerifyResult:
    checked: list[Checked]
    n_candidates: int
    n_unique: int
    log: CheckLog
    wall_s: float
    #: CPU seconds: the oracle workers' (their slice's cgroup), and every descendant process's (`getrusage`: the `rowcheck` driver, its build check and the workers)
    cpu: dict = field(default_factory=dict)

    def counts(self) -> dict[str, int]:
        return dict(sorted(Counter(c.verdict for c in self.checked).items()))

    def index(self) -> dict[tuple[str, str], Checked]:
        return {(c.target, c.proof_sha): c for c in self.checked}


def verify(candidates: Iterable[tuple[Target, str]], *, check: CheckFn, sep: str = SEP,
           audit: bool = True, guard: bool = True, max_requests: int = 20000,
           max_per_module: int = 256, timeout_verdict: str = "unverified",
           progress: Callable[[str], None] | None = None, memory: MemoryPolicy | None = None,
           audit_mode: str = "command", rewrite: RewriteFn | None = None) -> VerifyResult:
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
    guard and the request — the dense-name inversion — and what it did is recorded per verdict."""
    if timeout_verdict not in TIMEOUT_VERDICTS:
        raise VerifyError(f"timeout_verdict {timeout_verdict!r} must be one of {TIMEOUT_VERDICTS}")
    if audit_mode not in AUDIT_MODES:
        raise VerifyError(f"audit_mode {audit_mode!r} must be one of {AUDIT_MODES}")
    t0 = time.time()
    uniq: dict[tuple[str, str], tuple[Target, str]] = {}
    n = 0
    for tgt, text in candidates:
        n += 1
        uniq.setdefault((tgt.key, text), (tgt, text))
    rewritten: dict[tuple[str, str], tuple[str, dict]] = {}
    if rewrite is not None and uniq:
        items = list(uniq.items())
        out = rewrite([tt for _k, tt in items])
        if len(out) != len(items):
            raise VerifyError(f"rewrite answered {len(out)} of {len(items)} candidates")
        rewritten = {k: o for (k, _tt), o in zip(items, out)}
    checked: list[Checked] = []
    reqs: list[dict] = []
    meta: dict[int, tuple[Target, str, str, dict | None]] = {}
    for (key, text), (tgt, _t) in uniq.items():
        sha = proof_sha(text)                   # the verdict is keyed by the text AS DRAWN
        sent, info = rewritten.get((key, text), (text, None))
        heavy = memory.too_heavy(tgt.module) if memory is not None else None
        if heavy is not None:
            checked.append(Checked(key, tgt.const_id, tgt.module, sha, V_MODULE_TOO_HEAVY, heavy,
                                   rewrite=info))
            continue
        bad = text_guard(sent) if guard else None
        if bad is not None:
            checked.append(Checked(key, tgt.const_id, tgt.module, sha, V_REFUSED_TEXT,
                                   f"forbidden token {bad!r}", rewrite=info))
            continue
        rid = len(meta)
        mode = audit_mode_for(family_of_module(tgt.module), audit_mode)
        meta[rid] = (tgt, text, mode, info)
        reqs.append(build_request(rid, tgt, sent, sep=sep, audit=audit, audit_mode=mode))
    by_mod: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in reqs:
        by_mod[(family_of_module(r["module"]), r["module"])].append(r)
    groups = [rs[i:i + max_per_module] for fm in sorted(by_mod)
              for rs in [by_mod[fm]] for i in range(0, len(rs), max_per_module)]
    calls: list[list[dict]] = [[]]
    for g in groups:
        if calls[-1] and (len(calls[-1]) + len(g) > max_requests
                          or any(r["module"] == g[0]["module"] for r in calls[-1])
                          or family_of_module(calls[-1][0]["module"]) != family_of_module(g[0]["module"])):
            calls.append([])
        calls[-1].extend(g)
    log = CheckLog()
    import resource
    cpu0 = slice_cpu_s()
    ch0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    for i, call in enumerate(c for c in calls if c):
        if progress:
            progress(f"rowcheck call {i + 1}/{len(calls)}: {len(call)} requests, "
                     f"{len({r['module'] for r in call})} modules "
                     f"({family_of_module(call[0]['module'])})")
        for o in check_bisect(call, check, log=log):
            tgt, text, mode, info = meta[int(o["id"])]
            v, why = classify(o, timeout_verdict=timeout_verdict, audit_mode=mode)
            checked.append(Checked(tgt.key, tgt.const_id, tgt.module, proof_sha(text), v, why,
                                   str(o.get("status")), rewrite=info))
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


def write_verdicts(path: str | Path, result: VerifyResult, pins: Mapping[str, Any] | None,
                   *, extra: Mapping[str, Any] | None = None) -> Path:
    """`<path>` (JSONL, one distinct (target, text) per line) and `<path>.meta.json` beside it."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        for c in result.checked:
            fh.write(json.dumps(c.as_dict(), ensure_ascii=False, sort_keys=True) + "\n")
    meta = {"format": FORMAT, "pins": dict(pins or {}), "n_candidates": result.n_candidates,
            "n_unique": result.n_unique, "counts": result.counts(), "wall_s": result.wall_s,
            "rowcheck_calls": result.log.calls, "bisect_calls": result.log.bisect_calls,
            "rowcheck_raised": result.log.raised, "summaries": result.log.summaries,
            "cpu_s": result.cpu,
            "accepted_statuses": sorted(ACCEPTED), "standard_axioms": list(STANDARD_AXIOMS),
            "forbidden_tokens": sorted(FORBIDDEN_TOKENS), **dict(extra or {})}
    Path(str(path) + ".meta.json").write_text(json.dumps(meta, indent=1, sort_keys=True) + "\n",
                                              encoding="utf-8")
    return path


def read_verdicts(paths: Iterable[str | Path]) -> tuple[dict[tuple[str, str], str], int, list]:
    """`(target, proof_sha) -> verdict` over several verdict files, the number of keys two files
    answer differently (verdict CONFLICTS: verification must be a function), and the conflicts."""
    seen: dict[tuple[str, str], str] = {}
    conflicts: list[tuple[str, str, str, str]] = []
    for p in paths:
        for line in Path(p).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            o = json.loads(line)
            k = (o["target"], o["proof_sha"])
            v = o["verdict"]
            if k in seen and seen[k] != v:
                conflicts.append((k[0], k[1], seen[k], v))
            else:
                seen.setdefault(k, v)
    return seen, len({(a, b) for a, b, _, _ in conflicts}), conflicts


__all__ = ["ACCEPTED", "AUDIT_MODES", "AUDIT_TAG", "CheckLog", "Checked", "FAMILIES", "FAMILY_CAPS",
           "FAMILY_NEED_GB", "FAMILY_PREFIXES", "FORBIDDEN_TOKENS", "MemoryPolicy", "ORACLE_AUDIT_FAMILIES",
           "OraclePins", "RewriteFn",
           "SLICE", "STANDARD_AXIOMS", "Target", "VERDICTS", "V_ACCEPTED", "V_DECODE_ERROR",
           "V_MODULE_TOO_HEAVY", "V_REFUSED_AXIOM", "V_REFUSED_TEXT", "V_REJECTED", "V_UNVERIFIED",
           "VerifyError", "VerifyResult", "audit_command", "audit_mode_for", "bound_rowcheck",
           "build_request", "check_bisect", "family_of_module",
           "MODULE_TIMEOUT_DETAIL", "TIMEOUT_VERDICTS", "check_pins", "classify", "name_literal", "proof_sha", "read_verdicts", "slice_cpu_s", "text_guard",
           "user_parts", "verify", "write_verdicts"]
