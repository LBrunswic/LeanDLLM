"""The shard-row join: why it is positional, and the witness that makes it checkable.

`decls.txt` is not unique, so a name is not a key. These tests build a shard whose rows include a
DUPLICATED name declared in two different modules — the shape corpus_v5b carries 995 times over
3,100 rows — and pin that the ordinal join recovers the right declaration for each while the name
join does not. The negative control is the point: the reason for the extra array has to stay
measurable, or a later reader will simplify it away.
"""

from __future__ import annotations

import numpy as np
import pytest

from scmd.common.schemas import SHARD_SCHEMA
from scmd.data.atlas import METRICS_U16_COLUMNS
from scmd.data.shard import (Example, Manifest, ShardGeometry, ShardReader, write_shard)

V = 16384


def _geom() -> ShardGeometry:
    return ShardGeometry(vocab_size=V)


def _manifest(geom: ShardGeometry) -> Manifest:
    return Manifest(schema=SHARD_SCHEMA, corpus_id="cid", tokenizer_id="tok", geometry=geom,
                    n_examples=0, split="file", seed=0)


def _shard(tmp_path, rows):
    """rows: [(decl, ordinal|None, proof ids)] -> a written shard directory."""
    geom = _geom()
    exs = []
    for decl, o, proof in rows:
        prov = () if o is None else (o >> 16, o & 0xFFFF)
        exs.append(Example(decl=decl, target=[1, 2], proof=list(proof),
                           premises=[[7]], deps=["p"], prov=prov))
    write_shard(tmp_path, iter(exs), manifest=_manifest(geom), geom=geom)
    return ShardReader(tmp_path, check_geometry=False)


# ── the join ─────────────────────────────────────────────────────────────────────────────────────

def test_the_ordinal_join_recovers_the_right_declaration_including_the_duplicates(tmp_path):
    # An atlas over a records file whose declaration stream is:
    #   0 Foo.a (module A) · 1 Dup.name (module A) · 2 Bar.b (module B) · 3 Dup.name (module B)
    atlas_names = ["Foo.a", "Dup.name", "Bar.b", "Dup.name"]
    atlas_module = np.asarray([0, 0, 1, 1], dtype=np.int32)   # A, A, B, B
    # the shard emitted rows 1 and 3 — BOTH called `Dup.name`, from different modules
    r = _shard(tmp_path, [("Dup.name", 1, [5]), ("Dup.name", 3, [6])])

    ords = r.decl_ords()
    assert list(ords) == [1, 3]
    got = atlas_module[ords]
    assert list(got) == [0, 1], "each row must resolve to the module it actually came from"
    # the witness is total and free
    assert [atlas_names[o] for o in ords] == list(r.decls)


def test_a_name_join_loses_the_duplicates_and_the_ordinal_join_does_not(tmp_path):
    """The negative control. Without it, the reason for `prov` stops being measurable."""
    atlas_names = ["Foo.a", "Dup.name", "Bar.b", "Dup.name"]
    atlas_module = np.asarray([0, 0, 1, 1], dtype=np.int32)
    r = _shard(tmp_path, [("Dup.name", 1, [5]), ("Dup.name", 3, [6])])

    by_name: dict[str, list[int]] = {}
    for i, nm in enumerate(atlas_names):
        by_name.setdefault(nm, []).append(i)
    name_join = [by_name[nm][0] for nm in r.decls]          # first-wins, as every consumer does
    assert list(atlas_module[name_join]) == [0, 0]          # WRONG: both attributed to module A
    assert list(atlas_module[r.decl_ords()]) == [0, 1]      # right


def test_the_name_witness_catches_a_shard_and_an_atlas_that_are_not_a_pair(tmp_path):
    atlas_names = ["Other.x", "Other.y"]
    r = _shard(tmp_path, [("Foo.a", 0, [5])])
    assert atlas_names[r.decl_ords()[0]] != r.decls[0]


def test_a_prov_less_shard_offers_no_exact_join_at_all(tmp_path):
    r = _shard(tmp_path, [("Foo.a", None, [5])])
    assert not r.has_prov and r.decl_ords() is None


# ── the free columns ─────────────────────────────────────────────────────────────────────────────

def test_premise_uses_counts_repetition_and_distinct_counts_slots(tmp_path):
    """A proof citing one premise three times USES it three times and supervises ONE slot."""
    geom = _geom()
    ex = Example(decl="d", target=[1], proof=[9, V + 0, 9, V + 0, V + 1, V + 0],
                 premises=[[7], [8]], deps=["p", "q"], prov=(0, 0))
    write_shard(tmp_path, iter([ex]), manifest=_manifest(geom), geom=geom)
    r = ShardReader(tmp_path, check_geometry=False)
    ids = np.asarray(r._a["proof"], dtype=np.int64)
    uses = int((ids >= V).sum())
    distinct = len({int(t) - V for t in ids if t >= V})
    assert uses == 4 and distinct == 2
    assert int(np.diff(np.asarray(r._o["premise_len"]))[0]) - distinct == 0


def test_the_six_frozen_metrics_columns_keep_their_names_and_positions():
    """`geometry_selection` selects by these names; a widened sidecar must stay readable."""
    assert METRICS_U16_COLUMNS[:6] == ("target_len", "proof_len", "n_premises",
                                       "max_premise_len", "sum_premise_len", "n_spans")


def test_the_appended_metrics_columns_are_the_pointer_ones():
    assert METRICS_U16_COLUMNS[6:] == ("n_prem_uses", "n_prem_uses_distinct", "n_gold_unpointed")


def test_geometry_selection_still_reads_the_widened_sidecar_by_name():
    from scmd.data.shard import geometry_selection
    n = 4
    cols = {c: np.zeros(n, dtype=np.int64) for c in METRICS_U16_COLUMNS}
    cols["target_len"][:] = [10, 200, 10, 10]
    cols["proof_len"][:] = [10, 10, 500, 10]
    cols["n_premises"][:] = [1, 1, 1, 99]
    cols["max_premise_len"][:] = [5, 5, 5, 5]
    keep, drops, _ = geometry_selection(
        cols, {"lt": 8192, "ly": 16384, "lp": 256, "k_max": 208, "name_lp": 8},
        {"lt": 128, "ly": 384, "lp": 80, "k_max": 64, "name_lp": 8})
    assert keep == [0]
    assert drops == {"over_lt": 1, "over_ly": 1, "over_kmax": 1}


@pytest.mark.parametrize("ordinal", [0, 65535, 65536, 849_936])
def test_every_ordinal_the_corpus_can_produce_round_trips(tmp_path, ordinal):
    r = _shard(tmp_path, [("Foo.a", ordinal, [5])])
    assert int(r.decl_ords()[0]) == ordinal
