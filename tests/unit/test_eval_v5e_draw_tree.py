"""The tree branch of `[S43f]`'s draw path (`scmd.eval.v5e_draw.tree_record`, `v5e-draw --sampler tree`)
and the proof that the FLAT path did not move.

* FLAT, BITWISE: 12 draw records on `test_train_v5e.py`'s hand-built view are pinned by sha256 to the
  value `draw_target` produced at `01d3d35`, before the tree branch existed — a flat sampler's
  records are byte-identical with the branch in place;
* TREE: a sampler that says `is_tree` receives each row's draw index (`j + i`, so a target's draw j
  is the same at any batch size, D19) and its `.trees` become records with the tree, its sha and
  status, `text`/`proof_sha` null and an unfinished draw a failure;
* CLI: tree flags on a flat job, flat knobs on a tree job, and a tree job without a sidecar are
  refused; the parser's defaults are the flat job's;
* D25: `smoke.tree_shapes` reads `n_cons` / `n_slots` off a checkpoint's own tables, `{}` for a flat one.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

torch = pytest.importorskip("torch")

sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_train_v5e as TV  # noqa: E402
from scmd.eval import v5e_draw as D  # noqa: E402
from scmd.model.sample import ConfidenceSampler, SamplerConfig  # noqa: E402
from scmd.model.scmd import TIERS  # noqa: E402
from scmd.model.tree_sample import TreeSampled, tree_sha  # noqa: E402
from scmd.train import v5e as V  # noqa: E402

pytestmark = pytest.mark.cpu_int

#: `draw_target` at 01d3d35 (before the tree branch): the first two held-out targets of the box view,
#: n=6, batch=4, steps=4, temperature 1.0, draw_seed 5, a `build("t_v5e")` model after
#: `torch.manual_seed(0)`; the records joined by "\n", each `json.dumps(sort_keys=True,
#: ensure_ascii=False)`. 12 records.
FLAT_SHA_01D3D35 = "c38a5d3b7cb52005d20330c311ee8d6203429b458cda760d38e5fb69b00f67f3"


@pytest.fixture(autouse=True)
def _tiers(monkeypatch):
    monkeypatch.setitem(TIERS, "t_v5e", TV.T_NONE)
    monkeypatch.setitem(V.ARM_OF_TIER, "t_v5e", "none")
    torch.set_num_threads(1)


@pytest.fixture
def box(tmp_path):
    from scmd.model.scmd import build

    TV.build_view(tmp_path / "v")
    TV.write_cores(tmp_path / "cores")
    src = V.V5eSource.from_host(TV._Host(tmp_path), TV._Spec(), cores_root=tmp_path / "cores")
    torch.manual_seed(0)
    return src, build("t_v5e").eval()


def _held(src):
    side = src.splits_doc["assignment_by_id"]
    return [(src.shard.consts[int(c)]["name"], i) for i, c in enumerate(src.shard.const.tolist())
            if any(v == "test" for v in side[str(int(c))].values())]


NAMES = lambda c: (("s", f"C{c}"),)  # noqa: E731


def test_flat_draw_records_are_bitwise_the_pre_tree_records(box):
    src, model = box
    recs = []
    for key, row in _held(src)[:2]:
        cfg = D.DrawConfig(n=6, batch=4, steps=4, temperature=1.0, draw_seed=5)
        recs += D.draw_target(model, src, key, row, cfg,
                              sampler=ConfidenceSampler(SamplerConfig(steps=4, temperature=1.0)),
                              tok=TV._Tok(), name_parts=NAMES, device="cpu")
    # S50 #20 ADDS the record's BASE (`D.BASE_FIELDS`); with those keys removed the records are
    # byte for byte what 01d3d35 drew, so nothing else about a flat draw moved.
    assert all(set(D.BASE_FIELDS) <= set(r) for r in recs)
    old = [{k: v for k, v in r.items() if k not in D.BASE_FIELDS} for r in recs]
    s = "\n".join(json.dumps(r, sort_keys=True, ensure_ascii=False) for r in old)
    assert len(recs) == 12
    assert hashlib.sha256(s.encode("utf-8")).hexdigest() == FLAT_SHA_01D3D35
    assert all("tree" not in r and "tree_status" not in r for r in recs)


class StubTreeSampler:
    """Returns a one-leaf tree per row whose leaf is a function of the row's DRAW INDEX, and a
    `step_cap` for draw index 3 — so the records show which index each row was drawn under."""

    is_tree = True

    def __init__(self, lay):
        self.lay = lay
        self.calls = []

    def sample(self, model, batch, generator=None, *, draw_index, **extra):
        assert not extra
        self.calls.append((list(draw_index), generator.initial_seed()))
        b = int(batch["target"].shape[0])
        assert len(draw_index) == b
        trees = []
        for d in draw_index:
            leaf = self.lay.v_out + d % 2 if d % 3 else 20 + d
            tree = {"cons": [5, -1], "leaf_kind": [0, 2 if d % 3 else 1], "leaf_val": [0, leaf],
                    "parent": [-1, 0], "child": [0, 0], "slot": [1, 2], "after": [-1, -1],
                    "auto": [False, False]}
            trees.append({"tree": tree, "status": "step_cap" if d == 3 else "ok", "n_nodes": 2,
                          "n_steps": 1 + d})
        return TreeSampled(y=torch.zeros((b, 4), dtype=torch.long), trees=trees, steps_taken=1)


@pytest.mark.parametrize("batch", [1, 4, 6])
def test_tree_records_carry_the_tree_and_the_draw_index_whatever_the_batch(box, batch):
    src, model = box
    key, row = _held(src)[0]
    smp = StubTreeSampler(src.layout)
    cfg = D.DrawConfig(n=6, batch=batch, steps=4, temperature=0.7, draw_seed=5)
    recs = D.draw_target(model, src, key, row, cfg, sampler=smp, tok=TV._Tok(), name_parts=NAMES,
                         device="cpu")
    assert [r["draw"] for r in recs] == list(range(6))
    assert sum((c[0] for c in smp.calls), []) == list(range(6))
    assert {c[1] for c in smp.calls} == {D.target_seed(5, key)}
    lay = src.layout
    for r in recs:
        d = r["draw"]
        assert set(r) == {"target", "row", "c", "draw", "n_real", "n_ptr", "n_core", "tree_status",
                          "tree_sha", "tree", "tree_steps", "text", "proof_sha", "decode_error",
                          "slot_consts", "core_consts", "load", "base"}
        a = src.asm.assemble(int(row), seed=cfg.load_seed, epoch=cfg.load_epoch)
        assert r["slot_consts"] == [int(x) for x in a.slot_consts] and r["core_consts"] == {}
        assert r["load"] == [cfg.load_seed, cfg.load_epoch]
        assert r["text"] is None and r["proof_sha"] is None
        assert r["tree_sha"] == tree_sha(r["tree"]) and r["n_real"] == 2
        assert r["tree"]["leaf_val"][1] == (lay.v_out + d % 2 if d % 3 else 20 + d)
        assert r["n_ptr"] == (1 if d % 3 else 0) and r["n_core"] == 0
        assert r["tree_steps"] == 1 + d
        assert (r["tree_status"], r["decode_error"]) == (("step_cap", "step_cap") if d == 3
                                                         else ("ok", None))
    assert json.dumps(recs)                                       # serialisable as a draws.jsonl


def test_a_tree_sampler_refuses_a_flat_extra(box):
    """`syntax = "l1"` is the flat view grammar; a STAGE-2 tree sampler (no `leaf_cats`) takes no
    `grammar` and says so — only the render-safe one reads it, as its escape grammar."""
    from scmd.model.tree_sample import TreeSampleError, TreeSampler
    smp = TreeSampler.__new__(TreeSampler)
    with pytest.raises(TreeSampleError, match="grammar"):
        TreeSampler.sample(smp, SimpleNamespace(cfg=SimpleNamespace(causal=False)),
                           {"target": torch.zeros(1, 1)}, grammar=object())


# ── the CLI ─────────────────────────────────────────────────────────────────────────────────────
def _ns(*extra):
    from scmd.eval.cli import build_parser
    return build_parser().parse_args(["v5e-draw", "--config", "c", "--release", "r", "--out", "o",
                                      *extra])


def test_the_parser_defaults_are_the_flat_job():
    from scmd.eval import v5e_cli as C
    ns = _ns()
    assert ns.sampler == "confidence" and ns.tree_sidecar == "" and ns.tree_max_steps == 0
    assert C.check_sampler_args(ns) is False


def test_sampler_flag_combinations_are_refused():
    from scmd.eval import v5e_cli as C
    for extra in (["--tree-sidecar", "x"], ["--tree-policy", "parallel"], ["--tree-max-steps", "9"],
                  ["--tree-ln", "64"]):
        with pytest.raises(SystemExit, match="without --sampler tree"):
            C.check_sampler_args(_ns(*extra))
    with pytest.raises(SystemExit, match="--tree-sidecar"):
        C.check_sampler_args(_ns("--sampler", "tree"))
    for extra in (["--syntax", "l1"], ["--compact"], ["--early-exit"], ["--max-take-per-step", "1"]):
        with pytest.raises(SystemExit, match="flat-sampler knob"):
            C.check_sampler_args(_ns("--sampler", "tree", "--tree-sidecar", "x", *extra))
    with pytest.raises(SystemExit, match="gold"):
        C.check_sampler_args(_ns("--sampler", "tree", "--tree-sidecar", "x", "--gold"))
    assert C.check_sampler_args(_ns("--sampler", "tree", "--tree-sidecar", "x",
                                    "--tree-policy", "preorder")) is True


def test_tree_sampler_entry_takes_n_cons_from_the_vocabulary(monkeypatch):
    from scmd.data.tree import synth
    from scmd.data.view.assemble2 import IdLayout
    from scmd.eval import v5e_cli as C
    lay = IdLayout(vocab_size=10, n_core=2, k_max=4, H=4)
    voc = synth.VOCAB
    # synth's vocabulary has no grammar; give every slot a leaf so `min_sizes` needs no `expand`
    voc = type(voc)(kinds=voc.kinds, slot_keys=voc.slot_keys + ("<root>#",),
                    allowed_cons=(frozenset(),) * 5, allowed_leaf=voc.allowed_leaf[:3] + (
                        frozenset({1}), frozenset({1, 2})))
    args = _ns("--sampler", "tree", "--tree-sidecar", "side", "--tree-policy", "sequential",
               "--tree-max-steps", "7")
    model = SimpleNamespace(cfg=SimpleNamespace(tree_ln=64))
    # the CLI's sampler is RENDER-SAFE: leaf categories from the tokenizer (stubbed here: synth's
    # vocabulary has no escape slot and its tokenizer is no cst2k) and the arm's core list
    from scmd.data.tree import leafcat as LC
    lc = LC.LeafCats(kinds=("name",), atoms=((),), cat_token=(frozenset({9}),), cat_const=(True,),
                     slot_cat=(0,) * voc.n_slots, vocab_size=10, escape_slot=-1)
    monkeypatch.setattr(LC, "leaf_categories", lambda vocab, tok: lc)
    src = SimpleNamespace(layout=lay, asm=SimpleNamespace(arm=SimpleNamespace(core=[101, None])))
    smp, entry = C.tree_sampler(args, src, model, voc, SimpleNamespace(temperature=0.7),
                                SimpleNamespace(self_id=8))
    assert smp.layout.n_cons == voc.n_cons and smp.ln == 64 and smp.max_steps == 7
    assert smp.leaf_cats is lc
    assert [bool(x) for x in smp.tables["const_class"][10:12]] == [True, False]   # core[1] is None
    assert entry == {"class": "TreeSampler", "policy": "sequential", "temperature": 0.7, "ln": 64,
                     "max_steps": 7, "sidecar": "side", "n_cons": voc.n_cons, "n_slots": voc.n_slots,
                     "render_safe": {"leaf_cats": lc.summary(), "escape_grammar": "l1 (scmd.model.syntax)",
                                     "core_named_only": True}}


# ── D25 ─────────────────────────────────────────────────────────────────────────────────────────
def test_tree_shapes_reads_the_checkpoint_s_own_tables():
    from scmd.eval.smoke import tree_shapes
    t = {"model/encoder.emb.weight": torch.zeros(3, 2)}
    assert tree_shapes(t) == {}
    t["model/tree_cons.weight"] = torch.zeros(587, 2)
    assert tree_shapes(t) == {"n_cons": 587}
    assert tree_shapes(t, SimpleNamespace(n_slots=4674)) == {"n_cons": 587, "n_slots": 4674}
    t["model/tree_slot.weight"] = torch.zeros(4675, 2)
    assert tree_shapes(t, SimpleNamespace(n_slots=9)) == {"n_cons": 587, "n_slots": 4674}


class _NoEma:
    @staticmethod
    def average_parameters(model):
        import contextlib
        return contextlib.nullcontext()


def test_a_tree_job_manifest_counts_its_statuses_and_a_flat_one_has_no_such_key(box, tmp_path):
    """`illegal` / `canvas_overflow` are the sampler's bug states, refused on read (workload §4); the
    job manifest carries every status's count so the refusal needs no re-read of the draws. A flat
    job's manifest keeps exactly its old keys."""
    src, model = box
    targets = _held(src)[:2]
    cfg = D.DrawConfig(n=6, batch=4, steps=4, temperature=0.7, draw_seed=5)
    man = D.run_draws(model, _NoEma(), src, targets, cfg, sampler=StubTreeSampler(src.layout),
                      tok=TV._Tok(), name_parts=NAMES, device="cpu", out=tmp_path / "tree",
                      manifest={})
    assert man["tree_statuses"] == {"ok": 10, "step_cap": 2}       # draw 3 of each target
    assert json.loads((tmp_path / "tree" / "manifest.json").read_text())["tree_statuses"] == \
        man["tree_statuses"]
    flat = D.run_draws(model, _NoEma(), src, targets[:1], D.DrawConfig(n=2, batch=2, steps=4),
                       sampler=ConfidenceSampler(SamplerConfig(steps=4)), tok=TV._Tok(),
                       name_parts=NAMES, device="cpu", out=tmp_path / "flat", manifest={})
    assert "tree_statuses" not in flat


