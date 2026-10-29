"""verify_lanes_B: a small Lean-4 surface lexer (my own; shares no code with scmd.lean.deps).

field_label_starts(text, mode) -> {start: kind} for identifier tokens that are STRUCTURE-INSTANCE
FIELD LABELS:
  * inside a `{` whose relative-depth-0 content has a `:=` before any `|` (a structure instance),
    at a field start (right after the `{`, a `,`, a `with`, or first on its line), followed on the
    same line by binder tokens and `:=`;
  * in a `where` block: after a depth-0 `where` (stmt), or -- mode "proof_where" -- a proof whose
    first token is `ident binders* :=` (the recorded proof of a `where` declaration is its LAST
    field); fields are depth-0 first-on-line tokens at the block's field indentation.
Also: comment_spans(text), top_level_assign(text).
"""

OPEN = {"(": ")", "[": "]", "{": "}", "⟨": "⟩", "⦃": "⦄", "⟦": "⟧", "‹": "›", "⦋": "⦌"}
CLOSE = {v: k for k, v in OPEN.items()}
PROOF_KW = frozenset(("by", "fun", "match", "calc", "show", "have", "let", "if", "do", "haveI", "letI",
                      "suffices", "open", "set_option", "nofun", "nomatch", "assume", "Exists.intro"))


def _letterlike(o):
    return ((0x3b1 <= o <= 0x3c9 and o != 0x3bb) or (0x391 <= o <= 0x3a9 and o not in (0x3a0, 0x3a3))
            or (0x3ca <= o <= 0x3fb) or (0x1f00 <= o <= 0x1ffe) or (0x2100 <= o <= 0x214f)
            or (0x1d49c <= o <= 0x1d59f))


import unicodedata


def id_first(c):
    o = ord(c)
    if ("a" <= c <= "z") or ("A" <= c <= "Z") or c == "_":
        return True
    if o < 0x80:
        return False
    if _letterlike(o):
        return True
    return c.isalpha() and unicodedata.category(c) != "Lm"


def id_rest(c):
    o = ord(c)
    return (id_first(c) or ("0" <= c <= "9") or c in "'!?" or (0x2080 <= o <= 0x2089)
            or (0x2090 <= o <= 0x209c) or (0x1d62 <= o <= 0x1d6a))


def lex(t):
    """Tokens: (kind, start, end, text, top, depth, nl_before, prev_kind, prev_text).
    kind in {'id','open','close',':=','|',',','other'}; top = index (into opens list) of the innermost
    open bracket or -1. Comments and strings are skipped (not tokens)."""
    toks = []
    opens = []   # (char, start)
    stack = []
    i, n = 0, len(t)
    nl = True
    prev_kind, prev_text = "bos", ""
    while i < n:
        c = t[i]
        if c == "\n":
            nl = True
            i += 1
            continue
        if c in " \t\r":
            i += 1
            continue
        if t.startswith("--", i):
            j = t.find("\n", i)
            i = n if j < 0 else j
            continue
        if t.startswith("/-", i):
            depth, j = 1, i + 2
            while j < n and depth:
                if t.startswith("/-", j):
                    depth += 1
                    j += 2
                elif t.startswith("-/", j):
                    depth -= 1
                    j += 2
                else:
                    j += 1
            i = j
            continue
        if c == '"':
            j = i + 1
            while j < n and t[j] != '"':
                j += 2 if t[j] == "\\" else 1
            i = j + 1
            continue
        top = stack[-1] if stack else -1
        if c == "'" and (i == 0 or not id_rest(t[i - 1])) and i + 2 < n and (t[i + 2] == "'" or t[i + 1] == "\\"):
            j = t.find("'", i + 2 if t[i + 1] != "\\" else i + 3)
            i = (j + 1) if j > 0 else i + 1
            continue
        if c == "«" or id_first(c):
            j = i
            while True:
                if j < n and t[j] == "«":
                    k = t.find("»", j)
                    j = n if k < 0 else k + 1
                else:
                    while j < n and id_rest(t[j]):
                        j += 1
                if j + 1 < n and t[j] == "." and (id_first(t[j + 1]) or t[j + 1] == "«"):
                    j += 1
                    continue
                break
            tok = ("id", i, j, t[i:j], top, len(stack), nl, prev_kind, prev_text)
        elif c in OPEN:
            opens.append((c, i))
            tok = ("open", i, i + 1, c, top, len(stack), nl, prev_kind, prev_text)
            stack.append(len(opens) - 1)
            j = i + 1
        elif c in CLOSE:
            if stack and opens[stack[-1]][0] == CLOSE[c]:
                stack.pop()
            top2 = stack[-1] if stack else -1
            tok = ("close", i, i + 1, c, top2, len(stack), nl, prev_kind, prev_text)
            j = i + 1
        elif t.startswith(":=", i):
            tok = (":=", i, i + 2, ":=", top, len(stack), nl, prev_kind, prev_text)
            j = i + 2
        elif c == "|" and not t.startswith("||", i) and not (i > 0 and t[i - 1] in "<|"):
            tok = ("|", i, i + 1, c, top, len(stack), nl, prev_kind, prev_text)
            j = i + 1
        elif c == ",":
            tok = (",", i, i + 1, c, top, len(stack), nl, prev_kind, prev_text)
            j = i + 1
        else:
            tok = ("other", i, i + 1, c, top, len(stack), nl, prev_kind, prev_text)
            j = i + 1
        toks.append(tok)
        prev_kind, prev_text = tok[0], tok[3]
        nl = False
        i = j
    return toks, opens


