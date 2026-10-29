"""The corpus v5e training data path: an `scmd-view/2` shard, assembled per LOAD into one D7 arm's batch.

WHAT THIS IS
────────────
`ShardSource`'s v5e twin (the corpus v5e plan, Phase 6, the pipeline half). A v5e shard stores
PRE-ASSEMBLY streams: every reference is a hole carrying its constant, and whether a constant becomes
a pointer, a core token, an index token or `⟨self⟩` depends on the D7 arm and on the load
(`doc/v5e-view-design-2026-10-04.md` §4). So the training source does what `ScmdDataset` did for
v1-v5d — it builds one example per `(run seed, epoch, row)` — through the VIEW's own assembly
(`scmd.data.view.assemble2.V5eAssembler`) and the VIEW's own collate (`collate_v5e`), never a
second copy of either. What this module adds is the seam:

  * the ARM. The three pilot arms differ in their model tier alone (`n_core`), so the tier names
    the arm (`ARM_OF_TIER`), and the arm's committed core list
    (`config/views/cores/<arm>.json`) is resolved against the shard's constants by name and
    `decl_uid`. Its length must be the tier's `n_core` — the core rows are the tied table's rows
    `[V_tok, V_out)`, so a list of another length writes ids the model does not have, or leaves rows
    the data never names.
  * the ID LAYOUT. Assembly is built at the MODEL's `V_tok`, `n_core`, `k_max` and `H`, and the
    assembler's `IdLayout` is checked equal to the model's (`v_out`, `index_base`, `overflow_id`).
    The shard's tokenizer `V` is compared separately: `[0, V_shard)` must sit inside `[0, V_tok)`
    (equal once the view is encoded with the fitted cst2k), and the shard must have been encoded
    with this repo's cst2k (`tokenizer_id`). Two meanings, two checks — the split
    `check_shard_vocab_contract` used to fold into one `vocab_size`.
  * the GEOMETRY. `Lt`, `Ly`, `Lp`, `k_max` and `H` are the view spec's (the manifest records it)
    and must equal the model tier's; the role table must be the view's 11 rows. The collate is
    always handed the model's geometry explicitly: `scmd.data.dataset.collate`'s defaults are the
    pre-v5e shard geometry (`K_MAX = 64`, `LT = 128`) and are never reached from here.
  * the IDENTITY. `data.view_id` must equal the manifest's `view.view_id` (constitution row 7(iv),
    CF-34's run half): a run is pinned to the view it was pre-registered on, and a rebuilt view —
    another tokenizer, spec, database or view code — is another `view_id` and is refused.
  * the SPLIT, keyed by `assignment_by_id` (the view's `splits.json`, by const id, never by name).
    The view's splits are `file` and `novel_premises`; a config naming `temporal` is refused rather
    than silently training on nothing.
  * K-BUCKETING over the view's buckets `{16, 32, 64, 128}`: `final_k(epoch, row)` is the `K`
    of that load's PLAN (`k_of`) — the very plan the assembly fills and takes its `k` from — so a
    bucketed stream and the collate cannot disagree about a bucket.

WHAT IS MEASURED, AND WHAT IS NOT (node1, 2026-10-04, the 4A development view, CPU)
────────────────────────────────────────────────────────────────────────────────────
Assembly costs ~1.7-2.6 ms per example warm and ~26 ms cold (page faults on the memmapped view),
dominated by `fill_read`'s element-wise reads of memmap slices. `final_k` ran the assembly once more
per row per epoch, so K-bucketing doubled the CPU cost of an epoch's data; since WP-M V04-01 it
runs the plan alone, without the fill that dominates that cost. The batch source is
called synchronously inside the step (GAP-M5-011: no prefetcher), so this cost is on the critical
path. The throughput/VRAM probe per K bucket is NOT done here (no GPU was used).
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final, Mapping, Sequence

#: The shard format this module reads; anything else is `ShardSource`'s.
VIEW_FORMAT: Final[str] = "scmd-view/2"
SPLITS_FILE: Final[str] = "splits.json"
MANIFEST: Final[str] = "manifest.json"

#: model tier -> its D7 arm, whose core list is `config/views/cores/<arm>.json`. ONE table: the arms
#: differ in the model tier alone (`n_core`, `doc/v5e-model-2026-10-04.md` §5) and their configs in
#: `run.tier` and `run.model_tier` alone, so the model tier is what names the arm. A v5e tier
#: missing here is refused, not defaulted to `none`. The smoke rungs smoke the `none` arm.
ARM_OF_TIER: Final[Mapping[str, str]] = {
    "pilot_v5e": "none",
    "pilot_v5e_top100": "top100",
    "pilot_v5e_leancore": "lean_core",
    # X-075's ladder rungs: the `none` arm at other encoder/decoder splits.
    "pilot_v5e_e4d7": "none",
    "pilot_v5e_e3d4": "none",
    "pilot_v5e_e6d5": "none",
    "pilot_v5e_foundation": "foundation",  # X-062; list committed by the v5e program session
    "pilot_v5e_leancore_shown": "lean_core_shown",  # [S43h] arm 1 (CORE_LIST_OF_ARM: lean_core)
    "pilot_v5e_init_shown": "init_shown",           # [S43h] arm 2 (CORE_LIST_OF_ARM: init_core)
    "pilot_v5e_deep": "none_deep",                  # [S43h] arm 3: none's model on the deep view
    "micro_v5e": "none",
    "small_v5e": "none",
    "micro_v5e_gate": "none",
    # The tree tiers (scmd.model.scmd.MICRO_TREE / PILOT_TREE) are their v5e base plus the tree
    # fields; the index pool and the core arm are the base's, `none`.
    "micro_tree": "none",
    "pilot_tree": "none",
    # X-070's PE arms (`PILOT_TREE` with one tree field moved).
    "pilot_tree_pe": "none",
    "pilot_tree_anc": "none",
    # corpus v6a (option C): every v6 tier shows the release's 500 ambient constants as its static
    # core (`config/views/cores/ambient500.json`); `V6_TIERS` is this set, and a v6 tier is refused
    # without `core_shown` (`contract`, `resolve_arm`).
    "pilot_v6": "ambient500",
    "micro_v6": "ambient500",
    "small_v6": "ambient500",
    # A4 on v6 (X-082, R20): the v6 tier plus the tree decoder, which reads the shown core too
    "pilot_v6_tree": "ambient500",
    "micro_v6_tree": "ambient500",
    # V-C3a on v6 (WP-S2): the v6 tier plus the mention-graph block (and its graph-blind twin); the
    # data side is A0's — the graph is read off the ids, there is no batch channel
    "pilot_v6_mgraph": "ambient500",
    "pilot_v6_mgraph_attend": "ambient500",
    "micro_v6_mgraph": "ambient500",
    "micro_v6_mgraph_attend": "ambient500",
    "small_v6_mgraph": "ambient500",
}

#: The v6 arm's name, and the tiers that read it.
V6_ARM: Final[str] = "ambient500"
V6_TIERS: Final[frozenset[str]] = frozenset(t for t, a in ARM_OF_TIER.items() if a == V6_ARM)

#: [S43h]: an arm whose core list is ANOTHER arm's file. The arm's own name is what every record
#: carries (the run, the draw manifest, the score), so a shown arm is never read as the hidden-core arm
#: it is compared against; the list it resolves is named here. An arm absent here reads
#: `config/views/cores/<arm>.json`, as every [S43f] arm and X-062's do.
CORE_LIST_OF_ARM: Final[Mapping[str, str]] = {"lean_core_shown": "lean_core", "init_shown": "init_core",
                                              "none_deep": "none"}

#: The keys a v5e batch carries to the device. `k` and `truncated` are the collate's diagnostics and
#: stay on the source; `spans` rides as plain pair-lists (the objective rebuilds `Span`s).
BATCH_KEYS: Final[tuple[str, ...]] = ("target", "target_mask", "proof", "proof_mask", "premise",
                                      "premise_len", "premise_mask", "premise_role", "slot_handle")


class V5eError(ValueError):
    """A v5e view and a run disagree. Every refusal in this module; `run.py` re-raises as RunError."""


# ══ reading a view ═══════════════════════════════════════════════════════════════════════════════
def read_manifest(shard_dir: str | Path) -> dict[str, Any] | None:
    """The shard's `manifest.json` as a dict, or None when there is none."""
    p = Path(shard_dir) / MANIFEST
    if not p.is_file():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def is_view_v5e(shard_dir: str | Path) -> bool:
    """Is this shard an `scmd-view/2` view? Decided from the manifest's `format` and nothing else."""
    try:
        m = read_manifest(shard_dir)
    except (OSError, ValueError):
        return False
    return bool(m) and m.get("format") == VIEW_FORMAT


