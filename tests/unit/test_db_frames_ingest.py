"""The absorbing identity's one definition, the stored byte layout, and the ingest's file side.

Pure — no Postgres. That the generated SQL accepts these files, that the witness rolls a bad load
back, and that checks and branches join to their states is `tools/db/ingest_dump.py --self-test`'s
claim against a scratch database carrying the real DDL.
"""

from __future__ import annotations

import pytest

from scmd.common.schemas import EOS_ID, MASK_ID, PAD_ID
from scmd.db import frames as F
from scmd.db import ingest as I
from scmd.tok.hf import LeanTokenizer

pytestmark = pytest.mark.cpu_int


@pytest.fixture(scope="module")
def tok():
    return LeanTokenizer.from_artifact("ms16k")


def test_frames_are_the_distinct_live_steps_minus_the_last():
    ids = [10, 11, 12, 13, PAD_ID, PAD_ID]
    ra = [1, 3, 3, 5, 5, 5]
    got = F.frames_of(ids, ra)
    assert [f.step for f in got] == [1, 3]
    assert got[0].ids == (10, MASK_ID, MASK_ID, MASK_ID, MASK_ID, MASK_ID)
    assert got[1].ids == (10, 11, 12, MASK_ID, MASK_ID, MASK_ID)
    assert all(len(f.mask_at) == len(ids) for f in got)


def test_a_step_that_resolved_only_padding_is_not_a_new_state():
    """Steps are read over the LIVE region: a pad-only step changes nothing a render can see."""
    ids = [10, 11, PAD_ID, PAD_ID]
    ra = [1, 4, 2, 3]
    assert [f.step for f in F.frames_of(ids, ra)] == [1]


def test_live_len_stops_at_a_resolved_eos():
    assert F.live_len([50, 60, EOS_ID, 70, PAD_ID]) == 2
    assert F.live_len([50, 60, PAD_ID, PAD_ID]) == 2
    assert F.live_len([PAD_ID, PAD_ID]) == 0


def test_the_stored_layout_round_trips_and_refuses_an_out_of_range_step():
    ids = [0, 32831, 16384, 7]
    assert F.unpack_i32(F.pack_i32(ids)) == ids
    assert F.unpack_i16(F.pack_i16([0, 1, 32])) == [0, 1, 32]
    with pytest.raises(Exception):
        F.pack_i16([1 << 16])


def test_frame_sha_is_over_the_stored_bytes():
    import hashlib
    ids = (1, 2, MASK_ID)
    assert F.frame_sha(ids) == hashlib.sha256(F.pack_i32(ids)).digest()


def test_state_fields_are_the_renderers(tok):
    body = tok.encode("by\n  intro x\n  exact x")
    ids = body + [PAD_ID] * 3
    ra = [1] + [2] * (len(body) - 1) + [3] * 3
    (fr,) = F.frames_of(ids, ra, len(body))
    got = F.state_fields(fr, live=len(body), base_names=[], vocab_size=tok.vocab_size,
                         tokenizer=tok)
    r = got["render"]
    assert got["n_holes"] == len(r.holes) >= 1
    assert got["prefix_end"] == r.prefix_end and got["first_hole_char"] == r.first_hole_char
    assert got["n_masked"] == len(body) - 1


def _prov(tok):
    return {"schema": I.PROVENANCE_SCHEMA,
            "checkpoint": {"vocab_size": tok.vocab_size},
            "variants": {"baseline": {"run_uuid": "u", "jsonl": "screen-scmd-baseline.jsonl"}}}


def test_a_dump_without_trajectories_is_refused(tmp_path, tok):
    row = {"variant": "baseline", "decl": "D", "draw": 0, "source": "by simp"}
    with pytest.raises(I.IngestRefused, match="--record-trajectories"):
        I.write_dump_files(_prov(tok), "baseline", [row], tmp_path, tokenizer=tok)


def test_a_row_of_another_variant_is_refused(tmp_path, tok):
    row = {k: 0 for k in I.TRAJ_KEYS} | {"variant": "C1", "decl": "D", "draw": 0}
    with pytest.raises(I.IngestRefused, match="C1"):
        I.write_dump_files(_prov(tok), "baseline", [row], tmp_path, tokenizer=tok)


def test_a_draw_whose_only_earlier_step_was_padding_yields_no_state(tmp_path, tok):
    body = tok.encode("by\n  exact x")
    row = {"variant": "baseline", "decl": "D", "draw": 0, "corpus_row": 3, "draw_seed": 9,
           "steps_taken": 3, "k": 0, "n_live": len(body), "base_names": [],
           "ids": body + [PAD_ID], "resolved_at": [2] * len(body) + [1]}
    # step 1 resolved only padding, so no live frame precedes the final one: nothing to store
    c = I.write_dump_files(_prov(tok), "baseline", [row], tmp_path, tokenizer=tok)
    assert c.trajectories == 1 and c.states == 0


def test_a_frame_with_no_resolved_content_is_counted_and_not_stored(tmp_path, tok):
    """An interior `<pad>` resolved first leaves a live region with nothing a render can show —
    `render_partial` refuses it (it would be the same `sorry` for every target) and the ingest
    counts the refusal instead of storing a state that measures nothing."""
    a, b = tok.encode("by\n  exact x")[:2]
    row = {"variant": "baseline", "decl": "D", "draw": 0, "corpus_row": 3, "draw_seed": 9,
           "steps_taken": 3, "k": 0, "n_live": 3, "base_names": [],
           "ids": [a, PAD_ID, b], "resolved_at": [3, 1, 3]}
    c = I.write_dump_files(_prov(tok), "baseline", [row], tmp_path, tokenizer=tok)
    assert c.states == 0 and c.refused == {"empty-frame": 1}


def test_the_variant_is_read_from_the_provenance_by_file_name(tmp_path, tok):
    assert I.variant_of(_prov(tok), tmp_path / "screen-scmd-baseline.jsonl", None) == "baseline"
    with pytest.raises(I.IngestRefused):
        I.variant_of(_prov(tok), tmp_path / "other.jsonl", None)


def test_a_check_row_needs_a_key_that_joins_a_state(tmp_path):
    with pytest.raises(I.IngestRefused, match="neither"):
        I.ingest_checks([{"step": 1}], port=0, dbname="x", workdir=tmp_path)


def test_the_check_record_is_exactly_the_lean_check_columns():
    from scmd.db.schema import TABLES
    table = [c for c in TABLES["lean_check"].cols if c not in ("check_id", "state_id",
                                                                 "checked_at")]
    assert list(I.CHECK_COLUMNS) == table
