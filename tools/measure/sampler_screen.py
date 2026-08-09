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

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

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


def screen_one(model: Any, src: Any, ds: Any, rows: list[int], *, variant: str, arm: str,
               steps: int, temperature: float, draws: int, chunk: int, seed: int, device: str,
               vocab_size: int, tokenizer: Any, universe: Any = None) -> dict[str, Any]:
    """One variant, every target, `draws` trajectories each. Returns per-candidate rows."""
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
                          ly=len(_as_ids(ds[rows[0]].proof)))
    gen = torch.Generator(device=torch.device(device))
    gen.manual_seed(int(seed))

    out: list[dict[str, Any]] = []
    for draw in range(draws):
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
                out.append(rec)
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
    """The two screen criteria, evaluated against the run's OWN baseline rather than a remembered one."""
    base = summary["variants"].get("baseline")
    if not base or "dead_frac" not in base:
        return
    for name, s in summary["variants"].items():
        if name == "baseline" or "dead_frac" not in s:
            continue
        s["promotion"] = {
            "dead_frac_ratio": (round(s["dead_frac"] / base["dead_frac"], 6)
                                if base["dead_frac"] else None),
            "distinct_frac_ratio": (round(s["distinct_frac"] / base["distinct_frac"], 6)
                                    if base["distinct_frac"] else None),
            "clears_dead": bool(base["dead_frac"] and s["dead_frac"] <= 0.5 * base["dead_frac"]),
            "clears_distinct": bool(base["distinct_frac"]
                                    and s["distinct_frac"] >= 0.9 * base["distinct_frac"]),
        }
        s["promotion"]["shortlisted"] = bool(
            s["promotion"]["clears_dead"] and s["promotion"]["clears_distinct"])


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
    ap.add_argument("--summarise-only", action="store_true",
                    help="re-read the per-variant JSONLs already in --out-dir and re-emit the "
                         "summary. No model, no GPU, no draws. Exists because a refusal on the last "
                         "variant once discarded a completed 45-minute run whose per-candidate rows "
                         "were already correct on disk, and because re-reading an analysis should "
                         "never cost a re-draw.")
    args = ap.parse_args()

    cfg = load_host_config()
    if args.device.startswith("cuda") and cfg.name != "node1" and not args.force_local_gpu:
        raise SystemExit(
            f"refusing --device {args.device} on host {cfg.name!r}: GPU work belongs on node1.\n"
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
    src = ShardSource.from_host(cfg, spec, device=args.device)
    ds, reader = src.base.epoch(0), src.base.reader
    assignment = load_assignment(cfg.shard_root / spec.shard)
    tok = LeanTokenizer.from_artifact(spec.tokenizer)

    names = None
    if args.names_from:
        raw = Path(args.names_from).read_text(encoding="utf-8")
        names = ([json.loads(ln)["decl"] for ln in raw.splitlines() if ln.strip()]
                 if args.names_from.endswith(".jsonl") else
                 (lambda p: list(p["targets"]) if isinstance(p, dict) else list(p))(json.loads(raw)))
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
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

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
        "variants": {},
    }
    with ema.average_parameters(model):
        for variant in wanted:
            t0 = time.time()
            try:
                got = screen_one(model, src, ds, rows, variant=variant, arm=args.arm,
                                 steps=args.steps, temperature=args.temperature, draws=args.draws,
                                 chunk=args.chunk, seed=seed, device=args.device,
                                 vocab_size=tok.vocab_size, tokenizer=tok)
            except SystemExit as exc:
                # A VARIANT THAT REFUSES MUST NOT COST THE OTHER TWELVE THEIR SUMMARY. `D2` refuses
                # for a good reason — it needs a caller-built unconditional batch — and on the first
                # full run that refusal fired after the last variant and before the write, throwing
                # away 45 minutes of GPU output that was already correct on disk as JSONL.
                summary["variants"][variant] = {"refused": str(exc),
                                                "wall_s": round(time.time() - t0, 1)}
                print(f"  {variant:24s} REFUSED: {exc}", file=sys.stderr)
                continue
            jl = out_dir / f"screen-{args.arm}-{variant}.jsonl"
            with jl.open("w", encoding="utf-8") as fh:
                for r in got["rows"]:
                    fh.write(json.dumps(r, sort_keys=True) + "\n")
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
