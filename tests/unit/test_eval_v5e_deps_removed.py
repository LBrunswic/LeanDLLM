"""X-087 (i), RV-04 (WP-H): the `deps_removed` ablation SOURCE on a v5e/v6-style view, for the draw
path only. `V5eSource.from_host(ablation=DepsRemoved(acknowledged=True))` builds the assembler's
evaluation control (`assemble2.ABLATIONS`: every gold slot replaced by a matched distractor, the
slot count kept); the source collates it (the gold proof withheld) and REFUSES to serve a training
batch; every other §9 ablation stays refused on a v5e view; `v5e-draw --ablation` records it and
refuses it beside the gold controls."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")
sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_train_v5e as TV  # noqa: E402
from scmd.data.ablate import AblationError, BaseShuffled, DepsRemoved  # noqa: E402
from scmd.model.scmd import TIERS  # noqa: E402
from scmd.train import v5e as V  # noqa: E402

pytestmark = pytest.mark.cpu_int


@pytest.fixture(autouse=True)
def _tiers(monkeypatch):
    monkeypatch.setitem(TIERS, "t_v5e", TV.T_NONE)
    monkeypatch.setitem(V.ARM_OF_TIER, "t_v5e", "none")
    torch.set_num_threads(1)


@pytest.fixture
def view(tmp_path):
    TV.build_view(tmp_path / "v", v6_slices=True)
    TV.write_cores(tmp_path / "cores")
    return tmp_path


def _src(view, **kw):
    return V.V5eSource.from_host(TV._Host(view), TV._Spec(split="mathlib,p2m,ns_euler,init,std"),
                                 cores_root=view / "cores", **kw)


def test_the_deps_removed_source_deletes_the_gold_slots_and_keeps_the_rest(view):
    head = _src(view)
    abl = _src(view, ablation=DepsRemoved(acknowledged=True))
    assert head.ablation is None and abl.ablation == "deps_removed"
    assert abl.info["ablation"] == "deps_removed" and "ablation" not in head.info
    assert abl.layout == head.layout                       # the model's id contract is unchanged
    side = head.splits_doc["assignment_by_id"]
    held = [i for i, c in enumerate(head.shard.const.tolist())
            if any(v == "test" for v in side[str(int(c))].values())]
    assert held
    for i in held:
        a = head.asm.assemble(i, seed=20261004, epoch=0)
        b = abl.asm.assemble(i, seed=20261004, epoch=0)
        gold = {int(x) for x in head.shard.ex("w", i)}
        assert gold <= set(a.slot_consts) and not gold & set(b.slot_consts)
        assert b.ablation == "deps_removed" and a.ablation is None
    # the draw path's collate takes it, the gold proof withheld; the training entry point refuses it
    out = abl.collate([abl.asm.assemble(held[0], seed=20261004, epoch=0)] * 2, sampling=True)
    assert not out["proof_mask"].any()
    with pytest.raises(V.V5eError, match="EVALUATION control"):
        abl([held[0]])
    head([held[0]])                                        # the headline source is unchanged


def test_every_other_ablation_is_still_refused_and_the_acknowledgement_is_required(view):
    with pytest.raises(V.V5eError, match="only deps_removed"):
        _src(view, ablation=BaseShuffled(seed=1))
    with pytest.raises(AblationError, match="acknowledged=True"):
        DepsRemoved()


def test_v5e_draw_refuses_the_ablation_beside_the_gold_controls_and_on_a_tree_job():
    from scmd.eval.v5e_cli import cmd_v5e_draw
    base = dict(sampler="confidence", tree_sidecar="", tree_policy=None, tree_max_steps=0, tree_ln=0,
                ablation="deps_removed", gold=False, gold_corrupt=0)
    from scmd.model.tree_sample import DEFAULT_POLICY
    base["tree_policy"] = DEFAULT_POLICY
    for extra in ({"gold": True}, {"gold_corrupt": 3}):
        with pytest.raises(SystemExit, match="--ablation deps_removed"):
            cmd_v5e_draw(argparse.Namespace(**{**base, **extra}, threads=0))


def test_the_parser_admits_only_deps_removed():
    from scmd.eval.cli import build_parser
    p = build_parser()
    ns = p.parse_args(["v5e-draw", "--config", "c.toml", "--release", "r", "--out", "o",
                       "--ablation", "deps_removed"])
    assert ns.ablation == "deps_removed"
    with pytest.raises(SystemExit):
        p.parse_args(["v5e-draw", "--config", "c.toml", "--release", "r", "--out", "o",
                      "--ablation", "base_shuffled"])


def test_a_draw_on_the_ablated_source_runs_end_to_end_and_records_its_candidates(view):
    """The draw path (`v5e_draw.draw_target`) needs nothing but the source: the canvas is the
    model's, the gold proof is withheld at collate, and every candidate decodes against the
    ABLATED slot list (so a pointer names the distractor that replaced a gold slot)."""
    from scmd.eval import v5e_draw as D
    from scmd.model.sample import ConfidenceSampler, SamplerConfig
    from scmd.model.scmd import build

    abl = _src(view, ablation=DepsRemoved(acknowledged=True))
    side = abl.splits_doc["assignment_by_id"]
    i = next(i for i, c in enumerate(abl.shard.const.tolist())
             if any(v == "test" for v in side[str(int(c))].values()))
    torch.manual_seed(0)
    model = build("t_v5e").eval()
    cfg = D.DrawConfig(n=4, batch=2, steps=4, temperature=1.0, draw_seed=5)
    recs = D.draw_target(model, abl, "k", i, cfg, sampler=ConfidenceSampler(SamplerConfig(steps=4, temperature=1.0)),
                         tok=TV._Tok(), name_parts=lambda c: (("s", f"C{c}"),), device="cpu")
    assert len(recs) == 4 and [r["draw"] for r in recs] == [0, 1, 2, 3]
    assert all((r["text"] is None) == (r["decode_error"] is not None) for r in recs)
