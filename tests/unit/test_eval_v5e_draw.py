"""`[S43f]`'s draw half (`scmd.eval.v5e_draw`) on the hand-built v5e view of `test_train_v5e.py`, CPU.

  * a target's draws are a function of (draw seed, key, batch): re-drawing reproduces them, and
    the other targets in the job do not move them;
  * every draw decodes through the view's own decoder, or is recorded as a decode error (a failure,
    never sent to Lean); the manifest records the card the draws ran on;
  * the population is refused when a key is not a view row, or is a row the arms trained on;
  * the corrupted-gold control moves pointers and nothing else;
  * the pointer-emission ratio is read over REAL positions only;
  * a missing tokenizer artifact falls back to the repo's card only when the ids match;
  * the CLI's battery is GAP-M7-007's, and CUDA is refused off node1.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_train_v5e as TV  # noqa: E402
from scmd.eval import v5e_draw as D  # noqa: E402
from scmd.model.sample import ConfidenceSampler, SamplerConfig  # noqa: E402
from scmd.model.scmd import TIERS  # noqa: E402
from scmd.train import v5e as V  # noqa: E402

pytestmark = pytest.mark.cpu_int


@pytest.fixture(autouse=True)
def _tiers(monkeypatch):
    monkeypatch.setitem(TIERS, "t_v5e", TV.T_NONE)
    monkeypatch.setitem(V.ARM_OF_TIER, "t_v5e", "none")
    torch.set_num_threads(1)


@pytest.fixture
def box(tmp_path):
    from scmd.model.scmd import build
    from scmd.train.ema import Ema

    TV.build_view(tmp_path / "v")
    TV.write_cores(tmp_path / "cores")
    src = V.V5eSource.from_host(TV._Host(tmp_path), TV._Spec(), cores_root=tmp_path / "cores")
    torch.manual_seed(0)
    model = build("t_v5e").eval()
    return src, model, Ema(model, decay=0.9)


def _held(src):
    side = src.splits_doc["assignment_by_id"]
    return [(src.shard.consts[int(c)]["name"], i) for i, c in enumerate(src.shard.const.tolist())
            if any(v == "test" for v in side[str(int(c))].values())]


SAMPLER = ConfidenceSampler(SamplerConfig(steps=4, temperature=1.0))
NAMES = lambda c: (("s", f"C{c}"),)  # noqa: E731


def _draw(src, model, key, row, **kw):
    cfg = D.DrawConfig(**{"n": 6, "batch": 3, "steps": 4, "temperature": 1.0, "draw_seed": 5, **kw})
    return D.draw_target(model, src, key, row, cfg, sampler=SAMPLER, tok=TV._Tok(), name_parts=NAMES,
                         device="cpu")


def test_a_target_s_draws_reproduce_and_do_not_depend_on_their_neighbours(box):
    src, model, _ema = box
    (k1, r1), (k2, r2) = _held(src)[:2]
    a = _draw(src, model, k1, r1)
    _draw(src, model, k2, r2)
    b = _draw(src, model, k1, r1)
    assert [d["text"] for d in a] == [d["text"] for d in b] and len(a) == 6
    assert [d["draw"] for d in a] == list(range(6))
    assert [d["text"] for d in _draw(src, model, k1, r1, draw_seed=6)] != [d["text"] for d in a]
    for d in a:
        assert (d["text"] is None) == (d["decode_error"] is not None)
        if d["text"] is not None:
            assert d["proof_sha"] == D.proof_sha(d["text"])


def test_syntax_off_is_the_default_draw_and_l1_draws_all_decode(box):
    """X-063: `syntax="off"` is the shipped draw, bitwise; `"l1"` is a different draw whose every
    candidate decodes."""
    src, model, _ema = box
    key, row = _held(src)[0]
    a = _draw(src, model, key, row)
    assert [d["text"] for d in _draw(src, model, key, row, syntax="off")] == [d["text"] for d in a]
    on = _draw(src, model, key, row, syntax="l1")
    assert len(on) == 6 and all(d["decode_error"] is None and d["text"] is not None for d in on)


def test_an_undecodable_draw_is_recorded_as_a_failure_not_dropped(box, monkeypatch):
    src, model, _ema = box
    key, row = _held(src)[0]

    def boom(*a, **k):
        raise ValueError("an index id in a proof")
    monkeypatch.setattr(src, "decode", boom)
    recs = _draw(src, model, key, row)
    assert len(recs) == 6 and all(r["text"] is None and "index id" in r["decode_error"] for r in recs)


def test_a_missing_release_file_is_a_broken_host_not_a_failed_draw(box, monkeypatch):
    """2026-10-31: a release copied without text/modules/ returned every gold control as
    `decode_error`, exit 0. An OSError is the host's, so it stops the job instead of being counted."""
    src, model, _ema = box
    key, row = _held(src)[0]

    def missing(*a, **k):
        raise FileNotFoundError("/release/text/modules/Mathlib.X.jsonl")
    monkeypatch.setattr(src, "decode", missing)
    with pytest.raises(FileNotFoundError, match="text/modules"):
        _draw(src, model, key, row)


