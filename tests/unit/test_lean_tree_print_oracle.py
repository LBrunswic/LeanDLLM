"""`scmd.lean.tree_print` against the REAL oracle: scmd-bench `exp/tree-print`'s `"mode": "tree_print"`,
then the unchanged kernel-mode verifier, on stored gold trees.

`measure` tier: it reads X-064's full-corpus syntax-mode rows and the Phase B release, and runs a
scmd-bench checkout with the mode. The subject defaults to node1's paths and is overridden by
`SCMD_TREE_PRINT_SUBJECT=<release>:<scmd-bench checkout>:<spec>`. A selected tier whose subject is
missing FAILS rather than skips.

What it pins (node1, 2026-10-12, scmd-bench exp/tree-print): a gold tree handed over AS A TREE
prints as exactly the text syntax mode printed for it, that text is accepted by the kernel check
with the axiom audit, an identical tree is printed once, and a tree with a kind no parser has is
`bad_tree`, never a text.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from scmd.lean import tree_print as TP
from scmd.lean import v5e_verify as VV

pytestmark = pytest.mark.measure

DEFAULT = ("/data/scmd/scratch/v5e/ml/release-b5:/home/maxbrain/scmd-bench-tree-print:"
           "/home/maxbrain/scmd-bench-tree-print/corpora/v5e-mathlibonly.toml")
RAW = Path("/data/scmd/data/x064/full-v2/raw/hyperlolipop")
#: light modules (logged build time under 3 s, `config/elab-weights-v4.33.1.tsv`), 2 rows each
MODULES = ("Mathlib.Data.Bool.Basic", "Mathlib.Logic.Basic", "Mathlib.Order.Basic")


@pytest.fixture(scope="module")
def oracle():
    release, bench, spec = os.environ.get("SCMD_TREE_PRINT_SUBJECT", DEFAULT).split(":")
    for p in (release, bench, spec, str(RAW)):
        assert Path(p).exists(), f"{p} is missing: set SCMD_TREE_PRINT_SUBJECT=<release>:<checkout>:<spec>"
    pins = VV.check_pins(bench, spec, release)
    return pins, TP.bound_tree_rowcheck(pins, jobs=1, request_timeout_s=300), VV.bound_rowcheck(pins, jobs=1)


def _gold():
    out = []
    for m in MODULES:
        rows = [json.loads(l) for l in (RAW / f"{m}.jsonl").read_text().splitlines()[1:]]
        rows = [r for r in rows if r.get("syntax") and isinstance(r.get("printed"), str)][:2]
        assert len(rows) == 2, m
        out += [(m, r) for r in rows]
    return out


def test_gold_trees_print_as_stored_and_verify(oracle):
    pins, check, vcheck = oracle
    gold = _gold()
    tg = [VV.Target(r["id"], int(r["c"]), m, tuple((k, p) for k, p in r["const"])) for m, r in gold]
    items = [TP.PrintItem(i, t, TP.positionless(r["syntax"])) for i, (t, (_, r)) in enumerate(zip(tg, gold))]
    items.append(TP.PrintItem("dup", tg[0], TP.positionless(gold[0][1]["syntax"])))
    bad = TP.positionless(gold[0][1]["syntax"])
    bad = ["node", [["s", "NoSuch"], ["s", "kind"]], bad[2]]
    items.append(TP.PrintItem("bad", tg[0], bad))
    res = TP.print_trees(items, check=check)
    assert res.n_unique == len(gold) + 1
    for i, (_, r) in enumerate(gold):
        p = res.for_item(i)
        assert p.status == "printed" and p.eq_p is True and p.printed == r["printed"], (r["id"], p)
    assert res.for_item(len(gold)) is res.for_item(0)
    b = res.for_item(len(gold) + 1)
    assert b.failure == "tree_print_failed:bad_tree" and b.extra["unknown_kinds"] == ["NoSuch.kind"]
    v = VV.verify([(t, res.for_item(i).printed) for i, t in enumerate(tg)], check=vcheck)
    assert v.counts() == {VV.V_ACCEPTED: len(gold)}, v.checked
