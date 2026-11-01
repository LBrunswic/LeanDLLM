"""The rented-card admission gate (the maintainer, 2026-11-01): what a record must say to admit a card,
and that v5e-draw refuses CUDA on a role-admitted host without one. No GPU is touched."""
from __future__ import annotations

import argparse
import json

import pytest

from scmd.eval import admission as A
from scmd.eval import v5e_cli as C

CARD = "NVIDIA GeForce RTX 4090"


def _rec(**kw):
    r = {"format": A.FORMAT, "idle": True, "gemm_tflops": 154.3, "card": CARD, "host": "ab9b", "boot_id": "b1"}
    r.update(kw)
    return r


def test_a_passing_record_admits_and_each_failure_is_named():
    assert A.check(_rec(), min_tflops=120, card=CARD, boot="b1", host="ab9b") == []
    assert "no admission record" in A.check(None, min_tflops=120)[0]
    cases = {"TFLOPS": _rec(gemm_tflops=110.0), "not idle": _rec(idle=False), "re-run the gate": _rec(boot_id="b0"),
             "this card is": _rec(card="NVIDIA GeForce RTX 5090"), "the draw ran on": _rec(host="other"),
             "format": _rec(format="admission/0")}
    for needle, rec in cases.items():
        why = A.check(rec, min_tflops=120, card=CARD, boot="b1", host="ab9b")
        assert len(why) == 1 and needle in why[0], (needle, why)


def _args(stage="S43f"):
    return argparse.Namespace(device="cuda:0", stage=stage)


def test_v5e_draw_admits_a_rented_card_only_with_its_record(monkeypatch, tmp_path):
    import socket

    import torch

    monkeypatch.setenv("SCMD_HOST", "vast-4090")
    monkeypatch.setattr(socket, "gethostname", lambda: "ab9b")
    monkeypatch.setattr(torch.cuda, "get_device_name", lambda i=None: CARD)
    monkeypatch.setattr(torch.cuda, "current_device", lambda: 0)
    monkeypatch.setattr(A, "boot_id", lambda: "b1")
    from scmd.common import paths

    real = paths.load_host_config
    monkeypatch.setattr(paths, "load_host_config",
                        lambda name=None: __import__("dataclasses").replace(real("vast-4090"), data_root=tmp_path))
    with pytest.raises(SystemExit, match="no admission record"):
        C._device(_args())
    (tmp_path / "pm").mkdir()
    (tmp_path / "pm" / "admission.json").write_text(json.dumps(_rec()), "utf-8")
    assert C._device(_args()) == "cuda:0"
    (tmp_path / "pm" / "admission.json").write_text(json.dumps(_rec(gemm_tflops=99.0)), "utf-8")
    with pytest.raises(SystemExit, match="TFLOPS"):
        C._device(_args())


def test_a_listed_hostname_is_admitted_as_before_and_an_unlisted_one_is_named(monkeypatch):
    import socket

    monkeypatch.setattr(socket, "gethostname", lambda: "node1")
    assert C._device(_args()) == "cuda:0"
    monkeypatch.setenv("SCMD_HOST", "hyperlolipop")
    monkeypatch.setattr(socket, "gethostname", lambda: "hyperlolipop")
    with pytest.raises(SystemExit, match="role 'dev', not one of the admitted roles"):
        C._device(_args())


def test_admission_creates_the_metric_store_a_fresh_rental_lacks_and_never_touches_one_that_exists(
        monkeypatch, tmp_path):
    """2026-11-01: on a fresh Vast box `scmd.pm.supervisor` refused every queue, "no metric store at
    /data/scmd/metrics.sqlite3"; admission runs first on every rental, so it makes the empty store."""
    import dataclasses

    from scmd.common import paths
    from scmd.pm.jobs import connect_readonly

    cfg = dataclasses.replace(paths.load_host_config("vast-4090"), data_root=tmp_path)
    monkeypatch.setattr(paths, "load_host_config", lambda name=None: cfg)
    monkeypatch.setattr(A, "measure", lambda index=0, seconds=A.SECONDS: _rec(boot_id=A.boot_id()))
    assert A.main([]) == 0
    assert (tmp_path / "pm" / "admission.json").is_file() and cfg.metrics_db.is_file()
    connect_readonly(cfg.metrics_db).close()                      # what the supervisor opens
    before = cfg.metrics_db.stat().st_mtime_ns
    assert A.ensure_store(cfg) is False and cfg.metrics_db.stat().st_mtime_ns == before
