"""The measurement contract's STRATA (WP-S1; scmd-science-audit-2026-10-24 §3.1, M1/M4): per evaluated
target, what the score is read BY — gold length, novelty (twin / non-twin), module, gold citations.

WHY. The science audit found held-out pass@32 mostly measures SHORT, VERBATIM template recall: it is
0.000 on golds of >= 24 tokens, about 65% of the headline is the gold text reproduced, and the twin
share ranges from 8% to 99% across definitions (VER-TWIN). So every v6b read reports pass@32 by
gold-length bucket x novelty with the definition stated (M1), and its pointer diagnostics against the
gold's citations (M4). This module computes those per-target facts ONCE per (view, population), from the
view alone, through the existing readers only (`Shard2`, `v5e_draw.rows_for`, `v5e_draw.view_tokenizer`;
the view code is frozen and untouched), and `v5e-strata` writes them to `<campaign>/strata/<slice>.json`
keyed by the population's `names_sha256`, the `view_id` and the `tokenizer_id`, which the scorer checks.

PER TARGET
  * `gold_len` — the gold proof's length in the VIEW'S OWN tokenizer ids, one id per constant hole
    (`len(examples/proof[row])`; the stored proof carries no `<eos>`). STAGE-A's `gold_len`.
  * `bucket` — `BUCKETS`: 1-7, 8-15, 16-23, >=24 (`LEN_STRATA` adds `all` and `8+`, M1's primary).
  * `twin` / `twin_class` — D0 and NEAR1 (VER-TWIN's definitions, re-derived here for any cst2k view),
    each against the rows that are TRAIN-SIDE IN EVERY SPLIT of the view (529,986 on v6b): the union
    no arm saw as a target. An arm that trains on a SUBSET (A1, A1b, A8) saw fewer of them, so this is
    an upper bound on its own exposure — stated in every document this writes.
      - D0: the proof id stream with each constant hole replaced by its first-occurrence index within
        the proof and the target's own constant by SELF; every other id verbatim (tactic words,
        syntax, layout, numerals, the view's canonical locals). "Proof shape up to constant
        renaming" (AUD-DATA `twinP`). Hashed with blake2b-64.
      - NEAR1: NOLAYOUT up to one deleted symbol per side. NOLAYOUT is the D0 stream expanded to the
        tokenizer's BASE symbols (`symbol_table`): a base id (< NBASE = len(alphabet)) is itself; a
        merged id (>= NBASE) is its merge view's characters mapped back to base ids, its NAME
        POSITIONS (`NAME_CHAR`, the filler id follows it in the stream) dropped; then every layout,
        space and glue symbol (key prefixes `l`, `_`, `g`) dropped. A test row is a NEAR1 twin when
        its NOLAYOUT sequence or one of its one-deletion variants equals a train row's NOLAYOUT
        sequence or one of ITS one-deletion variants, for sequences of at most `NEAR1_MAX_LEN` (200)
        symbols (VER-TWIN's bound; a longer target is a non-twin). The variants are ROLLING HASHES
        (`deletion_keys`: H_p = H + (pre[p] - pre[p+1]) * B^(L-1-p), mod 2^64, length mixed in),
        checked equal to brute force (`brute_near1`) by the tests.
    `twin_class` is the train class size (VER-TWIN's `res[row][D]`): D0's is the number of train rows
    with the same key, NEAR1's the largest number of train rows sharing any one variant.
  * `module` — `consts[c]["module"]`; on a slice the view's `splits.json` holds out by module (init,
    std, ns_euler: `slices[<s>].modules_taken`, 27 / 32 / 15 on v6b) every target's module must be one
    of them (REFUSED otherwise), and the document records both counts.
  * `gold_citations` — the distinct constants of `examples/proof_holes[row]` minus the target: what
    M4's decoder-side pointer recall and precision are read against.

NOTHING HERE IS A GATE. The strata say which cell a target falls in; `scmd.eval.contract` reads them.
"""
from __future__ import annotations

import hashlib
import json
import resource
import time
from pathlib import Path
from typing import Any, Mapping, Sequence

FORMAT = "scmd-v6-strata/1"
#: M1's gold-length buckets (inclusive bounds; None = unbounded) and the strata the contract reads
BUCKETS: tuple[tuple[str, int, int | None], ...] = (("1-7", 1, 7), ("8-15", 8, 15), ("16-23", 16, 23),
                                                    (">=24", 24, None))