def _sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def view_spec(manifest: Mapping[str, Any]) -> Any:
    """The `ViewSpec2` the view was built with, re-read from the manifest's own copy of it."""
    from scmd.data.view.spec2 import ViewSpec2

    return ViewSpec2.from_dict((manifest.get("view") or {}).get("spec") or {})


# ══ the identity: data.view_id ═══════════════════════════════════════════════════════════════════
def _is_hex64(s: str) -> bool:
    return len(s) == 64 and all(c in "0123456789abcdef" for c in s)


def check_view_id(declared: str, manifest: Mapping[str, Any], *, shard: str = "") -> str:
    """Constitution row 7(iv), CF-34's run half: `data.view_id` must BE the shard's `view_id`.

    An empty or placeholder value is refused as well as a mismatch: a v5e run is pinned to the view
    it was pre-registered on, and the only honest way to name a view before it exists is a value
    that cannot match one."""
    got = str((manifest.get("view") or {}).get("view_id", ""))
    if not _is_hex64(declared or ""):
        raise V5eError(
            f"data.view_id = {declared!r} is not a view_id (64 hex): a v5e run names the view it "
            f"trains on, and shard {shard!r} is view {got[:16]}…. Until the final view exists the "
            "configs carry a placeholder, and this refusal is that placeholder working.")
    if declared != got:
        raise V5eError(
            f"data.view_id {declared[:16]}… is not shard {shard!r}'s view_id {got[:16]}…. A rebuilt "
            "view (another database, tokenizer, spec or view code) is another view_id; training on "
            "it under this config would attribute the run to a view it never read (CF-34).")
    return got


# ══ the contract: tokenizer, ids and geometry ════════════════════════════════════════════════════
def cst2k_artifact_dir(artifact: str | Path | None = None) -> Path:
    """The cst2k artifact directory a view or a config names: `artifact` relative to the repo
    (`[tokenizer] artifact`, e.g. `scmd/tok/artifacts/cst2k_v6`), an absolute path as given, or the
    single committed `scmd/tok/artifacts/cst2k` (`DEFAULT_DIR`) when none is named — the v5e
    behaviour, which every v5e spec also names explicitly."""
    from scmd.common.paths import repo_root
    from scmd.tok.cst.tokenizer import DEFAULT_DIR

    if artifact is None or str(artifact) == "":
        return DEFAULT_DIR
    p = Path(artifact)
    return p if p.is_absolute() else repo_root() / p


def repo_cst2k_id(artifact: str | Path | None = None) -> str:
    """This repo's cst2k `tokenizer_id` — of the artifact named (`cst2k_artifact_dir`), the committed
    default when none is — re-derived from the artifact's files (it refuses one that does not
    re-derive): the FITTED artifact's id when the merges are committed, the base's before.

    `Cst2k.base()` on a fitted artifact presents the BASE id (view `406d648`: the base of a fitted
    artifact is the base tokenizer), so asking it here would compare an encode-stage view against
    the base and refuse every fitted view — the seam this function used to sit on."""
    from scmd.tok.cst.tokenizer import TOKENIZER_FILE, Cst2k

    d = cst2k_artifact_dir(artifact)
    if not (d / "CARD.json").is_file():
        raise V5eError(f"no cst2k artifact at {d}: the view names one that is not committed")
    if (d / TOKENIZER_FILE).is_file():
        return Cst2k.load(d, verify=True).tokenizer_id
    return Cst2k.base(d, verify=True).tokenizer_id


