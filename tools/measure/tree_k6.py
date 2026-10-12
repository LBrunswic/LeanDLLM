"""K6 (code-tree training, X-065): do stripped, re-inflated gold trees print back to themselves, and verify?

    python tools/measure/tree_k6.py --limit 200 --jobs 2 \
        --out /data/scmd/scratch/tree-train/lean/k6/sample200

THE QUESTION (`doc/tree-train/proposal-sampler-eval.md` §8, K6). The tree model never emits the
wrappers Lean restores or a table re-inflates (grouping `paren`, `hygieneInfo`, empty `optConfig`,
empty `null`; `scmd.data.tree.canon`), nor a `choice` node (D12 collapses it to its first
alternative). Before a model tree is printed, Python re-inflates `hygieneInfo`, `optConfig` and `null`,
so Lean receives exactly a `strip_paren` mutant, and the oracle's `tree_print` mode restores the
parens. K6 kills the tree path if that round trip — strip all, re-inflate, Lean's parenthesizer,
printer v2, parse back in scope — is the identity on fewer than 0.99 of gold trees.

PER ROW (a syntax-mode gold row of X-064's full-corpus run, printer v2; by default the rows the built
sidecar was made from, its manifest's `tree_source`):
1. `g` = the stored tree, positionless (`scmd.lean.tree_print.positionless`);
2. `t` = the ARM's tree: `canon` (THE K6 arm: `reinflate(canonical(rewrite(<positioned row>)))` with the
   built sidecar's tables, the data builder's `scmd.data.tree.canon` as `build.encode_row` calls it,
   handed over through the one JSON path `tree_print.oracle_json`), `identity` (`g` itself: the
   plumbing control) or `strip_paren` (X-064 M2b's mutant);
3. `reinflate_identity` = `strip_paren(t) == strip_paren(g)` (Python: the re-inflation lost nothing but
   parens), and its D24 form `reinflate_identity_mod_choice`, both sides choice-collapsed;
4. `tree_print(t)`: the oracle's `eq_p` (print parsed back == `t` modulo `paren`), and for each
   `eq_p = false` print Lean's re-parse (`"mode": "syntax"`, `tree_print.reparse_texts`) compared modulo
   paren AND choice (`tree_print.eq_modulo_choice`);
5. the print verified in KERNEL mode by `scmd.lean.v5e_verify` on the [S43f] verifier's checkout (R2).

`R1` (D24, the K6 figure) = `reinflate_identity_mod_choice` AND printed AND `eq_p` modulo choice; KILL
when `R1 < 0.99`. `R1_uncollapsed` (the oracle's `eq_p` and the plain identity) is reported beside it,
as is `kernel_accepted`, which stays the binding criterion of a print (R2). Also: the print equal to
the stored gold print, `eq_exact`, lost `·`-scoping parens, guard and failure classes.

THE DRAW is `draw_rows`: files in sorted order shuffled by `random.Random(seed)`, at most `--per-file`
rows each, until `--limit`, as the view proposal drew its sample (`proposal-view.md` §0). The oracles
(two checkouts, the resource grant, which binary each step ran) are `tree_gold_control.py`'s.

NOT A GATED MEASUREMENT. Nothing here moves a `config/gates.toml` threshold or edits an `[m]` figure.
"""
from __future__ import annotations

import argparse
import collections
import json
import random
import sys
import time
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from scmd.lean.tree_print import (PrintItem, collapse_choice, eq_modulo_choice, positionless,  # noqa: E402
                                  print_trees, strip_paren, summarize, tree_sha)

KILL_BELOW = 0.99
ARMS = ("identity", "strip_paren", "canon")
SIDECAR = Path("/data/scmd/scratch/tree-train/sidecar")
LEAN_OUT = Path("/data/scmd/scratch/tree-train/lean")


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
        from scmd.data.tree import canon, vocab
        from scmd.data.tree.shard import TreeShard
        from scmd.lean.tree_print import oracle_json
        if not sidecar:
            raise SystemExit("--arm canon needs --sidecar (its re-inflation tables)")
        tables = vocab.tables_of(TreeShard(sidecar).vocab)
        return lambda x: oracle_json(canon.reinflate(canon.canonical(canon.rewrite(x), tables), tables))
    raise ValueError(f"unknown arm {arm!r}")


class _Target:
    """What `print_trees` and `v5e_verify` need of a target: a key, the constant, its module and parts."""

    def __init__(self, key: str, module: str, const: Sequence[Sequence[Any]], const_id: int = -1):
        self.key, self.module, self._const, self.const_id = key, module, [list(p) for p in const], int(const_id)
        self.parts = tuple((str(k), p) for k, p in const)

    def const_json(self) -> list[list[Any]]:
        return self._const


