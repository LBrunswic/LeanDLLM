"""[S43h] arms 1-2 placement (2026-10-13, orchestrator, on the maintainer's "Arm 1 and 2 can already
start"): `lean_core_shown` trains on ws-rtx5080-third GPU0/GPU1 and `init_shown` on ws-rtx5080-top
GPU0/GPU1, one seed per card. No other host admits either tier. The epoch-100 draws are not placed
here: [S43h]'s draw_hosts pins them to node1 (seed 1) and ws-rtx4090 (seed 2)."""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
HOSTS = ROOT / "config" / "hosts"
QUEUES = ROOT / "plan" / "queue"

PLACED = {
    "pilot40m-v5e-leancore-shown": {"ws-rtx5080-third", "ws-rtx5080-third-gpu1"},
    "pilot40m-v5e-init-shown": {"ws-rtx5080-top", "ws-rtx5080-top-gpu1"},
    # arm 3 (amended), layout A: one card each, after an arm-1/2 run on that card ends
    # 2026-10-16 (orchestrator 79eac270): third crashed four times that day, so arm 3's seed 1 resumes on top GPU1.
    "pilot40m-v5e-nonedeep": {"ws-rtx5080-third-gpu1", "ws-rtx5080-top", "ws-rtx5080-top-gpu1"},
}


def _allowed(host: Path) -> list[str]:
    return tomllib.loads(host.read_text(encoding="utf-8")).get("gpu", {}).get("tiers_allowed", [])


@pytest.mark.parametrize("tier", sorted(PLACED))
def test_each_shown_tier_is_admitted_exactly_where_the_orchestrator_placed_it(tier):
    admitted = {h.stem for h in HOSTS.glob("*.toml") if tier in _allowed(h)}
    assert admitted == PLACED[tier]


def _queues() -> list[dict]:
    return [tomllib.loads(q.read_text(encoding="utf-8")) for q in sorted(QUEUES.glob("2026-10-1[35]-*-s43h-*.toml"))]


def test_six_queues_one_seed_per_card_on_an_admitting_host():
    qs = _queues()
    assert len(qs) == 6
    seen = set()
    for q in qs:
        (job,) = q["job"]
        argv = job["argv"]
        config = argv[argv.index("--config") + 1]
        tier = tomllib.loads((ROOT / config).read_text(encoding="utf-8"))["run"]["tier"]
        assert q["host_id"] in PLACED[tier], (q["name"], tier)
        assert tier in _allowed(HOSTS / f"{q['host_id']}.toml")
        seed = argv[argv.index("--set") + 1]
        assert seed in ("seed=1", "seed=2")
        assert "--resume" in argv
        assert job["needs_gpu"] is False  # scmd.train.run takes its own lease
        seen.add((tier, seed))
    assert seen == {(t, s) for t in PLACED for s in ("seed=1", "seed=2")}


def test_arm3_trains_one_seed_per_card_on_its_two_cards():
    by_host = {}
    for q in _queues():
        (job,) = q["job"]
        if "nonedeep" in job["id"]:
            by_host.setdefault(q["host_id"], []).append(job["id"])
    assert by_host == {"ws-rtx5080-third-gpu1": ["s43h-nonedeep-s1"], "ws-rtx5080-top": ["s43h-nonedeep-s2"]}


def test_run_ids_are_the_names_the_s43h_draw_group_reads():
    """tools/v5e_draw_group.sh --stage S43h reads runs `s43h-<cfg>-s<seed>`."""
    for q in _queues():
        (job,) = q["job"]
        argv = job["argv"]
        cfg = Path(argv[argv.index("--config") + 1]).stem.removeprefix("pilot40m-v5e-")
        seed = argv[argv.index("--set") + 1].removeprefix("seed=")
        assert job["id"] == argv[argv.index("--run-id") + 1] == f"s43h-{cfg}-s{seed}"
