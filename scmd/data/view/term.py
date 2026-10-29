"""Kernel terms as symbol streams: the term family of the v5e view (design §2, "target").

A row whose L0 print is not faithful (D10: `exact`, `alpha`, `alpha_univ`) is served as its KERNEL
statement, the statement of record (Q1). It is written here as a `dag_backref` S-expression: a port of
scmd-bench's gtok `SExpr(named=True, backref=True)` (`gtok/term.py`, `gtok/arms.py`, v5e/lean-batch
`d03d7db`), with four changes, each a named transform:

- **Names are never served** (Q2). A constant node, a universe-instantiated constant and a
  projection's structure are written as a `Hole` carrying the constant's id, never as its name. The
  view fills each hole per load with an index or a core token (design §4).
- **Canonical binder names** (Article 4). Binders are named `xᵢ` (data) and `hᵢ` (a proof). The
  header binders, which a proof refers to by name, take the names the database's canonicalisation
  gave them (`BinderNamer.header`, read off the row's print); every other binder is numbered after
  them, its x/h decided by `is_prop_approx`. A hygienic instance binder that no print names is `_`.
- **`%colon`** marks the header split: it is written before the body of the `n`-th leading `∀`, where
  `n` is the number of header binders (`after_colon` gives the rest, scmdb/5). The parser skips it.
- **Two lossy steps, counted and named**: `mdata` wrappers are dropped (the kernel ignores them;
  `strip_mdata`), and an `autoParam`'s tactic syntax argument becomes `%auto` (`drop_autoparam`):
  it is a `Lean.Syntax` tree with string literals, a program the elaborator runs, not a statement.
  Universe parameters are renamed `uᵢ` in the declaration's own order (`rename_levels`), which is
  invertible.

THE ROUND TRIP. `SExpr.parse` reads a stream back into a `Store`. A store computes the database's
two digests byte for byte (scmd-bench docs/FORMAT.md, "Digest definition"), so `parse(render(t))`
is checked against `dag/alpha.b16` directly: binder names are dropped by `alpha`, the universe
parameters are renamed back, and a term the two lossy steps did not touch must come back with the
stored alpha digest exactly (`tests/unit/test_view_term.py`, and the measure tier over the release).

Symbols beginning with `%` are structural keywords; a content symbol that would begin with `%` (or be
a parenthesis) is escaped as `%n` + symbol (gtok's rule).
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable, Sequence

TAGS = ("bvar", "sort", "const", "app", "lam", "pi", "let", "nat", "str", "mdata", "proj")
CODE = {t: i for i, t in enumerate(TAGS)}
KIDS = {3: (0, 1), 4: (2, 3), 5: (2, 3), 6: (1, 2, 3), 9: (1,), 10: (2,)}
BI = ("%d", "%i", "%s", "%c")
BI_OF = {s: i for i, s in enumerate(BI)}
KW_FORMS = {"%lam", "%pi", "%let", "%proj", "%mdata", "%sort", "%univ"}
COLON = "%colon"
AUTO = "%auto"
HIDDEN = "_"
_SUB = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


class TooLarge(Exception):
    """A term above the render budget. Counted by the caller, never silent."""


@dataclass(frozen=True)
class Hole:
    """A reference in a symbol stream: the constant `const_id` stands here (design §3)."""

    const_id: int

    def __repr__(self) -> str:
        return f"Hole({self.const_id})"


def _canonical(nm: str) -> bool:
    return nm[:1] in ("x", "h") and len(nm) > 1 and all("₀" <= c <= "₉" for c in nm[1:])


def canonical_name(hyp: bool, i: int) -> str:
    """`x₀`, `h₁₂`: Article 4's name of the `i`-th data local or hypothesis (scmd-bench `Canon.name`)."""
    return ("h" if hyp else "x") + str(i).translate(_SUB)


def universe_name(i: int) -> str:
    return "u" + str(i).translate(_SUB)


# ---- digests (docs/FORMAT.md, normative) ------------------------------------------------------

def _h(*parts: bytes) -> bytes:
    h = hashlib.blake2b(digest_size=16)
    for p in parts:
        h.update(len(p).to_bytes(4, "little") + p)
    return h.digest()


def _i8(v: int) -> bytes:
    return int(v).to_bytes(8, "little", signed=True)


def ckey(kind: str, part: Any) -> bytes:
    """One name component's key bytes (scmdb/4): kind byte, 4-byte LE length, UTF-8 or decimal."""
    b = (part if kind == "s" else str(int(part))).encode("utf-8")
    return kind.encode("ascii") + len(b).to_bytes(4, "little") + b


def is_hygienic(parts: Sequence[tuple[str, Any]]) -> bool:
    """A name with macro scopes (`inst._@.M._hyg.10`): Lean prints none of these as a binder name."""
    return any(k == "s" and p in ("_hyg", "_@") for k, p in parts)


# ---- the database's DAG -------------------------------------------------------------------------

