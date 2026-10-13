"""`tools/run_until.py`: a job stops at its deadline or STOP file and says so (exit 75)."""

from __future__ import annotations

import importlib.util
import threading
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("run_until", REPO / "tools" / "run_until.py")
ru = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ru)


def test_a_natural_end_passes_the_childs_exit_code_through(tmp_path):
    assert ru.main(["--deadline", "2099-01-01T00:00:00Z", "--stop-file", str(tmp_path / "S"),
                    "--poll-s", "0.2", "--", "sh", "-c", "exit 3"]) == 3


def test_a_stop_file_stops_a_running_child_with_75(tmp_path):
    stop = tmp_path / "S"
    threading.Timer(0.6, stop.touch).start()
    t0 = time.time()
    rc = ru.main(["--deadline", "2099-01-01T00:00:00Z", "--stop-file", str(stop), "--poll-s", "0.2",
                  "--grace-s", "2", "--rss-log", str(tmp_path / "rss.json"), "--", "sleep", "60"])
    assert rc == ru.EX_STOPPED and time.time() - t0 < 10
    import json as _j
    doc = _j.loads((tmp_path / "rss.json").read_text())
    assert doc["peak_pss_gb"] <= doc["peak_rss_gb"] + 1e-9


def test_nothing_starts_after_the_deadline(tmp_path):
    assert ru.main(["--deadline", "2000-01-01T00:00:00Z", "--stop-file", str(tmp_path / "S"),
                    "--", "true"]) == ru.EX_STOPPED


def test_an_unwritable_rss_log_does_not_take_the_guard_down(tmp_path):
    """The 2026-10-13 ws-rtx4090 defect: a log path on a directory the host lacks must not end the
    wrapper (which would leave the child unguarded); the deadline/STOP still stops the child."""
    stop = tmp_path / "S"
    threading.Timer(0.8, stop.touch).start()
    bad = tmp_path / "file-not-dir"
    bad.write_text("x")
    rc = ru.main(["--deadline", "2099-01-01T00:00:00Z", "--stop-file", str(stop), "--poll-s", "0.2",
                  "--grace-s", "2", "--rss-log", str(bad / "rss.json"), "--", "sleep", "60"])
    assert rc == ru.EX_STOPPED


def test_the_queues_point_their_guard_paths_at_directories_their_host_has():
    import tomllib
    for q in sorted((REPO / "plan" / "queue").glob("2026-10-13-*.toml")):
        doc = tomllib.loads(q.read_text(encoding="utf-8"))
        # The host's own data_root (2026-10-13: the 5080 boxes joined, each with its own home).
        host = tomllib.loads((REPO / "config" / "hosts" / f"{doc['host_id']}.toml").read_text("utf-8"))
        root = str(host["paths"]["data_root"]).rstrip("/") + "/"
        for job in doc["job"]:
            a = job["argv"]
            for flag in ("--stop-file", "--rss-log"):
                assert a[a.index(flag) + 1].startswith(root), (q.name, flag)
