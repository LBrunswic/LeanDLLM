"""WP-M batch B14 (v6 generation 1): what `scmd/model/scmd.py`'s guards say about existing builds.

  * V13-01, the survey half. `ScmdConfig` now refuses `tree` with `core_shown`
    (`test_model_tree.py::test_tree_with_core_shown_is_refused`). This shows the refusal moves no
    existing build: every committed config's `run.model_tier` is a registered tier, the run adds
    only `causal`, `dropout_dec`, `init_seed` and a tree tier's sidecar `n_cons`/`n_slots` to it
    (`scmd.train.run`'s `build_model` call), and no registered tier carries both switches.
"""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("torch")

from scmd.common.config import load_toml  # noqa: E402
from scmd.model import scmd as S  # noqa: E402

CONFIGS = Path(__file__).resolve().parents[2] / "configs"


def test_no_registered_tier_or_committed_config_combines_tree_with_core_shown():
    paths = sorted(CONFIGS.glob("*.toml"))
    assert paths, CONFIGS
    tiers = {p.name: load_toml(p)["run"]["model_tier"] for p in paths}
    assert not {n: t for n, t in tiers.items() if t not in S.TIERS}
    assert not [t for t, c in S.TIERS.items() if c.tree and c.core_shown]
    # the tree tiers the configs do reach are the hidden-core v5e ones
    reached = {t for t in tiers.values() if S.TIERS[t].tree}
    assert reached and all(S.TIERS[t].n_core == 0 for t in reached), reached

