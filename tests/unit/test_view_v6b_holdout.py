"""The v6b encode view's held-out split, design A (`doc/v6b-holdout-2026-10-24.md`, pre-registered
before this file): init / std / ns_euler held out by WHOLE MODULE in v5e's seeded family-hash order,
counted over the view's rows; mathlib holds out v5e's held families and every row citing one of its
held premises as `held` (held out of training, evaluated nowhere) while evaluating only the carried
names; p2m carries S0's families; the twin rule keeps every module-drawn population exactly the
drawn modules' rows. And the S0 assignment, its restriction, audit and fixture are byte-identical to
`47b70ba`'s, so every view built before reads exactly as before.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from scmd.common.schemas import V6_SLICES
from scmd.data.view import splits2 as S
from scmd.data.view.splits import family_of

REPO = Path(__file__).resolve().parents[2]
SEED = 20261019
SIZES = {"ns_euler": 6, "init": 10, "std": 8}


def _sha(o) -> str:
    return hashlib.sha256(json.dumps(o, sort_keys=True).encode()).hexdigest()


# ══ S0 is untouched (golden shas computed at 47b70ba, before WP-O touched splits2) ════════════════
def _rows_s0(n_per=60, n_fam=6):
    rows, c = [], 0
    mods = {"mathlib": [f"Mathlib.M{i}" for i in range(n_fam)],
            "p2m": [f"P2M.Sol.S_F{i}_part{j}" for i in range(n_fam) for j in range(2)],
            "ns_euler": ["NavierStokes", "Euler", "NavierStokes.A", "Euler.B"],
            "init": ["Init.P", "Init.Q"], "std": ["Std.R"], None: ["Definitions.Def_X"]}
    for _sl, ms in mods.items():
        for i in range(n_per):
            rows.append({"c": c, "module": ms[i % len(ms)], "name": f"N{c}", "alpha": f"a{c}",
                         "uid": f"u{c:04d}", "proof_key": f"k{c}"})
            c += 1
    return rows


def test_the_s0_assignment_restriction_audit_and_fixture_are_byte_identical_to_47b70ba():
    """The pins were computed with `scmd/data/view/splits2.py` at 47b70ba
    (`/data/scmd/scratch/v6/wp-o/scripts/p5_golden.py`): an α-closure twin, a no-slice drop, a
    restriction, an admitted newcomer twin and the population fixture. Any change to S0's output —
    the v6a view's — turns this red."""
    rows = _rows_s0()
    doc0 = S.assign_slices(rows, seed=SEED, sizes={"p2m": 20, "ns_euler": 10, "init": 15, "std": 7})
    i0, s0, p0 = (doc0["slices"][k]["const_ids"][0] for k in ("init", "std", "p2m"))
    p_other = next(r["c"] for r in rows if r["module"].startswith("P2M.")
                   and doc0["assignment_by_id"][str(r["c"])]["p2m"] == "train")
    rows[3]["alpha"] = rows[i0]["alpha"]
    rows[330]["alpha"] = rows[s0]["alpha"]
    rows[p_other]["alpha"] = rows[p0]["alpha"]
    carry = [{"key": "N0", "decl_uid": "u0000", "alpha": "a0"}, {"key": "N5", "decl_uid": "x", "alpha": "y"},
             {"key": "Gone", "decl_uid": "", "alpha": ""}]
    doc = S.assign_slices(rows, seed=SEED, carry=carry, sizes={"p2m": 20, "ns_euler": 10, "init": 15, "std": 7})
    assert doc["stats"]["closed_by_alpha_class"] == 2 and doc["stats"]["dropped_for_no_slice_twin"] == 1
    assert _sha(doc) == "735a00c0b383c986e91819988eeaa412cdfe3943980b9fca4b9c5f7c453f37b3"
    r = S.restrict(doc, rows[::3], source="ref")
    assert _sha(r) == "0d40f0ab9e017c43b9a72ffb02fdf41f73fc2c4c3d5ffa010efc9c59f7a886e2"
    newc = [dict(rows[i0], c=9000, name="NEW"), dict(rows[10], c=9001, name="NEW2", alpha="fresh")]
    r2 = S.restrict(doc, rows + newc, source="ref", admit_missing=True)
    assert _sha(r2) == "dc6476c28d7ff83e77194d25551fe78df217e6c1ded1fe434a23ded630e83c29"
    man = {"view": {"view_id": "v" * 64, "database_id": "d" * 64}, "stage": "encode", "tokenizer": {"tokenizer_id": "t"}}
    assert _sha(S.population_fixture(r, man, splits_sha256="s" * 64)) == \
        "07571f65a590f146161ad160d87ed87f00406c79623b089ef9253bdbf289b306"
    assert S.audit(rows, doc) == {"v5e.alpha_dups_within_train": 0, "v5e.cross_split_alpha_twins": 0,
                                  "v5e.novel_premises_auc_deviation": None, "novel_premises_auc": None}
    assert doc["format"] == S.FORMAT_SLICES and "design" not in doc


