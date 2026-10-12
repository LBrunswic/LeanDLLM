"""The fleet manifest — what must be refused in the repo rather than discovered on a borrowed box.

Every refusal here is a failure mode this fleet has already produced or is one edit away from:
two cards of one machine disagreeing about the RAM they share, a masked card whose host file names
an index that does not exist under its own mask, and an orphan host file for a card nothing
schedules. (A fourth — a metric fanned out across cards before a control said it could be — was
withdrawn on 2026-09-23: the maintainer ruled that evaluation may split across cards.)

These tests ssh nowhere and read no `$data_root`. They compare two files in the repo, so they run
in the `unit` tier on a machine that owns none of these cards — which is the point: the check must
fail on the box that can fix it, not on the one that is about to run the work.
"""

from __future__ import annotations

import tomllib

import pytest

from scmd.bench.fleet import (
    FLEET_SCHEMA,
    card_host_files,
    declares_a_card,
    PERF_CLASSES,
    Fleet,
    FleetError,
    check_hosts,
    load_fleet,
)
from scmd.common.paths import repo_root

# ── the committed manifest itself ───────────────────────────────────────────────────────────────


@pytest.fixture(scope="module")
def fleet() -> Fleet:
    return load_fleet()


def test_the_committed_manifest_parses_and_declares_the_hardware_that_exists(fleet: Fleet):
    """9 GPUs on 6 machines: the 7 surveyed 2026-09-06, plus `ws-rtx5080-third`'s two, surveyed by
    the orchestrator on 2026-09-21 (both empty RTX 5080s, driver 580.126.09). `ws-rtx5080-bottom`
    stays in the count although it is retired — it is declared, not scheduled. A card added without
    a survey is a card the dispatcher will place work on and the network will not find."""
    assert len(fleet.machines) == 6
    assert len(fleet.cards) == 9
    assert {c.perf_class for c in fleet.cards} <= PERF_CLASSES


def test_the_committed_host_files_agree_with_the_committed_manifest(fleet: Fleet):
    """The regression test for the whole idea. `ws-rtx5080-bottom.toml` said `ram_gb = 125` while
    its own [lean] prose and its same-box sibling both said 62; `free -g` measures 62."""
    problems = check_hosts(fleet)
    assert problems == [], "fleet drift:\n  " + "\n  ".join(problems)


def test_exactly_one_machine_is_the_hub(fleet: Fleet):
    """The hub owns the git origin and the ledger. Two hubs is two ledgers, silently."""
    assert sum(m.hub for m in fleet.machines) == 1
    assert fleet.hub.name == "node1"


def test_every_provisioned_card_has_a_host_file_and_every_host_file_has_a_card(fleet: Fleet):
    """The bijection is over host files that CLAIM A CARD, which is not every host file.

    `config/hosts/node1-v5.toml` is node1's card pointed at the v4.33.1 Lean world for corpus_v5's
    CPU/REPL extraction — a second toolchain, not a second GPU. It declares no `[gpu]` and nothing
    can schedule onto it; `node1-v3.toml` had the same shape and retired before this manifest
    existed. `declares_a_card` is the predicate and it is the absence of `[gpu]` rather than a
    name, so a variant that grew a card would be held to the bijection again.
    """
    assert {c.host_id for c in fleet.provisioned_cards()} == set(card_host_files())


def test_a_lean_world_variant_is_not_mistaken_for_a_card_and_a_card_is_not_mistaken_for_one():
    """The predicate, asserted in both directions — a rule that only ever says yes is not a rule."""
    hosts = repo_root() / "config" / "hosts"
    assert not declares_a_card(hosts / "node1-v5.toml"), "node1-v5 declares no [gpu] and is not a card"
    for cloud in ("gcp-cpu", "gcp-lean", "gcp-l4"):
        assert not declares_a_card(hosts / f"{cloud}.toml"), (
            f"{cloud} is `[host].ephemeral` — created by `scmd.cloud.cli up`, deleted by `down` — "
            "and is not a fleet card whatever its [gpu] says")
    assert declares_a_card(hosts / "node1.toml"), "node1 declares [gpu] and IS a card"
    assert "node1-v5" not in card_host_files()
    assert "node1" in card_host_files()


