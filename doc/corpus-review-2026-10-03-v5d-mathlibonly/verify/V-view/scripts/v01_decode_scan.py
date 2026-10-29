"""VIEW-01 by a second path: decode EVERY emitted row of the shard copy with the view's own decoder
and find each reference token written `_root_.<name>` right after a single `.` (an expression
followed by a field dot). No database kinds, no audit join: shard bytes + tokenizer + decoder only.

Also writes, per row, a digest of the decoded target/proof (for later checks) and the context of
every hit."""
import collections
import hashlib
import json
import sys

sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5d-view")
sys.path.insert(0, "/home/maxbrain/scmd-bench-v5d-reader/reader")
import numpy as np  # noqa: E402
from scmd.data.shard import ShardReader  # noqa: E402
from scmd.data.view.decode import decode_stream, is_field_position  # noqa: E402
from scmd.tok.pure import PureTokenizer  # noqa: E402
from scmdb_reader import _idrest  # noqa: E402

SH = "/data/scmd/scratch/v5d/ml-review/lanes/view/shard"
O = "/data/scmd/scratch/v5d/ml-review/verify/V-view/out"
r = ShardReader(SH)
V = int(r.manifest.geometry.vocab_size)
tok = PureTokenizer.from_artifact("ms16k")
assert tok.vocab_size == V, (tok.vocab_size, V)
g = np.asarray(r._a["gold"], dtype=np.int64)
need = set(((g[0::2] << 16) | g[1::2]).tolist())
parts = {}
with open(f"{O}/consts.jsonl", encoding="utf-8") as fh:
    for i, line in enumerate(fh):
        if i in need:
            x = json.loads(line)
            parts[i] = tuple(tuple(p) for p in x[2])
print("gold constants", len(need), len(parts), flush=True)
ids = r.const_ids()
hits = []
before = collections.Counter()
n_ptr = collections.Counter()
rows_hit = collections.Counter()
dig = open(f"{O}/v01_decoded_digests.tsv", "w", encoding="utf-8")
for i in range(len(r)):
    ex = r.example(i)
    gold = ex["gold"]
    for part in ("target", "proof"):
        d = decode_stream(ex[part], gold, V, tok, lambda c: parts[c])
        dig.write(f"{i}\t{part}\t{hashlib.blake2b(d.text.encode(), digest_size=12).hexdigest()}\t{len(d.pointers)}\n")
        for a, b, c in d.pointers:
            w = d.text[a:b]
            n_ptr["field" if not w.startswith("_root_.") else "root"] += 1
            if w.startswith("_root_.") and a >= 1 and d.text[a - 1] == ".":
                ch = d.text[a - 2] if a >= 2 else ""
                kind = "range_dotdot" if ch == "." else "after_expr_dot"
                n_ptr[kind] += 1
                if kind == "after_expr_dot":
                    rows_hit[int(ids[i])] += 1
                    before[ch] += 1
                    hits.append({"shard_row": i, "c": int(ids[i]), "decl": ex["decl"], "part": part,
                                 "char": ch, "char_is_idrest": _idrest(ch) if ch else None,
                                 "ctx": d.text[max(0, a - 30):b + 10], "written": w,
                                 "field_position": is_field_position(d.text[:a])})
    if i % 20000 == 0:
        print(i, dict(n_ptr), flush=True)
dig.close()
doc = {"rows_scanned": len(r), "pointers": dict(n_ptr), "hit_pointers": len(hits), "hit_rows": len(rows_hit),
       "char_before_dot": dict(before.most_common()), "hit_const_ids": sorted(rows_hit),
       "any_hit_char_idrest_or_closer": sum(1 for h in hits if h["char_is_idrest"] or h["field_position"]),
       "hits": hits}
json.dump(doc, open(f"{O}/v01_decode_scan.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in doc.items() if k not in ("hits", "hit_const_ids")}, ensure_ascii=False))
