"""Canonical proof trees: the wrapper strip, the re-inflation table, and their identity (view §1.2).

A stored tree row (scmd-bench-tree `ScmdOracle/Syntax.lean` `posSyntaxJson`, rows under
`/data/scmd/data/x064/full-v2/laptop/full-stripon/`) becomes the model's tree in three steps:

1. REWRITE (`rewrite`), a fixed set of rules that need no corpus table:
   * `choice` → its FIRST alternative (D12; 1,741 in view rows, vocab §1.1). Not re-inflated: the
     parser builds the `choice` again when the print is re-parsed, and K6 checks the round trip;
   * `Term.paren` → its inner term (lifted into the paren's slot), EXCEPT when a `Term.cdot` sits
     under it before any nested paren: that paren scopes the `·` (`(· + 1)`) and dropping it changes
     the term, so it stays as the constructor `⟨cdot-paren⟩` (vocab §1.1: 2,026 train occurrences,
     rank 96). Parens are not re-inflated in Python: Lean's parenthesizer restores them (D20);
   * a kind whose arity varies WITHIN one slot (`VARIANT_KINDS`: `Term.inferInstanceAs`, arity 2 or 3
     at `letIdDecl#4`, `exact#1`, `basicFun#3`, … — 79 view rows, two of them test1000 targets,
     measured on the first full build) → the arity variant `<kind>⟦n⟧`, a constructor of its own, so
     `expand` knows its children; written back as the kind itself (`base_kind`). `group`, the other
     variable-arity kind (m1.json `variable_arity_kinds`), has one arity per slot (`arity_at`);
   * an EMPTY `optConfig` (its one child the empty `null`) → the marker `⟨optConfig∅⟩`, which the
     vocabulary writes as `null/0` (an optional, absent). The slot then keeps its child count, which
     is what lets `TreeVocab.expand` reproduce every node's children (the proposal dropped the node
     outright, view §1.2; dropping it would make the parent's arity vary). Re-inflation turns a
     `null/0` back into `optConfig[null/0]` at the slots that ever held an `optConfig`
     (`CanonTables.marker_slots`), which pass 1 checks never hold a real `null`.
2. STRIP (`canonical`): a child is dropped when its SLOT is subtree-determined: every occurrence of
   that slot in the whole corpus (all rows, as view §1.2 builds its table) holds the identical,
   position-free subtree, and that subtree has no free leaf (an identifier other than `hygieneInfo`'s
   anonymous one, a literal). This one rule covers the proposal's list — `hygieneInfo` at its fixed
   slots, a determined atom (`:=`, `by`, a separator), an empty `null` at a determined slot,
   `hygienicLParen` — and re-inflates each from a table keyed by slot (`CanonTables.strip`). Where a
   wrapper's slot is NOT determined (`haveId` holds `hygieneInfo` or an identifier) it stays a node.
3. Nodes at a constructor-determined slot (one constructor in the whole corpus, `tree_census`'s
   definition) are kept but AUTO: revealed with their parent, never a decision (D11).

A SLOT key is `"<anchor kind>#<folded path>"` (`tools/measure/tree_census.py`'s slot, through
`scmd.data.tree.syntax.walk`/`null_index`): the nearest non-`null` ancestor's kind and the child
indices below it. Child indices are the ORIGINAL ones, so stripping a child never moves its
siblings' slots. `⟨cdot-paren⟩`'s children are anchored at `⟨cdot-paren⟩`, the root at `<root>`.

`reinflate(strip(rewrite(T))) == rewrite(T)` (positions ignored) is checked on every row by
`scmd.data.tree.build`; a row that fails is a root escape with ledger class
`reinflate_not_identity`.
"""
from __future__ import annotations

import collections
import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping

from scmd.data.tree.syntax import LITERAL_KINDS, null_index

PAREN = "Lean.Parser.Term.paren"
CDOT = "Lean.Parser.Term.cdot"
OPTCONFIG = "Lean.Parser.Tactic.optConfig"
CHOICE = "choice"
CDOT_PAREN = "⟨cdot-paren⟩"
OPT_EMPTY = "⟨optConfig∅⟩"
ROOT_ANCHOR = "<root>"
#: kinds whose arity varies within one slot (measured, see step 1): each arity is its own constructor
VARIANT_KINDS = frozenset({"Lean.Parser.Term.inferInstanceAs"})
#: the subtree signature of a slot whose occurrences differ or carry a free leaf
FREE = None
#: a leaf-free subtree longer than this is never stripped (a cap on the table, not a rule anyone
#: tuned: the longest determined subtree the corpus holds is a few dozen characters)
SIG_CAP = 4096


