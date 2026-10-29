"""The v6 generation's configs (`configs/*-v6*.toml`, written by WP-A), held to the deck's r4 rules
that a config can carry (review F7).

`[eval].draws` defaults to 2 (`scmd.train.evalspec.EvalSpec.draws`), the default every committed
`design_sha` was computed under, so it is NOT changed; the deck's A0 sets 4 and A1/A5 inherit it, and
the r4 change list (#14) says every v6 config sets it explicitly. A config that forgot would score
its held-out curve with half the t-grid and nothing would say so — this is where it is said.

Until WP-A lands there is no v6 config, and the parametrisation below is empty: pytest reports the
module as skipped-by-emptiness rather than green-by-vacuity, and the first `-v6` config lights it.
"""
from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
CONFIGS = REPO / "configs"


def _is_tree(path: Path) -> bool:
    """A code-tree config (`data.source = "tree"`): A4 (`pilot40m-v6-tree.toml`, X-082 / R20)."""
    from scmd.common.config import resolve
    return str((resolve(path).get("data") or {}).get("source", "")) == "tree"


#: The FLAT v6 configs, which score the in-loop held-out eval; a tree config has no in-loop eval
#: (`scmd.train.run._build_evaluator` refuses it on a tree source) and is held to that below instead.
V6_ALL = sorted(p for p in CONFIGS.glob("*-v6*.toml"))
V6_CONFIGS = [p for p in V6_ALL if not _is_tree(p)]
V6_TREE_CONFIGS = [p for p in V6_ALL if _is_tree(p)]


def _raw_eval_table(path: Path) -> dict:
    """The `[eval]` table as WRITTEN in this file (not inherited through `include`)."""
    return dict(tomllib.loads(path.read_text(encoding="utf-8")).get("eval") or {})


@pytest.mark.skipif(not V6_CONFIGS, reason="no configs/*-v6*.toml yet (WP-A writes them); the "
                                           "check lights with the first one")
@pytest.mark.parametrize("path", V6_CONFIGS, ids=lambda p: p.name)
def test_every_v6_config_sets_eval_draws_to_4_explicitly(path):
    """Explicitly: in the file itself or in a file it includes — a chain of includes is still a
    declaration — but never by the `EvalSpec` default, which is 2 and stays 2."""
    from scmd.common.config import resolve
    from scmd.train.run import RunSpec

    chain = [path]
    seen_draws = None
    while chain:
        p = chain.pop()
        raw = tomllib.loads(p.read_text(encoding="utf-8"))
        ev = raw.get("eval") or {}
        if "draws" in ev and seen_draws is None:
            seen_draws = int(ev["draws"])
        inc = raw.get("include")
        if inc:
            chain.append(p.parent / inc)
    assert seen_draws == 4, (f"{path.name}: [eval].draws must be written as 4 (the deck); found "
                             f"{seen_draws!r} — the EvalSpec default (2) is not a declaration")
    spec = RunSpec.load(path)
    assert spec.eval_spec.enabled and spec.eval_spec.draws == 4, path.name
    assert resolve(path)["eval"]["draws"] == 4


def test_the_v6_tree_config_is_the_one_tree_config_and_turns_the_in_loop_eval_off():
    """A4 inherits A0's `[eval]` (draws 4, …) and sets `enabled = false`: the in-loop eval has no
    tree path and is refused on a tree source, so the flat rule above does not apply to it — and a
    tree config that left it on would be refused at launch, which this reads at parse time."""
    from scmd.train.run import RunSpec

    assert [p.name for p in V6_TREE_CONFIGS] == ["pilot40m-v6-tree.toml"]
    for p in V6_TREE_CONFIGS:
        assert _raw_eval_table(p) == {"enabled": False}, p.name
        spec = RunSpec.load(p)
        assert not spec.eval_spec.enabled and spec.source == "tree" and spec.eval_spec.draws == 4


def test_the_eval_draws_default_is_still_2_so_no_committed_design_sha_moves():
    from scmd.train.evalspec import EvalSpec

    assert EvalSpec().draws == 2 and EvalSpec.from_mapping({}).draws == 2
