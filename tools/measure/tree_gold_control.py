"""The code-tree path's gold positive control (X-065): gold trees → `tree_print` → kernel verification.

    # THE control (Step 6): the sidecar's gold trees, rendered exactly as a model's tree would be
    python tools/measure/tree_gold_control.py --source sidecar --limit 50 --jobs 2 \
        --out /data/scmd/scratch/tree-train/lean/gold-control/sample50

    # the Lean half alone: X-064's stored (unstripped) gold trees, no renderer
    python tools/measure/tree_gold_control.py --source raw --raw /data/scmd/data/x064/full-v2/laptop/full-stripon …

WHAT IT ASKS (`doc/tree-train/proposal-sampler-eval.md` §2, §8; workload §4). If the gold proof of a
target, AS A TREE, does not come back through the path every model tree takes — the renderer (names
for global leaves, re-inflated wrappers), Lean's `tree_print`, then the UNCHANGED kernel-mode
verifier (`scmd.lean.v5e_verify`, R2's path) — then no model tree's failure can be read as the
model's. So, over the population's targets:
- `accepted_rate` = gold tree's print accepted by the kernel check / targets, PASS at >= 0.99;
- `tree_print_failed_rate` = gold trees the oracle could not print / targets, which REFUSES every
  tree-path comparison above 0.01 (workload §4's refusal list);
- reported beside them: `eq_p` among printed, both as the oracle says it (UNCOLLAPSED) and modulo D12's
  choice collapse (D24: `mod_choice`, from Lean's re-parse of each `eq_p = false` print through
  `"mode": "syntax"`, compared by `scmd.lean.tree_print.eq_modulo_choice`); the print equal to the flat
  path's gold text at the same load; the verifier's verdict classes; the print failure classes.

SOURCES.
- `sidecar` (the control): the data builder's `scmd-tree/1` sidecar (`scmd.data.tree.shard.TreeShard`,
  load-guarded against the view, its splits and the population's sha). Each target's tree is assembled
  by `scmd.data.tree.assemble.TreeAssembler` over the run's own view assembler (`V5eSource.from_host`
  on `--config`, at the eval load `seed = 20261004, epoch = 0` of `scmd.eval.v5e_draw`), so a global
  leaf's model id — `⟨self⟩`, a core id, a pointer — is the one the model would emit; the ids are named
  by `scmd.data.tree.render.NameResolver` (the flat decoder's rule, with the target scope's
  `bare_resolver`), rendered by `render.to_plain` and encoded by `render.to_lean_json` (=
  `tree_print.oracle_json`, the one JSON path). Escapes (2% of rows, 33 of test1000) are parsed by the
  oracle in scope (`ScmdOracle/TreeEscape.lean`).
- `raw`: X-064's full-corpus syntax-mode rows, the trees as parsed (parens and wrappers kept, names as
  written). It tests tree_print + verify ALONE; a target with no stored row is `no_gold_tree`.

TWO CHECKOUTS, NAMED IN THE OUTPUT (`binaries`). The print and the D24 re-parse run the tree-print
checkout (`--scmd-bench`, scmd-bench branch `exp/tree-print`); the KERNEL verdicts run the [S43f]
verifier's own checkout (`--verify-scmd-bench`, `~/scmd-bench-probe` at 9491050, the pin every [S43f]
verdict file records: `/data/scmd/data/s43f_v1/verdicts/*/*.jsonl.meta.json`), bound by
`v5e_verify.check_pins` to the same release and refused at any other commit unless
`--expect-verify-commit ''` says otherwise. Every Lean worker joins `--slice` (default `treetrain.slice`,
the stage-2 grant's 24 GB) under `--cap-gb` each, with at most `--jobs` (≤ 4) at once.

NOT A GATED MEASUREMENT. Nothing here moves a `config/gates.toml` threshold or edits an `[m]` figure.
"""
from __future__ import annotations

import argparse
import collections
import json
import random
import socket
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from scmd.lean.tree_print import PrintItem, positionless, print_trees, summarize  # noqa: E402

