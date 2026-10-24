"""Stage B G-B2 (STAGE-B-SCOPE §3): `v5e-draw --eos-mode` and the proof canvas, CPU.

`--eos-mode {off,cut,void}` passes `SamplerConfig.eos_mode` (P17's terminator modes) through
`confidence_knobs`, so it is recorded only when set and is part of the scorer's sampler signature;
refused under `--sampler ar/tree/dv` and on a checkpoint not trained with
`objective.eos_terminator` (the --config's, before the load, and the checkpoint's own, after).

The canvas (`DrawConfig.canvas_ly` / `canvas_policy`): the sampler reads its canvas off
`batch["proof"]`, so `_batch_on` trims `proof`, `proof_mask` and `spans` to it after `collate` —
`fixed` (`--canvas-ly C`), `oracle` (the gold's training bucket, pow2(len + 1) in [16, Ly]: a
diagnostic upper bound that LEAKS length) or `mix` (a fixed per-draw schedule over
`CANVAS_MIX`, contiguous blocks, a batch never straddling two canvases). Under a one-take-per-step
sampler the step budget equals the canvas (`--steps == --canvas-ly`, refused otherwise; under
oracle/mix each batch runs `steps = its canvas` and `--steps` must name the model's Ly). Refused
under ar/tree/dv and on the text controls; recorded in the `draw` block and the sampler entry only
when set.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_stageb_inert as SH  # noqa: E402
import test_train_v5e as TV  # noqa: E402
from scmd.eval import v5e_cli as C  # noqa: E402
from scmd.eval import v5e_draw as D  # noqa: E402
from scmd.eval import v5e_score as S  # noqa: E402
from scmd.model.sample import ConfidenceSampler, SamplerConfig  # noqa: E402

pytestmark = pytest.mark.cpu_int


@pytest.fixture(autouse=True)
def _tiers(monkeypatch):
    SH.install_tiers(monkeypatch)


def _ns(*extra):
    from scmd.eval.cli import build_parser
    return build_parser().parse_args(["v5e-draw", "--config", "c", "--release", "r", "--out", "o",
                                      *extra])


# ── eos_mode ────────────────────────────────────────────────────────────────────────────────────
def test_eos_mode_is_a_knob_recorded_only_when_set_and_part_of_the_signature():
    assert _ns().eos_mode == SamplerConfig.eos_mode == "off"
    assert "eos_mode" not in C.confidence_knobs(_ns())
    for mode in ("cut", "void"):
        knobs = C.confidence_knobs(_ns("--eos-mode", mode))
        assert knobs == {"eos_mode": mode}
        entry = C.confidence_sampler_entry(D.DrawConfig(), knobs)
        assert entry["eos_mode"] == mode
        assert S.sampler_signature(entry) != S.sampler_signature(
            C.confidence_sampler_entry(D.DrawConfig(), {}))
    assert "eos_mode" not in S.SAMPLER_PERF_KNOBS


@pytest.mark.parametrize("sampler,extra,match", [
    ("ar", [], "ConfidenceSampler knob"),
    ("tree", ["--tree-sidecar", "x"], "flat-sampler knob"),
    ("dv", [], "ConfidenceSampler knob"),
])
def test_eos_mode_is_refused_under_ar_tree_and_dv(sampler, extra, match):
    with pytest.raises(SystemExit, match=match):
        C.check_sampler_args(_ns("--sampler", sampler, *extra, "--eos-mode", "cut"))


def test_eos_mode_is_refused_on_a_config_without_eos_terminator(tmp_path, monkeypatch):
    SH.install_seams(monkeypatch, tmp_path, eos_terminator=False)
    with pytest.raises(SystemExit, match="eos_terminator"):
        C.cmd_v5e_draw(SH.parse(tmp_path / "job", ["--eos-mode", "cut"]))
    assert not (tmp_path / "job" / "draws.jsonl").exists()


def test_eos_mode_is_refused_on_a_checkpoint_without_eos_terminator(tmp_path, monkeypatch):
    """The --config says yes; the checkpoint's own resolved config — the truth — says no."""
    SH.install_seams(monkeypatch, tmp_path, eos_terminator=True, ckpt_eos_terminator=False)
    with pytest.raises(SystemExit, match="eos_terminator"):
        C.cmd_v5e_draw(SH.parse(tmp_path / "job", ["--eos-mode", "void"]))
    assert not (tmp_path / "job" / "draws.jsonl").exists()


