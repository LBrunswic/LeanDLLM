"""verify_slots — CLAIM 5: the theorem-shim's one premise, cut at the Lp cap.

For every row whose atlas role is theorem_shim (code 3): its slots, which premise each is, whether that
premise is a P2M `….solution`, and whether the shard's slot is AT the 248-token rest cap while its
untruncated rendering is longer (so the cap cut it — `scmd/data/build.py:696-701`, `toks[:lp-name_lp]`).
For a cut slot: where the cut falls relative to the signature's top-level `:` (the conclusion starts
after it) and to any depth-0 `:=` (a body the rendering should not have carried), in TOKENS, by
encoding the rendering's prefix exactly as the build encodes the whole (`encode_continuation`).
"""
import json, pickle, random, re, sys
from collections import Counter
from pathlib import Path
import numpy as np

WT = "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c"
sys.path.insert(0, WT)
from scmd.tok.pure import PureTokenizer          # noqa: E402
from scmd.tok.align import encode_continuation    # noqa: E402

OUT = Path("/data/scmd/scratch/v5c-review/tmp/verify_slots")
CAP = 248
names = pickle.load(open(OUT / "names.pkl", "rb"))["names"]
idx = np.load(OUT / "idx.npz")
name_id, row_of_slot, occ, role = idx["name_id"], idx["row_of_slot"], idx["occ"], idx["role"]
nslots_row = idx["nslots_row"]
ren = np.load(OUT / "render.npz"); srcs, shard_len, full_len = ren["srcs"], ren["shard_len"], ren["full_len"]
tx = pickle.load(open(OUT / "render_txt.pkl", "rb")); shard_txt, rest_txt = tx["shard_txt"], tx["rest_txt"]
rx = pickle.load(open(OUT / "records_extract.pkl", "rb")); prem, rowrec = rx["prem"], rx["rowrec"]; del rx
tok = PureTokenizer.from_artifact("ms16k")
OPEN, CLOSE = "([{⟨⦃", ")]}⟩⦄"


def top(t, what):
    depth = 0
    for k, c in enumerate(t):
        if c in OPEN: depth += 1
        elif c in CLOSE: depth = max(0, depth - 1)
        elif depth == 0 and t.startswith(what, k):
            if what == ":" and t.startswith(":=", k):
                continue
            return k
    return -1


shim_rows = np.flatnonzero(role == 3)
slot_rows = np.isin(row_of_slot, shim_rows)
res = {"shim_rows": int(len(shim_rows)), "slots_per_shim_row": Counter(nslots_row[shim_rows].tolist()).most_common()}
kinds = Counter(); cut_where = Counter(); samples = []
rows_capped = 0; rows_one_solution = 0
colon_tok_hist = []
for r in shim_rows:
    s_idx = np.flatnonzero(row_of_slot == r) if False else None
start_of = np.zeros(len(role) + 1, dtype=np.int64); start_of[1:] = np.cumsum(nslots_row)
detail = []
for r in shim_rows:
    a, b = start_of[r], start_of[r + 1]
    nids = name_id[a:b]
    sol = [int(x) for x in nids if names[int(x)].endswith(".solution")]
    if len(nids) == 1 and sol:
        rows_one_solution += 1
    for nid in nids:
        nid = int(nid)
        is_sol = names[nid].endswith(".solution")
        capped = shard_len[nid] == CAP and full_len[nid] > CAP
        kinds[(is_sol, bool(capped))] += 1
        if is_sol and capped:
            rest = rest_txt[nid]
            ci = top(rest, ":"); ai = top(rest, ":=")
            ctok = len(encode_continuation(tok, rest[:ci])) if ci > 0 else -1
            atok = len(encode_continuation(tok, rest[:ai].rstrip())) if ai > 0 else -1
            if ci < 0:
                w = "no top-level colon"
            elif ctok >= CAP:
                w = "cut before the conclusion's colon (whole conclusion lost)"
            elif ai < 0 or atok > CAP:
                w = "cut inside the conclusion (its tail lost)"
            else:
                w = "cut only in a body after `:=` (conclusion complete)"
            cut_where[w] += 1
            colon_tok_hist.append(ctok)
            detail.append((int(r), names[nid], w, int(full_len[nid]), ctok, atok))
    if any(shard_len[int(x)] == CAP and full_len[int(x)] > CAP and names[int(x)].endswith(".solution") for x in nids):
        rows_capped += 1
res["rows_whose_only_slot_is_a_solution"] = rows_one_solution
res["slot_kinds (is_solution, capped)"] = {str(k): v for k, v in kinds.items()}
res["rows_with_capped_solution_slot"] = rows_capped
res["rows_with_capped_solution_slot_frac"] = round(rows_capped / len(shim_rows), 4)
res["where_the_cut_falls"] = dict(cut_where)
ch = np.array([c for c in colon_tok_hist if c >= 0])
res["conclusion_colon_token_position_of_capped (p10,p50,p90,max)"] = [int(np.percentile(ch, q)) for q in (10, 50, 90)] + [int(ch.max())]
res["full_len_of_capped_solution_slots (p10,p50,p90,max)"] = [int(np.percentile([d[3] for d in detail], q)) for q in (10, 50, 90)] + [int(max(d[3] for d in detail))]
# distinct solution premises (one solution may back several shim rows)
res["distinct_capped_solution_premises"] = len({d[1] for d in detail})
# is the shim's TARGET complete where its only slot is cut? the target is not Lp-bound (Lt = 8192)
tl = Counter()
for (r, n, w, fl_, ct, at) in detail:
    tl["target_longer_than_248_tokens?"] += 0
rng = random.Random(20260928)
for (r, n, w, fl_, ct, at) in rng.sample(detail, 20):
    rest = rest_txt[names.index(n)] if False else None
    samples.append({"row": r, "premise": n, "verdict": w, "full_len": fl_, "colon_tok": ct, "assign_tok": at})
res["samples"] = samples
json.dump(res, open(OUT / "claim5.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in res.items() if k != "samples"}, indent=1, ensure_ascii=False))
pickle.dump(detail, open(OUT / "claim5_detail.pkl", "wb"))
