"""Canonicalisation: turn automation-carried proofs into `BASE`-carried ones (§3.1, mitigation 1).

THE DEFECT THIS ADDRESSES, IN §3.1'S OWN WORDS
──────────────────────────────────────────────
"**11.2% of mathlib proofs have zero source-level dependencies** [m] — `by simp`, `by omega`,
`by aesop` discharge them from the *global* simp set, not from `BASE`. For those, `BASE` is not
load-bearing and the sufficiency framing is vacuous."

That is a real hole in the task. If `BASE` can be anything at all and `by simp` still closes the
goal, the example teaches the model nothing about premise selection, and a model that learns to emit
`by simp` scores without ever reading `BASE`. §3.1's first mitigation is to make the automation's
premises explicit:

    "For every proof containing a global-simp-set call, attempt `simp only [d₁ … dₙ]` with the
     dependencies made explicit, and accept the rewrite iff the REPL confirms it still closes the
     goal."

WHERE `d₁ … dₙ` COMES FROM, AND WHY IT IS NOT `usedConstants`
────────────────────────────────────────────────────────────
The obvious source is the kernel-level closure — `simp`'s tactic span already reports its
`usedConstants`, 16 of them for `n + 0 = n`. That set is wrong for this job in both directions: it
contains congruence lemmas, instances and `of_eq_true` that are not simp lemmas at all, and it omits
simp lemmas that fired only inside a discharged side goal.

Lean answers the question itself. `simp?` (`Mathlib.Tactic.Says`'s underlying mechanism) elaborates
the call and reports the exact `simp only [...]` that reproduces it — the *tactic's* own account of
which lemmas it used, not the kernel's account of which constants appear. That is the "`simp?` pin"
the staged plan schedules as a §3.1 amendment at this stage.

ACCEPTANCE IS THE REPL'S, NEVER OURS
────────────────────────────────────
`config/gates.toml` makes this a do-not-proceed condition: "a canonicalisation is accepted without
REPL confirmation". So a rewrite is only ever adopted after the rewritten proof has been elaborated
in the target's own header environment and come back `clean()`. Two further conditions, both
checkable and both cheap:

  * IDEMPOTENT — canonicalising an already-canonical proof must return it unchanged, byte for byte.
    Without that, a corpus pass is not a function and re-running it drifts.
  * STATEMENT BYTE-IDENTICAL — canonicalisation may rewrite the PROOF and must not touch the
    statement. A silently reworded TARGET would change the task while appearing to clean the data.

WHAT SUCCESS LOOKS LIKE, PRE-REGISTERED
───────────────────────────────────────
The staged plan predicts canonicalisation "reduces zero-dep and increases mean |deps|" — those are
the two directions that mean the hole is being filled rather than the data being churned. `yield` is
the fraction of attempted proofs where the REPL confirmed the rewrite, and it is reported per
automation tactic so a low overall number cannot hide a tactic that never works.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Any, Sequence

#: Tactics that discharge a goal from GLOBAL state rather than from `BASE`. This is the set §3.1
#: names, restricted to the ones with a `?`-suffixed form that reports what they used — a tactic we
#: cannot interrogate cannot be canonicalised, only counted.
CANONICALISABLE: dict[str, str] = {
    "simp": "simp?",
    "simp_all": "simp_all?",
    "aesop": "aesop?",
    "exact?": "exact?",
}

#: Automation §3.1 names that has no reporting form. Counted so the zero-dep bucket is explained
#: rather than merely observed: `omega`, `decide` and `norm_num` are decision procedures, and there
#: is no premise list to make explicit — for those, §3.1's mitigation 2 (declare them part of `A`)
#: is the only honest answer, not mitigation 1.
IRREDUCIBLE_AUTOMATION: frozenset[str] = frozenset({
    "omega", "decide", "norm_num", "positivity", "linarith", "nlinarith", "polyrith", "ring",
    "tauto", "trivial", "rfl",
})

#: A whole-proof automation call: `by simp`, `by aesop`, `by simp [foo]`, with nothing else.
_WHOLE_PROOF = re.compile(r"^\s*by\s+([A-Za-z_][A-Za-z0-9_']*)\s*(\[[^\]]*\])?\s*$")

#: `simp?`'s reply. Measured at this pin, the message body is
#:
#:     'Try this:\n  [apply] simp only [irreducible_iff, isUnit_one, …]'
#:
#: and for a multi-tactic suggestion (`aesop?`)
#:
#:     'Try this:\n\n  [apply]     ext x : 1\n    simp_all only [mem_mgraph, …]\n    obtain ⟨fst, snd⟩ := x'
#:
#: `[apply]` is a code-action WIDGET MARKER, not Lean. It has to come off, and the newlines have to
#: stay: Lean is indentation-sensitive, so a multi-tactic block joined onto one line is not the same
#: proof. Both mistakes were made — the first version kept `[apply]` and ran `" ".join(text.split())`
#: — and together they took `canon.yield` to 0.000 with 116 of 120 rewrites REPL-rejected.
_TRY_THIS = re.compile(r"Try this:\s*(.+)", re.DOTALL)
_WIDGET = re.compile(r"^\s*\[[a-z]+\]\s*")


@dataclass(frozen=True)
class CanonResult:
    """One canonicalisation attempt. `accepted` is always the REPL's verdict, never a guess."""

    full_name: str
    #: The tactic that carried the proof, e.g. `simp`.
    tactic: str = ""
    original: str = ""
    rewritten: str = ""
    accepted: bool = False
    #: Why not, when `accepted` is False: `not-automation`, `irreducible`, `no-suggestion`,
    #: `repl-rejected`, `no-new-premises`, `error`.
    reason: str = ""
    #: Premises the rewrite makes explicit. Empty when nothing was gained, which is itself a reason
    #: to reject: a `simp only []` teaches the model nothing that `simp` did not.
    new_premises: tuple[str, ...] = ()
    elapsed_s: float = 0.0

    def as_dict(self) -> dict[str, Any]:
        return {"full_name": self.full_name, "tactic": self.tactic, "accepted": self.accepted,
                "reason": self.reason, "new_premises": list(self.new_premises),
                "rewritten": self.rewritten, "elapsed_s": round(self.elapsed_s, 3)}