# ══ design A ═════════════════════════════════════════════════════════════════════════════════════
#: module -> rows: mathlib's A1 is a v5e held family; init/std/ns_euler modules of unequal sizes so
#: a whole-module draw overshoots its target by a module's worth
MODULES = {
    "Mathlib.A0": 6, "Mathlib.A1": 5, "Mathlib.A2": 5, "Mathlib.A3": 4,
    "P2M.Sol.S_F0": 4, "P2M.Sol.S_F1": 3, "P2M.Sol.S_F2": 3, "P2M.Sol.S_F3": 2,
    "NavierStokes.N0": 3, "NavierStokes.N1": 2, "Euler.E0": 4, "Euler.E1": 2,
    "Init.I0": 4, "Init.I1": 3, "Init.I2": 5, "Init.I3": 2, "Init.I4": 6, "Init.I5": 3,
    "Std.S0": 5, "Std.S1": 3, "Std.S2": 4, "Std.S3": 6,
    "Definitions.D0": 4,
}
HELD_FAMILY = "mod:Mathlib.A1"
HELD_PREMISE = "Mathlib.secret_lemma"


def _rows_a():
    rows, c = [], 0
    for m, n in MODULES.items():
        for _ in range(n):
            rows.append({"c": c, "module": m, "name": f"N{c}", "alpha": f"a{c}", "uid": f"u{c:04d}",
                         "proof_key": f"k{c}", "w_names": [f"P{c % 7}"]})
            c += 1
    return rows


def _by_module(rows, m):
    return [r for r in rows if r["module"] == m]


def _assign(rows, **kw):
    args = dict(seed=SEED, carry=(), p2m_families=("flt:F1",), module_sizes=SIZES,
                held_families=(HELD_FAMILY,), held_premise_names=(HELD_PREMISE,))
    args.update(kw)
    return S.assign_slices_a(rows, **args)


def _side(doc):
    return {int(c): s for c, s in doc["assignment_by_id"].items()}


def _expected_modules(rows, sl, target, seed=SEED, count=None):
    mods = sorted({r["module"] for r in rows if S.slice_of(r["module"]) == sl
                   and (count is None or r["c"] in count)})
    mods.sort(key=lambda m: (S._h(seed, "file:" + family_of(m)), family_of(m)))
    take, n = [], 0
    for m in mods:
        if n >= target:
            break
        take.append(m)
        n += sum(1 for r in rows if r["module"] == m and (count is None or r["c"] in count))
    return take


def test_module_slices_take_whole_modules_in_v5es_family_hash_order_until_the_target():
    rows = _rows_a()
    doc = _assign(rows)
    side = _side(doc)
    assert doc["format"] == S.FORMAT_SLICES_HELD and doc["design"] == "A" and doc["splits"] == list(V6_SLICES)
    for sl, target in SIZES.items():
        want = _expected_modules(rows, sl, target)
        assert doc["held_out"]["modules"][sl] == want, sl
        assert S.module_order([r["module"] for r in rows if S.slice_of(r["module"]) == sl], SEED)[:len(want)] == want
        test = {r["c"] for r in rows if side[r["c"]][sl] == "test"}
        assert test == {r["c"] for m in want for r in _by_module(rows, m)}, sl
        n = len(test)
        assert n >= target and n - len(_by_module(rows, want[-1])) < target, "stops at the first module past the target"
        assert doc["slices"][sl]["n"] == n and doc["slices"][sl]["modules_taken"] == want
    assert doc["stats"]["same_module_train_siblings"] == 0