def k6_items(rows: Iterable[tuple[str, dict]], arm_fn: Callable[[Any], Any]) -> list[dict]:
    """Per row: the gold tree, the arm's tree and the Python identity checks (plain and D24)."""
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
                    "reinflate_identity": t is not None and strip_paren(t) == strip_paren(g),
                    "reinflate_identity_mod_choice": t is not None and (strip_paren(collapse_choice(t))
                                                                        == strip_paren(collapse_choice(g)))})
    return out


def target_of(it: Mapping[str, Any]) -> _Target:
    return _Target(f"{it['module']}:{it['id']}", it["module"], it["const"],
                   int(it["c"]) if it.get("c") is not None else -1)


def reduce(items: list[dict], printed: list[Any], *, reparsed: Mapping | None = None,
           verdicts: Mapping | None = None) -> dict[str, Any]:
    """K6's figures from the items, each item's `Printed` (None where the arm failed), the D24 re-parses
    (`(target key, proof_sha) -> tree_print.Reparsed`; None: not measured) and the kernel verdicts
    (`(target key, proof_sha) -> v5e_verify.Checked`; None: not verified)."""
    from scmd.lean.v5e_verify import V_ACCEPTED, proof_sha

    n = len(items)
    c = collections.Counter()
    fails: collections.Counter = collections.Counter()
    fails_mc: collections.Counter = collections.Counter()
    examples: dict[str, list] = collections.defaultdict(list)
    for it, p in zip(items, printed):
        ok_py, ok_py_mc = it["reinflate_identity"], it["reinflate_identity_mod_choice"]
        c["reinflate_identity"] += ok_py
        c["reinflate_identity_mod_choice"] += ok_py_mc
        if it["arm_error"]:
            c["arm_error"] += 1
            fails["arm_error"] += 1
            fails_mc["arm_error"] += 1
            continue
        c["status:" + p.status] += 1
        key = (str(target_of(it).key), proof_sha(p.printed)) if p.printed is not None else None
        eq_mc: bool | None = p.eq_p is True
        if p.status == "printed" and p.eq_p is False:
            rp = (reparsed or {}).get(key) if reparsed is not None else None
            eq_mc = (eq_modulo_choice(it["tree"], rp.tree) if rp is not None and rp.tree is not None
                     else None)
            c["eq_p_false"] += 1
            c["eq_p_false_mod_choice_equal"] += eq_mc is True
            c["eq_p_false_reparse_unknown"] += eq_mc is None
        r1 = ok_py and p.status == "printed" and p.eq_p is True
        r1_mc = ok_py_mc and p.status == "printed" and eq_mc is True
        c["R1_uncollapsed"] += r1
        c["R1"] += r1_mc
        c["printed_identical"] += p.printed == it["gold_printed"]
        c["eq_exact"] += p.extra.get("eq_exact") is True
        c["guards_fired"] += (p.guards or 0) > 0
        lost = (p.extra.get("cdot_parens_in") or 0) - (p.extra.get("cdot_parens_out") or 0)
        c["cdot_parens_lost_rows"] += lost > 0
        if verdicts is not None and key is not None:
            v = verdicts.get(key)
            c["verdict:" + (v.verdict if v is not None else "missing")] += 1
            c["kernel_accepted"] += v is not None and v.verdict == V_ACCEPTED
        for counter, ok, py, eq in ((fails, r1, ok_py, p.eq_p is True), (fails_mc, r1_mc, ok_py_mc, eq_mc)):
            if not ok:
                why = ("reinflate_not_identity" if not py else p.failure if p.failure else
                       "eq_p_false_reparse_unknown" if eq is None else "eq_p_false")
                counter[why] += 1
                if counter is fails_mc and len(examples[why]) < 5:
                    examples[why].append({"module": it["module"], "id": it["id"],
                                          "detail": p.extra.get("p_diff") or p.extra.get("p_parse_error")
                                          or p.extra.get("unknown_kinds") or p.extra.get("tree_error")})
    rate = (lambda k: round(c[k] / n, 6) if n else None)
    r1, r1u = rate("R1"), rate("R1_uncollapsed")
    return {"n": n, "R1": {"k": c["R1"], "n": n, "rate": r1, "mod_choice": True},
            "R1_uncollapsed": {"k": c["R1_uncollapsed"], "n": n, "rate": r1u},
            "kill_below": KILL_BELOW, "kill": (r1 is None or r1 < KILL_BELOW),
            "kill_uncollapsed": (r1u is None or r1u < KILL_BELOW),
            "kernel_accepted": ({"k": c["kernel_accepted"], "n": n, "rate": rate("kernel_accepted")}
                                if verdicts is not None else None),
            "verdicts": {k[8:]: v for k, v in sorted(c.items()) if k.startswith("verdict:")},
            "reinflate_identity": rate("reinflate_identity"),
            "reinflate_identity_mod_choice": rate("reinflate_identity_mod_choice"),
            "eq_p_false": c["eq_p_false"], "eq_p_false_mod_choice_equal": c["eq_p_false_mod_choice_equal"],
            "eq_p_false_reparse_unknown": c["eq_p_false_reparse_unknown"],
            "printed_identical": rate("printed_identical"), "eq_exact": rate("eq_exact"),
            "guards_fired": c["guards_fired"], "cdot_parens_lost_rows": c["cdot_parens_lost_rows"],
            "status": {k[7:]: v for k, v in sorted(c.items()) if k.startswith("status:")},
            "failures": dict(sorted(fails_mc.items())), "failures_uncollapsed": dict(sorted(fails.items())),
            "failure_examples": dict(examples)}


