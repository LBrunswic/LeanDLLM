"""Host-selected path resolution. Nothing about the *environment* is derived from `__file__`.

THE BUG THIS FILE EXISTS TO PREVENT
───────────────────────────────────
The driver we vendor (`scmd/lean/repl.py`, from `LeanAI/benchmark/lean_repl.py`) derived every
path from `Path(__file__).resolve().parent.parent`:

    _REPO = _HERE.parent ;  _LIBRARY = _REPO / "library" ;  REPL_DIR = _REPO / "deps/tools/repl"

That works in exactly one repo layout. In LeanDLLM there is no sibling `library/` — mathlib lives
in another project's tree on the laptop and in a frozen copy on `/data` on node1, and the two hosts
disagree about every one of these paths. The sibling measurement scripts had the same problem in a
worse form: `final_budget.py` and `train_tok2.py` hardcode an absolute `ROOT` plus an `OUT` pointing
at a scratch directory that no longer exists.

THE PRINCIPLE
─────────────
*Anything that can change a measurement is a committed file whose sha256 is recorded in the run
row. Environment variables may only select which file.* So there are exactly two env vars in the
whole repo — `SCMD_HOST` and `SCMD_CONFIG_DIR` — and both only choose a TOML to read.

Resolution order, with NO silent default. An unknown host is a hard error that lists what it looked
for, because the alternative is a fallback that quietly points at the wrong mathlib:

    $SCMD_CONFIG_DIR/hosts/$SCMD_HOST.toml
    <repo>/config/hosts/$SCMD_HOST.toml
    <repo>/config/hosts/$(socket.gethostname()).toml
    -> HostConfigMissing

Note the one legitimate use of `__file__`: locating the *repo* (this module is in it, so that is
sound and host-independent). Locating the *data* is what must never work that way.

Validation reports EVERY failure at once. Being told "mathlib_root does not exist" three times in
a row, once per fix-and-rerun cycle, is the standard way a first-run setup wastes an afternoon.
"""

from __future__ import annotations

import json
import os
import socket
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final, Mapping

ENV_HOST: Final[str] = "SCMD_HOST"
ENV_CONFIG_DIR: Final[str] = "SCMD_CONFIG_DIR"


class HostConfigMissing(FileNotFoundError):
    """No host TOML for this machine. Lists every path tried, so the fix is obvious."""


class PathValidationError(RuntimeError):
    """One or more configured paths are absent, of the wrong kind, or not writable.

    Aggregates every failure into one message on purpose — see the module docstring.
    """


def repo_root() -> Path:
    """The repository root. `__file__`-derived, which is sound: this module lives in the repo."""
    return Path(__file__).resolve().parent.parent.parent


def host_name() -> str:
    """`$SCMD_HOST` if set, else the machine's hostname.

    The override exists for tests (which point at `tests/fixtures/config`) and for running node1's
    configuration on another box deliberately. It is never used to paper over a missing TOML.
    """
    return os.environ.get(ENV_HOST) or socket.gethostname()


def _config_dirs() -> list[Path]:
    dirs: list[Path] = []
    if (override := os.environ.get(ENV_CONFIG_DIR)):
        dirs.append(Path(override))
    dirs.append(repo_root() / "config")
    return dirs


