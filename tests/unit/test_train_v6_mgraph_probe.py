"""V-C3a's diagnostics (`scmd.train.slot_graph_probe`, `Runner._maybe_mgraph`; WP-S2, 2026-10-26).

On a small v5e view built in `tmp_path` (`test_train_v5e.build_view`: every slot's view mentions one
other constant, so the graph is not empty) and through the run entrypoint on the synthetic source:

  * the model's graph equals BOTH CPU references (assembled ids; the view's holes) row by row, and the
    target-mention vector does too — the cheap twin of the measure-tier test on the real v6b view;
  * the probe draws no RNG and leaves the training source's bookkeeping where it was;
  * three training steps with the probe are bitwise the three steps without it, and the five
    `mgraph_*` rows land at step 0 (`mgraph_out_ratio` exactly 0: the block's `out` is zero) and at
    the cadence (off 0 once a step has moved it);
  * an empty graph and a source with no copy rule are refused at the run's start.
"""
from __future__ import annotations

import random
from dataclasses import replace
from types import SimpleNamespace

import pytest

torch = pytest.importorskip("torch")

from test_train_v5e import T_NONE, _Host, _Spec, build_view, write_cores  # noqa: E402

from scmd.model.objective import encode_batch  # noqa: E402
from scmd.model.scmd import TIERS, Scmd  # noqa: E402
from scmd.train import slot_graph_probe as P  # noqa: E402
from scmd.train import v5e as V  # noqa: E402

T_MG = replace(T_NONE, slot_graph="mention_bias")


@pytest.fixture(autouse=True)
def _one_thread():
    """One intra-op thread, as `test_train_v5e` runs: these models are tiny, and a 12-thread pool on
    a loaded host costs them 30x (measured: 0.4 s for a probe read alone, 20 s inside the suite)."""
    n = torch.get_num_threads()
    torch.set_num_threads(1)
    try:
        yield
    finally:
        torch.set_num_threads(n)


@pytest.fixture
def view(tmp_path, monkeypatch):
    monkeypatch.setitem(TIERS, "t_v5e_mg", T_MG)
    monkeypatch.setitem(V.ARM_OF_TIER, "t_v5e_mg", "none")
    build_view(tmp_path / "v")
    write_cores(tmp_path / "cores")
    return tmp_path


def _source(view):
    return V.V5eSource.from_host(_Host(view), _Spec(model_tier="t_v5e_mg"), cores_root=view / "cores")


def _edges(adj, real) -> set:
    n = int(real.sum())
    return {(i, j) for i, j in adj[:n, :n].nonzero().tolist()}


# ══ the references ═══════════════════════════════════════════════════════════════════════════════
def test_the_assembled_reference_on_a_hand_written_example():
    """Slot 0 (handle 3) names slot 1's handle; slot 1 is core-headed (core id 21: V 20, 4 core rows)
    and names slot 0; slot 2 names only itself and an unshown handle. The target names slot 1's core
    id, and slot 2's handle past `lt`."""
    lay = SimpleNamespace(vocab_size=20, v_out=24, index_base=28)
    a = SimpleNamespace(slot_handle=[3, -1, 5],
                        premises=[[31, 7, 21], [21, 31, 9], [33, 33, 36, 7]],
                        target=[9, 21, 9, 33], slot_consts=[100, 101, 102], i=0)
    assert P.slot_keys(a, lay) == [31, 21, 33]
    assert P.reference_adjacency(a, lay, lp=8, lt=3) == ({(0, 1), (1, 0)}, {1})
    # a mention past `lp` does not count
    assert P.reference_adjacency(a, lay, lp=2, lt=8) == ({(1, 0)}, {1, 2})


def test_the_model_s_graph_is_both_references_on_every_row_of_a_view(view):
    src = _source(view)
    torch.manual_seed(0)
    m = Scmd(T_MG).eval()
    rows = list(src.universe)
    lay, lp, lt = src.layout, T_MG.lp, T_MG.lt
    n_edges = n_t = 0
    for a in range(0, len(rows), 8):
        idx = rows[a:a + 8]
        batch = src(idx)
        with torch.no_grad(), m.mgraph.capturing() as cap:
            enc = encode_batch(m, batch)
        for b, r in enumerate(idx):
            asm = src.assemble(r)
            ref_e, ref_t = P.reference_adjacency(asm, lay, lp, lt)
            view_e, view_t = P.view_adjacency(src.shard, asm, lp, lt)
            real = batch["premise_mask"][b]
            got_e = _edges(enc.slot_adj[b], real)
            got_t = {int(j) for j in cap["tmen"][b].nonzero().flatten().tolist()}
            assert got_e == ref_e == view_e, (r, got_e ^ ref_e, ref_e ^ view_e)
            assert got_t == ref_t == view_t, (r, got_t, ref_t, view_t)
            n_edges += len(got_e)
            n_t += len(got_t)
    assert n_edges > 0 and n_t > 0, "the view's graph is empty: the test is not looking at anything"


