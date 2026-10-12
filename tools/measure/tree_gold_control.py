"""The code-tree path's gold positive control (X-065): gold trees → `tree_print` → kernel verification.

    # after integration (Step 6): the sidecar's gold trees, rendered as a model's would be
    python tools/measure/tree_gold_control.py --source sidecar --sidecar <view>/tree \
        --view /data/scmd/shards/corpus_v5e_ml_view \
        --population tests/fixtures/eval_populations_v5e.json --population-key test1000 \
        --release /data/scmd/scratch/v5e/ml/release-b5 --scmd-bench ~/scmd-bench-tree-print \
        --spec ~/scmd-bench-tree-print/corpora/v5e-mathlibonly.toml --out /data/scmd/data/x065/gold

    # the Lean half alone: X-064's stored (unstripped) gold trees, no renderer
    python tools/measure/tree_gold_control.py --source raw --raw /data/scmd/data/x064/full-v2/raw/hyperlolipop …

WHAT IT ASKS (`doc/tree-train/proposal-sampler-eval.md` §2, §8; workload §4). If the gold proof of a
target, AS A TREE, does not come back through the path every model tree takes — the renderer (names
for global leaves, re-inflated wrappers), Lean's `tree_print`, then the UNCHANGED kernel-mode
verifier (`scmd.lean.v5e_verify`, R2's path) — then no model tree's failure can be read as the
model's. So, over the population's targets:
- `accepted_rate` = gold tree's print accepted by the kernel check / targets, PASS at >= 0.99;
- `tree_print_failed_rate` = gold trees the oracle could not print / targets, which REFUSES every
  tree-path comparison above 0.01 (workload §4's refusal list);
- reported beside them: `eq_p` false among printed, the print equal to the stored gold print, the
  verifier's verdict classes, timeouts.

SOURCES.
- `raw`: X-064's full-corpus syntax-mode rows (`/data/scmd/data/x064/full-v2/raw/<host>/`), the trees
  as parsed (parens and wrappers kept, names as written). It tests tree_print + verify ALONE. Runnable
  now; a target with no stored row is counted `no_gold_tree`.
- `sidecar`: the data builder's `scmd-tree/1` sidecar and renderer (`scmd.data.tree.shard`,
  `scmd.data.tree.render`), i.e. the gold tree the model is trained to emit, stripped and rendered the
  way a sampled tree is. This is THE control (workload §5 "gold control >= 0.99 (run in Step 6)").
  `sidecar_items` is the one adapter, and it must be rewritten at integration against tt/data's real
  interfaces (its docstring says how); a gold tree's ESCAPES (2% of rows, 33 of test1000) are parsed by
  the oracle (`ScmdOracle/TreeEscape.lean`), so they print rather than fail.

NOT A GATED MEASUREMENT. Nothing here moves a `config/gates.toml` threshold or edits an `[m]` figure.
"""
from __future__ import annotations

import argparse
import collections
import json
import socket
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from scmd.lean.tree_print import PrintItem, positionless, print_trees, summarize  # noqa: E402

PASS_AT = 0.99
REFUSE_PRINT_FAILED_ABOVE = 0.01


@dataclass(frozen=True)
class GoldItem:
    """One target's gold tree. `target` is a `v5e_verify.Target`; `tree` is None when the source has
    no tree for it (`why` says so); `gold_printed` is the stored print when the source has one."""

    target: Any
    tree: Any
    gold_printed: str | None = None
    why: str | None = None


def population(path: Path, key: str) -> list[tuple[str, int]]:
    """`(name, const id)` of a committed population (`scmd-v5e-population/1`)."""
    d = json.loads(path.read_text(encoding="utf-8"))
    p = d["populations"][key]
    names, ids = p["names"], p["const_ids"]
    if len(names) != len(ids) or len(ids) != int(p["n"]):
        raise SystemExit(f"{path}: population {key!r} is malformed")
    return list(zip(names, map(int, ids)))