LEN_STRATA: tuple[str, ...] = ("all", "1-7", "8-15", "16-23", ">=24", "8+")
TWIN_DEFS: tuple[str, ...] = ("D0", "NEAR1")
#: VER-TWIN's bound on a NEAR1 sequence (base symbols); a longer row is never indexed or matched
NEAR1_MAX_LEN = 200
HOLE_ID = -1
TWIN_RULE = {
    "D0": "proof ids with each constant hole -> its first-occurrence index within the proof, the "
          "target's own constant -> SELF, every other id verbatim (AUD-DATA twinP); twin iff a train "
          "row has the same sequence",
    "NEAR1": "NOLAYOUT (the D0 stream as base symbols: merged ids expanded through their merge view, "
             "name-position markers dropped, layout/space/glue symbols dropped) up to one deleted "
             "symbol per side, sequences <= 200 symbols (VER-TWIN); twin iff a train row shares a "
             "sequence-or-one-deletion variant",
}
TRAIN_RULE = ("rows train-side in EVERY split of the view (splits.json assignment_by_id): the union no "
              "arm saw as a target; an arm trained on a subset (A1, A1b, A8) saw fewer, so twin status "
              "is an upper bound on its own exposure")

_M64 = (1 << 64) - 1
#: the polynomial base of the NEAR1 rolling hash (odd, so invertible mod 2^64) and the splitmix64
#: constants of the length-mixing finaliser
_B = 0x9E3779B97F4A7C15
_BINV = pow(_B, -1, 1 << 64)
_GOLD = 0xD6E8FEB86659FD93


class StrataError(ValueError):
    """A strata input that cannot mean what it says (named, never defaulted)."""


# ══ the tokenizer's base symbols ═════════════════════════════════════════════════════════════════
def symbol_table(tok: Any, vocab_size: int) -> tuple[list[tuple[int, ...]], dict[str, Any]]:
    """`(expand, info)`: `expand[x]` is the NOLAYOUT base-symbol tuple of view id `x` (VER-TWIN's
    `feat.py` rule, re-derived from the tokenizer rather than a dumped table):
      * NBASE = `len(tok.alphabet)`; an id below it is its own symbol;
      * an id at or above it is a merge: its `token_view` characters mapped back to base ids, the
        name-position marker `NAME_CHAR` skipped (the filler — a local's id or a constant hole —
        follows in the stream; VER-TWIN's `x >= NBASE and key.startswith('x')`, the same characters);
      * then every symbol whose key is layout (`l…`), space (`_`) or glue (`g`) — VER-TWIN's
        `{'layout', 'space', 'glue'}` classes — is dropped (specials are kept).
    A tokenizer without an alphabet and a merge view (the stand-in) has no merges: every id is its
    own symbol and nothing is dropped, recorded as such. A merge character the alphabet does not
    have is REFUSED."""
    alpha = getattr(tok, "alphabet", None)
    view = getattr(tok, "token_view", None)
    if alpha is None or view is None:
        return [(x,) for x in range(int(vocab_size))], {
            "nbase": int(vocab_size), "rule": "no alphabet / merge view (stand-in): every id is its own "
                                              "symbol, nothing dropped"}
    from scmd.tok.cst.encode import NAME_CHAR
    from scmd.tok.cst.symbols import GLUE, LAYOUT, SPACE

    keys = list(alpha.keys)
    nbase, nsp = len(keys), int(alpha.n_special)
    drop = {i for i, k in enumerate(keys) if i >= nsp and k and k[0] in (LAYOUT, SPACE, GLUE)}
    char2base = {c: i for i, c in enumerate(alpha.char) if c and c != NAME_CHAR}
    out: list[tuple[int, ...]] = []
    for x in range(len(view)):
        if x < nbase:
            out.append(() if x in drop else (x,))
            continue
        syms = []
        for ch in view[x]:
            if ch == NAME_CHAR:
                continue
            if ch not in char2base:
                raise StrataError(f"merge id {x}'s view has a character ({ch!r}) the alphabet does not "
                                  "have: its base symbols are undefined")
            b = char2base[ch]
            if b not in drop:
                syms.append(b)
        out.append(tuple(syms))
    if len(out) < int(vocab_size):
        raise StrataError(f"the tokenizer has {len(out)} ids, the view {vocab_size}")
    return out, {"nbase": nbase, "n_ids": len(out), "n_dropped_base": len(drop),
                 "rule": "base id -> itself; merge id -> its merge view's characters as base ids, "
                         "NAME_CHAR skipped; layout/space/glue base symbols dropped"}


