"""Which premises produce empty / keyword-kept / typeless slots? Sampled (seed 9, 20k rows), read-only.
Joins sampled rows to their deps by (module, full_name) with a filtered stream of deps_ilean_v5c.jsonl."""
import sys, re, json, sqlite3
from collections import Counter, defaultdict
import numpy as np
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.data.shard import ShardReader
from scmd.tok.pure import PureTokenizer

N = 20000
r = ShardReader("/data/scmd/shards/corpus_v5c", check_geometry=False)
tok = PureTokenizer.from_artifact("ms16k")
rng = np.random.default_rng(9)
idx = sorted(int(i) for i in rng.choice(len(r), size=N, replace=False))
con = sqlite3.connect("file:/data/scmd/shards/corpus_v5c/atlas.sqlite?mode=ro", uri=True)
KW = re.compile(r"^(?:noncomputable |protected |private |scoped |nonrec |partial |unsafe )*(def|abbrev|lemma|theorem|instance|structure|class|inductive|opaque|axiom)\b")
def typeless(t):
    if not t or t[0] not in "({[⦃": return False
    depth = 0
    for i, ch in enumerate(t):
        if ch in "([{⦃⟨": depth += 1
        elif ch in ")]}⦄⟩": depth -= 1
        elif ch == ":" and depth == 0 and t[i:i+2] != ":=": return False
    return True
want = {}   # (module, name) -> list of (row, [(j, kind)])
for i in idx:
    e = r.example(i)
    hits = []
    for j, p in enumerate(e["premises"]):
        t = tok.codec.decode(tok.decode_codec([int(x) for x in p])) if len(p) else ""
        k = "empty" if not len(p) else "keyword_kept" if KW.match(t) else "typeless" if typeless(t) else None
        if k: hits.append((j, k))
    if hits:
        mod = con.execute("select module_s from rows where row=?", (i,)).fetchone()[0]
        want[(mod, e["decl"])] = hits
print("rows with a hit", len(want), file=sys.stderr)
by_kind = defaultdict(Counter)
found = 0
with open("/data/scmd/data/v5c/deps_ilean_v5c.jsonl", encoding="utf-8") as fh:
    for line in fh:
        rec = json.loads(line)
        mod = rec.get("module") or ""
        for d in rec.get("decls") or ():
            key = (str(d.get("module") or mod), d["full_name"])
            hits = want.get(key)
            if hits is None: continue
            found += 1
            deps = d.get("deps") or []
            for j, k in hits:
                by_kind[k][deps[j] if j < len(deps) else "?"] += 1
print("joined", found, file=sys.stderr)
for k, c in by_kind.items():
    print(k, "distinct premises", len(c), "occurrences", sum(c.values()))
    for n, v in c.most_common(15): print("   ", v, n)
