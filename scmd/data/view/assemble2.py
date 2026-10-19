"""Assembly of a v5e example, per LOAD (design §4): one shard serves the three D7 arms and every epoch.

Per example and per load `(seed, epoch)`, on separate derived RNG streams so no draw moves another:
1. **Gold** `G = W \\ core(arm)`: every constant the proof writes that is not a core token.
2. **Distractors** (`distract.DrawPool`, popularity-matched `F` by default): `max(8, |G|)` of them,
   at most `k_max − |G|`.
3. **Context** (`cutoff.sym_total`, cutoff_v1 = SYM-total@64; or `cutoff.sym_deep`, arm 3's
   SYM-total@64 then a second round-robin to `c_total`): from the target and BASE = G ∪ D as an
   unordered set, never from the proof or W (NC-20). `context()` is the one place a policy runs.
4. **Slots** = BASE ∪ context. Over `k_max`, context rows are cut from the end of the deal and
   counted (D8: BASE ≤ K, the rest cut and counted). `K` is the smallest bucket that holds them.
5. **Slot order**: a uniform permutation.
6. **π** (`index.draw_injection`): a uniform injection of the example's constants into `[0, H)`,
   shown constants first, `⟨c⟩` only for what overflows (NC-18).
7. **Fill** every hole. In the proof: `⟨self⟩` for the target, a core token, or the POINTER to the
   slot showing the constant; a proof hole that is none of these is an Article 14 violation, counted
   (`write_set_missing`) and refused by `strict`. In the target and in slot views: a core token, or
   the index token `η_π(c)`, or `⟨c⟩`.

Steps 1-5 are the load's PLAN (`V5eAssembler.plan`, `k_of`): what is shown, in which order, and K. A
loader buckets examples by K with `k_of` and hands the plan back to `assemble(i, ..., plan=p)`, so no
step runs twice. Steps 6-7 fill the streams; the read streams (the target and every slot view) are
filled in one vectorised pass.

The id layout (design §4; `corpus/v5e-model`'s `ScmdConfig`): `[0, V)` the tokenizer; `[V, V_out)`
core tokens, `V_out = V + n_core`; `[V_out, V_out + k_max)` pointers; `[V_out + k_max, … + H)` index
tokens; `V_out + k_max + H` is `⟨c⟩`. `premise_role` carries the model's role ids (`roles`), padding
0; `slot_handle` is `π(c_j)`, −1 for padding.
"""
from __future__ import annotations

import random
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Collection, Sequence

from scmd.common.rng import derive
from scmd.data.view import roles as RL
from scmd.data.view.cutoff import sym_deep, sym_total
from scmd.data.view.distract import DrawPool, length_bucket
from scmd.data.view.index import draw_injection
from scmd.data.view.shard2 import HOLE_ID, Shard2


class AssemblyError(ValueError):
    pass


#: How a distractor is matched to its gold slot: `role_len` (Q6's role and length, the default),
#: `role_len_refs` (and the share of the slot's symbols that are constant mentions), or
#: `role_family_len` (and the slot's family: a print or a term view).
STRATA = ("role_len", "role_len_refs", "role_family_len")

#: The cutoff policies (`cutoff`): cutoff_v1, the target-first ablation, and arm 3's deep variant.
CUTOFFS = ("sym_total", "p5", "sym_deep")

#: The evaluation controls an assembler may build (`[S43f]`'s report-only `eval.s43f_deps_removed_ratio`).
#: `deps_removed`: the gold write set is DELETED from BASE and the slot count is kept, each gold slot
#: replaced by a distractor drawn by the same rule (the same pool, draw and strata, matched to that
#: gold slot); no gold constant re-enters through the context. It breaks Article 14 by construction,
#: so it is an EVALUATION control only:
#: - it needs `acknowledged=True` (as v5d's `scmd.data.ablate.DepsRemoved` did);
#: - it needs `strict=False`: the training path assembles with `strict=True` (Article 14 enforced)
#:   and so cannot build it;
#: - `collate_v5e` refuses an ablated example unless `allow_ablation` names it.
ABLATIONS = ("deps_removed",)


@dataclass(frozen=True)
class Arm:
    """A D7 arm: its name and its core, as const ids in core-token order (None: absent from the view)."""

    name: str
    core: tuple

    @property
    def core_set(self) -> frozenset[int]:
        return frozenset(c for c in self.core if c is not None)

    @property
    def n_core(self) -> int:
        return len(self.core)


@dataclass
class AssembledV5e:
    i: int
    const_id: int
    k: int
    target: list[int]
    proof: list[int]
    premises: list[list[int]]
    premise_role: list[int]
    slot_handle: list[int]
    spans: list[tuple[int, int]]
    #: diagnostics, never shown to the model
    slot_consts: list[int]
    tiers: list[str]
    diag: dict[str, int] = field(default_factory=dict)
    #: the evaluation control this load was built under (`ABLATIONS`), or None
    ablation: str | None = None


