"""WP-J (X-087 (iv)): `v5e-draw --ptr-first / --ptr-temperature / --ptr-slots-min`, CPU.

* CLI: the flags default to `SamplerConfig`'s own defaults, so an unflagged job records no knob and
  its manifest's sampler block is the [S43f] shape; a set flag is recorded (and `ptr_slots_min`
  brings the `PTR_SLOTS_TOPK` constant its rule reads); the knobs are refused under `--sampler ar`
  and `--sampler tree`; an impossible combination is refused before a checkpoint is loaded.
* SCORER: every pointer knob is part of `v5e_score.sampler_signature`, so the bridge's like-for-like
  rule refuses to pair a job drawn with one against a reference drawn without.
* END TO END: `draw_target` on `test_train_v5e.py`'s hand-built view with a bidirectional tiny v5e
  model and all three knobs on, under the l1 grammar: one decoded record per draw, deterministic.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

sys.path.insert(0, str(Path(__file__).resolve().parent))

from scmd.eval import v5e_cli as C  # noqa: E402
from scmd.eval import v5e_draw as D  # noqa: E402
from scmd.eval import v5e_score as S  # noqa: E402
from scmd.model.sample import PTR_SLOTS_TOPK, SampleError, SamplerConfig  # noqa: E402

PTR_FLAGS = {"--ptr-first": ("ptr_first", True), "--ptr-temperature": ("ptr_temperature", 1.5),
             "--ptr-slots-min": ("ptr_slots_min", 2)}


def _ns(*extra):
    from scmd.eval.cli import build_parser
    return build_parser().parse_args(["v5e-draw", "--config", "c", "--release", "r", "--out", "o",
                                      *extra])


def _flag(f):
    k, v = PTR_FLAGS[f]
    return [f] if v is True else [f, str(v)]


def test_unflagged_the_knobs_are_the_sampler_defaults_and_the_entry_is_the_s43f_shape():
    ns = _ns()
    for f, (k, _) in PTR_FLAGS.items():
        assert getattr(ns, k) == getattr(SamplerConfig, k), f
    assert C.confidence_knobs(ns) == {}
    dcfg = D.DrawConfig()
    assert C.confidence_sampler_entry(dcfg, {}) == {"class": "ConfidenceSampler", "steps": 32,
                                                    "temperature": 0.7}


@pytest.mark.parametrize("flag", sorted(PTR_FLAGS))
def test_a_set_flag_is_a_recorded_knob(flag):
    k, v = PTR_FLAGS[flag]
    knobs = C.confidence_knobs(_ns(*_flag(flag)))
    assert knobs == {k: v}
    SamplerConfig(temperature=0.7, **knobs)              # constructible at the job's default T
    entry = C.confidence_sampler_entry(D.DrawConfig(), knobs)
    assert entry[k] == v
    assert ("ptr_slots_topk" in entry) is (k == "ptr_slots_min")
    if k == "ptr_slots_min":
        assert entry["ptr_slots_topk"] == PTR_SLOTS_TOPK


@pytest.mark.parametrize("flag", sorted(PTR_FLAGS))
def test_the_pointer_knobs_are_refused_under_ar_and_tree(flag):
    with pytest.raises(SystemExit, match="ConfidenceSampler knob"):
        C.check_sampler_args(_ns("--sampler", "ar", *_flag(flag)))
    with pytest.raises(SystemExit, match="flat-sampler knob"):
        C.check_sampler_args(_ns("--sampler", "tree", "--tree-sidecar", "x", *_flag(flag)))
    assert C.check_sampler_args(_ns(*_flag(flag))) is False


def test_an_impossible_combination_is_refused_before_anything_is_loaded():
    with pytest.raises(SampleError, match="temperature > 0"):
        C.cmd_v5e_draw(_ns("--temperature", "0", "--ptr-temperature", "1.0"))


# ── the scorer ──────────────────────────────────────────────────────────────────────────────────
HEADLINE = {"class": "ConfidenceSampler", "steps": 32, "temperature": 0.7}
L1SEQ = {"class": "ConfidenceSampler", "early_exit": True, "max_take_per_step": 1, "steps": 512,
         "syntax": "l1", "temperature": 0.7}


@pytest.mark.parametrize("flag", sorted(PTR_FLAGS))
def test_every_pointer_knob_is_part_of_the_sampler_signature(flag):
    knobs = C.confidence_knobs(_ns(*_flag(flag)))
    for base in (HEADLINE, L1SEQ):
        on = {**base, **knobs}
        assert S.sampler_signature(on) != S.sampler_signature(base), (flag, base)
    assert S.sampler_signature({**L1SEQ, **knobs}).startswith("l1seq/steps=512/T=0.7/ptr_")
    assert not set(knobs) & S.SAMPLER_PERF_KNOBS


def test_the_bridge_refuses_a_pointer_knob_job_against_a_reference_drawn_without():
    from test_eval_v5e_score import NAMES, _bridge

    kw = dict(tolerance=0.02, resamples=200, seed=1, ci=0.95)
    j, br = _bridge(4, 4)
    assert not S.bridge_check(j, br, NAMES, set(), **kw)["problems"]
    for flag in sorted(PTR_FLAGS):
        j, br = _bridge(4, 4)
        knobs = C.confidence_knobs(_ns(*_flag(flag)))
        j.manifest = {"sampler": C.confidence_sampler_entry(D.DrawConfig(), knobs)}
        probs = S.bridge_check(j, br, NAMES, set(), **kw)["problems"]
        assert any("sampler differs" in p for p in probs), flag
        # ... and pairs it with a reference drawn under the same knobs
        br["reference_sampler"] = S.sampler_signature(j.manifest["sampler"])
        assert not S.bridge_check(j, br, NAMES, set(), **kw)["problems"], flag


# ── end to end on the hand-built view ───────────────────────────────────────────────────────────
@pytest.fixture
def box(tmp_path, monkeypatch):
    import test_train_v5e as TV
    from scmd.model.scmd import TIERS, build
    from scmd.train import v5e as V

    monkeypatch.setitem(TIERS, "t_v5e", TV.T_NONE)
    monkeypatch.setitem(V.ARM_OF_TIER, "t_v5e", "none")
    torch.set_num_threads(1)
    TV.build_view(tmp_path / "v")
    TV.write_cores(tmp_path / "cores")
    src = V.V5eSource.from_host(TV._Host(tmp_path), TV._Spec(), cores_root=tmp_path / "cores")
    torch.manual_seed(0)
    return src, build("t_v5e").eval(), TV._Tok()


@pytest.mark.parametrize("syntax", ["off", "l1"])
def test_a_draw_with_all_three_knobs_decodes_one_record_per_draw_and_is_deterministic(box, syntax):
    from scmd.model.sample import ConfidenceSampler

    src, model, tok = box
    side = src.splits_doc["assignment_by_id"]
    held = [(src.shard.consts[int(c)]["name"], i) for i, c in enumerate(src.shard.const.tolist())
            if any(v == "test" for v in side[str(int(c))].values())]
    key, row = held[0]
    cfg = D.DrawConfig(n=5, batch=2, steps=8, temperature=1.0, draw_seed=5, syntax=syntax)

    def draw(**kw):
        smp = ConfidenceSampler(SamplerConfig(steps=8, temperature=1.0, **kw))
        return D.draw_target(model, src, key, row, cfg, sampler=smp, tok=tok,
                             name_parts=lambda c: (("s", f"C{c}"),), device="cpu")

    on = dict(ptr_first=True, ptr_temperature=2.0, ptr_slots_min=1)
    a, b = draw(**on), draw(**on)
    assert [r["draw"] for r in a] == list(range(5))
    assert a == b, "a target's draws depend on (draw_seed, key) alone, knobs or not"
    assert all(r["text"] is not None or r["decode_error"] is not None for r in a)
    if syntax == "l1":
        assert all(r["decode_error"] is None for r in a), "a knob committed an id l1 forbids"
