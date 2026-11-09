"""Population keys an arm's VIEW cannot hold, scored as FAILURES — the maintainer's ruling of 2026-11-09, (A)
(`scmd.eval.known_refusals`). A6's tokenizer refuses four held-out init/std rows A0's view holds (rare label
words); A6 is read on the SAME populations, and those four count as misses — stated, never dropped.

* the carry rule (`v5e_cli._carry_by_name`) excuses EXACTLY the keys the committed record lists for THIS view and
  slice: a listed key that is a row refuses (a stale record), an unlisted missing key still refuses;
* `_keys` does not ask the view to draw a listed key and stamps the job (`known_refusals`);
* `load_job` gives each listed key the job's n draws, none accepted, and refuses a stamp the record does not back;
* the committed record names the four keys, A6's view and the ruling.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from scmd.data.view.shard2 import Shard2
from scmd.eval import known_refusals as KR
from scmd.eval import v5e_cli as C
from scmd.eval import v5e_population as P

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_eval_v5e_population_carry import _dv_views  # noqa: E402

GHOST = "Ghost.never_a_row"


def _record(tmp_path, view_id, keys, slice_key="mathlib"):
    rec = {"format": KR.FORMAT, "view_id": view_id, "ruling": {"answer": "(A): score them as FAILURES"},
           "slices": {slice_key: [{"key": k, "refusal": "tokenizer:undeclared_word"} for k in keys]}}
    (tmp_path / "rec.json").write_text(json.dumps(rec))
    return ("rec.json",)


@pytest.fixture()
def views(tmp_path, monkeypatch):
    a, b, e = _dv_views(tmp_path)
    monkeypatch.setattr(KR, "REPO", tmp_path)
    names = [*e["names"], GHOST]
    return a, b, {**e, "names": names, "names_sha256": P.names_sha(names),
                  "const_ids": [*e["const_ids"], 987654321], "n": len(names)}


def test_the_carry_excuses_exactly_the_recorded_key_for_this_view(tmp_path, monkeypatch, views):
    a, b, e = views
    vid = json.loads((b / "manifest.json").read_text())["view"]["view_id"]
    monkeypatch.setattr(KR, "RECORDS", ())
    with pytest.raises(SystemExit, match="not rows of this A6 view"):
        C.carry_population(e, Shard2(b), dv=True)                    # no record: refused, as before
    monkeypatch.setattr(KR, "RECORDS", _record(tmp_path, "f" * 64, [GHOST]))
    with pytest.raises(SystemExit, match="not rows of this A6 view"):
        C.carry_population(e, Shard2(b), dv=True)                    # another view's record excuses nothing
    monkeypatch.setattr(KR, "RECORDS", _record(tmp_path, vid, [GHOST], slice_key="init"))
    with pytest.raises(SystemExit, match="not rows of this A6 view"):
        C.carry_population(e, Shard2(b), dv=True)                    # nor another slice's
    monkeypatch.setattr(KR, "RECORDS", _record(tmp_path, vid, [GHOST]))
    assert C.carry_population(e, Shard2(b), dv=True) == e["view_id"]
    monkeypatch.setattr(KR, "RECORDS", _record(tmp_path, vid, [GHOST, e["names"][0]]))
    with pytest.raises(SystemExit, match="ARE rows of it"):
        C.carry_population(e, Shard2(b), dv=True)                    # a listed key that is a row: stale


def test_keys_does_not_draw_a_recorded_key_and_stamps_the_job(tmp_path, monkeypatch, views):
    a, b, e = views
    vid = json.loads((b / "manifest.json").read_text())["view"]["view_id"]
    monkeypatch.setattr(KR, "RECORDS", _record(tmp_path, vid, [GHOST]))
    p = tmp_path / "pop.json"
    p.write_text(json.dumps(P.fixture_doc_slices({"mathlib": e}, final=True)))
    keys, info = C._keys(argparse.Namespace(population=str(p), population_key="mathlib", dev_n=0, limit=0),
                         SimpleNamespace(shard=Shard2(b), is_dv=True))
    assert GHOST not in keys and keys == [k for k in e["names"] if k != GHOST]
    kr = info["known_refusals"]
    assert kr["keys"] == [GHOST] and kr["view_id"] == vid and kr["slice"] == "mathlib" and kr["verdict"] == KR.VERDICT
    assert info["population_sha"] == e["names_sha256"], "the job keeps the FULL population's sha"


def _job(tmp_path, kr, *, drawn=("T1",), n=3):
    d = tmp_path / "job"
    d.mkdir(parents=True, exist_ok=True)
    (d / "draws.jsonl").write_text("".join(
        json.dumps({"target": t, "draw": i, "text": "by simp", "proof_sha": f"{t}{i}", "decode_error": None}) + "\n"
        for t in drawn for i in range(n)))
    man = {"arm": "dv", "seed": 1, "view_id": "d" * 64, "population_sha": "p", "draw": {"n": n},
           "checkpoint": {"epochs_completed": 30, "run_epochs": 30}, "draw_identity": "h|cuda|x"}
    if kr is not None:
        man["known_refusals"] = kr
    (d / "manifest.json").write_text(json.dumps(man))
    return d


def test_load_job_scores_a_recorded_key_as_n_failures_and_refuses_an_unbacked_stamp(tmp_path, monkeypatch):
    from scmd.eval.v5e_score import ACCEPTED
    monkeypatch.setattr(KR, "REPO", tmp_path)
    monkeypatch.setattr(KR, "RECORDS", _record(tmp_path, "d" * 64, [GHOST]))
    _keys, prov = KR.for_view("d" * 64, "mathlib")
    verdicts = {("T1", "T10"): ACCEPTED}
    j = C.load_job(_job(tmp_path, prov), verdicts)
    assert j.nc(GHOST) == (3, 0) and j.nc("T1") == (3, 1)
    assert set(j.per_target[GHOST]) == {KR.VERDICT}
    bad = {**prov, "keys": [GHOST, "Other"]}
    with pytest.raises(SystemExit, match="not the committed record"):
        C.load_job(_job(tmp_path / "x", bad), verdicts)                     # a stamp the record does not back
    with pytest.raises(SystemExit, match="were drawn"):
        C.load_job(_job(tmp_path / "y", prov, drawn=("T1", GHOST)), verdicts)
    monkeypatch.setattr(KR, "RECORDS", ())
    with pytest.raises(SystemExit, match="not the committed record"):
        C.load_job(_job(tmp_path / "z", prov), verdicts)                    # the record withdrawn


def test_the_committed_record_names_a6s_four_keys_its_view_and_the_ruling():
    rec = KR.load(KR.REPO / KR.RECORDS[0])
    assert rec["view_id"] == "a47c185b2d18eb54ef5c9093b8d9d8329558589187a7ad67d142b1b73c9c06ad"
    assert rec["arm_tier"] == "pilot40m-v6-dv"
    assert {s: [e["key"] for e in v] for s, v in rec["slices"].items()} == {
        "init": ["List.getElem_take", "Std.IsLinearOrder.of_lt"],
        "std": ["Array.toArray_iterFromIdxM", "Std.Iter.toList_intermediateZip_of_finite"]}
    assert all(e["refusal"] == "tokenizer:undeclared_word" for v in rec["slices"].values() for e in v)
    assert rec["ruling"]["answer"].startswith("(A)") and rec["ruling"]["date"] == "2026-11-09"
    keys, prov = KR.for_view(rec["view_id"], "init")
    assert keys == ["List.getElem_take", "Std.IsLinearOrder.of_lt"] and prov["record"] == KR.RECORDS[0]
    assert KR.for_view(rec["view_id"], "mathlib") == ([], None), "mathlib, [S50]'s deciding slice, is complete"
    # the population fixture the record was measured against: every key is a member of its slice
    fx = json.loads((KR.REPO / rec["population_fixture"]).read_text())
    for s, v in rec["slices"].items():
        assert {e["key"] for e in v} <= set(fx["populations"][s]["names"]), s
