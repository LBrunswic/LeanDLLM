"""The v5e view spec (`scmd-view/2`) and the database features a configuration needs (design §1):
a feature the release lacks refuses the build unless the spec names its weaker source, and every
input moves the view_id."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from scmd.data.view.source2 import FALLBACKS, Fallbacks, FeatureError, Scmdb5Layer
from scmd.data.view.spec2 import SpecError, ViewSpec2, view_id2

DB = "b0e240dc80c9457c0deb95f7c4285680c47981a6ac70d810d11572d57f08f57c"


def _layer(features):
    return SimpleNamespace(features=frozenset(features), fallbacks=Fallbacks(), database_id=DB)


def test_a_missing_feature_refuses_unless_its_weaker_source_is_named():
    needs = ("premise_rule_v3", "eqns", "structures", "row_check_kernel")
    lay = _layer({"premise_rule_v3", "relations", "text_layer"})
    with pytest.raises(FeatureError, match="eqns"):
        Scmdb5Layer.require(lay, needs, {})
    with pytest.raises(FeatureError, match="row_check_kernel"):
        Scmdb5Layer.require(lay, needs, {"eqns": FALLBACKS["eqns"], "structures": FALLBACKS["structures"]})
    fb = Scmdb5Layer.require(lay, needs, dict(FALLBACKS))
    assert fb.accepted == dict(FALLBACKS)
    full = _layer({"premise_rule_v3", "relations", "text_layer", "eqns", "structures", "row_check_kernel"})
    assert Scmdb5Layer.require(full, needs, {}).accepted == {}


def test_a_spec_names_only_the_known_weaker_sources_and_a_term_family():
    with pytest.raises(SpecError):
        ViewSpec2.from_dict({"view": {"database_id": DB}, "database": {"fallbacks": {"eqns": "guess"}}})
    with pytest.raises(SpecError):
        ViewSpec2.from_dict({"view": {"database_id": DB}, "target": {"families": ["print"]}})
    with pytest.raises(SpecError):
        ViewSpec2.from_dict({"view": {"database_id": DB}, "geometry": {"k_max": 128, "index_pool": 100}})
    s = ViewSpec2.from_dict({"view": {"database_id": DB}})
    assert (s.k_max, s.index_pool, s.c_max, s.draw, s.cutoff, s.ctors_max) == (128, 512, 64, "F", "sym_total", 8)


def test_the_view_id_moves_with_every_input():
    a = ViewSpec2.from_dict({"view": {"database_id": DB}})
    b = ViewSpec2.from_dict({"view": {"database_id": DB}, "cutoff": {"budget": 32}})
    ids = {view_id2(a, "tok", code="c"), view_id2(b, "tok", code="c"), view_id2(a, "tok2", code="c"),
           view_id2(a, "tok", code="c2")}
    assert len(ids) == 4
