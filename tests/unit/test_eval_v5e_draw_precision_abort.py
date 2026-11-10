"""perf/draw-speed: `v5e-draw --precision bf16` and `--abort-after-step P` through the CLI, the
records, the scorer, the contract and the queue emitter, CPU.

* UNFLAGGED, NOTHING MOVES: no knob, no `precision` in the `draw` or `sampler` block; and the
  signatures every [S50] job carries are the strings `ab54e6e`'s scorer computed —
  `l1seq/steps=512/T=0.7` (the headline) and `confidence/steps=32/T=0.7` (the parallel companion)
  — and [S50]'s stanza (which declares neither new pin) reads such a job as matching.
* FLAGGED, THE SAMPLE IS ANOTHER ONE: both knobs are in `sampler_signature` (neither is a perf
  knob); [S50b]'s pins accept a bf16 + capped job and refuse an fp32 or uncapped one.
* REFUSED where they cannot mean what they say: other samplers, the text controls, a cap without
  early exit, bf16 off CUDA, an A6 draw.
* AN ABORTED DRAW is a counted failure: never decoded (`text` None, `decode_error`
  `aborted_at_step_P`, `aborted`), scored as a failure by `join`, counted as `n_aborted` (not as a
  decode error) in the manifest, and read by the contract's M4 as its own category.
* THE EMITTER: [S50]'s l1seq argv is unchanged; [S50b]'s carries both flags.
"""
from __future__ import annotations

import json
import sys
import tomllib
from pathlib import Path
from types import SimpleNamespace

import pytest

torch = pytest.importorskip("torch")

sys.path.insert(0, str(Path(__file__).resolve().parent))

from scmd.eval import contract as K  # noqa: E402
from scmd.eval import v5e_cli as C  # noqa: E402
from scmd.eval import v5e_draw as D  # noqa: E402
from scmd.eval import v5e_score as S  # noqa: E402
from scmd.model.sample import SamplerConfig  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
DRAFT = REPO / "doc" / "v6-gates-draft-2026-10-19.toml"
L1SEQ = ["--sampler", "confidence", "--syntax", "l1", "--max-take-per-step", "1", "--steps", "512",
         "--temperature", "0.7", "--early-exit", "--compact", "--shared-memory", "--oom-halve",
         "--record-ids"]
PARALLEL = ["--sampler", "confidence", "--steps", "32", "--temperature", "0.7"]
FAST = ["--precision", "bf16", "--abort-after-step", "256"]


def _ns(*extra):
    from scmd.eval.cli import build_parser
    return build_parser().parse_args(["v5e-draw", "--config", "c", "--release", "r", "--out", "o",
                                      *extra])


def _entry(*flags):
    ns = _ns(*flags)
    dcfg = D.DrawConfig(n=160, steps=int(ns.steps), temperature=float(ns.temperature), batch=32,
                        syntax=str(ns.syntax), oom_halve=bool(ns.oom_halve),
                        record_ids=bool(ns.record_ids), precision=str(ns.precision))
    return C.confidence_sampler_entry(dcfg, C.confidence_knobs(ns)), dcfg


def _gate(stage):
    return tomllib.loads(DRAFT.read_text("utf-8"))[stage]["thresholds"]


def _job(entry, arm="none"):
    return S.Job(arm=arm, seed=1, epochs_completed=30, run_epochs=30, identity="node1|cuda|x",
                 population_sha="p", manifest={"sampler": entry})


# ══ unflagged: nothing moves, and [S50]'s signatures are the strings they were ═══════════════════
def test_unflagged_nothing_new_is_recorded():
    ns = _ns()
    assert C.confidence_knobs(ns) == {}
    assert C.confidence_sampler_entry(D.DrawConfig(), {}) == {"class": "ConfidenceSampler",
                                                              "steps": 32, "temperature": 0.7}
    assert "precision" not in D.DrawConfig().as_dict()
    assert D.DrawConfig(precision="bf16").as_dict()["precision"] == "bf16"


