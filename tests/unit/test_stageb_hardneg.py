"""Stage B V-B1 (STAGE-B-SCOPE §3): selection under hard negatives, CPU.

  * `DrawConfig.distractor_draw` passes `draw=` to the assembler (`H_match`, `H_top`, `U`, and
    `share`) for the draw AND for the text controls; recorded only when set; the gold set never
    moves and the gold control decodes to the same text whatever the distractors are;
  * `share` (`scmd.eval.hardneg.SharePool`): within the gold's (role, length) stratum and the H
    tier's fallback chain, the member whose view-hole set has the TOP idf-weighted overlap with the
    target statement's constants (the slot's own constant excluded, as the scope's §1.4 probe counts
    "shared constants"), ties broken popularity-weighted; every other draw through the wrapped pool
    is the original pool's, draw for draw;
  * the acceptance helper: within-example AUC of gold vs distractor slots, and the 0.55 bar;
  * the CLI flag, and its refusals under `--sampler tree/dv`.
"""
from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_stageb_inert as SH  # noqa: E402
import test_train_v5e as TV  # noqa: E402
from scmd.eval import v5e_cli as C  # noqa: E402
from scmd.eval import v5e_draw as D  # noqa: E402

pytestmark = pytest.mark.cpu_int


@pytest.fixture(autouse=True)
def _tiers(monkeypatch):
    SH.install_tiers(monkeypatch)


@pytest.fixture
def src(tmp_path):
    return SH.make_source(tmp_path)


def test_the_distractor_draw_is_recorded_only_when_set_and_checked():
    assert "distractor_draw" not in D.DrawConfig().as_dict()
    for how in ("U", "H_match", "H_top", "share"):
        assert D.DrawConfig(distractor_draw=how).as_dict()["distractor_draw"] == how
    for bad in ("F", "nope", ""):
        with pytest.raises(D.DrawError):
            D.DrawConfig(distractor_draw=bad)


@pytest.mark.parametrize("how", ["U", "H_match", "H_top", "share"])
def test_a_draw_s_example_is_the_assembler_s_load_under_that_draw_and_the_gold_is_kept(src, how):
    from scmd.eval import presentation as PR

    cfg = D.DrawConfig(distractor_draw=how)
    moved = 0
    for _key, row in SH.held(src):
        a, info = PR.assemble(src, row, cfg)
        ref = src.asm.assemble(int(row), seed=cfg.load_seed, epoch=cfg.load_epoch, draw=how)
        assert a.slot_consts == ref.slot_consts and a.tiers == ref.tiers and a.proof == ref.proof
        base = src.asm.assemble(int(row), seed=cfg.load_seed, epoch=cfg.load_epoch)
        gold = lambda x: sorted(c for c, t in zip(x.slot_consts, x.tiers) if t == "gold")  # noqa: E731
        assert gold(a) == gold(base)
        moved += a.slot_consts != base.slot_consts
        assert info == {"n_slots": len(a.slot_consts), "k": int(a.k)}
    assert moved, f"{how}: no held-out row's presentation changed"


@pytest.mark.parametrize("how", ["H_top", "share"])
def test_the_gold_control_decodes_to_the_same_text_whatever_the_distractors(src, how):
    """A pointer names its slot's constant, so the gold proof's TEXT is invariant to which
    distractors sit beside it — the positive control of a presentation arm is the headline's."""
    for _key, row in SH.held(src):
        plain = D.gold_text(src, row, D.DrawConfig(), tok=TV._Tok(), name_parts=SH.NAMES)
        hard = D.gold_text(src, row, D.DrawConfig(distractor_draw=how), tok=TV._Tok(),
                           name_parts=SH.NAMES)
        assert hard == plain


def test_draw_records_carry_the_presented_slot_count(src):
    from scmd.model.sample import ConfidenceSampler, SamplerConfig
    from scmd.model.scmd import build

    torch.manual_seed(0)
    model = build("t_v5e").eval()
    key, row = SH.held(src)[0]
    cfg = D.DrawConfig(n=3, batch=3, steps=4, temperature=1.0, distractor_draw="H_match")
    recs = D.draw_target(model, src, key, row, cfg,
                         sampler=ConfidenceSampler(SamplerConfig(steps=4, temperature=1.0)),
                         tok=TV._Tok(), name_parts=SH.NAMES, device="cpu")
    a = src.asm.assemble(int(row), seed=cfg.load_seed, epoch=0, draw="H_match")
    assert all(r["n_slots"] == len(a.slot_consts) and r["k"] == a.k for r in recs)


# ── the share draw ──────────────────────────────────────────────────────────────────────────────
def _brute_scores(src, c_t):
    sh = src.shard
    row = next(i for i, c in enumerate(sh.const.tolist()) if int(c) == int(c_t))
    q = {int(x) for x in sh.ex("target_holes", row)}
    mem = src.asm.pool.all
    vh = {c: {int(x) for x in sh.u("view_holes", c)} for c in mem}
    n = len(mem)
    df: dict[int, int] = {}
    for c in mem:
        for r in vh[c]:
            df[r] = df.get(r, 0) + 1
    idf = {r: math.log((n - d + 0.5) / (d + 0.5) + 1.0) for r, d in df.items()}
    return {c: s for c in mem if (s := sum(idf[r] for r in (vh[c] & q) - {c})) > 0}