PASS_AT = 0.99
REFUSE_PRINT_FAILED_ABOVE = 0.01
MAX_JOBS = 4
LEAN_OUT = Path("/data/scmd/scratch/tree-train/lean")
SIDECAR = Path("/data/scmd/scratch/tree-train/sidecar")
RELEASE = Path("/data/scmd/scratch/v5e/ml/release-b5")
TREE_PRINT_BENCH = Path.home() / "scmd-bench-tree-print"
#: [S43f]'s verifier: every verdict file of the campaign records this checkout and commit
#: (/data/scmd/data/s43f_v1/verdicts/none/seed2/epoch100.jsonl.meta.json `pins`)
VERIFY_BENCH = Path.home() / "scmd-bench-probe"
VERIFY_COMMIT = "9491050a752c471f15a439d74b928492c5501a27"
SPEC_REL = "corpora/v5e-mathlibonly.toml"
CONFIG = REPO / "configs" / "pilot40m-v5e-none.toml"


@dataclass(frozen=True)
class GoldItem:
    """One target's gold tree. `target` is a `v5e_verify.Target`; `tree` is None when the source has
    no tree for it (`why` says so); `gold_printed` is a stored print (`raw`) and `flat_text` the flat
    path's gold text at the same load (`sidecar`), when the source has one."""

    target: Any
    tree: Any
    gold_printed: str | None = None
    why: str | None = None
    flat_text: str | None = None


def population(path: Path, key: str) -> list[tuple[str, int]]:
    """`(name, const id)` of a committed population (`scmd-v5e-population/1`)."""
    d = json.loads(path.read_text(encoding="utf-8"))
    p = d["populations"][key]
    names, ids = p["names"], p["const_ids"]
    if len(names) != len(ids) or len(ids) != int(p["n"]):
        raise SystemExit(f"{path}: population {key!r} is malformed")
    return list(zip(names, map(int, ids)))


def spread(pop: Sequence[tuple[str, int]], n: int, module_of: Callable[[int], str],
           seed: int) -> list[tuple[str, int]]:
    """`n` targets spread over modules: the modules in a seeded order, one target each (the first in
    population order) round after round, returned in population order. A validation sample, so a small
    `--limit` does not land in the few modules the population's sorted names start with."""
    by_mod: dict[str, list[tuple[str, int]]] = collections.defaultdict(list)
    for t in pop:
        by_mod[module_of(t[1])].append(t)
    mods = sorted(by_mod)
    random.Random(seed).shuffle(mods)
    picked: set[tuple[str, int]] = set()
    r = 0
    while len(picked) < min(n, len(pop)):
        for m in mods:
            if r < len(by_mod[m]) and len(picked) < n:
                picked.add(by_mod[m][r])
        r += 1
    return [t for t in pop if t in picked]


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


def sidecar_items(rows: Sequence[tuple[str, int]], *, tree_asm: Any, tok: Any, layer: Any,
                  bare_of: Callable[[int], Any], target_of: Callable[[str, int, str, Sequence], Any],
                  load_seed: int, load_epoch: int,
                  flat_text: Callable[[Any, Any], str] | None = None) -> list[GoldItem]:
    """The gold trees as a model's would be rendered. `rows` are `(population key, view row)`
    (`scmd.eval.v5e_draw.rows_for`); `tree_asm` a `TreeAssembler` over the run's view assembler and the
    sidecar. Per target: the load `(load_seed, load_epoch)`, its per-load leaf ids, a `NameResolver`
    over them, `render.to_plain`, then the one JSON path (`render.to_lean_json`). A tree that cannot be
    rendered is counted (`render_error:<type>`), never dropped. `flat_text(assembled, bare)` is the flat
    path's gold text at the same load, recorded for comparison (`flat_identical`)."""
    from scmd.data.tree import render

    va = tree_asm.view
    lay = va.layout
    vocab = tree_asm.tree.vocab
    out = []
    for key, i in rows:
        a, ex, ids = tree_asm.assemble(int(i), seed=load_seed, epoch=load_epoch)
        c = int(a.const_id)
        t = target_of(key, c, layer.module_of(c), layer.parts(c))
        bare = bare_of(c)
        names = render.NameResolver(vocab_size=lay.vocab_size, v_out=lay.v_out, self_id=va.self_id,
                                    core=list(va.arm.core), slot_consts=list(a.slot_consts), target=c,
                                    name_parts=layer.parts, bare=bare)
        try:
            tree = render.to_lean_json(render.to_plain(ex, vocab, tok=tok, names=names, leaf_ids=ids))
        except Exception as e:  # noqa: BLE001 — a gold tree the renderer refuses is a counted failure
            out.append(GoldItem(t, None, None, f"render_error:{type(e).__name__}: {str(e)[:160]}"))
            continue
        ft = None
        if flat_text is not None:
            try:
                ft = flat_text(a, bare)
            except Exception:  # noqa: BLE001 — the flat text is a comparison, not the control
                ft = None
        out.append(GoldItem(t, tree, None, None, ft))
    return out


