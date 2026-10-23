"""A6's dynamic vocabulary (X-083), the data half: D1–D5, D7 and D8 on one assembled v6 example.

Phase 1 (`doc/v6-dv-design-2026-10-20.md`) built the numbering; PHASE 2's data half (rulings R13–R15)
adds what the trainer consumes: `DvSerializer.example` returns the contract of
`scmd.data.view.dv_example` (per position, per D-id, R14's coupling groups), R13's stubs are placed
in D8's order before the first entry naming them and carry their mention positions (P-5's anchor),
and the links of R15's view additions replace every name rule when the view carries them (V-1
`universe/view_links`, V-2 `examples/stmt_term_links`; V-3/V-4 arrive as ordinary proof links). On
A6's own view (`cst2k_v6dv`, dynamic locals) names are gone from the ids, so a local no link covers
is refused (`unlinked_local`; a `where` helper's `aux_unlinked`), never keyed by name. No model path
imports this module; the dump, the |D| measurement and `dvlinks` (the build's term scoping) do.

THE RULINGS IT IMPLEMENTS (the maintainer, 2026-10-20; `doc/v6-gen1-implementation-2026-10-19.md`):
- R5 (Q1): the ambient core takes dynamic ids too. A core constant is an ordinary constant here: it
  is shown as an entry (the `none` arm's presentation, `Arm("none", ())`) and numbered like any other.
- R6 (Q2 (b)): no per-id row; a D-id is a LABEL of the serialisation, derived after the fact. So the
  numbering is a pure function of the serialised example (`allocate`), and Q8's first option is this
  same function applied to a decoded example.
- R7 (Q7): |D| is measured, not chosen here; `allocate(..., capacity=)` counts `dynamic_capacity`.

WHAT D1–D8 BECOME (scmd-bench `docs/DYNAMIC-VOCABULARY.md`):
- D1: every entity occurrence (a constant, a statement or proof local) carries one id from one range;
  the kind (`term`, `hyp`, `constant`, `type`) is the entity's attribute, never the id's.
- D2: ids are dense, `0 … k−1`, in order of first occurrence over the D8 serialisation.
- D3: the first occurrence of an id is its declaration: a constant's is the head of its shown entry,
  a local's its binder. A constant named and never shown is `undeclared_constant`; one shown only
  after a use is `use_before_declaration`; a local used with no binder before it is `undeclared_local`.
- D4: one entity per id. A local's identity is its KEY (the database's binder id for a linked text,
  the binder occurrence for a term stream), never its printed name, so two sibling `h₀` binders are
  two ids and a statement binder the proof `intro`s keeps its statement id. A second binder for one
  key is `double_binder`; a constant shown twice is `duplicate_head`.
- D5: every entity the proof introduces allocates the next id at its binder, after `k_pre`. On the
  v6 base view no `where`/`let rec` helper exists (refused at build, `undeclared_word`); on A6's view
  a helper is a local of kind constant (V-4), linked by scmd-bench's sidecar or refused
  (`aux_unlinked`).
- D7: `k > capacity` is `dynamic_capacity`, never an overflow token.
- D8: shown entries first (each beginning with its head, in dependency order, ties by the per-load
  shuffle: `d8_order`), then the target, then the proof. A segment order that goes back is a bug of
  the caller and raises.

`⟨self⟩` (the target's own constant) stays a static token: the target is declared by no entry, so it
is not a D-id (proposal in the design note). Universe-level names (`u₀`) are syntax.
"""
from __future__ import annotations

import hashlib
import heapq
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Callable, Hashable, Iterable, Mapping, Sequence

#: An entity's kind, as the dump (`lc check view`) spells it; `plain` is a syntax token.
KINDS = ("term", "hyp", "constant", "type")
PLAIN = "plain"
#: The reasons an example is refused, each counted (an example can carry several).
REFUSALS = ("undeclared_constant", "use_before_declaration", "duplicate_head", "dependency_cycle",
            "undeclared_local", "double_binder", "unlinked_local", "stmt_binder_ambiguous",
            "unbound_term_variable", "geometry_refused", "dynamic_capacity", "aux_unlinked")
#: A6's local placeholder rows (`scmd.tok.cst.symbols.DYN_LOCAL_KEYS`): term, hyp, helper (kind constant)
DYN_LOCAL_KIND = {"xx": "term", "xh": "hyp", "xa": "constant"}
#: Roles whose constants are TYPE constants (`roles.INDUCTIVE`, `roles.CLASS`); every other is `constant`.
TYPE_ROLES = frozenset({4, 5})


class AllocationError(ValueError):
    """The input is not a D8 serialisation (a caller's bug, never a refusal)."""


def rank_of(label: str) -> int:
    """D8's segment rank: a shown entry 0, the target 1, the proof 2."""
    if label == "target":
        return 1
    if label == "proof":
        return 2
    if label.startswith("slot:") or label.startswith("context:"):
        return 0
    raise AllocationError(f"segment label {label!r}: 'slot:j', 'context:j', 'target' or 'proof'")


@dataclass(frozen=True)
class LocalOcc:
    """One occurrence of a local in a segment. `key` is the binder's identity within the example
    (None: the data does not say which binder, refused under `why`); `kind` is `term` or `hyp`."""

    pos: int
    key: Hashable | None
    binder: bool
    kind: str = "term"
    why: str = "unlinked_local"


@dataclass
class Segment:
    """One run of the serialisation: a shown entry (`head` its constant, the entry's first token),
    the target or the proof. `consts` maps a position to the constant standing there; `plain_self`
    positions are `⟨self⟩` (static)."""

    label: str
    n: int
    consts: Mapping[int, int] = field(default_factory=dict)
    locals: Sequence[LocalOcc] = ()
    head: int | None = None
    #: the segment's token ids (what `DvExample.tok` carries); () when the caller numbers only
    ids: Sequence[int] = ()


@dataclass
class Allocation:
    """D-ids over the concatenated serialisation (positions are global, segment after segment).

    `dyn[p]` the D-id at `p` (-1 for a syntax token or a refused occurrence); `is_decl[p]` whether `p`
    declares its entity; `decl_of[p]` the declaration's position (-1); `kind[p]` the entity kind or
    `plain`; `seg[p]` the segment index; `entity[d]`/`entity_kind[d]` per D-id; `k` the ids used and
    `k_pre` the ids declared before the proof (DV4: the proof's are exactly `k_pre … k−1`)."""

    labels: list[str]
    seg_start: list[int]
    dyn: list[int]
    is_decl: list[bool]
    decl_of: list[int]
    kind: list[str]
    seg: list[int]
    entity: list[Hashable]
    entity_kind: list[str]
    k: int
    k_pre: int
    refusals: Counter

    @property
    def refused(self) -> bool:
        return bool(self.refusals)

    @property
    def reasons(self) -> tuple[str, ...]:
        return tuple(r for r in REFUSALS if self.refusals.get(r))

    def ids_of(self, label: str) -> list[int]:
        """The D-ids at a segment's entity occurrences, in order."""
        j = self.labels.index(label)
        a = self.seg_start[j]
        b = self.seg_start[j + 1] if j + 1 < len(self.seg_start) else len(self.dyn)
        return [d for d in self.dyn[a:b] if d >= 0]