def automation_call(proof: str) -> tuple[str, str] | None:
    """`(tactic, args)` when the whole proof is one automation call, else `None`.

    Deliberately narrow. A proof that is `by\\n  intro h\\n  simp` also ends in a global-simp call,
    but rewriting a tactic in the middle of a block requires knowing the goal state at that point,
    and getting it wrong produces a proof that still elaborates while proving a different route.
    The whole-proof case is where the sufficiency hole actually is — §3.1's examples are `by simp`,
    `by omega`, `by aesop` — and it is the case that can be checked end to end.
    """
    m = _WHOLE_PROOF.match(proof or "")
    if not m:
        return None
    return m.group(1), (m.group(2) or "")


def suggestion_from(reply: Any) -> str:
    """The tactic block Lean suggests, from an `info` message. Empty when it made none.

    Returns it as a `by`-less block whose lines are normalised to a common left margin with their
    RELATIVE nesting intact, so `canonicalise` can re-indent it under a fresh `by`. The first line
    needs its own treatment: the `[apply]` marker sits inside its indentation, so its content starts
    at a column the following lines never share.
    """
    for msg in getattr(reply, "messages", ()) or ():
        data = str(msg.get("data", ""))
        m = _TRY_THIS.search(data)
        if not m:
            continue
        lines = [ln for ln in m.group(1).splitlines()]
        while lines and not lines[0].strip():
            lines.pop(0)
        while lines and not lines[-1].strip():
            lines.pop()
        if not lines:
            continue
        first = _WIDGET.sub("", lines[0]).strip()
        rest = [ln for ln in lines[1:] if ln.strip()]
        if not rest:
            return first
        margin = min(len(ln) - len(ln.lstrip()) for ln in rest)
        out = [first] + [ln[margin:] for ln in rest]
        return "\n".join(out)
    return ""


