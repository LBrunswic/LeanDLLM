"""The frozen evaluation populations, pinned so that regenerating one turns a test RED.

THE PRECEDENT THIS EXISTS FOR IS S15's GOLD ORACLE, AND IT COST REAL TIME. Regenerating
`gold_oracle.jsonl` after an extractor change produced 200 declarations sharing ZERO rows with the
committed set — and a control build at the change's parent reproduced the NEW draw, so the drift was
latent rather than caused by it. A moving draw silently voids every test keyed to declaration NAMES.
The repair there was to make the draw an INPUT (`gold-fixtures --names-from <committed fixture>`);
this file is the same repair for the populations every pass@k figure in the 2026-09 round is keyed
to.

WHY THE RISK IS LIVE RATHER THAN THEORETICAL. `tools/measure/target_populations.py:122` draws with
`sorted(python_random(seed).sample(pool_names, n))` — deterministic given the POOL and the seed, and
the pool is `shard.decls` filtered by `splits.json`. So the draw is stable exactly as long as nobody
rebuilds the shard, and corpus_v2_ms32k has been rebuilt before. Checked 2026-09-11: the three
`population_sha` values appear in NO test and in NO `gates.toml` block, so nothing anywhere would
have noticed.

AND THEY CANNOT BE PINNED BY PATH, WHICH IS WHY THE NAMES ARE COMMITTED HERE. The populations live
under `$data_root`, which is "not a `.gitignore` entry but a path that cannot be committed at all" —
so a fixture that merely recorded their sha would still be trusting a file nobody can review. 54 KB
of names makes membership re-derivable from the repo, which is what a downstream gate needs: P16
(corpus_v5) inherits these populations without having constructed them, and its freeze check against
them is worthless if they can move underneath it.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from scmd.common.paths import load_host_config

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "eval_populations.json"
pytestmark = pytest.mark.cpu_int


@pytest.fixture(scope="module")
def pinned():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))["populations"]


def test_the_three_populations_are_pinned_with_their_sizes_and_shas(pinned):
    assert set(pinned) == {"heldout600", "train400", "pinned200"}
    assert [pinned[k]["n"] for k in ("heldout600", "train400", "pinned200")] == [600, 400, 200]
    for k, e in pinned.items():
        assert len(e["names"]) == e["n"], k
        assert len(set(e["names"])) == e["n"], f"{k}: a population with a duplicate name is not a set"
        got = hashlib.sha256("\n".join(e["names"]).encode()).hexdigest()
        assert got == e["names_sha256"], f"{k}: the committed names do not hash to the committed sha"


def test_heldout600_and_the_pinned_200_are_disjoint(pinned):
    """The complement stratum's whole meaning. `heldout600.meta.json` records
    `n_excluded_by_exclude = 200`, i.e. the pinned set was removed from the pool before the draw —
    so an overlap would mean the exclusion silently stopped working."""
    assert not (set(pinned["heldout600"]["names"]) & set(pinned["pinned200"]["names"]))


def test_every_pair_of_populations_is_disjoint(pinned):
    """All THREE pairs, not the two the round happened to rely on.

    `train400 ∩ pinned200 = 0` holds today and was unpinned until the first external consumer of
    this fixture tripped over its absence. It matters for one thing: `train400` is the memorisation
    control, and if it were ever read against a model whose pass@k is reported on the pinned 200, an
    overlap would be a set scoring itself. Cheap to assert, and the cost of not asserting it is a
    number nobody would question.
    """
    from itertools import combinations

    for a, b in combinations(sorted(pinned), 2):
        assert not (set(pinned[a]["names"]) & set(pinned[b]["names"])), f"{a} and {b} overlap"


def test_the_provenance_asymmetry_is_declared_rather_than_missing(pinned):
    """`pinned200` carries no `population_sha`, `seed` or `shard` and the other two do.

    That is correct, not incomplete: it was not produced by `target_populations.py`'s seeded draw,
    so there is no seed to record and no meta file for it exists on any host. A consumer looping the
    three and reading `population_sha` breaks on it — which is exactly what happened to this
    fixture's first external consumer — so every entry declares `provenance` and the absence is
    readable as a fact.
    """
    for k, e in pinned.items():
        assert e.get("provenance"), f"{k} declares no provenance"
    assert "hand-pinned" in pinned["pinned200"]["provenance"]
    assert "population_sha" not in pinned["pinned200"]
    for k in ("heldout600", "train400"):
        assert pinned[k]["population_sha"] and pinned[k]["seed"] and pinned[k]["shard"]


def test_train400_does_not_intersect_the_held_out_population(pinned):
    """`train400` is the memorisation control: rows the model TRAINED on. A name in both would make
    the 1.94x memorisation gap a comparison of a set with itself."""
    assert not (set(pinned["train400"]["names"]) & set(pinned["heldout600"]["names"]))


@pytest.mark.measure
def test_the_files_on_this_host_still_match_what_is_pinned(pinned):
    """The guard that actually fires when someone regenerates a population.

    `measure`-tiered because it reads `$data_root`; on a host without the artifacts it is deselected
    rather than passing vacuously. A FAILURE HERE IS NOT A STALE FIXTURE — it means the population
    moved, and every pass@k figure keyed to it needs re-deriving before the fixture is updated.
    """
    root = Path(load_host_config().data_root)
    for k, e in pinned.items():
        # `$data_root`-relative, because the fixture must read on a host whose data_root is not
        # node1's — the same reason nothing environmental in this project comes from `__file__`.
        p = root / e["rel_path"]
        if not p.is_file():
            pytest.skip(f"{p} not on this host")
        names = [json.loads(l)["decl"] for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
        assert names == e["names"], (
            f"{k}: {p} no longer matches the committed population. This is the S15 gold-oracle "
            "failure recurring — do NOT update the fixture until every figure keyed to this "
            "population has been re-derived.")