def test_the_draw_counts_the_count_population_and_holds_every_candidate_of_a_taken_module():
    rows = _rows_a()
    count = {r["c"] for r in rows if r["c"] % 2 == 0}        # the view emitted half the candidates
    doc = _assign(rows, count_ids=count)
    side = _side(doc)
    for sl, target in SIZES.items():
        want = _expected_modules(rows, sl, target, count=count)
        assert doc["held_out"]["modules"][sl] == want
        assert all(side[r["c"]][sl] == "test" for m in want for r in _by_module(rows, m))
    assert doc["stats"]["count_over"]["n"] == len(count)


def test_design_a_consumes_no_generator_and_its_seed_moves_the_module_order():
    rows = _rows_a()
    a, b = _assign(rows), _assign(rows)
    assert a["assignment_by_id"] == b["assignment_by_id"]
    seeds = {tuple(_assign(rows, seed=SEED + k)["held_out"]["modules"]["init"]) for k in range(6)}
    assert len(seeds) > 1


def test_p2m_is_the_carried_families_and_an_absent_family_is_reported():
    rows = _rows_a()
    doc = _assign(rows, p2m_families=("flt:F1", "flt:F3", "flt:Nowhere"))
    side = _side(doc)
    p2m_test = {r["c"] for r in rows if side[r["c"]]["p2m"] == "test"}
    assert p2m_test == {r["c"] for r in rows if family_of(r["module"]) in ("flt:F1", "flt:F3")}
    assert doc["held_out"]["p2m_families"] == ["flt:F1", "flt:F3", "flt:Nowhere"]
    assert doc["held_out"]["p2m_families_absent"] == ["flt:Nowhere"]


def test_mathlib_holds_v5es_families_and_premise_citers_as_held_and_evaluates_the_carried_names_only():
    rows = _rows_a()
    a1 = _by_module(rows, "Mathlib.A1")
    carried = _by_module(rows, "Mathlib.A0")[0]
    in_held_family_and_carried = a1[0]
    citers = [_by_module(rows, "Mathlib.A2")[0], _by_module(rows, "P2M.Sol.S_F2")[0],
              _by_module(rows, "Definitions.D0")[0], _by_module(rows, "Euler.E1")[0]]
    for r in citers:
        r["w_names"] = ["P1", HELD_PREMISE]
    carry = [{"key": carried["name"], "decl_uid": carried["uid"], "alpha": carried["alpha"]},
             {"key": in_held_family_and_carried["name"], "decl_uid": "", "alpha": ""}]
    doc = _assign(rows, carry=carry)
    side = _side(doc)
    assert doc["slices"]["mathlib"]["const_ids"] == sorted([carried["c"], in_held_family_and_carried["c"]])
    assert side[in_held_family_and_carried["c"]]["mathlib"] == "test", "evaluated wins over held"
    drawn = {r["c"] for r in citers if "test" in side[r["c"]].values()}    # a citer in a drawn module stays evaluated
    held = [r["c"] for r in a1[1:] + citers if r["c"] not in drawn]
    assert len(held) >= len(a1) - 1 + 3
    for c in held:
        assert set(side[c].values()) == {"held"}, c                   # held in EVERY slice, own or none
    for sl in V6_SLICES:
        assert not set(held) & set(doc["slices"][sl]["const_ids"]), sl
    st = doc["stats"]
    assert st["held_by_reason"]["v5e_family"] == len(a1) - 1
    assert st["held_by_own_slice"]["none"] >= 1 and st["held_rows"] == sum(st["held_by_own_slice"].values())
    assert st["train_rows"] == sum(1 for v in side.values() if all(x == "train" for x in v.values()))
    assert st["train_rows"] + st["held_rows"] + sum(st["test_rows"].values()) == len(rows)
    assert st["held_premise_gold_in_train"] == 0
    assert doc["held_out_premise_names"] == [HELD_PREMISE]


def _twin(rows, a, b):
    b["alpha"] = a["alpha"]