def test_run_draws_writes_once_under_ema_and_records_the_card(box, tmp_path):
    src, model, ema = box
    targets = _held(src)[:2]
    cfg = D.DrawConfig(n=2, batch=2, steps=2, temperature=1.0)
    man = D.run_draws(model, ema, src, targets, cfg, sampler=SAMPLER, tok=TV._Tok(), name_parts=NAMES,
                      device="cpu", out=tmp_path / "job", manifest={"arm": "none"})
    assert man["n_candidates"] == 4 and man["identity"]["card"] == "cpu"
    assert man["draw_identity"].endswith("|cpu|cpu") and man["arm"] == "none"
    rows = [json.loads(x) for x in (tmp_path / "job" / "draws.jsonl").read_text().splitlines()]
    assert len(rows) == 4 and {r["target"] for r in rows} == {k for k, _ in targets}
    with pytest.raises(D.DrawError, match="write-once"):
        D.run_draws(model, ema, src, targets, cfg, sampler=SAMPLER, tok=TV._Tok(), name_parts=NAMES,
                    device="cpu", out=tmp_path / "job", manifest={})


def test_the_population_is_refused_on_a_view_that_trained_on_it_or_lacks_it(box):
    src, _m, _e = box
    side = src.splits_doc["assignment_by_id"]
    train = next(src.shard.consts[int(c)]["name"] for c in src.shard.const.tolist()
                 if all(v == "train" for v in side[str(int(c))].values()))
    held = [k for k, _ in _held(src)]
    assert [k for k, _ in D.rows_for(src.shard, src.splits_doc, held)] == held
    with pytest.raises(D.DrawError, match="TRAIN-side"):
        D.rows_for(src.shard, src.splits_doc, held[:1] + [train])
    with pytest.raises(D.DrawError, match="not rows of this view"):
        D.rows_for(src.shard, src.splits_doc, held[:1] + ["Nope.nope"])


def test_a_checkpoint_from_another_view_is_refused_by_the_draw_command(box, tmp_path, monkeypatch):
    """`cmd_v5e_draw` itself runs the corpus check (WP-M X2-10): a checkpoint whose `corpus_id` is
    another view's is refused before a draw is made, naming the run, while the same checkpoint
    recording THIS view's id is drawn. Only the I/O around the seam is stubbed — the config, the
    release layer, the tokenizer artifact, the weights on disk and the draw loop; the targets, the
    rows and the check are the command's own (`check_checkpoint_view` alone is tested in
    `test_train_tree.py`; this is its call)."""
    from types import SimpleNamespace

    from scmd.eval import v5e_cli as C
    from scmd.eval.cli import build_parser

    src, model, ema = box
    vid = src.shard.manifest["view"]["view_id"]
    spec = SimpleNamespace(seed=3, tier="t", model_tier="t_v5e", arm="scmd", resolved={"seed": 3})
    monkeypatch.setattr(C, "_source", lambda args: (None, spec, src))
    monkeypatch.setattr(C, "_layer", lambda release, database_id: SimpleNamespace(parts=NAMES))
    monkeypatch.setattr(D, "bare_resolvers", lambda layer: None)
    monkeypatch.setattr(D, "view_tokenizer", lambda shard: (TV._Tok(), "test"))
    drawn = []

    def run_draws(model, ema, src, targets, dcfg, **kw):
        drawn.append((targets, kw["manifest"]["checkpoint"]["corpus_id"]))
        return {"n_candidates": 0, "n_targets": len(targets), "decode_errors": 0, "wall_s": 0.0,
                "s_per_candidate": 0.0, "draw_identity": "test|cpu|cpu"}

    monkeypatch.setattr(D, "run_draws", run_draws)

    def draw(corpus_id, out):
        ck = {"run": "r-other", "corpus_id": corpus_id, "init_seed": None}
        monkeypatch.setattr(C, "_checkpoint", lambda cfg, args, spec, device, tree_vocab=None:
                            (model, ema, None, dict(ck)))
        args = build_parser().parse_args(["v5e-draw", "--config", "c", "--release", "r",
                                          "--run", "r-other", "--dev-n", "2", "--n", "2",
                                          "--out", str(tmp_path / out)])
        return C.cmd_v5e_draw(args)

    other = "b" * 64
    assert other != vid
    with pytest.raises(SystemExit, match="trained on corpus_id") as exc:
        draw(other, "refused")
    assert "run r-other" in str(exc.value) and other[:16] in str(exc.value) and vid[:16] in str(exc.value)
    assert drawn == [], "a checkpoint of another view was drawn"
    assert draw(vid, "drawn") == 0
    assert len(drawn) == 1 and drawn[0][1] == vid and len(drawn[0][0]) == 2


