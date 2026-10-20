"""Tree leaves from the VIEW's own proof stream: the byte↔symbol map, the aligner, escapes (view §1.3–§1.5).

D3: a leaf's id is never found by matching strings. The view's proof ids (`examples/proof`, cst2k,
`HOLE_ID` at each constant) are decomposed into the BASE symbols they spell — each merged token is
a template whose characters are base symbols and whose `P`s take the next ids as fillers
(`scmd.tok.cst.decode.ids_to_symbols`, Q15) — and those symbols are laid over the tree row's own
proof text (`src[proof_off:]`), so every symbol gets an exact code-point span. Literal text between
two holes must match byte for byte; a hole's extent is the one that makes the rest match, tried
against the row's reference spans first (`refs`), then Lean's identifier pieces. A row whose text
does not decode to the tree row's text is refused (`respell_mismatch`): view §1.4 measured the
decode byte-identical on 3,126 of 3,126 rows, and this is that check made total.

WHY BASE SYMBOLS. A merged token can span several tree leaves (`␣:=␣by`), so a per-leaf id has to
be a base symbol's id. A base symbol keeps its id through the merge fit (`scmd.tok.cst.tokenizer`:
"merges are appended after it"), so every one is an id in `[0, V)` the model embeds. A leaf's
LEAF_TOKEN value is `alphabet.id_of[key]`; a constant is LEAF_CONST with its HOLE ORDINAL (D4).

FOLLOW THE VIEW PER OCCURRENCE (D5). The tree says what a leaf IS (an identifier, an atom, a
literal); the view says how the flat path WRITES it, and the tree emits the same: a hole is
LEAF_CONST wherever it sits — under a `fieldIdx` literal (`.2` resolved to `Iff.mpr`: view §1.3's
`fieldIdx_proj`), at a case label the view resolved (`alt_label`), at a named argument or a config
item (`config/named_arg`), at a simp-set word (`view_resolved`) — and a word the view keeps as
syntax is LEAF_TOKEN. The four rules of the proposal are therefore not four code paths but the
`rule` code each LEAF_CONST records (`RULES`). The global-leaf sequence equals `proof_holes` by
construction, and that is still checked: every hole must land in exactly one emitted leaf, in order.

LEAF SHAPES (vocab §1.4):
* one symbol: a hole (CONST), a local or a syntax word (TOKEN);
* an identifier of k ≥ 2 pieces (`x₄.toEquiv.apply_symm_apply`: local, `.`, hole, `.`, hole) →
  `⟨dotted/k⟩` with k pieces (the dots are implied), k ≤ 8;
* a literal of k numeral characters → `⟨num/k⟩` with k TOKEN children, k ≤ 12;
* anything else, and every node whose kind is outside the top-K → an ESCAPE: `⟨other/L⟩` with the
  span's base symbols as chained children (holes as CONST), `⟨other/more⟩` chunks past 32.

A REFUSED row is a ROOT ESCAPE (D6): the whole proof as the view's own ids, so both paths keep
every row. Its ledger class says why (`LEDGER`).
"""
from __future__ import annotations

import bisect
from dataclasses import dataclass, field
from typing import Any, Sequence

from scmd.data.tree.canon import CNode, ROOT_SLOT
from scmd.data.tree.types import LEAF_CONST, LEAF_NONE, LEAF_TOKEN
from scmd.data.tree import vocab as VB

HOLE_ID = -1
HOLE, SPACE, GLUE, LAYOUT, LOCAL, SYNTAX, NUMERAL = "P", "_", "g", "l", "x", "s", "n"
#: what a LEAF_CONST was in the tree (`rule.u8`); view §1.3's four rules are 1, 2, 3 and 0-at-a-word
RULES = ("ident", "dotted_piece", "literal", "atom", "escape", "root_escape")
RULE = {r: i for i, r in enumerate(RULES)}
#: the refusal ledger (view §1.5); a refused row is a root escape
LEDGER = ("ok", "no_tree_row", "respell_mismatch", "align:uncovered", "align:straddle",
          "align:holes", "reinflate_not_identity", "canvas_over_cap", "missing_node",
          "variable_arity", "escape_empty", "leaf_empty", "no_syntax",
          # R1 (2026-10-20): a locals_dense row whose compaction map could not be applied to its tree
          # (`scmd.data.tree.build.dense_rename`; appended, so every earlier index is unchanged)
          "dense_map_refused")


class Refusal(ValueError):
    def __init__(self, cls: str, detail: str = "", span: tuple[int, int] | None = None):
        super().__init__(f"{cls}: {detail}" if detail else cls)
        self.cls = cls
        self.detail = detail
        #: `align:straddle`: the code-point span of the symbol that crosses a kept leaf's boundary
        self.span = span