@pytest.mark.parametrize("mode", ["cut", "void"])
def test_an_eos_mode_job_draws_end_to_end_and_records_its_mode(mode, tmp_path, monkeypatch):
    _raw, man = SH.run_job(monkeypatch, tmp_path, tmp_path / "job",
                           SH.L1SEQ + ["--eos-mode", mode, "--record-ids"])
    assert man["sampler"]["eos_mode"] == mode and man["n_candidates"] > 0


# ── the canvas ──────────────────────────────────────────────────────────────────────────────────
def test_the_canvas_is_recorded_only_when_set_and_bad_values_are_refused():
    d = D.DrawConfig().as_dict()
    assert "canvas_ly" not in d and "canvas_policy" not in d
    assert D.DrawConfig(canvas_ly=16).as_dict()["canvas_ly"] == 16
    assert D.DrawConfig(canvas_policy="oracle").as_dict()["canvas_policy"] == "oracle"
    for bad in (dict(canvas_ly=-1), dict(canvas_policy="nope"),
                dict(canvas_ly=16, canvas_policy="oracle"), dict(canvas_ly=16, canvas_policy="mix")):
        with pytest.raises(D.DrawError):
            D.DrawConfig(**bad)


class Spy:
    """A `ConfidenceSampler` that records the canvas and step budget of every call."""

    calls: list = []

    def __init__(self, monkeypatch):
        Spy.calls = []
        orig = ConfidenceSampler.sample

        def sample(self_, model, batch, **kw):
            Spy.calls.append((int(batch["proof"].shape[1]), int(batch["proof_mask"].shape[1]),
                              int(batch["target"].shape[0]), int(self_.cfg.steps)))
            return orig(self_, model, batch, **kw)
        monkeypatch.setattr(ConfidenceSampler, "sample", sample)


@pytest.fixture
def box(tmp_path):
    from scmd.model.scmd import build
    src = SH.make_source(tmp_path)
    torch.manual_seed(0)
    return src, build("t_v5e").eval()


def _draw(box, key, row, smp, **kw):
    src, model = box
    cfg = D.DrawConfig(**{"n": 6, "batch": 4, "steps": smp.cfg.steps, "temperature": 1.0,
                          "draw_seed": 5, **kw})
    return D.draw_target(model, src, key, row, cfg, sampler=smp, tok=TV._Tok(), name_parts=SH.NAMES,
                         device="cpu")


def test_a_fixed_canvas_is_what_the_sampler_reads(box, monkeypatch):
    src, _m = box
    key, row = SH.held(src)[0]
    Spy(monkeypatch)
    recs = _draw(box, key, row, ConfidenceSampler(SamplerConfig(steps=4, temperature=1.0)),
                 canvas_ly=16, record_ids=True)
    assert Spy.calls and all(c[0] == c[1] == 16 for c in Spy.calls)
    assert all(len(r["ids"]) <= 16 for r in recs) and "canvas" not in recs[0]
    Spy.calls = []
    _draw(box, key, row, ConfidenceSampler(SamplerConfig(steps=4, temperature=1.0)))
    assert all(c[0] == int(src.cfg.ly) for c in Spy.calls)              # default: the model's Ly


def test_the_oracle_canvas_is_the_gold_s_training_bucket(box, monkeypatch):
    src, _m = box
    seen = set()
    for key, row in SH.held(src):
        a = src.asm.assemble(int(row), seed=D.LOAD_SEED, epoch=0)
        want = src._pow2(min(len(a.proof) + 1, int(src.cfg.ly)), 16, int(src.cfg.ly))
        Spy(monkeypatch)
        recs = _draw(box, key, row, ConfidenceSampler(SamplerConfig(steps=4, temperature=1.0)),
                     canvas_policy="oracle")
        assert {c[0] for c in Spy.calls} == {want} and {r["canvas"] for r in recs} == {want}
        assert {c[3] for c in Spy.calls} == {4}           # a parallel sampler keeps its budget
        seen.add(want)
    assert len(seen) >= 2, "the stand-in view should exercise two oracle buckets"


