"""Step 2b: the build's literal near_duplicate_pairs on the TEMPORAL split only (fast), shingles interned."""
import json, pickle, sys, time
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
import scmd.data.splits as SP
T = Path("/data/scmd/scratch/v5c-review/tmp/splits"); S = Path("/data/scmd/shards/corpus_v5c")
t0 = time.time()
st = pickle.load((T / "s1_stmts_only.pkl").open("rb"))
asg = json.loads((S / "splits.json").read_text())["assignment"]
orig = SP.shingles; tok = {}
cache = {s: frozenset(tok.setdefault(t, len(tok)) for t in orig(s)) for s in st.values()}
SP.shingles = lambda statement, *, n=SP.SHINGLE_N: cache[statement]
tr = frozenset(n for n, a in asg.items() if a["temporal"] == "train")
te = frozenset(n for n, a in asg.items() if a["temporal"] == "test")
r = SP.near_duplicate_pairs(SP.Split(name="temporal", train=tr, test=te), st, threshold=0.9)
out = {"n_test": r.n_test, "n_near_dup": r.n_near_dup, "frac": r.frac, "offenders": r.offenders,
       "wall_s": round(time.time() - t0, 1)}
(T / "s2b_temporal_literal.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps({k: v for k, v in out.items() if k != "offenders"}))
