"""Build the `scmd-tree/1` sidecar beside a scmd-view/2 shard (view §1.1, workload §5 row 1).

    python -m scmd.data.tree.build --view /data/scmd/shards/corpus_v5e_ml_view \
        --trees /data/scmd/data/x064/full-v2/laptop/full-stripon \
        --out /data/scmd/scratch/tree-train/sidecar --jobs 4
    # corpus v6 (R20): the dump's two directories, and the per-slice population fixture
    python -m scmd.data.tree.build --view <v6 view> --trees <dump>/out <dump>/out-heavy \
        --populations tests/fixtures/eval_populations_v6.json --dense-maps <maps> --out <sidecar>

THREE PASSES over the tree rows (one `<module>.jsonl` per module, `posSyntaxJson` trees):
1. every row (186,012): `canon.rewrite`, then per-slot constructor sets and subtree signatures →
   `canon.CanonTables` (strip / re-inflation, determined slots, arities);
2. the train-side rows (train in BOTH splits): the canonical trees' kind counts → the top-K kinds
   (D1), and each kind's category (where it stands) for the legality closure (D10);
3. every VIEW row (178,717), joined on the const id `c`: align the view's proof symbols to the tree
   row's text (`leaves.align`), encode (`leaves.RowEncoder`), flatten to a `TreeExample`, and check
   the row: `canon.identity_ok` (strip∘reinflate = id), the encode round trip (`render.to_plain`
   with the source's own spellings = the rewritten tree), the grammar contract (`vocab.expand`
   reproduces every node's children), `TreeExample.validate`, and the `Ln` cap (D8). A row that
   fails any of them is a ROOT ESCAPE (D6) with its ledger class; a view row with no tree row is one
   too (`no_tree_row`). Then legality is fitted on the train rows and checked on every row.

THE SIDECAR (`<out>/`):
    tree/nodes.off                  int64, n_examples + 1: each example's node range
    tree/cons.i32 leaf_kind.u8 leaf_val.i32 parent.i32 child.u16 slot.u16 after.i32 auto.u8
         rule.u8 tok.i32            per node, pre-order (`tok`: [first, last) in the view's proof
                                    ids, two int32 per node, -1 where a node covers no symbol;
                                    `rule`: `leaves.RULES` for a LEAF_CONST, 255 otherwise)
    tree/const.i64                  the view's `examples/const.i64`, copied and checked equal
    tree/ledger.u8                  per example: `leaves.LEDGER` index (0 = ok)
    vocab.json                      the `TreeVocab` (`vocab.save`), sha in the manifest
    manifest.json                   provenance, shas, counts, ledger, canvas statistics, checks
One offsets array serves every per-node array (they share their ragged shape); shard2's own
convention is one `.off` per array, kept here as `nodes.off`.

THE POPULATION PINS (WP-M V13-07; maintainer rulings R20 and R11, 2026-10-25). `--populations` is a
committed population fixture, and the build pins EVERY population it carries (or the subset
`--population-keys` names): each entry must be drawn on THIS view (`view_id`), and the manifest maps
each key to its `names_sha256` (`population_shas`), with one report block per population
(`report.populations`). A v5e fixture carries one (`test1000`), and a sidecar pinning exactly one
population also writes the scalar `population_sha` every pre-R20 sidecar carries (and, for
`test1000`, the report's `test1000` keys), so a v5e rebuild reads as before; a v6 fixture carries
one per slice (`eval_populations_v6.json`: mathlib, p2m, ns_euler, init, std — A4 is read per slice,
R11), and there is no scalar. A fixture without a named key, with no populations, with an entry
missing a field the pin needs, or with an entry drawn on another view is a NAMED refusal before any
pass runs, never a KeyError (`population_pins`). `TreeShard` accepts any pinned sha
(`scmd.data.tree.shard`).

SEVERAL `--trees` DIRECTORIES (the v6a dump writes `out/` and `out-heavy/`): their `<module>.jsonl`
files are one source, in one name order, so a single directory builds exactly as before; a module
file present in two directories is refused (which copy is current is not the build's to guess).
`--jobs 1` runs every pass in process (no worker pool) — the same computation, and what the unit
tier drives `main` through.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import resource
import sys
import time
from multiprocessing import Pool
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

import numpy as np

from scmd.data.tree import canon as C
from scmd.data.tree import leaves as L
from scmd.data.tree import vocab as VB
from scmd.data.tree.syntax import SEQ_KINDS
from scmd.data.tree.types import FORMAT, LEAF_CONST, TreeContractError, TreeExample

LN_CAP = 1024
FIELDS = ("cons", "leaf_kind", "leaf_val", "parent", "child", "slot", "after", "auto", "rule",
          "tok0", "tok1")
DTYPES = {"cons": "i32", "leaf_kind": "u8", "leaf_val": "i32", "parent": "i32", "child": "u16",
          "slot": "u16", "after": "i32", "auto": "u8", "rule": "u8"}
NP = {"i32": np.int32, "u8": np.uint8, "u16": np.uint16, "i64": np.int64}
CODE_FILES = ("syntax.py", "canon.py", "vocab.py", "leaves.py", "build.py", "render.py", "types.py",
              "shard.py", "assemble.py")


def code_sha() -> str:
    h = hashlib.sha256()
    d = Path(__file__).resolve().parent
    for n in CODE_FILES:
        h.update(n.encode() + b"\0" + (d / n).read_bytes())
    return h.hexdigest()


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def iter_rows(path: Path, dense: Mapping[str, Mapping] | None = None):
    """The tree rows of one dump file; under a dense map (R1: `--dense-maps`, or the worker state's
    `dense`) each row's ident leaves and proof text are renamed ORIGINAL -> DENSE first
    (`dense_row`), so every pass sees the names the view's proof is written in."""
    dense = _G.get("dense") if dense is None else dense
    with open(path, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if "c" not in r or "id" not in r:
                continue
            yield dense_row(r, dense) if dense else r


# ── R1: the tree's ident leaves through the unit's compaction map ─────────────────────────────────
#
# Maintainer ruling R1 (2026-10-20): trees are dumped on ORIGINAL text — R1 = R2 = 1.0 holds there,
# where the served text loses 31 of 1,502 rows to `Unknown identifier` — and a corpus v6a view's proof
# is SERVED text, whose locals the text stage renumbered after the build's kernel check
# (`locals_dense`). For the ~3.5% of rows the compaction changed, the view's symbols and the tree's
# text disagree on those names and `leaves.align` refuses the row (`respell_mismatch`). The map is the
# unit's own (`scmd.lean.v5e_dense.write_tree_maps`, run in the scmd-bench checkout: gate 5's
# derivation, checked against the served proof; the substitution is the compaction's own scan), and
# its FORWARD direction is applied here: every substituted token is a whole local token of the proof
# text, so each lies inside one leaf (a local `h₀` or the head of a dotted `h₀.symm`), the leaf's
# spelling is rewritten, and every byte offset after it shifts.

#: The forward-map kinds that refuse a row (`scmd.lean.v5e_dense.FORWARD_REFUSED`, restated because
#: M2 does not import M1 here; `tests/unit/test_tree_dense.py` pins the two equal).
DENSE_REFUSED = frozenset({"mismatch", "underivable", "text_mismatch", "forward_mismatch"})


def _byte_shifter(reps: Sequence[tuple[int, int, bytes]]):
    """Old byte offset -> new under sorted disjoint replacements `(A, B, new)`; `compact._shifter`'s
    rule in bytes (an offset strictly inside a replaced token is clamped into the new one)."""
    import bisect
    ends = [b for _, b, _ in reps]
    starts = [a for a, _, _ in reps]
    cum = [0]
    for a, b, new in reps:
        cum.append(cum[-1] + len(new) - (b - a))

    def f(x):
        if x is None:
            return None
        k = bisect.bisect_right(ends, x)
        y = x + cum[k]
        if k < len(reps) and starts[k] < x:
            a, _b, new = reps[k]
            y = a + cum[k] + min(x - a, len(new))
        return y
    return f


def _copy_tree(t: Any) -> Any:
    """A deep copy of a syntax tree (nested lists and dicts of scalars), ITERATIVELY. `copy.deepcopy`
    recurses once per level, and v6 trees are deeper than the interpreter's limit: the first v6b
    sidecar build (2026-10-26) died here, in pass 1, on R1's dense renaming."""
    if not isinstance(t, (list, dict)):
        return t
    root: Any = [] if isinstance(t, list) else {}
    stack = [(t, root)]
    while stack:
        src, dst = stack.pop()
        items = src.items() if isinstance(src, dict) else enumerate(src)
        for k, x in items:
            y = ([] if isinstance(x, list) else {}) if isinstance(x, (list, dict)) else x
            if isinstance(dst, dict):
                dst[k] = y
            else:
                dst.append(y)
            if y is not x:
                stack.append((x, y))
    return root


def dense_rename(r: dict, repl: Sequence[Sequence]) -> dict:
    """A NEW tree row: `repl` (`[[start, end, old, new], ...]` in code points of the row's proof text,
    `src` from the byte `proof_off`) applied to `src`, to every leaf it falls in, and to every byte
    offset in `syntax`, `refs` and `term_ranges`. Raises `leaves.Refusal("dense_map_refused")` when
    the text at a substitution is not the map's `old` (a stale map), two substitutions overlap, or one
    is not whole inside a single leaf whose spelling is its source text."""
    if not repl:
        return r
    off = int(r["proof_off"])
    sb = r["src"].encode("utf-8")
    text = sb[off:].decode("utf-8")
    reps: list[tuple[int, int, bytes]] = []
    last = -1
    for a, b, old, new in sorted((int(a), int(b), str(o), str(n)) for a, b, o, n in repl):
        if a < last or not 0 <= a < b <= len(text):
            raise L.Refusal("dense_map_refused", f"substitution {a}:{b} overlaps or leaves the proof")
        if text[a:b] != old:
            raise L.Refusal("dense_map_refused", f"text at {a}:{b} is {text[a:b]!r}, the map says {old!r}")
        A = off + len(text[:a].encode("utf-8"))
        reps.append((A, A + len(old.encode("utf-8")), new.encode("utf-8")))
        last = b
    parts, pos = [], 0
    for a, b, new in reps:
        parts += [sb[pos:a], new]
        pos = b
    nb = b"".join(parts + [sb[pos:]])
    f = _byte_shifter(reps)

    def leaf(x: list, i_s: int, names: tuple[int, ...]) -> None:
        s, e = x[i_s], x[i_s + 1]
        if s is None or e is None:
            return
        hit = [(a, b) for a, b, _ in reps if a < e and b > s]
        if hit:
            if any(a < s or b > e for a, b in hit):
                raise L.Refusal("dense_map_refused", f"a substitution straddles the leaf {x[:2]!r} at {s}:{e}")
            was = sb[s:e].decode("utf-8")
            now = nb[f(s):f(e)].decode("utf-8")
            for j in names:
                if x[j] != was:
                    raise L.Refusal("dense_map_refused", f"leaf {x[:2]!r} is not spelled as its text {was!r}")
                x[j] = now
        x[i_s], x[i_s + 1] = f(s), f(e)

    def walk(t: list) -> None:
        stack = [t]
        while stack:
            x = stack.pop()
            if x[0] == "node":
                x[2], x[3] = f(x[2]), f(x[3])
                stack.extend(x[4])
            elif x[0] == "atom":
                leaf(x, 2, (1,))
            elif x[0] == "ident":
                leaf(x, 3, (1, 2))
    out = dict(r)
    out["src"] = nb.decode("utf-8")
    if r.get("syntax") is not None:
        out["syntax"] = _copy_tree(r["syntax"])
        walk(out["syntax"])
    if r.get("refs") is not None:
        out["refs"] = [[*x[:2], f(x[2]), f(x[3]), *x[4:]] if len(x) >= 4 else list(x) for x in r["refs"]]
    if r.get("term_ranges") is not None:
        out["term_ranges"] = [[f(x[0]), f(x[1]), *x[2:]] for x in r["term_ranges"]]
    out["dense_renamed"] = len(reps)
    return out


def dense_row(r: dict, dense: Mapping[str, Mapping]) -> dict:
    """`r` under the dense map (keyed by `str(c)`): renamed, unchanged (no entry, or `identity`), or
    marked `dense_refused` (a refused kind or a refused rename — `encode_row` turns it into a root
    escape and passes 1-2 skip it, so no half-renamed tree reaches a table)."""
    e = dense.get(str(int(r["c"])))
    if e is None:
        return r
    if e.get("kind") in DENSE_REFUSED:
        return {**r, "dense_refused": f"{e.get('kind')}: {e.get('why', '')}"}
    try:
        return dense_rename(r, e.get("repl") or ())
    except L.Refusal as exc:
        return {**r, "dense_refused": str(exc)}


def load_dense_maps(path: str | Path) -> tuple[dict[str, dict], dict[str, Any]]:
    """`(by const id, summary)` from `scmd.lean.v5e_dense.write_tree_maps`'s file."""
    by: dict[str, dict] = {}
    kinds: collections.Counter = collections.Counter()
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                o = json.loads(line)
                by[str(int(o["c"]))] = {"kind": o["kind"], "repl": o.get("repl") or [], "why": o.get("why", "")}
                kinds[o["kind"]] += 1
    return by, {"path": str(path), "sha256": sha256_file(Path(path)), "n_entries": len(by),
                "n_with_substitutions": sum(1 for o in by.values() if o["repl"]), "kinds": dict(sorted(kinds.items()))}


def train_both(assignment: dict, c: int) -> bool:
    a = assignment.get(str(int(c)))
    return a is not None and all(v == "train" for v in a.values())


def test_side(assignment: dict, c: int) -> bool:
    a = assignment.get(str(int(c)))
    return a is not None and any(v != "train" for v in a.values())


# ── pass 1 ─────────────────────────────────────────────────────────────────────────────────────────


def p1_file(path: str) -> C.SlotStats:
    st = C.SlotStats()
    for r in iter_rows(Path(path)):
        st.counts["rows"] += 1
        if r.get("syntax") is None:
            st.counts["no_syntax"] += 1
            continue
        if r.get("dense_refused"):
            st.counts["dense_refused"] += 1
            continue
        st.add_tree(C.rewrite(r["syntax"], st.counts))
    return st


# ── pass 2 ─────────────────────────────────────────────────────────────────────────────────────────

_G: dict[str, Any] = {}

#: The recursion limit every pass runs under. The passes walk the syntax tree recursively (canon,
#: leaves, render, flatten), and v6's deepest trees pass Python's default 1,000 frames; this figure is
#: the one `flatten_example` already raised it to for its own walk, now set once per pass worker (and
#: in process) so no pass meets a deep tree under the default (2026-10-26, the first v6b build).
RECURSION_LIMIT = 10_000


def _init(state: dict) -> None:
    sys.setrecursionlimit(max(sys.getrecursionlimit(), RECURSION_LIMIT))
    _G.update(state)


def tree_category_evidence(rw: list, term_ranges, counts: collections.Counter,
                           cat: collections.Counter, tables: C.CanonTables) -> None:
    """Kind counts over a canonical tree (kept nodes) and where each kind stands."""
    tr = {(a, b, k) for a, b, k in (term_ranges or [])}
    c = C.canonical(rw, tables)
    stack = [(c, None)]
    while stack:
        n, parent = stack.pop()
        if not n.is_leaf and not n.cons.startswith("null/") and n.cons != C.OPT_EMPTY:
            counts[n.cons] += 1
            if (n.s, n.e, n.cons) in tr:
                cat[(n.cons, "term")] += 1
            if parent is not None and parent.cons.startswith("null/"):
                anchor, path = C.split_slot(parent.slot)
                if anchor in SEQ_KINDS and len(path) == 1 and n.idx % 2 == 0:
                    cat[(n.cons, SEQ_KINDS[anchor])] += 1
        for k in n.kids:
            stack.append((k, n))


def p2_file(path: str):
    tables, assign = _G["tables"], _G["assign"]
    counts: collections.Counter = collections.Counter()
    cat: collections.Counter = collections.Counter()
    for r in iter_rows(Path(path)):
        if r.get("syntax") is None or r.get("dense_refused") or not train_both(assign, r["c"]):
            continue
        tree_category_evidence(C.rewrite(r["syntax"]), r.get("term_ranges"), counts, cat, tables)
    return counts, cat


# ── pass 3: encode ─────────────────────────────────────────────────────────────────────────────────


def _cp_map(src_bytes: bytes, off: int):
    """byte offset (absolute in src) → code-point offset in the proof text src[off:]."""
    text = src_bytes[off:].decode("utf-8")
    pos = np.zeros(len(src_bytes) - off + 1, dtype=np.int64)
    b = 0
    for i, ch in enumerate(text):
        n = len(ch.encode("utf-8"))
        pos[b:b + n] = i
        b += n
    pos[b] = len(text)

    def cp(x):
        return int(pos[x - off]) if x >= off else 0
    return text, cp


def _ref_ends(r: dict, cp) -> dict:
    out: dict[int, set] = collections.defaultdict(set)
    off = r["proof_off"]
    for x in r.get("refs") or []:
        if x[0] != "R" or x[2] is None or x[3] is None or x[2] < off:
            continue
        out[cp(x[2])].add(cp(x[3]))
    return out


def _leaf_spans(t: list, cp, out: list) -> None:
    stack = [t]
    while stack:
        x = stack.pop()
        if x[0] == "node":
            stack.extend(x[4])
        elif x[0] == "atom" and x[2] is not None:
            out.append((cp(x[2]), cp(x[3])))
        elif x[0] == "ident" and x[3] is not None:
            out.append((cp(x[3]), cp(x[4])))


def flatten_example(root: L.ENode, vocab):
    """Pre-order flattening with `after` = the previous sibling's index for a chained child."""
    sid = VB._rt(vocab)["slot_id"]
    cid = VB._rt(vocab)["cons_id"]
    cols = {f: [] for f in FIELDS[:-2]}
    spans = []

    def visit(n, parent, child, after):
        v = len(cols["cons"])
        if n.slot not in sid:
            raise L.Refusal("missing_node", f"slot {n.slot} is not in the vocabulary")
        cols["cons"].append(cid[n.cons] if n.cons is not None else -1)
        cols["leaf_kind"].append(n.leaf_kind)
        cols["leaf_val"].append(n.leaf_val if n.cons is None else 0)
        cols["parent"].append(parent)
        cols["child"].append(child)
        cols["slot"].append(sid[n.slot])
        cols["after"].append(after)
        cols["auto"].append(int(bool(n.auto)))
        cols["rule"].append(n.rule if (n.cons is None and n.leaf_kind == LEAF_CONST) else 255)
        spans.append(n.span)
        prev = -1
        for j, k in enumerate(n.kids):
            u = visit(k, v, j, prev if k.chained else -1)
            prev = u
        return v

    sys.setrecursionlimit(max(sys.getrecursionlimit(), RECURSION_LIMIT))
    visit(root, -1, 0, -1)
    return cols, spans


def to_example(cols, i: int, const_id: int) -> TreeExample:
    return TreeExample(i=i, const_id=const_id, cons=cols["cons"], leaf_kind=cols["leaf_kind"],
                       leaf_val=cols["leaf_val"], parent=cols["parent"], child=cols["child"],
                       slot=cols["slot"], after=cols["after"],
                       auto=[bool(a) for a in cols["auto"]])


def grammar_check(ex: TreeExample, vocab) -> str | None:
    """None when `expand` reproduces every constructor node's children, else what differed."""
    kids = [[] for _ in range(ex.n_nodes)]
    for v in range(1, ex.n_nodes):
        kids[ex.parent[v]].append(v)
    for v in range(ex.n_nodes):
        c = ex.cons[v]
        if c < 0:
            continue
        try:
            spec = vocab.expand(c, ex.slot[v])
        except VB.GrammarError as e:
            return f"expand: {e}"
        got = [(ex.slot[u], ex.cons[u] if ex.auto[u] else -1, ex.after[u] != -1) for u in kids[v]]
        want = [(s.slot, s.auto, s.chained) for s in spec]
        if got != want:
            return f"node {v} {vocab.kinds[c]} at {vocab.slot_keys[ex.slot[v]]}"
        for u in kids[v]:
            if ex.auto[u] and ex.cons[u] < 0:
                return f"leaf {u} auto"
    return None


def _spell_names(vs: L.ViewSymbols, spans, text: str):
    holes = [text[a:b] for (a, b), k in zip(spans, vs.keys) if k == L.HOLE]

    def names(x, field):
        return holes[x]
    return names


def _reinflate_marked(n: C.CNode, tables: C.CanonTables, leaf, esc: dict) -> list:
    if id(n) in esc or n.is_leaf:
        return leaf(n)
    if n.cons == C.OPT_EMPTY or (n.cons == "null/0" and n.slot in tables.marker_slots):
        return ["node", C.OPTCONFIG, [["node", "null", []]]]
    slots = C.child_slots(n.cons, n.slot, tables)
    it = iter(n.kids)
    kids = []
    for s in slots:
        kids.append(tables.parsed_strip(s) if s in tables.strip else _reinflate_marked(next(it), tables, leaf, esc))
    kind = "null" if n.cons.startswith("null/") else (C.PAREN if n.cons == C.CDOT_PAREN else C.base_kind(n.cons))
    return ["node", kind, kids]


def _norm(t: list) -> list:
    """Comparison form: identifiers by spelling, escapes by text, a literal kind holding a resolved
    identifier as that identifier (render's D5 rule)."""
    if t[0] == "node":
        kids = [_norm(c) for c in t[2]]
        from scmd.data.tree.syntax import LITERAL_KINDS
        if t[1] in LITERAL_KINDS and len(kids) == 1 and kids[0][0] in ("ident", "atom"):
            return ["ident", kids[0][1]]
        return ["node", t[1], kids]
    if t[0] == "ident":
        return ["ident", t[1]]
    if t[0] == "escape":
        return ["escape", t[2]]
    return list(t)


def encode_row(r: dict, ids, tok, vocab, tables: C.CanonTables, kinds: frozenset, ln_cap: int,
               check: bool = True):
    """One view row's tree: `(ENode root, cols, spans, ledger class, stats)`. Raises `L.Refusal`."""
    from scmd.data.tree.render import to_plain
    if r.get("syntax") is None:
        raise L.Refusal("no_syntax")
    if r.get("dense_refused"):
        raise L.Refusal("dense_map_refused", str(r["dense_refused"]))
    tree = r["syntax"]
    ok, why = C.identity_ok(tree, tables)
    if not ok:
        raise L.Refusal("variable_arity" if "no arity" in why else "reinflate_not_identity", why)
    src_b = r["src"].encode("utf-8")
    text, cp = _cp_map(src_b, r["proof_off"])
    vs = L.view_symbols(ids, tok)
    spans = L.align(vs, text, _ref_ends(r, cp))
    rw = C.rewrite(tree)
    c = C.canonical(rw, tables)
    all_leaves: list = []
    _leaf_spans(tree, cp, all_leaves)
    enc = L.RowEncoder(tok, kinds)
    esc: dict = {}
    orig_escape = enc._escape

    def escape_spy(n, slot, span):
        e = orig_escape(n, slot, span)
        esc[id(n)] = e.span
        return e
    enc._escape = escape_spy
    root = enc.encode(c, vs, spans, cp, all_leaves)
    cols, nspans = flatten_example(root, vocab)
    if len(cols["cons"]) > ln_cap:
        raise L.Refusal("canvas_over_cap", str(len(cols["cons"])))
    ex = to_example(cols, -1, int(r["c"]))
    try:
        ex.validate()
    except TreeContractError as e:
        raise L.Refusal("reinflate_not_identity", f"validate: {e}") from None
    if check:
        g = grammar_check(ex, vocab)
        if g is not None:
            raise L.Refusal("reinflate_not_identity", f"grammar: {g}")
        got = _norm(to_plain(ex, vocab, tok=tok, names=_spell_names(vs, spans, text)))
        want = _norm(_reinflate_marked(c, tables, lambda n: (
            ["escape", None, text[esc[id(n)][0]:esc[id(n)][1]]] if id(n) in esc else
            (["atom", n.rec[1]] if n.rec[0] == "atom" else ["ident", n.rec[1], n.rec[1]])), esc))
        if got != want:
            raise L.Refusal("reinflate_not_identity", "encode round trip")
    stats = dict(enc.counts)
    return root, cols, nspans, vs, spans, stats


def _tok_cols(nspans, vs, spans):
    from scmd.data.view.build2 import token_ranges
    offs = L.token_offsets(vs, spans)
    t0, t1 = [], []
    for sp in nspans:
        if sp is None or not offs:
            t0.append(-1)
            t1.append(-1)
            continue
        rr = token_ranges(offs, [sp])
        if rr:
            t0.append(rr[0][0])
            t1.append(rr[0][1])
        else:
            t0.append(-1)
            t1.append(-1)
    return t0, t1


def _pack(cols, t0, t1) -> np.ndarray:
    return np.stack([np.asarray(cols[f], dtype=np.int64) for f in FIELDS[:-2]]
                    + [np.asarray(t0, dtype=np.int64), np.asarray(t1, dtype=np.int64)], axis=1)


def encode_or_escape(r, i, ids, tok, vocab, tables, kinds, ln_cap):
    """`(packed arrays, ledger class, stats, detail)` for one view row; a refusal is a root escape."""
    cls, detail, stats = "ok", "", {}
    try:
        _root, cols, nspans, vs, spans, stats = encode_row(r, ids, tok, vocab, tables, kinds, ln_cap)
        t0, t1 = _tok_cols(nspans, vs, spans)
    except L.Refusal as e:
        cls, detail = e.cls, e.detail
    if cls != "ok":
        cols, t0, t1 = root_escape_cols(ids, tok, vocab)
        stats = {}
    return _pack(cols, t0, t1), cls, stats, detail


def root_escape_cols(ids, tok, vocab):
    """A root escape's arrays (D6). Its leaves ARE the view's ids in order, so leaf k covers view
    token `[k, k + 1)` and each chunk node the range of its leaves."""
    cols, _ = flatten_example(L.root_escape(ids, tok), vocab)
    n = len(cols["cons"])
    t0, t1 = [-1] * n, [-1] * n
    k = 0
    for v in range(n):
        if cols["cons"][v] < 0:
            t0[v], t1[v] = k, k + 1
            k += 1
    for v in range(n - 1, 0, -1):
        p = cols["parent"][v]
        if t0[v] >= 0:
            t0[p] = t0[v] if t0[p] < 0 else min(t0[p], t0[v])
            t1[p] = max(t1[p], t1[v])
    return cols, t0, t1


def view_tokenizer(sh, artifact: str | None = None):
    """The cst2k the view was encoded with, refused unless its `tokenizer_id` is the view's. The view
    manifest names an artifact DIRECTORY (another checkout's, for corpus_v5e_ml_view); `artifact`
    overrides it, and when neither is readable the repository's own `scmd/tok/artifacts/cst2k` is
    tried — the id check, not the path, is what makes it the same tokenizer."""
    from scmd.tok.cst.tokenizer import DEFAULT_DIR, Cst2k
    want = sh.manifest["tokenizer"]["tokenizer_id"]
    tried = []
    for d in ([artifact] if artifact else []) + [sh.manifest["tokenizer"].get("artifact"), str(DEFAULT_DIR)]:
        if not d:
            continue
        try:
            tok = Cst2k.load(d)
        except (FileNotFoundError, ValueError) as e:
            tried.append(f"{d}: {e}")
            continue
        if tok.tokenizer_id == want:
            return tok
        tried.append(f"{d}: tokenizer_id {tok.tokenizer_id[:16]}")
    raise SystemExit(f"no cst2k artifact with the view's tokenizer_id {want[:16]}: {tried}")


def p3_file(path: str):
    from scmd.data.view.shard2 import Shard2
    g = _G
    if "shard" not in g:
        g["shard"] = Shard2(g["view"])
        g["tok"] = view_tokenizer(g["shard"], g.get("tokenizer"))
    sh, tok = g["shard"], g["tok"]
    vocab, tables, kinds, c2i = g["vocab"], g["tables"], g["kinds"], g["c2i"]
    out = []
    obs_cons: collections.Counter = collections.Counter()
    obs_leaf: collections.Counter = collections.Counter()
    for r in iter_rows(Path(path)):
        i = c2i.get(int(r["c"]))
        if i is None:
            continue
        ids = np.asarray(sh.ex("proof", i))
        packed, cls, stats, detail = encode_or_escape(r, i, ids, tok, vocab, tables, kinds, g["ln_cap"])
        if g["train"][i]:
            observe(packed, obs_cons, obs_leaf)
        out.append((i, packed, cls, stats, detail[:200]))
    return out, obs_cons, obs_leaf


# ── the driver ─────────────────────────────────────────────────────────────────────────────────────


def pct(xs, qs=(0.5, 0.9, 0.99, 0.999)):
    a = np.asarray(xs)
    if not len(a):
        return {}
    d = {f"p{int(q * 1000) / 10:g}".replace(".0", ""): float(np.quantile(a, q, method="lower")) for q in qs}
    d.update({"max": int(a.max()), "mean": round(float(a.mean()), 4), "n": int(len(a))})
    return d


def leaf_tables(st: C.SlotStats) -> tuple[dict, list]:
    atoms = collections.defaultdict(set)
    idents = set()
    for s, c in st.cons.items():
        for x in c:
            if x.startswith("atom:") and x != "atom:<lit>":
                atoms[s].add(x[5:])
            elif x == "ident":
                idents.add(s)
    return {s: sorted(v) for s, v in sorted(atoms.items())}, sorted(idents)


def slot_categories(st: C.SlotStats, kind_cat) -> dict:
    """Each slot's majority category over the kinds the corpus shows there (an escape is re-parsed
    in it, `render.ESCAPE_KIND`)."""
    out = {}
    for s, c in st.cons.items():
        cats = collections.Counter()
        for x, n in c.items():
            if kind_cat.get(x):
                cats[kind_cat[x]] += n
        if cats:
            out[s] = min(cats.items(), key=lambda kv: (-kv[1], kv[0]))[0]   # ties by name, not merge order
    return out


def kind_categories(kcount: Mapping[str, int], catev: Mapping[tuple, int]) -> dict:
    """Each kind's positional category: the majority of its `term`/`tactic`/`conv` evidence."""
    out: dict[str, str | None] = {}
    for k in kcount:
        ev = {c: catev.get((k, c), 0) for c in VB.CATEGORIES if catev.get((k, c), 0)}
        out[k] = max(sorted(ev), key=lambda c: ev[c]) if ev else None
    return out


def provisional_vocab(st: C.SlotStats, tables: C.CanonTables, kcount: Mapping[str, int],
                      kind_cat: Mapping[str, str | None], k: int):
    """The top-K kinds, the slot table and a vocabulary with no legality yet — all `expand`,
    `flatten_example` and `render` need — for pass 3."""
    kinds = VB.rank_kinds(kcount, k)
    slot_keys = VB.all_slot_keys(st.cons)
    atoms_at, ident_slots = leaf_tables(st)
    grammar_extra = {"leaf_atoms": atoms_at, "leaf_ident_slots": ident_slots,
                     "slot_category": slot_categories(st, kind_cat),
                     "kind_category": {x: kind_cat.get(x) for x in kinds}}
    v = VB.make_vocab(kinds, tables, slot_keys, [()] * len(slot_keys), [()] * len(slot_keys),
                      grammar_extra, {})
    return kinds, slot_keys, grammar_extra, v


def observe(packed: np.ndarray, obs_cons: collections.Counter, obs_leaf: collections.Counter) -> None:
    """Add one TRAIN tree's (slot, constructor) and (slot, leaf kind) pairs."""
    for c, lk, s in zip(packed[:, 0].tolist(), packed[:, 1].tolist(), packed[:, 5].tolist()):
        if c >= 0:
            obs_cons[(s, c)] += 1
        else:
            obs_leaf[(s, lk)] += 1


def final_vocab(kinds, tables, slot_keys, st, grammar_extra, kind_cat, provisional, obs_cons, obs_leaf,
                meta: Mapping[str, Any]):
    """Legality fitted on the train observations (D10) and the finished `TreeVocab`."""
    oc_by: dict = collections.defaultdict(dict)
    for (s_, c_), n_ in obs_cons.items():
        oc_by[s_][c_] = n_
    ol_by: dict = collections.defaultdict(dict)
    for (s_, lk), n_ in obs_leaf.items():
        ol_by[s_][lk] = n_
    auto = {int(x): int(y) for x, y in provisional.grammar["auto"].items()}
    slot_kinds: dict = collections.defaultdict(collections.Counter)
    for (s_, c_), n_ in obs_cons.items():
        if c_ < len(kinds):
            slot_kinds[s_][kinds[c_]] += n_
    kind_cat_full, n_filled = VB.cooccurrence_categories(kind_cat, slot_kinds)
    g = dict(grammar_extra)
    g["kind_category"] = {x: kind_cat_full.get(x) for x in kinds}
    g["slot_category"] = slot_categories(st, kind_cat_full)
    allowed_cons, allowed_leaf, lsum = VB.legality(kinds, slot_keys, oc_by, ol_by, kind_cat_full, auto)
    lsum["categories_by_cooccurrence"] = n_filled
    # the closure admits pairs `expand` cannot open (a sampler drawing one hits GrammarError): drop them
    allowed_cons, pruned = VB.prune_unexpandable(provisional, allowed_cons, allowed_leaf)
    lsum["entries_closure"] = lsum["entries"]
    lsum["entries"] = sum(len(a) for a in allowed_cons)
    lsum["pruned_unexpandable"] = pruned
    vocab = VB.make_vocab(kinds, tables, slot_keys, allowed_cons, allowed_leaf, g,
                          {**dict(meta), "legality": lsum, "reinflate_sha": tables.sha()})
    return vocab, lsum


def write_sidecar(out: Path, packed: Sequence[np.ndarray], classes: Sequence[str], const: Sequence[int],
                  vocab) -> tuple[str, np.ndarray, np.ndarray]:
    """Write `tree/*` and `vocab.json`; returns `(vocab_sha, all nodes (n, 11), node counts)`."""
    out.mkdir(parents=True, exist_ok=True)
    (out / "tree").mkdir(exist_ok=True)
    vocab_sha = VB.save(vocab, out / "vocab.json")
    lens = np.array([p.shape[0] for p in packed], dtype=np.int64)
    off = np.concatenate([[0], np.cumsum(lens)]).astype(np.int64)
    big = np.concatenate(list(packed), axis=0) if len(packed) else np.zeros((0, len(FIELDS)), np.int64)
    off.tofile(out / "tree" / "nodes.off")
    for j, f in enumerate(FIELDS[:-2]):
        big[:, j].astype(NP[DTYPES[f]]).tofile(out / "tree" / f"{f}.{DTYPES[f]}")
    np.stack([big[:, -2], big[:, -1]], axis=1).astype(np.int32).tofile(out / "tree" / "tok.i32")
    np.asarray(const, dtype=np.int64).tofile(out / "tree" / "const.i64")
    np.array([L.LEDGER.index(c) for c in classes], dtype=np.uint8).tofile(out / "tree" / "ledger.u8")
    return vocab_sha, big, lens


def write_manifest(out: Path, manifest: dict) -> dict:
    files_sha = {f"tree/{p.name}": sha256_file(p) for p in sorted((out / "tree").iterdir())}
    files_sha["vocab.json"] = sha256_file(out / "vocab.json")
    manifest = {**manifest, "files": files_sha}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True, ensure_ascii=False)
                                       + "\n", encoding="utf-8")
    return manifest