def slot_key(anchor: str, path: Iterable[int]) -> str:
    return f"{anchor}#{'.'.join(str(int(i)) for i in path)}"


def split_slot(key: str) -> tuple[str, tuple[int, ...]]:
    a, _, p = key.rpartition("#")
    return a, tuple(int(x) for x in p.split(".")) if p else ()


ROOT_SLOT = slot_key(ROOT_ANCHOR, ())


# ── step 1: rewrite ────────────────────────────────────────────────────────────────────────────────


def variant(kind: str, arity: int) -> str:
    return f"{kind}⟦{int(arity)}⟧"


def base_kind(name: str) -> str:
    """A constructor name's Lean kind: an arity variant `<kind>⟦n⟧` is `<kind>`."""
    i = name.rfind("⟦")
    return name[:i] if i > 0 and name.endswith("⟧") and name[i + 1:-1].isdigit() else name


def _scopes_cdot(t: list) -> bool:
    """A `Term.cdot` under `t` before any nested paren (which would scope it instead)."""
    stack = [t]
    while stack:
        x = stack.pop()
        if x[0] != "node":
            continue
        if x[1] == CDOT:
            return True
        if x[1] == PAREN:
            continue
        stack.extend(x[4])
    return False


def rewrite(t: list, counts: collections.Counter | None = None) -> list:
    """Step 1 on a positioned record (`["node", kind, s, e, kids]` …); returns a new record."""
    if t[0] != "node":
        return t
    k, kids = t[1], t[4]
    if k == CHOICE and kids:
        if counts is not None:
            counts["choice"] += 1
        return rewrite(kids[0], counts)
    if k == PAREN and len(kids) == 3:
        if _scopes_cdot(kids[1]):
            if counts is not None:
                counts["cdot_paren"] += 1
            return ["node", CDOT_PAREN, t[2], t[3], [rewrite(x, counts) for x in kids]]
        if counts is not None:
            counts["paren"] += 1
        return rewrite(kids[1], counts)
    if k == OPTCONFIG and len(kids) == 1 and kids[0][0] == "node" and kids[0][1] == "null" \
            and not kids[0][4]:
        if counts is not None:
            counts["optconfig_empty"] += 1
        return ["node", OPT_EMPTY, t[2], t[3], []]
    if k in VARIANT_KINDS:
        k = variant(k, len(kids))
    return ["node", k, t[2], t[3], [rewrite(x, counts) for x in kids]]


# ── positionless forms and signatures ──────────────────────────────────────────────────────────────


def positionless(t: list) -> list:
    """`syntaxOfJson`'s shape minus the name encoding: `["node", kind, kids]`, `["atom", v]`,
    `["ident", raw, val]`, `["missing"]`."""
    if t[0] == "node":
        return ["node", t[1], [positionless(c) for c in t[4]]]
    if t[0] == "atom":
        return ["atom", t[1]]
    if t[0] == "ident":
        return ["ident", t[1], t[2]]
    return ["missing"]


def unmark(t: list) -> list:
    """A positionless record with step 1's markers written back as the Lean nodes they stand for:
    `⟨optConfig∅⟩` as `optConfig[null/0]`, `⟨cdot-paren⟩` as `Term.paren`."""
    if t[0] != "node":
        return t
    if t[1] == OPT_EMPTY:
        return ["node", OPTCONFIG, [["node", "null", []]]]
    return ["node", PAREN if t[1] == CDOT_PAREN else base_kind(t[1]), [unmark(c) for c in t[2]]]


def constructor(t: list, parent_kind: str | None) -> str:
    """A record's constructor at its slot: the kind, `null/k`, `atom:<v>`, `atom:<lit>` for a literal,
    `ident`, `missing` (`tree_census.constructor`, with the literal fold its `row_census` applies)."""
    k = t[0]
    if k == "node":
        return t[1] if t[1] != "null" else f"null/{len(t[4])}"
    if k == "atom":
        return "atom:<lit>" if parent_kind in LITERAL_KINDS else "atom:" + t[1]
    if k == "ident":
        return "ident:[anonymous]" if t[2] == "[anonymous]" else "ident"
    return "missing"