def test_the_share_score_is_the_idf_weighted_overlap_of_view_holes_with_the_target(src):
    from scmd.eval.hardneg import SharePool, ensure_share_pool

    pool = ensure_share_pool(src.asm)
    assert isinstance(pool, SharePool) and ensure_share_pool(src.asm) is pool     # idempotent
    for _key, row in SH.held(src):
        c_t = int(src.shard.const[row])
        got = {c: v for c, v in pool.share_scores(c_t).items() if v > 0}
        want = _brute_scores(src, c_t)
        assert set(got) == set(want) and all(abs(got[c] - want[c]) < 1e-9 for c in want)


def test_share_picks_the_top_overlap_within_the_gold_s_stratum(src):
    from scmd.eval.hardneg import ensure_share_pool

    pool = ensure_share_pool(src.asm)
    for _key, row in SH.held(src):
        c_t = int(src.shard.const[row])
        gold = [int(x) for x in src.shard.ex("w", row)]
        sc = pool.share_scores(c_t)
        rng = random.Random(7)
        got = pool.draw(c_t, gold, rng=rng, how="share", exclude=frozenset())
        assert got == pool.draw(c_t, gold, rng=random.Random(7), how="share", exclude=frozenset())
        excl = set(gold) | {c_t}
        strata = pool.strata_for(gold, random.Random(7))
        assert len(got) == len(strata) and len(set(got)) == len(got)
        for ((role, b), _w), x in zip(strata, got):
            cands = [c for c in pool.strata.get((role, b), []) if c not in excl]
            if cands:
                assert pool.stratum_of(x) == (role, b)
                assert sc.get(x, 0.0) == max(sc.get(c, 0.0) for c in cands)
            excl.add(x)


def test_the_wrapped_pool_draws_every_other_tier_exactly_as_before(src):
    from scmd.eval.hardneg import ensure_share_pool

    rows = SH.held(src)
    before = {how: [src.asm.pool.draw(int(src.shard.const[r]), [int(x) for x in src.shard.ex("w", r)],
                                      rng=random.Random(r), how=how) for _k, r in rows]
              for how in ("F", "U", "H_match", "H_top")}
    plain = [src.asm.assemble(int(r), seed=D.LOAD_SEED, epoch=0).slot_consts for _k, r in rows]
    ensure_share_pool(src.asm)
    for how, want in before.items():
        assert [src.asm.pool.draw(int(src.shard.const[r]), [int(x) for x in src.shard.ex("w", r)],
                                  rng=random.Random(r), how=how) for _k, r in rows] == want, how
    assert [src.asm.assemble(int(r), seed=D.LOAD_SEED, epoch=0).slot_consts for _k, r in rows] == plain


# ── the acceptance helper ───────────────────────────────────────────────────────────────────────
def test_the_within_example_auc_and_the_bar():
    from scmd.eval.hardneg import ACCEPT_AUC_MAX, accepted, mean_within_auc, within_auc

    assert within_auc([3], [1, 2]) == 1.0 and within_auc([1], [2, 3]) == 0.0
    assert within_auc([2], [2]) == 0.5 and within_auc([], [1]) is None and within_auc([1], []) is None
    assert mean_within_auc([([3], [1, 2]), ([1], [1]), ([], [4])]) == (0.75, 2)
    assert ACCEPT_AUC_MAX == 0.55 and accepted(0.55) and not accepted(0.551)


def test_the_probe_reports_each_draw_s_tells_and_whether_the_gold_moved(src):
    from scmd.eval.hardneg import probe

    rows = [r for _k, r in SH.held(src)]
    out = probe(src, rows, draws=("F", "H_match", "share"))
    assert set(out["draws"]) == {"F", "H_match", "share"}
    for how, d in out["draws"].items():
        assert d["n_examples"] > 0 and d["gold_same"] == len(rows)
        for feat in ("shared_constants", "shared_constants_idf", "popularity", "bm25_typerefs"):
            assert 0.0 <= d[feat]["auc"] <= 1.0 and {"gold_mean", "distractor_mean"} <= set(d[feat])
        assert d["accepted"] == (d["shared_constants"]["auc"] <= 0.55)


# ── the CLI ─────────────────────────────────────────────────────────────────────────────────────
def test_the_cli_draws_under_share_and_records_it(tmp_path, monkeypatch):
    raw, man = SH.run_job(monkeypatch, tmp_path, tmp_path / "job", ["--distractor-draw", "share"])
    assert man["draw"]["distractor_draw"] == "share"
    recs = [json.loads(x) for x in raw.decode().splitlines()]
    assert recs and all("n_slots" in r for r in recs)


def test_the_cli_gold_control_under_a_hard_draw_is_the_headline_s_gold(tmp_path, monkeypatch):
    raw0, _ = SH.run_job(monkeypatch, tmp_path, tmp_path / "a", ["--gold"])
    raw1, man = SH.run_job(monkeypatch, tmp_path, tmp_path / "b", ["--gold", "--distractor-draw", "H_top"])
    assert raw0 == raw1 and man["draw"]["distractor_draw"] == "H_top"


@pytest.mark.parametrize("extra", [["--sampler", "tree", "--tree-sidecar", "x"], ["--sampler", "dv"]])
def test_the_distractor_draw_is_refused_under_tree_and_dv(extra, tmp_path, monkeypatch):
    SH.install_seams(monkeypatch, tmp_path)
    with pytest.raises(SystemExit, match="--distractor-draw"):
        C.cmd_v5e_draw(SH.parse(tmp_path / "job", extra + ["--distractor-draw", "H_top"]))