def test_the_twin_rule_keeps_module_populations_the_drawn_modules_and_s0s_closure_for_row_unit_slices():
    rows = _rows_a()
    base = _assign(rows)
    side0 = _side(base)
    init_mod = base["held_out"]["modules"]["init"][0]
    std_mod = base["held_out"]["modules"]["std"][0]
    init_free = [r for r in rows if r["module"].startswith("Init.") and side0[r["c"]]["init"] == "train"]
    std_free = [r for r in rows if r["module"].startswith("Std.") and side0[r["c"]]["std"] == "train"]
    carried = _by_module(rows, "Mathlib.A0")[0]
    ml_twin, ml_twin2 = _by_module(rows, "Mathlib.A3")[:2]
    held_row = _by_module(rows, "Mathlib.A1")[0]
    p2m_row = _by_module(rows, "P2M.Sol.S_F1")[0]
    defs = _by_module(rows, "Definitions.D0")
    _twin(rows, carried, ml_twin)                    # a: carried mathlib -> mathlib twin: test (S0's closure)
    _twin(rows, carried, init_free[0])               # b: carried mathlib -> init twin: held
    _twin(rows, _by_module(rows, init_mod)[0], ml_twin2)   # c: drawn init row -> mathlib twin: held
    _twin(rows, held_row, std_free[0])               # d: a held row -> std twin: held
    _twin(rows, p2m_row, defs[0])                    # e: p2m family row + no-slice twin, no H: S0's drop
    _twin(rows, _by_module(rows, std_mod)[0], defs[1])     # f: drawn std row + no-slice twin: held, no drop
    _twin(rows, _by_module(rows, "Mathlib.A1")[1], defs[2])   # g: a held row + no-slice twin: held
    carry = [{"key": carried["name"], "decl_uid": carried["uid"], "alpha": carried["alpha"]}]
    doc = _assign(rows, carry=carry)
    side = _side(doc)
    assert side[ml_twin["c"]]["mathlib"] == "test" and ml_twin["c"] in doc["slices"]["mathlib"]["const_ids"]
    assert set(side[init_free[0]["c"]].values()) == {"held"}
    assert set(side[ml_twin2["c"]].values()) == {"held"}
    assert set(side[std_free[0]["c"]].values()) == {"held"}
    assert all(v == "train" for v in side[p2m_row["c"]].values()), "S0's drop: the class trains"
    assert all(v == "train" for v in side[defs[0]["c"]].values())
    assert set(side[defs[1]["c"]].values()) == {"held"} and side[_by_module(rows, std_mod)[0]["c"]]["std"] == "test"
    assert set(side[defs[2]["c"]].values()) == {"held"}
    sl = doc["slices"]
    assert sl["mathlib"]["closed_by_alpha_class"] == 1 and sl["p2m"]["dropped_for_no_slice_twin"] == 1
    assert doc["stats"]["held_by_alpha_class"] == 5
    for s in ("init", "std", "ns_euler"):
        assert set(sl[s]["const_ids"]) == {r["c"] for m in doc["held_out"]["modules"][s] for r in _by_module(rows, m)}
    st = doc["stats"]
    assert st["cross_split_alpha_twins"] == 0 and st["test_outside_own_slice"] == 0
    assert st["same_module_train_siblings"] == 0 and st["held_premise_gold_in_train"] == 0


def test_restrict_keeps_held_sides_recounts_and_holds_a_newcomer_of_a_held_module_premise_or_twin():
    rows = _rows_a()
    doc = _assign(rows)
    side = _side(doc)
    sub = rows[::2]
    got = S.restrict(doc, sub, source="db")
    assert got["format"] == S.FORMAT_SLICES_HELD and got["design"] == "A"
    assert all(got["assignment_by_id"][str(r["c"])] == side[r["c"]] for r in sub)
    st = got["stats"]
    assert st["held_rows"] == sum(1 for r in sub if set(side[r["c"]].values()) == {"held"})
    assert st["train_rows"] + st["held_rows"] + sum(st["test_rows"].values()) == len(sub)
    held_mod = doc["held_out"]["modules"]["init"][0]
    held_row = next(r for r in rows if set(side[r["c"]].values()) == {"held"})
    new = [{"c": 9000, "module": held_mod, "name": "X0", "alpha": "fresh0", "uid": "", "w_names": []},
           {"c": 9001, "module": "Mathlib.A3", "name": "X1", "alpha": "fresh1", "uid": "", "w_names": [HELD_PREMISE]},
           {"c": 9002, "module": "Std.S1", "name": "X2", "alpha": held_row["alpha"], "uid": "", "w_names": []},
           {"c": 9003, "module": "Definitions.D0", "name": "X3", "alpha": held_row["alpha"], "uid": "", "w_names": []},
           {"c": 9004, "module": "Mathlib.A3", "name": "X4", "alpha": "fresh4", "uid": "", "w_names": ["P1"]}]
    got2 = S.restrict(doc, rows + new, source="db", admit_missing=True)
    s2 = got2["assignment_by_id"]
    for c in (9000, 9001, 9002, 9003):
        assert set(s2[str(c)].values()) == {"held"}, c
    assert all(v == "train" for v in s2["9004"].values())
    assert got2["stats"]["missing_held"] == 4 and got2["stats"]["admitted_missing"] == 1
    assert S.audit(rows + new, got2)["v5e.cross_split_alpha_twins"] == 0