# ── ids → base symbols ──────────────────────────────────────────────────────────────────────────────


@dataclass
class ViewSymbols:
    keys: list[str]          # base symbol keys, in order
    owner: list[int]         # index in `ids` of the id that spells each symbol
    hole: list[int]          # hole ordinal per symbol, -1 if not a hole
    ids: list[int]
    filler_of: list[int]     # per id: the template it fills, -1 if none


def view_symbols(ids: Sequence[int], tok: Any) -> ViewSymbols:
    """`scmd.tok.cst.decode.ids_to_symbols`, recording which id spells each symbol (a template's
    characters belong to the template, each filler to itself). Unassembled streams only: a name
    slot is `HOLE_ID` or `⟨self⟩`."""
    alphabet, token_view, self_id = tok.alphabet, tok.token_view, tok.self_id
    V = len(token_view)
    keys: list[str] = []
    owner: list[int] = []
    hole: list[int] = []
    nh = 0
    ids = [int(x) for x in ids]
    i, n = 0, len(ids)
    filler_of = [-1] * n

    def name(j):
        nonlocal nh
        x = ids[j]
        if 0 <= x < V and x != self_id:
            k = alphabet.keys[x] if x < len(alphabet) else None
            if k is None or k[0] != LOCAL:
                raise Refusal("respell_mismatch", f"id {x} fills a hole but is not a name")
            keys.append(k)
            hole.append(-1)
        else:
            keys.append(HOLE)
            hole.append(nh)
            nh += 1
        owner.append(j)

    while i < n:
        x = ids[i]
        if not (0 <= x < V) or x == self_id:
            name(i)
            i += 1
            continue
        if x < alphabet.n_special:
            raise Refusal("respell_mismatch", f"special id {x} in a proof")
        if x < len(alphabet) and alphabet.keys[x][0] == LOCAL:
            keys.append(alphabet.keys[x])
            owner.append(i)
            hole.append(-1)
            i += 1
            continue
        view = token_view[x]
        j = i
        i += 1
        for c in view:
            if c == "P":
                if i >= n:
                    raise Refusal("respell_mismatch", f"template {x} short of a filler")
                filler_of[i] = j
                name(i)
                i += 1
            else:
                keys.append(alphabet.key_of_char[c])
                owner.append(j)
                hole.append(-1)
    return ViewSymbols(keys, owner, hole, ids, filler_of)


def base_id(tok: Any, key: str) -> int:
    return int(tok.alphabet.id_of[key])


# ── symbols → spans of the tree row's text ──────────────────────────────────────────────────────────


def _ident_ends(text: str, p: int) -> list[int]:
    """Every end of a dotted identifier prefix starting at `p` (Lean's pieces, `«»` included)."""
    from scmd.tok.cst.lex import is_id_first, is_id_rest
    out = []
    q = p
    while q < len(text):
        if text[q] == "«":
            r = text.find("»", q + 1)
            if r < 0:
                break
            q = r + 1
        elif is_id_first(text[q]):
            q += 1
            while q < len(text) and is_id_rest(text[q]):
                q += 1
        else:
            break
        out.append(q)
        if q + 1 < len(text) and text[q] == "." and (is_id_first(text[q + 1]) or text[q + 1] == "«"):
            q += 1
            continue
        break
    return out