# ── the record names its own pointers (stage-2 review) ──────────────────────────────────────────
def test_a_tree_record_names_its_pointers_and_a_wrong_load_is_refused(box):
    """`tree_record` carries `slot_consts`, the core rows it uses and its load; `tree_names` builds
    the `NameResolver` from the RECORD and refuses a record without them, a load the manifest does
    not say, and a re-assembly at another epoch (other slots)."""
    src, model = box
    key, row = _held(src)[0]
    lay = src.layout
    cfg = D.DrawConfig(n=3, batch=3, steps=4, temperature=0.7, draw_seed=5)
    recs = D.draw_target(model, src, key, row, cfg, sampler=StubTreeSampler(lay), tok=TV._Tok(),
                         name_parts=NAMES, device="cpu")
    r = recs[1]                                      # draw 1: one pointer leaf, v_out + 1
    a = src.asm.assemble(int(row), seed=cfg.load_seed, epoch=cfg.load_epoch)
    man = {"draw": cfg.as_dict()}
    names = D.tree_names(r, layout=lay, self_id=8, name_parts=NAMES, manifest=man, reassembled=a)
    assert names.const_of(lay.v_out + 1) == (int(a.slot_consts[1]), "pointer")
    assert names.const_of(8) == (int(a.const_id), "self")
    with pytest.raises(D.DrawError, match="re-draw"):
        D.tree_names({k: v for k, v in r.items() if k != "slot_consts"}, layout=lay, self_id=8,
                     name_parts=NAMES)
    with pytest.raises(D.DrawError, match="manifest says"):
        D.tree_names(r, layout=lay, self_id=8, name_parts=NAMES,
                     manifest={"draw": {**cfg.as_dict(), "load_epoch": 3}})
    other = next(e for e in range(1, 40)
                 if list(src.asm.assemble(int(row), seed=cfg.load_seed, epoch=e).slot_consts)
                 != list(a.slot_consts))
    with pytest.raises(D.DrawError, match="another load or epoch"):
        D.tree_names(r, layout=lay, self_id=8, name_parts=NAMES,
                     reassembled=src.asm.assemble(int(row), seed=cfg.load_seed, epoch=other))


