"""M7's measurement passes.

    python -m scmd.eval.cli s14-gate            # passk.bruteforce_agree, afp/tau.fixture_exact
    python -m scmd.eval.cli s15-gate            # [S15]'s CPU rows; --with-lean adds the oracle
    python -m scmd.eval.cli oracle --n 200      # the gold-proof oracle. MUST be 1.000

WHY A STAGE HAS A PASS AT ALL, WHEN ITS TESTS ALREADY ASSERT THE SAME THINGS
───────────────────────────────────────────────────────────────────────────
`gates.toml` declares `required_measurements` per stage and `tools/scoreboard.py` refuses `green`
without them, so a stage's headline figures have to arrive as measurement ROWS and not only as
green tests. The two are not redundant: a test says a property held, a row says what the number
WAS, and the report is what a later reader audits. `bruteforce_agree = 1.0` is worth nothing as a
sentence and everything as a row that names 638 triples.

S14 IS HOST-INDEPENDENT AND S15 IS NOT, AND THE DIFFERENCE IS THE POINT
──────────────────────────────────────────────────────────────────────
S14 reads no `$data_root` artifact and spawns no Lean — exhaustive enumeration up to `n = 12` and
six hand-derived decoding orders — which is why `[S14]` requires only `unit, cpu`.

`[S15]` requires `unit, cpu, lean, gpu`, and its two REQUIRED rows both need a live REPL. So
`s15-gate` splits: the CPU rows are always taken, and `--with-lean` adds `eval.gold_oracle_pass1`
and `eval.corrupted_gold_pass1`. Without it the pass writes the rows it took and OMITS the two it
did not, and `scoreboard.py` renders the stage INCOMPLETE. That is the honest state. Emitting a
placeholder — or the key with a `not-measured` verdict, which would satisfy the
required-measurement check — would turn `[S15]`'s `do_not_proceed_if` into a decoration, and that
clause is the one that says whether every pass@k number afterwards measures the model or the
harness.

`eval.verify_per_s` rides the same flag: `--with-lean` also runs
`scmd.eval.gate.verify_throughput`, which measures against `scmd.lean.pool.ReplPool` at
`--workers` sessions (16 is node1's figure, not a constant — the pool caps on RAM, not cores) and
is never approximated from one session. `--candidates-per-target` sets the per-target batch the
header cache amortises over; the default 32 is one tenth of §9's ~320, which can only understate
the campaign's rate. See `reports/gaps/S15.json` (GAP-M7-002) for why this was once deliberately
unimplemented.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Sequence

from scmd.common.paths import load_host_config, repo_root

FIXTURE = "decode_orders.json"
#: Under `$data_root/data/`. One definition, resolved through `data-path` — the WR-21 lesson.
S14_DIR = "s14_v1"
#: stage -> its pass directory. A mapping rather than a per-command literal, so `data-path` and the
#: writer cannot disagree about where a stage's `measurements.json` lives.
#: Where each pass writes, resolved through `data-path` so no recipe spells a directory twice —
#: WR-21. `denoise` is not a stage and carries no `measurements.json`; it is here because the
#: Makefile's two-step trace/render pair needs ONE definition of the path between them, and a path
#: written twice is a path that can differ.
_STAGE_DIR = {"S14": S14_DIR, "S15": "s15_v1", "S23": "s23_v1", "S24": "s24_v1",
              "denoise": "denoise"}
#: `[S14]`'s exhaustive bound. Enumeration is C(n, k) subsets per triple, so this is the largest n
#: where the brute force is cheap; `passk.BRUTEFORCE_N_MAX` is the same number and owns it.
TOL: float = 1e-12


def _gate_thresholds(stage: str = "S14") -> dict[str, Any]:
    import tomllib

    with (repo_root() / "config" / "gates.toml").open("rb") as fh:
        return tomllib.load(fh)[stage].get("thresholds", {})


def load_orders(path: Path) -> list[dict[str, Any]]:
    doc = json.loads(path.read_text(encoding="utf-8"))
    return list(doc["cases"])


def check_orders(cases: list[dict[str, Any]]) -> tuple[int, list[str]]:
    """Every hand-derived figure against the code. Returns `(n_checked, disagreements)`.

    Checks the PAIR COUNTS as well as the metrics, because they are what a hand check verifies:
    if `concordant` matches and `tau_a` does not, the defect is in Eq. (7)'s arithmetic, and if
    neither matches it is in the counting. A single comparison against the final number would
    leave those indistinguishable.
    """
    from scmd.eval.diagnostics import afp, concordance, effective_steps, kendall_tau, kendall_tau_b

    bad: list[str] = []
    for case in cases:
        steps, name = list(case["steps"]), case["name"]
        k = concordance(steps)
        for field, got in (("concordant", k.concordant), ("discordant", k.discordant),
                           ("tied", k.tied), ("n_pairs", k.n_pairs),
                           ("effective_steps", effective_steps(steps))):
            if got != case[field]:
                bad.append(f"{name}.{field}: {got} != {case[field]}")
        for field, got in (("afp", afp(steps)), ("tau_a", kendall_tau(steps))):
            if abs(got - float(case[field])) > TOL:
                bad.append(f"{name}.{field}: {got!r} != {case[field]!r}")
        want_b, got_b = case["tau_b"], kendall_tau_b(steps)
        is_nan = got_b != got_b
        if want_b is None:
            # `null` is the fixture's spelling of "undefined": every pair tied, so tau-b's
            # denominator is zero. `nan != nan`, so this is the one field compared by predicate.
            if not is_nan:
                bad.append(f"{name}.tau_b: {got_b!r} is a number; the fixture says undefined")
        elif is_nan:
            # NOT foldable into the tolerance below, and the test that found this proves it:
            # `abs(nan - 0.0) > TOL` is FALSE, so a nan where the fixture expects a number would
            # have passed silently. Every comparison against a float that can be nan needs the
            # nan case taken first, or the check is vacuous exactly where it matters most.
            bad.append(f"{name}.tau_b: undefined, but the fixture says {want_b!r}")
        elif abs(got_b - float(want_b)) > TOL:
            bad.append(f"{name}.tau_b: {got_b!r} != {want_b!r}")
    return len(cases), bad


def s14_measurements(detail: dict[str, Any], gate: dict[str, Any]) -> list[dict[str, Any]]:
    on = f" [{detail['host']}]" if detail.get("host") else ""

    def row(key, measured, target, tol, source, ok=None):
        return {"key": key, "measured": measured, "target": target, "tol": tol, "source": source,
                "verdict": "pass" if (ok is None or ok) else "fail"}

    want = float(gate["bruteforce_agree"])
    agree = float(detail["bruteforce_agree"])
    n_bad = len(detail["bruteforce_disagreements"])
    orders_ok = not detail["order_disagreements"]
    return [
        row("passk.bruteforce_agree", agree, want, ">=",
            f"Codex's estimator against EXHAUSTIVE ENUMERATION over all {detail['n_triples']} "
            f"(n, c, k) with n <= {detail['n_max']} and k < n{on}, {n_bad} disagreeing. Two "
            "comparisons per triple and only one carries a tolerance: the exact rational path must "
            f"EQUAL the enumerated fraction, and Figure 3's float must be within {TOL} of it. The "
            "enumeration shares no algebra with either — no binomial coefficient, no product, the "
            "denominator is a count of subsets actually enumerated and correctness is decided by "
            "looking at the samples — which is the only thing that makes 1.0 evidence rather than "
            "a rearrangement of one expression compared to itself",
            agree >= want),
        row("afp.fixture_exact", orders_ok, True, "==",
            f"Equation (6) against {detail['n_orders']} HAND-DERIVED decoding orders "
            f"({FIXTURE}), including the paper's own two anchors: AR gives AFP 1, a one-step "
            "parallel decoder gives AFP = n. The fixture states its pair counts as well as its "
            "metrics, so a disagreement says whether the defect is in the counting or in the "
            "arithmetic. Derived by hand and not by this code — a golden file the code generated "
            "pins whatever the code did on the day it ran",
            orders_ok),
        row("tau.fixture_exact", orders_ok, True, "==",
            "Equation (7) — Kendall's tau-a, ties uncorrected, as written — against the same "
            "orders. `tau_b` is checked beside it and is NOT equation (7): it is what "
            "`scipy.stats.kendalltau` returns, and the two differ on every tied sequence "
            "(two_blocks: 0.6 against 0.7746). The paper states no tie handling, so the choice is "
            "recorded rather than defaulted. `reversed` and `shuffled_serial` both have AFP "
            "exactly 1 with tau -1 and 1/3, which is why R5 needs both numbers",
            orders_ok),
        row("passk.n_gt_k_enforced", bool(detail["n_gt_k_enforced"]),
            bool(gate["n_gt_k_enforced"]), "==",
            "`pass_at_k` raises on n <= k — [S14]'s whole `do_not_proceed_if`, and SCMD's rule "
            "rather than Codex's: the paper says n >= k and calls the n = k value unbiased. The "
            "objection is variance, and it is stated as such wherever this is enforced",
            bool(detail["n_gt_k_enforced"]) == bool(gate["n_gt_k_enforced"])),
        row("tau.tie_deflation", detail["tie_deflation"], "—", "report-only",
            "tau-a minus tau-b on the fixture's tied cases. Non-zero by construction: parallel "
            "finalization produces ties, ties are in Eq. (7)'s denominator and in neither C nor D, "
            "so tau-a deflates whenever AFP > 1. The paper's 'AR yields tau = 1' holds precisely "
            "because AR has no ties. Reported so the size of the effect is on the record before "
            "any run's tau is read"),
    ]


def cmd_s14_gate(args: argparse.Namespace) -> int:
    from scmd.eval.diagnostics import kendall_tau, kendall_tau_b
    from scmd.eval.passk import (BRUTEFORCE_N_MAX, PassAtKError, bruteforce_agree,
                                 bruteforce_disagreements, pass_at_k)

    t0 = time.time()
    cfg = load_host_config(args.host or None)
    path = Path(args.fixture) if args.fixture else repo_root() / "tests" / "fixtures" / FIXTURE
    if not path.is_file():
        raise SystemExit(f"missing {path}")

    n_orders, order_bad = check_orders(load_orders(path))
    bad = bruteforce_disagreements(args.n_max)
    n_triples = sum(1 for n in range(2, args.n_max + 1) for k in range(1, n) for _ in range(n + 1))

    try:
        pass_at_k(8, 3, 8)
        enforced = False
    except PassAtKError:
        enforced = True

    deflation = {c["name"]: round(kendall_tau(c["steps"]) - kendall_tau_b(c["steps"]), 6)
                 for c in load_orders(path)
                 if c["tied"] and c["tau_b"] is not None}

    detail: dict[str, Any] = {
        "host": cfg.name, "n_max": args.n_max, "n_triples": n_triples,
        "bruteforce_agree": bruteforce_agree(args.n_max),
        "bruteforce_disagreements": [list(x) for x in bad],
        "n_orders": n_orders, "order_disagreements": order_bad,
        "n_gt_k_enforced": enforced, "tie_deflation": json.dumps(deflation),
        "bruteforce_n_max_const": BRUTEFORCE_N_MAX,
        "fixture_sha": __import__("scmd.common.ids", fromlist=["x"]).sha256_file(path)[:16],
        "wall_s": round(time.time() - t0, 1),
    }
    ms = s14_measurements(detail, _gate_thresholds("S14"))
    for m in ms:
        print(f"  {m['verdict'].upper():4s} {m['key']:28s} {m['measured']!s:>10s} "
              f"{m['tol']} {m['target']}")

    return _write(cfg, args, ms, detail, stage="S14")


# ══ [S15] ════════════════════════════════════════════════════════════════════════════════════════
GOLD_FIXTURE = "gold_oracle.jsonl"


def _gold_rows(path: str) -> list[dict[str, Any]]:
    p = Path(path) if path else repo_root() / "tests" / "fixtures" / GOLD_FIXTURE
    if not p.is_file():
        raise SystemExit(f"missing {p}")
    return [json.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]


def _lean_bits(cfg: Any, names: str = "") -> tuple[Any, Any, Any]:
    """`(LeanPaths, mathlib_root, NameUniverse)` — everything the Lean rows need, resolved once.

    `names` is the ambient name table `A` the verifier's admissibility reads. Its default,
    `<data_root>/lean/env_names_v1.tsv`, is the `import Mathlib` table of THIS host's mathlib — and
    on `node1-v5` that path is the v4.31 table (`node1.toml` and `node1-v5.toml` share a
    `data_root`), which is the wrong `A` for a v4.33.1 target by 24 mathlib months. So a caller
    scoring a v5 or FLT row passes the table it means (`--names`), and the gate's rows say which
    (WR-129, 2026-09-20). The default is unchanged for every pre-v5 caller.
    """
    from pathlib import Path as _P

    from scmd.lean.ambient import NameUniverse, dump_env_names
    from scmd.lean.repl import LeanPaths, ReplSession

    paths = LeanPaths.from_host(cfg)
    table = _P(names) if names else _P(cfg.data_root) / "lean" / "env_names_v1.tsv"
    if names and not table.is_file():
        raise SystemExit(f"--names {names}: no such name table")
    if not table.is_file():
        # One `import Mathlib` and 6.7 s, exactly as the `lean` tier's own fixture does it. The
        # oracle must not depend on a corpus pass having been run on this host, or the stage's
        # `do_not_proceed_if` becomes unrunnable anywhere the extraction has not happened.
        table.parent.mkdir(parents=True, exist_ok=True)
        with ReplSession(paths) as s:
            r = s.import_mathlib()
            dump_env_names(s, r.env, table)
    return paths, _P(cfg.lean.mathlib_root), NameUniverse.load(table)


def cmd_s15_gate(args: argparse.Namespace) -> int:
    from scmd.eval import gate as g

    t0 = time.time()
    cfg = load_host_config(args.host or None)
    rows = _gold_rows(args.gold)
    tok = g.load_tokenizer()

    detail: dict[str, Any] = {
        "host": cfg.name,
        "render": g.render_roundtrip(rows, tokenizer=tok, vocab_size=g.TOKENIZER_V),
        "floor": g.stage1_floor(rows),
        "naive": g.naive_estimator(store_path=args.store or None),
        "arms": g.ablation_arms(seed=args.seed, n=args.arm_n),
        "corruption": __import__("scmd.eval.harness", fromlist=["x"]).CORRUPTION,
        # [S15.thresholds] `oracle_uses_the_corpus_filter_configuration`: how many fixture rows
        # carry the elaborator's constant set. The rows without it are spanless declarations.
        "fixture": {"n": len(rows),
                    "n_with_used": sum(1 for r in rows if r.get("used_constants") is not None)},
    }
    if args.with_lean:
        # The two required rows. Reached only by an explicit flag, because a pass that spawns a
        # REPL by default is one that cannot be run on a laptop while node1 is busy — and because
        # `--with-lean` in the shell history is the record of what produced the number.
        paths, mathlib_root, universe = _lean_bits(cfg, getattr(args, "names", "") or "")
        kw = dict(paths=paths, mathlib_root=mathlib_root, universe=universe, tokenizer=tok,
                  vocab_size=g.TOKENIZER_V, rss_gb=args.rss_gb, sources=cfg.lean.sources)
        detail["oracle"] = g.run_oracle(rows[:args.n], **kw)
        detail["corrupted"] = g.run_oracle(rows[:args.n], corrupt=True, **kw)
        detail["throughput"] = g.verify_throughput(
            rows[:args.n], paths=paths, mathlib_root=mathlib_root, universe=universe,
            workers=args.workers, candidates_per_target=args.candidates_per_target,
            sources=cfg.lean.sources)

    ms = g.s15_measurements(detail, _gate_thresholds("S15"))
    for m in ms:
        print(f"  {m['verdict'].upper():4s} {m['key']:36s} {m['measured']!s:>10s} "
              f"{m['tol']} {m['target']}")
    missing = [k for k in ("eval.gold_oracle_pass1", "eval.verify_per_s")
               if k not in {m["key"] for m in ms}]
    if missing:
        # Loud, and it names what is absent. `scoreboard.py` will refuse `green` for exactly this
        # reason; saying so here means the operator learns it from the pass rather than from a
        # report they emitted expecting green.
        print(f"NOT MEASURED: {missing} — see reports/gaps/S15.json for what each one needs",
              file=sys.stderr)

    detail["wall_s"] = round(time.time() - t0, 1)
    return _write(cfg, args, ms, detail, stage="S15")


# ══ [S23] ════════════════════════════════════════════════════════════════════════════════════════
def cmd_s23_gate(args: argparse.Namespace) -> int:
    """M9's stage, driven from M7's CLI — deliberately.

    `[S23]`'s second required row composes `render_candidate -> lean_verifier` and hands it to
    `scmd.rl.reward.VerifyReward`, and M9's contract is that the REPL-owning caller lives OUTSIDE
    `scmd/rl/` (`test_scmd_rl_never_imports_scmd_lean`). So the caller is here, beside the S15
    machinery it reuses: the same gold fixture, the same `_lean_bits`, the same split — CPU rows
    always, `--with-lean` for the agreement row, and an omitted row renders the stage INCOMPLETE
    rather than decorated.
    """
    from scmd.rl import gate as rg

    t0 = time.time()
    cfg = load_host_config(args.host or None)

    detail: dict[str, Any] = {
        "host": cfg.name,
        "parity": rg.parity_battery(Path(args.battery) if args.battery else None),
        "policy": rg.policy_shape(),
    }
    if args.with_lean:
        from scmd.eval import gate as g
        from scmd.eval.agreement import reward_agreement

        rows = _gold_rows(args.gold)[:args.n]
        paths, mathlib_root, universe = _lean_bits(cfg, getattr(args, "names", "") or "")
        detail["agreement"] = reward_agreement(
            rows, paths=paths, mathlib_root=mathlib_root, universe=universe,
            tokenizer=g.load_tokenizer(), vocab_size=g.TOKENIZER_V, workers=args.workers,
            sources=cfg.lean.sources)

    ms = rg.s23_measurements(detail, _gate_thresholds("S23"))
    for m in ms:
        print(f"  {m['verdict'].upper():4s} {m['key']:32s} {m['measured']!s:>10s} "
              f"{m['tol']} {m['target']}")
    if "rl.reward_oracle_agreement" not in {m["key"] for m in ms}:
        print("NOT MEASURED: ['rl.reward_oracle_agreement'] — needs a REPL host; "
              "run `make s23-lean`", file=sys.stderr)

    detail["wall_s"] = round(time.time() - t0, 1)
    return _write(cfg, args, ms, detail, stage="S23")


def cmd_s24_gate(args: argparse.Namespace) -> int:
    """`[S24]`'s two rows from the before/after verdict files and the finetune's own summary.

    No Lean, no GPU, seconds — every expensive thing this reads was produced by
    `tools/measure/{rl_finetune,sampler_screen,verify_pool}.py` and left on disk. The stage is
    driven from M7's CLI for the same reason `s23-gate` is: `scmd.eval.cli` is where a gated row
    is written, and M9 writes no gate input except through a stage's own report.

    The ambient strata come from `ambient_baseline.py`'s per-target JSONL — the zero-parameter
    policy's own record — so "reachable" means what GAP-M7-007 measured it to mean rather than
    what this command decides it means.
    """
    from scmd.rl import s24 as rs

    t0 = time.time()
    cfg = load_host_config(args.host or None)

    before = rs.per_target_counts(rs.load_verdicts(args.before))
    after = rs.per_target_counts(rs.load_verdicts(args.after))

    strata: dict[str, list[str]] = {}
    if args.ambient:
        reachable, hard = [], []
        for ln in Path(args.ambient).read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            (reachable if any((r.get("closed") or {}).values()) else hard).append(str(r["decl"]))
        strata = {"ambient_reachable": reachable, "ambient_hard": hard}

    detail: dict[str, Any] = {"host": cfg.name,
                              "delta": rs.delta(before, after, k=args.k, seed=args.seed,
                                                strata=strata or None)}
    if args.summary:
        doc = json.loads(Path(args.summary).read_text(encoding="utf-8"))
        detail.update({k: doc.get(k) for k in
                       ("at_step", "trainer", "rounds", "targets_per_round", "group",
                        "verify_workers", "policy_param_count", "rollout_targets_split",
                        "rollout_targets_disjoint")})
        detail["wall_hours"] = doc.get("wall_hours")

    ms = rs.s24_measurements(detail, _gate_thresholds("S24"))
    for m in ms:
        print(f"  {m['verdict'].upper():4s} {m['key']:32s} {m['measured']!s:>10s} "
              f"{m['tol']} {m['target']}")
    if "run.rl_wall_hours" not in {m["key"] for m in ms}:
        print("NOT MEASURED: ['run.rl_wall_hours'] — pass --summary "
              "<out-dir>/finetune-<trainer>-summary.json", file=sys.stderr)

    detail["wall_s"] = round(time.time() - t0, 1)
    return _write(cfg, args, ms, detail, stage="S24")


def cmd_oracle(args: argparse.Namespace) -> int:
    """`python -m scmd.eval.cli oracle --n 200` — `plan/P7-eval/gates.md`'s last pre-GPU link.

    Prints the rate and RETURNS NON-ZERO below 1.000. The exit code is the point: this command sits
    in a shell chain before `scmd.train.run`, and a chain that continues past a failed oracle spends
    GPU days measuring the harness.
    """
    from scmd.eval import gate as g

    cfg = load_host_config(args.host or None)
    rows = _gold_rows(args.gold)[:args.n]
    paths, mathlib_root, universe = _lean_bits(cfg, getattr(args, "names", "") or "")
    res = g.run_oracle(rows, paths=paths, mathlib_root=mathlib_root, universe=universe,
                       tokenizer=g.load_tokenizer(), vocab_size=g.TOKENIZER_V, rss_gb=args.rss_gb,
                       corrupt=args.corrupt, sources=cfg.lean.sources)
    want = float(_gate_thresholds("S15")["corrupted_gold_pass1" if args.corrupt
                                          else "gold_oracle_pass1"])
    ok = (res["rate"] <= want) if args.corrupt else (res["rate"] >= want)
    print(f"gold_oracle{' (corrupted)' if args.corrupt else ''} = {res['rate']:.4f} "
          f"over {res['n']} targets, render-exact {res['render_exact_frac']:.4f}, "
          f"{res['wall_s']}s, {res['n_recycles']} recycles")
    for f in res["failures"][:15]:
        print(f"  {f}")
    return 0 if ok else 1


def _write(cfg: Any, args: argparse.Namespace, ms: list[dict[str, Any]],
           detail: dict[str, Any], *, stage: str) -> int:
    out_dir = Path(args.out) if args.out else Path(cfg.data_root) / "data" / _STAGE_DIR[stage]
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "measurements.json").write_text(json.dumps(ms, indent=2, sort_keys=True) + "\n",
                                               encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(
        json.dumps({"measurements": ms, "detail": detail}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'}", file=sys.stderr)
    return 1 if any(m["verdict"] == "fail" for m in ms) else 0


class _GoldSampler:
    """Returns the gold proof block verbatim, so everything downstream of the model is under test.

    Not a sampler in any useful sense — it is the identity on `batch["proof"]`. It exists so that
    `s16-pass1 --gold-control` exercises the probe's ENTIRE path with an input whose correct verdict
    is known, which is the only way a `pass@1 = 0` can be attributed to the checkpoint rather than
    to the harness. `temperature` is an attribute rather than a `cfg` field because `EvalHarness._draw`
    reaches for one or the other and REFUSES a sampler it cannot set (`harness.py:669`); this one
    ignores the value, which is the point.
    """

    def __init__(self) -> None:
        self.temperature = 0.0

    def sample(self, model: Any, batch: Any, *, y_init: Any = None,
               generator: Any = None, trace: bool = False) -> Any:
        import torch

        from scmd.model.sample import Sampled

        y = batch["proof"].clone()
        return Sampled(y=y, resolved_at=torch.zeros_like(y), steps_taken=0)


def _sampler_record(sampler: Any, protocol: Any) -> dict[str, Any]:
    """What drew the candidates, flattened into the payload. Never demotes it.

    READ OFF THE OBJECT, NOT OFF THE ARGUMENTS. A record built from `args` describes what was asked
    for; this describes what was constructed, which is what actually drew. The two differ exactly
    where a default, a gate threshold or a variant table intervened — i.e. everywhere the question
    is interesting.

    `ArSampler` and `ConfidenceSampler` carry different attributes and neither is a `SamplerConfig`
    holder in the same way, so the shape is a flat dict of whatever is present rather than a schema
    both must satisfy. A missing key means the sampler has no such knob, which is information.
    """
    rec: dict[str, Any] = {"class": type(sampler).__name__,
                           "protocol_temperature": float(getattr(protocol, "temperature", 0.0)),
                           "protocol_n": int(getattr(protocol, "n", 0))}
    cfg = getattr(sampler, "cfg", None)
    fields = ("steps", "temperature", "exclude_pad_from_ranking", "pad_draw_policy", "top_p",
              "top_k", "pad_logit_bias", "schedule_domain", "max_take_per_step", "conf_threshold",
              "guidance_scale", "honour_pad_argmax")
    for f in fields:
        for holder in (cfg, sampler):
            if holder is not None and hasattr(holder, f):
                v = getattr(holder, f)
                rec[f] = v if isinstance(v, (int, float, str, bool, type(None))) else str(v)
                break
    if cfg is not None and hasattr(cfg, "is_shipped_default"):
        # a PROPERTY on `SamplerConfig`, not a method — calling it raises `'bool' is not callable`
        rec["is_shipped_default"] = bool(cfg.is_shipped_default)
    return rec


def cmd_s16_pass1(args: argparse.Namespace) -> int:
    """`[S16]`'s fifth row. Needs a checkpoint, the corpus and a live REPL — node1 only.

    Reads its own shape from `[S16.thresholds]` rather than from flags: `pass1_probe_targets`,
    `pass1_probe_draws` and `pass1_probe_split` were pre-registered before this code existed, and a
    probe whose `n` is a command-line argument is one that can be widened until it returns non-zero.
    """
    import dataclasses
    import time

    from scmd.data.splits import load_assignment
    from scmd.data.cli import _corpus_inputs  # noqa: PLC2701
    from scmd.eval.harness import (PROBE, EvalHarness, EvalResult, lean_verifier,
                                   specs_from_assembled)
    from scmd.eval.smoke import CHUNK, contexts_for, load_eval_model, pass1_payload, probe_targets
    from scmd.lean.corpus import SessionCycler
    from scmd.lean.repl import repl_revision
    from scmd.model.sample import ArSampler, ConfidenceSampler, SamplerConfig
    from scmd.train.run import RunSpec, ShardSource

    cfg = load_host_config(args.host or None)
    gate = _gate_thresholds("S16")
    n_targets = int(gate["pass1_probe_targets"])
    n_draws = int(gate["pass1_probe_draws"])
    split = str(gate["pass1_probe_split"])
    t0 = time.time()

    spec = RunSpec.load(Path(args.config))
    src = ShardSource.from_host(cfg, spec, device=args.device,
                                decode_contract=getattr(args, "decode_contract", ""))
    reader = src.base.reader
    assignment = load_assignment(cfg.shard_root / spec.shard)

    names_from = None
    if args.names_from:
        raw = Path(args.names_from).read_text(encoding="utf-8")
        names_from = ([json.loads(ln)["decl"] for ln in raw.splitlines() if ln.strip()]
                      if args.names_from.endswith(".jsonl") else json.loads(raw))
    if args.plumbing:
        n_targets = int(args.plumbing)
        print(f"PLUMBING CHECK: {n_targets} targets. The output is stamped and cannot become "
              "`run.pass1_nonzero`.", file=sys.stderr)
    if args.draws:
        # THE SAME FENCE AS `--plumbing`, AND FOR THE SAME REASON WRITTEN ONE DOCSTRING UP: `n` is
        # read from `[S16.thresholds]` precisely so that a probe returning zero cannot be widened
        # until it returns something. Overriding it is legitimate for a DIAGNOSTIC — pass@k for
        # k <= n needs n draws and the pre-registered 4 cannot support k = 16 — and illegitimate for
        # the gated row, so the payload is stamped and `scmd.report.s16` refuses it exactly as it
        # refuses a plumbing run.
        n_draws = int(args.draws)
        print(f"DIAGNOSTIC DRAWS: n = {n_draws} rather than `[S16]`'s "
              f"{gate['pass1_probe_draws']}. The output is stamped and cannot become "
              "`run.pass1_nonzero`.", file=sys.stderr)
    side = "train" if args.train_control else "test"
    rows = probe_targets(reader.decls, assignment, split=split, n=n_targets, seed=spec.seed,
                         side=side, names_from=names_from)
    names = [reader.decls[i] for i in rows]
    print(f"probing {len(rows)} `{split}`-{side} targets at n={n_draws}", file=sys.stderr)

    paths, mathlib_root, universe = _lean_bits(cfg, getattr(args, "names", "") or "")
    _c, records, _d = _corpus_inputs(argparse.Namespace(host=cfg.name, records="", deps=""))
    contexts = contexts_for(names, records=records, mathlib_root=mathlib_root, sources=cfg.lean.sources)
    missing = [n for n in names if n not in contexts]
    if missing:
        raise SystemExit(f"{len(missing)} probe target(s) have no Lean context, e.g. {missing[:3]}")

    # `--at-step` is the plan's best-epoch obligation made runnable. `load_eval_model` has always
    # taken `step=`; nothing on this path passed it, so the probe could only ever score the NEWEST
    # checkpoint — which is the right default for a gate (choosing a step would be choosing a
    # result) and the wrong one for the comparison `plan/P8-gate/objective.md:97` requires:
    # "The AR arm's best-epoch checkpoint is reported beside its epoch-100 one."
    model, ema, meta = load_eval_model(cfg, args.run, model_tier=spec.model_tier,
                                       step=(int(args.at_step) or None),
                                       device=args.device)
    arm = str(meta.config_resolved.get("arm", "scmd"))
    steps = int(_gate_thresholds("S17").get("denoise_steps", 32))
    temperature = float(args.temperature) if args.temperature is not None else None
    if args.sampler_variant:
        # THE SCREEN'S WINNER IS QUOTED BY EXACT NAME, never re-typed as a config here. Stage 1 and
        # Stage 2 read one table (`scmd.eval.variants`), so a variant that was screened and a
        # variant that was scored cannot drift into being two different rules with one name.
        from scmd.eval.variants import resolve, resolve_ar
        if arm == "ar":
            sampler = resolve_ar(args.sampler_variant,
                                 temperature=0.0 if temperature is None else temperature)
        else:
            sampler = ConfidenceSampler(resolve(
                args.sampler_variant, steps=steps,
                temperature=0.0 if temperature is None else temperature))
    else:
        sampler = (ArSampler() if arm == "ar"
                   else ConfidenceSampler(SamplerConfig(steps=steps)))
    if args.gold_control:
        # THE CONTROL THIS PROBE DID NOT HAVE, and its absence is why a 0/800 was unreadable.
        # `pass1_min = 1e-7` reads a zero as "the model proved nothing", but a zero is also what a
        # broken context, a mis-built `TargetSpec` or a stale REPL environment returns — and the
        # existing `breakdown` cannot separate those, because every one of them lands in
        # `incorrect`. Substituting the GOLD proof block for the sampler's output leaves every
        # other element of the path byte-identical (same targets, same `specs_from_assembled`,
        # same `render_candidate`, same `lean_verifier`, same scoring) and asks the one question
        # that makes the zero interpretable: can this path verify a proof that is known to be
        # right? S15's oracle says gold verifies at 1.000000 — through a DIFFERENT path.
        sampler = _GoldSampler()
        n_draws = 2                         # the proof is deterministic; `n > k` needs 2
        print("GOLD CONTROL: the sampler is replaced by the gold proof block. A pass@1 below "
              "1.0 here is a defect in the harness, not in the checkpoint.", file=sys.stderr)
    # `PROBE` is `n = 4` already; `[S16]` pins the same number, so the protocol is `PROBE` with the
    # pre-registered `n` substituted rather than a fourth protocol nobody declared.
    protocol = dataclasses.replace(PROBE, n=n_draws, ks=(1,))
    tok = _tokenizer(spec.tokenizer)
    harness = EvalHarness(sampler, tokenizer=tok, vocab_size=tok.vocab_size)

    # GAP-M7-005. THE SEED IS AN INPUT, NOT AN AMBIENT FACT, and the device is not cosmetic.
    # `harness.run` refuses `generator=None` at `temperature > 0, n > 1`, so this is the one place
    # the probe's stream is chosen — `spec.seed`, the same integer that chose the target draw, so a
    # re-run reproduces both halves. Built on the MODEL's device because `_categorical` routes the
    # probability tensor to `generator.device`: a CPU generator pulls a 6,144 x 16,448 softmax back
    # over PCIe every step (~1.7-2.0 s/call measured at this shape), which is most of the probe's
    # wall time and ~60-70 GPU-idle hours at FULL's 80x volume.
    import torch as _torch

    gen_device = _torch.device(args.device)
    generator = _torch.Generator(device=gen_device)
    draw_seed = int(spec.seed if args.draw_seed is None else args.draw_seed)
    generator.manual_seed(draw_seed)
    print(f"draw seed {draw_seed} on {gen_device}", file=sys.stderr)

    if gen_device.type == "cuda":
        _torch.cuda.reset_peak_memory_stats(gen_device)

    ds = src.base.epoch(0)
    merged = EvalResult(protocol=protocol)
    with SessionCycler(paths, rss_gb=args.rss_gb) as cyc:
        def verify(source: str, spec_: Any) -> Any:
            cyc.fresh()
            return lean_verifier(session=cyc.session, cache=cyc.cache, universe=universe)(
                source, spec_)

        with ema.average_parameters(model):
            for lo in range(0, len(rows), CHUNK):
                idx = rows[lo:lo + CHUNK]
                assembled = [ds[i] for i in idx]
                batch = _collate(assembled, src.pad_id, args.device, src=src)
                specs = specs_from_assembled(assembled, contexts)
                res = harness.run(model, batch, specs, verify, protocol=protocol,
                                  generator=generator)
                # EVERY FIELD OF `EvalResult`, NOT JUST THE TARGETS. This read `targets.extend`
                # alone, so each chunk's `repair_reasons` and `wall_s` were discarded — harmless
                # while repair never ran, and a trap for the commit that wires it: the C3 yield
                # diagnostic would come back empty from a loop that had produced it thirteen times.
                merged.targets.extend(res.targets)
                merged.wall_s += res.wall_s
                for reason, count in res.repair_reasons.items():
                    merged.repair_reasons[reason] = merged.repair_reasons.get(reason, 0) + count
                if args.dump_candidates:
                    _dump_candidates(args.dump_candidates, res, specs, assembled, tok,
                                     vocab_size=tok.vocab_size, first=(lo == 0))
                done = len(merged.targets)
                print(f"  {done}/{len(rows)} targets · pass@1 so far "
                      f"{merged.pass_at_k(1):.4f}", file=sys.stderr)

    # `held_out` WAS THE LITERAL `False` AND MISREPORTED. It was written when GAP-RUNS-004 was
    # open — the loop then trained on the WHOLE shard, test sides included, so no probe target
    # was held out and the literal was true. That gap closed: `ShardSource` now calls
    # `split_indices` for the three-way train-side intersection, and s29-main150m trained on
    # 169,166 rows with 0 of these 200 among them (checked, 2026-08-21). The field is derived
    # from the same expression that chose the targets — `side` above is "train" only under
    # `--train-control`, and a `file`-test-side row cannot be in an intersection that requires
    # train-side on all three splits. `pass1_payload`'s own comment says the caveat rides WITH
    # the number, which is exactly why a stale one is worse than none.
    payload = pass1_payload(merged, n_targets=len(rows), split=split, n_draws=n_draws,
                            repl_rev=repl_revision(paths), names=names,
                            mathlib_rev=cfg.lean.mathlib_rev,
                            held_out=not args.train_control, run_id=args.run)
    if args.plumbing:
        payload["plumbing_check"] = True
    if args.at_step:
        # Same fence as `--draws` and `--plumbing`: a hand-picked checkpoint is a legitimate
        # DIAGNOSTIC and an illegitimate gated row, and only the stamp separates them.
        payload["at_step"] = int(args.at_step)
        payload["plumbing_check"] = True
    if args.draws:
        payload["draws_override"] = int(args.draws)
        payload["plumbing_check"] = True
    if args.train_control:
        payload["control"] = "train"
    if args.gold_control:
        payload["control"] = "gold"
    # THE THREE SAMPLER FLAGS STAMP ON PRESENCE, NEVER ON RESULT — the same fence `--plumbing`,
    # `--draws` and `--at-step` already use. A variant run that reproduced the gated number exactly
    # would still be a different procedure, and `demoted_because` records WHICH flag demoted it so a
    # reader does not have to diff two command lines to find out.
    demoted: list[str] = []
    if args.sampler_variant:
        demoted.append(f"sampler_variant={args.sampler_variant}")
    if args.temperature is not None:
        demoted.append(f"temperature={args.temperature}")
    if args.draw_seed is not None:
        demoted.append(f"draw_seed={args.draw_seed}")
    if demoted:
        payload["demoted_because"] = demoted
        payload["plumbing_check"] = True
    payload["wall_s"] = round(time.time() - t0, 1)
    payload["n_recycles"] = cyc.n_recycles
    # `[S17.thresholds].pass1_payload_records_seed`: the stream is part of the result, so it rides
    # in the artifact rather than in someone's memory of the command line.
    payload["seed"] = draw_seed
    payload["draw_device"] = str(gen_device)
    # WHAT DREW THE NUMBER, RECORDED ON EVERY RUN INCLUDING THE GATED ONE, AND UNSTAMPED. Today
    # `pass1_payload` records the seed and the device and nothing about steps, temperature or R10 —
    # so two payloads drawn under different sampler rules are indistinguishable in the artifact.
    # Recording what drew a number cannot change it, which is why this one does not demote.
    payload["sampler"] = _sampler_record(sampler, protocol)
    # AND WHAT IT COST. There are zero `torch.cuda` memory calls anywhere under `scmd/eval/`: every
    # peak-VRAM figure in this project is a TRAINING step, and `CHUNK = 16` was sized to the REPL's
    # `EnvCache` rather than to the card — its own comment says so. Nothing has ever recorded what
    # the AR arm's 384 sequential decoder passes cost. Unstamped, for the same reason as above.
    if gen_device.type == "cuda":
        payload["peak_vram_gb"] = round(_torch.cuda.max_memory_allocated(gen_device) / 1e9, 3)
        payload["eval_chunk"] = int(CHUNK)
    stem = ("pass1-plumbing.json" if args.plumbing
            else "pass1-gold-control.json" if args.gold_control
            else "pass1-train-control.json" if args.train_control else "pass1.json")
    out = Path(args.out) if args.out else Path(cfg.data_root) / "data" / "s16_v1" / stem
    # `[S17.thresholds].pass1_payload_append_once`. THIS RULE WAS BOUGHT WITH A REAL LOSS: S16's
    # committed 86/800 is not re-derivable because an unseeded re-run overwrote its own artifact at
    # this exact fixed stem, and the file now reads 83/800. A deliberate re-take gets a new stem;
    # silently replacing a payload a committed report cites is the failure being refused.
    if out.exists():
        raise SystemExit(
            f"{out} already exists. A pass@1 payload is write-once: a committed report may cite it, "
            "and S16's 86/800 is already gone from disk because a re-run replaced it in place "
            "(GAP-M7-005). Pass --out with a new stem for a deliberate re-take.")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"pass@1 = {payload['pass_at_1']:.6f} ({payload['n_verified']}/"
          f"{payload['n_candidates']}) -> {out}", file=sys.stderr)
    return 0


def cmd_s17_pass1(args: argparse.Namespace) -> int:
    """R4's scoring pass: one arm, one split, optionally one ablation. Needs a checkpoint and Lean.

    WHY THIS IS NOT `s16-pass1 --more-flags`. `[S16]`'s probe reads its shape from
    `[S16.thresholds]` — 200 targets, 4 draws, `file` — and that is a PLUMBING check whose own
    docstring says a probe whose `n` is a command-line argument can be widened until it returns
    non-zero. R4's shape is `[S17.thresholds]`: `n_theorems_min = 1000`, `n_samples = 64`. Two
    stages, two pre-registered geometries, two functions; a shared one with a stage flag would let
    an S16 number be produced under S17's bar or the reverse.

    `--arm` IS A DECLARATION THAT IS CHECKED, NOT A SWITCH. The arm is a property of the CHECKPOINT
    (`meta.config_resolved["arm"]`), so passing `--arm ar` cannot make an SCMD checkpoint
    autoregressive. What it does is let the queue state which arm it believes it is scoring, and
    make a mismatch a refusal — the queue pairs `--arm ar` with `--run s17-pilot40m-ar`, and a
    silent mismatch there would swap the two halves of the comparison the whole gate rests on.

    THE TARGET SET IS AN INPUT AND `--names-from` IS REQUIRED. R4 pairs BY TARGET; two arms scored
    over two independently-drawn sets have no pairs at all, and `gate.paired_indicators` refuses
    them. Requiring the file here makes that impossible one layer earlier. It is also the S15
    gold-oracle lesson applied: a draw recomputed from code is a draw that moves when the code does.
    """
    import dataclasses
    import time

    from scmd.data.splits import load_assignment
    from scmd.data.cli import _corpus_inputs  # noqa: PLC2701
    from scmd.eval.harness import (PROBE, EvalHarness, EvalResult, lean_verifier,
                                   specs_from_assembled)
    from scmd.eval.smoke import CHUNK, contexts_for, load_eval_model, pass1_payload, probe_targets
    from scmd.lean.corpus import SessionCycler
    from scmd.lean.repl import repl_revision
    from scmd.model.sample import ArSampler, ConfidenceSampler, SamplerConfig
    from scmd.train.run import RunSpec, ShardSource

    if getattr(args, "paired_draws", False):
        # THE PRE-REGISTERED COMMAND LINE WINS OVER THE INTERNAL SHAPE. `plan/queue/`'s R4 job was
        # committed at `fe4d955` as `s17-pass1 --ablation base_shuffled --paired-draws`, before any
        # of this code existed. The measurement is genuinely a different one — greedy, unverified,
        # compared as text — so it lives in its own function; but the pre-registration named this
        # entry point and a pre-registration is not something to edit because the implementation
        # found a tidier decomposition.
        return cmd_s17_shuffle(args)

    cfg = load_host_config(args.host or None)
    th = _gate_thresholds("S17")
    n_draws = int(args.draws) if args.draws else int(th["n_samples"])
    steps = int(th["denoise_steps"])
    t0 = time.time()

    spec = RunSpec.load(Path(args.config))
    src = ShardSource.from_host(cfg, spec, device=args.device,
                                decode_contract=getattr(args, "decode_contract", ""))
    reader = src.base.reader
    assignment = load_assignment(cfg.shard_root / spec.shard)

    raw = Path(args.names_from).read_text(encoding="utf-8")
    names_from = ([json.loads(ln)["decl"] for ln in raw.splitlines() if ln.strip()]
                  if args.names_from.endswith(".jsonl") else json.loads(raw))
    # THE BOUND IS ON THE PAYLOAD, SO IT IS CHECKED WHERE THE PAYLOAD IS BUILT. Under
    # `--sample-only` this command writes candidates and no payload at all: the target count of the
    # eventual measurement is decided by `s17-score`, which may CONCATENATE several dumps (a
    # sampling job split across timeouts is exactly why `--candidates` takes more than one). Firing
    # here would refuse a legitimate 760-target continuation of a 240-target dump whose sum is the
    # pre-registered 1,000, so the identical check now lives in `cmd_s17_score` over the assembled
    # row set — where the number it tests is the number that gets published.
    if not getattr(args, "sample_only", False) and \
            len(names_from) < int(th["n_theorems_min"]) and not args.subset:
        raise SystemExit(
            f"{args.names_from} carries {len(names_from)} targets; `[S17].n_theorems_min` is "
            f"{th['n_theorems_min']}. Pass --subset for a DIAGNOSTIC, which stamps the payload.")
    rows = probe_targets(reader.decls, assignment, split=args.split, n=len(names_from),
                         seed=spec.seed, side="test", names_from=names_from)
    names = [reader.decls[i] for i in rows]
    print(f"scoring {len(rows)} `{args.split}`-test targets at n={n_draws}", file=sys.stderr)

    paths, mathlib_root, universe = _lean_bits(cfg, getattr(args, "names", "") or "")
    _c, records, _d = _corpus_inputs(argparse.Namespace(host=cfg.name, records="", deps=""))
    contexts = contexts_for(names, records=records, mathlib_root=mathlib_root, sources=cfg.lean.sources)
    missing = [n for n in names if n not in contexts]
    if missing:
        raise SystemExit(f"{len(missing)} target(s) have no Lean context, e.g. {missing[:3]}")

    model, ema, meta = load_eval_model(cfg, args.run, model_tier=spec.model_tier,
                                       step=(int(args.at_step) or None), device=args.device)
    arm = str(meta.config_resolved.get("arm", "scmd"))
    if args.arm and args.arm != arm:
        raise SystemExit(
            f"--arm {args.arm} but run {args.run!r}'s checkpoint says arm={arm!r}. The arm is a "
            "property of the checkpoint and this flag cannot change it. R4's two halves are told "
            "apart by exactly this, so the mismatch is refused rather than reported.")

    ablation = None
    if args.ablation:
        from scmd.data import ablate
        # `DepsRemoved` REFUSES to be constructed without `acknowledged=True` — `gates.toml`'s S6
        # `do_not_proceed_if` names it, because a training run that enables it by accident learns to
        # ignore the encoder. Here it is the R1 CONTROL and asking for it in words is the point.
        ablation = ablate.make(args.ablation, seed=spec.seed, acknowledged=True)
        print(f"ABLATION {args.ablation}: applied to every assembled example before collation",
              file=sys.stderr)

    tok = _tokenizer(spec.tokenizer)
    sampler = (ArSampler() if arm == "ar" else ConfidenceSampler(SamplerConfig(steps=steps)))
    protocol = dataclasses.replace(PROBE, n=n_draws, ks=(1,))
    harness = EvalHarness(sampler, tokenizer=tok, vocab_size=tok.vocab_size)

    import torch as _torch
    gen_device = _torch.device(args.device)
    generator = _torch.Generator(device=gen_device)
    draw_seed = int(spec.seed if args.draw_seed is None else args.draw_seed)
    generator.manual_seed(draw_seed)
    print(f"arm {arm} · draw seed {draw_seed} on {gen_device}", file=sys.stderr)
    if gen_device.type == "cuda":
        _torch.cuda.reset_peak_memory_stats(gen_device)

    # ── SAMPLE-ONLY: THE THREE-STAGE SHAPE, AND WHY IT IS NOT AN OPTIMISATION ────────────────────
    # Verifying INLINE through one `SessionCycler` measures 0.456 candidates/s on node1 (800 in
    # 1,753 s). `verify_pool` measures **89.7/s** on the same host over 102,400 candidates — 196x —
    # and `verify_pool`'s own docstring names the mechanism: a `header` is elaborated ONCE per
    # target and then amortised over every candidate for it, where the cycler recycles roughly every
    # four. **The amortisation improves with the draw count**: at `[S17].n_samples = 64` one header
    # serves 64 candidates against `s16-pass1`'s 4.
    #
    # At R4's geometry that is the difference between a job that finishes and one that cannot exist:
    # 1,000 x 64 = 64,000 candidates is **39 h inline** against the queue's own 3.5 h timeout, and
    # ~2.3 h split three ways. `s17-pass1` stays the gated producer of the PAYLOAD; what moves out
    # is the verification, to the pooled driver the p256 campaign already ran at this scale.
    sample_only = bool(getattr(args, "sample_only", False))
    if sample_only and not args.dump_candidates:
        raise SystemExit("--sample-only requires --dump-candidates: the candidates ARE the output")

    ds = src.base.epoch(0)
    merged = EvalResult(protocol=protocol)
    from contextlib import nullcontext
    with (nullcontext() if sample_only else SessionCycler(paths, rss_gb=args.rss_gb)) as cyc:
        def verify(source: str, spec_: Any) -> Any:
            # A no-op under --sample-only. `cmd_s17_shuffle` uses the same shape and the harness
            # tolerates `None`; every candidate is written to the dump and scored by `s17-score`.
            if sample_only:
                return None
            cyc.fresh()
            return lean_verifier(session=cyc.session, cache=cyc.cache, universe=universe)(
                source, spec_)

        with ema.average_parameters(model):
            for lo in range(0, len(rows), CHUNK):
                idx = rows[lo:lo + CHUNK]
                assembled = [ds[i] for i in idx]
                if ablation is not None:
                    assembled = [ablation.apply(ex, tokenizer=tok, vocab_size=tok.vocab_size)
                                 for ex in assembled]
                batch = _collate(assembled, src.pad_id, args.device, src=src)
                specs = specs_from_assembled(assembled, contexts)
                res = harness.run(model, batch, specs, verify, protocol=protocol,
                                  generator=generator)
                merged.targets.extend(res.targets)
                merged.wall_s += res.wall_s
                for reason, count in res.repair_reasons.items():
                    merged.repair_reasons[reason] = merged.repair_reasons.get(reason, 0) + count
                if args.dump_candidates:
                    _dump_candidates(args.dump_candidates, res, specs, assembled, tok,
                                     vocab_size=tok.vocab_size, first=(lo == 0))
                if sample_only:
                    print(f"  {len(merged.targets)}/{len(rows)} targets sampled", file=sys.stderr)
                else:
                    print(f"  {len(merged.targets)}/{len(rows)} targets · pass@1 so far "
                          f"{merged.pass_at_k(1):.4f}", file=sys.stderr)

    if sample_only:
        print(f"SAMPLE-ONLY: {len(merged.targets)} targets -> {args.dump_candidates}. Verify with "
              f"`tools/measure/verify_pool.py --workers 8`, then assemble with `s17-score`.",
              file=sys.stderr)
        return 0

    payload = pass1_payload(merged, n_targets=len(rows), split=args.split, n_draws=n_draws,
                            repl_rev=repl_revision(paths), names=names,
                            mathlib_rev=cfg.lean.mathlib_rev,
                            held_out=True, run_id=args.run)
    payload["arm"] = arm
    payload["stage"] = "S17"
    payload["names_from"] = str(args.names_from)
    payload["seed"] = draw_seed
    payload["draw_device"] = str(gen_device)
    payload["sampler"] = _sampler_record(sampler, protocol)
    if ablation is not None:
        payload["ablation"] = args.ablation
    if args.subset:
        payload["subset"] = True
        payload["plumbing_check"] = True
    if args.at_step:
        payload["at_step"] = int(args.at_step)
        payload["plumbing_check"] = True
    if args.draws:
        payload["draws_override"] = int(args.draws)
        payload["plumbing_check"] = True
    payload["wall_s"] = round(time.time() - t0, 1)
    payload["n_recycles"] = cyc.n_recycles
    if gen_device.type == "cuda":
        payload["peak_vram_gb"] = round(_torch.cuda.max_memory_allocated(gen_device) / 1e9, 3)
        payload["eval_chunk"] = int(CHUNK)

    out = Path(args.out)
    # `[S17.thresholds].pass1_payload_append_once`, the rule S16 bought with a real loss: its
    # committed 86/800 is gone from disk because an unseeded re-run replaced it in place.
    if out.exists():
        raise SystemExit(
            f"{out} already exists. A pass@1 payload is write-once (GAP-M7-005); pass --out with a "
            "new stem for a deliberate re-take.")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"pass@1 = {payload['pass_at_1']:.6f} ({payload['n_verified']}/"
          f"{payload['n_candidates']}) -> {out}", file=sys.stderr)
    return 0


def cmd_s17_score(args: argparse.Namespace) -> int:
    """Stage 3: a candidate dump + its verdict shards -> the pass@1 payload `s17-gate` reads.

    THE PAYLOAD IS THE SAME ARTIFACT `s17-pass1` WOULD HAVE WRITTEN INLINE, assembled from verdicts
    a pooled driver produced instead. `per_target` keeps the `[decl, n, c]` LIST shape — 9 decl
    names repeat over corpus_v2, and `verdict.paired_indicators` joins positionally precisely
    because a name-keyed map would merge two targets into one pair.

    THE ORDER IS THE CANDIDATE DUMP'S, NOT THE VERDICT FILE'S. Verdicts arrive from several workers
    and possibly several hosts, in whatever order they finished; the dump is written per chunk in
    target order. Pairing across arms is positional, so the two payloads must agree on order, and
    the only source that always does is the pinned `--names-from` the sampler walked.
    """
    cand_rows: list[dict[str, Any]] = []
    for cp in args.candidates:
        for ln in Path(cp).read_text(encoding="utf-8").splitlines():
            if ln.strip():
                cand_rows.append(json.loads(ln))
    verdicts: dict[tuple[str, int], bool] = {}
    n_verdict_rows = 0
    for p in args.verdicts:
        for ln in Path(p).read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            n_verdict_rows += 1
            verdicts[(str(r["decl"]), int(r["draw"]))] = bool(r.get("verified", False))

    order: list[str] = []
    per: dict[str, list[int]] = {}
    missing = 0
    seen_keys: set[tuple[str, int]] = set()
    for r in cand_rows:
        decl, draw = str(r["decl"]), int(r.get("draw", r.get("index", -1)))
        if (decl, draw) in seen_keys:
            # ONE DRAW, ONE ROW. Reachable only since `--candidates` began taking several dumps:
            # passing the same dump twice, or two dumps whose target sets overlap, would inflate
            # every affected target's denominator and report a doubled n as a measurement. This is
            # the same failure `_dump_candidates`'s `first` truncation refuses one artifact along.
            raise SystemExit(
                f"duplicate candidate ({decl}, draw {draw}) across "
                f"{len(args.candidates)} dump(s). The dumps passed to --candidates must partition "
                "the target set, not overlap.")
        seen_keys.add((decl, draw))
        if decl not in per:
            per[decl] = [0, 0]
            order.append(decl)
        key = (decl, draw)
        if key not in verdicts:
            missing += 1
            continue
        per[decl][0] += 1
        per[decl][1] += int(verdicts[key])
    if missing:
        # NOT ROUNDED DOWN INTO THE DENOMINATOR. A candidate with no verdict is a candidate the
        # verifier never saw, and counting it as a failure would report an unfinished verification
        # as a measured result — which is how a truncated job becomes a published pass@1.
        raise SystemExit(
            f"{missing} of {len(cand_rows)} candidates have no verdict. Finish the verification "
            f"(`verify_pool` is resumable and skips keys already in its --out) before scoring; "
            "scoring now would report an unfinished run as a measurement.")

    # `[S17].n_theorems_min`, MOVED HERE FROM THE SAMPLER (see `cmd_s17_pass1`). This command is
    # where the assembled target count first exists, so it is the first place the pre-registered
    # bound can be tested against the number that will actually be published.
    th_min = int(_gate_thresholds("S17")["n_theorems_min"])
    if len(per) < th_min and not args.subset:
        raise SystemExit(
            f"{len(per)} targets assembled from {len(args.candidates)} dump(s); "
            f"`[S17].n_theorems_min` is {th_min}. If a sampling job was split, pass every dump to "
            "--candidates; pass --subset for a DIAGNOSTIC, which stamps the payload.")

    n_cand = sum(n for n, _ in per.values())
    n_ok = sum(c for _, c in per.values())
    payload = {
        "_doc": "pass@1 assembled from a candidate dump and pooled verdict shards. Same artifact "
                "`s17-pass1` writes inline; the verification ran in `verify_pool`.",
        "stage": "S17", "arm": args.arm, "run_id": args.run, "split": args.split,
        "n_targets": len(per), "n_candidates": n_cand, "n_verified": n_ok,
        "pass_at_1": round(n_ok / n_cand, 6) if n_cand else 0.0,
        "n_draws": (n_cand // len(per)) if per else 0,
        "per_target": [[d, per[d][0], per[d][1]] for d in order],
        "targets": order,
        "held_out": True,
        "inputs": {"candidates": [str(p) for p in args.candidates],
                   "verdicts": [str(p) for p in args.verdicts],
                   "n_verdict_rows": n_verdict_rows},
        "measured_at": args.measured_at,
    }
    if args.ablation:
        payload["ablation"] = args.ablation
    if args.subset:
        payload["subset"] = True
    out = Path(args.out)
    if out.exists():
        raise SystemExit(f"{out} already exists (GAP-M7-005: a payload is write-once).")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"pass@1 = {payload['pass_at_1']:.6f} ({n_ok}/{n_cand}) over {len(per)} targets -> {out}",
          file=sys.stderr)
    return 0


def cmd_s17_shuffle(args: argparse.Namespace) -> int:
    """`gate.shuffle_identical_frac` — §5.1's permutation invariance, measured end to end.

    A DIFFERENT MEASUREMENT FROM pass@1 AND THEREFORE A DIFFERENT PATH. The question is not whether
    a proof verifies; it is whether the SAME target under two BASE orderings renders the SAME text.
    So both draws are GREEDY (temperature 0, one draw each): invariance is a claim about the
    function the model computes, and sampling noise would answer a different question — two
    stochastic draws differ whatever the encoder does.

    S9 already measured this on LOGITS at 2.48e-14 relative error. This is the row the GATE reads,
    one layer out, where a `render_proof` that reorders slots or a pointer that survives a
    permutation would show up and the logit test cannot see it.
    """
    import dataclasses

    from scmd.data import ablate
    from scmd.data.splits import load_assignment
    from scmd.data.cli import _corpus_inputs  # noqa: PLC2701
    from scmd.eval.harness import PROBE, EvalHarness, specs_from_assembled
    from scmd.eval.smoke import CHUNK, contexts_for, load_eval_model, probe_targets
    from scmd.model.sample import ArSampler, ConfidenceSampler, SamplerConfig
    from scmd.train.run import RunSpec, ShardSource

    cfg = load_host_config(args.host or None)
    th = _gate_thresholds("S17")
    spec = RunSpec.load(Path(args.config))
    src = ShardSource.from_host(cfg, spec, device=args.device,
                                decode_contract=getattr(args, "decode_contract", ""))
    reader = src.base.reader
    assignment = load_assignment(cfg.shard_root / spec.shard)
    raw = Path(args.names_from).read_text(encoding="utf-8")
    names_from = [json.loads(ln)["decl"] for ln in raw.splitlines() if ln.strip()]
    rows = probe_targets(reader.decls, assignment, split=args.split, n=len(names_from),
                         seed=spec.seed, side="test", names_from=names_from)
    names = [reader.decls[i] for i in rows]

    paths, mathlib_root, _u = _lean_bits(cfg)
    _c, records, _d = _corpus_inputs(argparse.Namespace(host=cfg.name, records="", deps=""))
    contexts = contexts_for(names, records=records, mathlib_root=mathlib_root, sources=cfg.lean.sources)

    model, ema, meta = load_eval_model(cfg, args.run, model_tier=spec.model_tier,
                                       step=(int(args.at_step) or None), device=args.device)
    arm = str(meta.config_resolved.get("arm", "scmd"))
    tok = _tokenizer(spec.tokenizer)
    sampler = (ArSampler() if arm == "ar"
               else ConfidenceSampler(SamplerConfig(steps=int(th["denoise_steps"]))))
    protocol = dataclasses.replace(PROBE, n=1, ks=(1,), temperature=0.0)
    harness = EvalHarness(sampler, tokenizer=tok, vocab_size=tok.vocab_size)
    shuffle = ablate.BaseShuffled(seed=spec.seed)

    ds = src.base.epoch(0)
    identical, differing, total = 0, [], 0
    with ema.average_parameters(model):
        for lo in range(0, len(rows), CHUNK):
            idx = rows[lo:lo + CHUNK]
            base = [ds[i] for i in idx]
            perm = [shuffle.apply(ex, tokenizer=tok, vocab_size=tok.vocab_size) for ex in base]
            texts = []
            for assembled in (base, perm):
                batch = _collate(assembled, src.pad_id, args.device, src=src)
                specs = specs_from_assembled(assembled, contexts)
                # `verify` is a no-op: this row is about the rendered TEXT, and spawning a REPL for
                # 2,000 draws whose verdict nothing reads would be most of the job's wall clock.
                res = harness.run(model, batch, specs, lambda s, sp: None, protocol=protocol)
                texts.append([(t.candidates[0].source if t.candidates else "") for t in res.targets])
            for j, (a, b) in enumerate(zip(*texts)):
                total += 1
                if a == b:
                    identical += 1
                elif len(differing) < 50:
                    differing.append(reader.decls[idx[j]])
            print(f"  {total}/{len(rows)} · identical {identical}", file=sys.stderr)

    payload = {
        "_doc": "gate.shuffle_identical_frac: greedy draws under two BASE orderings, compared as "
                "rendered text. Both draws greedy on purpose — see `cmd_s17_shuffle`.",
        "n_targets": total, "n_identical": identical, "n_differing": total - identical,
        "identical_frac": round(identical / total, 6) if total else None,
        "differing_decls": differing, "arm": arm, "run_id": args.run, "split": args.split,
        "seed": spec.seed, "bound": float(th["shuffle_identical_frac_min"]),
    }
    out = Path(args.out)
    if out.exists():
        raise SystemExit(f"{out} already exists; pass --out with a new stem for a re-take.")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"identical {identical}/{total} -> {out}", file=sys.stderr)
    return 0


def cmd_s17_gate(args: argparse.Namespace) -> int:
    """R4's verdict: the six `gate.*` rows, from payloads `s17-pass1` already wrote.

    NO GPU, NO LEAN, SECONDS. The expensive half is `s17-pass1` and it is resumable; this half is
    arithmetic over its artifacts, so a disagreement about the verdict never costs a GPU-day to
    re-litigate. That split is also what makes `--decide` safe to run twice.
    """
    from scmd.eval import verdict as G

    th = _gate_thresholds("S17")
    d = Path(args.payloads_dir)

    def _load(stem: str) -> dict[str, Any] | None:
        p = d / stem
        return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None

    pay = {k: _load(f"{k}.json") for k in (
        "pass1-scmd-file", "pass1-ar-file", "pass1-scmd-novel", "pass1-ar-novel",
        "pass1-scmd-temporal", "pass1-ar-temporal", "pass1-scmd-deps-removed",
        "pass1-scmd-opaque", "shuffle-scmd-file")}
    absent = [k for k, v in pay.items() if v is None]
    if absent:
        print(f"absent payload(s): {absent}", file=sys.stderr)

    rows: dict[str, Any] = {}

    def _try(name: str, fn: Any, *a: Any) -> None:
        """A row that cannot be computed is ABSENT, never zero. `verdict` reads absence as
        `undecided`, which is a different fact from a measured failure and must stay different."""
        if any(x is None for x in a):
            return
        try:
            rows[name] = fn(*a)
        except G.GateError as exc:
            print(f"  {name}: REFUSED — {exc}", file=sys.stderr)

    _try("gate.pass1_gap_pp", G.pass1_gap_pp, pay["pass1-scmd-file"], pay["pass1-ar-file"])
    _try("gate.mcnemar_p", G.mcnemar_p, pay["pass1-scmd-file"], pay["pass1-ar-file"])
    _try("gate.novel_premises_gap_pp", G.novel_premises_gap_pp,
         pay["pass1-scmd-novel"], pay["pass1-ar-novel"])
    _try("gate.deps_removed_ratio", G.deps_removed_ratio,
         pay["pass1-scmd-file"], pay["pass1-scmd-deps-removed"])
    _try("gate.opaque_rel_drop", G.opaque_rel_drop,
         pay["pass1-scmd-file"], pay["pass1-scmd-opaque"])
    _try("gate.shuffle_identical_frac", G.shuffle_identical_frac, pay["shuffle-scmd-file"])

    # THE REPORT-ONLY ROWS `[S17.thresholds]` PRE-REGISTERED, and the MDE is the one that decides how
    # a non-significant p may be read: a gate that fails with an MDE above its own
    # `pass1_gap_pp_min` has not tested that bound. Computed from the REALISED discordance.
    report: dict[str, Any] = {}
    head = rows.get("gate.pass1_gap_pp")
    if head is not None:
        b, c, n = head["b_scmd_only"], head["c_ar_only"], head["n_targets"]
        report["gate_mde_pp"] = G.mde_pp(b, c, n, alpha=float(th["gate_mde_pp_alpha"]),
                                         power=float(th["gate_mde_pp_power"]))
        report["gate_discordant_frac"] = head["discordant_frac"]
        report["gate_pass1_ci_pp"] = G.wilson_paired_ci_pp(
            b, c, n, conf=1 - float(th["gate_mde_pp_alpha"]))
        if report["gate_mde_pp"] is not None and \
                report["gate_mde_pp"] > float(th["pass1_gap_pp_min"]):
            report["mde_exceeds_the_bound_it_tests"] = (
                f"MDE {report['gate_mde_pp']} pp > pass1_gap_pp_min "
                f"{th['pass1_gap_pp_min']} pp — at the realised discordance this comparison could "
                "not have detected the effect the gate requires. A non-significant p here is "
                "'no power', not 'no effect'.")

    v = G.verdict(rows, th)
    out = {
        "_doc": "R4's verdict. Computed by `scmd.eval.cli s17-gate` from the payloads named in "
                "`inputs`; every row re-derives from them with no GPU and no Lean.",
        "measured_at": args.measured_at, "payloads_dir": str(d),
        "inputs": {k: (f"{k}.json" if v_ is not None else None) for k, v_ in pay.items()},
        "thresholds": {k: th[k] for k in (
            "deps_removed_ratio_max", "deps_removed_abs_pp_max", "mcnemar_p_max",
            "pass1_gap_pp_min", "novel_premises_gap_pp_min", "shuffle_identical_frac_min",
            "opaque_rel_drop_max", "n_theorems_min", "n_samples") if k in th},
        "rows": rows, "report_only": report, **v,
    }
    for name in G.REQUIRED_ROWS:
        r = rows.get(name)
        print(f"  {name:34s} {'ABSENT' if r is None else r['value']}", file=sys.stderr)
    print(f"\nVERDICT: {v['verdict'].upper()} — {v['why']}", file=sys.stderr)

    if args.write_measurements:
        p = Path(args.write_measurements)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"-> {p}", file=sys.stderr)

    if args.decide:
        # THE PRE-REGISTERED COMPARISON ROWS. `decide_comparison` REFUSES a rule that was never
        # declared and a rule declared after a run finished, which is the whole mechanism WR-71
        # found could not fire. A row that is `undecided` is left undecided rather than written as
        # `inconclusive`: they are different facts and the store's own docstring says so.
        if v["verdict"] == "undecided":
            print("NOT DECIDING: the verdict is `undecided` because required rows are absent. "
                  "An undecided gate is not an inconclusive one.", file=sys.stderr)
            return 1
        from scmd.common.paths import load_host_config as _lhc
        from scmd.train.metrics import MetricStore
        cfg = _lhc(args.host or None)
        store = MetricStore.open(cfg)
        mapping = {"r4_pass1_file": "gate.pass1_gap_pp",
                   "r4_pass1_novel_premises": "gate.novel_premises_gap_pp",
                   "r4_pass1_temporal": None}
        for name, row_key in mapping.items():
            if store.comparison(name) is None:
                print(f"  {name}: never declared — skipped", file=sys.stderr)
                continue
            ev = dict(rows.get(row_key) or {}) if row_key else {}
            ev["verdict_payload"] = str(args.write_measurements or "")
            try:
                got = store.decide_comparison(
                    name, "pass" if v["verdict"] == "pass" else "fail", evidence=ev)
                print(f"  {name}: {got['verdict']}", file=sys.stderr)
            except Exception as exc:                      # noqa: BLE001 — reported, never swallowed
                print(f"  {name}: REFUSED — {exc}", file=sys.stderr)
    return 0 if v["verdict"] in ("pass", "fail") else 1


def cmd_denoise_trace(args: argparse.Namespace) -> int:
    """A traced reverse trajectory over a few real targets, written as a JSON for the dashboard.

    A DIAGNOSTIC, NOT A GATE. It draws whatever it is pointed at, its `n` is a flag, and nothing it
    writes can satisfy a `required_measurement` — the artifact stamps host, checkpoint and sampler
    so a picture taken from it cannot be quoted as a rate. `[S16]`'s `pass1_probe_*` exists for the
    gated question and deliberately does not share this code path's freedoms.

    Lean is OPTIONAL and on by default, because "what did Lean say" was half the request. `--no-lean`
    drops the fourth panel and keeps the three trajectory views, which is the mode for a host with no
    REPL and for iterating on the rendering.
    """
    import time

    from scmd.data.splits import load_assignment
    from scmd.data.cli import _corpus_inputs  # noqa: PLC2701
    from scmd.eval.harness import PROBE, lean_verifier, specs_from_assembled
    from scmd.eval.smoke import contexts_for, load_eval_model, probe_targets
    from scmd.eval.trace import build_artifact, trace_batch
    from scmd.model.sample import ConfidenceSampler, SamplerConfig
    from scmd.train.run import RunSpec, ShardSource

    cfg = load_host_config(args.host or None)
    t0 = time.time()
    spec = RunSpec.load(Path(args.config))
    src = ShardSource.from_host(cfg, spec, device=args.device,
                                decode_contract=getattr(args, "decode_contract", ""))
    assignment = load_assignment(cfg.shard_root / spec.shard)
    rows = probe_targets(src.base.reader.decls, assignment, split=args.split, n=args.n,
                         seed=args.seed)
    names = [src.base.reader.decls[i] for i in rows]
    print(f"tracing {len(rows)} `{args.split}`-test targets at {args.draws} draw(s)",
          file=sys.stderr)

    model, ema, meta = load_eval_model(cfg, args.run, model_tier=spec.model_tier,
                                       device=args.device, step=args.step or None)
    arm = str(meta.config_resolved.get("arm", "scmd"))
    if arm != "scmd":
        raise SystemExit(
            f"run {args.run!r} is the {arm!r} arm. A denoising path is a property of the diffusion "
            "arm: `ArSampler` resolves position i at step i by construction, so the animation would "
            "be a left-to-right wipe and the heatmap a diagonal, both of them restating the "
            "sampler's definition rather than showing anything about the model.")
    # `PROBE.temperature` and NOT a `dataclasses.replace(PROBE, n=args.draws)`. Constructing a
    # protocol here is what the first version did, and `EvalProtocol.__post_init__` refused it at
    # `--draws 1`: pass@1 needs `n > k`, which is `[S14]`'s variance argument. It was right to
    # refuse. A trace is not a protocol — it draws one trajectory to be LOOKED at and estimates
    # nothing — so it borrows the campaign's temperature (a trajectory at a temperature the campaign
    # never uses is a trajectory of a model nobody runs) and none of its estimator machinery.
    temperature = PROBE.temperature if args.temperature < 0 else args.temperature
    sampler = ConfidenceSampler(SamplerConfig(steps=args.steps, temperature=temperature))
    tok = _tokenizer(spec.tokenizer)

    contexts: dict[str, Any] = {}
    paths = universe = None
    if not args.no_lean:
        paths, mathlib_root, universe = _lean_bits(cfg, getattr(args, "names", "") or "")
        _c, records, _d = _corpus_inputs(argparse.Namespace(host=cfg.name, records="", deps=""))
        contexts = contexts_for(names, records=records, mathlib_root=mathlib_root, sources=cfg.lean.sources)
        missing = [n for n in names if n not in contexts]
        if missing:
            raise SystemExit(f"{len(missing)} target(s) have no Lean context, e.g. {missing[:3]}")

    ds = src.base.epoch(0)
    assembled = [ds[i] for i in rows]
    batch = _collate(assembled, src.pad_id, args.device, src=src)
    specs = specs_from_assembled(assembled, contexts)

    def draw_all(verify: Any) -> list[Any]:
        out: list[Any] = []
        with ema.average_parameters(model):
            for d in range(args.draws):
                out.extend(trace_batch(model, batch, specs, assembled, sampler=sampler,
                                       tokenizer=tok, vocab_size=tok.vocab_size, draw=d,
                                       verify=verify))
                print(f"  draw {d + 1}/{args.draws} traced", file=sys.stderr)
        return out

    if args.no_lean:
        traces = draw_all(None)
    else:
        from scmd.lean.corpus import SessionCycler

        # `localise=True`, which the campaign cannot afford and this can: it costs one extra
        # elaboration per FAILING candidate, and a failing candidate is exactly what this page
        # exists to show. Without it Lean's line and column are dropped and panel 4 can only say
        # THAT the proof failed.
        with SessionCycler(paths, rss_gb=args.rss_gb) as cyc:
            def verify(source: str, spec_: Any) -> Any:
                cyc.fresh()
                return lean_verifier(session=cyc.session, cache=cyc.cache, universe=universe,
                                     localise=True)(source, spec_)

            traces = draw_all(verify)

    art = build_artifact(traces, meta={
        "run_id": args.run, "step": int(meta.step), "epoch": int(meta.epoch),
        "host": cfg.name, "arm": arm, "tier": spec.tier, "model_tier": spec.model_tier,
        "n_params": int(meta.n_params), "split": args.split, "seed": args.seed,
        "tokenizer": spec.tokenizer, "vocab_size": int(tok.vocab_size),
        "corpus_id": str(meta.config_resolved.get("corpus_id", "")),
        "ckpt_git_sha": str(meta.git_sha), "lean": not args.no_lean,
        "sampler": {"steps": args.steps, "temperature": temperature,
                    "exclude_pad_from_ranking": sampler.cfg.exclude_pad_from_ranking,
                    "draws": args.draws},
        "wall_s": round(time.time() - t0, 1)})

    out = (Path(args.out) if args.out
           else Path(cfg.data_root) / "data" / _STAGE_DIR["denoise"] / f"{args.run}.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(art, indent=1, sort_keys=False) + "\n", encoding="utf-8")
    ver = sum(1 for t in traces if (t.verdict or {}).get("verified"))
    acc = sum(t.token_acc for t in traces) / len(traces) if traces else 0.0
    print(f"{len(traces)} traces · mean token agreement {acc:.3f} · verified {ver}/{len(traces)}"
          f" -> {out}", file=sys.stderr)
    return 0


def _collate(assembled: Sequence[Any], pad_id: int, device: str,
             src: Any = None) -> dict[str, Any]:
    """`Assembled` -> the six keys `encode_batch` needs, on `device`.

    `torch_collate` and never `collate`: it promotes the shard's `int32` ids to `int64`, without
    which the forward pass runs and the loss dies — GAP-M5-009's actual manifestation.

    `src` is the `ShardSource` when the caller has one: its `dep_index`/`sig_index` (S30's
    channels, loaded exactly when the model tier declares them) ride into the batch here, so an
    eval of a channel model draws the same channels training did — `Scmd.encode` refuses the
    mismatch either way, and this is what makes the refusal never fire on a healthy run.
    """
    from scmd.data.dataset import torch_collate

    b = torch_collate(list(assembled), pad_id=pad_id,
                      dep_index=getattr(src, "dep_index", None),
                      sig_index=getattr(src, "sig_index", None),
                      vocab_size=getattr(src, "vocab_size", None))
    keep = ("target", "target_mask", "proof", "proof_mask", "premise", "premise_len",
            "premise_mask")
    out = {k: b[k].to(device) for k in keep}
    for ch in ("slot_adj", "slot_sig"):
        if ch in b:
            out[ch] = b[ch].to(device)
    return out


def _dump_candidates(path: str, res: Any, specs: Sequence[Any], assembled: Sequence[Any],
                     tokenizer: Any, *, vocab_size: int, first: bool) -> None:
    """Append one chunk's candidate rows to a JSONL, flushed before returning.

    APPENDED PER CHUNK RATHER THAN WRITTEN ONCE AT THE END, because the run that produces this is
    hours long on a host documented to reboot under sustained load, and a diagnostic that only
    exists if the process reaches its last line is a diagnostic that is lost exactly when the run
    was interesting. `first` truncates, so a re-run does not silently concatenate two draws into
    one file — the same failure `pass1_payload_append_once` refuses one artifact along, in the one
    shape where refusing outright would be wrong (this file is rebuilt by design).
    """
    from scmd.eval.smoke import candidate_rows

    rows = candidate_rows(res, specs, assembled, tokenizer, vocab_size=vocab_size)
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w" if first else "a", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
        fh.flush()


def _tokenizer(artifact: str) -> Any:
    from scmd.tok.hf import LeanTokenizer

    return LeanTokenizer.from_artifact(artifact)


def cmd_data_path(args: argparse.Namespace) -> int:
    """Where a pass writes. The `Makefile` asks this instead of spelling a directory (WR-21).

    The same convention `scmd.data.cli data-path` follows, and for the same reason: a path written
    twice is a path that can differ, and the way it differs is that a report is emitted with no
    measurements and renders INCOMPLETE for a reason nobody can see from the output.
    """
    cfg = load_host_config(args.host or None)
    out = Path(cfg.data_root) / "data" / _STAGE_DIR[args.stage]
    print(out / args.file if args.file else out)
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="python -m scmd.eval.cli", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="")
    sub = ap.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("s14-gate", help="[S14]: the estimator against brute force, AFP/tau exact")
    g.add_argument("--n-max", type=int, default=12, help="exhaustive enumeration bound")
    g.add_argument("--fixture", default="", help=f"path to {FIXTURE}")
    g.add_argument("--out", default="")
    g.set_defaults(func=cmd_s14_gate)

    s15 = sub.add_parser("s15-gate", help="[S15]: the CPU rows; --with-lean adds the oracle")
    s15.add_argument("--gold", default="", help=f"path to {GOLD_FIXTURE}")
    s15.add_argument("--n", type=int, default=200, help="oracle targets (--with-lean only)")
    s15.add_argument("--arm-n", type=int, default=4, help="samples per target in the arm probe")
    s15.add_argument("--seed", type=int, default=0)
    s15.add_argument("--store", default="", help="an existing metrics.sqlite3 to count pass@k rows")
    s15.add_argument("--rss-gb", type=float, default=6.0, help="SessionCycler recycle threshold")
    s15.add_argument("--with-lean", action="store_true",
                     help="spawn a REPL and take eval.gold_oracle_pass1 / corrupted_gold_pass1 / "
                          "eval.verify_per_s")
    s15.add_argument("--workers", type=int, default=8,
                     help="ReplPool sessions for eval.verify_per_s. 8, not the corpus pass's "
                          "16: a verification worker retains its elaborated environments "
                          "(anonymous, unshared) where a corpus worker is dominated by shared "
                          "oleans — 16 here OOMed node1 on 2026-08-03")
    s15.add_argument("--candidates-per-target", type=int, default=32,
                     help="per-target candidate batch the header cache amortises over; §9 runs "
                          "~320, so the default can only understate the campaign's rate")
    s15.add_argument("--out", default="")
    s15.set_defaults(func=cmd_s15_gate)

    s23 = sub.add_parser("s23-gate",
                         help="[S23]: the parity battery + policy shape; --with-lean adds the "
                              "reward-agreement row")
    s23.add_argument("--gold", default="", help=f"path to {GOLD_FIXTURE}")
    s23.add_argument("--n", type=int, default=200, help="agreement targets (--with-lean only)")
    s23.add_argument("--battery", default="",
                     help="override the committed parity-battery fixture (tests only)")
    s23.add_argument("--with-lean", action="store_true",
                     help="spawn a REPL pool and take rl.reward_oracle_agreement — the M9 "
                          "adapter over gold + ids-corrupted candidates in each target's true "
                          "prefix environment")
    s23.add_argument("--workers", type=int, default=8,
                     help="ReplPool sessions. 8, not 16 — a verification worker retains its "
                          "elaborated environments; 16 OOMed node1 on 2026-08-03 and 8 measured "
                          "2x faster")
    s23.add_argument("--out", default="")
    s23.set_defaults(func=cmd_s23_gate)

    s24 = sub.add_parser("s24-gate",
                         help="[S24]: the paired pass@32 delta with its CI, from two verdict "
                              "dumps, plus the finetune's wall clock. No Lean, no GPU")
    s24.add_argument("--before", required=True, nargs="+",
                     help="verdict JSONL(s) for the SHIPPED sampler on the pinned targets")
    s24.add_argument("--after", required=True, nargs="+",
                     help="verdict JSONL(s) for the same targets under the trained policy")
    s24.add_argument("--summary", default="",
                     help="rl_finetune.py's finetune-<trainer>-summary.json — carries "
                          "run.rl_wall_hours and the run's shape")
    s24.add_argument("--ambient", default="",
                     help="ambient_baseline.py's per-target JSONL, for GAP-M7-007's "
                          "reachable/hard decomposition. Omitting it drops the strata from the "
                          "row's source string rather than inventing one")
    s24.add_argument("--k", type=int, default=32,
                     help="the headline k. The estimator refuses n <= k, so each arm must have "
                          "drawn strictly more than this")
    s24.add_argument("--seed", type=int, default=0, help="the paired bootstrap's seed")
    s24.add_argument("--out", default="")
    s24.set_defaults(func=cmd_s24_gate)

    orc = sub.add_parser("oracle", help="[S15]'s do_not_proceed_if: the gold-proof oracle. Needs Lean")
    orc.add_argument("--n", type=int, default=200)
    orc.add_argument("--gold", default="", help=f"path to {GOLD_FIXTURE}")
    orc.add_argument("--names", default="",
                     help="the ambient name table `A` for admissibility (default: this host's "
                          "<data_root>/lean/env_names_v1.tsv — the v4.31 mathlib table, WRONG for "
                          "a v5/FLT row; pass the table you mean)")
    orc.add_argument("--rss-gb", type=float, default=6.0)
    orc.add_argument("--corrupt", action="store_true",
                     help="the negative half: the same proofs made wrong, which must score 0.000")
    orc.set_defaults(func=cmd_oracle)

    p1 = sub.add_parser("s16-pass1",
                        help="[S16].run.pass1_nonzero: sample a checkpoint, verify in Lean. node1")
    p1.add_argument("--run", required=True, help="the run id whose newest checkpoint is sampled")
    p1.add_argument("--config", default="configs/pilot40m.toml",
                    help="the config the run was launched with — the eval must assemble examples "
                         "exactly as the training did")
    p1.add_argument("--names-from", default="",
                    help="a committed JSON/JSONL of target names; pins the draw (the gold-oracle "
                         "lesson). Without it the draw is seeded and RECORDED in the output")
    p1.add_argument("--train-control", action="store_true",
                    help="[S16].pass1_train_control_report_only: the SAME probe over TRAIN-side "
                         "targets the model has seen ~20 times. Non-zero here with zero on the test "
                         "side is a generalisation reading; zero on both is a capability reading, "
                         "and the two have opposite remedies")
    p1.add_argument("--gold-control", action="store_true",
                    help="substitute the GOLD proof block for the sampler's output, leaving every "
                         "other element of the path identical. A pass@1 below 1.0 here is a defect "
                         "in the harness rather than in the checkpoint — the control that makes a "
                         "measured zero interpretable. Writes `pass1-gold-control.json`")
    p1.add_argument("--draws", type=int, default=0,
                    help="override `[S16].pass1_probe_draws` for a DIAGNOSTIC. pass@k needs n > k, "
                         "so a per-target pass@16 curve needs n = 16 and the pre-registered 4 "
                         "cannot support it. Stamps the output the same way --plumbing does, "
                         "because `n` is read from the gate precisely so a zero cannot be widened "
                         "away")
    p1.add_argument("--plumbing", type=int, default=0,
                    help="run the whole path on N targets to prove the wiring. Stamps the output so "
                         "`s16_measurements` refuses to read it as the gated row")
    p1.add_argument("--device", default="cuda")
    p1.add_argument("--rss-gb", type=float, default=6.0)
    p1.add_argument("--out", default="", help="where to write pass1.json")
    p1.add_argument("--sampler-variant", default="",
                    help="a key of `scmd.eval.variants.VARIANTS`, quoted BY NAME from the Stage-1 "
                         "screen so the two stages cannot drift. Stamps the payload: the sampler "
                         "rule is what the gate compares, so choosing one is choosing a result")
    p1.add_argument("--temperature", type=float, default=None,
                    help="override the protocol's draw temperature. Stamps the payload — 0.7 is a "
                         "pre-registered protocol constant and has never been swept")
    p1.add_argument("--draw-seed", type=int, default=None,
                    help="override `spec.seed` for the draw stream only. Stamps the payload; the "
                         "seed rides in the artifact either way (GAP-M7-005)")
    p1.add_argument("--at-step", type=int, default=0,
                    help="score a NAMED checkpoint instead of the newest. 0 = newest, which is what "
                         "a gate wants: choosing a step is choosing a result. Use it for the "
                         "best-epoch arm `plan/P8-gate/objective.md` requires reported BESIDE the "
                         "matched-schedule one. Stamps the payload so it cannot become the gated row")
    p1.add_argument("--dump-candidates", default="",
                    help="also write a JSONL with ONE ROW PER CANDIDATE, carrying the rendered "
                         "proof source, the ids, the full verdict and the gold proof beside it. "
                         "`failures` in the payload keeps 64 rows, drops the source and skips every "
                         "VERIFIED candidate, so a pass@1's successes are otherwise never looked "
                         "at. Diagnostic: the gated payload is unchanged whether or not this is set")
    p1.add_argument("--decode-contract", default="", choices=("", "shard-vocab", "run-config"),
                  help="GAP-RUNS-016: acknowledge a deliberate model/shard vocabulary mismatch; see `ShardSource.check_contract`. Refused otherwise.")
    p1.set_defaults(func=cmd_s16_pass1)

    p17 = sub.add_parser("s17-pass1",
                         help="[S17]: R4's scoring pass — one arm, one split, one optional "
                              "ablation, at the pre-registered 1,000 x 64. Needs Lean and a GPU")
    p17.add_argument("--run", required=True)
    p17.add_argument("--config", required=True)
    p17.add_argument("--arm", default="", choices=("", "scmd", "ar"),
                     help="the arm you BELIEVE you are scoring. Checked against the checkpoint's "
                          "own `arm` and refused on mismatch; it cannot change what the model is")
    p17.add_argument("--names-from", required=True,
                     help="REQUIRED. R4 pairs by target, so both arms must read one pinned file")
    p17.add_argument("--split", default="file",
                     choices=("file", "temporal", "novel_premises"))
    p17.add_argument("--ablation", default="",
                     choices=("", "deps_removed", "base_shuffled", "opaque_names", "gold_only"),
                     help="applied to every assembled example before collation. `deps_removed` is "
                          "R1's control and is constructed with acknowledged=True here")
    p17.add_argument("--draws", type=int, default=0,
                     help="override `[S17].n_samples` for a DIAGNOSTIC. Stamps the payload")
    p17.add_argument("--subset", action="store_true",
                     help="permit fewer than `n_theorems_min` targets. Stamps the payload")
    p17.add_argument("--sample-only", action="store_true",
                     help="skip verification and write only the candidate dump, for the pooled "
                          "three-stage path. Inline verification is 196x slower than "
                          "`verify_pool` at this geometry — 39 h/job against ~2.3 h split")
    p17.add_argument("--paired-draws", action="store_true",
                     help="dispatch to `s17-shuffle`: gate.shuffle_identical_frac rather than a "
                          "pass@1. The R4 queue was pre-registered against this entry point at "
                          "`fe4d955`, so the flag is kept even though the measurement has its own "
                          "subcommand")
    p17.add_argument("--at-step", type=int, default=0)
    p17.add_argument("--draw-seed", type=int, default=None)
    p17.add_argument("--device", default="cuda")
    p17.add_argument("--rss-gb", type=float, default=6.0)
    p17.add_argument("--host", default="")
    p17.add_argument("--out", required=True)
    p17.add_argument("--dump-candidates", default="")
    p17.add_argument("--decode-contract", default="", choices=("", "shard-vocab", "run-config"),
                   help="GAP-RUNS-016: acknowledge a deliberate model/shard vocabulary mismatch; see `ShardSource.check_contract`. Refused otherwise.")
    p17.set_defaults(func=cmd_s17_pass1)

    sc17 = sub.add_parser("s17-score",
                          help="[S17]: assemble a pass@1 payload from a candidate dump and pooled "
                               "verdict shards. No GPU, no Lean, seconds")
    sc17.add_argument("--candidates", required=True, nargs="+",
                      help="one or more candidate dumps, CONCATENATED IN THE ORDER GIVEN. Several "
                           "exist when a sampling job was split across timeouts: the cross-arm "
                           "pairing is positional, so the argv order must be the pinned "
                           "`--names-from` order and this command does not re-sort it")
    sc17.add_argument("--verdicts", required=True, nargs="+")
    sc17.add_argument("--run", default="")
    sc17.add_argument("--arm", default="", choices=("", "scmd", "ar"))
    sc17.add_argument("--split", default="file",
                      choices=("file", "temporal", "novel_premises"))
    sc17.add_argument("--ablation", default="")
    sc17.add_argument("--subset", action="store_true",
                      help="permit fewer than `n_theorems_min` assembled targets. Stamps the "
                           "payload, which `s17-gate` reads")
    sc17.add_argument("--measured-at", default="")
    sc17.add_argument("--out", required=True)
    sc17.set_defaults(func=cmd_s17_score)

    psh = sub.add_parser("s17-shuffle",
                         help="[S17]: gate.shuffle_identical_frac — paired greedy draws under two "
                              "BASE orderings, compared as rendered text. No Lean")
    psh.add_argument("--run", required=True)
    psh.add_argument("--config", required=True)
    psh.add_argument("--names-from", required=True)
    psh.add_argument("--split", default="file", choices=("file", "temporal", "novel_premises"))
    psh.add_argument("--at-step", type=int, default=0)
    psh.add_argument("--device", default="cuda")
    psh.add_argument("--host", default="")
    psh.add_argument("--out", required=True)
    psh.add_argument("--decode-contract", default="", choices=("", "shard-vocab", "run-config"),
                   help="GAP-RUNS-016: acknowledge a deliberate model/shard vocabulary mismatch; see `ShardSource.check_contract`. Refused otherwise.")
    psh.set_defaults(func=cmd_s17_shuffle)

    g17 = sub.add_parser("s17-gate",
                         help="[S17]: R4's verdict — the six gate.* rows from the payloads. "
                              "No GPU, no Lean, seconds")
    g17.add_argument("--payloads-dir", required=True)
    g17.add_argument("--write-measurements", default="")
    g17.add_argument("--decide", action="store_true",
                     help="write the three pre-registered r4_pass1_* verdicts. Refused for a rule "
                          "that was never declared, and skipped entirely when the gate is "
                          "`undecided` — which is not the same fact as `inconclusive`")
    g17.add_argument("--measured-at", default="")
    g17.add_argument("--host", default="")
    g17.set_defaults(func=cmd_s17_gate)

    dt = sub.add_parser("denoise-trace",
                        help="a traced reverse trajectory over a few real targets -> a JSON the "
                             "dashboard renders. A diagnostic; never a measurement")
    dt.add_argument("--run", required=True, help="the run id to sample")
    dt.add_argument("--config", default="configs/pilot40m.toml",
                    help="the config the run was launched with — the trace must assemble examples "
                         "exactly as the training did")
    dt.add_argument("--step", type=int, default=0,
                    help="checkpoint step; 0 takes the newest valid one. Naming it is how two "
                         "trajectories from the same run become comparable")
    dt.add_argument("--n", type=int, default=8,
                    help="targets to trace. Small on purpose — a heatmap of 200 rows is a texture")
    dt.add_argument("--draws", type=int, default=1, help="trajectories per target")
    dt.add_argument("--steps", type=int, default=32, help="denoising steps (§6's 32-64)")
    dt.add_argument("--temperature", type=float, default=-1.0,
                    help="sampling temperature; the default is the probe protocol's 0.7. 0.0 is "
                         "greedy, which is legitimate HERE (one trajectory to look at) and is what "
                         "`EvalProtocol` refuses above n=1 for a pass@k")
    dt.add_argument("--split", default="file", choices=("file", "temporal", "novel_premises"))
    dt.add_argument("--seed", type=int, default=0, help="the target draw; recorded in the artifact")
    dt.add_argument("--device", default="cuda")
    dt.add_argument("--rss-gb", type=float, default=6.0)
    dt.add_argument("--no-lean", action="store_true",
                    help="skip verification. The three trajectory views are unaffected; only the "
                         "Lean panel needs a REPL")
    dt.add_argument("--out", default="", help="where to write the trace JSON")
    dt.add_argument("--decode-contract", default="", choices=("", "shard-vocab", "run-config"),
                  help="GAP-RUNS-016: acknowledge a deliberate model/shard vocabulary mismatch; see `ShardSource.check_contract`. Refused otherwise.")
    dt.set_defaults(func=cmd_denoise_trace)

    # corpus v5e, `[S43f]`: population, draw, verify, floor, pointer emission, score.
    from scmd.eval.v5e_cli import register as _register_v5e
    _register_v5e(sub)
    # V6 (WP-F): the in-loop held-out evaluator run offline over a run's checkpoints.
    from scmd.eval.inloop_cli import register as _register_inloop
    _register_inloop(sub)

    dp = sub.add_parser("data-path", help="resolve the pass directory (the Makefile uses this)")
    dp.add_argument("--file", default="")
    dp.add_argument("--stage", default="S14", choices=sorted(_STAGE_DIR),
                    help="which stage's pass directory. Defaults to S14 so the existing "
                         "`report-S14` recipe keeps meaning what it meant")
    dp.set_defaults(func=cmd_data_path)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