# ══ first-occurrence hole labels ═════════════════════════════════════════════════════════════════
def hole_labels(row: Any, val: Any, self_val: Any) -> Any:
    """Per hole: -1 where the constant is the row's own target, else the 0-based rank of the
    constant's FIRST occurrence among the distinct non-target constants of its row (VER-TWIN's
    `lab`). `row`, `val`, `self_val` are aligned 1-d integer arrays, holes in stream order."""
    import numpy as np

    row = np.asarray(row, dtype=np.int64)
    val = np.asarray(val, dtype=np.int64)
    out = np.full(len(val), -1, dtype=np.int64)
    idx = np.nonzero(val != np.asarray(self_val, dtype=np.int64))[0]
    if not len(idx):
        return out
    r, v = row[idx], val[idx]
    order = np.lexsort((idx, v, r))
    rs, vs, ps = r[order], v[order], idx[order]
    new = np.ones(len(order), dtype=bool)
    new[1:] = (rs[1:] != rs[:-1]) | (vs[1:] != vs[:-1])
    grp = np.cumsum(new) - 1
    first, grow = ps[new], rs[new]
    o2 = np.lexsort((first, grow))
    gs = grow[o2]
    start = np.ones(len(o2), dtype=bool)
    start[1:] = gs[1:] != gs[:-1]
    pos = np.arange(len(o2))
    rank_sorted = pos - np.maximum.accumulate(np.where(start, pos, 0))
    rank = np.empty(len(o2), dtype=np.int64)
    rank[o2] = rank_sorted
    out[ps] = rank[grp]
    return out


# ══ hashing ══════════════════════════════════════════════════════════════════════════════════════
def _mix(h: Any, n: Any) -> Any:
    """splitmix64's finaliser over `h ^ (n * GOLD)` (uint64 arrays): the length is part of the key."""
    import numpy as np

    with np.errstate(over="ignore"):
        z = np.asarray(h, dtype=np.uint64) ^ (np.asarray(n, dtype=np.uint64) * np.uint64(_GOLD))
        z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
        z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
        return z ^ (z >> np.uint64(31))


def _pows(base: int, n: int) -> Any:
    import numpy as np

    out = np.empty(max(1, n), dtype=np.uint64)
    x = 1
    for i in range(len(out)):
        out[i] = x
        x = (x * base) & _M64
    return out


def poly_key(seq: Sequence[int]) -> int:
    """The NEAR1 key of ONE sequence, computed directly (no rolling): `mix(Σ (s_i + 1) B^(L-1-i),
    L)` mod 2^64 — what `deletion_keys` must reproduce for every variant (the brute-force side)."""
    import numpy as np

    h = 0
    for s in seq:
        h = (h * _B + int(s) + 1) & _M64
    return int(_mix(np.array([h], dtype=np.uint64), np.array([len(seq)], dtype=np.uint64))[0])


