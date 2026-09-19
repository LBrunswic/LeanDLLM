#!/usr/bin/env python3
"""The reducer that JOINS the analysis passes this project already has — and nothing more.

    python tools/measure/failure_atlas.py \
        --arm headline=/data/scmd/data/s38_v1/headline-h600 \
        --arm gold_only=/data/scmd/data/s38_v1/gold_only-h600 \
        --out /data/scmd/data/s38_v1/atlas

**NOT A GATED MEASUREMENT.** It satisfies no `required_measurement`, sets no threshold, opens no
card and spawns no Lean. It reads two JSONL files per arm — the draws (`screen-scmd-<variant>.jsonl`)
and the verdicts (`verdicts.jsonl`) — and writes a table.

WHY A REDUCER RATHER THAN A NEW MEASUREMENT. Everything it needs already exists and is already
pre-registered: `failure_taxonomy.classify` is P0-P8's decision list, fixed before the counts did;
`s18.verdict_counts` is the deduplicating join; `s18.stratum_pass_at_k` is the estimator. What has
never existed is the JOIN ACROSS ARMS — "which targets did arm X solve that arm Y did not, and what
did Y emit where it failed" — and every round so far has reported scores with no answer to it. So
this file classifies nothing itself and estimates nothing itself. It imports both.

THE ONE THING IT DOES DECIDE, stated because it is a choice. A target has a bucket per DRAW, not
per target, and a target with 64 draws usually has several. The per-target bucket reported here is
the MODE over that target's own failing draws, with the full histogram kept beside it — a mode alone
would hide a target that fails three different ways, which is exactly the case worth looking at.
Draws that VERIFIED are excluded from the mode: a verified proof's bucket is not a failure mode.

AND ONE IT REFUSES. It will not compare two arms whose draw counts differ for a target, unless
`--allow-unequal-draws` is passed. Two arms with different n are two different estimators of
ever-solved, and the difference reads as an effect.
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from scmd.report.s18 import KEY_VARIANT, stratum_pass_at_k, verdict_counts  # noqa: E402
from tools.measure.failure_taxonomy import BUCKETS, classify  # noqa: E402

#: How many (decl, emitted source) examples to keep per cross-arm cell. Enough to read, few enough
#: that the artifact stays a table rather than a dump of 24,000 proofs.
N_EXAMPLES: int = 4


def load_arm(d: Path, *, variant: str) -> dict[str, Any]:
    """One arm's draws and verdicts, joined on `(decl, draw)`."""
    screens = sorted(d.glob("screen-*.jsonl"))
    verds = d / "verdicts.jsonl"
    if not screens:
        raise SystemExit(f"failure_atlas: no `screen-*.jsonl` under {d}")
    if not verds.is_file():
        raise SystemExit(f"failure_atlas: no verdicts at {verds}; the atlas joins DRAWS to "
                         f"VERDICTS and half of it is not a table, it is a guess")
    draws: dict[tuple[str, int], dict[str, Any]] = {}
    for p in screens:
        for ln in p.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            if str(r.get("variant", variant)) != variant:
                continue
            draws[(str(r["decl"]), int(r["draw"]))] = r
    by_variant, conflicts = verdict_counts([verds])
    return {"dir": str(d), "draws": draws, "verified": by_variant.get(variant, {}),
            "conflicts": int(conflicts.get(variant, 0))}


