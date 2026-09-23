"""The fleet manifest: what cards exist, on what machines, and whether the host files agree.

WHAT THIS IS NOT. It is not a generator. `config/hosts/<host>.toml` stays hand-written, because
its prose is load-bearing — the `[gpu] index = 0` "and that is not a typo" note on a masked second
card, the glibc argument that licensed Lean on a borrowed box, GAP-RUNS-014's halved pool sizing.
A generator would delete all of it and leave a file that is correct and unreadable. What this does
instead is REFUSE a host file that disagrees with the fleet's own facts.

THE THREE FAILURES IT IS BUILT AGAINST, each of which has already happened:

  1. TWO CARDS OF ONE BOX DISAGREEING ABOUT THEIR SHARED RAM. `ws-rtx5080-bottom.toml` said
     `ram_gb = 125`, `ws-rtx5080-gpu1.toml` said 62, same `data_root`, same physical machine.
     Measured 2026-09-06: 62; the 125 was ws-rtx5080-top's figure copied across. RAM, disk and
     reachability are declared once per `[[machine]]` here, so the disagreement is unexpressible
     rather than merely detected.

  2. THREE NAMESPACES FOR ONE BOX. `ws-rtx4090` is an ssh alias, `jiaming-US-Desktop-Infinite-RS`
     is the hostname (and therefore the host id and the `SCMD_HOST` value), and queue filenames,
     prose and the ship script's default all say the alias. Nothing reconciled them.

  3. A MASKED CARD'S INDEX. Under `CUDA_VISIBLE_DEVICES=1` the second card is the only device the
     process sees, so the host file must say `index = 0`. Writing `index = 1` looks right and
     resolves to a device that does not exist. The manifest records the PHYSICAL index and the
     mask separately, and `check` asserts the pairing.

WHAT `check` DELIBERATELY DOES NOT DO. It does not ssh anywhere and it does not read `$data_root`.
It compares two files in the repo, so it runs in the `unit` tier on any machine, including one
that owns none of these cards. `probe` is the separate, opt-in command that talks to hardware.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tomllib
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

from scmd.common.paths import repo_root

#: Bumped when a reader can no longer make sense of an older manifest. Local to this module, as
#: `scmd.pm.queue.QUEUE_SCHEMA` is: `scmd.common.schemas._SCHEMA_NAMES` is pinned by
#: `tests/fixtures/schemas_golden.json`, and a fleet manifest is not an artifact any gate reads.
FLEET_SCHEMA: Final[int] = 1

#: A figure names its perf class. sm_89 and sm_120 select different kernels; the laptop part is
#: 150 W against the desktop's 450 W and is never interchangeable with it for a throughput claim.
#: Until 2026-09-23 no comparison could cross a class, and R-4 (one card per contrast) was the
#: finer guard. The maintainer then scoped GAP-M7-008 to what it measured — one model at one seed
#: does not reproduce on another card — and ruled that two models evaluated on two cards may be
#: compared; the class is what a write-up states beside such a delta.
PERF_CLASSES: Final[frozenset[str]] = frozenset({"ada-24g", "ada-laptop-16g", "blackwell-16g"})

#: Host-file fields the manifest is authoritative for. Each is `(fleet attr, host TOML path)`.
#: A field NOT listed here is the host file's own business — pools, prefixes, timeouts, prose.
_CARD_CHECKS: Final[tuple[tuple[str, str], ...]] = (
    ("gpu_name", "gpu.name"),
    ("vram_gb", "gpu.vram_gb"),
    ("lock_path", "gpu.lock_path"),
    ("dashboard_port", "dashboard.port"),
)
_MACHINE_CHECKS: Final[tuple[tuple[str, str], ...]] = (
    ("role", "host.role"),
    ("ram_gb", "host.ram_gb"),
    ("data_root", "paths.data_root"),
)

FLEET_PATH: Final[str] = "config/fleet.toml"
HOSTS_DIR: Final[str] = "config/hosts"


class FleetError(ValueError):
    """The manifest is malformed, or a host file contradicts it.

    Raised rather than warned. A fleet whose manifest is wrong places work on the wrong card and
    attributes its numbers to a card that did not make them.
    """


@dataclass(frozen=True)
class Card:
    """One GPU. The unit of placement, of leasing, and of the `SCMD_HOST` selection."""

    host_id: str
    machine: str
    #: PHYSICAL index, as `nvidia-smi` reports it. NOT what the host TOML's `[gpu] index` says
    #: when a mask is in play — see the module docstring.
    gpu_index: int
    #: The `CUDA_VISIBLE_DEVICES` value this card is selected with; "" means unmasked.
    cuda_visible_devices: str
    perf_class: str
    gpu_name: str
    gpu_uuid: str
    vram_gb: float
    lock_path: str
    dashboard_port: int

    @property
    def masked(self) -> bool:
        return bool(self.cuda_visible_devices)

    def env(self) -> dict[str, str]:
        """The environment that selects this card. The whole of how a card is chosen."""
        env = {"SCMD_HOST": self.host_id}
        if self.masked:
            env["CUDA_VISIBLE_DEVICES"] = self.cuda_visible_devices
        return env

    def launch_prefix(self) -> str:
        """The `env ...` prefix a supervisor must be started with, for a queue-file header."""
        return " ".join(f"{k}={v}" for k, v in self.env().items())


@dataclass(frozen=True)
class Machine:
    """One physical box. Owns the RAM, the disk and the reachability its cards share."""

    name: str
    hostname: str
    ssh_alias: str
    address: str
    user: str
    role: str
    ram_gb: float
    disk_avail_tb: float
    data_root: str
    repo_dir: str
    remote_python: str
    git_origin: str
    lean: bool
    provisioned: bool
    hub: bool
    cards: tuple[Card, ...] = ()

    @property
    def is_remote(self) -> bool:
        return not self.hub


@dataclass(frozen=True)
class Fleet:
    machines: tuple[Machine, ...]
    #: MEASURED cross-card agreement, per metric and perf class, as a person chose to record it
    #: from `tools/measure/xcard_control.py`: `[{"metric": ..., "perf_class": ..., "evidence": ...}]`.
    #: This was R-5, the PERMISSION to split a campaign across cards, until the maintainer's
    #: 2026-09-23 decision made evaluation need none. Evidence now, not permission.
    fanout_ok: tuple[Mapping[str, Any], ...] = ()
    source: Path | None = None
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False)

    # ── lookups ─────────────────────────────────────────────────────────────────────────────────
    @property
    def cards(self) -> tuple[Card, ...]:
        return tuple(c for m in self.machines for c in m.cards)

    def machine(self, name: str) -> Machine:
        for m in self.machines:
            if m.name == name:
                return m
        raise FleetError(f"unknown machine {name!r}; known: {[m.name for m in self.machines]}")

    def card(self, host_id: str) -> Card:
        for c in self.cards:
            if c.host_id == host_id:
                return c
        raise FleetError(f"unknown host id {host_id!r}; known: {[c.host_id for c in self.cards]}")

    def machine_of(self, host_id: str) -> Machine:
        return self.machine(self.card(host_id).machine)

    @property
    def hub(self) -> Machine:
        for m in self.machines:
            if m.hub:
                return m
        raise FleetError("no machine declares `hub = true`")

    def provisioned_cards(self) -> tuple[Card, ...]:
        return tuple(c for c in self.cards if self.machine(c.machine).provisioned)

    def cards_in_class(self, perf_class: str) -> tuple[Card, ...]:
        return tuple(c for c in self.cards if c.perf_class == perf_class)

    def lean_cards(self) -> tuple[Card, ...]:
        """Cards that can VERIFY. A pass@k campaign DRAWS on any GPU host and verifies on one of
        these; until 2026-09-23 this said a pass@k campaign "may be placed nowhere else"."""
        return tuple(c for c in self.provisioned_cards() if self.machine(c.machine).lean)


# ── parsing ─────────────────────────────────────────────────────────────────────────────────────
def _req(d: Mapping[str, Any], key: str, where: str) -> Any:
    if key not in d:
        raise FleetError(f"{where}: missing required key {key!r}")
    return d[key]


def _parse_card(raw: Mapping[str, Any], machine: str, idx: int) -> Card:
    where = f"[[machine.card]] #{idx} of {machine!r}"
    unknown = set(raw) - {
        "host_id", "gpu_index", "cuda_visible_devices", "perf_class", "gpu_name",
        "gpu_uuid", "vram_gb", "lock_path", "dashboard_port",
    }
    if unknown:
        # A typo'd key is silently ignored by every best-effort parser, and a typo'd `perf_class`
        # is a card that pairs with anything.
        raise FleetError(f"{where}: unknown key(s) {sorted(unknown)}")
    perf_class = str(_req(raw, "perf_class", where))
    if perf_class not in PERF_CLASSES:
        raise FleetError(
            f"{where}: perf_class {perf_class!r} is not one of {sorted(PERF_CLASSES)}. "
            "Adding a class is a deliberate edit: it declares that two cards are comparable."
        )
    return Card(
        host_id=str(_req(raw, "host_id", where)),
        machine=machine,
        gpu_index=int(_req(raw, "gpu_index", where)),
        cuda_visible_devices=str(raw.get("cuda_visible_devices", "")),
        perf_class=perf_class,
        gpu_name=str(_req(raw, "gpu_name", where)),
        gpu_uuid=str(raw.get("gpu_uuid", "")),
        vram_gb=float(_req(raw, "vram_gb", where)),
        lock_path=str(_req(raw, "lock_path", where)),
        dashboard_port=int(_req(raw, "dashboard_port", where)),
    )


def _parse_machine(raw: Mapping[str, Any], idx: int) -> Machine:
    name = str(raw.get("name", f"#{idx}"))
    where = f"[[machine]] {name!r}"
    unknown = set(raw) - {
        "name", "hub", "address", "ssh_alias", "hostname", "user", "role", "ram_gb",
        "disk_avail_tb", "data_root", "repo_dir", "remote_python", "git_origin", "lean",
        "provisioned", "card",
    }
    if unknown:
        raise FleetError(f"{where}: unknown key(s) {sorted(unknown)}")
    cards = tuple(
        _parse_card(c, name, i) for i, c in enumerate(raw.get("card", []))
    )
    if not cards:
        raise FleetError(f"{where}: declares no [[machine.card]]. A machine with no card is not "
                         "fleet capacity and should be deleted rather than left as a stub.")
    return Machine(
        name=name,
        hostname=str(_req(raw, "hostname", where)),
        ssh_alias=str(raw.get("ssh_alias", "")),
        address=str(raw.get("address", "")),
        user=str(_req(raw, "user", where)),
        role=str(_req(raw, "role", where)),
        ram_gb=float(_req(raw, "ram_gb", where)),
        disk_avail_tb=float(raw.get("disk_avail_tb", 0.0)),
        data_root=str(_req(raw, "data_root", where)),
        repo_dir=str(raw.get("repo_dir", "")),
        remote_python=str(raw.get("remote_python", "")),
        git_origin=str(raw.get("git_origin", "")),
        lean=bool(raw.get("lean", False)),
        provisioned=bool(raw.get("provisioned", False)),
        hub=bool(raw.get("hub", False)),
        cards=cards,
    )


def load_fleet(path: str | Path | None = None) -> Fleet:
    """Parse and structurally validate the manifest. Refuses rather than repairs."""
    p = Path(path) if path is not None else repo_root() / FLEET_PATH
    if not p.is_file():
        raise FleetError(f"no fleet manifest at {p}")
    raw = tomllib.loads(p.read_text(encoding="utf-8"))

    found = raw.get("schema")
    if found != FLEET_SCHEMA:
        raise FleetError(
            f"{p}: fleet schema v{found!r} but this build implements v{FLEET_SCHEMA}. "
            "Readers refuse unknown versions by design — there is no best-effort path."
        )

    machines = tuple(_parse_machine(m, i) for i, m in enumerate(raw.get("machine", [])))
    if not machines:
        raise FleetError(f"{p}: no [[machine]] blocks")

    fleet = Fleet(
        machines=machines,
        fanout_ok=tuple(raw.get("fanout", {}).get("ok", [])),
        source=p,
        raw=raw,
    )
    _check_manifest(fleet, p)
    return fleet


def _check_manifest(fleet: Fleet, p: Path) -> None:
    """Invariants internal to the manifest. Every one of these is a real failure mode."""
    hubs = [m.name for m in fleet.machines if m.hub]
    if len(hubs) != 1:
        raise FleetError(
            f"{p}: exactly one machine must declare `hub = true`, found {hubs or 'none'}. "
            "The hub owns the git origin and the ledger; two hubs means two ledgers."
        )

    def _dupes(pairs: Sequence[tuple[str, str]], what: str) -> None:
        seen: dict[str, str] = {}
        for value, owner in pairs:
            if not value:
                continue
            if value in seen:
                raise FleetError(
                    f"{p}: {what} {value!r} is claimed by both {seen[value]!r} and {owner!r}."
                )
            seen[value] = owner

    _dupes([(c.host_id, c.host_id) for c in fleet.cards], "host id")
    _dupes([(c.gpu_uuid, c.host_id) for c in fleet.cards], "GPU uuid")
    _dupes([(m.hostname, m.name) for m in fleet.machines], "hostname")

    for m in fleet.machines:
        # PER MACHINE, NOT FLEET-WIDE, and the first run of this check got that wrong. `flock` is
        # a lock on an inode on ONE box, so `ws-rtx4090` and `ws-rtx5080-bottom` both using
        # `/home/jiaming/scmd/locks/gpu0.lock` is correct — same username, different machines,
        # different filesystems, no contention. What must never repeat WITHIN a machine is two
        # cards on one lock: they would serialise against each other, and a job that believes it
        # holds card 1 would be holding the lease that covers card 0.
        _dupes([(c.lock_path, c.host_id) for c in m.cards], f"lock path on machine {m.name!r}")
        _dupes([(str(c.dashboard_port), c.host_id) for c in m.cards],
               f"dashboard port on machine {m.name!r}")
        for c in m.cards:
            if c.masked and c.cuda_visible_devices != str(c.gpu_index):
                raise FleetError(
                    f"{p}: card {c.host_id!r} declares gpu_index={c.gpu_index} but "
                    f"cuda_visible_devices={c.cuda_visible_devices!r}. The mask must name the "
                    "physical card it exposes, or the record attributes work to the wrong GPU."
                )
            if not c.lock_path.startswith(m.data_root):
                raise FleetError(
                    f"{p}: card {c.host_id!r} locks at {c.lock_path!r}, outside its machine's "
                    f"data_root {m.data_root!r}. A lease outside the box's own tree excludes "
                    "nothing after a re-provision."
                )
        if len(m.cards) > 1 and not any(c.masked for c in m.cards):
            raise FleetError(
                f"{p}: machine {m.name!r} has {len(m.cards)} cards and none is masked. Every card "
                "past the first is selected by CUDA_VISIBLE_DEVICES; without it they all resolve "
                "to device 0 and two trainers land on one card."
            )


# ── the cross-check against config/hosts/*.toml ─────────────────────────────────────────────────
def _dig(d: Mapping[str, Any], dotted: str) -> Any:
    cur: Any = d
    for part in dotted.split("."):
        if not isinstance(cur, Mapping) or part not in cur:
            return None
        cur = cur[part]
    return cur


def _same(a: Any, b: Any) -> bool:
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return float(a) == float(b)
    return str(a) == str(b)


def declares_a_card(path: str | Path) -> bool:
    """Does this host file describe a CARD, or only a Lean world?

    THE FLEET'S MODEL WAS "one host file, one card", and corpus_v5 is the first thing to break it.
    `config/hosts/node1-v5.toml` is node1 — the same machine, the same card — pointed at the
    v4.33.1 Lean world (a second toolchain, a second mathlib revision, a second REPL binary) for
    CPU/REPL extraction. It is selected with `--host node1-v5`, it declares no `[gpu]`, and no
    dispatcher can place GPU work on it because there is no card there to place work on.
    `node1-v3.toml` had the same shape and retired before this manifest existed.

    The predicate is the ABSENCE OF `[gpu]` rather than a name pattern or an allow-list, because
    that is the property that makes the file unschedulable and it is one a reader can check. A
    Lean-world variant that grew a `[gpu]` section would be claiming a card and should be held to
    the bijection again — which this gets right for free.
    """
    raw = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    # AN EPHEMERAL HOST IS NOT A CARD EITHER (2026-09-19). `config/hosts/gcp-*.toml` describe GCP
    # shapes that `scmd.cloud.cli up` creates and `down` deletes; between those two commands the
    # host does not exist, so nothing in the fleet can be scheduled onto it, and a manifest entry
    # would describe hardware the project does not own. They say so in `[host].ephemeral`. The
    # `[gpu]` section stays (a cloud L4 is still a card while it exists) — the property that
    # removes it from the bijection is that it is rented, which is the property the reader checks.
    if bool(raw.get("host", {}).get("ephemeral", False)):
        return False
    return "gpu" in raw


def card_host_files(hosts_dir: str | Path | None = None) -> dict[str, Path]:
    """`{stem: path}` for every host file that claims a card. ONE definition, used by
    `check_hosts` and by the test that asserts the bijection — a second copy is a copy that can
    fall behind, which this module's own manifest/host-file drift is the standing example of."""
    d = Path(hosts_dir) if hosts_dir is not None else repo_root() / HOSTS_DIR
    return {p.stem: p for p in sorted(d.glob("*.toml")) if declares_a_card(p)}


