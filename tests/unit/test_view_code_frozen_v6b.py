"""The v6b view-code FREEZE, as a red test (WP-P Phase 0, 2026-10-25).

The v6b encode view is built from the frozen checkout 769e45c (`v6/wp-o-v6b-holdout`), and the
view records that checkout's `scmd.data.view.spec.code_sha()` — one sha256 over every
`scmd/data/view/*.py` and the vendored reader. A launch compares it to the running code
(`scmd.train.v5e.view_code_check`), so any edit to those files on the line that trains on v6b
turns `view_code_same` False for every v6 run (WP-M V07-05). The orchestrator relayed the rule on
2026-10-24: nothing may change `scmd/data/view/*.py` on the integration line until the build
finishes, and gen1 must carry WP-O's view code unchanged.

This literal is the code sha recomputed at 769e45c. The v6b view landed 2026-10-26 and the re-pin
(WP-P7, Phase 3) checks it against the manifest's recorded `view.code_sha` on the real view — the view
the v6 configs pin, read through `data.shard` — in the `measure` tier, where a missing view is a
session error and never a skip.
"""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

import pytest

from scmd.data.view import spec

REPO = Path(__file__).resolve().parents[2]

#: `spec.code_sha()` at 769e45c, the checkout the v6b encode view is built from.
V6B_BUILD_CODE_SHA = "0f8b29da09edd1ebb23eaa29c737d9a710722d4383d2851fe32dd4f3b819cccc"


def test_the_view_code_is_the_v6b_build_s():
    """Red the moment any view file or the vendored reader moves: the change would make every v6
    run's `view_code_same` False against the view it trains on. Moving this literal needs a
    rebuild of the view (or a ruling), not an edit."""
    assert spec.code_sha() == V6B_BUILD_CODE_SHA


@pytest.mark.measure
def test_the_view_the_v6_configs_pin_was_built_from_this_code(host_cfg, artifact_sha):
    """The other half of the freeze, on the real view: `<shard_root>/<pilot40m-v6.toml's data.shard>`
    (corpus_v6b_ml_view since WP-P7) records `view.code_sha` == the literal above, and its `view_id`
    is the one the configs pin — so `view_code_check` reads `view_code_same = True` for every v6 run
    on this line and a gate launch is not refused for code drift (V07-05 moot on v6b). The v6a view
    the configs pinned before (built at b3e32eb, `422073515e81…`) fails this, which is why the
    configs moved with the freeze rather than the freeze with the configs."""
    data = tomllib.loads((REPO / "configs" / "pilot40m-v6.toml").read_text(encoding="utf-8"))["data"]
    man = Path(host_cfg.shard_root) / data["shard"] / "manifest.json"
    if not man.is_file():
        pytest.fail(f"the `measure` tier needs {man}. A missing artifact for a SELECTED tier is a "
                    "session error, not a skip.")
    artifact_sha(man)
    view = json.loads(man.read_text(encoding="utf-8"))["view"]
    assert view["code_sha"] == V6B_BUILD_CODE_SHA, (
        f"{man}: built from view code {view['code_sha'][:16]}…, the frozen literal is "
        f"{V6B_BUILD_CODE_SHA[:16]}… — a launch on it would read view_code_same = False")
    assert view["view_id"] == data["view_id"]
    from scmd.train.v5e import view_code_check
    assert view_code_check({"view": view})["view_code_same"] is True