def test_every_card_in_the_manifest_is_provisioned(fleet: Fleet):
    """THE PREDECESSOR OF THIS TEST IS WHY IT READS THIS WAY, and the change is the point.

    It was `test_the_two_unprovisioned_cards_are_the_free_capacity`, asserting exactly
    `["ws-rtx5080-top", "ws-rtx5080-top-gpu1"]` — written when that box had miniconda3 with zero
    envs, no repo, no `data_root` and no Lean, and declared in the manifest so the dispatcher would
    report it as capacity we were NOT using rather than omit it so nobody asked. It did its job:
    provisioning the box on 2026-09-06 turned it RED, which is how a state change is supposed to
    reach the tests that describe the old state.

    What replaced it is the assertion that survives the next provisioning too. Both top cards now
    carry torch 2.11.0+cu128 on sm_120, the repo, three shards, and a clean `scmd doctor`, so the
    fleet is seven cards and seven host files with nothing held back. If a machine is ever added
    unprovisioned this goes red and its author decides which of the two facts to change — which is
    the same service the old test gave, without pinning the answer to one afternoon's inventory.
    """
    unprov = [c.host_id for c in fleet.cards if c not in fleet.provisioned_cards()]
    # UPDATED 2026-09-21, deliberately, in the commits that introduced these states — which is what
    # the message below asks for.
    #   ws-rtx5080-bottom — RETIRED by the maintainer ("Bottom should not be used anymore, jiaming
    #     takes over on it") after seven reboots that day and two foreign GPU tenants (X-042).
    #     Declared, never again scheduled.
    #   ws-rtx5080-third  — its replacement. Unprovisioned for one commit (66b3966), then flipped
    #     once tools/setup_ws5080_third.sh ran green on the box: 5 provisioned cards became 7.
    assert unprov == ["ws-rtx5080-bottom", "ws-rtx5080-gpu1"], (
        f"{unprov} are declared in the manifest but not provisioned. That is a legitimate state — "
        "it is how idle capacity gets reported instead of forgotten — but it must be a deliberate "
        "one, so update this test in the commit that introduces it.")
    assert len(fleet.provisioned_cards()) == 7


def test_only_lean_capable_cards_are_offered_for_verification(fleet: Fleet):
    """`ws-rtx4090` carries `env_names_v1.tsv` and no mathlib, so it cannot verify. A pass@k
    campaign placed there fails hours in, after the sampling has already been paid for."""
    lean = {c.host_id for c in fleet.lean_cards()}
    assert "jiaming-US-Desktop-Infinite-RS" not in lean
    assert "node1" in lean
    # bottom carried a full Lean install (acceptance ladder R0-R6 green 2026-08-28) and is RETIRED,
    # so it may no longer be offered for verification however capable it is. Retirement removes
    # capacity: after 2026-09-21 only node1 and hyperlolipop can verify.
    assert not ({"ws-rtx5080-bottom", "ws-rtx5080-gpu1"} & lean)


def test_a_masked_card_selects_itself_with_both_variables(fleet: Fleet):
    """The whole of how a card is chosen: `SCMD_HOST` picks the TOML, `CUDA_VISIBLE_DEVICES`
    picks the silicon. A launch line missing the second runs card 1's queue on card 0."""
    gpu1 = fleet.card("ws-rtx5080-gpu1")
    assert gpu1.env() == {"SCMD_HOST": "ws-rtx5080-gpu1", "CUDA_VISIBLE_DEVICES": "1"}
    assert fleet.card("node1").env() == {"SCMD_HOST": "node1"}


def test_a_recorded_cross_card_agreement_names_its_class_and_its_artifact(fleet: Fleet):
    """`[fanout] ok` was R-5, the permission to split a campaign across cards, refused by default.
    The maintainer's 2026-09-23 decision made evaluation need no permission (GAP-M7-008 is about
    one model at one seed), so the list survives only as MEASURED agreement — and an entry that
    names no class or no artifact is an assertion wearing a measurement's key."""
    for e in fleet.fanout_ok:
        assert e.get("perf_class") in PERF_CLASSES, e
        assert e.get("metric") and e.get("evidence"), e


def test_cards_on_one_machine_cannot_disagree_about_shared_ram(fleet: Fleet):
    """Structural, not checked: RAM is declared once per [[machine]]. This asserts the shape has
    not been refactored back into per-card fields."""
    bottom = fleet.machine("ws-rtx5080-bottom")
    assert len(bottom.cards) == 2
    assert bottom.ram_gb == 62
    raw = tomllib.loads((repo_root() / "config" / "fleet.toml").read_text(encoding="utf-8"))
    for m in raw["machine"]:
        for card in m["card"]:
            assert "ram_gb" not in card, "RAM belongs to the machine, not the card"


