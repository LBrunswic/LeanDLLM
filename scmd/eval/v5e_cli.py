"""`[S43f]`'s six passes, registered into `scmd.eval.cli` (`python -m scmd.eval.cli v5e-…`).

    v5e-population  draw the 1,000-row test population from a view → the committed fixture
    v5e-draw        N proofs per target from one checkpoint's EMA weights, decoded (or `--gold`)
    v5e-verify      kernel-mode verification of draw files (scmd-bench `scmdb rowcheck`)
    v5e-floor       the zero-parameter tactic battery on the population, kernel mode
    v5e-ptr         the epoch-16 stop clause: pointer emission on held-out real positions
    v5e-score       pass@k, the paired gains, the bootstrap, D7, and `[S43f]`'s measurement rows

The campaign directory (`--campaign`, by default `$data_root/data/s43f_v1`) is the contract
between them: `draws/<arm>/seed<s>/epoch<e>/{draws.jsonl,manifest.json}`,
`verdicts/**/<name>.jsonl` (+ `.meta.json`), `floor/{verdicts.jsonl,floor.json}`,
`ptr/<arm>.seed<s>.json`, and `score/{measurements.json,SUMMARY.json,per_target.jsonl}`.
Each pass writes its own subtree and reads the others; nothing is computed twice.
"""
from __future__ import annotations

import argparse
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
    stage they are renamed to that stage's (`eval.s43g_…`), so a report can never file one stage's
    measurement under another's key. Identity for the default stage."""
    if stage == DEFAULT_STAGE:
        return rows
    low = stage.lower()
    out = []
    for m in rows:
        k = str(m["key"])
        for fam in ("eval", "train"):
            if k.startswith(f"{fam}.s43f_"):
                k = f"{fam}.{low}_" + k[len(f"{fam}.s43f_"):]
        out.append({**m, "key": k})
    return out


def _source(args: argparse.Namespace) -> tuple[Any, Any, Any]:
    """`(host cfg, RunSpec, V5eSource)` for `--host --config --set`."""
    from scmd.common.paths import load_host_config
    from scmd.train.run import RunSpec
    from scmd.train.v5e import V5eSource

    cfg = load_host_config(args.host or None)
    spec = RunSpec.load(Path(args.config), list(args.set or ()))
    src = V5eSource.from_host(cfg, spec, device="cpu")
    return cfg, spec, src


def _layer(release: str, database_id: str) -> Any:
    from scmd.data.view.source2 import Scmdb5Layer
    return Scmdb5Layer(release, expect_database_id=database_id)


def carry_population(entry: Mapping[str, Any], shard: Any, *, population: str = "") -> str | None:
    """A committed population drawn on ANOTHER view is accepted only when the two views share a
    database and the population rule, re-run on THIS view (`v5e_population.draw_population` with the
    entry's own `n` and `seed`), gives the same names (`names_sha256`): the view's rows and splits are
    then the same where the rule reads them (arm 3's deep view keeps 545a1e67's `examples/*` and
    splits byte for byte). Returns the view_id the population was carried from, None when it was
    drawn on this view; refuses anything else."""
    from scmd.eval import v5e_population as P

    man = shard.manifest["view"]
    if entry["view_id"] == man["view_id"]:
        return None
    if entry.get("database_id") != man["database_id"]:
        raise SystemExit(f"--population {population} was drawn on view {entry['view_id'][:16]} of database "
                         f"{str(entry.get('database_id'))[:16]}; this checkpoint's view "
                         f"{man['view_id'][:16]} is database {man['database_id'][:16]}: not carried")
    d = P.draw_population(shard.dir, n=int(entry["n"]), seed=int(entry["seed"]))["test1000"]
    if d["names_sha256"] != entry["names_sha256"]:
        raise SystemExit(f"--population {population} was drawn on view {entry['view_id'][:16]}; re-drawn "
                         f"by its rule on this checkpoint's view {man['view_id'][:16]} it is "
                         f"{d['names_sha256'][:16]}, not {entry['names_sha256'][:16]}: not carried")
    return str(entry["view_id"])


