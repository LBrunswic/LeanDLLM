"""Arm 3's spec keys (`spec2`, all default OFF) and the shard's optional `deep/` arrays (`shard2`):
an older spec reads as before, a deep spec is validated, and an old shard still loads while a deep one
round-trips its `late` lists and `len0`."""
from __future__ import annotations

from pathlib import Path

import pytest

from scmd.data.view import roles as RL
from scmd.data.view.shard2 import HOLE_ID as H_, ExampleRec, Shard2, ShardWriter, UniverseRec
from scmd.data.view.spec2 import SpecError, ViewSpec2

VIEWS = Path(__file__).resolve().parents[2] / "config" / "views"
DB = "0b031c70b0ae2a672cf2dfcaa2d08dba827eb858b5475e24741334b4cddaed0a"


def _raw(**sections):
    raw = {"view": {"name": "t", "database_id": DB}}
    raw.update(sections)
    return raw


def test_every_arm3_key_defaults_off_and_an_older_spec_reads_as_before():
    for name in ("v5e-mathlibonly-b5-cst2k-encode.toml", "v5e-mathlibonly-b5-cst2k.toml", "v5e-mathlibonly-4a.toml"):
        s = ViewSpec2.load(VIEWS / name)
        assert s.extensions == {}
        assert (s.c_total, s.late_target, s.fields, s.owner, s.instance_equations, s.depth2, s.instances,
                s.parents, s.late) == (None, True, False, False, False, False, "none", False, False)
        assert s.cutoff == "sym_total"


@pytest.mark.parametrize("raw,msg", [
    (_raw(cutoff={"policy": "sym_deep", "budget": 64}, universe={"late": True}), "total"),
    (_raw(cutoff={"policy": "sym_deep", "budget": 64, "total": 32}, universe={"late": True}), "total"),
    (_raw(cutoff={"policy": "sym_deep", "budget": 64, "total": 96}), "late"),
    (_raw(cutoff={"policy": "sym_total", "total": 96}), "sym_deep"),
    (_raw(cutoff={"policy": "sym_total", "late_target": False}), "sym_deep"),
    (_raw(cutoff={"policy": "nearest"}), "policy"),
    (_raw(universe={"instances": "all"}), "instances"),
    (_raw(universe={"depth3": True}), "unknown"),
    (_raw(companions={"fields": True, "fields_max": 0}), "fields_max"),
])
def test_a_malformed_arm3_key_is_refused(raw, msg):
    with pytest.raises(SpecError, match=msg):
        ViewSpec2.from_dict(raw)


def _write(tmp_path, *, deep: bool, name: str):
    w = ShardWriter(tmp_path / name, deep=deep)
    for i in range(3):
        w.add(ExampleRec(const_id=100 + i, row=i, module=0, family=0, alpha=bytes([i]) * 16,
                         target=[1, H_], target_holes=[1], proof=[2, H_], proof_holes=[2], w=[2], spans=[],
                         d1=[3], trefs=[3], late=([5, 6][:i] if deep else None)))
    uni = [UniverseRec(const_id=c, view=[H_, 9, 9], view_holes=[c], role=RL.THEOREM, family=0, ncomp=0,
                       comp=0, d1=[], trefs=[], late=([7] if deep and c == 2 else [] if deep else None),
                       len0=(2 if deep else None)) for c in (1, 2, 3, 5, 6, 7)]
    consts = {c: {"name": f"C{c}"} for c in (1, 2, 3, 5, 6, 7, 100, 101, 102)}
    man = w.finish(uni, consts, ["M"], {"view": {"view_id": "t", "database_id": "d"}, "tokenizer": {}})
    return man, Shard2(tmp_path / name, verify=True)


def test_an_old_shard_reads_as_before_and_a_deep_one_round_trips(tmp_path):
    man0, old = _write(tmp_path, deep=False, name="old")
    man1, new = _write(tmp_path, deep=True, name="new")
    assert not old.has_late and not (tmp_path / "old" / "deep").exists()
    assert not any(f.startswith("deep/") for f in man0["files"])
    assert list(old.ex_late(1)) == [] and list(old.u_late(2)) == []
    assert list(old.u_len0()) == list(old.u_len())
    assert new.has_late and {"deep/late_ex.i32", "deep/late_ex.off", "deep/late_u.i32", "deep/late_u.off",
                             "deep/len0.i32"} <= set(man1["files"])
    assert [list(new.ex_late(i)) for i in range(3)] == [[], [5], [5, 6]]
    assert list(new.u_late(2)) == [7] and list(new.u_late(1)) == []
    assert list(new.u_len0()) == [2] * 6 and list(new.u_len()) == [3] * 6
    # the files the two have in common are byte-identical: deep/ only adds
    common = set(man0["files"]) & set(man1["files"])
    assert common == set(man0["files"])
    assert all(man0["files"][f] == man1["files"][f] for f in common)
