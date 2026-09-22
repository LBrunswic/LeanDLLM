"""`scmd.cloud` — the invariants that fail SILENTLY if they drift.

The GCP offload has one failure mode worth a test and it is not "the code raises". It is a
provisioning run that *succeeds* while doing the wrong thing, and every case of that comes from two
files disagreeing:

* **`cmd_up` writes instance metadata; `tools/cloud/startup.sh` reads it.** Nothing connects them
  but the spelling of five keys. Rename one on either side and the VM boots, provisions, reports
  READY, and has no Lean library / no TTL / the wrong host config — with no error anywhere, because
  a missing metadata key reads as the empty string and every consumer has a default.
* **A profile names a `host_config`; `config/hosts/` holds the files.** A typo there is an
  instance that comes up and then cannot resolve a single path, an hour after the mistake.

Also asserted: no cloud host claims `role = "train"` (which would let `is_train_host()` gate work
onto a rented box), and every committed machine shape has a price on both the on-demand and the spot
table, because `preflight` prints a cost estimate before creating and an unpriced shape silently
estimates 0.00 — the one number that never makes anyone think twice.

Deliberately offline. This never calls gcloud, never authenticates and never reads the network: it
is a consistency check over four committed files. Unmarked, so it runs in the `unit` tier.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import pytest

from scmd.cloud.gcp import load_cloud_config
from scmd.common.paths import repo_root

STARTUP = repo_root() / "tools" / "cloud" / "startup.sh"
CLI = repo_root() / "scmd" / "cloud" / "cli.py"

#: Every key `cmd_up` puts in `--metadata`. Kept as a literal rather than imported so a rename has
#: to be made in two places on purpose, which is the whole point of the test.
METADATA_KEYS = (
    "scmd-ttl-hours",
    "scmd-bucket",
    "scmd-host-config",
    "scmd-needs-lean",
    "scmd-needs-torch",
)


def test_cloud_config_parses() -> None:
    cfg = load_cloud_config()
    assert cfg.project and cfg.bucket and cfg.zone
    assert cfg.profiles, "no machine profiles committed"


def test_every_metadata_key_the_cli_sets_is_read_by_the_startup_script() -> None:
    cli, startup = CLI.read_text(), STARTUP.read_text()
    for key in METADATA_KEYS:
        assert key in cli, f"{key} is not set by cmd_up — this list has drifted from the CLI"
        # startup.sh reads them via `meta <suffix>`, where the `scmd-` prefix is part of the name.
        assert re.search(rf"meta {re.escape(key)}\b", startup), (
            f"{key} is set by cmd_up but never read by startup.sh. The VM will boot, provision "
            f"and report READY with this setting silently ignored."
        )


def test_no_metadata_key_is_read_that_nothing_sets() -> None:
    """The other direction: a reader with no writer defaults silently, which is worse than an error."""
    read = set(re.findall(r"meta (scmd-[a-z-]+)", STARTUP.read_text()))
    unknown = read - set(METADATA_KEYS)
    assert not unknown, f"startup.sh reads metadata nothing sets: {sorted(unknown)}"


def test_every_profile_names_a_committed_host_config() -> None:
    cfg = load_cloud_config()
    for name, prof in cfg.profiles.items():
        path = repo_root() / "config" / "hosts" / f"{prof.host_config}.toml"
        assert path.is_file(), (
            f"profile {name!r} names host_config {prof.host_config!r}, but "
            f"{path} does not exist. An instance created from it resolves no paths at all."
        )


def test_cloud_host_configs_are_not_train_hosts() -> None:
    """A rented box must never satisfy `is_train_host()`. §2.2/§5.4's figures are node1's by pin."""
    cfg = load_cloud_config()
    for name, prof in cfg.profiles.items():
        raw = tomllib.loads(
            (repo_root() / "config" / "hosts" / f"{prof.host_config}.toml").read_text())
        assert raw["host"]["role"] != "train", (
            f"{prof.host_config}.toml claims role='train'; profile {name!r} would then let work "
            "gated on is_train_host() run on a cloud VM."
        )


def test_every_profile_shape_is_priced_on_both_tables() -> None:
    cfg = load_cloud_config()
    for name, prof in cfg.profiles.items():
        for label, table in (("on_demand", cfg.on_demand), ("spot", cfg.spot)):
            assert prof.machine_type in table, (
                f"profile {name!r} uses {prof.machine_type} which has no {label} price, so "
                "`up` would print an estimate of 0.00 before creating it."
            )
        assert prof.disk_type in cfg.storage, f"{prof.disk_type} has no storage price"


def test_ttl_defaults_are_inside_their_own_bound() -> None:
    cfg = load_cloud_config()
    assert 0 < cfg.default_ttl_hours <= cfg.max_ttl_hours
    assert cfg.max_live_instances >= 1


def test_startup_arms_the_shutdown_before_anything_that_can_fail() -> None:
    """The TTL halt must precede apt/conda/downloads — see doc/gcloud-ops.md.

    If provisioning dies on an instance whose guard has not been armed, the failure is not "the job
    did not run", it is "an instance bills by the hour until a human notices".
    """
    text = STARTUP.read_text()
    shutdown_at = text.index("shutdown -h")
    for later in ("apt-get update", "Miniforge3", "gsutil -q cp"):
        assert shutdown_at < text.index(later), (
            f"`shutdown -h` is scheduled AFTER {later!r}; a failure in between leaves an "
            "instance with no TTL."
        )


@pytest.mark.parametrize("prof_name", ["l4", "a100"])
def test_gpu_profiles_stay_blocked_until_quota_is_recorded(prof_name: str) -> None:
    """`usable_now` is the committed claim that a shape can be created; quota is the fact.

    This pins the two together: flipping `usable_now` to true is a commit that must also update the
    `[quota]` block that says why it was false.
    """
    cfg = load_cloud_config()
    raw = tomllib.loads(cfg.source.read_text())
    prof = cfg.profiles[prof_name]
    if prof.usable_now:
        assert raw["quota"]["gpus_all_regions"] >= 1, (
            f"profile {prof_name!r} is marked usable_now but [quota].gpus_all_regions is still 0. "
            "Re-measure with `cli doctor` and record it in the same commit."
        )
