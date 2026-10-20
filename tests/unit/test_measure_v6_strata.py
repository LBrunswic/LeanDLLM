"""`tools/measure/v6_strata.py` (X-087 (ii)/(iii)) on a synthetic v6 view (`build_view(v6_slices=True)`):
the gold-length bins and the foundation stratum come from the view's own arrays, the tables are
over the floor's complement, and the paired column is the arm minus the control, per stratum."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("torch")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))

from test_train_v5e import GOLD_SIZES, _gold, build_view  # noqa: E402
from tools.measure import v6_strata as V  # noqa: E402

N = 48


@pytest.fixture
def view(tmp_path):
    root = build_view(tmp_path / "v", n=N, v6_slices=True)
    # C5 becomes an Init constant: every target whose gold cites it is in the foundation stratum
    lines = (root / "consts.jsonl").read_text().splitlines()
    out = []
    for ln in lines:
        o = json.loads(ln)
        if int(o["c"]) == 5:
            o["module"] = "Init.Core"
        out.append(json.dumps(o))
    (root / "consts.jsonl").write_text("\n".join(out) + "\n")
    return root


def test_the_gold_length_is_the_proof_stream_and_the_bins_follow_it(view):
    gold = V.view_gold(view)
    assert len(gold) == N
    for i in range(N):
        g = GOLD_SIZES[i % len(GOLD_SIZES)]
        rec = gold[f"C{1000 + i}"]
        # build_view writes [13] + [14, H] per gold constant + [15, H]: 2g + 3 tokens
        assert rec["gold_len"] == 2 * g + 3
        assert rec["bin"] == {1: "1-8", 2: "1-8", 3: "9-16", 12: "17+"}[g]
        assert rec["cites_init_std"] == (5 in _gold(i))
        assert rec["cites_ambient"] is False
    assert V.bin_of(0) == "0" and V.bin_of(8) == "1-8" and V.bin_of(9) == "9-16" and V.bin_of(17) == "17+"


def test_an_ambient_core_list_marks_the_foundation_stratum_by_uid(view, tmp_path):
    amb = tmp_path / "ambient500.json"
    amb.write_text(json.dumps({"format": "scmd-view-core/1", "constants": [
        {"name": "C7", "decl_uid": f"{7:032x}"}, {"name": "C9"}]}))
    gold = V.view_gold(view, ambient=amb)
    for i in range(N):
        g = set(_gold(i))
        rec = gold[f"C{1000 + i}"]
        assert rec["cites_ambient"] == bool(g & {7, 9})
        assert rec["foundation"] == bool(g & {5, 7, 9})


def _per_target(floor=("C1000",)):
    """a0 solves 1 of 40 draws everywhere; a4 solves 6 on the long bins only; 20 draws for one target."""
    rows = []
    for i in range(N):
        t = f"C{1000 + i}"
        long = GOLD_SIZES[i % len(GOLD_SIZES)] >= 3
        rows.append({"target": t, "floor": t in floor, "a0.seed1.e24": [40, 1],
                     "a4.seed1.e24": [40, 6 if long else 1] if i != 47 else [20, 0]})
    return rows


def test_the_tables_are_over_the_complement_and_the_paired_gain_sits_in_the_long_bins(view):
    from scmd.eval.passk import pass_at_k

    res = V.strata(_per_target(), V.view_gold(view), control="a0.seed1.e24")
    assert res["n_complement"] == N - 1
    bins = res["gold_length_bins"]
    assert sum(b["n_targets"] for b in bins.values()) == N - 1
    short = bins["1-8"]["paired"]["a4.seed1.e24"]
    assert short["mean"] == 0.0 and short["ci"] == [0.0, 0.0]
    long = bins["17+"]["paired"]["a4.seed1.e24"]
    assert long["mean"] == pytest.approx(pass_at_k(40, 6, 32) - pass_at_k(40, 1, 32), abs=1e-6)
    assert long["ci"][0] > 0
    # i = 47 (gold size 12, the 17+ bin) has 20 draws in a4: counted short, never scored
    assert bins["17+"]["columns"]["a4.seed1.e24"]["n_short"] == 1
    assert bins["17+"]["paired"]["a4.seed1.e24"]["n"] == bins["17+"]["n_targets"] - 1
    f = res["foundation"]
    assert f["foundation"]["n_targets"] + f["not_foundation"]["n_targets"] == N - 1
    assert f["cites_init_std"]["n_targets"] == f["foundation"]["n_targets"] > 0


def test_the_cli_writes_the_tables_and_refuses_a_foreign_campaign(view, tmp_path):
    pt = tmp_path / "per_target.jsonl"
    pt.write_text("".join(json.dumps(r) + "\n" for r in _per_target()))
    out = tmp_path / "strata.json"
    assert V.main(["--per-target", str(pt), "--view", str(view), "--control", "a0.seed1.e24",
                   "--out", str(out)]) == 0
    doc = json.loads(out.read_text())
    assert set(doc["gold_length_bins"]) == {"1-8", "9-16", "17+"} and doc["control"] == "a0.seed1.e24"
    with pytest.raises(SystemExit, match="not a column"):
        V.strata(_per_target(), V.view_gold(view), control="x")
    with pytest.raises(SystemExit, match="another view"):
        V.strata(_per_target() + [{"target": "nope", "floor": False, "a0.seed1.e24": [40, 1]}],
                 V.view_gold(view))
