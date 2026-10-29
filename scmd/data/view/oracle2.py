"""`[S43e]`'s gold oracle, `v5e.gold_oracle_whole_view_frac`: decoded gold proofs, checked by Lean in
KERNEL mode (ruling G3; design §7).

THE SAMPLE IS PINNED BEFORE THE VIEW IT CHECKS. `draw_sample` takes a seeded `n` of the DATABASE's
`ok` text rows (not the view's), ranked by a keyed hash of the constant id, and the list is committed
(`tests/fixtures/v5e_gold_oracle_sample.json`) before the final view is built. So the sample cannot
follow the view: a pinned row the view does not serve is reported by why (`not_in_view`, with the
view's own refusal counted in its accounting), never replaced. The figure is the passing fraction of
the pinned rows that ARE view rows.

WHAT ONE ROW GOES THROUGH, the way a harness decodes a model's output:
1. the example is ASSEMBLED (arm `none`, load seed 0, epoch 0): distractors, context, slot order, π;
2. its assembled proof (pointers into the slots, core tokens, `⟨self⟩`) is decoded to Lean text by
   `decode2.decode_proof`, through the tokenizer's own `decode`, each pointer written as its slot's
   constant's name, bare where the bare name resolves to itself in the declaration's scope
   (`decode2.bare_resolver` over the namespaces it has active), else `_root_.`-qualified; names exist
   only in this text;
3. (reported, not required) whether the text is the database's proof byte for byte: a pointer is
   written as its constant's name by `render_pointer`'s rule, which can differ from how the source
   wrote it (a short name under an `open`), so Lean, not the bytes, is the judge;
4. scmd-bench's `scmdb rowcheck` checks it in kernel mode with the verifier's guards
   (`scmd.lean.v5e_verify`: the stored kernel type injected as the header, `exact` or `alpha` only,
   a text guard and an in-Lean axiom audit). Only `scmd/lean/` talks to Lean.
A row passes when the verifier ACCEPTS it. Every other outcome is counted by verdict and reason.
"""
from __future__ import annotations

import collections
import hashlib
import json
from pathlib import Path
from typing import Any, Callable

FORMAT = "scmd-v5e-gold-oracle/1"
SAMPLE_FORMAT = "scmd-v5e-gold-oracle-sample/1"


def _rank(seed: int, c: int) -> int:
    return int.from_bytes(hashlib.blake2b(f"{seed}\0{c}".encode(), digest_size=8).digest(), "big")


def draw_sample(layer, *, n: int, seed: int) -> dict[str, Any]:
    """The `n` `ok` text rows of the database with the smallest keyed hash of their constant id."""
    ok = [int(t["c"]) for t in layer.db.text_rows() if t["status"] == "ok"]
    pick = sorted(ok, key=lambda c: (_rank(seed, c), c))[:n]
    rows = [{"c": c, "name": layer.name(c), "module": layer.module_of(c)} for c in sorted(pick)]
    return {"format": SAMPLE_FORMAT, "database_id": layer.database_id, "seed": seed, "n": len(rows),
            "of_ok_rows": len(ok),
            "rule": "the n ok text rows of the database whose blake2b-64(f'{seed}\\0{const_id}') is "
                    "smallest; drawn from the database, before and independently of any view",
            "rows": rows}


def row_namespaces(layer, t) -> frozenset:
    """The namespaces text row `t`'s declaration has active (enclosing namespaces, its own name's
    prefix, its opens, and the `open … in` inside its proof), read off its module's source as cst2k
    reads it (`source2.Scmdb5Layer._cst_inputs`), unrestricted."""
    from scmd.tok.cst.scopes import active_namespaces, inner_opens
    _al, _s0, _e0, m, d = layer.db.proof_alignment(t)
    chars = list(m["src"])
    for a, b in m["comments"]:
        for q in range(a, min(b, len(chars))):
            if chars[q] != "\n":
                chars[q] = " "
    src = "".join(chars)
    did = d["regions"].get("declId")
    dname = src[did[0]:did[1]].strip() if did else ""
    return frozenset(active_namespaces(src, d["s"], dname) | inner_opens(t.get("proof") or ""))


def decode_gold(shard, tok, asm, i: int, layer, bare=None) -> tuple[str, int]:
    """Example `i`'s gold proof, assembled and decoded to Lean text; and its number of name slots."""
    from scmd.data.view.decode2 import decode_proof
    a = asm.assemble(i, seed=0, epoch=0)
    d = decode_proof(a.proof, layout=asm.layout, tok=tok, slot_consts=a.slot_consts,
                     core=list(asm.arm.core), target=a.const_id, name_parts=layer.parts, bare=bare)
    return d.text, len(d.names)