@dataclass(frozen=True)
class PlanV5e:
    """One load's decisions before any stream is filled (steps 1-5): the slots in slot order with
    their tiers, and K. A pure function of `(i, seed, epoch, draw)`, as the whole load is."""

    i: int
    seed: int | str
    epoch: int
    draw: str
    const_id: int
    k: int
    slots: tuple[int, ...]
    tiers: tuple[str, ...]
    n_gold: int
    n_distractors: int
    n_context: int
    context_cut: int
    context_unshowable: int
    #: an evaluation control (`ABLATIONS`): which, how many gold slots it removed, how many
    #: replacements it drew, and how many removed gold constants the context would have dealt back
    ablation: str | None = None
    gold_removed: int = 0
    replacements: int = 0
    gold_kept_out_of_context: int = 0
    #: `sym_deep` only: context rows kept from its phase 2 (the rest of `n_context` is phase 1's)
    n_context_deep: int = 0


class Dealt(list):
    """A context as the policy dealt it, with `n_phase1`: how many of its first rows are phase 1's."""

    def __init__(self, rows=(), n_phase1: int | None = None):
        super().__init__(rows)
        self.n_phase1 = len(self) if n_phase1 is None else int(n_phase1)


def k_bucket(n: int, buckets: Sequence[int]) -> int:
    for b in sorted(buckets):
        if n <= b:
            return b
    raise AssemblyError(f"{n} slots exceed the largest K bucket {max(buckets)}")