def contract(manifest: Mapping[str, Any], model_cfg: Any, *, tokenizer_key: str,
             tier_label: str = "") -> tuple[dict[str, Any], list[str]]:
    """`(info, problems)`: everything a v5e view and a model tier must agree on, short of the core
    list (`resolve_arm`). Empty `problems` means the contract holds. Pure: reads the manifest, the
    config and this repo's cst2k card."""
    from scmd.data.view import roles as RL
    from scmd.model.heads import output_vocab

    problems: list[str] = []
    tok = manifest.get("tokenizer") or {}
    spec = view_spec(manifest)
    v_shard = int(tok.get("vocab_size") or 0)
    v_tok = int(model_cfg.vocab_size)
    info: dict[str, Any] = {
        "format": manifest.get("format"), "view_stage": manifest.get("stage"),
        "view_id": (manifest.get("view") or {}).get("view_id"),
        "database_id": (manifest.get("view") or {}).get("database_id"),
        "shard_tokenizer": tok.get("name"), "shard_tokenizer_id": str(tok.get("tokenizer_id", ""))[:16],
        "shard_tokenizer_stage": tok.get("stage"), "shard_vocab_size": v_shard,
        "model_vocab_size": v_tok, "model_n_core": int(getattr(model_cfg, "n_core", 0)),
        "model_v_out": output_vocab(model_cfg),
    }
    if spec.dv is not None:
        # A6's own view (X-083, `[dv]`): its locals are kind PLACEHOLDERS whose identity lives only
        # in the allocator's binder links, so a non-DV tier would read every local as one row. The
        # A6 source (`scmd.train.dv_source.dv_contract`) is its only reader. Absent on every other
        # view, so this line changes no existing contract.
        problems.append(f"the view is A6's dynamic-vocabulary view ([dv] capacity "
                        f"{spec.dv.get('capacity')}) and model tier {tier_label!r} is not a DV tier: "
                        "A6's view is read by scmd.train.dv_source.DvSource only")
        return info, problems
    if not getattr(model_cfg, "index_pool", 0):
        problems.append(f"model tier {tier_label!r} has no index tokens (index_pool = 0): a v5e "
                        "view's target and slots are written in index tokens, and its slots open "
                        "with their handles — a pre-v5e model cannot read one")
        return info, problems
    if tokenizer_key != "cst2k" or tok.get("name") != "cst2k":
        problems.append(
            f"data.tokenizer = {tokenizer_key!r} and the shard was encoded by {tok.get('name')!r}: "
            "a v5e run trains on cst2k only (the stand-in certifies nothing, Article 13(a)2)")
    else:
        # the artifact the VIEW names (`[tokenizer] artifact`, repo-relative; the committed default
        # when it names none), so a v6 view encoded with `cst2k_v6` is checked against cst2k_v6 and
        # a v5e view against `cst2k`, as before (every v5e spec names `scmd/tok/artifacts/cst2k`)
        art = spec.tokenizer_artifact
        info["run_tokenizer_artifact"] = str(cst2k_artifact_dir(art))
        want = repo_cst2k_id(art)
        info["run_tokenizer_id"] = want[:16]
        if str(tok.get("tokenizer_id", "")) != want:
            problems.append(
                f"the shard was encoded with cst2k {str(tok.get('tokenizer_id'))[:16]} and this "
                f"repo's cst2k ({cst2k_artifact_dir(art)}) is {want[:16]}: every id below V means "
                "what THAT artifact says")
    if tier_label in V6_TIERS and not bool(getattr(model_cfg, "core_shown", False)):
        problems.append(f"model tier {tier_label!r} is a v6 tier and does not show its core "
                        "(core_shown): every v6 arm presents the ambient500 core like any other constant")
    if not 0 < v_shard <= v_tok:
        problems.append(f"the shard's tokenizer has V = {v_shard} and model tier {tier_label!r} "
                        f"V_tok = {v_tok}: the shard's ids must sit inside the model's vocabulary")
    elif manifest.get("stage") == "encode" and v_shard != v_tok:
        problems.append(f"an encode-stage view's V ({v_shard}) must be the model's V_tok ({v_tok}): "
                        "the fitted cst2k's rows ARE the model's token rows")
    self_id = tok.get("self_id")
    if self_id is None or not 0 <= int(self_id) < max(v_shard, 1):
        problems.append(f"the shard's ⟨self⟩ id {self_id!r} is not a token of its own vocabulary")
    for key, want_v in (("lt", spec.lt), ("ly", spec.ly), ("lp", spec.lp), ("k_max", spec.k_max),
                        ("index_pool", spec.index_pool)):
        got = int(getattr(model_cfg, key))
        info[f"view_{key}"] = int(want_v)
        if key == "index_pool" and got > int(want_v):
            # R9 (maintainer, 2026-10-20): the view never USES H — its examples store constants, not
            # index tokens, and the assembler draws each load's injection into `[0, H)` from the
            # MODEL tier's H (`from_host` below). The spec's value is the H the view's audit measured
            # overflow at, so a LARGER model pool overflows no more often than the audit said and is
            # admitted; a smaller one would overflow more than audited and stays refused. Recorded
            # only when the two differ, so an equal-pool (every v5e) run's record is unchanged.
            info["model_index_pool"] = got
            continue
        if got != int(want_v):
            problems.append(f"model tier {tier_label!r} has {key} = {got} and the view was built "
                            f"at {key} = {want_v}"
                            + (" (a model tier's index pool may EXCEED the view's audited H, never "
                               "fall short of it)" if key == "index_pool" else ""))
    if max(spec.k_buckets) != int(model_cfg.k_max):
        problems.append(f"the view's K buckets {list(spec.k_buckets)} do not end at the model's "
                        f"k_max {model_cfg.k_max}")
    info["k_buckets"] = list(spec.k_buckets)
    if int(getattr(model_cfg, "n_roles", 0)) != RL.N_ROLES:
        problems.append(f"model tier {tier_label!r} has n_roles = {getattr(model_cfg, 'n_roles', 0)}"
                        f" and the view writes the {RL.N_ROLES}-row role table")
    return info, problems


