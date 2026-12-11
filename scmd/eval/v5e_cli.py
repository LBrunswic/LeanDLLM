"""`[S43f]`'s six passes, registered into `scmd.eval.cli` (`python -m scmd.eval.cli v5e-…`).

    v5e-population  draw the 1,000-row test population from a view → the committed fixture
    v5e-draw        N proofs per target from one checkpoint's EMA weights, decoded (or `--gold`)
    v5e-print-trees a code-tree draw job's text layer: every `ok` tree rendered and printed by Lean
                    (scmd-bench `"mode": "tree_print"`), written once as a scorable job
    v5e-verify      kernel-mode verification of draw files (scmd-bench `scmdb rowcheck`)
    v5e-floor       the zero-parameter tactic battery on the population, kernel mode
    v5e-strata      WP-S1: per-target gold length, D0/NEAR1 twins, module, gold citations (the contract)
    v5e-ptr         the epoch-16 stop clause: pointer emission on held-out real positions
    v5e-score       pass@k, the paired gains, the bootstrap, D7, and `[S43f]`'s measurement rows
    tt-score        the code-tree campaign's K7/K8 and validity rows (tree_train_prereg.json)

The campaign directory (`--campaign`, by default `$data_root/data/s43f_v1`) is the contract
between them: `draws/<arm>/seed<s>/epoch<e>/{draws.jsonl,manifest.json}`,
`verdicts/**/<name>.jsonl` (+ `.meta.json`), `floor/{verdicts.jsonl,floor.json}`,
`ptr/<arm>.seed<s>.json`, and `score/{measurements.json,SUMMARY.json,per_target.jsonl}`.
Each pass writes its own subtree and reads the others; nothing is computed twice.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
import os
import socket
import sys
import time
from pathlib import Path
from typing import Any, Mapping, Sequence

S43F_DIR = "s43f_v1"
#: GAP-M7-008: every [S43f] draw is node1's RTX 4090's. CUDA is refused anywhere else.
DRAW_HOST = "node1"


#: A `--gold-corrupt` record for a target whose gold has no pointer to move (`corrupted_gold`).
EXCLUDED_NO_POINTER = "no_pointer_to_move"


def _log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def _campaign(args: argparse.Namespace) -> Path:
    if getattr(args, "campaign", ""):
        return Path(args.campaign)
    from scmd.common.paths import load_host_config
    return Path(load_host_config(getattr(args, "host", "") or None).data_root) / "data" / S43F_DIR


#: The stanza every v5e pass reads by default. X-062 (`doc/v5e-foundation-pilot-2026-10-10.md`) adds
#: `--stage`, so a later pilot on the same view reads its OWN stanza (`[S43g]`); [S43f]'s path is
#: unchanged, byte for byte, when `--stage` is not given.
DEFAULT_STAGE = "S43f"


def _gate(path: str = "", stage: str = DEFAULT_STAGE) -> dict[str, Any]:
    """`[<stage>.thresholds]`. REFUSED when the stanza is absent or empty: an empty dict would make
    `_device` fall back to node1 alone and `v5e-score` score against no rule — a skip that reads as
    success."""
    from scmd.report.queries import load_gates, thresholds
    th = dict(thresholds(load_gates(path or None), stage))
    if not th:
        where = path or "config/gates.toml"
        raise SystemExit(f"no [{stage}.thresholds] in {where}: a v5e pass reads its stage's "
                         "signed stanza and will not run without one")
    return th


def stage_keys(rows: list[dict[str, Any]], stage: str) -> list[dict[str, Any]]:
    """The scorer's rows carry [S43f]'s key names (`eval.s43f_…`, `train.s43f_…`). Under another
    stage they are renamed to that stage's (`eval.s43g_…`, `eval.s50b_…`), so a report can never
    file one stage's measurement under another's key. Identity for the default stage. The rule is
    `v5e_score.stage_key`'s, the one the scorer's own NOT MEASURED line uses (WP-M V12-08)."""
    if stage == DEFAULT_STAGE:
        return rows
    from scmd.eval.v5e_score import stage_key
    return [{**m, "key": stage_key(str(m["key"]), stage)} for m in rows]


def _source(args: argparse.Namespace) -> tuple[Any, Any, Any]:
    """`(host cfg, RunSpec, V5eSource)` for `--host --config --set`."""
    from scmd.common.paths import load_host_config
    from scmd.train.run import RunSpec
    from scmd.train.v5e import V5eSource

    cfg = load_host_config(args.host or None)
    spec = RunSpec.load(Path(args.config), list(args.set or ()))
    from scmd.model.scmd import TIERS
    if getattr(TIERS.get(spec.model_tier), "dv", False):
        # A6 (X-083, WP-E3): a DV tier's view is read by the A6 source, which serialises each load
        if str(getattr(args, "ablation", "") or ""):
            raise SystemExit("--ablation on an A6 (DV) config: no §9 ablation is defined on A6's view")
        from scmd.train.dv_source import DvSource
        return cfg, spec, DvSource.from_host(cfg, spec, device="cpu")
    ablation = None
    if str(getattr(args, "ablation", "") or ""):
        from scmd.data import ablate
        # X-087 (i): `DepsRemoved` refuses to be constructed without `acknowledged=True` (R1's
        # control; a training run that enables it by accident learns to ignore BASE). Here the
        # flag IS the request in words, as `scmd.eval.cli`'s `--ablation` makes it.
        ablation = ablate.make(str(args.ablation), seed=int(spec.seed), acknowledged=True)
    src = V5eSource.from_host(cfg, spec, device="cpu", ablation=ablation)
    return cfg, spec, src


def _layer(release: str, database_id: str) -> Any:
    from scmd.data.view.source2 import Scmdb5Layer
    return Scmdb5Layer(release, expect_database_id=database_id)


#: How an A6 (DV) draw carries a population drawn on A0's view (WP-P6), recorded in the job manifest.
DV_CARRY_RULE = ("by name (WP-P6): every key a row of this view under rows_for's rule, test-side in the "
                 "entry's own slice (tools/measure/dv_population_check.py's rule); same database")


def carry_population(entry: Mapping[str, Any], shard: Any, *, population: str = "",
                     dv: bool = False) -> str | None:
    """A committed population drawn on ANOTHER view is accepted only when the two views share a
    database and the population rule, re-run on THIS view (`v5e_population.draw_population` with the
    entry's own `n` and `seed`), gives the same names (`names_sha256`): the view's rows and splits are
    then the same where the rule reads them (arm 3's deep view keeps 545a1e67's `examples/*` and
    splits byte for byte). Returns the view_id the population was carried from, None when it was
    drawn on this view; refuses anything else.

    `dv` (WP-P6, an A6 draw): A6 is scored on the SAME per-slice populations as every v6 arm, drawn on
    A0's view (`tests/fixtures/eval_populations_v6.json`), and its own view is another tokenizer's that
    refuses other rows for length — so the rule re-drawn there gives other names by construction, and
    re-drawing is the wrong test. The entry is carried BY NAME instead (`DV_CARRY_RULE`): it must name
    its slice, share this view's database, and every key must be a row of this view under
    `v5e_draw.rows_for`'s rule AND test-side in the entry's own slice — the check WP-P4's
    `dv_population_check.py` runs before training, re-run at the draw. The job records the entry's
    `names_sha256` (the sha the scorer pairs a6 against a0 by) beside its own `view_id`."""
    from scmd.eval import v5e_population as P

    man = shard.manifest["view"]
    if dv and entry["view_id"] != man["view_id"]:
        return _carry_by_name(entry, shard, population=population)
    if entry["view_id"] == man["view_id"]:
        # WPM-069 (WP-O): same view, but is it the same PARTITION? The view_id folds the [splits]
        # spec, not splits.json, so a same-count re-partition keeps it; the population records the
        # splits.json it was drawn from, and a moved one is refused rather than scored
        want = str(entry.get("splits_sha256") or "")
        if want:
            import hashlib

            got = hashlib.sha256((Path(shard.dir) / "splits.json").read_bytes()).hexdigest()
            if got != want:
                raise SystemExit(f"--population {population} was drawn on this view's splits.json "
                                 f"{want[:16]} (splits_sha256); the view's splits.json is now {got[:16]}: "
                                 "the held-out partition moved, re-derive the population")
        return None
    if entry.get("database_id") != man["database_id"]:
        raise SystemExit(f"--population {population} was drawn on view {entry['view_id'][:16]} of database "
                         f"{str(entry.get('database_id'))[:16]}; this checkpoint's view "
                         f"{man['view_id'][:16]} is database {man['database_id'][:16]}: not carried")
    if entry.get("slice"):
        d = P.draw_slice_populations(shard.dir, n_per_slice={entry["slice"]: int(entry["n"])},
                                     seed=int(entry["seed"]), slices=(str(entry["slice"]),))[entry["slice"]]
    else:
        d = P.draw_population(shard.dir, n=int(entry["n"]), seed=int(entry["seed"]))["test1000"]
    if d["names_sha256"] != entry["names_sha256"]:
        raise SystemExit(f"--population {population} was drawn on view {entry['view_id'][:16]}; re-drawn "
                         f"by its rule on this checkpoint's view {man['view_id'][:16]} it is "
                         f"{d['names_sha256'][:16]}, not {entry['names_sha256'][:16]}: not carried")
    return str(entry["view_id"])


def slice_entry(doc: Mapping[str, Any], key: str, entry: Mapping[str, Any]) -> dict[str, Any]:
    """The entry with its `slice` named. The committed v6 fixture (`FORMAT_V6`) keys each population
    BY its slice (`populations.<slice>`, the slice also listed in `doc["slices"]`) and its entries do
    not repeat it, so `_carry_by_name` refused every A6 draw ("names no slice"). The key is the slice
    exactly when the doc is `FORMAT_V6` and lists the key among its slices; anything else is returned
    unchanged (and `_carry_by_name` still refuses an entry that names no slice). A v6 entry that
    names a slice other than its key is refused, never re-labelled."""
    from scmd.eval import v5e_population as P

    out = dict(entry)
    named = str(out.get("slice") or "")
    if named:
        if doc.get("format") == P.FORMAT_V6 and named != key:
            raise SystemExit(f"population {key!r} names slice {named!r}: a v6 fixture keys each "
                             "population by its own slice")
        return out
    if doc.get("format") == P.FORMAT_V6 and key in (doc.get("slices") or ()):
        out["slice"] = key
    return out


def _carry_by_name(entry: Mapping[str, Any], shard: Any, *, population: str = "") -> str:
    """`carry_population(dv=True)`'s rule (its docstring): returns the entry's view_id, or refuses."""
    from scmd.eval import v5e_population as P

    man = shard.manifest["view"]
    sl = str(entry.get("slice") or "")
    if not sl:
        raise SystemExit(f"--population {population}: an A6 draw carries a v6 SLICE population by name; "
                         f"this entry (view {str(entry.get('view_id'))[:16]}) names no slice")
    if entry.get("database_id") != man["database_id"]:
        raise SystemExit(f"--population {population} was drawn on view {entry['view_id'][:16]} of database "
                         f"{str(entry.get('database_id'))[:16]}; this A6 view {man['view_id'][:16]} is "
                         f"database {man['database_id'][:16]}: not carried")
    names = [str(n) for n in entry["names"]]
    if P.names_sha(names) != entry["names_sha256"]:
        raise SystemExit(f"--population {population}: the {sl} entry's names do not hash to its "
                         f"names_sha256 {str(entry['names_sha256'])[:16]}")
    consts = shard.consts
    cids = [int(c) for c in shard.const.tolist()]
    nm = [str(consts[c]["name"]) for c in cids]
    dup = Counter(nm)
    index = {(n if dup[n] == 1 else f"{n}@{consts[c]['module']}"): c for c, n in zip(cids, nm)}
    side = json.loads((Path(shard.dir) / "splits.json").read_text("utf-8"))["assignment_by_id"]
    # the maintainer's ruling of 2026-11-09 (A) (`scmd.eval.known_refusals`): a key the committed record
    # lists for THIS view and slice is excused from being a row — and only if it is NOT one (a stale record
    # refuses); every other missing key still refuses
    from scmd.eval import known_refusals as KR
    known, _prov = KR.for_view(man["view_id"], sl)
    stale = [k for k in known if k in index]
    if stale:
        raise SystemExit(f"--population {population} ({sl}): {len(stale)} key(s) the known-refusal record "
                         f"lists for view {man['view_id'][:16]} ARE rows of it, e.g. {stale[:3]}: the record "
                         "is stale (config/measurements/)")
    names = [k for k in names if k not in set(known)]
    missing = [k for k in names if k not in index]
    if missing:
        raise SystemExit(f"--population {population} ({sl}): {len(missing)} keys are not rows of this A6 "
                         f"view {man['view_id'][:16]}, e.g. {missing[:3]} — tools/measure/"
                         "dv_population_check.py refuses this view before training")
    held = [k for k in names if (side.get(str(index[k])) or {}).get(sl) != "test"]
    if held:
        raise SystemExit(f"--population {population}: {len(held)} keys are not test-side in its slice "
                         f"{sl!r} on this A6 view, e.g. {held[:3]}: A6's split must reuse A0's database "
                         "assignment (dv_pipeline.sh, `cli2 splits --reuse`)")
    return str(entry["view_id"])


def _keys(args: argparse.Namespace, src: Any) -> tuple[list[str], dict[str, Any]]:
    """The targets: the committed fixture (`--population`), or — a DEVELOPMENT run only — the
    population rule applied to the source's own view at `--dev-n` rows (stamped as such)."""
    from scmd.eval import v5e_population as P

    pkey = str(getattr(args, "population_key", "") or P.DEFAULT_KEY)
    if args.population:
        doc = P.load_fixture(args.population)
        e = P.population_entry(doc, pkey, where=str(args.population))
        dv = bool(getattr(src, "is_dv", False))
        if dv:
            e = slice_entry(doc, pkey, e)
        carried = carry_population(e, src.shard, population=str(args.population), dv=dv)
        keys = list(e["names"])
        info = {"population": str(args.population), "population_sha": e["names_sha256"],
                "population_key": pkey,
                "population_final": bool(doc.get("final")), "development": False}
        if carried is not None:
            info["population_carried_from"] = carried
            if dv:
                info["population_carry_rule"] = DV_CARRY_RULE
        # the ruling of 2026-11-09 (A): keys this VIEW cannot hold are not drawn, and the job says so —
        # `load_job` scores each as `n` draws, none accepted (`scmd.eval.known_refusals`)
        from scmd.eval import known_refusals as KR
        known, prov = KR.for_view(str(src.shard.manifest["view"]["view_id"]), pkey)
        if known:
            keys = [k for k in keys if k not in set(known)]
            info["known_refusals"] = prov
    elif args.dev_n:
        d = P.draw_population(src.shard.dir, n=int(args.dev_n), seed=int(args.dev_seed))
        keys = list(d["test1000"]["names"])
        info = {"population": f"DEVELOPMENT: the population rule on {src.shard.dir.name}, n={args.dev_n}",
                "population_sha": d["test1000"]["names_sha256"], "population_final": False,
                "development": True}
    else:
        raise SystemExit("name the targets: --population <fixture> (a campaign) or --dev-n N "
                         "(a development run on the checkpoint's own view)")
    tf = str(getattr(args, "targets_file", "") or "")
    if tf:
        # X-064 M0: a SUBSET of the population, kept in POPULATION order (a target's draws depend
        # only on (draw_seed, key) — `target_seed` — so a subset re-draws each target exactly as the
        # full job did). A name outside the population is refused rather than silently dropped.
        import hashlib
        want = [ln.strip() for ln in Path(tf).read_text("utf-8").splitlines() if ln.strip()]
        missing = sorted(set(want) - set(keys))
        if missing:
            raise SystemExit(f"--targets-file {tf}: {len(missing)} names not in the population, "
                             f"e.g. {missing[:3]}")
        ws = set(want)
        keys = [k for k in keys if k in ws]
        info["targets_file"] = tf
        info["targets_file_sha256"] = hashlib.sha256("\n".join(keys).encode("utf-8")).hexdigest()
        info["targets_file_n"] = len(keys)
    if args.limit:
        keys = keys[:int(args.limit)]
        info["limit"] = int(args.limit)
    return keys, info


def _device(args: argparse.Namespace) -> str:
    dev = str(args.device)
    # A caller that names no stage (a programmatic Namespace) gets the DEFAULT stage's stanza, which
    # is still read and enforced; this is a default, not a skipped check.
    stage = getattr(args, "stage", DEFAULT_STAGE)
    gate = _gate(stage=stage)
    hosts = [str(h) for h in (gate.get("draw_hosts") or (DRAW_HOST,))]
    if dev.startswith("cuda") and socket.gethostname() not in hosts:
        why = role_admission(gate, hosts, dev)
        if why:
            raise SystemExit(f"--device {dev} on {socket.gethostname()}: [{stage}]'s draws run on {hosts} "
                             f"only (draw_hosts): {why}. What must be ONE card's (GAP-M7-008) is the "
                             "stanza's draw_card_unit, which v5e-score's draw_host row checks")
    return dev


def role_admission(gate: Mapping[str, Any], hosts: Sequence[str], dev: str) -> str:
    """'' iff THIS host is admitted to draw by ROLE: `draw_hosts` names `role:<role>` (the maintainer,
    2026-11-01: rented RTX 4090s, whose hostnames are container ids), this host's config (`SCMD_HOST`)
    has that role, and its admission record (`scmd.eval.admission`) passes on this boot and card
    against the stanza's pre-registered `draw_admission_tflops_min`. Otherwise the reason it is not."""
    roles = sorted(h[len("role:"):] for h in hosts if h.startswith("role:"))
    if not roles:
        return "this hostname is not listed and the stanza admits no role"
    from scmd.common.paths import load_host_config
    from scmd.eval import admission

    cfg = load_host_config()
    if cfg.role not in roles:
        return f"host config {cfg.name!r} has role {cfg.role!r}, not one of the admitted roles {roles}"
    if gate.get("draw_admission_tflops_min") is None:
        return (f"the stanza admits role(s) {roles} but pre-registers no draw_admission_tflops_min, so "
                "no admission record can be judged")
    import torch

    d = torch.device(dev)
    idx = d.index if d.index is not None else torch.cuda.current_device()
    problems = admission.check(admission.load(cfg.data_root),
                               min_tflops=float(gate["draw_admission_tflops_min"]),
                               card=torch.cuda.get_device_name(idx), boot=admission.boot_id())
    return "; ".join(problems)


def _checkpoint(cfg: Any, args: argparse.Namespace, spec: Any, device: str,
                tree_vocab: Any = None) -> tuple[Any, Any, Any, dict]:
    from scmd.eval.smoke import load_eval_model

    model, ema, meta = load_eval_model(cfg, args.run, model_tier=spec.model_tier,
                                       step=(int(args.step) or None), device=device,
                                       **({"tree_vocab": tree_vocab} if tree_vocab is not None
                                          else {}))
    cr = meta.config_resolved
    spe = int((cr.get("derived") or {}).get("steps_per_epoch") or 0)
    rec = {"run": args.run, "step": int(meta.step), "steps_per_epoch": spe,
           "epochs_completed": (int(meta.step) // spe) if spe and int(meta.step) % spe == 0 else None,
           "run_epochs": int(cr.get("epochs")) if cr.get("epochs") is not None else None,
           "corpus_id": cr.get("corpus_id"), "ema_decay": float(meta.ema_decay),
           "ema_n_updates": getattr(meta, "ema_n_updates", None), "model_tier": spec.model_tier,
           "train_host": getattr(meta, "host", None), "git_sha": getattr(meta, "git_sha", None),
           # which run this is, from the checkpoint's OWN resolved config (the code-tree scorer
           # assigns arms by run tier and checks distinct_init; `tt_score`). That config is
           # `TrainConfig.resolved()`: `tier` and `seed` at top level and NO `run` table, so
           # `run.init_seed_from_run` is not recorded and the init seed is UNKNOWN here (None) —
           # never `init_seed_of`'s 0 for an absent table (WP-M V10-01).
           "run_seed": cr.get("seed"), "run_tier": cr.get("tier"),
           "init_seed": init_seed_of(cr) if "run" in cr else None}
    # The job is labelled with the --config's tier and seed (`cmd_v5e_draw`'s `common`; the scorer
    # assigns arms by them), so a --config naming another run than the checkpoint is REFUSED. Both
    # are `TrainConfig` fields, recorded by every checkpoint since 2026-08-03 (V12-04).
    for what, mine, theirs in (("tier", spec.tier, rec["run_tier"]), ("seed", spec.seed, rec["run_seed"])):
        if theirs is not None and str(theirs) != str(mine):
            raise SystemExit(f"run {args.run}: the checkpoint was trained as run {what} {theirs!r} "
                             f"but the --config names {mine!r}; draw it under its own config")
    return model, ema, meta, rec


def code_identity() -> dict[str, Any]:
    """The tree that DRAWS (STAGE-B-SCOPE §2.5; WP-S1, the measurement contract): its HEAD
    (`ids.git_sha`, `"unknown"` when there is no commit to name) and whether it was dirty
    (`ids.git_dirty`; unknown state counts as dirty). Before this, a job's drawing commit had to be
    inferred (X-064's exp/seq-early-exit 7c59675). In every `v5e-draw` manifest's common block, model
    draws and text controls alike, WRITTEN UNCONDITIONALLY (the one manifest field the contract adds
    to every job; port of the Stage-B branch's e5f4c1b)."""
    from scmd.common.ids import git_dirty, git_sha
    from scmd.common.paths import repo_root

    root = repo_root()
    return {"code_git_sha": git_sha(root), "code_git_dirty": git_dirty(root)}


def init_seed_of(resolved: Any) -> int | None:
    """The `ScmdConfig.init_seed` a run built its weights with, from its resolved config — exactly
    `scmd.train.run`'s rule at `build_model(..., **seed_kw)`: `init_seed = seed` when
    `run.init_seed_from_run` is true, else the override is not passed and `ScmdConfig.init_seed`
    keeps its default, 0. An absent `init_seed_from_run` is False (`_OPTIONAL_DEFAULTS`), which is
    what every run before the key existed did. `None` only when the config carries no seed."""
    if not resolved or resolved.get("seed") is None:
        return None
    if bool((resolved.get("run") or {}).get("init_seed_from_run", False)):
        return int(resolved["seed"])
    return 0


def check_checkpoint_view(args: argparse.Namespace, ck: dict, vman: dict) -> None:
    """The checkpoint was trained on this view — and, for a `--sampler tree` job, on the sidecar the
    draw grows its trees with. A flat checkpoint's `corpus_id` is the `view_id`; a code-tree run's
    folds the view with its sidecar's manifest sha (`scmd.train.tree.identity`), so it is recomputed
    from `--tree-sidecar` (`scmd.train.tree.check_checkpoint_corpus`), never compared to the bare
    `view_id` — which refused EVERY tree checkpoint. `args.tree_sidecar` is absent or empty on a flat
    job (`check_sampler_args` refuses it there), so a flat job's check is the one it always was."""
    from scmd.train.tree import TreeError, check_checkpoint_corpus

    try:
        check_checkpoint_corpus(ck.get("corpus_id"), view_id=vman["view_id"],
                                sidecar=(str(getattr(args, "tree_sidecar", "") or "") or None))
    except TreeError as exc:
        raise SystemExit(f"run {args.run}: {exc}") from exc


# ══ v5e-population ═══════════════════════════════════════════════════════════════════════════════
def _n_per_slice(args: argparse.Namespace) -> int | dict[str, int]:
    """`--n-per-slice 200` or `--n-per-slice mathlib=200,p2m=200,init=50` (unnamed slices take `--n`)."""
    raw = str(getattr(args, "n_per_slice", "") or "")
    if not raw:
        return int(args.n)
    if "=" not in raw:
        return int(raw)
    from scmd.common.schemas import V6_SLICES
    out = {sl: int(args.n) for sl in V6_SLICES}
    for part in raw.split(","):
        k, v = part.split("=", 1)
        if k.strip() not in V6_SLICES:
            raise SystemExit(f"--n-per-slice names {k.strip()!r}, not a v6 slice {list(V6_SLICES)}")
        out[k.strip()] = int(v)
    return out


def cmd_v5e_population(args: argparse.Namespace) -> int:
    from scmd.common.paths import repo_root
    from scmd.eval import v5e_population as P

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if getattr(args, "slices", False):
        # corpus v6: one population per slice, from the view's own slice splits; no heldout600
        # continuity block (the frozen 600 are corpus_v2's, and a v6 slice is not that population).
        entries = P.draw_slice_populations(args.view, n_per_slice=_n_per_slice(args), seed=int(args.seed))
        doc = P.fixture_doc_slices(entries, final=bool(args.final))
        out.write_text(json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
        for sl, e in entries.items():
            _log(f"{sl}: {e['n']} rows ({e['by_family']}) sha {e['names_sha256'][:16]}")
        _log(f"view {next(iter(entries.values()))['view_id'][:16]} -> {out} (final = {bool(args.final)})")
        return 0
    h600: list[str] = []
    if not getattr(args, "no_heldout600", False):
        # OPTIONAL since v6 (M7 brief (a) 8): a view whose rows are not corpus_v2's has nothing for
        # the continuity block to land on; `--no-heldout600` skips it and the block is null.
        pops = json.loads((repo_root() / "tests/fixtures/eval_populations.json").read_text("utf-8"))
        h600 = pops["populations"]["heldout600"]["names"]
    d = P.draw_population(args.view, n=int(args.n), seed=int(args.seed), heldout600=h600)
    doc = P.fixture_doc(d["test1000"], d["heldout600_continuity"], final=bool(args.final))
    out.write_text(json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    e = d["test1000"]
    _log(f"{e['n']} rows ({e['by_family']}) of view {e['view_id'][:16]} ({e['view_stage']}), "
         f"sha {e['names_sha256']} -> {out} (final = {bool(args.final)})")
    return 0


# ══ v5e-draw ═════════════════════════════════════════════════════════════════════════════════════
#: `--sampler`: the flat `ConfidenceSampler` (every [S43f] draw), code-tree training's
#: `TreeSampler`, or X-074's `ArSampler` — left-to-right on a FLAT checkpoint trained with
#: `run.arm = "ar"`.
SAMPLERS = ("confidence", "tree", "ar", "dv")
#: the flat-only knobs and their off values: under `--sampler tree` or `--sampler ar` a non-default
#: one is refused, because neither sampler reads it as `ConfidenceSampler` does and an ignored flag
#: would mislabel the job. (`ArSampler` has its own `early_exit` and `compact`; `ar_sampler` fixes
#: them, so the `ConfidenceSampler` flags of those names are refused there too — see `ar_sampler`.)
_FLAT_KNOBS = (("syntax", "off"), ("max_take_per_step", 0), ("seq_prefix_frac", 0.0),
               ("seq_prefix_order", "confidence"), ("schedule_domain", "block"), ("compact", False),
               ("shared_memory", False), ("early_exit", False), ("ptr_first", False),
               ("ptr_temperature", None), ("ptr_slots_min", 0), ("abort_after_step", 0),
               ("precision", "fp32"))
#: `--steps`'s default: `ConfidenceSampler`'s denoising budget. An AR draw takes one decoder pass
#: per position (up to its exact early exit), so a non-default `--steps` under `--sampler ar` is
#: refused, and the draw records `steps = 0`.
DRAW_STEPS_DEFAULT = 32


def confidence_knobs(args: argparse.Namespace) -> dict[str, Any]:
    """The `ConfidenceSampler` knobs a `v5e-draw` job sets, as `SamplerConfig` kwargs: each defaults
    to `SamplerConfig`'s own default, and a knob is returned only when it differs, so a default job's
    manifest is the shape every [S43f] manifest has and its draws are bitwise the campaign's (X-064
    M0's schedule knobs; WP-J's pointer knobs, X-087 (iv))."""
    from scmd.model.sample import SamplerConfig

    pt = getattr(args, "ptr_temperature", None)
    return {k: v for k, v in (("max_take_per_step", int(args.max_take_per_step)),
                              ("seq_prefix_frac", float(args.seq_prefix_frac)),
                              ("seq_prefix_order", str(args.seq_prefix_order)),
                              ("schedule_domain", str(args.schedule_domain)),
                              ("early_exit", bool(args.early_exit)),
                              ("compact", bool(getattr(args, "compact", False))),
                              ("shared_memory", bool(getattr(args, "shared_memory", False))),
                              ("ptr_first", bool(getattr(args, "ptr_first", False))),
                              ("ptr_temperature", None if pt is None else float(pt)),
                              ("ptr_slots_min", int(getattr(args, "ptr_slots_min", 0) or 0)),
                              ("abort_after_step", int(getattr(args, "abort_after_step", 0) or 0)))
            if v != getattr(SamplerConfig, k)}


def check_l1seq_budget(args: argparse.Namespace) -> int | None:
    """R22 / WP-M V10-02 option A: the l1seq sampler's step budget is the MODEL'S `Ly`, refused at
    draw. Returns the model's `Ly` when the job is an l1seq model draw that passes, None when the rule
    does not apply; raises `SystemExit` before the view, the checkpoint or any draw is touched.

    l1seq is `ConfidenceSampler` with `--syntax l1 --max-take-per-step 1`: one position finalised per
    step, so it is SEQUENTIAL only with one step per position. The loop runs exactly `--steps` steps
    and the last takes everything left (`SamplerConfig.max_take_per_step`), so at the default
    `--steps 32` on pilot_v6 (`Ly` 512) every proof longer than 31 tokens had its remainder committed
    in parallel at step 32 — and the job was labelled `l1seq/steps=32` and drawn, its mismatch with
    the stanza's `sampler_steps` found only at score time, after the campaign. The controls
    (`--gold`, `--gold-corrupt`) decode the view's gold and run no sampler, and the tree / AR / DV
    samplers refuse these knobs themselves (`check_sampler_args`), so the rule reads model draws by
    the confidence sampler only. The model tier is read from the --config alone (no view, no host
    data), so the refusal costs a TOML parse. The score-time pin stays the stanza's `sampler_steps`."""
    if str(getattr(args, "sampler", "confidence")) != "confidence" or args.gold or args.gold_corrupt:
        return None
    if str(args.syntax) != "l1" or int(args.max_take_per_step) != 1:
        return None
    from scmd.model.scmd import TIERS
    from scmd.train.run import RunSpec

    spec = RunSpec.load(Path(args.config), list(args.set or ()))
    tier = TIERS.get(spec.model_tier)
    if tier is None:
        raise SystemExit(f"--config {args.config}: model tier {spec.model_tier!r} is not registered; "
                         "the l1seq budget (its Ly) cannot be read")
    ly = int(tier.ly)
    if int(args.steps) < ly:
        raise SystemExit(f"l1seq (--syntax l1 --max-take-per-step 1) with --steps {int(args.steps)} is "
                         f"below the model's Ly {ly} ({spec.model_tier}, --config {args.config}): the "
                         f"last step would commit the rest of any longer proof in parallel, so the "
                         f"draw is not sequential (R22 / WP-M V10-02). Draw with --steps {ly}.")
    return ly


def confidence_sampler_entry(dcfg: Any, knobs: Mapping[str, Any]) -> dict[str, Any]:
    """The manifest's `sampler` block for a `ConfidenceSampler` job: every knob it set, and — when
    `ptr_slots_min` is set — the module constant that rule reads (`PTR_SLOTS_TOPK`), so the scorer's
    `sampler_signature` (`v5e_score`) sees a change to it as a different sampler. The pointer knobs
    are NOT in `v5e_score.SAMPLER_PERF_KNOBS`: a job drawn with any of them on is another sampler,
    and the bridge's like-for-like rule refuses to pair it with one drawn without."""
    from scmd.model.sample import PTR_SLOTS_TOPK

    # perf/draw-speed: `precision` (a `DrawConfig` field, not a sampler one) is recorded HERE too when
    # it is not fp32, because the scorer's `sampler_signature` reads this block and nothing else — a
    # bf16 job must never be paired with an fp32 one. `abort_after_step` arrives through `knobs`.
    prec = getattr(dcfg, "precision", "fp32")
    return {"class": "ConfidenceSampler", "steps": dcfg.steps, "temperature": dcfg.temperature,
            **({"syntax": dcfg.syntax} if dcfg.syntax != "off" else {}), **dict(knobs),
            **({"ptr_slots_topk": PTR_SLOTS_TOPK} if "ptr_slots_min" in knobs else {}),
            **({"precision": prec} if prec != "fp32" else {})}


def check_sampler_args(args: argparse.Namespace) -> bool:
    """`True` for a tree job. Refuses a tree flag on a flat job, a flat knob on a tree job, a tree job
    without its sidecar, and the text controls (`--gold`, `--gold-corrupt`) on a tree job — the
    tree's positive control is `tools/measure/tree_gold_control.py`, through `tree_print`.

    `--sampler ar` (X-074) is a flat job — `False` — and refuses every `ConfidenceSampler` knob and
    a non-default `--steps`. The text controls stay legal there: they decode the view's gold, never
    the model, so they are the same control for both flat arms."""
    from scmd.model.tree_sample import DEFAULT_POLICY

    sampler = str(getattr(args, "sampler", "confidence"))
    tree = sampler == "tree"
    tflags = {"--tree-sidecar": str(getattr(args, "tree_sidecar", "") or ""),
              "--tree-policy": "" if getattr(args, "tree_policy", DEFAULT_POLICY) == DEFAULT_POLICY
              else str(args.tree_policy),
              "--tree-max-steps": int(getattr(args, "tree_max_steps", 0) or 0),
              "--tree-ln": int(getattr(args, "tree_ln", 0) or 0)}
    if not tree:
        bad = [f for f, v in tflags.items() if v]
        if bad:
            raise SystemExit(f"{', '.join(bad)} without --sampler tree does nothing; refused")
        if sampler == "dv":
            # A6: DvSampler reads --steps, --temperature and --syntax (the l1 grammar mapped onto
            # the joint columns) and — WP-P6 — --early-exit (its own exact exit,
            # `DvSamplerConfig.early_exit`; `check_dv_early_exit` holds its budget); every other
            # ConfidenceSampler knob is refused, not ignored
            bad = [k for k, off in _FLAT_KNOBS
                   if k not in ("syntax", "early_exit") and getattr(args, k, off) != off]
            if bad:
                raise SystemExit(f"ConfidenceSampler knob(s) {bad} with --sampler dv: DvSampler reads "
                                 "--steps, --temperature, --syntax and --early-exit only; refused "
                                 "rather than ignored")
        if sampler == "ar":
            bad = [k for k, off in _FLAT_KNOBS if getattr(args, k, off) != off]
            if bad:
                raise SystemExit(
                    f"ConfidenceSampler knob(s) {bad} with --sampler ar: ArSampler reads none of "
                    "them (its own exact early exit is always on and its compact is off, see "
                    "ar_sampler); refused rather than ignored")
            if int(getattr(args, "steps", DRAW_STEPS_DEFAULT)) != DRAW_STEPS_DEFAULT:
                raise SystemExit("--steps is ConfidenceSampler's denoising budget; an AR draw "
                                 "takes one decoder pass per position, so --steps with --sampler "
                                 "ar is refused")
        return False
    if not tflags["--tree-sidecar"]:
        raise SystemExit("--sampler tree needs --tree-sidecar <scmd-tree/1 dir>: the vocabulary, "
                         "grammar and legality the trees are grown with (D25)")
    if getattr(args, "gold", False) or int(getattr(args, "gold_corrupt", 0) or 0):
        raise SystemExit("--gold / --gold-corrupt are the flat TEXT controls; a tree job's positive "
                         "control is tools/measure/tree_gold_control.py")
    bad = [k for k, off in _FLAT_KNOBS if getattr(args, k, off) != off]
    if bad:
        raise SystemExit(f"flat-sampler knob(s) {bad} with --sampler tree: TreeSampler has none of "
                         "them; refused rather than ignored")
    return True


def check_stageb_args(args: argparse.Namespace) -> None:
    """Stage B's draw flags (the Stage-B pre-registration, branch v6/stage-b-probes at 7972732; its
    document is on that branch), ported for WP-S1's measurement contract (M4), refused up front where
    they cannot mean what they say — never ignored. Every one is inert at its default
    (`tests/unit/test_stageb_inert.py`).

    `--record-ids` records a canvas per draw (`v5e_draw.id_fields`) — the confidence sampler's,
    `--sampler ar`'s (X-074: `ArSampler.resolved_at` is the position index, so the fields read
    alike) and `--sampler dv`'s (A6's joint columns, `v5e_draw.dv_id_fields`, with `ptr_consts`: the
    constants its entry pointers name, which only the served example knows). Refused under
    `--sampler tree` (no canvas: a tree is recorded instead) and on the text controls (`--gold`,
    `--gold-corrupt`), which decode the view's gold and sample nothing."""
    sampler = str(getattr(args, "sampler", "confidence"))
    controls = bool(getattr(args, "gold", False) or int(getattr(args, "gold_corrupt", 0) or 0))
    if getattr(args, "record_ids", False):
        if sampler == "tree":
            raise SystemExit("--record-ids with --sampler tree: a tree draw records its tree, not a "
                             "canvas")
        if controls:
            raise SystemExit("--record-ids with --gold/--gold-corrupt: the text controls sample "
                             "nothing, so there is no canvas to record")


def check_speed_args(args: argparse.Namespace) -> None:
    """perf/draw-speed's two protocol flags, refused up front where they cannot mean what they say.
    `--precision bf16` and `--abort-after-step` change the SAMPLE (each is in the manifest's
    `sampler` block, so the scorer pairs such a job only with its own kind); both are defined for
    the flat `ConfidenceSampler` model draw alone — the other samplers refuse them through
    `_FLAT_KNOBS` (`check_sampler_args`), the text controls sample nothing, and a bf16 draw is a
    CUDA draw (`v5e_draw.precision_context`)."""
    prec = str(getattr(args, "precision", "fp32"))
    cap = int(getattr(args, "abort_after_step", 0) or 0)
    if (prec != "fp32" or cap) and (getattr(args, "gold", False)
                                    or int(getattr(args, "gold_corrupt", 0) or 0)):
        raise SystemExit("--precision / --abort-after-step with --gold/--gold-corrupt: the text "
                         "controls decode the view's gold and sample nothing; refused")
    if cap and not getattr(args, "early_exit", False):
        raise SystemExit("--abort-after-step needs --early-exit (the cap exits through it)")


def tree_sampler(args: argparse.Namespace, src: Any, model: Any, vocab: Any,
                 dcfg: Any, tok: Any) -> tuple[Any, dict[str, Any]]:
    """`(TreeSampler, its manifest entry)` for a tree job. The layout is the source's (`IdLayout`)
    with the sidecar vocabulary's `n_cons` (D25); `ln` defaults to the model's `tree_ln`."""
    from scmd.data.tree.types import TreeLayout
    from scmd.model.tree_sample import TreeSampler, render_safe_tables

    lay = src.layout
    tl = TreeLayout(vocab_size=int(lay.vocab_size), n_core=int(lay.n_core), k_max=int(lay.k_max),
                    H=int(lay.H), n_cons=int(vocab.n_cons))
    ln = int(args.tree_ln or 0) or int(model.cfg.tree_ln)
    # RENDER-SAFE (tree_sample, "WHAT THE RENDERER CAN WRITE"): every leaf narrowed to what the
    # renderer writes at its slot, core rows naming no constant dropped, escapes under the l1 grammar.
    # D27: `render_safe_tables` is the call `scmd.train.tree.TreeSource` trains under — one mask.
    leg = render_safe_tables(vocab, tl, tok, core=list(src.asm.arm.core))
    lc = leg.leaf_cats
    smp = TreeSampler(vocab, tl, policy=str(args.tree_policy), temperature=float(dcfg.temperature),
                      max_steps=int(args.tree_max_steps or 0) or None, ln=ln, legality=leg)
    entry = {"class": "TreeSampler", "policy": smp.policy, "temperature": smp.temperature,
             "ln": smp.ln, "max_steps": smp.max_steps, "sidecar": str(args.tree_sidecar),
             "n_cons": int(vocab.n_cons), "n_slots": int(vocab.n_slots),
             "render_safe": {"leaf_cats": lc.summary(), "escape_grammar": "l1 (scmd.model.syntax)",
                             "core_named_only": True}}
    return smp, entry


def check_sampler_arm(sampler: str, *, causal: bool, tree: bool, where: str, dv: bool = False) -> None:
    """The sampler matches the arm the checkpoint was trained as — refused up front, with the fix,
    rather than as a `require_arm` error a whole checkpoint load later. Called twice: on the
    `--config`'s `run.arm` before the load, and on the LOADED model's `cfg.causal` after it
    (`load_eval_model` builds causal from the checkpoint's own recorded arm, which is the truth).

    `--sampler ar` needs a causal FLAT model. `--sampler confidence` needs a bidirectional one.
    `--sampler tree` on a causal tree model is the TreeAr control (X-068, `preorder`), which
    `TreeSampler` serves and checks itself; on a causal FLAT model it is refused here."""
    if sampler == "dv" or dv:
        if sampler != "dv":
            raise SystemExit(f"--sampler {sampler} on an A6 (DV) {where}: its output is A6's joint "
                             "columns (declaration pointers, ALLOCATE); draw it with --sampler dv")
        if not dv:
            raise SystemExit(f"--sampler dv on a non-DV {where}: DvSampler reads encode_dv / "
                             "decode_dv, which only an A6 (dv=True) model has")
        if causal or tree:
            raise SystemExit(f"--sampler dv on a causal or tree {where}: A6 is neither")
        return
    if sampler == "ar":
        if not causal:
            raise SystemExit(f"--sampler ar on a non-causal {where}: ArSampler decodes left to "
                             "right and needs a model trained with run.arm = 'ar' (a "
                             "bidirectional decoder would read its own answer); use --sampler "
                             "confidence")
        if tree:
            raise SystemExit(f"--sampler ar on a tree {where}: the tree AR control (TreeAr) is "
                             "drawn with --sampler tree --tree-policy preorder")
        return
    if causal and not tree:
        raise SystemExit(f"--sampler {sampler} on a causal (run.arm = 'ar') flat {where}: "
                         f"{'ConfidenceSampler' if sampler == 'confidence' else 'TreeSampler'} "
                         "denoises with a bidirectional decoder; draw an AR checkpoint with "
                         "--sampler ar")


def ar_sampler(dcfg: Any) -> tuple[Any, dict[str, Any]]:
    """`(ArSampler, its manifest entry)` for an AR job (X-074).

    `eos_id = EOS_ID` (the natural-AR arm learns `<eos>`, ruled 2026-10-13) and `early_exit = True`:
    the AR early exit is EXACT — `y` and the generator state are bitwise the full loop's
    (`ArSampler` docstring, `test_model_sample_ar_early_exit.py`) — so it costs nothing a draw
    records.
    `compact = False`: its per-row half is bitwise only where `decode(enc[rows], y[rows]) ==
    decode(enc, y)[rows]`, exact on the stub and NOT yet measured on a real checkpoint, which the
    docstring requires before use. Every other knob is `ArSampler`'s default and is recorded, so
    the manifest says exactly which termination rules the draw ran under."""
    from scmd.common.schemas import EOS_ID
    from scmd.model.sample import ArSampler

    smp = ArSampler(eos_id=EOS_ID, early_exit=True, compact=False,
                    temperature=float(dcfg.temperature))
    entry = {"class": "ArSampler", "temperature": smp.temperature, "eos_id": smp.eos_id,
             "early_exit": smp.early_exit, "compact": smp.compact, "bos_id": smp.bos_id,
             "honour_pad_argmax": smp.honour_pad_argmax, "pad_draw_policy": smp.pad_draw_policy,
             "top_p": smp.top_p, "top_k": smp.top_k, "pad_logit_bias": smp.pad_logit_bias}
    return smp, entry


def dv_sampler(dcfg: Any, *, early_exit: bool = False) -> tuple[Any, dict[str, Any]]:
    """`(DvSampler, its manifest entry)` for an A6 job (X-083, WP-E3). The entry's class makes
    `v5e_score.sampler_signature` read `DvSampler/…`, so an A6 job is never paired with a flat one as
    "the same sampler"; `syntax` is recorded only when the l1 grammar is on, as for a flat job.
    `early_exit` (WP-P6, `--early-exit`: `DvSamplerConfig.early_exit`, bitwise the full loop) is
    recorded only when on, so every earlier A6 manifest keeps its shape; it is a performance knob
    (`v5e_score.SAMPLER_PERF_KNOBS`) and never enters the signature."""
    from scmd.model.dv_sample import DvSampler, DvSamplerConfig

    smp = DvSampler(DvSamplerConfig(steps=int(dcfg.steps), temperature=float(dcfg.temperature),
                                    early_exit=bool(early_exit)))
    entry = {"class": "DvSampler", "steps": smp.cfg.steps, "temperature": smp.cfg.temperature,
             **({"syntax": dcfg.syntax} if dcfg.syntax != "off" else {}),
             **({"early_exit": True} if smp.cfg.early_exit else {}),
             "decoder": "decode2.decode_proof_dv (numbering derived after decoding; fresh canonical "
                        "names; statement binders from the release's stmt_locals)"}
    return smp, entry


def check_dv_early_exit(args: argparse.Namespace) -> int | None:
    """WP-P6: `--sampler dv --early-exit` at `--temperature > 0` is exact only at `--steps >= Ly`
    (`DvSamplerConfig.early_exit`: one take per row per step, so the generator's remaining use is
    known without the model). `DvSampler.sample` refuses the combination too, but only once the
    checkpoint is loaded and the first target is on the card; this refuses it from the --config's
    model tier alone (a TOML parse, `check_l1seq_budget`'s pattern), before anything loads. Returns
    the model's `Ly` when the flag is on and the job passes, None when the rule does not apply."""
    if str(getattr(args, "sampler", "confidence")) != "dv" or not bool(getattr(args, "early_exit", False)):
        return None
    from scmd.model.scmd import TIERS
    from scmd.train.run import RunSpec

    spec = RunSpec.load(Path(args.config), list(args.set or ()))
    tier = TIERS.get(spec.model_tier)
    if tier is None:
        raise SystemExit(f"--config {args.config}: model tier {spec.model_tier!r} is not registered; "
                         "the DV early exit's budget (its Ly) cannot be read")
    ly = int(tier.ly)
    if float(args.temperature) > 0.0 and int(args.steps) < ly:
        raise SystemExit(f"--sampler dv --early-exit at --temperature {float(args.temperature):g} needs "
                         f"steps >= Ly: --steps {int(args.steps)} is below the model's Ly {ly} "
                         f"({spec.model_tier}). Only at one take per row per step is the exit exact "
                         f"(DvSamplerConfig.early_exit); draw with --steps {ly}, or without --early-exit")
    return ly


def cmd_v5e_draw(args: argparse.Namespace) -> int:
    import torch

    from scmd.eval import v5e_draw as D
    from scmd.model.sample import ConfidenceSampler, SamplerConfig

    if args.threads:
        torch.set_num_threads(int(args.threads))
    check_stageb_args(args)
    check_speed_args(args)
    is_tree = check_sampler_args(args)
    is_ar = str(args.sampler) == "ar"
    is_dv = str(args.sampler) == "dv"
    if not (is_tree or is_ar or is_dv or args.gold or args.gold_corrupt):
        # refuse an impossible knob combination (e.g. --ptr-temperature at --temperature 0) before
        # a checkpoint is loaded, not after
        SamplerConfig(steps=int(args.steps), temperature=float(args.temperature),
                      **confidence_knobs(args))
        # R22 / V10-02: an l1seq draw below the model's Ly is refused here, before anything loads
        check_l1seq_budget(args)
    if is_dv and not (args.gold or args.gold_corrupt):
        # WP-P6: the DV early exit's budget, refused before anything loads
        check_dv_early_exit(args)
    abl = str(getattr(args, "ablation", "") or "")
    if abl and (args.gold or args.gold_corrupt or is_tree):
        raise SystemExit("--ablation deps_removed draws the MODEL with the gold slots deleted from "
                         "BASE; it is refused with --gold/--gold-corrupt (whose gold would cite "
                         "deleted slots) and on a tree job (the tree path's control is its own, "
                         "scmd/data/tree/assemble.py)")
    device = _device(args)
    if str(getattr(args, "precision", "fp32")) != "fp32" and not str(device).startswith("cuda"):
        raise SystemExit(f"--precision {args.precision} is a CUDA draw; the device is {device!r}")
    cfg, spec, src = _source(args)
    keys, pinfo = _keys(args, src)
    targets = D.rows_for(src.shard, src.splits_doc or json.loads(
        (src.shard.dir / "splits.json").read_text("utf-8")), keys)
    tok, tok_where = D.view_tokenizer(src.shard)
    vman = src.shard.manifest["view"]
    layer = _layer(args.release, vman["database_id"])
    # Names decoded as the view's gold oracle decodes them (bare where they resolve; view a45193d).
    bare_of = D.bare_resolvers(layer)
    src_dv = bool(getattr(src, "is_dv", False))
    if src_dv != is_dv and not (src_dv and (args.gold or args.gold_corrupt)):
        raise SystemExit(f"--sampler {args.sampler} with --config {args.config}: an A6 (DV) config is "
                         "drawn with --sampler dv, and --sampler dv needs an A6 config")
    stmt_names_of = D.dv_stmt_names_of(layer, src.shard) if src_dv else None
    dcfg = D.DrawConfig(n=1 if args.gold else int(args.n), steps=0 if is_ar else int(args.steps),
                        temperature=float(args.temperature), batch=int(args.batch),
                        draw_seed=int(args.draw_seed), load_seed=int(args.load_seed),
                        load_epoch=int(args.load_epoch), syntax=str(args.syntax),
                        oom_halve=bool(getattr(args, "oom_halve", False)),
                        record_ids=bool(getattr(args, "record_ids", False)),
                        precision=str(getattr(args, "precision", "fp32")))
    # `run_tier` and `init_seed` say WHICH RUN drew the job — `arm` is the VIEW's D7 core arm, `none`
    # for every code-tree arm alike — so the code-tree scorer can assign it (`tt_score`). Additive:
    # `v5e-score` reads neither. `init_seed` is the --config's (a control loads no weights; a model
    # job's checkpoint must carry this --config's tier and seed, `_checkpoint`), and is replaced
    # below only by a CHECKPOINT that records its own — none does today (`_checkpoint`).
    common = {"arm": src.info.get("arm"), "seed": int(spec.seed), "view_id": vman["view_id"], "database_id": vman["database_id"],
              "view_stage": src.shard.manifest.get("stage"), "tokenizer": tok_where,
              "core_sha256": src.info.get("core_sha256"), **pinfo, "argv": sys.argv[1:],
              "run_tier": spec.tier, "init_seed": init_seed_of(spec.resolved),
              "init_seed_source": "config", **code_identity()}
    if abl:
        # the scorer reads an ablated job as its own label, `<arm>+deps_removed` (`label_jobs`);
        # recorded only when set, so every other manifest keeps its shape
        common["ablation"] = abl
    out = Path(args.out)
    if args.gold or args.gold_corrupt:
        # THE CONTROLS: each target's gold proof (positive), or `--gold-corrupt K` near misses of it
        # (each gold pointer moved to another slot; negative). Decoded exactly as a draw is.
        out.mkdir(parents=True, exist_ok=True)
        f = out / "draws.jsonl"
        if f.exists():
            raise SystemExit(f"{f} exists; write-once")
        t0 = time.time()
        n_excluded = 0
        with open(f, "w", encoding="utf-8") as fh:
            for key, row in targets:
                a = (None if src_dv else
                     src.asm.assemble(int(row), seed=dcfg.load_seed, epoch=dcfg.load_epoch))
                c_row = int(src.shard.const[int(row)]) if src_dv else int(a.const_id)
                try:
                    if src_dv:
                        # A6's controls: the example's own gold columns, decoded as a draw is
                        kw = {"tok": tok, "name_parts": layer.parts, "bare_of": bare_of,
                              "stmt_names_of": stmt_names_of}
                        texts = ([D.gold_text_dv(src, row, dcfg, **kw)] if args.gold else
                                 D.corrupted_gold_dv(src, row, dcfg, int(args.gold_corrupt), **kw))
                    else:
                        texts = ([D.gold_text(src, row, dcfg, tok=tok, name_parts=layer.parts,
                                              bare_of=bare_of)]
                                 if args.gold else
                                 D.corrupted_gold(src, row, dcfg, int(args.gold_corrupt), tok=tok,
                                                  name_parts=layer.parts, bare_of=bare_of))
                    errs = [None] * len(texts)
                except Exception as e:  # noqa: BLE001
                    texts, errs = [None], [f"{type(e).__name__}: {str(e)[:200]}"]
                if not texts:
                    # Nothing to corrupt (no gold pointer, or one slot): recorded as EXCLUDED so the
                    # control's denominator is explicit, and never counted as a decode error.
                    n_excluded += 1
                    fh.write(json.dumps({"target": key, "row": int(row), "c": c_row, "draw": 0,
                                         "text": None, "proof_sha": None, "decode_error": None,
                                         "excluded": EXCLUDED_NO_POINTER},
                                        ensure_ascii=False, sort_keys=True) + "\n")
                # S50 #20: a control carries the BASE it was decoded under, as a draw does — an A6
                # control its example's shown entries (WP-P6, `v5e_draw.dv_record_base`)
                bf = (D.dv_record_base(src, row, dcfg) if src_dv else
                      D.base_fields(a.const_id, a.slot_consts, src.asm.arm.core, layout=src.layout,
                                    used=a.proof, load=(dcfg.load_seed, dcfg.load_epoch)))
                for j, (t, err) in enumerate(zip(texts, errs)):
                    fh.write(json.dumps({"target": key, "row": int(row), "c": c_row, "draw": j,
                                         "text": t, "proof_sha": None if t is None else D.proof_sha(t),
                                         "decode_error": err, **bf},
                                        ensure_ascii=False, sort_keys=True) + "\n")
        kind = "gold" if args.gold else f"corrupted_gold x{int(args.gold_corrupt)}"
        man = {"format": D.FORMAT, "gold": kind, **common, "draw": dcfg.as_dict(),
               "n_targets": len(targets), "n_excluded_no_pointer": n_excluded,
               "wall_s": round(time.time() - t0, 1),
               "identity": {"host": socket.gethostname()},
               "draws_sha256": D.write_sha256_sidecar(f)}
        man["core"] = [] if src_dv else D.core_list(src)      # A6: no core rows (R5; WP-P6)
        (out / "manifest.json").write_text(json.dumps(man, indent=1, sort_keys=True) + "\n", "utf-8")
        D.write_sha256_sidecar(out / "manifest.json")
        _log(f"{kind.upper()}: {len(targets)} targets ({n_excluded} excluded, no pointer to move) -> {f}")
        return 0
    from scmd.model.scmd import TIERS
    check_sampler_arm(str(args.sampler), causal=(spec.arm == "ar"),
                      tree=bool(getattr(TIERS.get(spec.model_tier), "tree", False)),
                      where=f"--config ({args.config}: run.arm = {spec.arm!r})",
                      dv=bool(getattr(TIERS.get(spec.model_tier), "dv", False)))
    shard = None
    if is_tree:
        from scmd.data.tree.shard import TreeShard
        # The load guard (view §1.6): the sidecar must be the one built on THIS view, its splits
        # and — for a campaign population — this population.
        shard = TreeShard(args.tree_sidecar, view=src.shard,
                          population_sha=None if pinfo.get("development") else pinfo["population_sha"])
    model, ema, meta, ck = _checkpoint(cfg, args, spec, device,
                                       tree_vocab=shard.vocab if shard is not None else None)
    # The one corpus check (tt2/integration): a flat job compares the checkpoint to view_id, a tree
    # job to tree_corpus_id(view_id, --tree-sidecar), so the sidecar grown with is the one trained on.
    check_checkpoint_view(args, ck, vman)
    if ck.get("init_seed") is not None:
        common.update(init_seed=ck["init_seed"], init_seed_source="checkpoint config_resolved")
    check_sampler_arm(str(args.sampler), causal=bool(model.cfg.causal),
                      tree=bool(getattr(model.cfg, "tree", False)),
                      where=f"checkpoint (run {args.run})", dv=bool(getattr(model.cfg, "dv", False)))
    if is_dv:
        sampler, entry = dv_sampler(dcfg, early_exit=bool(getattr(args, "early_exit", False)))
        man = D.run_draws(model, ema, src, targets, dcfg, sampler=sampler, tok=tok,
                          name_parts=layer.parts, device=device, out=out,
                          manifest={**common, "checkpoint": ck, "ema": True, "sampler": entry},
                          progress=_log if args.verbose else None, bare_of=bare_of,
                          stmt_names_of=stmt_names_of)
        _log(f"{man['n_candidates']} A6 candidates ({man['n_targets']} targets x {dcfg.n}), "
             f"{man['decode_errors']} undecodable ({man.get('dv_refused_targets', 0)} targets refused "
             f"at the load), {man['wall_s']} s on {man['draw_identity']} -> {out}")
        return 0
    if is_ar:
        sampler, entry = ar_sampler(dcfg)
        # `common["arm"]` is the VIEW's D7 core arm ("none" for X-074, as for its X-066 control),
        # not the training arm, so the AR job also records `run_arm` — the only manifest key that
        # tells the two flat arms' draws apart. Added on this branch only, so every existing
        # manifest keeps its shape.
        man = D.run_draws(model, ema, src, targets, dcfg, sampler=sampler, tok=tok,
                          name_parts=layer.parts, device=device, out=out,
                          manifest={**common, "run_arm": "ar", "checkpoint": ck, "ema": True,
                                    "sampler": entry},
                          progress=_log if args.verbose else None, bare_of=bare_of)
        _log(f"{man['n_candidates']} AR candidates ({man['n_targets']} targets x {dcfg.n}), "
             f"{man['decode_errors']} undecodable, {man['wall_s']} s ({man['s_per_candidate']} s "
             f"each) on {man['draw_identity']} -> {out}")
        return 0
    if is_tree:
        sampler, entry = tree_sampler(args, src, model, shard.vocab, dcfg, tok)
        entry["vocab_sha"] = shard.manifest["vocab_sha"]
        man = D.run_draws(model, ema, src, targets, dcfg, sampler=sampler, tok=tok,
                          name_parts=layer.parts, device=device, out=out,
                          manifest={**common, "checkpoint": ck, "ema": True, "sampler": entry},
                          progress=_log if args.verbose else None, bare_of=bare_of)
        _log(f"{man['n_candidates']} TREE candidates ({man['n_targets']} targets x {dcfg.n}, "
             f"{entry['policy']}), {man['decode_errors']} unfinished, {man['wall_s']} s "
             f"({man['s_per_candidate']} s each) on {man['draw_identity']} -> {out}")
        return 0
    # X-064 M0's schedule knobs and WP-J's pointer knobs (`confidence_knobs`): recorded in the
    # manifest only when they differ from SamplerConfig's defaults.
    knobs = confidence_knobs(args)
    sampler = ConfidenceSampler(SamplerConfig(steps=dcfg.steps, temperature=dcfg.temperature, **knobs))
    man = D.run_draws(model, ema, src, targets, dcfg, sampler=sampler, tok=tok,
                      name_parts=layer.parts, device=device, out=out,
                      manifest={**common, "checkpoint": ck, "ema": True,
                                "sampler": confidence_sampler_entry(dcfg, knobs)},
                      progress=_log if args.verbose else None, bare_of=bare_of)
    _log(f"{man['n_candidates']} candidates ({man['n_targets']} targets x {dcfg.n}), "
         f"{man['decode_errors']} undecodable, {man['wall_s']} s ({man['s_per_candidate']} s each) "
         f"on {man['draw_identity']} -> {out}")
    return 0


# ══ v5e-strata ═══════════════════════════════════════════════════════════════════════════════════
def cmd_v5e_strata(args: argparse.Namespace) -> int:
    """WP-S1 (the measurement contract, M1/M4): per target of each population, its gold length, D0 /
    NEAR1 twin status against the view's all-splits-train rows, module and gold citations
    (`scmd.eval.strata`), written once to `<campaign>/strata/<prefix><slice>.json`. One pass per VIEW
    (the train index is built once); the view is read through `Shard2`, `rows_for` and
    `view_tokenizer` only. A missing view, a population drawn on another view, a key the view lacks or
    a target outside its slice's held-out modules is REFUSED, never skipped."""
    from scmd.data.view.shard2 import Shard2
    from scmd.eval import strata as ST
    from scmd.eval import v5e_draw as D
    from scmd.eval import v5e_population as P

    vdir = Path(args.view)
    if not (vdir / "manifest.json").is_file():
        raise SystemExit(f"--view {vdir}: no view there (no manifest.json); strata are read off a built "
                         "view and are never skipped")
    shard = Shard2(vdir)
    splits_path = vdir / "splits.json"
    if not splits_path.is_file():
        raise SystemExit(f"--view {vdir}: no splits.json; twin status needs the train side")
    splits_doc = json.loads(splits_path.read_text("utf-8"))
    tok, where = D.view_tokenizer(shard)
    doc = P.load_fixture(args.population)
    keys = list(args.population_key or ()) or sorted(doc["populations"])
    pops = {k: P.population_entry(doc, k, where=str(args.population)) for k in keys}
    try:
        out = ST.compute(shard, tok, splits_doc, pops, tokenizer_where=where, progress=_log)
        for k in keys:
            out[k]["population"] = str(args.population)
            out[k].update(code_identity())
            p = ST.write(args.campaign, out[k], prefix=str(args.prefix or ""))
            c = out[k]["counts"]
            _log(f"STRATA {k}: {out[k]['n_targets']} targets, buckets {c['by_bucket']}, twins "
                 f"{c['twins']} vs {out[k]['n_train']} train rows -> {p}")
    except ST.StrataError as e:
        raise SystemExit(f"v5e-strata: {e}") from e
    any_doc = next(iter(out.values()))
    _log(f"STRATA pass: {any_doc['pass']['wall_s']} s, max RSS {any_doc['pass']['max_rss_gb']} GB over "
         f"{any_doc['pass']['n_rows']} view rows")
    return 0


# ══ v5e-verify ═══════════════════════════════════════════════════════════════════════════════════
def _oracle(args: argparse.Namespace) -> tuple[Any, Any]:
    """The pins (every `expect_revs` entry checked) and the bound oracle. The three cap flags are
    the run's MAXIMA over the per-family table (`v5e_verify.MemoryPolicy`): a family whose modules
    need more than the heavy cap this run can give is refused up front as `module_too_heavy`
    (corpus v6a's P2M under the defaults; pass `--cap-gb 24 --heavy-cap-gb 64 --slice-cap-gb 64` on a
    free box: P2M's need is 64 GB, R22 / WP-M V11-03 B)."""
    from scmd.lean import v5e_verify as VV

    pins = VV.check_pins(args.scmd_bench, args.spec, args.release,
                         expect_database_id=args.database_id or None)
    memory = VV.MemoryPolicy(cap_gb=int(args.cap_gb), heavy_cap_gb=int(args.heavy_cap_gb),
                             slice_cap_gb=int(args.slice_cap_gb))
    check = VV.bound_rowcheck(pins, jobs=int(args.jobs), reserve_gb=int(args.reserve_gb),
                              python=args.python or sys.executable, memory=memory)
    return pins, check


def _memory(args: argparse.Namespace) -> Any:
    from scmd.lean import v5e_verify as VV
    return VV.MemoryPolicy(cap_gb=int(args.cap_gb), heavy_cap_gb=int(args.heavy_cap_gb),
                           slice_cap_gb=int(args.slice_cap_gb))


def _rewrite(args: argparse.Namespace, pins: Any) -> Any:
    """`--dense-names derive`: the batch rewrite `verify` applies (`scmd.lean.v5e_dense`); None under
    `reject`, which checks every candidate as drawn."""
    from functools import partial

    from scmd.lean import v5e_dense as VD

    mode = str(getattr(args, "dense_names", "reject"))
    if mode not in VD.DENSE_MODES:
        raise SystemExit(f"--dense-names {mode}: one of {VD.DENSE_MODES}")
    if mode == "reject":
        return None
    return partial(VD.invert_candidates, scmd_bench=pins.scmd_bench, release=args.release,
                   python=args.python or sys.executable, served_check=not args.no_served_check)


def _targets(layer: Any, pairs: Sequence[tuple[str, int]]) -> dict[str, Any]:
    from scmd.lean.v5e_verify import Target
    return {k: Target(k, int(c), layer.module_of(int(c)), tuple(layer.parts(int(c)))) for k, c in pairs}


def _job_paths(p: str | Path) -> tuple[Path, Path]:
    """`(draws.jsonl, manifest.json)` of a `--draws` argument (a job directory or its draws file)."""
    p = Path(p)
    f = p / "draws.jsonl" if p.is_dir() else p
    return f, f.parent / "manifest.json"


def release_ambient(release: str | Path) -> list[int]:
    """The release's ambient constants (`ambient.jsonl`'s `id`s; v6a's 500, v5e's none)."""
    f = Path(release) / "ambient.jsonl"
    if not f.is_file():
        return []
    return [int(json.loads(line)["id"]) for line in f.read_text("utf-8").splitlines() if line.strip()]


def _argv_value(argv: Sequence[str], flag: str) -> list[str]:
    out = []
    for i, a in enumerate(argv):
        if a == flag and i + 1 < len(argv):
            out.append(str(argv[i + 1]))
        elif a.startswith(flag + "="):
            out.append(a[len(flag) + 1:])
    return out


CITATION_MODES: tuple[str, ...] = ("on", "off")


class BaseResolver:
    """The `v5e_verify.Base` of every draw record of a job (S50 #20): the record's own
    `slot_consts`, the job manifest's `core` (the arm's whole core), the release's ambient
    constants and the target. A record written before the draw path recorded its BASE is
    RE-ASSEMBLED — `assemble(row, seed=load_seed, epoch=load_epoch)` on the source the job's own
    `argv` names (`--config`/`--set`/`--ablation`, or `--base-config`/`--base-set`) — and only under
    `--reassemble-base`; without it such a job is refused, never checked against a guessed BASE.
    Every re-assembly is checked: the view (`view_id`), the arm's core list (`core_sha256`) and the
    row's constant must be the job's."""

    def __init__(self, layer: Any, ambient: Sequence[int], *, reassemble: bool = False,
                 config: str = "", sets: Sequence[str] = (), host: str = "") -> None:
        self.layer, self.ambient = layer, list(ambient)
        self.reassemble, self.config, self.sets, self.host = bool(reassemble), config, list(sets), host
        self._src: dict[tuple, Any] = {}
        self._bases: dict[tuple, Any] = {}
        self.n_reassembled = 0
        self.n_recorded = 0

    def _source_for(self, man: Mapping[str, Any], where: str) -> Any:
        argv = list(man.get("argv") or ())
        config = self.config or next(iter(_argv_value(argv, "--config")), "")
        sets = self.sets if self.config else _argv_value(argv, "--set")
        abl = next(iter(_argv_value(argv, "--ablation")), "") or str(man.get("ablation") or "")
        if not config:
            raise SystemExit(f"{where}: the manifest names no --config to re-assemble from; pass --base-config")
        if not Path(config).is_file():
            from scmd.common.paths import repo_root
            if (repo_root() / config).is_file():
                config = str(repo_root() / config)
        key = (config, tuple(sets), abl)
        if key not in self._src:
            ns = argparse.Namespace(host=self.host, config=config, set=list(sets), ablation=abl)
            _cfg, _spec, src = _source(ns)
            if getattr(src, "is_dv", False):
                raise SystemExit(f"{where}: an A6 (DV) job's BASE is recorded at draw time (WP-P6) and "
                                 "never re-assembled; re-draw it, or verify it with --citations off")
            self._src[key] = src
        src = self._src[key]
        vid = src.shard.manifest["view"]["view_id"]
        if man.get("view_id") and vid != man["view_id"]:
            raise SystemExit(f"{where}: drawn on view {str(man['view_id'])[:16]}, --config {config} "
                             f"loads view {vid[:16]}: cannot re-assemble its BASE")
        cs = src.info.get("core_sha256")
        if man.get("core_sha256") and cs != man["core_sha256"]:
            raise SystemExit(f"{where}: drawn with core list {str(man['core_sha256'])[:16]}, --config "
                             f"{config} resolves {str(cs)[:16]}: another arm")
        return src

    def bases(self, man: Mapping[str, Any], recs: Sequence[Mapping[str, Any]], *, where: str) -> list[Any]:
        """One `Base` per record (None for a record with no text: it is never sent)."""
        from scmd.eval import v5e_draw as D
        from scmd.lean import v5e_verify as VV

        need = [r for r in recs if r.get("text") is not None and "slot_consts" not in r]
        core = man.get("core")
        src = None
        if any("n_alloc" in r or "stub_consts" in r for r in recs) or \
                "DvSampler" in json.dumps(man.get("sampler") or {}):
            # A6 (WP-P6): the BASE is the example's shown entries (`v5e_draw.dv_base_fields`), recorded
            # at draw time — there is no core and no flat assembler to re-assemble it from
            if need:
                raise SystemExit(f"{where}: {len(need)} A6 (DV) record(s) carry no BASE (drawn before "
                                 "WP-P6 recorded it): an A6 BASE is never re-assembled here; re-draw the "
                                 "job, or verify it with --citations off (the old accept rule)")
            if core:
                raise SystemExit(f"{where}: an A6 (DV) job's manifest names a core {core[:4]}...; A6 has "
                                 "no core rows (R5), so this is not an A6 job's manifest")
            core = []
        if need or core is None:
            if not self.reassemble:
                raise SystemExit(f"{where}: {len(need)} record(s) carry no slot_consts"
                                 f"{'' if core is not None else ' and the manifest no core'} (drawn before "
                                 "S50 #20): pass --reassemble-base to re-assemble each from the job's "
                                 "config, or --citations off for the old accept rule")
            src = self._source_for(man, where)
            sc = D.core_list(src)
            if core is not None and [None if x is None else int(x) for x in core] != sc:
                raise SystemExit(f"{where}: the manifest's core differs from the re-assembled arm's")
            core = sc
        d = man.get("draw") or {}
        load = (int(d.get("load_seed", D.LOAD_SEED)), int(d.get("load_epoch", D.LOAD_EPOCH)))
        out = []
        asm_cache: dict[int, Any] = {}
        for r in recs:
            if r.get("text") is None:
                out.append(None)
                continue
            if "slot_consts" in r:
                slots = [int(x) for x in r["slot_consts"]]
                if r.get("load") is not None and tuple(int(x) for x in r["load"]) != load:
                    raise SystemExit(f"{where}: record {r['target']!r}#{r.get('draw')} drawn at load "
                                     f"{r['load']}, the manifest says {list(load)}")
                self.n_recorded += 1
            else:
                row = int(r["row"])
                if row not in asm_cache:
                    a = src.asm.assemble(row, seed=load[0], epoch=load[1])
                    if int(a.const_id) != int(r["c"]):
                        raise SystemExit(f"{where}: row {row} re-assembles constant {a.const_id}, the "
                                         f"record says {r['c']}")
                    asm_cache[row] = [int(x) for x in a.slot_consts]
                slots = asm_cache[row]
                self.n_reassembled += 1
            dg = VV.base_digest(int(r["c"]), slots, core)
            if r.get("base") is not None and r["base"] != dg:
                raise SystemExit(f"{where}: record {r['target']!r}#{r.get('draw')} records BASE "
                                 f"{r['base']} and re-derives {dg}")
            k = (dg, int(r["c"]))
            if k not in self._bases:
                self._bases[k] = VV.Base.build(int(r["c"]), slots, core, name_parts=self.layer.parts,
                                               ambient=self.ambient)
            out.append(self._bases[k])
        return out


def _packing_meta(args: argparse.Namespace) -> dict[str, str]:
    """WP-S3/WP-S4: a verdict meta names its packing and its bisect only when they are not the default,
    so a default run's meta keeps the pre-WP-S3 keys (the verdict lines are the same bytes in every mode)."""
    pk = str(getattr(args, "packing", "module") or "module")
    bs = str(getattr(args, "bisect", "sequential") or "sequential")
    ar = int(getattr(args, "bisect_arity", 2) or 2)
    return {**({} if pk == "module" else {"packing": pk}), **({} if bs == "sequential" else {"bisect": bs}),
            **({} if ar == 2 else {"bisect_arity": ar})}


def cmd_v5e_verify(args: argparse.Namespace) -> int:
    from scmd.eval.v5e_draw import read_draws
    from scmd.lean import v5e_verify as VV

    from scmd.lean import v5e_dense as VD

    # R1 (maintainer, 2026-10-20): the policy defaults by RELEASE — `derive` on a v6a (scmdb/5 with
    # `locals_dense`), `reject` otherwise — and the effective one is what `_rewrite` and the meta read
    dense = VD.resolve_mode(getattr(args, "dense_names", None), args.release)
    args.dense_names = dense["effective"]
    pins, check = _oracle(args)
    memory = _memory(args)
    layer = _layer(args.release, pins.database_id)
    # the parser's default is `on`; a Namespace built without the field (a pre-S50 caller) keeps the
    # pre-S50 rule, and the meta says which ran
    cite = str(getattr(args, "citations", "off") or "off")
    if cite not in CITATION_MODES:
        raise SystemExit(f"--citations {cite}: one of {CITATION_MODES}")
    ambient = release_ambient(args.release)
    resolver = BaseResolver(layer, ambient, reassemble=bool(getattr(args, "reassemble_base", False)),
                            config=str(getattr(args, "base_config", "") or ""),
                            sets=list(getattr(args, "base_set", None) or ()),
                            host=str(getattr(args, "host", "") or ""))
    draws: list[dict] = []
    jobs_read: list[dict] = []
    for p in args.draws:
        f, mp = _job_paths(p)
        recs = list(read_draws(f))
        if cite == "on":
            man = json.loads(mp.read_text("utf-8")) if mp.is_file() else {}
            for r, b in zip(recs, resolver.bases(man, recs, where=str(p))):
                r["_base"] = b
        jobs_read.append({"draws": str(f), "draws_sha256": VV.check_sha256_sidecar(f) or VV.file_sha256(f),
                          "draws_sidecar": Path(str(f) + ".sha256").is_file()})
        draws += recs
    tg = _targets(layer, sorted({(d["target"], int(d["c"])) for d in draws}))
    cands = [(tg[d["target"]], d["text"], d.get("_base")) for d in draws if d.get("text") is not None]
    res = VV.verify(cands, check=check, audit=not args.no_audit, guard=not args.no_guard,
                    max_requests=int(args.max_requests),
                    max_per_module=int(args.max_per_module),
                    timeout_verdict=args.timeout_verdict, progress=_log, memory=memory,
                    audit_mode=str(args.audit_mode), rewrite=_rewrite(args, pins),
                    packing=str(getattr(args, "packing", "module") or "module"),
                    bisect=str(getattr(args, "bisect", "sequential") or "sequential"),
                    bisect_arity=int(getattr(args, "bisect_arity", 2) or 2))
    VV.write_verdicts(args.out, res, pins.as_dict(),
                      extra={**_packing_meta(args),
                             "draws": [str(p) for p in args.draws], "n_draw_records": len(draws),
                             "n_decode_errors": sum(1 for d in draws
                                                    if d.get("text") is None and not d.get("excluded")),
                             "n_excluded": sum(1 for d in draws if d.get("excluded")),
                             "host": socket.gethostname(), "audit": not args.no_audit,
                             "guard": not args.no_guard,
                             "timeout_verdict": args.timeout_verdict,
                             "memory": memory.as_dict(), "audit_mode": str(args.audit_mode),
                             "dense_names": str(args.dense_names),
                             "dense_names_policy": dense,
                             "rewrite": VD.summarize([c.rewrite for c in res.checked]),
                             "families": dict(sorted(Counter(VV.family_of_module(c.module)
                                                             for c in res.checked).items())),
                             "s_per_unique": round(res.wall_s / max(1, res.n_unique), 4),
                             "cpu_s_per_unique": (round(res.cpu["workers_s"] / max(1, res.n_unique), 4)
                                                  if res.cpu.get("workers_s") is not None else None),
                             # S50 #20 / #23: the accept rule, and the bytes this pass read
                             "citations": cite,
                             "citation_base": ({"n_recorded": resolver.n_recorded,
                                                "n_reassembled": resolver.n_reassembled,
                                                "n_ambient": len(ambient),
                                                "reassemble": bool(getattr(args, "reassemble_base", False))}
                                               if cite == "on" else None),
                             "inputs": jobs_read})
    _log(f"{res.n_candidates} candidates, {res.n_unique} distinct, {res.counts()} in {res.wall_s} s, "
         f"cpu {res.cpu} "
         f"({res.log.calls} rowcheck calls, {res.log.bisect_calls} bisect) -> {args.out}")
    return 0


# ══ v5e-print-trees ══════════════════════════════════════════════════════════════════════════════
def _tree_render(args: argparse.Namespace, jobs: Sequence[Any]) -> tuple[Any, Any, dict[str, Any]]:
    """`(render, target_of, info)` for `--config/--set/--host` + `--tree-sidecar` + `--release`: the run's
    view assembler, the sidecar's vocabulary (load-guarded against the view), the release's names.
    REFUSES a job drawn on another view, or with another sidecar vocabulary than `--tree-sidecar`'s."""
    from scmd.data.tree.shard import TreeShard
    from scmd.eval import v5e_draw as D
    from scmd.eval import v5e_tree_print as VTP

    _, _, src = _source(args)
    vman = src.shard.manifest["view"]
    shard = TreeShard(args.tree_sidecar, view=src.shard)
    for j in jobs:
        if j.manifest.get("view_id") != vman["view_id"]:
            raise SystemExit(f"{j.source}: drawn on view {str(j.manifest.get('view_id'))[:16]}, --config "
                             f"loads view {vman['view_id'][:16]}")
        vs = (j.manifest.get("sampler") or {}).get("vocab_sha")
        if vs is not None and vs != shard.manifest["vocab_sha"]:
            raise SystemExit(f"{j.source}: drawn with tree vocabulary {str(vs)[:16]}, --tree-sidecar has "
                             f"{str(shard.manifest['vocab_sha'])[:16]}")
    layer = _layer(args.release, vman["database_id"])
    tok, tok_where = D.view_tokenizer(src.shard)
    render = VTP.tree_renderer(va=src.asm, layout=src.layout, layer=layer, tok=tok, vocab=shard.vocab,
                               bare_of=D.bare_resolvers(layer))

    def target_of(key: str, c: int) -> Any:
        from scmd.lean.v5e_verify import Target
        return Target(key, int(c), layer.module_of(int(c)), tuple(layer.parts(int(c))))
    return render, target_of, {"view_id": vman["view_id"], "tree_sidecar": str(args.tree_sidecar),
                               "vocab_sha": shard.manifest["vocab_sha"], "tokenizer": tok_where,
                               "config": str(args.config), "set": list(args.set or ())}


def _tree_print_check(args: argparse.Namespace) -> tuple[Any, dict[str, Any], dict[str, Any]]:
    """`(check, oracle binary, pins)`: `tree_print.bound_tree_rowcheck` on the checkout `--scmd-bench`
    with `--spec`, pinned to `--release` (`v5e_verify.check_pins`; a checkout without the mode is
    refused by `tree_print.require_mode`). The caps are the per-family `MemoryPolicy` `v5e-verify`
    uses (`_memory`: `--cap-gb/--heavy-cap-gb/--slice-cap-gb` are its maxima, as the shared help
    says): printing a tree elaborates its module as verifying does, and a family needing more than
    the heavy cap (v6 P2M) is answered `module_too_heavy` without a worker (R22; WP-P3)."""
    from scmd.lean import tree_print as TP
    from scmd.lean import v5e_verify as VV

    pins = VV.check_pins(args.scmd_bench, args.spec, args.release, expect_database_id=args.database_id or None)
    check = TP.bound_tree_rowcheck(pins, jobs=int(args.jobs), cap_gb=int(args.cap_gb),
                                   heavy_cap_gb=int(args.heavy_cap_gb), slice_cap_gb=int(args.slice_cap_gb),
                                   reserve_gb=int(args.reserve_gb), python=args.python or sys.executable,
                                   request_timeout_s=args.request_timeout_s, memory=_memory(args))
    return check, TP.oracle_binary(pins.scmd_bench), pins.as_dict()


PRINTED_BY = "scmd.eval.v5e_cli v5e-print-trees (render -> tree_print)"


def cmd_v5e_print_trees(args: argparse.Namespace) -> int:
    """`--draws J… --out O…`: each raw tree job `J_i` printed into the NEW job directory `O_i`, all of
    them in ONE print pass (`v5e_tree_print.print_jobs`)."""
    from scmd.eval import v5e_tree_print as VTP

    draws, outs = [Path(p) for p in args.draws], [Path(p) for p in args.out]
    if len(draws) != len(outs):
        raise SystemExit(f"--draws has {len(draws)} job(s), --out {len(outs)}: one output per job")
    if len({str(o.resolve()) for o in outs}) != len(outs) or set(map(str, draws)) & set(map(str, outs)):
        raise SystemExit("--out: one NEW directory per job, none of them a --draws job")
    try:
        for o in outs:
            VTP.refuse_existing(o)
        jobs = [VTP.load_job(d, name=str(i)) for i, d in enumerate(draws)]
    except VTP.PrintTreesError as exc:
        raise SystemExit(f"v5e-print-trees: {exc}") from exc
    render, target_of, info = _tree_render(args, jobs)
    check, oracle, pins = _tree_print_check(args)
    recs, pres, summary = VTP.print_jobs(jobs, render=render, target_of=target_of, check=check,
                                         max_requests=int(args.max_requests),
                                         max_per_module=int(args.max_per_module), progress=_log)
    by = VTP.printed_by_entry(by=PRINTED_BY, oracle=oracle, pins=pins)
    for j, o in zip(jobs, outs):
        VTP.write_printed_job(o, j, recs[j.name], by, prints=VTP.prints_of(recs[j.name], pres),
                              extra={"print_pass": {**summary, "render": info,
                                                    "host": socket.gethostname(),
                                                    "argv": sys.argv[1:]}})
        _log(f"{j.source} -> {o}: {VTP.job_counts(recs[j.name])}")
    _log(f"{summary['n_trees_ok']} ok trees, {summary['n_render_error']} render errors, "
         f"{(summary['print'] or {}).get('status')} in {summary['wall_s']} s")
    return 0


# ══ v5e-floor ════════════════════════════════════════════════════════════════════════════════════
#: GAP-M7-007's 15 tactics, verbatim and in order from `tools/measure/ambient_baseline.py`'s
#: `BATTERY` (`test_eval_v5e_cli.py` pins the two equal), each tried ALONE (never inside
#: `first | …`): `rfl` bare, the rest `by <tactic>`. Here because `tools/` cannot feed a gated row.
BATTERY: tuple[str, ...] = (
    "rfl", "by simp", "by aesop",
    "by decide", "by omega", "by norm_num", "by ring",
    "by positivity", "by linarith",
    "by simp_all", "by simpa", "by tauto", "by field_simp",
    "by trivial", "by assumption",
)


#: WP-S1 (the measurement contract, M6; AUD-EVAL): a REFRESHED floor — four closing tactics newer than
#: GAP-M7-007's battery — run as a SECOND, REPORT-ONLY floor (`v5e-floor --battery refresh`, written to
#: `floor/<slice>/refresh/`, `refresh_floor_path`). Its complement (the targets minus the UNION of both
#: floors) is reported beside the headline; `BATTERY`, whose floor every decision's complement is read
#: on, is unchanged byte for byte (`test_eval_v5e_cli_floor_refresh.py` pins it). `rfl`, which the
#: audit also lists, is already `BATTERY`'s first entry. Which of the four EXIST depends on the target
#: module's imports (`grind` and `lia` are Lean core's `Init.Grind.Tactics`; `cat_disch` and `fun_prop`
#: are Mathlib's, absent from Init/Std): an absent tactic is a parse error, i.e. a rejected candidate,
#: never a closure (`test_lean_floor_refresh_oracle.py` records which exist per family).
BATTERY_REFRESH: tuple[str, ...] = ("by grind", "by cat_disch", "by fun_prop", "by lia")
#: `v5e-floor --battery`: the floor each name runs
BATTERIES: Mapping[str, tuple[str, ...]] = {"default": BATTERY, "refresh": BATTERY_REFRESH}
REFRESH_DIR = "refresh"


def battery(name: str = "default") -> tuple[str, ...]:
    if name not in BATTERIES:
        raise SystemExit(f"--battery {name!r}: one of {sorted(BATTERIES)}")
    return BATTERIES[name]


def floor_path(campaign: Path, population_key: str) -> Path:
    """Where a population's floor lives: `floor/floor.json` for the default key (every [S43f]
    campaign), `floor/<slice>/floor.json` for a v6 slice — one floor per population, never shared."""
    from scmd.eval import v5e_population as P
    if population_key == P.DEFAULT_KEY:
        return campaign / "floor" / "floor.json"
    return campaign / "floor" / population_key / "floor.json"


def refresh_floor_path(campaign: Path, population_key: str) -> Path:
    """Where a population's REFRESHED floor lives (WP-S1, M6): `refresh/floor.json` beside its default
    floor (`floor/<slice>/refresh/floor.json`; `floor/refresh/floor.json` for the default key)."""
    return floor_path(campaign, population_key).parent / REFRESH_DIR / "floor.json"


def cmd_v5e_floor(args: argparse.Namespace) -> int:
    from scmd.eval import v5e_population as P
    from scmd.eval.v5e_draw import read_draws
    from scmd.lean import v5e_verify as VV

    pins, check = _oracle(args)
    memory = _memory(args)
    layer = _layer(args.release, pins.database_id)
    pkey = str(getattr(args, "population_key", "") or P.DEFAULT_KEY)
    if args.population:
        e = P.population_entry(P.load_fixture(args.population), pkey, where=str(args.population))
        pairs = list(zip(e["names"], e["const_ids"]))
        pop_sha = e["names_sha256"]
    elif args.targets_from_draws:
        pairs = sorted({(d["target"], int(d["c"])) for d in read_draws(Path(args.targets_from_draws) / "draws.jsonl")})
        pop_sha = P.names_sha([k for k, _ in pairs])
    else:
        raise SystemExit("name the targets: --population <fixture> or --targets-from-draws <dir>")
    tg = _targets(layer, pairs)
    bname = str(getattr(args, "battery", "default") or "default")
    bat = battery(bname)
    # WP-S1 (M6): the refreshed floor is a SECOND floor, written beside the default one and never over
    # it — the default floor defines every complement the decision reads
    if (bname == "refresh") != (Path(args.out).name == REFRESH_DIR):
        raise SystemExit(f"--battery {bname} with --out {args.out}: the refreshed floor is written to a "
                         f"`{REFRESH_DIR}/` directory beside the default floor, and only it is "
                         "(refresh_floor_path)")
    cands = [(tg[k], f":= {t}") for k, _ in pairs for t in bat]
    res = VV.verify(cands, check=check, max_requests=int(args.max_requests),
                    max_per_module=int(args.max_per_module), progress=_log, memory=memory,
                    audit_mode=str(args.audit_mode),
                    packing=str(getattr(args, "packing", "module") or "module"),
                    bisect=str(getattr(args, "bisect", "sequential") or "sequential"),
                    bisect_arity=int(getattr(args, "bisect_arity", 2) or 2))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    VV.write_verdicts(out / "verdicts.jsonl", res, pins.as_dict(),
                      extra={"battery": list(bat), **_packing_meta(args), "memory": memory.as_dict(),
                             "audit_mode": str(args.audit_mode),
                             # the battery has no BASE (a constant tactic word): the pre-S50 rule
                             "citations": "off"})
    idx = res.index()
    per_tac = {t: sorted(k for k, _ in pairs if idx[(k, VV.proof_sha(f':= {t}'))].verdict == VV.V_ACCEPTED)
               for t in bat}
    reach = sorted({k for ks in per_tac.values() for k in ks})
    unver = sum(1 for c in res.checked if c.verdict == VV.V_UNVERIFIED)
    doc = {"battery": list(bat), "n_targets": len(pairs), "population_sha": pop_sha,
           "population_key": pkey,
           "reachable": reach, "n_reachable": len(reach), "floor": len(reach) / max(1, len(pairs)),
           "per_tactic": {t: len(v) for t, v in per_tac.items()}, "n_unverified": unver,
           "counts": res.counts(), "wall_s": res.wall_s, "pins": pins.as_dict(),
           "s_per_check": round(res.wall_s / max(1, res.n_unique), 4), "cpu_s": res.cpu}
    if bname != "default":
        # recorded only for the refreshed floor, so the default floor.json keeps its shape
        doc.update(battery_name=bname, report_only=True,
                   role="WP-S1 M6: a second, report-only floor; its complement is the targets minus the "
                        "union of both floors")
    (out / "floor.json").write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", "utf-8")
    VV.write_sha256_sidecar(out / "floor.json")          # #23: the scorer's provenance row reads it
    _log(f"floor {len(reach)}/{len(pairs)} ({doc['per_tactic']}), {unver} unverified, "
         f"{res.wall_s} s -> {out / 'floor.json'}")
    return 0


# ══ v5e-ptr ══════════════════════════════════════════════════════════════════════════════════════
def cmd_v5e_ptr(args: argparse.Namespace) -> int:
    import torch

    from scmd.eval import v5e_draw as D

    if args.threads:
        torch.set_num_threads(int(args.threads))
    device = _device(args)
    cfg, spec, src = _source(args)
    keys, pinfo = _keys(args, src)
    rows = [r for _k, r in D.rows_for(src.shard, src.splits_doc or json.loads(
        (src.shard.dir / "splits.json").read_text("utf-8")), keys)]
    # A TREE checkpoint's embedding table is sized by its sidecar vocabulary (D25), so the sidecar
    # must reach `load_eval_model` exactly as `v5e-draw --sampler tree` passes it (X-074 fix (ii)).
    tree_vocab = tree_shard = None
    if str(getattr(args, "tree_sidecar", "") or ""):
        from scmd.data.tree.shard import TreeShard
        tree_shard = TreeShard(args.tree_sidecar, view=src.shard,
                               population_sha=None if pinfo.get("development") else pinfo["population_sha"])
        tree_vocab = tree_shard.vocab
    model, ema, meta, ck = _checkpoint(cfg, args, spec, device, tree_vocab=tree_vocab)
    if tree_shard is not None:
        # ...and READ through its TreeSource (2026-11-03): sizing the embedding was not enough — the
        # flat path scored the tree model on text positions (`pointer_emission`'s refusal says how).
        from scmd.train.tree import TreeError, TreeSource
        try:
            src = TreeSource(src, tree_shard, model_cfg=model.cfg, policy=str(spec.tree_policy),
                             ar=(spec.arm == "ar"), device=device, sidecar=str(args.tree_sidecar))
        except TreeError as exc:
            raise SystemExit(f"v5e-ptr: {exc}") from exc
    rec = D.pointer_emission(model, ema, src, rows, seed=int(args.corruption_seed),
                             micro=int(args.micro), device=device, ar_scoring=str(spec.ar_scoring))
    rec.update({"arm": src.info.get("arm"), "seed": int(spec.seed), "checkpoint": ck,
                "model_tree": bool(getattr(model.cfg, "tree", False)),
                "run_tier": spec.tier, "run_arm": spec.arm, **pinfo})
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n", "utf-8")
    from scmd.common.sidecar import write_sha256_sidecar
    write_sha256_sidecar(out)                            # #23: write-time provenance
    _log(f"pointer emission ratio {rec['ratio']} (pred {rec['pred_share']}, gold {rec['gold_share']}) "
         f"-> {out}")
    return 0


# ══ v5e-score ════════════════════════════════════════════════════════════════════════════════════
def load_jobs(campaign: Path, verdicts: dict, *, population_sha: str | None = None) -> list[Any]:
    """Every non-gold draw job under `<campaign>/draws/`, joined to `verdicts` (`load_job`).

    `population_sha` (v6, one population per slice): only the jobs whose manifest recorded that
    population are read, so two slices' jobs in one campaign directory never collide as "two
    headline jobs"; a job that recorded no sha is kept (it fails the sha row on its own)."""
    jobs = []
    skipped = 0
    for man_p in sorted((campaign / "draws").rglob("manifest.json")):
        man = json.loads(man_p.read_text("utf-8"))
        if man.get("gold"):
            continue
        if population_sha and man.get("population_sha") and str(man["population_sha"]) != population_sha:
            skipped += 1
            continue
        jobs.append(load_job(man_p.parent, verdicts, manifest=man))
    if skipped:
        _log(f"load_jobs: {skipped} job(s) drawn over another population than {population_sha[:16]} "
             "were not read")
    return jobs


def load_job(job_dir: Path, verdicts: dict, *, manifest: dict | None = None) -> Any:
    """One draw job directory (`manifest.json` + `draws.jsonl`) -> `v5e_score.Job`. A code-tree job
    must be read through its printed layer, never as raw trees (`require_text_layer`)."""
    from collections import Counter

    from scmd.eval.v5e_draw import read_draws
    from scmd.eval.v5e_score import Job, ScoreError, join, require_text_layer

    man_p = Path(job_dir) / "manifest.json"
    man = manifest if manifest is not None else json.loads(man_p.read_text("utf-8"))
    draws = list(read_draws(man_p.parent / "draws.jsonl"))
    try:
        require_text_layer(man, draws)
        per, _cnt = join(draws, verdicts)
    except ScoreError as exc:
        raise SystemExit(f"{man_p.parent}: {exc}") from exc
    kr = man.get("known_refusals")
    if kr:
        # the ruling of 2026-11-09 (A): each key the job did not draw because its VIEW cannot hold it is
        # scored as `n` draws, none accepted — and only a key the COMMITTED record lists for this view and
        # slice (a stamp the record does not back is refused, never trusted)
        from scmd.eval import known_refusals as KR
        want, prov = KR.for_view(str(man.get("view_id")), str(kr.get("slice")))
        if not prov or want != list(kr.get("keys") or []) or prov["record_sha256"] != kr.get("record_sha256"):
            raise SystemExit(f"{man_p.parent}: the job's known_refusals {kr.get('keys')} are not the committed "
                             f"record's for view {str(man.get('view_id'))[:16]} / {kr.get('slice')!r} "
                             f"({want}): re-draw, or restore the record")
        drawn = sorted(set(want) & set(per))
        if drawn:
            raise SystemExit(f"{man_p.parent}: known-refused key(s) {drawn} were drawn")
        n = int((man.get("draw") or {}).get("n") or 0)
        if n <= 0:
            raise SystemExit(f"{man_p.parent}: known_refusals with no draw n to score them over")
        for k in want:
            per[k] = [KR.VERDICT] * n
    ck = man.get("checkpoint") or {}
    seed = man.get("seed")
    # the code-tree scorer's fields (`Job`): defaulted when a manifest predates them, and read by
    # nothing `v5e-score` computes
    st = Counter(str(d["tree_status"]) for d in draws if "tree_status" in d)
    init = man.get("init_seed")
    return Job(arm=str(man.get("arm")), seed=int(seed) if seed is not None else _seed_of(man_p),
               epochs_completed=ck.get("epochs_completed"), run_epochs=ck.get("run_epochs"),
               identity=str(man.get("draw_identity")),
               population_sha=str(man.get("population_sha")), per_target=per,
               ablation=man.get("ablation"), run_tier=man.get("run_tier"),
               init_seed=None if init is None else int(init), manifest=man,
               tree_statuses=dict(st) if st else None,
               run_arm=(str(man["run_arm"]) if man.get("run_arm") is not None else None),
               source_dir=str(man_p.parent))


#: The [S43f] per-target column the bridge reads by default: v5e `none`, seed 1, its last epoch.
BRIDGE_COLUMN = "none.seed1.e100"


#: The accept rule a bridge reference is recorded under when nothing beside it names one: every v5e
#: campaign was scored before S50 #20, i.e. without the verifier's citation check.
BRIDGE_RULE_PRE_S50 = "off (pre-S50: no citation check; the reference records no rule)"


def load_bridge_reference(path: str | Path, *, column: str = BRIDGE_COLUMN,
                          sampler: str = "") -> dict[str, Any]:
    """The bridge's REFERENCE side (X-080): one column of a scored campaign's `per_target.jsonl`
    (`{target: (n, c)}`), the targets its floor reached, and its sampler.

    A `per_target.jsonl` carries `[n, c]` per column and NO sampler, so the sampler is DECLARED by
    the caller (`--bridge-reference-sampler`, a `v5e_score.sampler_signature` string). When a
    `<file>.meta.json` sits beside it (written by `tools/measure/bridge_reference.py` from the
    reference job's own manifest) its `sampler` is the truth, and a declaration that disagrees is
    REFUSED. A file with no such column on any line is refused, never read as an empty reference."""
    p = Path(path)
    meta_p = Path(str(p) + ".meta.json")
    meta = json.loads(meta_p.read_text("utf-8")) if meta_p.is_file() else {}
    if meta.get("sampler") and sampler and str(meta["sampler"]) != str(sampler):
        raise SystemExit(f"--bridge-reference-sampler {sampler!r} but {meta_p} records the reference "
                         f"was drawn under {meta['sampler']!r}")
    sampler = str(sampler or meta.get("sampler") or "")
    if not sampler:
        raise SystemExit(f"--bridge-reference {p}: name its sampler (--bridge-reference-sampler, a "
                         "sampler_signature such as 'confidence/steps=32/T=0.7' or "
                         "'l1seq/steps=512/T=0.7'); a per_target.jsonl does not record it")
    ref: dict[str, tuple[int, int]] = {}
    floor: list[str] = []
    for line in p.read_text("utf-8").splitlines():
        if not line.strip():
            continue
        o = json.loads(line)
        if column in o:
            n, c = o[column]
            ref[str(o["target"])] = (int(n), int(c))
            if o.get("floor"):
                floor.append(str(o["target"]))
    if not ref:
        raise SystemExit(f"--bridge-reference {p}: no line carries column {column!r}")
    # S50 round 8: the ACCEPT RULE the reference was scored under. A `per_target.jsonl` records none;
    # its `.meta.json` may (`citations`, as a verdict meta does). Absent, it is the pre-S50 rule (no
    # citation check) — every v5e campaign was scored under it. RECORDED, not refused: the scorer
    # writes it in `eval.s43f_bridge_reference_rule`, so a bridge that mixes rules says so.
    rule = meta.get("citations")
    return {"reference": ref, "reference_floor": floor, "reference_sampler": sampler,
            "source": f"{p} [{column}]", "meta": meta,
            "reference_rule": str(rule) if rule is not None else BRIDGE_RULE_PRE_S50}


def identical_keys(entry: Mapping[str, Any]) -> list[str] | None:
    """The population entry's statement-identical carried keys (`carry_entries[*].stmt_identical`,
    written by `splits2.population_fixture` for the v6 `mathlib` slice), or None when the entry
    carries no per-entry record — the bridge then refuses rather than reading every row."""
    ce = entry.get("carry_entries")
    if ce is None:
        return None
    return sorted(str(e["key"]) for e in ce if e.get("stmt_identical") is True)


def load_controls(campaign: Path, slice_key: str, *, prefix: str = "") -> dict[str, Any]:
    """`controls/<slice>/{gold,corrupt}/` (the `v5e-draw --gold` / `--gold-corrupt K` jobs over the
    slice's population) joined to `controls/<slice>/{gold,corrupt}.verdicts.jsonl` — [S43f]'s
    layout with the SLICE where [S43f] had the arm (`controls/<arm>/…`): the v6 arms that share a
    view decode a gold proof identically, so one control per (view, slice) is the control. A kind
    whose draws or verdicts are absent is absent from the result (the scorer fails it).

    `prefix` (WP-P6): another VIEW's controls beside the text view's — `"dv_"` reads A6's,
    `controls/<slice>/dv_{gold,corrupt}/` and `dv_{gold,corrupt}.verdicts.jsonl`
    (`v5e_score.DV_CONTROL_PREFIX`). Each kind records the `view_id` its manifest names, which the
    scorer matches to the arms the control gates (R11: controls are per (view, slice))."""
    from scmd.eval.v5e_draw import read_draws
    from scmd.eval.v5e_score import ACCEPTED, DECODE_ERROR, UNVERIFIED, verdict_of
    from scmd.lean.v5e_verify import read_verdicts

    base = Path(campaign) / "controls" / slice_key
    out: dict[str, Any] = {}
    for kind in ("gold", "corrupt"):
        d, vf = base / f"{prefix}{kind}", base / f"{prefix}{kind}.verdicts.jsonl"
        if not (d / "draws.jsonl").is_file() or not (d / "manifest.json").is_file() or not vf.is_file():
            continue
        man = json.loads((d / "manifest.json").read_text("utf-8"))
        verdicts, _n, _c = read_verdicts([vf])
        cnt: Counter = Counter()
        for r in read_draws(d / "draws.jsonl"):
            if r.get("excluded"):
                cnt["excluded"] += 1
                continue
            if r.get("decode_error") is not None or r.get("text") is None:
                v = DECODE_ERROR
            else:
                v = verdict_of(verdicts, r)          # base-aware (S50 #20): the record's own BASE
            cnt["n"] += 1
            cnt["accepted"] += v == ACCEPTED
            cnt["decode_errors"] += v == DECODE_ERROR
            cnt["unverified"] += v == UNVERIFIED
        out[kind] = {**{k: int(cnt[k]) for k in ("n", "accepted", "decode_errors", "unverified",
                                                  "excluded")},
                     "population_sha": man.get("population_sha"), "gold": man.get("gold"),
                     "view_id": man.get("view_id"), "source": str(d)}
    return out


def _seed_of(p: Path) -> int:
    for part in p.parts:
        if part.startswith("seed") and part[4:].isdigit():
            return int(part[4:])
    raise SystemExit(f"{p}: no seed<N> directory and no seed in the manifest")


def verdict_rule(path: str | Path, role: str, lines: Mapping[str, int] | None = None) -> dict[str, Any]:
    """The accept rule a verdict file was written under (S50 #20), for `v5e_score.accept_rule_row`:
    its `<file>.meta.json`'s `citations` (None when the meta is absent or predates the field) and
    the number of its lines that carry no BASE digest (`lines`: `VerdictMap.paths_lines[path]`, or
    counted off the file)."""
    p = Path(path)
    mp = Path(str(p) + ".meta.json")
    rule = None
    if mp.is_file():
        try:
            rule = json.loads(mp.read_text("utf-8")).get("citations")
        except ValueError:
            rule = "unreadable meta"
    if lines is None:
        n_b = n_u = 0
        for line in p.read_text("utf-8").splitlines():
            if line.strip():
                if json.loads(line).get("base") is None:
                    n_u += 1
                else:
                    n_b += 1
        lines = {"based": n_b, "unbased": n_u}
    return {"path": str(p), "role": role, "citations": rule, "unbased": int(lines.get("unbased", 0)),
            "based": int(lines.get("based", 0))}


# ══ WP-S1: the measurement contract's inputs to v5e-score ═════════════════════════════════════════
#: Where each view's decoded GOLD texts sit under `controls/<slice>/` (R11's per-view controls): the
#: text view's `--gold` job, A6's `--sampler dv --gold` job, and the tree control's prints. M1's
#: non-gold pass@32 reads an arm's draws against its OWN view's gold.
GOLD_TEXT_SOURCES: Mapping[str, str] = {"text": "gold/draws.jsonl", "dv": "dv_gold/draws.jsonl",
                                        "tree": "tree_gold/prints.jsonl"}
#: the C1 companion's campaign-shaped subtree (M2), drawn by `tools/v6_draw_queue.py`
COMPANION_DIR = ("aux", "c1")


def load_gold_texts(path: str | Path) -> dict[str, str]:
    """`{target: decoded gold text}` from a `--gold` draw job (`text`) or a tree control's
    `prints.jsonl` (`printed`, status printed); {} when absent."""
    p = Path(path)
    if not p.is_file():
        return {}
    out: dict[str, str] = {}
    for line in p.read_text("utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        txt = r.get("text") if "text" in r else (r.get("printed") if r.get("status") == "printed" else None)
        if txt is not None and r.get("target") is not None:
            out.setdefault(str(r["target"]), str(txt))
    return out


def job_canvas(man: Mapping[str, Any]) -> int | None:
    """The proof canvas a job drew on: its checkpoint's model tier's `Ly` (every v5e/v6 draw is on the
    model's full canvas); None when the tier is not registered here."""
    from scmd.model.scmd import TIERS
    tier = TIERS.get(str((man.get("checkpoint") or {}).get("model_tier") or ""))
    return None if tier is None or getattr(tier, "tree", False) else int(tier.ly)


def contract_inputs(args: argparse.Namespace, camp: Path, pkey: str, pop: Mapping[str, Any],
                    jobs: Sequence[Any], verdicts: Any, gate: Mapping[str, Any],
                    vfiles: Sequence[Path] = ()) -> tuple[dict, list[Path]]:
    """`(detail additions, input files)` for a stanza that declares `measurement_contract` (WP-S1):
    the slice's strata (`--strata`, default `<campaign>/strata/<slice>.json`, refused for another
    population; absent -> `strata_error`), A6's own strata (`strata/dv_<slice>.json`, its gold length),
    the decoded gold texts per view (`--gold-texts` overrides the text view's), each non-ablated job's
    `contract.JobStats` (`Job.contract`, one streaming pass over its draws), the C1 companion jobs
    (`aux/c1/`, joined to the campaign's verdicts AND the companion's own, `aux/c1/verdicts/**`, where
    the queue's C1 verify writes them) and the refreshed floor (`floor/<slice>/refresh/floor.json`).
    Nothing here runs when the stanza does not declare the contract."""
    from scmd.eval import contract as K
    from scmd.eval import strata as ST
    from scmd.eval.v5e_draw import read_draws
    from scmd.eval.v5e_score import label_jobs, verdict_of

    det: dict[str, Any] = {}
    files: list[Path] = []
    sp = Path(str(getattr(args, "strata", "") or "") or ST.strata_path(camp, pkey))
    files.append(sp)
    try:
        det["strata"] = K.load_strata(sp, names_sha256=pop["sha"], slice_key=pkey)
    except K.ContractError as exc:
        det["strata"], det["strata_error"] = None, str(exc)
    dvp = ST.strata_path(camp, pkey, "dv_")
    if dvp.is_file():
        files.append(dvp)
        dv = K.load_strata(dvp, names_sha256=pop["sha"], slice_key=pkey)
        det["dv_strata_gold_len"] = {t: int(r["gold_len"]) for t, r in dv["targets"].items()}
        det["dv_vocab_size"] = dv.get("vocab_size")
    base = camp / "controls" / pkey
    gold_paths = {k: base / v for k, v in GOLD_TEXT_SOURCES.items()}
    if str(getattr(args, "gold_texts", "") or ""):
        gold_paths["text"] = Path(args.gold_texts)
    gold = {k: load_gold_texts(p) for k, p in gold_paths.items()}
    files += [p for p in gold_paths.values()]
    strata = det["strata"]
    if strata is not None:
        for j in jobs:
            if j.ablation is not None or not j.source_dir:
                continue
            kind = K.job_kind(j.manifest)
            view = "dv" if kind == "dv" else "tree" if kind == "tree" else "text"
            vocab = det.get("dv_vocab_size") if kind == "dv" else strata.get("vocab_size")
            j.contract = K.job_stats(read_draws(Path(j.source_dir) / "draws.jsonl"),
                                     verdict=lambda r: verdict_of(verdicts, r),
                                     targets=strata["targets"], kind=kind, canvas=job_canvas(j.manifest),
                                     vocab_size=vocab, core=list(j.manifest.get("core") or []),
                                     gold_texts=gold[view], keep=pop["names"],
                                     capped=bool((j.manifest.get("sampler") or {}).get(
                                         "abort_after_step")))
    cdir = camp.joinpath(*COMPANION_DIR)
    det["companion_jobs"] = []
    if (cdir / "draws").is_dir():
        # the companion's verdicts sit under ITS subtree (the queue's C1 verify writes aux/c1/verdicts/);
        # it is joined to the union of the campaign's and its own
        cvf = sorted((cdir / "verdicts").rglob("*.jsonl")) if (cdir / "verdicts").is_dir() else []
        cver = verdicts
        if cvf:
            from scmd.lean.v5e_verify import read_verdicts
            cver = read_verdicts([*vfiles, *cvf])[0]
            files += cvf
        cj = load_jobs(cdir, cver, population_sha=pop["sha"])
        if cj:
            label_jobs(cj, gate)
            det["companion_jobs"] = cj
            for j in cj:
                files += [Path(j.source_dir) / "draws.jsonl", Path(j.source_dir) / "manifest.json"]
    rp = refresh_floor_path(camp, pkey)
    files.append(rp)
    if rp.is_file():
        fr = json.loads(rp.read_text("utf-8"))
        if fr.get("population_sha") and fr["population_sha"] != pop["sha"]:
            det["floor_refresh"] = None
            det["floor_refresh_error"] = (f"{rp} was measured on population {str(fr['population_sha'])[:16]}, "
                                          f"not {pop['sha'][:16]}")
        else:
            det["floor_refresh"] = fr
    else:
        det["floor_refresh"] = None
    return det, files


def contract_per_target(names: Sequence[str], floor_hit: set, detail: Mapping[str, Any],
                        jobs: Sequence[Any]) -> list[dict[str, Any]]:
    """`per_target_contract.jsonl` (WP-S1): per target its strata (bucket, gold length, twins), both
    floors, and per job column (`per_target.jsonl`'s names) the contract's counts — `per_target.jsonl`
    itself is untouched."""
    strata = detail.get("strata") or {}
    tg = strata.get("targets") or {}
    rhit = set((detail.get("floor_refresh") or {}).get("reachable") or [])
    out = []
    for t in names:
        st = tg.get(t)
        rec: dict[str, Any] = {"target": t, "floor": t in floor_hit, "floor_refresh": t in rhit,
                               "strata": None if st is None else {
                                   "bucket": st["bucket"], "gold_len": st["gold_len"], "twin": st["twin"],
                                   "module": st["module"], "n_gold_citations": len(st["gold_citations"])}}
        for j in jobs:
            if j.contract is None:
                continue
            s = j.contract.per_target.get(t)
            if s is None:
                continue
            rec[f"{j.label}.seed{j.seed}.{j.checkpoint_key}"] = {
                "n": s.n, "c": s.c, "c_nongold": None if s.c_nongold < 0 else s.c_nongold,
                "nonterm": s.nonterm, "canvas_fill": s.canvas_fill, "eos": s.eos, "loops": s.loops,
                "decode_errors": s.dec_err, "n_real_mean": round(sum(s.n_real) / s.n, 3) if s.n else None,
                "nptr_mean": round(sum(s.nptr) / s.n, 3) if s.n else None,
                "ptr_recall": round(s.rec_sum / s.rec_n, 6) if s.rec_n else None,
                "ptr_precision": round(s.prec_sum / s.prec_n, 6) if s.prec_n else None}
        out.append(rec)
    return out


def cmd_v5e_score(args: argparse.Namespace) -> int:
    """`v5e-score`; a `VerifyError` from the verdict layer (a sidecar that disagrees with its file's
    bytes, a two-part lookup two BASEs answered differently) is a refusal with its message, never a
    traceback."""
    from scmd.lean.v5e_verify import VerifyError
    try:
        return _cmd_v5e_score(args)
    except VerifyError as exc:
        raise SystemExit(f"v5e-score: {exc}") from exc


def _cmd_v5e_score(args: argparse.Namespace) -> int:
    from scmd.eval import v5e_population as P
    from scmd.eval.v5e_score import s43f_measurements
    from scmd.lean.v5e_verify import read_verdicts

    camp = _campaign(args)
    gate = _gate(args.gates, args.stage)
    vfiles = [p for p in sorted((camp / "verdicts").rglob("*.jsonl"))]
    verdicts, n_conf, conflicts = read_verdicts(vfiles)
    pkey = str(getattr(args, "population_key", "") or P.DEFAULT_KEY)
    doc = P.load_fixture(args.population) if args.population else None
    if doc is not None:
        e = P.population_entry(doc, pkey, where=str(args.population))
        pop = {"names": e["names"], "sha": e["names_sha256"], "final": bool(doc.get("final")),
               "key": pkey, "view_id": e.get("view_id")}
        jobs = load_jobs(camp, verdicts, population_sha=pop["sha"])
    else:
        jobs = load_jobs(camp, verdicts)
        keys = sorted({k for j in jobs for k in j.per_target})
        pop = {"names": keys, "sha": P.names_sha(keys), "final": False, "key": pkey}
    floor_p = Path(args.floor) if args.floor else floor_path(camp, pkey)
    floor = json.loads(floor_p.read_text("utf-8")) if floor_p.is_file() else None
    if floor is not None and floor.get("population_sha") and floor["population_sha"] != pop["sha"]:
        raise SystemExit(f"{floor_p} was measured on population {str(floor['population_sha'])[:16]}, "
                         f"not {pop['sha'][:16]} ({pkey!r}): a floor is one population's; use "
                         "--floor, or v5e-floor --population-key for this slice")
    from scmd.eval.v5e_score import ScoreError, label_jobs
    try:
        label_jobs(jobs, gate)
    except ScoreError as exc:
        raise SystemExit(f"v5e-score: {exc}") from exc
    # the stop clause's epoch-16 records, keyed by the label the jobs carry (V12-07: under
    # `arms_by_tier` by the record's run tier; every flat v6 arm's view arm is `none`)
    from scmd.eval.v5e_score import ptr16_by_label
    ptr_recs = [(str(p.relative_to(camp)), json.loads(p.read_text("utf-8")))
                for p in (sorted((camp / "ptr").glob("*.json")) if (camp / "ptr").is_dir() else [])]
    try:
        ptr16 = ptr16_by_label(ptr_recs, gate)
    except ScoreError as exc:
        raise SystemExit(f"v5e-score: {exc}") from exc
    r9 = json.loads(Path(args.r9).read_text("utf-8")) if args.r9 else {}
    detail = {"population": pop, "floor": floor, "jobs": jobs, "conflicts": n_conf, "ptr16": ptr16,
              "r9": r9, "continuity": (doc or {}).get("heldout600_continuity")}
    # WP-H: the per-slice verifier controls (read when the stage declares their bounds) and the
    # A1 bridge's reference campaign (read when given; the stage decides whether it is required).
    if gate.get("gold_accept_frac_min") is not None:
        detail["controls"] = load_controls(camp, pkey)
    # WP-P6: A6's view's controls (`controls/<slice>/dv_{gold,corrupt}/`), read by the scorer iff the
    # stage has a DV arm (`v5e_score.dv_control_rows`); always loaded, absent is empty
    from scmd.eval.v5e_score import DV_CONTROL_PREFIX
    detail["dv_controls"] = load_controls(camp, pkey, prefix=DV_CONTROL_PREFIX)
    bref = str(getattr(args, "bridge_reference", "") or "")
    if bref:
        b = load_bridge_reference(bref, column=str(getattr(args, "bridge_reference_column", "")
                                                   or BRIDGE_COLUMN),
                                  sampler=str(getattr(args, "bridge_reference_sampler", "") or ""))
        b["identical"] = identical_keys(e) if doc is not None else None
        detail["bridge"] = b
    # R11 (#33): the slice's TREE gold control (tools/measure/tree_gold_control.py's control.json),
    # read by the scorer iff the stage has a tree arm; and #23: every input file hashed and checked
    # against its write-time `<file>.sha256` sidecar.
    from scmd.eval.v5e_score import load_tree_control, provenance_of
    tgc = Path(str(getattr(args, "tree_gold_control", "") or "")
               or camp / "controls" / pkey / "tree_gold" / "control.json")
    detail["tree_control"] = load_tree_control(tgc)
    # WP-P3: and its NEGATIVE control (`tree_gold_control.py --corrupt K`), read the same way
    tcc = Path(str(getattr(args, "tree_corrupt_control", "") or "")
               or camp / "controls" / pkey / "tree_corrupt" / "control.json")
    detail["tree_corrupt"] = load_tree_control(tcc)
    inputs: list[Path] = list(vfiles)
    for j in jobs:
        if j.source_dir:
            inputs += [Path(j.source_dir) / "draws.jsonl", Path(j.source_dir) / "manifest.json"]
    cbase = camp / "controls" / pkey
    for kind in ("gold", "corrupt", f"{DV_CONTROL_PREFIX}gold", f"{DV_CONTROL_PREFIX}corrupt"):
        inputs += [cbase / kind / "draws.jsonl", cbase / kind / "manifest.json",
                   cbase / f"{kind}.verdicts.jsonl"]
    inputs += [floor_p, tgc, tcc] + ([Path(bref)] if bref else [])
    inputs += sorted((camp / "ptr").glob("*.json")) if (camp / "ptr").is_dir() else []
    # WP-S1: the measurement contract's inputs, read and hashed ONLY when the stanza declares it
    from scmd.eval.v5e_score import CONTRACT_KEY
    if gate.get(CONTRACT_KEY):
        from scmd.eval.contract import ContractError
        try:
            cdet, cfiles = contract_inputs(args, camp, pkey, pop, jobs, verdicts, gate, vfiles)
        except (ScoreError, ContractError) as exc:
            raise SystemExit(f"v5e-score: {exc}") from exc
        detail.update(cdet)
        inputs += cfiles
    detail["provenance"] = provenance_of(inputs, root=camp)
    # S50 #20: the accept rule of every verdict file read (the stanza's `verify_citations` reads it)
    from scmd.eval.v5e_score import ACCEPT_RULE_KEY
    rule_files = [verdict_rule(p, "verdicts", verdicts.paths_lines.get(str(p))) for p in vfiles]
    if detail.get("controls") is not None:
        for kind in ("gold", "corrupt"):
            cvf = cbase / f"{kind}.verdicts.jsonl"
            if cvf.is_file():
                rule_files.append(verdict_rule(cvf, f"control:{kind}"))
    for kind in ("gold", "corrupt"):          # A6's controls, under the same accept rule (WP-P6)
        cvf = cbase / f"{DV_CONTROL_PREFIX}{kind}.verdicts.jsonl"
        if cvf.is_file():
            rule_files.append(verdict_rule(cvf, f"control:{DV_CONTROL_PREFIX}{kind}"))
    detail["accept_rule"] = rule_files
    try:
        rows = stage_keys(s43f_measurements(detail, gate, stage=args.stage), args.stage)
    except ScoreError as exc:
        raise SystemExit(f"v5e-score: {exc}") from exc
    # The per-target table is built (and a column collision refused) BEFORE anything is written,
    # so a refused score leaves no partial directory (WP-M V12-02).
    floor_hit = set((floor or {}).get("reachable") or [])
    per_target: list[dict[str, Any]] = []
    for t in pop["names"]:
        rec: dict[str, Any] = {"target": t, "floor": t in floor_hit}
        for j in jobs:
            n, c = j.nc(t)
            # keyed by the job's LABEL (its run tier's arm under `arms_by_tier`): two runs that
            # share the view's D7 arm no longer overwrite each other's column (X-074 fix); and by
            # its CHECKPOINT (`Job.checkpoint_key`: `e<epoch>`, or `s<step>` for a v6 read off a
            # whole epoch), so a 1x and a 3x read of one arm are two columns (V12-02)
            col = f"{j.label}.seed{j.seed}.{j.checkpoint_key}"
            if col in rec:
                raise SystemExit(f"per_target: two jobs write column {col!r} (view arms "
                                 f"{j.arm!r}; run tiers differ only if arms_by_tier names them)")
            rec[col] = [n, c]
        per_target.append(rec)
    out = Path(args.out) if args.out else (camp / "score" if pkey == P.DEFAULT_KEY
                                           else camp / "score" / pkey)
    out.mkdir(parents=True, exist_ok=True)
    for m in rows:
        v = m["measured"]
        shown = f"{v:.6g}" if isinstance(v, float) else str(v)
        _log(f"  {m['verdict'].upper():4s} {m['key']:58s} {shown[:40]:>40s} {m['tol']} {m['target']}")
    (out / "measurements.json").write_text(json.dumps(rows, indent=2, sort_keys=True) + "\n", "utf-8")
    with open(out / "per_target.jsonl", "w", encoding="utf-8") as fh:
        for rec in per_target:
            fh.write(json.dumps(rec, sort_keys=True) + "\n")
    if gate.get(CONTRACT_KEY):
        # WP-S1: the contract's per-target table, BESIDE per_target.jsonl (which is untouched)
        with open(out / "per_target_contract.jsonl", "w", encoding="utf-8") as fh:
            for rec in contract_per_target(pop["names"], floor_hit, detail, jobs):
                fh.write(json.dumps(rec, sort_keys=True) + "\n")
    summary = {"measurements": rows, "n_jobs": len(jobs), "verdict_files": [str(p) for p in vfiles],
               "conflicts": conflicts[:50], "population_sha": pop["sha"], "population_key": pkey,
               "population_final": pop["final"], "floor": str(floor_p) if floor else None}
    (out / "SUMMARY.json").write_text(json.dumps(summary, indent=1, sort_keys=True, default=str) + "\n",
                                      "utf-8")
    _log(f"wrote {out / 'measurements.json'}")
    if gate.get(ACCEPT_RULE_KEY) is not None:
        rule_row = next((m for m in rows if str(m["key"]).endswith("_accept_rule")), None)
        if rule_row is not None and rule_row["verdict"] == "fail":
            raise SystemExit(f"v5e-score: [{args.stage}] pre-registers {ACCEPT_RULE_KEY} = "
                             f"{gate[ACCEPT_RULE_KEY]!r} and this campaign's verdicts were not all produced "
                             f"under it — {rule_row['source']} (rows written to {out}; every arm UNREAD)")
    return 1 if any(m["verdict"] == "fail" for m in rows) else 0


# ══ tt-score ═════════════════════════════════════════════════════════════════════════════════════
def cmd_tt_score(args: argparse.Namespace) -> int:
    """The code-tree campaign's K7/K8 and validity rows (`scmd.eval.tt_score`) from a campaign laid
    out as `v5e-score`'s is: `draws/**/{manifest.json,draws.jsonl}` (every non-gold job must record
    its `run_tier`; a raw tree job is refused — score its printed layer), `verdicts/**/*.jsonl`,
    `floor/floor.json`. The gold positive control is the tree path's
    (`tools/measure/tree_gold_control.py`'s control.json, `--gold-control`), never a flat `--gold`
    job: `v5e-draw` refuses `--gold` on a tree job. `--campaign` has no default: unlike [S43f]'s,
    this campaign's directory is not fixed anywhere a default could read it from."""
    from scmd.common.paths import repo_root
    from scmd.eval import v5e_population as P
    from scmd.eval.tt_score import PREREG_PATH, tt_measurements
    from scmd.eval.v5e_score import ScoreError
    from scmd.lean.v5e_verify import read_verdicts

    camp = Path(args.campaign)
    prereg_p = Path(args.prereg) if args.prereg else repo_root() / PREREG_PATH
    prereg = json.loads(prereg_p.read_text("utf-8"))
    vfiles = sorted((camp / "verdicts").rglob("*.jsonl")) if (camp / "verdicts").is_dir() else []
    verdicts, n_conf, conflicts = read_verdicts(vfiles)
    pname = str(getattr(args, "population_key", "") or prereg["population"]["name"])
    doc = P.load_fixture(args.population or str(repo_root() / prereg["population"]["fixture"]))
    e = P.population_entry(doc, pname, where=str(args.population or prereg["population"]["fixture"]))
    pop = {"names": e["names"], "sha": e["names_sha256"], "final": bool(doc.get("final")), "name": pname}
    jobs = load_jobs(camp, verdicts, population_sha=pop["sha"])
    incumbent = [load_job(Path(d), verdicts) for d in (args.incumbent or ())]
    floor_p = Path(args.floor) if args.floor else floor_path(camp, pname)
    floor = json.loads(floor_p.read_text("utf-8")) if floor_p.is_file() else None
    gold = None
    gold_p = Path(args.gold_control) if args.gold_control else camp / "controls" / "tree_gold" / "control.json"
    if gold_p.is_file():
        g = json.loads(gold_p.read_text("utf-8"))
        gold = {"accepted": int(g["accepted"]), "n": int(g["n_targets"]), "source": str(gold_p),
                "population_key": g.get("population_key"), "view_id": g.get("view_id")}
    detail = {"population": pop, "floor": floor, "jobs": jobs, "gold": gold,
              "incumbent": incumbent, **({"conflicts": n_conf} if vfiles else {})}
    try:
        rows = tt_measurements(detail, prereg)
    except ScoreError as exc:
        raise SystemExit(f"tt-score: {exc}") from exc
    out = Path(args.out) if args.out else camp / "tt-score"
    out.mkdir(parents=True, exist_ok=True)
    for m in rows:
        v = m["measured"]
        shown = f"{v:.6g}" if isinstance(v, float) else str(v)
        _log(f"  {m['verdict'].upper():4s} {m['key']:44s} {shown[:48]:>48s} {m['tol']} {m['target']}")
    (out / "measurements.json").write_text(json.dumps(rows, indent=2, sort_keys=True) + "\n", "utf-8")
    summary = {"measurements": rows, "n_jobs": len(jobs), "verdict_files": [str(p) for p in vfiles],
               "conflicts": conflicts[:50], "prereg": str(prereg_p), "population_sha": pop["sha"],
               "floor": str(floor_p) if floor else None, "gold_control": str(gold_p) if gold else None,
               "incumbent": list(args.incumbent or ())}
    (out / "SUMMARY.json").write_text(json.dumps(summary, indent=1, sort_keys=True, default=str) + "\n",
                                      "utf-8")
    _log(f"wrote {out / 'measurements.json'}")
    return 1 if any(m["verdict"] == "fail" for m in rows) else 0


# ══ registration ═════════════════════════════════════════════════════════════════════════════════
def _run_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--host", default="", help="host config name (default: this host's)")
    p.add_argument("--config", required=True, help="the run's config (configs/pilot40m-v5e-*.toml)")
    p.add_argument("--set", action="append", default=[], help="config override k=v, as `scmd.train.run`")
    p.add_argument("--population", default="", help="the committed population fixture")
    p.add_argument("--population-key", default="",
                   help="which entry of the fixture's `populations` (default test1000; a v6 slice name)")
    p.add_argument("--dev-n", type=int, default=0, help="DEVELOPMENT: the population rule on the view, n rows")
    p.add_argument("--dev-seed", type=int, default=20261004)
    p.add_argument("--limit", type=int, default=0, help="first N targets only (a diagnostic)")
    p.add_argument("--targets-file", default="",
                   help="X-064: only these population names (one per line), in population order")
    p.add_argument("--device", default="cpu")
    p.add_argument("--threads", type=int, default=0)
    p.add_argument("--stage", default=DEFAULT_STAGE,
                   help="the gates.toml stanza whose draw_hosts apply (default S43f)")


def _oracle_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--release", required=True, help="the scmdb/5 release (its database is the verifier's)")
    p.add_argument("--database-id", default="", help="refuse a release whose database_id differs")
    p.add_argument("--scmd-bench", required=True, help="the scmd-bench checkout that runs `rowcheck`")
    p.add_argument("--spec", required=True, help="its spec for the release's database (node1 paths)")
    p.add_argument("--jobs", type=int, default=2)
    p.add_argument("--cap-gb", type=int, default=8,
                   help="a light worker's cap, the MAXIMUM over the per-family table (MemoryPolicy)")
    p.add_argument("--heavy-cap-gb", type=int, default=16,
                   help="a heavy worker's cap, the maximum over the table; a family needing more is "
                        "refused up front as module_too_heavy (v6a P2M needs 64: R22 / V11-03 B)")
    p.add_argument("--slice-cap-gb", type=int, default=24, help="the workers' slice total, the maximum")
    p.add_argument("--reserve-gb", type=int, default=12)
    p.add_argument("--audit-mode", choices=("auto", "command", "oracle"), default="auto",
                   help="the axiom audit: `command` appends the #eval (needs `Lean` imported; the [S43f] "
                        "path), `oracle` reads the axioms the oracle collects (`audit: true`), `auto` "
                        "picks oracle for Init/Std and command elsewhere")
    p.add_argument("--max-requests", type=int, default=20000)
    p.add_argument("--max-per-module", type=int, default=256,
                   help="candidates of one module per rowcheck call (its worker's timeout is 3w+600 s)")
    p.add_argument("--packing", choices=("module", "heavy"), default="module",
                   help="WP-S3: which module chunks share a rowcheck call (scmd.lean.v5e_verify.PACKINGS). "
                        "`module` (default, unchanged): (family, module) order, a new call at each repeated "
                        "module, so a slow module's chunk can run alone on one worker. `heavy`: first-fit "
                        "decreasing by chunk size, so big chunks of different modules share calls. Chunk "
                        "size (--max-per-module, hence each worker's 3w+600 s budget), one family per call "
                        "and --max-requests hold in both; the verdict file is the same bytes in both; calls "
                        "stay sequential (more in flight would contend for the workers' slice and CPU, and "
                        "contention can turn a candidate near its budget into a timeout)")
    p.add_argument("--bisect", choices=("sequential", "shared"), default="sequential",
                   help="WP-S4: how a call's failed modules are narrowed (scmd.lean.v5e_verify.BISECTS). "
                        "`sequential` (default, unchanged): one module after another. `shared`: the halves of "
                        "different failed modules share calls, level by level, so their worker timeouts "
                        "overlap. Same bound (one rowcheck process per call: its admission and --jobs), same "
                        "finality (module_failed only after failing alone), same verdict bytes")
    p.add_argument("--bisect-arity", type=int, default=2,
                   help="WP-S4 (ii): with --bisect shared, split a failed group in this many parts instead of "
                        "two (a hang costs its module's full worker budget at EVERY failing check, so fewer "
                        "levels win); 2 under --bisect sequential")
    p.add_argument("--python", default="", help="the interpreter scmd-bench runs under")


def register(sub: Any) -> None:
    p = sub.add_parser("v5e-population", help="[S43f]: draw the test population from a view")
    p.add_argument("--view", required=True)
    p.add_argument("--n", type=int, default=1000)
    p.add_argument("--seed", type=int, default=20261004)
    p.add_argument("--final", action="store_true", help="the view the arms train on (orchestrator only)")
    p.add_argument("--out", default="tests/fixtures/eval_populations_v5e.json")
    p.add_argument("--slices", action="store_true",
                   help="corpus v6: one population per slice (schemas.V6_SLICES) from the view's slice "
                        "splits, written as populations.<slice> (format scmd-v6-population/1)")
    p.add_argument("--n-per-slice", default="",
                   help="--slices: rows per slice, one int or `mathlib=200,init=50,...` (default --n)")
    p.add_argument("--no-heldout600", action="store_true",
                   help="skip the heldout600 continuity block (a view with none of corpus_v2's rows)")
    p.set_defaults(func=cmd_v5e_population)

    p = sub.add_parser("v5e-draw", help="[S43f]: N proofs per target from a checkpoint (EMA), decoded")
    _run_args(p)
    p.add_argument("--run", default="", help="the run id (required unless --gold)")
    p.add_argument("--step", type=int, default=0, help="checkpoint step (default: the newest valid)")
    p.add_argument("--release", required=True, help="the scmdb/5 release: constant names for decoding")
    p.add_argument("--out", required=True, help="the job directory (write-once)")
    p.add_argument("--n", type=int, default=64)
    p.add_argument("--batch", type=int, default=64)
    p.add_argument("--steps", type=int, default=DRAW_STEPS_DEFAULT,
                   help="ConfidenceSampler's step budget (refused if changed under --sampler ar)")
    p.add_argument("--temperature", type=float, default=0.7)
    p.add_argument("--draw-seed", type=int, default=1)
    p.add_argument("--load-seed", type=int, default=20261004)
    p.add_argument("--load-epoch", type=int, default=0)
    p.add_argument("--syntax", choices=("off", "l1"), default="off",
                   help="X-063: 'l1' constrains the sampler by the view decoder's hole grammar "
                        "(scmd.model.syntax); 'off' is every [S43f] draw, bitwise")
    p.add_argument("--max-take-per-step", type=int, default=0,
                   help="X-064 M0: cap on positions finalised per example per step (0 = off, the "
                        "campaign). The loop still runs exactly --steps steps and the last step takes "
                        "everything left, so a genuinely sequential draw needs --steps >= Ly")
    p.add_argument("--seq-prefix-frac", type=float, default=0.0,
                   help="X-064 M0: SamplerConfig.seq_prefix_frac (0.0 = off, the campaign)")
    p.add_argument("--seq-prefix-order", choices=("confidence", "position"), default="confidence")
    p.add_argument("--schedule-domain", choices=("block", "eligible"), default="block")
    p.add_argument("--compact", action="store_true",
                   help="X-064: SamplerConfig.compact — decode only the rows not yet done (same "
                        "generator use; bitwise iff the decoder is batch-row independent)")
    p.add_argument("--shared-memory", action="store_true",
                   help="X-064: SamplerConfig.shared_memory — project each layer's cross-attention "
                        "K/V once for the replicated example (same function, not bitwise; measured)")
    p.add_argument("--oom-halve", action="store_true",
                   help="X-064: on CUDA OOM re-draw the target at half the batch (recorded per draw)")
    p.add_argument("--record-ids", action="store_true",
                   help="Stage B / WP-S1 (M4): each flat, AR or A6 draw also records its canvas — "
                        "`ids` cut after the first <eos>, n_pad_interior, steps_taken, and "
                        "first_eos / n_eos / content_after_eos / eos_step when an <eos> exists "
                        "(v5e_draw.id_fields; A6 adds ptr_consts, v5e_draw.dv_id_fields)")
    p.add_argument("--early-exit", action="store_true",
                   help="X-064: SamplerConfig.early_exit — stop a batch once every row's text up to "
                        "its first committed <eos> is final. EXACT (identical decoded draws and "
                        "generator state); at temperature > 0 needs --max-take-per-step 1. Under "
                        "--sampler dv (WP-P6) DvSamplerConfig.early_exit, exact likewise; at "
                        "temperature > 0 needs --steps >= the model's Ly")
    p.add_argument("--ptr-first", action="store_true",
                   help="WP-J (X-087 iv): SamplerConfig.ptr_first — within each step's take budget, "
                        "positions whose choice is a pointer id are committed before content ones "
                        "(with --max-take-per-step 1: the most confident pointer position first)")
    p.add_argument("--ptr-temperature", type=float, default=None,
                   help="WP-J: SamplerConfig.ptr_temperature — the pointer block's own temperature "
                        "(q ∝ p^(1/T) per block on normalised log-probs); unset = --temperature, "
                        "bitwise; refused at --temperature 0")
    p.add_argument("--ptr-slots-min", type=int, default=0,
                   help="WP-J: SamplerConfig.ptr_slots_min — a forced minimum of distinct pointer "
                        "ids per proof, capped per row at its reachable slots (see SamplerConfig)")
    p.add_argument("--abort-after-step", type=int, default=0,
                   help="perf/draw-speed: SamplerConfig.abort_after_step — a row not done by this "
                        "step is ABORTED (a counted failure, never decoded: `aborted`, decode_error "
                        "'aborted_at_step_P'); exact censoring of the uncapped draw (kept rows and "
                        "the generator bitwise). Needs --early-exit. 0 = off. Leo's ruling "
                        "2026-11-02: 256 for new reads")
    p.add_argument("--precision", choices=("fp32", "bf16"), default="fp32",
                   help="perf/draw-speed: 'bf16' runs the sampler under CUDA bf16 autocast (~4x on "
                        "the decoder) — a different sample, recorded in the manifest's sampler block "
                        "so it is never paired with an fp32 arm. ConfidenceSampler model draws only")
    p.add_argument("--ablation", default="", choices=("", "deps_removed"),
                   help="X-087 (i), R1's control: draw with every gold slot deleted from BASE and "
                        "replaced by a matched distractor (assemble2.ABLATIONS); scored as the arm "
                        "label <arm>+deps_removed. Constructed with acknowledged=True: this flag is "
                        "the request")
    p.add_argument("--gold", action="store_true", help="the positive control: each target's gold proof")
    p.add_argument("--gold-corrupt", type=int, default=0,
                   help="the negative control: K near misses per target (gold pointers moved)")
    from scmd.model.tree_sample import DEFAULT_POLICY, POLICIES
    p.add_argument("--sampler", choices=SAMPLERS, default="confidence",
                   help="code-tree training: 'tree' grows proof trees (scmd.model.tree_sample) and "
                        "records them undecoded; 'confidence' is every [S43f] draw, bitwise; 'ar' "
                        "(X-074) decodes a run.arm = 'ar' checkpoint left to right (ArSampler, "
                        "exact early exit at <eos>); 'dv' (A6, X-083) draws an A6 checkpoint over "
                        "its joint columns (DvSampler) and decodes with decode2.decode_proof_dv")
    p.add_argument("--tree-sidecar", default="",
                   help="--sampler tree: the scmd-tree/1 sidecar built on this view (its TreeVocab, "
                        "grammar and legality)")
    p.add_argument("--tree-policy", choices=POLICIES, default=DEFAULT_POLICY,
                   help="--sampler tree: which available holes a step fills (proposal-sampler-eval §1)")
    p.add_argument("--tree-max-steps", type=int, default=0,
                   help="--sampler tree: the step cap (0 = the canvas cap ln); a draw reaching it is "
                        "recorded step_cap, a failure")
    p.add_argument("--tree-ln", type=int, default=0,
                   help="--sampler tree: the canvas cap (0 = the model's tree_ln)")
    p.add_argument("--verbose", action="store_true")
    p.set_defaults(func=cmd_v5e_draw)

    p = sub.add_parser("v5e-print-trees", help="code-tree: a tree draw job's text layer (render -> "
                       "Lean tree_print), written once as a scorable job")
    _oracle_args(p)
    p.add_argument("--draws", nargs="+", required=True, help="RAW tree draw job directories (TreeSampler)")
    p.add_argument("--out", nargs="+", required=True,
                   help="one NEW directory per --draws job, in order (write-once); a campaign's are under draws/")
    p.add_argument("--host", default="", help="host config name (default: this host's)")
    p.add_argument("--config", required=True, help="the tree run's config (its view assembler names the trees)")
    p.add_argument("--set", action="append", default=[], help="config override k=v, as `scmd.train.run`")
    p.add_argument("--tree-sidecar", required=True, help="the scmd-tree/1 sidecar the jobs were drawn with")
    p.add_argument("--request-timeout-s", type=float, default=None,
                   help="scmd-bench's per-request limit (K10); OFF by default — the v4.34.0 port "
                        "(scmd-bench v6/wp-d) does not take it")
    p.set_defaults(func=cmd_v5e_print_trees)

    p = sub.add_parser("v5e-verify", help="[S43f]: kernel-mode verification of draw files")
    _oracle_args(p)
    p.add_argument("--draws", nargs="+", required=True, help="draw job directories or draws.jsonl files")
    p.add_argument("--out", required=True, help="the verdicts .jsonl (a .meta.json goes beside it)")
    p.add_argument("--no-audit", action="store_true", help="NEGATIVE CONTROL ONLY: skip the axiom audit")
    p.add_argument("--no-guard", action="store_true", help="NEGATIVE CONTROL ONLY: skip the text guard")
    p.add_argument("--timeout-verdict", choices=("unverified", "rejected"), default="unverified",
                   help="what a candidate whose module worker timed out with it alone scores: "
                        "unverified ([S43f], the default) or rejected (code-tree training, "
                        "tree_train_prereg.json amendment A2)")
    p.add_argument("--dense-names", choices=("reject", "derive"), default=None,
                   help="a locals_dense release (v6a): `reject` checks every candidate as drawn (served "
                        "names the kernel header does not bind are rejected by Lean); `derive` inverts "
                        "the unit's compaction map on the candidate first (scmd.lean.v5e_dense). "
                        "DEFAULT by release (ruling R1, 2026-10-20): derive on scmdb/5 with locals_dense, "
                        "reject otherwise; the meta records the effective policy")
    p.add_argument("--no-served-check", action="store_true",
                   help="--dense-names derive: do not read text/rows.jsonl to check each map's derivation")
    p.add_argument("--citations", choices=CITATION_MODES, default="on",
                   help="S50 #20: `on` (default) credits an oracle-accepted candidate only when every "
                        "constant its proof text denotes is in its BASE (slots, the arm's core, the "
                        "release's ambient, the target) and it runs no search tactic; `off` is the "
                        "pre-S50 accept rule, recorded in the meta")
    p.add_argument("--reassemble-base", action="store_true",
                   help="a record drawn before S50 (no slot_consts) has its BASE re-assembled from the "
                        "job's config (assemble(row, load_seed, load_epoch)); refused without this flag")
    p.add_argument("--base-config", default="",
                   help="--reassemble-base: this config instead of the one the job's argv names")
    p.add_argument("--base-set", action="append", default=[], help="--base-config overrides k=v")
    p.add_argument("--host", default="", help="host config name for --reassemble-base (default: this host's)")
    p.set_defaults(func=cmd_v5e_verify)

    p = sub.add_parser("v5e-strata", help="WP-S1: per-target gold length, D0/NEAR1 twins, module, gold "
                                          "citations -> <campaign>/strata/<slice>.json")
    p.add_argument("--view", required=True, help="the built view directory (Shard2 + splits.json)")
    p.add_argument("--population", required=True, help="the committed population fixture")
    p.add_argument("--population-key", action="append", default=[],
                   help="a population of the fixture (repeatable; default every one it carries)")
    p.add_argument("--campaign", required=True, help="writes <campaign>/strata/<prefix><slice>.json")
    p.add_argument("--prefix", default="", choices=("", "dv_"),
                   help="'' for the text view (flat, AR and tree arms), dv_ for A6's view (R11)")
    p.set_defaults(func=cmd_v5e_strata)

    p = sub.add_parser("v5e-floor", help="[S43f]: the 15-tactic battery on the population, kernel mode")
    _oracle_args(p)
    p.add_argument("--population", default="")
    p.add_argument("--population-key", default="",
                   help="which entry of the fixture (default test1000; a v6 slice -> floor/<slice>/)")
    p.add_argument("--targets-from-draws", default="", help="DEVELOPMENT: the targets of a draw job")
    p.add_argument("--battery", default="default", choices=sorted(BATTERIES),
                   help="default: GAP-M7-007's 15 tactics (the decision's floor); refresh: WP-S1 M6's "
                        "report-only second floor (grind, cat_disch, fun_prop, lia) into <floor>/refresh/")
    p.add_argument("--out", required=True, help="the floor directory")
    p.set_defaults(func=cmd_v5e_floor)

    p = sub.add_parser("v5e-ptr", help="[S43f]: the epoch-16 stop clause, pointer emission (EMA)")
    _run_args(p)
    p.add_argument("--run", required=True)
    p.add_argument("--step", type=int, default=0)
    p.add_argument("--micro", type=int, default=16)
    p.add_argument("--corruption-seed", type=int, default=20261004)
    p.add_argument("--tree-sidecar", default="",
                   help="a code-tree checkpoint's scmd-tree/1 sidecar (its vocabulary sizes the "
                        "model), as v5e-draw --sampler tree takes it")
    p.add_argument("--out", required=True, help="ptr/<arm>.seed<s>.json under the campaign")
    p.set_defaults(func=cmd_v5e_ptr)

    p = sub.add_parser("v5e-score", help="[S43f]: pass@k, gains, bootstrap, D7 -> measurements.json")
    p.add_argument("--host", default="")
    p.add_argument("--campaign", default="", help=f"default $data_root/data/{S43F_DIR}")
    p.add_argument("--population", default="", help="the committed fixture (default: the draws' targets)")
    p.add_argument("--population-key", default="",
                   help="which entry of the fixture (default test1000; a v6 slice reads only the jobs "
                        "drawn over it, its floor at floor/<slice>/floor.json, writes score/<slice>/)")
    p.add_argument("--floor", default="", help="default <campaign>/floor/floor.json (floor/<slice>/ for a slice)")
    p.add_argument("--r9", default="", help="{arm: bool} R9 at construction (the launch's)")
    p.add_argument("--gates", default="", help="default config/gates.toml")
    p.add_argument("--stage", default=DEFAULT_STAGE,
                   help="the stanza to score against (default S43f)")
    p.add_argument("--bridge-reference", default="",
                   help="X-080's bridge: a REFERENCE campaign's per_target.jsonl (v5e `none`), paired "
                        "by target name with the stage's `bridge_arm` on the statement-identical "
                        "carried rows; read on the stage's bridge slice")
    p.add_argument("--bridge-reference-sampler", default="",
                   help="the reference's sampler as a v5e_score.sampler_signature string "
                        "('confidence/steps=32/T=0.7' = [S43f]'s headline; 'l1seq/steps=512/T=0.7'); "
                        "a <file>.meta.json beside the reference overrides nothing and must agree")
    p.add_argument("--bridge-reference-column", default=BRIDGE_COLUMN,
                   help=f"the reference column (default {BRIDGE_COLUMN})")
    p.add_argument("--tree-gold-control", default="",
                   help="R11: the slice's TREE gold control (tools/measure/tree_gold_control.py "
                        "--source sidecar's control.json; default "
                        "<campaign>/controls/<slice>/tree_gold/control.json). A tree arm "
                        "(`tree_arms`, or a TreeSampler job) is UNREAD without a passing one")
    p.add_argument("--tree-corrupt-control", default="",
                   help="R11: the slice's TREE corrupt control (tools/measure/tree_gold_control.py "
                        "--source sidecar --corrupt K's control.json; default "
                        "<campaign>/controls/<slice>/tree_corrupt/control.json). A tree arm is UNREAD "
                        "without one that accepts no near miss and answers every one")
    p.add_argument("--strata", default="",
                   help="WP-S1: the slice's v5e-strata document (default <campaign>/strata/<slice>.json); "
                        "read only when the stanza declares measurement_contract")
    p.add_argument("--gold-texts", default="",
                   help="WP-S1: the decoded gold texts M1's non-gold pass@32 reads for the text view's arms "
                        "(default <campaign>/controls/<slice>/gold/draws.jsonl; a v5e campaign: "
                        "s43f_v1/controls/none/gold/draws.jsonl)")
    p.add_argument("--out", default="", help="default <campaign>/score")
    p.set_defaults(func=cmd_v5e_score)

    p = sub.add_parser("tt-score", help="code-tree campaign: K7/K8 and the pre-registration's "
                                        "validity rows -> measurements.json")
    p.add_argument("--campaign", required=True, help="the campaign directory (draws/, verdicts/, floor/)")
    p.add_argument("--prereg", default="", help="default tests/fixtures/tree_train_prereg.json")
    p.add_argument("--population", default="",
                   help="the population fixture (default: the pre-registration's)")
    p.add_argument("--population-key", default="",
                   help="which entry of the fixture (default: the pre-registration's population.name)")
    p.add_argument("--floor", default="", help="default <campaign>/floor/floor.json (floor/<slice>/ for a slice)")
    p.add_argument("--gold-control", default="",
                   help="tools/measure/tree_gold_control.py's control.json (default "
                        "<campaign>/controls/tree_gold/control.json); absent = the row is MISSING")
    p.add_argument("--incumbent", nargs="*", default=[],
                   help="REPORT-ONLY: [S43f] none e100 draw job directories drawn with the flat "
                        "incumbent")
    p.add_argument("--out", default="", help="default <campaign>/tt-score")
    p.set_defaults(func=cmd_tt_score)


__all__ = ["BATTERY", "BRIDGE_COLUMN", "DEFAULT_STAGE", "DRAW_HOST", "S43F_DIR", "battery", "floor_path",
           "identical_keys", "init_seed_of", "load_bridge_reference", "load_controls", "load_job",
           "load_jobs", "register", "stage_keys"]