# ── refusals, against synthetic manifests ───────────────────────────────────────────────────────

_MIN = """
schema = {schema}

[[machine]]
name = "box"
hub = true
hostname = "box"
user = "u"
role = "train"
ram_gb = 64
data_root = "/d"
lean = false
provisioned = false
{extra}
  [[machine.card]]
  host_id = "box"
  gpu_index = 0
  cuda_visible_devices = "{cvd0}"
  perf_class = "{pc}"
  gpu_name = "g"
  vram_gb = 16
  lock_path = "{lock0}"
  dashboard_port = 8787
{card2}
"""

_CARD2 = """
  [[machine.card]]
  host_id = "box-gpu1"
  gpu_index = {idx}
  cuda_visible_devices = "{cvd}"
  perf_class = "ada-24g"
  gpu_name = "g"
  vram_gb = 16
  lock_path = "{lock}"
  dashboard_port = {port}
"""


def _write(tmp_path, *, schema=FLEET_SCHEMA, pc="ada-24g", cvd0="", lock0="/d/l0.lock",
           extra="", card2=""):
    p = tmp_path / "fleet.toml"
    p.write_text(_MIN.format(schema=schema, pc=pc, cvd0=cvd0, lock0=lock0, extra=extra,
                             card2=card2), encoding="utf-8")
    return p


def test_a_schema_this_build_does_not_know_is_refused(tmp_path):
    with pytest.raises(FleetError, match="fleet schema"):
        load_fleet(_write(tmp_path, schema=FLEET_SCHEMA + 1))


def test_an_unknown_perf_class_is_refused(tmp_path):
    """A typo'd class is a card that pairs with nothing — or, worse, with itself alone, so a
    two-card contrast silently becomes two one-card runs."""
    with pytest.raises(FleetError, match="perf_class"):
        load_fleet(_write(tmp_path, pc="ada-25g"))


def test_two_cards_of_one_machine_sharing_a_lock_are_refused(tmp_path):
    """They would serialise against each other, and a job that believes it holds card 1 would be
    holding the lease covering card 0."""
    card2 = _CARD2.format(idx=1, cvd="1", lock="/d/l0.lock", port=8788)
    with pytest.raises(FleetError, match="lock path on machine"):
        load_fleet(_write(tmp_path, card2=card2))


def test_the_same_lock_path_on_two_different_machines_is_fine(tmp_path):
    """`flock` locks an inode on one box. `ws-rtx4090` and `ws-rtx5080-bottom` both really do use
    `/home/jiaming/scmd/locks/gpu0.lock` — same username, different machines, no contention. The
    first version of this check was fleet-wide and refused the real fleet."""
    p = tmp_path / "fleet.toml"
    one = _MIN.format(schema=FLEET_SCHEMA, pc="ada-24g", cvd0="", lock0="/d/l0.lock",
                      extra="", card2="")
    two = (one.replace('name = "box"', 'name = "box2"')
              .replace('hostname = "box"', 'hostname = "box2"')
              .replace('host_id = "box"', 'host_id = "box2"')
              .replace("hub = true\n", "")
              # ONE schema key for the file. A second bare `schema = 1` after a table is not a
              # duplicate top-level key in TOML — it lands INSIDE the last table, which here is
              # the second machine's card, and surfaces as "unknown key(s) ['schema']".
              .replace(f"schema = {FLEET_SCHEMA}\n", ""))
    p.write_text(one + two, encoding="utf-8")
    fl = load_fleet(p)
    assert len({c.lock_path for c in fl.cards}) == 1
    assert len(fl.cards) == 2


def test_a_second_card_with_no_mask_is_refused(tmp_path):
    """Without CUDA_VISIBLE_DEVICES both cards resolve to device 0 and two trainers land on one
    GPU — which reads as a thermal problem, not as a scheduling one."""
    card2 = _CARD2.format(idx=1, cvd="", lock="/d/l1.lock", port=8788)
    with pytest.raises(FleetError, match="none is masked"):
        load_fleet(_write(tmp_path, card2=card2))