def _keys(args: argparse.Namespace, src: Any) -> tuple[list[str], dict[str, Any]]:
    """The targets: the committed fixture (`--population`), or — a DEVELOPMENT run only — the
    population rule applied to the source's own view at `--dev-n` rows (stamped as such)."""
    from scmd.eval import v5e_population as P

    if args.population:
        doc = P.load_fixture(args.population)
        e = doc["populations"]["test1000"]
        carried = carry_population(e, src.shard, population=str(args.population))
        keys = list(e["names"])
        info = {"population": str(args.population), "population_sha": e["names_sha256"],
                "population_final": bool(doc.get("final")), "development": False}
        if carried is not None:
            info["population_carried_from"] = carried
    elif args.dev_n:
        d = P.draw_population(src.shard.dir, n=int(args.dev_n), seed=int(args.dev_seed))
        keys = list(d["test1000"]["names"])
        info = {"population": f"DEVELOPMENT: the population rule on {src.shard.dir.name}, n={args.dev_n}",
                "population_sha": d["test1000"]["names_sha256"], "population_final": False,
                "development": True}
    else:
        raise SystemExit("name the targets: --population <fixture> (a campaign) or --dev-n N "
                         "(a development run on the checkpoint's own view)")
    if args.limit:
        keys = keys[:int(args.limit)]
        info["limit"] = int(args.limit)
    return keys, info


def _device(args: argparse.Namespace) -> str:
    dev = str(args.device)
    # A caller that names no stage (a programmatic Namespace) gets the DEFAULT stage's stanza, which
    # is still read and enforced; this is a default, not a skipped check.
    stage = getattr(args, "stage", DEFAULT_STAGE)
    hosts = [str(h) for h in (_gate(stage=stage).get("draw_hosts") or (DRAW_HOST,))]
    if dev.startswith("cuda") and socket.gethostname() not in hosts:
        raise SystemExit(f"--device {dev} on {socket.gethostname()}: [S43f]'s draws run on {hosts} "
                         "only, one card per (checkpoint epoch, seed) group (GAP-M7-008)")
    return dev


