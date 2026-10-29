"""Pass H: GAP-M2-032's label consequence — target pointers that sit in PROOF text carried by the
statement (rows whose stmt_source matches the gap's own rule `:=\\s*by\\s*\\n`), and field-label
pointers in `where`-statements. Counts pointers after the statement's own top-level `:=`/`where`."""
import json, re, sys, pickle
from collections import Counter
from pathlib import Path
import numpy as np
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c"); sys.path.insert(0, str(Path(__file__).parent))
from scmd.data.shard import ShardReader
from scmd.data.build import target_text
from scmd.tok.pure import PureTokenizer
import pass_b3 as B
from fetch import fetch
import multiprocessing as mp
A = pickle.loads((B.TMP / "pass_a.pkl").read_bytes())
reader = ShardReader(B.SHARD, check_geometry=False); ords = reader.decl_ords(); V = 16384
tok = PureTokenizer.from_artifact("ms16k")
GAP = re.compile(r":=\s*by\s*\n")
# find rows: need stmt_source for all rows -> fetch all (stmt only)
want = {int(o): i for i, o in enumerate(ords)}
recs = fetch(set(want), keys=("full_name", "stmt_source", "pp_type"))
c = Counter()
def top_assign(t):
    depth = 0
    for k, ch in enumerate(t):
        if ch in "([{⟨": depth += 1
        elif ch in ")]}⟩": depth -= 1
        elif depth == 0 and t.startswith(":=", k): return k
        elif depth == 0 and t.startswith(" where ", k): return k
    return -1
for o, i in want.items():
    d = recs[o]; stmt = d.get("stmt_source") or ""
    if not GAP.search(stmt): continue
    c["gap_rows"] += 1
    tgt = target_text(d)
    segs, ptrs = B.split_marked(B.decode_marked(reader.example(i)["target"], V, tok))
    cut = top_assign(tgt)
    if cut < 0: c["no_top_assign"] += 1; continue
    pos = 0; n_after = 0; n_all = len(ptrs)
    # recompute pointer offsets in the decoded target (segments are exact target text)
    at = len(segs[0])
    for k2, j in enumerate(ptrs):
        # pointer occupies the dep's written form; approximate position by the running offset
        if at > cut: n_after += 1
        at += 1 + len(segs[k2 + 1])  # marker counted as 1 char; enough to order against `cut`
    c["target_ptrs"] += n_all; c["target_ptrs_in_proof_text"] += n_after
    c["rows_with_ptr_in_proof_text"] += bool(n_after)
print(dict(c))
json.dump(dict(c), open(B.TMP / "pass_h.json", "w"), indent=1)