def allocate(segments: Sequence[Segment], *, kind_of: Callable[[int], str] = lambda c: "constant",
             capacity: int | None = None) -> Allocation:
    """Number one D8-serialised example (D1–D5, D7). Pure: the same segments give the same ids."""
    labels = [s.label for s in segments]
    last = -1
    for s in segments:
        r = rank_of(s.label)
        if r < last:
            raise AllocationError(f"segment {s.label!r} after a segment of rank {last} (D8: entries, target, proof)")
        last = r
        if r == 0 and s.head is None:
            raise AllocationError(f"shown entry {s.label!r} has no head")
        if r == 0 and s.consts.get(0) != s.head:
            raise AllocationError(f"shown entry {s.label!r} does not begin with its head {s.head}")
    n = sum(s.n for s in segments)
    dyn = [-1] * n
    is_decl = [False] * n
    decl_of = [-1] * n
    kind = [PLAIN] * n
    seg = [0] * n
    starts: list[int] = []
    id_of: dict[Hashable, int] = {}
    decl_pos: list[int] = []
    entity: list[Hashable] = []
    ekind: list[str] = []
    ref: Counter = Counter()
    heads_later = {s.head for s in segments if s.head is not None}
    k_pre = None
    off = 0

    def new(key: Hashable, p: int, kd: str) -> None:
        d = len(entity)
        id_of[key] = d
        entity.append(key)
        ekind.append(kd)
        decl_pos.append(p)
        dyn[p], is_decl[p], decl_of[p], kind[p] = d, True, p, kd

    def use(key: Hashable, p: int) -> None:
        d = id_of[key]
        dyn[p], decl_of[p], kind[p] = d, decl_pos[d], ekind[d]

    for si, s in enumerate(segments):
        starts.append(off)
        for p in range(off, off + s.n):
            seg[p] = si
        if s.label == "proof" and k_pre is None:
            k_pre = len(entity)
        occ: list[tuple[int, int, Any]] = [(q, 0, c) for q, c in s.consts.items()]
        occ += [(o.pos, 1, o) for o in s.locals]
        occ.sort(key=lambda t: (t[0], t[1]))
        for q, what, x in occ:
            if not 0 <= q < s.n:
                raise AllocationError(f"segment {s.label!r}: occurrence at {q} outside [0, {s.n})")
            p = off + q
            if what == 0:
                key = ("c", int(x))
                if q == 0 and s.head is not None:
                    if key in id_of:
                        ref["duplicate_head"] += 1
                        continue
                    new(key, p, kind_of(int(x)))
                elif key in id_of:
                    use(key, p)
                else:
                    heads_later_now = int(x) in heads_later
                    ref["use_before_declaration" if heads_later_now else "undeclared_constant"] += 1
            else:
                o: LocalOcc = x
                if o.key is None:
                    ref[o.why] += 1
                    continue
                key = ("l", o.key)
                if o.binder:
                    if key in id_of:
                        ref["double_binder"] += 1
                        continue
                    new(key, p, o.kind)
                elif key in id_of:
                    use(key, p)
                else:
                    ref["undeclared_local"] += 1
        off += s.n
    k = len(entity)
    if capacity is not None and k > capacity:
        ref["dynamic_capacity"] += 1
    return Allocation(labels=labels, seg_start=starts, dyn=dyn, is_decl=is_decl, decl_of=decl_of, kind=kind,
                      seg=seg, entity=entity, entity_kind=ekind, k=k, k_pre=k if k_pre is None else k_pre,
                      refusals=ref)


# ---- D8: the order of the shown entries ----------------------------------------------------------

@dataclass(frozen=True)
class Entry:
    """A shown entry before ordering: its head, the constants its statement names, its tie key (the
    per-load shuffle's position, then its place in its slot), and what the caller carries along."""

    head: int
    names: frozenset
    tie: tuple
    payload: Any = None


def d8_order(entries: Sequence[Entry]) -> tuple[list[Entry], int]:
    """The entries in D8's order: each after every entry whose head its statement names, ties broken
    by `tie` (Kahn's algorithm on a heap). A cycle is broken at its smallest tie and COUNTED (the
    second value); the caller refuses the example (`dependency_cycle`)."""
    by_head: dict[int, list[int]] = {}
    for j, e in enumerate(entries):
        by_head.setdefault(e.head, []).append(j)
    indeg = [0] * len(entries)
    out: list[list[int]] = [[] for _ in entries]
    for j, e in enumerate(entries):
        for c in e.names:
            for f in by_head.get(c, ()):
                if f != j and e.head != c:
                    out[f].append(j)
                    indeg[j] += 1
    heap = [(entries[j].tie, j) for j in range(len(entries)) if indeg[j] == 0]
    heapq.heapify(heap)
    done = [False] * len(entries)
    order: list[Entry] = []
    broken = 0
    while len(order) < len(entries):
        if not heap:
            j = min((entries[j].tie, j) for j in range(len(entries)) if not done[j])[1]
            broken += 1
            indeg[j] = 0
            heapq.heappush(heap, (entries[j].tie, j))
        _, j = heapq.heappop(heap)
        if done[j]:
            continue
        done[j] = True
        order.append(entries[j])
        for t in out[j]:
            if not done[t]:
                indeg[t] -= 1
                if indeg[t] == 0:
                    heapq.heappush(heap, (entries[t].tie, t))
    return order, broken


def place_stubs(order: Sequence[Entry], stubs: Sequence[Entry]) -> list[Entry]:
    """R13's stubs in D8's order: each immediately before the first entry of `order` whose statement
    names it, several before one entry in their own (shuffled) order, and those no entry names (the
    target's alone) after every entry. A stub names nothing, so any such placement is a dependency
    order; this one keeps a stub beside the statement that first needs it."""
    if not stubs:
        return list(order)
    rank = {e.head: r for r, e in enumerate(stubs)}
    before: dict[int, list[Entry]] = {}
    left = dict(rank)
    for j, e in enumerate(order):
        hit = [c for c in e.names if c in left]
        for c in hit:
            del left[c]
        if hit:
            before[j] = sorted((stubs[rank[c]] for c in hit), key=lambda x: rank[x.head])
    out: list[Entry] = []
    for j, e in enumerate(order):
        out += before.get(j, [])
        out.append(e)
    return out + sorted((stubs[r] for r in left.values()), key=lambda x: rank[x.head])


def to_example(ser: "Serialized", a: Allocation) -> Any:
    """`DvExample` (the contract, `scmd.data.view.dv_example`) of a served allocation."""
    from scmd.data.view import dv_example as X
    n = len(a.dyn)
    tok: list[int] = []
    for sg in ser.segments:
        tok += list(sg.ids) if len(sg.ids) == sg.n else [X.HOLE_ID] * sg.n
    rank = [X.label_rank(a.labels[a.seg[p]]) for p in range(n)]
    segments = []
    for j, lab in enumerate(a.labels):
        st = a.seg_start[j]
        segments.append((lab, st, a.seg_start[j + 1] if j + 1 < len(a.labels) else n))
    entries = []
    entry_at: dict[int, int] = {}
    for j, (lab, st, en) in enumerate(segments):
        if X.label_rank(lab) == X.RANK_ENTRY:
            entry_at[st] = len(entries)
            entries.append(X.DvEntry(lab, st, en, ser.tiers[j], a.dyn[st]))
    uses: dict[int, list[int]] = {}
    for p, d in enumerate(a.dyn):
        if d >= 0 and not a.is_decl[p]:
            uses.setdefault(d, []).append(p)
    decl = [-1] * a.k
    for p, d in enumerate(a.dyn):
        if d >= 0 and a.is_decl[p]:
            decl[d] = p
    anchors = []
    for d in range(a.k):
        dp = decl[d]
        e = entry_at.get(dp)
        if e is not None and entries[e].head_dyn == d:
            stub = entries[e].tier == "stub"
            ment = tuple(u for u in uses.get(d, ()) if rank[u] < X.RANK_PROOF) if stub else ()
            anchors.append(X.DvAnchor(d, "stub" if stub else "entry", dp, e, ment))
        else:
            anchors.append(X.DvAnchor(d, "local", dp))
    couple = []
    for d in range(a.k_pre, a.k):
        us = tuple(u for u in uses.get(d, ()) if rank[u] == X.RANK_PROOF)
        if us:
            couple.append((decl[d], us))
    ps = a.seg_start[a.labels.index("proof")] if "proof" in a.labels else n
    ent_const = [int(e[1]) if isinstance(e, tuple) and len(e) == 2 and e[0] == "c" else -1 for e in a.entity]
    diag = {k: int(v) for k, v in ser.diag.items() if isinstance(v, (int, bool))}
    return X.DvExample(i=ser.i, seed=ser.seed, epoch=ser.epoch, tok=tok, dyn=list(a.dyn),
                       is_decl=list(a.is_decl), decl_of=list(a.decl_of),
                       kind=[X.KIND_CODE[k] for k in a.kind], seg=list(a.seg), rank=rank, segments=segments,
                       entries=entries, anchors=anchors, entity_kind=list(a.entity_kind), entity_const=ent_const,
                       k=a.k, k_pre=a.k_pre, proof_spans=[(ps + x, ps + y) for x, y in ser.proof_spans],
                       couple=couple, refusals={}, diag=diag)


