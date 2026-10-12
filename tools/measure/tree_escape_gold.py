"""Gold trees WITH ESCAPES through `tree_print` and kernel-mode verification (code-tree training, D20).

    python tools/measure/tree_escape_gold.py --sidecar /data/scmd/scratch/tree-train/sidecar \
        --scmd-bench ~/scmd-bench-tree-print --spec ~/scmd-bench-tree-print/corpora/v5e-mathlibonly.toml \
        --release /data/scmd/scratch/v5e/ml/release-b5 --out /data/scmd/scratch/tree-train/lean/escape/run

WHY. The data builder writes a subtree the K = 500 vocabulary does not cover as an ESCAPE node holding
its Lean text (`scmd.data.tree.render.ESCAPE_KIND`; 3,491 of the sidecar's 178,717 rows, 33 of
test1000). The oracle must parse that text in the declaration's scope and splice it in
(`ScmdOracle/TreeEscape.lean`); a reader that refuses it scores every such gold tree `bad_tree` and caps
the gold control (`tree_gold_control.py`) at ~0.967. This measures the escape path on gold:

- the rows: EVERY test1000 row with an escape, one row per escape category not yet covered (the slot
  keys `term`/`tactic`/`conv` do not cover, in a seeded order), and `--others` more, seeded;
- each gold tree rendered by the data builder's own renderer (`render.to_plain`) with the gold NAMES
  of the tree row: a name in field position is the referenced constant's last component (the
  `NameResolver` rule: `h.2` resolved to `And.right` is written `h.right`; field position read off the
  gold text, `gold_names` says why), anywhere else the hole's
  source spelling, as `scmd.data.tree.build.encode_row`'s own round-trip check spells it;
- two encodings of the same plain tree, printed in one call per module: `oracle` =
  `scmd.lean.tree_print.oracle_json` and `render` = `render.to_lean_json`. At tt/data 36eb446 they
  differed in how a name is read (`[anonymous]`: `render` eq_p 59/110 against 106/110); since
  tt2/render `render.to_lean_json` IS `oracle_json`, so the two arms must now agree row for row;
- every `oracle` print verified by the UNCHANGED kernel-mode verifier (`scmd.lean.v5e_verify`).

It imports the data builder's modules (`scmd.data.tree`, branch tt/data); before the merge, run it with
that tree first on `PYTHONPATH`. NOT A GATED MEASUREMENT: nothing here moves a `config/gates.toml`
threshold or edits an `[m]` figure.
"""
from __future__ import annotations

import argparse
import collections
import json
import random
import re
import socket
import sys
import time
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.append(str(REPO))

SEED = 20261012


def _builder():
    try:
        import numpy as np
        from scmd.data.tree import build as B, leaves as L, render as R
        from scmd.data.tree.shard import TreeShard
        from scmd.data.view.shard2 import Shard2
    except ImportError as e:
        raise SystemExit(f"needs the data builder's scmd.data.tree (tt/data) on the path: {e}")
    return np, B, L, R, TreeShard, Shard2


def escape_rows(sh, np) -> dict[int, list[str]]:
    """view index -> the categories of its outermost escapes (`proof` for a root escape)."""
    from scmd.data.tree import render as R
    V = sh.vocab
    esc = np.array([i for i, k in enumerate(V.kinds) if k.startswith("⟨other/")])
    out = {}
    for i in range(len(sh)):
        ex = sh.example(i)
        cons, par = np.asarray(ex.cons), np.asarray(ex.parent)
        m = np.isin(cons, esc)
        if not m.any():
            continue
        top = [v for v in np.nonzero(m)[0] if v == 0 or not np.isin(cons[par[v]], esc)]
        out[i] = [("proof" if V.slot_keys[ex.slot[v]] == "<root>#" else R.slot_category(V, V.slot_keys[ex.slot[v]]))
                  for v in top]
    return out


def select(rows: dict[int, list[str]], const, test1000: set[int], others: int) -> list[int]:
    sel = [i for i in sorted(rows) if int(const[i]) in test1000]
    seen = {c for i in sel for c in rows[i]}
    pool = sorted(rows)
    random.Random(SEED).shuffle(pool)
    for i in pool:
        if any(c not in seen for c in rows[i]):
            sel.append(i)
            seen.update(rows[i])
    chosen = set(sel)
    sel += [i for i in pool if i not in chosen][:others]
    return sel