def test_the_mix_schedule_is_contiguous_blocks_and_a_batch_never_straddles_two(box, monkeypatch):
    src, _m = box
    key, row = SH.held(src)[0]
    monkeypatch.setattr(D, "CANVAS_MIX", (16, 32, 64))       # 64 clips to the tier's Ly, 32
    Spy(monkeypatch)
    recs = _draw(box, key, row, ConfidenceSampler(SamplerConfig(steps=4, temperature=1.0)),
                 n=7, batch=4, canvas_policy="mix")
    assert [r["draw"] for r in recs] == list(range(7))
    assert [r["canvas"] for r in recs] == [16, 16, 16, 32, 32, 32, 32]    # j * 3 // 7 → 16/32/32
    assert [(c[0], c[2]) for c in Spy.calls] == [(16, 3), (32, 4)]
    again = _draw(box, key, row, ConfidenceSampler(SamplerConfig(steps=4, temperature=1.0)),
                  n=7, batch=4, canvas_policy="mix")
    assert again == recs


def test_a_sequential_sampler_runs_steps_equal_to_each_batch_s_canvas(box, monkeypatch):
    src, _m = box
    key, row = next((k, r) for k, r in SH.held(src)
                    if len(src.asm.assemble(int(r), seed=D.LOAD_SEED, epoch=0).proof) + 1 <= 16)
    ly = int(src.cfg.ly)
    Spy(monkeypatch)
    smp = ConfidenceSampler(SamplerConfig(steps=ly, temperature=1.0, max_take_per_step=1,
                                          early_exit=True))
    _draw(box, key, row, smp, canvas_policy="oracle")
    assert {(c[0], c[3]) for c in Spy.calls} == {(16, 16)}


# ── the CLI ─────────────────────────────────────────────────────────────────────────────────────
SEQ = ["--syntax", "l1", "--max-take-per-step", "1", "--early-exit"]


@pytest.mark.parametrize("extra,match", [
    (SEQ + ["--steps", "32", "--canvas-ly", "16"], "--steps == --canvas-ly"),
    (SEQ + ["--steps", "16", "--canvas-policy", "oracle"], "model's Ly"),
    (["--canvas-ly", "64"], "exceeds the model's Ly"),
])
def test_the_cli_refuses_a_canvas_the_rule_does_not_allow(extra, match, tmp_path, monkeypatch):
    SH.install_seams(monkeypatch, tmp_path)
    with pytest.raises(SystemExit, match=match):
        C.cmd_v5e_draw(SH.parse(tmp_path / "job", extra))
    assert not (tmp_path / "job" / "draws.jsonl").exists()


@pytest.mark.parametrize("extra", [["--sampler", "ar"], ["--sampler", "tree", "--tree-sidecar", "x"],
                                   ["--sampler", "dv"], ["--gold"], ["--gold-corrupt", "2"]])
@pytest.mark.parametrize("canvas", [["--canvas-ly", "16"], ["--canvas-policy", "mix"]])
def test_the_canvas_is_refused_off_the_confidence_sampler(extra, canvas, tmp_path, monkeypatch):
    SH.install_seams(monkeypatch, tmp_path)
    with pytest.raises(SystemExit, match="--canvas"):
        C.cmd_v5e_draw(SH.parse(tmp_path / "job", extra + canvas))


@pytest.mark.parametrize("canvas,entry", [
    (["--steps", "16", "--canvas-ly", "16"], {"canvas_ly": 16}),
    (["--steps", "32", "--canvas-policy", "oracle"], {"canvas_policy": "oracle",
                                                      "canvas_steps": "per_canvas"}),
    (["--steps", "32", "--canvas-policy", "mix"], {"canvas_policy": "mix",
                                                   "canvas_steps": "per_canvas"}),
])
def test_a_canvas_job_draws_and_its_sampler_entry_says_which_canvas(canvas, entry, tmp_path,
                                                                    monkeypatch):
    raw, man = SH.run_job(monkeypatch, tmp_path, tmp_path / "job", SEQ + canvas + ["--record-ids"])
    for k, v in entry.items():
        assert man["sampler"][k] == v and (k == "canvas_steps" or man["draw"][k] == v)
    sig = S.sampler_signature(man["sampler"])
    assert sig.startswith("l1seq/") and "canvas" in sig
    recs = [json.loads(x) for x in raw.decode().splitlines()]
    cap = 16 if "canvas_ly" in entry else 32
    assert recs and all(len(r["ids"]) <= cap for r in recs)