# ---- the tokens a stream holds (from a cst2k artifact, or given) ----------------------------------

@dataclass(frozen=True)
class DvTokens:
    """What the allocator must know of a tokenizer: which ids are locals (and their kind), and the
    term family's grammar ids. `from_keys` reads a cst2k symbol list (`x…` a local, `t%…` a term
    keyword); a test hands its own."""

    local_kind: Mapping[int, str]
    lparen: int = -10
    rparen: int = -11
    binder_forms: frozenset = frozenset()     # %pi, %lam
    let_form: int = -12
    skip_forms: frozenset = frozenset()       # %sort, %univ: no local inside
    other_forms: frozenset = frozenset()      # %mdata, %proj: one payload token, then terms
    bi: frozenset = frozenset()               # %d %i %s %c
    var: int = -13                            # %v
    shadow: int = -14                         # %^
    label: int = -15                          # %=
    backref: int = -16                        # %^=
    nat: int = -17                            # %nat
    colon: int = -18                          # %colon
    nd: frozenset = frozenset()               # %nd0 %nd1
    #: numeral id -> its digit (cst2k spells a numeral digit by digit, `n0` … `n9`)
    digit: Mapping[int, int] = field(default_factory=dict)
    #: A6's tokenizer (dynamic locals): a local id is its KIND's placeholder and carries no name, so
    #: no name rule may key it (`print_locals`/`term_locals` are refused); only links identify it
    dynamic: bool = False

    @property
    def numerals(self) -> frozenset:
        return frozenset(self.digit)

    @classmethod
    def from_keys(cls, keys: Sequence[str]) -> "DvTokens":
        ix = {k: i for i, k in enumerate(keys)}

        def g(k: str) -> int:
            return ix.get(k, -100 - len(k))
        loc = {}
        dyn = any(k in DYN_LOCAL_KIND for k in keys)
        for i, k in enumerate(keys):
            if k[:1] == "x":
                nm = k[1:]
                loc[i] = DYN_LOCAL_KIND[k] if dyn and k in DYN_LOCAL_KIND else \
                    "hyp" if nm[:1] == "h" or nm == "this" else "term"
        return cls(local_kind=loc, dynamic=dyn, lparen=g("s("), rparen=g("s)"),
                   binder_forms=frozenset({g("t%pi"), g("t%lam")}), let_form=g("t%let"),
                   skip_forms=frozenset({g("t%sort"), g("t%univ")}),
                   other_forms=frozenset({g("t%mdata"), g("t%proj")}),
                   bi=frozenset({g("t%d"), g("t%i"), g("t%s"), g("t%c")}), var=g("t%v"), shadow=g("t%^"),
                   label=g("t%="), backref=g("t%^="), nat=g("t%nat"), colon=g("t%colon"),
                   nd=frozenset({g("t%nd0"), g("t%nd1")}),
                   digit={i: int(k[1:]) for i, k in enumerate(keys) if k[:1] == "n" and k[1:].isdigit()})

    @classmethod
    def from_tokenizer(cls, tok: Any) -> "DvTokens":
        return cls.from_keys(list(tok.alphabet.keys))


def print_locals(ids: Sequence[int], tokens: DvTokens, scope: Hashable) -> list[LocalOcc]:
    """A print-family statement with NO binder links (a slot's own view): one entity per local NAME
    within the statement, declared at its first occurrence. Exact under two properties of the
    statement renamer measured on the linked print TARGETS (`doc/v6-dv-design-2026-10-20.md` §4):
    name → binder is injective within one statement, and a binder's first occurrence is its binding
    one. The view addition that removes the assumption is `universe/view_links`."""
    seen: set = set()
    out = []
    lk = tokens.local_kind
    for q, x in enumerate(ids):
        x = int(x)
        kd = lk.get(x)
        if kd is None:
            continue
        out.append(LocalOcc(q, (scope, x), x not in seen, kd))
        seen.add(x)
    return out


def linked_locals(ids: Sequence[int], links: Iterable[Sequence[int]], tokens: DvTokens, *,
                  key: Callable[[int, bool, int], tuple[Hashable | None, str]]) -> list[LocalOcc]:
    """A linked text (`[first, last, binder_idx, is_binder]` quadruples over its tokens): one
    occurrence per link at its first token, the key `key(binder_idx, is_binder, token)` (`(None, why)`
    to refuse it); a local token no link covers is `unlinked_local`."""
    lk = tokens.local_kind
    out = []
    cov = set()
    for a, b, idx, isb in links:
        a, b = int(a), int(b)
        if a >= len(ids):
            continue
        cov.update(range(a, b))
        x = int(ids[a])
        kd = lk.get(x, "term")
        k, why = key(int(idx), bool(isb), x)
        out.append(LocalOcc(a, k, bool(isb) and k is not None, kd, why))
    for q, x in enumerate(ids):
        if int(x) in lk and q not in cov:
            kd = lk[int(x)]
            out.append(LocalOcc(q, None, False, kd, "aux_unlinked" if kd == "constant" else "unlinked_local"))
    return out