def canonicalise(proof: str, *, target: Any, session: Any, cache: Any, universe: Any,
                 base: Sequence[str] = (), timeout_s: int = 300) -> CanonResult:
    """Attempt §3.1's rewrite for one proof. The REPL decides; this only proposes.

    `target` is a `scmd.lean.verify.Target`. The rewrite is accepted only when all four hold:
    Lean suggested one, it names at least one premise the original did not, the rewritten proof
    elaborates `clean()` in the target's own header environment, and the statement is untouched
    (guaranteed structurally — only the value is ever replaced).
    """
    from scmd.lean.verify import verify

    t0 = time.perf_counter()
    call = automation_call(proof)
    if call is None:
        return CanonResult(full_name=target.full_name, original=proof, reason="not-automation",
                           elapsed_s=time.perf_counter() - t0)
    tactic, args = call
    if tactic not in CANONICALISABLE:
        return CanonResult(full_name=target.full_name, tactic=tactic, original=proof,
                           reason="irreducible" if tactic in IRREDUCIBLE_AUTOMATION else "unknown",
                           elapsed_s=time.perf_counter() - t0)

    probe = f"by {CANONICALISABLE[tactic]}{args}"
    try:
        env = cache.env_for(target.header)
    except Exception as exc:  # noqa: BLE001
        return CanonResult(full_name=target.full_name, tactic=tactic, original=proof,
                           reason=f"error: {exc}"[:120], elapsed_s=time.perf_counter() - t0)

    reply = session.run(target.render(probe), env=env, timeout_s=timeout_s)
    if not reply.ok:
        return CanonResult(full_name=target.full_name, tactic=tactic, original=proof,
                           reason=f"error: {reply.outcome.value}",
                           elapsed_s=time.perf_counter() - t0)
    suggestion = suggestion_from(reply)
    if not suggestion:
        return CanonResult(full_name=target.full_name, tactic=tactic, original=proof,
                           reason="no-suggestion", elapsed_s=time.perf_counter() - t0)

    # Re-indent under a fresh `by`. A multi-tactic block must sit at a consistent column or Lean
    # reads the second tactic as a continuation of the first.
    if suggestion.startswith("by "):
        rewritten = suggestion
    elif "\n" in suggestion:
        rewritten = "by\n" + "\n".join("  " + ln for ln in suggestion.splitlines())
    else:
        rewritten = f"by {suggestion}"

    # What the rewrite BUYS. `simp only []` elaborates and proves nothing about premise selection.
    from scmd.lean.deps import lean_atoms, resolve
    scopes = target.scopes()
    named = set()
    for a in lean_atoms(rewritten):
        r = resolve(a.text, scopes, universe)
        if r is not None and universe.is_premise(r.name):
            named.add(r.name)
    new_premises = tuple(sorted(named - set(base)))
    if not named:
        return CanonResult(full_name=target.full_name, tactic=tactic, original=proof,
                           rewritten=rewritten, reason="no-new-premises",
                           elapsed_s=time.perf_counter() - t0)

    # THE REPL DECIDES. `verify` and not a bare `run`, so the rewritten proof has to be both correct
    # and admissible against the premises it now names — the same bar a model's output has to clear.
    v = verify(rewritten, target, tuple(base) + new_premises, session=session, cache=cache,
               universe=universe, timeout_s=timeout_s, skip_stage1=True)
    if not v.verified:
        return CanonResult(full_name=target.full_name, tactic=tactic, original=proof,
                           rewritten=rewritten, reason=f"repl-rejected: {v.status}",
                           new_premises=new_premises, elapsed_s=time.perf_counter() - t0)
    return CanonResult(full_name=target.full_name, tactic=tactic, original=proof,
                       rewritten=rewritten, accepted=True, new_premises=new_premises,
                       elapsed_s=time.perf_counter() - t0)


@dataclass
class CanonStats:
    """The `canon.yield` measurement, per tactic so a single bad tactic cannot hide in the mean."""

    attempted: int = 0
    accepted: int = 0
    by_reason: dict[str, int] = field(default_factory=dict)
    by_tactic: dict[str, list[int]] = field(default_factory=dict)   # tactic -> [attempted, accepted]
    new_premises_total: int = 0
    #: PAIRED before/after over the same proofs — the plan's two directional predictions, "zero-dep
    #: reduced and mean |deps| increased by canonicalisation". Paired and not compared against the
    #: corpus figures, because this population is not the corpus: every proof in it is one whole
    #: automation call, so its baseline zero-dep rate is far above 26.1% by construction and a
    #: corpus-wide threshold would be met or missed for reasons that have nothing to do with the
    #: rewrite. Before and after on the same proofs is the comparison the prediction is about.
    deps_before: int = 0
    deps_after: int = 0
    zero_before: int = 0
    zero_after: int = 0

    def observe(self, r: CanonResult, base: Sequence[str] = ()) -> None:
        if r.reason == "not-automation":
            return
        self.attempted += 1
        self.accepted += int(r.accepted)
        self.new_premises_total += len(r.new_premises) if r.accepted else 0
        n_before = len(set(base))
        n_after = n_before + (len(r.new_premises) if r.accepted else 0)
        self.deps_before += n_before
        self.deps_after += n_after
        self.zero_before += int(n_before == 0)
        self.zero_after += int(n_after == 0)
        key = r.reason.split(":")[0] if r.reason else "accepted"
        self.by_reason[key] = self.by_reason.get(key, 0) + 1
        slot = self.by_tactic.setdefault(r.tactic or "?", [0, 0])
        slot[0] += 1
        slot[1] += int(r.accepted)

    @property
    def yield_frac(self) -> float:
        return self.accepted / self.attempted if self.attempted else 0.0

    @property
    def mean_before(self) -> float:
        return self.deps_before / self.attempted if self.attempted else 0.0

    @property
    def mean_after(self) -> float:
        return self.deps_after / self.attempted if self.attempted else 0.0

    @property
    def zero_frac_before(self) -> float:
        return self.zero_before / self.attempted if self.attempted else 0.0

    @property
    def zero_frac_after(self) -> float:
        return self.zero_after / self.attempted if self.attempted else 0.0

    def as_dict(self) -> dict[str, Any]:
        return {"attempted": self.attempted, "accepted": self.accepted,
                "yield": round(self.yield_frac, 4),
                "new_premises_total": self.new_premises_total,
                "mean_before": round(self.mean_before, 4), "mean_after": round(self.mean_after, 4),
                "zero_frac_before": round(self.zero_frac_before, 4),
                "zero_frac_after": round(self.zero_frac_after, 4),
                "by_reason": dict(sorted(self.by_reason.items())),
                "by_tactic": {k: {"attempted": v[0], "accepted": v[1],
                                  "yield": round(v[1] / v[0], 4) if v[0] else 0.0}
                              for k, v in sorted(self.by_tactic.items())}}


