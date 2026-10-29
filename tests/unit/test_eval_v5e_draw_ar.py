"""`v5e-draw --sampler ar` — X-074's draw path, on the CPU, no GPU and no checkpoint.

* CLI: `--sampler ar` is a flat job; every `ConfidenceSampler` knob, a changed `--steps` and every
  tree flag are refused under it; the text controls stay legal (they decode the gold, not a model);
* ARM: the sampler must match the arm — `ar` on a bidirectional or a tree model, `confidence` on a
  causal flat model and `tree` on a causal FLAT model are refused, while `tree` on a causal tree
  model (TreeAr, X-068) is left to `TreeSampler`;
* SAMPLER: `ar_sampler` builds `ArSampler(eos_id=EOS_ID, early_exit=True, compact=False)` at the
  job's temperature and records every termination knob in the manifest entry;
* END TO END: `draw_target` with that sampler on `test_train_v5e.py`'s hand-built view and a causal
  tiny v5e model produces one decoded record per draw, deterministic in the draw seed.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

torch = pytest.importorskip("torch")

sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_train_v5e as TV  # noqa: E402
from scmd.common.schemas import EOS_ID  # noqa: E402
from scmd.eval import v5e_cli as C  # noqa: E402
from scmd.eval import v5e_draw as D  # noqa: E402
from scmd.model.sample import ArSampler  # noqa: E402
from scmd.model.scmd import TIERS  # noqa: E402
from scmd.train import v5e as V  # noqa: E402


def _ns(*extra):
    from scmd.eval.cli import build_parser
    return build_parser().parse_args(["v5e-draw", "--config", "c", "--release", "r", "--out", "o",
                                      *extra])


# ── the CLI ─────────────────────────────────────────────────────────────────────────────────────
def test_ar_is_a_flat_job_and_the_parser_admits_it():
    ns = _ns("--sampler", "ar")
    assert "ar" in C.SAMPLERS and ns.sampler == "ar" and ns.steps == C.DRAW_STEPS_DEFAULT
    assert C.check_sampler_args(ns) is False
    assert C.check_sampler_args(_ns("--sampler", "ar", "--temperature", "1.0", "--n", "8")) is False


@pytest.mark.parametrize("extra", [["--syntax", "l1"], ["--compact"], ["--early-exit"],
                                   ["--max-take-per-step", "1"], ["--seq-prefix-frac", "0.5"],
                                   ["--seq-prefix-order", "position"],
                                   ["--schedule-domain", "eligible"], ["--shared-memory"]])
def test_every_confidence_sampler_knob_is_refused_under_ar(extra):
    with pytest.raises(SystemExit, match="ConfidenceSampler knob"):
        C.check_sampler_args(_ns("--sampler", "ar", *extra))


def test_a_changed_step_budget_and_tree_flags_are_refused_under_ar():
    with pytest.raises(SystemExit, match="--steps"):
        C.check_sampler_args(_ns("--sampler", "ar", "--steps", "64"))
    for extra in (["--tree-sidecar", "x"], ["--tree-max-steps", "9"], ["--tree-ln", "64"]):
        with pytest.raises(SystemExit, match="without --sampler tree"):
            C.check_sampler_args(_ns("--sampler", "ar", *extra))


def test_the_text_controls_stay_legal_under_ar():
    assert C.check_sampler_args(_ns("--sampler", "ar", "--gold")) is False
    assert C.check_sampler_args(_ns("--sampler", "ar", "--gold-corrupt", "2")) is False


def test_the_confidence_job_did_not_move():
    assert C.check_sampler_args(_ns()) is False
    assert C.check_sampler_args(_ns("--steps", "64", "--early-exit", "--compact")) is False


# ── the arm ─────────────────────────────────────────────────────────────────────────────────────
def test_the_sampler_must_match_the_arm():
    C.check_sampler_arm("ar", causal=True, tree=False, where="x")
    C.check_sampler_arm("confidence", causal=False, tree=False, where="x")
    C.check_sampler_arm("tree", causal=False, tree=True, where="x")
    C.check_sampler_arm("tree", causal=True, tree=True, where="x")          # TreeAr, X-068
    with pytest.raises(SystemExit, match="non-causal"):
        C.check_sampler_arm("ar", causal=False, tree=False, where="x")
    with pytest.raises(SystemExit, match="tree"):
        C.check_sampler_arm("ar", causal=True, tree=True, where="x")
    for s in ("confidence", "tree"):
        with pytest.raises(SystemExit, match="--sampler ar"):
            C.check_sampler_arm(s, causal=True, tree=False, where="x")


def test_ar_sampler_is_the_exact_early_exit_at_the_jobs_temperature():
    smp, entry = C.ar_sampler(D.DrawConfig(temperature=0.7))
    assert isinstance(smp, ArSampler)
    assert (smp.eos_id, smp.early_exit, smp.compact, smp.temperature) == (EOS_ID, True, False, 0.7)
    assert entry == {"class": "ArSampler", "temperature": 0.7, "eos_id": EOS_ID,
                     "early_exit": True, "compact": False, "bos_id": smp.bos_id,
                     "honour_pad_argmax": True, "pad_draw_policy": "commit", "top_p": None,
                     "top_k": 0, "pad_logit_bias": 0.0}
    json.dumps(entry)                                     # the manifest is JSON


# ── end to end on the hand-built view ───────────────────────────────────────────────────────────
@pytest.fixture
def box(tmp_path, monkeypatch):
    from scmd.model.scmd import build

    monkeypatch.setitem(TIERS, "t_v5e", TV.T_NONE)
    monkeypatch.setitem(V.ARM_OF_TIER, "t_v5e", "none")
    torch.set_num_threads(1)
    TV.build_view(tmp_path / "v")
    TV.write_cores(tmp_path / "cores")
    src = V.V5eSource.from_host(TV._Host(tmp_path), TV._Spec(), cores_root=tmp_path / "cores")
    torch.manual_seed(0)
    return src, build("t_v5e", causal=True).eval()


def test_an_ar_draw_decodes_one_record_per_draw_and_is_deterministic(box):
    src, model = box
    side = src.splits_doc["assignment_by_id"]
    held = [(src.shard.consts[int(c)]["name"], i) for i, c in enumerate(src.shard.const.tolist())
            if any(v == "test" for v in side[str(int(c))].values())]
    key, row = held[0]
    cfg = D.DrawConfig(n=5, batch=2, steps=0, temperature=1.0, draw_seed=5)

    def draw():
        smp, _ = C.ar_sampler(cfg)
        return D.draw_target(model, src, key, row, cfg, sampler=smp, tok=TV._Tok(),
                             name_parts=lambda c: (("s", f"C{c}"),), device="cpu")

    a, b = draw(), draw()
    assert [r["draw"] for r in a] == list(range(5))
    assert a == b, "a target's AR draws depend on (draw_seed, key) alone"
    assert all(r["text"] is not None or r["decode_error"] is not None for r in a)


# ── X-074 fix (ii): `v5e-ptr` on a causal checkpoint is teacher-forced, never `score_positions` ──
def test_pointer_emission_on_a_causal_checkpoint_is_teacher_forced_and_deterministic(box):
    from scmd.train.ema import Ema

    src, model = box
    side = src.splits_doc["assignment_by_id"]
    rows = [i for i, c in enumerate(src.shard.const.tolist())
            if any(v == "test" for v in side[str(int(c))].values())]
    ema = Ema(model, decay=0.9)
    rec = D.pointer_emission(model, ema, src, rows, seed=1, micro=4)
    assert rec["arm_path"] == "ar_teacher_forced" and rec["ar_scoring"] == "all"
    assert "ArObjective" in rec["rule"] and "teacher-forced" in rec["rule"]
    assert rec["n_real_masked"] > 0 and rec["n_gold_pointer"] > 0
    assert rec["ratio"] == pytest.approx(rec["n_pred_pointer"] / rec["n_gold_pointer"])
    assert rec["n_real_masked"] == sum(len(src.asm.assemble(r).proof) for r in rows), \
        "under `all` every real position is scored exactly once; the tail is never counted"
    assert rec == D.pointer_emission(model, ema, src, rows, seed=1, micro=4)
    nat = D.pointer_emission(model, ema, src, rows, seed=1, micro=4, ar_scoring="natural")
    assert nat["arm_path"] == "ar_teacher_forced" and nat["ar_scoring"] == "natural"
    assert nat["n_real_masked"] == rec["n_real_masked"] and nat["n_gold_pointer"] == rec["n_gold_pointer"]
    # the bidirectional path is what it was, and says so
    from scmd.model.scmd import build
    torch.manual_seed(0)
    bi = build("t_v5e").eval()
    rec_bi = D.pointer_emission(bi, Ema(bi, decay=0.9), src, rows, seed=1, micro=4)
    assert rec_bi["arm_path"] == "mdlm_corruption" and "ar_scoring" not in rec_bi
    assert "MdlmObjective" in rec_bi["rule"]


def test_v5e_ptr_admits_a_tree_sidecar_and_a_population_key():
    from scmd.eval.cli import build_parser

    ns = build_parser().parse_args(["v5e-ptr", "--config", "c", "--run", "r", "--out", "o",
                                    "--tree-sidecar", "sc", "--population-key", "init"])
    assert ns.tree_sidecar == "sc" and ns.population_key == "init"
    ns = build_parser().parse_args(["v5e-ptr", "--config", "c", "--run", "r", "--out", "o"])
    assert ns.tree_sidecar == "" and ns.population_key == ""
