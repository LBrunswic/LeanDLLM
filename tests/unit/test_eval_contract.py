"""WP-S1 (the measurement contract): `scmd.eval.contract`, pure, on synthetic records and strata.

  * strata are loaded only for the read's population, view and slice;
  * `decision_targets` is the IDENTITY while `decision_stratum` is "all" (or absent) and the 8+-token
    complement under "8+", refused without strata there;
  * one streaming pass reads: exact non-termination and canvas-fill from `first_eos` (an `<eos>` on the
    canvas's last position is canvas-fill), the labelled n_real >= 496 proxy without ids on the 512
    canvas (n/a on any other), n/a for a tree (no canvas), and a job mixing ids is refused for M4;
  * non-gold: an accepted draw equal to the decoded gold up to whitespace is a failure; without the
    gold text it is n/a;
  * decoder-side pointer recall and precision against the gold's citations: through ids, slot_consts
    and the arm's core (flat / AR), `ptr_consts` (A6) and constant leaves (tree);
  * pointer loops (period <= 4, a pointer inside, >= 8 repeats);
  * M1 cells and paired gains equal an independent recomputation with the scorer's bootstrap;
  * M3: distinct init (vacuous with one seed), the run-level rule inert with one seed;
  * the module-cluster bootstrap reports its clusters and equals an independent module resample.
"""
from __future__ import annotations

import json

import numpy as np
import pytest

from scmd.eval import contract as K
from scmd.eval import strata as ST

pytestmark = pytest.mark.cpu_int

V, CORE = 100, [None, 7, 8]          # V_out = 103: core id 101 is constant 7, 102 is 8
VO = V + len(CORE)
EOS, PAD = K.EOS_ID, K.PAD_ID


def _strata(spec):
    """spec: {name: (gold_len, d0_twin, near1_twin, citations, module)}"""
    tg = {k: {"row": i, "c": 1000 + i, "gold_len": g, "bucket": ST.bucket_of(g), "nbase": g,
              "twin": {"D0": d0, "NEAR1": n1}, "twin_class": {"D0": int(d0), "NEAR1": int(n1)},
              "gold_citations": list(cit), "module": mod}
          for i, (k, (g, d0, n1, cit, mod)) in enumerate(spec.items())}
    return {"format": ST.FORMAT, "slice": "s", "names_sha256": "n" * 64, "view_id": "v" * 64,
            "tokenizer_id": "t" * 64, "vocab_size": V, "order": list(tg), "targets": tg,
            "buckets": [list(b) for b in ST.BUCKETS], "twin_defs": ST.TWIN_RULE,
            "train_rule": ST.TRAIN_RULE, "n_train": 9}


SPEC = {"a": (5, True, True, [1, 2], "M1"), "b": (12, True, True, [3], "M1"),
        "c": (20, False, True, [4], "M2"), "d": (30, False, False, [5, 6], "M3")}


def rec(t, j, *, ids=None, text="x", acc=False, slots=(1, 2, 3, 4, 5, 6), n_real=None, **kw):
    r = {"target": t, "draw": j, "text": text, "proof_sha": f"{t}{j}", "decode_error": None,
         "n_real": n_real if n_real is not None else (len([x for x in ids if x not in (PAD, EOS)]) if ids else 3),
         "n_ptr": sum(1 for x in (ids or ()) if x >= VO), "slot_consts": list(slots), "_acc": acc, **kw}
    if ids is not None:
        r["ids"] = list(ids)
        if EOS in ids:
            r["first_eos"] = ids.index(EOS)
    return r


def verdict(r):
    return "accepted" if r["_acc"] else "rejected"


def stats(records, kind="flat", canvas=8, gold=None, **kw):
    s = _strata(SPEC)
    return K.job_stats(records, verdict=verdict, targets=s["targets"], kind=kind, canvas=canvas,
                       vocab_size=V, core=CORE, gold_texts=gold, **kw)