def test_audit_reads_a_held_row_as_held_out_and_recounts_the_design_a_guards():
    rows = _rows_a()
    cit = _by_module(rows, "Mathlib.A2")[0]
    cit["w_names"] = [HELD_PREMISE]
    doc = _assign(rows)
    a = S.audit(rows, doc)
    assert a["v5e.cross_split_alpha_twins"] == 0 and a["v6b.held_premise_gold_in_train"] == 0
    assert a["v6b.same_module_train_siblings"] == 0
    bad = json.loads(json.dumps(doc))
    held_row = next(r for r in rows if set(_side(doc)[r["c"]].values()) == {"held"} and r is not cit)
    twin = next(r for r in rows if all(v == "train" for v in _side(doc)[r["c"]].values()))
    twin2 = dict(twin, alpha=held_row["alpha"])
    rows2 = [twin2 if r is twin else r for r in rows]
    assert S.audit(rows2, bad)["v5e.cross_split_alpha_twins"] == 1
    bad["assignment_by_id"][str(cit["c"])] = {s: "train" for s in V6_SLICES}
    assert S.audit(rows, bad)["v6b.held_premise_gold_in_train"] == 1
    m = doc["held_out"]["modules"]["init"][0]
    bad["assignment_by_id"][str(_by_module(rows, m)[0]["c"])] = {s: "train" for s in V6_SLICES}
    assert S.audit(rows, bad)["v6b.same_module_train_siblings"] >= 1


def test_the_population_fixture_lists_evaluated_rows_only():
    rows = _rows_a()
    doc = _assign(rows)
    side = _side(doc)
    man = {"view": {"view_id": "v" * 64, "database_id": "d" * 64}, "stage": "encode", "tokenizer": {"tokenizer_id": "t"}}
    fx = S.population_fixture(doc, man, splits_sha256="s" * 64)
    held = {c for c, v in side.items() if set(v.values()) == {"held"}}
    assert held
    for sl in V6_SLICES:
        e = fx["populations"][sl]
        assert set(e["const_ids"]) == {c for c, v in side.items() if v[sl] == "test"}
        assert not set(e["const_ids"]) & held
    assert fx["design"] == "A"


def test_design_a_params_validate_the_splits_table():
    sp = {"scheme": "slices", "design": "A", "seed": SEED, "p2m_families": ["flt:X"], "v5e_view_id": "5" * 64}
    p = S.design_a_params(sp)
    assert p["module_sizes"] == {"ns_euler": 250, "init": 1000, "std": 1000} == S.MODULE_SIZES_A
    assert p["p2m_families"] == ("flt:X",) and p["seed"] == SEED and p["v5e_view_id"] == "5" * 64
    assert S.design_a_params({**sp, "init": 500})["module_sizes"]["init"] == 500
    for bad, needle in (({"p2m": 500}, "p2m is carried"), ({"p2m_families": []}, "p2m_families"),
                        ({"v5e_view_id": "x"}, "v5e_view_id"), ({"design": "B"}, "design"),
                        ({"std": 0}, "std")):
        with pytest.raises(ValueError, match=needle):
            S.design_a_params({**sp, **bad})