def main(argv: list[str] | None = None) -> int:
    from tools.measure import tree_gold_control as GC

    ap = argparse.ArgumentParser(prog="tree_k6")
    ap.add_argument("--raw", default="", help="X-064 syntax-mode output dir (default: the sidecar's tree_source)")
    ap.add_argument("--arm", choices=ARMS, default="canon")
    ap.add_argument("--sidecar", default=str(SIDECAR), help="the built scmd-tree/1 sidecar (its tables)")
    ap.add_argument("--limit", "--n", dest="limit", type=int, default=2000, help="rows to draw")
    ap.add_argument("--seed", type=int, default=20261012)
    ap.add_argument("--per-file", type=int, default=5)
    ap.add_argument("--no-verify", action="store_true", help="skip kernel verification of the prints")
    ap.add_argument("--out", default="", help=f"output dir (default {LEAN_OUT}/k6/<UTC stamp>)")
    GC.add_oracle_args(ap)
    a = ap.parse_args(argv)

    t0 = time.time()
    b = GC.bind_oracles(a)
    raw = a.raw or json.loads((Path(a.sidecar) / "manifest.json").read_text(encoding="utf-8"))["tree_source"]
    items = k6_items(draw_rows(Path(raw), a.limit, a.seed, a.per_file), canon_fns(a.arm, a.sidecar or None))
    todo = [i for i, it in enumerate(items) if it["tree"] is not None]
    res = print_trees([PrintItem(i, target_of(items[i]), items[i]["tree"]) for i in todo],
                      check=b["print_check"], progress=b["log"])
    printed: list[Any] = [None] * len(items)
    for j, i in enumerate(todo):
        printed[i] = res.for_item(j)
    texts = [(target_of(items[i]), printed[i].printed) for i in todo if printed[i].printed is not None]
    false_eq = [(target_of(items[i]), printed[i].printed) for i in todo
                if printed[i].printed is not None and printed[i].eq_p is False]
    reparsed = (b["reparse_fn"](false_eq) if false_eq else {}) if b["reparse_fn"] is not None else None
    vres = None if a.no_verify else b["verify_fn"](texts)
    verdicts = None if vres is None else {(c.target, c.proof_sha): c for c in vres.checked}
    out = Path(a.out or LEAN_OUT / "k6" / time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
    doc = {"what": "K6: strip -> re-inflate -> Lean tree_print (parenthesizer, printer v2, parse back) on gold "
                   "trees, then kernel-mode verify; R1 = Python re-inflation identity AND printed AND eq_p, both "
                   "modulo D12's choice collapse (D24, the figure K6 kills on) and uncollapsed",
           "not_gated": "Analysis only: nothing here moves a config/gates.toml threshold or edits an [m] figure.",
           "arm": a.arm, "sidecar": a.sidecar or None, "raw": str(raw), "n_requested": a.limit, "seed": a.seed,
           "per_file": a.per_file, "rows_sha": tree_sha([[it["module"], it["id"]] for it in items]),
           "n_modules": len({it["module"] for it in items}),
           **reduce(items, printed, reparsed=reparsed, verdicts=verdicts), "print_pass": summarize(res),
           "verify_counts": vres.counts() if vres is not None else None}
    rows = [{"module": it["module"], "id": it["id"], "c": it["c"], "arm_error": it["arm_error"],
             "reinflate_identity": it["reinflate_identity"],
             "reinflate_identity_mod_choice": it["reinflate_identity_mod_choice"],
             **({} if p is None else {"status": p.status, "eq_p": p.eq_p, "failure": p.failure, "tree_sha": p.tree_sha,
                                      "p_diff": p.extra.get("p_diff")})} for it, p in zip(items, printed)]
    doc = GC.write_outputs(out, {"rows": rows, "_prints": res, "_verify": vres}, b, doc)
    doc["wall_s"] = round(time.time() - t0, 1)
    (out / "k6.json").write_text(json.dumps(doc, indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(json.dumps({k: doc[k] for k in ("arm", "n", "R1", "R1_uncollapsed", "kill", "kernel_accepted", "failures")},
                     indent=1, default=str))
    print(f"-> {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