# ══ the arm and its core ═════════════════════════════════════════════════════════════════════════
def committed_cores_root() -> Path:
    """`config/views/cores/`, where the view commits the D7 arms' lists (design §4)."""
    from scmd.common.paths import repo_root

    return repo_root() / "config" / "views" / "cores"


def arm_of(model_tier: str) -> str:
    try:
        return ARM_OF_TIER[model_tier]
    except KeyError:
        raise V5eError(f"model tier {model_tier!r} names no D7 arm (known: {sorted(ARM_OF_TIER)}); "
                       "a v5e tier must be added to scmd.train.v5e.ARM_OF_TIER") from None


def resolve_arm(arm: str, shard: Any, model_cfg: Any, *, database_id: str,
                cores_root: str | Path | None = None) -> tuple[Any, dict[str, Any]]:
    """The arm's committed core list, resolved against the shard's constants by name and
    `decl_uid`, as the assembler's `Arm`; and what was resolved, for the run's record.

    Refused: a list whose length is not the tier's `n_core`, and a NON-EMPTY list built from another
    database than the view's (its recipe ranks constants by a train split; another database's
    split is another arm). A name the view lacks keeps its core id (an unused row) and is
    reported, as the view's design says, never dropped."""
    from scmd.data.view.assemble2 import Arm
    from scmd.data.view.core import Core

    list_name = CORE_LIST_OF_ARM.get(arm, arm)
    if arm == V6_ARM and not bool(getattr(model_cfg, "core_shown", False)):
        raise V5eError(f"arm {arm!r} is the v6 shown-ambient arm and the model tier has core_shown off: "
                       "a v6 tier shows its 500 ambient constants (PILOT_V6 / MICRO_V6 / SMALL_V6)")
    path = Path(cores_root or committed_cores_root()) / f"{list_name}.json"
    if not path.is_file():
        raise V5eError(f"arm {arm!r} has no core list at {path}: the D7 arms' lists are committed "
                       "under config/views/cores/ (the view's), and a run never invents one")
    core = Core.load(path)
    doc = json.loads(path.read_text(encoding="utf-8"))
    n_core = int(getattr(model_cfg, "n_core", 0))
    if core.arm != list_name:
        raise V5eError(f"{path} is the core list of arm {core.arm!r}, not {list_name!r}")
    if len(core) != n_core:
        raise V5eError(
            f"arm {arm!r}'s core list has {len(core)} constants and the model tier has n_core = "
            f"{n_core}: the core ids are the tied table's rows [V_tok, V_tok + n_core), so the two "
            "must be one number.")
    src_db = str((doc.get("source") or {}).get("database_id", ""))
    if len(core) and src_db != database_id:
        raise V5eError(
            f"arm {arm!r}'s core list was built from database {src_db[:16]}… and the view reads "
            f"{database_id[:16]}…: the list is ranked over a train split, and another database's "
            "split is another arm. Rebuild the list from this view (`scmd.data.view.cli2 cores`).")
    consts = shard.consts
    by_name = {v["name"]: int(c) for c, v in consts.items()}
    uid_of = {int(c): v.get("uid", "") for c, v in consts.items()}
    ids, missing = core.resolve(by_name, uid_of)
    info = {"arm": arm, "core_list_name": list_name, "n_core": len(core),
            "n_unresolved": len(missing),
            "unresolved": list(missing[:20]), "core_list": str(path),
            "core_sha256": _sha256_file(Path(path)), "core_source_database_id": src_db or None,
            "core_source_view_id": (doc.get("source") or {}).get("view_id")}
    return Arm(arm, tuple(ids)), info


# ══ the source ═══════════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class Load:
    """What one epoch's batches are a function of, besides the row: the run seed and the epoch.
    Kept on the source as `ds` so a caller that saves and restores the source's epoch view
    (`scmd.eval.inloop.InLoopEval.build`) works on this source as on `ShardSource`."""

    seed: int
    epoch: int


