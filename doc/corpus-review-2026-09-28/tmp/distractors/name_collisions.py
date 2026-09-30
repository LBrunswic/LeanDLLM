"""The randomised slot-name pool a v5c run would use (`scmd.data.cli._name_pool`: collision-checked against
env_names_v1.tsv, corpus_v2's mathlib table) — re-checked against corpus_v5c's own environment tables."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from scmd.common.paths import load_host_config
from scmd.data.cli import _name_pool
from scmd.tok.hf import LeanTokenizer
tok = LeanTokenizer.from_artifact('ms16k')
cfg = load_host_config()
pool, table_v1 = _name_pool(cfg, tok, seed=0)
names = set(pool.names)
res = {'pool': len(pool.names), 'collisions_vs_env_names_v1 (what _name_pool checks)': len(names & table_v1)}
for f in ('env_names_v5_mathlib.tsv', 'env_names_v1.flt_p2m.tsv', 'env_names_v1.flt_definitions.tsv',
          'env_names_v1.flt_theorems.tsv'):
    full = set(); last = set()
    with open(f'/data/scmd/lean/{f}', encoding='utf-8') as fh:
        for ln in fh:
            n = ln.split('\t', 1)[0]
            full.add(n)
    hit = sorted(names & full)
    res[f] = {'table_names': len(full), 'exact_collisions': len(hit), 'examples': hit[:10]}
json.dump(res, open('/data/scmd/scratch/v5c-review/tmp/distractors/name_collisions.json', 'w'), indent=1)
print(json.dumps(res, indent=1, ensure_ascii=False))