def _line_indent(t, pos):
    ls = t.rfind("\n", 0, pos) + 1
    k = ls
    while k < len(t) and t[k] == " ":
        k += 1
    return k - ls


def _assign_follows(toks, k):
    """Token k is an identifier; do binder tokens then `:=` follow on the same line?"""
    n = len(toks)
    base_depth = toks[k][5]
    j = k + 1
    while j < n:
        kind, s, e, tx, top, depth, nl = toks[j][:7]
        if nl:
            return False
        if kind == ":=" and depth == base_depth:
            return True
        if kind == "id" and depth == base_depth and tx not in ("with", "where", "fun", "by", "at", "from", "using", "in", "then", "else", "do"):
            j += 1
            continue
        if kind == "open" and depth == base_depth:
            # skip to its matching close at the same depth
            d = 0
            while j < n:
                if toks[j][0] == "open":
                    d += 1
                elif toks[j][0] == "close":
                    d -= 1
                    if d == 0:
                        break
                j += 1
            j += 1
            continue
        return False
    return False


def field_label_starts(t, mode="stmt"):
    toks, opens = lex(t)
    n = len(toks)
    # structure-instance braces
    first_assign, first_bar = {}, {}
    for kind, s, e, tx, top, depth, nl, pk, pt in toks:
        if kind == ":=" and top >= 0 and top not in first_assign:
            first_assign[top] = s
        if kind == "|" and top >= 0 and top not in first_bar:
            first_bar[top] = s
    struct = {b for b, (ch, s) in enumerate(opens) if ch == "{" and b in first_assign
              and (b not in first_bar or first_bar[b] > first_assign[b])}
    out = {}
    for k, (kind, s, e, tx, top, depth, nl, pk, pt) in enumerate(toks):
        # a tactic config option written as a named argument, `rw (occs := [1])`: the elaborator
        # builds a Config structure instance and .ilean records the field's projection
        if (kind == "id" and pk == "open" and pt == "(" and k + 1 < len(toks)
                and toks[k + 1][0] == ":=" and not toks[k + 1][6]):
            out[s] = "paren_config"
            continue
        if kind != "id" or top not in struct:
            continue
        if nl or pk == "," or (pk == "open" and pt == "{") or (pk == "id" and pt == "with"):
            if _assign_follows(toks, k):
                out[s] = "brace_" + ("nl" if nl else pt if pk != "id" else "with")
    # where blocks
    start_k = None
    if mode == "stmt":
        for k, tok in enumerate(toks):
            if tok[0] == "id" and tok[3] == "where" and tok[5] == 0:
                start_k = k + 1
                break
    elif mode == "proof":
        # the recorded proof of a `where` declaration is its LAST field: only its leading label
        if toks and toks[0][0] == "id" and toks[0][5] == 0 and toks[0][3] not in PROOF_KW and _assign_follows(toks, 0):
            out[toks[0][1]] = "where_first"
    if start_k is not None and start_k < n:
        cands = [k for k in range(start_k, n) if toks[k][0] == "id" and toks[k][5] == 0
                 and (toks[k][6] or k == start_k) and _assign_follows(toks, k)]
        cand_lines = [k for k in cands if toks[k][6]]
        if cand_lines:
            ind = min(_line_indent(t, toks[k][1]) for k in cand_lines)
            for k in cand_lines:
                if _line_indent(t, toks[k][1]) == ind:
                    out.setdefault(toks[k][1], "where_nl")
        if mode == "stmt" and cands and cands[0] == start_k and not toks[start_k][6]:
            out.setdefault(toks[start_k][1], "where_first")
    return out