def control(items: Sequence[GoldItem], *, print_check: Callable, verify_fn: Callable[..., Any],
            reparse_fn: Callable[[list], Mapping] | None = None) -> dict[str, Any]:
    """Print every gold tree, verify every print, and reduce. `print_check` is a bound `tree_print`
    rowcheck; `verify_fn(candidates)` is `v5e_verify.verify` bound to the verifier's check;
    `reparse_fn([(target, text)])` is `tree_print.reparse_texts` bound to the tree-print checkout (D24;
    None: `mod_choice` is not measured). Stubs in tests. `_prints`/`_verify` are the raw results, for
    `write_outputs`."""
    from scmd.lean.tree_print import eq_modulo_choice
    from scmd.lean.v5e_verify import V_ACCEPTED, proof_sha

    have = [k for k, it in enumerate(items) if it.tree is not None]
    pres = print_trees([PrintItem(k, items[k].target, items[k].tree) for k in have], check=print_check)
    pr_of = {k: pres.for_item(j) for j, k in enumerate(have)}
    cands = [(items[k].target, p.printed) for k, p in pr_of.items() if p.printed is not None]
    vres = verify_fn(cands)
    verdict = {(c.target, c.proof_sha): c for c in vres.checked}
    false_eq = [(items[k].target, p.printed) for k, p in pr_of.items()
                if p.printed is not None and p.eq_p is False]
    reparsed = reparse_fn(false_eq) if (reparse_fn is not None and false_eq) else {}
    n = len(items)
    c: collections.Counter = collections.Counter()
    rows = []
    for k, it in enumerate(items):
        row: dict[str, Any] = {"target": str(it.target.key), "c": int(it.target.const_id),
                               "module": it.target.module}
        if it.tree is None:
            c["render_error" if (it.why or "").startswith("render_error") else "no_gold_tree"] += 1
            row["class"] = it.why or "no_gold_tree"
        else:
            p = pr_of[k]
            row.update({"tree_print": p.status, "eq_p": p.eq_p, "tree_sha": p.tree_sha})
            if p.failure:
                c["tree_print_failed"] += 1
                row["class"] = p.failure
                row["detail"] = {x: p.extra[x] for x in ("unknown_kinds", "tree_error", "env_error",
                                                         "escape_error", "p_parse_error") if x in p.extra}
            else:
                sha = proof_sha(p.printed)
                v = verdict[(str(it.target.key), sha)]
                eq_mc: bool | None = True if p.eq_p else None
                if p.eq_p is False and reparse_fn is not None:
                    rp = reparsed.get((str(it.target.key), sha))
                    eq_mc = (eq_modulo_choice(it.tree, rp.tree) if rp is not None and rp.tree is not None
                             else None)
                    row["reparse"] = None if rp is None else (rp.why or "ok")
                    row["p_diff"] = p.extra.get("p_diff")
                row["eq_p_mod_choice"] = eq_mc
                c["printed"] += 1
                c["eq_p_true"] += p.eq_p is True
                c["eq_p_false"] += p.eq_p is False
                c["eq_p_mod_choice_true"] += eq_mc is True
                c["eq_p_mod_choice_unknown"] += eq_mc is None
                c["printed_identical"] += it.gold_printed is not None and p.printed == it.gold_printed
                c["flat_identical"] += it.flat_text is not None and p.printed == it.flat_text
                c["verdict:" + v.verdict] += 1
                c["accepted"] += v.verdict == V_ACCEPTED
                row.update({"class": v.verdict, "reason": v.reason, "proof_sha": v.proof_sha,
                            "flat_identical": None if it.flat_text is None else p.printed == it.flat_text})
        rows.append(row)
    rate = (lambda key: round(c[key] / n, 6) if n else None)
    acc, failed = rate("accepted"), rate("tree_print_failed")
    pr = c["printed"]
    return {"n_targets": n, "accepted": c["accepted"], "accepted_rate": acc, "pass_at": PASS_AT,
            "pass": acc is not None and acc >= PASS_AT,
            "tree_print_failed": c["tree_print_failed"], "tree_print_failed_rate": failed,
            "refuse_tree_comparisons": failed is None or failed > REFUSE_PRINT_FAILED_ABOVE,
            "no_gold_tree": c["no_gold_tree"], "render_error": c["render_error"], "printed": pr,
            "eq_p": {"uncollapsed": {"true": c["eq_p_true"], "false": c["eq_p_false"],
                                     "rate": round(c["eq_p_true"] / pr, 6) if pr else None},
                     "mod_choice": {"true": c["eq_p_mod_choice_true"], "unknown": c["eq_p_mod_choice_unknown"],
                                    "rate": round(c["eq_p_mod_choice_true"] / pr, 6) if pr else None,
                                    "measured": reparse_fn is not None}},
            "eq_p_false": c["eq_p_false"], "printed_identical": c["printed_identical"],
            "flat_identical": c["flat_identical"],
            "verdicts": {k[8:]: v for k, v in sorted(c.items()) if k.startswith("verdict:")},
            "classes": dict(sorted(collections.Counter(r["class"] for r in rows).items())),
            "print_failure_classes": dict(sorted(collections.Counter(
                r["class"] for r in rows if str(r["class"]).startswith("tree_print_failed")).items())),
            "print_pass": summarize(pres), "verify_counts": vres.counts(), "rows": rows,
            "_prints": pres, "_verify": vres}


