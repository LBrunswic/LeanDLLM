"""§9's five sufficiency arms, run end to end. The arms differ in the DATA and in nothing else.

WHY THIS MODULE IS FIVE NAMES AND A LOOP, AND NOT FIVE CODE PATHS
─────────────────────────────────────────────────────────────────
`scmd.data.ablate`'s docstring states the whole design: "§9's arms differ in the DATA they see and
in nothing else, so a wrapper around an example is the only place an ablation exists. If a model had
a `deps_removed` flag, the two arms would differ in the model as well and the comparison would
measure both changes at once."

So this module owns exactly three things M2's wrappers cannot own on their own:

  * **The fifth arm.** `scmd.common.schemas.ABLATIONS` has five entries and `scmd.data.ablate` has
    four wrappers, and that is not a bug in either. `headline` is the UNABLATED arm — the corpus as
    shipped, with distractors — and it exists as a name because §9's table has five rows and an arm
    spelled "just don't do the other thing" is an arm nobody can point at in a manifest. It maps to
    no wrapper, deliberately: `arm("headline")` returns `None`, and `None` is what
    `ScmdDataset(ablation=…)` already takes to mean "apply nothing".
  * **The name join.** The store spells the fourth arm `names_opaque` (`schemas.ABLATIONS`, which is
    what `metrics.EvalKey` validates against) and M2 spells the wrapper `OpaqueNames`
    (`ablate.ABLATIONS`). Two spellings of one arm is exactly how a scoreboard acquires a sixth
    column, so the join is written once, here, and `test_every_schema_arm_maps_to_a_real_wrapper`
    is what keeps the two lists from drifting apart.
  * **The relative-drop arithmetic**, which is what §9 actually reads. An arm's absolute pass@1 is
    not the finding; its drop against `headline` is.

`names_opaque` INVERTS UNDER v1.2, AND THE ARM'S MEANING INVERTS WITH IT
───────────────────────────────────────────────────────────────────────
`plan/P7-eval/caveats.md` §7: "Randomised names are the *default*, so the informative arm is **real
names** — and it is expected to show ≈ no change."

Under v1.1 the corpus carried mathlib's own premise names and this arm replaced them with opaque
ids, so a large drop meant the model was pattern-matching on `add_comm`. Under v1.2 every slot name
is randomised in the CORPUS (`scmd.data.names`), so the ablated condition IS the default and the
informative direction is the other one: hand the model REAL names and see whether anything moves.
The arm therefore doubles as the train/deploy shift measurement, and — this is the part that is easy
to get backwards — **a large move in EITHER direction is name-surface sensitivity.** A rise says the
model reads names it was never trained on; a fall says the surface it was trained on is load-bearing
in a way randomisation was supposed to have removed. `ArmResult.rel_drop` is signed for that reason
and `interpretation` says so on the row.

`deps_removed` IS THE ONE THAT MUST NOT BE REACHABLE BY ACCIDENT
───────────────────────────────────────────────────────────────
It is R1's control: strip `BASE` entirely, and if pass@1 barely moves, the model is reciting mathlib
and the headline number means nothing. `DepsRemoved(acknowledged=True)` is required by M2 and
`gates.toml`'s S6 `do_not_proceed_if` names "the deps-removed builder is reachable by default" as a
stop condition. `run_ablations` therefore does not silently skip the arm when the acknowledgement is
absent — it raises, because a five-arm report that quietly contains four arms is worse than no
report.

R1's FLOOR IS CHECKABLE WITHOUT LEAN, AND THAT IS WHY IT IS A SEPARATE FUNCTION
──────────────────────────────────────────────────────────────────────────────
`deps_removed_floor` asserts the property `plan/P7-eval/objective.md` lists as an exit criterion:
"Deps-removed on gold ⇒ `admissible = False` on **every** candidate." Admissibility is a set
inclusion — §3's "every library reference in `π` drawn from `B ∪ A`" — and `DepsRemoved` empties `B`
while putting the premise's TEXT back into the proof, so every gold proof that names any premise at
all must be inadmissible. No elaborator is involved in deciding that, so the floor is measurable on
a host with no REPL and is measured there. The targets with no dependencies at all are the
exception, and they are counted rather than dropped: 25.8% of mathlib targets cite nothing (§3.1
[m]), a gold proof of one names nothing, and it stays admissible under every arm. A floor computed
over them would be a measurement of that 25.8%.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Final, Mapping, Sequence

from scmd.common.schemas import ABLATIONS as SCHEMA_ARMS
from scmd.eval.harness import EvalHarness, EvalProtocol, EvalResult, FULL, TargetSpec, VerifyFn

__all__ = [
    "ARMS",
    "AblationError",
    "AblationSuite",
    "ArmResult",
    "FloorResult",
    "HEADLINE",
    "WRAPPER_OF",
    "arm",
    "check_arm_names",
    "deps_removed_floor",
    "run_ablations",
]

#: §9's five, in the order the report tables them. Taken from `schemas.ABLATIONS` rather than
#: restated: `metrics.EvalKey` validates an eval row's `ablation` against that tuple, so a name
#: invented here would be a row the store refuses at the end of a two-hour campaign.
ARMS: Final[tuple[str, ...]] = SCHEMA_ARMS
HEADLINE: Final[str] = "headline"

#: store arm name -> `scmd.data.ablate` wrapper name. `None` is the unablated arm and is a value,
#: not a missing key: `dict.get` returning `None` for a typo'd arm would silently run `headline`
#: five times and report five identical rows as a completed ablation study.
WRAPPER_OF: Final[Mapping[str, str | None]] = {
    "headline": None,
    "gold_only": "gold_only",
    "deps_removed": "deps_removed",
    "base_shuffled": "base_shuffled",
    "names_opaque": "opaque_names",
}


class AblationError(ValueError):
    """An ablation arm asked for in a way that would produce a misleading comparison."""


def arm(name: str, *, seed: int = 0, acknowledged: bool = False) -> Any:
    """The M2 wrapper for §9 arm `name`, or `None` for `headline`.

    Every construction goes through `scmd.data.ablate.make`, so `DepsRemoved`'s acknowledgement, the
    shuffle's seed derivation and the opaque-name rewrite are M2's decisions and stay M2's. This
    function is a name join and a docstring.
    """
    if name not in ARMS:
        raise AblationError(
            f"unknown ablation arm {name!r}; §9 has exactly {list(ARMS)}. The store validates the "
            "same list (`metrics.EvalKey`), so an invented arm is a row that cannot be written.")
    wrapper = WRAPPER_OF[name]
    if wrapper is None:
        return None
    from scmd.data.ablate import make

    return make(wrapper, seed=seed, acknowledged=acknowledged)


# ══ results ══════════════════════════════════════════════════════════════════════════════════════
@dataclass
class ArmResult:
    """One arm's campaign, plus its signed drop against `headline`."""

    name: str
    result: EvalResult
    #: `(headline - this) / headline` at `k = 1`, or `None` when there is no headline to compare to
    #: or when headline scored zero. NOT 0.0 in that case: a relative drop against a zero baseline
    #: is undefined, and reporting it as "no change" would make a model that solves nothing look
    #: robust to every ablation.
    rel_drop: float | None = None

    @property
    def pass_at_1(self) -> float:
        return self.result.pass_at_k(1)

    def as_dict(self) -> dict[str, Any]:
        return {"arm": self.name, "pass_at_1": self.pass_at_1, "rel_drop": self.rel_drop,
                "admissibility_rejection_rate": self.result.admissibility_rejection_rate,
                "n_candidates": self.result.n_candidates,
                "protocol": self.result.protocol.name}


