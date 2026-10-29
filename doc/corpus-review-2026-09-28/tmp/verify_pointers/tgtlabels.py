"""tgtlabels: TARGET pointers placed on LABELS. The target path (build.py:563-575) turns every
first-piece statement reference into a pointer with no label test, whereas the proof path demotes
labels (align.py:573-576). Counts statement references (atlas `ref`, where='statement', first_piece=1,
const in the row's deps) that sit on (a) a structure-instance / `where` field label, (b) a
named-argument / `{ f := … }` name, (c) a case-alternative label."""
import json, pickle, re, sys, time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, "/data/scmd/scratch/v5c-review/tmp/verify_pointers")
import vplib as L
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.tok.align import _is_alternative_label, _is_binding_before_assign  # the build's own tests

HERE = Path("/data/scmd/scratch/v5c-review/tmp/verify_pointers")
_CLOSE = {"(": ")", "{": "}", "[": "]", "⦃": "⦄", "⟨": "⟩"}


def where_field(src, s, e):
    """line-start NAME [binders] := — a `where`-structure field label."""
    a = src.rfind("\n", 0, s) + 1
    if src[a:s].strip():
        return False
    # the previous non-blank line must not leave a TERM open (a continuation line of a `have … :`
    # type or of an application is not a field): no trailing operator / relation / arrow / `:`
    pa = a - 1
    while pa > 0 and src[pa - 1] in " \t\n":
        pa -= 1
    prev = src[:pa].rstrip()
    OPS = ("=", "≤", "<", "≥", ">", "∈", "∉", "⊆", "⊂", "→", "↔", "∧", "∨", "+", "*", "-", "/", "•",
           "∘", "=>", "↦", ":", ",", "≠", "∣", "×", "⊗", "^", "<|", "|>", "$", "≫", "⟶", "≃", "≅", "⁻¹'")
    if prev.endswith(OPS) or prev.endswith(("by", "fun", "at", "from", "then", "else", "with")) and \
            not prev.endswith("where"):
        return False
    i, n = e, len(src)
    while i < n and src[i] != "\n":
        if src.startswith(":=", i):
            return True
        c = src[i]
        if c in " \t":
            i += 1
            continue
        if c in _CLOSE:
            d, j = 0, i
            while j < n and src[j] != "\n":
                if src[j] == c:
                    d += 1
                elif src[j] == _CLOSE[c]:
                    d -= 1
                    if d == 0:
                        break
                j += 1
            if j >= n or src[j] == "\n":
                return False
            i = j + 1
            continue
        if L.is_id_char(c) or c in "_@'":
            while i < n and (L.is_id_char(src[i]) or src[i] in "_@'."):
                i += 1
            continue
        return False
    return False


def work(k):
    rows = pickle.load(open(HERE / "rows" / f"chunk_{k:02d}.pkl", "rb"))
    c = Counter()
    rows_hit = Counter()
    eg = []
    for r in rows:
        stmt = r["stmt_source"] or ""
        deps = set(r["deps"] or ())
        _pr, sr = L.refs_of(r["ord"])
        hit = set()
        for a, b, const, fp in sr:
            if fp != 1 or const not in deps:
                continue
            s = a + 7 if stmt.startswith("_root_.", a) else a
            kind = ("alt_label" if _is_alternative_label(stmt, s, b)
                    else "named_arg_or_brace_field" if _is_binding_before_assign(stmt, s, b)
                    else "where_field" if where_field(stmt, s, b) else None)
            if kind:
                c[kind] += 1
                hit.add(kind)
                if len(eg) < 6:
                    eg.append((r["row"], kind, const, stmt[max(0, s - 50):b + 30]))
        for h in hit:
            rows_hit[h] += 1
        if hit:
            rows_hit["any"] += 1
    return c, rows_hit, eg


if __name__ == "__main__":
    t0 = time.time()
    C, R, E = Counter(), Counter(), []
    with Pool(12) as p:
        for c, rh, eg in p.imap_unordered(work, range(48)):
            C.update(c)
            R.update(rh)
            E += eg
    res = {"refs": dict(C), "rows": dict(R), "examples": E[:12], "elapsed": round(time.time() - t0, 1)}
    json.dump(res, open(HERE / "tgtlabels.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps(res, indent=1, ensure_ascii=False))
