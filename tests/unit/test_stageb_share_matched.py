"""Stage B V-B1, Amendment 1 (doc/stage-b-prereg-2026-10-24.md): the NEUTRAL `share_matched` draw, CPU.

`share` reverses the shared-constant cue (its distractors share more of the target's constants than
gold does); `share_matched` removes it. Each distractor stratum (role, length) comes from a gold slot
`w` (`DrawPool.strata_for`) with shared-constant COUNT t (|view_holes ∩ target_holes| minus the
member itself, the probe's feature). COUNT FIRST, THEN PLACE: for d = 0, 1, 2, …, the members whose
count is t - d or t + d, searched through the H tier's whole chain — the home (role, length) bucket,
the role's buckets ±1…8, then the universe — and the first place holding one wins. Picks are
popularity-weighted (F's weighting) on the plan's own distractor stream; a stratum from no gold slot
(a zero-gold row) is the F draw. The gold set never moves, and every other tier through the wrapped
pool is unchanged. Acceptance: shared-constant AUC in [0.45, 0.55] (`hardneg.accepted_matched`).
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_stageb_inert as SH  # noqa: E402
import test_train_v5e as TV  # noqa: E402
from scmd.eval import v5e_draw as D  # noqa: E402

pytestmark = pytest.mark.cpu_int


@pytest.fixture(autouse=True)
def _tiers(monkeypatch):
    SH.install_tiers(monkeypatch)


@pytest.fixture
def src(tmp_path):
    return SH.make_source(tmp_path)


def _q(src, row):
    return {int(x) for x in src.shard.ex("target_holes", row)}


def _count(src, c, q):
    return len({int(x) for x in src.shard.u("view_holes", c)} & q - {int(c)})


def test_share_matched_is_a_recorded_distractor_draw():
    assert D.DrawConfig(distractor_draw="share_matched").as_dict()["distractor_draw"] == "share_matched"
    from scmd.eval.cli import build_parser
    ns = build_parser().parse_args(["v5e-draw", "--config", "c", "--release", "r", "--out", "o",
                                    "--distractor-draw", "share_matched"])
    assert ns.distractor_draw == "share_matched"


def test_the_shared_count_is_the_probe_s_feature(src):
    from scmd.eval.hardneg import ensure_share_pool

    pool = ensure_share_pool(src.asm)
    for _key, row in SH.held(src):
        c_t, q = int(src.shard.const[row]), _q(src, row)
        got = pool.share_counts(c_t)
        assert {c: n for c, n in got.items() if n} == \
            {c: n for c in pool.all if (n := _count(src, c, q))}
        for w in (int(x) for x in src.shard.ex("w", row)):
            assert pool.shared_count(w, c_t) == _count(src, w, q)


def _expected(pool, src, q, role, b, t, excl):
    """The rule, re-derived: count distance outer, the H chain (buckets, then universe) inner."""
    chain = [b] + [y for d in range(1, 9) for y in (b - d, b + d)]
    places = [[c for c in pool.strata.get((role, bb), []) if c not in excl] for bb in chain]
    places = [p for p in places if p] + [[c for c in pool.all if c not in excl]]
    for d in range(0, 64):
        for cs in places:
            hit = [c for c in cs if _count(src, c, q) in (t - d, t + d)]
            if hit:
                return hit
    return []


def test_each_stratum_takes_the_gold_slot_s_count_count_first_then_place(src):
    from scmd.eval.hardneg import ensure_share_pool

    pool = ensure_share_pool(src.asm)
    seen = 0
    for _key, row in SH.held(src):
        c_t, q = int(src.shard.const[row]), _q(src, row)
        gold = [int(x) for x in src.shard.ex("w", row)]
        got = pool.draw(c_t, gold, rng=random.Random(3), how="share_matched")
        assert got == pool.draw(c_t, gold, rng=random.Random(3), how="share_matched")
        strata = pool.strata_for(gold, random.Random(3))
        assert len(got) == len(strata) and len(set(got)) == len(got)
        excl = set(gold) | {c_t}
        for ((role, b), w), x in zip(strata, got):
            assert x in _expected(pool, src, q, role, b, _count(src, w, q), excl)
            excl.add(x)
            seen += 1
    assert seen


class _Shard:
    """The four members a hand-made pool needs: view holes, the target's row and constants."""

    def __init__(self, vh, target, th):
        import numpy as np
        self._vh, self.u_pos = vh, {c: j for j, c in enumerate(vh)}
        self.const = np.asarray([target])
        self._th = th

    def u(self, key, c):
        assert key == "view_holes"
        return self._vh[int(c)]

    def ex(self, key, i):
        assert key == "target_holes" and i == 0
        return self._th


