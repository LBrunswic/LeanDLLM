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


def test_the_population_fixture_carries_the_mathlib_slices_per_entry_identity_record():
    """WP-H (X-080's bridge): the fixture's mathlib entry carries `carry_entries` — which carried
    keys kept an identical statement and decl_uid — so the bridge can select the identical rows;
    the counts alone cannot. A slice that carries nothing gets no such key."""
    rows = _rows()
    carry = [{"key": rows[0]["name"], "decl_uid": rows[0]["uid"], "alpha": rows[0]["alpha"]},
             {"key": rows[3]["name"], "decl_uid": "moved", "alpha": "changed"},
             {"key": "Gone", "decl_uid": "", "alpha": ""}]
    doc = S.assign_slices(rows, seed=SEED, carry=carry, sizes={"p2m": 20, "ns_euler": 10, "init": 15, "std": 7})
    man = {"view": {"view_id": "v" * 64, "database_id": "d" * 64}, "stage": "encode", "tokenizer": {}}
    fx = S.population_fixture(doc, man, splits_sha256="s" * 64)
    ce = fx["populations"]["mathlib"]["carry_entries"]
    assert ce == sorted(ce, key=lambda x: x["key"])
    assert {x["key"]: (x["stmt_identical"], x["decl_uid_matched"]) for x in ce} == {
        rows[0]["name"]: (True, True), rows[3]["name"]: (False, False)}
    assert all("carry_entries" not in fx["populations"][sl] for sl in V6_SLICES if sl != "mathlib")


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


def test_a_newcomer_is_admitted_train_side_unless_it_twins_a_held_out_row():
    """`restrict(admit_missing=True)` (the base view emits rows the stand-in de-duplicated): a row
    the reference lacks trains in every slice; one whose statement alpha class holds a held-out row
    is held out in its OWN slice instead; one of no slice that twins a held-out row refuses the
    split; both counts are stats and the twin guard stays 0."""
    rows = _rows()
    ref = S.assign_slices(rows, seed=SEED, sizes={"p2m": 20, "ns_euler": 10, "init": 15, "std": 7})
    held_alpha = {r["alpha"] for r in rows if any(v == "test" for v in ref["assignment_by_id"][str(r["c"])].values())}
    init_test = ref["slices"]["init"]["const_ids"][0]
    new_plain = {"c": 5000, "module": "Mathlib.M0", "name": "New0", "alpha": "fresh", "uid": "u5000", "proof_key": "k5000"}
    new_twin = {"c": 5001, "module": "Std.R", "name": "New1", "alpha": next(r["alpha"] for r in rows if r["c"] == init_test),
                "uid": "u5001", "proof_key": "k5001"}
    with pytest.raises(ValueError, match="no side"):
        S.restrict(ref, rows + [new_plain], source="ref")
    got = S.restrict(ref, rows + [new_plain, new_twin], source="ref", admit_missing=True, held_alpha=held_alpha)
    side = got["assignment_by_id"]
    assert all(v == "train" for v in side["5000"].values())
    assert side["5001"]["std"] == "test" and all(v == "train" for k, v in side["5001"].items() if k != "std")
    assert got["stats"]["admitted_missing"] == 1 and got["stats"]["missing_twin_refused"] == 1
    assert 5001 in got["slices"]["std"]["const_ids"] and got["slices"]["std"]["n"] == ref["slices"]["std"]["n"] + 1
    assert S.audit(rows + [new_plain, new_twin], got)["v5e.cross_split_alpha_twins"] == 0
    # the twin check also reads this view's own rows held out in the reference (no held_alpha given)
    got2 = S.restrict(ref, rows + [new_twin], source="ref", admit_missing=True)
    assert got2["assignment_by_id"]["5001"]["std"] == "test"
    # a no-slice newcomer twinning a held-out row cannot be held out anywhere: refused
    new_def = dict(new_twin, c=5002, module="Definitions.Def_X", name="New2")
    with pytest.raises(ValueError, match="no slice of its own"):
        S.restrict(ref, rows + [new_def], source="ref", admit_missing=True, held_alpha=held_alpha)