def _sig(t: list, parent_kind: str | None, memo: dict) -> str | None:
    """The canonical position-free JSON of a leaf-free subtree, or FREE."""
    key = id(t)
    if key in memo:
        return memo[key]
    k = t[0]
    if k == "atom":
        out = FREE if parent_kind in LITERAL_KINDS else json.dumps(["atom", t[1]], ensure_ascii=False)
    elif k == "ident":
        out = json.dumps(["ident", t[1], t[2]], ensure_ascii=False) if t[2] == "[anonymous]" else FREE
    elif k == "missing":
        out = FREE
    else:
        parts = []
        out = None
        for c in t[4]:
            s = _sig(c, t[1], memo)
            if s is FREE:
                break
            parts.append(s)
        else:
            out = '["node",' + json.dumps(t[1], ensure_ascii=False) + ",[" + ",".join(parts) + "]]"
            if len(out) > SIG_CAP:
                out = FREE
    memo[key] = out
    return out


def walk_slots(tree: list):
    """Yield `(record, slot_key, parent_kind, child_index)` in pre-order over a rewritten tree."""
    stack = [(tree, ROOT_ANCHOR, (), None, 0)]
    while stack:
        t, anchor, path, parent, idx = stack.pop()
        yield t, slot_key(anchor, path), parent, idx
        if t[0] == "node":
            kids = t[4]
            if t[1] == "null":
                for i in range(len(kids) - 1, -1, -1):
                    stack.append((kids[i], anchor, path + (null_index(i),), "null", i))
            else:
                for i in range(len(kids) - 1, -1, -1):
                    stack.append((kids[i], t[1], (i,), t[1], i))


# ── pass 1: the corpus tables ──────────────────────────────────────────────────────────────────────


@dataclass
class SlotStats:
    """Per-slot aggregates over rewritten trees (mergeable across files)."""

    #: slot -> Counter(constructor)
    cons: dict = field(default_factory=lambda: collections.defaultdict(collections.Counter))
    #: slot -> the one leaf-free signature seen so far, or FREE once two differ or one is free
    sig: dict = field(default_factory=dict)
    #: (kind, slot) -> Counter(arity) for every non-null kind
    arity: dict = field(default_factory=lambda: collections.defaultdict(collections.Counter))
    counts: collections.Counter = field(default_factory=collections.Counter)

    def add_tree(self, tree: list) -> None:
        memo: dict = {}
        for t, slot, parent, _ in walk_slots(tree):
            # a literal atom's parent is its literal kind, never a null
            self.cons[slot][constructor(t, parent)] += 1
            s = _sig(t, parent, memo)
            if slot not in self.sig:
                self.sig[slot] = s
            elif self.sig[slot] is not FREE and self.sig[slot] != s:
                self.sig[slot] = FREE
            if t[0] == "node" and t[1] != "null":
                self.arity[(t[1], slot)][len(t[4])] += 1

    def merge(self, other: "SlotStats") -> None:
        for s, c in other.cons.items():
            self.cons[s].update(c)
        for s, g in other.sig.items():
            if s not in self.sig:
                self.sig[s] = g
            elif self.sig[s] is not FREE and self.sig[s] != g:
                self.sig[s] = FREE
        for k, c in other.arity.items():
            self.arity[k].update(c)
        self.counts.update(other.counts)

    def to_json(self) -> dict:
        return {"cons": {s: dict(c) for s, c in self.cons.items()}, "sig": self.sig,
                "arity": [[k, s, dict(c)] for (k, s), c in self.arity.items()],
                "counts": dict(self.counts)}

    @classmethod
    def from_json(cls, d: Mapping[str, Any]) -> "SlotStats":
        st = cls()
        for s, c in d["cons"].items():
            st.cons[s] = collections.Counter(c)
        st.sig = dict(d["sig"])
        for k, s, c in d["arity"]:
            st.arity[(k, s)] = collections.Counter({int(a): n for a, n in c.items()})
        st.counts = collections.Counter(d.get("counts") or {})
        return st


class CanonError(ValueError):
    """A corpus the tables cannot describe (e.g. an `optConfig` slot that also holds a `null`)."""


