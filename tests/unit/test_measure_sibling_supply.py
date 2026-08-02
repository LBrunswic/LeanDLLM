"""GAP-M2-012's ceilings, pinned against a corpus small enough to count by hand.

`tools/measure/sibling_supply.py` is the evidence for the gap's central claim — that the `sibling`
tier cannot be filled under ANY legal reading of §7.1's "same file / same namespace", so
`[S8b].mixture_realised_maxdev` fired on the corpus rather than on the sampler. That claim is one
arithmetic step (`min(want, |eligible|)` summed over the corpus) and the step has a failure mode
this suite exists to exclude: an OPTIMISTIC ceiling. Modelling the repaired lookup as
`max(file, current)` rather than as the rule it would really be overstates it by 0.011, which was
caught here rather than in the ledger.

The two structural facts are pinned separately, because they are what the gap is about and each is
hand-derivable on six premises:

  * the shipped rule loses the target's FILE whenever no theorem cites the target, and
  * repairing that is NOT monotone — a target whose file clears `MIN_SIBLING_POOL` then uses the
    file where today it reaches the larger namespace by accident.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

from scmd.common.schemas import CURRICULUM_END, K_CHOICES
from scmd.common.rng import example_seed, python_random
from scmd.data.assemble import choose_k
from scmd.data.distractors import MIN_SIBLING_POOL, PremisePools, tier_counts

REPO = Path(__file__).resolve().parents[2]


def _tool():
    """Import the tool by path — `tools/` is not a package and must not become one."""
    spec = importlib.util.spec_from_file_location(
        "sibling_supply", REPO / "tools" / "measure" / "sibling_supply.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


TOOL = _tool()

#: One namespace `N`, two files. `N.big_*` is a six-premise file; `N.thin` is a one-premise file.
#: Every one of them is in the premise universe, so all are drawable.
UNIVERSE = {f"N.big_{i}": "Mod.Big" for i in range(6)} | {"N.thin": "Mod.Thin"}


def _want(decl: str, gold: list[str], i: int) -> tuple[int, int]:
    """`(distractor slots, sibling slots)` the assembler would ask for, at seed 0 epoch 0."""
    k = choose_k(0, 0, i)
    if len(gold) > k:
        k = min(c for c in K_CHOICES if c >= len(gold))
    n = k - len(gold)
    return n, tier_counts(n, CURRICULUM_END, python_random(example_seed(0, 0, i)))["sibling"]


def test_the_ceiling_is_capped_by_the_demand_not_just_by_the_pool():
    """`min(want, eligible)` — a rich pool cannot bank credit against a thin example elsewhere.

    The target IS a premise here, so every rule sees the same file and the three agree. What is
    checked is that the ceiling never exceeds the demand, which is what makes it a ceiling on the
    MIXTURE rather than a count of available names.
    """
    pools = PremisePools.build(UNIVERSE)
    decls = ["N.big_0"]
    n, want = _want("N.big_0", [], 0)
    out = TOOL.ceilings(decls, pools=pools, target_module={"N.big_0": "Mod.Big"},
                        deps_by_decl={})
    # five siblings remain in `Mod.Big` once the target itself is banned
    assert out["n_distractor_slots"] == n
    assert out["ceiling_frac"]["cur"] == round(min(want, 5) / n, 6)
    assert out["want_sibling_frac"] == round(want / n, 6)


def test_a_target_no_theorem_cites_loses_its_file_under_the_shipped_rule():
    """The defect GAP-M2-012 names: 108,165 of corpus_v2's 192,836 targets are in this position.

    `T` is declared in `Mod.Big` but is not a premise, so `PremisePools.module_of` — keyed by the
    premise universe — has no entry for it. The shipped rule looks up `""`, gets nothing, and falls
    back to the namespace; the repaired rule reads `Mod.Big` from S2's records and gets the file.
    Here the namespace is a superset, so the two ceilings coincide and only the SOURCE differs —
    which is precisely why the defect is invisible in the mixture until the namespace is thin.
    """
    pools = PremisePools.build(UNIVERSE)
    assert "N.T" not in pools.module_of
    assert pools.siblings_of("N.T") == pools.by_namespace["N"]      # namespace, not the file
    # with the target's real module known, the file is reachable and is what the rule returns
    assert len(pools.by_module["Mod.Big"]) >= MIN_SIBLING_POOL


def test_repairing_the_lookup_is_not_monotone():
    """50,046 of corpus_v2's examples would get a SMALLER pool, and this is the mechanism.

    `Mod.Big` has exactly six premises and clears `MIN_SIBLING_POOL`, so a target declared there
    draws from the file. Today, being uncited, it draws from namespace `N` — which also holds
    `N.thin` from the other file. The repair therefore REMOVES `N.thin` from this target's reach.
    A change that only ever added would need no decision at P4's entry; this one does.
    """
    pools = PremisePools.build(UNIVERSE)
    banned: set[str] = set()
    cur = TOOL._eligible(pools.siblings_of("N.T"), banned)               # namespace: 7
    fix_pool = pools.by_module["Mod.Big"]
    fix = TOOL._eligible(fix_pool, banned)                               # file: 6
    union = TOOL._eligible(set(fix_pool) | set(pools.by_namespace["N"]), banned)
    assert fix < cur, "the file must be able to be thinner than the namespace it replaces"
    assert union >= cur >= fix
    assert (cur, fix, union) == (7, 6, 7)


@pytest.mark.parametrize("rule", ["cur", "fix", "union"])
def test_every_rule_reports_a_floor_that_is_demand_minus_ceiling(rule):
    """The ledger's `maxdev_floor` column. It is a FLOOR on the gate's deviation, not the
    deviation: the realised draw sits below every ceiling here, because `retrieval_hard` is taken
    first and its names are banned before the sibling tier is filled."""
    pools = PremisePools.build(UNIVERSE)
    out = TOOL.ceilings(["N.big_0", "N.thin"], pools=pools,
                        target_module={"N.big_0": "Mod.Big", "N.thin": "Mod.Thin"},
                        deps_by_decl={})
    assert out["maxdev_floor"][rule] == round(
        out["want_sibling_frac"] - out["ceiling_frac"][rule], 6)
    assert out["ceiling_frac"][rule] <= out["want_sibling_frac"]
