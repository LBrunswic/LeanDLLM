"""The v6 optional binder-link arrays (`[fields] binder_links`): `build2.link_ranges` maps a text's
`proof_locals` / `stmt_locals` to token ranges, `ShardWriter(links=True)` writes
`examples/{proof,stmt}_links`, `Shard2` reads them back and tolerates their absence, and a shard
without them is byte-identical to before.
"""
from __future__ import annotations

import pytest

from scmd.data.view import roles as RL
from scmd.data.view.build2 import link_ranges, token_range, token_ranges
from scmd.data.view.shard2 import HOLE_ID as H_
from scmd.data.view.shard2 import LINKS, ExampleRec, Shard2, ShardWriter, UniverseRec

OFFS = [(0, 2), (3, 5), (6, 7), (8, 12)]           # four tokens over a 12-code-point text


def test_link_ranges_follow_token_ranges_rule_one_for_one():
    links = [[3, 5, 1, "x₁", True], [8, 12, 1, "x₁", False], [0, 7, 2, "h₀", True]]
    got = link_ranges(OFFS, links)
    assert got == [1, 2, 1, 1, 3, 4, 1, 0, 0, 3, 2, 1]
    for (s, e, _i, _n, _b), k in zip(links, range(0, 12, 4)):
        assert token_range(OFFS, s, e) == (got[k], got[k + 1])
        assert token_ranges(OFFS, [(s, e)]) == [(got[k], got[k + 1])]
    assert link_ranges([], links) == [] and token_range([], 0, 1) is None
    # a boundary inside a token snaps outward (S25's rule), and the order is the links' own
    assert link_ranges(OFFS, [[4, 9, 0, "x₀", False]]) == [1, 4, 0, 0]


def _write(tmp_path, *, links: bool, name: str):
    w = ShardWriter(tmp_path / name, links=links)
    for i in range(3):
        w.add(ExampleRec(const_id=100 + i, row=i, module=0, family=i % 2, alpha=bytes([i]) * 16,
                         target=[1, H_], target_holes=[1], proof=[2, H_, 3], proof_holes=[2], w=[2], spans=[],
                         d1=[3], trefs=[3],
                         proof_links=([0, 1, 1, 1, 2, 3, 1, 0][: 4 * i] if links else None),
                         stmt_links=([0, 2, 0, 1] if links and i == 0 else [] if links else None)))
    uni = [UniverseRec(const_id=c, view=[H_, 9], view_holes=[c], role=RL.THEOREM, family=0, ncomp=0, comp=0,
                       d1=[], trefs=[]) for c in (1, 2, 3)]
    consts = {c: {"name": f"C{c}"} for c in (1, 2, 3, 100, 101, 102)}
    man = w.finish(uni, consts, ["M"], {"view": {"view_id": "t", "database_id": "d"}, "tokenizer": {}})
    return man, Shard2(tmp_path / name, verify=True)


def test_a_shard_without_links_reads_as_before_and_one_with_them_round_trips(tmp_path):
    man0, old = _write(tmp_path, links=False, name="old")
    man1, new = _write(tmp_path, links=True, name="new")
    assert not old.has_links and old.ex_links("proof_links", 1).shape == (0, 4)
    assert not any(f.startswith("examples/proof_links") or f.startswith("examples/stmt_links") for f in man0["files"])
    assert new.has_links and {f"examples/{k}.{x}" for k in LINKS for x in ("i32", "off")} <= set(man1["files"])
    assert [new.ex_links("proof_links", i).tolist() for i in range(3)] == [[], [[0, 1, 1, 1]], [[0, 1, 1, 1], [2, 3, 1, 0]]]
    assert new.ex_links("stmt_links", 0).tolist() == [[0, 2, 0, 1]] and new.ex_links("stmt_links", 2).shape == (0, 4)
    common = set(man0["files"]) & set(man1["files"])
    assert common == set(man0["files"]) and all(man0["files"][f] == man1["files"][f] for f in common)


def test_a_link_that_is_not_a_quadruple_is_refused(tmp_path):
    w = ShardWriter(tmp_path / "bad", links=True)
    with pytest.raises(ValueError, match="quadruples"):
        w.add(ExampleRec(const_id=1, row=0, module=0, family=0, alpha=bytes(16), target=[1], target_holes=[],
                         proof=[2], proof_holes=[], w=[], spans=[], d1=[], trefs=[], proof_links=[1, 2, 3], stmt_links=[]))


def test_the_builder_refuses_binder_links_on_a_release_without_the_feature():
    from types import SimpleNamespace
    from scmd.data.view.build2 import ViewBuilder2
    from scmd.data.view.source2 import FeatureError
    from scmd.data.view.spec2 import ViewSpec2
    DB = "59a84fd0825ec6e1d9f0a3e07caedc052e0d3363a8b30fbaa789af5ab13d0272"
    spec = ViewSpec2.from_dict({"view": {"name": "t", "database_id": DB},
                                "database": {"needs": ["text_layer", "binder_links"]},
                                "fields": {"binder_links": True}})
    assert spec.binder_links
    lay = SimpleNamespace(database_id=DB, features=frozenset({"text_layer"}), fallbacks=None)
    lay.require = lambda needs, accept: (_ for _ in ()).throw(FeatureError("lacks ['binder_links']"))
    with pytest.raises(FeatureError, match="binder_links"):
        ViewBuilder2(lay, spec, SimpleNamespace())
