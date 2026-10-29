"""WP-M batch B14 (v6 generation 1): `scmd/model/scmd.py`'s tree/core_shown refusal, two comments.

  * V13-01, the survey half. `ScmdConfig` refused `tree` with `core_shown` while the tree decoder
    skipped `core_input`; maintainer ruling R20 (2026-10-25: A4 = A0 + tree) lifted the refusal and
    the tree decoder applies the core (`test_model_tree.py::
    test_a_core_leaf_reads_the_showing_slots_content_in_the_tree_decoder`). The survey now pins
    WHICH builds carry both switches: every committed config's `run.model_tier` is a registered
    tier, the run adds only `causal`, `dropout_dec`, `init_seed` and a tree tier's sidecar
    `n_cons`/`n_slots` to it (`scmd.train.run`'s `build_model` call), and the registered tiers with
    both are exactly A4's v6 pair; every other tree tier a config reaches is a hidden-core v5e one.
  * X4-02 / X4-03. Two comments stated a guard the code does not hold. Each is checked against the
    code it describes, so the next drift is a red test rather than a sentence a later reader trusts.
"""

from __future__ import annotations

import inspect
from pathlib import Path

import pytest

pytest.importorskip("torch")

from scmd.common.config import load_toml  # noqa: E402
from scmd.model import scmd as S  # noqa: E402

CONFIGS = Path(__file__).resolve().parents[2] / "configs"


def _comment_above(anchor: str) -> str:
    """The `#:` block directly above the one line of `scmd/model/scmd.py` that starts with `anchor`,
    whitespace-normalised so a phrase wrapping across lines still matches."""
    lines = inspect.getsource(S).splitlines()
    at = [i for i, ln in enumerate(lines) if ln.strip().startswith(anchor)]
    assert len(at) == 1, (anchor, at)
    block, i = [], at[0] - 1
    while i >= 0 and lines[i].strip().startswith("#:"):
        block.append(lines[i].strip()[2:])
        i -= 1
    assert block, f"no `#:` comment above {anchor!r}"
    return " ".join(" ".join(reversed(block)).split())


#: R20 (2026-10-25): the registered tiers that combine `tree` with `core_shown` — A4's v6 tiers.
TREE_CORE_SHOWN = {"pilot_v6_tree", "micro_v6_tree"}


def test_only_a4s_v6_tiers_combine_tree_with_core_shown():
    paths = sorted(CONFIGS.glob("*.toml"))
    assert paths, CONFIGS
    tiers = {p.name: load_toml(p)["run"]["model_tier"] for p in paths}
    assert not {n: t for n, t in tiers.items() if t not in S.TIERS}
    assert {t for t, c in S.TIERS.items() if c.tree and c.core_shown} == TREE_CORE_SHOWN
    # the tree tiers the configs reach: the hidden-core v5e ones, and A4's v6 tier where it is
    reached = {t for t in tiers.values() if S.TIERS[t].tree}
    assert reached and all(S.TIERS[t].n_core == 0 for t in reached - TREE_CORE_SHOWN), reached


def test_the_index_pool_comment_says_what_the_contract_does():
    """X4-02: `V5E_INDEX_POOL`'s comment said `scmd.train.v5e.contract` "refuses a view whose
    `index_pool` differs". Since R9 (2026-10-20; the relaxation kept under R16) a model pool LARGER
    than the view's audited H is admitted and recorded as `model_index_pool`, and only a smaller one
    is refused. `test_train_v5e.py`'s
    `test_a_model_pool_larger_than_the_views_audited_h_is_admitted_and_recorded` pins the behaviour;
    this pins the comment to it."""
    from scmd.train import v5e as V5

    block = _comment_above("V5E_INDEX_POOL: Final[int] =")
    assert "refuses a view whose `index_pool` differs" not in block, block
    assert "SMALLER" in block and "`model_index_pool`" in block, block
    assert '"model_index_pool"' in inspect.getsource(V5.contract)


def test_the_dropout_dec_comment_says_whether_matched_fields_holds_it():
    """X4-03: `ScmdConfig.dropout_dec`'s comment said "exactly why `MATCHED_FIELDS` forbids it", and
    `scmd.train.run.MATCHED_FIELDS` holds no dropout key, so two arms whose configs differ in
    `optim.dropout_dec` pass `matched_pair_diff`. Whether it should join the tuple is the
    maintainer's call (X4-03's ruling question); the comment says what the tuple holds TODAY, and
    this goes red if either side moves without the other."""
    from scmd.train.run import MATCHED_FIELDS

    member = "dropout_dec" in MATCHED_FIELDS
    block = _comment_above("dropout_dec: float = 0.0")
    assert ("`MATCHED_FIELDS` forbids it" in block) == member, block
    assert ("NOT in `scmd.train.run.MATCHED_FIELDS`" in block) == (not member), block