# ══ strata and the decision seam ═════════════════════════════════════════════════════════════════
def test_strata_load_only_for_the_reads_population_view_and_slice(tmp_path):
    p = tmp_path / "s.json"
    with pytest.raises(K.ContractError, match="no strata"):
        K.load_strata(p)
    s = _strata(SPEC)
    p.write_text(json.dumps(s))
    assert K.load_strata(p, names_sha256="n" * 64, view_id="v" * 64, slice_key="s")["targets"] == s["targets"]
    for kw, needle in (({"names_sha256": "m" * 64}, "names_sha256"), ({"view_id": "w" * 64}, "view_id"),
                       ({"slice_key": "init"}, "slice")):
        with pytest.raises(K.ContractError, match=needle):
            K.load_strata(p, **kw)
    p.write_text(json.dumps({**s, "format": "other"}))
    with pytest.raises(K.ContractError, match="format"):
        K.load_strata(p)


def test_decision_targets_is_the_identity_under_all_and_the_8plus_complement_under_8plus():
    s = _strata(SPEC)
    comp = ["d", "a", "c"]
    assert K.decision_targets(comp, s, {}) == comp == K.decision_targets(comp, None, {"decision_stratum": "all"})
    assert K.decision_targets(comp, s, {"decision_stratum": "8+"}) == ["d", "c"]
    with pytest.raises(K.ContractError, match="strata sidecar"):
        K.decision_targets(comp, None, {"decision_stratum": "8+"})
    with pytest.raises(K.ContractError, match="not one of"):
        K.decision_targets(comp, s, {"decision_stratum": "16+"})


def test_cells_cross_length_with_novelty_and_refuse_targets_without_strata():
    s = _strata(SPEC)
    cl = K.cells(s, ["a", "b", "c", "d"])
    assert cl["all"] == ["a", "b", "c", "d"] and cl["8+"] == ["b", "c", "d"] and cl["1-7"] == ["a"]
    assert cl["8+|D0:non"] == ["c", "d"] and cl["8+|NEAR1:twin"] == ["b", "c"] and cl[">=24|D0:twin"] == []
    assert len(cl) == len(K.LEN_STRATA) * len(K.TWIN_STRATA)
    with pytest.raises(K.ContractError, match="no strata"):
        K.cells(s, ["a", "zz"])


# ══ termination ══════════════════════════════════════════════════════════════════════════════════
def test_exact_termination_and_canvas_fill_read_first_eos():
    rs = [rec("a", 0, ids=[20, EOS]), rec("a", 1, ids=[20] * 8),                 # eos / none (canvas 8)
          rec("a", 2, ids=[20] * 7 + [EOS])]                                      # eos at the LAST position
    js = stats(rs)
    s = js.per_target["a"]
    assert js.nonterm_mode == "exact" and (s.n, s.nonterm, s.canvas_fill, s.eos) == (3, 1, 2, 2)
    m = K.m4_rows({"x": js}, _strata(SPEC), ["a"])["x"]["by_length"]["all"]
    assert m["nonterm"] == pytest.approx(1 / 3) and m["canvas_fill"] == pytest.approx(2 / 3)
    assert m["eos_rate"] == pytest.approx(2 / 3)


def test_without_ids_the_proxy_reads_the_512_canvas_only_and_is_labelled():
    rs = [rec("a", 0, n_real=500), rec("a", 1, n_real=10)]
    js = stats(rs, canvas=512)
    assert js.nonterm_mode == K.PROXY_MODE == "proxy_nreal>=496" and js.per_target["a"].nonterm == 1
    assert js.ptr_mode == K.NA_NO_IDS
    m = K.m4_rows({"x": js}, _strata(SPEC), ["a"])["x"]["by_length"]["all"]
    assert m["nonterm"] == 0.5 and m["eos_rate"] == K.NA_NO_IDS and m["loop_rate"] == K.NA_NO_IDS
    assert m["ptr_recall"] == m["ptr_precision"] == K.NA_NO_IDS
    other = stats(rs, canvas=1024)
    assert other.nonterm_mode.startswith("n/a") and "512" in other.nonterm_mode
    mixed = stats([rec("a", 0, ids=[20, EOS]), rec("a", 1, n_real=3)])
    assert mixed.problems and mixed.nonterm_mode.startswith("n/a") and mixed.ptr_mode.startswith("n/a")