def test_the_committed_v6b_spec_is_design_a_on_the_v6b_release_and_the_v6a_spec_is_unchanged():
    import tomllib
    from scmd.data.view.spec2 import ViewSpec2

    b = ViewSpec2.load(REPO / "config/views/v6b-ml-cst2k-encode.toml")
    a = ViewSpec2.load(REPO / "config/views/v6a-ml-cst2k-encode.toml")
    assert b.database_id == "2a5b22d52b99f0dadc4458cf4f33143cab55ffb7ea58bf360c96de3c8df7003a"
    assert b.name == "v6b-ml-cst2k-encode" and b.tokenizer_artifact == a.tokenizer_artifact == "scmd/tok/artifacts/cst2k_v6"
    p = S.design_a_params(b.splits)
    assert p["v5e_view_id"] == "545a1e673ea1b6fbf3cba6a522b9341627db8cf2fd2f6f44d4f4c518377b38b3"
    assert len(p["p2m_families"]) == 38 and len(set(p["p2m_families"])) == 38
    assert p["module_sizes"] == S.MODULE_SIZES_A and p["seed"] == SEED
    exc = b.splits["tokenizer_fit_exception"]
    assert "2,339" in exc["note"] and exc["v6b_holdout_measured_rows"] == 2339, "a provenance number, not the build's count"
    assert exc["tokenizer_id"].startswith("1fe53b24") and exc["fit_split_sha256"].startswith("23dcf7bf")
    # everything but the view's name, database and [splits] is the v6a encode spec's
    ra = tomllib.loads((REPO / "config/views/v6a-ml-cst2k-encode.toml").read_text())
    rb = tomllib.loads((REPO / "config/views/v6b-ml-cst2k-encode.toml").read_text())
    for t in set(ra) | set(rb):
        if t not in ("view", "splits"):
            assert ra.get(t) == rb.get(t), t
    assert "design" not in a.splits and a.splits["p2m"] == 500, "the v6a spec is S0's, untouched"


def test_v5e_holdout_reads_the_held_families_and_names_the_held_premises(tmp_path):
    v = tmp_path / "v5e"
    v.mkdir()
    (v / "manifest.json").write_text(json.dumps({"view": {"view_id": "5" * 64}}))
    (v / "splits.json").write_text(json.dumps({"held_out_families": ["mod:Mathlib.A1", "mod:Mathlib.B"],
                                               "held_out_premises": [10, 11, 12]}))
    (v / "consts.jsonl").write_text("".join(json.dumps({"c": c, "name": f"L{c}"}) + "\n" for c in (10, 12, 13)))
    h = S.v5e_holdout(v)
    assert h["view_id"] == "5" * 64 and h["families"] == ["mod:Mathlib.A1", "mod:Mathlib.B"]
    assert h["premise_names"] == ["L10", "L12"] and h["n_premises"] == 3 and h["n_premises_unresolved"] == 1


def test_a_view_rows_write_set_replaces_the_kernel_premises_of_its_candidate():
    over = [{"c": 1, "module": "Mathlib.A", "name": "x", "alpha": "a", "uid": "", "w_names": ["K1"]},
            {"c": 2, "module": "Mathlib.A", "name": "y", "alpha": "b", "uid": "", "w_names": ["K2"]}]
    view = [{"c": 1, "module": "Mathlib.A", "name": "x", "alpha": "a", "w_names": ["W1"], "proof_key": "p"}]
    got = S.overlay_view_rows(over, view)
    assert got[0]["w_names"] == ["W1"] and got[0]["proof_key"] == "p" and got[1]["w_names"] == ["K2"]
    with pytest.raises(ValueError, match="not database candidates"):
        S.overlay_view_rows(over, view + [{"c": 3, "module": "M", "name": "z", "alpha": "c", "w_names": []}])


def test_fit_exposure_counts_evaluated_rows_that_trained_the_tokenizer():
    rows = _rows_a()
    doc = _assign(rows)
    side = _side(doc)
    ev = [c for c, v in side.items() if "test" in v.values()]
    fit = {"splits": list(V6_SLICES),
           "assignment_by_id": {str(c): {s: "train" for s in V6_SLICES} for c in ev[:-2]}}
    fit["assignment_by_id"][str(ev[0])] = {s: ("test" if s == "init" else "train") for s in V6_SLICES}
    x = S.fit_exposure(doc, fit, source="fit.json", sha256="f" * 64)
    assert x["evaluated_rows_in_fit"] == len(ev) - 3 and x["evaluated_rows_absent_from_fit_split"] == 2
    assert sum(x["by_slice"].values()) == x["evaluated_rows_in_fit"] and x["fit_split_sha256"] == "f" * 64


