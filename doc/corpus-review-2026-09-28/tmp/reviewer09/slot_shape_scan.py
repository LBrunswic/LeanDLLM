"""Sampled scan of slot-text shapes (read-only): empty slots, leftover keywords, bodies/proofs,
identical texts for distinct slots within one row, truncation at Lp. Seed 9, same sample as rfl scan."""
import sys, re, json
from collections import Counter
import numpy as np
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.data.shard import ShardReader
from scmd.tok.pure import PureTokenizer

N = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
r = ShardReader("/data/scmd/shards/corpus_v5c", check_geometry=False)
tok = PureTokenizer.from_artifact("ms16k")
LP_REST = r.manifest.geometry.lp - r.manifest.geometry.name_lp
rng = np.random.default_rng(9)
idx = sorted(int(i) for i in rng.choice(len(r), size=N, replace=False))
KW = re.compile(r"^(?:noncomputable |protected |private |scoped |nonrec |partial |unsafe )*(def|abbrev|lemma|theorem|instance|structure|class|inductive|opaque|axiom)\b")
cache = {}
def text(p):
    k = bytes(np.asarray(p, dtype=np.uint16))
    t = cache.get(k)
    if t is None:
        t = tok.codec.decode(tok.decode_codec([int(x) for x in p]))
        cache[k] = t
    return t
c = Counter(); rows = Counter(); ex = {}
n_slots = 0
for i in idx:
    e = r.example(i)
    seen = {}
    flags = set()
    for j, p in enumerate(e["premises"]):
        n_slots += 1
        t = text(p)
        kinds = []
        if len(p) == 0: kinds.append("empty")
        if KW.match(t): kinds.append("keyword_kept")
        if len(p) >= LP_REST: kinds.append("truncated")
        depth = 0; top_assign = False
        for ch_i, ch in enumerate(t):
            if ch in "([{⦃⟨": depth += 1
            elif ch in ")]}⦄⟩": depth -= 1
            elif depth == 0 and t.startswith(":=", ch_i):
                top_assign = True; break
        if top_assign: kinds.append("has_:=")
        if re.search(r"\swhere(\s|$)", t): kinds.append("has_where")
        if re.search(r"(^|\s|\()by\s", t) and (top_assign or " where " in t or t.startswith(":= ") ): kinds.append("has_by")
        if re.search(r"\|\s*\S.*=>", t) and re.search(r"(^|\s)\|\s", t): kinds.append("has_alternative")
        if re.search(r"/-|--", t): kinds.append("comment")
        if t.startswith("(") or t.startswith("{") or t.startswith("[") or t.startswith("⦃"):
            # binder list with no top-level ' : ' after the binders -> typeless
            depth = 0; top_colon = False
            for ch_i, ch in enumerate(t):
                if ch in "([{⦃⟨": depth += 1
                elif ch in ")]}⦄⟩": depth -= 1
                elif ch == ":" and depth == 0 and t[ch_i:ch_i+2] != ":=":
                    top_colon = True; break
            if not top_colon: kinds.append("typeless_binders")
        k = bytes(np.asarray(p, dtype=np.uint16))
        if len(p) and k in seen: kinds.append("identical_to_other_slot")
        seen.setdefault(k, j)
        for kd in kinds:
            c[kd] += 1; flags.add(kd)
            ex.setdefault(kd, [])
            if len(ex[kd]) < 3 and (not ex[kd] or ex[kd][-1][2] != t[:140]):
                ex[kd].append((i, e["decl"][:60], t[:140]))
    for f in flags: rows[f] += 1
print(json.dumps({"sampled_rows": N, "slot_occurrences": n_slots, "occurrences": dict(c),
                  "rows_with": {k: [v, round(v / N, 4)] for k, v in rows.items()}}, indent=1, ensure_ascii=False))
for k, v in ex.items():
    print(k)
    for x in v: print("   ", x)
