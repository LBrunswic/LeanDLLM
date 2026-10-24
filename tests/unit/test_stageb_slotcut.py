"""Stage B V-B3 (STAGE-B-SCOPE §3): whole-segment vs prefix-cut slots, CPU.

`collate_v5e` prefix-cuts a slot longer than `Lp` (the slot's own statement, then each companion's,
cut mid-companion). `--slot-cut whole_segment` instead keeps `toks[:b]`, `b` the last segment end
<= `Lp` (`Shard2.segments`), provided `b` reaches the slot's own-statement end; otherwise the prefix
cut stands. `--slot-cut own_only`, the bracket, keeps only the own statement on those same slots.
Slots that fit, slots whose own statement alone exceeds `Lp`, and slots without a segment table are
untouched (the last counted). A premise whose length is not its view's (segment offsets would not
apply) is refused. Recorded only when set; refused under `--sampler tree/dv`.

The view here is `test_train_v5e.build_view`'s with a universe whose slots carry companions and a
segment table, at `Lp = 8`.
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
from scmd.data.view import roles as RL  # noqa: E402
from scmd.data.view.shard2 import HOLE_ID as H_  # noqa: E402
from scmd.eval import presentation as PR  # noqa: E402
from scmd.eval import v5e_cli as C  # noqa: E402
from scmd.eval import v5e_draw as D  # noqa: E402

pytestmark = pytest.mark.cpu_int
MK = 30            # a companion marker token
LP = 8             # TV.GEOM's Lp


def _uni(c: int):
    """Four slot shapes, by `c % 4`, as `(view, view_holes, segs)`:
      0: own (4) + a short companion that fits + one that does not — 12 tokens, whole cut at 7;
      1: an own statement longer than Lp (10) + a companion — 14 tokens, the prefix cut stands;
      2: 12 tokens and NO segment table — the prefix cut stands, counted;
      3: own only, 5 tokens — fits, untouched."""
    own = [H_, 16, H_, 17]
    k = c % 4
    if k == 0:
        v = own + [MK, H_, 18] + [MK, H_, 19, 20, 21]
        return v, [c, c % 50 + 1, c % 7 + 1, c % 11 + 1], [1, 4, 0, c, 6, 7, 0, c % 7 + 1,
                                                          9, 12, 0, c % 11 + 1]
    if k == 1:
        v = [H_] + [16] * 9 + [MK, H_, 18, 19]
        return v, [c, c % 13 + 1], [1, 10, 0, c, 12, 14, 0, c % 13 + 1]
    if k == 2:
        return [H_, 16, H_] + [17] * 9, [c, c % 50 + 1], []
    return own + [18], [c, c % 50 + 1], [1, 5, 0, c]


def build_seg_view(root: Path, n: int = 48) -> Path:
    from scmd.data.view.shard2 import ExampleRec, ShardWriter, UniverseRec
    from scmd.data.view.spec import code_sha

    w = ShardWriter(root)
    modules = ["M0", "M1", "M2"]
    for i in range(n):
        target, gold = 1000 + i, TV._gold(i)
        proof, holes = [13], []
        for c in gold:
            proof += [14, H_]
            holes.append(c)
        proof += [15, H_]
        holes.append(target)
        w.add(ExampleRec(const_id=target, row=i, module=i % 3, family=i % 2, alpha=bytes([i]) * 16,
                         target=[10, H_, 11, H_, 12], target_holes=[gold[0], 40 + i % 9],
                         proof=proof, proof_holes=holes, w=gold, spans=[0, 3, 3, len(proof)],
                         d1=[20 + i % 6, 21 + i % 6], trefs=[gold[0]]))
    uni = []
    for c in range(1, 61):
        v, vh, sg = _uni(c)
        uni.append(UniverseRec(const_id=c, view=v, view_holes=vh,
                               role=(RL.THEOREM if c < 40 else RL.DEFINITION), family=c % 2,
                               ncomp=len(sg) // 4 - 1 if sg else 0, comp=0,
                               d1=[c + 1] if c < 60 else [], trefs=[c + 1], segs=sg))
    consts = {c: {"name": f"C{c}", "uid": f"{c:032x}", "module": "M", "package": "mathlib",
                  "role": RL.THEOREM, "kind": "thm"} for c in [*range(1, 61), *range(1000, 1000 + n)]}
    spec = {"view": {"name": "t", "database_id": TV.DB}, "tokenizer": {"key": "cst2k", "stage": "symbols"},
            "geometry": dict(TV.GEOM), "cutoff": {"policy": "sym_total", "budget": 4},
            "distractors": {"draw": "F"}, "target": {"families": ["print", "term"]}}
    tok = {"name": "cst2k", "tokenizer_id": TV.V.repo_cst2k_id(), "vocab_size": TV.V_SHARD,
           "self_id": TV.SELF, "stage": "base", "artifact": None}
    w.finish(uni, consts, modules, {"view": {"view_id": TV.VID, "database_id": TV.DB, "name": "t",
                                             "spec": spec, "code_sha": code_sha()},
                                    "tokenizer": tok, "stage": "symbols"})
    side = {str(1000 + i): {"file": "test" if i % 8 == 5 else "train",
                            "novel_premises": "test" if i % 12 == 7 else "train"} for i in range(n)}
    (root / "splits.json").write_text(json.dumps({"format": "scmd-view-splits/2",
                                                  "splits": ["file", "novel_premises"],
                                                  "assignment_by_id": side}), encoding="utf-8")
    return root


@pytest.fixture(autouse=True)
def _tiers(monkeypatch):
    SH.install_tiers(monkeypatch)


@pytest.fixture
def src(tmp_path):
    return SH.make_source(tmp_path, view=build_seg_view)


def test_the_slot_cut_is_recorded_only_when_set_and_checked():
    assert "slot_cut" not in D.DrawConfig().as_dict()
    for m in ("whole_segment", "own_only"):
        assert D.DrawConfig(slot_cut=m).as_dict()["slot_cut"] == m
    with pytest.raises(D.DrawError):
        D.DrawConfig(slot_cut="nope")


def _want(c: int, toks: list, mode: str) -> list:
    k = c % 4
    if len(toks) <= LP or k in (1, 2):
        return toks                      # fits, own > Lp, or no segment table: collate's prefix cut
    return toks[:7] if mode == "whole_segment" else toks[:4]


@pytest.mark.parametrize("mode", ["whole_segment", "own_only"])
def test_a_cut_slot_keeps_whole_segments_and_every_other_slot_is_untouched(src, mode):
    seen = {0: 0, 1: 0, 2: 0, 3: 0}
    for _key, row in SH.held(src):
        nat = src.asm.assemble(int(row), seed=D.LOAD_SEED, epoch=0)
        a, info = PR.assemble(src, row, D.DrawConfig(slot_cut=mode))
        assert (a.slot_consts, a.tiers, a.proof, a.slot_handle, a.k) == \
            (nat.slot_consts, nat.tiers, nat.proof, nat.slot_handle, nat.k)
        n_recut = n_noseg = 0
        for c, got, toks in zip(a.slot_consts, a.premises, nat.premises):
            assert got == _want(int(c), toks, mode), (c, mode)
            seen[int(c) % 4] += 1
            n_recut += got != toks
            n_noseg += len(toks) > LP and int(c) % 4 == 2
        assert info["n_slots_recut"] == n_recut and info["n_slots_cut_no_segments"] == n_noseg
    assert all(seen.values()), seen


def test_a_recut_slot_reaches_the_batch_uncut_and_the_rest_are_cut_as_before(src):
    _key, row = next((k, r) for k, r in SH.held(src)
                     if any(int(c) % 4 == 0 for c in src.asm.assemble(int(r), seed=D.LOAD_SEED,
                                                                         epoch=0).slot_consts))
    nat = src.asm.assemble(int(row), seed=D.LOAD_SEED, epoch=0)
    a, _ = PR.assemble(src, row, D.DrawConfig(slot_cut="whole_segment"))
    b0, b1 = src.collate([nat], sampling=True), src.collate([a], sampling=True)
    for j, c in enumerate(a.slot_consts):
        if int(c) % 4 == 0:
            assert not b1["premise_cut"][0, j] and b0["premise_cut"][0, j]
            assert int(b1["premise_len"][0, j]) == 7
        else:
            assert (b1["premise"][0, j] == b0["premise"][0, j]).all()


def test_the_gold_control_is_unchanged_by_the_slot_cut(src):
    for _key, row in SH.held(src):
        assert D.gold_text(src, row, D.DrawConfig(slot_cut="whole_segment"), tok=TV._Tok(),
                           name_parts=SH.NAMES) == D.gold_text(src, row, D.DrawConfig(), tok=TV._Tok(),
                                                               name_parts=SH.NAMES)


def test_a_premise_that_is_not_its_view_s_length_is_refused(src, monkeypatch):
    from scmd.eval import presentation

    _key, row = next((k, r) for k, r in SH.held(src)
                     if any(int(c) % 4 == 0 for c in src.asm.assemble(int(r), seed=D.LOAD_SEED,
                                                                         epoch=0).slot_consts))
    nat = src.asm.assemble(int(row), seed=D.LOAD_SEED, epoch=0)
    orig = src.shard.u

    def u(key, c):                       # a view one token longer than the premise built from it
        v = orig(key, c)
        return list(v) + [16] if key == "view" and int(c) % 4 == 0 else v
    monkeypatch.setattr(src.shard, "u", u)
    with pytest.raises(D.DrawError, match="view"):
        presentation.recut(src, nat, "whole_segment")


def test_the_cli_draws_with_whole_segments_and_records_the_recut_count(tmp_path, monkeypatch):
    raw, man = SH.run_job(monkeypatch, tmp_path, tmp_path / "job", ["--slot-cut", "whole_segment"],
                          view=build_seg_view)
    assert man["draw"]["slot_cut"] == "whole_segment"
    recs = [json.loads(x) for x in raw.decode().splitlines()]
    assert recs and all("n_slots_recut" in r for r in recs) and any(r["n_slots_recut"] for r in recs)


@pytest.mark.parametrize("extra", [["--sampler", "tree", "--tree-sidecar", "x"], ["--sampler", "dv"]])
def test_the_slot_cut_is_refused_under_tree_and_dv(extra, tmp_path, monkeypatch):
    SH.install_seams(monkeypatch, tmp_path, view=build_seg_view)
    with pytest.raises(SystemExit, match="--slot-cut"):
        C.cmd_v5e_draw(SH.parse(tmp_path / "job", extra + ["--slot-cut", "own_only"]))