class Names:
    """`names.jsonl` (`[parent, "s"|"n", part]`, id = line + 1), held as its raw bytes and parsed on
    demand: 4.3M names in v5e-mathlibonly, of which a view touches a small fraction."""

    def __init__(self, path: str | Path | None = None, rows: Sequence[Sequence[Any]] | None = None):
        import numpy as np
        if rows is not None:
            self._rows: list | None = [None, *[tuple(r[:3]) for r in rows]]
            self.n = len(rows)
            return
        self._rows = None
        self.blob = Path(path).read_bytes()
        idx = np.frombuffer(self.blob, dtype=np.uint8)
        nl = np.flatnonzero(idx == 10)
        self.off = np.concatenate([[0], nl + 1]).astype(np.int64)
        self.n = len(nl)
        self._cache: dict[int, tuple] = {}
        self._keys: dict[int, bytes] = {0: b""}
        self._parts: dict[int, tuple] = {0: ()}

    def row(self, i: int) -> tuple:
        if self._rows is not None:
            return self._rows[i]
        r = self._cache.get(i)
        if r is None:
            a, b = int(self.off[i - 1]), int(self.off[i])
            r = tuple(json.loads(self.blob[a:b])[:3])
            if len(self._cache) > 2_000_000:
                self._cache.clear()
            self._cache[i] = r
        return r

    def parts(self, i: int) -> tuple:
        if self._rows is not None:
            out = []
            while i:
                p, k, s = self._rows[i]
                out.append((k, s))
                i = p
            return tuple(reversed(out))
        got = self._parts.get(i)
        if got is not None:
            return got
        p, k, s = self.row(i)
        got = self.parts(p) + ((k, s),)
        if len(self._parts) > 2_000_000:
            self._parts.clear()
            self._parts[0] = ()
        self._parts[i] = got
        return got

    def key(self, i: int) -> bytes:
        return b"".join(ckey(k, p) for k, p in self.parts(i))


class Dag:
    """The `dag/` columns of a scmdb release (memmapped), its levels, literals and names."""

    def __init__(self, release: str | Path):
        import numpy as np
        d = Path(release) / "dag"
        self.path = Path(release)
        self._tag = np.memmap(d / "tag.u8", dtype=np.uint8, mode="r")
        self._f = [np.memmap(d / f"f{k}.i64", dtype=np.int64, mode="r") for k in range(5)]
        self._lvl = np.memmap(d / "lvl.i64", dtype=np.int64, mode="r") if (d / "lvl.i64").stat().st_size \
            else np.empty(0, dtype=np.int64)
        self.TAG = memoryview(self._tag)
        self.F = [memoryview(f) for f in self._f]
        self.LVL = memoryview(self._lvl)
        self.levels = [tuple(x) for x in _jsonl(self.path / "levels.jsonl")]
        self._strs: list | None = None
        self.names = Names(self.path / "names.jsonl")
        self._alpha = None
        self._merkle = None

    @property
    def strs(self) -> list:
        if self._strs is None:
            self._strs = list(_jsonl(self.path / "dag" / "strs.jsonl"))
        return self._strs

    def __len__(self) -> int:
        return len(self.TAG)

    def alpha_of(self, v: int) -> bytes:
        if self._alpha is None:
            import numpy as np
            self._alpha = memoryview(np.memmap(self.path / "dag" / "alpha.b16", dtype=np.uint8, mode="r"))
        return bytes(self._alpha[16 * v:16 * v + 16])

    def merkle_of(self, v: int) -> bytes:
        if self._merkle is None:
            import numpy as np
            self._merkle = memoryview(np.memmap(self.path / "dag" / "merkle.b16", dtype=np.uint8, mode="r"))
        return bytes(self._merkle[16 * v:16 * v + 16])


def _jsonl(p: Path):
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            yield json.loads(line)


# ---- a hash-consed store with the database's digests -------------------------------------------