def raw_index(raw: Path, want: set[int]) -> dict[int, tuple[str, dict]]:
    """`const id -> (module, row)` for the wanted constants, from X-064's syntax-mode output."""
    out: dict[int, tuple[str, dict]] = {}
    for f in sorted(raw.glob("*.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines()[1:]:
            if not line.strip():
                continue
            r = json.loads(line)
            c = r.get("c")
            if c is not None and int(c) in want and int(c) not in out:
                out[int(c)] = (f.stem, r)
    return out


def raw_items(pop: Sequence[tuple[str, int]], idx: Mapping[int, tuple[str, dict]],
              target_of: Callable[[str, int, str, Sequence], Any]) -> list[GoldItem]:
    out = []
    for name, c in pop:
        hit = idx.get(c)
        if hit is None or not hit[1].get("syntax"):
            out.append(GoldItem(target_of(name, c, hit[0] if hit else "", hit[1]["const"] if hit else []),
                                None, None, "no_gold_tree"))
            continue
        module, r = hit
        out.append(GoldItem(target_of(name, c, module, r["const"]), positionless(r["syntax"]),
                            r.get("printed")))
    return out


def sidecar_items(pop: Sequence[tuple[str, int]], *, sidecar: Path, view: Path, layer: Any,
                  bare_of: Callable[[int], Any], target_of: Callable[[str, int, str, Sequence], Any]) -> list[GoldItem]:
    """The gold trees as the model's would be rendered. THIS ADAPTER DOES NOT RUN YET: it was written
    against interfaces tt/data does not have (`TreeShard.index_of_const`, `.holes`, `render.to_json`;
    the adversarial review of tt/lean confirmed it). tt/data 36eb446 has `TreeShard(path, view=,
    population_sha=)` indexed by the VIEW's example index (`.example(i)`, `.tok_ranges(i)`), a gold
    `LEAF_CONST` holding a HOLE ORDINAL that the view assembler resolves per load, and
    `render.to_plain(tree, vocab, tok=, names=, leaf_ids=)` with `names` a `render.NameResolver` over
    the assembled ids. Integration writes it as: view index from `const`, the assembler's per-load leaf
    ids and resolver, then `scmd.lean.tree_print.oracle_json(render.to_plain(...))` — `oracle_json`,
    not `render.to_lean_json`, whose `[anonymous]` costs `eq_p` (`oracle_json`'s docstring). Escapes
    (`["escape", category, text]`) need nothing here: the oracle parses them
    (`tools/measure/tree_escape_gold.py` measures that path on gold)."""
    try:
        from scmd.data.tree import render, shard
    except ImportError as e:
        raise SystemExit(f"--source sidecar needs scmd.data.tree.shard and .render (the data builder's; "
                         f"merged at integration): {e}")
    sc = shard.TreeShard(sidecar, view=view)
    out = []
    for name, c in pop:
        i = sc.index_of_const(c)
        t = target_of(name, c, layer.module_of(c), layer.parts(c))
        if i is None:
            out.append(GoldItem(t, None, None, "not_in_sidecar"))
            continue
        tree = render.to_json(sc.example(i), sc.holes(i), name_parts=layer.parts, target=c, bare=bare_of(c))
        out.append(GoldItem(t, tree))
    return out


def control(items: Sequence[GoldItem], *, print_check: Callable, verify_fn: Callable[..., Any]) -> dict[str, Any]:
    """Print every gold tree, verify every print, and reduce. `print_check` is a bound `tree_print`
    rowcheck; `verify_fn(candidates)` is `v5e_verify.verify` bound to its own check (a stub in tests)."""
    from scmd.lean.v5e_verify import V_ACCEPTED, proof_sha

    have = [k for k, it in enumerate(items) if it.tree is not None]
    pres = print_trees([PrintItem(k, items[k].target, items[k].tree) for k in have], check=print_check)
    pr_of = {k: pres.for_item(j) for j, k in enumerate(have)}
    cands = [(items[k].target, p.printed) for k, p in pr_of.items() if p.printed is not None]
    vres = verify_fn(cands)
    verdict = {(c.target, c.proof_sha): c for c in vres.checked}
    n = len(items)
    c: collections.Counter = collections.Counter()
    rows = []
    for k, it in enumerate(items):
        row: dict[str, Any] = {"target": str(it.target.key), "c": int(it.target.const_id)}
        if it.tree is None:
            c["no_gold_tree"] += 1
            row["class"] = it.why or "no_gold_tree"
        else:
            p = pr_of[k]
            row.update({"tree_print": p.status, "eq_p": p.eq_p, "tree_sha": p.tree_sha})
            if p.failure:
                c["tree_print_failed"] += 1
                row["class"] = p.failure
            else:
                v = verdict[(str(it.target.key), proof_sha(p.printed))]
                c["eq_p_false"] += p.eq_p is False
                c["printed_identical"] += it.gold_printed is not None and p.printed == it.gold_printed
                c["verdict:" + v.verdict] += 1
                c["accepted"] += v.verdict == V_ACCEPTED
                row.update({"class": v.verdict, "reason": v.reason, "proof_sha": v.proof_sha})
        rows.append(row)
    rate = (lambda key: round(c[key] / n, 6) if n else None)
    acc, failed = rate("accepted"), rate("tree_print_failed")
    return {"n_targets": n, "accepted": c["accepted"], "accepted_rate": acc, "pass_at": PASS_AT,
            "pass": acc is not None and acc >= PASS_AT,
            "tree_print_failed": c["tree_print_failed"], "tree_print_failed_rate": failed,
            "refuse_tree_comparisons": failed is None or failed > REFUSE_PRINT_FAILED_ABOVE,
            "no_gold_tree": c["no_gold_tree"], "eq_p_false": c["eq_p_false"],
            "printed_identical": c["printed_identical"],
            "verdicts": {k[8:]: v for k, v in sorted(c.items()) if k.startswith("verdict:")},
            "classes": dict(sorted(collections.Counter(r["class"] for r in rows).items())),
            "print_pass": summarize(pres), "verify_counts": vres.counts(), "rows": rows}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="tree_gold_control")
    ap.add_argument("--source", choices=("raw", "sidecar"), required=True)
    ap.add_argument("--raw", default="", help="--source raw: X-064 syntax-mode output dir")
    ap.add_argument("--sidecar", default="", help="--source sidecar: the scmd-tree/1 sidecar dir")
    ap.add_argument("--view", default="", help="--source sidecar: the scmd-view/2 shard")
    ap.add_argument("--population", default=str(REPO / "tests" / "fixtures" / "eval_populations_v5e.json"))
    ap.add_argument("--population-key", default="test1000")
    ap.add_argument("--limit", type=int, default=0, help="first N targets only (a diagnostic)")
    ap.add_argument("--release", required=True)
    ap.add_argument("--database-id", default="")
    ap.add_argument("--scmd-bench", required=True, help="a scmd-bench checkout with tree_print (exp/tree-print)")
    ap.add_argument("--spec", required=True)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--request-timeout-s", type=float, default=300.0)
    ap.add_argument("--python", default="")
    ap.add_argument("--out", required=True, help="output dir: control.json, prints.jsonl, verdicts.jsonl")
    a = ap.parse_args(argv)
    from scmd.lean import tree_print as TP
    from scmd.lean import v5e_verify as VV

    t0 = time.time()
    pins = VV.check_pins(a.scmd_bench, a.spec, a.release, expect_database_id=a.database_id or None)
    py = a.python or sys.executable
    print_check = TP.bound_tree_rowcheck(pins, jobs=a.jobs, request_timeout_s=a.request_timeout_s, python=py)
    vcheck = VV.bound_rowcheck(pins, jobs=a.jobs, python=py)
    pop = population(Path(a.population), a.population_key)
    if a.limit:
        pop = pop[:a.limit]

    def target_of(name: str, c: int, module: str, parts: Sequence) -> Any:
        return VV.Target(name, int(c), module, tuple((str(k), p) for k, p in parts))

    if a.source == "raw":
        items = raw_items(pop, raw_index(Path(a.raw), {c for _, c in pop}), target_of)
    else:
        from scmd.eval.v5e_cli import _layer
        from scmd.eval.v5e_draw import bare_resolvers
        layer = _layer(a.release, pins.database_id)
        items = sidecar_items(pop, sidecar=Path(a.sidecar), view=Path(a.view), layer=layer,
                              bare_of=bare_resolvers(layer), target_of=target_of)
    res = control(items, print_check=print_check,
                  verify_fn=lambda cands: VV.verify(cands, check=vcheck, progress=lambda m: print(m, file=sys.stderr)))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rows = res.pop("rows")
    (out / "rows.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows),
                                    encoding="utf-8")
    doc = {"what": "gold positive control of the code-tree path: gold tree -> tree_print -> kernel-mode verify",
           "not_gated": "Analysis only: nothing here moves a config/gates.toml threshold or edits an [m] figure.",
           "source": a.source, "raw": a.raw or None, "sidecar": a.sidecar or None, "view": a.view or None,
           "population": a.population, "population_key": a.population_key, "limit": a.limit or None,
           **res, "pins": pins.as_dict(), "host": socket.gethostname(), "wall_s": round(time.time() - t0, 1)}
    (out / "control.json").write_text(json.dumps(doc, indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(json.dumps({k: doc[k] for k in ("n_targets", "accepted_rate", "pass", "tree_print_failed_rate",
                                          "refuse_tree_comparisons", "classes")}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