def term_locals(ids: Sequence[int], tokens: DvTokens, scope: Hashable) -> tuple[list[LocalOcc], list[tuple[int, Hashable]]]:
    """A term-family stream (`scmd.data.view.term`'s S-expression): binders are STRUCTURAL
    (`( %pi <bi> name type body )`, `( %lam … )`, `( %let name type value body %ndX )`) and a use is
    `%v name [%^ k]`, the k-th enclosing binder of that name, exactly as `term.TermPrinter.parse`
    scopes it (the binder enters scope after its type; a `let`'s after its value). Returns the
    occurrences and the binders as `(token id, key)` in order. A truncated stream stops anywhere."""
    T = tokens
    lk = T.local_kind
    out: list[LocalOcc] = []
    binders: list[tuple[int, Hashable]] = []
    ctx: list[tuple[int, Hashable, str]] = []     # (name token, key, kind) in scope
    frames: list[list] = []                        # [form, n_items, pushed, binder or None]
    n = len(ids)
    q = 0
    nb = 0
    nums = T.numerals

    def item_done() -> None:
        if not frames:
            return
        fr = frames[-1]
        fr[1] += 1
        need = 1 if fr[0] == "bind" else 2 if fr[0] == "let" else None
        if need is not None and fr[1] == need and not fr[2] and fr[3] is not None:
            ctx.append(fr[3])
            fr[2] = True

    def skip_num(j: int) -> int:
        while j < n and int(ids[j]) in nums:
            j += 1
        return j

    while q < n:
        x = int(ids[q])
        if x == T.lparen:
            h = int(ids[q + 1]) if q + 1 < n else None
            if h in T.binder_forms:
                j = q + 2
                if j < n and int(ids[j]) in T.bi:
                    j += 1
                b = None
                if j < n:
                    nm = int(ids[j])
                    key = (scope, nb)
                    nb += 1
                    kd = lk.get(nm, "term")
                    b = (nm, key, kd)
                    binders.append((nm, key))
                    out.append(LocalOcc(j, key, True, kd))
                frames.append(["bind", 0, False, b])
                q = j + 1
                continue
            if h == T.let_form:
                j = q + 2
                b = None
                if j < n:
                    nm = int(ids[j])
                    key = (scope, nb)
                    nb += 1
                    kd = lk.get(nm, "term")
                    b = (nm, key, kd)
                    binders.append((nm, key))
                    out.append(LocalOcc(j, key, True, kd))
                frames.append(["let", 0, False, b])
                q = j + 1
                continue
            if h in T.skip_forms:
                depth, j = 0, q
                while j < n:
                    y = int(ids[j])
                    depth += (y == T.lparen) - (y == T.rparen)
                    j += 1
                    if depth == 0:
                        break
                q = j
                item_done()
                continue
            if h in T.other_forms:
                frames.append(["other", 0, False, None])
                q += 3
                continue
            frames.append(["app", 0, False, None])
            q += 1
            continue
        if x == T.rparen:
            if frames:
                fr = frames.pop()
                if fr[2]:
                    ctx.pop()
            q += 1
            item_done()
            continue
        if x in T.nd:
            # a let's flag closes its frame (the parser's `%nd0 )`): the `)` that follows pops it
            q += 1
            continue
        if x == T.colon:
            q += 1
            continue
        if x == T.label:
            q = skip_num(q + 1)
            continue
        if x == T.backref or x == T.nat:
            q = skip_num(q + 1)
            item_done()
            continue
        if x == T.var:
            j = q + 1
            if j >= n:
                break
            nm = int(ids[j])
            k = 0
            j2 = j + 1
            if j2 < n and int(ids[j2]) == T.shadow:
                digs = []
                j3 = j2 + 1
                while j3 < n and int(ids[j3]) in nums:
                    digs.append(int(ids[j3]))
                    j3 += 1
                k = _numeral(digs, T)
                j2 = j3
            seen = -1
            hit = None
            for b in reversed(ctx):
                if b[0] == nm:
                    seen += 1
                    if seen == k:
                        hit = b
                        break
            kd = lk.get(nm, "term")
            if hit is None:
                out.append(LocalOcc(j, None, False, kd, "unbound_term_variable"))
            else:
                out.append(LocalOcc(j, hit[1], False, hit[2]))
            q = j2
            item_done()
            continue
        # an atom: a hole, a numeral run, a payload word
        if x in nums:
            q = skip_num(q)
        else:
            q += 1
        item_done()
    seen_at = {o.pos for o in out}
    for j, y in enumerate(ids):
        if int(y) in lk and j not in seen_at:
            # a local in no binder or `%v` position: the grammar has none, so it is counted, never guessed
            out.append(LocalOcc(j, None, False, lk[int(y)], "unbound_term_variable"))
    return out, binders


def _numeral(digs: Sequence[int], T: DvTokens) -> int:
    v = 0
    for d in digs:
        v = v * 10 + int(T.digit.get(d, 0))
    return v


# ---- the dump's per-example record (`lc check view`) --------------------------------------------

def dump_record(example: str, a: Allocation, *, salt: bytes = b"") -> dict[str, Any]:
    """One line of the view dump (scmd-bench `certify/README.md`, "The view dump"): every token,
    `[id, isDecl, kind, segment, entity]`, a syntax token `[null, 0, "plain", segment, null]`. An
    entity key is an opaque per-dump hash (`salt`), never a name or a constant id (Q6)."""
    keys = [hashlib.blake2b(repr(e).encode() + b"\0" + salt, digest_size=8).hexdigest() for e in a.entity]
    occ = []
    for p, d in enumerate(a.dyn):
        lab = a.labels[a.seg[p]]
        if d < 0:
            occ.append([None, 0, PLAIN, lab, None])
        else:
            occ.append([d, int(a.is_decl[p]), a.entity_kind[d], lab, keys[d]])
    return {"example": example, "occ": occ, "entities": {keys[d]: a.entity_kind[d] for d in range(a.k)}}


# ---- one load of a v6 view, serialised in D8's order ----------------------------------------------

#: the label of each plan tier (`PlanV5e.tiers`) and of an entry the closure adds (Q5's option 2)
TIER_LABEL = {"gold": "slot", "distractor": "slot", "replacement": "slot", "context": "context",
              "closure": "context", "stub": "context"}
#: Q5 (a constant a shown statement or the target names and nothing shows): `refuse` (D3 as the
#: handoff states it), `stub` (declare it by a head-only entry: the design note's proposal),
#: `target_stub` (show what the TARGET names, depth 1, then stub the rest), `closure_stub` (show the
#: whole type cone the universe can show, then stub what it cannot)
Q5_OPTIONS = ("refuse", "stub", "target_stub", "closure_stub")


@dataclass
class Serialized:
    """One load as D8 serialises it: the segments `allocate` numbers, each entry's tier, the
    pre-allocation refusals (a dependency cycle) and the counts the measurement reads."""

    i: int
    seed: Any
    epoch: int
    segments: list[Segment]
    tiers: list[str]
    refusals: Counter
    diag: Counter
    #: the proof's tactic units, `[a, b)` over the (cut) proof, local to it
    proof_spans: list = field(default_factory=list)


def assembler_for(shard: Any, *, pool_rows: Sequence[int] | None = None, H: int = 2048,
                  k_max: int | None = None) -> Any:
    """The `none` arm's assembler (R5: the core is presented like any constant, so A6's plan is the
    `none` arm's, load for load), configured by the view's own spec, as `V5eSource.from_host` does."""
    from scmd.data.view.assemble2 import Arm, V5eAssembler
    from scmd.data.view.spec2 import ViewSpec2
    man = shard.manifest
    vspec = ViewSpec2.from_dict((man.get("view") or {}).get("spec") or {})
    tok = man.get("tokenizer") or {}
    kw = {"H": int(H)}
    if k_max is not None:
        kw["k_max"] = int(k_max)
    return V5eAssembler.from_spec(shard, Arm("none", ()), vspec, vocab_size=int(tok.get("vocab_size") or 0),
                                  self_id=int(tok.get("self_id", 8)), pool_rows=pool_rows, **kw)