def test_a_tree_job_has_no_canvas_and_says_so():
    from scmd.data.tree.types import LEAF_CONST, LEAF_NONE, LEAF_TOKEN

    # a SAMPLED tree's constant leaves carry model ids (tree_record): pointers V_out + j, core ids
    tr = {"leaf_val": [VO + 0, VO + 2, 101, VO + 1, 0],
          "leaf_kind": [LEAF_CONST, LEAF_CONST, LEAF_CONST, LEAF_TOKEN, LEAF_NONE]}
    js = stats([rec("a", 0, tree=tr)], kind="tree", canvas=None)
    assert js.nonterm_mode == K.NA_NO_CANVAS and js.loop_mode == K.NA_NO_CANVAS
    m = K.m4_rows({"x": js}, _strata(SPEC), ["a"])["x"]
    assert m["canvas"] == K.NA_NO_CANVAS
    cell = m["by_length"]["all"]
    for k in ("canvas_fill", "nonterm", "eos_rate", "len_ratio_median", "loop_rate"):
        assert cell[k] == K.NA_NO_CANVAS, k
    # pointer recall from the CONSTANT leaves only: slots 0, 2 -> constants 1, 3; core 101 -> 7
    assert js.ptr_mode == "tree_leaves"
    assert cell["ptr_recall"] == 0.5 and cell["ptr_precision"] == pytest.approx(1 / 3)


# ══ non-gold ═════════════════════════════════════════════════════════════════════════════════════
def test_an_accepted_gold_text_is_a_nongold_failure_and_missing_gold_is_na():
    rs = [rec("a", 0, text=":=  foo  bar", acc=True), rec("a", 1, text=":= baz", acc=True),
          rec("a", 2, text=":= foo bar", acc=False)]
    js = stats(rs, gold={"a": ":=\n  foo bar"})
    assert (js.per_target["a"].c, js.per_target["a"].c_nongold, js.nongold) == (2, 1, "read")
    js2 = stats(rs, gold={})
    assert js2.nongold.startswith("n/a: no decoded gold")


# ══ pointers ═════════════════════════════════════════════════════════════════════════════════════
def test_flat_pointer_recall_and_precision_read_slots_and_the_core():
    # gold citations of "a": {1, 2}. Draw 0 cites slot 0 (1) and core 102 (8): recall 1/2, precision 1/2;
    # draw 1 cites slots 0 and 1 (1, 2): 1 and 1; draw 2 cites nothing: recall 0, no precision term;
    # a pointer past the slots is a bad pointer
    rs = [rec("a", 0, ids=[VO + 0, 102, EOS]), rec("a", 1, ids=[VO + 0, VO + 1, EOS]),
          rec("a", 2, ids=[20, EOS]), rec("a", 3, ids=[VO + 9, EOS], slots=(1, 2))]
    js = stats(rs)
    assert js.ptr_mode == "exact_ids"
    cell = K.m4_rows({"x": js}, _strata(SPEC), ["a"])["x"]["by_length"]["all"]
    assert cell["ptr_recall"] == pytest.approx((0.5 + 1 + 0 + 0) / 4)
    assert cell["ptr_precision"] == pytest.approx((0.5 + 1) / 2) and cell["bad_ptr"] == 1
    # drawn before S50 #20: no slot_consts on the record, so pointers are n/a (unless slot_lists given)
    old = [{k: v for k, v in r.items() if k != "slot_consts"} for r in rs[:2]]
    assert stats(old).ptr_mode.startswith("n/a")
    assert stats(old, slot_lists={"a": [1, 2, 3]}).ptr_mode == "exact_ids"


