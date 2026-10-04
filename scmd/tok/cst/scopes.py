"""Which namespaces' SCOPED tokens a declaration's text is lexed with (tokenizer proposal Q9).

Lean activates a namespace's scoped parsers, and so its scoped tokens, at four commands
(v4.33.1: `Lean/Elab/Open.lean:74-101`, `Lean/Elab/BuiltinCommand.lean:47-63`):
- `open A` and `open scoped A` (also `open A hiding x`), for every namespace `A` resolves to;
- `namespace A.B`, for `A` and then `A.B` (each component is a scope of its own);
- a declaration named `A.b`, which is elaborated inside `namespace A` (`expandDeclNamespace?`);
- `open A in <command>`, for that one command (and `open A in <term or tactic>` inside a proof).
`open A (x y)` and `open A renaming x → y` activate nothing. `section`, `end` and `mutual` frame
the scopes, and an `end` closes what its name says.

THIS IS A STAND-IN. The database should record each declaration's active scopes, as Lean knew
them, beside its text; until it does, `active_namespaces` reads them off the module's source, one
command keyword per line start (Mathlib's layout: every command at column 0). Resolution is
over-approximated: `open A` inside `namespace N.M` activates every one of `A`, `N.A`, `N.M.A` the
token table knows, where Lean activates those that exist as namespaces. An extra scope can only make
an identifier lex as a scoped keyword, and a reference span still makes it a hole (`symbols`); a
missed scope makes a scoped token lex as an identifier or as single characters, which `symbols`
counts. The caller blanks comments first (Article 13), so a commented-out `open` opens nothing.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Final, Iterable, Sequence

_MODIFIERS: Final[str] = r"(?:@\[[^\]\n]*\]\s*)*(?:(?:public|private|protected|noncomputable|meta|nonrec|unsafe|partial)\s+)*"
_COMMAND: Final[re.Pattern[str]] = re.compile(rf"{_MODIFIERS}(namespace|section|end|mutual|open)\b(.*)")
#: A line that starts a command: anything at column 0 (Mathlib's layout).
_LINE0: Final[re.Pattern[str]] = re.compile(r"^(\S.*)$", re.MULTILINE)
_IDENT: Final[re.Pattern[str]] = re.compile(r"[^\s()\[\]{},:]+")


@dataclass
class _Scope:
    namespace: tuple[str, ...]
    active: set[str] = field(default_factory=set)
    kind: str = "section"           # namespace | section | mutual
    header: str = ""


def _prefixes(ns: tuple[str, ...]) -> list[str]:
    return [".".join(ns[:k]) for k in range(len(ns) + 1)]


def _resolve(name: str, ns: tuple[str, ...], known: frozenset[str] | None) -> set[str]:
    """`open name` from inside namespace `ns`: every candidate `p.name` over the prefixes `p` of
    `ns` (the root included), kept when the token table knows it (or all of them if `known` is None)."""
    name = name.removeprefix("_root_.")
    out = set()
    for p in _prefixes(ns):
        cand = f"{p}.{name}" if p else name
        if known is None or cand in known:
            out.add(cand)
    return out


def _open_targets(body: str) -> tuple[list[str], bool]:
    """The namespaces an `open` command's text activates, and whether it ends in `in`."""
    s = body.strip()
    is_in = re.search(r"\bin\b", s) is not None
    s = re.split(r"\bin\b", s, maxsplit=1)[0]
    if s.startswith("scoped "):
        s = s[len("scoped "):]
    elif s.startswith("private "):
        return [], is_in
    if re.search(r"\brenaming\b", s):
        return [], is_in
    hiding = re.search(r"\bhiding\b", s)
    if hiding:
        head = s[:hiding.start()].split()
        return head[:1], is_in
    if "(" in s:                                          # `open A (x y)`: explicit names only
        before = s.split("(", 1)[0].split()
        return before[:-1], is_in
    return _IDENT.findall(s), is_in


def active_namespaces(source: str, pos: int, decl_name: str = "", *,
                      known: Iterable[str] | None = None) -> frozenset[str]:
    """The namespaces whose scoped tokens are active for the declaration whose command starts at
    `pos` in `source` (comments blanked), named `decl_name` as written. `known` restricts the answer
    to namespaces the token table has scoped tokens for."""
    kn = frozenset(known) if known is not None else None
    stack = [_Scope(())]
    pending: set[str] = set()                            # `open … in`, for the next command only
    for line in _LINE0.finditer(source, 0, pos):
        m = _COMMAND.fullmatch(line.group(1))
        if m is None:
            pending = set()                              # another command consumed the `in`
            continue
        kw, rest = m.group(1), m.group(2)
        top = stack[-1]
        if kw == "open":
            targets, is_in = _open_targets(rest)
            acts = set()
            for t in targets:
                acts |= _resolve(t, top.namespace, kn)
            if is_in:
                pending |= acts
                continue
            top.active |= acts
        elif kw == "namespace":
            parts = rest.split()[0].split(".") if rest.split() else []
            for p in parts:
                ns = stack[-1].namespace + (p,)
                sc = _Scope(ns, set(stack[-1].active), "namespace", p)
                full = ".".join(ns)
                if kn is None or full in kn:
                    sc.active.add(full)
                stack.append(sc)
        elif kw == "section":
            parts = rest.split()[0].split(".") if rest.split() else [""]
            for p in parts:
                stack.append(_Scope(stack[-1].namespace, set(stack[-1].active), "section", p))
        elif kw == "mutual":
            stack.append(_Scope(stack[-1].namespace, set(stack[-1].active), "mutual"))
        elif kw == "end":
            name = rest.split()[0] if rest.split() else ""
            n = len(name.split(".")) if name else 1
            for _ in range(n):
                if len(stack) > 1:
                    stack.pop()
        pending = set()
    top = stack[-1]
    out = set(top.active) | pending
    # the declaration's own namespace prefix: `theorem A.b` is elaborated inside `namespace A`
    parts = decl_name.removeprefix("_root_.").split(".")[:-1] if decl_name else []
    ns = () if decl_name.startswith("_root_.") else top.namespace
    for p in parts:
        ns = ns + (p,)
        full = ".".join(ns)
        if kn is None or full in kn:
            out.add(full)
    return frozenset(out)


_INNER_OPEN: Final[re.Pattern[str]] = re.compile(r"\bopen\s+(scoped\s+)?([^\n]*?)\s+in\b")


def inner_opens(text: str, namespace: Sequence[str] = (), *,
                known: Iterable[str] | None = None) -> frozenset[str]:
    """`open A in …` INSIDE a proof (a term or a tactic): the namespaces it activates, for the whole
    text (an over-approximation: Lean activates them for the term after `in` only)."""
    kn = frozenset(known) if known is not None else None
    out: set[str] = set()
    for m in _INNER_OPEN.finditer(text):
        for t in _IDENT.findall(m.group(2)):
            out |= _resolve(t, tuple(namespace), kn)
    return frozenset(out)