@dataclass(frozen=True)
class CanonTables:
    """The strip / re-inflation / determined-slot tables (`build_tables`)."""

    #: slot -> the positionless subtree re-inflated there (JSON text, `positionless` form)
    strip: Mapping[str, str]
    #: slot -> the one constructor the corpus shows there (constructor-determined slots)
    determined: Mapping[str, str]
    #: kind -> its arity, for kinds of one arity
    arity: Mapping[str, int]
    #: (kind, slot key) -> arity, for the kinds whose arity varies (`group`)
    arity_at: Mapping[tuple[str, str], int]
    #: slots that held an `optConfig`: a `null/0` there re-inflates to `optConfig[null/0]`
    marker_slots: frozenset[str]

    def kind_arity(self, kind: str, slot: str) -> int | None:
        a = self.arity.get(kind)
        if a is not None:
            return a
        return self.arity_at.get((kind, slot))

    def to_json(self) -> dict:
        return {"strip": dict(sorted(self.strip.items())),
                "determined": dict(sorted(self.determined.items())),
                "arity": dict(sorted(self.arity.items())),
                "arity_at": sorted([k, s, a] for (k, s), a in self.arity_at.items()),
                "marker_slots": sorted(self.marker_slots)}

    @classmethod
    def from_json(cls, d: Mapping[str, Any]) -> "CanonTables":
        return cls(strip=dict(d["strip"]), determined=dict(d["determined"]),
                   arity={k: int(v) for k, v in d["arity"].items()},
                   arity_at={(k, s): int(a) for k, s, a in d["arity_at"]},
                   marker_slots=frozenset(d["marker_slots"]))

    def sha(self) -> str:
        return hashlib.sha256(json.dumps(self.to_json(), sort_keys=True, ensure_ascii=False,
                                         separators=(",", ":")).encode()).hexdigest()

    def parsed_strip(self, slot: str) -> list:
        cache = self.__dict__.setdefault("_parsed", {})
        if slot not in cache:
            cache[slot] = unmark(json.loads(self.strip[slot]))
        return cache[slot]


def build_tables(st: SlotStats) -> tuple[CanonTables, dict]:
    """The tables from pass 1's aggregates, and a summary. Raises `CanonError` when an `optConfig`
    slot also holds a real `null` (the marker would be ambiguous)."""
    strip = {s: g for s, g in st.sig.items() if g is not FREE and s != ROOT_SLOT}
    determined = {s: next(iter(c)) for s, c in st.cons.items() if len(c) == 1}
    by_kind: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for (k, s), c in st.arity.items():
        by_kind[k].update(c)
    arity = {k: next(iter(c)) for k, c in by_kind.items() if len(c) == 1}
    arity_at = {}
    bad_arity = []
    for (k, s), c in st.arity.items():
        if k in arity:
            continue
        if len(c) == 1:
            arity_at[(k, s)] = next(iter(c))
        else:
            bad_arity.append([k, s, dict(c)])
    marker = frozenset(s for s, c in st.cons.items() if OPT_EMPTY in c or OPTCONFIG in c)
    clash = sorted(s for s in marker if any(x.startswith("null/") for x in st.cons[s]))
    if clash:
        raise CanonError(f"{len(clash)} optConfig slots also hold a null: {clash[:5]}")
    t = CanonTables(strip=strip, determined=determined, arity=arity, arity_at=arity_at,
                    marker_slots=marker)
    summary = {"n_slots": len(st.cons), "n_strip_slots": len(strip),
               "n_determined_slots": len(determined),
               "n_strip_occurrences": sum(sum(st.cons[s].values()) for s in strip),
               "variable_arity_kinds": sorted(k for k in by_kind if k not in arity),
               "slot_varying_arity": bad_arity, "n_marker_slots": len(marker)}
    return t, summary


# ── step 2: the canonical tree ─────────────────────────────────────────────────────────────────────


class CNode:
    """A canonical tree node: a constructor node (`cons` a kind, `null/k`, `⟨cdot-paren⟩`,
    `⟨optConfig∅⟩`) with its KEPT children, or a leaf (`cons` `@atom`, `@lit`, `@ident`,
    `@missing`) carrying its source record. `idx` is the ORIGINAL child index."""

    __slots__ = ("cons", "slot", "kids", "idx", "rec", "s", "e", "auto")

    def __init__(self, cons, slot, kids, idx, rec, s, e, auto=False):
        self.cons, self.slot, self.kids, self.idx = cons, slot, kids, idx
        self.rec, self.s, self.e, self.auto = rec, s, e, auto

    @property
    def is_leaf(self) -> bool:
        return self.cons.startswith("@")

    def iter(self):
        stack = [self]
        while stack:
            n = stack.pop()
            yield n
            stack.extend(reversed(n.kids))


