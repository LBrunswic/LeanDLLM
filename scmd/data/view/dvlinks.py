"""A6's binder links, computed while the view builds (X-083 phase 2, ruling R15: V-1, V-2, V-3, V-4).

Under A6's tokenizer (`cst2k_v6dv`) a local's name never reaches an id: every local is its kind's
placeholder row. So the binder identity of EVERY local occurrence must be resolved while the names
are still in the symbols, and written as a link `[first, last, binder_idx, is_binder]` over the
stream's ids (the shape of `examples/{proof,stmt}_links`). This module holds the pure functions the
builder calls; the allocator reads the arrays they produce and never a name.

- `symbol_links`: a TEXT's links (`[s, e, binder_idx, is_binder]` in code points: a release's
  `proof_locals`/`stmt_locals`, a render's `locals`, V-3/V-4's sidecar) onto the LOCAL symbol each
  one covers, and through `Cst2k.name_positions` onto that symbol's own id. Exact under any merges: a
  local is its template's filler, never inside a template (the char-range `link_ranges` of the v6
  base view snaps to a whole token, which under merges is the template).
- `term_links`: a TERM stream's links, structural (`allocate.term_locals`' scoping: a binder enters
  scope after its type, a `let`'s after its value, `%v x %^ k` is the k-th enclosing binder of that
  name), keyed by binder ordinal, or, for a SPINE binder (the leading `∀` telescope, header and
  after-colon, `term_spine`) whose name a statement link binds, by that link's database binder id:
  V-2, so a proof's use of a term target's binder resolves through the database's id, not its name.
"""
from __future__ import annotations

import bisect
from typing import Any, Iterable, Mapping, Sequence

LOCAL = "x"
#: the term family's binder-info keywords (`%d %i %s %c`)
BI = frozenset({"t%d", "t%i", "t%s", "t%c"})
#: binder ids V-2 gives a term target's non-spine binders: never a database id (those are >= 0)
TERM_INNER_BASE = -1_000_000
#: binder ids for V-3's anonymous `this` (-(1 + j)) and V-4's helpers (AUX_BASE - j) in a proof
AUX_BASE = -500_000


def _digits(keys: Sequence[str], q: int) -> int:
    while q < len(keys) and keys[q][:1] == "n" and keys[q][1:].isdigit():
        q += 1
    return q


def skip_item(keys: Sequence[str], q: int) -> int:
    """The index after the term item starting at `q` (a bracketed form, `%v name [%^ k]`, a numeral,
    a `%nat`/`%^=` with its digits, a labelled item `%= n item`, or one atom)."""
    n = len(keys)
    while q < n and keys[q] == "t%colon":
        q += 1
    if q >= n:
        return n
    k = keys[q]
    if k == "t%=":
        return skip_item(keys, _digits(keys, q + 1))
    if k == "s(":
        depth = 0
        while q < n:
            depth += (keys[q] == "s(") - (keys[q] == "s)")
            q += 1
            if depth == 0:
                return q
        return n
    if k == "t%v":
        q += 2
        if q < n and keys[q] == "t%^":
            q = _digits(keys, q + 1)
        return q
    if k in ("t%nat", "t%^="):
        return _digits(keys, q + 1)
    if k[:1] == "n" and k[1:].isdigit():
        return _digits(keys, q)
    return q + 1


def term_spine(keys: Sequence[str]) -> list[int]:
    """The symbol indices of a term stream's SPINE binders: the leading `( %pi [bi] name type body )`
    chain from the start (header and after-colon binders alike; `%colon` skipped)."""
    out: list[int] = []
    q, n = 0, len(keys)
    while True:
        while q < n and keys[q] == "t%colon":
            q += 1
        if q + 1 < n and keys[q] == "s(" and keys[q + 1] == "t%pi":
            j = q + 2
            if j < n and keys[j] in BI:
                j += 1
            if j >= n:
                break
            out.append(j)
            q = skip_item(keys, j + 1)
            continue
        break
    return out


def term_links(keys: Sequence[str], *, spine_ids: Mapping[str, int] | None = None,
               inner_base: int = 0) -> tuple[list[tuple[int, int, int]], dict[str, int]]:
    """`(symbol index, binder_idx, is_binder)` for every LOCAL occurrence of a term stream that its
    scoping resolves, and counts. `binder_idx` is the binder's ordinal (`inner_base - ordinal` when
    `inner_base` is nonzero), or, for a spine binder whose name `spine_ids` holds, that id. A `_`
    binder is no local and gets no link; an unbound `%v` gets none (counted `unbound`)."""
    from scmd.data.view.allocate import DvTokens, term_locals
    vocab = sorted(set(keys) | {"s(", "s)", "t%pi", "t%lam", "t%let", "t%v", "t%^", "t%colon"})
    ix = {k: i for i, k in enumerate(vocab)}
    T = DvTokens.from_keys(vocab)
    occ, _binders = term_locals([ix[k] for k in keys], T, None)
    spine = set(term_spine(keys))
    ordinal_id: dict[int, int] = {}
    cnt = {"spine_linked": 0, "spine_unlinked": 0, "inner": 0, "unbound": 0}
    for o in occ:
        if o.binder and o.key is not None and keys[o.pos][:1] == LOCAL:
            nb = o.key[1]
            nm = keys[o.pos][1:]
            if o.pos in spine and spine_ids is not None and nm in spine_ids:
                ordinal_id[nb] = int(spine_ids[nm])
                cnt["spine_linked"] += 1
            else:
                ordinal_id[nb] = (inner_base - nb) if inner_base else nb
                cnt["spine_unlinked" if o.pos in spine and spine_ids is not None else "inner"] += 1
    out = []
    for o in occ:
        if keys[o.pos][:1] != LOCAL:
            continue
        if o.key is None:
            cnt["unbound"] += 1
            continue
        out.append((o.pos, ordinal_id[o.key[1]], int(o.binder)))
    return sorted(out), cnt


