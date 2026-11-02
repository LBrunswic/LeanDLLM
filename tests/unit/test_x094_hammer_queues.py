"""X-094 WP-X4: the hammer arms' CPU queues (`tools/x094/hammer_queues.py`): schema 2, one queue per (pin, arm,
budget), the arm's verify (H-OPEN inside its premise server), its gold control and the Try-this re-check `after`
it; every job self-bounded (`hammer_jobs.py run --max-wall-s`, 2.0x expected) below `timeout_s` (2.5x), the
rate's source written into each job; refused into plan/queue and without a measured rate. No /data."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
_SPEC = importlib.util.spec_from_file_location("x094_hammer_queues", ROOT / "tools" / "x094" / "hammer_queues.py")
HQ = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(HQ)

from scmd.pm.queue import parse_queue  # noqa: E402


def _job(arm, pin, pop, cond, n=25):
    verify = ["systemd-run", "--user", "--scope", "taskset", "-c", "16-31", "py", "-m", "scmd.eval.cli", "v5e-verify",
              "--jobs", "2", "--draws", f"/j/{arm}/{pop}/{cond}"]
    return {"id": f"{arm}-{pop}-{cond}", "arm": arm, "label": arm, "budget": "primary", "pin": pin, "pop": pop,
            "cond": cond, "n_targets": n, "server": ("v4.34.0" if pin == "v6b" else "v4.33.0") if arm == "H-OPEN" else None,
            "argv": verify, "gold": {"n_targets": n, "argv": [*verify[:-1], f"/j/{arm}.gold/{pop}/{cond}"]},
            "trythis_argv": ["py", "tools/x094/hammer_jobs.py", "trythis", "--job", f"/j/{arm}/{pop}/{cond}",
                             "--jobs", "2", "--verify"]}


COMMANDS = {"set": "headline", "budget": "primary", "out": "/j",
            "jobs": [_job("H-OPEN", "v6b", "v6b_mathlib", "OPEN"), _job("H-BASE", "v6b", "v6b_mathlib", "BASE"),
                     _job("H-OPEN", "v6b", "v6b_p2m", "OPEN", n=10), _job("H-OPEN", "v5e", "v5e_test1000", "OPEN")]}
RATES = {"server_up_s": 61, "rates": {pin: {k: {"s_per_target": 6.0, "jobs": 2, "source": "pilot 2026-10-29"}
                                            for k in ("arm-H-OPEN", "arm-H-BASE", "gold", "trythis")}
                                      for pin in ("v5e", "v6b")}}


def test_one_queue_per_pin_and_arm_three_jobs_per_population_self_bounded():
    out = dict(HQ.build(COMMANDS, RATES, checkout="/ck", until="2026-11-03T00:00:00.000Z", jobs=4,
                        created="2026-10-29T23:00:00.000Z", rates_path="/r.json"))
    assert sorted(out) == ["2026-10-29-node1-x094-H-BASE-v6b-headline", "2026-10-29-node1-x094-H-OPEN-v5e-headline",
                           "2026-10-29-node1-x094-H-OPEN-v6b-headline"]
    q = parse_queue(out["2026-10-29-node1-x094-H-OPEN-v6b-headline"], source="t")
    ids = [j.id for j in q.jobs]
    assert ids == ["x094-H-OPEN-v6b-v6b_mathlib-OPEN", "x094-H-OPEN-v6b-v6b_mathlib-OPEN-gold",
                   "x094-H-OPEN-v6b-v6b_mathlib-OPEN-trythis", "x094-H-OPEN-v6b-v6b_p2m-OPEN",
                   "x094-H-OPEN-v6b-v6b_p2m-OPEN-gold", "x094-H-OPEN-v6b-v6b_p2m-OPEN-trythis"]
    for j in q.jobs:
        argv = list(j.argv)
        assert argv[1:4] == ["tools/x094/hammer_jobs.py", "run", "--max-wall-s"] and not j.needs_gpu
        bound = int(argv[4])
        assert bound <= HQ.MAX_WALL_FACTOR * j.expected_minutes * 60 + 1
        assert j.timeout_s >= HQ.TIMEOUT_FACTOR * j.expected_minutes * 60 and j.timeout_s >= bound + HQ.GRACE_S
        assert "pilot 2026-10-29" in j.expected_minutes_source and "/r.json" in j.expected_minutes_source
        # H-OPEN's verify and its Try-this re-check run inside the premise server; its gold control does not
        assert ("--server" in argv) == (not j.id.endswith("-gold"))
        if j.id.endswith("-trythis"):
            assert list(j.after) == [j.id[: -len("-trythis")]]
        if "p2m" in j.id:
            assert argv[argv.index("--jobs", 5) + 1] == "1"             # D6: 64 GB workers one at a time
        else:
            assert argv[argv.index("--jobs", 5) + 1] == "4"
    base = parse_queue(out["2026-10-29-node1-x094-H-BASE-v6b-headline"], source="t")
    assert not any("--server" in j.argv for j in base.jobs)


def test_a_missing_rate_and_plan_queue_are_refused(tmp_path):
    with pytest.raises(SystemExit, match="no measured rate"):
        HQ.build(COMMANDS, {"rates": {}}, checkout="/ck", until="2026-11-03T00:00:00.000Z", jobs=4)
    with pytest.raises(SystemExit, match="plan/queue"):
        HQ.main(["--commands", "x", "--rates", "y", "--checkout", "/ck", "--until", "2026-11-03T00:00:00.000Z",
                 "--out-dir", str(ROOT / "plan" / "queue")])
