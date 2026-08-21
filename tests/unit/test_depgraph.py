"""`scmd.data.depgraph` — the S30 run-time channels, and above all the leakage rule.

`[S30].thresholds.gnn_no_target_dep_edge` is a unit-test row: the target's own `deps.jsonl` entry
IS `gold_deps`, so an adjacency that reads it hands the pointer head its answer. The test here is
the instrument that row names. Everything is synthetic and CPU — the channels are dict lookups
plus numpy, by design.
"""
from __future__ import annotations

import json

import numpy as np
import pytest

from scmd.data.assemble import Assembled
from scmd.data.dataset import collate
from scmd.data.depgraph import (SIG_ATOMS_MAX, SIG_PAD, load_dep_index, load_sig_index,
                                slot_adjacency, slot_sig_ids)

K = 8


@pytest.fixture()
def dep_index(tmp_path):
    rows = {"decls": [
        # The TARGET cites p0 and p1 — exactly the row the adjacency must never read.
        {"full_name": "T.target", "deps": ["P.p0", "P.p1"]},
        {"full_name": "P.p0", "deps": ["P.p1", "Ambient.x"]},
        {"full_name": "P.p1", "deps": []},
        {"full_name": "P.p2", "deps": ["P.p0", "P.p2"]},   # self-citation: resolver artifact
    ]}
    f = tmp_path / "deps.jsonl"
    f.write_text(json.dumps(rows) + "\n", encoding="utf-8")
    return load_dep_index(f)


def test_load_dep_index_reads_module_records(dep_index) -> None:
    assert dep_index["P.p0"] == frozenset({"P.p1", "Ambient.x"})
    assert dep_index["P.p1"] == frozenset()


def test_no_target_dep_edge_even_when_the_row_names_every_slot(dep_index) -> None:
    """THE LEAKAGE RULE. `T.target`'s dep row cites p0 and p1, which occupy slots 0 and 1 — and
    node 0 must still be edgeless, because those edges are the labels."""
    adj = slot_adjacency("T.target", ["P.p0", "P.p1", "P.p2"], dep_index, k_max=K)
    assert not adj[0, :].any() and not adj[:, 0].any()


def test_premise_premise_edges_are_directed_as_stored(dep_index) -> None:
    adj = slot_adjacency("T.target", ["P.p0", "P.p1", "P.p2"], dep_index, k_max=K)
    assert adj[1, 2]            # p0 cites p1
    assert not adj[2, 1]        # p1 cites nothing — symmetrisation is the refiner's job
    assert adj[3, 1]            # p2 cites p0
    assert not adj[3, 3]        # self-edge excluded


def test_pad_slots_are_all_false(dep_index) -> None:
    adj = slot_adjacency("T.target", ["P.p0", "P.p1"], dep_index, k_max=K)
    assert not adj[3:, :].any() and not adj[:, 3:].any()


def test_relabeling_permutes_rows_and_cols_together(dep_index) -> None:
    names = ["P.p0", "P.p1", "P.p2"]
    adj = slot_adjacency("T.target", names, dep_index, k_max=K)
    perm = [2, 0, 1]
    adj_p = slot_adjacency("T.target", [names[i] for i in perm], dep_index, k_max=K)
    for i in range(3):
        for j in range(3):
            assert adj_p[1 + i, 1 + j] == adj[1 + perm[i], 1 + perm[j]]


@pytest.fixture()
def sig(tmp_path):
    rows = [
        {"name": "T.target", "conclusion_keys": ["Eq/3", "*"], "binder_keys": [["Nat/0"]]},
        {"name": "P.p0", "conclusion_keys": ["Eq/3", "Eq/3"], "binder_keys": []},
        {"name": "P.p1", "conclusion_keys": ["Rare/1"], "binder_keys": [[">", "*"]]},
    ]
    f = tmp_path / "sigkeys.jsonl"
    f.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return f


def test_sig_vocab_is_deterministic_and_reserves_pad(sig) -> None:
    vocab, index = load_sig_index(sig, vocab_size=16)
    # Ranked by (-count, atom): Eq/3 x3, * x2, then singletons alphabetically.
    assert vocab["Eq/3"] == 1 and vocab["*"] == 2
    assert SIG_PAD not in vocab.values()
    assert index["P.p0"] == (1, 1)          # the multiset keeps duplicates


def test_out_of_vocab_atoms_are_dropped_not_unked(sig) -> None:
    vocab, index = load_sig_index(sig, vocab_size=3)   # ids 1..2 only
    kept = set(vocab)
    assert kept == {"Eq/3", "*"}
    assert index["P.p1"] == (vocab["*"],)   # Rare/1 and > fall out, nothing aliases


def test_slot_sig_rows_and_pad(sig) -> None:
    _, index = load_sig_index(sig, vocab_size=16)
    arr = slot_sig_ids("T.target", ["P.p0", "Unknown.name"], index, k_max=K)
    assert arr.shape == (K + 1, SIG_ATOMS_MAX)
    assert arr[0, 0] != SIG_PAD             # target's own atoms are information, not answer
    assert (arr[2] == SIG_PAD).all()        # unresolved name -> empty bag, counted upstream
    assert (arr[3:] == SIG_PAD).all()


def _assembled(decl: str, names: list[str]) -> Assembled:
    return Assembled(decl=decl, k=len(names), target=[2, 5, 6], proof=[5, 6],
                     premises=[[4, 9]] * len(names), names=names,
                     slot_names=[f"n{i}" for i in range(len(names))],
                     tiers=["gold"] * len(names), slot_of=list(range(len(names))))


def test_collate_ships_channels_on_capability_only(dep_index, sig) -> None:
    _, sig_index = load_sig_index(sig, vocab_size=16)
    batch = [_assembled("T.target", ["P.p0", "P.p1"])]
    plain = collate(batch, pad_id=0, k_max=K)
    assert "slot_adj" not in plain and "slot_sig" not in plain
    full = collate(batch, pad_id=0, k_max=K, dep_index=dep_index, sig_index=sig_index)
    assert full["slot_adj"].shape == (1, K + 1, K + 1) and full["slot_adj"].dtype == bool
    assert full["slot_sig"].shape == (1, K + 1, SIG_ATOMS_MAX)
    assert full["slot_adj"][0, 1, 2]        # p0 cites p1, one indirection above the unit