@dataclass
class AblationSuite:
    """All five arms at one checkpoint, under one protocol.

    The protocol is shared by construction rather than passed per arm: §9's comparison is between
    arms, and two arms evaluated at different `n` are two numbers that cannot be subtracted. That is
    the same reason `plan/P7-eval/gates.md` requires every row to name its protocol.
    """

    protocol: EvalProtocol
    arms: dict[str, ArmResult] = field(default_factory=dict)

    @property
    def ran(self) -> tuple[str, ...]:
        return tuple(a for a in ARMS if a in self.arms)

    @property
    def complete(self) -> bool:
        """All five. `plan/P7-eval/objective.md`'s exit criterion is "the five §9 ablations run end
        to end", and four of five is not a partial pass — the missing one is always the expensive
        or the awkward one, which is `deps_removed`."""
        return set(self.ran) == set(ARMS)

    def as_dict(self) -> dict[str, Any]:
        return {"protocol": self.protocol.as_dict(), "complete": self.complete,
                "arms": [self.arms[a].as_dict() for a in self.ran]}


# ══ the run ══════════════════════════════════════════════════════════════════════════════════════
def run_ablations(harness: EvalHarness, model: Any, verify: VerifyFn, *,
                  batch_for: Callable[[str, Any], tuple[Mapping[str, Any], Sequence[TargetSpec]]],
                  protocol: EvalProtocol = FULL, seed: int = 0,
                  acknowledged: bool = False, arms: Sequence[str] = ARMS,
                  generator: Any = None) -> AblationSuite:
    """Every arm through the SAME harness, the SAME model and the SAME verifier.

    `batch_for(arm_name, wrapper) -> (batch, specs)` is injected because building a batch is M2's
    job — it needs the shard, the premise pools, the name pool and the epoch spec, none of which
    `scmd.eval` may own. Injecting it also makes the invariant that matters checkable in a unit
    test: the arms differ in what `batch_for` returns and in NOTHING else, so a test can hand back
    the same batch for all five and assert the five results are identical.

    `arms` exists for the probe protocol, which cannot afford five campaigns inside a training run's
    duty cycle. It is a subset of `ARMS` and never a superset — an arm outside §9's five would be a
    sixth scoreboard column.
    """
    unknown = [a for a in arms if a not in ARMS]
    if unknown:
        raise AblationError(f"{unknown} are not §9 arms; known: {list(ARMS)}")
    if HEADLINE not in arms:
        raise AblationError(
            f"{HEADLINE!r} must be in the arm list: every other arm is reported as a drop against "
            "it, and a suite without it produces four absolute numbers that answer no §9 question.")
    if "deps_removed" in arms and not acknowledged:
        # NOT a skip. `gates.toml`'s S6 `do_not_proceed_if` names the deps-removed builder being
        # reachable by default, and the mirror-image failure is a five-arm report that quietly
        # contains four because the acknowledgement was forgotten. R1 is the arm that decides
        # whether the headline number means anything.
        raise AblationError(
            "deps_removed is R1's control and needs acknowledged=True. It is the arm that says "
            "whether the model is reciting mathlib, so it is not silently droppable — pass the "
            "acknowledgement or take it out of `arms` in words.")

    # EVERY ARM DRAWS FROM THE SAME STREAM, and that needs saying because threading one generator
    # through the loop would do the opposite. A `torch.Generator` ADVANCES: arm 2 would start where
    # arm 1 stopped, so five arms handed byte-identical batches would still return five different
    # results and the difference would read as an ablation effect. This function's whole contract is
    # "the arms differ in what `batch_for` returns and in NOTHING else" — a shared advancing RNG is
    # something else. Re-seeding per arm makes that invariant true rather than nearly true, and it is
    # the same reason R4's two arms share a seed.
    base_seed = None
    if generator is not None:
        base_seed = generator.initial_seed()

    suite = AblationSuite(protocol=protocol)
    for name in [a for a in ARMS if a in arms]:
        wrapper = arm(name, seed=seed, acknowledged=acknowledged)
        batch, specs = batch_for(name, wrapper)
        if base_seed is not None:
            generator.manual_seed(base_seed)
        suite.arms[name] = ArmResult(
            name=name,
            result=harness.run(model, batch, specs, verify, protocol=protocol,
                               generator=generator))

    base = suite.arms[HEADLINE].pass_at_1
    for name, res in suite.arms.items():
        if name == HEADLINE:
            continue
        res.rel_drop = ((base - res.pass_at_1) / base) if base > 0.0 else None
    return suite