def check_hosts(fleet: Fleet, hosts_dir: str | Path | None = None) -> list[str]:
    """Compare the manifest against every `config/hosts/*.toml`. Returns problems, never raises.

    Returning a LIST rather than raising on the first one is deliberate: a fleet that has drifted
    has usually drifted in several places at once, and fixing them one exception at a time is
    several round trips through a machine that may not be the one at fault.
    """
    d = Path(hosts_dir) if hosts_dir is not None else repo_root() / HOSTS_DIR
    problems: list[str] = []

    # Lean-world variants are excluded: they declare no card, so the card<->host bijection below
    # does not apply to them. See `declares_a_card`.
    on_disk = card_host_files(d)
    expected = {c.host_id: c for c in fleet.provisioned_cards()}

    for host_id in sorted(set(expected) - set(on_disk)):
        problems.append(
            f"{host_id}: declared provisioned in the manifest but {d}/{host_id}.toml is absent. "
            "Either write the host file or set `provisioned = false` on its machine."
        )
    for host_id in sorted(set(on_disk) - set(expected)):
        known = sorted(c.host_id for c in fleet.cards)
        problems.append(
            f"{host_id}: {on_disk[host_id]} exists but no provisioned card claims it. "
            f"Manifest host ids: {known}. An orphan host file is a card nothing will schedule."
        )

    for host_id in sorted(set(expected) & set(on_disk)):
        card = expected[host_id]
        machine = fleet.machine(card.machine)
        path = on_disk[host_id]
        raw = tomllib.loads(path.read_text(encoding="utf-8"))

        declared = _dig(raw, "host.name")
        if declared != host_id:
            problems.append(
                f"{host_id}: [host].name is {declared!r} but the file is {path.name}. "
                "`scmd.common.paths._parse` refuses this too; it is repeated here so the fleet "
                "check fails on the same machine that can fix it."
            )
        for attr, dotted in _MACHINE_CHECKS:
            want, got = getattr(machine, attr), _dig(raw, dotted)
            if got is None or not _same(want, got):
                problems.append(
                    f"{host_id}: {dotted} is {got!r} but the manifest's machine "
                    f"{machine.name!r} declares {attr}={want!r}."
                )
        for attr, dotted in _CARD_CHECKS:
            want, got = getattr(card, attr), _dig(raw, dotted)
            if got is None or not _same(want, got):
                problems.append(
                    f"{host_id}: {dotted} is {got!r} but the manifest declares {attr}={want!r}."
                )
        if bool(_dig(raw, "lean.enabled")) != machine.lean:
            problems.append(
                f"{host_id}: [lean].enabled is {_dig(raw, 'lean.enabled')!r} but the manifest's "
                f"machine {machine.name!r} declares lean={machine.lean}. A card the manifest "
                "thinks can verify, but whose host file disables Lean, takes a pass@k campaign "
                "and fails it hours in."
            )
        # THE MASKED-INDEX PAIRING. Under a mask the host file must say 0, because that is what
        # torch will see; without one it must say the physical index.
        want_index = 0 if card.masked else card.gpu_index
        got_index = _dig(raw, "gpu.index")
        if got_index is None or int(got_index) != want_index:
            why = (
                f"card is masked with CUDA_VISIBLE_DEVICES={card.cuda_visible_devices!r}, so torch "
                "numbers it 0"
                if card.masked
                else "card is unmasked, so the host file must name the physical index"
            )
            problems.append(f"{host_id}: [gpu].index is {got_index!r} but must be {want_index} — {why}.")
    return problems