# ══ the oracles (shared with tree_k6.py) ═════════════════════════════════════════════════════════
def add_oracle_args(ap: argparse.ArgumentParser) -> None:
    """The two checkouts, the release and the resource grant."""
    ap.add_argument("--release", default=str(RELEASE))
    ap.add_argument("--database-id", default="")
    ap.add_argument("--scmd-bench", default=str(TREE_PRINT_BENCH),
                    help="the tree-print checkout (scmd-bench exp/tree-print): tree_print and the D24 re-parse")
    ap.add_argument("--spec", default="", help=f"default: <--scmd-bench>/{SPEC_REL}")
    ap.add_argument("--verify-scmd-bench", default=str(VERIFY_BENCH),
                    help="the [S43f] verifier's checkout: kernel-mode verdicts")
    ap.add_argument("--verify-spec", default="", help=f"default: <--verify-scmd-bench>/{SPEC_REL}")
    ap.add_argument("--expect-verify-commit", default=VERIFY_COMMIT,
                    help="refuse a verifier checkout at another commit ('' accepts any, and the commit is recorded)")
    ap.add_argument("--jobs", type=int, default=2, help=f"Lean workers at once (1 to {MAX_JOBS})")
    ap.add_argument("--cap-gb", type=int, default=6, help="one Lean worker's memory cap")
    ap.add_argument("--heavy-cap-gb", type=int, default=6, help="a heavy module's worker cap")
    ap.add_argument("--slice", default="treetrain.slice", help="the user slice every Lean worker joins")
    ap.add_argument("--slice-cap-gb", type=int, default=24, help="that slice's total (the grant's)")
    ap.add_argument("--reserve-gb", type=int, default=12)
    ap.add_argument("--request-timeout-s", type=float, default=300.0)
    ap.add_argument("--no-reparse", action="store_true", help="skip D24's re-parse of eq_p-false prints")
    ap.add_argument("--python", default="")


