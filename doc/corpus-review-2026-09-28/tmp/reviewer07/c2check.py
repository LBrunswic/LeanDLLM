"""Reviewer 07: rebuild the model's streams from SOURCE + .ilean refs and diff against the dossier.

For each fp=1 ilean ref whose constant is a dep (slot j), replace the written span in stmt_source /
proof_source by ⟦Pj⟧ (innermost span wins when two overlap, e.g. `@Flat` vs `Flat`; a leading
`_root_.` is kept as text, as build.py does). Whitespace in the target is collapsed. Then compare
with the dossier's decoded model view. Any difference is printed with context.
Usage: python c2check.py <row> [<row> ...]
"""
import difflib
import json
import re
import sqlite3
import sys

con = sqlite3.connect("file:/data/scmd/shards/corpus_v5c/atlas.sqlite?mode=ro", uri=True)


def rebuild(text, refs, deps):
    spans = []
    for c, a, b, fp in refs:
        if fp != 1 or c not in deps:
            continue
        w = text[a:b]
        if w.startswith("@"):
            a += 1
        if text.startswith("_root_.", a):
            a += len("_root_.")
        spans.append((a, b, deps.index(c)))
    spans = sorted(set(spans))
    # drop spans that strictly contain another kept span with same end (keep innermost)
    keep = []
    for s in spans:
        if any(o != s and o[0] >= s[0] and o[1] <= s[1] for o in spans):
            continue
        keep.append(s)
    out, pos = [], 0
    for a, b, j in keep:
        out.append(text[pos:a])
        out.append(f"⟦P{j}⟧")
        pos = b
    out.append(text[pos:])
    return "".join(out)


for row in map(int, sys.argv[1:]):
    d = json.load(open(f"/data/scmd/scratch/v5c-review/dossiers/row_{row}.json"))
    deps = [s["premise"] for s in d["slots"]]
    refs = con.execute('select "where", const, char_start, char_end, first_piece from ref where decl_ord=?',
                       (d["decl_ord"],)).fetchall()
    pr = [(c, a, b, fp) for w, c, a, b, fp in refs if w == "proof"]
    sr = [(c, a, b, fp) for w, c, a, b, fp in refs if w == "statement"]
    proof = rebuild(d["proof_source"] or "", pr, deps)
    ok_p = proof == d["proof_model_view"]
    print(f"row {row}: proof rebuilt == model view: {ok_p}")
    if not ok_p:
        for l in difflib.unified_diff(proof.splitlines(), d["proof_model_view"].splitlines(), "rebuilt", "model", lineterm="", n=0):
            print("   ", l)
    # statement: rebuild on stmt_source, strip attributes/keyword/name roughly, collapse whitespace
    st = rebuild(d["stmt_source"] or "", sr, deps)
    st = re.sub(r"\s+", " ", st).strip()
    tv = d["target_model_view"]
    body_t = tv.split(" ", 1)[1] if " " in tv else ""
    ok_t = st.endswith(body_t)
    print(f"row {row}: target body is a suffix of rebuilt stmt: {ok_t}")
    if not ok_t:
        sm = difflib.SequenceMatcher(None, st, body_t)
        for op in sm.get_opcodes():
            if op[0] != "equal":
                print("    ", op, repr(st[op[1]:op[2]]), "->", repr(body_t[op[3]:op[4]]))
