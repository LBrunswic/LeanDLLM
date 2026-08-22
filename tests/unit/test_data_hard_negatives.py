"""The `retrieval_hard` tier must reach the TRAINING draw, not only the assembler's.

WHAT THIS GUARDS. Until S32, `scmd.train.run.ShardSource.from_host` built `ScmdDataset` without
`hard_by_decl`. The default is `{}`, so every training example drew `hard=()`, `draw` found the
`retrieval_hard` tier unable to supply, and `_redistribute` gave its pre-registered 65% share to
`sibling` and `random` — working exactly as designed and saying nothing anywhere.

Measured on node1 over 3,000 corpus_v2 targets at the curriculum endpoint, where §7.1 pre-registers
`[random 0.10, sibling 0.25, retrieval_hard 0.65]`:

    cmd_assemble  (hard passed)   random 0.1003  sibling 0.2431  retrieval_hard 0.6566
    training loop (hard EMPTY)    random 0.2100  sibling 0.7900  retrieval_hard 0.0000

`[S8b]`'s `tier_mix_end` and `tier_mix_maxdev` PASSED throughout, because `cmd_assemble` computes
them and `cmd_assemble` passes the cache. The gate measured a path the run did not take.

The tests below are `unit`: they use a synthetic pool, so they hold on both hosts and need no
corpus. What they pin is the WIRING and the CONSEQUENCE, which is where the defect lived — the
mechanism itself was never broken.
"""
from __future__ import annotations

import ast
import collections
import inspect
from pathlib import Path

from scmd.common.schemas import DISTRACTOR_TIERS
from scmd.data.distractors import PremisePools, RETRIEVAL_HARD, curriculum_weights, draw

REPO = Path(__file__).resolve().parents[2]


def _pools(n: int = 4000) -> PremisePools:
    mod = {f"P{i:05d}": f"M{i % 40}" for i in range(n)}
    return PremisePools.build(mod)


def test_an_empty_hard_list_silently_redistributes_the_tiers_pre_registered_share():
    """The consequence, stated as a measurement rather than as a warning.

    This is not a bug in `draw` — redistribution is the documented behaviour and the right one for
    a target whose module genuinely cannot supply siblings. It is what makes the omission upstream
    INVISIBLE, which is why it is pinned here rather than argued in a comment.
    """
    pools = _pools()
    hard = [f"P{i:05d}" for i in range(3000, 3200)]
    weights = curriculum_weights(1.0)
    assert dict(zip(DISTRACTOR_TIERS, weights))[RETRIEVAL_HARD] > 0.5, \
        "the endpoint mixture must actually ask for this tier, or the test proves nothing"

    got = collections.Counter()
    got_empty = collections.Counter()
    for i in range(300):
        d = draw(f"P{i:05d}", (), n=32, weights=weights, pools=pools, hard=hard,
                 seed=0, epoch=9, example_id=i)
        for t in d.tiers:
            got[t] += 1
        e = draw(f"P{i:05d}", (), n=32, weights=weights, pools=pools, hard=(),
                 seed=0, epoch=9, example_id=i)
        for t in e.tiers:
            got_empty[t] += 1

    n, n_e = sum(got.values()), sum(got_empty.values())
    assert got[RETRIEVAL_HARD] / n > 0.5, "with a list, the tier takes its share"
    assert got_empty[RETRIEVAL_HARD] == 0, "without one, it takes nothing"
    # ... and the share does not vanish: it lands on the easier tiers, which is why nothing broke.
    assert n_e == n, "the slots are still filled — that is what makes the loss silent"


def test_the_training_path_passes_hard_negatives_to_the_dataset():
    """The wiring, read off the SOURCE rather than exercised, because exercising it needs a shard.

    `ShardSource.from_host` is the only constructor on the training path. Asserting the keyword is
    present there is a weak test of a strong property; it is worth having because the defect was
    exactly a missing keyword, and it went unnoticed for every run this project has done.
    """
    from scmd.train import run as R

    import textwrap

    # dedent: `getsource` on a METHOD keeps its class-body indentation, which `ast.parse` refuses.
    tree = ast.parse(textwrap.dedent(inspect.getsource(R.ShardSource.from_host)))
    calls = [n for n in ast.walk(tree)
             if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "ScmdDataset"]
    assert calls, "ShardSource.from_host must construct ScmdDataset"
    for c in calls:
        kws = {k.arg for k in c.keywords}
        assert "hard_by_decl" in kws, (
            "ScmdDataset was constructed without `hard_by_decl`, so the retrieval_hard tier draws "
            "nothing and its pre-registered share is redistributed over sibling and random — "
            f"silently. Keywords present: {sorted(kws)}")


def test_the_absence_of_the_cache_is_reported_and_not_swallowed():
    """Tolerated, never silent. Only corpus_v2's cache exists, so a v3/v4 run legitimately has
    none — but "trained without hard negatives" must be a fact the record carries, not one an
    audit rediscovers. The provenance string is what travels into the run identity."""
    from scmd.data.inputs import load_hard_negatives

    lists, why = load_hard_negatives(REPO / "no" / "such" / "root")
    assert lists == {}
    assert why.startswith("ABSENT"), why
    assert "redistributed" in why, "the message must say what the absence COSTS, not just that it is"