def align(vs: ViewSymbols, text: str, ref_ends: dict[int, set[int]]) -> list[tuple[int, int]]:
    """Each symbol's `[start, end)` code-point span in `text` (the tree row's proof text), or
    `Refusal("respell_mismatch")`. `ref_ends[p]`: ends of the row's reference spans starting at p."""
    from scmd.tok.cst.symbols import render_spans
    keys = vs.keys
    nh = sum(1 for k in keys if k == HOLE)
    sent = [chr(0xF0000 + k) for k in range(nh)]
    stext, sspans = render_spans(keys, sent)
    # literal segments between holes, in the sentinel text
    hpos = [a for (a, _), k in zip(sspans, keys) if k == HOLE]
    seg_bounds = [0] + [a + 1 for a in hpos]
    seg_ends = hpos + [len(stext)]
    segs = [stext[a:b] for a, b in zip(seg_bounds, seg_ends)]
    if not text.startswith(segs[0]):
        raise Refusal("respell_mismatch", "text before the first hole")
    # depth-first over hole extents
    starts = [0] * (nh + 1)
    starts[0] = len(segs[0])
    ends = [0] * nh
    choice: list[list[int]] = []
    k = 0
    trail = text.rstrip()
    while k < nh:
        if len(choice) == k:
            p = starts[k]
            cands = sorted(ref_ends.get(p, ()), reverse=True)
            cands += [e for e in reversed(_ident_ends(text, p)) if e not in cands]
            nxt = segs[k + 1]
            last = k + 1 == nh
            ok = [e for e in cands if e > p and (text[e:e + len(nxt)] == nxt if not last
                                                 else text[e:].rstrip() == nxt.rstrip() and
                                                 len(text[:e]) + len(nxt.rstrip()) == len(trail))]
            choice.append(ok)
        if not choice[k]:
            choice.pop()
            k -= 1
            if k < 0:
                raise Refusal("respell_mismatch", "no hole extent fits")
            choice[k].pop(0)
            continue
        e = choice[k][0]
        ends[k] = e
        starts[k + 1] = e + len(segs[k + 1])
        k += 1
    if nh == 0 and text.rstrip() != stext.rstrip():
        raise Refusal("respell_mismatch", "text differs")
    # shift the sentinel spans into the real text
    out = []
    h = 0
    shift = 0
    for (a, b), key in zip(sspans, keys):
        if key == HOLE:
            ra = a + shift
            rb = ends[h]
            shift = rb - (a + 1)
            out.append((ra, rb))
            h += 1
        else:
            out.append((a + shift, b + shift))
    return out


def token_offsets(vs: ViewSymbols, spans: Sequence[tuple[int, int]]) -> list[tuple[int, int]]:
    """Each id's code-point range, `Cst2k.id_offsets`' convention: a token covers its symbols, from
    the first one's start to the last one's end; a template's fillers are `[end - 1, end)` of the
    template, so starts and ends stay non-decreasing; a lone name is its own symbol's range."""
    n = len(vs.ids)
    lo: list = [None] * n
    hi: list = [None] * n
    for (a, b), j in zip(spans, vs.owner):
        if lo[j] is None:
            lo[j] = a
        hi[j] = b
    out: list[tuple[int, int]] = []
    for j in range(n):
        t = vs.filler_of[j]
        if t >= 0:
            out.append((out[t][1] - 1, out[t][1]))
            continue
        a = lo[j] if lo[j] is not None else (out[-1][1] if out else 0)
        b = hi[j] if hi[j] is not None else a
        out.append((a, max(a + 1, b)))
    return out


# ── the encoded tree ───────────────────────────────────────────────────────────────────────────────


class ENode:
    """A node of the MODEL's tree: a vocabulary constructor (`cons` its name) or a leaf (`cons`
    None, `leaf_kind`/`leaf_val`). `slot` is its slot key, `span` its code-point range in the proof
    text (None where it covers no symbol), `chained` its `after` relation to the previous sibling."""

    __slots__ = ("cons", "slot", "kids", "auto", "leaf_kind", "leaf_val", "rule", "span", "chained")

    def __init__(self, cons, slot, kids=(), auto=False, leaf_kind=LEAF_NONE, leaf_val=0, rule=-1,
                 span=None, chained=False):
        self.cons, self.slot, self.kids, self.auto = cons, slot, list(kids), auto
        self.leaf_kind, self.leaf_val, self.rule, self.span = leaf_kind, leaf_val, rule, span
        self.chained = chained


def _leaf(kind, val, slot, rule=-1, span=None, chained=False) -> ENode:
    return ENode(None, slot, (), False, kind, int(val), rule, span, chained)


def escape_node(slot: str, items: Sequence[tuple[int, int]], span=None) -> ENode:
    """`⟨other/L⟩` (or a chain of `⟨other/more⟩` chunks) over `items`: `(leaf_kind, value)` pairs."""
    if not items:
        raise Refusal("escape_empty", slot)
    head = list(items[:VB.OTHER_CAP])
    rest = list(items[VB.OTHER_CAP:])
    kids = [_leaf(k, v, VB.ESC_TOK, RULE["escape"] if k == LEAF_CONST else -1, chained=j > 0)
            for j, (k, v) in enumerate(head)]
    if rest:
        cont = escape_node(VB.ESC_MORE, rest)
        cont.chained = True
        kids.append(cont)
        return ENode(VB.OTHER_MORE, slot, kids, span=span)
    return ENode(VB.other(len(head)), slot, kids, span=span)