def test_s50_jobs_keep_ab54e6e_s_signatures_and_match_s50_s_pins():
    head, _ = _entry(*L1SEQ)
    par, _ = _entry(*PARALLEL)
    assert S.sampler_signature(head) == "l1seq/steps=512/T=0.7"
    assert S.sampler_signature(par) == "confidence/steps=32/T=0.7"
    gate = _gate("S50")
    assert "draw_precision" not in gate and "sampler_abort_after_step" not in gate
    assert not S.sampler_protocol([_job(head)], gate)["problems"]


# ══ flagged: another sample, in the signature, held to [S50b]'s pins ═════════════════════════════
def test_both_knobs_are_in_the_signature_and_neither_is_a_perf_knob():
    fast, dcfg = _entry(*L1SEQ, *FAST)
    assert fast["precision"] == "bf16" and fast["abort_after_step"] == 256
    assert dcfg.as_dict()["precision"] == "bf16"
    assert S.sampler_signature(fast) == "l1seq/steps=512/T=0.7/abort_after_step=256/precision=bf16"
    assert not {"precision", "abort_after_step"} & S.SAMPLER_PERF_KNOBS
    head, _ = _entry(*L1SEQ)
    sp = S.sampler_protocol([_job(head, "a0"), _job(fast, "a1")], _gate("S50"))
    assert any("samplers" in p for p in sp["problems"]), "an fp32 and a bf16 job were paired"


def test_s50b_accepts_a_bf16_capped_job_and_refuses_an_fp32_or_uncapped_one():
    gate = _gate("S50b")
    assert gate["draw_precision"] == "bf16" and gate["sampler_abort_after_step"] == 256
    fast, _ = _entry(*L1SEQ, *FAST)
    assert not S.sampler_protocol([_job(fast)], gate)["problems"]
    for flags, needle in ((L1SEQ, "precision"), ([*L1SEQ, "--precision", "bf16"], "abort_after_step"),
                          ([*L1SEQ, "--abort-after-step", "256"], "precision")):
        e, _ = _entry(*flags)
        assert any(needle in p for p in S.sampler_protocol([_job(e)], gate)["problems"]), flags


# ══ refusals ═════════════════════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("flags", [["--precision", "bf16"], ["--abort-after-step", "256", "--early-exit"]])
@pytest.mark.parametrize("sampler", ["ar", "dv"])
def test_the_knobs_are_refused_by_the_other_samplers(flags, sampler):
    with pytest.raises(SystemExit):
        C.check_sampler_args(_ns("--sampler", sampler, *flags))


@pytest.mark.parametrize("extra", [["--gold"], ["--gold-corrupt", "4"]])
def test_the_knobs_are_refused_on_the_text_controls(extra):
    for flags in (["--precision", "bf16"], ["--abort-after-step", "256", "--early-exit"]):
        with pytest.raises(SystemExit, match="controls"):
            C.check_speed_args(_ns(*flags, *extra))


def test_a_cap_without_early_exit_and_bf16_off_cuda_are_refused():
    with pytest.raises(SystemExit, match="early-exit"):
        C.check_speed_args(_ns("--abort-after-step", "256"))
    with pytest.raises(D.DrawError, match="CUDA"):
        D.precision_context("bf16", "cpu")
    with pytest.raises(D.DrawError, match="precision"):
        D.DrawConfig(precision="fp16")
    with pytest.raises(D.DrawError, match="A6"):
        D.draw_target_dv(None, None, "k", 0, D.DrawConfig(precision="bf16"), sampler=None, tok=None,
                         name_parts=lambda c: (), device="cuda")


