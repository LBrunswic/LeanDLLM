"""`[S43d].surface_probe_auc_max`: can a gold slot be told from a distractor without reading it as Lean?

The pre-registered probes (`config/gates.toml` [S43d], written before any v5d view existed):
- `bank_regex`: the corpus_v5c review's fixed regex (`doc/corpus-review-2026-09-28/tmp/distractors/
  extras.py`, `HYP`), copied verbatim. On v5c it reached P(gold | match) = 0.965;
- `rest_begins_colon`: the rest starts with ` : ` (TPR 1.0 at FPR 0.147 on v5c);
- `slot_len`: the slot's length in tokens;
- `n_reference_tokens`: how many reference tokens (the anonymous constant) the slot holds.

Each is scored over the slots of assembled instances at the curriculum ENDPOINT (the last epoch),
seed 0, at most `n_rows` rows: the AUC of the probe's value for gold slots against distractor slots
(Mann-Whitney, ties counted half). A probe can separate in either direction, so the gated number is
`max(AUC, 1 - AUC)`, which is stricter than the raw AUC; both are reported.

NOT the builder's code path: the instances come from `scmd.data.dataset.ScmdDataset`, the training
path, over the built shard and its universe sidecar.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

#: verbatim from the v5c review (`extras.py:17`, `bm25_probe.py:39`, `assemble_offline.py:80`)
BANK_REGEX = re.compile(r'^ : (?:∀ |[({\[⦃][^)}\]⦄]*[)}\]⦄] → )|Type u_\d|Sort u_\d|nat_lit|\binst : |\bself : ')

PROBES = ("bank_regex", "rest_begins_colon", "slot_len", "n_reference_tokens")


def auc(pos: list[float], neg: list[float]) -> float | None:
    """P(a gold value > a distractor value), ties counting half (Mann-Whitney U / n1 n2)."""
    if not pos or not neg:
        return None
    allv = sorted([(v, 1) for v in pos] + [(v, 0) for v in neg])
    rank_sum, i = 0.0, 0
    while i < len(allv):
        j = i
        while j < len(allv) and allv[j][0] == allv[i][0]:
            j += 1
        avg = (i + 1 + j) / 2.0
        rank_sum += avg * sum(1 for k in range(i, j) if allv[k][1] == 1)
        i = j
    n1, n2 = len(pos), len(neg)
    return (rank_sum - n1 * (n1 + 1) / 2.0) / (n1 * n2)


def surface_probes(ds: Any, tok: Any, *, anon_id: int | None, n_rows: int = 20000) -> dict[str, Any]:
    """`ds` is a `ScmdDataset` at the epoch to measure. Returns each probe's AUC, raw and folded."""
    vals: dict[str, dict[bool, list[float]]] = {p: {True: [], False: []} for p in PROBES}
    n = min(len(ds), n_rows)
    n_slots = 0
    name_ix = {nm: k for k, nm in enumerate(ds.names.names)}
    for i in range(n):
        a = ds[i]
        for j, toks in enumerate(a.premises):
            gold = a.tiers[j] == "gold"
            name_len = len(ds.names.tokens[name_ix[a.slot_names[j]]]) if a.slot_names[j] else 0
            rest = list(toks)[name_len:]
            text = tok.decode_codec([int(t) for t in rest])
            vals["bank_regex"][gold].append(float(bool(BANK_REGEX.search(text))))
            vals["rest_begins_colon"][gold].append(float(text.startswith(" : ")))
            vals["slot_len"][gold].append(float(len(toks)))
            vals["n_reference_tokens"][gold].append(float(sum(1 for t in rest if anon_id is not None and int(t) == anon_id)))
            n_slots += 1
    out: dict[str, Any] = {"n_rows": n, "n_slots": n_slots, "probes": {}}
    for p in PROBES:
        a = auc(vals[p][True], vals[p][False])
        out["probes"][p] = {"auc": None if a is None else round(a, 6),
                            "separation": None if a is None else round(max(a, 1 - a), 6),
                            "n_gold": len(vals[p][True]), "n_distractor": len(vals[p][False])}
    seps = [v["separation"] for v in out["probes"].values() if v["separation"] is not None]
    out["max_separation"] = max(seps) if seps else None
    return out


def main() -> int:
    """`python -m scmd.data.view.probes <shard> <tokenizer key> <out.json> [n_rows] [k,k,...]`

    The optional K choices are for a dev view whose universe cannot fill K = 64; the gated
    measurement uses the default draw, `U{8, 16, 32, 64}`."""
    import json
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    from scmd.data.dataset import EpochSpec, ScmdDataset
    from scmd.data.distractors import PremisePools
    from scmd.data.names import NamePool
    from scmd.data.shard import ShardReader
    from scmd.data.view import universe as U
    from scmd.data.view.build import ANON
    from scmd.tok.pure import PureTokenizer

    shard, key, dest = sys.argv[1:4]
    n_rows = int(sys.argv[4]) if len(sys.argv) > 4 else 20000
    k_choices = [int(k) for k in sys.argv[5].split(",")] if len(sys.argv) > 5 else None
    tok = PureTokenizer.from_artifact(key)
    r = ShardReader(shard)
    view = (r.manifest.extra or {}).get("view") or {}
    uni = U.load(shard, expect_database_id=view.get("database_id"))
    pools = PremisePools.build(uni.module_of, drawable=uni.drawable, namespace_of=uni.namespace_of)
    names = NamePool.build(tok, size=65536, seed=0, taken=uni.taken or set(uni.name_of.values()))
    n_epochs = 100
    ds = ScmdDataset(r, pools=pools, slot_tokens=uni.rests, deps_by_decl={}, names=names,
                     hard_by_decl={}, spec=EpochSpec(0, n_epochs - 1, n_epochs), k_choices=k_choices)
    doc = surface_probes(ds, tok, anon_id=tok.token_to_id(ANON), n_rows=n_rows)
    doc.update({"view_id": view.get("view_id"), "epoch": n_epochs - 1, "seed": 0, "k_choices": k_choices})
    Path(dest).write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(doc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