def deletion_keys(vals: Any, lens: Any) -> tuple[Any, Any]:
    """Rolling NEAR1 keys over a ragged batch of sequences (`vals` concatenated, `lens` per sequence):
    `(orig, dels)` — `orig[r]` the key of sequence r, `dels[j]` the key of the variant with ITS j-th
    symbol deleted (aligned with `vals`). H = Σ u_i B^(L-1-i) (u = s + 1), pre[p] the prefix hash of
    the first p symbols; deleting p gives H + (pre[p] - pre[p+1]) * B^(L-1-p). All mod 2^64."""
    import numpy as np

    vals = np.asarray(vals, dtype=np.int64)
    lens = np.asarray(lens, dtype=np.int64)
    n = len(vals)
    if n == 0:
        return _mix(np.zeros(len(lens), np.uint64), lens), np.zeros(0, np.uint64)
    if (lens < 1).any():
        raise StrataError("deletion_keys: an empty sequence has no NEAR1 key")
    starts = np.concatenate([[0], np.cumsum(lens)[:-1]])
    t = np.arange(n) - np.repeat(starts, lens)
    mx = int(lens.max())
    bp, bip = _pows(_B, mx + 1), _pows(_BINV, mx + 1)
    with np.errstate(over="ignore"):
        u = (vals + 1).astype(np.uint64)
        w = u * bip[t]
        cs = np.cumsum(w, dtype=np.uint64)
        before = np.concatenate([[np.uint64(0)], cs[starts[1:] - 1]]).astype(np.uint64)
        segsum = cs[starts + lens - 1] - before
        h = bp[lens - 1] * segsum
        pre_incl = bp[t] * (cs - np.repeat(before, lens))
        pre_excl = np.concatenate([[np.uint64(0)], pre_incl[:-1]]).astype(np.uint64)
        pre_excl[starts] = np.uint64(0)
        lrep = np.repeat(lens, lens)
        hdel = np.repeat(h, lens) + (pre_excl - pre_incl) * bp[lrep - 1 - t]
    return _mix(h, lens), _mix(hdel, lrep - 1)


def brute_near1(test: Sequence[Sequence[int]], train: Sequence[Sequence[int]],
                max_len: int = NEAR1_MAX_LEN) -> list[bool]:
    """NEAR1 twin status by TUPLES (no hashing): the definition `deletion_keys` implements, for the
    tests' equality check on a sample."""
    def var(s):
        s = tuple(s)
        return {s} | {s[:p] + s[p + 1:] for p in range(len(s))}
    idx: set = set()
    for s in train:
        if 0 < len(s) <= max_len:
            idx |= var(s)
    return [bool(0 < len(s) <= max_len and var(s) & idx) for s in test]


def _blake64(a: Any) -> int:
    import numpy as np
    return int.from_bytes(hashlib.blake2b(np.ascontiguousarray(a, dtype=np.int64).tobytes(),
                                          digest_size=8).digest(), "big")


# ══ one pass over the view ═══════════════════════════════════════════════════════════════════════
def _ragged(shard: Any, key: str) -> tuple[Any, Any]:
    """`(flat, off)` of one example array, read row by row through the reader's own `Shard2.ex` (the
    view code is frozen; no private attribute and no file of its own)."""
    import numpy as np

    n = len(shard)
    parts = [np.asarray(shard.ex(key, i)) for i in range(n)]
    off = np.zeros(n + 1, dtype=np.int64)
    off[1:] = np.cumsum([len(x) for x in parts])
    flat = np.concatenate(parts) if n else np.zeros(0, dtype=np.int32)
    return flat, off


def train_mask(shard: Any, splits_doc: Mapping[str, Any]) -> Any:
    """Rows train-side in EVERY split of the view (`TRAIN_RULE`), by const id."""
    import numpy as np

    side = splits_doc["assignment_by_id"]
    out = np.zeros(len(shard), dtype=bool)
    for i, c in enumerate(shard.const.tolist()):
        s = side.get(str(int(c)))
        if s is None:
            raise StrataError(f"row {i} (const {c}) has no split assignment")
        out[i] = all(v == "train" for v in s.values())
    return out


