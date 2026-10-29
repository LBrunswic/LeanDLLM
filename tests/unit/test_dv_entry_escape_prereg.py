"""X-092's pre-registration is the sweep's only source of numbers, and its decision rule is code.

`tests/fixtures/dv_entry_escape_prereg.json` was committed before any run; `tools/measure/
dv_entry_escape.py` reads its arms, seeds, steps, reads, floor and bars from it, and `decide()` is its
`decision_rule` applied to a summary. These tests hold the file to the toy it names and the rule to
each of its four outcomes on synthetic summaries — no training here.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
PREREG = REPO / "tests" / "fixtures" / "dv_entry_escape_prereg.json"


def _tool():
    spec = importlib.util.spec_from_file_location("dv_entry_escape", REPO / "tools/measure/dv_entry_escape.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["dv_entry_escape"] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def prereg():
    return json.loads(PREREG.read_text(encoding="utf-8"))


def test_the_arms_are_the_smoke_toys_cases_and_differ_in_the_cross_attention_init_alone(prereg):
    pytest.importorskip("torch")
    from test_model_dv_smoke import DIAGNOSTICS, ENTRY_FLOOR
    from scmd.model.scmd import TIERS

    assert prereg["escape_floor"] == pytest.approx(ENTRY_FLOOR)
    tier = TIERS["small_v6_dv"]
    for name, arm in prereg["arms"].items():
        over = DIAGNOSTICS[arm["case"]]
        assert set(over) <= {"cross_att_init_std"}, (name, over)     # the one knob
        got = over.get("cross_att_init_std", tier.cross_att_init_std)
        assert got == arm["cross_att_init_std"], (name, got)


def test_the_protocol_is_fixed_before_any_run(prereg):
    assert prereg["seeds"] == list(range(16)) and prereg["reliable"]["of"] == len(prereg["seeds"])
    assert prereg["reads"] == sorted(prereg["reads"]) and prereg["reads"][-1] == prereg["steps"]
    assert prereg["decision_read"] in prereg["reads"]
    assert prereg["amendments"] == []
    assert "TOY STEPS" in prereg["horizon"] and "claims nothing about the escape at pilot scale" in prereg["horizon"]
    assert len(prereg["decision_rule"]) == 4 and prereg["prediction"]


def _summary(prereg, *, shipped, x02, pre=0, binder=1.0, loss_ok=True, missing=False):
    """counts escaped at the decision read per arm; every other read copies it."""
    n = {"pre_r21": pre, "shipped": shipped, "xatt_0.2": x02}
    out = {}
    for arm in prereg["arms"]:
        out[arm] = {"escaped": {str(r): n[arm] for r in prereg["reads"]}, "binder_min": binder,
                    "loss_ok": loss_ok, "n_runs": 16 - (1 if missing and arm == "shipped" else 0),
                    "never": []}
    return out


@pytest.mark.parametrize("kw, outcome", [
    ({"shipped": 15, "x02": 16}, "keep_r21"),
    ({"shipped": 16, "x02": 10}, "keep_r21"),
    ({"shipped": 14, "x02": 15}, "propose_0.2"),
    ({"shipped": 14, "x02": 14}, "return_to_maintainer"),
    ({"shipped": 16, "x02": 16, "pre": 2}, "unreadable"),
    ({"shipped": 16, "x02": 16, "binder": 0.9}, "unreadable"),
    ({"shipped": 16, "x02": 16, "loss_ok": False}, "unreadable"),
    ({"shipped": 16, "x02": 16, "missing": True}, "unreadable"),
])
def test_decide_is_the_pre_registered_rule(prereg, kw, outcome):
    v = _tool().decide(_summary(prereg, **kw), prereg)
    assert v["outcome"] == outcome, v
    assert v["reasons"], "every verdict says why"


def test_the_summary_counts_escapes_per_read_from_the_runs(prereg, tmp_path):
    tool = _tool()
    runs = []
    for arm in prereg["arms"]:
        for s in prereg["seeds"]:
            e = 0.9 if (arm != "pre_r21" and s != 3) else 0.15
            reads = {str(r): {"entry": e, "proof_binder": 1.0, "target_binder": 1.0} for r in prereg["reads"]}
            runs.append({"arm": arm, "seed": s, "reads": reads, "loss_first": 5.0, "loss_last": 0.2})
    sm = tool.summarize(runs, prereg)
    assert sm["shipped"]["escaped"]["4000"] == 15 and sm["pre_r21"]["escaped"]["4000"] == 0
    assert sm["shipped"]["never"] == [3] and sm["shipped"]["n_runs"] == 16
    assert tool.decide(sm, prereg)["outcome"] == "keep_r21"