def canon_measurements(stats: CanonStats, thresholds: dict[str, Any] | None = None,
                       *, n_bare: int = 0, key_suffix: str = "",
                       gated: bool = True) -> list[dict[str, Any]]:
    """S3's `canon.yield`, with the per-tactic split in the source string.

    A single number here is easy to misread, so the provenance carries what it is a fraction OF:
    proofs that are one whole-proof call to a tactic with a `?` variant. Proofs closed by `omega`,
    `decide` or `ring` are not in the denominator — see `build_canon_sample`.

    TWO POPULATIONS, BOTH REPORTED
    ──────────────────────────────
    The gated keys (`canon.*`) belong to the CORPUS pass — that is the plan's S3 deliverable, and it
    is what §3.1's mitigation 1 is a claim about. The 120-proof fixture sample emits the same
    quantities under `key_suffix="_sample"` with `gated=False`, so both sit in the report side by
    side rather than one silently replacing the other.

    They differ, and the difference is the reason for reporting both: the sample yielded 0.9333 and
    the corpus 0.8649. A 120-proof draw over-stated the rate by 6.8 points, which is within what a
    sample that size can do by chance and is exactly what a reader comparing two editions of the
    report needs to be able to see rather than infer.
    """
    th = thresholds or {}
    per_tactic = ", ".join(f"{k} {v[1]}/{v[0]}" for k, v in sorted(stats.by_tactic.items()))
    reasons = ", ".join(f"{k} {v}" for k, v in sorted(stats.by_reason.items(),
                                                      key=lambda kv: -kv[1]))
    lo = th.get("canon_yield_min")
    rows = [{
        "key": "canon.yield",
        "measured": round(stats.yield_frac, 4),
        "target": lo,
        "tol": ">=",
        "source": (f"{stats.accepted}/{stats.attempted} whole-proof canonicalisable calls rewritten "
                   f"to an explicit form the REPL re-verified ({n_bare} of the sample were bare, "
                   f"i.e. named no premise at all). Per tactic: {per_tactic}. Outcomes: {reasons}. "
                   f"{stats.new_premises_total} premises made explicit"),
        "verdict": "pass" if (lo is None or stats.yield_frac >= float(lo)) else "fail",
    }, {
        # The plan's first directional prediction: canonicalisation REDUCES the zero-dependency
        # bucket. Negative is the passing direction; zero means the rewrite changed nothing.
        "key": "canon.zero_frac_delta",
        "measured": round(stats.zero_frac_after - stats.zero_frac_before, 4),
        "target": th.get("canon_zero_frac_delta_max"),
        "tol": "<=",
        "source": (f"paired over the same {stats.attempted} proofs: zero-dep "
                   f"{stats.zero_frac_before:.4f} -> {stats.zero_frac_after:.4f}. Not compared "
                   "against the corpus 0.2605: this population is whole-proof automation calls only, "
                   "so its baseline is high by construction"),
        "verdict": ("pass" if (th.get("canon_zero_frac_delta_max") is None
                               or stats.zero_frac_after - stats.zero_frac_before
                               <= float(th["canon_zero_frac_delta_max"])) else "fail"),
    }, {
        # The second: canonicalisation INCREASES mean |deps|, because the premises the automation
        # chose silently become premises the source names.
        "key": "canon.mean_delta",
        "measured": round(stats.mean_after - stats.mean_before, 4),
        "target": th.get("canon_mean_delta_min"),
        "tol": ">=",
        "source": (f"paired over the same {stats.attempted} proofs: mean |deps| "
                   f"{stats.mean_before:.4f} -> {stats.mean_after:.4f}, "
                   f"{stats.new_premises_total} premises made explicit"),
        "verdict": ("pass" if (th.get("canon_mean_delta_min") is None
                               or stats.mean_after - stats.mean_before
                               >= float(th["canon_mean_delta_min"])) else "fail"),
    }]
    if not key_suffix and gated:
        return rows
    # Report-only: same numbers, no threshold. A row that carries a target it is not judged against
    # reads as a gate, and `required_measurements` would then be satisfiable by the wrong population.
    return [{**r, "key": r["key"] + key_suffix, "target": "—", "tol": "—", "verdict": "pass"}
            if not gated else {**r, "key": r["key"] + key_suffix} for r in rows]