class ViewStreams:
    """The view's proofs as D0 keys and NEAR1 sequences, computed once for every row.

    `d0[i]` (uint64) is row i's D0 key; `nb[i]` its NOLAYOUT length; `near_vals`/`near_off` the
    NOLAYOUT sequences (concatenated) of the rows `keep` selects (train rows and the targets)."""

    def __init__(self, shard: Any, expand: Sequence[tuple[int, ...]], nbase: int, keep: Any):
        import numpy as np

        pf, po = _ragged(shard, "proof")
        hf, ho = _ragged(shard, "proof_holes")
        n = len(shard)
        const = np.asarray(shard.const, dtype=np.int64)
        plen = np.diff(po)
        hlen = np.diff(ho)
        pf = pf.astype(np.int64)
        is_hole = pf == HOLE_ID
        rows = np.repeat(np.arange(n), plen)
        if not np.array_equal(np.bincount(rows[is_hole], minlength=n), hlen):
            raise StrataError("proof holes do not match the proof streams' hole ids row by row")
        hrow = np.repeat(np.arange(n), hlen)
        lab = hole_labels(hrow, hf, const[hrow])
        self.gold_len = plen
        # D0: ids verbatim, holes -> -1 (SELF) / -(2 + label)
        d0 = pf.copy()
        d0[is_hole] = np.where(lab < 0, -1, -(2 + lab))
        self.d0 = np.fromiter((_blake64(d0[po[i]:po[i + 1]]) for i in range(n)), dtype=np.uint64, count=n)
        # NOLAYOUT: expand every id through the symbol table; a hole is one symbol
        V = len(expand)
        if (pf[~is_hole] < 0).any() or (pf[~is_hole] >= V).any():
            raise StrataError(f"proof ids outside the tokenizer's {V} ids")
        elen = np.array([len(e) for e in expand], dtype=np.int64)
        eoff = np.concatenate([[0], np.cumsum(elen)])
        eflat = np.array([s for e in expand for s in e], dtype=np.int64)
        cnt = np.where(is_hole, 1, elen[np.where(is_hole, 0, pf)])
        self.nb = np.bincount(rows, weights=cnt, minlength=n).astype(np.int64)
        sel = np.asarray(keep, dtype=bool) & (self.nb >= 1) & (self.nb <= NEAR1_MAX_LEN)
        self.near_rows = np.nonzero(sel)[0]
        pos_sel = sel[rows]
        src = np.repeat(np.nonzero(pos_sel)[0], cnt[pos_sel])
        within = np.arange(len(src)) - np.repeat(np.cumsum(cnt[pos_sel]) - cnt[pos_sel], cnt[pos_sel])
        hv = np.where(lab < 0, nbase, nbase + 1 + lab)
        hole_val = np.zeros(len(pf), dtype=np.int64)
        hole_val[is_hole] = hv
        vals = np.where(is_hole[src], hole_val[src], eflat[eoff[np.where(is_hole[src], 0, pf[src])] + within])
        self.near_vals = vals
        self.near_off = np.concatenate([[0], np.cumsum(self.nb[self.near_rows])])
        self.const = const
        self.hole_flat, self.hole_off = hf, ho

    def near_seq(self, i: int) -> Any:
        import numpy as np
        j = int(np.searchsorted(self.near_rows, i))
        if j >= len(self.near_rows) or self.near_rows[j] != i:
            return None
        return self.near_vals[self.near_off[j]:self.near_off[j + 1]]


class TwinIndex:
    """The TRAIN rows' D0 keys and NEAR1 variant keys, with class counts (rows per key)."""

    def __init__(self, vs: ViewStreams, train: Any):
        import numpy as np

        self.n_train = int(np.asarray(train).sum())
        self.d0_keys, self.d0_cnt = np.unique(vs.d0[np.asarray(train, dtype=bool)], return_counts=True)
        tr = np.asarray(train, dtype=bool)[vs.near_rows]
        keys, rows = self._variants(vs, tr)
        # a row counts once per distinct variant (two deletions can give one sequence)
        order = np.lexsort((rows, keys))
        k, r = keys[order], rows[order]
        new = np.ones(len(k), dtype=bool)
        new[1:] = (k[1:] != k[:-1]) | (r[1:] != r[:-1])
        self.near_keys, self.near_cnt = np.unique(k[new], return_counts=True)
        self.n_near_train_rows = int(tr.sum())

    @staticmethod
    def _variants(vs: ViewStreams, which: Any) -> tuple[Any, Any]:
        """Every variant key (the sequence and its one-deletion variants) of the NEAR1 rows `which`
        selects (a mask over `vs.near_rows`), with the row each came from."""
        import numpy as np

        which = np.asarray(which, dtype=bool)
        lens_all = np.diff(vs.near_off)
        pos_mask = np.repeat(which, lens_all)
        lens = lens_all[which]
        orig, dels = deletion_keys(vs.near_vals[pos_mask], lens)
        rid = vs.near_rows[which]
        keys = np.concatenate([orig, dels])
        rows = np.concatenate([rid, np.repeat(rid, lens)])
        return keys, rows

    @staticmethod
    def lookup(keys: Any, cnt: Any, query: Any) -> Any:
        """The class count of each `query` key in the sorted `keys` (0 when absent)."""
        import numpy as np

        query = np.asarray(query, dtype=np.uint64)
        if not len(keys):
            return np.zeros(len(query), dtype=np.int64)
        j = np.minimum(np.searchsorted(keys, query), len(keys) - 1)
        return np.where(keys[j] == query, cnt[j], 0)

    def classes(self, vs: ViewStreams, rows: Sequence[int]) -> list[dict[str, int]]:
        """Per row: `{"D0": n, "NEAR1": n}` train class sizes (0 = not a twin)."""
        import numpy as np

        rows = np.asarray(list(rows), dtype=np.int64)
        d0 = self.lookup(self.d0_keys, self.d0_cnt, vs.d0[rows])
        near = np.zeros(len(rows), dtype=np.int64)
        inn = np.isin(rows, vs.near_rows)
        if inn.any():
            which = np.isin(vs.near_rows, rows[inn])
            keys, rid = self._variants(vs, which)
            c = self.lookup(self.near_keys, self.near_cnt, keys)
            best: dict[int, int] = {}
            for r_, c_ in zip(rid.tolist(), c.tolist()):
                if c_ > best.get(r_, 0):
                    best[r_] = c_
            near = np.array([best.get(int(r), 0) for r in rows], dtype=np.int64)
        return [{"D0": int(a), "NEAR1": int(b)} for a, b in zip(d0.tolist(), near.tolist())]


