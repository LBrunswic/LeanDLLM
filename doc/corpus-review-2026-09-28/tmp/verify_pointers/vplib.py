"""verify_pointers / vplib: the verifier's OWN decode, alignment, reference join and classifiers.

Nothing here calls scmd.tok.align or the reviewers' scripts. From the repo it uses only the
tokenizer (to read the shard) and the ShardReader (to slice arrays).
"""
from __future__ import annotations

import re
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")

SH = Path("/data/scmd/shards/corpus_v5c")
V = 16384
M0, M1 = "", ""          # private-use marker brackets, never in Lean source

_tok = None
_rd = None
_db = None


def tok():
    global _tok
    if _tok is None:
        from scmd.tok.pure import PureTokenizer
        _tok = PureTokenizer.from_artifact("ms16k")
    return _tok


def reader():
    global _rd
    if _rd is None:
        from scmd.data.shard import ShardReader
        _rd = ShardReader(SH, check_geometry=False)
    return _rd


def db():
    global _db
    if _db is None:
        _db = sqlite3.connect(f"file:{SH}/atlas.sqlite?mode=ro", uri=True)
    return _db


def decode_marked(ids) -> str:
    """Codec-level join of the non-pointer runs with a marker per pointer, ONE layout decode."""
    t = tok()
    parts, run = [], []
    for x in ids:
        x = int(x)
        if x >= V:
            if run:
                parts.append(t.decode_codec(run))
                run = []
            parts.append(f"{M0}{x - V}{M1}")
        else:
            run.append(x)
    if run:
        parts.append(t.decode_codec(run))
    return t.codec.decode("".join(parts))


_MARK = re.compile(re.escape(M0) + r"(\d+)" + re.escape(M1))


def split_marked(s: str):
    """-> (segments, slots): s == seg0 M(j0) seg1 M(j1) ... segk."""
    segs, slots, at = [], [], 0
    for m in _MARK.finditer(s):
        segs.append(s[at:m.start()])
        slots.append(int(m.group(1)))
        at = m.end()
    segs.append(s[at:])
    return segs, slots


def written_forms(dep: str):
    """Every way a pointer can have covered `dep` in the source: its dotted suffixes, longest first."""
    parts = dep.split(".")
    return [".".join(parts[i:]) for i in range(len(parts))]


def align(source: str, decoded: str, deps):
    """Recover each pointer's [start, end) in `source` coordinates.

    Returns (occ, ok, why): occ = [(slot, start, end, written)]. `ok` False when the decoded stream
    does not reproduce `source` outside the pointers (a decode or alignment failure, counted)."""
    segs, slots = split_marked(decoded)
    # the codec may carry the fragment LEAD space: accept one leading space difference
    if not source.startswith(segs[0]):
        if segs[0].startswith(" ") and source.startswith(segs[0][1:]):
            segs[0] = segs[0][1:]
        else:
            return [], False, "seg0"
    p = len(segs[0])
    occ = []
    for t, j in enumerate(slots):
        nxt = segs[t + 1]
        if j >= len(deps):
            return occ, False, "slot>deps"
        found = None
        for w in written_forms(deps[j]):
            if source.startswith(w, p):
                e = p + len(w)
                if t + 1 == len(slots):
                    ok_next = source[e:] == nxt or source[e:].rstrip() == nxt.rstrip()
                else:
                    ok_next = source.startswith(nxt, e)
                if ok_next:
                    found = (j, p, e, w)
                    break
        if found is None:
            return occ, False, f"ptr{t}"
        occ.append(found)
        p = found[2] + len(nxt)
    return occ, True, ""


def refs_of(decl_ord: int):
    """(proof_refs, stmt_refs) from the atlas `ref` table: [(start, end, const, first_piece)]."""
    pr, sr = [], []
    for const, where, a, b, fp in db().execute(
            'select const, "where", char_start, char_end, first_piece from ref where decl_ord=?',
            (int(decl_ord),)):
        (pr if where == "proof" else sr).append((int(a), int(b), const, int(fp)))
    pr.sort()
    sr.sort()
    return pr, sr


# ── identifier helpers ────────────────────────────────────────────────────────────────────────────
_ID_REST = re.compile(r"[\w'!?₀-₉ₐ-ₜᵢ-ᵪⱼ]", re.UNICODE)


