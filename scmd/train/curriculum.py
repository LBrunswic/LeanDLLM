"""The `[curriculum]` config table — data PHASES over one run, keyed by optimizer step.

V6 generation 1, arm A8 (`doc/v6beta-arms-2026-10-19.md` r3; brief `doc/v6-gen1-briefs/
M5-training-loop.md` §1). A phase is a cumulative set of FAMILIES — Init+Std, then +Mathlib, then
+FLT/NS — and the rows of phase `p` are the train universe's rows whose family is in that set. The
distractor pool is NOT phased: `V5eSource` is built over the FULL train universe, so an example's
assembly stays a pure function of `(seed, epoch, row)` whatever phase it is drawn in.

WHAT THIS MODULE OWNS, AND THE ONE RULE EVERYTHING ELSE FOLLOWS
───────────────────────────────────────────────────────────────
`CurriculumSpec` (the table, validated like `evalspec.EvalSpec`), the family rule
(`module_root_v1`), `phase_of` (the active phase as a PURE FUNCTION of `(step, boundaries)`),
`phase_rows` (the rows of each phase over a v5e view), and `Trigger` (the held-out-driven advance).
`scmd.train.loop.PhasedIndexStream` reads the phase from `phase_of` at the start of every step, and
`scmd.train.run` hooks `Trigger.observe` into the in-loop eval. Nothing here imports torch.

STEP CONVENTION — the same one `Trainer.step` uses: optimizer steps are numbered from 1, and
`Trainer.run_step` with `trainer.step == s` runs step `s + 1`. A BOUNDARY `b` is the last step of
the phase before it: step `b` is still drawn from the old phase, and the stream switches at the
START of step `b + 1` — new phase rows, one more epoch `g`, cursor 0, the remainder of the old
phase-epoch dropped. `phase_of(n, boundaries)` is therefore the number of boundaries `< n`.

TWO WAYS A BOUNDARY IS DECIDED, AND WHY THE SECOND NEEDS A PURE FALLBACK
────────────────────────────────────────────────────────────────────────
`advance = "schedule"` puts phase `p`'s boundary at `round(start_frac_p × total_steps)` — a pure
function of the config, re-derived on every resume and REFUSED if the checkpoint recorded another.
`advance = "heldout"` lets the in-loop eval decide: watching `heldout_content_loss/<slice>` on the
phase's NEWEST slice, the trigger fires when `patience` consecutive reads each failed to improve the
best by `min_delta` — never before `floor_frac × T`, and FORCED at `cap_frac × T`. The cap is applied
by the stream from the step alone, not through `observe`: `Runner._maybe_eval` drops a failing
evaluator for the rest of the run, so a trigger that could only fire through the eval would, after
one failed eval, keep the run on its first phase for the remaining days with nothing looking wrong.
Decisions are recorded in the checkpoint meta and restored on resume; they are never re-decided.

BOUNDARIES IN ABSOLUTE STEPS (r4 change #15, review F8 / ruling D9). Under the generation's schedule
every arm trains a 3x trunk and is READ at a 1x cooldown endpoint — since R19 (2026-10-25) both on
whole epochs, `scmd.train.loop.epoch_schedule`: on the v6b encode view `total_steps = 745,380`
(epoch 90) and the 1x branch ends at step 248,460 (epoch 30) — so a phase boundary written as a
FRACTION of `total_steps` is a fraction of the 3x trunk, not of the budget the read is matched at.
Each phase therefore takes EITHER the fraction (`start_frac`; `floor_frac` / `cap_frac`) OR an
absolute optimizer step (`start_step`; `floor_step` / `cap_step`), never both: A8's phase 1 is
`floor_step = 4969, cap_step = 24846` and phase 2 `floor_step = 49692, cap_step = 124230` (r4's 2% /
10% / 20% / 50% of the 1x budget; on the v6a view they were 5,005 / 25,024 / 50,048 / 125,120 of
250,241, and r4's own 5,046 / 25,230 / 50,460 / 126,150 were of 252,300). THE RULE THOSE NUMBERS
ENCODE, which this module documents and cannot check (it does not know where the 1x endpoint is —
that is `--branch-from` / `--stop-at-step`): the LAST phase, the full mixture, must hold at least 50%
of the 1x budget, i.e. the last cap is at most 0.5 x 248,460 -> 124,230, so the matched-budget read
is a read of a model that spent half its budget on the data every other arm saw from step 1.
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Final


class CurriculumError(RuntimeError):
    """The curriculum was asked for and cannot be built. Raised rather than silently skipped."""


#: `[curriculum]` keys, so `RunSpec`'s exact-schema check and this module cannot drift apart.
CURRICULUM_KEYS: Final[tuple[str, ...]] = (
    "enabled", "family_rule", "families", "total_steps", "phases", "advance", "metric",
    "min_delta", "patience", "watch", "delta",
)
#: Keys of one `[[curriculum.phases]]` entry. `start_frac` is schedule mode's; `floor_frac`,
#: `cap_frac` and `watch` are heldout mode's; a key for the other mode is refused as a knob nothing
#: reads.
PHASE_KEYS: Final[tuple[str, ...]] = ("name", "add", "start_frac", "floor_frac", "cap_frac", "watch",
                                      "start_step", "floor_step", "cap_step")

FAMILY_RULES: Final[tuple[str, ...]] = ("module_root_v1",)
ADVANCES: Final[tuple[str, ...]] = ("schedule", "heldout")

#: The five data families of a v6 view, and the held-out slice (`schemas.V6_SLICES`) each one's
#: content loss is read from. `flt` is scored on the `p2m` slice.
FAMILIES: Final[tuple[str, ...]] = ("init", "std", "mathlib", "flt", "ns_euler")
SLICE_OF_FAMILY: Final[dict[str, str]] = {
    "init": "init", "std": "std", "mathlib": "mathlib", "flt": "p2m", "ns_euler": "ns_euler",
}

DEFAULT_METRIC: Final[str] = "heldout_content_loss"
#: `[curriculum].watch = "union"` (maintainer ruling R2, 2026-10-20): EVERY advance reads the bare
#: union row (`heldout_content_loss`, all held-out slices together) instead of a phase's slice. The
#: measured per-read noise of the union content key is sd 0.103%, of a ~80-row slice 0.19-0.33%
#: (`doc/v6-loss-thresholds-2026-10-19.md`), which is why A8 is ruled onto the union.
WATCH_UNION: Final[str] = "union"
#: `[curriculum].delta`: how `min_delta` is read. `absolute` (the default, the original rule):
#: a read improves when `value < best - min_delta`. `relative` (R2's "0.75% improvement"): when
#: `value < best x (1 - min_delta)`, i.e. `min_delta` is a FRACTION of the best read so far — the
#: statistic the threshold was measured in (consecutive-read relative change).
DELTAS: Final[tuple[str, ...]] = ("absolute", "relative")


# ══ the family rule ══════════════════════════════════════════════════════════════════════════════
def module_root(module: str) -> str:
    """`Mathlib.Algebra.Group.Basic` -> `Mathlib`. The root is what the rule reads."""
    return str(module).split(".", 1)[0]


def module_root_v1(root: str) -> str | None:
    """The v6a roots -> family. `None` for a root the rule does not know, which the caller REFUSES:
    a row silently filed under no family would be a row no phase ever trains on."""
    if root == "Mathlib":
        return "mathlib"
    if root in ("P2M", "Definitions", "Theorems"):
        return "flt"
    if root.startswith("NavierStokes") or root.startswith("Euler"):
        return "ns_euler"
    if root == "Init":
        return "init"
    if root == "Std":
        return "std"
    return None


# ══ the table ════════════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class PhaseSpec:
    name: str
    #: The families this phase ADDS. Phase `p` trains on the union of `add[0..p]`.
    add: tuple[str, ...]
    #: schedule mode: the phase starts at `round(start_frac × total_steps) + 1`. 0 for phase 0.
    start_frac: float = 0.0
    #: heldout mode: the trigger may not fire before `floor_frac × T` and is forced at `cap_frac × T`.
    floor_frac: float = 0.0
    cap_frac: float = 0.0
    #: The ABSOLUTE-step alternatives (r4 change #15), each mutually exclusive with its fraction:
    #: a boundary at optimizer step `n` of the run, whatever `total_steps` is. 0 = unset.
    start_step: int = 0
    floor_step: int = 0
    cap_step: int = 0
    #: heldout mode: the slice whose content loss decides the advance OUT of this phase. Default:
    #: the slice of the phase's newest family (the last of `add`).
    watch: str = ""

    @property
    def newest(self) -> str:
        return self.add[-1]


@dataclass(frozen=True)
class CurriculumSpec:
    """The `[curriculum]` table, resolved. Frozen; nothing mutates it after the run starts."""

    enabled: bool = False
    family_rule: str = "module_root_v1"
    #: Extra module roots -> family, consulted BEFORE the rule (a test view's `M0`/`M1`/`M2`, or a
    #: library the rule predates). May not contradict the rule on a root the rule knows.
    families: Mapping[str, str] = field(default_factory=dict)
    #: The run's length in optimizer steps. EXPLICIT: under a curriculum an "epoch" is no longer a
    #: pass over a fixed population, so `epochs × steps_per_epoch` stops meaning anything.
    total_steps: int = 0
    phases: tuple[PhaseSpec, ...] = ()
    advance: str = "schedule"
    metric: str = DEFAULT_METRIC
    min_delta: float = 0.0
    patience: int = 0
    #: "" (each phase's slice, `PhaseSpec.watch` or its newest family's) or `WATCH_UNION`.
    watch: str = ""
    delta: str = "absolute"

    # ── parsing ──────────────────────────────────────────────────────────────────────────────────
    @classmethod
    def from_mapping(cls, raw: Mapping[str, Any] | None) -> CurriculumSpec:
        d = dict(raw or {})
        unknown = set(d) - set(CURRICULUM_KEYS)
        if unknown:
            raise CurriculumError(
                f"[curriculum]: unknown key(s) {sorted(unknown)}; known: {list(CURRICULUM_KEYS)}")
        enabled = bool(d.get("enabled", False))
        advance = str(d.get("advance", "schedule"))
        if advance not in ADVANCES:
            raise CurriculumError(f"[curriculum].advance {advance!r} must be one of {ADVANCES}")
        rule = str(d.get("family_rule", "module_root_v1"))
        if rule not in FAMILY_RULES:
            raise CurriculumError(f"[curriculum].family_rule {rule!r} must be one of {FAMILY_RULES}")
        fams_raw = d.get("families", {})
        if not isinstance(fams_raw, Mapping):
            raise CurriculumError("[curriculum].families must be a table of module root -> family")
        families: dict[str, str] = {}
        for root, fam in fams_raw.items():
            root, fam = str(root), str(fam)
            if fam not in FAMILIES:
                raise CurriculumError(
                    f"[curriculum].families[{root!r}] = {fam!r} is not one of {FAMILIES}")
            known = module_root_v1(root)
            if known is not None and known != fam:
                raise CurriculumError(
                    f"[curriculum].families[{root!r}] = {fam!r} contradicts {rule}, which files "
                    f"that root under {known!r}")
            families[root] = fam
        phases = tuple(_phase(i, p, advance) for i, p in enumerate(d.get("phases", ()) or ()))
        watch = str(d.get("watch", ""))
        if watch not in ("", WATCH_UNION):
            raise CurriculumError(f"[curriculum].watch {watch!r}: '' (each phase's slice) or "
                                  f"{WATCH_UNION!r} (the bare union row for every advance)")
        delta = str(d.get("delta", "absolute"))
        if delta not in DELTAS:
            raise CurriculumError(f"[curriculum].delta {delta!r} must be one of {DELTAS}")
        if advance != "heldout":
            stray = [k for k in ("watch", "delta") if k in d]
            if stray:
                raise CurriculumError(f"[curriculum] sets {stray}, which advance = {advance!r} never reads")
        if watch == WATCH_UNION:
            per = [p.name for p in phases if p.watch]
            if per:
                raise CurriculumError(f"[curriculum].watch = {WATCH_UNION!r} and phases {per} name their own "
                                      "slice: one rule decides every advance, not two")
        spec = cls(enabled=enabled, family_rule=rule, families=families,
                   total_steps=int(d.get("total_steps", 0)), phases=phases, advance=advance,
                   metric=str(d.get("metric", DEFAULT_METRIC)),
                   min_delta=float(d.get("min_delta", 0.0)), patience=int(d.get("patience", 0)),
                   watch=watch, delta=delta)
        if enabled:
            spec._check()
        return spec

    def _check(self) -> None:
        if self.total_steps <= 0:
            raise CurriculumError(
                "[curriculum].total_steps must be set and positive when the curriculum is on: an "
                "'epoch' is no longer a pass over a fixed population, so the run's length cannot "
                "be derived from run.epochs")
        if len(self.phases) < 2:
            raise CurriculumError(
                f"[curriculum] declares {len(self.phases)} phase(s); a curriculum is at least two")
        seen: set[str] = set()
        names: set[str] = set()
        for i, p in enumerate(self.phases):
            if p.name in names:
                raise CurriculumError(f"[curriculum].phases: name {p.name!r} is declared twice")
            names.add(p.name)
            for f in p.add:
                if f in seen:
                    raise CurriculumError(
                        f"[curriculum].phases[{i}] ({p.name!r}) adds {f!r}, which an earlier "
                        "phase already added; families are cumulative")
                seen.add(f)
        if self.advance == "schedule":
            b = self.schedule_boundaries()
            _check_boundaries(b, self.total_steps, "schedule")
        else:
            if self.patience <= 0:
                raise CurriculumError("[curriculum].patience must be >= 1 in heldout mode")
            if self.min_delta < 0.0:
                raise CurriculumError("[curriculum].min_delta must be >= 0")
            if self.delta == "relative" and not self.min_delta < 1.0:
                raise CurriculumError("[curriculum].min_delta is a fraction under delta = 'relative' "
                                      f"and must be < 1, got {self.min_delta}")
            if not self.metric:
                raise CurriculumError("[curriculum].metric must name the in-loop eval row family")
            floors, caps = self.floor_steps(), self.cap_steps()
            _check_boundaries(caps[1:], self.total_steps, "heldout cap")
            for i in range(1, len(self.phases)):
                if not 0 < floors[i] <= caps[i]:
                    raise CurriculumError(
                        f"[curriculum].phases[{i}]: the floor (floor_frac "
                        f"{self.phases[i].floor_frac} / floor_step {self.phases[i].floor_step}, "
                        f"step {floors[i]}) must lie in (0, the cap (step {caps[i]})]")
                if i > 1 and floors[i] <= floors[i - 1]:
                    raise CurriculumError(
                        f"[curriculum].phases[{i}]: floor_frac / floor_step must increase across "
                        "phases")

    # ── derived steps ────────────────────────────────────────────────────────────────────────────
    def schedule_boundaries(self) -> tuple[int, ...]:
        """Schedule mode: phase `p >= 1` starts at `b_p + 1` with `b_p = round(start_frac_p × T)`,
        or `b_p = start_step_p` when the phase is written in absolute steps."""
        return tuple(_boundary(p.start_frac, p.start_step, self.total_steps) for p in self.phases[1:])

    def floor_steps(self) -> tuple[int, ...]:
        """Heldout mode, indexed by PHASE (entry 0 unused): no read before this step may fire."""
        return (0,) + tuple(_boundary(p.floor_frac, p.floor_step, self.total_steps)
                            for p in self.phases[1:])

    def cap_steps(self) -> tuple[int, ...]:
        """Heldout mode, indexed by PHASE (entry 0 unused): the boundary forced at this step."""
        return (0,) + tuple(_boundary(p.cap_frac, p.cap_step, self.total_steps)
                            for p in self.phases[1:])

    def families_of(self, phase: int) -> frozenset[str]:
        """The CUMULATIVE family set of phase `phase`."""
        out: set[str] = set()
        for p in self.phases[:phase + 1]:
            out.update(p.add)
        return frozenset(out)

    def metric_key(self, phase: int) -> str:
        """The in-loop eval row that decides the advance OUT of `phase`: the bare union row under
        `watch = "union"`, else `<metric>/<slice>`."""
        if self.watch == WATCH_UNION:
            return self.metric
        p = self.phases[phase]
        slice_ = p.watch or SLICE_OF_FAMILY[p.newest]
        return f"{self.metric}/{slice_}"

    def family_of_module(self, module: str) -> str:
        """`families` first, then `family_rule`; an unmapped root is REFUSED."""
        root = module_root(module)
        fam = self.families.get(root)
        if fam is None:
            fam = module_root_v1(root)
        if fam is None:
            raise CurriculumError(
                f"module {module!r}: root {root!r} is mapped to no family by {self.family_rule} "
                "and [curriculum].families. A row under no family is a row no phase trains on; "
                "name the root in [curriculum].families or filter it out of the view.")
        return fam

    def improves(self, value: float, best: float | None) -> bool:
        """Does `value` improve on `best` by `min_delta` (absolute, or a fraction of `best`)?"""
        if best is None:
            return True
        if self.delta == "relative":
            return value < best * (1.0 - self.min_delta)
        return value < best - self.min_delta

    def resolved(self) -> dict[str, Any]:
        """JSON-able, for `TrainConfig.resolved()` and the `start` event. `watch` and `delta` appear
        only when set off their defaults, so a curriculum written before them resolves unchanged."""
        extra = ({"watch": self.watch} if self.watch else {}) | (
            {"delta": self.delta} if self.delta != "absolute" else {})
        return extra | {
            "advance": self.advance, "family_rule": self.family_rule,
            "families": dict(sorted(self.families.items())), "total_steps": self.total_steps,
            "metric": self.metric, "min_delta": self.min_delta, "patience": self.patience,
            "phases": [{"name": p.name, "add": list(p.add), "start_frac": p.start_frac,
                        "floor_frac": p.floor_frac, "cap_frac": p.cap_frac, "watch": p.watch,
                        "start_step": p.start_step, "floor_step": p.floor_step,
                        "cap_step": p.cap_step}
                       for p in self.phases],
        }


def _phase(i: int, raw: Any, advance: str) -> PhaseSpec:
    if not isinstance(raw, Mapping):
        raise CurriculumError(f"[curriculum].phases[{i}] must be a table")
    d = dict(raw)
    unknown = set(d) - set(PHASE_KEYS)
    if unknown:
        raise CurriculumError(
            f"[curriculum].phases[{i}]: unknown key(s) {sorted(unknown)}; known: {list(PHASE_KEYS)}")
    name = str(d.get("name", f"phase{i}"))
    add_raw = d.get("add", ())
    if isinstance(add_raw, str):
        add_raw = (add_raw,)
    add = tuple(str(f) for f in add_raw)
    if not add:
        raise CurriculumError(f"[curriculum].phases[{i}] ({name!r}) adds no family")
    bad = [f for f in add if f not in FAMILIES]
    if bad:
        raise CurriculumError(f"[curriculum].phases[{i}] ({name!r}) adds {bad}, not in {FAMILIES}")
    if len(set(add)) != len(add):
        raise CurriculumError(f"[curriculum].phases[{i}] ({name!r}) adds a family twice")
    other = {"schedule": ("floor_frac", "cap_frac", "watch", "floor_step", "cap_step"),
             "heldout": ("start_frac", "start_step")}[advance]
    stray = [k for k in other if k in d]
    if stray:
        raise CurriculumError(
            f"[curriculum].phases[{i}] ({name!r}) sets {stray}, which advance = {advance!r} never "
            "reads")
    if i == 0:
        for k in ("start_frac", "floor_frac", "cap_frac", "watch", "start_step", "floor_step",
                  "cap_step"):
            if k in d and d[k] not in (0, 0.0, ""):
                raise CurriculumError(
                    f"[curriculum].phases[0] ({name!r}) sets {k}; phase 0 starts at step 1 and "
                    "nothing decides its start")
    # A boundary is written ONCE: as a fraction of total_steps or as an absolute step, not both.
    for frac_key, step_key in (("start_frac", "start_step"), ("floor_frac", "floor_step"),
                               ("cap_frac", "cap_step")):
        if frac_key in d and step_key in d:
            raise CurriculumError(
                f"[curriculum].phases[{i}] ({name!r}) sets both {frac_key} and {step_key}; a "
                "boundary is a fraction of total_steps OR an absolute optimizer step, never both")
        if step_key in d and (not isinstance(d[step_key], int) or isinstance(d[step_key], bool)
                              or int(d[step_key]) < 0):
            raise CurriculumError(
                f"[curriculum].phases[{i}] ({name!r}).{step_key} must be a non-negative integer "
                f"optimizer step, got {d[step_key]!r}")
    watch = str(d.get("watch", ""))
    if watch and watch not in SLICE_OF_FAMILY.values():
        raise CurriculumError(
            f"[curriculum].phases[{i}] ({name!r}).watch {watch!r} is not a v6 slice "
            f"{sorted(set(SLICE_OF_FAMILY.values()))}")
    return PhaseSpec(name=name, add=add, start_frac=float(d.get("start_frac", 0.0)),
                     floor_frac=float(d.get("floor_frac", 0.0)),
                     cap_frac=float(d.get("cap_frac", 0.0)), watch=watch,
                     start_step=int(d.get("start_step", 0)), floor_step=int(d.get("floor_step", 0)),
                     cap_step=int(d.get("cap_step", 0)))


def _boundary(frac: float, step: int, total_steps: int) -> int:
    """The step a phase key names: the absolute step when one is set, else `frac × T` rounded.
    An unset pair is step 0, which `_check_boundaries` refuses as "not after the previous phase"."""
    return int(step) if int(step) > 0 else _at(frac, total_steps)


def _at(frac: float, total_steps: int) -> int:
    """`frac × T`, rounded half-up. NOT `round()`: banker's rounding would put two configs
    differing in the fifth decimal on different steps in a way nobody would predict."""
    if not 0.0 <= frac <= 1.0:
        raise CurriculumError(f"a phase fraction must lie in [0, 1], got {frac}")
    return int(math.floor(frac * total_steps + 0.5))


def _check_boundaries(b: Sequence[int], total_steps: int, what: str) -> None:
    prev = 0
    for i, x in enumerate(b, start=1):
        if x <= prev:
            raise CurriculumError(
                f"[curriculum] {what} boundary of phase {i} is step {x}, not after phase "
                f"{i - 1}'s {prev}: every phase needs at least one step")
        if x >= total_steps:
            raise CurriculumError(
                f"[curriculum] {what} boundary of phase {i} is step {x}, at or past total_steps "
                f"{total_steps}: the last phase would have no step")
        prev = x


# ══ the active phase, as a pure function ═════════════════════════════════════════════════════════
def phase_of(step: int, boundaries: Sequence[int]) -> int:
    """The phase optimizer step `step` (1-based) is drawn from: the number of boundaries `< step`.
    `phase_of(0, …) == 0` — "before the first step" is phase 0, which is what a fresh stream is."""
    step = int(step)
    return sum(1 for b in boundaries if int(b) < step)


# ══ the rows of each phase ═══════════════════════════════════════════════════════════════════════
def phase_rows(spec: CurriculumSpec, modules: Sequence[str], module_of_row: Sequence[int],
               universe: Sequence[int] | None) -> tuple[tuple[int, ...], ...]:
    """Per phase, the SORTED universe rows whose family is in that phase's cumulative set.

    `modules[module_of_row[i]]` is row `i`'s module (`Shard2.modules` / `Shard2.module`). Every
    universe row's root must map to a family, every phase must be non-empty, and every family
    present in the universe must be added by SOME phase — otherwise `n_examples` (the full
    universe, by `v5e.identity`) would count rows the run never trains on.
    """
    rows = list(range(len(module_of_row))) if universe is None else [int(i) for i in universe]
    fam_of_module = {m: spec.family_of_module(modules[m]) for m in sorted({int(module_of_row[i])
                                                                             for i in rows})}
    fam_of_row = {i: fam_of_module[int(module_of_row[i])] for i in rows}
    present = set(fam_of_row.values())
    never = sorted(present - spec.families_of(len(spec.phases) - 1))
    if never:
        raise CurriculumError(
            f"the train universe carries families {never} that no phase adds; those rows would "
            "count in data.n_examples and never be trained on")
    out: list[tuple[int, ...]] = []
    for p in range(len(spec.phases)):
        fams = spec.families_of(p)
        sel = tuple(sorted(i for i in rows if fam_of_row[i] in fams))
        if not sel:
            raise CurriculumError(
                f"[curriculum] phase {p} ({spec.phases[p].name!r}, families {sorted(fams)}) "
                "selects 0 universe rows")
        out.append(sel)
    return tuple(out)


def phase_rows_sha(phases: Sequence[Sequence[int]]) -> str:
    """One digest over which rows each phase holds, for `TrainConfig.resolved()`."""
    h = hashlib.sha256(b"scmd/curriculum/phase-rows/v1")
    for p in phases:
        h.update(f"/{len(p)}:".encode())
        h.update(",".join(str(int(i)) for i in p).encode())
    return h.hexdigest()


# ══ `data.train_families` — one fixed family filter on the index stream (X-080, arm A1) ════════
def family_rows(families: Sequence[str], modules: Sequence[str], module_of_row: Sequence[int],
                universe: Sequence[int] | None) -> tuple[int, ...]:
    """The SORTED universe rows whose family (`module_root_v1`) is in `families`.

    `data.train_families` is a curriculum with one phase and no boundary: it restricts WHICH rows
    the index stream iterates and nothing else — the source's universe, the distractor pool and its
    frequency table, the held-out slices and the in-loop eval stay the full view's. Same rule as
    `phase_rows`: every universe row's root must map to a family (an unmapped root is REFUSED even
    when it would be filtered out, so a view the rule does not know cannot pass silently), every
    named family is one of `FAMILIES`, and a filter that keeps no row is refused.
    """
    want = tuple(str(f) for f in families)
    bad = [f for f in want if f not in FAMILIES]
    if bad:
        raise CurriculumError(f"data.train_families names {bad}, not in {FAMILIES}")
    if len(set(want)) != len(want):
        raise CurriculumError(f"data.train_families lists a family twice: {list(want)}")
    if not want:
        raise CurriculumError("data.train_families is empty; absent means every row")
    spec = CurriculumSpec()
    rows = list(range(len(module_of_row))) if universe is None else [int(i) for i in universe]
    fam_of_module = {m: spec.family_of_module(modules[m])
                     for m in sorted({int(module_of_row[i]) for i in rows})}
    keep = set(want)
    sel = tuple(sorted(i for i in rows if fam_of_module[int(module_of_row[i])] in keep))
    if not sel:
        raise CurriculumError(
            f"data.train_families {list(want)} keeps 0 of the {len(rows)} train-universe rows")
    return sel


def family_rows_sha(families: Sequence[str], rows: Sequence[int]) -> str:
    """One digest over the filter and the rows it kept, for `TrainConfig.resolved()`."""
    h = hashlib.sha256(b"scmd/train-families/rows/v1")
    h.update(("/" + ",".join(str(f) for f in families) + f"/{len(rows)}:").encode())
    h.update(",".join(str(int(i)) for i in rows).encode())
    return h.hexdigest()


# ══ `data.train_subsample` — a seeded uniform subsample on the index stream (X-088, arm A1b) ════
SUBSAMPLE_TAG: Final[bytes] = b"scmd/train-subsample/v1/"


def subsample_rows(n: int, seed: int, universe: Sequence[int], key_of_row: Sequence[int]) -> tuple[int, ...]:
    """The SORTED `n` universe rows of a seeded uniform subsample (ruling R12, the A1b control).

    Each row is scored `sha256(SUBSAMPLE_TAG + "<seed>/<key>")` with `key` the row's CONST ID
    (`key_of_row[row]`), and the `n` smallest scores are kept: uniform over the universe, a pure
    function of `(seed, the universe's const ids)` — independent of the Python version, of the row
    ORDER, and of which other rows a view carries (a const present in two views gets the same score in
    both). Like `family_rows` it restricts which rows the index stream iterates and nothing else.
    Refused: `n < 1`, and `n` above the universe (a subsample cannot be larger than what it samples)."""
    rows = sorted(int(i) for i in universe)
    if n < 1:
        raise CurriculumError(f"data.train_subsample.n = {n}: a subsample keeps at least one row")
    if n > len(rows):
        raise CurriculumError(f"data.train_subsample.n = {n} is above the {len(rows)} train-universe rows")
    pre = SUBSAMPLE_TAG + f"{int(seed)}/".encode()
    scored = sorted(rows, key=lambda i: (hashlib.sha256(pre + str(int(key_of_row[i])).encode()).digest(), i))
    return tuple(sorted(scored[:n]))


def subsample_rows_sha(n: int, seed: int, rows: Sequence[int]) -> str:
    """One digest over the rule, its parameters and the rows it kept, for `TrainConfig.resolved()`."""
    h = hashlib.sha256(SUBSAMPLE_TAG + b"rows")
    h.update(f"/{int(n)}/{int(seed)}/{len(rows)}:".encode())
    h.update(",".join(str(int(i)) for i in rows).encode())
    return h.hexdigest()


# ══ the held-out trigger ═════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class Advance:
    """One decided boundary: phase `phase` ends at step `boundary`."""

    phase: int
    boundary: int
    reason: str          # "trigger" | "cap"
    metric: str = ""
    value: float | None = None
    best: float | None = None


class Trigger:
    """Heldout mode's state: the decided boundaries, and the stall counter of the current phase.

    `observe(step, rows)` is called after the in-loop eval at `step`; `boundaries()` is what the
    stream reads — the decided boundary of every phase, or its CAP where none is decided yet, so
    it is total and the stream can switch on the cap without this object ever being called.
    """

    def __init__(self, spec: CurriculumSpec) -> None:
        if spec.advance != "heldout":
            raise CurriculumError(f"a Trigger is heldout mode's; advance = {spec.advance!r}")
        self.spec = spec
        self.floors = spec.floor_steps()
        self.caps = spec.cap_steps()
        self.n_phases = len(spec.phases)
        #: phase -> its decided boundary, with the reason
        self.decided: dict[int, Advance] = {}
        self.best: float | None = None
        self.stall: int = 0
        self.n_missing: int = 0
        self.last_missing: str | None = None

    # ── what the stream reads ────────────────────────────────────────────────────────────────────
    def boundaries(self) -> tuple[int, ...]:
        return tuple(self.decided[p].boundary if p in self.decided else self.caps[p]
                     for p in range(1, self.n_phases))

    # ── the decision ─────────────────────────────────────────────────────────────────────────────
    def observe(self, step: int, rows: Mapping[str, float]) -> Advance | None:
        """One eval's rows at `step`. Returns the boundary decided by THIS call, or None."""
        step = int(step)
        current = phase_of(step, self.boundaries())
        # Catch up: a phase entered on its cap without an eval having said so (the evaluator died,
        # or the cadence skipped the cap step) is recorded as forced, so the meta is explicit.
        for q in range(1, current + 1):
            if q not in self.decided:
                self.decided[q] = Advance(phase=q - 1, boundary=self.caps[q], reason="cap")
                self.best, self.stall = None, 0
        nxt = current + 1
        if nxt >= self.n_phases:
            return None
        if step >= self.caps[nxt]:
            adv = Advance(phase=current, boundary=self.caps[nxt], reason="cap",
                          metric=self.spec.metric_key(current))
            self._decide(nxt, adv)
            return adv
        if step < self.floors[nxt]:
            return None
        key = self.spec.metric_key(current)
        value = rows.get(key)
        if value is None:
            self.n_missing += 1
            self.last_missing = key
            return None
        self.last_missing = None
        value = float(value)
        if self.spec.improves(value, self.best):
            self.best, self.stall = value, 0
            return None
        self.stall += 1
        if self.stall < self.spec.patience:
            return None
        adv = Advance(phase=current, boundary=step, reason="trigger", metric=key, value=value,
                      best=self.best)
        self._decide(nxt, adv)
        return adv

    def _decide(self, phase: int, adv: Advance) -> None:
        self.decided[phase] = adv
        self.best, self.stall = None, 0

    # ── checkpoint interop ───────────────────────────────────────────────────────────────────────
    def as_dict(self) -> dict[str, Any]:
        return {"decided": [{"phase": p, "boundary": a.boundary, "reason": a.reason,
                             "metric": a.metric, "value": a.value, "best": a.best}
                            for p, a in sorted(self.decided.items())],
                "best": self.best, "stall": self.stall, "n_missing": self.n_missing}

    def load(self, d: Mapping[str, Any]) -> None:
        self.decided = {}
        for e in d.get("decided", ()):
            p = int(e["phase"])
            if not 1 <= p < self.n_phases:
                raise CurriculumError(f"checkpoint names a boundary for phase {p}; the config has "
                                      f"phases 0..{self.n_phases - 1}")
            self.decided[p] = Advance(phase=p - 1, boundary=int(e["boundary"]),
                                      reason=str(e.get("reason", "trigger")),
                                      metric=str(e.get("metric", "")), value=e.get("value"),
                                      best=e.get("best"))
        self.best = None if d.get("best") is None else float(d["best"])
        self.stall = int(d.get("stall", 0))
        self.n_missing = int(d.get("n_missing", 0))
        _check_boundaries(self.boundaries(), self.spec.total_steps, "restored")

    @classmethod
    def from_dict(cls, spec: CurriculumSpec, d: Mapping[str, Any]) -> Trigger:
        t = cls(spec)
        t.load(d)
        return t


__all__ = [
    "ADVANCES",
    "Advance",
    "CURRICULUM_KEYS",
    "CurriculumError",
    "CurriculumSpec",
    "DEFAULT_METRIC",
    "FAMILIES",
    "FAMILY_RULES",
    "PHASE_KEYS",
    "PhaseSpec",
    "SLICE_OF_FAMILY",
    "Trigger",
    "family_rows",
    "family_rows_sha",
    "module_root",
    "module_root_v1",
    "phase_of",
    "phase_rows",
    "phase_rows_sha",
]