def build_in_memory(rows: Sequence[dict], tok, *, train: Callable[[int], bool], k: int = VB.K_DEFAULT,
                    ln_cap: int = LN_CAP, meta: Mapping[str, Any] | None = None,
                    dense: Mapping[str, Mapping] | None = None):
    """The three passes over rows held in memory (`{"tree": <tree row>, "proof": [ids]}`), in one
    process: what the tests and small fixtures use. Returns `(vocab, tables, results)` with
    `results[j] = (packed, ledger class, stats, detail)`. `dense`: R1's map, as `--dense-maps`."""
    if dense:
        rows = [{**r, "tree": dense_row(r["tree"], dense)} for r in rows]
    st = C.SlotStats()
    for r in rows:
        if r["tree"].get("syntax") is not None and not r["tree"].get("dense_refused"):
            st.add_tree(C.rewrite(r["tree"]["syntax"], st.counts))
    tables, _ = C.build_tables(st)
    kcount: collections.Counter = collections.Counter()
    catev: collections.Counter = collections.Counter()
    for r in rows:
        t = r["tree"]
        if t.get("syntax") is not None and not t.get("dense_refused") and train(int(t["c"])):
            tree_category_evidence(C.rewrite(t["syntax"]), t.get("term_ranges"), kcount, catev, tables)
    kind_cat = kind_categories(kcount, catev)
    kinds, slot_keys, gx, prov = provisional_vocab(st, tables, kcount, kind_cat, k)
    results = []
    oc: collections.Counter = collections.Counter()
    ol: collections.Counter = collections.Counter()
    for j, r in enumerate(rows):
        res = encode_or_escape(r["tree"], j, np.asarray(r["proof"]), tok, prov, tables, frozenset(kinds), ln_cap)
        results.append(res)
        if train(int(r["tree"]["c"])):
            observe(res[0], oc, ol)
    vocab, _ = final_vocab(kinds, tables, slot_keys, st, gx, kind_cat, prov, oc, ol,
                           {"K": k, **dict(meta or {})})
    return vocab, tables, results


