"""Stage 1: every sampler variant over the pinned targets, WITHOUT LEAN. The campaign's cheap stage.

NOT A GATED MEASUREMENT. It writes no `measurements.json`, satisfies no `required_measurement`,
spawns no REPL, and lives in `tools/measure/` rather than under `scmd.eval.cli` precisely so that it
is STRUCTURALLY INCAPABLE of producing a gated row — every `scmd.eval.cli` subcommand except
`denoise-trace` writes into `_STAGE_DIR`, where `tools/scoreboard.py` reads.

WHY A LEAN-FREE STAGE EXISTS AT ALL
───────────────────────────────────
A scored 200x4 pass@1 run costs ~1,750 s on node1 and Lean is ~1,450 s of it. Dropping the verifier
makes a variant 5-15x cheaper, which is the difference between screening thirteen and screening
three. What it buys is STRUCTURE — does the decoder emit syntactically coherent Lean — which is
exactly what Stage 0 measured the failures to be: 221 of 800 SCMD candidates carry unbalanced
delimiters against the AR arm's 97, and not one of them verified.

What it does NOT buy is pass@1. A variant that improves every structural column and proves nothing
is a real possibility (`B_anchor_topk1` is that variant by construction, which is why `distinct_frac`
is a promotion criterion), and Stage 2 is where a shortlist meets Lean.

THE SCREEN'S VERDICT MUST TRANSFER, SO IT SHARES CODE RATHER THAN AGREEING WITH IT
─────────────────────────────────────────────────────────────────────────────────
Every structural column comes from `scmd.eval.smoke.structural_row` — the same function
`--dump-candidates` calls on the scored path — and every bucket from
`tools/measure/failure_taxonomy.classify`, the same classifier that produced Stage 0's fixture. Two
implementations of `live_after_first_pad` that disagreed on one edge case would make this stage's
shortlist a statement about a program the expensive stage does not run.

THE COUPLING CHECK, AND WHY IT IS THE POINT OF RUNNING `baseline` FIRST
──────────────────────────────────────────────────────────────────────
`plan/P8-gate/sampler-screen.md` §6.2: unpaired, this geometry cannot resolve the effect the
project's own arithmetic predicts. What rescues it is common-random-number coupling — `_categorical`
consumes a fixed-shape stream whatever the variant, so a candidate whose trajectory has not yet
diverged draws identical tokens. That is a claim about a CUDA kernel, so it is verified rather than
assumed: `#(candidates bitwise identical to baseline)` must equal `#(candidates with zero trigger
events for this variant's rule)`. If they disagree the coupled paired test is not used at Stage 2 and
only non-inferiority is read.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import statistics
import sys
import time
from pathlib import Path
from typing import Any

_REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_REPO))

from scmd.common.paths import load_host_config          # noqa: E402


def _taxonomy() -> Any:
    """Import the Stage 0 classifier by path.

    `tools/` is not a package and must not become one for this. The classifier stays there rather
    than moving into `scmd/` because it is campaign analysis, and analysis that lives beside the
    production modules eventually gets imported by one.
    """
    here = Path(__file__).resolve().parent / "failure_taxonomy.py"
    spec = importlib.util.spec_from_file_location("_failure_taxonomy", here)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _ids_sha(ids: list[int]) -> str:
    return hashlib.sha256(",".join(map(str, ids)).encode()).hexdigest()[:16]


def _mean(xs: list[float]) -> float | None:
    return round(statistics.fmean(xs), 6) if xs else None


#: Multiplier for `--per-draw-seed`. Any odd constant much larger than the draw count works; it is
#: named so the seeding rule is quotable rather than a literal buried in a call.
PER_DRAW_SEED_STRIDE: int = 1_000_003


def screen_one(model: Any, src: Any, ds: Any, rows: list[int], *, variant: str, arm: str,
               steps: int, temperature: float, draws: int, chunk: int, seed: int, device: str,
               vocab_size: int, tokenizer: Any, universe: Any = None,
               per_draw_seed: bool = False, skip: frozenset[tuple[str, int]] = frozenset(),
               sink: Any = None, policy: Any = None,
               record_trajectories: bool = False) -> dict[str, Any]:
    """One variant, every target, `draws` trajectories each. Returns per-candidate rows.

    `per_draw_seed` RESEEDS THE GENERATOR AT EVERY DRAW instead of once per variant, and it is off by
    default so that every campaign already committed still reproduces bit for bit. Two things it buys
    when it is on. Draw *d* becomes a function of `(seed, d)` alone, so a run killed at draw 200 can
    be resumed at draw 200 rather than restarted — which is the whole reason it exists, on a host
    that took `Xid 79` through a 32.6-hour run. And the common-random-number coupling gets *stronger*:
    under one stream a variant and the baseline share draws only until their trajectories diverge,
    while under per-draw seeding they re-couple at every draw index.

    `record_trajectories` (X-055) adds the TRAJECTORY to each row — `corpus_row`, `ids`,
    `resolved_at`, `draw_seed`, `steps_taken`, `k` — so every frame the draw passed through is
    re-derivable (`frame(s)[i] = y[i] if 0 < resolved_at[i] <= s else <mask>`) and the row can be
    loaded into the denoising database. Off, the row is byte-identical to every committed dump.

    `skip` is the set of `(decl, draw)` pairs already on disk and `sink` is called with each new row
    as it is produced. Both are inert when omitted. Passing `skip` without `per_draw_seed` would be a
    silent lie — the resumed draws would come from a different point in one long stream — so `main`
    refuses that combination rather than this function trusting its caller.
    """
    import torch

    from scmd.eval.harness import TargetSpec, render_candidate
    from scmd.eval.smoke import structural_row
    from scmd.eval.variants import needs_batch_uncond, sampler_for
    from scmd.tok.render import PointerError

    tax = _taxonomy()
    if needs_batch_uncond(variant):
        raise SystemExit(
            f"{variant} needs a caller-built unconditional batch (`scmd.data.ablate` through "
            "`scmd.eval.ablations`), which this driver does not construct. Screening it needs that "
            "wiring first — refusing rather than silently running it unguided.")
    #: `AssembledExample.proof` is a plain list on this path and a tensor on others, so both are
    #: accepted rather than one being assumed — the assumption is what `.tolist()` failed on.
    def _as_ids(x: Any) -> list[int]:
        return [int(t) for t in (x.tolist() if hasattr(x, "tolist") else x)]

    sampler = sampler_for(variant, arm, steps=steps, temperature=temperature,
                          ly=len(_as_ids(ds[rows[0]].proof)), policy=policy)
    gen = torch.Generator(device=torch.device(device))
    gen.manual_seed(int(seed))

    out: list[dict[str, Any]] = []
    for draw in range(draws):
        if per_draw_seed:
            gen.manual_seed(int(seed) * PER_DRAW_SEED_STRIDE + draw)
        # A whole draw already on disk costs no forward pass. Partial draws cannot occur: the sink
        # flushes per draw, so a killed process loses at most the draw it was inside.
        if skip and all((ds[i].decl, draw) in skip for i in rows):
            continue
        for lo in range(0, len(rows), chunk):
            sub = rows[lo:lo + chunk]
            batch = src(sub)
            sampled = sampler.sample(model, batch, generator=gen)
            y = sampled.y
            res_at = getattr(sampled, "resolved_at", None)
            arg_pad = getattr(sampled, "argmax_was_pad", None)
            for j, i in enumerate(sub):
                row = ds[i]
                ids = [int(t) for t in y[j].tolist()]
                spec = TargetSpec(decl=row.decl, base_names=tuple(row.names))
                try:
                    source, render_error = render_candidate(
                        ids, spec, vocab_size, tokenizer=tokenizer), ""
                except PointerError as exc:
                    source, render_error = "", f"PointerError: {exc}"
                except Exception as exc:                        # noqa: BLE001
                    source, render_error = "", f"{type(exc).__name__}: {exc}"
                gold_ids = _as_ids(row.proof)
                try:
                    gold_src = render_candidate(gold_ids, spec, vocab_size, tokenizer=tokenizer)
                except Exception:                               # noqa: BLE001
                    gold_src = ""
                st = structural_row(
                    ids, vocab_size=vocab_size,
                    resolved_at=(res_at[j].tolist() if res_at is not None else None),
                    argmax_was_pad=(arg_pad[j].tolist() if arg_pad is not None else None))
                rec: dict[str, Any] = {
                    "variant": variant, "arm": arm, "decl": row.decl, "draw": draw,
                    "source": source, "gold_proof": gold_src, "render_error": render_error,
                    "ids_sha": _ids_sha(ids),
                    # WHAT THE POOLED VERIFIER NEEDS, so a dump is verifiable on any host later.
                    # `base_names` is the real Lean name per slot — the thing a pointer renders as
                    # and the thing `BASE` admissibility is checked against — and without it a
                    # candidate JSONL is a proof with no statement of what it was allowed to use.
                    # The target CONTEXT is deliberately not carried: it is large, and
                    # `contexts_for` rebuilds it from `records.jsonl` on the verifying host, which
                    # is also what makes the dump portable rather than node1-shaped.
                    "base_names": list(row.names),
                    # `classify` reads `errors`, which a Lean-free stage does not have. Passing an
                    # empty list is honest: P4 and P6 key on error strings and therefore cannot fire
                    # here, so a screen bucket is never a claim about what Lean would have said.
                    "errors": [],
                    **{k: v for k, v in st.items() if k != "resolved_at"},
                }
                rec["bucket"] = tax.classify(rec)
                if record_trajectories:
                    if res_at is None:
                        raise SystemExit(f"{variant}: this sampler returns no `resolved_at`, so "
                                         "its frames cannot be reconstructed")
                    # `corpus_row` is POSITIONAL — the name is not a key on a corpus with
                    # duplicated declarations — and `draw_seed` is only meaningful because
                    # `main` refuses this without --per-draw-seed.
                    rec.update({"corpus_row": int(i), "ids": ids,
                                "resolved_at": [int(t) for t in res_at[j].tolist()],
                                "draw_seed": int(seed) * PER_DRAW_SEED_STRIDE + draw,
                                "steps_taken": int(sampled.steps_taken),
                                "k": len(row.names)})
                out.append(rec)
                if sink is not None:
                    sink(rec)
        if sink is not None:
            sink(None)                          # end of draw: flush, so a kill costs one draw
    return {"rows": out,
            "sampler": {"variant": variant, "arm": arm, "steps": steps,
                        "temperature": temperature, "draws": draws, "seed": seed}}


def summarise(rows: list[dict[str, Any]], *, dead_buckets: set[str],
              baseline: dict[str, dict[str, Any]] | None) -> dict[str, Any]:
    """The pre-registered screen statistics, plus the coupling check when a baseline is supplied."""
    tax = _taxonomy()
    n = len(rows)
    by_target: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        by_target.setdefault(r["decl"], []).append(r)

    dead = sum(1 for r in rows if r["bucket"] in dead_buckets)
    splice = sum(1 for r in rows if r["live_after_first_pad"])
    distinct = _mean([len({x["source"] for x in v}) / len(v) for v in by_target.values()])
    lens = [len(r["source"]) for r in rows if r["source"]]
    gold_lens = [len(r["gold_proof"]) for r in rows if r["gold_proof"]]
    buckets = {b: sum(1 for r in rows if r["bucket"] == b) for b, _ in tax.BUCKETS}

    out: dict[str, Any] = {
        "n_candidates": n,
        "buckets": buckets,
        "splice_frac": round(splice / n, 6) if n else None,
        # P17 family G: present only when some candidate carries an `<eos>` (see structural_row).
        **({"eos_frac": round(sum(1 for r in rows if "first_eos" in r) / n, 6),
            "content_after_eos_frac": round(
                sum(1 for r in rows if r.get("content_after_eos", 0) > 0) / n, 6)}
           if n and any("first_eos" in r for r in rows) else {}),
        "dead_frac": round(dead / n, 6) if n else None,
        "dead_buckets": sorted(dead_buckets),
        "distinct_frac": distinct,
        "len_ratio": (round(statistics.median(lens) / statistics.median(gold_lens), 6)
                      if lens and gold_lens and statistics.median(gold_lens) else None),
        "median_len": statistics.median(lens) if lens else None,
        "median_gold_len": statistics.median(gold_lens) if gold_lens else None,
        "n_render_errors": sum(1 for r in rows if r["render_error"]),
        "pad_interior_against_argmax": sum(r.get("pad_interior_against_argmax", 0) for r in rows),
        "pad_interior_with_argmax": sum(r.get("pad_interior_with_argmax", 0) for r in rows),
        "n_pad_interior": sum(r.get("n_pad_interior", 0) for r in rows),
    }
    if baseline is not None:
        # THE TRIGGER COUNT IS THE BASELINE'S, NOT THIS VARIANT'S. A pad-draw repair drives its own
        # `n_pad_against_argmax` to zero by construction, so keying the check on the variant's
        # counter asks "did the fix work" and calls the answer a coupling result. The question is
        # whether the candidates the rule DID NOT fire on came back unchanged, and only the
        # baseline knows which those were. Keying it the wrong way predicted eight unchanged
        # candidates on the smoke run where four had moved.
        same = pred = agree = 0
        for r in rows:
            b = baseline.get(f"{r['decl']}#{r['draw']}")
            if b is None:
                continue
            identical = b["ids_sha"] == r["ids_sha"]
            untriggered = b.get("n_pad_against_argmax", 0) == 0
            same += identical
            pred += untriggered
            agree += identical == untriggered
        out["coupling_check"] = {
            "n_bitwise_identical": same,
            "n_baseline_zero_trigger": pred,
            "n_agree": agree,
            "n_compared": sum(1 for r in rows
                              if baseline.get(f"{r['decl']}#{r['draw']}") is not None),
            "agrees": agree == out["n_candidates"],
            "note": ("only meaningful for a variant whose rule fires on IDENTIFIABLE candidates — "
                     "families A and F. A truncation or schedule variant perturbs the draw stream "
                     "on every trajectory, so disagreement there is expected and says nothing "
                     "about the kernel."),
        }
    return out


def _promotion(summary: dict[str, Any]) -> None:
    """The two screen criteria, evaluated against the run's OWN baseline rather than a remembered one.

    THE THRESHOLDS ARE READ FROM THE PRE-REGISTRATION, NEVER TYPED HERE. `distinct_frac`'s floor was
    amended on 2026-08-09 (0.90 -> 0.70, post-hoc, `plan/P8-gate/sampler-screen.md` §4.1), and a copy
    of a threshold in the code is a copy that can disagree with the protocol without anything saying
    so — which is exactly the class `--taxonomy` already exists to prevent for `dead_buckets`.

    AND `shortlisted` IS NOT EMITTED AT A DRAW COUNT THE PROTOCOL DID NOT NAME. `distinct_frac` is
    distinct renders per target over `n`, so it declines mechanically as the render space saturates:
    the same variant reads 0.838x of baseline at n = 8 and 0.718x at n = 64. A ratio floor is
    therefore only meaningful at a stated draw count, and a summary emitted at 256 draws carrying a
    `shortlisted` key would read as a protocol verdict at a draw count the protocol never governed.
    The ratios are still reported — they are informative — but the verdict is withheld and the reason
    is written into the row rather than left to a reader.
    """
    base = summary["variants"].get("baseline")
    if not base or "dead_frac" not in base:
        return
    prereg = json.loads((_REPO / "tests" / "fixtures" / "sampler_screen_prereg.json")
                        .read_text(encoding="utf-8"))["stage1_promotion"]
    dead_max = float(prereg["dead_frac_max_ratio_to_baseline"])
    distinct_min = float(prereg["distinct_frac_min_ratio_to_baseline"])
    at_draws = int(prereg.get("distinct_frac_thresholds_apply_at_draws", 8))
    applies = int(summary.get("draws", 0)) == at_draws
    summary["promotion_thresholds"] = {
        "dead_frac_max_ratio_to_baseline": dead_max,
        "distinct_frac_min_ratio_to_baseline": distinct_min,
        "distinct_frac_min_ratio_original": prereg.get("distinct_frac_min_ratio_original"),
        "apply_at_draws": at_draws, "this_run_draws": summary.get("draws"),
        "verdict_emitted": applies,
    }
    for name, s in summary["variants"].items():
        if name == "baseline" or "dead_frac" not in s:
            continue
        s["promotion"] = {
            "dead_frac_ratio": (round(s["dead_frac"] / base["dead_frac"], 6)
                                if base["dead_frac"] else None),
            "distinct_frac_ratio": (round(s["distinct_frac"] / base["distinct_frac"], 6)
                                    if base["distinct_frac"] else None),
            "clears_dead": bool(base["dead_frac"]
                                and s["dead_frac"] <= dead_max * base["dead_frac"]),
            "clears_distinct": bool(base["distinct_frac"]
                                    and s["distinct_frac"] >= distinct_min * base["distinct_frac"]),
        }
        if applies:
            s["promotion"]["shortlisted"] = bool(
                s["promotion"]["clears_dead"] and s["promotion"]["clears_distinct"])
        else:
            s["promotion"]["shortlisted"] = None
            s["promotion"]["no_verdict_because"] = (
                f"the pre-registered thresholds apply at {at_draws} draws and this run used "
                f"{summary.get('draws')}; `distinct_frac` is not scale-invariant, so its ratio is "
                "not comparable across draw counts")


def _summarise_only(out_dir: Path, *, arm: str, dead_buckets: set[str], tax_fix: dict[str, Any],
                    host: str, measured_at: str = "") -> int:
    """Re-read `screen-<arm>-*.jsonl` and re-emit the summary. No model, no GPU, no draws."""
    files = sorted(out_dir.glob(f"screen-{arm}-*.jsonl"))
    if not files:
        raise SystemExit(f"no screen-{arm}-*.jsonl under {out_dir}")
    loaded = {p.stem.split(f"screen-{arm}-", 1)[1]:
              [json.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]
              for p in files}
    if "baseline" not in loaded:
        raise SystemExit("no baseline JSONL — the coupling check has nothing to couple against")
    base_sha = {f"{r['decl']}#{r['draw']}":
                {"ids_sha": r["ids_sha"],
                 "n_pad_against_argmax": r.get("n_pad_against_argmax", 0)}
                for r in loaded["baseline"]}
    summary: dict[str, Any] = {
        "_doc": "Stage 1 of the sampler-mitigation campaign. NOT A GATED MEASUREMENT.",
        "protocol": "plan/P8-gate/sampler-screen.md", "arm": arm, "host": host,
        "resummarised_from_jsonl": True,
        "measured_at": measured_at,
        "dead_buckets": sorted(dead_buckets),
        "taxonomy_fixture_measured_at": tax_fix.get("measured_at"),
        "variants": {},
    }
    for name in ["baseline"] + [k for k in sorted(loaded) if k != "baseline"]:
        s = summarise(loaded[name], dead_buckets=dead_buckets, baseline=base_sha)
        s["jsonl"] = f"screen-{arm}-{name}.jsonl"
        summary["variants"][name] = s
    _promotion(summary)
    for name, s in summary["variants"].items():
        p = s.get("promotion", {})
        print(f"  {name:24s} dead {s['dead_frac']:.4f} ({p.get('dead_frac_ratio', '-')}) "
              f"distinct {s['distinct_frac']:.4f} ({p.get('distinct_frac_ratio', '-')}) "
              f"-> {'SHORTLIST' if p.get('shortlisted') else 'no'}", file=sys.stderr)
    (out_dir / f"screen-{arm}-summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"-> {out_dir}/screen-{arm}-summary.json", file=sys.stderr)
    return 0


# ── X-055: what a trajectory dump must say about itself ──────────────────────────────────────────

PROVENANCE_SCHEMA = "screen-provenance-v1"
_REPO = Path(__file__).resolve().parents[2]


def _write_provenance(out_dir: Path, arm: str, prov: dict[str, Any]) -> Path:
    path = out_dir / f"screen-{arm}-provenance.json"
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(prov, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)
    return path


def variant_provenance(variant: str, arm: str, *, steps: int, temperature: float, ly: int,
                       policy: Any, jsonl: str, prior: dict[str, Any] | None) -> dict[str, Any]:
    """One variant's run identity. `run_uuid` is chosen HERE, by the producer, so a shipped dump
    names its run before any database has seen it — and a resumed variant keeps its uuid, because
    it is the same run continued, not a second one."""
    import dataclasses
    import uuid

    from scmd.eval.variants import sampler_for

    smp = sampler_for(variant, arm, steps=steps, temperature=temperature, ly=ly, policy=policy)
    cfg = getattr(smp, "cfg", None)
    sampler = (dataclasses.asdict(cfg) if dataclasses.is_dataclass(cfg) else
               {"class": type(smp).__name__, "temperature": getattr(smp, "temperature", None)})
    sampler["class"] = type(smp).__name__
    return {"run_uuid": (prior or {}).get("run_uuid") or str(uuid.uuid4()), "jsonl": jsonl,
            "sampler": sampler}


def trajectory_provenance(args: Any, *, cfg: Any, spec: Any, meta: Any, model: Any, src: Any,
                          seed: int, n_targets: int) -> dict[str, Any]:
    """Everything `tools/db/ingest_dump.py` needs to write `checkpoint` and `denoise_run`, and to
    re-derive BASE: the assembly is `ShardSource.from_host` -> `EpochSpec(spec.seed, 0, …)`
    (`scmd/train/run.py`), so `(spec.seed, epoch 0, corpus_row)` reconstructs every slot."""
    from scmd.common.ids import git_dirty, git_sha, sha256_file

    man = src.base.reader.manifest
    shard_dir = Path(src.base.reader.dir)
    names_sha = sha256_file(args.names_from) if args.names_from else None
    try:
        config_path = str(Path(args.config).resolve().relative_to(_REPO))
    except ValueError:
        config_path = str(args.config)
    return {
        "_doc": ("X-055 trajectory provenance for a sampler_screen dump. NOT A GATED MEASUREMENT. "
                 "Read by tools/db/ingest_dump.py; written before the first draw."),
        "schema": PROVENANCE_SCHEMA,
        "host": cfg.name, "git_head": git_sha(_REPO), "git_dirty": git_dirty(_REPO),
        "checkpoint": {"run": args.run, "step": int(meta.step), "config_path": config_path,
                       "arm": args.arm,
                       "objective": dict(meta.config_resolved.get("objective") or {}),
                       "vocab_size": int(model.cfg.vocab_size),
                       # The MODEL's tokenizer: its vocab_size is where pointer ids begin, and for
                       # s29 it is ms32k over an ms16k shard (GAP-RUNS-016). The ingest renders
                       # frames with it.
                       "tokenizer": str(spec.tokenizer),
                       "params": int(sum(p.numel() for p in model.parameters()))},
        "corpus": {"corpus_id": man.corpus_id, "shard": shard_dir.name,
                   "manifest_sha256": sha256_file(shard_dir / "manifest.json"),
                   "seed": int(man.seed)},
        # The population. No geometry SELECTION is applied by this driver yet — that seam is the
        # arch-family plan's `data.selection` — so the shard's own geometry is the population and
        # `selection` says so rather than being absent.
        "geometry": {"shard": man.geometry.as_dict(), "selection": None},
        "assembly": {"seed": int(spec.seed), "epoch": 0, "example_id": "corpus_row"},
        "sampling": {"seed": int(seed), "per_draw_seed": bool(args.per_draw_seed),
                     "per_draw_seed_stride": PER_DRAW_SEED_STRIDE, "steps": args.steps,
                     "temperature": args.temperature, "chunk": args.chunk, "draws": args.draws,
                     "policy": args.policy or None, "ablation": args.ablation,
                     "fixed_k": args.fixed_k, "decode_contract": args.decode_contract or None,
                     "split": args.split, "names_from": args.names_from or None,
                     "names_from_sha256": names_sha, "n_targets": n_targets},
        "variants": {},
    }


def main() -> int:
    import torch

    from scmd.data.splits import load_assignment
    from scmd.eval.smoke import load_eval_model, probe_targets
    from scmd.eval.variants import arm_variants
    from scmd.tok.hf import LeanTokenizer
    from scmd.train.run import RunSpec, ShardSource

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--arm", default="scmd", choices=("scmd", "ar"))
    ap.add_argument("--variants", default="all",
                    help="comma-separated keys of `scmd.eval.variants.VARIANTS`, or `all`")
    ap.add_argument("--names-from", default="", help="pin the targets to a committed artifact")
    ap.add_argument("--split", default="file")
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--draws", type=int, default=8)
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--steps", type=int, default=32)
    ap.add_argument("--chunk", type=int, default=16)
    ap.add_argument("--seed", type=int, default=-1, help="-1 = the run config's own seed")
    ap.add_argument("--at-step", type=int, default=0)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--force-local-gpu", action="store_true")
    ap.add_argument("--taxonomy", default="tests/fixtures/scmd_failure_taxonomy.json",
                    help="Stage 0's fixture. `dead_frac`'s bucket set is read from it rather than "
                         "typed here, so the two stages cannot disagree about what 'dead' means")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--measured-at", default="",
                    help="ISO-8601 UTC stamp for the emitted summary. Required for a fixture: "
                         "`test_sampler_screen_preregistration.py` proves the protocol precedes "
                         "every result it governs, and it can only do that against a dated one.")
    ap.add_argument("--per-draw-seed", action="store_true",
                    help="reseed the generator per draw (seed*1000003 + draw) instead of once per "
                         "variant. OFF BY DEFAULT so every committed campaign still reproduces "
                         "bitwise. Required by --resume, because only under it is draw d a function "
                         "of (seed, d) rather than of how far into one stream the run got.")
    ap.add_argument("--record-trajectories", action="store_true",
                    help="X-055: add `corpus_row`, `ids`, `resolved_at`, `draw_seed`, "
                         "`steps_taken` and `k` to every row, and write "
                         "`screen-<arm>-provenance.json` before the first draw, so the dump can be "
                         "loaded into the denoising database. Requires --per-draw-seed. Off by "
                         "default, so every committed dump stays byte-identical.")
    ap.add_argument("--resume", action="store_true",
                    help="skip (decl, draw) pairs already in the per-variant JSONL and APPEND. "
                         "Refused without --per-draw-seed.")
    ap.add_argument("--policy", default="",
                    help="a trained M9 denoising policy (`rl_finetune.py`'s policy-<trainer>-"
                         "last.pt). The sampler is the SAME object either way — the policy enters "
                         "through the seam at sample.py:582 and re-orders within the shipped "
                         "ranking's support — so a before/after pair differs in exactly one "
                         "declared way. Evaluation draws are GREEDY in the policy (no Gumbel "
                         "noise): the token draws stay stochastic at --temperature, which is where "
                         "pass@k's diversity comes from, while the ORDER is the policy's decision "
                         "rather than a sample of it")
    # ══ §9's ARMS, REACHABLE FROM A REAL CORPUS FOR THE FIRST TIME (2026-09-08) ═════════════════
    # `scmd.data.ablate` has had four wrappers and `scmd.eval.ablations` a five-arm runner since
    # S15, and no driver could give either one a real shard: `ShardSource.from_host` took no
    # `ablation`. The committed evidence says so — `eval.ablation_arms_complete = 5` in
    # `reports/S15-M7-eval.json` is sourced "at protocol 'probe' with n=4 … from a MINTED tiny
    # checkpoint". `headline` is the unablated arm and is the default.
    # THE FOURTH ARM IS `names_opaque` HERE AND `opaque_names` IN M2, AND THAT IS THE DOCUMENTED
    # JOIN, not a typo to tidy: `scmd.common.schemas.ABLATIONS` (which `metrics.EvalKey` validates
    # against) spells it `names_opaque`, `scmd.data.ablate` spells the wrapper `OpaqueNames`, and
    # `scmd.eval.ablations.WRAPPER_OF` is where the two meet. This flag takes the STORE's spelling,
    # because an arm name that cannot be written as a row is not an arm. The first draft of this
    # help string said `opaque_names` and would have sent a caller to an error.
    ap.add_argument("--ablation", default="headline",
                    help="§9 arm: headline | gold_only | deps_removed | base_shuffled | "
                         "names_opaque. `headline` is the corpus as shipped.")
    # NOT A CONVENIENCE FLAG. `DepsRemoved` empties BASE, and `gates.toml`'s S6 `do_not_proceed_if`
    # names "the deps-removed builder is reachable by default" as a stop condition. M2 refuses to
    # construct it without an acknowledgement and this driver refuses to ask for one on its own.
    # NOT A §9 ARM — a dose-response diagnostic. See `scmd.data.ablate.FixedK`.
    ap.add_argument("--fixed-k", type=int, default=0,
                    help="pin BASE to exactly this many slots (a FLOOR: a target with more gold "
                         "than k has k raised to the smallest K_CHOICES member that fits, because "
                         "sufficiency is never truncated). 0 = the config's own K draw.")
    ap.add_argument("--acknowledge-deps-removed", action="store_true",
                    help="required by --ablation deps_removed; it is R1's control, not a knob")
    ap.add_argument("--decode-contract", default="", choices=("", "shard-vocab", "run-config"),
                    help="GAP-RUNS-016: acknowledge a deliberate vocabulary mismatch between the "
                         "config's model tier and the shard ('shard-vocab': decode a mis-trained "
                         "checkpoint under the shard's own convention; 'run-config': reproduce the "
                         "run's own broken view). Without it, `ShardSource.check_contract` refuses "
                         "a mis-paired invocation — the s18 gold-control read 0.30 through exactly "
                         "this hole. The value lands in the invoking queue's argv, which is the "
                         "point: the acknowledgement is on the record, never a default.")
    ap.add_argument("--summarise-only", action="store_true",
                    help="re-read the per-variant JSONLs already in --out-dir and re-emit the "
                         "summary. No model, no GPU, no draws. Exists because a refusal on the last "
                         "variant once discarded a completed 45-minute run whose per-candidate rows "
                         "were already correct on disk, and because re-reading an analysis should "
                         "never cost a re-draw.")
    args = ap.parse_args()

    if args.resume and not args.per_draw_seed:
        # REFUSED RATHER THAN ALLOWED WITH A WARNING. Under one stream, draw d's tokens depend on
        # how many draws preceded it in THAT PROCESS, so resuming at draw 200 continues a stream that
        # never reached 200 — the rows would carry indices 200..255 and tokens from positions 0..55.
        # Nothing downstream could detect it: the file would be the right length with the right keys.
        # This is `heldout_loss.py`'s refusal to resume across a changed program, one tool along.
        raise SystemExit(
            "--resume requires --per-draw-seed. Without it the generator is seeded ONCE per variant, "
            "so draw d is a function of how far into one stream the process got, not of (seed, d) — "
            "and a resumed run would silently label early-stream draws with late indices.")

    if args.record_trajectories and not args.per_draw_seed:
        # A trajectory row carries ITS OWN seed (`denoise_traj.seed` is NOT NULL), and under one
        # stream per variant a draw has none — its tokens depend on every draw before it.
        raise SystemExit(
            "--record-trajectories requires --per-draw-seed: only under it is a draw a function of "
            "(seed, draw), which is the seed a trajectory row records.")

    cfg = load_host_config()
    # A dev host is refused, not a borrowed card (`HostConfig.is_gpu_host`). The summary records
    # the host: a (model, seed) draw set reproduces only on the card that drew it (GAP-M7-008).
    if args.device.startswith("cuda") and not cfg.is_gpu_host() and not args.force_local_gpu:
        raise SystemExit(
            f"refusing --device {args.device} on host {cfg.name!r}: role {cfg.role!r} is not a "
            f"GPU host.\n"
            f"  --device cpu       runs here, slower, and cannot cook the machine\n"
            f"  --force-local-gpu  if you mean it")

    # `dead_frac`'s bucket set is DERIVED from Stage 0's frozen evidence: P0, P1, P2 by definition,
    # plus any bucket that produced zero verified candidates on the committed dump. Reading it from
    # the fixture rather than hard-coding it is what stops the two stages from meaning different
    # things by the same word.
    tax_fix = json.loads(Path(args.taxonomy).read_text(encoding="utf-8"))
    verified = tax_fix["scmd"]["verified_by_bucket"]
    counts = tax_fix["scmd"]["buckets"]
    dead_buckets = {"P0", "P1", "P2"} | {
        b for b in counts if counts[b] > 0 and verified.get(b, 0) == 0}
    dead_buckets.discard("P8")          # the residual holds every success; it is never dead

    if args.summarise_only:
        return _summarise_only(Path(args.out_dir), arm=args.arm, dead_buckets=dead_buckets,
                               tax_fix=tax_fix, host=cfg.name, measured_at=args.measured_at)

    spec = RunSpec.load(Path(args.config))
    seed = spec.seed if args.seed < 0 else args.seed
    from scmd.eval.ablations import ARMS as _S9_ARMS, arm as _s9_arm

    if args.ablation not in _S9_ARMS:
        raise SystemExit(f"--ablation {args.ablation!r} is not a §9 arm; known: {list(_S9_ARMS)}. "
                         "An arm outside the five is a sixth scoreboard column.")
    wrapper = _s9_arm(args.ablation, seed=seed, acknowledged=args.acknowledge_deps_removed)
    if args.fixed_k:
        # REFUSED WITH A REAL ARM, because the two would confound. `gold_only` IS an arity
        # intervention (`k = |deps|`) and pinning k on top of it would silently override the arm;
        # `deps_removed` has no BASE to pin. The diagnostic composes with `headline` and nothing
        # else, which keeps "how many distractors" a single varying factor.
        if args.ablation != "headline":
            raise SystemExit(
                f"--fixed-k composes only with --ablation headline, not with {args.ablation!r}. "
                "Pinning the arity on top of an arm that already sets it would measure two changes "
                "at once and report them as one.")
        from scmd.data.ablate import FixedK
        wrapper = FixedK(k=args.fixed_k)
    src = ShardSource.from_host(cfg, spec, device=args.device,
                                decode_contract=args.decode_contract, ablation=wrapper)
    ds, reader = src.base.epoch(0), src.base.reader
    assignment = load_assignment(cfg.shard_root / spec.shard)
    tok = LeanTokenizer.from_artifact(spec.tokenizer)

    names = None
    if args.names_from:
        raw = Path(args.names_from).read_text(encoding="utf-8")
        names = ([json.loads(ln)["decl"] for ln in raw.splitlines() if ln.strip()]
                 if args.names_from.endswith(".jsonl") else
                 (lambda p: list(p["targets"]) if isinstance(p, dict) else list(p))(json.loads(raw)))
    # ══ THE WIRING ATTESTATION — A REFUSAL, BECAUSE THE FAILURE IS SILENCE ══════════════════════
    # An ablation that does nothing produces a full campaign, a clean table and its control's
    # numbers under another arm's name. That is not hypothetical: it is what `gold_only` did for the
    # life of this project, and neither the two tests asserting its identity at the `apply` layer
    # nor the committed prose in `scmd/eval/gate.py` was wrong about anything.
    #
    # SO THE CHECK IS "DOES THE ASSEMBLED EXAMPLE DIFFER", NOT "DOES K DIFFER", and the first
    # version of this guard got that wrong in a way its own preflight caught. Comparing realised `K`
    # against the unablated draw works for `gold_only`, whose whole effect IS the arity — measured
    # 57.00% of 400 rows, mean K 28.74 -> 13.22. It reads 0.00% for `deps_removed`, which is
    # CORRECTLY WIRED: emptying BASE leaves `K - 0 = K` slots, so every slot becomes a distractor,
    # the arity is untouched and the arm is invisible to an arity check. A guard that refused R1 for
    # being R1 would have blocked the arm this campaign exists to run.
    #
    # Comparing the assembled example against its headline twin covers all four arms by
    # construction, including two that change no count at all: `base_shuffled` reorders slots and
    # `opaque_names` rewrites premise text. The twin is built from the SAME pools, slot tokens, name
    # pool and epoch spec — only `ablation` differs — so it costs no second walk of `records.jsonl`.
    if args.ablation != "headline" or args.fixed_k:
        from scmd.data.dataset import ScmdDataset

        base = src.base
        twin = ScmdDataset(base.reader, pools=base.pools, slot_tokens=base.slot_tokens,
                           deps_by_decl=base.deps_by_decl, names=base.names,
                           hard_by_decl=base.hard_by_decl, spec=base.spec, ablation=None,
                           lp=base.lp, vocab_size=base.vocab_size, tokenizer=base.tokenizer)
        ds0, ds1 = src.base.epoch(0), twin.epoch(0)
        probe_n = min(400, len(base.reader))

        def _sig(a):
            # Everything the model reads: which premises, in which order, rendered how, and the
            # proof's own tokens — `deps_removed` changes only the last two.
            return (tuple(a.names), tuple(tuple(t) for t in a.premises), tuple(a.proof))

        differ = sum(1 for i in range(probe_n) if _sig(ds1[i]) != _sig(ds0[i]))
        frac = differ / probe_n
        _what = f"--fixed-k {args.fixed_k}" if args.fixed_k else f"--ablation {args.ablation}"
        print(f"wiring: {_what} changes the assembled example on "
              f"{differ}/{probe_n} = {frac:.4%} of sampled rows", file=sys.stderr, flush=True)
        if frac < 0.01:
            raise SystemExit(
                f"REFUSED: {_what} left the assembled example IDENTICAL to the "
                f"headline arm on {1 - frac:.2%} of {probe_n} sampled rows, so this campaign would "
                "draw the unablated arm and report it under another name. That is the defect "
                "`gold_only` shipped with for the life of the project — see `k_override` in "
                "`scmd/data/ablate.py`. Fix the wiring; do not lower this bound.")
    rows = probe_targets(reader.decls, assignment, split=args.split, n=args.n, seed=spec.seed,
                         side="test", names_from=names)
    # `--names-from` pins the whole committed set, so `--n` cannot shrink it there. Truncating is
    # legitimate for a SMOKE run and illegitimate for a screen, and only a stamp separates them —
    # the same fence `s16-pass1` puts around `--plumbing`.
    subset = bool(names and 0 < args.n < len(rows))
    if subset:
        rows = rows[:args.n]
        print(f"SUBSET RUN: {len(rows)} of the pinned targets. The summary is stamped and cannot "
              "be read as a screen.", file=sys.stderr)
    print(f"{len(rows)} targets · arm {args.arm} · dead buckets {sorted(dead_buckets)}",
          file=sys.stderr)

    wanted = (list(arm_variants(args.arm)) if args.variants == "all"
              else [v.strip() for v in args.variants.split(",") if v.strip()])
    if "baseline" in wanted:                    # always first: everything else is coupled to it
        wanted = ["baseline"] + [v for v in wanted if v != "baseline"]

    model, ema, meta = load_eval_model(cfg, args.run, model_tier=spec.model_tier,
                                       step=(int(args.at_step) or None), device=args.device)
    # P17 family G needs a checkpoint trained with an `<eos>` terminator (TrainConfig records it
    # under `objective`). Named explicitly on any other checkpoint: refused. Reached through `all`:
    # dropped, and said so.
    from scmd.eval.variants import requires_eos_checkpoint

    trained_eos = bool((meta.config_resolved.get("objective") or {}).get("eos_terminator", False))
    eos_only = [v for v in wanted if requires_eos_checkpoint(v)]
    if eos_only and not trained_eos:
        if args.variants != "all":
            raise SystemExit(f"variants {eos_only} need a checkpoint trained with "
                             f"objective.eos_terminator; {args.run} @ {meta.step} was not")
        wanted = [v for v in wanted if v not in eos_only]
        print(f"dropping {eos_only}: {args.run} was not trained with an <eos> terminator",
              file=sys.stderr)

    policy = None
    if args.policy:
        import torch

        from scmd.rl.policy import CnnPolicy

        sd = torch.load(args.policy, map_location=args.device, weights_only=False)
        policy = CnnPolicy().to(args.device)
        # The trainer's state dict nests the policy under "policy"; a bare policy state dict is
        # also accepted, because `--policy` should take whatever a run wrote without the caller
        # having to know which of the two it is.
        policy.load_state_dict(sd["policy"] if "policy" in sd else sd)
        policy.eval()
        print(f"policy: {args.policy} ({policy.param_count} parameters, greedy at evaluation)",
              file=sys.stderr)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    prov: dict[str, Any] | None = None
    if args.record_trajectories:
        prov = trajectory_provenance(args, cfg=cfg, spec=spec, meta=meta, model=model, src=src,
                                     seed=seed, n_targets=len(rows))
        _write_provenance(out_dir, args.arm, prov)

    base_sha: dict[str, dict[str, Any]] | None = None
    summary: dict[str, Any] = {
        "_doc": "Stage 1 of the sampler-mitigation campaign. NOT A GATED MEASUREMENT.",
        "protocol": "plan/P8-gate/sampler-screen.md",
        "run": args.run, "arm": args.arm, "host": cfg.name, "n_targets": len(rows),
        "draws": args.draws, "temperature": args.temperature, "steps": args.steps,
        "seed": seed, "at_step": args.at_step or None,
        "dead_buckets": sorted(dead_buckets),
        "taxonomy_fixture_measured_at": tax_fix.get("measured_at"),
        "subset_run": subset,
        # NAMED ON THE ARTIFACT, always — a figure whose sampler differs from the anchor names the
        # difference (`plan/P12-rl/caveats.md` §6). `null` is the shipped fixed planner.
        "policy": args.policy or None,
        "variants": {},
    }
    with ema.average_parameters(model):
        for variant in wanted:
            t0 = time.time()
            jl = out_dir / f"screen-{args.arm}-{variant}.jsonl"
            if prov is not None:
                # Written BEFORE the variant draws: a killed run still names every variant it began.
                prov["variants"][variant] = variant_provenance(
                    variant, args.arm, steps=args.steps, temperature=args.temperature,
                    ly=len(ds[rows[0]].proof), policy=policy, jsonl=jl.name,
                    prior=prov["variants"].get(variant))
                _write_provenance(out_dir, args.arm, prov)
            # RESUME READS WHAT IS ALREADY THERE AND APPENDS; a fresh run truncates. The two must not
            # be the same code path, or a re-run at a different --draws silently concatenates two
            # campaigns into one file and `score_passk` reports the union as though it were one n.
            prior: list[dict[str, Any]] = []
            if args.resume and jl.exists():
                found = [json.loads(ln) for ln in jl.read_text(encoding="utf-8").splitlines()
                         if ln.strip()]
                # AN INCOMPLETE DRAW IS DISCARDED, NOT RESUMED INSIDE. The supervisor kills a job on
                # its timeout, and the sink flushes per draw, so the last draw on disk is routinely
                # partial. Keeping it would make `screen_one` redraw that index in full and append a
                # second copy of the targets already written: duplicates that `score_passk`
                # deduplicates silently (they are identical under per-draw seeding) but that
                # `summarise` would count twice, quietly inflating every denominator.
                by_draw: dict[int, list[dict[str, Any]]] = {}
                for r in found:
                    by_draw.setdefault(int(r["draw"]), []).append(r)
                complete = {d for d, rs in by_draw.items() if len(rs) == len(rows)}
                prior = [r for r in found if int(r["draw"]) in complete]
                if len(prior) != len(found):
                    print(f"  {variant:24s} discarding {len(found) - len(prior)} row(s) from "
                          f"{len(by_draw) - len(complete)} incomplete draw(s)", file=sys.stderr)
                    # rewrite, so the file on disk always contains whole draws only
                    jl.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in prior),
                                  encoding="utf-8")
            skip = frozenset((r["decl"], int(r["draw"])) for r in prior)
            if prior:
                print(f"  {variant:24s} resuming: {len(prior)} candidate(s) already on disk",
                      file=sys.stderr)
            fh = jl.open("a" if args.resume else "w", encoding="utf-8")

            def _sink(rec: dict[str, Any] | None, _fh: Any = fh) -> None:
                if rec is None:
                    _fh.flush()
                    return
                _fh.write(json.dumps(rec, sort_keys=True) + "\n")

            try:
                got = screen_one(model, src, ds, rows, variant=variant, arm=args.arm,
                                 steps=args.steps, temperature=args.temperature, draws=args.draws,
                                 chunk=args.chunk, seed=seed, device=args.device,
                                 vocab_size=tok.vocab_size, tokenizer=tok,
                                 per_draw_seed=args.per_draw_seed, skip=skip, sink=_sink,
                                 policy=policy, record_trajectories=args.record_trajectories)
                got["rows"] = prior + got["rows"]
            except SystemExit as exc:
                # A VARIANT THAT REFUSES MUST NOT COST THE OTHER TWELVE THEIR SUMMARY. `D2` refuses
                # for a good reason — it needs a caller-built unconditional batch — and on the first
                # full run that refusal fired after the last variant and before the write, throwing
                # away 45 minutes of GPU output that was already correct on disk as JSONL.
                summary["variants"][variant] = {"refused": str(exc),
                                                "wall_s": round(time.time() - t0, 1)}
                print(f"  {variant:24s} REFUSED: {exc}", file=sys.stderr)
                continue
            finally:
                fh.close()
            if variant == "baseline":
                base_sha = {f"{r['decl']}#{r['draw']}":
                            {"ids_sha": r["ids_sha"],
                             "n_pad_against_argmax": r.get("n_pad_against_argmax", 0)}
                            for r in got["rows"]}
            s = summarise(got["rows"], dead_buckets=dead_buckets, baseline=base_sha)
            s["wall_s"] = round(time.time() - t0, 1)
            s["jsonl"] = jl.name
            summary["variants"][variant] = s
            cc = s.get("coupling_check", {})
            print(f"  {variant:24s} dead {s['dead_frac']:.4f} splice {s['splice_frac']:.4f} "
                  f"distinct {s['distinct_frac']:.4f} len_ratio {s['len_ratio']} "
                  f"couple {cc.get('n_agree', '-')}/{cc.get('n_compared', '-')} "
                  f"({s['wall_s']:.0f}s)", file=sys.stderr)

    _promotion(summary)
    (out_dir / f"screen-{args.arm}-summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"-> {out_dir}/screen-{args.arm}-summary.json", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