class FittedCuts:
    """The geometry cut of a FITTED (encode-stage) view, expressed in its base view's symbols.

    The encode view serves `target[:lt]`, `proof[:ly]` and each slot `[:lp]` in fitted ids; the base
    view of the same rows holds the same symbols unmerged. A fitted id stands for
    `len(token_view) − (its names)` base symbols (a template's names follow it as fillers, each one
    symbol; a base id, a local row or a constant's `HOLE_ID` is one), so the base-symbol length of a
    fitted prefix is a sum, and numbering the base view cut there numbers exactly the entities the
    encode view serves. Rows are matched by constant id; a row the fitted view lacks is not served
    there (`row_refused`: `geometry_refused`), and a slot it lacks is cut at the plain lp (counted)."""

    def __init__(self, fitted: Any, token_view: Sequence[str], n_base: int, geometry: tuple[int, int, int],
                 name_char: str):
        import numpy as np
        self.f = fitted
        self.lt, self.lp, self.ly = (int(x) for x in geometry)
        blen = np.ones(len(token_view) + 1, dtype=np.int64)          # the last entry is HOLE_ID's (-1)
        for j, v in enumerate(token_view):
            if j >= n_base:
                blen[j] = len(v) - v.count(name_char)
        self._blen = blen
        self._row = {int(c): j for j, c in enumerate(fitted.const.tolist())}
        self.base_row: Mapping[int, int] | None = None
        self.missing: Counter = Counter()

    def _len(self, ids: Any, cap: int) -> int:
        import numpy as np
        a = np.asarray(ids[:cap], dtype=np.int64)
        return int(self._blen[a].sum())

    def bind(self, base: Any) -> "FittedCuts":
        """Know the BASE shard's rows (its example index -> constant id)."""
        self.base_row = {j: int(c) for j, c in enumerate(base.const.tolist())}
        return self

    def _fit_row(self, i: int) -> int | None:
        c = self.base_row[int(i)] if self.base_row is not None else None
        j = self._row.get(c) if c is not None else None
        if j is None:
            self.missing["row"] += 1
        return j

    def row_refused(self, i: int) -> str | None:
        """A row the fitted view does not hold (its build refused it, e.g. over lt / ly) is not a
        served example there: counted as `geometry_refused`, never measured at another geometry."""
        c = self.base_row[int(i)] if self.base_row is not None else None
        return None if c in self._row else "not_in_fitted_view"

    def target(self, i: int) -> int | None:
        j = self._fit_row(i)
        return self.lt if j is None else self._len(self.f.ex("target", j), self.lt)

    def proof(self, i: int) -> int | None:
        j = self._fit_row(i)
        return self.ly if j is None else self._len(self.f.ex("proof", j), self.ly)

    def slot(self, c: int) -> int | None:
        if int(c) not in self.f.u_pos:
            self.missing["slot"] += 1
            return self.lp
        return self._len(self.f.u("view", c), self.lp)


class MergeCuts:
    """The encode view's geometry computed WITHOUT the encode view: each base stream re-encoded with
    the fitted merges (`encode.merge_parts`, the encode stage's own path: a base id's view character,
    `P` at each name), so a fitted prefix's length is known exactly. As the encode spec builds
    (`refuse = true`, `proof_eos = true`), a row whose target exceeds `lt` or whose proof plus its
    `<eos>` exceeds `ly` is NOT in the encode view (`row_refused`), and its streams are not cut; a slot
    (never refused) is cut at `lp` fitted ids, expressed as the number of base symbols those ids
    cover (a served template's symbols, and the names of it that are served)."""

    def __init__(self, base: Any, fitted_tok: Any, geometry: tuple[int, int, int], *, refuse: bool = True,
                 proof_eos: bool = True):
        from scmd.tok.cst.encode import NAME_CHAR, cut_after_chars, isolated_chars
        self.s, self.tok = base, fitted_tok
        self.lt, self.lp, self.ly = (int(x) for x in geometry)
        self.refuse, self.eos = bool(refuse), int(bool(proof_eos))
        self.P = NAME_CHAR
        self._iso = frozenset(isolated_chars(fitted_tok.alphabet))
        self._cut = frozenset(cut_after_chars(fitted_tok.alphabet))
        self._slot: dict[int, int | None] = {}
        self._row: dict[int, str | None] = {}
        self.missing: Counter = Counter()

    def _parts(self, ids: Any) -> list[str]:
        from scmd.data.view.shard2 import HOLE_ID
        from scmd.tok.cst.encode import pre_tokenize
        tv = self.tok.token_view
        view = "".join(self.P if int(x) == HOLE_ID else tv[int(x)] for x in ids)
        out: list[str] = []
        for piece in pre_tokenize(view, self._iso, self._cut):
            out.extend(self.tok.merges.apply(piece))
        return out

    def fitted_len(self, ids: Any) -> int:
        return sum((t != self.P) + t.count(self.P) for t in self._parts(ids))

    def base_cut(self, ids: Any, L: int) -> int | None:
        """The base-symbol length of `ids`' first `L` fitted ids, None when nothing is cut."""
        fit = base = 0
        for t in self._parts(ids):
            n = (t != self.P) + t.count(self.P)
            if fit + n <= L:
                fit += n
                base += len(t)
                continue
            if t != self.P and fit < L:
                # the template is served and only some of its names (fillers follow it)
                base += len(t) - t.count(self.P) + min(t.count(self.P), L - fit - 1)
            return base
        return None

    def row_refused(self, i: int) -> str | None:
        if not self.refuse:
            return None
        i = int(i)
        if i not in self._row:
            why = None
            if self.fitted_len(self.s.ex("target", i)) > self.lt:
                why = "target_over_lt"
            elif self.fitted_len(self.s.ex("proof", i)) + self.eos > self.ly:
                why = "proof_over_ly"
            self._row[i] = why
        return self._row[i]

    def target(self, i: int) -> int | None:
        return None if self.refuse else self.base_cut(self.s.ex("target", i), self.lt)

    def proof(self, i: int) -> int | None:
        return None if self.refuse else self.base_cut(self.s.ex("proof", i), self.ly - self.eos)

    def slot(self, c: int) -> int | None:
        c = int(c)
        if c not in self._slot:
            self._slot[c] = self.base_cut(self.s.u("view", c), self.lp)
        return self._slot[c]


def fitted_cuts(base: Any, fitted_view: str, artifact: str) -> FittedCuts:
    """`FittedCuts` for `base` from the encode view at `fitted_view`, its tokenizer checked."""
    from scmd.data.view.shard2 import Shard2
    from scmd.data.view.spec2 import ViewSpec2
    from scmd.tok.cst.encode import NAME_CHAR
    from scmd.tok.cst.tokenizer import Cst2k
    f = Shard2(fitted_view)
    tok = Cst2k.load(artifact)
    want = (f.manifest.get("tokenizer") or {}).get("tokenizer_id")
    if tok.tokenizer_id != want:
        raise AllocationError(f"{fitted_view} was encoded with {str(want)[:16]}, {artifact} is {tok.tokenizer_id[:16]}")
    if tok.card.get("base_tokenizer_id") != (base.manifest.get("tokenizer") or {}).get("tokenizer_id"):
        raise AllocationError("the fitted tokenizer's base is not the base view's tokenizer")
    vs = ViewSpec2.from_dict((f.manifest.get("view") or {}).get("spec") or {})
    return FittedCuts(f, tok.token_view, len(tok.alphabet), (vs.lt, vs.lp, vs.ly), NAME_CHAR).bind(base)