@dataclass(frozen=True)
class CorpusSource:
    """One library the corpus is extracted FROM, pinned to one revision at one toolchain.

    corpus_v2 had exactly one of these and it was not a data structure — it was the scalar
    `mathlib_root` plus the string `"Mathlib"` hardcoded in three modules. This type is what makes
    "which library did this declaration come from" a question the pipeline can answer.

    WHY EACH SOURCE CARRIES ITS OWN `library_root` AND `toolchain`
    ─────────────────────────────────────────────────────────────
    Because lake resolves exactly ONE mathlib per workspace and has no version solver. That
    constraint binds a project that builds proofs against several libraries at once; it does not
    bind extraction, which only READS — `ReplSession.run_file` hands the REPL an absolute source
    path, the file supplies its own imports, and `LEAN_PATH` comes from `lake env printenv` in
    whatever workspace this source names. So each source gets its own workspace at its own pin and
    the merge happens on the extracted data, with no porting anywhere.

    `premise_prefixes` is the part that fails silently if it is wrong. A module prefix listed here
    makes that source's declarations candidate PREMISES (they may occupy one of K=64 `BASE` slots);
    anything not listed by ANY configured source is ambient theory `A` — free, never in `BASE`,
    never an error. Adding a source therefore MOVES THE AMBIENT BOUNDARY for every other source
    too, which is why `AMBIENT_VERSION` is folded into `corpus_id`: a lemma that was free becoming
    a required premise is a different task, not a bigger corpus.
    """

    #: Package name. Also the `library` field on every record this source produces.
    name: str
    #: The lake workspace holding `lean-toolchain` + `lake-manifest.json`. `LEAN_PATH` is asked of
    #: lake here, never assembled.
    library_root: Path
    #: The package root — `<workspace>/.lake/packages/<pkg>` for a dependency, or the workspace
    #: itself for a first-party library. NOT the module tree; see `subdir`.
    package_root: Path
    #: The module tree under `package_root`. mathlib's is `Mathlib`, so its files live at
    #: `package_root/Mathlib/**/*.lean` and `Archive/` and `Counterexamples/` are excluded by it.
    subdir: str
    #: git revision of `package_root`, asserted at pool start.
    rev: str
    #: e.g. `leanprover/lean4:v4.31.0`.
    toolchain: str
    #: Module prefixes whose declarations are candidate premises. Empty means "derive from
    #: `subdir`", which is the right answer for every library that names its module tree after
    #: itself — i.e. all of them, by lake convention.
    premise_prefixes: tuple[str, ...] = ()
    #: Subtrees and files of THIS source that never enter the corpus, as paths relative to
    #: `package_root` — i.e. carrying the module-tree prefix, `LeanBridge/ForMathlib/...` and not
    #: `ForMathlib/...`. A trailing `/` means "this directory and everything under it"; anything
    #: else is one file.
    #:
    #: WHY THIS IS CONFIG AND NOT A TABLE IN `scmd/lean/corpus.py`. The generated-content screen of
    #: 2026-08-12 read all 57 acquired sources and found four exclusion entries — two
    #: machine-generated subtrees and two single-file tables — across three repos
    #: (`config/sources/generated-subtrees.json`). A hardcoded table would make "which subtrees are
    #: excluded" a property of the extractor rather than of the acquisition, so a corpus built from
    #: a different source list could not state its own exclusions — the same provenance argument
    #: that put `library` and `pin` on every record.
    exclude_paths: tuple[str, ...] = ()
    #: Opt-in to the degenerate-proof screen: reject a declaration whose whole proof is one trivial
    #: closer (`scmd.lean.corpus.is_degenerate_proof`). DEFAULTS OFF, AND THE DEFAULT IS THE POINT.
    #:
    #: corpus_v2 was extracted with no such screen, and `[S20]`'s stop clause gates on
    #: `9831f3a0501bc66a` still re-deriving; turning this on for mathlib would delete rows from that
    #: corpus and move the id. The boundary widening is deliberately the ONE variable of the
    #: corpus_v3 freeze, so a new source opts in and mathlib cannot — `_parse_sources` REFUSES the
    #: flag on the source that carries the mathlib scalars rather than trusting the default.
    #:
    #: Measured motivation, hawkrobe/linglib: roughly a THIRD of its lexical theorem/lemma
    #: declarations are proved by a single token, across thousands of DISTINCT statements, so
    #: near-duplicate filtering cannot reach them — each is a (statement, no premises, trivial
    #: proof) triple, which teaches selection over `BASE` nothing. THE RATE IS CHUNKER-SENSITIVE
    #: and is stated as a range on purpose: 0.2950 (8,955/30,361) end-anchored, 0.3642
    #: (11,050/30,344) keyword-bounded, both 2026-08-13; see GAP-M2-016 in `reports/gaps/S21.json`
    #: for the two methods. A 2026-08-12 draft's 37.2% (6,463 + ~5,579 over 32,599) re-derived
    #: under no documented chunker and is WITHDRAWN — do not restate it. The operational number is
    #: neither: `RunStats.filters` reports the per-closer drops the screen actually made.
    #:
    #: WHAT THE FLAG NOW MEANS (narrowed 2026-08-13): the DEFAULT screen removes only the closers
    #: that linglib measurement covered — `by decide`, `by decide +kernel`, `by native_decide`, and
    #: term-mode `:= rfl` (re-measured from the pinned checkout: 5,790 same-line). The wide set
    #: (`simp`, `norm_num`, `omega`, `trivial`, tactic `rfl`) is `degenerate_closers` below.
    drop_degenerate_proofs: bool = False
    #: EXPLICIT per-source widening of the degenerate screen, from
    #: `scmd.lean.corpus.DEGENERATE_CLOSERS_OPT_IN` (`rfl`, `simp`, `norm_num`, `omega`,
    #: `trivial`). Requires `drop_degenerate_proofs = true` — closers on a source whose screen is
    #: off are refused at load, because a configured screen that silently does not run is the S16
    #: getattr lesson as a config key. Same-line counts across all 68 pinned checkouts
    #: [m] 2026-08-13: `by omega` 1,911, `by simp` 1,202, `by norm_num` 880, `by trivial` 8 — of
    #: which linglib holds only 173 — so these closers delete ORDINARY LEMMAS in an ordinary
    #: mathematics library and are per-source evidence-based decisions, never a cohort default.
    degenerate_closers: tuple[str, ...] = ()
    #: The package's lakefile `leanOptions`, as `set_option` bodies (`"maxHeartbeats 4000000"`).
    #: THE REPL DOES NOT APPLY THEM: it is handed a file path, not a lake target, so every file of a
    #: package whose lakefile sets options elaborates under Lean's defaults. For mathlib that was
    #: S2's 177 non-elaborating files; for FLT (20× heartbeats, 20× synth heartbeats,
    #: `backward.isDefEq.respectTransparency.types false`) it was 19 of the first 79 P2M files on
    #: the 2026-09-13 GCP run — instance-synthesis and `rw` failures on files `lake build` accepts —
    #: and 4 of 4 re-elaborated with zero errors once applied. `scmd.lean.corpus.elaboration_path`
    #: applies them without moving a single line.
    lean_options: tuple[str, ...] = ()

    @property
    def prefixes(self) -> tuple[str, ...]:
        return self.premise_prefixes or (f"{self.subdir}.",)

    @property
    def module_root(self) -> Path:
        return self.package_root / self.subdir


