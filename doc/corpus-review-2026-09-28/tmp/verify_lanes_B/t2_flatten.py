"""verify_lanes_B T2: what whitespace flattening (scmd/data/premise.py:147) does to targets and SOURCE
slots, with my own comment lexer (leanlex.comment_spans) and a tactic-SEQUENCE test for `by` blocks.

Hazard classes, on strip_attributes(stmt_source) (exactly the text _from_source flattens):
  line_comment_swallow : a `--` comment followed (on a later line) by more text.
     .code   -> the following text contains CODE (not only comments): a Lean reader of the flattened
               text loses it (REAL hazard);
     .comment_only -> only more comments follow (harmless).
  leading_comment      : the stripped text STARTS with `--`, so _from_source's name-dropping step
                         deletes the `--` and the prose becomes statement text.
  by_newline           : a `by` whose next token is on a new line.
     .seq   -> the block holds >= 2 tactics at its base column: flattening joins them into one line,
               `by t1 t2`, a different parse (REAL hazard);
     .single -> one tactic (possibly wrapped): `by t` is the same parse (harmless).
"""
import sys, os, json, pickle, time, random
import numpy as np
import multiprocessing as mp
from collections import Counter, defaultdict

sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
OUT = os.path.dirname(os.path.abspath(__file__))
SH = "/data/scmd/shards/corpus_v5c"
DEPS = "/data/scmd/data/v5c/deps_ilean_v5c.jsonl"


def col(t, pos):
    return pos - (t.rfind("\n", 0, pos) + 1)


def analyse(stmt):
    from scmd.lean.verify import strip_attributes
    import leanlex
    s = strip_attributes(stmt)
    res = Counter()
    cs = leanlex.comment_spans(s)
    code_mask_after = None
    for (a, b, kind) in cs:
        if kind != "line":
            continue
        rest = s[b:]
        if not rest.strip():
            continue
        # is there any non-comment, non-whitespace text after this comment?
        later = [(x - b, y - b) for (x, y, k) in cs if x >= b]
        keep = []
        at = 0
        for (x, y) in later:
            keep.append(rest[at:x])
            at = y
        keep.append(rest[at:])
        code_after = "".join(keep).strip()
        lead = not s[:a].strip()
        if lead:
            res["leading_comment." + ("code" if code_after else "comment_only")] += 1
            continue
        res["line_comment_swallow." + ("code" if code_after else "comment_only")] += 1
    # by blocks
    toks, _ = leanlex.lex(s)
    n = len(toks)
    for k, tok in enumerate(toks):
        if tok[0] == "id" and tok[3] == "by" and k + 1 < n and toks[k + 1][6]:
            base = col(s, toks[k + 1][1])
            items = 0
            for kk in range(k + 1, n):
                if toks[kk][6]:
                    c = col(s, toks[kk][1])
                    if c < base:
                        break
                    if c == base:
                        items += 1
            res["by_newline." + ("seq" if items >= 2 else "single")] += 1
    return res


def work(items):
    out = []
    for key, stmt in items:
        r = analyse(stmt)
        if r:
            out.append((key, dict(r)))
    return out


def main():
    t0 = time.time()
    blocks = pickle.load(open(f"{OUT}/idx_blocks.pkl", "rb"))
    types = pickle.load(open(f"{OUT}/idx_types.pkl", "rb"))
    pa = np.fromfile(f"{SH}/prov.u16", dtype=np.uint16)
    ords = (pa[0::2].astype(np.int64) << 16) | pa[1::2].astype(np.int64)
    n = len(ords)
    need = {(blocks[int(o)][0], blocks[int(o)][1]) for o in ords}
    writes = Counter()
    for line in open(DEPS, encoding="utf-8"):
        rec = json.loads(line)
        mod = rec.get("module") or ""
        for d in rec.get("decls") or ():
            k = (d.get("module") or mod, d["full_name"])
            if k in need:
                for x in d.get("deps") or ():
                    writes[x] += 1
    src_prem = {p: (types[p][1] or types[p][0]) for p in writes if p in types}
    print("slot writes", sum(writes.values()), "distinct", len(writes), "SOURCE-rendered distinct", len(src_prem),
          "writes", sum(writes[p] for p in src_prem), round(time.time() - t0, 1), flush=True)
    tgt_items = [(("t", r), blocks[int(ords[r])][4]) for r in range(n)]
    prem_items = [(("p", p), s) for p, s in src_prem.items()]
    allitems = tgt_items + prem_items
    chunks = [allitems[i:i + 5000] for i in range(0, len(allitems), 5000)]
    T = Counter()
    Tr = defaultdict(list)
    PD = Counter()
    PW = Counter()
    Pr = defaultdict(list)
    with mp.get_context("fork").Pool(12) as pool:
        for out in pool.imap(work, chunks):
            for key, r in out:
                if key[0] == "t":
                    for c in r:
                        T[c] += 1
                        Tr[c].append(key[1])
                    T["any"] += 1
                else:
                    for c in r:
                        PD[c] += 1
                        PW[c] += writes[key[1]]
                        Pr[c].append(key[1])
    res = {"targets_rows": dict(T), "slots_distinct": dict(PD), "slots_writes": dict(PW),
           "elapsed": round(time.time() - t0, 1)}
    print(json.dumps(res, indent=1))
    rng = random.Random(20260928)
    samp = {"t:" + c: rng.sample(v, min(30, len(v))) for c, v in Tr.items()}
    samp.update({"p:" + c: rng.sample(v, min(30, len(v))) for c, v in Pr.items()})
    json.dump({"res": res, "samples": samp}, open(f"{OUT}/t2_flatten.json", "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