def run(view: str, release: str, sample: dict[str, Any], *, check: Callable | None,
        pins: dict[str, Any] | None = None, spec_path: str | None = None, log=print,
        out: str | None = None) -> dict[str, Any]:
    """The oracle over the pinned sample. `check` is `v5e_verify.bound_rowcheck(...)`; None decodes
    and compares only (the Lean-free half, for tests)."""
    from scmd.data.view import splits2 as S
    from scmd.data.view.assemble2 import Arm, V5eAssembler
    from scmd.data.view.build2 import vocab_size
    from scmd.data.view.shard2 import Shard2
    from scmd.data.view.source import ScmdbTextLayer
    from scmd.data.view.source2 import Scmdb5Layer
    from scmd.data.view.spec2 import ViewSpec2
    shard = Shard2(view, verify=True)
    man = shard.manifest
    if sample["database_id"] != man["view"]["database_id"]:
        raise ValueError("the sample was drawn from another database than the view's")
    layer = Scmdb5Layer(release, expect_database_id=man["view"]["database_id"])
    tok = shard.tokenizer()
    spec = ViewSpec2.load(spec_path) if spec_path else None
    sp = Path(view) / "splits.json"
    # the distractor pool is the train rows', as the loader's (a view without a split pools all rows)
    train = None
    if sp.is_file():
        doc_s = json.loads(sp.read_text(encoding="utf-8"))
        train = S.train_rows(doc_s, shard, list(S.splits_of(doc_s)))
    if spec is None:
        asm = V5eAssembler(shard, Arm("none", ()), vocab_size=vocab_size(tok), self_id=tok.self_id,
                           pool_rows=train, strict=False)
    else:
        asm = V5eAssembler.from_spec(shard, Arm("none", ()), spec, vocab_size=vocab_size(tok),
                                     self_id=tok.self_id, pool_rows=train, strict=False)
    pos_of = {int(c): i for i, c in enumerate(shard.const.tolist())}
    status = {int(t["c"]): t["status"] for t in layer.db.text_rows()}
    proofs: dict[int, str] = {}
    want = {int(r["c"]) for r in sample["rows"]}
    from scmd.data.view.decode2 import bare_resolver
    names = layer.by_display()
    bares: dict[int, Any] = {}
    texts = layer.db.text_rows()
    for t in texts:
        c = int(t["c"])
        if c in want and t["status"] == "ok" and c in pos_of:
            recs = layer.db.proof_records_of(t, ("occ", "tactic"))
            proofs[c] = ScmdbTextLayer._proof(layer, t, recs)[0].text
            bares[c] = bare_resolver(names.__contains__, row_namespaces(layer, t))
    from scmd.lean import v5e_verify as VV
    outcome: dict[int, str] = {}
    cands = []
    targets: dict[int, Any] = {}
    n_names = n_same = 0
    for r in sample["rows"]:
        c = int(r["c"])
        i = pos_of.get(c)
        if i is None:
            outcome[c] = "not_in_view" if status.get(c) == "ok" else f"row_status:{status.get(c)}"
            continue
        try:
            text, k = decode_gold(shard, tok, asm, i, layer, bare=bares.get(c))
        except Exception as e:  # noqa: BLE001 — a row that does not decode is counted, never dropped
            outcome[c] = f"decode_error:{type(e).__name__}"
            continue
        n_names += k
        n_same += text == proofs.get(c)
        tgt = VV.Target(layer.name(c), c, layer.module_of(c), tuple(layer.parts(c)))
        targets[c] = (tgt, text)
        cands.append((tgt, text))
    log(f"oracle: {len(sample['rows'])} pinned rows, {len(cands)} decoded ({n_same} byte-identical to the "
        f"database's text; the rest write a name differently, e.g. fully qualified)")
    verdicts: dict[int, tuple[str, str]] = {}
    res = None
    if check is not None and cands:
        res = VV.verify(cands, check=check, progress=log)
        by = res.index()
        for c, (tgt, text) in targets.items():
            ch = by[(tgt.key, VV.proof_sha(text))]
            verdicts[c] = (ch.verdict, ch.reason)
            outcome[c] = ch.verdict
        if out:
            VV.write_verdicts(out, res, pins, extra={"view_id": man["view"]["view_id"]})
    in_view = [int(r["c"]) for r in sample["rows"] if int(r["c"]) in pos_of]
    accepted = sum(1 for c in in_view if outcome.get(c) == VV.V_ACCEPTED)
    counts = collections.Counter(outcome.get(int(r["c"]), "unchecked") for r in sample["rows"])
    failures = [{"c": c, "name": layer.name(c), "outcome": outcome.get(c), "reason": verdicts.get(c, ("", ""))[1]}
                for c in in_view if outcome.get(c) != VV.V_ACCEPTED][:40]
    return {"format": FORMAT, "view_id": man["view"]["view_id"], "database_id": layer.database_id,
            "tokenizer_id": man["tokenizer"].get("tokenizer_id"), "arm": "none", "load": {"seed": 0, "epoch": 0},
            "mode": "kernel", "pins": dict(pins or {}),
            "sample": {"n": len(sample["rows"]), "seed": sample["seed"], "rule": sample["rule"],
                       "sha256": hashlib.sha256(json.dumps(sample, sort_keys=True).encode()).hexdigest()},
            "n_view_rows": len(in_view), "n_decoded": len(cands), "n_names_written": n_names,
            "n_decoded_byte_identical_to_database": n_same,
            "outcomes": dict(counts.most_common()),
            "v5e.gold_oracle_whole_view_frac": (round(accepted / len(in_view), 6) if in_view and check
                                                else None),
            "accepted": accepted, "failures": failures,
            "verify": None if res is None else {"counts": res.counts(), "wall_s": res.wall_s, "cpu_s": res.cpu,
                                                "rowcheck_calls": res.log.calls,
                                                "bisect_calls": res.log.bisect_calls}}


__all__ = ["FORMAT", "draw_sample", "decode_gold", "run"]