#: What a population entry must carry for the build to pin it: the view it was drawn on (checked),
#: its sha (pinned) and its members (reported). `scmd.eval.v5e_population.validate_entry` checks the
#: rest of an entry; M2 does not import M7, so the three are restated here.
POPULATION_FIELDS: tuple[str, ...] = ("view_id", "names_sha256", "const_ids")


def population_pins(doc: Mapping[str, Any], view_id: str, *, keys: Sequence[str] = (),
                    where: str = "--populations") -> dict[str, dict[str, Any]]:
    """`{key: {"sha", "const_ids"}}` for every population of the fixture `doc` — or the `keys` named
    — each checked to be drawn on `view_id` (WP-M V13-07; R20 / R11: a v6 sidecar pins one
    population per slice). Every way the fixture cannot give what is asked is a NAMED `SystemExit`:
    no populations, a named key it lacks, an entry missing a `POPULATION_FIELDS` field, an entry of
    another view."""
    pops = doc.get("populations")
    if not isinstance(pops, Mapping) or not pops:
        raise SystemExit(f"{where}: no populations in the fixture; the sidecar pins the evaluation "
                         "populations it is built for, and there is nothing to pin")
    want = list(keys) or sorted(pops)
    missing = [k for k in want if k not in pops]
    if missing:
        raise SystemExit(f"{where} has no population {missing} (it has {sorted(pops)}); name the "
                         "keys it carries with --population-keys, or give the fixture that has them")
    out: dict[str, dict[str, Any]] = {}
    for k in want:
        e = pops[k]
        lack = [f for f in POPULATION_FIELDS if not isinstance(e, Mapping) or f not in e]
        if lack:
            raise SystemExit(f"{where}: population {k!r} lacks {lack}, which the pin needs")
        if str(e["view_id"]) != str(view_id):
            raise SystemExit(f"{where}: population {k!r} was drawn on view {str(e['view_id'])[:16]}, "
                             f"this view is {str(view_id)[:16]}")
        out[k] = {"sha": str(e["names_sha256"]), "const_ids": {int(c) for c in e["const_ids"]}}
    return out