# ══ the probe ════════════════════════════════════════════════════════════════════════════════════
def test_the_probe_draws_no_rng_and_leaves_the_training_source_unchanged(view):
    import numpy as np

    src = _source(view)
    src.set_epoch(3)
    src(list(src.universe[:8]))                      # some bookkeeping to keep
    before = (dict(src.stats), list(src.shapes), list(src.canvases), dict(src._own_len),
              dict(src.asm.stats), src.epoch)
    torch.manual_seed(7)
    random.seed(7)
    np.random.seed(7)
    rng = (torch.get_rng_state(), random.getstate(), np.random.get_state()[1].copy())
    torch.manual_seed(0)
    m = Scmd(T_MG)
    torch.manual_seed(7)
    probe = P.MgraphProbe(src)
    assert probe.rows == P.probe_rows(src) and len(probe.rows) == min(P.PROBE_ROWS, len(src.universe))
    r1, s1 = probe.read(m)
    r2, s2 = probe.read(m)
    assert r1 == r2 and s1 == s2
    assert torch.equal(torch.get_rng_state(), rng[0]) and random.getstate() == rng[1]
    assert np.array_equal(np.random.get_state()[1], rng[2])
    after = (dict(src.stats), list(src.shapes), list(src.canvases), dict(src._own_len),
             dict(src.asm.stats), src.epoch)
    assert after == before
    assert m.training, "the probe restores the model's mode"
    assert r1["mgraph_out_ratio"] == 0.0 and r1["mgraph_bias_ratio"] == 0.0
    assert 0.0 < r1["mgraph_edge_density"] < 1.0 and 0.0 < r1["mgraph_ex_with_edge"] <= 1.0
    assert r1["mgraph_edge_lift"] > 0.0
    assert s1["examples"] == len(probe.rows)


def test_the_probe_reads_the_unbound_encode_never_a_replaced_one(view):
    src = _source(view)
    m = Scmd(T_MG)

    def compiled(*a, **kw):
        raise AssertionError("the probe reached the instance's (compiled) encode")
    m.encode = compiled
    rows, _ = P.MgraphProbe(src).read(m)
    assert set(rows) == set(P.ROW_NAMES)


def test_a_source_without_a_copy_rule_is_refused():
    with pytest.raises(P.ProbeError, match="no copy rule"):
        P.probe_source(SimpleNamespace(n_examples=4, universe=None))


def test_the_ratios_are_the_defined_quotients():
    s = {"delta_sq": 4.0, "pooled_sq": 16.0, "bias_sq": 2.0, "qk_sq": 8.0, "pairs": 2.0,
         "nb_mass": 3.0, "nb_share": 1.5, "edges": 6.0, "slot_pairs": 12.0, "examples": 4.0,
         "ex_with_edge": 3.0}
    assert P.ratios(s) == {"mgraph_out_ratio": 0.5, "mgraph_bias_ratio": 0.5, "mgraph_edge_lift": 2.0,
                           "mgraph_edge_density": 0.5, "mgraph_ex_with_edge": 0.75}
    with pytest.raises(P.ProbeError, match="NO edge"):
        P.check_not_empty({**s, "edges": 0.0}, step=0)


# ══ through the run entrypoint ═══════════════════════════════════════════════════════════════════
from test_train_run import CONFIGS, _testbox  # noqa: E402

from scmd.common import config as config_mod  # noqa: E402

from scmd.train import metrics as M  # noqa: E402
from scmd.train import run as R  # noqa: E402

#: `test_model_slot_graph_wiring`'s miniature: K 10 (8 is the block's head count), H 16.
T_RUN = replace(T_NONE, vocab_size=64, lt=12, ly=10, lp=6, k_max=10, index_pool=16,
                slot_graph="mention_bias")


@pytest.fixture
def box(tmp_path, monkeypatch):
    monkeypatch.setitem(TIERS, "t_mgraph", T_RUN)
    host = _testbox(tmp_path, monkeypatch)
    st = M.MetricStore.for_host(host)
    try:
        yield host, st
    finally:
        st.close()


def _mg_spec(every: int = 2) -> R.RunSpec:
    """`test_train_run._spec`'s tiny synthetic run on the V-C3a miniature, with `[eval]` OFF and
    its cadence set — the probe reads `every_steps` whether or not the held-out eval runs (a
    synthetic source refuses `[eval].enabled`)."""
    cfg = config_mod.resolve(CONFIGS / "smoke.toml")
    cfg["run"].update(model_tier="t_mgraph", tier="tiny", epochs=4)
    cfg["data"]["n_examples"] = 44
    cfg["optim"].update(micro_batch=4, accum_steps=2, warmup_steps=2)
    cfg["eval"] = {"enabled": False, "every_steps": every}
    return R.RunSpec.from_resolved(cfg)