class V5eAssembler:
    def __init__(self, shard: Shard2, arm: Arm, *, vocab_size: int, self_id: int,
                 pool_rows: Sequence[int] | None = None, H: int = 512, k_max: int = 128,
                 buckets: Sequence[int] = (16, 32, 64, 128), c_max: int = 64, draw: str = "F",
                 strict: bool = True, strata: str = "role_len", cutoff: str = "sym_total",
                 ablation: str | None = None, acknowledged: bool = False, c_total: int | None = None,
                 late_target: bool = True, override: bool = False, core_shown: bool = False):
        import numpy as np
        if ablation is not None:
            if ablation not in ABLATIONS:
                raise AssemblyError(f"ablation {ablation!r}: one of {ABLATIONS}")
            if not acknowledged:
                raise AssemblyError(f"{ablation} needs acknowledged=True: it is the R1 control, and a "
                                    "training run built on it learns to ignore BASE. Ask for it in words.")
            if strict:
                raise AssemblyError(f"{ablation} deletes the gold write set from BASE, which Article 14 "
                                    "forbids: it is an evaluation control (strict=False); the training "
                                    "path assembles with strict=True and cannot build it")
        self.ablation = ablation
        self.s, self.arm, self.V, self.self_id = shard, arm, int(vocab_size), int(self_id)
        self.H, self.k_max, self.buckets, self.c_max, self.draw_how = H, k_max, tuple(buckets), c_max, draw
        self.strict = strict
        if cutoff not in CUTOFFS:
            raise AssemblyError(f"cutoff {cutoff!r}: 'sym_total' (cutoff_v1), 'p5' (target-first, ablation) "
                                "or 'sym_deep' (arm 3)")
        if cutoff == "sym_deep":
            if c_total is None or int(c_total) < c_max:
                raise AssemblyError(f"sym_deep needs c_total >= c_max ({c_max}), got {c_total!r}")
            if not getattr(shard, "has_late", False):
                raise AssemblyError("sym_deep deals each row's late list, and this shard has none "
                                    "(deep/; a view built with [universe] late)")
        elif c_total is not None:
            raise AssemblyError(f"c_total is sym_deep's; cutoff {cutoff!r} takes c_max alone")
        self.cutoff = cutoff
        self.c_total = None if c_total is None else int(c_total)
        self.late_target = bool(late_target)
        # the policy the view was BUILT and measured with (its manifest's spec) is the one it serves:
        # another is refused unless the caller says, in words, that it is measuring another
        vs = ((getattr(shard, "manifest", None) or {}).get("view") or {}).get("spec")
        if vs is not None and not override:
            cu = vs.get("cutoff") or {}
            built = (str(cu.get("policy", "sym_total")), int(cu.get("budget", 64)), cu.get("total"),
                     bool(cu.get("late_target", True)))
            here = (cutoff, int(c_max), self.c_total, self.late_target)
            if built != here:
                raise AssemblyError(f"the view was built with cutoff {built} (policy, budget, total, "
                                    f"late_target) and this assembler deals {here}; pass override=True "
                                    "to measure another policy on it")
        self.core = arm.core_set
        self.core_id = {int(c): self.V + j for j, c in enumerate(arm.core) if c is not None}
        #: [S43h] `core_shown` (`ScmdConfig.core_shown`; `doc/v5e-d7-arms-2026-10-13.md`): `core` keeps
        #: its FILL role — a core constant is a core token wherever it is read or written — while
        #: `hidden`, the set every PRESENTATION decision excludes (gold, distractors, context, the
        #: pool's weights), is empty. A shown core constant is then gold, distractor and context like
        #: any other, and its slot opens with its core token. With nothing hidden the plan is the `none`
        #: arm's plan, load for load. Off, `hidden` is `core` and nothing moves.
        self.core_shown = bool(core_shown)
        self.hidden = frozenset() if self.core_shown else self.core
        self.layout = IdLayout(self.V, arm.n_core, k_max, H)
        self.v_out = self.layout.v_out
        self.ptr_base = self.v_out
        self.idx_base = self.layout.index_base
        self.overflow_id = self.layout.overflow_id
        if k_max > H:
            raise AssemblyError(f"k_max {k_max} > H {H}: a slot would have no handle")
        # the strata match on each slot's length WITHOUT the deep companions (`Shard2.u_len0`; the
        # whole slot on any other view), so arm 3's companions move no distractor draw
        ulen = shard.u_len0()
        if strata not in STRATA:
            raise AssemblyError(f"strata {strata!r}: one of {STRATA}")
        if strata == "role_len":
            self._stratum = {int(c): (int(shard.u_role[j]), length_bucket(int(ulen[j])))
                             for j, c in enumerate(shard.u_ids.tolist())}
        elif strata == "role_family_len":
            # the family folded into the role key, so the length fallback stays within the family
            self._stratum = {int(c): (int(shard.u_role[j]) * 2 + int(shard.u_family[j]),
                                      length_bucket(int(ulen[j])))
                             for j, c in enumerate(shard.u_ids.tolist())}
        else:
            # the length bucket refined by the density of constant mentions, in steps of 0.02 per
            # symbol (median 0.07 on the 4A view): (role, ⌊log₂ len⌋ * 8 + min(7, ⌊50 · holes / len⌋)),
            # so a stratum's members show about as many index tokens per symbol
            hflat, hoff = shard._u["view_holes"]
            nh = np.diff(hoff)
            self._stratum = {int(c): (int(shard.u_role[j]), length_bucket(int(ulen[j])) * 8
                                      + min(7, int(50 * int(nh[j]) / max(1, int(ulen[j])))))
                             for j, c in enumerate(shard.u_ids.tolist())}
        rows = range(len(shard)) if pool_rows is None else pool_rows
        wt: Counter = Counter()
        for i in rows:
            wt.update(int(x) for x in shard.ex("w", int(i)) if int(x) not in self.hidden)
        members = [c for c in wt if c in self._stratum]
        self.pool = DrawPool(members, dict(wt), lambda c: self._stratum[c],
                             type_refs=lambda c: shard.u("trefs", c) if c in shard.u_pos else ())
        self.stats: Counter = Counter()
        # the read fill's lookup, dense over const ids: a core constant's core token (fixed per arm);
        # each load writes its handles in and takes them out again (`_fill_reads`)
        top = max([int(shard.u_ids.max()) if len(shard.u_ids) else 0]
                  + [int(shard._u["view_holes"][0].max()) if len(shard._u["view_holes"][0]) else 0]
                  + [int(shard._ex[k][0].max()) if len(shard._ex[k][0]) else 0
                     for k in ("target_holes", "proof_holes")]
                  + [int(c) for c in self.core_id])
        self._val = np.full(top + 2, -1, dtype=np.int64)
        self._is_core = np.zeros(top + 2, dtype=bool)
        self._shown = np.zeros(top + 2, dtype=bool)
        for c, v in self.core_id.items():
            self._val[c] = v
            self._is_core[c] = True

    # ---- inputs ------------------------------------------------------------------------------
    def d1_of(self, i: int):
        target = int(self.s.const[i])

        def d1(c: int):
            if c == target:
                return [int(x) for x in self.s.ex("d1", i)]
            if c in self.s.u_pos:
                return [int(x) for x in self.s.u("d1", c)]
            return []
        return d1

    def late_of(self, i: int):
        """`late(r)` for example `i`'s load (`cutoff.sym_deep`): the target's from its target stream
        (`deep/late_ex`), a universe row's from its own view (`deep/late_u`), else nothing."""
        target = int(self.s.const[i])

        def late(c: int):
            if c == target:
                return [int(x) for x in self.s.ex_late(i)]
            if c in self.s.u_pos:
                return [int(x) for x in self.s.u_late(c)]
            return []
        return late

    @classmethod
    def from_spec(cls, shard: Shard2, arm: Arm, spec: Any, *, vocab_size: int, self_id: int,
                  **kw: Any) -> "V5eAssembler":
        """An assembler configured by a view spec (`spec2.ViewSpec2`): H, k_max, the K buckets, the
        cutoff (policy, c_max, c_total, late_target) and the draw, each overridable by keyword (a
        model's H and k_max; a probe's draw and strata). Every constructor site goes through here, so
        a spec key cannot be honoured at one and dropped at another."""
        base = dict(H=spec.index_pool, k_max=spec.k_max, buckets=tuple(spec.k_buckets), c_max=spec.c_max,
                    draw=spec.draw, cutoff=spec.cutoff, c_total=getattr(spec, "c_total", None),
                    late_target=bool(getattr(spec, "late_target", True)))
        base.update(kw)
        return cls(shard, arm, vocab_size=vocab_size, self_id=self_id, **base)

    def stratum(self, c: int) -> tuple[int, int]:
        return self._stratum[int(c)]

    def _p5(self, i: int, c_t: int, base: set) -> list[int]:
        """P5@c_max, the target-first ablation (`cutoff.p5`), walked over the type references the
        shard holds (the target's and the universe's). Equations are not walked: a shown definition
        carries them as companions. A row with no slot view cannot be shown, and is counted
        (`context_unshowable`); a universe built for SYM-total@64 holds every D1 row, not P5's deeper
        rows, so a P5 view should extend the universe first."""
        from scmd.data.view.cutoff import p5
        s = self.s

        def trefs(c):
            if c == c_t:
                return [int(x) for x in s.ex("trefs", i)]
            return [int(x) for x in s.u("trefs", c)] if c in s.u_pos else []

        def excluded(c):
            return c in s.u_pos and s.role_of(c) in (RL.INSTANCE, RL.PROJECTION)
        return p5(c_t, base, type_refs=trefs, equations=lambda c: (), excluded=excluded, core=self.hidden,
                  k=self.c_max)

    def context(self, i: int, c_t: int, base: Collection[int], *, seed: int | str = 0,
                epoch: int = 0) -> list[int]:
        """Step 3 of a load, the ONE place the cutoff policy runs: the context rows as the policy
        deals them, before the assembler drops a row with no slot view or cuts past `k_max`. Its
        inputs are the example (for the target's own lists), the target and BASE as an unordered set,
        and the load: never the proof or the write-set (NC-20). `plan` calls it, and the audit's
        NC-20 check calls it again with BASE re-handed as a shuffled set, for every policy. The
        list carries `n_phase1`, how many of its first rows are phase 1's (all of them but under
        `sym_deep`)."""
        base = frozenset(int(x) for x in base)
        if self.cutoff == "sym_total":
            return Dealt(sym_total(c_t, base, d1=self.d1_of(i), core=self.hidden, budget=self.c_max,
                                   seed=derive("v5e/cutoff", seed, epoch, i)))
        if self.cutoff == "sym_deep":
            ctx, n1 = sym_deep(c_t, base, d1=self.d1_of(i), late=self.late_of(i), core=self.hidden,
                               budget=self.c_max, total=self.c_total, seed=derive("v5e/cutoff", seed, epoch, i),
                               seed2=derive("v5e/cutoff2", seed, epoch, i), target_late=self.late_target)
            return Dealt(ctx, n1)
        return Dealt(self._p5(i, c_t, base))

    # ---- one load ----------------------------------------------------------------------------
    def plan(self, i: int, *, seed: int | str = 0, epoch: int = 0, draw: str | None = None) -> PlanV5e:
        """Steps 1-5 of a load: gold, distractors, the context, the slot order and K."""
        s = self.s
        c_t = int(s.const[i])
        w = [int(x) for x in s.ex("w", i)]
        gold = [x for x in w if x not in self.hidden]
        if len(gold) > self.k_max:
            raise AssemblyError(f"example {i}: {len(gold)} gold slots exceed k_max {self.k_max}")
        missing_view = [x for x in gold if x not in s.u_pos]
        if missing_view:
            raise AssemblyError(f"example {i}: gold {missing_view[:3]} has no slot view")
        how = draw or self.draw_how
        rd = random.Random(derive("v5e/distractors", seed, epoch, i))
        dists = self.pool.draw(c_t, gold, rng=rd, how=how, exclude=self.hidden,
                               limit=self.k_max - len(gold))
        dists = [x for x in dists if x in s.u_pos]
        removed = 0
        repl: list[int] = []
        if self.ablation == "deps_removed":
            # each gold slot replaced by a distractor matched to it (its stratum), from the same pool
            # and draw, on a stream of its own so the load's other draws do not move
            rr = random.Random(derive("v5e/deps_removed", seed, epoch, i))
            repl = [x for x in self.pool.draw(c_t, gold, rng=rr, how=how,
                                              exclude=self.hidden | set(dists), limit=len(gold))
                    if x in s.u_pos]
            removed = len(gold)
            gold_removed = frozenset(gold)
            gold = []
        base = set(gold) | set(dists) | set(repl)
        ctx = self.context(i, c_t, base, seed=seed, epoch=epoch)
        n1 = getattr(ctx, "n_phase1", len(ctx))
        phase1 = set(ctx[:n1]) if self.cutoff == "sym_deep" else None
        n_unshowable = sum(1 for x in ctx if x not in s.u_pos)
        ctx = [x for x in ctx if x in s.u_pos and x != c_t]
        n_ctx_gold = 0
        if removed:
            n_ctx_gold = sum(1 for x in ctx if x in gold_removed)
            ctx = [x for x in ctx if x not in gold_removed]
        room = self.k_max - len(base)
        n_cut = max(0, len(ctx) - room)
        if n_cut:
            ctx = ctx[:room]
        n_deep = 0 if phase1 is None else sum(1 for x in ctx if x not in phase1)
        slots = sorted(gold) + sorted(repl) + sorted(dists) + ctx
        tiers = {x: "gold" for x in gold}
        tiers.update({x: "replacement" for x in repl})
        tiers.update({x: "distractor" for x in dists})
        tiers.update({x: "context" for x in ctx})
        random.Random(derive("v5e/perm", seed, epoch, i)).shuffle(slots)
        return PlanV5e(i=int(i), seed=seed, epoch=int(epoch), draw=how, const_id=c_t,
                       k=k_bucket(len(slots), self.buckets), slots=tuple(slots),
                       tiers=tuple(tiers[c] for c in slots), n_gold=len(gold), n_distractors=len(dists),
                       n_context=len(ctx), context_cut=n_cut, context_unshowable=n_unshowable,
                       ablation=self.ablation, gold_removed=removed, replacements=len(repl),
                       gold_kept_out_of_context=n_ctx_gold, n_context_deep=n_deep)

    def k_of(self, i: int, *, seed: int | str = 0, epoch: int = 0, draw: str | None = None) -> int:
        """The load's K bucket: its plan's, with no stream filled."""
        return self.plan(i, seed=seed, epoch=epoch, draw=draw).k

    def _fill_reads(self, i: int, streams: Sequence[tuple[Any, Any]], handle: dict[int, int],
                    slots: Sequence[int], diag: Counter) -> list[list[int]]:
        """Fill every hole of the read streams `(ids, hole consts)` in one pass: a core token, the
        index token `idx_base + π(c)`, or `⟨c⟩` for an overflowed constant (NC-18 counts a shown one)."""
        import numpy as np
        lens = [len(ids) for ids, _ in streams]
        flat = np.concatenate([np.asarray(ids, dtype=np.int64) for ids, _ in streams]) if streams \
            else np.zeros(0, dtype=np.int64)
        hflat = np.concatenate([np.asarray(h, dtype=np.int64) for _, h in streams]) if streams \
            else np.zeros(0, dtype=np.int64)
        is_hole = flat == HOLE_ID
        pos = np.flatnonzero(is_hole)
        if len(pos) != len(hflat):
            raise AssemblyError(f"example {i}: {len(pos)} hole positions for {len(hflat)} holes")
        bounds = np.cumsum([0] + lens)
        before = np.concatenate([[0], np.cumsum(is_hole)])
        per_stream = before[bounds[1:]] - before[bounds[:-1]]
        want = np.array([len(h) for _, h in streams], dtype=np.int64)
        if not np.array_equal(per_stream, want):
            j = int(np.flatnonzero(per_stream != want)[0])
            raise AssemblyError(f"example {i}: {int(per_stream[j])} hole positions for {int(want[j])} holes")
        if len(hflat) and int(hflat.max()) >= len(self._val):
            grow = int(hflat.max()) + 2 - len(self._val)
            self._val = np.concatenate([self._val, np.full(grow, -1, dtype=np.int64)])
            self._is_core = np.concatenate([self._is_core, np.zeros(grow, dtype=bool)])
            self._shown = np.concatenate([self._shown, np.zeros(grow, dtype=bool)])
        hc = np.fromiter(handle.keys(), dtype=np.int64, count=len(handle))
        hv = np.fromiter(handle.values(), dtype=np.int64, count=len(handle))
        sh = np.asarray(slots, dtype=np.int64)
        free = ~self._is_core[hc]                       # a core constant keeps its core token
        self._val[hc[free]] = self.idx_base + hv[free]
        self._shown[sh] = True
        try:
            vals = self._val[hflat]
            core = self._is_core[hflat]
            over = vals < 0
            for key, n in (("core_read", np.count_nonzero(core)), ("index", np.count_nonzero(~core & ~over)),
                           ("overflow", np.count_nonzero(over)),
                           ("anon_on_shown_constant", np.count_nonzero(over & self._shown[hflat]))):
                if n:
                    diag[key] += int(n)
            flat[pos] = np.where(over, self.overflow_id, vals)
        finally:
            self._val[hc[free]] = -1
            self._shown[sh] = False
        return [flat[a:b].tolist() for a, b in zip(bounds[:-1], bounds[1:])]

    def assemble(self, i: int, *, seed: int | str = 0, epoch: int = 0, draw: str | None = None,
                 plan: PlanV5e | None = None) -> AssembledV5e:
        """One load (steps 1-7). With `plan` (from `plan` or a loader's bucketing pass), steps 1-5 are
        not run again; the plan must be this load's."""
        s = self.s
        if plan is None:
            plan = self.plan(i, seed=seed, epoch=epoch, draw=draw)
        elif (plan.i, plan.seed, plan.epoch, plan.draw) != (int(i), seed, int(epoch), draw or self.draw_how):
            raise AssemblyError(f"example {i}: the plan given is load {(plan.i, plan.seed, plan.epoch, plan.draw)}")
        c_t = plan.const_id
        slots = list(plan.slots)
        slot_of = {c: j for j, c in enumerate(slots)}
        t_holes = [int(x) for x in s.ex("target_holes", i)]
        views = [(s.u("view", c), s.u("view_holes", c)) for c in slots]
        in_target = {x for x in t_holes if x not in self.core}
        if views:
            import numpy as np
            vh = np.unique(np.concatenate([np.asarray(h, dtype=np.int64) for _, h in views]))
            others = set(vh.tolist()) - self.core
        else:
            others = set()
        # A shown core constant's slot opens with its core token and carries no handle (−1); off,
        # no slot is core and this is `slots` itself, so the injection's draw is unmoved.
        handled = [c for c in slots if c not in self.core]
        pi = draw_injection(handled, in_target, others, self.H, derive("v5e/pi", seed, epoch, i))
        diag: Counter = Counter()
        filled = self._fill_reads(i, [(s.ex("target", i), t_holes)] + views, pi.handle, slots, diag)
        target, premises = filled[0], filled[1:]
        p_ids = [int(x) for x in s.ex("proof", i)]
        p_holes = [int(x) for x in s.ex("proof_holes", i)]
        pos = [j for j, x in enumerate(p_ids) if x == HOLE_ID]
        if len(pos) != len(p_holes):
            raise AssemblyError(f"example {i}: {len(pos)} proof hole positions for {len(p_holes)} holes")
        for j, c in zip(pos, p_holes):
            if self.ablation == "deps_removed" and c != c_t and c not in self.core_id and c not in slot_of:
                # the gold constant was deleted from BASE: no pointer exists, and the proof stream
                # is not a label here (the control scores the model's own drawn proofs)
                p_ids[j] = self.overflow_id
                diag["gold_removed_in_proof"] += 1
                continue
            if c == c_t:
                p_ids[j] = self.self_id
                diag["self"] += 1
            elif c in self.core_id:
                p_ids[j] = self.core_id[c]
                diag["core_written"] += 1
            elif c in slot_of:
                p_ids[j] = self.ptr_base + slot_of[c]
                diag["pointer"] += 1
            else:
                diag["write_set_missing"] += 1
                if self.strict:
                    raise AssemblyError(f"example {i}: proof writes constant {c}, which is in no slot, "
                                        f"not core and not the target (Article 14)")
                p_ids[j] = self.overflow_id
        sp = s.ex("spans", i)
        spans = [(int(sp[j]), int(sp[j + 1])) for j in range(0, len(sp), 2)]
        shown_or_core = set(slots) | self.core
        diag["out_of_context_indices"] = len({x for x in in_target | others} - shown_or_core)
        diag["context"] = plan.n_context
        diag["context_cut"] = plan.context_cut
        diag["context_unshowable"] = plan.context_unshowable
        if self.cutoff == "sym_deep":
            diag["context_deep"] = plan.n_context_deep
        diag["distractors"] = plan.n_distractors
        diag["gold"] = plan.n_gold
        diag["overflow_consts"] = len(pi.overflow)
        if plan.ablation:
            diag["gold_removed"] = plan.gold_removed
            diag["replacements"] = plan.replacements
            diag["gold_kept_out_of_context"] = plan.gold_kept_out_of_context
        self.stats.update({"examples": 1, "context_cut": plan.context_cut,
                           "examples_with_overflow": int(bool(pi.overflow)),
                           "write_set_missing": diag["write_set_missing"],
                           "anon_on_shown_constant": diag["anon_on_shown_constant"]})
        return AssembledV5e(i=i, const_id=c_t, k=plan.k, target=target, proof=p_ids, premises=premises,
                            premise_role=[s.role_of(c) for c in slots],
                            slot_handle=[-1 if c in self.core else pi.handle[c] for c in slots],
                            spans=spans,
                            slot_consts=list(slots), tiers=list(plan.tiers), diag=dict(diag),
                            ablation=plan.ablation)


