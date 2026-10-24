"""`v5e-draw` records which init seed built the weights it draws from (`tt_score`'s distinct_init).

The trainer's checkpoint `config_resolved` carries no `run` section, so the init flag is read from
the run's own `start` events — one value per launch and resume, and only a single agreed value is an
answer."""
from __future__ import annotations

import json
from pathlib import Path

from scmd.eval.v5e_cli import init_seed_of, start_record_init_flags


def _write(p: Path, flags: list[object]) -> Path:
    lines = [{"kind": "header", "run_id": "r"}]
    for f in flags:
        pl = {"cpu_affinity": [0]}
        if f is not None:
            pl["init_seed_from_run"] = f
        lines.append({"at": "t", "event": "start", "kind": "event", "payload": pl})
        lines.append({"kind": "step", "step": 1, "loss": 0.5})
    p.write_text("".join(json.dumps(x, separators=(",", ":")) + "\n" for x in lines), "utf-8")
    return p


def test_a_checkpoint_config_without_a_run_section_reads_as_init_seed_zero():
    # the defect this guards: the TrainSpec dict has `seed` and no `run`, so the flag reads False
    assert init_seed_of({"seed": 2, "tier": "pilot40m-tree"}) == 0
    assert init_seed_of({"seed": 2, "run": {"init_seed_from_run": True}}) == 2


def test_start_records_give_one_agreed_flag_across_resumes(tmp_path):
    assert start_record_init_flags(_write(tmp_path / "m.jsonl", [True, True, True])) == {True}
    assert start_record_init_flags(_write(tmp_path / "f.jsonl", [False])) == {False}


def test_conflicting_or_absent_start_records_are_not_an_answer(tmp_path):
    assert start_record_init_flags(_write(tmp_path / "c.jsonl", [True, False])) == {True, False}
    assert start_record_init_flags(_write(tmp_path / "n.jsonl", [None])) == set()
    assert start_record_init_flags(tmp_path / "missing.jsonl") == set()


def test_the_trainer_s_own_layout_payload_spec_is_read(tmp_path):
    # `scmd.train.run` writes the flag at payload.spec.init_seed_from_run (x067-tree-s1's start record)
    p = tmp_path / "s.jsonl"
    p.write_text(json.dumps({"event": "start", "kind": "event",
                             "payload": {"spec": {"init_seed_from_run": True, "seed": 1}}}) + "\n", "utf-8")
    assert start_record_init_flags(p) == {True}
    assert start_record_init_flags(Path("/data/scmd/runs/x067-tree-s1/metrics.jsonl")) in ({True}, set())


def test_a_torn_line_is_skipped_not_fatal(tmp_path):
    p = _write(tmp_path / "t.jsonl", [True])
    with open(p, "a", encoding="utf-8") as fh:
        fh.write('{"at":"t","event":"start","kind":"event","payload":{"init_seed_from_r')
    assert start_record_init_flags(p) == {True}