# ── probe: the only part that talks to hardware ─────────────────────────────────────────────────
def _ssh(machine: Machine, script: str, timeout: float = 25.0) -> tuple[int, str]:
    target = machine.ssh_alias or machine.address
    if not target:
        return 127, "no ssh_alias or address"
    ssh = shutil.which("ssh")
    if ssh is None:
        return 127, "no ssh on PATH"
    try:
        r = subprocess.run(  # noqa: S603 - fixed argv, no shell
            [ssh, "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", target, script],
            capture_output=True, text=True, timeout=timeout, check=False,
        )
    except subprocess.TimeoutExpired:
        return 124, "timeout"
    return r.returncode, (r.stdout or r.stderr).strip()


_PROBE = (
    "hostname; free -g | awk '/^Mem:/{print $2}'; "
    "nvidia-smi --query-gpu=index,name,memory.total,uuid --format=csv,noheader"
)


def probe(fleet: Fleet) -> Iterator[str]:
    """Compare declared hardware against measured. Read-only; allocates nothing on any GPU.

    Not a gate and not run by any test — it needs the network and other people's machines. It is
    what you run when `check` is green and a placement still behaves as if it landed elsewhere.
    """
    for m in fleet.machines:
        if m.hub:
            yield f"{m.name}: hub, skipped (probe from a worker, not from itself)"
            continue
        rc, out = _ssh(m, _PROBE)
        if rc != 0:
            yield f"{m.name}: UNREACHABLE ({out})"
            continue
        lines = [ln for ln in out.splitlines() if ln.strip()]
        if len(lines) < 2:
            yield f"{m.name}: short reply {out!r}"
            continue
        got_host, got_ram, gpus = lines[0], lines[1], lines[2:]
        if got_host != m.hostname:
            yield f"{m.name}: hostname is {got_host!r}, manifest says {m.hostname!r}"
        if abs(float(got_ram) - m.ram_gb) > 2:
            yield f"{m.name}: ram_gb measures {got_ram}, manifest says {m.ram_gb}"
        seen_uuids = {ln.split(",")[3].strip() for ln in gpus if len(ln.split(",")) > 3}
        for c in m.cards:
            if c.gpu_uuid and c.gpu_uuid not in seen_uuids:
                yield f"{m.name}/{c.host_id}: uuid {c.gpu_uuid} not present on the box"
        if len(gpus) != len(m.cards):
            yield f"{m.name}: {len(gpus)} GPU(s) present, manifest declares {len(m.cards)}"
        yield f"{m.name}: probed ({len(gpus)} GPU(s), {got_ram} GB)"


