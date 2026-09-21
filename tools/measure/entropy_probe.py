"""PER-STEP ENTROPY TELEMETRY on a real checkpoint, through an INERT `DenoisePolicy`.

    python tools/measure/entropy_probe.py --run s29-main150m --config configs/main150m.toml \
        --variants baseline,C1_quota_over_eligible,E2_seq_prefix_20 --draws 8 --steps 32 \
        --out /data/scmd/data/ceiling_v1/entropy-s29.jsonl

NOT A GATED MEASUREMENT. The trajectory-entropy instrument for the superposition-theory
estimators (`doc/theory-superposition-demasking.md` §4–§5; the ceiling review §1.6): the theory's
`m^(1−k)` reads `k` off the GLOB SIZE — how many tokens one step commits together — and predicts
the marginal at a mode-mixture position is FLAT, i.e. high-entropy, exactly where the mode is
decided. Neither quantity has ever been persisted: `Sampled.resolved_at` gives the globs after the
fact (`scmd.eval.diagnostics.glob_sizes`, added with this tool), but the per-position PREDICTIVE
entropy at the moment of each commit exists only inside the sampler loop. This driver reads it
there through the one seam that costs zero sampler changes: `DenoisePolicy` (sample.py:130). The
contract at sample.py:134-136 is that a policy returning `obs.rank` unchanged IS the shipped
sampler — the loop applies `torch.where(isfinite(rank), scores, rank)`, so an identity policy is
exactly inert — and `TraceEntropyPolicy` returns `obs.rank` untouched after recording four
summaries per (example, step):

  * `mean_ent_eligible` / `max_ent_eligible` — over the ELIGIBLE set (`masked & isfinite(rank)`,
    R10 applied), the positions the ordering may commit this step.
  * `topq_ent_sum` — sum of the `quota` largest entropies over the eligible set: an UPPER proxy
    for the committed set's entropy budget (EB-sampler's quantity). The exact committed-set
    entropy cannot be known inside `rank()` — the take is decided after the policy returns — and
    storing the full `Ly`-vector per step would be 384 floats × steps × draws. The proxy is exact
    whenever the policy-free ranking takes its quota from the top (the confidence key does not
    rank BY entropy, so it is a bound, not the value — read it as one).
  * `mean_ent_masked` — over ALL masked positions, pad-blocked included, so the eligible mean can
    be read against the tail it excludes.

Entropies are computed in float32 from `obs.logits` — the carry-over-constrained, post-
`pad_logit_bias` logits, the distribution the draw actually samples. A resolved position's row is
a delta under `carry_over_unmask` (entropy 0), and only masked positions are read anyway;
`torch.special.entr` maps p = 0 to 0, so the `-inf` logits contribute nothing rather than NaN.

INERTNESS IS MEASURED, NOT ASSUMED (`--control`, default on): the first chunk is drawn twice from
the same `manual_seed`, once with the policy and once with `policy=None`, and `y` and
`resolved_at` must be `torch.equal` or the run exits nonzero. The result is written into the
output header line — a telemetry file whose own header does not attest inertness is a file a
later reader must re-prove. GAP-RUNS-016's lesson applies: a channel nobody gold-controls from
step 1 is a channel that can lie for 263,800 steps.

Draws are per-draw seeded (`sampler_screen.py`'s `PER_DRAW_SEED_STRIDE` pattern) so a partial file
is resumable by re-running: draw d of this config is always generator state `seed*STRIDE + d`.

`--n` truncates the PINNED names list to its first n entries (deterministic — the list is a
committed fixture, so "first 40" names the same targets forever). `probe_targets` itself ignores
`n` under `names_from`; the truncation is this driver's, documented here because `afp_probe`
does not do it.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

_REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_REPO))

from scmd.common.paths import load_host_config          # noqa: E402

#: `sampler_screen.py`'s stride, restated: draw d draws from `seed*STRIDE + d`, so two campaigns
#: with the same seed produce the same trajectories draw-for-draw and a resume is a re-run.
PER_DRAW_SEED_STRIDE: int = 1_000_003


class TraceEntropyPolicy:
    """The identity policy with a notebook. `rank(obs)` returns `obs.rank` UNCHANGED — the inert
    point of the `DenoisePolicy` seam — after appending one summary row per live example.

    Rows accumulate keyed by (chunk-local example index, step); the driver drains them per
    `sample()` call. An example whose block is fully resolved contributes no row at that step,
    so an example's row count is the number of steps it was still live.
    """

    def __init__(self) -> None:
        self.rows: list[tuple[int, int, dict[str, Any]]] = []

    def drain(self) -> list[tuple[int, int, dict[str, Any]]]:
        out, self.rows = self.rows, []
        return out

    def rank(self, obs: Any) -> Any:
        import torch

        with torch.no_grad():
            p = torch.softmax(obs.logits.float(), dim=-1)
            ent = torch.special.entr(p).sum(dim=-1)          # (B, Ly), >= 0; entr(0) = 0
            for b in range(ent.shape[0]):
                m = obs.masked[b]
                if not bool(m.any()):
                    continue
                e = obs.eligible[b]
                n_elig = int(e.sum())
                row: dict[str, Any] = {"step": int(obs.step)}
                if n_elig:
                    elig_ent = ent[b][e]
                    q = max(0, min(int(obs.quota[b]), n_elig))
                    row["mean_ent_eligible"] = round(float(elig_ent.mean()), 6)
                    row["max_ent_eligible"] = round(float(elig_ent.max()), 6)
                    row["topq_ent_sum"] = round(
                        float(elig_ent.topk(q).values.sum()) if q else 0.0, 6)
                else:                                        # unreachable today (the fallback
                    row["mean_ent_eligible"] = None          # makes every masked row rankable),
                    row["max_ent_eligible"] = None           # recorded rather than crashed on
                    row["topq_ent_sum"] = None
                row["mean_ent_masked"] = round(float(ent[b][m].mean()), 6)
                self.rows.append((b, int(obs.step), row))
        return obs.rank


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--variants", default="baseline,C1_quota_over_eligible")
    # HOST-DERIVED, NOT HARDCODED. This default read "/data/scmd/data/s17_v1/stageA-names.jsonl"
    # until 2026-08-25, which is node1's `data_root` written into an argparse default — the exact
    # thing `scmd/common/paths.py` exists to prevent ("Nothing is hardcoded and nothing
    # environmental comes from `__file__`"). It went unnoticed because every caller so far WAS
    # node1. It surfaced when node1's card went out for repair and the eight `logit_error` arms
    # moved to a borrowed box, where all eight resolve to a path that does not exist. Empty means
    # "the host's own copy"; an explicit path still wins.
    ap.add_argument("--names-from", default="",
                    help="default: <data_root>/data/s17_v1/stageA-names.jsonl on this host")
    ap.add_argument("--split", default="file")
    ap.add_argument("--n", type=int, default=200,
                    help="truncates the pinned names list to its FIRST n entries (see docstring)")
    ap.add_argument("--draws", type=int, default=8)
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--steps", type=int, default=32)
    ap.add_argument("--chunk", type=int, default=16)
    ap.add_argument("--at-step", type=int, default=0)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--out", required=True, help="JSONL: header line, then one line per "
                                                 "(variant, decl, draw)")
    ap.add_argument("--control", action=argparse.BooleanOptionalAction, default=True,
                    help="draw the first chunk twice (policy vs policy=None) from the same seed "
                         "and refuse to proceed unless y and resolved_at are identical")
    args = ap.parse_args()

    import torch                                        # noqa: E402

    from scmd.common.schemas import PAD_ID              # noqa: E402
    from scmd.data.splits import load_assignment        # noqa: E402
    from scmd.eval.diagnostics import glob_sizes, max_glob                # noqa: E402
    from scmd.eval.smoke import load_eval_model, probe_targets            # noqa: E402
    from scmd.eval.variants import sampler_for          # noqa: E402
    from scmd.train.run import RunSpec, ShardSource     # noqa: E402

    cfg = load_host_config()
    spec = RunSpec.load(Path(args.config))
    src = ShardSource.from_host(cfg, spec, device=args.device)
    reader = src.base.reader
    assignment = load_assignment(cfg.shard_root / spec.shard)
    names_from = Path(args.names_from) if args.names_from else (
        Path(cfg.data_root) / "data" / "s17_v1" / "stageA-names.jsonl")
    names = [json.loads(ln)["decl"]
             for ln in names_from.read_text(encoding="utf-8").splitlines() if ln.strip()]
    rows = probe_targets(reader.decls, assignment, split=args.split, n=args.n, seed=spec.seed,
                         side="test", names_from=names)
    if args.n and args.n < len(rows):
        rows = rows[:args.n]
    model, ema, meta = load_eval_model(cfg, args.run, model_tier=spec.model_tier,
                                       step=(int(args.at_step) or None), device=args.device)
    model.eval()

    variants = [v.strip() for v in args.variants.split(",") if v.strip()]
    ly = len(src.ds[rows[0]].proof)
    seed = int(spec.seed)
    policy = TraceEntropyPolicy()

    header: dict[str, Any] = {
        "_doc": "Per-step entropy telemetry via an inert DenoisePolicy, per (variant, decl, "
                "draw). NOT A GATED MEASUREMENT. See tools/measure/entropy_probe.py.",
        "header": True, "run": args.run, "config": args.config,
        "checkpoint_step": int(getattr(meta, "step", 0) or 0),
        "n_targets": len(rows), "draws": args.draws, "temperature": args.temperature,
        "steps": args.steps, "chunk": args.chunk, "device": args.device, "host": cfg.name,
        "variants": variants, "seed": seed, "per_draw_seed_stride": PER_DRAW_SEED_STRIDE,
        "control": {"ran": False},
    }

    with ema.average_parameters(model):
        if args.control:
            sub = rows[:args.chunk]
            batch = src(sub)
            gen = torch.Generator(device=args.device)
            s_pol = sampler_for(variants[0], "scmd", steps=args.steps,
                                temperature=args.temperature, ly=ly, policy=policy)
            s_plain = sampler_for(variants[0], "scmd", steps=args.steps,
                                  temperature=args.temperature, ly=ly)
            gen.manual_seed(seed * PER_DRAW_SEED_STRIDE + 0)
            a = s_pol.sample(model, batch, generator=gen)
            policy.drain()                               # the control's telemetry is not data
            gen.manual_seed(seed * PER_DRAW_SEED_STRIDE + 0)
            b = s_plain.sample(model, batch, generator=gen)
            y_eq = bool(torch.equal(a.y, b.y))
            r_eq = bool(torch.equal(a.resolved_at, b.resolved_at))
            header["control"] = {"ran": True, "variant": variants[0], "chunk": len(sub),
                                 "y_equal": y_eq, "resolved_at_equal": r_eq,
                                 "passed": y_eq and r_eq}
            if not (y_eq and r_eq):
                print(f"INERTNESS CONTROL FAILED: policy vs policy=None from the same seed "
                      f"disagree (y_equal={y_eq}, resolved_at_equal={r_eq}). The policy is NOT "
                      f"inert and every number this tool would write is a number about a "
                      f"different sampler. Refusing to write telemetry.", file=sys.stderr)
                return 2
            print(f"inertness control passed on {len(sub)} examples "
                  f"({variants[0]}, seed {seed * PER_DRAW_SEED_STRIDE})")

        dest = Path(args.out)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("w", encoding="utf-8") as fh:
            fh.write(json.dumps(header, sort_keys=True) + "\n")
            gen = torch.Generator(device=args.device)
            for variant in variants:
                sampler = sampler_for(variant, "scmd", steps=args.steps,
                                      temperature=args.temperature, ly=ly, policy=policy)
                for draw in range(args.draws):
                    gen.manual_seed(seed * PER_DRAW_SEED_STRIDE + draw)
                    for lo in range(0, len(rows), args.chunk):
                        sub = rows[lo:lo + args.chunk]
                        # `ShardSource.__call__`'s keep-filter drops collate's `decls` key
                        # (run.py:788); per-epoch assembly is deterministic per (epoch, row), so a
                        # second `ds[i]` is the same example — pointer_mrr.py's 2026-08-22 fix.
                        decl_list = [getattr(src.ds[int(i)], "decl", None) for i in sub]
                        batch = src(sub)
                        sampled = sampler.sample(model, batch, generator=gen)
                        traced = policy.drain()
                        per_ex: dict[int, list[dict[str, Any]]] = {}
                        for bidx, _step, row in traced:
                            per_ex.setdefault(bidx, []).append(row)
                        y, res = sampled.y, sampled.resolved_at
                        for j in range(y.shape[0]):
                            ids = [int(t) for t in y[j].tolist()]
                            steps_all = [int(s) for s in res[j].tolist()]
                            pads = [i for i, x in enumerate(ids) if x == PAD_ID]
                            first_pad = pads[0] if pads else len(ids)
                            sizes = glob_sizes(steps_all)
                            fh.write(json.dumps({
                                "variant": variant, "decl": decl_list[j], "draw": draw,
                                "ids": ids, "resolved_at": steps_all,
                                "per_step": sorted(per_ex.get(j, []), key=lambda r: r["step"]),
                                "n_live": first_pad, "first_pad": first_pad,
                                "glob_sizes": sizes, "max_glob": max_glob(steps_all),
                                "verified": None}) + "\n")
                        fh.flush()
                    print(f"{variant} draw {draw + 1}/{args.draws} done", file=sys.stderr)
        print(f"-> {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
