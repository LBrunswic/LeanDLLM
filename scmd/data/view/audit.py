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
- `reference_token_violations`: references not written as exactly one token, whatever the view's
  policy. That covers three cases: the in-slot references the tokenizer could not write as one
  anonymous token (counted by the build); every denoting span to a BASE constant the view wrote as
  text (by kind, e.g. field notation pending ruling A2); and every pointer with no span behind it;
- `view_comment_rows`: rows whose decoded target, proof or slots hold a comment, by LeanDLLM's own
  lexer (`scmd.data.compliance.comment_spans`);
- `unk_rows`, `unassemblable_rows` (gold over the largest K), the accounting identity, and
  `gold_slot_universe_equal_frac` (each gold slot against its universe entry, byte for byte);
- report-only:
  - `collapsed_concepts_per_row`: gold slots whose tokens equal another gold slot's in the same
    row, so that BASE cannot tell the two constants apart (v5c: `Group` and `CommGroup`);
  - `train_exact_alpha_dups` and `train_structural_dups`: rows repeating an earlier row's
    statement-and-proof key, or statement key (text plus the constant each span names). They are
    counted over the whole view, a superset of training, until a split exists;
  - `machine_generated_proof_token_frac`: the share of proof tokens in rows from the FLT package
    (`P2M.*`, `Definitions.*`, `Theorems.*`), which the FLT repository says AI agents produced. It
    is an upper bound: the few human-attributed FLT modules are not subtracted (the v5c review put
    them at 0.56%);
  - `theorem_shim_share`: database rows from `Theorems.*` (the statement-only shims) among all rows.