# ══ R1's floor ═══════════════════════════════════════════════════════════════════════════════════
@dataclass
class FloorResult:
    """`deps_removed` on gold: how many candidates the admissibility stage refused, and of how many.

    `n_eligible` excludes the targets whose gold dependency set is empty, and the exclusion is the
    interesting number rather than a caveat: 25.8% of mathlib targets cite nothing, a gold proof of
    one names no premise, and it is admissible against an empty `BASE` because it is admissible
    against any `BASE`. Counting those as floor failures would report R1 broken on a fact about
    mathlib; dropping them silently would hide that a quarter of the corpus cannot test R1 at all.
    """

    n: int = 0
    n_eligible: int = 0
    n_inadmissible: int = 0
    offenders: list[str] = field(default_factory=list)

    @property
    def frac(self) -> float:
        """The gated quantity: 1.0 means every eligible candidate was refused."""
        return (self.n_inadmissible / self.n_eligible) if self.n_eligible else 1.0

    def as_dict(self) -> dict[str, Any]:
        return {"n": self.n, "n_eligible": self.n_eligible,
                "n_inadmissible": self.n_inadmissible, "frac": self.frac,
                "n_no_deps": self.n - self.n_eligible, "offenders": self.offenders[:10]}


def deps_removed_floor(specs: Sequence[TargetSpec], sources: Sequence[str],
                       verify: VerifyFn) -> FloorResult:
    """Every gold proof verified against an EMPTIED `BASE`. All of them must be inadmissible.

    `plan/P7-eval/objective.md`'s exit criterion, and the cheapest evidence in the phase that §3's
    `B ∪ A` clause is actually enforced: `caveats.md` §5 — "without stage 2 the metric measures a
    different task, and a model citing the target itself would score".

    The `BASE` is emptied in the SPEC rather than by asking `DepsRemoved` to rewrite the example,
    and the difference matters. `DepsRemoved.apply` puts the premise's text back into the proof so
    the two arms stay comparable for TRAINING; here the question is only whether the verifier
    refuses a proof that names what `BASE` no longer holds, and the gold proof already names it.
    Routing through the wrapper would test M2's rewrite instead of M1's stage 2.
    """
    if len(specs) != len(sources):
        raise AblationError(f"{len(specs)} specs against {len(sources)} proofs")
    out = FloorResult()
    for spec, src in zip(specs, sources):
        out.n += 1
        if not spec.gold_deps:
            continue
        out.n_eligible += 1
        stripped = TargetSpec(decl=spec.decl, base_names=(), slot_names=(), gold_deps=(),
                              context=spec.context)
        v = verify(src, stripped)
        if v.admissible:
            out.offenders.append(spec.decl)
        else:
            out.n_inadmissible += 1
    return out


def check_arm_names() -> list[str]:
    """Every §9 arm names a wrapper M2 actually builds. Returns the disagreements.

    A function rather than only a test, because `[S15]`'s measurement pass reports it as a row: the
    two lists live in two modules that neither imports the other, and the way they drift is that
    one is renamed and the other keeps working with a stale name until a scoreboard grows a column.
    """
    from scmd.data.ablate import ABLATIONS as M2_ARMS

    bad: list[str] = []
    for name in ARMS:
        wrapper = WRAPPER_OF.get(name, "\0")
        if wrapper == "\0":
            bad.append(f"{name}: no wrapper mapping")
        elif wrapper is not None and wrapper not in M2_ARMS:
            bad.append(f"{name} -> {wrapper}: not in scmd.data.ablate.ABLATIONS {list(M2_ARMS)}")
    for wrapper in M2_ARMS:
        if wrapper not in set(WRAPPER_OF.values()):
            bad.append(f"{wrapper}: an M2 wrapper no §9 arm reaches")
    return bad