def is_id_char(c: str) -> bool:
    return bool(c) and (c.isalnum() or c in "_'!?" or c in "₀₁₂₃₄₅₆₇₈₉ₐₑₒₓₔₕₖₗₘₙₚₛₜᵢᵣᵤᵥⱼᵦᵧᵨᵩᵪ")


def line_of(src: str, pos: int):
    a = src.rfind("\n", 0, pos) + 1
    b = src.find("\n", pos)
    return a, (len(src) if b < 0 else b)


# ── pattern-`rfl` context ─────────────────────────────────────────────────────────────────────────
_HEADS = re.compile(r"(?<![\w.'])(obtain|rcases|rintro|rintros|ext|intro|intros|fun|λ|match|cases|"
                    r"induction|with|choose|peel|lift|cases'|induction'|refine|exact|use|constructor|"
                    r"simp|rw|have|let|show|calc|by|apply)(?![\w'])")


def logical_tactic_start(src: str, pos: int) -> int:
    """Start of the tactic containing `pos`: walk back over continuation lines (deeper indent)."""
    a, _ = line_of(src, pos)
    ind = len(src[a:]) - len(src[a:].lstrip(" "))
    # continuation lines: a line indented deeper than the previous non-empty line continues it
    while a > 0:
        pa, _ = line_of(src, a - 1)
        prev = src[pa:a - 1]
        if not prev.strip():
            a = pa
            continue
        pind = len(prev) - len(prev.lstrip(" "))
        cur = src[a:].lstrip(" ")
        # current line is a continuation if it is deeper than the previous AND the previous does not
        # end a tactic block opener (`by`, `=>`, `·`)
        if ind > pind and not re.search(r"(\bby|=>|·|\bdo)\s*$", prev) and not cur.startswith("·"):
            a, ind = pa, pind
            continue
        break
    return a


def rcases_pattern_context(src: str, pos: int) -> str:
    """'rcases' if `src[pos]` sits inside an rcases-family PATTERN (obtain/rcases…with/rintro/ext),
    'term' if inside a term pattern (fun/match/intro ⟨…⟩), else ''."""
    a = logical_tactic_start(src, pos)
    seg = src[a:pos]
    # cut at the last tactic separator on the logical line
    cut = max(seg.rfind(";"), seg.rfind("<;>"), seg.rfind("·"), seg.rfind(" by "), seg.rfind("(by "))
    if cut >= 0:
        seg = seg[cut + 1:]
    heads = list(_HEADS.finditer(seg))
    if not heads:
        return ""
    # walk heads from the right: the innermost binding construct wins
    for h in reversed(heads):
        w = h.group(1)
        tail = seg[h.end():]
        if w == "obtain":
            # pattern until the top-level `:=` or `:` (outside brackets)
            if _toplevel_has(tail, (":=", ":")):
                return ""
            return "rcases"
        if w == "rcases":
            return "rcases" if re.search(r"\bwith\b", tail) else ""
        if w in ("rintro", "rintros"):
            if _toplevel_has(tail, (":",)):
                return ""
            return "rcases"
        if w == "ext":
            return "rcases"
        if w in ("fun", "λ"):
            return "term" if not re.search(r"=>|↦", tail) else ""
        if w in ("intro", "intros", "match"):
            return "term" if not re.search(r"=>|↦|:=", tail) else ""
        if w == "with":
            continue
        if w in ("cases", "induction", "cases'", "induction'", "choose", "peel", "lift"):
            return "other_binder"
        return ""
    return ""


def _toplevel_has(s: str, toks) -> bool:
    depth = 0
    i = 0
    while i < len(s):
        c = s[i]
        if c in "(⟨[{⦃":
            depth += 1
        elif c in ")⟩]}⦄":
            depth = max(0, depth - 1)
        elif depth == 0:
            for t in toks:
                if s.startswith(t, i):
                    return True
        i += 1
    return False


# ── local binders (my own, over-collecting on purpose; the classifier is hand-checked) ─────────────
_INTRO_LIKE = re.compile(r"(?<![\w.'])(?:intro|intros|rintro|fun|λ|obtain|rcases|with|generalizing|"
                         r"set|let|have|choose|induction|cases|∀|∃|∃!|next|case|use)\b([^\n;:=]*)")