def _run(box, n: int, *, probe: bool, stamp: str):
    host, store = box
    runner = R.build_runner(_mg_spec(), host, store=store, take_lease=False, supervise=False,
                            stamp=stamp)
    try:
        assert runner.mgraph_probe is not None
        if not probe:
            runner.mgraph_probe = None
        runner.fit(n)
        rows = [(r.step, r.loss, r.grad_norm_preclip) for r in store.step_rows(runner.run_id)]
        sd = {k: v.detach().clone() for k, v in runner.trainer.model.state_dict().items()}
        evals = [(e.step, e.key.name, e.value) for e in store.eval_points(runner.run_id)]
    finally:
        runner.close()
    return rows, sd, evals


def test_three_steps_with_the_probe_are_bitwise_the_three_steps_without(box):
    with_rows, with_sd, evals = _run(box, 3, probe=True, stamp="20261026T000001Z")
    without_rows, without_sd, none = _run(box, 3, probe=False, stamp="20261026T000002Z")
    assert with_rows == without_rows and len(with_rows) == 3
    assert sorted(with_sd) == sorted(without_sd)
    assert all(torch.equal(with_sd[k], without_sd[k]) for k in with_sd)
    assert not [e for e in none if e[1].startswith("mgraph_")]
    got = {(s, n): v for s, n, v in evals if n.startswith("mgraph_")}
    assert sorted({s for s, _ in got}) == [0, 2], "step 0 and the eval cadence"
    assert {n for _, n in got} == set(P.ROW_NAMES)
    assert got[(0, "mgraph_out_ratio")] == 0.0, "the block's out projection is zero at init"
    assert got[(2, "mgraph_out_ratio")] > 0.0, "two steps moved the block"
    assert 0.0 < got[(0, "mgraph_edge_density")] < 1.0


def test_an_empty_graph_is_refused_before_the_first_step(box, monkeypatch):
    """A synthetic source whose slot views name no shown constant (every index token is rewritten to
    a handle no slot carries): the probe finds no edge and the run refuses at its start."""
    def no_mentions(self, g, k, n_t, lens, target, prem):
        out = orig(self, g, k, n_t, lens, target, prem)
        h, base = int(self.cfg.index_pool), int(self.cfg.index_base)
        shown = set(out["slot_handle"][:k].tolist())
        free = next(x for x in range(h) if x not in shown)
        for s, n_p in enumerate(lens):
            row = prem[s, 1:n_p]
            row[(row >= base) & (row < base + h)] = base + free
        return out
    orig = R.SyntheticSource._v5e
    monkeypatch.setattr(R.SyntheticSource, "_v5e", no_mentions)
    host, store = box
    runner = R.build_runner(_mg_spec(), host, store=store, take_lease=False, supervise=False)
    try:
        with pytest.raises(R.RunError, match="NO edge"):
            runner.fit(1)
        assert store.last_step(runner.run_id) is None, "a step was spent"
    finally:
        runner.close()


# ══ the density tool (`tools/measure/v6_mgraph_density.py`) ═══════════════════════════════════════
def _density_tool():
    import importlib.util
    from pathlib import Path
    p = Path(__file__).resolve().parents[2] / "tools" / "measure" / "v6_mgraph_density.py"
    spec = importlib.util.spec_from_file_location("v6_mgraph_density", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_density_tool_on_a_small_view_agrees_with_the_view_and_counts_what_it_says(view):
    T = _density_tool()
    assert T._auc([3, 1], [1, 0]) == (0.875, 4) and T._auc([], [1])[1] == 0
    src = _source(view)
    rows = list(src.universe)
    out = T.measure(src, rows, epoch=0, lp=T_MG.lp, lt=T_MG.lt, check_view=True)
    assert out["view_reference_mismatched_rows"] == 0 and out["n_rows"] == len(rows)
    edges = [len(P.reference_adjacency(src.assemble(r, epoch=0), src.layout, T_MG.lp, T_MG.lt)[0])
             for r in rows]
    assert out["edges_mean"] == sum(edges) / len(rows)
    assert out["ex_with_edge"] == sum(e > 0 for e in edges) / len(rows)
    for k in ("density_pooled", "density_mean", "target_mentions_slot", "auc_gold_vs_others_mean"):
        assert 0.0 <= out[k] <= 1.0, (k, out[k])
    assert out["auc_gold_vs_others_mean_folded"] >= 0.5