def test_an_exact_count_in_another_role_beats_a_nearer_place_with_the_wrong_count():
    """The gold slot shares 2 constants. Its role holds members sharing 0 and 1 only; another role
    holds one sharing exactly 2: COUNT FIRST takes it (and counts the universe fallback); with no
    exact count anywhere, the nearest count wins, in the role before the universe."""
    from scmd.data.view.distract import DrawPool
    from scmd.eval.hardneg import SharePool

    th = [100, 101, 102]
    vh = {1: [1, 100, 101], 2: [2], 3: [3, 100], 4: [4, 100, 101], 5: [5, 102]}
    strata = {1: (0, 2), 2: (0, 2), 3: (0, 2), 4: (1, 2), 5: (1, 2)}   # 1 is the gold slot
    pool = SharePool.wrap(DrawPool([2, 3, 4, 5], {2: 1, 3: 1, 4: 1, 5: 1}, lambda c: strata[c]),
                          _Shard(vh, 999, th))
    assert pool.share_counts(999) == {3: 1, 4: 2, 5: 1} and pool.shared_count(1, 999) == 2
    assert pool.draw(999, [1], rng=random.Random(0), how="share_matched", limit=1) == [4]
    assert pool.fallbacks["share_matched:universe"] == 1
    # without member 4, no count-2 member exists: the nearest count (1) in the role, i.e. 3, not 5
    pool2 = SharePool.wrap(DrawPool([2, 3, 5], {2: 1, 3: 1, 5: 1}, lambda c: strata[c]),
                           _Shard(vh, 999, th))
    assert pool2.draw(999, [1], rng=random.Random(0), how="share_matched", limit=1) == [3]


@pytest.mark.parametrize("how", ["share_matched"])
def test_the_presented_example_keeps_gold_and_the_gold_text(src, how):
    from scmd.eval import presentation as PR

    for _key, row in SH.held(src):
        a, info = PR.assemble(src, row, D.DrawConfig(distractor_draw=how))
        base = src.asm.assemble(int(row), seed=D.LOAD_SEED, epoch=0)
        gold = lambda x: sorted(c for c, t in zip(x.slot_consts, x.tiers) if t == "gold")  # noqa: E731
        assert gold(a) == gold(base) and info["n_slots"] == len(a.slot_consts)
        assert D.gold_text(src, row, D.DrawConfig(distractor_draw=how), tok=TV._Tok(),
                           name_parts=SH.NAMES) == \
            D.gold_text(src, row, D.DrawConfig(), tok=TV._Tok(), name_parts=SH.NAMES)


def test_installing_for_share_matched_moves_no_other_tier(src):
    from scmd.eval import presentation as PR

    rows = SH.held(src)
    before = {how: [src.asm.assemble(int(r), seed=D.LOAD_SEED, epoch=0,
                                     draw=None if how == "F" else how).slot_consts for _k, r in rows]
              for how in ("F", "U", "H_match", "H_top")}
    PR.assemble(src, rows[0][1], D.DrawConfig(distractor_draw="share_matched"))
    for how, want in before.items():
        assert [src.asm.assemble(int(r), seed=D.LOAD_SEED, epoch=0,
                                 draw=None if how == "F" else how).slot_consts for _k, r in rows] == want


def test_the_band_helper_and_the_probe_report_it_with_the_slot_count():
    from scmd.eval.hardneg import MATCHED_AUC_BAND, accepted_matched

    assert MATCHED_AUC_BAND == (0.45, 0.55)
    assert accepted_matched(0.45) and accepted_matched(0.55) and accepted_matched(0.5)
    assert not accepted_matched(0.449) and not accepted_matched(0.551) and not accepted_matched(None)


def test_the_probe_reports_share_matched_against_its_band(src):
    from scmd.eval.hardneg import probe

    rows = [r for _k, r in SH.held(src)]
    out = probe(src, rows, draws=("F", "share", "share_matched"))
    for how, d in out["draws"].items():
        assert d["gold_same"] == len(rows) and d["n_slots_mean"] > 0
    sm = out["draws"]["share_matched"]
    lo, hi = 0.45, 0.55
    assert sm["accepted"] == (lo <= sm["shared_constants"]["auc"] <= hi)
    assert out["draws"]["share"]["accepted"] == (out["draws"]["share"]["shared_constants"]["auc"] <= hi)


def test_the_cli_draws_share_matched(tmp_path, monkeypatch):
    raw, man = SH.run_job(monkeypatch, tmp_path, tmp_path / "job",
                          ["--distractor-draw", "share_matched"])
    assert man["draw"]["distractor_draw"] == "share_matched"
    assert all("n_slots" in json.loads(x) for x in raw.decode().splitlines())