@dataclass(frozen=True)
class LeanConfig:
    """Where Lean, mathlib and the pinned REPL live on this host.

    `enabled=False` means the host genuinely cannot run the Lean tier. That is a *tier-selection*
    fact consumed by `conftest.py`, and it must never silently downgrade a Lean test to a pass —
    see the tier contract in `conftest.py`.

    THE SCALARS BELOW ARE THE ONE-SOURCE CASE AND THEY DO NOT GO AWAY. `sources` is synthesized
    from them when a host TOML declares no `[[lean.sources]]`, so every call site that reads
    `mathlib_root` keeps working and corpus_v2 re-derives byte-identically — which is the property
    `[S20]`'s stop clause gates and the reason this refactor can land inert.
    """

    enabled: bool
    toolchain_bin: Path | None       # ~/.elan/bin — NOT on node1's non-interactive PATH
    library_root: Path | None        # the lake project holding lean-toolchain + lake-manifest.json
    mathlib_root: Path | None        # .../.lake/packages/mathlib
    mathlib_rev: str | None
    toolchain: str | None
    repl_dir: Path | None
    repl_commit: str | None
    repl_import_timeout_s: int = 900
    #: sha256 of the REPL BINARY. `repl_commit` names a source tree, and two binaries can share
    #: one: the v5 REPL is `bbeedf3` plus a toolchain bump, a skeleton build is `bbeedf3` plus a
    #: patch, and a binary shipped without `.git` (the GCP box) reports its revision as `?`, which
    #: `available()` has always let through. When set, a binary with a different digest is refused.
    repl_binary_sha256: str | None = None
    #: Send `"skeleton": true` with every infotree `run_file`: a patched REPL
    #: (`repl-bbeedf3-skeleton.patch`) then emits only the infotree/tactic fields the corpus reads.
    #: Refused at load without `repl_binary_sha256`, so a stock binary can never run under it.
    repl_skeleton: bool = False
    repl_cmd_timeout_s: int = 300
    repl_pool_train: int = 4
    repl_pool_solo: int = 8
    #: Ordered, mathlib first. Never empty on a Lean-enabled host.
    sources: tuple[CorpusSource, ...] = ()

    @property
    def repl_bin(self) -> Path | None:
        return None if self.repl_dir is None else self.repl_dir / ".lake" / "build" / "bin" / "repl"

    @property
    def premise_prefixes(self) -> tuple[str, ...]:
        """The union over configured sources — the premise/ambient boundary, as a SET.

        Global rather than per-source, and that is the correct semantics rather than a shortcut: a
        PFR theorem cites mathlib lemmas, which must be premises for it, so the boundary a row is
        scored against is the union of every configured source. What is genuinely per-source is the
        NAME TABLE (`NameUniverse`) — which constants exist and in which module — because that is
        what differs between two toolchains.
        """
        seen: dict[str, None] = {}
        for s in self.sources:
            for p in s.prefixes:
                seen.setdefault(p, None)
        return tuple(seen)

    def source(self, name: str) -> CorpusSource | None:
        for s in self.sources:
            if s.name == name:
                return s
        return None


@dataclass(frozen=True)
class GpuConfig:
    index: int = 0
    name: str = ""
    vram_gb: float = 0.0
    tiers_allowed: tuple[str, ...] = ()
    lock_path: Path | None = None
    intruder_poll_s: int = 60


@dataclass(frozen=True)
class DbConfig:
    """The denoising-state Postgres, if this host has one. M10.

    `enabled` defaults False and there is NO default host, port or database name, deliberately:
    the whole point of this file is that a host declares what it has, and a fallback DSN would let
    a pass on the wrong machine write into the wrong database and say nothing. A host without a
    `[db]` block has no database, and a selected `db` tier there is a session error rather than a
    silent skip — the same rule the `lean` tier runs under.

    The cluster is NOT on 5432 on node1. Postgres 18 sits on 5434 there (17 is down on 5436), and
    probing the default port answers "no server" in a way that reads exactly like "not installed".
    """

    enabled: bool = False
    host: str = ""
    port: int = 0
    dbname: str = ""
    user: str = ""

    @property
    def dsn(self) -> str:
        """A libpq connection string. No password: the cluster is local and peer/trust-scoped, and
        a password in a repo-read config is a secret in the repo."""
        if not self.enabled:
            raise ValueError(
                "this host declares no [db] block, so it has no denoising-state database. Add one "
                "to config/hosts/<host>.toml, or run the pass on a host that has one.")
        return f"host={self.host} port={self.port} dbname={self.dbname} user={self.user}"


