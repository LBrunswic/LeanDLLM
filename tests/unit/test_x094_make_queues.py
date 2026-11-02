"""X-094 / X-095: the generation-queue emitter (tools/x094/make_queues.py).

Held, because each is a way X-022 lost its jobs (doc §9): one queue per (host, arm) with no `after`; every
job under tools/run_until.py; a declared rate with its source; `timeout_s` >= 2.5x expected; and the job's
own `--max-wall-s` below `timeout_s` with room for what is in flight — the supervisor's timeout kills
run_until alone, and run_until's child lives in its own session. Emitted text must parse as a schema-2
queue, and nothing is ever written into plan/queue.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("x094_make_queues", ROOT / "tools/x094/make_queues.py")
M = importlib.util.module_from_spec(spec)
sys.modules["x094_make_queues"] = M
spec.loader.exec_module(M)

from scmd.pm.queue import TIMEOUT_FACTOR, parse_queue  # noqa: E402


def _prompts(tmp: Path, n: int) -> Path:
    p = tmp / "p.jsonl"
    p.write_text("".join(json.dumps({"prompt_id": f"id{i}"}) + "\n" for i in range(n)) + json.dumps({"prompt_id": "id0"}) + "\n")
    return p


def _emit(tmp: Path, *extra: str, arm="DSP-nc", host="node1", sps="0.4"):
    argv = ["--host", host, "--arm", arm, "--checkout", str(ROOT), "--set", f"main={_prompts(tmp, 50)}",
            "--s-per-sample", sps, "--rate-source", "pilot50 [m] node1 RTX 4090", "--until",
            "2026-11-03T00:00:00.000Z", "--out-dir", str(tmp / "q"), "--created-at", "2026-10-29T20:00:00.000Z",
            *extra]
    a = M.parser().parse_args(argv)
    return M.build(a)


def test_a_vllm_queue_wraps_run_until_bounds_itself_and_leases_the_card(tmp_path):
    name, text = _emit(tmp_path, "--cuda", "0")
    q = parse_queue(text, source=name)
    assert q.schema == 2 and q.host_id == "node1" and q.cuda_visible_devices == "0"
    (j,) = q.jobs
    assert j.needs_gpu and not j.after and j.guard.kind == "always"
    argv = list(j.argv)
    assert argv[1] == "tools/run_until.py" and "--deadline" in argv and "--stop-file" in argv
    inner = argv[argv.index("--") + 1:]
    assert "tools/x094/sample_vllm.py" in inner and "CUDA_VISIBLE_DEVICES=0" in inner
    wall = float(inner[inner.index("--max-wall-s") + 1])
    assert j.expected_minutes == round(10 + 50 * 40 * 0.4 / 60, 1)          # 50 unique prompts x n=40
    assert j.timeout_s >= TIMEOUT_FACTOR * j.expected_minutes * 60 - 1 and j.timeout_s >= 2.5 * j.expected_minutes * 60 - 1
    assert wall == pytest.approx(2.0 * j.expected_minutes * 60, abs=1) and wall + 32 * 40 * 0.4 < j.timeout_s
    assert "pilot50 [m]" in j.expected_minutes_source


def test_a_claude_queue_is_node1_only_and_its_timeout_covers_a_call_in_flight(tmp_path):
    name, text = _emit(tmp_path, "--pilot", arm="Sn", sps="30")
    (j,) = parse_queue(text, source=name).jobs
    assert not j.needs_gpu
    inner = list(j.argv)[list(j.argv).index("--") + 1:]
    assert "tools/x094/claude_cli.py" in inner and inner[inner.index("--concurrency") + 1] == "4"
    wall = float(inner[inner.index("--max-wall-s") + 1])
    assert wall + 900 <= j.timeout_s                                            # one 900 s call still fits
    assert j.expected_minutes == round(1 + 50 * 4 * 30 / 4 / 60, 1)
    with pytest.raises(SystemExit, match="node1"):
        _emit(tmp_path, arm="Op", host="ws-rtx5080-third")


def test_refusals(tmp_path):
    with pytest.raises(SystemExit, match="--cuda"):
        _emit(tmp_path)                                                        # a vLLM queue names its card
    with pytest.raises(SystemExit, match="not a sampled arm"):
        _emit(tmp_path, "--cuda", "0", arm="H-OPEN")
    a = M.parser().parse_args(["--host", "node1", "--arm", "DSP-nc", "--checkout", str(ROOT), "--set", "x=y",
                               "--s-per-sample", "1", "--rate-source", " ", "--until", "2026-11-03T00:00:00.000Z",
                               "--cuda", "0"])
    with pytest.raises(SystemExit, match="rate-source"):
        M.build(a)
    with pytest.raises(SystemExit, match="plan/queue"):
        M.main(["--host", "node1", "--arm", "DSP-nc", "--checkout", str(ROOT), "--set", f"m={_prompts(tmp_path, 3)}",
                "--s-per-sample", "1", "--rate-source", "r", "--until", "2026-11-03T00:00:00.000Z", "--cuda", "0",
                "--out-dir", str(ROOT / "plan" / "queue")])


def test_one_queue_holds_one_arm_and_no_job_waits_on_another(tmp_path):
    p2 = tmp_path / "b.jsonl"
    p2.write_text(json.dumps({"prompt_id": "z"}) + "\n")
    name, text = _emit(tmp_path, "--cuda", "0", "--set", f"other={p2}")
    q = parse_queue(text, source=name)
    assert len(q.jobs) == 2 and all(not j.after for j in q.jobs)
    assert all("--arm" in j.argv and j.argv[list(j.argv).index("--arm") + 1] == "DSP-nc" for j in q.jobs)
