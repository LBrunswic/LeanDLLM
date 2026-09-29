"""Cheap corpus-wide magnitudes for the patterns batch_01 found by hand. Read-only; ~1 GB peak.

(a) slot rests whose first word is a letter-word (a leftover keyword / written name) or `:=` (a body
    with no type) — per occurrence and per distinct token sequence;
(b) slot rests containing a `where` token (a structure-instance body rendered into the slot);
(c) slot rests at the Lp rest budget (248 tokens, i.e. truncated);
(d) proofs with `_root_.` text immediately before a pointer;
(e) theorem_shim rows whose whole proof is `by p2m_exact_reverting @_root_.⟦P⟧`.
Run from the v5c worktree with PYTHONPATH set to it.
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
V = r.manifest.geometry.vocab_size
LP_REST = r.manifest.geometry.lp - r.manifest.geometry.name_lp
tok = PureTokenizer.from_artifact("ms16k")
piece = [tok.decode_codec([i]) for i in range(V)]

prem = np.asarray(r._a["premise"])
plen = np.asarray(r._a["premise_len"]).astype(np.int64)
poff_rows = r._o["premise_len"]            # per-row offsets into premise_len
starts = np.zeros(len(plen), dtype=np.int64)
starts[1:] = np.cumsum(plen)[:-1]
assert starts[-1] + plen[-1] == len(prem), "slot layout is not contiguous"
nslot = len(plen)
row_of_slot = np.repeat(np.arange(len(poff_rows) - 1), np.diff(poff_rows))
print("slots", nslot, "rows", len(poff_rows) - 1)

first = prem[starts]
first_str = np.array([piece[i].lstrip() for i in range(V)], dtype=object)
is_word = np.array([bool(s) and (s[0].isalpha() or s[0] == "_") for s in first_str])
is_assign = np.array([s.startswith(":=") for s in first_str])
w_word = is_word[first]
w_assign = is_assign[first]

where_ids = [i for i in range(V) if piece[i].strip() == "where"]
mark = np.zeros(V, dtype=bool)
mark[where_ids] = True
has_where = np.add.reduceat(mark[prem].astype(np.int32), starts) > 0
at_lp = plen >= LP_REST


def distinct(mask):
    seen = set()
    for k in np.flatnonzero(mask):
        seen.add(prem[starts[k]:starts[k] + plen[k]].tobytes())
    return len(seen)


def lead_words(mask, n=15):
    c = collections.Counter()
    for k in np.flatnonzero(mask):
        w = tok.decode_codec([int(x) for x in prem[starts[k]:starts[k] + min(3, plen[k])]]).split()
        c[w[0] if w else "<blank>"] += 1
    return c.most_common(n)


out = {}
for name, m in (("leftover_word", w_word), ("body_no_type", w_assign), ("where_body", has_where), ("at_lp", at_lp)):
    out[name] = {"occurrences": int(m.sum()), "occ_frac": round(float(m.mean()), 6),
                 "distinct": distinct(m), "rows": int(len(np.unique(row_of_slot[m])))}
    print(name, out[name])
out["leftover_word_leads"] = lead_words(w_word)
print("leftover lead words:", out["leftover_word_leads"])

# (d) `_root_.` text right before a pointer, in proofs and targets
root_ids = {i for i in range(V) if piece[i].rstrip().endswith("_root_.")}
for key in ("proof", "target"):
    a = np.asarray(r._a[key])
    o = r._o[key]
    is_root = np.isin(a[:-1], list(root_ids)) & (a[1:] >= V)
    hit = np.flatnonzero(is_root)
    rows_hit = np.unique(np.searchsorted(o, hit, side="right") - 1)
    out[f"root_prefix_{key}"] = {"occurrences": int(len(hit)), "rows": int(len(rows_hit))}
    print(f"_root_. before pointer in {key}:", out[f"root_prefix_{key}"])

# (e) theorem_shim proofs
z = np.load(f"{SH}/atlas.npz")
atlas = json.load(open(f"{SH}/atlas.json"))
shim = np.flatnonzero(z["role"] == 3)
pat = collections.Counter()
for i in shim:
    p = r._slice("proof", int(i))
    s = []
    for x in p:
        x = int(x)
        s.append("⟦P⟧" if x >= V else piece[x])
    pat[tok.codec.decode("".join(s)) if False else "".join(s).strip()] += 0
    txt = "".join(s)
    key = "p2m_exact_reverting @_root_.⟦P⟧" if txt.strip() == "by p2m_exact_reverting @_root_.⟦P⟧" else \
          ("p2m_exact_reverting other" if "p2m_exact_reverting" in txt else "other")
    pat[key] += 1
pat = {k: v for k, v in pat.items() if v}
out["theorem_shim_proofs"] = {"n_rows": int(len(shim)), **pat}
print("theorem_shim proofs:", out["theorem_shim_proofs"])
json.dump(out, open("/data/scmd/scratch/v5c-review/tmp/reviewer01/corpus_counts.json", "w"), indent=1, ensure_ascii=False)
