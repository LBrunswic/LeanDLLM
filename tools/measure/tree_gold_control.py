"""The code-tree path's gold positive control (X-065): gold trees → `tree_print` → kernel verification.

    # THE control (Step 6): the sidecar's gold trees, rendered exactly as a model's tree would be
    python tools/measure/tree_gold_control.py --source sidecar --limit 50 --jobs 2 \
        --out /data/scmd/scratch/tree-train/lean/gold-control/sample50

    # the Lean half alone: X-064's stored (unstripped) gold trees, no renderer
    python tools/measure/tree_gold_control.py --source raw --raw /data/scmd/data/x064/full-v2/laptop/full-stripon …

WHAT IT ASKS (`doc/tree-train/proposal-sampler-eval.md` §2, §8; workload §4). If the gold proof of a
target, AS A TREE, does not come back through the path every model tree takes — the renderer (names
for global leaves, re-inflated wrappers), Lean's `tree_print`, then the kernel-mode verifier
(`scmd.lean.v5e_verify`, R2's path) under the accept rule a model's tree is scored by — then no model
tree's failure can be read as the model's. So, over the population's targets:
- `accepted_rate` = gold tree's print accepted by the kernel check / targets, PASS at >= 0.99;
- `tree_print_failed_rate` = gold trees the oracle could not print / targets, which REFUSES every
  tree-path comparison above 0.01 (workload §4's refusal list);
- reported beside them: `eq_p` among printed, both as the oracle says it (UNCOLLAPSED) and modulo D12's
  choice collapse (D24: `mod_choice`, from Lean's re-parse of each `eq_p = false` print through
  `"mode": "syntax"`, compared by `scmd.lean.tree_print.eq_modulo_choice`); the print equal to the flat
  path's gold text at the same load; the verifier's verdict classes; the print failure classes.

THE ACCEPT RULE (S50 #20, `--citations`). With `--source sidecar` (default `--citations auto` = on)
every gold print is verified as a model's tree is: through `v5e_verify`'s citation check, under the
gold row's BASE at the eval load (its `slot_consts`, the arm's whole core, the release's
`ambient.jsonl` constants, the target), and its verdict is read back under that BASE's digest — so a
print that names a constant the example did not present (a renderer or `tree_print` artifact) is
`refused_citation` here, as it would be for the model. `--source raw` has no BASE and runs the
pre-S50 rule. `control.json` records which rule ran (`citations`), with the population's
`names_sha256`; v5e-score refuses a control of another rule or population.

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
- `raw`: syntax-mode rows (X-064's full-corpus output, or `syntax_shard run`'s per-module output on
  corpus v6a), the trees as parsed (parens and wrappers kept, names as written). It tests tree_print +
  verify ALONE; a target with no stored row is `no_gold_tree`. `--population all` takes EVERY row of
  `--raw` that has a tree (its `id` as the target name) instead of a committed population.

THE CHECKOUT, NAMED IN THE OUTPUT (`binaries`). `--scmd-bench` and `--spec` (both REQUIRED) run the
print, the D24 re-parse AND the kernel verdicts: at Lean v4.34.0 (corpus v6a) one checkout has both
`"mode": "tree_print"` and the verifier's oracle (scmd-bench `v6/wp-d`, WP-I). `--verify-scmd-bench` /
`--verify-spec` name ANOTHER checkout for the verdicts only (the v4.33.1 split: tree_print on
`exp/tree-print`, verdicts on `~/scmd-bench-probe` at 9491050, the [S43f] verifier's pin — pass
`--expect-verify-commit 9491050a752c471f15a439d74b928492c5501a27` to keep refusing any other commit);
both are bound by `v5e_verify.check_pins` to the same release, and the commit each ran is recorded.
`--audit-mode` is the verifier's (`auto`: the oracle's axiom audit on Init/Std, the command audit
elsewhere). Every Lean worker joins `--slice` (default `treetrain.slice`, the stage-2 grant's 24 GB)
under `--cap-gb` each, with at most `--jobs` (≤ 4) at once.

CORPUS v6 (WP-P3; rulings R1, R22). The verifier runs as `v5e-verify` runs on a v6a release:
- the DENSE-NAME policy (`--dense-names`, default BY RELEASE — `derive` on a scmdb/5 `locals_dense`
  release, `reject` otherwise, `scmd.lean.v5e_dense.resolve_mode`): a gold tree rendered from the
  sidecar is in the view's SERVED names (the build renamed the dump's ORIGINAL names through R1's
  forward map), and kernel mode injects the stored type with the original ones, so each print is
  inverted through the compaction map before the guard and the request (`verify(rewrite=…)`);
- the per-family MEMORY POLICY (`v5e_verify.MemoryPolicy` over `FAMILY_NEED_GB`, the CLI's caps its
  maxima) for BOTH the print and the verdicts (`tree_print.bound_tree_rowcheck(memory=…)`); a
  population holding a module whose family needs more than the run's heavy cap (P2M: R22's 64 GB) is
  REFUSED before any Lean worker starts — a p2m slice control runs with `--heavy-cap-gb 64
  --slice-cap-gb 64`. Both policies are recorded in `control.json` and the verdict meta.

THE TREE CORRUPT CONTROL (`--corrupt K`; R11: gold AND corrupt per view and slice; WP-P3). The
negative control the gold is the positive one for, made as the flat `v5e-draw --gold-corrupt K` makes
it (`scmd.eval.v5e_draw.corrupted_gold`): K near misses of each target's gold TREE, each pointer leaf
moved to another of the example's slots, uniformly, seeded by `(--draw-seed, row, variant)`
(`corrupt_leaf_ids`), rendered, printed and verified exactly as the gold trees are (the same BASE:
the slots are BASE, so only the kernel can reject). A target whose gold tree has no pointer leaf, or
whose example has fewer than two slots, has nothing to move — its "near miss" would be the gold — and
is EXCLUDED and counted, never scored. `control.json` says `kind = "corrupt"` and carries
`n_near_misses`, `n_excluded_no_pointer`, `accepted` and the near misses that never reached a verdict;
v5e-score reads it from `controls/<slice>/tree_corrupt/control.json` as
`eval.<stage>_tree_corrupt_accepted.<slice>`, which must be 0 (`corrupt_accepted_max`), with every
near miss answered.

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
#: [S43f]'s verifier (v4.33.1): every verdict file of that campaign records this checkout and commit
#: (/data/scmd/data/s43f_v1/verdicts/none/seed2/epoch100.jsonl.meta.json `pins`). No longer a default:
#: a v5e re-run passes it as `--verify-scmd-bench` / `--expect-verify-commit` (WP-I).
VERIFY_BENCH_S43F = Path.home() / "scmd-bench-probe"
VERIFY_COMMIT_S43F = "9491050a752c471f15a439d74b928492c5501a27"
CONFIG = REPO / "configs" / "pilot40m-v5e-none.toml"
#: `control.json`'s `kind`: the positive control (every gold tree) or the negative one (`--corrupt K`)
KIND_GOLD, KIND_CORRUPT = "gold", "corrupt"
#: a `--corrupt` target whose gold tree has no pointer leaf to move, or whose example has fewer than
#: two slots (`v5e_cli.EXCLUDED_NO_POINTER`'s rule for the flat control): excluded, counted
EXCLUDED_NO_POINTER = "excluded_no_pointer"
#: the verdicts that ANSWER a near miss (a refusal is an answer: the text was judged and not credited)
ANSWERED = ("accepted", "rejected", "refused_text", "refused_axiom", "refused_citation")


@dataclass(frozen=True)
class GoldItem:
    """One target's gold tree. `target` is a `v5e_verify.Target`; `tree` is None when the source has
    no tree for it (`why` says so); `gold_printed` is a stored print (`raw`) and `flat_text` the flat
    path's gold text at the same load (`sidecar`), when the source has one. `base` is the
    `v5e_verify.Base` the gold row was assembled under (`sidecar` with the citation check: its slots
    at the load, the arm's core, the release's ambient constants), None when the source has none
    (`raw`) or the check is off: its print is then verified under the pre-S50 accept rule."""

    target: Any
    tree: Any
    gold_printed: str | None = None
    why: str | None = None
    flat_text: str | None = None
    base: Any = None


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


def raw_all(raw: Path) -> tuple[list[tuple[str, int]], dict[int, tuple[str, dict]]]:
    """`--population all`: every row of `raw` that has a tree, as `(row id, const id)` in file then row
    order, and the index `raw_items` reads."""
    pop: list[tuple[str, int]] = []
    idx: dict[int, tuple[str, dict]] = {}
    for f in sorted(raw.glob("*.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines()[1:]:
            if not line.strip():
                continue
            r = json.loads(line)
            c = r.get("c")
            if c is None or not r.get("syntax") or int(c) in idx:
                continue
            idx[int(c)] = (f.stem, r)
            pop.append((str(r.get("id", c)), int(c)))
    return pop, idx


def by_family(rows: Sequence[Mapping[str, Any]]) -> dict[str, dict[str, int]]:
    """The control's counts per corpus family (`v5e_verify.family_of_module`): targets, printed,
    `eq_p`, printed text identical to the stored print, kernel-accepted, print failures."""
    from scmd.lean.v5e_verify import V_ACCEPTED, family_of_module

    out: dict[str, dict[str, int]] = {}
    for r in rows:
        f = out.setdefault(family_of_module(str(r.get("module") or "")),
                           {"n": 0, "printed": 0, "eq_p": 0, "printed_identical": 0, "accepted": 0,
                            "tree_print_failed": 0, "escapes": 0})
        f["n"] += 1
        f["printed"] += r.get("tree_print") == "printed"
        f["eq_p"] += r.get("eq_p") is True
        f["printed_identical"] += bool(r.get("printed_identical"))
        f["accepted"] += r.get("class") == V_ACCEPTED
        f["tree_print_failed"] += str(r.get("class", "")).startswith("tree_print_failed")
        f["escapes"] += int(r.get("escapes") or 0)
    return dict(sorted(out.items()))


CDOT = [["s", "Lean"], ["s", "Parser"], ["s", "Term"], ["s", "cdot"]]


def strip_paren_model(t: Sequence) -> list:
    """The positionless tree with every `Term.paren` replaced by its term EXCEPT one that scopes a `·`
    (a `Term.cdot` under it before any nested paren): the data builder's rule (`scmd.data.tree.canon`
    `rewrite`, view §1.2 — that paren stays as `⟨cdot-paren⟩` and is written back as the paren), so the
    tree has the shape a MODEL's tree has. Dropping a cdot-scoping paren changes the term (`(· ▸ rfl)` vs
    `· ▸ rfl`), which no printer can recover."""
    from scmd.lean.tree_print import PAREN

    def free_cdot(n: Sequence) -> bool:
        if n[0] != "node":
            return False
        if n[1] == CDOT:
            return True
        if n[1] == PAREN:
            return False
        return any(free_cdot(c) for c in n[2])

    if t[0] != "node":
        return list(t)
    if t[1] == PAREN and len(t[2]) == 3 and not free_cdot(t[2][1]):
        return strip_paren_model(t[2][1])
    return ["node", t[1], [strip_paren_model(c) for c in t[2]]]


def raw_items(pop: Sequence[tuple[str, int]], idx: Mapping[int, tuple[str, dict]],
              target_of: Callable[[str, int, str, Sequence], Any], *, strip: bool = False) -> list[GoldItem]:
    """`strip`: the tree's `Term.paren`s removed first, except a `·`-scoping one (`strip_paren_model`),
    the shape a model's tree has — Lean's parenthesizer has to restore them."""
    out = []
    for name, c in pop:
        hit = idx.get(c)
        if hit is None or not hit[1].get("syntax"):
            out.append(GoldItem(target_of(name, c, hit[0] if hit else "", hit[1]["const"] if hit else []),
                                None, None, "no_gold_tree"))
            continue
        module, r = hit
        tree = positionless(r["syntax"])
        out.append(GoldItem(target_of(name, c, module, r["const"]), strip_paren_model(tree) if strip else tree,
                            r.get("printed")))
    return out


def corrupt_leaf_ids(ids: Sequence[int], *, v_out: int, k_real: int, k: int, draw_seed: int,
                     row: int) -> list[list[int]]:
    """`k` NEAR MISSES of a gold tree's per-load leaf ids (`TreeAssembler.assemble`'s third value):
    every POINTER leaf — an id in `[v_out, v_out + k_real)` — moved to another of the example's
    `k_real` slots, uniformly, one `random.Random(target_seed(draw_seed, "corrupt:<row>:<variant>"))`
    per variant over the leaves in pre-order: `scmd.eval.v5e_draw.corrupted_gold`'s rule, on the
    tree's leaves instead of the flat proof's positions. `[]` when the tree has no pointer leaf or the
    example fewer than two slots: there is nothing to move, and the "near miss" would be the gold."""
    import random

    from scmd.eval.v5e_draw import target_seed

    if k_real < 2 or not any(v_out <= x < v_out + k_real for x in ids):
        return []
    out = []
    for v in range(int(k)):
        rng = random.Random(target_seed(draw_seed, f"corrupt:{row}:{v}"))
        new = [int(x) for x in ids]
        for i, x in enumerate(new):
            if v_out <= x < v_out + k_real:
                j = x - v_out
                new[i] = v_out + rng.choice([s for s in range(k_real) if s != j])
        out.append(new)
    return out


def sidecar_items(rows: Sequence[tuple[str, int]], *, tree_asm: Any, tok: Any, layer: Any,
                  bare_of: Callable[[int], Any], target_of: Callable[[str, int, str, Sequence], Any],
                  load_seed: int, load_epoch: int,
                  flat_text: Callable[[Any, Any], str] | None = None,
                  citations: bool = True, ambient: Sequence[int] = (), corrupt: int = 0,
                  draw_seed: int = 1) -> list[GoldItem]:
    """The gold trees as a model's would be rendered. `rows` are `(population key, view row)`
    (`scmd.eval.v5e_draw.rows_for`); `tree_asm` a `TreeAssembler` over the run's view assembler and the
    sidecar. Per target: the load `(load_seed, load_epoch)`, its per-load leaf ids, a `NameResolver`
    over them, `render.to_plain`, then the one JSON path (`render.to_lean_json`). A tree that cannot be
    rendered is counted (`render_error:<type>`), never dropped. `flat_text(assembled, bare)` is the flat
    path's gold text at the same load, recorded for comparison (`flat_identical`). `citations`
    (S50 #20): each item carries its BASE — `v5e_verify.Base.build(target, slot_consts at the load,
    the arm's whole core, ambient)`, the BASE a model's tree for that row is verified under — so the
    print is credited only through the citation check.

    `corrupt = K > 0` (the TREE CORRUPT control, module docstring): each row gives its K near misses
    (`corrupt_leaf_ids` over the load's leaf ids, `draw_seed`), each rendered under the same BASE as
    the gold — or ONE `EXCLUDED_NO_POINTER` item when there is nothing to move. No flat text."""
    from scmd.data.tree import render
    from scmd.lean.v5e_verify import Base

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
        base = (Base.build(c, list(a.slot_consts), list(va.arm.core or ()), name_parts=layer.parts,
                           ambient=ambient) if citations else None)
        variants = [list(ids)]
        if corrupt:
            variants = corrupt_leaf_ids(ids, v_out=int(lay.v_out), k_real=len(a.slot_consts), k=int(corrupt),
                                        draw_seed=int(draw_seed), row=int(i))
            if not variants:
                out.append(GoldItem(t, None, None, EXCLUDED_NO_POINTER))
                continue
        for vids in variants:
            try:
                tree = render.to_lean_json(render.to_plain(ex, vocab, tok=tok, names=names, leaf_ids=vids))
            except Exception as e:  # noqa: BLE001 — a tree the renderer refuses is a counted failure
                out.append(GoldItem(t, None, None, f"render_error:{type(e).__name__}: {str(e)[:160]}"))
                continue
            ft = None
            if flat_text is not None and not corrupt:
                try:
                    ft = flat_text(a, bare)
                except Exception:  # noqa: BLE001 — the flat text is a comparison, not the control
                    ft = None
            out.append(GoldItem(t, tree, None, None, ft, base))
    return out


def control(items: Sequence[GoldItem], *, print_check: Callable, verify_fn: Callable[..., Any],
            reparse_fn: Callable[[list], Mapping] | None = None) -> dict[str, Any]:
    """Print every gold tree, verify every print, and reduce. `print_check` is a bound `tree_print`
    rowcheck; `verify_fn(candidates)` is `v5e_verify.verify` bound to the verifier's check;
    `reparse_fn([(target, text)])` is `tree_print.reparse_texts` bound to the tree-print checkout (D24;
    None: `mod_choice` is not measured). Stubs in tests. `_prints`/`_verify` are the raw results, for
    `write_outputs`. S50 #20: an item with a `base` is handed to `verify_fn` as `(target, text, base)`
    — the citation check runs on it, and its verdict is read back under that BASE's digest — and one
    without as `(target, text)`, the pre-S50 rule. `citations` in the result says which rule ran:
    `on` (every verified print had a BASE), `off` (none had), `mixed`."""
    from scmd.lean.tree_print import eq_modulo_choice
    from scmd.lean.v5e_verify import V_ACCEPTED, proof_sha

    have = [k for k, it in enumerate(items) if it.tree is not None]
    pres = print_trees([PrintItem(k, items[k].target, items[k].tree) for k in have], check=print_check)
    pr_of = {k: pres.for_item(j) for j, k in enumerate(have)}
    cands = [((items[k].target, p.printed) if items[k].base is None else
              (items[k].target, p.printed, items[k].base))
             for k, p in pr_of.items() if p.printed is not None]
    n_based = sum(1 for x in cands if len(x) > 2)
    vres = verify_fn(cands)
    verdict = {(c.target, c.proof_sha, getattr(c, "base", None)): c for c in vres.checked}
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
            why = it.why or "no_gold_tree"
            c["render_error" if why.startswith("render_error") else
              "excluded" if why == EXCLUDED_NO_POINTER else "no_gold_tree"] += 1
            row["class"] = why
        else:
            p = pr_of[k]
            row.update({"tree_print": p.status, "eq_p": p.eq_p, "tree_sha": p.tree_sha,
                        "escapes": p.extra.get("escapes"), "guards": p.guards})
            if p.failure:
                c["tree_print_failed"] += 1
                row["class"] = p.failure
                row["detail"] = {x: p.extra[x] for x in ("unknown_kinds", "tree_error", "env_error",
                                                         "escape_error", "p_parse_error") if x in p.extra}
            else:
                sha = proof_sha(p.printed)
                v = verdict[(str(it.target.key), sha, None if it.base is None else it.base.digest)]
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
                row["printed_identical"] = None if it.gold_printed is None else p.printed == it.gold_printed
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
            "citations": "on" if cands and n_based == len(cands) else "off" if not n_based else "mixed",
            "n_verified_with_base": n_based, "refused_citation": c["verdict:refused_citation"],
            "pass": acc is not None and acc >= PASS_AT,
            "tree_print_failed": c["tree_print_failed"], "tree_print_failed_rate": failed,
            "refuse_tree_comparisons": failed is None or failed > REFUSE_PRINT_FAILED_ABOVE,
            "no_gold_tree": c["no_gold_tree"], "render_error": c["render_error"], "excluded": c["excluded"],
            "printed": pr,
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
            "by_family": by_family(rows),
            "print_pass": summarize(pres), "verify_counts": vres.counts(), "rows": rows,
            "_prints": pres, "_verify": vres}


# ══ the oracles (shared with tree_k6.py) ═════════════════════════════════════════════════════════
def add_oracle_args(ap: argparse.ArgumentParser) -> None:
    """The two checkouts, the release and the resource grant."""
    ap.add_argument("--release", default=str(RELEASE))
    ap.add_argument("--database-id", default="")
    ap.add_argument("--scmd-bench", required=True,
                    help="the scmd-bench checkout with \"mode\": \"tree_print\" (v4.34.0: v6/wp-d): tree_print, "
                         "the D24 re-parse, and the kernel verdicts unless --verify-scmd-bench names another")
    ap.add_argument("--spec", required=True, help="its spec for the release's database (node1 paths)")
    ap.add_argument("--verify-scmd-bench", default="",
                    help="ANOTHER checkout for the kernel verdicts only (default: --scmd-bench; the v4.33.1 "
                         f"[S43f] verifier was {VERIFY_BENCH_S43F} at {VERIFY_COMMIT_S43F[:7]})")
    ap.add_argument("--verify-spec", default="", help="its spec (default: --spec)")
    ap.add_argument("--expect-verify-commit", default="",
                    help="refuse a verifier checkout at another commit ('' accepts any; the commit is recorded)")
    ap.add_argument("--audit-mode", choices=("auto", "command", "oracle"), default="auto",
                    help="the verifier's axiom audit (v5e_verify.audit_mode_for; auto: oracle on Init/Std)")
    ap.add_argument("--jobs", type=int, default=2, help=f"Lean workers at once (1 to {MAX_JOBS})")
    ap.add_argument("--cap-gb", type=int, default=6, help="one Lean worker's memory cap")
    ap.add_argument("--heavy-cap-gb", type=int, default=6, help="a heavy module's worker cap")
    ap.add_argument("--slice", default="treetrain.slice", help="the user slice every Lean worker joins")
    ap.add_argument("--slice-cap-gb", type=int, default=24, help="that slice's total (the grant's)")
    ap.add_argument("--reserve-gb", type=int, default=12)
    ap.add_argument("--request-timeout-s", type=float, default=None,
                    help="scmd-bench's per-request limit (K10, exp/tree-print only); off by default")
    ap.add_argument("--no-reparse", action="store_true", help="skip D24's re-parse of eq_p-false prints")
    ap.add_argument("--dense-names", choices=("reject", "derive"), default=None,
                    help="R1, as v5e-verify: `derive` inverts the compaction map on each print before the "
                         "kernel check, `reject` checks it as printed; DEFAULT by release (derive on a "
                         "scmdb/5 locals_dense release, reject otherwise); the effective policy is recorded")
    ap.add_argument("--no-served-check", action="store_true",
                    help="--dense-names derive: do not read text/rows.jsonl to check each map's derivation")
    ap.add_argument("--python", default="")


def bind_oracles(a: argparse.Namespace) -> dict[str, Any]:
    """`check_pins` for both checkouts against one release; the bound print / re-parse and verify
    checks, under ONE per-family `MemoryPolicy` (the caps' maxima) and the release's dense-name policy
    (module docstring, "CORPUS v6"). Refuses `--jobs` outside 1..4 and a verifier checkout off the
    expected commit."""
    from functools import partial

    from scmd.lean import tree_print as TP
    from scmd.lean import v5e_dense as VD
    from scmd.lean import v5e_verify as VV

    if not 1 <= int(a.jobs) <= MAX_JOBS:
        raise SystemExit(f"--jobs {a.jobs}: 1 to {MAX_JOBS} (the stage-2 grant)")
    tp_pins = VV.check_pins(a.scmd_bench, a.spec, a.release, expect_database_id=a.database_id or None)
    v_pins = (tp_pins if not a.verify_scmd_bench else
              VV.check_pins(a.verify_scmd_bench, a.verify_spec or a.spec, a.release,
                            expect_database_id=tp_pins.database_id))
    if a.expect_verify_commit and v_pins.scmd_bench_commit != a.expect_verify_commit:
        raise SystemExit(f"--verify-scmd-bench {a.verify_scmd_bench} is at {v_pins.scmd_bench_commit[:12]}, "
                         f"not the expected {a.expect_verify_commit[:12]}")
    caps = {"jobs": int(a.jobs), "cap_gb": a.cap_gb, "heavy_cap_gb": a.heavy_cap_gb,
            "slice_cap_gb": a.slice_cap_gb, "reserve_gb": a.reserve_gb, "slice_name": a.slice,
            "python": a.python or sys.executable}
    memory = VV.MemoryPolicy(cap_gb=int(a.cap_gb), heavy_cap_gb=int(a.heavy_cap_gb),
                             slice_cap_gb=int(a.slice_cap_gb))
    dense = VD.resolve_mode(a.dense_names, a.release)
    rewrite = (None if dense["effective"] == "reject" else
               partial(VD.invert_candidates, scmd_bench=v_pins.scmd_bench, release=a.release,
                       python=a.python or sys.executable, served_check=not a.no_served_check))
    print_check = TP.bound_tree_rowcheck(tp_pins, request_timeout_s=a.request_timeout_s, memory=memory, **caps)
    vcheck = VV.bound_rowcheck(v_pins, memory=memory, **caps)
    log = lambda m: print(m, file=sys.stderr, flush=True)  # noqa: E731
    return {"tp_pins": tp_pins, "v_pins": v_pins, "print_check": print_check,
            "verify_fn": lambda cands: VV.verify(cands, check=vcheck, progress=log, memory=memory,
                                                 audit_mode=str(getattr(a, "audit_mode", "command")),
                                                 rewrite=rewrite),
            "reparse_fn": None if a.no_reparse else (lambda xs: TP.reparse_texts(xs, check=print_check,
                                                                                  progress=log)),
            "caps": {k: v for k, v in caps.items() if k != "python"}, "log": log,
            "memory": memory, "dense": dense}


def refuse_too_heavy(items: Sequence[GoldItem], memory: Any) -> None:
    """R22: refuse, before any Lean worker starts, a population holding a module whose family needs
    more than the heavy cap this run can give it (`MemoryPolicy.too_heavy`): every such print and
    verdict would be a failure saying nothing about the tree path."""
    heavy = sorted({why for it in items if (why := memory.too_heavy(it.target.module)) is not None})
    if heavy:
        raise SystemExit(f"{len(heavy)} module(s) of this population cannot be sized under the run's caps, "
                         f"e.g. {heavy[0]}; give the family its need (R22: a p2m slice control runs with "
                         "--heavy-cap-gb 64 --slice-cap-gb 64)")


def binaries(b: Mapping[str, Any]) -> dict[str, Any]:
    """Which binary each step ran (`tree_print.oracle_binary`)."""
    from scmd.lean.tree_print import oracle_binary
    return {"tree_print": {**oracle_binary(b["tp_pins"].scmd_bench),
                           "steps": ["tree_print", "D24 re-parse (mode syntax)"]},
            "verify": {**oracle_binary(b["v_pins"].scmd_bench),
                       "steps": ["kernel-mode verification (scmd.lean.v5e_verify, [S43f]'s path)"]}}


def corrupt_summary(res: Mapping[str, Any], *, n_targets: int, k: int, draw_seed: int) -> dict[str, Any]:
    """`control`'s result over `--corrupt` items, restated as the negative control: `n_targets` the
    population's targets, `n_near_misses` the scored near misses (items less the excluded ones),
    `unanswered` those that never reached a verdict (`ANSWERED`) — a render error, a print failure,
    an unverified or too-heavy verdict — and `pass` iff none was accepted, every one was answered and
    there was at least one (an all-excluded control is no evidence)."""
    excluded = int(res["excluded"])
    n = int(res["n_targets"]) - excluded
    answered = sum(int(v) for key, v in res["verdicts"].items() if key in ANSWERED)
    unanswered = n - answered
    return {"kind": KIND_CORRUPT, "corrupt_k": int(k), "draw_seed": int(draw_seed), "n_targets": int(n_targets),
            "n_near_misses": n, "n_excluded_no_pointer": excluded, "unanswered": unanswered,
            "unverified": int(res["verdicts"].get("unverified", 0)) + int(res["verdicts"].get("module_too_heavy", 0)),
            "accepted_rate": None, "pass_at": None, "corrupt_accepted_max": 0,
            "pass": n > 0 and unanswered == 0 and int(res["accepted"]) == 0}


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
        VV.write_verdicts(out / "verdicts.jsonl", vres, b["v_pins"].as_dict(),
                          extra={"citations": res.get("citations"), "memory": b["memory"].as_dict(),
                                 "dense_names_policy": b["dense"]})
    return {**doc, **res, "pins": {"tree_print": b["tp_pins"].as_dict(), "verify": b["v_pins"].as_dict()},
            "binaries": binaries(b), "lean_caps": b["caps"], "memory": b["memory"].as_dict(),
            "dense_names_policy": b["dense"], "host": socket.gethostname()}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="tree_gold_control")
    ap.add_argument("--source", choices=("raw", "sidecar"), default="sidecar")
    ap.add_argument("--raw", default="", help="--source raw: X-064 syntax-mode output dir")
    ap.add_argument("--strip-paren", action="store_true",
                    help="--source raw: hand over each tree with its `Term.paren`s removed, except a "
                         "`·`-scoping one (the data builder's rule: a model's tree)")
    ap.add_argument("--sidecar", default=str(SIDECAR), help="--source sidecar: the scmd-tree/1 sidecar dir")
    ap.add_argument("--config", default=str(CONFIG), help="--source sidecar: the run config whose view "
                    "assembler loads the targets (the tree tiers' arm, `none`)")
    ap.add_argument("--set", action="append", default=[], help="config override k=v, as scmd.train.run")
    ap.add_argument("--host", default="")
    ap.add_argument("--load-seed", type=int, default=20261004, help="scmd.eval.v5e_draw.LOAD_SEED")
    ap.add_argument("--load-epoch", type=int, default=0)
    ap.add_argument("--population", default=str(REPO / "tests" / "fixtures" / "eval_populations_v5e.json"),
                    help="a committed population fixture, or `all` (--source raw: every row of --raw)")
    ap.add_argument("--population-key", default="test1000")
    ap.add_argument("--limit", type=int, default=0, help="N targets spread over modules (a validation sample)")
    ap.add_argument("--seed", type=int, default=20261012, help="--limit's module order")
    ap.add_argument("--out", default="", help=f"output dir (default {LEAN_OUT}/gold-control/<UTC stamp>)")
    ap.add_argument("--corrupt", type=int, default=0,
                    help="the TREE CORRUPT control (R11): K near misses of each gold tree (a pointer leaf "
                         "moved to another slot), --source sidecar only; control.json kind = corrupt")
    ap.add_argument("--draw-seed", type=int, default=1, help="--corrupt's seed (v5e-draw's --draw-seed)")
    ap.add_argument("--citations", choices=("auto", "on", "off"), default="auto",
                    help="S50 #20: verify each gold print through the citation check under its gold row's "
                         "BASE (`on`; `auto` = on for --source sidecar, the only source with a BASE) or "
                         "under the pre-S50 accept rule (`off`; `auto` for --source raw). Recorded as "
                         "control.json `citations`; a stanza with verify_citations = \"on\" reads only `on`")
    add_oracle_args(ap)
    a = ap.parse_args(argv)
    from scmd.lean import v5e_verify as VV

    cite = ("on" if a.source == "sidecar" else "off") if a.citations == "auto" else a.citations
    if a.corrupt < 0:
        raise SystemExit(f"--corrupt {a.corrupt}: K >= 1 near misses per target, or 0 for the gold control")
    if a.corrupt and a.source != "sidecar":
        raise SystemExit("--corrupt needs --source sidecar: a near miss moves a pointer leaf to another of "
                         "the example's slots, and a raw syntax row has no slot assembly")
    if cite == "on" and a.source != "sidecar":
        raise SystemExit("--citations on needs --source sidecar: a raw syntax row has no BASE (no slot "
                         "assembly), so its print can only be verified under the pre-S50 rule")

    t0 = time.time()
    b = bind_oracles(a)
    if a.population == "all" and a.source != "raw":
        raise SystemExit("--population all is --source raw's (every row of --raw)")
    pop = population(Path(a.population), a.population_key) if a.population != "all" else []
    names_sha256 = None if a.population == "all" else (
        json.loads(Path(a.population).read_text(encoding="utf-8"))["populations"][a.population_key]
        .get("names_sha256"))

    def target_of(name: str, c: int, module: str, parts: Sequence) -> Any:
        return VV.Target(name, int(c), module, tuple((str(k), p) for k, p in parts))

    info: dict[str, Any] = {}
    if a.source == "raw":
        if a.population == "all":
            pop, idx = raw_all(Path(a.raw))
        else:
            idx = raw_index(Path(a.raw), {c for _, c in pop})
        if a.limit:
            pop = spread(pop, a.limit, lambda c: idx[c][0] if c in idx else "", a.seed)
        items = raw_items(pop, idx, target_of, strip=a.strip_paren)
    else:
        from scmd.common.paths import load_host_config
        from scmd.data.tree.assemble import TreeAssembler
        from scmd.data.tree.shard import TreeShard
        from scmd.eval import v5e_draw as D
        from scmd.eval.v5e_cli import _layer, release_ambient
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
                                                                      bare=bare).text,
                              citations=cite == "on", ambient=release_ambient(a.release),
                              corrupt=int(a.corrupt), draw_seed=int(a.draw_seed))
        info = {"sidecar_vocab_sha": sh.manifest["vocab_sha"], "sidecar_n_cons": sh.vocab.n_cons,
                "sidecar_n_slots": sh.vocab.n_slots, "arm": src.info.get("arm"), "tokenizer": tok_where,
                "view_id": src.shard.manifest["view"]["view_id"], "load": [a.load_seed, a.load_epoch],
                "config": a.config, "set": list(a.set), "unresolved_holes": tree_asm.unresolved}
    refuse_too_heavy(items, b["memory"])
    res = control(items, print_check=b["print_check"], verify_fn=b["verify_fn"], reparse_fn=b["reparse_fn"])
    kind = KIND_CORRUPT if a.corrupt else KIND_GOLD
    if a.corrupt:
        res.update(corrupt_summary(res, n_targets=len(pop), k=int(a.corrupt), draw_seed=int(a.draw_seed)))
    out = Path(a.out or LEAN_OUT / f"{kind}-control" / time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
    doc = {"what": ("gold positive control of the code-tree path: gold tree -> tree_print -> kernel-mode verify"
                    if not a.corrupt else
                    "corrupt negative control of the code-tree path: near misses of each gold tree (a pointer "
                    "leaf moved to another slot) -> tree_print -> kernel-mode verify; none may be accepted"),
           "kind": kind,
           "not_gated": "Analysis only: nothing here moves a config/gates.toml threshold or edits an [m] figure.",
           "d24": "eq_p is reported uncollapsed (the oracle's) and modulo D12's choice collapse (Lean's re-parse "
                  "of each eq_p-false print, compared in Python); kernel acceptance stays the binding criterion",
           "source": a.source, "raw": a.raw or None, "strip_paren": bool(a.strip_paren), "sidecar": a.sidecar if a.source == "sidecar" else None,
           "population": a.population, "population_key": a.population_key, "limit": a.limit or None,
           "names_sha256": names_sha256, "citations_requested": cite,
           "seed": a.seed if a.limit else None, **info}
    doc = write_outputs(out, res, b, doc)
    doc["wall_s"] = round(time.time() - t0, 1)
    (out / "control.json").write_text(json.dumps(doc, indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8")
    VV.write_sha256_sidecar(out / "control.json")
    print(json.dumps({k: doc[k] for k in ("kind", "n_targets", "accepted", "accepted_rate", "pass",
                                          "tree_print_failed_rate", "refuse_tree_comparisons", "eq_p", "classes",
                                          "by_family", *(("n_near_misses", "n_excluded_no_pointer", "unanswered")
                                                         if a.corrupt else ()))},
                     indent=1, default=str))
    print(f"-> {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