#: One ssh, six lines out. The last two are the pair that killed 24 arms on `ws-rtx5080-top` in
#: fifteen seconds each (2026-09-06): `tokenizers`, which `ShardSource.from_host` needs before the
#: first step, and `lean/env_names_v1.tsv`, which `_name_pool` needs on a Lean-DISABLED host too.
#: `make doctor` now exits non-zero on both — but doctor runs ON the box, and by then the queue is
#: written. Asking here catches it before anything is scheduled.
_STATUS = (
    "cd {repo} 2>/dev/null && git rev-parse --short HEAD 2>/dev/null || echo NO_REPO; "
    "test -x {py} && {py} -c 'import torch,sys;print(torch.__version__,sys.version.split()[0])' "
    "2>/dev/null || echo NO_PY; "
    "ls -d {data}/shards/* 2>/dev/null | xargs -n1 basename 2>/dev/null | tr '\n' ',' ; echo; "
    "test -d {data}/lean/library-v4.31.0 && echo LEAN || echo NO_LEAN; "
    "nvidia-smi --query-compute-apps=used_memory --format=csv,noheader --id={idx} | tr '\n' ' '; "
    "echo; "
    "test -x {py} && {py} -c 'import tokenizers' 2>/dev/null && echo TOK || echo NO_TOK; "
    "test -f {data}/lean/env_names_v1.tsv && echo NAMES || echo NO_NAMES"
)


