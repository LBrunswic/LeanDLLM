"""Shared helpers for the tokenization lane's scratch instruments (corpus_v5c review, 2026-09-28).

Analysis, not evidence. Nothing here is imported by the repo; it imports the repo read-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

SHARD = "/data/scmd/shards/corpus_v5c"
RECORDS = "/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl"
DEPS = "/data/scmd/data/v5c/deps_ilean_v5c.jsonl"
BANK = "/data/scmd/data/v5c/bank_merged_v5c.jsonl"
OCC = "/data/scmd/data/v5c/ilean_full2/occurrences.jsonl"
AMB = "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c/config/sources/v5c-ambient.json"
OUT = "/data/scmd/scratch/v5c-review/tmp/tokenization"
ROLE = {1: "solution", 2: "solution_helper", 3: "theorem_shim", 4: "definition_support", 5: "library"}

MO, MC = "", ""
_MARK = re.compile(MO + r"(\d+)" + MC)
BAD = set(" \t\n()[]{}⟨⟩,;:⦃⦄")
_PRIV = re.compile(r"^_private\.(?:.*?\.)?0\.(.+)$")


def decode_marked(ids, inv, V, codec):
    """Codec-level join over non-pointer runs, a marker at each pointer, ONE layout decode.
    (Decoding each run separately drops its leading space: GAP-M4-003.)"""
    parts, run = [], []
    for x in ids:
        if x >= V:
            if run:
                parts.append("".join(inv[i] for i in run))
                run = []
            parts.append(f"{MO}{x - V}{MC}")
        else:
            run.append(x)
    if run:
        parts.append("".join(inv[i] for i in run))
    s = "".join(parts).replace("▁", " ")
    return codec.decode(s)


def split_marked(s):
    return _MARK.split(s)          # [t0, j0, t1, j1, ..., tk]


def classify(w: str, dep: str) -> str:
    if w == dep:
        return "exact"
    ww, pre = w, ""
    if ww.startswith("@"):
        ww, pre = ww[1:], "at_"
    if ww.startswith("_root_."):
        ww, pre = ww[7:], pre + "root_"
    if "«" in ww:
        ww = ww.replace("«", "").replace("»", "")
    if ww == dep:
        return pre + "exact"
    if dep.endswith("." + ww):
        return pre + "suffix"
    m = _PRIV.match(dep)
    if m:
        x = m.group(1)
        if x == ww or x.endswith("." + ww):
            return pre + "private"
    return "other"


def align(S: str, parts: list, deps) -> tuple[bool, int, list, str]:
    """Align a marker-decoded stream against its source text S.

    Every text run must match S byte-exactly; every marker consumes a non-empty run of S holding no
    whitespace/bracket/comma/colon. Returns (ok, first_bad_offset, [(j, written, class)], why)."""
    texts = parts[0::2]
    js = [int(x) for x in parts[1::2]]
    t0 = texts[0]
    if not S.startswith(t0):
        k = next((i for i, (a, b) in enumerate(zip(S, t0)) if a != b), min(len(S), len(t0)))
        return False, k, [], "text0"
    pos = len(t0)
    out = []
    n = len(S)
    for k, j in enumerate(js):
        t = texts[k + 1]
        last = k + 1 == len(js)
        dep = deps[j] if j < len(deps) else None
        q = pos
        first_ok, best = None, None
        while q < n and S[q] not in BAD:
            q += 1
            if t == "":
                good = (q == n) if last else True
            else:
                good = S.startswith(t, q)
            if good:
                w = S[pos:q]
                if first_ok is None:
                    first_ok = q
                if dep is not None and classify(w, dep) != "other":
                    best = q
                    break
        qq = best if best is not None else first_ok
        if qq is None:
            return False, pos, out, f"marker{k}"
        w = S[pos:qq]
        out.append((j, w, classify(w, dep) if dep is not None else "no_dep"))
        pos = qq + len(t)
    if pos != n:
        return False, pos, out, "tail"
    return True, -1, out, ""


# ── Lean comment spans: copied from corpus/constitution @ 463377e scmd/data/compliance.py:200-293 ──
_INTERESTING = re.compile(r"--|/-|\"|«|'|(?<![\w'!?])r#*\"")
_CHAR_LIT = re.compile(r"'(?:\\(?:[\\'\"ntr0]|x[0-9a-fA-F]{2}|u\{[0-9a-fA-F]+\})|[^\\'\n])'")


@dataclass(frozen=True)
class CommentSpan:
    start: int
    end: int
    kind: str


def _skip_literal(text: str, i: int) -> int:
    n = len(text)
    c = text[i]
    if c == '"':
        j = i + 1
        while j < n and text[j] != '"':
            j += 2 if text[j] == "\\" else 1
        return min(j + 1, n)
    if c == "«":
        j = text.find("»", i + 1)
        return n if j < 0 else j + 1
    if c == "'":
        if i and (text[i - 1].isalnum() or text[i - 1] in "_'!?"):
            return i
        m = _CHAR_LIT.match(text, i)
        return m.end() if m else i
    if c == "r":
        hashes = 0
        while text.startswith("#", i + 1 + hashes):
            hashes += 1
        close = '"' + "#" * hashes
        j = text.find(close, i + 2 + hashes)
        return n if j < 0 else j + len(close)
    return i


def comment_spans(text: str) -> list[CommentSpan]:
    if "--" not in text and "/-" not in text:
        return []
    out = []
    n, i = len(text), 0
    while True:
        m = _INTERESTING.search(text, i)
        if m is None:
            return out
        i = m.start()
        tok = m.group(0)
        if tok == "--":
            j = text.find("\n", i)
            j = n if j < 0 else j
            out.append(CommentSpan(i, j, "line"))
            i = j
        elif tok == "/-":
            nxt = text[i + 2:i + 3]
            kind = "doc" if nxt == "-" else "moddoc" if nxt == "!" else "block"
            depth, j = 1, i + 2
            while j < n and depth:
                if text.startswith("/-", j):
                    depth += 1
                    j += 2
                elif text.startswith("-/", j):
                    depth -= 1
                    j += 2
                else:
                    j += 1
            out.append(CommentSpan(i, j, kind))
            i = j
        else:
            j = _skip_literal(text, i)
            i = j if j > i else i + 1


def string_literal_spans(text: str):
    """(start, end) of every "…" literal, skipping comments (same scanner as comment_spans)."""
    out = []
    if '"' not in text:
        return out
    n, i = len(text), 0
    while True:
        m = _INTERESTING.search(text, i)
        if m is None:
            return out
        i = m.start()
        tok = m.group(0)
        if tok == "--":
            j = text.find("\n", i)
            i = n if j < 0 else j
        elif tok == "/-":
            depth, j = 1, i + 2
            while j < n and depth:
                if text.startswith("/-", j):
                    depth += 1; j += 2
                elif text.startswith("-/", j):
                    depth -= 1; j += 2
                else:
                    j += 1
            i = j
        else:
            j = _skip_literal(text, i)
            if tok == '"' or tok.startswith("r"):
                out.append((i, j))
            i = j if j > i else i + 1


def flatten_hazards(stripped: str) -> dict:
    """What `_WS.sub(" ", …)` (scmd/data/premise.py:147) changes MEANING of, in a stripped statement.

    line_swallow : a `--` line comment with non-blank text on a LATER line — flattening pulls that
                   text into the comment.
    string_ws    : a string literal holding a newline or a run of >= 2 spaces — flattening edits it.
    multiline_by : `by` followed by a newline and more text (GAP-M2-032's shape) — a tactic block's
                   layout is its parse; `by t1\n  t2` flattens to `by t1 t2`.
    where_multi  : `where` followed by >= 2 newline-separated field lines — `sepByIndent` fields lose
                   their separator.
    """
    h = {"line_swallow": False, "string_ws": False, "multiline_by": False, "where_multi": False,
         "any_comment": False, "doc_comment": False}
    if "\n" not in stripped and "  " not in stripped and "--" not in stripped and "/-" not in stripped:
        return h
    cs = comment_spans(stripped)
    if cs:
        h["any_comment"] = True
        h["doc_comment"] = any(c.kind in ("doc", "moddoc") for c in cs)
        for c in cs:
            if c.kind == "line" and stripped[c.end:].strip():
                h["line_swallow"] = True
                break
    for a, b in string_literal_spans(stripped):
        lit = stripped[a:b]
        if "\n" in lit or "  " in lit:
            h["string_ws"] = True
            break
    if re.search(r"\bby[ \t]*\n[ \t]*\S", stripped):
        h["multiline_by"] = True
    m = re.search(r"\bwhere\b", stripped)
    if m:
        tail = stripped[m.end():]
        lines = [ln for ln in tail.split("\n") if ln.strip()]
        if len(lines) >= 2:
            h["where_multi"] = True
    return h