class Store:
    """Hash-consed nodes; names are `int` (a database name id, keyed through `names`) or `str` (one
    component, e.g. a canonical `x₀`). With `digests`, every node carries its merkle and alpha digest
    computed as FORMAT.md defines them, so a node imported from a database has its stored digests."""

    def __init__(self, names: Names | None = None, *, digests: bool = True):
        self.names = names
        self.digests = digests
        self.nodes: list[tuple] = []
        self.index: dict = {}
        self.levels: list[tuple] = []
        self.lindex: dict = {}
        self._m: list[bytes] = []
        self._a: list[bytes] = []
        self._lh: list[bytes] = []

    def name_bytes(self, n: Any) -> bytes:
        if isinstance(n, str):
            return ckey("s", n)
        if self.names is None:
            raise ValueError("a store without a name table cannot key a database name id")
        return self.names.key(int(n))

    def level(self, node: tuple) -> int:
        i = self.lindex.get(node)
        if i is None:
            t = node[0]
            if not self.digests:
                h = b""
            elif t in ("succ", "max", "imax"):
                h = _h(t.encode(), *(self._lh[x] for x in node[1:]))
            elif t == "param":
                h = _h(b"param", self.name_bytes(node[1]))
            else:
                h = _h(t.encode())
            i = self.lindex[node] = len(self.levels)
            self.levels.append(node)
            self._lh.append(h)
        return i

    def add(self, node: tuple) -> int:
        i = self.index.get(node)
        if i is not None:
            return i
        if self.digests:
            m, a = self._digest(node)
            self._m.append(m)
            self._a.append(a)
        i = self.index[node] = len(self.nodes)
        self.nodes.append(node)
        return i

    def _digest(self, node: tuple) -> tuple[bytes, bytes]:
        t = node[0]
        c = bytes([CODE[t]])
        m, a = [c], [c]
        neg = _i8(-1)

        def kid(x):
            m.append(self._m[x])
            a.append(self._a[x])

        def raw(b, in_alpha=True):
            m.append(b)
            if in_alpha:
                a.append(b)
        if t == "bvar":
            raw(_i8(node[1])); [raw(neg) for _ in range(4)]
        elif t == "sort":
            raw(self._lh[node[1]]); [raw(neg) for _ in range(4)]
        elif t == "const":
            raw(self.name_bytes(node[1])); raw(neg); raw(neg)
            for u in node[2]:
                raw(self._lh[u])
        elif t == "app":
            kid(node[1]); kid(node[2]); [raw(neg) for _ in range(3)]
        elif t in ("lam", "pi"):
            raw(self.name_bytes(node[1]), in_alpha=False); raw(_i8(node[2])); kid(node[3]); kid(node[4])
            raw(neg)
        elif t == "let":
            raw(self.name_bytes(node[1]), in_alpha=False); kid(node[2]); kid(node[3]); kid(node[4])
            raw(_i8(node[5]))
        elif t in ("nat", "str"):
            raw(str(node[1]).encode()); [raw(neg) for _ in range(4)]
        elif t == "mdata":
            raw(str(node[1]).encode()); kid(node[2]); [raw(neg) for _ in range(3)]
        elif t == "proj":
            raw(self.name_bytes(node[1])); raw(_i8(node[2])); kid(node[3]); raw(neg); raw(neg)
        else:
            raise ValueError(f"unknown node {node!r}")
        return _h(*m), _h(*a)

    def merkle(self, i: int) -> bytes:
        return self._m[i]

    def alpha(self, i: int) -> bytes:
        return self._a[i]

    def children(self, i: int) -> tuple[int, ...]:
        n = self.nodes[i]
        t = n[0]
        if t == "app":
            return (n[1], n[2])
        if t in ("lam", "pi"):
            return (n[3], n[4])
        if t == "let":
            return (n[2], n[3], n[4])
        if t == "mdata":
            return (n[2],)
        if t == "proj":
            return (n[3],)
        return ()

    def order(self, root: int) -> list[int]:
        """Every node under `root`, children before parents (store ids are topological)."""
        seen, st = set(), [root]
        while st:
            v = st.pop()
            if v not in seen:
                seen.add(v)
                st.extend(self.children(v))
        return sorted(seen)


def import_term(dag: Dag, root: int, store: Store, memo: dict | None = None,
                lmemo: dict | None = None, *, budget: int | None = None) -> int:
    """Database node `root` (and everything under it) into `store`. Database ids are topological, so
    one sorted pass imports every child before its parent. Raises `TooLarge` past `budget` nodes."""
    memo = {} if memo is None else memo
    lmemo = {} if lmemo is None else lmemo
    TAG, F, LVL = dag.TAG, dag.F, dag.LVL
    order, seen, st = [], set(), [root]
    while st:
        v = st.pop()
        if v in seen or v in memo:
            continue
        seen.add(v)
        order.append(v)
        if budget is not None and len(order) > budget:
            raise TooLarge(f"node {root}: over {budget} distinct nodes")
        for k in KIDS.get(TAG[v], ()):
            st.append(F[k][v])

    def level(j: int) -> int:
        i = lmemo.get(j)
        if i is None:
            L = dag.levels[j]
            t = L[0]
            if t in ("succ", "max", "imax"):
                node = (t, *(level(x) for x in L[1:]))
            elif t == "param":
                node = ("param", int(L[1]))
            else:
                node = (t,)
            i = lmemo[j] = store.level(node)
        return i
    for v in sorted(order):
        t = TAG[v]
        f0, f1, f2, f3, f4 = (F[k][v] for k in range(5))
        if t == 0:
            node = ("bvar", f0)
        elif t == 1:
            node = ("sort", level(f0))
        elif t == 2:
            node = ("const", f0, tuple(level(u) for u in LVL[f1:f1 + f2]))
        elif t == 3:
            node = ("app", memo[f0], memo[f1])
        elif t in (4, 5):
            node = ("lam" if t == 4 else "pi", f0, f1, memo[f2], memo[f3])
        elif t == 6:
            node = ("let", f0, memo[f1], memo[f2], memo[f3], f4)
        elif t in (7, 8):
            node = ("nat" if t == 7 else "str", dag.strs[f0])
        elif t == 9:
            node = ("mdata", dag.strs[f0], memo[f1])
        elif t == 10:
            node = ("proj", f0, f1, memo[f2])
        else:
            raise ValueError(f"node {v}: tag {t} cannot appear in a valid database")
        memo[v] = store.add(node)
    return memo[root]


# ---- named transforms -------------------------------------------------------------------------

def _rebuild(s: Store, root: int, out: Store, node_fn: Callable, level_fn: Callable | None = None) -> int:
    """Rebuild `root` into `out`, children first; `node_fn(node, memo)` returns the new node or an
    existing id (an `int`) to substitute."""
    memo: dict[int, int] = {}
    lmemo: dict[int, int] = {}

    def lv(i: int) -> int:
        if i not in lmemo:
            n = s.levels[i]
            if level_fn is not None:
                n = level_fn(n)
            lmemo[i] = out.level((n[0], *(lv(x) for x in n[1:])) if n[0] in ("succ", "max", "imax") else n)
        return lmemo[i]
    for v in s.order(root):
        n = s.nodes[v]
        t = n[0]
        if t == "sort":
            n = ("sort", lv(n[1]))
        elif t == "const":
            n = ("const", n[1], tuple(lv(u) for u in n[2]))
        elif t == "app":
            n = ("app", memo[n[1]], memo[n[2]])
        elif t in ("lam", "pi"):
            n = (t, n[1], n[2], memo[n[3]], memo[n[4]])
        elif t == "let":
            n = ("let", n[1], memo[n[2]], memo[n[3]], memo[n[4]], n[5])
        elif t == "mdata":
            n = ("mdata", n[1], memo[n[2]])
        elif t == "proj":
            n = ("proj", n[1], n[2], memo[n[3]])
        got = node_fn(n, memo, v)
        memo[v] = got if isinstance(got, int) else out.add(got)
    return memo[root]