# ══ an aborted draw: a counted failure, through records, scorer, manifest and contract ═══════════
class Capped:
    """A sampler returning fixed canvases with a cap's `aborted` / `done_step` (row 1 aborted)."""

    def __init__(self, rows, cap):
        self.rows, self.cfg = rows, SimpleNamespace(abort_after_step=cap)

    def sample(self, model, batch, *, generator=None, **kw):
        b = int(batch["target"].shape[0])
        y = torch.tensor(self.rows[:b])
        return SimpleNamespace(y=y, resolved_at=torch.ones_like(y), steps_taken=self.cfg.abort_after_step,
                               trees=None, aborted=torch.tensor([False, True][:b]),
                               done_step=torch.tensor([3, -1][:b]))


@pytest.mark.cpu_int
def test_an_aborted_draw_is_a_counted_failure_end_to_end(tmp_path):
    import test_stageb_inert as SH
    import test_train_v5e as TV
    from scmd.common.schemas import EOS_ID, PAD_ID
    from scmd.model.scmd import build
    from scmd.train.ema import Ema

    SH_tiers = pytest.MonkeyPatch()
    SH.install_tiers(SH_tiers)
    try:
        src = SH.make_source(tmp_path)
        torch.manual_seed(0)
        model = build("t_v5e").eval()
        key, row = SH.held(src)[0]
        ly = int(src.cfg.ly)
        done = [20, 21, EOS_ID] + [PAD_ID] * (ly - 3)
        runaway = [20] * ly
        cfg = D.DrawConfig(n=2, batch=2, steps=4, temperature=1.0, record_ids=True)
        man = D.run_draws(model, Ema(model, decay=0.9), src, [(key, row)], cfg,
                          sampler=Capped([done, runaway], 4), tok=TV._Tok(), name_parts=SH.NAMES,
                          device="cpu", out=tmp_path / "job", manifest={})
        recs = [json.loads(x) for x in (tmp_path / "job" / "draws.jsonl").read_text().splitlines()]
    finally:
        SH_tiers.undo()
    kept, ab = recs
    assert "aborted" not in kept and kept["done_step"] == 3
    assert ab["aborted"] is True and ab["text"] is None and ab["proof_sha"] is None
    assert ab["decode_error"] == "aborted_at_step_4" and ab["done_step"] is None
    assert man["n_aborted"] == 1
    assert man["decode_errors"] == int(kept["decode_error"] is not None)
    per, cnt = S.join(recs, {})
    assert per[key][1] == S.DECODE_ERROR and S.ACCEPTED not in per[key]


def test_the_contract_reads_an_aborted_draw_as_its_own_category():
    import test_eval_contract as T
    w = [10, 11, 12, 13]                       # content ids (6 is <eos>, 0 <pad>)
    recs = [T.rec("a", 0, ids=[w[0], T.EOS], acc=True),
            {**T.rec("a", 1, ids=[*w[:3], T.EOS], text=None), "aborted": True,
             "decode_error": "aborted_at_step_4"},
            T.rec("a", 2, ids=w, text=None, decode_error="ValueError: x")]
    js = T.stats(recs, canvas=8, capped=True)
    st = js.per_target["a"]
    assert (st.aborted, st.dec_err, st.eos, st.nonterm, st.canvas_fill) == (1, 1, 1, 2, 1)
    cell = K.m4_rows({"x": js}, T._strata(T.SPEC), ["a"])["x"]["by_length"]["all"]
    assert cell["aborted"] == round(1 / 3, 6) and cell["decode_error"] == round(1 / 3, 6)
    uncapped = K.m4_rows({"x": T.stats(recs[:1], canvas=8)}, T._strata(T.SPEC), ["a"])
    assert "aborted" not in uncapped["x"]["by_length"]["all"]