def comment_spans(t):
    """[(start, end, kind)] for `--` line comments and `/- -/` block comments (nested), outside strings."""
    out = []
    i, n = 0, len(t)
    while i < n:
        c = t[i]
        if c == '"':
            j = i + 1
            while j < n and t[j] != '"':
                j += 2 if t[j] == "\\" else 1
            i = j + 1
            continue
        if t.startswith("--", i):
            j = t.find("\n", i)
            j = n if j < 0 else j
            out.append((i, j, "line"))
            i = j
            continue
        if t.startswith("/-", i):
            depth, j = 1, i + 2
            while j < n and depth:
                if t.startswith("/-", j):
                    depth += 1
                    j += 2
                elif t.startswith("-/", j):
                    depth -= 1
                    j += 2
                else:
                    j += 1
            out.append((i, j, "doc" if t.startswith("/--", i) else "block"))
            i = j
            continue
        i += 1
    return out


def top_level_assign(t):
    """Offset of the first depth-0 `:=` or depth-0 `where` keyword (comments/strings skipped), or -1."""
    toks, _ = lex(t)
    for kind, s, e, tx, top, depth, nl, pk, pt in toks:
        if depth == 0 and (kind == ":=" or (kind == "id" and tx == "where")):
            return s
    return -1


BINDERS_KW = frozenset(("let", "letI", "have", "haveI", "set", "obtain", "let_fun"))


def body_start(t):
    """The declaration's own value boundary inside a recorded statement: the first depth-0 `where`
    keyword, or the first depth-0 `:=` that does not belong to a `let`/`letI`/`have`/`haveI`/`set`
    written earlier on the same line (a binding INSIDE the statement's type). -1 if none."""
    toks, _ = lex(t)
    line_kw = False
    for kind, s, e, tx, top, depth, nl, pk, pt in toks:
        if nl:
            line_kw = False
        if depth == 0 and kind == "id" and tx in BINDERS_KW:
            line_kw = True
        if depth == 0 and kind == "id" and tx == "where":
            return s
        if depth == 0 and kind == ":=":
            if line_kw:
                line_kw = False
                continue
            return s
    return -1


def by_block_hazards(t):
    """For every `by` token: does whitespace flattening change how its tactic block parses?
    Lean's tactic sequence is `sepByIndent`: a line starting at the first tactic's column is a NEW
    tactic, a deeper line continues the current one, a shallower line ENDS the block. Flattening puts
    everything on one line, so (a) >= 2 same-column tactics become `t1 t2`, and (b) text that a dedent
    used to end the block with is pulled INTO it -- unless a closing bracket ends the block anyway.
    -> list of (by_start, kind) with kind in {'seq', 'dedent_follow', 'benign'} and a flag for whether
    the `by` itself was followed by a newline (the lane's 'multi-line by')."""
    toks, _ = lex(t)
    n = len(toks)

    def col(p):
        return p - (t.rfind("\n", 0, p) + 1)

    out = []
    for k, tok in enumerate(toks):
        if not (tok[0] == "id" and tok[3] == "by") or k + 1 >= n:
            continue
        d = tok[5]
        first = toks[k + 1]
        B = col(first[1])
        kind = "benign"
        for j in range(k + 2, n):
            kj, s, e, tx, top, depth, nl = toks[j][:7]
            if kj == "close" and depth < d:
                break                      # an enclosing bracket closes the block: same either way
            if not nl or depth != d:
                continue
            c = col(s)
            if c == B:
                kind = "seq"
                break
            if c < B:
                kind = "dedent_follow"
                break
        out.append((tok[1], kind, bool(first[6])))
    return out


def body_start2(t):
    """body_start, plus the equation compiler: a depth-0 `|` that starts a line (`| 0 => …`)."""
    a = body_start(t)
    toks, _ = lex(t)
    for kind, s, e, tx, top, depth, nl, pk, pt in toks:
        if kind == "|" and depth == 0 and nl:
            return s if (a < 0 or s < a) else a
    return a