def strip_mdata(s: Store, root: int, out: Store | None = None) -> tuple[Store, int, int]:
    """Every `mdata` wrapper dropped (the kernel ignores them). Lossy, named. Returns the count."""
    out = out or Store(s.names, digests=s.digests)
    n = [0]

    def fn(node, memo, v):
        if node[0] == "mdata":
            n[0] += 1
            return node[2]
        return node
    return out, _rebuild(s, root, out, fn), n[0]


def drop_autoparam(s: Store, root: int, autoparam_names: Iterable[Any],
                   out: Store | None = None) -> tuple[Store, int, int]:
    """`autoParam T stx` becomes `autoParam T %auto`: the tactic's syntax tree, a `Lean.Syntax` value
    with string literals, is replaced by the nullary marker constant `%auto`. Lossy, named."""
    out = out or Store(s.names, digests=s.digests)
    names = set(autoparam_names)
    n = [0]

    def fn(node, memo, v):
        if node[0] == "app":
            f = out.nodes[node[1]]
            if f[0] == "app":
                g = out.nodes[f[1]]
                if g[0] == "const" and g[1] in names:
                    n[0] += 1
                    return ("app", node[1], out.add(("const", AUTO, ())))
        return node
    return out, _rebuild(s, root, out, fn), n[0]


def rename_levels(s: Store, root: int, mapping: dict, out: Store | None = None) -> tuple[Store, int]:
    """Universe parameters renamed by `mapping` (invertible when `mapping` is a bijection)."""
    out = out or Store(s.names, digests=s.digests)

    def lf(n):
        if n[0] == "param" and n[1] in mapping:
            return ("param", mapping[n[1]])
        return n
    return out, _rebuild(s, root, out, lambda node, memo, v: node, lf)


def leading_binders(s: Store, root: int) -> list[int]:
    """The node ids of the leading `∀` spine's binders, in order (through `mdata`)."""
    out, v = [], root
    while True:
        n = s.nodes[v]
        if n[0] == "mdata":
            v = n[2]
        elif n[0] == "pi":
            out.append(v)
            v = n[4]
        else:
            return out


# ---- is a binder a proof? (approximate, for binders no print names) ------------------------------

def is_prop_approx(s: Store, ty: int, ctx_types: Sequence[int], const_type: Callable[[Any], tuple | None]) -> bool:
    """Whether the binder type `ty` is a proposition, read without elaboration: a `∀` whose body is
    one, or an application whose head (a constant, through `const_type`, or a local, through
    `ctx_types`, innermost last) ends in `Prop` after its arguments. Anything it cannot see (a head
    that is a definition unfolding to a function into `Prop`, such as `Set α`) reads as data. Used
    only for binders whose canonical name no print records."""
    v, ctx = ty, list(ctx_types)
    for _ in range(64):
        n = s.nodes[v]
        if n[0] == "mdata":
            v = n[2]
            continue
        if n[0] == "pi":
            ctx.append(n[3])
            v = n[4]
            continue
        break
    head, args = spine(s, v)
    hn = s.nodes[head]
    if hn[0] == "const":
        got = const_type(hn[1])
        if got is None:
            return False
        ts, troot = got
        return _ends_in_prop(ts, troot, len(args))
    if hn[0] == "bvar":
        j = hn[1]
        if j >= len(ctx):
            return False
        return _ends_in_prop(s, ctx[len(ctx) - 1 - j], len(args))
    return False


def _ends_in_prop(s: Store, ty: int, n_args: int) -> bool:
    v = ty
    for _ in range(n_args):
        while s.nodes[v][0] == "mdata":
            v = s.nodes[v][2]
        if s.nodes[v][0] != "pi":
            return False
        v = s.nodes[v][4]
    while s.nodes[v][0] == "mdata":
        v = s.nodes[v][2]
    n = s.nodes[v]
    return n[0] == "sort" and s.levels[n[1]] == ("zero",)


def spine(s: Store, i: int, stop: set | frozenset = frozenset()) -> tuple[int, list[int]]:
    """Head and arguments of an application spine; descent stops at a node in `stop` (gtok)."""
    args = []
    while s.nodes[i][0] == "app" and (not args or i not in stop):
        args.append(s.nodes[i][2])
        i = s.nodes[i][1]
    return i, args[::-1]


# ---- canonical binder names ---------------------------------------------------------------------