class V5eSource:
    """Index list -> one collated v5e batch on the device. Pure in `(seed, epoch, row)`.

    `set_epoch` (ordering rule 1) binds the epoch; `__call__` assembles each row at that load and
    collates at the model's geometry, checking the model's value contract on the CPU
    (`check_v5e_batch`) before anything reaches the device."""

    def __init__(self, shard: Any, assembler: Any, *, model_cfg: Any, seed: int,
                 universe: Sequence[int] | None = None, device: str = "cpu",
                 k_bucket: bool = False, check: bool = True, refuse_truncation: bool = False,
                 info: Mapping[str, Any] | None = None, splits_doc: Mapping[str, Any] | None = None,
                 split_names: Sequence[str] = (), len_bucket: bool = False) -> None:
        self.shard = shard
        #: WP-H: the evaluation control this source assembles (`from_host(ablation=DepsRemoved(...))`),
        #: None for every training and headline source.
        self.ablation: str | None = None
        #: `RunSpec.len_bucket`: trim each batch's target / proof / premise axes to the batch's own
        #: power-of-two bucket under the model's caps (`_bucket`).
        self.len_bucket = bool(len_bucket)
        #: constant id -> its slot's own-statement length (handle + own view), read once from the
        #: shard's segment table; what a `pool_own` model pools (`ScmdConfig.pool_own`).
        self._own_len: dict[int, int] = {}
        self.asm = assembler
        self.cfg = model_cfg
        self.layout = assembler.layout
        self.seed = int(seed)
        self.device = device
        self.k_bucket = bool(k_bucket)
        self.check = bool(check)
        #: An encode-stage view refuses rows whose TARGET exceeds `Lt` or whose PROOF exceeds `Ly`
        #: at build ([geometry] refuse; `build2`'s `target_over_lt`, `proof_over_ly`), so a target
        #: or proof cut at collate is a broken view and raises. A slot view is not refused for length
        #: at any stage (a slot is shared across examples, with its companions), so slot cuts at
        #: `Lp` are counted, never refused. A symbols-stage view refuses nothing for length: every
        #: cut is counted (`stats`) — such a view is measured, not trained on (`collate_v5e`).
        self.refuse_truncation = bool(refuse_truncation)
        self.universe = None if universe is None else tuple(int(i) for i in universe)
        self.n_examples = len(shard) if self.universe is None else len(self.universe)
        self.ds = Load(self.seed, 0)
        self.info = dict(info or {})
        self.splits_doc = splits_doc
        self.split_names = tuple(split_names)
        self.stats: Counter = Counter()
        #: `(K, examples)` of each batch served since `drain_shapes` last ran: `Runner.step_row`
        #: counts a step's FLOPs at each batch's own premise axis (a bucket, not `k_max`).
        self.shapes: list[tuple[int, int]] = []
        #: Per batch, the decoder's `Ly` canvas and each example's REAL encoder lengths (target
        #: tokens, Σ and Σ² of slot tokens, real slots). `Runner.step_row` prices a step at these
        #: when present: the caps overcount (`MfuAboveOne` at step 3 of `s43f-none-s1`, 1.02 on a
        #: 5080), and so does the length-bucket canvas (1.008 on node1's 4090), because flex skips
        #: masked key blocks and a packed slot row is mostly padding.
        self.canvases: list[tuple[int, list[tuple[int, int, int, int]]]] = []
        #: `ShardSource`'s field, so `build_runner`'s start event reads both sources alike.
        self.hard_drop: dict[str, Any] = {"n_dropped": 0, "view": "a v5e view has no BM25 cache: "
                                          "distractors are the view's own draw (`draw` in its spec)"}
        self._check_layout()

    # ── the one invariant that makes the ids mean what the model says ────────────────────────────
    def _check_layout(self) -> None:
        from scmd.model.heads import output_vocab

        lay, c = self.layout, self.cfg
        got = (lay.vocab_size, lay.v_out, lay.index_base, lay.overflow_id, lay.k_max, lay.H)
        want = (int(c.vocab_size), output_vocab(c), int(c.index_base), int(c.overflow_id),
                int(c.k_max), int(c.index_pool))
        if got != want:
            raise V5eError(f"the assembly's id layout (V, V_out, index_base, overflow, k_max, H) = "
                           f"{got} is not the model's {want}")

    # ── epochs ───────────────────────────────────────────────────────────────────────────────────
    def set_epoch(self, epoch: int) -> None:
        self.ds = Load(self.seed, int(epoch))

    def set_heldout_epoch(self, epoch: int) -> None:
        """The held-out view's epoch. A v5e batch has no training-only arity knob to strip, so
        this is `set_epoch`."""
        self.set_epoch(epoch)

    @property
    def epoch(self) -> int:
        return self.ds.epoch

    # ── rows ─────────────────────────────────────────────────────────────────────────────────────
    def assemble(self, row: int, *, epoch: int | None = None) -> Any:
        return self.asm.assemble(int(row), seed=self.seed,
                                 epoch=self.ds.epoch if epoch is None else int(epoch))

    def final_k(self, epoch: int, row: int) -> int:
        """Row `row`'s `K` bucket at `epoch` — what the K-bucketed stream keys on. The load's PLAN
        (`V5eAssembler.k_of`, steps 1-5): the bucket is `k_bucket(|BASE ∪ context|)` after the
        per-load distractor draw and cutoff, and `assemble` takes its `k` from this same plan, so
        it is the one rule, without the stream fill — most of a load's cost, and paid at every
        epoch start with the card idle while this ran the whole assembly (WP-M V04-01). A row
        whose fill would raise therefore raises at its batch, not at `set_epoch`."""
        return int(self.asm.k_of(int(row), seed=self.seed, epoch=int(epoch)))

    def collate(self, batch: Sequence[Any], *, sampling: bool = False) -> dict[str, Any]:
        """`collate_v5e` at the MODEL's geometry, passed explicitly. With `k_bucket` the premise
        axis is the batch's largest bucket; without, the model's `k_max`."""
        from scmd.data.view.assemble2 import collate_v5e

        c = self.cfg
        out = collate_v5e(batch, lt=int(c.lt), ly=int(c.ly), lp=int(c.lp),
                          k=None if self.k_bucket else int(c.k_max),
                          layout=self.layout if self.check else None,
                          allow_ablation=self.ablation)
        cut = {k: int(v) for k, v in out["truncated"].items() if v}
        if cut:
            hard = {k: v for k, v in cut.items() if k in ("target", "proof")}
            if hard and self.refuse_truncation:
                raise V5eError(f"an encode-stage view's batch was cut at collate {hard}: its build "
                               "refuses a row whose target or proof is over-long, so this view is "
                               "not the one it says")
            self.stats.update({f"truncated_{k}": v for k, v in cut.items()})
            self.stats["examples_with_a_slot_cut"] += sum(
                1 for a in batch if any(len(p) > int(c.lp) for p in a.premises))
        self.stats["examples"] += len(batch)
        self.stats[f"batches_k{int(out['premise'].shape[1])}"] += 1
        if getattr(c, "pool_own", False):
            out["premise_own_len"] = self._own_lengths(batch, out["premise_len"])
        if self.len_bucket:
            out = self._bucket(out, keep_proof=sampling)
        return out

    def device_batch(self, out: Mapping[str, Any], device: str) -> dict[str, Any]:
        """A collated batch on `device`: `BATCH_KEYS`, plus `premise_own_len` when the model pools
        own statements, plus `spans` as pair lists. The one place every consumer builds it."""
        import torch
        keys = BATCH_KEYS + (("premise_own_len",) if "premise_own_len" in out else ())
        dev = {k: torch.from_numpy(out[k]).to(device) for k in keys}
        dev["spans"] = out["spans"]
        return dev

    def own_len(self, const: int) -> int:
        """Constant `const`'s own-statement length in its slot stream: its handle plus its own
        view, i.e. where its first companion's marker would begin (`Shard2.segments`)."""
        c = int(const)
        if c not in self._own_len:
            segs = self.shard.segments(c)
            if segs:
                self._own_len[c] = int(segs[0][1])
            else:
                # No segment table for this constant: no companion was recorded, so the whole
                # slot is its own statement. Counted, because a real view writes one for every
                # entry and a run full of these is reading a view built without it.
                self._own_len[c] = int(len(self.shard.u("view", c)))
                self.stats["own_len_without_segments"] += 1
        return self._own_len[c]

    def _own_lengths(self, batch: Sequence[Any], premise_len: Any) -> Any:
        """`(B, K)` int64: each real slot's own-statement length, capped at its (cut) length;
        0 for padding."""
        import numpy as np
        own = np.zeros(premise_len.shape, dtype=np.int64)
        for b, a in enumerate(batch):
            for j, c in enumerate(a.slot_consts):
                own[b, j] = min(self.own_len(c), int(premise_len[b, j]))
        return own

    @staticmethod
    def _pow2(n: int, lo: int, hi: int) -> int:
        w = lo
        while w < n:
            w *= 2
        return min(w, hi)

    def _bucket(self, out: dict[str, Any], *, keep_proof: bool = False) -> dict[str, Any]:
        """`len_bucket`: trim the three canvases to this batch's power-of-two bucket. Only padding
        is dropped — every trimmed axis is cut at or beyond the batch's longest real content, and
        the proof keeps one position for `<eos>` (`MdlmObjective.eos_terminator`) when it fits.

        `keep_proof` (a SAMPLING batch): the proof axis stays at the model's full `Ly`. A sampler
        reads its canvas length off `batch["proof"]`, and a canvas sized from the gold proof would
        hand the draw the answer's length — a label leak, however coarse the bucket."""
        c = self.cfg
        tl = int(out["target_mask"].sum(axis=1).max()) if len(out["target_mask"]) else 1
        yl = int(out["proof_mask"].sum(axis=1).max()) if len(out["proof_mask"]) else 1
        pl = int(out["premise_len"].max()) if out["premise_len"].size else 1
        lt = self._pow2(max(tl, 1), 32, int(c.lt))
        ly = int(c.ly) if keep_proof else self._pow2(min(yl + 1, int(c.ly)), 16, int(c.ly))
        lp = self._pow2(max(pl, 1), 16, int(c.lp)) if getattr(c, "slot_pack", False) else int(c.lp)
        out = dict(out)
        out["target"], out["target_mask"] = out["target"][:, :lt], out["target_mask"][:, :lt]
        out["proof"], out["proof_mask"] = out["proof"][:, :ly], out["proof_mask"][:, :ly]
        out["premise"] = out["premise"][:, :, :lp]
        out["spans"] = [[(s_, e) for s_, e in sp if e <= ly] for sp in out["spans"]]
        self.stats[f"canvas_lt{lt}"] += 1
        self.stats[f"canvas_ly{ly}"] += 1
        return out

    def __call__(self, indices: Sequence[int]) -> dict[str, Any]:
        import torch

        if self.ablation is not None:
            raise V5eError(f"this source assembles the {self.ablation!r} EVALUATION control; it "
                           "serves draws (v5e-draw --ablation), never a training or in-loop batch")
        out = self.collate([self.assemble(int(i)) for i in indices])
        dev = self.device_batch(out, self.device)
        self.shapes.append((int(out["premise"].shape[1]), len(indices)))
        pl = out["premise_len"]
        self.canvases.append((int(out["proof"].shape[1]), [
            (int(out["target_mask"][i].sum()), int(pl[i].sum()), int((pl[i] ** 2).sum()),
             int((pl[i] > 0).sum())) for i in range(len(indices))]))
        return dev

    def drain_shapes(self) -> list[tuple[int, int]]:
        """The `(K, examples)` of the batches served since the last call, and forget them."""
        out, self.shapes = self.shapes, []
        return out

    def drain_canvases(self) -> list[tuple[int, list[tuple[int, int, int, int]]]]:
        """Per batch served since the last call, `(Ly canvas, [(target tokens, Σ slot tokens,
        Σ slot tokens², real slots) per example])`, and forget them (`run.real_flops_per_example`)."""
        out, self.canvases = self.canvases, []
        return out

    def decode(self, ids: Sequence[int], assembled: Any, *, tok: Any, name_parts: Any,
               bare: Any = None) -> Any:
        """A proof id sequence (gold or sampled) back to Lean text, by the view's own decoder
        (`scmd.data.view.decode2.decode_proof`) at this source's layout and arm: a pointer
        `V_out + j` is the example's slot `j`'s constant, a core id `V_tok + j` is the arm's `j`-th
        core constant, `⟨self⟩` is the target, and an index id or `⟨c⟩` raises (the model cannot
        write one). `tok` decodes the token runs and names `⟨self⟩`; `name_parts(c)` gives a
        constant's name components (the database's, which the shard does not carry as parts)."""
        from scmd.data.view.decode2 import decode_proof

        return decode_proof(ids, layout=self.layout, tok=tok, slot_consts=assembled.slot_consts,
                            core=self.asm.arm.core, target=assembled.const_id,
                            name_parts=name_parts, bare=bare)

    def describe(self) -> dict[str, Any]:
        """What the run's `start` event records about its data, beside `hard_drop`."""
        return {**self.info, "n_examples": self.n_examples, "k_bucket": self.k_bucket,
                "split": list(self.split_names), "load_seed": self.seed,
                "layout": {"V_tok": self.layout.vocab_size, "V_out": self.layout.v_out,
                           "index_base": self.layout.index_base,
                           "overflow_id": self.layout.overflow_id},
                "refuse_truncation": self.refuse_truncation}

    # ── construction from a host ─────────────────────────────────────────────────────────────────
    @classmethod
    def from_host(cls, cfg: Any, spec: Any, *, device: str = "cpu", ablation: Any = None,
                  k_choices: Sequence[int] | None = None,
                  cores_root: str | Path | None = None) -> V5eSource:
        """Build the v5e source for `spec` on host `cfg`. Every refusal is a `V5eError`."""
        from scmd.data.view.assemble2 import V5eAssembler
        from scmd.data.view.shard2 import Shard2
        from scmd.model.scmd import TIERS

        # X-087 (i), RV-04 (WP-H): `deps_removed` IS defined on a v5e/v6 view, at the ASSEMBLER
        # (`assemble2.ABLATIONS`: every gold slot deleted from BASE and replaced by a distractor
        # matched to it, the slot count kept, no gold constant re-entering through the context). It
        # is reached here only through `scmd.data.ablate.DepsRemoved(acknowledged=True)` — the
        # object whose construction IS the explicit act `gates.toml` requires — and v5d's own
        # `apply` (expand each pointer back into the premise's text, a LABEL rewrite) is NOT used:
        # a v5e proof stream holds holes, not a tokenised label, and the control scores the model's
        # own draws, so the gold proof is withheld (`collate_v5e`). The source is EVALUATION ONLY:
        # assembled `strict=False` (Article 14 broken by construction), and `__call__` (the training
        # and in-loop entry point) refuses it; `v5e-draw --ablation deps_removed` reads it through
        # `collate`. Every other §9 ablation still rewrites pre-v5e examples and is refused.
        abl_name = None
        if ablation is not None:
            from scmd.data.ablate import DepsRemoved
            if not isinstance(ablation, DepsRemoved):
                raise V5eError(f"the §9 ablation {type(ablation).__name__} rewrites pre-v5e examples "
                               "(names, deps); only deps_removed is defined on a v5e view "
                               "(scmd.data.view.assemble2.ABLATIONS)")
            if not ablation.acknowledged:          # unreachable: DepsRemoved refuses to construct
                raise V5eError("deps_removed needs acknowledged=True")
            abl_name = "deps_removed"
        if k_choices or getattr(spec, "k_choices", ""):
            raise V5eError("data.k_choices draws a pre-v5e arity; a v5e example's K is the bucket "
                           "of its own slot count (BASE and its context), so the knob means nothing")
        root = Path(cfg.shard_root) / spec.shard
        man = read_manifest(root)
        if man is None or man.get("format") != VIEW_FORMAT:
            raise V5eError(f"{root} is not an {VIEW_FORMAT} view")
        check_view_id(getattr(spec, "view_id", ""), man, shard=spec.shard)
        mcfg = TIERS[spec.model_tier]
        info, problems = contract(man, mcfg, tokenizer_key=spec.tokenizer, tier_label=spec.model_tier)
        if problems:
            raise V5eError("REFUSED — the v5e view and this run disagree: " + " · ".join(problems))
        vspec = view_spec(man)
        # Every file against the manifest's own sha256 (the v5e analogue of v5d's universe-sidecar
        # check): the batches are assembled from these bytes at every epoch, so the bytes the view
        # was built and measured with are the bytes trained on.
        shard = Shard2(root, verify=True)
        universe, doc = train_universe(root, shard, spec.split_names)
        arm, arm_info = resolve_arm(arm_of(spec.model_tier), shard, mcfg,
                                    database_id=str(man["view"]["database_id"]),
                                    cores_root=cores_root)
        pool = list(universe) if universe is not None else None
        # the view's own spec (its manifest's) sets the cutoff, the buckets and the draw; the model
        # tier sets H and k_max (`contract` above checked they fit the view)
        abl_kw = ({} if abl_name is None else
                  {"ablation": abl_name, "acknowledged": True, "strict": False})
        asm = V5eAssembler.from_spec(shard, arm, vspec, vocab_size=int(mcfg.vocab_size),
                                     self_id=int(man["tokenizer"]["self_id"]), pool_rows=pool,
                                     H=int(mcfg.index_pool), k_max=int(mcfg.k_max),
                                     **({"strict": True} | abl_kw),
                                     core_shown=bool(getattr(mcfg, "core_shown", False)))
        info.update(arm_info)
        info.update(view_code_check(man))
        info["pool_rows"] = "train" if pool is not None else "all"
        if universe is not None:
            # WPM-069: the split this run trains against, by its bytes (the start event records it)
            info["splits_sha256"] = _sha256_file(root / SPLITS_FILE)
        if abl_name is not None:
            info["ablation"] = abl_name
        src = cls(shard, asm, model_cfg=mcfg, seed=int(spec.seed), universe=universe,
                  device=device, k_bucket=bool(getattr(spec, "k_bucket", False)),
                  refuse_truncation=bool(vspec.refuse_geometry), info=info, splits_doc=doc,
                  split_names=spec.split_names,
                  len_bucket=bool(getattr(spec, "len_bucket", False)))
        src.ablation = abl_name
        return src