def _declared_tiers(host_id: str) -> tuple[str, ...]:
    """`tiers_allowed` from the host's own TOML — read LOCALLY, since it is in this repo.

    A machine that declares no tier runs no arm, so the two prerequisites below are diagnostics
    there rather than failures. The rule is about what the host says it may DO.
    """
    p = repo_root() / HOSTS_DIR / f"{host_id}.toml"
    if not p.is_file():
        return ()
    try:
        raw = tomllib.loads(p.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return ()
    return tuple(raw.get("gpu", {}).get("tiers_allowed", ()))


def status(fleet: Fleet) -> Iterator[str]:
    """Is each card READY TO TAKE WORK — the software half, where `probe` is the hardware half.

    A campaign placed on a card whose checkout is 178 commits behind trains the wrong code, and a
    campaign placed on a card whose `$data_root` lacks the shard fails minutes in after the queue
    has already claimed the lease. Both have happened; `HANDOFF.md` §2 records 23 commits of drift
    discovered only because someone went looking. This is the going-and-looking, as one command.

    Read-only, and it allocates nothing on any GPU.
    """
    for m in fleet.machines:
        if not m.provisioned:
            yield f"{m.name}: NOT PROVISIONED — {len(m.cards)} card(s) idle by declaration"
            continue
        if m.hub:
            head = _local_head()
            yield f"{m.name}: hub · HEAD {head} · {len(m.cards)} card(s)"
            continue
        rc, out = _ssh(m, _STATUS.format(repo=m.repo_dir, py=m.remote_python,
                                         data=m.data_root, idx=m.cards[0].gpu_index))
        if rc != 0:
            yield f"{m.name}: UNREACHABLE ({out})"
            continue
        lines = (out.splitlines() + [""] * 7)[:7]
        head, py, shards, lean, busy, tok, names = (ln.strip() for ln in lines)
        shards_n = len([x for x in shards.split(",") if x])
        trains = any(_declared_tiers(c.host_id) for c in m.cards)
        missing = [w for w, got in (("tokenizers", tok == "TOK"),
                                    ("env_names_v1.tsv", names == "NAMES")) if not got]
        yield (f"{m.name}: HEAD {head} · {py} · {shards_n} shard(s) · {lean} · "
               f"{len(m.cards)} card(s)" + (f" · IN USE [{busy}]" if busy else " · idle"))
        if missing:
            # NOT a warning where the host declares a tier: an arm launched there dies in about
            # fifteen seconds and takes its queue slot with it.
            verb = "CANNOT TRAIN — missing" if trains else "missing (declares no tier)"
            yield f"    {verb}: {', '.join(missing)}"


def _local_head() -> str:
    import subprocess

    try:
        r = subprocess.run(  # noqa: S603 - fixed argv, no shell
            ["git", "rev-parse", "--short", "HEAD"], cwd=repo_root(),
            capture_output=True, text=True, timeout=10, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return "?"
    return r.stdout.strip() or "?"


# ── CLI ─────────────────────────────────────────────────────────────────────────────────────────
def _cmd_show(fleet: Fleet) -> int:
    hub = fleet.hub
    print(f"hub: {hub.name} ({hub.address})  origin {hub.git_origin}")
    print(f"{'host_id':<32} {'machine':<20} {'class':<15} {'vram':>5} {'lean':>5} {'prov':>5}  select")
    for m in fleet.machines:
        for c in m.cards:
            print(
                f"{c.host_id:<32} {m.name:<20} {c.perf_class:<15} {c.vram_gb:>5.0f} "
                f"{str(m.lean):>5} {str(m.provisioned):>5}  {c.launch_prefix()}"
            )
    n_prov = len(fleet.provisioned_cards())
    print(f"\n{len(fleet.cards)} card(s) on {len(fleet.machines)} machine(s); "
          f"{n_prov} provisioned, {len(fleet.cards) - n_prov} not.")
    print(f"lean-capable (may verify): {[c.host_id for c in fleet.lean_cards()]}")
    print("cross-card: evaluation may split across cards — seeds of one model, and two models at "
          "one seed (maintainer, 2026-09-23). One model at one seed re-derives on its own card.")
    for e in fleet.fanout_ok:
        print(f"  measured agreement: {e.get('metric')} on {e.get('perf_class')} "
              f"({e.get('evidence')})")
    return 0


def _cmd_check(fleet: Fleet) -> int:
    problems = check_hosts(fleet)
    if not problems:
        print(f"fleet check: OK — {len(fleet.provisioned_cards())} provisioned card(s) agree "
              f"with {FLEET_PATH}")
        return 0
    print(f"fleet check: {len(problems)} problem(s)", file=sys.stderr)
    for p in problems:
        print(f"  - {p}", file=sys.stderr)
    return 1


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="python -m scmd.bench.fleet",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--fleet", default="", help=f"manifest path (default {FLEET_PATH})")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("show", help="the fleet as the dispatcher sees it")
    sub.add_parser("check", help="host TOMLs against the manifest; non-zero on any disagreement")
    sub.add_parser("probe", help="ssh each machine and compare declared vs measured hardware")
    sub.add_parser("status", help="is each card ready to take work — checkout, env, shards, Lean")
    return ap


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    fleet = load_fleet(args.fleet or None)
    if args.cmd == "show":
        return _cmd_show(fleet)
    if args.cmd == "check":
        return _cmd_check(fleet)
    for line in (status(fleet) if args.cmd == "status" else probe(fleet)):
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