def canonical(tree: list, tables: CanonTables) -> CNode:
    """Step 2 + 3 on a REWRITTEN tree: drop subtree-determined children, mark auto nodes."""

    def build(t, slot, parent_kind, idx):
        k = t[0]
        if k == "atom":
            return CNode("@lit" if parent_kind in LITERAL_KINDS else "@atom", slot, [], idx, t, t[2], t[3])
        if k == "ident":
            return CNode("@ident", slot, [], idx, t, t[3], t[4])
        if k == "missing":
            return CNode("@missing", slot, [], idx, t, None, None)
        kind, kids = t[1], t[4]
        if kind == "null":
            anchor, path = split_slot(slot)
            cons = f"null/{len(kids)}"
            ck = [slot_key(anchor, path + (null_index(i),)) for i in range(len(kids))]
        else:
            cons = kind
            ck = [slot_key(kind, (i,)) for i in range(len(kids))]
        out = []
        for i, c in enumerate(kids):
            if ck[i] in tables.strip:
                continue
            out.append(build(c, ck[i], kind, i))
        auto = slot != ROOT_SLOT and tables.determined.get(slot) == constructor(t, parent_kind)
        return CNode(cons, slot, out, idx, None, t[2], t[3], auto)

    return build(tree, ROOT_SLOT, None, 0)


# ── re-inflation ───────────────────────────────────────────────────────────────────────────────────


class ReinflateError(ValueError):
    pass


def child_slots(cons: str, slot: str, tables: CanonTables) -> list[str]:
    """The ORIGINAL child slot keys of a constructor node (stripped children included)."""
    if cons.startswith("null/"):
        anchor, path = split_slot(slot)
        return [slot_key(anchor, path + (null_index(i),)) for i in range(int(cons[5:]))]
    if cons == OPT_EMPTY:
        return []
    kind = cons
    a = tables.kind_arity(PAREN if kind == CDOT_PAREN else kind, slot)
    if kind == CDOT_PAREN:
        a = 3
    if a is None:
        raise ReinflateError(f"no arity for {kind} at {slot}")
    return [slot_key(kind, (i,)) for i in range(a)]


def reinflate(n: CNode, tables: CanonTables, leaf=None) -> list:
    """The positionless record of `n` with every stripped child put back. Leaves are written by
    `leaf(n)` (default: the stored record, positionless). `⟨cdot-paren⟩` is written as the
    `Term.paren` it is; a `null/0` at a marker slot, or `⟨optConfig∅⟩`, as `optConfig[null/0]`."""
    if n.is_leaf:
        return leaf(n) if leaf is not None else positionless(n.rec)
    if n.cons == OPT_EMPTY or (n.cons == "null/0" and n.slot in tables.marker_slots):
        return ["node", OPTCONFIG, [["node", "null", []]]]
    slots = child_slots(n.cons, n.slot, tables)
    it = iter(n.kids)
    kids = []
    for s in slots:
        if s in tables.strip:
            kids.append(tables.parsed_strip(s))
        else:
            try:
                kids.append(reinflate(next(it), tables, leaf))
            except StopIteration:
                raise ReinflateError(f"{n.cons} at {n.slot}: fewer kept children than slots") from None
    if next(it, None) is not None:
        raise ReinflateError(f"{n.cons} at {n.slot}: more kept children than slots")
    kind = "null" if n.cons.startswith("null/") else (PAREN if n.cons == CDOT_PAREN else base_kind(n.cons))
    return ["node", kind, kids]


def strip_positionless(t: list, tables: CanonTables) -> list:
    """`canonical` on a positionless record, back to positionless form (for `strip∘reinflate`)."""

    def pos(x):
        if x[0] == "node":
            return ["node", x[1], None, None, [pos(c) for c in x[2]]]
        if x[0] == "atom":
            return ["atom", x[1], None, None]
        if x[0] == "ident":
            return ["ident", x[1], x[2], None, None]
        return ["missing"]

    return to_positionless(canonical(rewrite(pos(t)), tables))


def to_positionless(n: CNode) -> list:
    """A canonical tree as nested lists (no stripped children; `null/k` keeps k), for comparing."""
    if n.is_leaf:
        return [n.cons] + positionless(n.rec)[1:]
    return [n.cons, n.slot, int(n.auto), [to_positionless(c) for c in n.kids]]


def identity_ok(tree: list, tables: CanonTables) -> tuple[bool, str]:
    """`reinflate(strip(rewrite(T))) == rewrite(T)` and `strip(reinflate(C)) == C` on one row."""
    rw = rewrite(tree)
    want = unmark(positionless(rw))
    try:
        c = canonical(rw, tables)
        got = reinflate(c, tables)
    except ReinflateError as e:
        return False, f"reinflate: {e}"
    if got != want:
        return False, "reinflate(strip(T)) != T"
    if strip_positionless(got, tables) != to_positionless(c):
        return False, "strip(reinflate(C)) != C"
    return True, ""
