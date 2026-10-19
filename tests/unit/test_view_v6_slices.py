"""The v6 five-slice assignment (`splits2.assign_slices`, `schemas.V6_SLICES`): every candidate row
has a side in every slice, a row is test-side in ITS OWN slice only (an α-twin pulled test-side
elsewhere is counted, never hidden), the drawn sizes are met, `p2m` is drawn by whole `family_of`
groups, the `mathlib` slice is the carried test1000 by name, and a restricted copy keeps the
reference's sides and memberships. The v5e `assign` is untouched (`test_view_v5e_parts.py`).
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from scmd.common.schemas import V6_SLICES
from scmd.data.view import splits2 as S

SEED = 20261019


def _rows(n_per=60, n_fam=6):
    rows, c = [], 0
    mods = {"mathlib": [f"Mathlib.M{i}" for i in range(n_fam)],
            "p2m": [f"P2M.Sol.S_F{i}_part{j}" for i in range(n_fam) for j in range(2)],
            "ns_euler": ["NavierStokes", "Euler", "NavierStokes.A", "Euler.B"],
            "init": ["Init.P", "Init.Q"], "std": ["Std.R"], None: ["Definitions.Def_X"]}
    for sl, ms in mods.items():
        for i in range(n_per):
            m = ms[i % len(ms)]
            rows.append({"c": c, "module": m, "name": f"N{c}", "alpha": f"a{c}", "uid": f"u{c:04d}", "proof_key": f"k{c}"})
            c += 1
    return rows


def _side(doc):
    return {int(c): s for c, s in doc["assignment_by_id"].items()}


def test_slice_of_is_the_module_root_and_definitions_belong_to_none():
    assert S.slice_of("Mathlib.A.B") == "mathlib" and S.slice_of("Mathlib") is None
    assert S.slice_of("P2M.Sol.S_X") == "p2m" and S.slice_of("Theorems.Thm_X") is None
    for m in ("NavierStokes", "Euler", "NavierStokes.X", "Euler.Y"):
        assert S.slice_of(m) == "ns_euler"
    assert S.slice_of("Init.Prelude") == "init" and S.slice_of("Std.Data") == "std"
    assert S.slice_of("Definitions.Def_X") is None and S.slice_of("Lean.Meta") is None


def test_every_row_has_a_side_in_every_slice_and_is_test_in_its_own_slice_only():
    rows = _rows()
    doc = S.assign_slices(rows, seed=SEED, sizes={"p2m": 20, "ns_euler": 10, "init": 15, "std": 7})
    side = _side(doc)
    assert doc["splits"] == list(V6_SLICES) and doc["format"] == S.FORMAT_SLICES
    assert set(side) == {int(r["c"]) for r in rows}
    for r in rows:
        own = S.slice_of(r["module"])
        for sl in V6_SLICES:
            assert side[r["c"]][sl] in ("train", "test")
            if sl != own:
                assert side[r["c"]][sl] == "train", (r, sl)
    st = doc["stats"]
    assert st["test_outside_own_slice"] == 0 and st["cross_slice_alpha_twins"] == 0
    assert st["n_no_slice"] == 60 and st["n_rows"] == len(rows)
    assert st["train_rows"] == len(rows) - sum(st["test_rows"].values())
    # restrict never refuses: every row has a side (`splits2.restrict`'s :173 error cannot fire)
    got = S.restrict(doc, rows[::2], source="ref")
    assert got["stats"]["n_rows"] == len(rows[::2]) and set(got["slices"]) == set(V6_SLICES)


def test_the_drawn_sizes_are_met_and_p2m_takes_whole_family_groups():
    rows = _rows()
    sizes = {"p2m": 20, "ns_euler": 10, "init": 15, "std": 7}
    doc = S.assign_slices(rows, seed=SEED, sizes=sizes)
    side = _side(doc)
    t = doc["stats"]["test_rows"]
    assert t["ns_euler"] == 10 and t["init"] == 15 and t["std"] == 7 and t["mathlib"] == 0
    assert t["p2m"] >= 20
    # a family is whole: the two modules of each P2M solution share one side
    fam_sides = {}
    for r in rows:
        if r["module"].startswith("P2M.Sol."):
            fam_sides.setdefault(S.family_of(r["module"]), set()).add(side[r["c"]]["p2m"])
    assert all(len(v) == 1 for v in fam_sides.values())
    taken = doc["slices"]["p2m"]["groups_taken"]
    assert {f for f, v in fam_sides.items() if v == {"test"}} == set(taken)
    assert sum(1 for r in rows if S.family_of(r["module"]) in taken) == t["p2m"]
    # one short pool is reported, never padded
    short = S.assign_slices(rows, seed=SEED, sizes={"p2m": 20, "ns_euler": 10, "init": 15, "std": 1000})
    assert short["slices"]["std"]["short"] and short["stats"]["test_rows"]["std"] == 60


def test_the_draw_is_seeded_and_the_seed_moves_it():
    rows = _rows()
    a = S.assign_slices(rows, seed=SEED, sizes={"p2m": 20, "ns_euler": 10, "init": 15, "std": 7})
    b = S.assign_slices(rows, seed=SEED, sizes={"p2m": 20, "ns_euler": 10, "init": 15, "std": 7})
    c = S.assign_slices(rows, seed=SEED + 1, sizes={"p2m": 20, "ns_euler": 10, "init": 15, "std": 7})
    assert a["assignment_by_id"] == b["assignment_by_id"]
    assert a["assignment_by_id"] != c["assignment_by_id"]
    for sl in V6_SLICES:
        e = a["slices"][sl]
        assert e["names_sha256"] == S.names_sha(e["names"]) and len(e["names"]) == e["n"] == len(e["const_ids"])


def test_the_mathlib_slice_is_the_carried_population_by_name_with_the_uid_match_recorded():
    rows = _rows()
    rows[1]["name"] = rows[0]["name"]                 # two Mathlib rows share a name
    rows[2]["name"] = "Shared"
    rows[200]["name"] = "Shared"                      # a P2M row of the same name: never mathlib
    carry = [{"key": "N0", "decl_uid": "u0000", "alpha": "a0"},      # ambiguous: both rows held out, uid+stmt match one
             {"key": f"N3@{rows[3]['module']}", "decl_uid": "u9999", "alpha": "changed"},   # name@module, uid+stmt moved
             {"key": "Shared", "decl_uid": "u0002", "alpha": "a2"},
             {"key": "Gone", "decl_uid": "", "alpha": ""}]
    doc = S.assign_slices(rows, seed=SEED, carry=carry, sizes={"p2m": 20, "ns_euler": 10, "init": 15, "std": 7})
    side = _side(doc)
    car = doc["slices"]["mathlib"]["carry"]
    assert car["resolved"] == 3 and car["unresolved"] == ["Gone"] and car["ambiguous"] == 1
    assert car["decl_uid_matched"] == 2 and car["decl_uid_known"] == 3
    assert side[0]["mathlib"] == side[1]["mathlib"] == side[3]["mathlib"] == side[2]["mathlib"] == "test"
    assert side[200]["mathlib"] == "train", "a non-Mathlib row is never pulled into the mathlib slice"
    assert doc["stats"]["test_rows"]["mathlib"] == 4
    assert {e["key"]: e["decl_uid_matched"] for e in car["entries"]} == {"N0": True, f"N3@{rows[3]['module']}": False, "Shared": True}
    # review F6: name present / statement identical / statement changed, and the per-entry flag
    assert (car["name_present"], car["statement_identical"], car["statement_changed"], car["alpha_known"]) == (3, 2, 1, 3)
    assert {e["key"]: e["stmt_identical"] for e in car["entries"]} == {"N0": True, f"N3@{rows[3]['module']}": False, "Shared": True}


def test_an_alpha_twin_is_held_out_in_its_own_slice_and_never_trains():
    """The twin rule (review F1): a Mathlib twin of an Init test row is pulled test-side in the
    MATHLIB slice (its own: the evaluation side pools a slice by module root), so it is trainable
    nowhere; the two [S43e] guards read 0 and are re-counted."""
    rows = _rows()
    doc0 = S.assign_slices(rows, seed=SEED, sizes={"p2m": 20, "ns_euler": 10, "init": 15, "std": 7})
    init_test = doc0["slices"]["init"]["const_ids"][0]
    twin = next(r for r in rows if r["module"].startswith("Mathlib."))
    twin["alpha"] = next(r for r in rows if r["c"] == init_test)["alpha"]
    doc = S.assign_slices(rows, seed=SEED, sizes={"p2m": 20, "ns_euler": 10, "init": 15, "std": 7})
    side = _side(doc)
    assert side[twin["c"]]["mathlib"] == "test" and side[twin["c"]]["init"] == "train"
    assert side[init_test]["init"] == "test"
    assert doc["stats"]["closed_by_alpha_class"] == 1 and doc["slices"]["mathlib"]["closed_by_alpha_class"] == 1
    assert doc["stats"]["test_outside_own_slice"] == 0 and doc["stats"]["test_rows"]["mathlib"] == 1
    assert doc["stats"]["cross_split_alpha_twins"] == 0 and doc["stats"]["alpha_dups_within_train"] == 0
    a = S.audit(rows, doc)
    assert a["v5e.cross_split_alpha_twins"] == 0 and a["v5e.alpha_dups_within_train"] == 0
    trainable = {c for c, v in side.items() if all(x == "train" for x in v.values())}
    assert twin["c"] not in trainable and init_test not in trainable
    held = {r["alpha"] for r in rows if r["c"] not in trainable and any(v == "test" for v in side[r["c"]].values())}
    assert not (held & {r["alpha"] for r in rows if r["c"] in trainable})
    assert S.train_rows(doc, _Shard(rows), list(V6_SLICES)) == [i for i, r in enumerate(rows) if r["c"] in trainable]


def test_a_class_with_a_no_slice_twin_is_dropped_from_the_hold_out_and_counted():
    """A `Definitions.**` row belongs to no slice, so a class holding one cannot be held out in
    every member's own slice: the candidate is dropped (the class trains) and the drop is counted —
    also on a carried test1000 entry."""
    rows = _rows()
    doc0 = S.assign_slices(rows, seed=SEED, sizes={"p2m": 20, "ns_euler": 10, "init": 15, "std": 7})
    std_test = doc0["slices"]["std"]["const_ids"][0]
    defn = next(r for r in rows if r["module"].startswith("Definitions."))
    defn["alpha"] = next(r for r in rows if r["c"] == std_test)["alpha"]
    ml = next(r for r in rows if r["module"].startswith("Mathlib."))
    defn2 = next(r for r in rows if r["module"].startswith("Definitions.") and r is not defn)
    defn2["alpha"] = ml["alpha"]
    doc = S.assign_slices(rows, seed=SEED, carry=[{"key": ml["name"], "decl_uid": ml["uid"], "alpha": ml["alpha"]}],
                          sizes={"p2m": 20, "ns_euler": 10, "init": 15, "std": 7})
    side = _side(doc)
    assert side[std_test]["std"] == "train" and side[defn["c"]]["std"] == "train"
    assert side[ml["c"]]["mathlib"] == "train"
    assert doc["stats"]["dropped_for_no_slice_twin"] == 2 and doc["stats"]["dropped_classes"] == 2
    assert doc["slices"]["std"]["dropped_for_no_slice_twin"] == 1 and doc["stats"]["test_rows"]["std"] == 6
    assert doc["slices"]["mathlib"]["carry"]["dropped_for_no_slice_twin"] == 1
    assert doc["stats"]["cross_split_alpha_twins"] == 0


class _Shard:
    def __init__(self, rows):
        import numpy as np
        self.const = np.asarray([r["c"] for r in rows])


def test_restrict_keeps_the_references_sides_and_memberships_and_the_fixture_reads_them(tmp_path):
    rows = _rows()
    ref = S.assign_slices(rows, seed=SEED, sizes={"p2m": 20, "ns_euler": 10, "init": 15, "std": 7})
    dropped = set(ref["slices"]["init"]["const_ids"][:3])
    sub = [r for r in rows if r["c"] not in dropped]
    got = S.restrict(ref, sub, source="ref")
    assert got["splits"] == list(V6_SLICES) and got["assigned_on"] == "ref"
    assert all(got["assignment_by_id"][str(r["c"])] == ref["assignment_by_id"][str(r["c"])] for r in sub)
    assert got["slices"]["init"]["n"] == 12 and got["slices"]["init"]["reference_n"] == 15
    assert got["stats"]["test_rows"]["init"] == 12 and got["stats"]["reference_n_rows"] == len(rows)
    assert not (set(got["slices"]["init"]["const_ids"]) & dropped)
    with pytest.raises(ValueError, match="no side"):
        S.restrict(ref, sub + [dict(rows[0], c=10**6)], source="ref")
    man = {"view": {"view_id": "v" * 64, "database_id": "d" * 64}, "stage": "encode", "tokenizer": {"tokenizer_id": "t"}}
    fx = S.population_fixture(got, man, splits_sha256="s" * 64)
    assert fx["format"] == "scmd-v6-population/1" and set(fx["populations"]) == set(V6_SLICES)
    e = fx["populations"]["init"]
    assert e["n"] == 12 == len(e["names"]) == len(e["const_ids"]) and e["names_sha256"] == S.names_sha(e["names"])
    assert e["view_id"] == "v" * 64 and e["splits_sha256"] == "s" * 64
    json.dumps(fx)
    with pytest.raises(ValueError, match="five-slice"):
        S.population_fixture({"stats": {}}, man, splits_sha256="")


def test_within_train_duplicates_are_counted_as_the_second_guard():
    rows = _rows()
    # two trainable rows with the same statement AND the same encoded proof: one duplicate
    rows[7]["alpha"], rows[7]["proof_key"] = rows[6]["alpha"], rows[6]["proof_key"]
    doc = S.assign_slices(rows, seed=SEED, sizes={"p2m": 20, "ns_euler": 10, "init": 15, "std": 7})
    side = _side(doc)
    if all(v == "train" for v in side[6].values()) and all(v == "train" for v in side[7].values()):
        assert doc["stats"]["alpha_dups_within_train"] == 1
    assert doc["stats"]["alpha_dups_within_train"] == S.audit(rows, doc)["v5e.alpha_dups_within_train"]


def test_the_v5e_assignment_still_restricts_and_audits_as_before():
    """`restrict`/`audit` read the document's own split list: a v5e document (file, novel_premises)
    gives the counts it gave before the slices existed."""
    rows = [{"c": c, "module": f"Mathlib.M{c % 40}", "name": f"T{c}", "alpha": f"a{c}",
             "w": [1000 + (c % 37)], "w_premise": [True], "w_names": [f"P{c % 37}"], "proof_key": f"p{c}"}
            for c in range(200)]
    doc = S.assign(rows, seed=1, frac_file=0.2, frac_novel=0.2)
    assert S.splits_of(doc) == S.SPLITS
    got = S.restrict(doc, rows[:150], source="ref")
    assert set(got["stats"]["test_rows"]) == set(S.SPLITS) and "slices" not in got
    assert set(S.audit(rows, doc)) == {"v5e.alpha_dups_within_train", "v5e.cross_split_alpha_twins",
                                      "v5e.novel_premises_auc_deviation", "novel_premises_auc"}
