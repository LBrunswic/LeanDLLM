"""Sampled scan: how often is an rcases/obtain/rintro PATTERN `rfl` turned into a pointer to the rfl slot?

Read-only. Samples N rows (seed 9), decodes proof with pointer markers (codec-level join, one decode),
identifies slots whose rest decodes to rfl's bank type, and classifies each pointer occurrence to such a
slot as 'pattern' (inside an obtain/rcases/rintro pattern) or 'term'.
"""
import sys, re, json
import numpy as np
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.data.shard import ShardReader
from scmd.tok.pure import PureTokenizer

N = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
r = ShardReader("/data/scmd/shards/corpus_v5c", check_geometry=False)
tok = PureTokenizer.from_artifact("ms16k")
V = r.manifest.geometry.vocab_size
RFL_REST = ": ∀ {α : Sort u_1} {a : α}, a = a"
rng = np.random.default_rng(9)
idx = sorted(int(i) for i in rng.choice(len(r), size=N, replace=False))

def dec(ids):
    parts, run = [], []
    for x in ids:
        x = int(x)
        if x >= V:
            if run: parts.append(tok.decode_codec(run)); run = []
            parts.append(f"\x00P{x - V}\x00")
        else:
            run.append(x)
    if run: parts.append(tok.decode_codec(run))
    return tok.codec.decode("".join(parts))

PAT_HEADS = re.compile(r"\b(obtain|rcases|rintro)\b")
n_rows_rfl_slot = n_rows_pattern = n_occ_pattern = n_occ_term = 0
examples = []
for i in idx:
    ex = r.example(i)
    rfl_slots = set()
    for j, p in enumerate(ex["premises"]):
        if len(p) == 14:  # rfl's bank rest is 14 tokens (dossier: tok=14)
            if tok.codec.decode(tok.decode_codec([int(t) for t in p])) == RFL_REST:
                rfl_slots.add(j)
    if not rfl_slots:
        continue
    n_rows_rfl_slot += 1
    proof = dec(ex["proof"])
    row_pattern = False
    for m in re.finditer(r"\x00P(\d+)\x00", proof):
        if int(m.group(1)) not in rfl_slots:
            continue
        line_start = proof.rfind("\n", 0, m.start()) + 1
        before = proof[line_start:m.start()]
        h = None
        for hm in PAT_HEADS.finditer(before):
            h = hm
        is_pat = False
        if h is not None:
            seg = before[h.start():]
            if h.group(1) == "obtain":
                is_pat = ":=" not in seg          # still inside the pattern, before `:=`
            elif h.group(1) == "rcases":
                is_pat = " with " in seg          # after `with`
            else:  # rintro
                is_pat = True
            # a following `;`/`<;>` tactic separator would end the pattern; keep simple
            if ";" in seg[len(h.group(0)):] and h.group(1) == "rintro":
                is_pat = seg.rfind(";") < seg.rfind("rintro")
        if is_pat:
            n_occ_pattern += 1; row_pattern = True
            if len(examples) < 12:
                examples.append((i, ex["decl"], proof[max(line_start, m.start()-60):m.end()+20].replace("\x00", "⟦").replace("\n", "⏎")))
        else:
            n_occ_term += 1
    n_rows_pattern += row_pattern
print(json.dumps({"sampled": N, "rows_with_rfl_slot": n_rows_rfl_slot, "rows_with_pattern_pointer": n_rows_pattern,
                  "pattern_occurrences": n_occ_pattern, "term_occurrences": n_occ_term}, indent=1))
for e in examples:
    print(e)
