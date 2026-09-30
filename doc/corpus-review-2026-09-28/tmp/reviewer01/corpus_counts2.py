"""Refinements of corpus_counts.py: (1) classify slot rests that begin with a word into
declaration-keyword leftovers vs orphaned comment text (a leading `-- ...` line comment whose `--`
the renderer dropped as if it were the declaration's name), (2) `_root_.` text before a pointer,
decided on the decoded text of the preceding tokens (the shim's `@_root_.` splits differently).
"""
import collections
import json
import sys

import numpy as np

sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.data.shard import ShardReader  # noqa: E402
from scmd.tok.pure import PureTokenizer  # noqa: E402

SH = "/data/scmd/shards/corpus_v5c"
r = ShardReader(SH, check_geometry=False)
V = 16384
tok = PureTokenizer.from_artifact("ms16k")
piece = [tok.decode_codec([i]) for i in range(V)]
prem = np.asarray(r._a["premise"])
plen = np.asarray(r._a["premise_len"]).astype(np.int64)
poff = r._o["premise_len"]
starts = np.zeros(len(plen), dtype=np.int64)
starts[1:] = np.cumsum(plen)[:-1]
row_of_slot = np.repeat(np.arange(len(poff) - 1), np.diff(poff))
first = prem[starts]
is_word = np.array([bool(s.lstrip()) and (s.lstrip()[0].isalpha() or s.lstrip()[0] == "_") for s in piece])
cand = np.flatnonzero(is_word[first])

DECL = {"def", "abbrev", "noncomputable", "lemma", "theorem", "instance", "local", "scoped", "private",
        "protected", "nonrec", "partial", "unsafe", "irreducible_def", "structure", "class", "inductive",
        "opaque", "axiom", "alias", "where", "example", "macro", "syntax", "notation", "elab"}
cls_occ = collections.Counter()
cls_rows = collections.defaultdict(set)
cls_distinct = collections.defaultdict(set)
cls_ex = collections.defaultdict(list)
has_marker = collections.Counter()
for k in cand:
    toks = [int(x) for x in prem[starts[k]:starts[k] + plen[k]]]
    head = tok.decode_codec(toks[:4]).split()
    lead = head[0] if head else "<blank>"
    c = "decl_keyword" if lead in DECL else ("blank" if lead == "<blank>" else "comment_or_other")
    cls_occ[c] += 1
    cls_rows[c].add(int(row_of_slot[k]))
    b = prem[starts[k]:starts[k] + plen[k]].tobytes()
    if b not in cls_distinct[c]:
        cls_distinct[c].add(b)
        if c == "comment_or_other":
            txt = tok.codec.decode(tok.decode_codec(toks))
            if "--" in txt or "/-" in txt:
                has_marker["distinct_with_marker"] += 1
            if len(cls_ex[c]) < 12:
                cls_ex[c].append((int(row_of_slot[k]), txt[:160]))
out = {c: {"occurrences": cls_occ[c], "rows": len(cls_rows[c]), "distinct": len(cls_distinct[c])} for c in cls_occ}
out["comment_or_other_distinct_with_remaining_marker"] = has_marker["distinct_with_marker"]
out["comment_or_other_examples"] = cls_ex["comment_or_other"]
for c in cls_occ:
    print(c, out[c])
print("comment_or_other distinct with a remaining -- or /- marker:", has_marker["distinct_with_marker"])
for row, txt in cls_ex["comment_or_other"]:
    print("  ", row, repr(txt))

# `_root_.` before a pointer, on decoded text
for key in ("proof", "target"):
    a = np.asarray(r._a[key])
    o = r._o[key]
    ptr = np.flatnonzero(a >= V)
    hits = []
    for p in ptr:
        lo = max(0, p - 3)
        prev = "".join(piece[int(x)] if int(x) < V else "\u0000" for x in a[lo:p])
        if prev.split("\u0000")[-1].endswith("_root_."):
            hits.append(p)
    hits = np.asarray(hits, dtype=np.int64)
    rows_hit = np.unique(np.searchsorted(o, hits, side="right") - 1) if len(hits) else np.array([])
    out[f"root_prefix_{key}"] = {"occurrences": int(len(hits)), "rows": int(len(rows_hit))}
    print(f"_root_. before pointer in {key} (decoded):", out[f"root_prefix_{key}"])
json.dump(out, open("/data/scmd/scratch/v5c-review/tmp/reviewer01/corpus_counts2.json", "w"), indent=1, ensure_ascii=False)
