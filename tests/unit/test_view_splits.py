"""The v5d view's splits, as ruled on 2026-10-01 (A4): families held out whole, a rarity draw for
novel premises, alpha-classes kept together, frozen populations test-side, all keyed by const_id."""
from __future__ import annotations

import random

from scmd.data.view.splits import SPLITS, assign, audit, family_of, rank_test_p


def test_a_solution_and_its_shim_are_one_family():
    assert family_of("P2M.Sol.S_ModularCurve_foo") == family_of("Theorems.Thm_ModularCurve_foo")
    assert family_of("Mathlib.Algebra.Group.Basic") == "mod:Mathlib.Algebra.Group.Basic"
    assert family_of("Definitions.Def_X") != family_of("P2M.Sol.S_X")


def _rows(n_fam=200, per=5, seed=0):
    rng = random.Random(seed)
    rows, c = [], 0
    for f in range(n_fam):
        mod = f"P2M.Sol.S_T{f}" if f % 2 else f"Mathlib.M{f}"
        for _ in range(per):
            gold = rng.sample(range(10_000, 10_400), 3)
            rows.append({"c": c, "module": mod, "name": f"N{c}", "gold": gold,
                         "gold_roles": ["premise"] * 3, "gold_names": [f"Lemma{g}" for g in gold],
                         "stmt_key": c.to_bytes(4, "little"), "exact_key": c.to_bytes(4, "little")})
            c += 1
    return rows


def test_families_are_held_out_whole_and_novel_premises_never_train():
    rows = _rows()
    s = assign(rows, seed=7)
    side = {int(k): v for k, v in s["assignment_by_id"].items()}
    by_fam = {}
    for r in rows:
        by_fam.setdefault(family_of(r["module"]), set()).add(side[r["c"]]["file"])
    assert all(len(v) == 1 for v in by_fam.values())               # no family straddles
    assert s["stats"]["n_held_families"] == 10                       # ceil(5% of 200)
    held = set(s["held_out_premises"])
    assert s["stats"]["test_rows"]["novel_premises"] >= 0.05 * len(rows)
    for r in rows:
        if side[r["c"]]["novel_premises"] == "train":
            assert not held & set(r["gold"])                         # a held-out premise never trains


def test_alpha_classes_and_frozen_populations_go_test_side_together():
    rows = _rows(n_fam=40)
    rows[1]["stmt_key"] = rows[0]["stmt_key"]                        # an alpha-equal pair
    rows[50]["module"], rows[50]["name"] = "Mathlib.Frozen", "Frozen.thm"
    rows[51]["stmt_key"] = rows[50]["stmt_key"]                     # a rename of the frozen row
    s = assign(rows, seed=3, frozen_names=["Frozen.thm"])
    side = {int(k): v for k, v in s["assignment_by_id"].items()}
    for sp in SPLITS:
        assert side[0][sp] == side[1][sp]
        assert side[50][sp] == side[51][sp] == "test"
    a = audit(rows, s, ["Frozen.thm"])
    assert a["frozen_eval_population_leak"] == 0 and a["cross_split_exact_twins"] == 0


def test_the_rank_test_tells_a_lexicographic_slice_from_a_seeded_draw():
    names = sorted(f"Lemma{i:05d}" for i in range(2000))
    assert rank_test_p(names[:100], names[100:]) < 1e-6                # an A-E style slice
    rng = random.Random(0)
    held = set(rng.sample(names, 100))
    assert rank_test_p(sorted(held), [n for n in names if n not in held]) > 0.01
    s = assign(_rows(), seed=11)
    assert s["stats"]["novel_premises_lexicographic_p"] > 0.01
