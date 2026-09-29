"""C2/C3 aid for one dossier row. Each stream's model view, with every pointer as a wildcard, is
matched against its source (the proof against `proof_source`; the target against the build's own
`_from_source(full_name, stmt_source)`, i.e. whitespace-flattened). Prints whether the stream
reproduces its source exactly, and the text each pointer covers, flagged when that text is not a
dotted suffix of the slot's premise name. Read-only."""
import json
import re
import sys

sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.data.premise import _from_source  # noqa: E402

row = int(sys.argv[1])
d = json.load(open(f"/data/scmd/scratch/v5c-review/dossiers/row_{row}.json"))
deps = [s["premise"] for s in d["slots"]]
PTR = re.compile(r"⟦P(\d+)⟧")


def check(view: str, src: str, label: str) -> None:
    parts, js, last = [], [], 0
    for m in PTR.finditer(view):
        parts.append(re.escape(view[last:m.start()]))
        parts.append(r"(.+?)")
        js.append(int(m.group(1)))
        last = m.end()
    parts.append(re.escape(view[last:]))
    rx = re.compile("".join(parts), re.S)
    m = rx.fullmatch(src)
    if not m:
        # find the longest prefix that still matches, to localise the divergence
        lo = 0
        for k in range(len(view), 0, -1):
            pv = view[:k]
            if not PTR.search(pv) and src.startswith(pv):
                lo = k
                break
        print(f"[{label}] DOES NOT reproduce source. common plain prefix {lo} chars")
        # char-level first difference ignoring pointers
        flat = PTR.sub("\u0000", view)
        i = 0
        while i < min(len(flat), len(src)) and flat[i] == src[i]:
            i += 1
        print(f"   first divergence at view char {i}: view={flat[max(0,i-40):i+40]!r}")
        print(f"                                   src ={src[max(0,i-40):i+40]!r}")
        return
    print(f"[{label}] reproduces source exactly under pointer substitution ({len(js)} pointers)")
    bad = 0
    for j, g in zip(js, m.groups()):
        name = deps[j] if j < len(deps) else "?"
        w = g[len("_root_."):] if g.startswith("_root_.") else g
        ok = (name == w) or name.endswith("." + w)
        if not ok:
            bad += 1
            print(f"   P{j}: written {g!r} is not a dotted suffix of {name!r}")
    if not bad:
        print("   every pointer covers a written dotted suffix of its slot's premise name")


check(d["proof_model_view"], d["proof_source"] or "", "proof")
tgt_src = _from_source(d["decl"], d["stmt_source"] or "")
check(d["target_model_view"], tgt_src, "target")


# ── pointers the text rules decided: no .ilean reference starts at the pointer's source position ──
import sqlite3  # noqa: E402
from scmd.data.premise import from_source_with_map  # noqa: E402

con = sqlite3.connect("file:/data/scmd/shards/corpus_v5c/atlas.sqlite?mode=ro", uri=True)
refs = list(con.execute('select const,"where",char_start,char_end,first_piece from ref where decl_ord=?',
                        (d["decl_ord"],)))


def spans(view: str, src: str):
    parts, js, last = [], [], 0
    for m in PTR.finditer(view):
        parts.append(re.escape(view[last:m.start()]))
        parts.append(r"(.+?)")
        js.append(int(m.group(1)))
        last = m.end()
    parts.append(re.escape(view[last:]))
    m = re.compile("".join(parts), re.S).fullmatch(src)
    if not m:
        return None
    return [(j, m.start(k + 1), m.end(k + 1), m.group(k + 1)) for k, j in enumerate(js)]


def unbacked(where: str, occ, to_src=None):
    starts = {}
    for c, w, s, e, fp in refs:
        if w == where:
            starts.setdefault(s, []).append((c, e, fp))
    out = []
    for j, s, e, g in occ:
        s0 = to_src(s) if to_src else s
        if g.startswith("_root_."):
            s0 = s0 + len("_root_.") if s0 is not None else None
        hit = [c for c, _e, _fp in starts.get(s0, [])] if s0 is not None else []
        if deps[j] not in hit:
            out.append((j, s, g, hit))
    return out


po = spans(d["proof_model_view"], d["proof_source"] or "")
if po is not None:
    ub = unbacked("proof", po)
    print(f"[proof] pointers with no .ilean reference to deps[j] at that position: {len(ub)}")
    for j, s, g, hit in ub:
        ctx = (d['proof_source'] or '')[max(0, s - 30):s + 30]
        print(f"   P{j}={deps[j]} written {g!r} at {s}; refs there: {hit}; context {ctx!r}")
text, mp = from_source_with_map(d["decl"], d["stmt_source"] or "")
inv = {v: i for i, v in enumerate(mp) if v >= 0}
to = spans(d["target_model_view"], text)
if to is not None:
    ub = unbacked("statement", to, to_src=lambda s: inv.get(s))
    print(f"[target] pointers with no .ilean reference to deps[j] at that position: {len(ub)}")
    for j, s, g, hit in ub:
        print(f"   P{j}={deps[j]} written {g!r} at target char {s}; refs there: {hit}")