def per_target(arm: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """`decl -> {ever, n_draws, n_verified, buckets, modal_bucket}` over that target's FAILING draws."""
    ver = arm["verified"]
    fail_buckets: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for (decl, draw), row in arm["draws"].items():
        seq = ver.get(decl)
        ok = bool(seq[draw]) if (seq and draw < len(seq)) else False
        if not ok:
            fail_buckets[decl][classify(row)] += 1
    out: dict[str, dict[str, Any]] = {}
    for decl, seq in ver.items():
        b = fail_buckets.get(decl, collections.Counter())
        out[decl] = {"ever": any(seq), "n_draws": len(seq), "n_verified": sum(1 for x in seq if x),
                     "buckets": dict(b), "modal_bucket": (b.most_common(1)[0][0] if b else None)}
    return out


def _example(arm: dict[str, Any], decl: str) -> dict[str, Any] | None:
    """One failing draw of this target, rendered beside its gold. The FIRST failing draw, not the
    worst or the shortest: any selection rule over failures is a claim about which failure is
    representative, and this file is not entitled to make one."""
    for draw in sorted(d for (n, d) in arm["draws"] if n == decl):
        seq = arm["verified"].get(decl)
        if seq and draw < len(seq) and seq[draw]:
            continue
        r = arm["draws"][(decl, draw)]
        return {"draw": draw, "bucket": classify(r), "emitted": str(r.get("source") or "")[:600],
                "gold": str(r.get("gold_proof") or "")[:600],
                "errors": [str(e)[:200] for e in (r.get("errors") or ())][:3],
                "n_base": len(r.get("base_names") or ()), "n_ptr": int(r.get("n_ptr") or 0)}
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--arm", action="append", required=True, metavar="LABEL=DIR",
                    help="repeatable; the campaign out-dirs to join")
    ap.add_argument("--variant", default=KEY_VARIANT)
    ap.add_argument("--k", type=int, default=32, help="k for the pass@k column")
    ap.add_argument("--populations", default=str(REPO / "tests/fixtures/eval_populations.json"))
    ap.add_argument("--population", default="heldout600")
    ap.add_argument("--ambient", default="",
                    help="the ambient summary whose `reachable_decls` splits the population; "
                         "without it every target is reported in one stratum and the tables say so")
    ap.add_argument("--allow-unequal-draws", action="store_true")
    ap.add_argument("--out", required=True, help="directory; writes atlas.json and atlas.md")
    a = ap.parse_args()

    arms: dict[str, dict[str, Any]] = {}
    for spec in a.arm:
        label, _, d = spec.partition("=")
        arms[label] = load_arm(Path(d), variant=a.variant)
    pops = json.loads(Path(a.populations).read_text(encoding="utf-8"))["populations"]
    names = list(pops[a.population]["names"])
    reach = set(json.loads(Path(a.ambient).read_text(encoding="utf-8"))["reachable_decls"]
                ) if a.ambient else set()
    strata = {"ambient": [n for n in names if n in reach],
              "complement": [n for n in names if n not in reach]}
    if not a.ambient:
        strata = {"all": names}

    tables = {label: per_target(arm) for label, arm in arms.items()}

    # the draw-count refusal, before anything is compared
    if not a.allow_unequal_draws and len(arms) > 1:
        bad = []
        for decl in names:
            ns = {lab: t[decl]["n_draws"] for lab, t in tables.items() if decl in t}
            if len(set(ns.values())) > 1:
                bad.append((decl, ns))
        if bad:
            raise SystemExit(
                f"failure_atlas: {len(bad)} target(s) carry different draw counts across arms, "
                f"e.g. {bad[:3]}. Two arms with different n are two different estimators of "
                f"ever-solved and the difference reads as an effect. Pass "
                f"--allow-unequal-draws only if you mean it.")

    out: dict[str, Any] = {"not_a_measurement": (
        "failure_atlas joins existing passes; it satisfies no required_measurement, sets no "
        "threshold, and no number here may be quoted as an [m] figure"),
        "variant": a.variant, "k": a.k, "population": a.population,
        "population_sha": pops[a.population].get("population_sha"),
        "ambient_source": a.ambient or None,
        "strata_sizes": {k: len(v) for k, v in strata.items()},
        "arms": {}, "cross": {}, "bucket_names": dict(BUCKETS)}

    for label, t in tables.items():
        per_stratum = {}
        for sk, members in strata.items():
            s = stratum_pass_at_k(arms[label]["verified"], members, a.k)
            hist: collections.Counter = collections.Counter()
            for n in members:
                if n in t:
                    hist.update(t[n]["buckets"])
            per_stratum[sk] = {
                "pass_at_k": (round(s["pass_at_k"], 6) if s else None),
                "ever_solved": (s["ever_solved"] if s else None),
                "n_targets": (s["n_targets"] if s else 0),
                "failing_draws_by_bucket": {b: hist.get(b, 0) for b, _ in BUCKETS},
                "targets_by_modal_bucket": dict(collections.Counter(
                    t[n]["modal_bucket"] for n in members if n in t and t[n]["modal_bucket"])),
            }
        out["arms"][label] = {"dir": arms[label]["dir"],
                              "verdict_conflicts": arms[label]["conflicts"],
                              "by_stratum": per_stratum}

    labels = sorted(arms)
    for x in labels:
        for y in labels:
            if x == y:
                continue
            only = [n for n in names
                    if tables[x].get(n, {}).get("ever") and not tables[y].get(n, {}).get("ever")]
            cell = {"n": len(only), "decls": only,
                    "loser_modal_buckets": dict(collections.Counter(
                        tables[y][n]["modal_bucket"] for n in only
                        if n in tables[y] and tables[y][n]["modal_bucket"])),
                    "examples": []}
            for n in only[:N_EXAMPLES]:
                ex = _example(arms[y], n)
                if ex:
                    cell["examples"].append({"decl": n, "loser": y, "winner": x, **ex})
            out["cross"][f"{x}_not_{y}"] = cell

    d = Path(a.out)
    d.mkdir(parents=True, exist_ok=True)
    (d / "atlas.json").write_text(json.dumps(out, indent=2, sort_keys=True) + "\n",
                                  encoding="utf-8")

    lines = [f"# failure atlas — {a.population} ({out['population_sha']}), variant {a.variant}", "",
             "NOT A MEASUREMENT. Joins existing passes; sets no threshold and satisfies no gate.",
             ""]
    for sk in strata:
        lines += [f"## stratum `{sk}` — {len(strata[sk])} targets", "",
                  "| arm | pass@%d | ever | %s |" % (a.k, " | ".join(b for b, _ in BUCKETS)),
                  "|---|---:|---:|" + "---:|" * len(BUCKETS)]
        for label in labels:
            s = out["arms"][label]["by_stratum"][sk]
            cells = " | ".join(str(s["failing_draws_by_bucket"][b]) for b, _ in BUCKETS)
            lines.append(f"| {label} | {s['pass_at_k']} | {s['ever_solved']} | {cells} |")
        lines.append("")
    lines += ["## cross-arm — solved by one and not the other", "",
              "| winner | loser | n | the loser's modal buckets on those targets |",
              "|---|---|---:|---|"]
    for key, cell in sorted(out["cross"].items()):
        x, _, y = key.partition("_not_")
        lines.append(f"| {x} | {y} | {cell['n']} | {cell['loser_modal_buckets'] or '—'} |")
    (d / "atlas.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {d / 'atlas.json'} and {d / 'atlas.md'}")
    for key, cell in sorted(out["cross"].items()):
        print(f"  {key:34s} n={cell['n']:4d}  loser buckets {cell['loser_modal_buckets']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