def root_escape(ids: Sequence[int], tok: Any) -> ENode:
    """A refused row (D6): the whole proof as the VIEW's own ids, holes as CONST ordinals."""
    items = []
    h = 0
    V = tok.V
    for x in ids:
        x = int(x)
        if x == HOLE_ID or not 0 <= x < V or x == tok.self_id:
            items.append((LEAF_CONST, h))
            h += 1
        else:
            items.append((LEAF_TOKEN, x))
    root = escape_node(ROOT_SLOT, items)
    for n in _iter(root):
        if n.leaf_kind == LEAF_CONST:
            n.rule = RULE["root_escape"]
    return root


def _iter(n: ENode):
    stack = [n]
    while stack:
        x = stack.pop()
        yield x
        stack.extend(reversed(x.kids))


@dataclass
class RowEncoder:
    """Encodes one canonical tree against its view symbols (`encode`)."""

    tok: Any
    vocab_kinds: frozenset
    stats: dict = field(default_factory=dict)

    def encode(self, c: CNode, vs: ViewSymbols, spans: Sequence[tuple[int, int]],
               cp_of_byte, all_leaf_spans: Sequence[tuple[int, int]]) -> ENode:
        self.vs, self.spans, self.cp = vs, spans, cp_of_byte
        self.content = [j for j, k in enumerate(vs.keys) if k[0] not in (SPACE, GLUE, LAYOUT)]
        self.cstarts = [spans[j][0] for j in self.content]
        self._coverage(all_leaf_spans)
        self.counts = {"escapes": 0, "escape_symbols": 0, "dotted": 0, "num": 0}
        root = self._node(c)
        holes = [n.leaf_val for n in _iter(root) if n.leaf_kind == LEAF_CONST]
        if holes != list(range(sum(1 for k in vs.keys if k == HOLE))):
            raise Refusal("align:holes", f"{len(holes)} const leaves vs "
                                         f"{sum(1 for k in vs.keys if k == HOLE)} holes")
        return root

    # every content symbol must lie inside the ORIGINAL leaves of the tree: inside one leaf, or across
    # adjacent ones (`]^` in `f^[m]^[n]` is one cst2k lexeme over Lean's `]` and `^[`, 5 view rows).
    # A symbol over adjacent leaves is exact only if none of them is a KEPT leaf it partly covers,
    # which `_symbols_in` refuses (`align:straddle`); stripped atoms are re-inflated from the table.
    def _coverage(self, leaf_spans):
        merged: list[list[int]] = []
        for a, b in sorted(x for x in leaf_spans if x[1] > x[0]):
            if merged and a <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        starts = [a for a, _ in merged]
        for j in self.content:
            a, b = self.spans[j]
            q = bisect.bisect_right(starts, a) - 1
            if q < 0 or not (merged[q][0] <= a and b <= merged[q][1]):
                raise Refusal("align:uncovered", repr(self.vs.keys[j]))

    def _symbols_in(self, a: int, b: int) -> list[int]:
        lo = bisect.bisect_left(self.cstarts, a)
        out = []
        for q in range(lo, len(self.content)):
            j = self.content[q]
            s, e = self.spans[j]
            if s >= b:
                break
            if e > b:
                raise Refusal("align:straddle", repr(self.vs.keys[j]), (s, e))
            out.append(j)
        if lo > 0:
            j = self.content[lo - 1]
            if self.spans[j][1] > a and self.spans[j][0] < a:
                raise Refusal("align:straddle", repr(self.vs.keys[j]), tuple(self.spans[j]))
        return out

    def _cp_span(self, n: CNode):
        if n.s is not None and n.e is not None:
            return self.cp(n.s), self.cp(n.e)
        lo = hi = None
        for x in n.iter():
            if x.is_leaf and x.s is not None:
                a, b = self.cp(x.s), self.cp(x.e)
                lo = a if lo is None else min(lo, a)
                hi = b if hi is None else max(hi, b)
        return (lo, hi) if lo is not None else None

    def _item(self, j: int) -> tuple[int, int]:
        k = self.vs.keys[j]
        if k == HOLE:
            return LEAF_CONST, self.vs.hole[j]
        return LEAF_TOKEN, base_id(self.tok, k)

    def _escape(self, n: CNode, slot: str, span) -> ENode:
        if span is None:
            raise Refusal("escape_empty", n.cons)
        js = self._symbols_in(*span)
        if not js:
            raise Refusal("escape_empty", n.cons)
        allj = range(js[0], js[-1] + 1)       # internal whitespace symbols included
        items = [self._item(j) for j in allj]
        self.counts["escapes"] += 1
        self.counts["escape_symbols"] += len(items)
        e = escape_node(slot, items, (self.spans[js[0]][0], self.spans[js[-1]][1]))
        return e

    def _node(self, n: CNode) -> ENode:
        if n.is_leaf:
            return self._leaf_node(n)
        if n.cons.startswith("null/") or n.cons == "⟨optConfig∅⟩":
            k = 0 if n.cons == "⟨optConfig∅⟩" else int(n.cons[5:])
            kids = [self._node(x) for x in n.kids]
            return self._null(n.slot, k, kids, [x.idx for x in n.kids], n.auto, top=True)
        if n.cons not in self.vocab_kinds:
            return self._escape(n, n.slot, self._cp_span(n))
        try:
            kids = [self._node(x) for x in n.kids]
        except Refusal as e:
            # a lexeme over two Lean atoms, one of them kept (`]^` in `f^[m]^[n]`): the lowest node
            # holding the whole lexeme is written as an escape of the view's own symbols
            sp = self._cp_span(n)
            if e.cls != "align:straddle" or e.span is None or sp is None or n.slot == ROOT_SLOT \
                    or not (sp[0] <= e.span[0] and e.span[1] <= sp[1]):
                raise
            self.counts["straddle_escapes"] = self.counts.get("straddle_escapes", 0) + 1
            return self._escape(n, n.slot, sp)
        return ENode(n.cons, n.slot, kids, auto=n.auto, span=_join(kids))

    def _null(self, slot: str, k: int, kids: list, idx: list, auto: bool, top: bool) -> ENode:
        chain = VB.list_is_chained(slot)
        for j, x in enumerate(kids):
            x.chained = chain and j > 0
        if k <= VB.NULL_CAP:
            return ENode(f"null/{k}", slot, kids, auto=auto and top, span=_join(kids))
        cut = sum(1 for i in idx if i < VB.NULL_CAP)
        rest_idx = [i - VB.NULL_CAP for i in idx[cut:]]
        cont = self._null(VB.continuation(slot), k - VB.NULL_CAP, kids[cut:], rest_idx, False, False)
        cont.chained = chain
        head = kids[:cut] + [cont]
        return ENode(VB.NULL_MORE, slot, head, span=_join(head))

    def _leaf_node(self, n: CNode) -> ENode:
        if n.cons == "@missing":
            raise Refusal("missing_node", n.slot)
        if n.s is None or n.e is None:
            raise Refusal("leaf_empty", n.cons)
        a, b = self.cp(n.s), self.cp(n.e)
        js = self._symbols_in(a, b)
        span = (self.spans[js[0]][0], self.spans[js[-1]][1]) if js else None
        if not js:
            raise Refusal("leaf_empty", f"{n.cons} {n.rec[1]!r}")
        keys = [self.vs.keys[j] for j in js]
        if n.cons == "@lit":
            if len(js) == 1 and keys[0] == HOLE:
                return _leaf(LEAF_CONST, self.vs.hole[js[0]], n.slot, RULE["literal"], span)
            if all(k[0] == NUMERAL for k in keys) and len(js) <= VB.NUM_CAP:
                self.counts["num"] += 1
                kids = [_leaf(LEAF_TOKEN, base_id(self.tok, k), VB.NUM_DIGIT, span=self.spans[j])
                        for j, k in zip(js, keys)]
                return ENode(VB.num(len(js)), n.slot, kids, span=span)
            return self._escape(n, n.slot, (a, b))
        if len(js) == 1:
            kind, val = self._item(js[0])
            rule = RULE["ident"] if n.cons == "@ident" else RULE["atom"]
            return _leaf(kind, val, n.slot, rule if kind == LEAF_CONST else -1, span)
        if n.cons == "@ident":
            pieces = keys[0::2]
            dots = keys[1::2]
            if (len(keys) % 2 == 1 and all(d == "s." for d in dots)
                    and all(p == HOLE or p[0] in (LOCAL, SYNTAX, NUMERAL) for p in pieces)
                    and len(pieces) <= VB.DOTTED_CAP):
                self.counts["dotted"] += 1
                kids = []
                for q, j in enumerate(js[0::2]):
                    kind, val = self._item(j)
                    kids.append(_leaf(kind, val, VB.DOT_HEAD if q == 0 else VB.DOT_TAIL,
                                      RULE["dotted_piece"] if kind == LEAF_CONST else -1, self.spans[j]))
                return ENode(VB.dotted(len(pieces)), n.slot, kids, span=span)
        return self._escape(n, n.slot, (a, b))


def _join(kids: Sequence[ENode]):
    sp = [k.span for k in kids if k.span is not None]
    if not sp:
        return None
    return min(a for a, _ in sp), max(b for _, b in sp)