@dataclass(frozen=True)
class IdLayout:
    """The model's id space for one arm (design §4; `corpus/v5e` `ScmdConfig`): `[0, V)` tokens,
    `[V, V_out)` core, `[V_out, V_out + k_max)` pointers, `[index_base, index_base + H)` index
    tokens, `overflow_id` = `⟨c⟩`."""

    vocab_size: int
    n_core: int
    k_max: int
    H: int

    @property
    def v_out(self) -> int:
        return self.vocab_size + self.n_core

    @property
    def index_base(self) -> int:
        return self.v_out + self.k_max

    @property
    def overflow_id(self) -> int:
        return self.index_base + self.H


class BatchContractError(ValueError):
    """A batch breaks `corpus/v5e`'s collate contract (`doc/v5e-model-2026-10-04.md` §7)."""


def check_v5e_batch(b: dict[str, Any], lay: IdLayout) -> None:
    """The value rules the model leaves to the collate, checked on the CPU (model note §7):
    - `target` and every slot: ids in `[0, V_out)` or `[index_base, overflow_id]`, no pointer ids;
    - a real slot opens with `index_base + slot_handle`; handles distinct in `[0, H)`, −1 padding —
      or, under [S43h]'s `core_shown`, handle −1 on a real slot that opens with a CORE id;
    - `premise_role` in `[2, 11)` for a real slot, 0 for padding; `premise_len > 0` exactly where real;
    - `proof`: ids in `[0, V_out + K)`, pointers only below the example's real slot count, never an
      index id or `⟨c⟩`."""
    import numpy as np
    tgt, prem, proof = b["target"], b["premise"], b["proof"]
    K = prem.shape[1]
    if K > lay.k_max:
        raise BatchContractError(f"K = {K} exceeds k_max {lay.k_max}")
    real = b["premise_mask"]
    if not np.array_equal(real, b["premise_len"] > 0):
        raise BatchContractError("premise_len > 0 must hold exactly at the real slots")

    def readable(x):
        return (x < lay.v_out) | ((x >= lay.index_base) & (x <= lay.overflow_id))
    if not readable(tgt[b["target_mask"]]).all() or (tgt < 0).any():
        raise BatchContractError("a target id outside [0, V_out) ∪ [index_base, overflow_id]")
    pl = b["premise_len"]
    for r in range(prem.shape[0]):
        n_real = int(real[r].sum())
        if not real[r, :n_real].all():
            raise BatchContractError(f"row {r}: real slots are not a prefix")
        h = b["slot_handle"][r]
        head = prem[r, :n_real, 0]
        core_slot = (h[:n_real] == -1) & (head >= lay.vocab_size) & (head < lay.v_out)
        hh = h[:n_real][~core_slot]
        if (h[n_real:] != -1).any() or ((hh < 0) | (hh >= lay.H)).any() \
                or len(set(hh.tolist())) != len(hh):
            raise BatchContractError(f"row {r}: slot handles must be distinct in [0, H), -1 padding "
                                     "(or -1 on a real slot that opens with a core id)")
        role = b["premise_role"][r]
        if (role[n_real:] != RL.PAD).any() or ((role[:n_real] < RL.THEOREM) | (role[:n_real] >= RL.N_ROLES)).any():
            raise BatchContractError(f"row {r}: premise_role must be in [2, 11) for real slots, 0 for padding")
        for j in range(n_real):
            ids = prem[r, j, :pl[r, j]]
            if not core_slot[j] and ids[0] != lay.index_base + h[j]:
                raise BatchContractError(f"row {r} slot {j}: does not open with its own handle")
            if not readable(ids).all() or (ids < 0).any():
                raise BatchContractError(f"row {r} slot {j}: an id outside [0, V_out) ∪ [index_base, overflow_id]")
            if (prem[r, j, pl[r, j]:] != 0).any():
                raise BatchContractError(f"row {r} slot {j}: padding is not 0")
        if (prem[r, n_real:] != 0).any():
            raise BatchContractError(f"row {r}: a padded slot holds ids")
        p = proof[r][b["proof_mask"][r]]
        if (p < 0).any() or (p >= lay.v_out + n_real).any():
            raise BatchContractError(f"row {r}: a proof id outside [0, V_out + real slots)")


