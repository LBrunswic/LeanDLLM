"""Article 13, corpus-wide: how much comment text a shard ships, and how much its tokenizer was fit to.

    python tools/corpus/comment_audit.py --shard /data/scmd/shards/corpus_v5c [--out a.json]
    python tools/corpus/comment_audit.py --shard /data/scmd/shards/corpus_v5c \
        --records /data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl \
        --deps /data/scmd/data/v5c/deps_ilean_v5c.jsonl [--out a.json]
    python tools/corpus/comment_audit.py --tokenizer ms16k [--out t.json]

The compliance suite judges the frozen subset. This tool measures the whole corpus with the same
function (`scmd.data.compliance.comment_spans`): the numbers a constitution status row quotes.

`--shard` decodes every row with the tokenizer the shard declares and sentinels its pointers,
exactly as `compliance_bundle.py` does. It then tallies the target, the proof and every slot
occurrence. A slot is decoded once per distinct token sequence and counted once per occurrence,
because a premise recurs in every row that cites it.

`--records` and `--deps` add the SOURCE side (constitution amendment row 6). The lexer finds a
comment by its marker, and the SOURCE renderer can eat the marker and ship the prose. So each
target and each slot is joined to the source it was rendered from, and
`scmd.data.compliance.shown_source_comments` asks whether any of that source's comments reaches the
decoded text. The joins:
- A row reaches its own record by its provenance ordinal (`prov`), exactly as
  `compliance_bundle._scan_ords` does. A shard without provenance (corpus_v2) is joined by name, and
  a name carried by more than one record is counted as ambiguous, not guessed.
- Slot `j` is dependency `j` of the row's deps record, keyed `(module, name)`. A row whose deps
  count differs from its slot count is counted, not joined.
- A premise's source is the FIRST record carrying its name and a truthy `pp_type`: the build's own
  rule (`premise_universe`, `scmd/data/cli.py` on `corpus/v5c-premise-boundary`). A premise with no
  such record was rendered from the hypothesis bank, which Lean pretty-printed, so it has no source
  comment to lose.

Only the target and the slots are joined. A proof is copied from the source verbatim, so its
markers survive and the lexer already sees it. Without `--records`/`--deps` the source section is
`null`: unmeasured, not zero.

`--tokenizer` re-derives the text an artifact was fit to and tallies that. A card with a `fit_text`
certificate needs nothing re-derived. Otherwise the card's `mathlib_rev` must match this host's,
and the seed-0 split must reproduce the card's `split_sha256` and `n_train_files`. The tool refuses
to measure anything else.

Judges nothing and writes nothing but `--out`.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.data.compliance import (  # noqa: E402
    comment_body,
    comment_spans,
    judged,
    shown_source_comments,
)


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


#: A records line cannot hold a comment in any `stmt_source` unless it holds one of these bytes.
_OPENERS: tuple[bytes, ...] = (b"--", b"/-")


def _records_chunk(rng: tuple[str, int, int]) -> list[tuple[str, str, bool, str | None]]:
    """`(full_name, module, has pp_type, stmt_source or None)` for every declaration in one byte
    range of records.jsonl, in file order. The source is kept only when it could hold a comment."""
    path, lo, hi = rng
    out: list[tuple[str, str, bool, str | None]] = []
    with open(path, "rb") as f:
        f.seek(lo)
        if lo:
            f.readline()
        while f.tell() <= hi:
            raw = f.readline()
            if not raw:
                break
            rec = json.loads(raw)
            maybe = any(o in raw for o in _OPENERS)
            for d in rec.get("decls") or ():
                src = d.get("stmt_source") or "" if maybe else ""
                out.append((d.get("full_name") or "", str(d.get("module") or rec.get("module") or ""),
                            bool(d.get("pp_type")),
                            src if src and ("--" in src or "/-" in src) else None))
    return out


def _records_pass(path: str, workers: int):
    """Every declaration of records.jsonl, in file order, so index = the provenance ordinal
    (`iter_blocks(..., with_ord=True)` counts over ALL declarations of ALL lines, as this does)."""
    size = os.path.getsize(path)
    step = size // (workers * 8) + 1
    with mp.Pool(workers) as pool:
        for part in pool.imap(_records_chunk, [(path, i, min(i + step, size))
                                               for i in range(0, size, step)]):
            yield from part


def source_join(reader, records: str, deps: str, workers: int) -> dict[str, Any]:
    """Each row's own statement source and each slot's premise name (see the module docstring)."""
    ords = reader.decl_ords()
    names = list(reader.decls)
    n = len(names)
    want_ord = None if ords is None else {int(o): i for i, o in enumerate(ords)}
    want_name: dict[str, list[int]] = {}
    for i, nm in enumerate(names):
        want_name.setdefault(nm, []).append(i)

    row_src: list[str | None] = [None] * n            # the row's own stmt_source, "" if comment-free
    row_mod: list[str | None] = [None] * n
    row_hits = [0] * n                                 # records carrying the row's name (no-prov join)
    prem_src: dict[str, str] = {}                      # build rule: FIRST record with a pp_type
    ordinal = 0
    for full, mod, has_pp, src in _records_pass(records, workers):
        if want_ord is not None:
            i = want_ord.get(ordinal)
            if i is not None:
                row_src[i], row_mod[i] = src or "", mod
        elif full in want_name:
            for i in want_name[full]:
                row_hits[i] += 1
                row_src[i], row_mod[i] = src or "", mod
        if has_pp and full not in prem_src:
            prem_src[full] = src or ""
        ordinal += 1

    ambiguous = set() if want_ord is not None else {i for i in range(n) if row_hits[i] > 1}
    key_to_row: dict[tuple[str, str], list[int]] = {}
    for i in range(n):
        if row_mod[i] is not None and i not in ambiguous:
            key_to_row.setdefault((row_mod[i], names[i]), []).append(i)
    row_deps: list[list[str] | None] = [None] * n
    with open(deps, encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            for d in rec.get("decls") or ():
                k = (str(d.get("module") or rec.get("module") or ""), d.get("full_name") or "")
                for i in key_to_row.get(k, ()):
                    row_deps[i] = list(d.get("deps") or ())
    return {"row_src": row_src, "row_deps": row_deps, "prem_src": prem_src,
            "ambiguous": ambiguous, "records_decls": ordinal,
            "join": "decl_ord" if want_ord is not None else "name"}


def _leading_doc(src: str) -> tuple[int, int] | None:
    """The leading doc comment of a source, which the renderer ALWAYS strips, or None."""
    spans = comment_spans(src)
    if spans and spans[0].kind == "doc" and not src[:spans[0].start].strip():
        return spans[0].start, spans[0].end
    return None


def _lead_only(src: str, shown: str) -> bool:
    """The overcount probe: the only comment of `src` found in `shown` is its LEADING doc comment,
    which the renderer strips. Measured on corpus_v5c before this was written: every leading-doc
    match was a class whose field docstring repeats the class's own prose, shown and marked, so the
    audit counts a leading-doc match only where nothing else in the source explains it. The caller
    also requires the lexer to have seen nothing, so what is left is unexplained."""
    lead = _leading_doc(src)
    if lead is None:
        return False
    got = shown_source_comments(src, shown)
    return bool(got) and all(g.start == lead[0] for g in got)


def audit_shard(shard: str | Path, records: str | None = None, deps: str | None = None,
                workers: int = 12) -> dict[str, Any]:
    from scmd.data.shard import ShardReader
    from tools.corpus.compliance_bundle import _decode, _tokenizer_for, _tokenizer_key

    manifest = json.loads(Path(shard, "manifest.json").read_text(encoding="utf-8"))
    vocab = int(manifest["geometry"]["vocab_size"])
    tok = _tokenizer_for(manifest["tokenizer_id"])
    reader = ShardReader(shard, check_geometry=False)
    joined = None if records is None or deps is None else source_join(reader, records, deps, workers)
    target, proof, slot = Tally(), Tally(), Tally()
    cache: dict[bytes, tuple[str, bool]] = {}
    rows_slot = rows_any = 0
    src_cache: dict[tuple[str, bytes], tuple[bool, bool, int]] = {}
    sc: Counter = Counter()
    for i in range(len(reader)):
        ex = reader.example(i)
        t_text = _decode(tok, [int(x) for x in ex["target"]], vocab)[0]
        hit_t = target.add(t_text)
        hit_p = proof.add(_decode(tok, [int(x) for x in ex["proof"]], vocab)[0])
        hit_s = False
        texts = []
        for p in ex["premises"]:
            key = p.tobytes()
            if key not in cache:
                text = _decode(tok, [int(x) for x in p], vocab)[0]
                cache[key] = (text, bool(comment_spans(text)))
            text, hit = cache[key]
            slot.add(text)
            hit_s |= hit
            texts.append((key, text, hit))
        rows_slot += hit_s
        rows_any += hit_t or hit_p or hit_s
        if joined is None:
            continue
        # --- the source side: a comment whose marker was eaten still reaches the model ---
        u_t = hit_t
        src = joined["row_src"][i]
        if src is None or i in joined["ambiguous"]:
            sc["rows_unjoined" if src is None else "rows_ambiguous"] += 1
        else:
            m = bool(shown_source_comments(src, t_text)) if src else False
            sc["target_source_matched"] += m
            sc["target_source_only"] += m and not hit_t
            u_t = hit_t or m
            sc["target_unjudged_short"] += sum(1 for s_ in comment_spans(src)
                                               if not judged(comment_body(src, s_)))
            if src and not hit_t and _lead_only(src, t_text):
                sc["matched_leading_doc_target"] += 1
        sc["target_union"] += u_t
        u_s = hit_s
        dl = joined["row_deps"][i]
        if not texts:
            pass                                          # no slot, nothing to join
        elif dl is None or len(dl) != len(texts):
            sc["rows_slot_join_failed"] += 1              # its slots are counted by marker only
        else:
            for name, (key, text, hit) in zip(dl, texts):
                ck = (name, key)
                if ck not in src_cache:
                    psrc = joined["prem_src"].get(name, "")
                    got = shown_source_comments(psrc, text) if psrc else []
                    src_cache[ck] = (bool(got), bool(psrc) and _lead_only(psrc, text),
                                     sum(1 for s_ in comment_spans(psrc)
                                         if not judged(comment_body(psrc, s_))) if psrc else 0)
                m, lead_only, _short = src_cache[ck]
                sc["slot_source_matched"] += m
                sc["slot_source_only"] += m and not hit
                sc["slot_union"] += m or hit
                sc["matched_leading_doc_slot_occurrences"] += lead_only and not hit
                u_s |= m or hit
        sc["rows_with_slot_comment_union"] += u_s
        sc["rows_with_any_comment_union"] += u_t or hit_p or u_s
    out = {"shard": str(shard), "corpus_id": manifest["corpus_id"],
           "tokenizer_key": _tokenizer_key(manifest["tokenizer_id"]), "rows": len(reader),
           "target": target.as_dict(), "proof": proof.as_dict(),
           "slot_occurrences": slot.as_dict(), "rows_with_slot_comment": rows_slot,
           "rows_with_any_comment": rows_any, "distinct_slots": len(cache),
           "distinct_slots_with_comment": sum(1 for _, h in cache.values() if h),
           "source": None}
    if joined is not None:
        prem_hits = {k for k, v in src_cache.items() if v[0]}
        out["source"] = {
            "records": str(records), "deps": str(deps), "join": joined["join"],
            "records_declarations": joined["records_decls"],
            "rows_unjoined": sc["rows_unjoined"], "rows_ambiguous": sc["rows_ambiguous"],
            "rows_slot_join_failed": sc["rows_slot_join_failed"],
            "target": {"source_matched": sc["target_source_matched"],
                       "source_only": sc["target_source_only"], "union": sc["target_union"],
                       "unjudged_short_comments": sc["target_unjudged_short"],
                       "unexplained_leading_doc": sc["matched_leading_doc_target"]},
            "slot_occurrences": {"source_matched": sc["slot_source_matched"],
                                 "source_only": sc["slot_source_only"], "union": sc["slot_union"],
                                 "unexplained_leading_doc": sc["matched_leading_doc_slot_occurrences"]},
            "distinct_premises_source_matched": len({k[0] for k in prem_hits}),
            "distinct_premises_unjudged_short": sum(1 for v in src_cache.values() if v[2]),
            "rows_with_slot_comment_union": sc["rows_with_slot_comment_union"],
            "rows_with_any_comment_union": sc["rows_with_any_comment_union"],
            "rows_with_any_comment_union_frac": round(sc["rows_with_any_comment_union"]
                                                      / len(reader), 6) if len(reader) else None,
        }
    return out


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
    ap.add_argument("--records", help="records.jsonl the shard was built from (with --deps)")
    ap.add_argument("--deps", help="the deps jsonl the build read (with --records)")
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--out")
    a = ap.parse_args()
    if (a.records is None) != (a.deps is None):
        raise SystemExit("--records and --deps go together: the source side needs both joins")
    if a.tokenizer and a.records:
        raise SystemExit("--records/--deps apply to --shard only")
    res = (audit_shard(a.shard, a.records, a.deps, a.workers) if a.shard
           else audit_tokenizer(a.tokenizer))
    text = json.dumps(res, indent=1, ensure_ascii=False)
    print(text)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