def test_database_candidates_carry_the_kernel_premises_names_when_asked():
    from types import SimpleNamespace
    import numpy as np
    from scmd.data.view.spec2 import ViewSpec2
    DB = "59a84fd0825ec6e1d9f0a3e07caedc052e0d3363a8b30fbaa789af5ab13d0272"
    spec = ViewSpec2.from_dict({"view": {"name": "t", "database_id": DB}, "filters": {"modules": ["Mathlib.**"]}})
    rows_db = [{"const": 0, "name": "A.x", "flags": {}, "premises": [5, 6]},
               {"const": 1, "name": "B.y", "flags": {}}]
    texts = [{"row": 0, "c": 0, "module": "Mathlib.M", "status": "ok", "proof": "p"},
             {"row": 1, "c": 1, "module": "Mathlib.M", "status": "ok", "proof": "p"}]
    names = {0: "A.x", 1: "B.y", 5: "L5", 6: "L6"}
    lay = SimpleNamespace(
        db=SimpleNamespace(rows=lambda: iter(rows_db), text_rows=lambda: iter(texts)),
        consts=SimpleNamespace(type_root=np.asarray([10, 11]), decl_uid=np.zeros((2, 16), dtype=np.uint8)),
        unjudged_names=lambda: (frozenset(), 2), dag=SimpleNamespace(alpha_of=lambda root: bytes([root]) * 16),
        name=lambda c: names[c], package_of=lambda c: "mathlib")
    plain = S.database_candidates(lay, spec)
    assert "w_names" not in plain[0], "the S0 path's candidates are unchanged"
    got = S.database_candidates(lay, spec, premises=True)
    assert got[0]["w_names"] == ["L5", "L6"] and got[1]["w_names"] == []


# ══ the readers: `held` is neither side ═══════════════════════════════════════════════════════════
def test_split_indices_reads_held_as_neither_train_nor_test():
    from scmd.data.splits import split_indices
    decls = ["a", "b", "c"]
    asg = {"a": {"init": "train", "std": "train"}, "b": {"init": "test", "std": "train"},
           "c": {"init": "held", "std": "held"}}
    assert split_indices(decls, asg, side="train", splits=("init", "std")) == (0,)
    assert split_indices(decls, asg, side="test", splits=("init",)) == (1,)
    assert split_indices(decls, asg, side="test", splits=("std",)) == ()


def test_an_in_loop_design_never_draws_a_held_row_and_takes_pinned_quotas():
    from scmd.eval.heldout import heldout_design
    decls = [str(i) for i in range(40)]
    asg = {}
    for i in range(40):
        own = V6_SLICES[i % 5]
        v = "test" if i % 4 == 0 else ("held" if i % 4 == 1 else "train")
        asg[str(i)] = {s: ("held" if v == "held" else (v if s == own else "train")) for s in V6_SLICES}
    held = {i for i in range(40) if i % 4 == 1}
    d = heldout_design(decls, asg, arm="scmd", m=1, epoch=0, run_seed=0, splits=V6_SLICES,
                       limit_per_split={s: 1 for s in V6_SLICES})
    assert not set(d.rows) & held and len(d.rows) == 5
    assert dict(d.limit_per_split) == {s: 1 for s in V6_SLICES}
    full = heldout_design(decls, asg, arm="scmd", m=1, epoch=0, run_seed=0, splits=V6_SLICES)
    assert set(full.rows) == {i for i in range(40) if i % 4 == 0}


def test_slice_pools_skip_held_rows():
    from scmd.eval import v5e_population as P
    rows = [{"key": "k0", "module": "Init.A", "family": "print", "side": {"init": "test"}},
            {"key": "k1", "module": "Init.A", "family": "print", "side": {"init": "held"}},
            {"key": "k2", "module": "Init.B", "family": "term", "side": {"init": "train"}}]
    assert P.slice_pools(rows, ("init",)) == {"init": {"print": ["k0"], "term": []}}


def test_trainable_is_train_in_every_named_split():
    assert S.trainable({"a": "train", "b": "train"}, ("a", "b"))
    assert not S.trainable({"a": "train", "b": "held"}, ("a", "b"))
    assert S.trainable({"a": "train", "b": "held"}, ("a",))
