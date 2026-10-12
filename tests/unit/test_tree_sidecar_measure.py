"""The `measure` tier for the code-tree sidecar (X-065 data row): the built `scmd-tree/1` beside the v5e view.

Reads `$data_root/scratch/tree-train/sidecar` (built by `python -m scmd.data.tree.build`, workload §5
row 1) and the view `$data_root/shards/corpus_v5e_ml_view`, and RE-DERIVES the manifest's figures
from the arrays rather than trusting the JSON a build wrote: the ledger, the canvas percentiles, the
legality counts on train rows, `n_cons`; then checks the merge gates of the row — every example
validates and `expand` reproduces it (on a seeded sample of 3,000; the build checks every row),
every legal (slot, constructor) pair expands, the global leaves are the proof holes, the residual is under view §5's 0.3%, every test1000 target is a non-escape tree, the
load guard accepts the true pins, and `TreeAssembler` reads the view assembler's load bit for bit.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

pytestmark = pytest.mark.measure

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def paths(artifact_sha):
    from scmd.common.paths import load_host_config
    root = Path(load_host_config().data_root)
    side = root / "scratch" / "tree-train" / "sidecar"
    view = root / "shards" / "corpus_v5e_ml_view"
    for p in (side / "manifest.json", side / "vocab.json", view / "manifest.json", view / "splits.json"):
        artifact_sha(p)
    return side, view


@pytest.fixture(scope="module")
def loaded(paths):
    from scmd.data.tree.shard import TreeShard
    from scmd.data.view.shard2 import Shard2
    side, view = paths
    pop = json.loads((REPO / "tests" / "fixtures" / "eval_populations_v5e.json").read_text())
    sh = Shard2(view)
    ts = TreeShard(side, view=sh, population_sha=pop["populations"]["test1000"]["names_sha256"])
    return ts, sh, pop


def test_ledger_and_residual(loaded):
    from scmd.data.tree.leaves import LEDGER
    ts, _, pop = loaded
    rep = ts.manifest["report"]
    led = {LEDGER[k]: int(n) for k, n in zip(*np.unique(ts.ledger, return_counts=True))}
    assert led == rep["ledger"]
    assert 1 - led["ok"] / len(ts) <= 0.003                    # view §5: residual ≤ 0.3%
    assert led.get("no_tree_row", 0) == 0                      # join coverage 1.0
    t1000 = set(pop["populations"]["test1000"]["const_ids"])
    bad = [int(c) for c, l in zip(ts.const, ts.ledger) if int(c) in t1000 and l != 0]
    assert bad == []                                           # X-065 needs all 1,000 as trees


def test_canvas_and_vocab_figures_rederive(loaded):
    ts, _, _ = loaded
    m = ts.manifest
    lens = np.diff(ts.off)
    can = m["report"]["canvas"]["positions"]
    assert int(lens.max()) == can["max"] and float(np.quantile(lens, 0.99, method="lower")) == can["p99"]
    assert int(lens.max()) <= m["Ln_cap"] == 1024
    assert m["K"] == 500 and ts.vocab.n_cons == m["n_cons"] == 587


def test_legality_forbids_no_train_gold(loaded):
    ts, sh, _ = loaded
    v = ts.vocab
    splits = json.loads((Path(sh.dir) / "splits.json").read_text())["assignment_by_id"]
    train = np.array([all(x == "train" for x in splits[str(int(c))].values()) for c in ts.const])
    cons = np.asarray(ts.cols["cons"]).astype(np.int64)
    lk = np.asarray(ts.cols["leaf_kind"]).astype(np.int64)
    slot = np.asarray(ts.cols["slot"]).astype(np.int64)
    AC = np.zeros((v.n_slots, v.n_cons), dtype=bool)
    for s, a in enumerate(v.allowed_cons):
        AC[s, list(a)] = True
    AL = np.zeros((v.n_slots, 3), dtype=bool)
    for s, a in enumerate(v.allowed_leaf):
        AL[s, list(a)] = True
    isc = cons >= 0
    bad = np.where(isc, ~AC[slot, np.where(isc, cons, 0)], ~AL[slot, lk])
    ex_of = np.repeat(np.arange(len(ts)), np.diff(ts.off))
    bad_rows = np.zeros(len(ts), dtype=bool)
    bad_rows[np.unique(ex_of[bad])] = True
    assert int((bad_rows & train).sum()) == 0 == ts.manifest["report"]["legality"]["forbidden_rows_train"]


def test_every_legal_pair_expands(loaded):
    """A sampler drawing from the legal set never hits GrammarError, never opens a child with no
    option, and an auto child's constructor is legal where it is filled (vocab `prune_unexpandable`)."""
    from scmd.data.tree.vocab import GrammarError
    ts, _, _ = loaded
    v = ts.vocab
    bad, n = [], 0
    for s, ac in enumerate(v.allowed_cons):
        for c in ac:
            n += 1
            try:
                kids = v.expand(c, s)
            except GrammarError:
                bad.append((s, c, "grammar"))
                continue
            for k in kids:
                if (k.auto >= 0 and k.auto not in v.allowed_cons[k.slot]) or \
                        (k.auto < 0 and not v.allowed_cons[k.slot] and not v.allowed_leaf[k.slot]):
                    bad.append((s, c, "child"))
    assert bad == []
    lg = ts.manifest["report"]["legality"]
    assert n == lg["entries"] == lg["entries_closure"] - sum(lg["pruned_unexpandable"].values())


def test_sample_validates_expands_and_holes_match(loaded):
    from scmd.data.tree.build import grammar_check
    from scmd.data.tree.types import LEAF_CONST
    ts, sh, _ = loaded
    rng = np.random.default_rng(20261012)
    for i in rng.choice(len(ts), size=3000, replace=False).tolist():
        ex = ts.example(i)
        ex.validate()
        assert grammar_check(ex, ts.vocab) is None, i
        holes = [ex.leaf_val[v] for v in range(ex.n_nodes) if ex.leaf_kind[v] == LEAF_CONST]
        assert holes == list(range(len(sh.ex("proof_holes", i)))), i


def test_tree_assembler_reads_the_view_load_bit_for_bit(loaded):
    from scmd.data.tree.assemble import TreeAssembler
    from scmd.data.tree.types import LEAF_CONST
    from scmd.data.view.assemble2 import Arm, V5eAssembler
    from scmd.data.tree.build import view_tokenizer
    ts, sh, _ = loaded
    tok = view_tokenizer(sh)

    def asm():
        return V5eAssembler(sh, Arm("none", ()), vocab_size=tok.V, self_id=tok.self_id, strict=False)
    ta = TreeAssembler(asm(), ts, strict=False)
    ref = asm()
    for i in np.random.default_rng(7).choice(len(ts), size=20, replace=False).tolist():
        a, ex, ids = ta.assemble(i, seed=11, epoch=3)
        b = ref.assemble(i, seed=11, epoch=3)
        assert a.proof == b.proof and a.target == b.target and a.premises == b.premises
        pos = [j for j, x in enumerate(sh.ex("proof", i).tolist()) if x == -1]
        for v in range(ex.n_nodes):
            if ex.leaf_kind[v] == LEAF_CONST:
                assert ids[v] == a.proof[pos[ex.leaf_val[v]]]