def test_dv_pointer_recall_reads_ptr_consts():
    rs = [rec("b", 0, ids=[VO, VO + 1, EOS], ptr_consts=[3, 9]), rec("b", 1, ids=[20, EOS], ptr_consts=[]),
          rec("b", 2, ids=[VO + 5, EOS], ptr_consts=[None])]
    js = stats(rs, kind="dv")
    assert js.ptr_mode == "ptr_consts"
    cell = K.m4_rows({"x": js}, _strata(SPEC), ["b"])["x"]["by_length"]["all"]
    assert cell["ptr_recall"] == pytest.approx(1 / 3) and cell["ptr_precision"] == 0.5 and cell["bad_ptr"] == 1
    # an A6 length ratio needs A6's own strata; given, it is read against them
    assert cell["len_ratio_median"].startswith("n/a: no A6-view strata")
    c2 = K.m4_rows({"x": js}, _strata(SPEC), ["b"], gold_len={"x": {"b": 4}})["x"]["by_length"]["all"]
    assert c2["len_ratio_median"] == pytest.approx(np.median([2 / 4, 1 / 4, 1 / 4]))


@pytest.mark.parametrize("ids,want", [
    ([VO] * 8, True), ([VO] * 7, False), ([VO, 20] * 8, True), ([VO, 20] * 7 + [VO], False),
    ([20, 21, VO, 22] * 8, True), ([20, 21, 22, 23, VO] * 9, False), ([20] * 20, False),
    ([30, 31] + [VO + 1, VO + 2, VO + 3] * 8 + [EOS], True)])
def test_pointer_loops(ids, want):
    assert K.pointer_loop(ids, lambda x: x >= VO) is want


def test_a_looping_draw_is_counted_in_m4():
    js = stats([rec("a", 0, ids=[VO, 20] * 8 + [EOS]), rec("a", 1, ids=[20, EOS])], canvas=64)
    cell = K.m4_rows({"x": js}, _strata(SPEC), ["a"])["x"]["by_length"]["all"]
    assert cell["loop_rate"] == 0.5 and js.loop_mode == "exact"


# ══ M1 ═══════════════════════════════════════════════════════════════════════════════════════════
def _job(solved, n=40, gold_acc=0):
    """n draws per target, `solved[t]` accepted (the first `gold_acc` of them equal to the gold)."""
    rs = []
    for t, c in solved.items():
        for j in range(n):
            rs.append(rec(t, j, ids=[20, EOS], text=("G" if j < gold_acc else f"x{j}"), acc=j < c))
    return stats(rs, canvas=512, gold={t: "G" for t in solved})


def test_m1_cells_and_gains_equal_an_independent_recomputation():
    from scmd.eval.passk import pass_at_k
    from scmd.eval.v5e_score import bootstrap_means, ci_of

    keys = ["a", "b", "c", "d"]
    a0 = _job({"a": 2, "b": 0, "c": 1, "d": 0})
    a1 = _job({"a": 3, "b": 1, "c": 1, "d": 2}, gold_acc=1)
    p32, ng = K.m1_rows({"a0": a0, "a1": a1}, _strata(SPEC), keys, control="a0")
    cell = p32["cells"]["8+"]
    want1 = np.mean([pass_at_k(40, c, 32) for c in (1, 1, 2)])
    assert cell["n_targets"] == 3 and cell["a1"] == pytest.approx(round(want1, 6))
    g = np.array([pass_at_k(40, a, 32) - pass_at_k(40, b, 32) for a, b in ((1, 0), (1, 1), (2, 0))])
    lo, hi = ci_of(bootstrap_means(g, resamples=10000, seed=20261004), 0.95)
    gain = cell["gain_vs_a0"]["a1"]
    assert gain["mean"] == pytest.approx(round(g.mean(), 6)) and gain["ci95"] == [round(lo, 6), round(hi, 6)]
    # non-gold: a1's first accepted draw is the gold text, so each target loses one accept
    ngc = ng["cells"]["8+"]
    assert ngc["a1"] == pytest.approx(round(np.mean([pass_at_k(40, c, 32) for c in (0, 0, 1)]), 6))
    assert p32["cells"][">=24|D0:twin"]["n_targets"] == 0
    assert "twin_defs" in p32["definition"] and p32["definition"]["n_train"] == 9
    # pass@32 needs n > 32: a 32-draw job reads n/a, disclosed
    few = K.m1_rows({"a0": _job({"a": 1}, n=32)}, _strata(SPEC), ["a"], control="a0")[0]
    assert few["cells"]["all"]["a0"] == K.NA_FEW_DRAWS