def test_a_tree_record_carries_the_core_rows_it_uses():
    lay = SimpleNamespace(vocab_size=10, v_out=13)
    tree = {"cons": [5, -1, -1, -1], "leaf_kind": [0, 2, 2, 1], "leaf_val": [0, 11, 12, 11],
            "parent": [-1, 0, 0, 0], "child": [0, 0, 1, 2], "slot": [1, 2, 2, 2],
            "after": [-1, -1, -1, -1], "auto": [False] * 4}
    r = D.tree_record({"tree": tree, "status": "ok", "n_nodes": 4, "n_steps": 3}, key="k", row=0,
                      c=7, draw=0, layout=lay, slot_consts=[40, 41], core=[100, 101, None],
                      load=(20261004, 0))
    # leaf 11 is core row 1; leaf 12 is core row 2, which names nothing; the TOKEN 11 is not core
    assert r["core_consts"] == {"11": 101, "12": None} and r["slot_consts"] == [40, 41]
    names = D.tree_names(r, layout=lay, self_id=8, name_parts=NAMES)
    assert names.const_of(11) == (101, "core")
    from scmd.data.tree.render import RenderError
    with pytest.raises(RenderError):
        names.const_of(12)


# ── S50 round 8: a tree record carries its BASE digest, and the scorer reads it ─────────────────
def test_a_tree_record_carries_its_base_and_the_scorer_looks_it_up_per_base(box):
    """`tree_record` writes `base` — `v5e_verify.base_digest` of the target, the record's slots and
    the arm's WHOLE core, the digest a flat record's `base_fields` writes — so `verdict_of` answers
    a tree (a4) draw under its own BASE: one text verified under two BASEs is answered per BASE,
    where a record without `base` would fall to the two-part key and be refused."""
    from scmd.eval import v5e_score as S
    from scmd.lean import v5e_verify as VV

    src, model = box
    key, row = _held(src)[0]
    cfg = D.DrawConfig(n=3, batch=3, steps=4, temperature=0.7, draw_seed=5)
    recs = D.draw_target(model, src, key, row, cfg, sampler=StubTreeSampler(src.layout),
                         tok=TV._Tok(), name_parts=NAMES, device="cpu")
    a = src.asm.assemble(int(row), seed=cfg.load_seed, epoch=cfg.load_epoch)
    want = VV.base_digest(int(a.const_id), a.slot_consts, src.asm.arm.core)
    flat = D.base_fields(a.const_id, a.slot_consts, src.asm.arm.core, layout=src.layout, used=[],
                         load=(cfg.load_seed, cfg.load_epoch))
    assert all(r["base"] == want == flat["base"] for r in recs)
    # the printer copies a record through (`print_jobs` copies `dict(r)`), so a printed record keeps it
    printed = {**recs[0], "text": "by simp", "proof_sha": "s"}
    vm = VV.VerdictMap()
    vm._put((printed["target"], "s", want), VV.V_ACCEPTED)
    vm._put((printed["target"], "s", "0" * 16), VV.V_REFUSED_CITATION)
    assert S.verdict_of(vm, printed) == VV.V_ACCEPTED
    with pytest.raises(VV.VerifyError):
        S.verdict_of(vm, {k: v for k, v in printed.items() if k != "base"})


def test_a_tree_record_without_slots_carries_no_base():
    """No `slot_consts` (a caller that did not pass the assembly) -> no naming fields and no `base`:
    the verifier's `BaseResolver` then refuses or re-assembles, never guesses."""
    lay = SimpleNamespace(vocab_size=10, v_out=13)
    tree = {"cons": [5, -1], "leaf_kind": [0, 1], "leaf_val": [0, 13], "parent": [-1, 0],
            "child": [0, 0], "slot": [1, 1], "after": [-1, -1], "auto": [False] * 2}
    r = D.tree_record({"tree": tree, "status": "ok", "n_nodes": 2, "n_steps": 1}, key="k", row=0,
                      c=7, draw=0, layout=lay)
    assert "base" not in r and "slot_consts" not in r