class DvSerializer:
    """A6's serialisation of a v6 view's load: the plan (`V5eAssembler.plan`, arm `none`), each shown
    slot split into entries (its own view, then each companion, each beginning with its handle),
    the entries in D8's order, then the target and the proof, each local keyed by its binder.

    Where the binder identity comes from, stream by stream:
    - the proof: `examples/proof_links` (the database's binder ids; a proof use of a statement binder
      keeps the statement's key, D4);
    - a print target: `examples/stmt_links`, the same key space as the proof's;
    - a term target or a term-family slot segment: the S-expression's own binders (`term_locals`);
      a proof use of a term target's binder is resolved by NAME to the unique target binder of that
      name (header binders take the print's names, `term.BinderNamer.header`), else
      `stmt_binder_ambiguous`. The view addition that removes the name step is in the design note;
    - a print-family slot segment: no links in the view, so `print_locals` (one entity per name,
      first occurrence its binder), the two properties measured on the linked print targets.

    `geometry = (lt, lp, ly)` cuts each stream as the collate does (`collate_v5e`) BEFORE numbering:
    the ids are those of the example the model is served. `q5` (`Q5_OPTIONS`) is what happens to a
    constant a shown statement or the target names and no entry shows: `refuse` leaves it undeclared
    (`undeclared_constant`); the other three declare it by a stub after showing, respectively,
    nothing more, what the target names (depth 1), or the whole cone the universe can show.
    `role_of` gives the role of a constant outside the universe (for its kind, `type` or `constant`)."""

    def __init__(self, shard: Any, tokens: DvTokens, *, assembler: Any = None,
                 geometry: tuple[int, int, int] | None = None, q5: str = "refuse",
                 closure_cap: int = 4096, pool_rows: Sequence[int] | None = None,
                 role_of: Callable[[int], int | None] | None = None, cuts: Any = None):
        if q5 not in Q5_OPTIONS:
            raise AllocationError(f"q5 {q5!r}: one of {Q5_OPTIONS}")
        self.s = shard
        self.t = tokens
        self.asm = assembler if assembler is not None else assembler_for(shard, pool_rows=pool_rows)
        self.geometry = None if geometry is None else tuple(int(x) for x in geometry)
        self.q5 = q5
        self.closure_cap = int(closure_cap)
        self._role_of = role_of
        #: `FittedCuts` (or anything with `target(i)`, `proof(i)`, `slot(c)` -> a length or None):
        #: per-stream cut lengths in BASE symbols, which replace `geometry`'s when given
        self.cuts = cuts

    def kind_of(self, c: int) -> str:
        """`type` for an inductive or a class, else `constant`: the universe's role, else the
        `role_of` the caller gives (`consts.jsonl`'s), else `constant`."""
        s = self.s
        if c in s.u_pos:
            r = int(s.u_role[s.u_pos[c]])
        else:
            r = self._role_of(c) if self._role_of is not None else None
        return "type" if r in TYPE_ROLES else "constant"

    # -- one slot's entries ----------------------------------------------------------------------
    def entries_of(self, c: int, sp: int, tier: str, c_t: int, diag: Counter) -> list[Entry]:
        import numpy as np
        from scmd.data.view.shard2 import HOLE_ID
        s = self.s
        ids = np.asarray(s.u("view", c))
        holes = np.asarray(s.u("view_holes", c))
        lp = self.cuts.slot(c) if self.cuts is not None else (None if self.geometry is None else self.geometry[1])
        if lp is not None and len(ids) > lp:
            diag["slot_cut"] += 1
            ids = ids[:lp]
        hpos = np.flatnonzero(ids == HOLE_ID)
        hconst = holes[:len(hpos)]
        vl = s.u_links(c).tolist() if getattr(s, "has_view_links", False) else None
        segs = s.segments(c)
        if not segs:
            # a shard that records no segments (a pre-companion view): the whole stream is the own view
            segs = [(1, len(ids), 0, int(s.u_family[s.u_pos[c]]), c)]
        bounds = []
        for k, (a, b, _h0, fam, cc) in enumerate(segs):
            e0 = 0 if k == 0 else a - 1
            if e0 >= len(ids):
                diag["companions_cut"] += 1
                continue
            bounds.append((k, e0, a, min(b, len(ids)), int(fam), int(cc)))
        out = []
        for j, (k, e0, sa, sb, fam, cc) in enumerate(bounds):
            e1 = bounds[j + 1][1] if j + 1 < len(bounds) else len(ids)
            sel = (hpos >= e0) & (hpos < e1)
            consts = {int(q) - e0: int(x) for q, x in zip(hpos[sel], hconst[sel])}
            if consts.get(0) != cc:
                raise AllocationError(f"slot {c}: segment {k} does not begin with its handle {cc} "
                                      f"(found {consts.get(0)})")
            for q in [q for q, x in consts.items() if x == c_t]:
                del consts[q]
                diag["self_reference_slot"] += 1
            scope = ("e", sp, k)
            body = ids[sa:sb]
            if vl is not None:
                # V-1: the view's own links (binder ids unique within the segment)
                seg_l = [(a - sa, b - sa, x, y) for a, b, x, y in vl if sa <= a < sb]
                locs = linked_locals(body, seg_l, self.t, key=lambda idx, isb, nm: ((scope, idx), ""))
                diag["view_linked_segments"] += 1
            elif self.t.dynamic:
                # A6's view without V-1: a placeholder carries no name, so nothing may key it
                locs = linked_locals(body, (), self.t, key=lambda idx, isb, nm: (None, "unlinked_local"))
            elif fam == 1:
                locs, _b = term_locals(body, self.t, scope)
            else:
                locs = print_locals(body, self.t, scope)
                diag["print_slot_segments"] += 1
            locs = [LocalOcc(o.pos + sa - e0, o.key, o.binder, o.kind, o.why) for o in locs]
            names = frozenset(x for q, x in consts.items() if q > 0)
            out.append(Entry(head=cc, names=names, tie=(sp, k),
                             payload=(tier, Segment("", e1 - e0, consts, locs, head=cc,
                                                    ids=[int(x) for x in ids[e0:e1]]))))
        return out

    @staticmethod
    def dedupe(entries: list[Entry], diag: Counter) -> list[Entry]:
        """One entry per constant (D4). A constructor or equation lemma can be both a slot of the plan
        and a companion of another slot (the inductive's `%ctor`, the definition's `%eqn`): the slot's
        own entry is kept and the companion copy dropped (`duplicate_entries_dropped`); between two
        companions, the first by the shuffle's tie."""
        best: dict[int, Entry] = {}
        for e in entries:
            b = best.get(e.head)
            if b is None or (e.tie[1] == 0, ) > (b.tie[1] == 0, ) or \
                    ((e.tie[1] == 0) == (b.tie[1] == 0) and e.tie < b.tie):
                best[e.head] = e
        keep = [e for e in entries if best[e.head] is e]
        if len(keep) != len(entries):
            diag["duplicate_entries_dropped"] += len(entries) - len(keep)
        return keep

    def serialize(self, i: int, *, seed: Any = 0, epoch: int = 0) -> Serialized:
        import numpy as np
        from scmd.data.view.shard2 import HOLE_ID
        s = self.s
        diag: Counter = Counter()
        ref: Counter = Counter()
        plan = self.asm.plan(i, seed=seed, epoch=epoch)
        c_t = int(plan.const_id)
        why = getattr(self.cuts, "row_refused", lambda i: None)(i) if self.cuts is not None else None
        if why:
            # the row is not in the encode view at all (its build refuses it for length): counted
            ref["geometry_refused"] += 1
            diag["geometry_refused:" + why] += 1
        entries: list[Entry] = []
        for sp, (c, tier) in enumerate(zip(plan.slots, plan.tiers)):
            entries += self.entries_of(int(c), sp, tier, c_t, diag)
        if self.cuts is not None:
            lt, ly = self.cuts.target(i), self.cuts.proof(i)
        else:
            lt, ly = (None, None) if self.geometry is None else (self.geometry[0], self.geometry[2])
        tids = np.asarray(s.ex("target", i))
        th = np.asarray(s.ex("target_holes", i))
        if lt is not None and len(tids) > lt:
            diag["target_cut"] += 1
            tids = tids[:lt]
        tpos = np.flatnonzero(tids == HOLE_ID)
        tconst = {int(q): int(x) for q, x in zip(tpos, th[:len(tpos)])}
        if self.q5 in ("target_stub", "closure_stub"):
            self._close(entries, tconst, c_t, diag, depth=1 if self.q5 == "target_stub" else None)
        entries = self.dedupe(entries, diag)
        stubs = self._stubs(entries, tconst, i, c_t, seed, epoch, diag) if self.q5 != "refuse" else []
        order, broken = d8_order(entries)
        if broken:
            ref["dependency_cycle"] += broken
        order = place_stubs(order, stubs)
        segments: list[Segment] = []
        tiers: list[str] = []
        for j, e in enumerate(order):
            tier, sg = e.payload
            segments.append(Segment(f"{TIER_LABEL.get(tier, 'slot')}:{j}", sg.n, sg.consts, sg.locals, sg.head,
                                    ids=sg.ids))
            tiers.append(tier)
        diag["entries"] = len(order)
        diag["slots"] = len(plan.slots)
        # the target
        for q in [q for q, x in tconst.items() if x == c_t]:
            del tconst[q]
            diag["self_reference_target"] += 1
        fam = int(s.family[i])
        tbinders: list[tuple[int, Hashable]] = []
        tlinked = fam == 1 and getattr(s, "has_term_links", False)
        if tlinked:
            # V-2: the term target's links, its spine binders keyed by the database's statement ids
            tloc = linked_locals(tids, s.ex_links("stmt_term_links", i).tolist(), self.t,
                                 key=lambda idx, isb, nm: (("row", idx), ""))
        elif fam == 1 and self.t.dynamic:
            tloc = linked_locals(tids, (), self.t, key=lambda idx, isb, nm: (None, "unlinked_local"))
        elif fam == 1:
            tloc, tbinders = term_locals(tids, self.t, "tgt")
        else:
            tloc = linked_locals(tids, s.ex_links("stmt_links", i).tolist(), self.t,
                                 key=lambda idx, isb, nm: (("row", idx), ""))
        segments.append(Segment("target", len(tids), tconst, tloc, ids=[int(x) for x in tids]))
        # the proof
        pids = np.asarray(s.ex("proof", i))
        ph = np.asarray(s.ex("proof_holes", i))
        if ly is not None and len(pids) > ly:
            diag["proof_cut"] += 1
            pids = pids[:ly]
        ppos = np.flatnonzero(pids == HOLE_ID)
        pconst = {int(q): int(x) for q, x in zip(ppos, ph[:len(ppos)])}
        for q in [q for q, x in pconst.items() if x == c_t]:
            del pconst[q]
            diag["self_reference_proof"] += 1
        plinks = s.ex_links("proof_links", i).tolist()
        pbind = {int(r[2]) for r in plinks if r[3]}
        by_name: dict[int, list[Hashable]] = {}
        for nm, key in tbinders:
            by_name.setdefault(nm, []).append(key)

        def pkey(idx: int, isb: bool, nm: int) -> tuple[Hashable | None, str]:
            if isb or idx in pbind or fam == 0 or tlinked or self.t.dynamic:
                return ("row", idx), ""
            got = by_name.get(nm, [])
            if len(got) == 1:
                diag["stmt_binder_by_name"] += 1
                return got[0], ""
            if len(got) > 1:
                return None, "stmt_binder_ambiguous"
            return ("row", idx), ""
        ploc = linked_locals(pids, plinks, self.t, key=pkey)
        segments.append(Segment("proof", len(pids), pconst, ploc, ids=[int(x) for x in pids]))
        sp_ = [int(x) for x in s.ex("spans", i)]
        pspans = [(a, min(b, len(pids))) for a, b in zip(sp_[0::2], sp_[1::2]) if a < len(pids)]
        return Serialized(i=int(i), seed=seed, epoch=int(epoch), segments=segments, tiers=tiers,
                          refusals=ref, diag=diag, proof_spans=pspans)

    def _close(self, entries: list[Entry], tconst: Mapping[int, int], c_t: int, diag: Counter, *,
               depth: int | None) -> None:
        """Q5's option "show the constant": add a context entry (tier `closure`) for each constant the
        TARGET names and nothing shows (`depth = 1`), or, recursively, for every constant any shown
        statement or the target names (`depth = None`), each round in sorted order (the D8 order
        then places them), up to `closure_cap` entries. A constant with no slot view stays unshown."""
        s = self.s
        shown = {e.head for e in entries}
        named = set(tconst.values())
        if depth is None:
            for e in entries:
                named |= e.names
        sp = 1 + max([e.tie[0] for e in entries], default=-1)
        unshowable: set = set()
        rounds = 0
        while depth is None or rounds < depth:
            rounds += 1
            need = sorted(named - shown - unshowable - {c_t})
            if not need:
                break
            added = []
            for c in need:
                if c not in s.u_pos:
                    unshowable.add(c)
                    continue
                if len(entries) >= self.closure_cap:
                    diag["closure_capped"] = 1
                    break
                es = self.entries_of(c, sp, "closure", c_t, diag)
                sp += 1
                entries += es
                shown |= {e.head for e in es}
                added += es
            if diag.get("closure_capped") or not added:
                break
            named = set()
            for e in added:
                named |= e.names
        diag["closure_added"] = sum(1 for e in entries if e.payload[0] == "closure")
        diag["closure_unshowable"] = len(unshowable)

    def _stubs(self, entries: list[Entry], tconst: Mapping[int, int], i: int, c_t: int, seed: Any,
               epoch: int, diag: Counter) -> list[Entry]:
        """R13 (Q5, ruled 2026-10-20): every constant a shown statement or the target names and no entry
        shows is declared by a STUB, a one-token entry that is its head alone (no statement). Its
        anchor (P-5) pools its mentions in the shown statements and the target (`DvExample.anchors`).
        Stubs depend on nothing; `place_stubs` puts each one immediately before the first entry that
        names it (D8: dependency order), the ties among them by a per-load shuffle, and a stub only
        the target names after every entry."""
        import random
        from scmd.common.rng import derive
        shown = {e.head for e in entries}
        named = set(tconst.values())
        for e in entries:
            named |= e.names
        need = sorted(named - shown - {c_t})
        random.Random(derive("v6/dv/stubs", seed, epoch, i)).shuffle(need)
        diag["stubs"] = len(need)
        return [Entry(head=c, names=frozenset(), tie=(-1, r), payload=("stub", Segment("", 1, {0: c}, (), head=c)))
                for r, c in enumerate(need)]

    def allocate(self, i: int, *, seed: Any = 0, epoch: int = 0,
                 capacity: int | None = None) -> tuple[Serialized, Allocation]:
        ser = self.serialize(i, seed=seed, epoch=epoch)
        a = allocate(ser.segments, kind_of=self.kind_of, capacity=capacity)
        a.refusals.update(ser.refusals)
        return ser, a

    def example(self, i: int, *, seed: Any = 0, epoch: int = 0, capacity: int | None = None) -> Any:
        """The A6 example the trainer consumes (`scmd.data.view.dv_example.DvExample`), or the refused
        `Allocation` (`a.refused`: never served, counted by reason)."""
        ser, a = self.allocate(i, seed=seed, epoch=epoch, capacity=capacity)
        if a.refused:
            return a
        x = to_example(ser, a)
        # ⟨self⟩ (design note P-1: a STATIC token, not a D-id). The view stores a self-reference as a
        # hole like any reference, and `serialize` drops it from the constants (counted
        # `self_reference_*`), so the position is syntax with a HOLE id; the served token is the
        # view's `⟨self⟩` (`manifest.tokenizer.self_id`), as `V5eAssembler` writes it. Found by the
        # A6 source's first collate (WP-E3): `collate_dv` refuses a HOLE as a static id.
        sid = (getattr(self.s, "manifest", None) or {}).get("tokenizer", {}).get("self_id")
        if sid is not None:
            from scmd.data.view.dv_example import HOLE_ID as _H
            x.tok = [int(sid) if (t == _H and d < 0) else t for t, d in zip(x.tok, x.dyn)]
        return x


