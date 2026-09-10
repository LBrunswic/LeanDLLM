"""`data.max_proof_tokens`: the population the loop draws from and the count the identity checks.

THE TEST THIS FILE ADDS WAS NAMED IN A COMMENT AND DID NOT EXIST. `scmd/train/run.py:1274` cites
`test_the_identity_count_is_the_universe_the_loop_will_train_on` as the reason the split check and
`ShardSource.universe_for` "cannot disagree", and a grep for that name over the whole tree returned
the comment and nothing else — WR-79's shape, one layer down: a guarantee held up by prose.

It matters more now than when it was written. `data.max_proof_tokens` filters BOTH sides — the rows
`universe_for` hands the loop and the number `data.n_examples` is compared against — and the two are
separate code paths reading separate files (`ShardReader.proof_lengths` against a direct
`np.fromfile` on `proof.off`). Two rules that must agree, written twice, is exactly the shape a
named test should hold.
"""

from __future__ import annotations

import json
import types
from pathlib import Path

import numpy as np
import pytest

from scmd.train.run import RunError, ShardSource, _apply_proof_cap  # noqa: PLC2701

SPLITS = ("file", "temporal", "novel_premises")


def _shard(root: Path, name: str, lengths: list[int], assign: list[dict[str, str]]) -> Path:
    d = root / name
    d.mkdir(parents=True)
    decls = [f"Mathlib.M0.thm_{i}" for i in range(len(lengths))]
    (d / "decls.txt").write_text("".join(f"{n}\n" for n in decls), encoding="utf-8")
    off = np.concatenate([[0], np.cumsum(lengths)]).astype(np.int64)
    off.tofile(d / "proof.off")
    (d / "manifest.json").write_text(
        json.dumps({"corpus_id": "test", "n_examples": len(lengths)}), encoding="utf-8")
    (d / "splits.json").write_text(
        json.dumps({"assignment": dict(zip(decls, assign))}), encoding="utf-8")
    return d


class _Reader:
    def __init__(self, d: Path, lengths: list[int]):
        self.decls = (d / "decls.txt").read_text(encoding="utf-8").split("\n")[:-1]
        self._lens = np.array(lengths, dtype=np.int64)

    def proof_lengths(self):
        return self._lens


@pytest.fixture
def world(tmp_path):
    #: 12 rows: lengths 10, 20, ... 120, and rows 0, 3, 6, 9 held out of `file`.
    lengths = [10 * (i + 1) for i in range(12)]
    assign = [{s: ("test" if (i % 3 == 0 and s == "file") else "train") for s in SPLITS}
              for i in range(12)]
    d = _shard(tmp_path, "corpus_t", lengths, assign)
    cfg = types.SimpleNamespace(shard_root=tmp_path)
    return cfg, d, lengths, _Reader(d, lengths)


def _spec(**kw):
    base = {"split": "file,temporal,novel_premises", "split_names": SPLITS,
            "max_proof_tokens": 0, "shard": "corpus_t"}
    return types.SimpleNamespace(**{**base, **kw})


def test_the_identity_count_is_the_universe_the_loop_will_train_on(world):
    """Both sides, at every cap, including the ones that change nothing."""
    cfg, _d, lengths, reader = world
    n_split = sum(1 for i in range(12) if i % 3)
    # 20 is the shortest TRAINABLE row (row 0 is held out of `file`), so every cap
    # here selects at least one — the empty case is its own test below.
    for cap in (0, 20, 45, 80, 120, 500):
        spec = _spec(max_proof_tokens=cap)
        rows = ShardSource.universe_for(cfg, spec, reader)
        assert rows is not None
        assert _apply_proof_cap(cfg, spec, n_split) == len(rows), cap


def test_the_cap_applies_without_a_split_too(world):
    cfg, _d, _lengths, reader = world
    spec = _spec(split="", split_names=(), max_proof_tokens=45)
    rows = ShardSource.universe_for(cfg, spec, reader)
    assert rows == (0, 1, 2, 3)                       # lengths 10, 20, 30, 40
    assert _apply_proof_cap(cfg, spec, 12) == 4


def test_no_cap_and_no_split_is_still_the_whole_shard(world):
    """`0` must mean "every row" or the key is not inert, and inert is what lets it ship."""
    cfg, _d, _lengths, reader = world
    spec = _spec(split="", split_names=(), max_proof_tokens=0)
    assert ShardSource.universe_for(cfg, spec, reader) is None
    assert _apply_proof_cap(cfg, spec, 12) == 12


def test_a_cap_that_selects_nothing_is_refused_rather_than_trained_on(world):
    cfg, _d, _lengths, reader = world
    spec = _spec(max_proof_tokens=1)
    with pytest.raises(RunError, match="selects 0"):
        ShardSource.universe_for(cfg, spec, reader)