@dataclass
class BinderNamer:
    """Names binder nodes in rendering order (pre-order). The first `len(header)` binders the caller
    marks as header binders (`take_header`) get `header`'s names; a hygienic instance binder of the
    header that no print names is `_`; every other binder is `xᵢ`/`hᵢ` numbered after the header's,
    its kind by `is_prop_approx` (counted in `n_approx`)."""

    header: list[str] = field(default_factory=list)
    nx: int = 0
    nh: int = 0
    n_approx: int = 0
    names: dict[int, str] = field(default_factory=dict)

    def __post_init__(self):
        for nm in self.header:
            if nm[:1] in ("x", "h") and nm[1:] and all("₀" <= c <= "₉" for c in nm[1:]):
                k = int(nm[1:].translate(str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")))
                if nm[0] == "x":
                    self.nx = max(self.nx, k + 1)
                else:
                    self.nh = max(self.nh, k + 1)

    def fresh(self, hyp: bool) -> str:
        if hyp:
            self.nh += 1
            return canonical_name(True, self.nh - 1)
        self.nx += 1
        return canonical_name(False, self.nx - 1)


def header_names_from_render(text: str, locals_: Sequence[Sequence[Any]]) -> list[tuple[str, bool]]:
    """The header binders' canonical names in order, read off a `stmt`/`sig` print: the locals bound
    by a top-level binder group before the header colon (`header_colon`), each group's names being
    what stands between its opening bracket and its own colon (`(x₀ x₁ : α)`, `{h₀ : p}`,
    `[x₂ : C α]`; an instance group `[C α]` binds none). A binder nested inside a header binder's
    type (`(h₁ : ∀ (x₆ : α), p)`) is not a header binder."""
    cut = header_colon(text)
    regions: list[tuple[int, int]] = []
    depth, start = 0, None
    colon_seen = False
    for i, ch in enumerate(text[:cut]):
        if ch in _OPEN:
            depth += 1
            if depth == 1:
                start, colon_seen = i, False
        elif ch in _CLOSE:
            if depth == 1 and start is not None and not colon_seen:
                start = None
            depth = max(0, depth - 1)
        elif ch == ":" and depth == 1 and start is not None and not colon_seen and text[i + 1:i + 2] != "=":
            regions.append((start + 1, i))
            colon_seen = True
    seen: dict[int, tuple[str, bool]] = {}
    order: list[int] = []
    for s, e, idx, parts, is_prop in sorted(locals_, key=lambda x: (x[0], x[1])):
        if s >= cut:
            break
        if not any(a <= s and e <= b for a, b in regions):
            continue
        if idx not in seen:
            nm = ".".join(str(p) for _, p in parts)
            seen[idx] = (nm, bool(is_prop))
            order.append(idx)
    return [seen[i] for i in order]


def header_binders_from_render(text: str, locals_: Sequence[Sequence[Any]]) -> list[str | None] | None:
    """The header's binders in order, one entry per binder, read off a print's top-level binder
    groups: each name of a named group (`(x₀ x₁ : α)` is two), and None for an instance group that
    names none (`[C α]`). None when a group's names cannot be read (a local missing from `locals_`)."""
    cut = header_colon(text)
    names_at: dict[tuple[int, int], str] = {}
    for s, e, idx, parts, is_prop in locals_:
        names_at.setdefault((int(s), int(e)), ".".join(str(p) for _, p in parts))
    out: list[str | None] = []
    depth, start, opener = 0, None, ""
    colon = None
    for i, ch in enumerate(text[:cut]):
        if ch in _OPEN:
            depth += 1
            if depth == 1:
                start, opener, colon = i, ch, None
        elif ch in _CLOSE:
            if depth == 1 and start is not None:
                if colon is None:
                    if opener != "[":
                        return None
                    out.append(None)
                else:
                    seg = text[start + 1:colon]
                    got = sorted((a, b) for (a, b) in names_at if start < a and b <= colon)
                    words = seg.split()
                    if not got or len(got) != len(words):
                        return None
                    out.extend(names_at[k] for k in got)
                start = None
            depth = max(0, depth - 1)
        elif ch == ":" and depth == 1 and start is not None and colon is None and text[i + 1:i + 2] != "=":
            colon = i
    return out


_OPEN = "([{⦃⟨⟦"
_CLOSE = ")]}⦄⟩⟧"


def header_colon(text: str) -> int:
    """The position of a print's header colon: the first `:` at bracket depth 0 that is not part of
    `:=` (a `stmt`/`sig` print is `<binders> : <type>`, and `: <type>` with no binders)."""
    depth = 0
    for i, ch in enumerate(text):
        if ch in _OPEN:
            depth += 1
        elif ch in _CLOSE:
            depth = max(0, depth - 1)
        elif ch == ":" and depth == 0 and text[i + 1:i + 2] != "=":
            return i
    return len(text)


# ---- S-expressions (gtok `SExpr`, named, with backrefs) -------------------------------------------

def _esc(s: str) -> list[str]:
    return ["%n", s] if (s.startswith("%") or s in ("(", ")") or s == "") else [s]


def _render_level(st: Store, l: int, out: list, lname: Callable[[Any], str]) -> None:
    stack = [l]
    while stack:
        n = st.levels[stack.pop()]
        t = n[0]
        if t == "zero":
            out.append("%lz")
        elif t == "succ":
            out.append("%ls")
            stack.append(n[1])
        elif t in ("max", "imax"):
            out.append("%lmax" if t == "max" else "%limax")
            stack.append(n[2])
            stack.append(n[1])
        elif t == "param":
            out.append("%lp")
            out.extend(_esc(lname(n[1])))
        else:
            raise ValueError("level mvar in a closed term")


class _Toks:
    def __init__(self, syms):
        self.s, self.i = syms, 0

    def take(self):
        if self.i >= len(self.s):
            raise ValueError("unexpected end of symbols")
        x = self.s[self.i]
        self.i += 1
        return x

    def peek(self):
        return self.s[self.i] if self.i < len(self.s) else None

    def content(self) -> str:
        x = self.take()
        return self.take() if x == "%n" else x


def _parse_level(st: Store, tk: _Toks) -> int:
    stack: list = []
    while True:
        x = tk.take()
        if x == "%lz":
            val = st.level(("zero",))
        elif x == "%lp":
            val = st.level(("param", tk.content()))
        elif x in ("%ls", "%lmax", "%limax"):
            stack.append([x, []])
            continue
        else:
            raise ValueError(f"bad level symbol {x!r}")
        while True:
            if not stack:
                return val
            top = stack[-1]
            top[1].append(val)
            need = 1 if top[0] == "%ls" else 2
            if len(top[1]) < need:
                break
            stack.pop()
            if top[0] == "%ls":
                val = st.level(("succ", top[1][0]))
            else:
                val = st.level(("max" if top[0] == "%lmax" else "imax", *top[1]))


@dataclass
class RenderStats:
    n_labels: int = 0
    n_holes: int = 0
    n_binders: int = 0


class SExpr:
    """`dag_backref` with holes: gtok's `SExpr(named=True, backref=True)`; a subterm used twice is
    defined once (`%= k`) and referred to after (`%^= k`), so a stream is linear in DISTINCT nodes."""

    name = "dag_backref_holes"

    @staticmethod
    def shared(st: Store, root: int) -> set:
        """Non-leaf nodes reached more than once from root."""
        seen, st_, indeg = set(), [root], Counter()
        while st_:
            v = st_.pop()
            if v in seen:
                continue
            seen.add(v)
            for c in st.children(v):
                indeg[c] += 1
                st_.append(c)
        return {v for v, d in indeg.items() if d > 1 and st.children(v)}

    def render(self, st: Store, root: int, *, hole_of: Callable[[Any], int],
               namer: BinderNamer | None = None, n_header: int | None = None,
               header_hidden: Callable[[int], bool] | None = None,
               level_name: Callable[[Any], str] = str,
               is_prop: Callable[[int, Sequence[int]], bool] | None = None,
               stats: RenderStats | None = None) -> list:
        """Symbols for `root`. `hole_of(name)` gives the constant id a const or projection names.
        `n_header`: the number of header binders; `%colon` is written before the body of the
        `n_header`-th leading `∀` (at the very start when 0). Header binders take `namer.header`'s
        names in order, skipping those `header_hidden(node)` says no print names (`_`)."""
        namer = namer or BinderNamer()
        stats = stats if stats is not None else RenderStats()
        shared = self.shared(st, root)
        labels: dict[int, int] = {}
        out: list = []
        spine_nodes = leading_binders(st, root)
        header_nodes = spine_nodes[:n_header] if n_header is not None else []
        header_set = set(header_nodes)
        hdr_iter = iter(namer.header)
        colon_after = header_nodes[-1] if n_header else None
        if n_header == 0:
            out.append(COLON)
        work: list = [("node", root, ())]
        while work:
            item = work.pop()
            kind = item[0]
            if kind == "sym":
                out.append(item[1])
                continue
            if kind == "syms":
                out.extend(item[1])
                continue
            _, i, ctx = item
            if i in labels:
                out += ["%^=", str(labels[i])]
                continue
            if i in shared:
                labels[i] = len(labels)
                stats.n_labels += 1
                out += ["%=", str(labels[i])]
            n = st.nodes[i]
            t = n[0]
            if t == "bvar":
                if n[1] >= len(ctx):
                    raise ValueError(f"loose bound variable {n[1]} at depth {len(ctx)}")
                name = ctx[-1 - n[1]][0]
                k = sum(1 for c in ctx[len(ctx) - n[1]:] if c[0] == name)
                out += ["%v", *_esc(name)] + (["%^", str(k)] if k else [])
            elif t == "sort":
                out += ["(", "%sort"]
                _render_level(st, n[1], out, level_name)
                out.append(")")
            elif t == "const":
                if n[1] == AUTO:
                    out.append(AUTO)
                    continue
                h = Hole(hole_of(n[1]))
                stats.n_holes += 1
                if n[2]:
                    out += ["(", "%univ", h]
                    for u in n[2]:
                        _render_level(st, u, out, level_name)
                    out.append(")")
                else:
                    out.append(h)
            elif t == "app":
                f, args = spine(st, i, shared)
                out.append("(")
                work.append(("sym", ")"))
                for a in reversed(args):
                    work.append(("node", a, ctx))
                work.append(("node", f, ctx))
            elif t in ("lam", "pi"):
                stats.n_binders += 1
                nm = namer.names.get(i)
                if nm is None:
                    if i in header_set:
                        if header_hidden is not None and header_hidden(i):
                            nm = HIDDEN
                        else:
                            nm = next(hdr_iter, None)
                            if nm is None:
                                hyp = bool(is_prop(n[3], [c[1] for c in ctx])) if is_prop else False
                                namer.n_approx += 1
                                nm = namer.fresh(hyp)
                    else:
                        hyp = bool(is_prop(n[3], [c[1] for c in ctx])) if is_prop else False
                        namer.n_approx += 1
                        nm = namer.fresh(hyp)
                    namer.names[i] = nm
                out += ["(", f"%{t}", BI[n[2]], *_esc(nm)]
                work.append(("sym", ")"))
                work.append(("node", n[4], ctx + ((nm, n[3]),)))
                if colon_after is not None and i == colon_after:
                    work.append(("sym", COLON))
                work.append(("node", n[3], ctx))
            elif t == "let":
                nm = namer.names.get(i)
                if nm is None:
                    hyp = bool(is_prop(n[2], [c[1] for c in ctx])) if is_prop else False
                    namer.n_approx += 1
                    nm = namer.names[i] = namer.fresh(hyp)
                out += ["(", "%let", *_esc(nm)]
                work.append(("syms", [f"%nd{n[5]}", ")"]))
                work.append(("node", n[4], ctx + ((nm, n[2]),)))
                work.append(("node", n[3], ctx))
                work.append(("node", n[2], ctx))
            elif t == "nat":
                out += ["%nat", str(n[1])]
            elif t == "str":
                out += ["%str", json.dumps(n[1], ensure_ascii=False)]
            elif t == "mdata":
                out += ["(", "%mdata", str(n[1])]
                work.append(("sym", ")"))
                work.append(("node", n[2], ctx))
            elif t == "proj":
                out += ["(", "%proj", Hole(hole_of(n[1])), str(n[2])]
                stats.n_holes += 1
                work.append(("sym", ")"))
                work.append(("node", n[3], ctx))
        return out

    def parse(self, syms: Sequence[Any], st: Store, *, name_of_hole: Callable[[int], Any]) -> int:
        """The term a stream encodes, into `st`; a `Hole(c)` becomes the constant `name_of_hole(c)`."""
        tk = _Toks([x for x in syms if x != COLON])
        frames: list = []          # [kind, items, ctx_pushed, label, payload, bi]
        ctx: list[str] = []
        labels: dict[int, int] = {}

        def finish(val):
            if not frames:
                return val
            fr = frames[-1]
            fr[1].append(val)
            kind = fr[0]
            if kind in ("%lam", "%pi") and len(fr[1]) == 1 and not fr[2]:
                ctx.append(fr[4])
                fr[2] = True
            if kind == "%let" and len(fr[1]) == 2 and not fr[2]:
                ctx.append(fr[4])
                fr[2] = True
            return None

        def const_of(x):
            return name_of_hole(x.const_id) if isinstance(x, Hole) else x
        while True:
            x = tk.take()
            label = None
            if x == "%=":
                label = int(tk.take())
                x = tk.take()
            val = None
            if x == "%^=":
                val = labels[int(tk.take())]
            elif x == "(":
                head = tk.peek()
                if head in KW_FORMS:
                    tk.take()
                    fr = [head, [], False, label, None, None]
                    if head in ("%lam", "%pi"):
                        fr[5] = BI_OF[tk.take()]
                        fr[4] = tk.content()
                    elif head == "%let":
                        fr[4] = tk.content()
                    elif head == "%sort":
                        lv = _parse_level(st, tk)
                        if tk.take() != ")":
                            raise ValueError("sort: expected )")
                        val = st.add(("sort", lv))
                        if label is not None:
                            labels[label] = val
                        r = finish(val)
                        if r is not None:
                            return r
                        continue
                    elif head == "%univ":
                        name = const_of(tk.take())
                        us = []
                        while tk.peek() != ")":
                            us.append(_parse_level(st, tk))
                        tk.take()
                        val = st.add(("const", name, tuple(us)))
                        if label is not None:
                            labels[label] = val
                        r = finish(val)
                        if r is not None:
                            return r
                        continue
                    elif head == "%mdata":
                        fr[4] = tk.take()
                    elif head == "%proj":
                        fr[4] = (const_of(tk.take()), int(tk.take()))
                    frames.append(fr)
                else:
                    frames.append(["app", [], False, label, None, None])
                continue
            elif x == ")":
                fr = frames.pop()
                kind, items = fr[0], fr[1]
                if kind == "app":
                    val = items[0]
                    for a in items[1:]:
                        val = st.add(("app", val, a))
                elif kind in ("%lam", "%pi"):
                    ctx.pop()
                    val = st.add((kind[1:], fr[4], fr[5], items[0], items[1]))
                elif kind == "%let":
                    raise ValueError("let: missing %nd flag")
                elif kind == "%mdata":
                    val = st.add(("mdata", fr[4], items[0]))
                elif kind == "%proj":
                    val = st.add(("proj", fr[4][0], fr[4][1], items[0]))
                label = fr[3]
            elif x in ("%nd0", "%nd1"):
                fr = frames.pop()
                if tk.take() != ")":
                    raise ValueError("let: expected ) after flag")
                ctx.pop()
                val = st.add(("let", fr[4], fr[1][0], fr[1][1], fr[1][2], int(x[3])))
                label = fr[3]
            elif x == "%v":
                name = tk.content()
                k = 0
                if tk.peek() == "%^":
                    tk.take()
                    k = int(tk.take())
                seen = -1
                for d in range(len(ctx) - 1, -1, -1):
                    if ctx[d] == name:
                        seen += 1
                        if seen == k:
                            val = st.add(("bvar", len(ctx) - 1 - d))
                            break
                else:
                    raise ValueError(f"unbound variable {name!r}")
            elif x == "%nat":
                val = st.add(("nat", tk.take()))
            elif x == "%str":
                val = st.add(("str", json.loads(tk.take())))
            elif x == AUTO:
                val = st.add(("const", AUTO, ()))
            elif isinstance(x, Hole):
                val = st.add(("const", name_of_hole(x.const_id), ()))
            else:
                name = tk.take() if x == "%n" else x
                val = st.add(("const", name, ()))
            if label is not None:
                labels[label] = val
            r = finish(val)
            if r is not None:
                return r


# ---- the term view of one constant ------------------------------------------------------------

@dataclass
class TermView:
    """A constant's type as a symbol stream, and what the named transforms did to it."""

    symbols: list
    n_mdata: int = 0
    n_autoparam: int = 0
    n_binders: int = 0
    n_approx: int = 0
    header_mismatch: bool = False
    n_nodes: int = 0


class TypeCache:
    """Constant types for `is_prop_approx`, imported once into one shared store and kept: the heads
    a binder type applies (`LT.lt`, `Membership.mem`, a class) recur across every term view."""

    def __init__(self, dag: Dag, const_type: Callable[[int], int | None], budget: int = 20_000):
        self.dag, self.const_type, self.budget = dag, const_type, budget
        self.store = Store(dag.names, digests=False)
        self._memo: dict = {}
        self._lmemo: dict = {}
        self._roots: dict = {}

    def __call__(self, name: Any):
        if name in self._roots:
            return self._roots[name]
        got = None
        if isinstance(name, int):
            root = self.const_type(name)
            if root is not None:
                try:
                    got = (self.store, import_term(self.dag, root, self.store, self._memo, self._lmemo,
                                                   budget=self.budget))
                except TooLarge:
                    got = None
        self._roots[name] = got
        return got


def term_view(dag: Dag, type_root: int, *, hole_of: Callable[[int], int],
              types: TypeCache | None = None, lparams: Sequence[int] = (),
              n_header: int | None = None, after_colon: int | None = None,
              header: Sequence[tuple[str, bool]] | None = None,
              binders: Sequence[str | None] | None = None,
              autoparam_names: Iterable[int] = (), strip: bool = True, drop_auto: bool = True,
              budget: int = 50_000) -> TermView:
    """The term family's stream for a kernel type: imported, transformed (mdata, autoParam,
    universe names), and rendered with canonical binder names and `%colon`.

    `n_header` None writes every leading binder before `%colon` (a slot: the full telescope), unless
    `after_colon` (scmdb/5: how many leading `∀`s the author wrote after the colon) says where;
    `strip`/`drop_auto` apply the two named lossy transforms (off: the stream is the kernel term);
    `binders`: the print's header binders one by one (`header_binders_from_render`); when there is
    one per kernel header binder they name them in order (an unnamed or machine-named instance is
    `_`). Else `header`: the print's header names `(name, is_prop)` (`header_names_from_render`),
    which the printed header binders take in order. When neither aligns, `header_mismatch`, and the
    names are all numbered here. `types` answers `is_prop_approx` for the other binders."""
    st = Store(dag.names, digests=False)
    root = import_term(dag, type_root, st, budget=budget)
    n_md = n_ap = 0
    if strip:
        st, root, n_md = strip_mdata(st, root)
    if drop_auto:
        st, root, n_ap = drop_autoparam(st, root, autoparam_names)
    lmap = {int(p): universe_name(i) for i, p in enumerate(lparams)}
    st4, root = rename_levels(st, root, lmap)
    spine_nodes = leading_binders(st4, root)
    if n_header is None and after_colon is not None and after_colon >= 0:
        n_header = len(spine_nodes) - int(after_colon)
    nh = len(spine_nodes) if n_header is None else max(0, min(int(n_header), len(spine_nodes)))

    def hidden(node: int) -> bool:
        n = st4.nodes[node]
        return n[2] == 3 and isinstance(n[1], int) and is_hygienic(dag.names.parts(n[1]))
    hid = [hidden(v) for v in spine_nodes[:nh]]
    mismatch = False
    names: list[str] = []
    forced: dict[int, str] = {}
    if binders is not None and len(binders) == nh:
        # one print binder per kernel header binder: an unnamed instance group, or a machine name
        # an explicit print gives a hygienic instance (`inst_scmdbₖ`, no proof can use it), is `_`
        for v, nm in zip(spine_nodes[:nh], binders):
            forced[v] = HIDDEN if (nm is None or not _canonical(nm)) else nm
    elif header is not None:
        if len(header) == hid.count(False):
            names = [nm for nm, _ in header]
        elif len(header) == nh:
            names = [nm for (nm, _), h in zip(header, hid) if not h]
        else:
            mismatch = True
    namer = BinderNamer(header=names or [nm for nm in forced.values() if nm != HIDDEN])
    namer.names.update(forced)

    def isp(ty: int, ctx_types: Sequence[int]) -> bool:
        if types is None:
            return False
        return is_prop_approx(st4, ty, ctx_types, types)
    rs = RenderStats()
    syms = SExpr().render(st4, root, hole_of=hole_of, namer=namer, n_header=nh, header_hidden=hidden,
                          level_name=lambda p: p if isinstance(p, str)
                          else ".".join(str(x) for _, x in dag.names.parts(p)), is_prop=isp, stats=rs)
    return TermView(syms, n_mdata=n_md, n_autoparam=n_ap, n_binders=rs.n_binders,
                    n_approx=namer.n_approx, header_mismatch=mismatch, n_nodes=len(st4.nodes))