def test_a_mask_that_does_not_name_its_own_physical_card_is_refused(tmp_path):
    card2 = _CARD2.format(idx=1, cvd="2", lock="/d/l1.lock", port=8788)
    with pytest.raises(FleetError, match="must name the physical card"):
        load_fleet(_write(tmp_path, card2=card2))


def test_a_lock_outside_the_machines_data_root_is_refused(tmp_path):
    """A lease at a path outside the box's own tree excludes nothing after a re-provision —
    `GpuLease.for_host` makes the same refusal one layer down."""
    with pytest.raises(FleetError, match="outside its machine"):
        load_fleet(_write(tmp_path, lock0="/tmp/l0.lock"))


def test_a_typod_key_is_refused_rather_than_ignored(tmp_path):
    with pytest.raises(FleetError, match="unknown key"):
        load_fleet(_write(tmp_path, extra="lean_enabled = true\n"))


def test_a_machine_with_no_card_is_refused(tmp_path):
    p = tmp_path / "fleet.toml"
    p.write_text(
        f'schema = {FLEET_SCHEMA}\n\n[[machine]]\nname = "box"\nhub = true\nhostname = "box"\n'
        'user = "u"\nrole = "train"\nram_gb = 1\ndata_root = "/d"\n',
        encoding="utf-8",
    )
    with pytest.raises(FleetError, match="declares no"):
        load_fleet(p)


def test_zero_hubs_is_refused(tmp_path):
    p = _write(tmp_path)
    p.write_text(p.read_text(encoding="utf-8").replace("hub = true\n", ""), encoding="utf-8")
    with pytest.raises(FleetError, match="hub = true"):
        load_fleet(p)


# ── the host cross-check, against synthetic host dirs ───────────────────────────────────────────

_HOST = """
[host]
name = "box"
role = "train"
ram_gb = 64

[paths]
data_root = "/d"

[lean]
enabled = false

[gpu]
index = {index}
name = "g"
vram_gb = 16
lock_path = "/d/l0.lock"

[dashboard]
port = 8787
"""


def _provisioned(tmp_path):
    p = _write(tmp_path)
    p.write_text(p.read_text(encoding="utf-8").replace("provisioned = false",
                                                       "provisioned = true"), encoding="utf-8")
    return load_fleet(p)


def test_an_unmasked_card_must_name_its_physical_index_in_the_host_file(tmp_path):
    fl = _provisioned(tmp_path)
    hosts = tmp_path / "hosts"
    hosts.mkdir()
    (hosts / "box.toml").write_text(_HOST.format(index=1), encoding="utf-8")
    problems = check_hosts(fl, hosts)
    assert any("[gpu].index" in p for p in problems), problems


def test_an_orphan_host_file_is_reported(tmp_path):
    """A host TOML no card claims is a card nothing will ever schedule — and, historically, the
    shape of `node1-v3.toml` outliving its own retirement condition."""
    fl = _provisioned(tmp_path)
    hosts = tmp_path / "hosts"
    hosts.mkdir()
    (hosts / "box.toml").write_text(_HOST.format(index=0), encoding="utf-8")
    (hosts / "ghost.toml").write_text(_HOST.format(index=0), encoding="utf-8")
    problems = check_hosts(fl, hosts)
    assert any(p.startswith("ghost:") for p in problems), problems


def test_a_provisioned_card_with_no_host_file_is_reported(tmp_path):
    fl = _provisioned(tmp_path)
    hosts = tmp_path / "hosts"
    hosts.mkdir()
    problems = check_hosts(fl, hosts)
    assert any("is absent" in p for p in problems), problems


def test_a_host_file_that_disables_lean_against_the_manifest_is_reported(tmp_path):
    """The failure it prevents costs the sampling, not the check: a pass@k campaign is placed on a
    card the manifest thinks can verify, samples for hours, and then finds no mathlib."""
    p = _write(tmp_path)
    p.write_text(p.read_text(encoding="utf-8")
                 .replace("provisioned = false", "provisioned = true")
                 .replace("lean = false", "lean = true"), encoding="utf-8")
    fl = load_fleet(p)
    hosts = tmp_path / "hosts"
    hosts.mkdir()
    (hosts / "box.toml").write_text(_HOST.format(index=0), encoding="utf-8")
    problems = check_hosts(fl, hosts)
    assert any("[lean].enabled" in p for p in problems), problems
