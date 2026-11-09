"""V6 placement (WP-P2, 2026-10-25): a v6 run tier a host ADMITS has a pre-flight job in a committed
queue for that host, and vice versa.

It replaces `test_train_v6_configs.py::test_no_host_admits_a_v6_pilot_tier_yet` and
`test_train_v6_dv_configs.py::test_no_host_admits_an_a6_tier_yet`, which held "no host yet" until
placement. Placement is now a pair that must move together: `config/hosts/<host>.toml`'s
`gpu.tiers_allowed` (what `check_host_allows` lets a run claim on that card) and a committed
`plan/queue/*.toml` whose `host_id` is that host and which runs the tier's 400-step GPU pre-flight
(`tools/v6_arm_queue.py emit --jobs preflight`; X-074's rule: the full-shape memory/throughput
pre-flight on a card precedes any trunk placed on it). The shape is
`test_train_flat_configs.py::test_the_preflight_queue_runs_only_tiers_its_host_admits`, made
two-sided and run over every host and every committed queue.

THE V6 TIERS are every committed `configs/pilot40m-v6-*.toml` / `ar40m-v6*.toml` / `micro-v6*.toml`, so a new
arm config joins this test by existing. A tier that is not to be placed yet is listed in `PENDING`
with the reason, and no host may admit it; extending placement is: admit it in the host file, emit
its pre-flight into a committed queue for that host, and delete its `PENDING` line.
"""
from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

from scmd.pm import queue as Q
from scmd.train.run import RunSpec

ROOT = Path(__file__).resolve().parents[2]
CONFIGS = ROOT / "configs"

#: v6 tiers that no host may admit yet, and why. A4 and A2 join later (their configs land with
#: WP-P3 and with R8's measurement); A6 waits on its view.
PENDING = {
    "pilot40m-v6-dv": "A6 (X-083): its DV view is not built (WP-P4), so its config pins a placeholder view_id",
    "micro-v6-dv": "A6's micro rung: the same unbuilt view",
    "micro-v6": "the CPU smoke rung (tools/smoke/v6_micro.py); no GPU placement is planned for it",
    "micro-v6-a4": "A4's micro rung: tools/smoke/v6_micro.py --arm a4 writes it (micro_v6_tree, CPU smoke; no committed config)",
    "pilot40m-v6-mgraph": "V-C3a (X-091, WP-S2): CPU-smoked; its GPU pre-flight and host admission are the "
                          "orchestrator's, after the pre-registration is signed",
    "pilot40m-v6-mgraph-attend": "V-C3a's graph-blind twin (X-091): placed with the arm",
    "micro-v6-mgraph": "V-C3a's micro rung: tools/smoke/v6_micro.py --arm mgraph writes it (CPU smoke; no "
                       "committed config)",
    "micro-v6-mgraph-attend": "the twin's micro rung: tools/smoke/v6_micro.py --arm mgraph-attend (CPU smoke)",
}
#: The committed v6 pre-flight queue this package placed (WP-P2 item 6).
PREFLIGHTS = ROOT / "plan" / "queue" / "2026-10-27-node1-v6-preflights.toml"
#: node1's later single-arm pre-flights, one per arm placed after 2026-10-27 (A2, 2026-11-06). A queue that
#: has run is never re-emitted to add a tier, so node1's admitted set is covered by the UNION of these.
NODE1_PREFLIGHTS = sorted({PREFLIGHTS, *(ROOT / "plan" / "queue").glob("*-node1-v6-*-preflight.toml")})


def v6_tiers() -> dict[str, str]:
    """tier -> config, for every committed v6 arm config."""
    out: dict[str, str] = {}
    for p in sorted([*CONFIGS.glob("pilot40m-v6-*.toml"), *CONFIGS.glob("ar40m-v6*.toml"),
                     *CONFIGS.glob("micro-v6*.toml")]):
        out[RunSpec.load(p, ()).tier] = f"configs/{p.name}"
    return out


def _admitted() -> dict[str, set[str]]:
    tiers = set(v6_tiers()) | set(PENDING)
    out: dict[str, set[str]] = {}
    for host in sorted((ROOT / "config" / "hosts").glob("*.toml")):
        allowed = tomllib.loads(host.read_text(encoding="utf-8")).get("gpu", {}).get("tiers_allowed", [])
        out[host.stem] = set(allowed) & tiers
    return out