# ---- the dump `lc check view` reads (handoff §2) ---------------------------------------------------

def role_table(shard: Any) -> Callable[[int], int | None]:
    """Every constant's role from the view's `consts.jsonl` (streamed once, kept as an array), for
    the kind of a constant outside the universe."""
    import json

    import numpy as np
    cs, rs = [], []
    with open(shard.dir / "consts.jsonl", encoding="utf-8") as fh:
        for line in fh:
            o = json.loads(line)
            if o.get("role") is not None:
                cs.append(int(o["c"]))
                rs.append(int(o["role"]))
    arr = np.full((max(cs) + 1) if cs else 1, -1, dtype=np.int16)
    arr[np.asarray(cs, dtype=np.int64)] = np.asarray(rs, dtype=np.int16)

    def role_of(c: int) -> int | None:
        return int(arr[c]) if 0 <= c < len(arr) and arr[c] >= 0 else None
    return role_of


def tokens_for(shard: Any, artifact: str) -> DvTokens:
    """The view's tokenizer as `DvTokens`, from a cst2k artifact whose base (or fitted) id is the one
    the view was encoded with; anything else is refused."""
    from scmd.tok.cst.tokenizer import Cst2k
    want = (shard.manifest.get("tokenizer") or {}).get("tokenizer_id")
    stage = (shard.manifest.get("tokenizer") or {}).get("stage")
    if stage != "base" and not _is_dynamic(artifact):
        raise AllocationError(
            f"the view's tokenizer stage is {stage!r}: `allocate` reads BASE-symbol streams (a fitted "
            "merge can fuse `( %pi %d` with a binder's name, and a binder link then covers a template, "
            "not a name). Number the base view and cut it at the fitted view's lengths (`FittedCuts`, "
            "`tools/measure/dv_capacity.py --cut-from <encode view>`)")
    tok = Cst2k.base(artifact)
    if tok.dynamic_locals and stage != "base":
        # A6's own view: every local is a filler of its own and every link lands on it exactly, so a
        # FITTED stream numbers as its base would (no name is read)
        tok = Cst2k.load(artifact)
    if tok.tokenizer_id != want:
        raise AllocationError(f"the view was encoded with tokenizer {str(want)[:16]}, the artifact {artifact} "
                              f"is {tok.tokenizer_id[:16]} ({stage or 'fitted'})")
    return DvTokens.from_tokenizer(tok)