def collate_v5e(batch: Sequence[AssembledV5e], *, pad_id: int = 0, lt: int = 256, ly: int = 384,
                lp: int = 80, k: int | None = None, layout: IdLayout | None = None,
                allow_ablation: str | None = None) -> dict[str, Any]:
    """Pad a batch to `(B, Lt)`, `(B, K, Lp)`, `(B, Ly)` (design §6; model note §7), int64 ids.
    `K` is the batch's bucket (the largest example's, or `k`). Over-long streams are cut and COUNTED,
    never silently: `truncated` counts the batch's cut targets, proofs and slots, and per example
    `target_cut`, `proof_cut` (B,) and `premise_cut` (B, K) mark each stream that was cut, with
    `premise_full_len` (B, K) its length before the cut. The symbols stage refuses no row for
    length, so a view built on it is measured, not trained on. With `layout`, the batch is checked
    against the model's contract (`check_v5e_batch`) and a cut that breaks it raises."""
    import numpy as np
    for a in batch:
        if getattr(a, "ablation", None) is not None and a.ablation != allow_ablation:
            raise BatchContractError(f"example {a.i} was assembled under the evaluation control "
                                     f"{a.ablation!r}; a training batch refuses it (pass "
                                     f"allow_ablation={a.ablation!r} to collate an evaluation batch)")
    n = len(batch)
    K = k if k is not None else max(a.k for a in batch)
    target = np.full((n, lt), pad_id, dtype=np.int64)
    proof = np.full((n, ly), pad_id, dtype=np.int64)
    prem = np.full((n, K, lp), pad_id, dtype=np.int64)
    prem_len = np.zeros((n, K), dtype=np.int64)
    prem_mask = np.zeros((n, K), dtype=bool)
    role = np.full((n, K), RL.PAD, dtype=np.int64)
    handle = np.full((n, K), -1, dtype=np.int64)
    tmask = np.zeros((n, lt), dtype=bool)
    pmask = np.zeros((n, ly), dtype=bool)
    ks = np.zeros((n,), dtype=np.int64)
    t_cut = np.zeros((n,), dtype=bool)
    p_cut = np.zeros((n,), dtype=bool)
    s_cut = np.zeros((n, K), dtype=bool)
    s_full = np.zeros((n, K), dtype=np.int64)
    cut: Counter = Counter()
    for b, a in enumerate(batch):
        if len(a.premises) > K:
            raise AssemblyError(f"example {a.i}: {len(a.premises)} slots in a batch padded to K = {K}")
        a_proof = a.proof
        if getattr(a, "ablation", None) == "deps_removed":
            # the control's gold proof points at slots that were deleted: it is no label, and the
            # batch carries no proof (all pad, mask off); the control scores the model's own draws
            a_proof = []
            cut["proof_withheld_by_ablation"] += 1
        t, p = a.target[:lt], a_proof[:ly]
        cut["target"] += len(a.target) > lt
        cut["proof"] += len(a_proof) > ly
        t_cut[b], p_cut[b] = len(a.target) > lt, len(a_proof) > ly
        target[b, :len(t)] = t
        tmask[b, :len(t)] = True
        proof[b, :len(p)] = p
        pmask[b, :len(p)] = True
        ks[b] = a.k
        for j, toks in enumerate(a.premises):
            cut["slot"] += len(toks) > lp
            s_cut[b, j] = len(toks) > lp
            s_full[b, j] = len(toks)
            toks = toks[:lp]
            prem[b, j, :len(toks)] = toks
            prem_len[b, j] = len(toks)
            prem_mask[b, j] = True
            role[b, j] = a.premise_role[j]
            handle[b, j] = a.slot_handle[j]
    out = {"target": target, "target_mask": tmask, "proof": proof, "proof_mask": pmask,
           "premise": prem, "premise_len": prem_len, "premise_mask": prem_mask,
           "premise_role": role, "slot_handle": handle, "k": ks,
           "target_cut": t_cut, "proof_cut": p_cut, "premise_cut": s_cut, "premise_full_len": s_full,
           "spans": [[(s, e) for s, e in a.spans if e <= ly] for a in batch], "truncated": dict(cut)}
    if layout is not None:
        check_v5e_batch(out, layout)
    return out


def torch_collate_v5e(batch: Sequence[AssembledV5e], **kw: Any) -> dict[str, Any]:
    """`collate_v5e` with the arrays handed to torch (ids int64, masks bool); `spans` and
    `truncated` pass through as they are."""
    import torch
    out = collate_v5e(batch, **kw)
    return {k: (torch.from_numpy(v) if hasattr(v, "dtype") else v) for k, v in out.items()}