# ══ splits, keyed by assignment_by_id ════════════════════════════════════════════════════════════
def load_splits(root: str | Path) -> dict[str, Any]:
    p = Path(root) / SPLITS_FILE
    if not p.is_file():
        raise V5eError(f"no {p}: a v5e view's split is written beside it by `cli2 splits`, and a "
                       "view without one cannot be held out from")
    return json.loads(p.read_text(encoding="utf-8"))


def train_universe(root: str | Path, shard: Any,
                   split_names: Sequence[str]) -> tuple[tuple[int, ...] | None, dict | None]:
    """`data.split` -> the view rows TRAIN-side in every named split (by const id, through the
    view's `assignment_by_id`), and the split document; `(None, None)` for "the whole shard"."""
    if not split_names:
        return None, None
    from scmd.data.view.splits2 import train_rows

    doc = load_splits(root)
    have = tuple(doc.get("splits") or ())
    bad = [s for s in split_names if s not in have]
    if bad:
        raise V5eError(f"data.split names {bad}, which the view's splits.json does not have "
                       f"(it has {list(have)}): the v5e split has no temporal side, and a named "
                       "split nobody assigned would select nothing")
    rows = train_rows(doc, shard, split_names)
    if not rows:
        raise V5eError(f"data.split = {','.join(split_names)!r} selects 0 of {len(shard)} view rows")
    return tuple(rows), doc