def _checkpoint(cfg: Any, args: argparse.Namespace, spec: Any, device: str) -> tuple[Any, Any, Any, dict]:
    from scmd.eval.smoke import load_eval_model

    model, ema, meta = load_eval_model(cfg, args.run, model_tier=spec.model_tier,
                                       step=(int(args.step) or None), device=device)
    cr = meta.config_resolved
    spe = int((cr.get("derived") or {}).get("steps_per_epoch") or 0)
    rec = {"run": args.run, "step": int(meta.step), "steps_per_epoch": spe,
           "epochs_completed": (int(meta.step) // spe) if spe and int(meta.step) % spe == 0 else None,
           "run_epochs": int(cr.get("epochs")) if cr.get("epochs") is not None else None,
           "corpus_id": cr.get("corpus_id"), "ema_decay": float(meta.ema_decay),
           "ema_n_updates": getattr(meta, "ema_n_updates", None), "model_tier": spec.model_tier,
           "train_host": getattr(meta, "host", None), "git_sha": getattr(meta, "git_sha", None)}
    return model, ema, meta, rec


# ══ v5e-population ═══════════════════════════════════════════════════════════════════════════════
def cmd_v5e_population(args: argparse.Namespace) -> int:
    from scmd.common.paths import repo_root
    from scmd.eval import v5e_population as P

    pops = json.loads((repo_root() / "tests/fixtures/eval_populations.json").read_text("utf-8"))
    h600 = pops["populations"]["heldout600"]["names"]
    d = P.draw_population(args.view, n=int(args.n), seed=int(args.seed), heldout600=h600)
    doc = P.fixture_doc(d["test1000"], d["heldout600_continuity"], final=bool(args.final))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    e = d["test1000"]
    _log(f"{e['n']} rows ({e['by_family']}) of view {e['view_id'][:16]} ({e['view_stage']}), "
         f"sha {e['names_sha256']} -> {out} (final = {bool(args.final)})")
    return 0


# ══ v5e-draw ═════════════════════════════════════════════════════════════════════════════════════
def cmd_v5e_draw(args: argparse.Namespace) -> int:
    import torch

    from scmd.eval import v5e_draw as D
    from scmd.model.sample import ConfidenceSampler, SamplerConfig

    if args.threads:
        torch.set_num_threads(int(args.threads))
    device = _device(args)
    cfg, spec, src = _source(args)
    keys, pinfo = _keys(args, src)
    targets = D.rows_for(src.shard, src.splits_doc or json.loads(
        (src.shard.dir / "splits.json").read_text("utf-8")), keys)
    tok, tok_where = D.view_tokenizer(src.shard)
    vman = src.shard.manifest["view"]
    layer = _layer(args.release, vman["database_id"])
    # Names decoded as the view's gold oracle decodes them (bare where they resolve; view a45193d).
    bare_of = D.bare_resolvers(layer)
    dcfg = D.DrawConfig(n=1 if args.gold else int(args.n), steps=int(args.steps),
                        temperature=float(args.temperature), batch=int(args.batch),
                        draw_seed=int(args.draw_seed), load_seed=int(args.load_seed),
                        load_epoch=int(args.load_epoch))
    common = {"arm": src.info.get("arm"), "seed": int(spec.seed), "view_id": vman["view_id"], "database_id": vman["database_id"],
              "view_stage": src.shard.manifest.get("stage"), "tokenizer": tok_where,
              "core_sha256": src.info.get("core_sha256"), **pinfo, "argv": sys.argv[1:]}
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
                a = src.asm.assemble(int(row), seed=dcfg.load_seed, epoch=dcfg.load_epoch)
                try:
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
                    fh.write(json.dumps({"target": key, "row": int(row), "c": int(a.const_id), "draw": 0,
                                         "text": None, "proof_sha": None, "decode_error": None,
                                         "excluded": EXCLUDED_NO_POINTER},
                                        ensure_ascii=False, sort_keys=True) + "\n")
                for j, (t, err) in enumerate(zip(texts, errs)):
                    fh.write(json.dumps({"target": key, "row": int(row), "c": int(a.const_id), "draw": j,
                                         "text": t, "proof_sha": None if t is None else D.proof_sha(t),
                                         "decode_error": err}, ensure_ascii=False, sort_keys=True) + "\n")
        kind = "gold" if args.gold else f"corrupted_gold x{int(args.gold_corrupt)}"
        man = {"format": D.FORMAT, "gold": kind, **common, "draw": dcfg.as_dict(),
               "n_targets": len(targets), "n_excluded_no_pointer": n_excluded,
               "wall_s": round(time.time() - t0, 1),
               "identity": {"host": socket.gethostname()}}
        (out / "manifest.json").write_text(json.dumps(man, indent=1, sort_keys=True) + "\n", "utf-8")
        _log(f"{kind.upper()}: {len(targets)} targets ({n_excluded} excluded, no pointer to move) -> {f}")
        return 0
    model, ema, meta, ck = _checkpoint(cfg, args, spec, device)
    if ck["corpus_id"] and ck["corpus_id"] != vman["view_id"]:
        raise SystemExit(f"run {args.run} trained on {str(ck['corpus_id'])[:16]}; this view is "
                         f"{vman['view_id'][:16]}")
    sampler = ConfidenceSampler(SamplerConfig(steps=dcfg.steps, temperature=dcfg.temperature))
    man = D.run_draws(model, ema, src, targets, dcfg, sampler=sampler, tok=tok,
                      name_parts=layer.parts, device=device, out=out,
                      manifest={**common, "checkpoint": ck, "ema": True,
                                "sampler": {"class": "ConfidenceSampler", "steps": dcfg.steps,
                                            "temperature": dcfg.temperature}},
                      progress=_log if args.verbose else None, bare_of=bare_of)
    _log(f"{man['n_candidates']} candidates ({man['n_targets']} targets x {dcfg.n}), "
         f"{man['decode_errors']} undecodable, {man['wall_s']} s ({man['s_per_candidate']} s each) "
         f"on {man['draw_identity']} -> {out}")
    return 0


# ══ v5e-verify ═══════════════════════════════════════════════════════════════════════════════════
def _oracle(args: argparse.Namespace) -> tuple[Any, Any]:
    from scmd.lean import v5e_verify as VV

    pins = VV.check_pins(args.scmd_bench, args.spec, args.release,
                         expect_database_id=args.database_id or None)
    check = VV.bound_rowcheck(pins, jobs=int(args.jobs), cap_gb=int(args.cap_gb),
                              heavy_cap_gb=int(args.heavy_cap_gb), slice_cap_gb=int(args.slice_cap_gb),
                              reserve_gb=int(args.reserve_gb), python=args.python or sys.executable)
    return pins, check


def _targets(layer: Any, pairs: Sequence[tuple[str, int]]) -> dict[str, Any]:
    from scmd.lean.v5e_verify import Target
    return {k: Target(k, int(c), layer.module_of(int(c)), tuple(layer.parts(int(c)))) for k, c in pairs}


def cmd_v5e_verify(args: argparse.Namespace) -> int:
    from scmd.eval.v5e_draw import read_draws
    from scmd.lean import v5e_verify as VV

    pins, check = _oracle(args)
    layer = _layer(args.release, pins.database_id)
    draws = [d for p in args.draws for d in read_draws(Path(p) / "draws.jsonl" if Path(p).is_dir() else p)]
    tg = _targets(layer, sorted({(d["target"], int(d["c"])) for d in draws}))
    cands = [(tg[d["target"]], d["text"]) for d in draws if d.get("text") is not None]
    res = VV.verify(cands, check=check, audit=not args.no_audit, guard=not args.no_guard,
                    max_requests=int(args.max_requests),
                    max_per_module=int(args.max_per_module), progress=_log)
    VV.write_verdicts(args.out, res, pins.as_dict(),
                      extra={"draws": [str(p) for p in args.draws], "n_draw_records": len(draws),
                             "n_decode_errors": sum(1 for d in draws
                                                    if d.get("text") is None and not d.get("excluded")),
                             "n_excluded": sum(1 for d in draws if d.get("excluded")),
                             "host": socket.gethostname(), "audit": not args.no_audit,
                             "guard": not args.no_guard,
                             "s_per_unique": round(res.wall_s / max(1, res.n_unique), 4),
                             "cpu_s_per_unique": (round(res.cpu["workers_s"] / max(1, res.n_unique), 4)
                                                  if res.cpu.get("workers_s") is not None else None)})
    _log(f"{res.n_candidates} candidates, {res.n_unique} distinct, {res.counts()} in {res.wall_s} s, "
         f"cpu {res.cpu} "
         f"({res.log.calls} rowcheck calls, {res.log.bisect_calls} bisect) -> {args.out}")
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


def battery() -> tuple[str, ...]:
    return BATTERY


def cmd_v5e_floor(args: argparse.Namespace) -> int:
    from scmd.eval import v5e_population as P
    from scmd.eval.v5e_draw import read_draws
    from scmd.lean import v5e_verify as VV

    pins, check = _oracle(args)
    layer = _layer(args.release, pins.database_id)
    if args.population:
        e = P.load_fixture(args.population)["populations"]["test1000"]
        pairs = list(zip(e["names"], e["const_ids"]))
        pop_sha = e["names_sha256"]
    elif args.targets_from_draws:
        pairs = sorted({(d["target"], int(d["c"])) for d in read_draws(Path(args.targets_from_draws) / "draws.jsonl")})
        pop_sha = P.names_sha([k for k, _ in pairs])
    else:
        raise SystemExit("name the targets: --population <fixture> or --targets-from-draws <dir>")
    tg = _targets(layer, pairs)
    bat = battery()
    cands = [(tg[k], f":= {t}") for k, _ in pairs for t in bat]
    res = VV.verify(cands, check=check, max_requests=int(args.max_requests),
                    max_per_module=int(args.max_per_module), progress=_log)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    VV.write_verdicts(out / "verdicts.jsonl", res, pins.as_dict(), extra={"battery": list(bat)})
    idx = res.index()
    per_tac = {t: sorted(k for k, _ in pairs if idx[(k, VV.proof_sha(f':= {t}'))].verdict == VV.V_ACCEPTED)
               for t in bat}
    reach = sorted({k for ks in per_tac.values() for k in ks})
    unver = sum(1 for c in res.checked if c.verdict == VV.V_UNVERIFIED)
    doc = {"battery": list(bat), "n_targets": len(pairs), "population_sha": pop_sha,
           "reachable": reach, "n_reachable": len(reach), "floor": len(reach) / max(1, len(pairs)),
           "per_tactic": {t: len(v) for t, v in per_tac.items()}, "n_unverified": unver,
           "counts": res.counts(), "wall_s": res.wall_s, "pins": pins.as_dict(),
           "s_per_check": round(res.wall_s / max(1, res.n_unique), 4), "cpu_s": res.cpu}
    (out / "floor.json").write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", "utf-8")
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
    model, ema, meta, ck = _checkpoint(cfg, args, spec, device)
    rec = D.pointer_emission(model, ema, src, rows, seed=int(args.corruption_seed),
                             micro=int(args.micro), device=device)
    rec.update({"arm": src.info.get("arm"), "seed": int(spec.seed), "checkpoint": ck, **pinfo})
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n", "utf-8")
    _log(f"pointer emission ratio {rec['ratio']} (pred {rec['pred_share']}, gold {rec['gold_share']}) "
         f"-> {out}")
    return 0


# ══ v5e-score ════════════════════════════════════════════════════════════════════════════════════
def load_jobs(campaign: Path, verdicts: dict) -> list[Any]:
    from scmd.eval.v5e_draw import read_draws
    from scmd.eval.v5e_score import Job, join

    jobs = []
    for man_p in sorted((campaign / "draws").rglob("manifest.json")):
        man = json.loads(man_p.read_text("utf-8"))
        if man.get("gold"):
            continue
        per, _cnt = join(list(read_draws(man_p.parent / "draws.jsonl")), verdicts)
        ck = man.get("checkpoint") or {}
        seed = man.get("seed")
        jobs.append(Job(arm=str(man.get("arm")), seed=int(seed) if seed is not None else _seed_of(man_p),
                        epochs_completed=ck.get("epochs_completed"), run_epochs=ck.get("run_epochs"),
                        identity=str(man.get("draw_identity")),
                        population_sha=str(man.get("population_sha")), per_target=per,
                        ablation=man.get("ablation")))
    return jobs


def _seed_of(p: Path) -> int:
    for part in p.parts:
        if part.startswith("seed") and part[4:].isdigit():
            return int(part[4:])
    raise SystemExit(f"{p}: no seed<N> directory and no seed in the manifest")


def cmd_v5e_score(args: argparse.Namespace) -> int:
    from scmd.eval import v5e_population as P
    from scmd.eval.v5e_score import s43f_measurements
    from scmd.lean.v5e_verify import read_verdicts

    camp = _campaign(args)
    gate = _gate(args.gates, args.stage)
    vfiles = [p for p in sorted((camp / "verdicts").rglob("*.jsonl"))]
    verdicts, n_conf, conflicts = read_verdicts(vfiles)
    jobs = load_jobs(camp, verdicts)
    doc = P.load_fixture(args.population) if args.population else None
    if doc is not None:
        e = doc["populations"]["test1000"]
        pop = {"names": e["names"], "sha": e["names_sha256"], "final": bool(doc.get("final"))}
    else:
        keys = sorted({k for j in jobs for k in j.per_target})
        pop = {"names": keys, "sha": P.names_sha(keys), "final": False}
    floor_p = Path(args.floor) if args.floor else camp / "floor" / "floor.json"
    floor = json.loads(floor_p.read_text("utf-8")) if floor_p.is_file() else None
    ptr16 = {}
    for p in sorted((camp / "ptr").glob("*.json")) if (camp / "ptr").is_dir() else []:
        r = json.loads(p.read_text("utf-8"))
        if (r.get("checkpoint") or {}).get("epochs_completed") == 16:
            ptr16[(str(r["arm"]), int(r["seed"]))] = r
    r9 = json.loads(Path(args.r9).read_text("utf-8")) if args.r9 else {}
    detail = {"population": pop, "floor": floor, "jobs": jobs, "conflicts": n_conf, "ptr16": ptr16,
              "r9": r9, "continuity": (doc or {}).get("heldout600_continuity")}
    rows = stage_keys(s43f_measurements(detail, gate), args.stage)
    out = Path(args.out) if args.out else camp / "score"
    out.mkdir(parents=True, exist_ok=True)
    for m in rows:
        v = m["measured"]
        shown = f"{v:.6g}" if isinstance(v, float) else str(v)
        _log(f"  {m['verdict'].upper():4s} {m['key']:58s} {shown[:40]:>40s} {m['tol']} {m['target']}")
    (out / "measurements.json").write_text(json.dumps(rows, indent=2, sort_keys=True) + "\n", "utf-8")
    floor_hit = set((floor or {}).get("reachable") or [])
    with open(out / "per_target.jsonl", "w", encoding="utf-8") as fh:
        for t in pop["names"]:
            rec: dict[str, Any] = {"target": t, "floor": t in floor_hit}
            for j in jobs:
                n, c = j.nc(t)
                rec[f"{j.arm}.seed{j.seed}.e{j.epochs_completed}"] = [n, c]
            fh.write(json.dumps(rec, sort_keys=True) + "\n")
    summary = {"measurements": rows, "n_jobs": len(jobs), "verdict_files": [str(p) for p in vfiles],
               "conflicts": conflicts[:50], "population_sha": pop["sha"],
               "population_final": pop["final"], "floor": str(floor_p) if floor else None}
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
    p.add_argument("--dev-n", type=int, default=0, help="DEVELOPMENT: the population rule on the view, n rows")
    p.add_argument("--dev-seed", type=int, default=20261004)
    p.add_argument("--limit", type=int, default=0, help="first N targets only (a diagnostic)")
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
    p.add_argument("--cap-gb", type=int, default=8)
    p.add_argument("--heavy-cap-gb", type=int, default=16)
    p.add_argument("--slice-cap-gb", type=int, default=24)
    p.add_argument("--reserve-gb", type=int, default=12)
    p.add_argument("--max-requests", type=int, default=20000)
    p.add_argument("--max-per-module", type=int, default=256,
                   help="candidates of one module per rowcheck call (its worker's timeout is 3w+600 s)")
    p.add_argument("--python", default="", help="the interpreter scmd-bench runs under")


def register(sub: Any) -> None:
    p = sub.add_parser("v5e-population", help="[S43f]: draw the test population from a view")
    p.add_argument("--view", required=True)
    p.add_argument("--n", type=int, default=1000)
    p.add_argument("--seed", type=int, default=20261004)
    p.add_argument("--final", action="store_true", help="the view the arms train on (orchestrator only)")
    p.add_argument("--out", default="tests/fixtures/eval_populations_v5e.json")
    p.set_defaults(func=cmd_v5e_population)

    p = sub.add_parser("v5e-draw", help="[S43f]: N proofs per target from a checkpoint (EMA), decoded")
    _run_args(p)
    p.add_argument("--run", default="", help="the run id (required unless --gold)")
    p.add_argument("--step", type=int, default=0, help="checkpoint step (default: the newest valid)")
    p.add_argument("--release", required=True, help="the scmdb/5 release: constant names for decoding")
    p.add_argument("--out", required=True, help="the job directory (write-once)")
    p.add_argument("--n", type=int, default=64)
    p.add_argument("--batch", type=int, default=64)
    p.add_argument("--steps", type=int, default=32)
    p.add_argument("--temperature", type=float, default=0.7)
    p.add_argument("--draw-seed", type=int, default=1)
    p.add_argument("--load-seed", type=int, default=20261004)
    p.add_argument("--load-epoch", type=int, default=0)
    p.add_argument("--gold", action="store_true", help="the positive control: each target's gold proof")
    p.add_argument("--gold-corrupt", type=int, default=0,
                   help="the negative control: K near misses per target (gold pointers moved)")
    p.add_argument("--verbose", action="store_true")
    p.set_defaults(func=cmd_v5e_draw)

    p = sub.add_parser("v5e-verify", help="[S43f]: kernel-mode verification of draw files")
    _oracle_args(p)
    p.add_argument("--draws", nargs="+", required=True, help="draw job directories or draws.jsonl files")
    p.add_argument("--out", required=True, help="the verdicts .jsonl (a .meta.json goes beside it)")
    p.add_argument("--no-audit", action="store_true", help="NEGATIVE CONTROL ONLY: skip the axiom audit")
    p.add_argument("--no-guard", action="store_true", help="NEGATIVE CONTROL ONLY: skip the text guard")
    p.set_defaults(func=cmd_v5e_verify)

    p = sub.add_parser("v5e-floor", help="[S43f]: the 15-tactic battery on the population, kernel mode")
    _oracle_args(p)
    p.add_argument("--population", default="")
    p.add_argument("--targets-from-draws", default="", help="DEVELOPMENT: the targets of a draw job")
    p.add_argument("--out", required=True, help="the floor directory")
    p.set_defaults(func=cmd_v5e_floor)

    p = sub.add_parser("v5e-ptr", help="[S43f]: the epoch-16 stop clause, pointer emission (EMA)")
    _run_args(p)
    p.add_argument("--run", required=True)
    p.add_argument("--step", type=int, default=0)
    p.add_argument("--micro", type=int, default=16)
    p.add_argument("--corruption-seed", type=int, default=20261004)
    p.add_argument("--out", required=True, help="ptr/<arm>.seed<s>.json under the campaign")
    p.set_defaults(func=cmd_v5e_ptr)

    p = sub.add_parser("v5e-score", help="[S43f]: pass@k, gains, bootstrap, D7 -> measurements.json")
    p.add_argument("--host", default="")
    p.add_argument("--campaign", default="", help=f"default $data_root/data/{S43F_DIR}")
    p.add_argument("--population", default="", help="the committed fixture (default: the draws' targets)")
    p.add_argument("--floor", default="", help="default <campaign>/floor/floor.json")
    p.add_argument("--r9", default="", help="{arm: bool} R9 at construction (the launch's)")
    p.add_argument("--gates", default="", help="default config/gates.toml")
    p.add_argument("--stage", default=DEFAULT_STAGE,
                   help="the stanza to score against (default S43f)")
    p.add_argument("--out", default="", help="default <campaign>/score")
    p.set_defaults(func=cmd_v5e_score)


__all__ = ["BATTERY", "DEFAULT_STAGE", "DRAW_HOST", "S43F_DIR", "battery", "load_jobs", "register",
           "stage_keys"]
