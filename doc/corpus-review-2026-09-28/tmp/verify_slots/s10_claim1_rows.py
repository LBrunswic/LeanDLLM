"""CLAIM 1, row level: Article 13's committed 22,714 rows (target 271, proof 1,924, slots) re-derived
with the audit's own decode convention (runs between pointers decoded separately, a sentinel at each
pointer) and comment_spans, then corrected by the rows whose only comment is an eaten-marker slot."""
import json, sys
from pathlib import Path
import numpy as np
OUT = Path("/data/scmd/scratch/v5c-review/tmp/verify_slots")
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c"); sys.path.insert(0, str(OUT))
from scmd.tok.pure import PureTokenizer   # noqa: E402
from audit_lexer import comment_spans      # noqa: E402
SH = Path("/data/scmd/shards/corpus_v5c"); V = 16384
tok = PureTokenizer.from_artifact("ms16k")
idx = np.load(OUT / "idx.npz"); name_id, row_of_slot = idx["name_id"], idx["row_of_slot"]
eaten = np.load(OUT / "claim1_eaten.npy") > 0; audit_hit = np.load(OUT / "claim1_audit_hit.npy")
R = int(len(idx["nslots_row"]))


def dec(ids):
    parts, run = [], []
    for x in ids:
        x = int(x)
        if x >= V:
            if run: parts.append(tok.decode(run)); run = []
            parts.append("\u0000")
        else:
            run.append(x)
    if run: parts.append(tok.decode(run))
    return "".join(parts)


hit = {}
for key in ("target", "proof"):
    a = np.memmap(SH / f"{key}.u16", dtype=np.uint16, mode="r"); o = np.fromfile(SH / f"{key}.off", dtype=np.int64)
    h = np.zeros(R, dtype=bool)
    for r in range(R):
        seg = a[o[r]:o[r + 1]]
        t = dec(seg)
        if ("--" in t or "/-" in t) and comment_spans(t):
            h[r] = True
    hit[key] = h
slot_aud = np.zeros(R, dtype=bool); slot_aud[np.unique(row_of_slot[audit_hit[name_id]])] = True
slot_eat = np.zeros(R, dtype=bool); slot_eat[np.unique(row_of_slot[eaten[name_id]])] = True
any_aud = hit["target"] | hit["proof"] | slot_aud
any_corr = any_aud | slot_eat
res = {"target_rows": int(hit["target"].sum()), "proof_rows": int(hit["proof"].sum()),
       "slot_rows_audit": int(slot_aud.sum()), "rows_any_audit": int(any_aud.sum()),
       "slot_rows_corrected": int((slot_aud | slot_eat).sum()),
       "rows_any_corrected": int(any_corr.sum()), "rows_any_corrected_frac": round(float(any_corr.mean()), 4),
       "rows_added_by_eaten_markers": int((any_corr & ~any_aud).sum())}
print(json.dumps(res, indent=1))
json.dump(res, open(OUT / "claim1_rows.json", "w"), indent=1)
# add rows whose TARGET begins with eaten-marker comment prose (s12_target_eaten.py)
t_eat = np.zeros(R, dtype=bool)
for h in json.load(open(OUT / "claim1_targets_rows.json")):
    t_eat[h] = True
any_corr2 = any_corr | t_eat
res2 = {"target_rows_corrected": int((hit["target"] | t_eat).sum()),
        "rows_any_corrected_incl_targets": int(any_corr2.sum()),
        "rows_any_corrected_incl_targets_frac": round(float(any_corr2.mean()), 4)}
print(json.dumps(res2, indent=1)); res.update(res2)
json.dump(res, open(OUT / "claim1_rows.json", "w"), indent=1)