def bind_oracles(a: argparse.Namespace) -> dict[str, Any]:
    """`check_pins` for both checkouts against one release; the bound print / re-parse and verify
    checks. Refuses `--jobs` outside 1..4 and a verifier checkout off the [S43f] commit."""
    from scmd.lean import tree_print as TP
    from scmd.lean import v5e_verify as VV

    if not 1 <= int(a.jobs) <= MAX_JOBS:
        raise SystemExit(f"--jobs {a.jobs}: 1 to {MAX_JOBS} (the stage-2 grant)")
    tp_pins = VV.check_pins(a.scmd_bench, a.spec or str(Path(a.scmd_bench) / SPEC_REL), a.release,
                            expect_database_id=a.database_id or None)
    v_pins = VV.check_pins(a.verify_scmd_bench, a.verify_spec or str(Path(a.verify_scmd_bench) / SPEC_REL),
                           a.release, expect_database_id=tp_pins.database_id)
    if a.expect_verify_commit and v_pins.scmd_bench_commit != a.expect_verify_commit:
        raise SystemExit(f"--verify-scmd-bench {a.verify_scmd_bench} is at {v_pins.scmd_bench_commit[:12]}, "
                         f"not the [S43f] verifier's {a.expect_verify_commit[:12]}")
    caps = {"jobs": int(a.jobs), "cap_gb": a.cap_gb, "heavy_cap_gb": a.heavy_cap_gb,
            "slice_cap_gb": a.slice_cap_gb, "reserve_gb": a.reserve_gb, "slice_name": a.slice,
            "python": a.python or sys.executable}
    print_check = TP.bound_tree_rowcheck(tp_pins, request_timeout_s=a.request_timeout_s, **caps)
    vcheck = VV.bound_rowcheck(v_pins, **caps)
    log = lambda m: print(m, file=sys.stderr, flush=True)  # noqa: E731
    return {"tp_pins": tp_pins, "v_pins": v_pins, "print_check": print_check,
            "verify_fn": lambda cands: VV.verify(cands, check=vcheck, progress=log),
            "reparse_fn": None if a.no_reparse else (lambda xs: TP.reparse_texts(xs, check=print_check,
                                                                                  progress=log)),
            "caps": {k: v for k, v in caps.items() if k != "python"}, "log": log}


def binaries(b: Mapping[str, Any]) -> dict[str, Any]:
    """Which binary each step ran (`tree_print.oracle_binary`)."""
    from scmd.lean.tree_print import oracle_binary
    return {"tree_print": {**oracle_binary(b["tp_pins"].scmd_bench),
                           "steps": ["tree_print", "D24 re-parse (mode syntax)"]},
            "verify": {**oracle_binary(b["v_pins"].scmd_bench),
                       "steps": ["kernel-mode verification (scmd.lean.v5e_verify, [S43f]'s path)"]}}


