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
    with pytest.raises(SpecError, match="index_pool >= k_max: .*k_max 128, H 100"):
        ViewSpec2.from_dict({"view": {"database_id": DB}, "geometry": {"k_max": 128, "index_pool": 100}})
    s = ViewSpec2.from_dict({"view": {"database_id": DB}})
    assert (s.k_max, s.index_pool, s.c_max, s.draw, s.cutoff, s.ctors_max) == (128, 512, 64, "F", "sym_total", 8)


def test_the_k_buckets_must_end_at_k_max():
    """The other limb of the geometry check (spec2's `max(k_buckets) != k_max`), reached on its own
    with H >= k_max: buckets that stop short of k_max would leave a K no bucket holds, and buckets
    past it a premise axis the model has no pointer for (WP-M X2-05 / V04-02)."""
    for buckets in ([16, 32, 64], [16, 32, 64, 128, 256]):
        with pytest.raises(SpecError, match="the largest K bucket must be k_max"):
            ViewSpec2.from_dict({"view": {"database_id": DB},
                                 "geometry": {"k_max": 128, "index_pool": 1024, "k_buckets": buckets}})
    s = ViewSpec2.from_dict({"view": {"database_id": DB},
                             "geometry": {"k_max": 64, "index_pool": 1024, "k_buckets": [16, 32, 64]}})
    assert (s.k_max, s.k_buckets, s.index_pool) == (64, (16, 32, 64), 1024)


def test_the_view_id_moves_with_every_input():
    a = ViewSpec2.from_dict({"view": {"database_id": DB}})
    b = ViewSpec2.from_dict({"view": {"database_id": DB}, "cutoff": {"budget": 32}})
    ids = {view_id2(a, "tok", code="c"), view_id2(b, "tok", code="c"), view_id2(a, "tok2", code="c"),
           view_id2(a, "tok", code="c2")}
    assert len(ids) == 4


def test_the_training_view_spec_reads_the_ruled_geometry_and_reserves_the_proofs_eos():
    """The encode spec carries the 2026-10-05 geometry (Lt 1,024, Ly 512, Lp 256, H 1,024) with
    refusals on, and `proof_eos`, so a served proof leaves its `<eos>` a position; a spec without the
    key reserves nothing."""
    from pathlib import Path
    from scmd.data.view.spec2 import ViewSpec2
    views = Path(__file__).resolve().parents[2] / "config" / "views"
    s = ViewSpec2.load(views / "v5e-mathlibonly-b5-cst2k-encode.toml")
    assert (s.lt, s.ly, s.lp, s.index_pool, s.k_max) == (1024, 512, 256, 1024, 128)
    assert s.refuse_geometry and s.proof_eos and s.stage == "encode"
    base = ViewSpec2.load(views / "v5e-mathlibonly-b5-cst2k.toml")
    assert not base.proof_eos and not base.refuse_geometry
