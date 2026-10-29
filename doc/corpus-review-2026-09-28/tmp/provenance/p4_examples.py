"""Decode chosen rows' slots and show the competing records for a multi-environment premise name."""
import json, pickle, sys
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.data.shard import ShardReader  # noqa: E402
from scmd.tok.pure import PureTokenizer  # noqa: E402

SH = "/data/scmd/shards/corpus_v5c"
REC = "/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl"
DEPS = "/data/scmd/data/v5c/deps_ilean_v5c.jsonl"
tok = PureTokenizer.from_artifact("ms16k")
r = ShardReader(SH, check_geometry=False)
ords = r.decl_ords()
cases = [(int(a), b) for a, b in (x.split(":", 1) for x in sys.argv[1:])]
D = pickle.load(open("/data/scmd/scratch/v5c-review/tmp/provenance/p1_records.pkl", "rb"))
want_names = {dep for _, dep in cases}
recs = {n: [] for n in want_names}
with open(REC, encoding="utf-8") as fh:
    for line in fh:
        if not any(n in line for n in want_names):
            continue
        for d in json.loads(line).get("decls") or ():
            if d.get("full_name") in recs:
                recs[d["full_name"]].append((d["module"], (d.get("pp_type") or "")[:300], d.get("is_private")))


def dec(ids):
    out, run = [], []
    for t in ids:
        t = int(t)
        if t >= 16384:
            if run:
                out.append(tok.decode_codec(run)); run = []
            out.append(f"⟦P{t-16384}⟧")
        else:
            run.append(t)
    if run:
        out.append(tok.decode_codec(run))
    return tok.codec.decode("".join(out)) if hasattr(tok, "codec") else "".join(out)

row_deps = {}
keys = {(D["modules"][int(ords[i])], D["names"][int(ords[i])]): i for i, _ in cases}
with open(DEPS, encoding="utf-8") as fh:
    for line in fh:
        rec = json.loads(line)
        for d in rec.get("decls") or ():
            k = (d["module"], d["full_name"])
            if k in keys:
                row_deps[keys[k]] = d["deps"]
for i, dep in cases:
    ex = r.example(i)
    deps = row_deps[i]
    j = deps.index(dep)
    print("=" * 100)
    print("row", i, ex["decl"], "module", D["modules"][int(ords[i])])
    print("TARGET:", dec(ex["target"])[:400])
    print("PROOF:", dec(ex["proof"])[:400])
    prem = ex["premises"][j] if "premises" in ex else None
    print(f"SLOT P{j} (dep {dep}):", dec(prem)[:400] if prem is not None else "?")
    for m, pp, priv in recs[dep]:
        print("   record:", m, "private" if priv else "", "|", pp[:250])