def heldout_rows(doc: Mapping[str, Any], shard: Any, split_names: Sequence[str]) -> list[int]:
    """The rows the run never trains on: NOT train-side in at least one named split (`test`, or
    design A's `held` — the same rows on a split without `held`). The complement of `train_universe`,
    keyed the same way."""
    side = doc["assignment_by_id"]
    return [i for i, c in enumerate(shard.const.tolist())
            if any(side[str(c)][s] != "train" for s in split_names)]


def view_code_check(manifest: Mapping[str, Any]) -> dict[str, Any]:
    """The view code this run assembles with against the code the view was BUILT with. Assembly
    runs at train time from this repo, so a view code change after the build changes the batches
    without changing the `view_id`; recorded for every run, refused for a gate run (`identity`)."""
    from scmd.data.view.spec import code_sha

    built = str((manifest.get("view") or {}).get("code_sha", ""))
    now = code_sha()
    return {"view_code_sha_built": built[:16], "view_code_sha_now": now[:16],
            "view_code_same": built == now}


def identity(cfg: Any, spec: Any, *, gate: bool = False) -> dict[str, Any]:
    """`shard_identity` for a v5e view: what goes into the run's provenance, and the refusals.

    `corpus_id` is the `view_id` (it folds the database, the tokenizer, the spec and the view
    code). `n_examples` is the TRAINABLE count — the rows train-side in every named split — and a
    config declaring another number is refused, as for every shard. A gate run additionally refuses
    a view that is not at the encode stage (its rows are not refused for length) and a view whose
    code has moved since it was built."""
    root = Path(cfg.shard_root) / spec.shard
    man = read_manifest(root)
    if man is None or man.get("format") != VIEW_FORMAT:
        raise V5eError(f"{root} is not an {VIEW_FORMAT} view")
    view_id = check_view_id(getattr(spec, "view_id", ""), man, shard=spec.shard)
    n_shard = int(man["n_examples"])
    ident: dict[str, Any] = {"corpus_id": view_id, "shard_manifest_sha": _sha256_file(root / MANIFEST),
                             "n_examples": n_shard, "shard_n_examples": n_shard, "split": spec.split,
                             "view_id": view_id, "database_id": man["view"]["database_id"],
                             "view_stage": man.get("stage"), "format": VIEW_FORMAT}
    if spec.split_names:
        from scmd.common.schemas import V6_SLICES
        from scmd.data.view.shard2 import Shard2

        ident["splits_sha"] = _sha256_file(root / SPLITS_FILE) if (root / SPLITS_FILE).is_file() \
            else None
        universe, _doc = train_universe(root, Shard2(root), spec.split_names)
        ident["n_examples"] = len(universe or ())
        # WPM-069 (WP-O): the split's IDENTITY, not only its trainable count. A same-count
        # re-partition keeps `n_examples` and `corpus_id` (the view_id folds the [splits] spec, not
        # splits.json); only the pinned bytes see it. Refused for any run when pinned and moved; a
        # GATE run on the v6 slices must pin it.
        pinned = str(getattr(spec, "splits_sha256", "") or "")
        ident["splits_sha_pinned"] = bool(pinned)
        if pinned and pinned != ident["splits_sha"]:
            raise V5eError(f"data.splits_sha256 {pinned[:16]}… is not view {spec.shard}'s splits.json "
                           f"{str(ident['splits_sha'])[:16]}…: the held-out partition moved under this "
                           "config (a same-count re-partition passes the trainable count). Re-derive the "
                           "populations and re-pin in the commit that records why the split moved.")
        if gate and not pinned and set(spec.split_names) & set(V6_SLICES):
            raise V5eError(f"a gate run on the v6 slices pins data.splits_sha256 (view {spec.shard}'s "
                           f"splits.json is {str(ident['splits_sha'])[:16]}…): the trainable count alone "
                           "cannot see a re-partition (WPM-069)")
    code = view_code_check(man)
    ident.update(code)
    if gate and man.get("stage") != "encode":
        raise V5eError(f"a gate run trains on an encode-stage view; {spec.shard} is at stage "
                       f"{man.get('stage')!r}, whose rows are not refused for length")
    if gate and not code["view_code_same"]:
        raise V5eError(f"the view code moved since {spec.shard} was built ({code}); a gate run "
                       "assembles with the code the view was built and measured with")
    if ident["n_examples"] != int(spec.n_examples):
        held = "" if not spec.split_names else (
            f" (the view ships {n_shard}; data.split = {spec.split!r} holds out "
            f"{n_shard - ident['n_examples']})")
        raise V5eError(
            f"view {spec.shard} yields {ident['n_examples']} trainable examples{held} and the config "
            f"declares {spec.n_examples}. Refusing: steps_per_epoch is ceil(n / "
            f"{spec.effective_batch}). Update data.n_examples in the same commit that records why "
            "the view moved.")
    return ident


__all__ = ["ARM_OF_TIER", "BATCH_KEYS", "Load", "V5eError", "V5eSource", "VIEW_FORMAT", "V6_ARM",
           "V6_TIERS", "arm_of", "check_view_id", "contract", "cst2k_artifact_dir", "heldout_rows",
           "identity", "is_view_v5e", "load_splits", "read_manifest", "repo_cst2k_id", "resolve_arm",
           "train_universe", "view_code_check", "view_spec"]
