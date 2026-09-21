"""Are corpus_v2 and corpus_v2_ms32k the SAME corpus in two vocabularies? Decode and compare.

WHY THIS EXISTS (S27 gate review, 2026-08-17). The correction ladder's C2/C4 rungs rest on the
sentence "corpus_v2_ms32k is corpus_v2 re-encoded" — and until this tool that sentence was held
only by build provenance (same records/deps/bank inputs, same code). Nothing ever decoded the two
shards' arrays and compared the TEXT. An assembly-level divergence — a truncation bug, a name-pool
drift, a slot mis-order — would be invisible to every existing row: the S6 gates judge each shard
alone, and the run rows (pointer bands, loss, gold-control) measure the run, not the corpus.

WHAT IS COMPARED, PER COMMON DECL (names unique in both shards; corpus_v2 has 9 duplicate names
and those rows are skipped and counted): the TARGET, the PROOF, and each GOLD premise slot,
decoded with each shard's own tokenizer. Pointer ids (>= vocab_size) are structural, not textual:
both sides must point at the SAME slot index at the same position, so the proof is compared as an
alternating sequence of text fragments and slot indices.

THE TRUNCATION ASYMMETRY IS THE ONE LEGITIMATE DIVERGENCE. Fields are truncated to a TOKEN budget
(Lt/Ly/Lp) at build time, and ms32k fits more text per token, so where ms16k's encoding hit the
budget its decoded text is a strict PREFIX of ms32k's. The check therefore accepts equality OR
ms16k-prefix-of-ms32k, and counts the two separately; anything else is a mismatch, printed with
its decl. `mismatch == 0` is the claim; a nonzero count is a fact about the sibling build, not a
tolerance to widen.

Analysis-grade per doc/pass256-audit.md's discipline until a gate names it: [S29] reads the output
through `ladder-gate --sibling-identity-from`.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def _segments(ids, vocab_size: int, decode) -> list:
    """Alternating [text, slot_index, text, ...]: pointer ids become structural slot indices."""
    out: list = []
    buf: list[int] = []
    for i in ids:
        i = int(i)
        if i >= vocab_size:
            out.append(decode(buf))
            buf = []
            out.append(("ptr", i - vocab_size))
        else:
            buf.append(i)
    out.append(decode(buf))
    return out


def _pair_ok(a: list, b: list, *, last_may_prefix: bool) -> str:
    """'equal' | 'prefix' (a's tail text a prefix of b's) | 'mismatch'."""
    if a == b:
        return "equal"
    if not last_may_prefix or len(a) > len(b):
        return "mismatch"
    # every segment before a's last must match exactly; a's last text-segment may be a prefix
    if a[:-1] != b[:len(a) - 1] or not isinstance(a[-1], str):
        return "mismatch"
    nxt = b[len(a) - 1]
    return "prefix" if isinstance(nxt, str) and nxt.startswith(a[-1]) else "mismatch"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard-a", default="corpus_v2", help="the ms16k side")
    ap.add_argument("--shard-b", default="corpus_v2_ms32k", help="the ms32k side")
    ap.add_argument("--tok-a", default="ms16k")
    ap.add_argument("--tok-b", default="ms32k")
    ap.add_argument("--strip-sig", action="store_true",
                    help="S30: side b is a sig-channel sibling — compare premise TEXT up to the "
                         "<sig> separator (the suffix is generated, not corpus), bidirectional "
                         "prefix tolerated on the text half because the two vocabularies truncate "
                         "the same rest at different token boundaries. Target and proof stay "
                         "compared unconditionally — the channel may never touch them.")
    ap.add_argument("--limit", type=int, default=0, help="0 = every common decl")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    from scmd.common.paths import load_host_config
    from scmd.data.shard import ShardReader
    from scmd.tok.hf import LeanTokenizer

    cfg = load_host_config()
    t0 = time.time()
    ra = ShardReader(cfg.shard_root / args.shard_a)
    rb = ShardReader(cfg.shard_root / args.shard_b)
    ta = LeanTokenizer.from_artifact(args.tok_a)
    tb = LeanTokenizer.from_artifact(args.tok_b)
    va, vb = ra.manifest.geometry.vocab_size, rb.manifest.geometry.vocab_size

    ca, cb = Counter(ra.decls), Counter(rb.decls)
    dup = {d for d, n in ca.items() if n > 1} | {d for d, n in cb.items() if n > 1}
    ia = {d: i for i, d in enumerate(ra.decls) if d not in dup}
    ib = {d: i for i, d in enumerate(rb.decls) if d not in dup}
    common = sorted(set(ia) & set(ib))
    only_a, only_b = len(ia) - len(set(ia) & set(ib)), len(ib) - len(set(ia) & set(ib))
    if args.limit:
        common = common[:args.limit]

    counts: Counter = Counter()
    mismatches: list[dict] = []
    for n, d in enumerate(common):
        ea, eb = ra.example(ia[d]), rb.example(ib[d])
        fields = [("target", [list(ea["target"])], [list(eb["target"])]),
                  ("proof", [list(ea["proof"])], [list(eb["proof"])]),
                  ("premise", [list(p) for p in ea["premises"]],
                   [list(p) for p in eb["premises"]])]
        for name, la, lb in fields:
            if name == "premise" and len(la) != len(lb):
                counts["mismatch"] += 1
                mismatches.append({"decl": d, "field": "premise", "why":
                                   f"slot count {len(la)} vs {len(lb)}"})
                continue
            for k, (xa, xb) in enumerate(zip(la, lb)):
                if args.strip_sig and name == "premise":
                    sa = _segments(xa, va, ta.decode)
                    sb = _segments(xb, vb, tb.decode)
                    stripped = [seg.split("<sig>")[0].rstrip() if isinstance(seg, str) else seg
                                for seg in sb]
                    plain = [seg.rstrip() if isinstance(seg, str) else seg for seg in sa]
                    if plain == stripped:
                        verdict = "equal"
                    elif (len(plain) == len(stripped) == 1
                          and (plain[0].startswith(stripped[0])
                               or stripped[0].startswith(plain[0]))):
                        verdict = "prefix"
                    else:
                        verdict = "mismatch"
                else:
                    verdict = _pair_ok(_segments(xa, va, ta.decode),
                                       _segments(xb, vb, tb.decode), last_may_prefix=True)
                counts[verdict] += 1
                if verdict == "mismatch" and len(mismatches) < 50:
                    mismatches.append({"decl": d, "field": f"{name}[{k}]" if name == "premise"
                                       else name})
        if n and n % 20000 == 0:
            print(f"{n}/{len(common)}  {dict(counts)}", file=sys.stderr)

    out = {"shard_a": args.shard_a, "shard_b": args.shard_b,
           "tok_a": args.tok_a, "tok_b": args.tok_b, "strip_sig": bool(args.strip_sig),
           "corpus_id_a": ra.manifest.corpus_id[:16], "corpus_id_b": rb.manifest.corpus_id[:16],
           "n_common_decls": len(common), "n_dup_named_skipped": len(dup),
           "n_only_a": only_a, "n_only_b": only_b,
           "fields_equal": counts["equal"], "fields_prefix": counts["prefix"],
           "fields_mismatch": counts["mismatch"],
           "mismatch_sample": mismatches, "wall_s": round(time.time() - t0, 1),
           "host": cfg.name}
    text = json.dumps(out, indent=1)
    print(text)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    return 0 if counts["mismatch"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
