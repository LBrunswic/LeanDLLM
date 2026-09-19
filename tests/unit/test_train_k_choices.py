"""`data.k_choices`: a TRAINING arm drawing from fewer BASE slots, and nothing else moving with it.

[S38b] measured proving fall with the number of slots at EVALUATION (complement pass@32 0.111 at K 8
against 0.063 at K 64). Whether training on fewer slots helps is the next question, and it needs the
knob to be three things at once: inert when absent (every shipped hash stays), confined to the
training source (the in-loop held-out curve and every eval keep the headline distribution), and
unable to break the sufficiency guarantee (a target with more gold than the draw still gets K raised).
"""
from __future__ import annotations

from pathlib import Path

import pytest

from scmd.common.schemas import K_CHOICES
from scmd.data.dataset import DatasetError, EpochSpec, ScmdDataset
from scmd.data.distractors import PremisePools
from scmd.data.names import NamePool
from scmd.train.run import RunSpec, ShardSource

REPO = Path(__file__).resolve().parents[2]
V = 1000


class _Geom:
    vocab_size = V


class _Manifest:
    geometry = _Geom()


class _Reader:
    manifest = _Manifest()

    def __len__(self) -> int:
        return 200

    def example(self, i: int) -> dict:
        n_deps = 20 if i % 10 == 0 else 2
        return {"decl": f"Mathlib.M0.thm_{i}", "target": [1, 2, 3],
                "proof": [5, V + 0, 6], "premises": [[100 + j] for j in range(n_deps)]}


POOLS = PremisePools.build({f"Mathlib.M{m}.lemma_{i}": f"Mathlib.M{m}"
                            for m in range(30) for i in range(12)})
TOKENS = {n: [7, 8, 9] for n in POOLS.universe}
NAMES = NamePool(names=tuple(f"nm{i}" for i in range(128)),
                 tokens=tuple((900 + i,) for i in range(128)), seed=0, name_lp=1)
DEPS = {f"Mathlib.M0.thm_{i}": [f"Mathlib.M{1 + j % 29}.lemma_{j % 12}"
                                  for j in range(20 if i % 10 == 0 else 2)] for i in range(200)}


def _ds(**kw) -> ScmdDataset:
    return ScmdDataset(_Reader(), pools=POOLS, slot_tokens=TOKENS, deps_by_decl=DEPS, names=NAMES,
                       spec=EpochSpec(0, 3, 10), **kw)


def test_absent_is_the_headline_distribution_and_every_shipped_config_resolves_to_it():
    for rel in ("configs/pilot40m.toml", "configs/pilot40m-round.toml", "configs/main150m.toml"):
        spec = RunSpec.load(REPO / rel)
        assert spec.k_choices == "" and spec.train_k_choices is None
    a, b = _ds(), _ds(k_choices=None)
    assert [a[i].k for i in range(200)] == [b[i].k for i in range(200)]


def test_a_restricted_arm_draws_only_its_choices_where_the_gold_fits():
    d = _ds(k_choices=(8, 16))
    few = [d[i].k for i in range(200) if i % 10]
    assert set(few) == {8, 16}


def test_the_sufficiency_raise_still_reaches_past_the_restricted_choices():
    d = _ds(k_choices=(8, 16))
    assert {d[i].k for i in range(0, 200, 10)} == {32}


def test_the_draw_is_pure_and_survives_an_epoch_change():
    d = _ds(k_choices=(8, 16))
    assert [d[i].k for i in range(50)] == [d[i].k for i in range(50)]
    e = d.epoch(4)
    assert e.k_choices == (8, 16) and {e[i].k for i in range(1, 200) if i % 10} <= {8, 16}


@pytest.mark.parametrize("bad", [(4,), (8, 12), ()])
def test_a_choice_outside_K_CHOICES_is_refused(bad):
    with pytest.raises(DatasetError):
        _ds(k_choices=bad)


def test_the_heldout_view_is_the_headline_distribution_whatever_training_draws():
    restricted, headline = _ds(k_choices=(8,)), _ds()
    src = ShardSource(restricted)
    src.set_heldout_epoch(3)
    assert [src.ds[i].k for i in range(200)] == [headline[i].k for i in range(200)]
    src.set_epoch(3)
    assert {src.ds[i].k for i in range(200) if i % 10} == {8}


def test_the_key_parses_from_a_set_and_moves_the_hash_only_when_declared():
    base = RunSpec.load(REPO / "configs/pilot40m-round.toml")
    cfg = {k: (dict(v) if isinstance(v, dict) else v) for k, v in base.resolved.items()}
    cfg["data"]["k_choices"] = "8,16"
    spec = RunSpec.from_resolved(cfg)
    assert spec.train_k_choices == (8, 16) and set(spec.train_k_choices) <= set(K_CHOICES)
    assert spec.config_hash() != base.config_hash()