def test_the_8plus_shadow_primary_is_holm_adjusted_over_the_family():
    from scmd.eval.v5e_score import holm_adjust

    keys = ["a", "b", "c", "d"]
    jobs = {"a0": _job({"a": 2, "b": 0, "c": 0, "d": 0}), "a1": _job({"a": 2, "b": 5, "c": 5, "d": 5}),
            "a2": _job({"a": 2, "b": 0, "c": 1, "d": 0})}
    out = K.gain_8plus(jobs, _strata(SPEC), keys, control="a0", arms=["a0", "a1", "a2", "a9"])
    assert out["a9"].startswith("n/a") and "a0" not in out
    adj = holm_adjust({a: out[a]["p"] for a in ("a1", "a2")})
    assert {a: out[a]["p_holm"] for a in ("a1", "a2")} == {a: round(p, 6) for a, p in adj.items()}
    assert out["a1"]["n_targets"] == 3 and out["a1"]["family_size"] == 2


# ══ M3 and the cluster bootstrap ═════════════════════════════════════════════════════════════════
def test_distinct_init_is_vacuous_with_one_seed_and_checked_with_two():
    one = K.distinct_init_row([{"label": "a0", "seed": 1, "init_seed": 1}, {"label": "a1", "seed": 1, "init_seed": 1}])
    assert one["distinct"] and one["vacuous"] and one["init_seed_is_seed"]
    two = K.distinct_init_row([{"label": "a0", "seed": 1, "init_seed": 0}, {"label": "a0", "seed": 2, "init_seed": 0}])
    assert not two["distinct"] and not two["vacuous"] and not two["init_seed_is_seed"]


def test_the_run_level_rule_is_inert_with_one_seed_and_reads_with_two():
    keys = ["a", "b", "c"]
    assert K.decide_runlevel({1: {"a": 0.1, "b": 0.0, "c": 0.2}}, keys)["verdict"].startswith("n/a")
    r = K.decide_runlevel({1: {"a": 0.1, "b": 0.0, "c": 0.2}, 2: {"a": 0.3, "b": 0.1, "c": 0.2}}, keys)
    assert r["n_seeds"] == 2 and r["mean"] == pytest.approx(0.15) and r["ci95"][0] <= 0.15 <= r["ci95"][1]
    assert r == K.decide_runlevel({1: {"a": 0.1, "b": 0.0, "c": 0.2}, 2: {"a": 0.3, "b": 0.1, "c": 0.2}}, keys)


def test_the_cluster_bootstrap_resamples_modules_and_reports_them():
    gain = {"a": 0.5, "b": 0.1, "c": -0.2, "d": 0.0}
    mod = {t: v[4] for t, v in SPEC.items()}
    r = K.cluster_gain(gain, mod, list(gain))
    assert r["n_clusters"] == 3 and r["n_targets"] == 4 and r["mean"] == pytest.approx(0.1)
    # independently: modules M1 (0.6 over 2), M2 (-0.2 over 1), M3 (0.0 over 1)
    rng = np.random.default_rng(20261004)
    sums, cnts = np.array([0.6, -0.2, 0.0]), np.array([2.0, 1.0, 1.0])
    pick = rng.integers(0, 3, size=(10000, 3))
    st = sums[pick].sum(axis=1) / cnts[pick].sum(axis=1)
    lo, hi = np.quantile(st, [0.025, 0.975])
    assert r["ci95"] == [round(float(lo), 6), round(float(hi), 6)]
    one = K.cluster_gain({"a": 0.2, "b": 0.4}, {"a": "M", "b": "M"}, ["a", "b"])
    assert one["n_clusters"] == 1 and one["ci95"] == [0.3, 0.3]
