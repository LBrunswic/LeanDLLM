"""K6 (code-tree training, X-065): do re-inflated trees print back to themselves?

    python tools/measure/tree_k6.py --raw /data/scmd/data/x064/full-v2/raw/hyperlolipop \
        --arm canon --n 2000 --seed 20261012 \
        --release /data/scmd/scratch/v5e/ml/release-b5 --scmd-bench ~/scmd-bench-tree-print \
        --spec ~/scmd-bench-tree-print/corpora/v5e-mathlibonly.toml --out /data/scmd/data/x065/k6.json

THE QUESTION (`doc/tree-train/proposal-sampler-eval.md` §8, K6). The tree model never emits the
wrappers Lean restores or a table re-inflates (grouping `paren`, `hygieneInfo`, empty `optConfig`,
empty `null`; `scmd.data.tree.canon`). Before a model tree is printed, Python re-inflates
`hygieneInfo`, `optConfig` and `null`, so Lean receives exactly a `strip_paren` mutant, and the
oracle's `tree_print` mode restores the parens. K6 kills the tree path if that round trip —
strip, re-inflate, Lean's parenthesizer, printer v2, parse back in scope — is the identity on fewer
than 0.99 of gold trees.

PER ROW (a syntax-mode gold row of X-064's full-corpus run, printer v2):
1. `g` = the stored tree, positionless (`scmd.lean.tree_print.positionless`);
2. `t` = the ARM's tree: `identity` (`g` itself: the plumbing control, which must be 1.0),
   `strip_paren` (every `Term.paren` dropped in Python: X-064 M2b's `strip_paren` mutant, measured
   0.998607 in Lean, which this arm must reproduce), or `canon` (`reinflate(strip(g))` from the data
   builder's `scmd.data.tree.canon`: THE K6 arm);
3. `reinflate_identity` = `strip_paren(t) == strip_paren(g)` (Python: the re-inflation lost nothing
   but parens);
4. `tree_print(t)`: `eq_p` says the print parses back to `t` modulo `paren`.
`R1` = rows with `reinflate_identity`, `status == "printed"` and `eq_p`. KILL when `R1 < 0.99`.
Reported beside it: the print equal to the stored gold print (`printed_identical`), `eq_exact` (parens
restored exactly), lost `·`-scoping parens, guard and failure classes.

THE DRAW is `draw_rows`: files in sorted order shuffled by `random.Random(seed)`, at most
`--per-file` rows each, until `--n`, as the view proposal drew its sample (`proposal-view.md` §0).

NOT A GATED MEASUREMENT. Nothing here moves a `config/gates.toml` threshold or edits an `[m]` figure.
`canon` is the data builder's `scmd.data.tree.canon` (tt/data 36eb446) as `scmd.data.tree.build.encode_row`
calls it: `canonical(rewrite(<positioned record>), tables)` strips, `reinflate(<CNode>, tables)` puts
back, with `tables` the built sidecar's (`--sidecar`: `vocab.tables_of(TreeShard(sidecar).vocab)`);
the PLAIN tree that gives is handed over through `scmd.lean.tree_print.oracle_json`. `canon_fns` is
that adapter. (Its first version called `canon.strip`/`canon.reinflate` on positionless trees, an
interface tt/data never had; the adversarial review of tt/lean found it.)
"""
from __future__ import annotations

import argparse
import collections
import json
import random
import socket
import sys
import time
from pathlib import Path
from typing import Any, Callable, Iterable, Sequence

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from scmd.lean.tree_print import (PrintItem, positionless, print_trees, strip_paren,  # noqa: E402
                                  summarize, tree_sha)

KILL_BELOW = 0.99
ARMS = ("identity", "strip_paren", "canon")


def iter_rows(path: Path):
    """The rows of one syntax-mode output file (its first line is the module's record)."""
    for line in path.read_text(encoding="utf-8").splitlines()[1:]:
        if line.strip():
            yield json.loads(line)


def draw_rows(raw: Path, n: int, seed: int, per_file: int = 5) -> list[tuple[str, dict]]:
    """`(module, row)` for up to `n` gold rows with a tree and a print."""
    files = sorted(raw.glob("*.jsonl"))
    rng = random.Random(seed)
    rng.shuffle(files)
    out: list[tuple[str, dict]] = []
    for f in files:
        rows = [r for r in iter_rows(f) if r.get("syntax") and isinstance(r.get("printed"), str)]
        for r in rng.sample(rows, min(per_file, len(rows))):
            out.append((f.stem, r))
            if len(out) >= n:
                return out
    return out


def canon_fns(arm: str, sidecar: str | Path | None = None) -> Callable[[Any], Any]:
    """The arm's tree map: a POSITIONED syntax-mode record (X-064's stored `syntax`) → the positionless
    tree `tree_print` reads."""
    if arm == "identity":
        return positionless
    if arm == "strip_paren":
        return lambda x: strip_paren(positionless(x))
    if arm == "canon":
        try:  # the data builder's (workload §5 row "data")
            from scmd.data.tree import canon, vocab
            from scmd.data.tree.shard import TreeShard
        except ImportError as e:
            raise SystemExit(f"--arm canon needs scmd.data.tree (the data builder's, tt/data; merged at "
                             f"integration): {e}")
        if not sidecar:
            raise SystemExit("--arm canon needs --sidecar (its re-inflation tables)")
        from scmd.lean.tree_print import oracle_json
        tables = vocab.tables_of(TreeShard(sidecar).vocab)
        return lambda x: oracle_json(canon.reinflate(canon.canonical(canon.rewrite(x), tables), tables))
    raise ValueError(f"unknown arm {arm!r}")