def symbol_links(sym: Any, links: Iterable[Sequence[Any]]) -> tuple[list[tuple[int, int, int]], int]:
    """`(symbol index, binder_idx, is_binder)` for each text link `(s, e, binder_idx, is_binder)`: the
    first LOCAL symbol inside `[s, e)` (a width-0 link `[s, s]` matches only a width-0 symbol there,
    V-3's inserted declaration). Returns the mapped links and how many mapped to no local symbol."""
    loc = [i for i, k in enumerate(sym.keys) if k[:1] == LOCAL]
    starts = [sym.offs[i][0] for i in loc]
    out, miss = [], 0
    for s, e, idx, isb in links:
        s, e = int(s), int(e)
        j = bisect.bisect_left(starts, s)
        hit = None
        while j < len(loc) and starts[j] <= e:
            a, b = sym.offs[loc[j]]
            if b <= e and (a < b or s == e) and (s < e or a == b == s):
                hit = loc[j]
                break
            j += 1
        if hit is None:
            miss += 1
            continue
        out.append((hit, int(idx), int(bool(isb))))
    return out, miss


def quads(links: Iterable[tuple[int, int, int]], positions: Mapping[int, int], *, offset: int = 0) -> list[int]:
    """Symbol-indexed links as flattened `[first, last, binder_idx, is_binder]` over ids: each symbol
    to its id position (`Cst2k.name_positions`), plus `offset` (a segment's start in a slot stream)."""
    out: list[int] = []
    for si, idx, isb in links:
        p = positions[si] + offset
        out += [p, p + 1, int(idx), int(isb)]
    return out


def render_links(r: Mapping[str, Any]) -> list[tuple[int, int, int, int]]:
    """A render's binder links (V-1): its `locals` `[s, e, local#, parts, is_prop]`, one id per FVar
    (`local#`), the binding occurrence the one a `binder` span covers (`spans` `[s, e, kind, c, p]`), or,
    where no binder span covers any occurrence of that local, its first occurrence (the v6a release
    writes no `binder` span; the design note §4 measured first occurrence = binder on 16,989 print
    binders, and the `local#` identity, not the name, separates two binders of one name)."""
    locs = sorted((int(s), int(e), int(i)) for s, e, i, _nm, _pr in (r.get("locals") or ()))
    bspans = [(int(s), int(e)) for s, e, kind, _c, _p in (r.get("spans") or ()) if kind == "binder"]

    def in_binder(s: int, e: int) -> bool:
        return any(a <= s and e <= b for a, b in bspans)
    flagged = {(s, e): in_binder(s, e) for s, e, _i in locs}
    has_binder = {i for s, e, i in locs if flagged[(s, e)]}
    first: set[int] = set()
    out = []
    for s, e, i in locs:
        if i in has_binder:
            isb = flagged[(s, e)]
        else:
            isb = i not in first
        first.add(i)
        out.append((s, e, i, int(isb)))
    return out


def print_view_links(sym: Any, r: Mapping[str, Any]) -> tuple[list[tuple[int, int, int]], dict[str, int]]:
    """V-1 for a print view: `(symbol index, local#, is_binder)` for every LOCAL symbol of `sym` (the
    render `r`'s symbols). Each render `locals` entry lands on its symbol (`symbol_links`). A local
    symbol no entry covers (the release omits a few binding occurrences, e.g. a `dite`'s `if h₀ :`) is
    filled BY NAME only when that name has exactly one `local#` in the render (`name_filled`), else
    left uncovered (`uncovered`: the allocator refuses it). The binding occurrence is the one a `binder`
    span covers when the render writes binder spans, else each local#'s FIRST symbol."""
    got, miss = symbol_links(sym, render_links(r))
    by_sym = {si: idx for si, idx, _b in got}
    flag = {si: b for si, _i, b in got}
    names: dict[str, set] = {}
    for s0, e0, i, nm, _pr in (r.get("locals") or ()):
        names.setdefault("".join(str(p) for _k, p in nm) if not isinstance(nm, str) else nm, set()).add(int(i))
    cnt = {"unmapped": miss, "name_filled": 0, "uncovered": 0}
    for si, k in enumerate(sym.keys):
        if k[:1] != LOCAL or si in by_sym:
            continue
        ids = names.get(k[1:], set())
        if len(ids) == 1:
            by_sym[si] = next(iter(ids))
            cnt["name_filled"] += 1
        else:
            cnt["uncovered"] += 1
    has_bspans = any(kind == "binder" for _s, _e, kind, _c, _p in (r.get("spans") or ()))
    first: dict[int, int] = {}
    for si in sorted(by_sym):
        first.setdefault(by_sym[si], si)
    out = [(si, idx, int(flag.get(si, 0)) if has_bspans else int(first[idx] == si))
           for si, idx in sorted(by_sym.items())]
    return out, cnt


__all__ = ["print_view_links", "term_spine", "term_links", "symbol_links", "quads", "render_links", "skip_item",
           "TERM_INNER_BASE", "AUX_BASE"]