def tree_files(dirs: Sequence[str | Path]) -> list[Path]:
    """Every `<module>.jsonl` of `dirs`, in ONE name order (so a single directory lists exactly as it
    always did). Refuses a directory with no dump file, and a module file two directories both hold."""
    seen: dict[str, Path] = {}
    for d in dirs:
        got = sorted(Path(d).glob("*.jsonl"))
        if not got:
            raise SystemExit(f"--trees {d}: no <module>.jsonl here (a tree dump directory holds one "
                             "per module)")
        for p in got:
            if p.name in seen:
                raise SystemExit(f"--trees: {p.name} is in both {seen[p.name].parent} and {p.parent}; "
                                 "a module is dumped once — keep the copy that is current")
            seen[p.name] = p
    return [seen[n] for n in sorted(seen)]


def _run_pass(jobs: int, state: dict, fn: Callable, files: Sequence[str], chunksize: int):
    """One pass of `fn` over `files` with the worker state `state`, yielded as it completes (every
    pass merges its parts as they arrive, so no pass holds 41k per-file results at once): a
    `Pool(jobs)` in completion order, or — `jobs == 1` — in process, in file order, the module state
    reset to `state` first so nothing a previous pass or build cached (a `Shard2`) leaks in."""
    if int(jobs) == 1:
        _G.clear()
        _init(state)
        for f in files:
            yield fn(f)
        return
    with Pool(int(jobs), initializer=_init, initargs=(state,)) as pool:
        yield from pool.imap_unordered(fn, files, chunksize=chunksize)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--view", required=True)
    ap.add_argument("--trees", required=True, nargs="+",
                    help="the tree dump: one or more directories of <module>.jsonl (v6a: out/ and "
                         "out-heavy/), read as one source")
    ap.add_argument("--out", required=True)
    ap.add_argument("--k", type=int, default=VB.K_DEFAULT)
    ap.add_argument("--ln-cap", type=int, default=LN_CAP)
    ap.add_argument("--jobs", type=int, default=4, help="worker processes; 1 runs in process")
    ap.add_argument("--populations", default=str(Path(__file__).resolve().parents[3] / "tests" / "fixtures"
                                                 / "eval_populations_v5e.json"),
                    help="a committed population fixture; EVERY population in it is pinned (v6: one "
                         "per slice), each checked to be drawn on --view")
    ap.add_argument("--population-keys", default="",
                    help="comma-separated: pin these populations of the fixture only (default: all)")
    ap.add_argument("--limit-files", type=int, default=0, help="development: the first N files only")
    ap.add_argument("--printer-commit", default="7121862")
    ap.add_argument("--tokenizer", default=None, help="a cst2k artifact dir (checked against the view's id)")
    ap.add_argument("--dense-maps", default=None,
                    help="R1: a locals_dense view's per-row forward compaction map "
                         "(`python -m scmd.lean.v5e_dense tree-maps`); the dump is ORIGINAL text")
    a = ap.parse_args(argv)
    t_start = time.time()
    view, out = Path(a.view), Path(a.out)
    from scmd.data.view.shard2 import Shard2
    sh = Shard2(view)
    tok = view_tokenizer(sh, a.tokenizer)
    splits = json.loads((view / "splits.json").read_text(encoding="utf-8"))
    assign = splits["assignment_by_id"]
    view_id = sh.manifest["view"]["view_id"]
    pins = population_pins(json.loads(Path(a.populations).read_text(encoding="utf-8")), view_id,
                           keys=[k for k in a.population_keys.split(",") if k],
                           where=f"--populations {a.populations}")
    tree_paths = tree_files(a.trees)
    if a.limit_files:
        tree_paths = tree_paths[:a.limit_files]
    files = [str(p) for p in tree_paths]
    const = sh.const.tolist()
    c2i = {int(c): i for i, c in enumerate(const)}
    n_ex = len(const)
    train = np.array([train_both(assign, c) for c in const], dtype=bool)
    pool_side = np.array([test_side(assign, c) for c in const], dtype=bool)
    in_pop = {k: np.array([c in pin["const_ids"] for c in const], dtype=bool) for k, pin in pins.items()}
    log = lambda *x: print(f"[{time.time() - t_start:7.1f}s]", *x, flush=True)  # noqa: E731

    dense, dense_info = (load_dense_maps(a.dense_maps) if a.dense_maps else ({}, None))
    if dense_info:
        log("dense maps:", json.dumps(dense_info))

    # pass 1
    st = C.SlotStats()
    for part in _run_pass(a.jobs, {"dense": dense}, p1_file, files, 8):
        st.merge(part)
    tables, tsum = C.build_tables(st)
    log("pass 1:", dict(st.counts), {k: v for k, v in tsum.items() if k != "slot_varying_arity"})

    # pass 2
    kcount: collections.Counter = collections.Counter()
    catev: collections.Counter = collections.Counter()
    for kc, ce in _run_pass(a.jobs, {"tables": tables, "assign": assign, "dense": dense}, p2_file, files, 8):
        kcount.update(kc)
        catev.update(ce)
    kind_cat = kind_categories(kcount, catev)
    kinds, slot_keys, grammar_extra, provisional = provisional_vocab(st, tables, kcount, kind_cat, a.k)
    log(f"pass 2: {len(kcount)} kinds on train rows, K={a.k}, the K-th kind has {kcount[kinds[-1]]} "
        f"occurrences; {len(slot_keys)} slots; n_cons {provisional.n_cons}")

    # pass 3
    results: list = [None] * n_ex
    obs_cons: collections.Counter = collections.Counter()
    obs_leaf: collections.Counter = collections.Counter()
    state = {"tables": tables, "vocab": provisional, "kinds": frozenset(kinds), "c2i": c2i,
             "view": str(view), "ln_cap": a.ln_cap, "train": train, "tokenizer": a.tokenizer, "dense": dense}
    dup = 0
    for rows, oc, ol in _run_pass(a.jobs, state, p3_file, files, 4):
        for i, packed, cls, stats, detail in rows:
            if results[i] is not None:
                dup += 1
                continue
            results[i] = (packed, cls, stats, detail)
        obs_cons.update(oc)
        obs_leaf.update(ol)
    log("pass 3: encoded", sum(r is not None for r in results), "of", n_ex, "view rows")
    _G.update({"tables": tables, "vocab": provisional})
    for i in range(n_ex):
        if results[i] is None:
            cols, t0, t1 = root_escape_cols(np.asarray(sh.ex("proof", i)), tok, provisional)
            results[i] = (_pack(cols, t0, t1), "no_tree_row", {}, "")
            if train[i]:
                observe(results[i][0], obs_cons, obs_leaf)

    # legality, fitted on the train rows
    meta = {"K": a.k, "n_kinds_train": len(kcount), "kth_kind_train_occurrences": int(kcount[kinds[-1]]),
            "ranking": "train-side in both splits", "splits_sha": sha256_file(view / "splits.json"),
            "view_id": view_id}
    vocab, lsum = final_vocab(kinds, tables, slot_keys, st, grammar_extra, kind_cat, provisional,
                              obs_cons, obs_leaf, meta)
    allowed_cons, allowed_leaf = vocab.allowed_cons, vocab.allowed_leaf

    # write the arrays
    vocab_sha, big, lens = write_sidecar(out, [results[i][0] for i in range(n_ex)],
                                         [results[i][1] for i in range(n_ex)], const, vocab)
    ledger = np.fromfile(out / "tree" / "ledger.u8", dtype=np.uint8)
    if (np.fromfile(out / "tree" / "const.i64", dtype=np.int64) != sh.const).any():
        raise SystemExit("const.i64 differs from the view's")

    # checks over the written arrays
    cons_a, lk_a, slot_a, auto_a = big[:, 0], big[:, 1], big[:, 5], big[:, 7]
    n_slots, n_cons = len(slot_keys), vocab.n_cons
    AC = np.zeros((n_slots, n_cons), dtype=bool)
    for s, a_ in enumerate(allowed_cons):
        AC[s, list(a_)] = True
    AL = np.zeros((n_slots, 3), dtype=bool)
    for s, a_ in enumerate(allowed_leaf):
        AL[s, list(a_)] = True
    isc = cons_a >= 0
    bad = np.where(isc, AC[slot_a, np.where(isc, cons_a, 0)] == False,  # noqa: E712
                   AL[slot_a, np.clip(lk_a, 0, 2)] == False)  # noqa: E712
    ex_of = np.repeat(np.arange(n_ex), lens)
    bad_rows = np.zeros(n_ex, dtype=bool)
    bad_rows[np.unique(ex_of[bad])] = True
    escape_ids = {VB._rt(vocab)["cons_id"][x] for x in vocab.kinds if x.startswith("⟨other/")}
    is_esc = np.isin(cons_a, list(escape_ids))
    esc_rows = np.zeros(n_ex, dtype=bool)
    esc_rows[np.unique(ex_of[is_esc])] = True
    ok_rows = ledger == 0
    dec = np.bincount(ex_of, weights=(auto_a == 0).astype(np.float64), minlength=n_ex)
    led = collections.Counter(results[i][1] for i in range(n_ex))
    sample_detail = collections.defaultdict(list)
    for i in range(n_ex):
        if results[i][1] != "ok" and len(sample_detail[results[i][1]]) < 5:
            sample_detail[results[i][1]].append({"i": i, "c": int(const[i]), "detail": results[i][3]})
    escape_pos = int(np.isin(cons_a, list(escape_ids)).sum())
    agg = collections.Counter()
    for i in range(n_ex):
        agg.update(results[i][2])
    rule_counts = collections.Counter(int(x) for x in big[:, 8][big[:, 8] != 255])
    report = {
        "n_view_rows": n_ex, "tree_files": len(files), "duplicate_tree_rows": dup,
        "join": {"with_tree_row": int(n_ex - led["no_tree_row"]),
                 "coverage": round((n_ex - led["no_tree_row"]) / n_ex, 6)},
        "ledger": dict(sorted(led.items(), key=lambda kv: -kv[1])),
        "ledger_examples": sample_detail,
        "aligned_fraction_of_joined": round(led["ok"] / max(1, n_ex - led["no_tree_row"]), 6),
        "root_escape_share": round(1 - led["ok"] / n_ex, 6),
        "populations": {k: {"n": int(rows.sum()), "ok": int((ok_rows & rows).sum()),
                            "root_escapes": [[int(const[i]), results[i][1]]
                                             for i in np.where(~ok_rows & rows)[0]][:50],
                            "with_escape": int((esc_rows & ok_rows & rows).sum()),
                            "forbidden_rows": int((bad_rows & rows).sum()),
                            "positions": pct(lens[rows])}
                        for k, rows in in_pop.items()},
        "escape_rows_ok": int((esc_rows & ok_rows).sum()),
        "escape_rows_ok_frac": round(float((esc_rows & ok_rows).sum()) / max(1, ok_rows.sum()), 6),
        "escape_positions_ok_rows": int((is_esc & ok_rows[ex_of]).sum()),
        "escape_positions": escape_pos,
        "encode_counts": dict(agg),
        "const_leaf_rules": {L.RULES[k]: v for k, v in sorted(rule_counts.items())},
        "canvas": {"positions": pct(lens), "positions_ok_rows": pct(lens[ok_rows]),
                   "decisions_ok_rows": pct(dec[ok_rows]),
                   "over_cap": int((lens > a.ln_cap).sum()),
                   "rows_over": {str(c): int((lens > c).sum()) for c in (512, 640, 768, 1024)},
                   "null0_positions": int((cons_a == VB._rt(vocab)["cons_id"]["null/0"]).sum()),
                   "total_positions": int(len(cons_a)), "auto_positions": int(auto_a.sum())},
        "legality": {"forbidden_rows_train": int((bad_rows & train).sum()),
                     "forbidden_rows_pool": int((bad_rows & pool_side).sum()),
                     "pool_rows": int(pool_side.sum()),
                     "forbidden_rows_pool_frac": round(float((bad_rows & pool_side).sum()) / max(1, pool_side.sum()), 6),
                     "forbidden_nodes_all": int(bad.sum()), **lsum},
        "pass1": {**dict(st.counts), **{k: v for k, v in tsum.items() if k != "slot_varying_arity"},
                  "slot_varying_arity": tsum["slot_varying_arity"][:20]},
    }
    if "test1000" in in_pop:
        # the pre-R20 report's keys, kept where they still name a population (a v5e build)
        t1000 = report["populations"]["test1000"]
        report["test1000"] = {k: t1000[k] for k in ("n", "ok", "root_escapes", "with_escape")}
        report["canvas"]["positions_test1000"] = t1000["positions"]
        report["legality"]["forbidden_rows_test1000"] = t1000["forbidden_rows"]
    ru = resource.getrusage(resource.RUSAGE_SELF)
    rc = resource.getrusage(resource.RUSAGE_CHILDREN)
    report["cost"] = {"wall_s": round(time.time() - t_start, 1),
                      "cpu_s": round(ru.ru_utime + ru.ru_stime + rc.ru_utime + rc.ru_stime, 1),
                      "max_rss_mb_parent": round(ru.ru_maxrss / 1024, 1),
                      "max_rss_mb_child": round(rc.ru_maxrss / 1024, 1), "jobs": a.jobs}
    tsha = hashlib.sha256()
    for p in tree_paths:
        tsha.update(p.name.encode() + b"\0" + bytes.fromhex(sha256_file(p)))
    view_files = sh.manifest["files"]
    manifest = {
        "format": FORMAT, "view_id": view_id, "view_dir": str(view),
        "view_manifest_sha256": sha256_file(view / "manifest.json"),
        "view_const_sha256": view_files["examples/const.i64"],
        "view_proof_holes_sha256": view_files["examples/proof_holes.i32"],
        "splits_sha256": sha256_file(view / "splits.json"),
        # R20 / R11: every pinned population's sha; the scalar only where there is ONE (a v5e build,
        # whose readers have always read it)
        "population_shas": {k: pin["sha"] for k, pin in pins.items()},
        **({"population_sha": next(iter(pins.values()))["sha"]} if len(pins) == 1 else {}),
        "population_fixture_sha256": sha256_file(Path(a.populations)),
        "tokenizer_id": sh.manifest["tokenizer"]["tokenizer_id"],
        "tree_source": str(a.trees[0]) if len(a.trees) == 1 else [str(t) for t in a.trees],
        "tree_source_sha": tsha.hexdigest(), "tree_files": len(files),
        "printer_commit": a.printer_commit, "vocab_sha": vocab_sha, "vocab_doc_sha": VB.grammar_sha(vocab),
        "K": a.k, "n_cons": vocab.n_cons, "n_slots": vocab.n_slots, "reinflate_sha": tables.sha(),
        "determined_slots_sha": hashlib.sha256(json.dumps(sorted(tables.determined.items()),
                                                          ensure_ascii=False).encode()).hexdigest(),
        "Ln_cap": a.ln_cap, "code_sha": code_sha(), "n_examples": n_ex, "n_nodes": int(len(cons_a)),
        "fields": {f: DTYPES[f] for f in FIELDS[:-2]}, "limit_files": a.limit_files,
        **({"dense_maps": dense_info} if dense_info else {}),
        "report": report,
    }
    write_manifest(out, manifest)
    log("done", json.dumps({k: report[k] for k in ("join", "ledger", "root_escape_share", "populations",
                                                    "escape_rows_ok", "legality", "cost")},
                           ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
