"""corpus_v5c's database sidecars read a row's OWN deps record and count target pointers.

The atlas keyed deps by name, first record wins; 1,351 names are declared in several FLT
environments with different deps, so it described some rows with another declaration's premises.
`shard_metrics.n_gold_unpointed` counted proof pointers only; on a target-pointer shard a slot only
the statement names is pointed in the TARGET."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "measure"))
sys.path.insert(0, str(REPO / "tools" / "corpus"))

import corpus_atlas  # noqa: E402
import shard_metrics  # noqa: E402


def test_the_atlas_keeps_each_modules_deps_and_counts_the_collision(tmp_path):
    p = tmp_path / "deps.jsonl"
    p.write_text("".join(json.dumps({"module": m, "decls": [
        {"full_name": "n", "module": m, "deps": [d]}]}) + "\n" for m, d in (("A", "x"), ("B", "y"))),
        encoding="utf-8")
    deps, collisions = corpus_atlas._load_deps(p)
    assert collisions == 1
    assert deps[("A", "n")]["deps"] == ("x",) and deps[("B", "n")]["deps"] == ("y",)
    assert deps["n"]["deps"] == ("x",)                       # the name key: first record wins


class _R:
    class manifest:
        class geometry:
            vocab_size = 100

    def __init__(self, proof, target):
        self._o, self._a = {}, {}
        for k, rows in (("proof", proof), ("target", target)):
            self._o[k] = np.cumsum([0] + [len(x) for x in rows])
            self._a[k] = np.array([t for x in rows for t in x], dtype=np.int64)


def test_a_slot_pointed_only_in_the_target_is_not_unpointed():
    r = _R(proof=[[1, 100, 2], [3]], target=[[101, 4], [102]])
    assert shard_metrics._gold_pointed(r, 2, np).tolist() == [2, 1]


def test_an_older_shard_counts_what_it_always_counted():
    r = _R(proof=[[100, 100, 101], []], target=[[1, 2], [3]])
    assert shard_metrics._gold_pointed(r, 2, np).tolist() == [2, 0]