def test_the_corrupted_gold_moves_pointers_and_nothing_else(box):
    src, _m, _e = box
    cfg = D.DrawConfig()
    for key, row in _held(src):
        a = src.asm.assemble(row, seed=cfg.load_seed, epoch=cfg.load_epoch)
        if sum(1 for x in a.proof if x >= src.layout.v_out) == 0 or len(a.slot_consts) < 2:
            continue
        gold = D.gold_text(src, row, cfg, tok=TV._Tok(), name_parts=NAMES)
        bad = D.corrupted_gold(src, row, cfg, 3, tok=TV._Tok(), name_parts=NAMES)
        assert len(bad) == 3 and all(b != gold for b in bad)
        strip = lambda t: "".join(ch for ch in t if not ch.isalnum())  # noqa: E731
        assert all(strip(b) == strip(gold) for b in bad)   # same layout, other names
        return
    pytest.fail("no held-out row with a pointer and two slots")


def test_a_gold_with_no_pointer_to_move_is_excluded_not_corrupted(box):
    """The 2026-10-07 dry run's one accepted corruption was a pointer-free gold: moving nothing
    returns the gold, which verifies. Such a row yields no near miss at all."""
    src, _m, _e = box
    cfg = D.DrawConfig()
    seen = 0
    for _key, row in _held(src):
        a = src.asm.assemble(row, seed=cfg.load_seed, epoch=cfg.load_epoch)
        lay = src.layout
        movable = len(a.slot_consts) >= 2 and any(
            lay.v_out <= x < lay.v_out + len(a.slot_consts) for x in a.proof)
        bad = D.corrupted_gold(src, row, cfg, 2, tok=TV._Tok(), name_parts=NAMES)
        assert (len(bad) == 2) if movable else (bad == [])
        seen += 1
    assert seen


def test_pointer_emission_reads_real_positions_only(box):
    src, model, ema = box
    rows = [r for _k, r in _held(src)]
    rec = D.pointer_emission(model, ema, src, rows, seed=1, micro=4)
    assert rec["n_real_masked"] > 0 and rec["n_gold_pointer"] > 0
    assert rec["ratio"] == pytest.approx(rec["n_pred_pointer"] / rec["n_gold_pointer"])
    real = sum(len(src.asm.assemble(r).proof) for r in rows)
    assert rec["n_real_masked"] <= real        # the pad tail is never counted
    assert rec == D.pointer_emission(model, ema, src, rows, seed=1, micro=4)
    assert set(D.POINTER_EMISSION_FIELDS) <= set(rec)       # the fields v5e-score reads (A6's too)


def test_a_missing_artifact_falls_back_to_the_repo_card_only_when_the_ids_match(tmp_path):
    from types import SimpleNamespace

    from scmd.tok.cst.tokenizer import DEFAULT_DIR, Cst2k

    tid = Cst2k.base(DEFAULT_DIR).tokenizer_id
    sh = SimpleNamespace(manifest={"tokenizer": {"name": "cst2k", "stage": "base", "tokenizer_id": tid,
                                                 "artifact": str(tmp_path / "gone")}})
    tok, where = D.view_tokenizer(sh)
    assert tok.tokenizer_id == tid and "missing" in where
    sh.manifest["tokenizer"]["tokenizer_id"] = "0" * 64
    with pytest.raises(D.DrawError):
        D.view_tokenizer(sh)


