"""The X-064 syntax-tree helpers, factored out of `tools/measure/tree_census.py` (X-064 M1) so that
`scmd.data.tree` can use them (`scmd/` never imports `tools/`) and the census keeps working by
importing them from here. Behaviour is unchanged: `tests/unit/test_measure_tree_census.py` still
runs the census on its fixture.

Tree format (scmd-bench-tree `ScmdOracle/Syntax.lean` `posSyntaxJson`):
`["node", kind, s, e, [children]]`, `["atom", val, s, e]`, `["ident", raw, val, s, e]`, `["missing"]`;
positions are UTF-8 byte offsets in the row's `src`, `null` where a node carries none.

A SLOT is where a child sits: the nearest non-`null` ancestor's kind, the child index under it, and
each index taken inside `null` nodes below it folded by `null_index` (0, 1, then 2 + parity).
"""
from __future__ import annotations

LITERAL_KINDS = {"num", "str", "char", "scientific", "name", "fieldIdx"}
# kinds the parser builds in with no declaring constant (Lean core: `Lean.groupKind`, `hygieneInfoKind`,
# `choiceKind`, the literal kinds)
BUILTIN_KINDS = LITERAL_KINDS | {"group", "hygieneInfo", "choice", "ident"}
WRAPPER_KINDS = {
    "hygieneInfo": "hygieneInfo",
    "Lean.Parser.Tactic.optConfig": "optConfig",
    "Lean.Parser.Term.paren": "paren",
    "Lean.Parser.Term.hygienicLParen": "hygienicLParen",
    "Lean.Parser.Termination.suffix": "Termination.suffix",
    "Lean.Parser.Term.typeAscription": "typeAscription",
    "Lean.Parser.Term.tuple": "tuple",
    "group": "group",
    "choice": "choice",
}
SEQ_KINDS = {
    "Lean.Parser.Tactic.tacticSeq1Indented": "tactic",
    "Lean.Parser.Tactic.tacticSeqBracketed": "tactic",
    "Lean.Parser.Tactic.Conv.convSeq1Indented": "conv",
    "Lean.Parser.Tactic.Conv.convSeqBracketed": "conv",
}


def name_category(kind: str) -> str:
    """The category a kind's NAME suggests, used when no position says (a kind seen at a tactic-sequence
    element is `tactic`, one carrying a TermInfo range is `term`). `*_aux` are helpers in that
    namespace that never stand alone (`simpLemma`, `rwRule`, `optConfig`, ...)."""
    if kind == "null":
        return "null"
    if kind in BUILTIN_KINDS:
        return "builtin"
    c = split_name(kind)
    last = c[-1]
    if "Conv" in c or last.startswith("conv"):
        return "conv_aux"
    if "Tactic" in c or last.startswith("tactic"):
        return "tactic_aux"
    if "Term" in c or last.startswith("term"):
        return "term_aux"
    if "Command" in c or "Termination" in c:
        return "command"
    if "Level" in c:
        return "level"
    return "other"


def split_name(s: str) -> list[str]:
    """Components of a `Name.toString`, honouring `«…»` escapes."""
    out, cur, i, n = [], [], 0, len(s)
    while i < n:
        ch = s[i]
        if ch == "«":
            j = s.index("»", i + 1)
            cur.append(s[i + 1:j])
            i = j + 1
        elif ch == ".":
            out.append("".join(cur))
            cur = []
            i += 1
        else:
            cur.append(ch)
            i += 1
    out.append("".join(cur))
    return out


# ---------------------------------------------------------------- tree walking


