"""`v5e-ptr` on a CODE-TREE checkpoint (2026-11-03) — `unit` tier, stubs only.

[S50]'s first pre-read scored A4's epoch-16 stop clause through the FLAT path: the tree model, with only
its embedding sized by the sidecar, was scored under the flat corruption on the view's text positions at
the flat V_out, and read 0.000345 (gold share and position count identical to A0's), while A4's 1x tree
draws emitted pointer leaves at 0.13-0.17 of nodes. So:

* a tree model on a flat source, and a flat model on a tree source, are REFUSED (as the DV mismatch is);
* a tree model on its `TreeSource` takes `_pointer_emission_tree`: the arm's own tree objective with
  `illegal_gold="unmask"`, its R9 counts SUMMED over micro-batches, each row assembled at the eval load
  and collated with the state seed named (never the run seed), and an objective returning no counts
  refused rather than read as R9 firing;
* `TreeSource.is_tree` is the marker, and `TreeSource.collate`'s new `seed` defaults to the run seed —
  training is unmoved.

The real-checkpoint reading (A4 at step 132,512) is a measurement, not a test.
"""
from __future__ import annotations

import inspect
from contextlib import contextmanager
from types import SimpleNamespace

import pytest

torch = pytest.importorskip("torch")

from scmd.eval import v5e_draw as D  # noqa: E402


class _Ema:
    @contextmanager
    def average_parameters(self, model):
        yield


@pytest.mark.parametrize("tree_model,tree_src", [(True, False), (False, True)])
def test_a_tree_and_flat_mismatch_is_refused_both_ways(tree_model, tree_src):
    model = SimpleNamespace(cfg=SimpleNamespace(dv=False, tree=tree_model, causal=False))
    src = SimpleNamespace(is_dv=False, is_tree=tree_src)
    with pytest.raises(D.DrawError, match="TreeSource|tree source"):
        D.pointer_emission(model, _Ema(), src, [0, 1], seed=7)


class _Src:
    """A TreeSource-shaped stub: records what it is asked, returns the row ids as the 'batch'."""
    is_dv, is_tree, ar, policy = False, True, False, "frontier"

    def __init__(self):
        self.layout = SimpleNamespace(v_out=100)
        self.tables = {}
        self.calls = []
        self.asm = SimpleNamespace(assemble=self._assemble)

    def _assemble(self, row, *, seed, epoch):
        self.calls.append(("assemble", row, seed, epoch))
        return row

    def collate(self, loads, *, epoch=None, seed=None):
        self.calls.append(("collate", tuple(loads), epoch, seed))
        return list(loads)

    def device_batch(self, out, device):
        return out


def _fake_objective(counts):
    class Obj:
        def __init__(self, **kw):
            Obj.kw = kw

        def terms(self, model, batch):
            p, g, n = counts(batch)
            return SimpleNamespace(ptr_pred_n=p, ptr_gold_n=g, n_masked=n)
    return Obj


def test_the_tree_path_sums_r9_counts_and_names_its_seeds(monkeypatch):
    from scmd.model import tree_objective as TO

    Obj = _fake_objective(lambda b: (sum(b) % 3, 2 * len(b), 10 * len(b)))
    monkeypatch.setattr(TO, "TreeMdlmObjective", Obj)
    model = SimpleNamespace(cfg=SimpleNamespace(dv=False, tree=True, causal=False))
    src = _Src()
    rows = [3, 5, 8, 13, 21]
    rec = D.pointer_emission(model, _Ema(), src, rows, seed=42, micro=2, load_seed=11, load_epoch=0)
    assert Obj.kw["illegal_gold"] == "unmask" and Obj.kw["policy"] == "frontier" and Obj.kw["seed"] == 42
    want_pred = sum(sum(b) % 3 for b in ([3, 5], [8, 13], [21]))
    assert rec["n_pred_pointer"] == want_pred and rec["n_gold_pointer"] == 10 and rec["n_real_masked"] == 50
    assert rec["ratio"] == pytest.approx(want_pred / 10) and rec["arm_path"] == "tree_frontier_holes"
    assert rec["n_scored_holes"] == 50 and rec["v_out"] == 100 and rec["tree_policy"] == "frontier"
    assert all(c[2:] == (11, 0) for c in src.calls if c[0] == "assemble"), "the eval load, not the run's"
    assert all(c[2:] == (0, 42) for c in src.calls if c[0] == "collate"), "the state seed is named"


def test_an_objective_that_never_counted_is_refused_not_read_as_r9_firing(monkeypatch):
    from scmd.model import tree_objective as TO

    monkeypatch.setattr(TO, "TreeMdlmObjective", _fake_objective(lambda b: (None, None, 4)))
    model = SimpleNamespace(cfg=SimpleNamespace(dv=False, tree=True, causal=False))
    with pytest.raises(D.DrawError, match="no R9 counts"):
        D.pointer_emission(model, _Ema(), _Src(), [1, 2], seed=1)


def test_the_tree_ar_control_takes_its_own_objective(monkeypatch):
    from scmd.model import tree_objective as TO

    Ar = _fake_objective(lambda b: (1, 1, 1))
    monkeypatch.setattr(TO, "TreeArObjective", Ar)
    src = _Src()
    src.ar = True
    model = SimpleNamespace(cfg=SimpleNamespace(dv=False, tree=True, causal=True))
    rec = D.pointer_emission(model, _Ema(), src, [1], seed=1)
    assert rec["arm_path"] == "tree_ar_teacher_forced" and Ar.kw["illegal_gold"] == "unmask"


def test_tree_source_is_marked_and_collate_defaults_to_the_run_seed():
    from scmd.train.tree import TreeSource

    assert TreeSource.is_tree is True
    sig = inspect.signature(TreeSource.collate)
    assert sig.parameters["seed"].default is None
    assert "self.seed if seed is None else int(seed)" in inspect.getsource(TreeSource.collate)


@pytest.mark.parametrize("rec,ok,invalid", [
    # the 2026-11-03 pre-read's A4 record, verbatim in the fields the row reads
    ({"ratio": 0.000345, "arm_path": "mdlm_corruption", "checkpoint": {"model_tier": "pilot_v6_tree"}},
     False, True),
    ({"ratio": 0.9, "arm_path": "tree_frontier_holes", "model_tree": True,
      "checkpoint": {"model_tier": "pilot_v6_tree"}}, True, False),
    ({"ratio": 0.1, "arm_path": "tree_frontier_holes", "model_tree": True,
      "checkpoint": {"model_tier": "pilot_v6_tree"}}, False, False),
    ({"ratio": 0.77, "arm_path": "mdlm_corruption", "model_tree": False,
      "checkpoint": {"model_tier": "pilot_v6"}}, True, False),
])
def test_the_scorer_refuses_a_tree_record_from_the_flat_path_and_reads_the_rest(rec, ok, invalid):
    """The stop clause neither fires nor passes on a tree checkpoint read through the flat path."""
    from scmd.eval import v5e_score as S

    (row,) = S.ptr16_rows({("a4", 1): rec}, 0.5)
    assert row["verdict"] == ("pass" if ok else "fail")
    assert ("invalid" in str(row["measured"])) is invalid