def tree_rows(src_dir: Path, want: set[int]) -> dict[int, tuple[str, dict]]:
    pat = re.compile(rb'"c": ?(\d+)')
    out: dict[int, tuple[str, dict]] = {}
    for f in sorted(src_dir.glob("*.jsonl")):
        with open(f, "rb") as fh:
            for line in fh:
                m = pat.search(line)
                if m and int(m.group(1)) in want:
                    r = json.loads(line)
                    if int(r.get("c", -1)) in want and int(r["c"]) not in out:
                        out[int(r["c"])] = (f.stem, r)
    return out


def gold_names(B, L, r: dict, vs, spans, text: str, cp, stats: collections.Counter):
    """Hole x -> its text: in field position the referenced constant's last component (the
    `NameResolver` rule), else the hole's own spelling. FIELD POSITION is read off the gold text (the
    hole follows a `.`), not off render's `field` flag, and the two are compared
    (`render_field_flag_disagrees`). At tt/data 36eb446 render marked EVERY child of a `proj` /
    `dotIdent` / `pipeProj` node as field position, the projected term included, so
    `(Fin.le_castSucc_iff).2` was written `(le_castSucc_iff).2`: 18 disagreements in the 110 rows.
    tt2/render keys field position by slot (`render.FIELD_SLOTS`) and the same rows count 0
    (`tests/unit/test_tree_render.py`)."""
    from scmd.data.view.decode import display, user_parts
    holes = [(a, b) for (a, b), k in zip(spans, vs.keys) if k == L.HOLE]
    off = r["proof_off"]
    by_span = {}
    for x in r.get("refs") or []:
        if x[4] == "term" and x[2] >= off:
            by_span[(cp(x[2]), cp(x[3]))] = tuple(tuple(p) for p in x[5])

    def names(x: int, field: bool) -> str:
        a, b = holes[x]
        spelled = text[a:b]
        parts = by_span.get((a, b))
        at_field = a > 0 and text[a - 1] == "."
        if bool(field) != at_field:
            stats["render_field_flag_disagrees"] += 1
        if at_field and parts:
            last = display(user_parts(parts)[-1:])
            if last != spelled:
                stats["field_renamed"] += 1
            return last
        return spelled
    return names


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="tree_escape_gold")
    ap.add_argument("--sidecar", required=True)
    ap.add_argument("--population", default=str(REPO / "tests" / "fixtures" / "eval_populations_v5e.json"))
    ap.add_argument("--others", type=int, default=60)
    ap.add_argument("--scmd-bench", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--release", default="", help="verify the oracle arm's prints (kernel mode) against this release")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--request-timeout-s", type=float, default=300.0)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    np, B, L, R, TreeShard, Shard2 = _builder()
    from scmd.lean import tree_print as TP
    from scmd.lean import v5e_verify as VV
    from scmd.lean.v5d_oracle import rowcheck, scmd_bench_commit

    t0 = time.time()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    sh = TreeShard(a.sidecar)
    view = Shard2(sh.manifest["view_dir"])
    tok = B.view_tokenizer(view, None)
    pop = json.loads(Path(a.population).read_text(encoding="utf-8"))["populations"]["test1000"]
    name_of = {int(c): n for n, c in zip(pop["names"], pop["const_ids"])}
    rows = escape_rows(sh, np)
    sel = select(rows, view.const, set(name_of), a.others)
    want = {int(view.const[i]): i for i in sel}
    trees = tree_rows(Path(sh.manifest["tree_source"]), set(want))
    stats: collections.Counter = collections.Counter()
    reqs, meta = [], {}
    for c, i in sorted(want.items()):
        mod, r = trees[c]
        text, cp = B._cp_map(r["src"].encode(), r["proof_off"])
        vs = L.view_symbols(np.asarray(view.ex("proof", i)), tok)
        spans = L.align(vs, text, B._ref_ends(r, cp))
        plain = R.to_plain(sh.example(i), sh.vocab, tok=tok, names=gold_names(B, L, r, vs, spans, text, cp, stats))
        for arm, tree in (("oracle", TP.oracle_json(plain)), ("render", R.to_lean_json(plain))):
            reqs.append(TP.build_request(f"{arm}:{c}", mod, r["const"], tree))
        meta[c] = {"c": c, "i": i, "module": mod, "test1000": c in name_of, "categories": rows[i],
                   "const": r["const"], "gold_printed": r.get("printed")}
    (out / "requests.jsonl").write_text("".join(json.dumps(q, ensure_ascii=False) + "\n" for q in reqs),
                                        encoding="utf-8")
    res, summary = rowcheck(reqs, scmd_bench=a.scmd_bench, spec=a.spec, jobs=a.jobs, cap_gb=8, heavy_cap_gb=8,
                            slice_cap_gb=14, reserve_gb=6, slice_name="scmdttlean.slice",
                            request_timeout_s=a.request_timeout_s)
    (out / "prints.jsonl").write_text("".join(json.dumps(o, ensure_ascii=False, sort_keys=True) + "\n" for o in res),
                                      encoding="utf-8")
    by = {str(o["id"]): o for o in res}
    verdict: dict[int, Any] = {}
    pins = None
    if a.release:
        pins = VV.check_pins(a.scmd_bench, a.spec, a.release)
        cands = []
        for c, m in meta.items():
            o = by[f"oracle:{c}"]
            if o.get("status") == "printed":
                cands.append((VV.Target(name_of.get(c, f"c{c}"), c, m["module"],
                                        tuple((str(k), p) for k, p in m["const"])), o["printed"]))
        vres = VV.verify(cands, check=VV.bound_rowcheck(pins, jobs=a.jobs),
                         progress=lambda s: print(s, file=sys.stderr))
        idx = vres.index()
        for t, p in cands:
            verdict[t.const_id] = idx[(str(t.key), VV.proof_sha(p))]
    per_row, arms = [], {}
    for arm in ("oracle", "render"):
        cnt: collections.Counter = collections.Counter()
        for c, m in meta.items():
            o = by[f"{arm}:{c}"]
            cnt["status:" + str(o.get("status"))] += 1
            cnt["eq_p:" + str(o.get("eq_p"))] += 1
            if m["test1000"]:
                cnt["test1000_status:" + str(o.get("status"))] += 1
            for v in o.get("escape_via") or []:
                cnt["via:" + v.split(":", 1)[0]] += 1
            if arm == "oracle" and c in verdict:
                cnt["verdict:" + verdict[c].verdict] += 1
                cnt["test1000_verdict:" + verdict[c].verdict] += m["test1000"]
        arms[arm] = dict(sorted(cnt.items()))
    for c, m in meta.items():
        o, r_ = by[f"oracle:{c}"], by[f"render:{c}"]
        v = verdict.get(c)
        per_row.append({**{k: m[k] for k in ("c", "module", "test1000", "categories")},
                        "status": o.get("status"), "eq_p": o.get("eq_p"), "escape_via": o.get("escape_via"),
                        "escape_combos": o.get("escape_combos"), "escape_error": o.get("escape_error"),
                        "p_diff": o.get("p_diff"), "printed_identical": o.get("printed") == m["gold_printed"],
                        "render_status": r_.get("status"), "render_eq_p": r_.get("eq_p"),
                        "render_p_diff": r_.get("p_diff"),
                        "verdict": v.verdict if v else None, "reason": v.reason if v else None})
    doc = {"what": "gold trees with escapes: data builder's render -> tree_print -> kernel-mode verify",
           "not_gated": "Analysis only: nothing here moves a config/gates.toml threshold or edits an [m] figure.",
           "sidecar": a.sidecar, "sidecar_vocab_sha": sh.manifest["vocab_sha"], "seed": SEED,
           "escape_rows_in_sidecar": len(rows),
           "test1000_escape_rows": sum(int(view.const[i]) in name_of for i in rows),
           "n_rows": len(meta), "n_test1000": sum(m["test1000"] for m in meta.values()),
           "n_modules": len({m["module"] for m in meta.values()}),
           "categories": dict(collections.Counter(x for m in meta.values() for x in m["categories"]).most_common()),
           "names": dict(stats), "arms": arms, "rowcheck_summary": {k: v for k, v in summary.items()
                                                                    if k != "module_timings"},
           "scmd_bench_commit": scmd_bench_commit(a.scmd_bench), "pins": pins.as_dict() if pins else None,
           "host": socket.gethostname(), "wall_s": round(time.time() - t0, 1)}
    (out / "rows.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in per_row),
                                    encoding="utf-8")
    (out / "summary.json").write_text(json.dumps(doc, indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(json.dumps({k: doc[k] for k in ("n_rows", "n_test1000", "arms", "names", "wall_s")}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