def test_the_cli_battery_is_gap_m7_007_s_and_cuda_is_node1_s(monkeypatch):
    import argparse
    import socket

    from scmd.eval import v5e_cli as C
    sys.path.insert(0, str(TV.REPO))
    from tools.measure.ambient_baseline import BATTERY

    assert C.BATTERY == tuple(BATTERY) and len(C.BATTERY) == 15
    monkeypatch.setattr(socket, "gethostname", lambda: "hyperlolipop")
    with pytest.raises(SystemExit, match="node1"):
        C._device(argparse.Namespace(device="cuda"))
    assert C._device(argparse.Namespace(device="cpu")) == "cpu"
    from scmd.eval.cli import build_parser
    sub = build_parser()._subparsers._group_actions[0].choices
    assert {"v5e-population", "v5e-draw", "v5e-verify", "v5e-floor", "v5e-ptr", "v5e-score"} <= set(sub)


def test_oom_halve_redraws_the_target_at_half_the_batch_and_records_it(box):
    """X-064: `oom_halve` re-draws a target whose batch does not fit at half the batch, from a fresh
    generator — so the result IS the half-batch draw — and records the batch per draw. Off keeps
    the records' shape."""
    src, model, _ema = box
    key, row = _held(src)[0]

    class Tight:
        def __init__(self, cap):
            self.cap, self.calls = cap, []

        def sample(self, model, batch, **kw):
            b = int(batch["target"].shape[0])
            self.calls.append(b)
            if b > self.cap:
                raise torch.OutOfMemoryError("synthetic")
            return SAMPLER.sample(model, batch, **kw)

    def go(sampler, **kw):
        cfg = D.DrawConfig(**{"n": 8, "batch": 8, "steps": 4, "temperature": 1.0, "draw_seed": 5, **kw})
        return D.draw_target(model, src, key, row, cfg, sampler=sampler, tok=TV._Tok(),
                             name_parts=NAMES, device="cpu")

    t = Tight(cap=2)
    got = go(t, oom_halve=True)
    assert t.calls[:3] == [8, 4, 2] and all(d["batch"] == 2 for d in got)
    ref = go(SAMPLER, batch=2)
    assert [d["text"] for d in got] == [d["text"] for d in ref] and "batch" not in ref[0]
    with pytest.raises(torch.OutOfMemoryError):
        go(Tight(cap=2))
    assert "oom_halve" not in D.DrawConfig().as_dict() and D.DrawConfig(oom_halve=True).as_dict()["oom_halve"]


def test_shared_memory_and_compact_draw_the_same_proofs(box):
    """X-064: `SharedMemDecoder` is `Scmd.decode` for a replicated example (same function; on this
    CPU model, the same numbers), refuses a batch whose rows differ, and a sequential draw with
    `early_exit`, `compact` and `shared_memory` gives the plain sequential draw's texts."""
    from scmd.model.objective import encode_batch
    from scmd.model.shared_mem import SharedMemDecoder, SharedMemError

    src, model, _ema = box
    key, row = _held(src)[0]
    a = src.asm.assemble(int(row), seed=D.LOAD_SEED, epoch=0)
    b = D._batch_on(src, a, 3, "cpu")
    with torch.no_grad():
        enc = encode_batch(model, b)
        y = torch.randint(2, 20, b["proof"].shape)
        assert torch.allclose(SharedMemDecoder(model, enc).decode(enc, y), model.decode(enc, y),
                              atol=1e-5, rtol=0, equal_nan=True)
        other = src.asm.assemble(int(_held(src)[1][1]), seed=D.LOAD_SEED, epoch=0)
        mixed = src.collate([a, other], sampling=True)
        with pytest.raises(SharedMemError):
            SharedMemDecoder(model, encode_batch(model, src.device_batch(mixed, "cpu")))
    ly = int(b["proof"].shape[1])

    def go(**kw):
        s = ConfidenceSampler(SamplerConfig(steps=ly, temperature=1.0, max_take_per_step=1, **kw))
        cfg = D.DrawConfig(n=6, batch=3, steps=ly, temperature=1.0, draw_seed=5)
        return [d["text"] for d in D.draw_target(model, src, key, row, cfg, sampler=s, tok=TV._Tok(),
                                                 name_parts=NAMES, device="cpu")]

    assert go(early_exit=True, compact=True, shared_memory=True) == go()