def bucket_of(gold_len: int) -> str:
    for name, lo, hi in BUCKETS:
        if gold_len >= lo and (hi is None or gold_len <= hi):
            return name
    raise StrataError(f"gold length {gold_len}: an empty gold proof has no bucket")


def in_len(gold_len: int, stratum: str) -> bool:
    """`LEN_STRATA` membership: `all`, a `BUCKETS` name, or `8+` (M1's primary)."""
    if stratum == "all":
        return True
    if stratum == "8+":
        return gold_len >= 8
    return bucket_of(gold_len) == stratum


def slice_modules(splits_doc: Mapping[str, Any], slice_key: str) -> list[str] | None:
    """The modules a module-held-out slice took (`splits.json` `slices.<s>.modules_taken`), None for a
    slice held out otherwise (mathlib, p2m) or a view without slices (v5e)."""
    s = ((splits_doc.get("slices") or {}).get(slice_key) or {})
    if s.get("unit") == "module" or "modules_taken" in s:
        return list(s.get("modules_taken") or [])
    return None


def compute(shard: Any, tok: Any, splits_doc: Mapping[str, Any],
            populations: Mapping[str, Mapping[str, Any]], *, tokenizer_where: str = "",
            progress: Any = None) -> dict[str, dict[str, Any]]:
    """`{slice: strata document}` for each population entry (`v5e_population` fixture entries), on one
    view, in one pass: the D0/NEAR1 index is built once over the view's all-splits-train rows."""
    import numpy as np

    from scmd.eval.v5e_draw import rows_for

    t0 = time.time()
    vman = shard.manifest.get("view") or {}
    tman = shard.manifest.get("tokenizer") or {}
    view_id = vman.get("view_id")
    tok_id = getattr(tok, "tokenizer_id", None) or tman.get("tokenizer_id")
    pops: dict[str, list[tuple[str, int]]] = {}
    for key, e in populations.items():
        if e.get("view_id") and e["view_id"] != view_id:
            raise StrataError(f"population {key!r} was drawn on view {str(e['view_id'])[:12]}, this view "
                              f"is {str(view_id)[:12]}: its strata would describe other rows")
        if e.get("tokenizer_id") and tok_id and e["tokenizer_id"] != tok_id:
            raise StrataError(f"population {key!r} names tokenizer {str(e['tokenizer_id'])[:12]}, the "
                              f"view's is {str(tok_id)[:12]}")
        pops[key] = rows_for(shard, splits_doc, list(e["names"]))
    expand, sym_info = symbol_table(tok, int(tman.get("vocab_size") or len(getattr(tok, "token_view", ()))
                                             or 0))
    train = train_mask(shard, splits_doc)
    keep = train.copy()
    for rows in pops.values():
        keep[[r for _, r in rows]] = True
    if progress:
        progress(f"strata: {len(shard)} rows, {int(train.sum())} train in every split; streams…")
    vs = ViewStreams(shard, expand, int(sym_info["nbase"]), keep)
    if progress:
        progress(f"strata: streams in {time.time() - t0:.0f} s; the train index…")
    idx = TwinIndex(vs, train)
    consts = shard.consts
    out: dict[str, dict[str, Any]] = {}
    for key, rows in pops.items():
        e = populations[key]
        cls = idx.classes(vs, [r for _, r in rows])
        taken = slice_modules(splits_doc, key)
        targets, order, mods = {}, [], set()
        outside = []
        for (name, r), cl in zip(rows, cls):
            c = int(shard.const[r])
            mod = str(consts[c]["module"])
            mods.add(mod)
            if taken is not None and mod not in set(taken):
                outside.append((name, mod))
            h = vs.hole_flat[vs.hole_off[r]:vs.hole_off[r + 1]].tolist()
            cites = sorted({int(x) for x in h} - {c})
            gl = int(vs.gold_len[r])
            targets[name] = {"row": int(r), "c": c, "module": mod, "gold_len": gl,
                             "bucket": bucket_of(gl), "nbase": int(vs.nb[r]),
                             "twin": {d: bool(cl[d] > 0) for d in TWIN_DEFS}, "twin_class": cl,
                             "gold_citations": cites}
            order.append(name)
        if outside:
            raise StrataError(f"slice {key!r} holds out by module, and {len(outside)} targets lie outside "
                              f"its modules_taken, e.g. {outside[:3]}")
        doc = {"format": FORMAT, "slice": key, "names_sha256": e.get("names_sha256"),
               "n_targets": len(order), "view_id": view_id, "database_id": vman.get("database_id"),
               "tokenizer_id": tok_id, "tokenizer": tokenizer_where, "view_dir": str(shard.dir),
               # the view's id space: a flat draw's core id V + i and pointer id V + n_core + j read
               # through it (`scmd.eval.contract`), with the job manifest's `core` giving n_core
               "vocab_size": tman.get("vocab_size"),
               "buckets": [list(b) for b in BUCKETS], "len_strata": list(LEN_STRATA),
               "twin_defs": dict(TWIN_RULE), "near1_max_len": NEAR1_MAX_LEN, "symbols": sym_info,
               "train_rule": TRAIN_RULE, "n_train": idx.n_train,
               "n_near1_train_rows": idx.n_near_train_rows,
               "modules": {"n_target_modules": len(mods),
                           "modules_taken": None if taken is None else len(taken),
                           "rule": ("every target's module is one of splits.json slices.<s>.modules_taken"
                                    if taken is not None else "not a module-held-out slice")},
               "counts": {"by_bucket": {b: sum(1 for t in targets.values() if t["bucket"] == b)
                                        for b, _, _ in BUCKETS},
                          "twins": {d: sum(1 for t in targets.values() if t["twin"][d]) for d in TWIN_DEFS}},
               "order": order, "targets": targets}
        out[key] = doc
    wall = time.time() - t0
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024 * 1024)
    for d in out.values():
        d["pass"] = {"wall_s": round(wall, 1), "max_rss_gb": round(rss, 2), "n_rows": int(len(shard))}
    return out