@dataclass(frozen=True)
class HostConfig:
    """The resolved, validated view of one host. Frozen — nothing mutates it after load."""

    name: str
    role: str                        # "train" | "borrowed-gpu" | "rented-gpu" | "dev"
    source: Path                     # which TOML this came from; goes into every report
    data_root: Path
    lean: LeanConfig
    gpu: GpuConfig
    db: DbConfig = field(default_factory=DbConfig)
    cpu_p_cores: str = ""
    cpu_e_cores: str = ""
    ram_gb: float = 0.0
    dashboard_bind: str = "127.0.0.1"
    dashboard_port: int = 8787
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False)

    # ── derived data locations. All under `data_root`, which is OUTSIDE the repo tree on both
    # hosts. That is structural, not conventional: `.gitignore` can be bypassed with `git add -f`,
    # a path that is not under the repo root cannot be committed at all.
    @property
    def corpus_root(self) -> Path:
        return self.data_root / "corpus"

    @property
    def shard_root(self) -> Path:
        return self.data_root / "shards"

    @property
    def cache_root(self) -> Path:
        return self.data_root / "cache"

    @property
    def runs_root(self) -> Path:
        return self.data_root / "runs"

    @property
    def metrics_db(self) -> Path:
        return self.data_root / "metrics.sqlite3"

    @property
    def locks_root(self) -> Path:
        return self.data_root / "locks"

    def run_dir(self, run_id: str) -> Path:
        return self.runs_root / run_id

    def is_train_host(self) -> bool:
        return self.role == "train"

    def is_gpu_host(self) -> bool:
        """May a sustained CUDA job — a pass@k draw, a logit probe — run here without an override?

        node1 and the borrowed desktop cards: yes. A `dev` host: no, and the tools that ask refuse
        CUDA there unless `--force-local-gpu` is passed — the laptop's chassis reboots thermally
        under sustained load and loses the run silently, and a cloud VM carries no claim. An
        allowlist, so a role nobody has classified is refused rather than trusted.

        This was `name == "node1"`, copied into eight tools from 2026-08-09, when the laptop was
        the only other card. Every borrowed card has passed `--force-local-gpu` on every queue
        since, so the refusal was guarding the wrong machines and teaching readers that sampling
        is node1's (maintainer decision 2026-09-23: the 4090 takes evaluation work).

        It decides where a job may RUN, not what its number may CLAIM: throughput, MFU and peak
        VRAM stay `gpu24`, node1-only. Where a sampled number may be compared is `doc/fleet.md` §3.

        `rented-gpu` (the maintainer, 2026-11-01: gen-1 draws on rented RTX 4090s): an EPHEMERAL card
        (`[host].ephemeral`, never in config/fleet.toml) selected by `SCMD_HOST`, since its hostname
        is a container id nobody can list in advance. v5e-draw admits it only with a passing
        admission record from the same boot (`scmd.eval.admission`).
        """
        return self.role in ("train", "borrowed-gpu", "rented-gpu")


def _as_path(v: Any, base: Path) -> Path:
    p = Path(str(v)).expanduser()
    return p if p.is_absolute() else (base / p)


def load_host_config(name: str | None = None) -> HostConfig:
    """Read, parse and shallow-validate this host's TOML. Does NOT touch the filesystem paths.

    Separated from `validate()` deliberately: a report generator or a `--help` needs the resolved
    table without requiring that `/data` be mounted.
    """
    host = name or host_name()
    tried: list[Path] = []
    for d in _config_dirs():
        candidate = d / "hosts" / f"{host}.toml"
        tried.append(candidate)
        if candidate.is_file():
            return _parse(candidate, host)
    raise HostConfigMissing(
        f"no host config for {host!r}. Tried:\n" + "\n".join(f"  {p}" for p in tried)
        + f"\nSet ${ENV_HOST} to an existing host, or add config/hosts/{host}.toml. "
        "There is no default on purpose: a fallback would silently point at the wrong mathlib."
    )


#: mathlib's module tree, and the reason it is a constant here rather than a default in three
#: modules: `scmd/lean/corpus.py`, `scmd/tok/split.py` and `scmd/data/splits.py` each carried their
#: own copy of the literal `"Mathlib"`. The duplication between the first two is DELIBERATE and
#: stays (glob order is not rglob order and the two enumerations must not converge by accident);
#: what was wrong was that each also decided WHICH LIBRARY, which is this file's job.
MATHLIB_SUBDIR: Final[str] = "Mathlib"


