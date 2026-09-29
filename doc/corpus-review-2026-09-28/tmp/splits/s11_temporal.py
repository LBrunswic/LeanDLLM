"""Step 11 (splits lane): re-derive the temporal split with the build's own function and inputs.
`temporal_split_per_source(decl_files, sources, band=(0.03, 0.12))` (cli.py:2521) over the build's
first-wins decl_files (s1), node1-v5 sources. Read-only: one `git log` per source."""
import json, pickle, sys, time
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from scmd.common.paths import load_host_config
from scmd.data.splits import temporal_split_per_source
T = Path("/data/scmd/scratch/v5c-review/tmp/splits"); S = Path("/data/scmd/shards/corpus_v5c")
t0 = time.time()
decl_files = pickle.load((T / "s1_proof_meta.pkl").open("rb"))["file_of"]
sp, info = temporal_split_per_source(decl_files, load_host_config("node1-v5").lean.sources, band=(0.03, 0.12))
asg = json.loads((S / "splits.json").read_text())["assignment"]
built = {n for n, a in asg.items() if a["temporal"] == "test"}
built_info = json.loads((S / "SUMMARY.json").read_text())["detail"]["temporal_cut"]
out = {"n_test": len(sp.test), "equals_splits_json": set(sp.test) == built,
       "sym_diff": len(set(sp.test) ^ built), "per_source_equal": info["per_source"] == built_info["per_source"],
       "per_source": {k: {kk: v[kk] for kk in ("status", "held_files", "n_files", "cut_stamp")} for k, v in info["per_source"].items()},
       "wall_s": round(time.time() - t0, 1)}
(T / "s11_temporal.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps(out, indent=1))
