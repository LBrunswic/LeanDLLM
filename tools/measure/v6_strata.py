"""X-087 (ii) and (iii): pass@32 by GOLD-LENGTH BIN and on the FOUNDATION STRATUM, from a scored
v6 campaign. No Lean, no GPU. POST-HOC TABLES, NOT DECISION ROWS: nothing gated reads this file's
output, and no verdict is drawn from it (the deck: the length bins are A4's and A2's READ, reported
beside the headline; a pre-registered decision on a bin would need its own stanza key).

Inputs:
  * `--per-target` — `v5e-score`'s `score/<slice>/per_target.jsonl`: per target `floor` and one
    `[n, c]` column per job (`<arm>.seed<s>.e<epoch>`, an ablated job `<arm>+<ablation>.…`);
  * `--view` — the view the campaign drew on (`scmd-view/2`): the GOLD proof's token length is the
    stored proof stream's length (`examples/proof`; every hole becomes exactly one id at assembly —
    a pointer, a core token, an index or `⟨self⟩` — so this is the assembled gold length before
    `<eos>`, the quantity the v5e post-mortem's 1–8 / 9–16 / 17+ table binned), and the gold-CITED
    constants are the write set `examples/w` plus the proof's holes (`examples/proof_holes`), the
    target itself excluded, resolved through `consts.jsonl`;
  * `--ambient` (optional) — a core list (`scmd-view-core/1`, e.g. `config/views/cores/ambient500.json`
    once the v6 recipe writes it), matched by `decl_uid` (name when a uid is absent).

Strata. (ii) BINS 1–8, 9–16, 17+ gold tokens. (iii) FOUNDATION: a target whose gold cites a
constant whose module root is `Init` or `Std`, or an ambient-core constant; its complement is the
rest. Every table is over the floor's COMPLEMENT (the targets `per_target.jsonl` marks `floor:
false`), as the headline is.

Statistics: per column and stratum, the mean pass@32 (Codex's unbiased estimator; a target with
n <= 32 draws is COUNTED as `n_short` and left out of that column, never silently scored); per
non-control column, the PAIRED mean difference against `--control` over the stratum's targets both
columns score, with the target-bootstrap percentile interval (`v5e_score.bootstrap_ci`: 10,000
resamples, seed 20261004, 95%) — the resampler the decision rule uses, read here as description.

Example:
    python tools/measure/v6_strata.py --per-target <camp>/score/mathlib/per_target.jsonl \\
        --view /data/scmd/shards/corpus_v6b_ml_view --control a0.seed1.e30 \\
        --ambient config/views/cores/ambient500.json --out <camp>/score/mathlib/strata.json
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Mapping, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

BINS: tuple[tuple[str, int, int | None], ...] = (("1-8", 1, 8), ("9-16", 9, 16), ("17+", 17, None))
FOUNDATION_ROOTS = ("Init", "Std")
K = 32
RESAMPLES, SEED, CI = 10000, 20261004, 0.95


def bin_of(n_tokens: int) -> str:
    for name, lo, hi in BINS:
        if n_tokens >= lo and (hi is None or n_tokens <= hi):
            return name
    return "0"                                    # an empty gold proof: its own bin, never pooled


def view_gold(view_dir: str | Path, *, ambient: str | Path | None = None) -> dict[str, dict[str, Any]]:
    """`key -> {gold_len, bin, cites_init_std, cites_ambient, foundation}` for every view row, keyed
    as the population is (`consts.jsonl` name, `name@module` where two rows share a name)."""
    from scmd.data.view.shard2 import Shard2

    shard = Shard2(view_dir)
    consts = shard.consts
    amb_uid: set[str] = set()
    amb_name: set[str] = set()
    if ambient:
        doc = json.loads(Path(ambient).read_text("utf-8"))
        for e in doc.get("constants") or ():
            (amb_uid.add(str(e["decl_uid"])) if e.get("decl_uid") else amb_name.add(str(e["name"])))
    names = [str(consts[int(c)]["name"]) for c in shard.const.tolist()]
    dup = Counter(names)
    out: dict[str, dict[str, Any]] = {}
    for i, c in enumerate(shard.const.tolist()):
        k = consts[int(c)]
        key = names[i] if dup[names[i]] == 1 else f"{names[i]}@{k['module']}"
        cited = ({int(x) for x in shard.ex("w", i)} | {int(x) for x in shard.ex("proof_holes", i)}) - {int(c)}
        init_std = amb = False
        for x in cited:
            e = consts.get(int(x)) or {}
            root = str(e.get("module", "")).split(".", 1)[0]
            init_std = init_std or root in FOUNDATION_ROOTS
            amb = amb or (str(e.get("uid") or "") in amb_uid) or (str(e.get("name", "")) in amb_name)
        n = len(shard.ex("proof", i))
        out[key] = {"gold_len": n, "bin": bin_of(n), "cites_init_std": init_std, "cites_ambient": amb,
                    "foundation": init_std or amb, "n_cited": len(cited)}
    return out


def read_per_target(path: str | Path) -> list[dict[str, Any]]:
    return [json.loads(ln) for ln in Path(path).read_text("utf-8").splitlines() if ln.strip()]


def stratum_table(per: Sequence[Mapping[str, Any]], columns: Sequence[str], control: str | None,
                  members: Mapping[str, Sequence[str]]) -> dict[str, Any]:
    """`stratum -> {n_targets, columns: {col: {pass32, n_scored, n_short, ever_solved}},
    paired: {col: {mean, ci, n}}}` over the given target memberships."""
    from scmd.eval.passk import pass_at_k
    from scmd.eval.v5e_score import bootstrap_ci

    by = {str(r["target"]): r for r in per}
    out: dict[str, Any] = {}
    for st, targets in members.items():
        row: dict[str, Any] = {"n_targets": len(targets), "columns": {}, "paired": {}}
        val: dict[str, dict[str, float]] = {}
        for col in columns:
            v: dict[str, float] = {}
            short = solved = 0
            for t in targets:
                nc = by[t].get(col)
                if nc is None:
                    continue
                n, c = int(nc[0]), int(nc[1])
                if n <= K:
                    short += 1
                    continue
                v[t] = pass_at_k(n, c, K)
                solved += c > 0
            val[col] = v
            row["columns"][col] = {"pass32": round(sum(v.values()) / len(v), 6) if v else None,
                                   "n_scored": len(v), "n_short": short, "ever_solved": solved}
        if control is not None and control in val:
            for col in columns:
                if col == control:
                    continue
                both = sorted(set(val[col]) & set(val[control]))
                if not both:
                    row["paired"][col] = {"mean": None, "ci": None, "n": 0}
                    continue
                d = [val[col][t] - val[control][t] for t in both]
                lo, hi = bootstrap_ci(d, resamples=RESAMPLES, seed=SEED, ci=CI)
                row["paired"][col] = {"mean": round(sum(d) / len(d), 6), "ci": [round(lo, 6), round(hi, 6)],
                                      "n": len(both)}
        out[st] = row
    return out


def strata(per: Sequence[Mapping[str, Any]], gold: Mapping[str, Mapping[str, Any]], *,
           control: str | None = None, columns: Sequence[str] | None = None) -> dict[str, Any]:
    """Both tables over the floor's complement. A per-target key the view lacks is REFUSED (the
    campaign was scored on another view)."""
    cols = list(columns) if columns else sorted({k for r in per for k in r if k not in ("target", "floor")})
    if control is not None and control not in cols:
        raise SystemExit(f"--control {control!r} is not a column ({cols})")
    missing = sorted(str(r["target"]) for r in per if str(r["target"]) not in gold)
    if missing:
        raise SystemExit(f"{len(missing)} targets are not rows of this view, e.g. {missing[:3]}: the "
                         "campaign was scored on another view")
    comp = [str(r["target"]) for r in per if not r.get("floor")]
    bins: dict[str, list[str]] = {name: [] for name, _, _ in BINS}
    for t in comp:
        bins.setdefault(gold[t]["bin"], []).append(t)
    found = {"foundation": [t for t in comp if gold[t]["foundation"]],
             "not_foundation": [t for t in comp if not gold[t]["foundation"]],
             "cites_init_std": [t for t in comp if gold[t]["cites_init_std"]],
             "cites_ambient": [t for t in comp if gold[t]["cites_ambient"]]}
    return {"_doc": "X-087 (ii)/(iii): post-hoc tables over the floor's complement, NOT decision rows "
                    "(tools/measure/v6_strata.py)",
            "n_targets": len(per), "n_complement": len(comp), "control": control, "columns": cols,
            "k": K, "bootstrap": {"resamples": RESAMPLES, "seed": SEED, "ci": CI},
            "gold_length_bins": stratum_table(per, cols, control, bins),
            "foundation": stratum_table(per, cols, control, found)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--per-target", required=True)
    ap.add_argument("--view", required=True)
    ap.add_argument("--ambient", default="", help="a scmd-view-core/1 list (e.g. ambient500.json)")
    ap.add_argument("--control", default="", help="the control column (e.g. a0.seed1.e24)")
    ap.add_argument("--columns", default="", help="comma-separated columns (default: every column)")
    ap.add_argument("--out", default="")
    a = ap.parse_args(argv)
    gold = view_gold(a.view, ambient=a.ambient or None)
    res = strata(read_per_target(a.per_target), gold, control=a.control or None,
                 columns=[c for c in a.columns.split(",") if c] or None)
    res.update(per_target=str(a.per_target), view=str(a.view), ambient=a.ambient or None)
    for table in ("gold_length_bins", "foundation"):
        for st, r in res[table].items():
            cells = "  ".join(f"{c}: {v['pass32']} (n {v['n_scored']})" for c, v in r["columns"].items())
            print(f"{table:17s} {st:15s} {cells}", file=sys.stderr)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", "utf-8")
        print(f"-> {a.out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
