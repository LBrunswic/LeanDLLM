"""M7's measurement passes. `[S14]`'s three required rows, and nothing that needs a GPU.

    python -m scmd.eval.cli s14-gate            # passk.bruteforce_agree, afp/tau.fixture_exact

WHY S14 HAS A PASS AT ALL, WHEN ITS TESTS ALREADY ASSERT THE SAME THINGS
───────────────────────────────────────────────────────────────────────
`gates.toml` declares `required_measurements` per stage and `tools/scoreboard.py` refuses `green`
without them, so a stage's headline figures have to arrive as measurement ROWS and not only as
green tests. The two are not redundant: a test says a property held, a row says what the number
WAS, and the report is what a later reader audits. `bruteforce_agree = 1.0` is worth nothing as a
sentence and everything as a row that names 638 triples.

Unlike every other measurement pass in this repo, this one reads no `$data_root` artifact and
spawns no Lean. S14 is arithmetic: exhaustive enumeration up to `n = 12`, and six hand-derived
decoding orders committed at `tests/fixtures/decode_orders.json`. That is why `[S14]` requires only
`unit, cpu` — and why its figures are host-independent in a way no other stage's are.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

from scmd.common.paths import load_host_config, repo_root

FIXTURE = "decode_orders.json"
#: Under `$data_root/data/`. One definition, resolved through `data-path` — the WR-21 lesson.
S14_DIR = "s14_v1"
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

    out_dir = Path(args.out) if args.out else Path(cfg.data_root) / "data" / S14_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "measurements.json").write_text(json.dumps(ms, indent=2, sort_keys=True) + "\n",
                                               encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(
        json.dumps({"measurements": ms, "detail": detail}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'}", file=sys.stderr)
    return 1 if any(m["verdict"] == "fail" for m in ms) else 0


def cmd_data_path(args: argparse.Namespace) -> int:
    """Where the S14 pass writes. The `Makefile` asks this instead of spelling a directory (WR-21).

    The same convention `scmd.data.cli data-path` follows, and for the same reason: a path written
    twice is a path that can differ, and the way it differs is that a report is emitted with no
    measurements and renders INCOMPLETE for a reason nobody can see from the output.
    """
    cfg = load_host_config(args.host or None)
    out = Path(cfg.data_root) / "data" / S14_DIR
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

    dp = sub.add_parser("data-path", help="resolve the pass directory (the Makefile uses this)")
    dp.add_argument("--file", default="")
    dp.set_defaults(func=cmd_data_path)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
