"""A small Lean 4 lexer, written for this verifier (shares nothing with the builder or the lanes).

strip_comments(src) -> same-length text with every comment character replaced by a space (newlines kept);
string and char literals are kept verbatim. Nested block comments `/- … -/` (doc comments `/-- … -/` and
module docs `/-! … -/` included) and line comments `-- …`.
"""
import unicodedata


def is_letterlike(c: str) -> bool:
    o = ord(c)
    return ((0x3B1 <= o <= 0x3C9 and o != 0x3BB) or (0x391 <= o <= 0x3A9 and o not in (0x3A0, 0x3A3))
            or (0x3CA <= o <= 0x3FB) or (0x1F00 <= o <= 0x1FFE) or (0x2100 <= o <= 0x214F)
            or (0x1D49C <= o <= 0x1D59F))


def is_subscript(c: str) -> bool:
    """Lean's isSubScriptAlnum"""
    o = ord(c)
    return (0x2080 <= o <= 0x2089) or (0x2090 <= o <= 0x209C) or (0x1D62 <= o <= 0x1D6A)


def idfirst(c: str) -> bool:
    """Lean's isIdFirst: ASCII letters, `_`, letter-like (Char.isAlpha is ASCII-only in Lean)"""
    return ("a" <= c <= "z") or ("A" <= c <= "Z") or c == "_" or is_letterlike(c)


def idrest(c: str) -> bool:
    """Lean's isIdRest"""
    return idfirst(c) or ("0" <= c <= "9") or c in "'!?" or is_subscript(c)


def strip_comments(src: str) -> str:
    out = list(src)
    n = len(src)
    i = 0
    while i < n:
        c = src[i]
        if c == '"':
            # string literal (also raw-ish strings are rare in mathlib): skip to closing quote
            j = i + 1
            while j < n and src[j] != '"':
                if src[j] == "\\":
                    j += 1
                j += 1
            i = j + 1
            continue
        if c == "'" and (i == 0 or not idrest(src[i - 1])):
            # char literal 'x' or '\n' or '\x41'
            if i + 2 < n and src[i + 1] != "\\" and src[i + 2] == "'":
                i += 3
                continue
            if i + 3 < n and src[i + 1] == "\\":
                k = src.find("'", i + 2, i + 12)
                if k > 0:
                    i = k + 1
                    continue
        if c == "-" and i + 1 < n and src[i + 1] == "-":
            j = src.find("\n", i)
            if j < 0:
                j = n
            for k in range(i, j):
                out[k] = " "
            i = j
            continue
        if c == "/" and i + 1 < n and src[i + 1] == "-":
            depth = 1
            j = i + 2
            while j < n and depth > 0:
                if src[j] == "/" and j + 1 < n and src[j + 1] == "-":
                    depth += 1
                    j += 2
                    continue
                if src[j] == "-" and j + 1 < n and src[j + 1] == "/":
                    depth -= 1
                    j += 2
                    continue
                j += 1
            for k in range(i, min(j, n)):
                if out[k] != "\n":
                    out[k] = " "
            i = j
            continue
        i += 1
    return "".join(out)