# ══ the emitter: [S50]'s argv unchanged, [S50b]'s carries both flags ══════════════════════════════
def test_the_emitter_reads_the_speed_pins_from_the_stanza():
    sys.path.insert(0, str(REPO / "tools"))
    import v6_draw_queue as Q

    assert Q._speed_flags(_gate("S50")) == []
    assert Q._speed_flags(_gate("S50b")) == ["--abort-after-step", "256", "--precision", "bf16"]
    with pytest.raises(SystemExit, match="early_exit"):
        Q._speed_flags({"sampler_abort_after_step": 256})
    # Leo's 2026-11-04 ruling: [S50b]'s bridge reads the reference re-drawn under its own pins
    assert Q._bridge_default(_gate("S50")) == Q.BRIDGE_REFERENCE
    assert Q._bridge_default(_gate("S50b")) == Q.BRIDGE_REFERENCE_FAST != Q.BRIDGE_REFERENCE
    # X-043: each pin combination draws its durations from its own MEASURED node1 rate
    assert Q._l1seq_rate(_gate("S50")) == "l1seq"
    assert Q._l1seq_rate(_gate("S50b")) == "l1seq_bf16_abort"
    assert Q._l1seq_rate({"draw_precision": "bf16"}) == "l1seq_bf16"
    assert Q._l1seq_rate({"sampler_abort_after_step": 256}) == "l1seq_abort"
    for k in ("l1seq_bf16", "l1seq_abort", "l1seq_bf16_abort"):
        assert k in Q.GPU_RATES and "node1" in Q.RATES[k].source
        assert Q.RATES[k].seconds < Q.RATES["l1seq"].seconds
    assert SamplerConfig(steps=512, temperature=0.7, max_take_per_step=1, early_exit=True,
                         abort_after_step=256).abort_after_step == 256


# ══ tools/measure/draw_speed_check.py: the checks the node1 slot runs on real draws ═════════════════
def test_the_real_draw_checker_reads_identity_and_censoring(tmp_path):
    sys.path.insert(0, str(REPO / "tools" / "measure"))
    import draw_speed_check as X

    def job(name, recs):
        d = tmp_path / name
        d.mkdir()
        (d / "draws.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
        return str(d)

    base = {"target": "t", "steps_taken": 300, "n_eos": 1, "content_after_eos": 0}
    u = [{**base, "draw": 0, "text": "a", "done_step": 12},
         {**base, "draw": 1, "text": "b", "done_step": None},
         {**base, "draw": 2, "text": "c", "done_step": 280}]
    a, b = job("a", u), job("b", u)
    assert X.identity(a, b)["ok"]
    assert not X.identity(a, job("c", [u[0], {**u[1], "text": "x"}, u[2]]))["ok"]
    ab = {"aborted": True, "text": None, "decode_error": "aborted_at_step_256"}
    good = [{**u[0], "steps_taken": 256, "n_eos": 2}, {**u[1], **ab}, {**u[2], **ab}]
    assert X.censor(a, job("d", good), 256) == {**X.censor(a, job("e", good), 256)}
    r = X.censor(a, job("f", good), 256)
    assert r["ok"] and (r["kept"], r["aborted"]) == (1, 2)
    wrong = [{**u[0], "text": "z"}, {**u[1], **ab}, u[2]]
    assert X.censor(a, job("g", wrong), 256)["n_bad"] == 2


def test_the_verdict_drift_check_counts_accepted_flips(tmp_path):
    sys.path.insert(0, str(REPO / "tools" / "measure"))
    import draw_speed_check as X

    def vf(name, rows):
        f = tmp_path / name
        f.write_text("".join(json.dumps({"target": t, "proof_sha": s, "verdict": v}) + "\n" for t, s, v in rows))
        return str(f)

    a = vf("a.jsonl", [("t", "1", "accepted"), ("t", "2", "rejected"), ("u", "3", "rejected"), ("u", "9", "accepted")])
    b = vf("b.jsonl", [("t", "1", "accepted"), ("t", "2", "unverified"), ("u", "3", "rejected")])
    r = X.verdicts(a, b)
    assert (r["shared"], r["agree"], r["accepted_flips"], r["ok"]) == (3, 2, 0, True)
    assert r["disagreements"] == {"rejected -> unverified": 1}
    c = vf("c.jsonl", [("t", "1", "rejected")])
    assert X.verdicts(a, c)["accepted_flips"] == 1 and not X.verdicts(a, c)["ok"]
