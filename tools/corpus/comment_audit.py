"""Article 13, corpus-wide: how much comment text a shard ships, and how much its tokenizer was fit to.

    python tools/corpus/comment_audit.py --shard /data/scmd/shards/corpus_v5c [--out a.json]
    python tools/corpus/comment_audit.py --tokenizer ms16k [--out t.json]

The compliance suite judges the frozen subset. This tool measures the whole corpus with the same
function (`scmd.data.compliance.comment_spans`): the numbers a constitution status row quotes.

`--shard` decodes every row with the tokenizer the shard declares and sentinels its pointers,
exactly as `compliance_bundle.py` does. It then tallies the target, the proof and every slot
occurrence. A slot is decoded once per distinct token sequence and counted once per occurrence,
because a premise recurs in every row that cites it.

`--tokenizer` re-derives the text an artifact was fit to and tallies that. A card with a `fit_text`
certificate needs nothing re-derived. Otherwise the card's `mathlib_rev` must match this host's,
and the seed-0 split must reproduce the card's `split_sha256` and `n_train_files`. The tool refuses
to measure anything else.

Judges nothing and writes nothing but `--out`.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.data.compliance import comment_spans  # noqa: E402


@dataclass
class Tally:
    """Comment text over a set of texts (rows, slot occurrences or files) of one stream."""

    n: int = 0
    with_comment: int = 0
    by_kind: Counter = field(default_factory=Counter)
    chars: int = 0
    comment_chars: int = 0
    chars_by_kind: Counter = field(default_factory=Counter)

    def add(self, text: str, times: int = 1) -> bool:
        spans = comment_spans(text)
        self.n += times
        self.chars += len(text) * times
        if spans:
            self.with_comment += times
            for k in {s.kind for s in spans}:
                self.by_kind[k] += times
            for s in spans:
                self.comment_chars += (s.end - s.start) * times
                self.chars_by_kind[s.kind] += (s.end - s.start) * times
        return bool(spans)

    def as_dict(self) -> dict[str, Any]:
        return {"n": self.n, "with_comment": self.with_comment,
                "with_comment_frac": round(self.with_comment / self.n, 6) if self.n else None,
                "by_kind": dict(sorted(self.by_kind.items())), "chars": self.chars,
                "comment_chars": self.comment_chars,
                "comment_char_frac": round(self.comment_chars / self.chars, 6) if self.chars else None,
                "comment_char_frac_by_kind": {k: round(v / self.chars, 6)
                                              for k, v in sorted(self.chars_by_kind.items())}}


def audit_shard(shard: str | Path) -> dict[str, Any]:
    from scmd.data.shard import ShardReader
    from tools.corpus.compliance_bundle import _decode, _tokenizer_for, _tokenizer_key

    manifest = json.loads(Path(shard, "manifest.json").read_text(encoding="utf-8"))
    vocab = int(manifest["geometry"]["vocab_size"])
    tok = _tokenizer_for(manifest["tokenizer_id"])
    reader = ShardReader(shard, check_geometry=False)
    target, proof, slot = Tally(), Tally(), Tally()
    cache: dict[bytes, tuple[str, bool]] = {}
    rows_slot = rows_any = 0
    for i in range(len(reader)):
        ex = reader.example(i)
        hit_t = target.add(_decode(tok, [int(x) for x in ex["target"]], vocab)[0])
        hit_p = proof.add(_decode(tok, [int(x) for x in ex["proof"]], vocab)[0])
        hit_s = False
        for p in ex["premises"]:
            key = p.tobytes()
            if key not in cache:
                text = _decode(tok, [int(x) for x in p], vocab)[0]
                cache[key] = (text, bool(comment_spans(text)))
            text, hit = cache[key]
            slot.add(text)
            hit_s |= hit
        rows_slot += hit_s
        rows_any += hit_t or hit_p or hit_s
    return {"shard": str(shard), "corpus_id": manifest["corpus_id"],
            "tokenizer_key": _tokenizer_key(manifest["tokenizer_id"]), "rows": len(reader),
            "target": target.as_dict(), "proof": proof.as_dict(),
            "slot_occurrences": slot.as_dict(), "rows_with_slot_comment": rows_slot,
            "rows_with_any_comment": rows_any, "distinct_slots": len(cache),
            "distinct_slots_with_comment": sum(1 for _, h in cache.values() if h)}


def audit_tokenizer(key: str) -> dict[str, Any]:
    from scmd.common.paths import load_host_config
    from scmd.data.compliance import tokenizer_fit_violation
    from scmd.tok.artifacts import artifact
    from scmd.tok.split import seed0_split

    card = json.loads(artifact(key).card_path.read_text(encoding="utf-8"))
    out: dict[str, Any] = {"tokenizer_key": key, "violation": tokenizer_fit_violation(card)}
    if out["violation"] is None:
        out["fit_text"] = card["fit_text"]
        return out
    host = load_host_config()
    if card.get("mathlib_rev") != host.lean.mathlib_rev:
        raise SystemExit(f"{key} was fit at mathlib {card.get('mathlib_rev')}; this host carries "
                         f"{host.lean.mathlib_rev}. Re-derive it on a host at the card's pin.")
    split = seed0_split(host.lean.mathlib_root)
    if split.sha256 != card.get("split_sha256") or len(split.train) != card.get("n_train_files"):
        raise SystemExit(f"the seed-0 split does not reproduce {key}'s fit files "
                         f"({split.sha256[:12]} / {len(split.train)} against "
                         f"{str(card.get('split_sha256'))[:12]} / {card.get('n_train_files')}); "
                         "this tool re-derives only that split")
    files = Tally()
    for p in split.train:
        files.add(p.read_text(encoding="utf-8", errors="replace"))
    out.update(fit_files=files.as_dict(), mathlib_rev=card["mathlib_rev"],
               split_sha256=card["split_sha256"])
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--shard")
    g.add_argument("--tokenizer")
    ap.add_argument("--out")
    a = ap.parse_args()
    res = audit_shard(a.shard) if a.shard else audit_tokenizer(a.tokenizer)
    text = json.dumps(res, indent=1, ensure_ascii=False)
    print(text)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