def test_database_candidates_are_every_filtered_ok_row_with_their_alpha_and_uid():
    """`splits2.database_candidates` (the brief's database-level assignment, `cli2 splits --database`):
    the rows the spec's filters pass with a served text status, no proof read, each with its statement
    alpha and decl_uid — so a view's tokenizer refusals or dedup never leave a row without a side."""
    from types import SimpleNamespace
    import numpy as np
    from scmd.data.view.spec2 import ViewSpec2
    DB = "59a84fd0825ec6e1d9f0a3e07caedc052e0d3363a8b30fbaa789af5ab13d0272"
    spec = ViewSpec2.from_dict({"view": {"name": "t", "database_id": DB},
                                "filters": {"modules": ["Mathlib.**"], "exclude_private": True, "exclude_unjudged": True}})
    rows_db = [{"const": 0, "name": "A.x", "flags": {"private": False}},
               {"const": 1, "name": "B.y", "flags": {"private": True}},
               {"const": 2, "name": "C.z", "flags": {"private": False}},
               {"const": 3, "name": "D.w", "flags": {"private": False}},
               {"const": 4, "name": "E.v", "flags": {"private": False}}]
    texts = [{"row": 0, "c": 0, "module": "Mathlib.M", "status": "ok", "proof": "p"},
             {"row": 1, "c": 1, "module": "Mathlib.M", "status": "ok", "proof": "p"},
             {"row": 2, "c": 2, "module": "Mathlib.M", "status": "not_written", "proof": None},
             {"row": 3, "c": 3, "module": "Theorems.T", "status": "ok", "proof": "p"},
             {"row": 4, "c": 4, "module": "Mathlib.N", "status": "ok", "proof": "p"}]
    lay = SimpleNamespace(
        db=SimpleNamespace(rows=lambda: iter(rows_db), text_rows=lambda: iter(texts)),
        consts=SimpleNamespace(type_root=np.asarray([10, 11, 12, 13, -1]),
                               decl_uid=np.asarray([[i] * 16 for i in range(5)], dtype=np.uint8)),
        unjudged_names=lambda: (frozenset({"E.v"}), 5),
        dag=SimpleNamespace(alpha_of=lambda root: bytes([root]) * 16),
        name=lambda c: rows_db[c]["name"], package_of=lambda c: "mathlib")
    got = S.database_candidates(lay, spec)
    assert [r["c"] for r in got] == [0], got            # 1 private, 2 not ok, 3 another family, 4 unjudged
    assert got[0] == {"c": 0, "module": "Mathlib.M", "name": "A.x", "alpha": "0a" * 16,
                      "uid": "00" * 16, "package": "mathlib"}
    doc = S.assign_slices(got, seed=SEED, sizes={"p2m": 0, "ns_euler": 0, "init": 0, "std": 0})
    assert doc["stats"]["n_rows"] == 1


# ── `cli2 splits` end to end, and the committed fixture against the encode view (WP-M V03-02) ──
DB_V6 = "59a84fd0825ec6e1d9f0a3e07caedc052e0d3363a8b30fbaa789af5ab13d0272"


def _digest(s: str) -> bytes:
    import hashlib
    return hashlib.blake2b(s.encode(), digest_size=16).digest()


def _view(d: Path, rows, *, view_id: str, name: str):
    """A `scmd-view/2` shard holding `rows` (`_rows`' dicts): what `split_rows` and `carry_entries`
    read — modules, names, uids, statement digests — and nothing a split does not."""
    from scmd.data.view.shard2 import ExampleRec, ShardWriter
    mods = sorted({r["module"] for r in rows})
    w = ShardWriter(d)
    for i, r in enumerate(rows):
        w.add(ExampleRec(const_id=r["c"], row=i, module=mods.index(r["module"]), family=0,
                         alpha=_digest(r["alpha"]), target=[10], target_holes=[], proof=[13, int(r["c"])],
                         proof_holes=[], w=[], spans=[], d1=[], trefs=[]))
    consts = {r["c"]: {"name": r["name"], "uid": r["uid"], "module": r["module"], "package": "p",
                       "role": 0, "kind": "thm"} for r in rows}
    return w.finish([], consts, mods, {"view": {"view_id": view_id, "database_id": DB_V6, "name": name},
                                       "tokenizer": {"tokenizer_id": "t" * 64}, "stage": "encode"})


