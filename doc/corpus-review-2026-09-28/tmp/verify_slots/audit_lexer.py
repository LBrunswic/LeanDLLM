"""Verbatim copy of corpus/constitution@463377e scmd/data/compliance.py lines 199-293: Article 13 comment_spans
(the audit instrument whose blind spot is under test). Extracted by verify_slots; not modified."""
from __future__ import annotations
import re
from dataclasses import dataclass
from typing import Final


#: Article 13's four comment kinds, named as Lean's lexer tells them apart. `line` (`--`) and
#: `block` (`/- … -/`) are whitespace to the parser; `doc` (`/-- … -/`) and `moddoc`
#: (`/-! … -/`) are tokens, the reason `whitespace` stops at them (`Basic.lean:584`).
COMMENT_KINDS: Final[tuple[str, ...]] = ("line", "block", "doc", "moddoc")

#: The next position the comment scan must look at: a comment opener or a literal that can hide
#: one. A `'` is a character literal only at a token start; after an identifier character it is a
#: prime (`h'`), so `_skip_literal` looks behind before treating it as a literal.
_INTERESTING: Final[re.Pattern[str]] = re.compile(r"--|/-|\"|«|'|(?<![\w'!?])r#*\"")
_CHAR_LIT: Final[re.Pattern[str]] = re.compile(
    r"'(?:\\(?:[\\'\"ntr0]|x[0-9a-fA-F]{2}|u\{[0-9a-fA-F]+\})|[^\\'\n])'")


@dataclass(frozen=True)
class CommentSpan:
    """One comment: `text[start:end]`, of one of `COMMENT_KINDS`."""

    start: int
    end: int
    kind: str


def _skip_literal(text: str, i: int) -> int:
    """If a string, raw-string, character or `«name»` literal starts at `i`, where it ends; else `i`.

    An unterminated literal runs to the end of the text, as Lean's lexer would reject it there.
    """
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
            return i                                  # a prime on an identifier
        m = _CHAR_LIT.match(text, i)
        return m.end() if m else i
    if c == "r":                                      # r"…" / r#"…"#: no escapes inside
        hashes = 0
        while text.startswith("#", i + 1 + hashes):
            hashes += 1
        close = '"' + "#" * hashes
        j = text.find(close, i + 2 + hashes)
        return n if j < 0 else j + len(close)
    return i


def comment_spans(text: str) -> list[CommentSpan]:
    """Every comment in `text`, delimited as Lean's lexer delimits it (Article 13).

    Block, doc and module-doc comments nest (`finishCommentBlock`, `Basic.lean:537`); an
    unterminated one runs to the end of the text, where Lean would raise "unterminated comment" —
    still comment text for this Article's purpose. A text with neither `--` nor `/-` has no comment,
    and returns before any scanning, which is what makes a whole-shard audit cheap.
    """
    if "--" not in text and "/-" not in text:
        return []
    out: list[CommentSpan] = []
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