def walk(tree, visit):
    """Pre-order walk. visit(t, depth, anchor_kind, slot_path, parent_kind) for every record.
    anchor_kind is the nearest non-null ancestor's kind (None at the root)."""
    stack = [(tree, 1, None, (), None)]
    while stack:
        t, d, anchor, path, parent = stack.pop()
        visit(t, d, anchor, path, parent)
        if t[0] == "node":
            kind = t[1]
            ch = t[4]
            if kind == "null":
                for i in range(len(ch) - 1, -1, -1):
                    stack.append((ch[i], d + 1, anchor, path + (null_index(i),), "null"))
            else:
                for i in range(len(ch) - 1, -1, -1):
                    stack.append((ch[i], d + 1, kind, (i,), kind))


def null_index(i: int) -> int:
    """A child's slot index inside a `null` node: 0 and 1 exactly, then 2 + parity. A `null` is either
    a fixed sequence (`optional ("[" args "]")`: `[` at 0, `]` at 2) or a separated list (elements at
    even, separators at odd indices), and this keeps a sequence's positions apart while folding a
    list's later elements and separators onto two slots."""
    return i if i < 2 else 2 + (i % 2)


def constructor(t) -> str:
    k = t[0]
    if k == "node":
        return t[1] if t[1] != "null" else f"null/{len(t[4])}"
    if k == "atom":
        return "atom:" + t[1]
    if k == "ident":
        return "ident"
    return "missing"


def compact(t, budget=160) -> str:
    """A position-free one-line rendering of a subtree, for examples of unpositioned nodes."""
    k = t[0]
    if k == "atom":
        return repr(t[1])
    if k == "ident":
        return t[1]
    if k == "missing":
        return "<missing>"
    name = split_name(t[1])[-1] if t[1] != "null" else ""
    inner = " ".join(compact(c) for c in t[4])
    return f"({name} {inner})"[:budget] if name else f"[{inner}]"[:budget]



def ident_class(t, parent_kind, by_span, by_start):
    """(coarse, fine) class of an ident leaf, from the row's `R` references.
    coarse is one of global / local / field_projection / other / internal."""
    raw, val, s, e = t[1], t[2], t[3], t[4]
    if parent_kind == "hygieneInfo" or val == "[anonymous]":
        return "internal", "hygieneInfo_anonymous"
    provs = by_span.get((s, e))
    if provs:
        if "term" in provs:
            return "global", "const"
        if "fvar" in provs:
            return "local", "local_use"
        if "fvarB" in provs:
            return "local", "local_binder"
        if "field" in provs:
            return "field_projection", "field"
        if "auxlocal" in provs or "auxlocalB" in provs:
            return "local", "self_reference"
        return "other", "ref:" + "+".join(sorted(provs))
    starts = by_start.get(s)
    if starts:
        shorter = {p for (ee, p) in starts if ee < e}
        longer = {p for (ee, p) in starts if ee > e}
        if shorter:
            # `h.foo` / `c.foo`: the reference covers a prefix, the rest is generalized field notation
            head = "const" if "term" in shorter else "local" if ({"fvar", "fvarB"} & shorter) else "other"
            return "field_projection", f"dotted_{head}_head"
        if longer:
            if "term" in longer:
                return "global", "const_in_larger_ref"
            if {"fvar", "fvarB"} & longer:
                return "local", "local_in_larger_ref"
    pk = parent_kind or ""
    if pk == "Lean.Parser.Term.dotIdent":
        return "global", "dotIdent_unresolved_in_refs"
    if pk in ("Lean.Parser.Tactic.rcasesPat.one", "Lean.binderIdent", "Lean.Parser.Term.binderIdent") \
            or "Pat" in pk or "binder" in pk.lower():
        return "local", "binder_no_ref"
    if pk == "Lean.Parser.Term.namedArgument":
        return "other", "named_argument"
    if pk.startswith("Lean.Parser.Level") or pk == "Lean.Parser.Term.explicitUniv":
        return "other", "universe"
    if pk == "Lean.Parser.Tactic.simpLemma":
        return "other", "simp_set_or_unresolved_lemma"
    if "featIdent" in pk:
        return "other", "aesop_feature"
    return "other", "unresolved:" + pk
