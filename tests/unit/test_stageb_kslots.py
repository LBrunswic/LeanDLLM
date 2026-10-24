"""Stage B V-B2 (STAGE-B-SCOPE §3): the slot count K at evaluation, by plan surgery, CPU.

`--k-cap N`: the load's plan keeps ALL gold, then distractors, then context, each tier in the plan's
own slot order (the load's uniform permutation, so the kept part of a tier is a uniform subset of
it), up to N slots; the kept slots keep their relative order, K is the bucket of the new count, and
the example is assembled from that plan (`assemble(..., plan=)`, which checks it is this load's).
`--k-fill N`: extra F-draws from the assembler's pool, on a derived RNG stream, until N slots (or the
pool runs dry, counted), inserted at uniformly drawn positions. Refused: a cap below a target's gold
count (before any checkpoint is loaded), both knobs at once, a fill above `k_max`, either beside
`--ablation`, and under `--sampler tree/dv`. The gold control decodes to the same text under both.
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
from scmd.eval import presentation as PR  # noqa: E402
from scmd.eval import v5e_cli as C  # noqa: E402
from scmd.eval import v5e_draw as D  # noqa: E402

pytestmark = pytest.mark.cpu_int
RANK = {"gold": 0, "distractor": 1, "context": 2}


@pytest.fixture(autouse=True)
def _tiers(monkeypatch):
    SH.install_tiers(monkeypatch)


@pytest.fixture
def src(tmp_path):
    return SH.make_source(tmp_path)


def _natural(src, row):
    return src.asm.assemble(int(row), seed=D.LOAD_SEED, epoch=0)


def test_the_knobs_are_recorded_only_when_set_and_checked():
    d = D.DrawConfig().as_dict()
    assert "k_cap" not in d and "k_fill" not in d
    assert D.DrawConfig(k_cap=8).as_dict()["k_cap"] == 8
    assert D.DrawConfig(k_fill=32).as_dict()["k_fill"] == 32
    for bad in (dict(k_cap=-1), dict(k_fill=-2), dict(k_cap=8, k_fill=32)):
        with pytest.raises(D.DrawError):
            D.DrawConfig(**bad)


def test_a_cap_keeps_all_gold_then_distractors_then_context_in_plan_order(src):
    cap, seen = 10, 0
    for _key, row in SH.held(src):
        nat = _natural(src, row)
        if sum(t == "gold" for t in nat.tiers) > cap:
            continue
        a, info = PR.assemble(src, row, D.DrawConfig(k_cap=cap))
        n = min(cap, len(nat.slot_consts))
        assert len(a.slot_consts) == n and info["n_slots"] == n and a.k == info["k"]
        assert a.k == min(b for b in src.asm.buckets if b >= n)
        # all gold kept; a lower-priority tier kept only when every higher one is
        want = sorted(range(len(nat.slot_consts)), key=lambda j: (RANK[nat.tiers[j]], j))[:n]
        keep = [nat.slot_consts[j] for j in sorted(want)]
        assert a.slot_consts == keep                                 # relative plan order kept
        assert {c for c, t in zip(a.slot_consts, a.tiers) if t == "gold"} == \
            {c for c, t in zip(nat.slot_consts, nat.tiers) if t == "gold"}
        assert info["k_cap_dropped"] == len(nat.slot_consts) - n
        seen += len(nat.slot_consts) > cap
    assert seen, "no held-out row was over the cap"


def test_a_cap_at_or_above_the_load_is_the_load(src):
    for _key, row in SH.held(src):
        nat = _natural(src, row)
        a, _ = PR.assemble(src, row, D.DrawConfig(k_cap=int(src.asm.k_max)))
        assert (a.slot_consts, a.tiers, a.proof, a.premises, a.k) == \
            (nat.slot_consts, nat.tiers, nat.proof, nat.premises, nat.k)


def test_a_cap_below_the_gold_count_is_refused(src):
    key, row = next((k, r) for k, r in SH.held(src)
                    if sum(t == "gold" for t in _natural(src, r).tiers) >= 3)
    with pytest.raises(D.DrawError, match="gold"):
        PR.assemble(src, row, D.DrawConfig(k_cap=2))


@pytest.mark.parametrize("cfg", [dict(k_cap=10), dict(k_fill=32)])
def test_the_gold_control_decodes_to_the_same_text_under_surgery(src, cfg):
    for _key, row in SH.held(src):
        if sum(t == "gold" for t in _natural(src, row).tiers) > cfg.get("k_cap", 99):
            continue
        assert D.gold_text(src, row, D.DrawConfig(**cfg), tok=TV._Tok(), name_parts=SH.NAMES) == \
            D.gold_text(src, row, D.DrawConfig(), tok=TV._Tok(), name_parts=SH.NAMES)


def test_a_fill_adds_distinct_f_draws_until_the_count_and_keeps_the_load_s_order(src):
    fill = int(src.asm.k_max)
    for _key, row in SH.held(src):
        nat = _natural(src, row)
        a, info = PR.assemble(src, row, D.DrawConfig(k_fill=fill))
        extra = [c for c in a.slot_consts if c not in set(nat.slot_consts)]
        assert len(a.slot_consts) == fill - info.get("k_fill_short", 0) == info["n_slots"]
        assert len(set(a.slot_consts)) == len(a.slot_consts)
        assert [c for c in a.slot_consts if c in set(nat.slot_consts)] == nat.slot_consts
        assert int(a.const_id) not in extra and all(c in src.shard.u_pos for c in extra)
        assert all(t == "distractor" for c, t in zip(a.slot_consts, a.tiers) if c in extra)
        assert info["k_fill_added"] == len(extra) and a.k == min(b for b in src.asm.buckets
                                                                 if b >= len(a.slot_consts))
        again, _ = PR.assemble(src, row, D.DrawConfig(k_fill=fill))
        assert again.slot_consts == a.slot_consts


def test_a_fill_above_k_max_is_refused(src):
    _key, row = SH.held(src)[0]
    with pytest.raises(D.DrawError, match="k_max"):
        PR.assemble(src, row, D.DrawConfig(k_fill=int(src.asm.k_max) + 1))


# ── the CLI ─────────────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("flag", [["--k-cap", "16"], ["--k-fill", "32"]])
def test_the_cli_draws_with_surgery_and_records_the_slot_count(flag, tmp_path, monkeypatch):
    raw, man = SH.run_job(monkeypatch, tmp_path, tmp_path / "job", flag)
    assert man["draw"][flag[0][2:].replace("-", "_")] == int(flag[1])
    recs = [json.loads(x) for x in raw.decode().splitlines()]
    assert recs and all("n_slots" in r and "k" in r for r in recs)
    if flag[0] == "--k-cap":
        assert all(r["n_slots"] <= 16 for r in recs)


def test_the_cli_refuses_a_cap_below_some_target_s_gold_before_loading_anything(tmp_path, monkeypatch):
    box = SH.install_seams(monkeypatch, tmp_path)
    with pytest.raises(SystemExit, match="--k-cap 2"):
        C.cmd_v5e_draw(SH.parse(tmp_path / "job", ["--k-cap", "2"]))
    assert "model" not in box and not (tmp_path / "job" / "draws.jsonl").exists()


@pytest.mark.parametrize("extra,match", [
    (["--k-cap", "8", "--k-fill", "32"], "k_cap"),
    (["--k-cap", "8", "--ablation", "deps_removed"], "--ablation"),
    (["--k-fill", "32", "--ablation", "deps_removed"], "--ablation"),
    (["--k-cap", "8", "--sampler", "tree", "--tree-sidecar", "x"], "--k-cap"),
    (["--k-fill", "32", "--sampler", "dv"], "--k-fill"),
])
def test_the_cli_refuses_combinations_surgery_cannot_mean(extra, match, tmp_path, monkeypatch):
    SH.install_seams(monkeypatch, tmp_path)
    with pytest.raises((SystemExit, D.DrawError), match=match):
        C.cmd_v5e_draw(SH.parse(tmp_path / "job", extra))
    assert not (tmp_path / "job" / "draws.jsonl").exists()
