"""Claim 1 extended to TARGETS: target_text (scmd/data/build.py:322-330) renders the row's own statement
through the same _from_source, so a head comment's marker is eaten there too. Counted with the same
head lexer as s4_claim1.py; the decoded target is checked to begin with the comment's words, and the
Article 13 instrument is run on the audit's decode of the target."""
import json, pickle, sys, random
from pathlib import Path
import numpy as np
OUT = Path("."); sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c"); sys.path.insert(0, ".")
from scmd.tok.pure import PureTokenizer
from audit_lexer import comment_spans
src = open("s4_claim1.py").read(); ns = {}
exec(src[src.index("def block_end"):src.index("eaten = np.zeros")], ns); head = ns["head"]
rowrec = pickle.load(open("records_extract.pkl", "rb"))["rowrec"]
SH = Path("/data/scmd/shards/corpus_v5c"); V = 16384
tok = PureTokenizer.from_artifact("ms16k")
a = np.memmap(SH / "target.u16", dtype=np.uint16, mode="r"); o = np.fromfile(SH / "target.off", dtype=np.int64)
def dec(ids):
    parts, run = [], []
    for x in ids:
        x = int(x)
        if x >= V:
            if run: parts.append(tok.decode(run)); run = []
            parts.append("\u0000")
        else: run.append(x)
    if run: parts.append(tok.decode(run))
    return "".join(parts)
hits = []
for r, rec in rowrec.items():
    s = rec["stmt_source"] or ""
    h = head(s)
    first = next((e for e in h if e[0] not in ("doc", "attr")), None)
    if first is not None and first[0] in ("line", "block"):
        t = dec(a[o[r]:o[r + 1]])
        words = s[first[1]:first[2]].split()
        want = " ".join(words[1:3])
        hits.append((r, rec["full_name"], first[0], bool(comment_spans(t)), " ".join(t.split()).startswith(want) if want else None, t[:160], s[first[1]:first[2]][:100]))
res = {"rows_target_eaten": len(hits), "target_starts_with_comment_words": sum(1 for h in hits if h[4]),
       "visible_to_audit": sum(1 for h in hits if h[3]), "invisible_to_audit": sum(1 for h in hits if not h[3]),
       "samples": [dict(zip(("row", "decl", "kind", "audit_sees", "prefix_ok", "target", "comment"), h))
                   for h in random.Random(20260928).sample(hits, min(15, len(hits)))]}
print(json.dumps({k: v for k, v in res.items() if k != "samples"}, indent=1))
for x in res["samples"][:15]:
    print(x["row"], x["decl"][-50:], "| audit:", x["audit_sees"], "|", repr(x["target"][:120]))
json.dump(res, open("claim1_targets.json", "w"), indent=1, ensure_ascii=False)
json.dump([int(h[0]) for h in hits], open("claim1_targets_rows.json", "w"))   # read by s10_claim1_rows.py
