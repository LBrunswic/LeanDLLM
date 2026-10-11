"""X-062, the v5e `foundation` arm (`doc/v5e-foundation-pilot-2026-10-10.md`).

COMMIT 1 IS INERT, AND THIS FILE IS WHAT SAYS SO. The arm reuses [S43f]'s `none` runs as its
comparator, which is only legitimate while nothing they were trained under has moved. So the first
test re-derives all six [S43f] run hashes from the shipped configs and pins them to the values the
runs recorded in `$data_root/runs/s43f-*/metrics.jsonl` (read 2026-10-11). A later commit that
moves any of them voids the reuse (spec §4, rule 1), and this test is where that shows.

The arm's own tier carries a PLACEHOLDER `n_core` until the v5e program session commits
`config/views/cores/foundation.json`; `resolve_arm` must refuse every list that does not match
it, so no run can launch on the placeholder (the `lean_core` precedent: 256 before its list
existed).
"""
from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import pytest

from scmd.model.scmd import PILOT_V5E, PILOT_V5E_FOUNDATION, TIERS, V5E_FOUNDATION_N_CORE, V5E_V_TOK
from scmd.train import run as R
from scmd.train import v5e as V

CONFIGS = Path(__file__).resolve().parents[2] / "configs"
DB = "0b031c70b0ae2a672cf2dfcaa2d08dba827eb858b5475e24741334b4cddaed0a"

#: [S43f]'s six runs as recorded (`config_hash` in each run's first metrics record).
S43F_RUN_HASHES = {
    ("none", 1): "9b093f6cf1e2369f1ed315cac88a8b30e0bd5b579a579b27fc87d5e09fe3f05f",
    ("none", 2): "2a5adb6e35b32cb1f123b989ffe92d74be4c401636811647ad9b1636d0ddd479",
    ("leancore", 1): "92bd5d965496a2468cca432a20fd01c6e176196e72c0b337559d1ee46b943511",
    ("leancore", 2): "5205913e42f43510821c1319adfc06fb9ef56126c84dc3d712e33401c921286e",
    ("top100", 1): "4dc54824d8f7a4fb8fcb70bc94a68c55c80d7231ad39605fa00d2f7c48e091a8",
    ("top100", 2): "be4426ab054618948cb54ad662d3e3fa36cd92a3345a621d94246df52a6f39c4",
}


@pytest.mark.parametrize("arm,seed", sorted(S43F_RUN_HASHES))
def test_the_s43f_runs_still_re_derive_so_none_can_be_reused(arm, seed):
    spec = R.RunSpec.load(CONFIGS / f"pilot40m-v5e-{arm}.toml", [f"seed={seed}"])
    assert spec.config_hash() == S43F_RUN_HASHES[(arm, seed)]


def test_the_foundation_tier_differs_from_none_in_n_core_alone():
    diff = [f.name for f in dataclasses.fields(PILOT_V5E)
            if getattr(PILOT_V5E, f.name) != getattr(PILOT_V5E_FOUNDATION, f.name)]
    assert diff == ["n_core"]
    assert PILOT_V5E_FOUNDATION.n_core == V5E_FOUNDATION_N_CORE
    assert PILOT_V5E_FOUNDATION.vocab_size == V5E_V_TOK
    assert PILOT_V5E_FOUNDATION.v_out == V5E_V_TOK + V5E_FOUNDATION_N_CORE
    assert 0 < V5E_FOUNDATION_N_CORE <= 500, "the maintainer's cap is ~500 static tokens"


def test_the_foundation_tier_is_registered_and_names_its_arm():
    assert TIERS["pilot_v5e_foundation"] is PILOT_V5E_FOUNDATION
    assert V.ARM_OF_TIER["pilot_v5e_foundation"] == "foundation"
    assert V.arm_of("pilot_v5e_foundation") == "foundation"


def test_no_run_can_launch_before_the_list_is_committed():
    """Until `config/views/cores/foundation.json` exists the arm is refused; once it exists its
    length must be the tier's `n_core` (the placeholder is replaced in the commit that freezes
    it)."""
    p = V.committed_cores_root() / "foundation.json"
    if p.is_file():
        assert len(json.loads(p.read_text())["constants"]) == V5E_FOUNDATION_N_CORE
    else:
        with pytest.raises(V.V5eError, match="no core list"):
            V.resolve_arm("foundation", None, PILOT_V5E_FOUNDATION, database_id=DB)


def test_a_list_whose_length_is_not_the_tiers_n_core_is_refused(tmp_path):
    doc = {"format": "scmd-view-core/1", "arm": "foundation", "recipe": "test",
           "source": {"database_id": DB}, "n_train_rows": 0,
           "constants": [{"name": n, "decl_uid": ""} for n in ("Eq", "And", "Nat")]}
    (tmp_path / "foundation.json").write_text(json.dumps(doc))
    with pytest.raises(V.V5eError, match="n_core"):
        V.resolve_arm("foundation", None, PILOT_V5E_FOUNDATION, database_id=DB,
                      cores_root=tmp_path)
