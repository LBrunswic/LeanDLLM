"""#26 GrammarContractClaim: the built sidecar's grammar, tabulated, and the build's own contract check over
every row.

`expand` (scmd/data/tree/vocab.py:199-252) is string surgery over slot keys; the Lean `Grammar.expand` is not
reimplemented from it but INSTANTIATED by this table: for every (constructor, slot) pair at a constructor node of
any row of the sidecar, `vocab.expand(c, s)` as `[slot, auto, chained]` triples (the vocabulary loaded by the
reader's own `VB.load(..., expect_sha=manifest.vocab_sha)`). Then the build's own contract check,
`scmd.data.tree.build.grammar_check(example, vocab)`, over EVERY row (`TreeShard.example`), counted. The Lean
reader (`Smoke/Evidence.lean`) evaluates `grammarOk` — the Lean statement of the contract, with its own reading of
a node's children (`childSpecs`: ordered by `child`, chained iff `after` is the previous sibling) — over the rows
it reads from the sidecar's bytes, against this table. Read-only.

    PYTHONNOUSERSITE=1 PYTHONPATH=/home/maxbrain/LeanDLLM-lp2 ~/miniconda3/envs/scmd/bin/python \
        lean/scmd-lp/tools/evidence/grammar_table.py --out /data/scmd/scratch/v6/lp-evidence/grammar_table.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sidecar", default="/data/scmd/scratch/tree-train/sidecar")
    ap.add_argument("--out", default="", help="write the document here too (stdout always)")
    a = ap.parse_args()
    from scmd.data.tree.build import grammar_check
    from scmd.data.tree.shard import TreeShard

    ts = TreeShard(a.sidecar)
    v = ts.vocab
    cons, slot = np.asarray(ts.cols["cons"]), np.asarray(ts.cols["slot"])
    m = cons >= 0
    pairs = sorted(set(zip(cons[m].tolist(), slot[m].tolist())))
    table = []
    for c, s in pairs:
        table.append([int(c), int(s), [[k.slot, k.auto, bool(k.chained)] for k in v.expand(int(c), int(s))]])
    bad = []
    for i in range(len(ts)):
        r = grammar_check(ts.example(i), v)
        if r is not None:
            bad.append([i, r])
    out = {"format": "scmd-lp-evidence/grammar-table/1", "sidecar": a.sidecar,
           "vocab_sha": ts.manifest["vocab_sha"], "n_cons": v.n_cons, "n_slots": v.n_slots,
           "n_rows": len(ts), "n_nodes": int(len(cons)), "n_pairs": len(table),
           "python_grammar_check_failures": len(bad), "python_first_failures": bad[:20], "expand": table}
    if a.out:
        Path(a.out).write_text(json.dumps(out, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({k: x for k, x in out.items() if k != "expand"}, sort_keys=True))


if __name__ == "__main__":
    main()