def strata_path(campaign: str | Path, slice_key: str, prefix: str = "") -> Path:
    """`<campaign>/strata/<prefix><slice>.json` — `prefix` "" for the text view the flat, AR and tree
    arms read, `dv_` for A6's view (R11's control prefixes, `v6_draw_queue.CONTROL_DIRS`)."""
    return Path(campaign) / "strata" / f"{prefix}{slice_key}.json"


def write(campaign: str | Path, doc: Mapping[str, Any], *, prefix: str = "") -> Path:
    """Write-once (a strata file a score has read must not move under it), with a sha256 sidecar."""
    from scmd.eval.v5e_draw import write_sha256_sidecar

    p = strata_path(campaign, str(doc["slice"]), prefix)
    if p.exists():
        raise StrataError(f"{p} exists; strata are write-once — name a new campaign for a re-take")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    write_sha256_sidecar(p)
    return p


__all__ = ["BUCKETS", "FORMAT", "HOLE_ID", "LEN_STRATA", "NEAR1_MAX_LEN", "StrataError", "TRAIN_RULE",
           "TWIN_DEFS", "TWIN_RULE", "TwinIndex", "ViewStreams", "brute_near1", "bucket_of", "compute",
           "deletion_keys", "hole_labels", "in_len", "poly_key", "slice_modules", "strata_path",
           "symbol_table", "train_mask", "write"]