def _preflight_tiers(q: Q.WorkQueue) -> set[str]:
    """The v6 tiers a queue runs a PRE-FLIGHT of: a `scmd.train.run` job whose run id ends
    `-preflight` and whose config is a v6 arm's (`tools/v6_arm_queue.py`'s naming)."""
    v6 = {cfg: t for t, cfg in v6_tiers().items()}
    out: set[str] = set()
    for j in q.jobs:
        argv = list(j.argv)
        if "scmd.train.run" not in argv or "--config" not in argv or "--run-id" not in argv:
            continue
        cfg, rid = argv[argv.index("--config") + 1], argv[argv.index("--run-id") + 1]
        if rid.endswith("-preflight") and cfg in v6:
            out.add(RunSpec.load(ROOT / cfg, ()).tier)
    return out


def _queued() -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for p in sorted((ROOT / "plan" / "queue").glob("*.toml")):
        doc = tomllib.loads(p.read_text(encoding="utf-8"))
        if int(doc.get("schema", 0)) < Q.DURATION_SCHEMA or not doc.get("host_id"):
            continue                                  # every v6 queue is schema 2 and names its host
        got = _preflight_tiers(Q.load_queue(p))
        if got:
            out.setdefault(str(doc["host_id"]), set()).update(got)
    return out


def test_every_v6_tier_is_placed_or_pending_with_a_reason():
    tiers = v6_tiers()
    assert {"pilot40m-v6-none", "pilot40m-v6-a1", "pilot40m-v6-a1b", "pilot40m-v6-curriculum",
            "ar40m-v6", "pilot40m-v6-dv", "micro-v6", "micro-v6-dv"} <= set(tiers)
    placed = set().union(*_admitted().values())
    loose = sorted(set(tiers) - placed - set(PENDING))
    assert not loose, f"v6 tiers neither admitted by a host nor PENDING with a reason: {loose}"


def test_a_pending_tier_is_admitted_by_no_host():
    for host, tiers in _admitted().items():
        assert not (tiers & set(PENDING)), f"{host} admits {sorted(tiers & set(PENDING))}: " \
            f"{[PENDING[t] for t in sorted(tiers & set(PENDING))]}"


def test_admission_and_the_committed_preflight_queues_agree_host_by_host():
    """Admitted on a host <=> a committed queue for that host runs the tier's pre-flight."""
    admitted, queued = _admitted(), _queued()
    for host in sorted(set(admitted) | set(queued)):
        a, q = admitted.get(host, set()), queued.get(host, set())
        assert a == q, (f"{host}: admitted without a pre-flight queue {sorted(a - q)}; "
                        f"a pre-flight queued for a tier it does not admit {sorted(q - a)}")
    assert queued.get("node1"), "WP-P2 placed the gen-1 pre-flights on node1"


def test_the_committed_preflight_queue_is_the_kits_output():
    """The node1 queue is `tools/v6_arm_queue.py`'s pre-flight-only output: schema 2, one
    400-step pre-flight per admitted tier with the one in-loop read inside it, `needs_gpu = false`
    (the trainer leases the card), a declared duration, and every job's cwd the one checkout."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("_kit_placement", ROOT / "tools" / "v6_arm_queue.py")
    kit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(kit)
    covered: set[str] = set()
    for path in NODE1_PREFLIGHTS:
        q = Q.load_queue(path)
        assert q.schema == 2 and q.host_id == "node1" and q.cuda_visible_devices == "0" and not q.warnings, path
        assert len({j.cwd for j in q.jobs}) == 1, path
        for j in q.jobs:
            inner = list(j.argv[j.argv.index("--") + 1:])
            assert not j.needs_gpu and j.expected_minutes and j.timeout_s >= Q.TIMEOUT_FACTOR * j.expected_minutes * 60
            assert inner[inner.index("--stop-at-step") + 1] == str(kit.PREFLIGHT_STEPS)
            sets = [inner[i + 1] for i, a in enumerate(inner) if a == "--set"]
            assert set(kit.PREFLIGHT_SETS) <= set(sets) and "--resume" not in inner
        covered |= _preflight_tiers(q)
    assert covered == _admitted()["node1"]