def _is_dynamic(artifact: str) -> bool:
    import json
    from pathlib import Path
    try:
        card = json.loads((Path(artifact) / "CARD.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return bool((card.get("rule") or {}).get("dynamic_locals"))


def write_dump(view: str, out: str, *, artifact: str, rows: int | None = 64, sample_seed: int = 0,
               seed: int = 1, epoch: int = 0, q5: str = "stub", capacity: int | None = None,
               split: Sequence[str] | None = None, tokens: DvTokens | None = None,
               log=print) -> dict[str, Any]:
    """`dump.jsonl` + `dump.json` for `lc check view` (scmd-bench `certify/README.md`, "The view
    dump"): `rows` train rows drawn uniformly (`sample_seed`; None = all), each assembled at load
    `(seed, epoch)` on the `none` arm (R5), serialised in D8's order and numbered by `allocate`. A
    refused example is not served, so it is not dumped: the manifest counts it by reason. No `mask`
    is written (the D6 closure is the noise process's, phase 2), so `lc` reads DV5 `missing`."""
    import hashlib as _h
    import json
    import random
    from pathlib import Path

    from scmd.data.view.shard2 import Shard2
    from scmd.data.view.spec2 import ViewSpec2
    from scmd.data.view.splits2 import train_rows

    s = Shard2(view)
    man = s.manifest
    vspec = ViewSpec2.from_dict((man.get("view") or {}).get("spec") or {})
    doc = json.loads((Path(view) / "splits.json").read_text(encoding="utf-8"))
    names = list(split) if split else list(doc.get("splits") or ())
    pool = train_rows(doc, s, names)
    pick = sorted(pool) if rows is None or rows >= len(pool) else sorted(random.Random(sample_seed).sample(pool, rows))
    T = tokens if tokens is not None else tokens_for(s, artifact)
    ser = DvSerializer(s, T, assembler=assembler_for(s, pool_rows=pool), geometry=(vspec.lt, vspec.lp, vspec.ly),
                       q5=q5, role_of=role_table(s))
    o = Path(out)
    o.mkdir(parents=True, exist_ok=True)
    salt = _h.sha256(f"{man['view'].get('view_id')}/{seed}/{epoch}/{sample_seed}".encode()).digest()[:16]
    ref: Counter = Counter()
    ks: list[int] = []
    n = 0
    with open(o / "dump.jsonl", "w", encoding="utf-8") as fh:
        for i in pick:
            sr, a = ser.allocate(int(i), seed=seed, epoch=epoch, capacity=capacity)
            if a.refused:
                for r in a.reasons:
                    ref[r] += 1
                continue
            fh.write(json.dumps(dump_record(f"{i}/{seed}/{epoch}", a, salt=salt), separators=(",", ":")) + "\n")
            ks.append(a.k)
            n += 1
    sha = sha256_of(o / "dump.jsonl")
    m = {"format": "scmd-dv-dump/1",
         "what": "A6's dynamic-vocabulary dump (X-083 phase 1): served examples in D8's order, numbered by "
                 "scmd.data.view.allocate; refused examples counted, not dumped",
         "view_id": man["view"].get("view_id"), "view_dir": str(view),
         "tokenizer_id": (man.get("tokenizer") or {}).get("tokenizer_id"),
         "dynamic_size": capacity, "loads": [[seed, epoch]], "arm": "none (R5: the core is dynamic)",
         "q5": q5, "geometry": {"lt": vspec.lt, "lp": vspec.lp, "ly": vspec.ly},
         "rows": {"population": "train-side in every split: " + ",".join(names), "n_population": len(pool),
                  "sample_seed": sample_seed, "n_drawn": len(pick),
                  "sha256": _h.sha256(",".join(str(int(i)) for i in pick).encode()).hexdigest()},
         "n_examples": n, "refusals": dict(sorted(ref.items())),
         "k_max_dumped": max(ks) if ks else 0,
         "batch_hashes": [], "batch_hashes_note": "no A6 trainer exists yet (phase 2); nothing ties this dump "
                                                  "to a trained batch beyond its sha256",
         "mask_note": "no noise draw is dumped: the D6 mask closure is the noise process's (phase 2), so DV5 "
                      "reads missing",
         "entity_key": "blake2b-64 of the entity's key and a per-dump salt: never a name or a constant id (Q6)",
         "dump_sha256": sha}
    (o / "dump.json").write_text(json.dumps(m, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    log(f"dv-dump: {n} examples of {len(pick)} drawn, refusals {dict(ref)}, sha256 {sha[:16]}")
    return m


def sha256_of(p: Any) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()