"""
from __future__ import annotations

import collections
import json
from pathlib import Path
from typing import Any

from scmd.data.compliance import comment_spans
from scmd.data.view.source import DENOTING


def audit_splits(shard_dir: str | Path, layer: Any, frozen_path: str | Path) -> dict[str, Any] | None:
    """The split rows over the view's `splits.json`, or None when the view has none yet."""
    from scmd.data.view import splits as S
    p = Path(shard_dir) / "splits.json"
    if not p.is_file():
        return None
    doc = json.loads(p.read_text(encoding="utf-8"))
    return {**S.audit(S.split_rows(shard_dir, layer), doc, S.frozen_names(frozen_path)),
            "stats": doc.get("stats"), "seed": doc.get("seed"), "frac": doc.get("frac")}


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
    text_kinds: collections.Counter = collections.Counter()
    bad: dict[str, list] = collections.defaultdict(list)
    n_db_rows = 0
    import hashlib
    pointer_kinds = set((view.get("pointer_kinds") or ["term", "alias"]))
    seen_full: set[bytes] = set()
    seen_stmt: set[bytes] = set()
    n_shim_rows = 0
    collapsed: list[int] = []
    proof_tokens = collections.Counter()

    def key(*texts):
        h = hashlib.blake2b(digest_size=16)
        for t in texts:
            h.update(t.text.encode() + b"\0" + repr([(x.start, x.end, x.const_id) for x in t.refs]).encode())
        return h.digest()
    kmax = max(int(k) for k in (spec.get("geometry") or {}).get("k_choices") or [man.geometry.k_max])
    from scmd.data.view.decode import decode_stream, is_field_position
    from scmd.data.view.oracle import name_parts_of
    parts = name_parts_of(layer)
    for row in layer.rows():
        n_db_rows += 1
        n_shim_rows += row.module.startswith("Theorems.")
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
        # pointers against EVERY denoting reference span to a BASE constant, per text. Row 7(iii):
        # each such span is one reference token, whatever the view's policy says. A span the policy
        # writes as text (field notation, by default) is counted, by kind, so a pending ruling (A2)
        # shows up as the number it costs rather than as a pass
        gset = set(gold)
        for part, t, stream in (("target", row.statement, ex["target"]), ("proof", row.proof, ex["proof"])):
            got = collections.Counter(gold[x - V] for x in (int(v) for v in stream) if x >= V)
            den = [x for x in (t.refs if t else ()) if x.kind in DENOTING and x.const_id in gset]
            # the decoder's choice per reference token (`decode.render_pointer`: a field after `x.`, a
            # full name elsewhere) against the database's kind for the span it stands for. A
            # disagreement is a decoded proof that cannot read as its source (the oracle's
            # `|>._root_.Iff.mpr`, 2026-10-01), found here without Lean
            dec = decode_stream(stream, gold, V, tok, parts)
            written = sorted((x for x in den if x.kind in pointer_kinds), key=lambda x: x.start)
            if len(written) == len(dec.pointers):
                for x, (a, _b, _c) in zip(written, dec.pointers):
                    agree = is_field_position(dec.text[:a]) == (x.kind == "field_notation")
                    out["decode_kind_agree" if agree else "decode_kind_disagree"] += 1
                    if not agree:
                        bad["decode_kind"].append((row.row, part, x.kind, dec.text[max(0, a - 20):a + 20]))
            exp = collections.Counter(x.const_id for x in den)
            if got != exp:
                out["pointer_mismatch_rows"] += 1
                missing, extra = exp - got, got - exp
                out["pointer_without_reference"] += sum(extra.values())
                out["reference_without_pointer"] += sum(missing.values())
                left = dict(missing)
                for x in den:
                    if left.get(x.const_id, 0) > 0:
                        left[x.const_id] -= 1
                        text_kinds[x.kind] += 1
                if extra or set(missing) - {x.const_id for x in den if x.kind not in pointer_kinds}:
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
        # duplicates over the whole view, collapsed slots within the row, machine-made proof tokens
        kf, ks = key(row.statement, row.proof), key(row.statement)
        out["exact_dups"] += kf in seen_full
        out["structural_dups"] += ks in seen_stmt
        seen_full.add(kf)
        seen_stmt.add(ks)
        slots = collections.Counter(tuple(int(v) for v in p) for p in ex["premises"])
        collapsed.append(sum(n for n in slots.values() if n > 1))
        flt = row.module.startswith(("P2M.", "Definitions.", "Theorems."))
        proof_tokens["flt" if flt else "other"] += len(ex["proof"])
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
            "reference_token_violations": (int(st.get("n_anon_as_text", 0)) + out["pointer_without_reference"]
                                           + out["reference_without_pointer"]),
            "denoting_spans_written_as_text": dict(sorted(text_kinds.items())),
            "decode_kind_agreement": {"agree": out["decode_kind_agree"],
                                      "disagree": out["decode_kind_disagree"]},
            "view_comment_rows": out["comment_rows"], "unk_rows": out["unk_rows"],
            "unassemblable_rows": out["unassemblable_rows"],
            "gold_slot_universe_equal_frac": (round(out["gold_slots_equal"] / out["gold_slots"], 6)
                                              if out["gold_slots"] else None),
            "accounting_identity": identity, "refusals": refusals,
            "role_composition": dict(sorted(roles.items())),
            "collapsed_concepts_per_row": {
                "mean": round(sum(collapsed) / len(collapsed), 6) if collapsed else None,
                "rows_with_any": sum(1 for c in collapsed if c), "n_rows": len(collapsed)},
            "train_exact_alpha_dups": out["exact_dups"], "train_structural_dups": out["structural_dups"],
            "machine_generated_proof_token_frac": (
                round(proof_tokens["flt"] / sum(proof_tokens.values()), 6) if sum(proof_tokens.values()) else None),
            "theorem_shim_share": round(n_shim_rows / n_db_rows, 6) if n_db_rows else None,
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
    repo = Path(__file__).resolve().parents[3]
    sp = audit_splits(shard, ScmdbTextLayer(db), repo / "tests" / "fixtures" / "eval_populations.json")
    if sp is not None:
        doc["splits"] = sp
    Path(dest).write_text(json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in doc.items() if k != "bad"}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