class _Target:
    """What `print_trees` needs of a target: a key, a module and the constant's parts."""

    def __init__(self, key: str, module: str, const: Sequence[Sequence[Any]]):
        self.key, self.module, self._const = key, module, [list(p) for p in const]

    def const_json(self) -> list[list[Any]]:
        return self._const


def k6_items(rows: Iterable[tuple[str, dict]], arm_fn: Callable[[Any], Any]) -> list[dict]:
    """Per row: the gold tree, the arm's tree and the Python identity check."""
    out = []
    for module, r in rows:
        g = positionless(r["syntax"])
        try:
            t = arm_fn(r["syntax"])
            err = None
        except Exception as e:  # noqa: BLE001 — a row the arm cannot map is a counted failure
            t, err = None, f"{type(e).__name__}: {str(e)[:200]}"
        out.append({"module": module, "id": r.get("id"), "c": r.get("c"), "const": r["const"],
                    "gold_printed": r["printed"], "gold": g, "tree": t, "arm_error": err,
                    "reinflate_identity": t is not None and strip_paren(t) == strip_paren(g)})
    return out


def reduce(items: list[dict], printed: list[Any]) -> dict[str, Any]:
    """K6's figures from the items and each item's `Printed` (None where the arm failed)."""
    n = len(items)
    c = collections.Counter()
    fails: collections.Counter = collections.Counter()
    examples: dict[str, list] = collections.defaultdict(list)
    for it, p in zip(items, printed):
        ok_py = it["reinflate_identity"]
        c["reinflate_identity"] += ok_py
        if it["arm_error"]:
            c["arm_error"] += 1
            fails["arm_error"] += 1
            continue
        c["status:" + p.status] += 1
        r1 = ok_py and p.status == "printed" and p.eq_p is True
        c["R1"] += r1
        c["printed_identical"] += p.printed == it["gold_printed"]
        c["eq_exact"] += p.extra.get("eq_exact") is True
        c["guards_fired"] += (p.guards or 0) > 0
        lost = (p.extra.get("cdot_parens_in") or 0) - (p.extra.get("cdot_parens_out") or 0)
        c["cdot_parens_lost_rows"] += lost > 0
        if not r1:
            why = ("reinflate_not_identity" if not ok_py else p.failure or "eq_p_false")
            fails[why] += 1
            if len(examples[why]) < 5:
                examples[why].append({"module": it["module"], "id": it["id"],
                                      "detail": p.extra.get("p_diff") or p.extra.get("p_parse_error")
                                      or p.extra.get("unknown_kinds") or p.extra.get("tree_error")})
    rate = (lambda k: round(c[k] / n, 6) if n else None)
    r1 = rate("R1")
    return {"n": n, "R1": {"k": c["R1"], "n": n, "rate": r1},
            "kill_below": KILL_BELOW, "kill": (r1 is None or r1 < KILL_BELOW),
            "reinflate_identity": rate("reinflate_identity"), "printed_identical": rate("printed_identical"),
            "eq_exact": rate("eq_exact"), "guards_fired": c["guards_fired"],
            "cdot_parens_lost_rows": c["cdot_parens_lost_rows"],
            "status": {k[7:]: v for k, v in sorted(c.items()) if k.startswith("status:")},
            "failures": dict(sorted(fails.items())), "failure_examples": dict(examples)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="tree_k6")
    ap.add_argument("--raw", required=True, help="X-064 syntax-mode output dir (one <module>.jsonl per module)")
    ap.add_argument("--arm", choices=ARMS, default="canon")
    ap.add_argument("--sidecar", default="", help="--arm canon: the built scmd-tree/1 sidecar (its tables)")
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=20261012)
    ap.add_argument("--per-file", type=int, default=5)
    ap.add_argument("--release", required=True)
    ap.add_argument("--scmd-bench", required=True, help="a scmd-bench checkout with tree_print (exp/tree-print)")
    ap.add_argument("--spec", required=True)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--request-timeout-s", type=float, default=300.0)
    ap.add_argument("--python", default="")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    from scmd.lean import tree_print as TP
    from scmd.lean import v5e_verify as VV

    t0 = time.time()
    pins = VV.check_pins(a.scmd_bench, a.spec, a.release)
    check = TP.bound_tree_rowcheck(pins, jobs=a.jobs, request_timeout_s=a.request_timeout_s,
                                   python=a.python or sys.executable)
    items = k6_items(draw_rows(Path(a.raw), a.n, a.seed, a.per_file), canon_fns(a.arm, a.sidecar or None))
    todo = [i for i, it in enumerate(items) if it["tree"] is not None]
    res = print_trees([PrintItem(i, _Target(f"{items[i]['module']}:{items[i]['id']}", items[i]["module"],
                                            items[i]["const"]), items[i]["tree"]) for i in todo],
                      check=check, progress=lambda m: print(m, file=sys.stderr))
    printed: list[Any] = [None] * len(items)
    for j, i in enumerate(todo):
        printed[i] = res.for_item(j)
    out = {"what": "K6: strip -> re-inflate -> Lean tree_print (parenthesizer, printer v2, parse back) on gold "
                   "trees; R1 = Python re-inflation identity AND printed AND eq_p",
           "not_gated": "Analysis only: nothing here moves a config/gates.toml threshold or edits an [m] figure.",
           "arm": a.arm, "sidecar": a.sidecar or None, "raw": a.raw, "n_requested": a.n, "seed": a.seed,
           "per_file": a.per_file,
           "rows_sha": tree_sha([[it["module"], it["id"]] for it in items]),
           **reduce(items, printed), "print_pass": summarize(res), "pins": pins.as_dict(),
           "host": socket.gethostname(), "wall_s": round(time.time() - t0, 1)}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("arm", "n", "R1", "kill", "failures")}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
