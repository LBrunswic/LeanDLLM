"""`[S43d]`'s VIEW rows, measured on a built view against its database by paths the builder does not use.

The builder (`scmd.data.view.build`) decides gold, cuts the texts and writes the shard. This module
re-derives what the shard should be from the DATABASE, through the vendored reader and the source
layer. It shares none of the builder's decisions: not `gold_of`, not its encoder, not its slot cache.
Then it compares:
- `depth1_in_base_frac`: the share of view rows whose depth-1 set, recomputed here from the
  database's spans, lies inside the shard's gold ids;
- `pointer_without_reference`: pointer tokens with no reference span behind them, and the converse.
  A text's pointer targets, read back through the gold ids, must equal (as a multiset) the
  constants of its pointer-policy reference spans;
- `reference_token_violations`: references not written as exactly one token. That covers the
  in-slot references the tokenizer could not write as one anonymous token (counted by the build),
  plus any pointer-policy span this audit finds written as more than one pointer;
- `view_comment_rows`: rows whose decoded target, proof or slots hold a comment, by LeanDLLM's own
  lexer (`scmd.data.compliance.comment_spans`);
- `unk_rows`, `unassemblable_rows` (gold over the largest K), the accounting identity, and
  `gold_slot_universe_equal_frac` (each gold slot against its universe entry, byte for byte).
"""
from __future__ import annotations

import collections
import json
from pathlib import Path
from typing import Any

from scmd.data.compliance import comment_spans


def audit_view(shard_dir: str | Path, layer: Any, tok: Any) -> dict[str, Any]:
    from scmd.data.shard import ShardReader
    from scmd.data.view import universe as U

    shard = Path(shard_dir)
    r = ShardReader(shard)
    man = r.manifest
    view = (man.extra or {}).get("view") or {}
    if view.get("database_id") != layer.database_id:
        raise ValueError(f"the view was built from {str(view.get('database_id'))[:16]}, the layer reads "
                         f"{layer.database_id[:16]}")
    spec = view.get("spec") or {}
    V = int(man.geometry.vocab_size)
    uni = U.load(shard, expect_database_id=layer.database_id)
    ids = r.const_ids()
    want = {int(c): i for i, c in enumerate(ids)}
    unk = tok.token_to_id("<unk>")
    out: collections.Counter = collections.Counter()
    roles: collections.Counter = collections.Counter()
    bad: dict[str, list] = collections.defaultdict(list)
    n_db_rows = 0
    pointer_kinds = set((view.get("pointer_kinds") or ["term", "alias"]))
    kmax = max(int(k) for k in (spec.get("geometry") or {}).get("k_choices") or [man.geometry.k_max])
    for row in layer.rows():
        n_db_rows += 1
        i = want.get(row.const_id)
        if i is None:
            continue
        ex = r.example(i)
        gold = [int(c) for c in ex["gold"]]
        out["rows"] += 1
        # depth-1, re-derived from the database's spans
        d1 = set()
        for t in (row.statement, row.proof):
            if t is not None:
                d1.update(x.const_id for x in t.refs if x.kind in ("term", "field_notation", "leading_dot", "alias"))
        d1.discard(row.const_id)
        if d1 <= set(gold):
            out["depth1_in_base"] += 1
        else:
            bad["depth1"].append((row.row, sorted(d1 - set(gold))[:5]))
        # pointers <-> pointer-policy reference spans, per text
        for part, t, stream in (("target", row.statement, ex["target"]), ("proof", row.proof, ex["proof"])):
            got = collections.Counter(gold[x - V] for x in (int(v) for v in stream) if x >= V)
            exp = collections.Counter(x.const_id for x in (t.refs if t else ())
                                      if x.kind in pointer_kinds and x.const_id in set(gold))
            if got != exp:
                out["pointer_mismatch_rows"] += 1
                missing, extra = exp - got, got - exp
                out["pointer_without_reference"] += sum(extra.values())
                out["reference_without_pointer"] += sum(missing.values())
                bad["pointer"].append((row.row, part, dict(missing), dict(extra)))
        # comments, by LeanDLLM's lexer over every decoded stream
        texts = [tok.decode_codec([int(v) for v in ex["target"] if int(v) < V]),
                 tok.decode_codec([int(v) for v in ex["proof"] if int(v) < V]),
                 *(tok.decode_codec([int(v) for v in p]) for p in ex["premises"])]
        if any(comment_spans(x) for x in texts):
            out["comment_rows"] += 1
            bad["comment"].append(row.row)
        if unk is not None and any(unk in [int(v) for v in s] for s in (ex["target"], ex["proof"], *ex["premises"])):
            out["unk_rows"] += 1
        # gold slots against their universe entries, and their roles
        for c, p in zip(gold, ex["premises"]):
            roles[uni.role_of.get(str(c), "?")] += 1
            out["gold_slots"] += 1
            if [int(v) for v in p] == uni.rests.get(str(c)):
                out["gold_slots_equal"] += 1
        if len(gold) > kmax:
            out["unassemblable_rows"] += 1
    st = view.get("stats") or {}
    refusals = st.get("refusals") or {}
    identity = {"database_rows": n_db_rows, "view_rows": len(r),
                "refusals": sum(int(v) for v in refusals.values()),
                "holds": n_db_rows == len(r) + sum(int(v) for v in refusals.values())}
    return {"view_id": view.get("view_id"), "database_id": layer.database_id, "n_rows": out["rows"],
            "depth1_in_base_frac": round(out["depth1_in_base"] / out["rows"], 6) if out["rows"] else None,
            "pointer_without_reference": out["pointer_without_reference"],
            "reference_without_pointer": out["reference_without_pointer"],
            "pointer_mismatch_rows": out["pointer_mismatch_rows"],
            "reference_token_violations": int(st.get("n_anon_as_text", 0)) + out["pointer_without_reference"],
            "view_comment_rows": out["comment_rows"], "unk_rows": out["unk_rows"],
            "unassemblable_rows": out["unassemblable_rows"],
            "gold_slot_universe_equal_frac": (round(out["gold_slots_equal"] / out["gold_slots"], 6)
                                              if out["gold_slots"] else None),
            "accounting_identity": identity, "refusals": refusals,
            "role_composition": dict(sorted(roles.items())),
            "bad": {k: v[:20] for k, v in bad.items()}}


def main() -> int:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    from scmd.data.view.source import ScmdbTextLayer
    from scmd.tok.pure import PureTokenizer
    from scmd.data.compliance import tokenizer_fit_violation
    from scmd.tok.artifacts import artifact
    shard, db, key, dest = sys.argv[1:5]
    doc = audit_view(shard, ScmdbTextLayer(db), PureTokenizer.from_artifact(key))
    card = artifact(key).card_path
    why = (tokenizer_fit_violation(json.loads(card.read_text(encoding="utf-8"))) if card.is_file()
           else f"no card at {card}")
    doc["tokenizer"] = {"key": key, "fit_violation": why}
    Path(dest).write_text(json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in doc.items() if k != "bad"}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