_NAME = re.compile(r"[^\W\d][\w'!?₀-₉ₐ-ₜ]*|«[^»]*»", re.UNICODE)


def _group_binders(text: str, out: set) -> None:
    """`(x y : T)` `{x : T}` `[i : C]` `⦃x : T⦄`: the names before the group's first bare `:`.
    Procedural, bounded look-ahead (no regex backtracking)."""
    n = len(text)
    for i, c in enumerate(text):
        if c not in "({[⦃":
            continue
        j = i + 1
        lim = min(n, i + 240)
        while j < lim and text[j] not in ":(){}[]⦃⦄,\n":
            j += 1
        if j < lim and text[j] == ":" and not text.startswith(":=", j):
            toks = text[i + 1:j].split()
            if toks and all(_NAME.fullmatch(t) for t in toks):
                out.update(toks)


def binder_names(stmt: str, proof: str, pp_type: str = "") -> set:
    out = set()
    for text in (stmt or "", pp_type or ""):
        _group_binders(text, out)
    for text in (stmt or "", proof or ""):
        for m in _INTRO_LIKE.finditer(text):
            for nm in _NAME.findall(m.group(1)):
                out.add(nm)
        for m in re.finditer(r"(?:fun|λ)\s+([^=↦\n]{0,200}?)\s*(?:=>|↦)", text):
            out.update(_NAME.findall(m.group(1)))
        # proof-local `(x : T)` binders in have/fun/∀ as well
        _group_binders(text, out)
    return out


# ── statement value-text detection (claim 4) ─────────────────────────────────────────────────────
def strip_comments_strings(s: str) -> str:
    """Blank out comments and string literals, keeping offsets."""
    out = list(s)
    i, n = 0, len(s)
    while i < n:
        if s.startswith("--", i):
            j = s.find("\n", i)
            j = n if j < 0 else j
            for k in range(i, j):
                out[k] = " "
            i = j
            continue
        if s.startswith("/-", i):
            depth, k = 0, i
            while k < n:
                if s.startswith("/-", k):
                    depth += 1
                    k += 2
                elif s.startswith("-/", k):
                    depth -= 1
                    k += 2
                    if depth == 0:
                        break
                else:
                    k += 1
            for q in range(i, min(k, n)):
                if out[q] != "\n":
                    out[q] = " "
            i = k
            continue
        if s[i] == '"':
            k = i + 1
            while k < n and s[k] != '"':
                k += 2 if s[k] == "\\" else 1
            for q in range(i, min(k + 1, n)):
                out[q] = " "
            i = k + 1
            continue
        i += 1
    return "".join(out)


OPEN, CLOSE = "([{⟨⦃⟦", ")]}⟩⦄⟧"


def depth0_marks(stmt: str):
    """Depth-0 value markers in a statement (comments/strings blanked, attributes skipped):
    returns dict of flags + first offsets."""
    s = strip_comments_strings(stmt)
    # skip a leading attribute block `@[ ... ]` (possibly several)
    depth = 0
    first_assign = first_where = first_bar = -1
    n = len(s)
    i = 0
    while i < n:
        c = s[i]
        if c in OPEN:
            depth += 1
        elif c in CLOSE:
            depth = max(0, depth - 1)
        elif depth == 0:
            if s.startswith(":=", i) and first_assign < 0:
                first_assign = i
            elif (s.startswith("where", i) and (i == 0 or not is_id_char(s[i - 1]))
                  and (i + 5 >= n or not is_id_char(s[i + 5])) and first_where < 0):
                first_where = i
            elif c == "|" and first_bar < 0:
                # an equation-compiler alternative: `|` first on its line
                a = s.rfind("\n", 0, i) + 1
                if not s[a:i].strip() and not s.startswith("||", i):
                    first_bar = i
        i += 1
    tail = s.rstrip()
    dangling = bool(re.search(r"(=>|↦|<\||\$|▸|\bfun\b[^=↦]*|\bby|:=)\s*\Z", tail))
    return {"assign": first_assign, "where": first_where, "bar": first_bar,
            "ends_arrow": bool(re.search(r"(=>|↦)\s*\Z", tail)), "dangling": dangling}