def test_cli2_splits_slices_then_reuse_writes_a_fixture_that_re_derives(tmp_path):
    """The composition that wrote the pinned v6 splits, through `cli2.main`: the stand-in view's
    slices (`assign_slices` with the test1000 carry read by name and statement from a v5e view,
    `--carry-view`), then the encode view's `--reuse --admit-missing-as-train --population-fixture`.
    The written fixture names the written splits.json by its sha256, re-derives from it exactly
    (`population_fixture`), keeps the reference's sides, and carries the per-entry identity record."""
    import hashlib

    from scmd.data.view import cli2
    rows = _rows(n_per=20, n_fam=4)
    ml = [r for r in rows if r["module"].startswith("Mathlib.")]
    # the v5e view the carry was drawn on: two entries keep name, uid and statement; one moved
    v5e = [dict(ml[0], c=9000), dict(ml[1], c=9001), dict(ml[2], c=9002, uid="moved", alpha="changed")]
    _view(tmp_path / "v5e", v5e, view_id="5" * 64, name="v5e")
    carry = tmp_path / "carry.json"
    carry.write_text(json.dumps({"populations": {"test1000": {
        "names": [r["name"] for r in v5e] + ["Gone"], "const_ids": [r["c"] for r in v5e] + [9999]}}}))
    spec = tmp_path / "spec.toml"
    spec.write_text(f'[view]\nname = "t"\ndatabase_id = "{DB_V6}"\n[splits]\nscheme = "slices"\n'
                    f'carry = "{carry}"\ncarry_key = "test1000"\nseed = {SEED}\n'
                    "p2m = 4\nns_euler = 3\ninit = 3\nstd = 3\n", encoding="utf-8")
    standin, encode = tmp_path / "standin", tmp_path / "encode"
    _view(standin, rows, view_id="a" * 64, name="standin")
    assert cli2.main(["splits", "--spec", str(spec), "--view", str(standin),
                      "--carry-view", str(tmp_path / "v5e")]) == 0
    ref = json.loads((standin / "splits.json").read_text(encoding="utf-8"))
    car = ref["slices"]["mathlib"]["carry"]
    assert (car["resolved"], car["unresolved"], car["statement_identical"], car["decl_uid_matched"]) == (3, ["Gone"], 2, 2)
    # the encode view: one row the stand-in de-duplicated (a newcomer), every other row as before
    new = {"c": 5000, "module": "Mathlib.M0", "name": "New0", "alpha": "fresh", "uid": "u5000"}
    man = _view(encode, rows + [new], view_id="e" * 64, name="encode")
    fx_path = tmp_path / "eval_populations_v6.json"
    assert cli2.main(["splits", "--spec", str(spec), "--view", str(encode), "--reuse", str(standin / "splits.json"),
                      "--admit-missing-as-train", "--population-fixture", str(fx_path)]) == 0
    raw = (encode / "splits.json").read_bytes()
    doc, fx = json.loads(raw), json.loads(fx_path.read_text(encoding="utf-8"))
    sha = hashlib.sha256(raw).hexdigest()
    assert S.population_fixture(doc, man, splits_sha256=sha) == fx
    assert set(fx["populations"]) == set(V6_SLICES)
    for sl, e in fx["populations"].items():
        assert (e["splits_sha256"], e["view_id"], e["database_id"]) == (sha, "e" * 64, DB_V6), sl
        assert e["names_sha256"] == S.names_sha(e["names"]) and e["n"] == len(e["const_ids"])
        assert e["const_ids"] == ref["slices"][sl]["const_ids"], "the reference's memberships are kept"
    assert all(doc["assignment_by_id"][str(r["c"])] == ref["assignment_by_id"][str(r["c"])] for r in rows)
    assert all(v == "train" for v in doc["assignment_by_id"]["5000"].values())
    assert doc["stats"]["admitted_missing"] == 1
    assert {x["key"]: x["stmt_identical"] for x in fx["populations"]["mathlib"]["carry_entries"]} == {
        ml[0]["name"]: True, ml[1]["name"]: True, ml[2]["name"]: False}


@pytest.mark.measure
def test_the_committed_v6_fixture_re_derives_from_the_encode_views_splits(host_cfg, artifact_sha):
    """`tests/fixtures/eval_populations_v6.json` is `population_fixture` of the encode view's own
    splits.json (sha256 included): every population, entry for entry, and the carry record beside
    them. Measure tier — it reads `<shard_root>/<the v6 configs' data.shard>` (V03-02; WP-M O3(d)): the
    v6b view since WP-P7, where the fixture was re-derived in place."""
    import hashlib
    import tomllib
    shard = tomllib.loads((Path(__file__).resolve().parents[2] / "configs" / "pilot40m-v6.toml")
                          .read_text(encoding="utf-8"))["data"]["shard"]
    root = Path(host_cfg.shard_root) / shard
    for p in (root / "manifest.json", root / "splits.json"):
        if not p.is_file():
            pytest.fail(f"the `measure` tier needs {p}. A missing artifact for a SELECTED tier is a "
                        "session error, not a skip.")
    raw = (root / "splits.json").read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    assert artifact_sha(root / "splits.json") == sha
    artifact_sha(root / "manifest.json")
    doc = json.loads(raw)
    man = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    got = S.population_fixture(doc, man, splits_sha256=sha)
    fx = json.loads((Path(__file__).resolve().parents[1] / "fixtures" / "eval_populations_v6.json")
                    .read_text(encoding="utf-8"))
    assert {k: fx[k] for k in ("format", "seed", "slices")} == {k: got[k] for k in ("format", "seed", "slices")}
    assert set(fx["populations"]) == set(got["populations"]) == set(V6_SLICES)
    assert fx["carry"] == doc["stats"]["carry"]
    for sl in V6_SLICES:
        a, b = got["populations"][sl], fx["populations"][sl]
        assert a == b, (sl, sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k)))
