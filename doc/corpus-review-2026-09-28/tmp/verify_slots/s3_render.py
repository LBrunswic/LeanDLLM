"""verify_slots step 3 — per distinct premise: the shard's own slot tokens, decoded, and an exactness
check of my record join against the build's rendering.

For every one of the 671,070 distinct premises the shard's slots cite:
  shard_ids   the tokens the shard actually carries (first occurrence; step 1 showed every occurrence
              of a premise is byte-identical)
  shard_txt   tok.decode_codec(shard_ids) — the slot rest as a string, leading space kept
  src         'record' if my step-2 join found a first record with a pp_type, else 'bank' (last bank row,
              load_bank semantics), else 'none'
  rest        the build's rendering of that record (premise_rest SOURCE / HYP), used ONLY to test that
              my join reproduces the shard id-for-id: exact = encode_continuation(rest)[:248] == shard_ids
  full_len    len(encode_continuation(rest)) — the untruncated length, so a capped slot's loss is known
"""
import json, pickle, sys, time
from pathlib import Path
import numpy as np

T0 = time.time()
WT = "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c"
sys.path.insert(0, WT)
from scmd.tok.pure import PureTokenizer               # noqa: E402
from scmd.tok.align import encode_continuation         # noqa: E402
from scmd.data.premise import premise_rest, SOURCE, HYP  # noqa: E402

OUT = Path("/data/scmd/scratch/v5c-review/tmp/verify_slots")
SH = Path("/data/scmd/shards/corpus_v5c")
BANK = Path("/data/scmd/data/v5c/bank_merged_v5c.jsonl")
CAP = 256 - 8
LIMIT = int(sys.argv[1]) if len(sys.argv) > 1 else 0

idx = np.load(OUT / "idx.npz")
first_slot, start, length = idx["first_slot"], idx["start"], idx["length"]
names = pickle.load(open(OUT / "names.pkl", "rb"))["names"]
rx = pickle.load(open(OUT / "records_extract.pkl", "rb"))
prem = rx["prem"]
del rx
bank = {}
with BANK.open("r", encoding="utf-8") as fh:
    for line in fh:
        line = line.strip()
        if not line:
            continue
        for row in json.loads(line).get("rows") or ():
            bank[row["name"]] = row.get("hyp_type")
print("bank rows", len(bank), f"{time.time()-T0:.0f}s", flush=True)
arr = np.memmap(SH / "premise.u16", dtype=np.uint16, mode="r")
tok = PureTokenizer.from_artifact("ms16k")

N = len(names) if not LIMIT else LIMIT
srcs = np.zeros(N, dtype=np.int8)      # 0 record, 1 bank, 2 none
exact = np.zeros(N, dtype=np.int8)     # 1 exact, 0 mismatch, -1 not checkable
full_len = np.zeros(N, dtype=np.int32)
shard_len = np.zeros(N, dtype=np.int32)
shard_txt, rest_txt = [None] * N, [None] * N
for nid in range(N):
    s = first_slot[nid]
    ids = arr[start[s]:start[s] + length[s]]
    shard_len[nid] = len(ids)
    shard_txt[nid] = tok.decode_codec([int(x) for x in ids])
    n = names[nid]
    rec = prem.get(n)
    try:
        if rec is not None:
            rest = premise_rest(n, rec["pp_type"], style=SOURCE, stmt_source=rec["stmt_source"] or "")
            srcs[nid] = 0
        elif n in bank:
            rest = premise_rest(n, bank[n], style=HYP)
            srcs[nid] = 1
        else:
            srcs[nid] = 2; exact[nid] = -1; continue
        enc = encode_continuation(tok, rest)
        full_len[nid] = len(enc)
        exact[nid] = int(list(enc[:CAP]) == [int(x) for x in ids])
        rest_txt[nid] = rest
    except Exception as exc:  # noqa: BLE001
        exact[nid] = -1; rest_txt[nid] = f"<ERR {exc}>"
    if nid % 100000 == 0:
        print(nid, f"{time.time()-T0:.0f}s", flush=True)
print("src counts", np.bincount(srcs, minlength=3).tolist(), "exact", np.unique(exact, return_counts=True),
      f"{time.time()-T0:.0f}s", flush=True)
if not LIMIT:
    np.savez(OUT / "render.npz", srcs=srcs, exact=exact, full_len=full_len, shard_len=shard_len)
    pickle.dump({"shard_txt": shard_txt, "rest_txt": rest_txt}, open(OUT / "render_txt.pkl", "wb"), protocol=5)
print("done", f"{time.time()-T0:.0f}s")