def read_lake_manifest(library_root: str | Path) -> dict[str, str]:
    """`{package_name: revision}` from a lake workspace's `lake-manifest.json`.

    THE WORKSPACE ALREADY KNOWS WHAT IT CONTAINS AND NOTHING IN `scmd/` HAS EVER ASKED IT. The
    package set was a hand-written six-tuple in `scmd/lean/extract.py` — `Mathlib, Batteries, Std,
    Aesop, Qq, Plausible` — while the pinned workspace on node1 resolves TEN packages, so `SLT`,
    `Cli`, `ProofWidgets`, `ImportGraph` and `LeanSearchClient` were absent from a list used to turn
    a path into a module name, and a path it could not anchor fell through to a bare filename.

    The manifest is also the authority on REVISIONS, which is what makes a per-source pin checkable
    rather than declared: `[[lean.sources]]` states a rev, this reads the one lake actually resolved,
    and `validate()` can compare them. A missing or unreadable manifest returns `{}` rather than
    raising — a Lean-disabled host has no workspace, and the callers that need a package set say so
    themselves.

    NOTE the manifest names PACKAGES, not module-tree roots, and they differ in case and sometimes
    entirely (`batteries` ships `Batteries/`, `proofwidgets` ships `ProofWidgets/`). So this is not a
    substitute for `CorpusSource.subdir`; it answers "which packages, at which revisions", and the
    directory a package's modules live in is the source list's business.
    """
    mf = Path(library_root) / "lake-manifest.json"
    try:
        doc = json.loads(mf.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    out: dict[str, str] = {}
    for pkg in doc.get("packages", ()):
        name = pkg.get("name")
        if name:
            out[str(name)] = str(pkg.get("rev") or "")
    return out


def _parse_sources(
    path: Path, ln: Mapping[str, Any], home: Path,
    library_root: Path | None, mathlib_root: Path | None,
) -> tuple[CorpusSource, ...]:
    """Read `[[lean.sources]]`, or synthesize the single mathlib source from the scalars.

    THE SYNTHESIS PATH IS WHAT KEEPS corpus_v2 BYTE-IDENTICAL. A host TOML that predates
    multi-library support declares no sources, gets exactly one, and every downstream enumeration
    sees precisely what it saw before — which is the property `[S20]`'s `legacy_corpus_v2_id` row
    asserts rather than argues.

    When sources ARE declared, the first must agree with the scalars. Letting them diverge would
    give the host two answers to "where is mathlib", and the older one would keep winning wherever
    a call site had not been migrated yet — a silent split-brain that would surface as a corpus
    built half from each.
    """
    raw_sources = ln.get("sources")
    if not raw_sources:
        if mathlib_root is None or library_root is None:
            return ()
        return (CorpusSource(
            name="mathlib",
            library_root=library_root,
            package_root=mathlib_root,
            subdir=MATHLIB_SUBDIR,
            rev=str(ln.get("mathlib_rev") or ""),
            toolchain=str(ln.get("toolchain") or ""),
        ),)

    out: list[CorpusSource] = []
    for i, s in enumerate(raw_sources):
        for key in ("name", "package_root", "rev", "toolchain"):
            if key not in s:
                raise ValueError(f"{path}: [[lean.sources]][{i}] is missing required key {key!r}")
        lr = _as_path(s["library_root"], home) if "library_root" in s else library_root
        if lr is None:
            raise ValueError(
                f"{path}: [[lean.sources]][{i}] ({s['name']!r}) has no library_root and "
                "[lean].library_root is unset — there is no workspace to ask lake for LEAN_PATH"
            )
        out.append(CorpusSource(
            name=str(s["name"]),
            library_root=lr,
            package_root=_as_path(s["package_root"], home),
            subdir=str(s.get("subdir") or s["name"]),
            rev=str(s["rev"]),
            toolchain=str(s["toolchain"]),
            premise_prefixes=tuple(s.get("premise_prefixes", ())),
            exclude_paths=tuple(str(x) for x in s.get("exclude_paths", ())),
            drop_degenerate_proofs=bool(s.get("drop_degenerate_proofs", False)),
            degenerate_closers=tuple(str(x) for x in s.get("degenerate_closers", ())),
            lean_options=tuple(str(x) for x in s.get("lean_options", ())),
        ))

    names = [s.name for s in out]
    if len(set(names)) != len(names):
        dupes = sorted({n for n in names if names.count(n) > 1})
        raise ValueError(
            f"{path}: [[lean.sources]] declares {dupes} more than once. Source names key the "
            "`library` field on every record and the per-source name table; a duplicate makes "
            "provenance ambiguous in exactly the direction that is unfalsifiable later."
        )
    first = out[0]
    if mathlib_root is not None and first.package_root != mathlib_root:
        raise ValueError(
            f"{path}: [lean].mathlib_root is {mathlib_root} but [[lean.sources]][0] "
            f"({first.name!r}) has package_root {first.package_root}. The first source IS the "
            "scalar; two answers to 'where is mathlib' is a split-brain config."
        )
    if first.rev and ln.get("mathlib_rev") and first.rev != ln["mathlib_rev"]:
        raise ValueError(
            f"{path}: [lean].mathlib_rev is {ln['mathlib_rev']!r} but [[lean.sources]][0] pins "
            f"{first.rev!r}. Same reason."
        )
    if first.drop_degenerate_proofs:
        # THE ASYMMETRY IS ENFORCED, NOT DEFAULTED. The degenerate-proof screen is a corpus_v3
        # decision (2026-08-12) taken for the acquired sources, whose one-token-proof tail teaches
        # selection over `BASE` nothing. Applying it to mathlib would delete rows from corpus_v2 and
        # move `corpus_id` off `9831f3a0501bc66a`, which is exactly the artifact `[S20]`'s
        # `legacy_corpus_v2_id` row exists to hold still — and the freeze is deliberately
        # one-variable (the ambient boundary widening), so a second variable arriving through a
        # config key nobody re-read is the failure to prevent. A default of False would only make it
        # unlikely; this makes it a load error, and the escape is a commit that deletes this check
        # and says which corpus id it is prepared to move.
        raise ValueError(
            f"{path}: [[lean.sources]][0] ({first.name!r}) sets drop_degenerate_proofs — but source "
            "0 IS the mathlib scalar, and screening its declarations moves corpus_v2's "
            "corpus_id 9831f3a0501bc66a, which [S20].legacy_corpus_v2_id pins. The screen is for "
            "the acquired sources; declare it on those."
        )
    for s in out:
        if s.degenerate_closers and not s.drop_degenerate_proofs:
            # A LOAD error, not an extraction-time one: closers on a source whose screen is off
            # would sit in the config screening nothing, and a screen that silently does not run is
            # indistinguishable from one that found nothing — the S16 getattr lesson as config.
            raise ValueError(
                f"{path}: source {s.name!r} sets degenerate_closers "
                f"{list(s.degenerate_closers)} without drop_degenerate_proofs = true. Closers "
                "widen a screen that must be ON; set the flag or delete the list."
            )
    return tuple(out)


def _parse(path: Path, host: str) -> HostConfig:
    with path.open("rb") as fh:
        raw = tomllib.load(fh)

    home = Path.home()
    h = raw.get("host", {})
    paths = raw.get("paths", {})
    ln = raw.get("lean", {})
    gp = raw.get("gpu", {})
    dash = raw.get("dashboard", {})
    dbc = raw.get("db", {})

    declared = h.get("name", host)
    if declared != host:
        raise ValueError(
            f"{path}: [host].name is {declared!r} but it was loaded as {host!r}. "
            "The file name and the declared name must agree, or a report will attribute "
            "measurements to the wrong machine."
        )

    if "data_root" not in paths:
        raise ValueError(f"{path}: [paths].data_root is required")

    library_root = _as_path(ln["library_root"], home) if "library_root" in ln else None
    mathlib_root = _as_path(ln["mathlib_root"], home) if "mathlib_root" in ln else None
    lean = LeanConfig(
        enabled=bool(ln.get("enabled", False)),
        toolchain_bin=_as_path(ln["toolchain_bin"], home) if "toolchain_bin" in ln else None,
        library_root=library_root,
        mathlib_root=mathlib_root,
        mathlib_rev=ln.get("mathlib_rev"),
        toolchain=ln.get("toolchain"),
        repl_dir=_as_path(ln["repl_dir"], home) if "repl_dir" in ln else None,
        repl_commit=ln.get("repl_commit"),
        repl_binary_sha256=(str(ln["repl_binary_sha256"]).lower()
                            if ln.get("repl_binary_sha256") else None),
        repl_skeleton=bool(ln.get("repl_skeleton", False)),
        repl_import_timeout_s=int(ln.get("repl_import_timeout_s", 900)),
        repl_cmd_timeout_s=int(ln.get("repl_cmd_timeout_s", 300)),
        repl_pool_train=int(ln.get("repl_pool_train", 4)),
        repl_pool_solo=int(ln.get("repl_pool_solo", 8)),
        sources=_parse_sources(path, ln, home, library_root, mathlib_root),
    )
    if lean.repl_skeleton and not lean.repl_binary_sha256:
        raise ValueError(f"{path}: [lean].repl_skeleton = true requires repl_binary_sha256 — the "
                         "skeleton flag must be bound to the patched binary it was validated on")
    db = DbConfig(
        enabled=bool(dbc.get("enabled", False)),
        host=str(dbc.get("host", "")),
        port=int(dbc.get("port", 0)),
        dbname=str(dbc.get("dbname", "")),
        user=str(dbc.get("user", "")),
    )
    gpu = GpuConfig(
        index=int(gp.get("index", 0)),
        name=str(gp.get("name", "")),
        vram_gb=float(gp.get("vram_gb", 0.0)),
        tiers_allowed=tuple(gp.get("tiers_allowed", ())),
        lock_path=_as_path(gp["lock_path"], home) if "lock_path" in gp else None,
        intruder_poll_s=int(gp.get("intruder_poll_s", 60)),
    )
    return HostConfig(
        name=host,
        role=str(h.get("role", "dev")),
        source=path,
        data_root=_as_path(paths["data_root"], home),
        lean=lean,
        gpu=gpu,
        db=db,
        cpu_p_cores=str(h.get("cpu_p_cores", "")),
        cpu_e_cores=str(h.get("cpu_e_cores", "")),
        ram_gb=float(h.get("ram_gb", 0.0)),
        dashboard_bind=str(dash.get("bind", "127.0.0.1")),
        dashboard_port=int(dash.get("port", 8787)),
        raw=raw,
    )


def validate(cfg: HostConfig, *, require_lean: bool = False, require_data: bool = True) -> None:
    """Check the filesystem, reporting EVERY failure at once rather than the first.

    `require_lean` is passed by the Lean tier's session fixture: on a host whose config says
    `lean.enabled = true`, a missing REPL binary is an ERROR, not a skip. That asymmetry is the
    heart of the tier contract — a declared capability that is absent must fail loudly, because a
    skipped Lean test is exactly the evidence a commit claims to carry.
    """
    problems: list[str] = []

    if require_data:
        if not cfg.data_root.exists():
            problems.append(
                f"data_root {cfg.data_root} does not exist "
                f"(create it: mkdir -p {cfg.data_root})"
            )
        elif not cfg.data_root.is_dir():
            problems.append(f"data_root {cfg.data_root} is not a directory")
        elif not os.access(cfg.data_root, os.W_OK):
            problems.append(f"data_root {cfg.data_root} is not writable")

    if require_lean:
        ln = cfg.lean
        if not ln.enabled:
            problems.append(
                f"lean.enabled is false in {cfg.source} — this host is not configured to run the "
                "Lean tier, so a Lean test must be DESELECTED by tier, never skipped at runtime"
            )
        else:
            for label, p, kind in (
                ("lean.toolchain_bin", ln.toolchain_bin, "dir"),
                ("lean.library_root", ln.library_root, "dir"),
                ("lean.mathlib_root", ln.mathlib_root, "dir"),
                ("lean.repl_dir", ln.repl_dir, "dir"),
                ("lean.repl_bin", ln.repl_bin, "file"),
            ):
                if p is None:
                    problems.append(f"{label} is not set in {cfg.source}")
                elif kind == "dir" and not p.is_dir():
                    problems.append(f"{label} {p} is not a directory")
                elif kind == "file" and not p.is_file():
                    problems.append(
                        f"{label} {p} is missing. Build it:\n"
                        f"    git clone https://github.com/leanprover-community/repl "
                        f"{ln.repl_dir}\n"
                        f"    cd {ln.repl_dir} && git checkout {ln.repl_commit} && lake build\n"
                        f"  (master targets v4.33.0-rc1 and does NOT compile at v4.31.0)"
                    )
            # EVERY source, not just the first. Checking only the scalars would let a second
            # library's `package_root` be wrong and report the host healthy — and the failure that
            # follows is enumeration silently finding zero files there, which reads as "that
            # library contributed nothing" rather than as a broken path. An unknown source must be
            # a hard error for the same reason an unknown host is.
            for s in ln.sources:
                if not Path(s.module_root).is_dir():
                    problems.append(
                        f"lean.sources[{s.name!r}] module_root {s.module_root} is not a directory "
                        f"(package_root={s.package_root}, subdir={s.subdir!r})")
                if not Path(s.library_root).is_dir():
                    problems.append(
                        f"lean.sources[{s.name!r}] library_root {s.library_root} is not a "
                        "directory — there is no workspace to ask lake for LEAN_PATH")
                elif not (Path(s.library_root) / "lean-toolchain").is_file():
                    problems.append(
                        f"lean.sources[{s.name!r}] library_root {s.library_root} has no "
                        "lean-toolchain; it is not a lake workspace")

    if problems:
        raise PathValidationError(
            f"{len(problems)} path problem(s) for host {cfg.name!r} (config {cfg.source}):\n"
            + "\n".join(f"  - {p}" for p in problems)
        )


def ensure_data_layout(cfg: HostConfig) -> list[Path]:
    """Create the `/data` subtree. Returns what it made, for the bootstrap report."""
    made: list[Path] = []
    for p in (cfg.corpus_root, cfg.shard_root, cfg.cache_root,
              cfg.runs_root, cfg.locks_root):
        if not p.exists():
            p.mkdir(parents=True, exist_ok=True)
            made.append(p)
    return made


# ══ the corpus_v3 source ledger ══════════════════════════════════════════════════════════════════

#: `config/sources/v3-exclusions.json`'s fixed reason vocabulary. FIXED rather than free text so the
#: ledger cannot become a dumping ground: a new kind of exclusion needs a new term, which is a diff
#: someone reads. Kept here rather than read from the file so that the file cannot widen its own
#: vocabulary — the check would otherwise pass by construction.
EXCLUSION_REASONS: Final[frozenset[str]] = frozenset({
    "deferred_toolchain",     # never built at our pin, so the emitter never produced it
    "rootless_test_lib",      # a test-tree lib with no module root
    "subtree_screened",       # kept, but with a subtree removed (see generated-subtrees.json)
    "no_declarations",        # the lib contains no theorem or lemma at all
    "not_a_proof_corpus",     # a maintainer scope decision about content
    "unbuildable_library",    # the workspace exists but its library does not build at our pin
    # ADDED AT S32 for corpus_v4, and it is a genuinely different KIND from the six above. Those
    # all state a CAPABILITY: the lib does not build, has no declarations, is not a proof corpus.
    # This one states a JUDGEMENT about a source that builds, has declarations, is a proof corpus,
    # and was ADMITTED to corpus_v3 by a pre-registered pre-flight — it is dropped anyway, on
    # measured quality grounds, by the maintainer. It gets its own term rather than borrowing
    # `not_a_proof_corpus` precisely so the two cannot be confused later: one is a fact about the
    # source, the other is a decision about the corpus, and only the second needs re-arguing if
    # the corpus's objective changes.
    "maintainer_quality_decision",
})

#: The v3 ledger. Named separately from v4's because corpus_v3 is FROZEN and its
#: `source_accounting` identity is `shard.source_count + |exclusions| == 79` over THIS file — v3
#: shipped with linglib contributing 17,547 rows, so adding linglib here would make the frozen
#: corpus's own identity claim something false.
SOURCE_EXCLUSIONS_PATH: Final[str] = "config/sources/v3-exclusions.json"

#: corpus_v4's ledger. A separate file for the reason above, and `source_exclusions(corpus=...)`
#: selects; the default stays v3 so every existing caller is unchanged.
SOURCE_EXCLUSIONS_PATHS: Final[dict[str, str]] = {
    "v3": SOURCE_EXCLUSIONS_PATH,
    "v4": "config/sources/v4-exclusions.json",
}


def source_exclusions(root: Path | None = None, *, corpus: str = "v3") -> dict[str, str]:
    """`{source name: reason}` for every source expected to contribute NO emitted row.

    This is the right-hand side of `[S21]`'s source-accounting identity: a configured source either
    contributes at least one example or appears here with a reason, and
    `shard.source_count + |exclusions|` equals the configured count. The identity bounds no size —
    both branches are green and a corpus may legitimately shrink. What it forbids is a source
    VANISHING SILENTLY, which is the failure `cmd_selfcheck`'s one `Path(...).is_dir()` cannot see
    and which WR-103 filed: with no bound at all, a corpus built from 48 of 79 frozen sources is
    exactly as green as one built from all 79.

    An unknown reason RAISES rather than being accepted as free text. The vocabulary is the whole
    anti-dumping-ground device, and a file that could introduce its own terms would satisfy any
    check written against it.

    `corpus` SELECTS THE LEDGER and defaults to v3, so every existing caller is unchanged. There are
    two files because corpus_v3 is FROZEN: its identity is `shard.source_count + |exclusions| == 79`
    over the v3 ledger, and v3 shipped WITH linglib contributing 17,547 rows. Adding linglib to that
    file to express a v4 decision would make a frozen corpus's own identity claim something false.
    """
    try:
        rel = SOURCE_EXCLUSIONS_PATHS[corpus]
    except KeyError:
        raise ValueError(f"unknown corpus {corpus!r}; known: "
                         f"{sorted(SOURCE_EXCLUSIONS_PATHS)}") from None
    p = (root or repo_root()) / rel
    doc = json.loads(p.read_text(encoding="utf-8"))
    out: dict[str, str] = {}
    for name, entry in (doc.get("exclusions") or {}).items():
        if name.startswith("_"):
            continue                                  # `_what`, and other prose keys
        reason = str((entry or {}).get("reason", ""))
        if reason not in EXCLUSION_REASONS:
            raise ValueError(
                f"{p}: source {name!r} claims reason {reason!r}, which is not in the fixed "
                f"vocabulary {sorted(EXCLUSION_REASONS)}. A new kind of exclusion needs a new term "
                "in scmd.common.paths.EXCLUSION_REASONS, which is a diff someone reads.")
        out[name] = reason
    return out


MODULE_DROPS_PATH: Final[str] = "config/sources/v3-module-drops.json"


def source_module_drops(root: Path | None = None) -> dict[str, tuple[str, ...]]:
    """`{source name: modules}` removed from that source's `env-names` IMPORT HEADER only.

    ONE MODULE LEAN REFUSES TAKES THE WHOLE HEADER DOWN. `cmd_env_names` imports `import Lean` plus
    every built module of a source in one header; if any of them errors, Lean falls back to an empty
    environment, the dump succeeds against nothing, and `own_modules_in_table` then refuses the
    table — so a source loses 100% of its names to one bad module. linglib was in exactly that state
    from 2026-08-14: 20,431 parsed pairs, 26% of corpus_v3's new material, and no table at all.

    THIS DOES NOT NARROW THE CORPUS. `enumerate_sources` does not read this file, so a dropped
    module's declarations are still extracted and can still be TARGETs; what is lost is any NAME the
    kept modules do not also declare, which then resolves to `None` and becomes a dropped dependency.
    That cost is real, is the very failure the table check exists to prevent, and is why each entry
    states it as a measurement (linglib: 244 names, 0.431%) rather than as a judgement.

    IT IS CONFIG RATHER THAN A RUNTIME BISECT ON PURPOSE, and the reason is memory, not taste. The
    REPL retains every environment an import creates, so bisecting a header inside one session holds
    one mathlib-sized environment per attempt — measured 2026-08-17 at 76 GB RSS over ~20 attempts,
    with a 3.96-day training run on the same box. The drop set is computed offline from
    `records.jsonl`, verified by a single import, and committed where it is a diff someone reads.

    An entry naming a module the source does not have RAISES at the call site rather than here, where
    the source's module list is known — the same shape as an unclaimed `exclude_paths` entry.
    """
    p = (root or repo_root()) / MODULE_DROPS_PATH
    if not p.is_file():
        return {}
    doc = json.loads(p.read_text(encoding="utf-8"))
    out: dict[str, tuple[str, ...]] = {}
    for name, entry in (doc.get("drops") or {}).items():
        if name.startswith("_"):
            continue
        mods = tuple((entry or {}).get("modules") or ())
        if not mods:
            raise ValueError(f"{p}: source {name!r} has an empty `modules` list. An entry that drops "
                             "nothing is a claim with no content; remove it instead.")
        if not str((entry or {}).get("_why", "")).strip():
            raise ValueError(f"{p}: source {name!r} drops {len(mods)} module(s) with no `_why`. A "
                             "module removed from the header without its measurement is exactly the "
                             "silent narrowing this file exists to make visible.")
        out[name] = mods
    return out