def write_outputs(out: Path, res: dict[str, Any], b: Mapping[str, Any], doc: dict[str, Any]) -> dict[str, Any]:
    """`rows.jsonl`, `prints.jsonl` (+ meta, the tree-print pins) and `verdicts.jsonl` (+ meta, the
    verifier's pins) beside the summary; returns the summary document."""
    from scmd.lean import tree_print as TP
    from scmd.lean import v5e_verify as VV

    out.mkdir(parents=True, exist_ok=True)
    rows = res.pop("rows")
    pres, vres = res.pop("_prints"), res.pop("_verify")
    (out / "rows.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True, default=str) + "\n"
                                            for r in rows), encoding="utf-8")
    TP.write_prints(out / "prints.jsonl", pres, pins=b["tp_pins"].as_dict())
    if isinstance(vres, VV.VerifyResult):
        if b["caps"].get("slice_name") != VV.SLICE:
            # `verify` reads its workers' CPU off `VV.SLICE`'s cgroup; these workers joined another
            # (shared) slice, so that figure would be some other process's: unmeasured, never estimated
            vres.cpu["workers_s"] = None
        VV.write_verdicts(out / "verdicts.jsonl", vres, b["v_pins"].as_dict())
    return {**doc, **res, "pins": {"tree_print": b["tp_pins"].as_dict(), "verify": b["v_pins"].as_dict()},
            "binaries": binaries(b), "lean_caps": b["caps"], "host": socket.gethostname()}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="tree_gold_control")
    ap.add_argument("--source", choices=("raw", "sidecar"), default="sidecar")
    ap.add_argument("--raw", default="", help="--source raw: X-064 syntax-mode output dir")
    ap.add_argument("--sidecar", default=str(SIDECAR), help="--source sidecar: the scmd-tree/1 sidecar dir")
    ap.add_argument("--config", default=str(CONFIG), help="--source sidecar: the run config whose view "
                    "assembler loads the targets (the tree tiers' arm, `none`)")
    ap.add_argument("--set", action="append", default=[], help="config override k=v, as scmd.train.run")
    ap.add_argument("--host", default="")
    ap.add_argument("--load-seed", type=int, default=20261004, help="scmd.eval.v5e_draw.LOAD_SEED")
    ap.add_argument("--load-epoch", type=int, default=0)
    ap.add_argument("--population", default=str(REPO / "tests" / "fixtures" / "eval_populations_v5e.json"))
    ap.add_argument("--population-key", default="test1000")
    ap.add_argument("--limit", type=int, default=0, help="N targets spread over modules (a validation sample)")
    ap.add_argument("--seed", type=int, default=20261012, help="--limit's module order")
    ap.add_argument("--out", default="", help=f"output dir (default {LEAN_OUT}/gold-control/<UTC stamp>)")
    add_oracle_args(ap)
    a = ap.parse_args(argv)
    from scmd.lean import v5e_verify as VV

    t0 = time.time()
    b = bind_oracles(a)
    pop = population(Path(a.population), a.population_key)

    def target_of(name: str, c: int, module: str, parts: Sequence) -> Any:
        return VV.Target(name, int(c), module, tuple((str(k), p) for k, p in parts))

    info: dict[str, Any] = {}
    if a.source == "raw":
        idx = raw_index(Path(a.raw), {c for _, c in pop})
        if a.limit:
            pop = spread(pop, a.limit, lambda c: idx[c][0] if c in idx else "", a.seed)
        items = raw_items(pop, idx, target_of)
    else:
        from scmd.common.paths import load_host_config
        from scmd.data.tree.assemble import TreeAssembler
        from scmd.data.tree.shard import TreeShard
        from scmd.eval import v5e_draw as D
        from scmd.eval.v5e_cli import _layer
        from scmd.train.run import RunSpec
        from scmd.train.v5e import V5eSource

        src = V5eSource.from_host(load_host_config(a.host or None), RunSpec.load(Path(a.config), list(a.set)))
        pdoc = json.loads(Path(a.population).read_text(encoding="utf-8"))["populations"][a.population_key]
        sh = TreeShard(a.sidecar, view=src.shard, population_sha=pdoc["names_sha256"])
        tree_asm = TreeAssembler(src.asm, sh)
        layer = _layer(a.release, src.shard.manifest["view"]["database_id"])
        if a.limit:
            pop = spread(pop, a.limit, layer.module_of, a.seed)
        splits = src.splits_doc or json.loads((src.shard.dir / "splits.json").read_text("utf-8"))
        rows = D.rows_for(src.shard, splits, [k for k, _ in pop])
        tok, tok_where = D.view_tokenizer(src.shard)
        items = sidecar_items(rows, tree_asm=tree_asm, tok=tok, layer=layer, bare_of=D.bare_resolvers(layer),
                              target_of=target_of, load_seed=a.load_seed, load_epoch=a.load_epoch,
                              flat_text=lambda asm, bare: src.decode(asm.proof, asm, tok=tok, name_parts=layer.parts,
                                                                      bare=bare).text)
        info = {"sidecar_vocab_sha": sh.manifest["vocab_sha"], "sidecar_n_cons": sh.vocab.n_cons,
                "sidecar_n_slots": sh.vocab.n_slots, "arm": src.info.get("arm"), "tokenizer": tok_where,
                "view_id": src.shard.manifest["view"]["view_id"], "load": [a.load_seed, a.load_epoch],
                "config": a.config, "set": list(a.set), "unresolved_holes": tree_asm.unresolved}
    res = control(items, print_check=b["print_check"], verify_fn=b["verify_fn"], reparse_fn=b["reparse_fn"])
    out = Path(a.out or LEAN_OUT / "gold-control" / time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
    doc = {"what": "gold positive control of the code-tree path: gold tree -> tree_print -> kernel-mode verify",
           "not_gated": "Analysis only: nothing here moves a config/gates.toml threshold or edits an [m] figure.",
           "d24": "eq_p is reported uncollapsed (the oracle's) and modulo D12's choice collapse (Lean's re-parse "
                  "of each eq_p-false print, compared in Python); kernel acceptance stays the binding criterion",
           "source": a.source, "raw": a.raw or None, "sidecar": a.sidecar if a.source == "sidecar" else None,
           "population": a.population, "population_key": a.population_key, "limit": a.limit or None,
           "seed": a.seed if a.limit else None, **info}
    doc = write_outputs(out, res, b, doc)
    doc["wall_s"] = round(time.time() - t0, 1)
    (out / "control.json").write_text(json.dumps(doc, indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(json.dumps({k: doc[k] for k in ("n_targets", "accepted", "accepted_rate", "pass", "tree_print_failed_rate",
                                          "refuse_tree_comparisons", "eq_p", "classes")}, indent=1, default=str))
    print(f"-> {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
