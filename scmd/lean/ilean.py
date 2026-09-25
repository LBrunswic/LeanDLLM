"""Lean's own per-occurrence name resolution, read from the `.ilean` files a `lake build` writes.

WHY (corpus_v5c, 2026-09-25)
────────────────────────────
Every premise pointer in this project was decided TEXTUALLY: `scmd.tok.align.dep_occurrences`
matches a written atom against a dep's dotted suffixes, and where two deps share a suffix, or M1's
resolution was ambiguous and unconfirmed, it leaves the name written ([S15]'s rule — the text
cannot settle what Lean settled by elaboration). On corpus_v5c's mini keep list that residue is 9%
of mathlib rows writing a BASE premise with no pointer. The elaborator's answer exists already: a
`.ilean` file records, for every identifier Lean resolved to a global constant, the source range
and the constant. This module reads it. It is M1 because it is the elaborator's output; M4 reads
only the sidecar this produces (`occurrences`), never a `.ilean`.

THE FORMAT (version 5, measured on node1's FLT workspace at aa2d8b34 / mathlib db584cd6)
──────────────────────────────────────────────────────────────────────────────────────
  {"version": 5, "module": ..., "directImports": [...],
   "decls": {name: [l0, c0, l1, c1, sl0, sc0, sl1, sc1]},          # full range, then selection
   "references": {'{"c":{"m":module,"n":const}}': {"definition": [...] | null,
                                                    "usages": [[l0, c0, l1, c1(, parent)?], ...]}}}

Lines are 0-BASED (exactly one below the extractor's 1-based positions); columns are UTF-16 CODE
UNITS (corpus-1 measured 317/327 non-BMP-prefixed usages matching the UTF-16 slice vs 22 for
codepoints). This corpus is full of non-BMP letters — `𝔛`, `𝓞`, `𝔸` — so the conversion to the
codepoint offsets `records.jsonl` uses is per line and never optional. A dotted atom is resolved
PIECE BY PIECE: `Subtype.coe_inj.symm` is two usages, `Subtype.coe_inj` and `symm` -> `Iff.symm`,
which is exactly the split generalised field notation needs. Tactic arguments (`simp [..]`,
`aesop (add ..)`, `grind [..]`) are recorded; notation, instances and automation's own picks are
not — for those the text rules stay in force.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Mapping, Sequence


@dataclass(frozen=True)
class Usage:
    """One resolved reference. Lines 0-based; columns UTF-16 code units, as the file stores them."""

    l0: int
    c0: int
    l1: int
    c1: int
    const: str
    parent: str = ""


def read_ilean(path: str | Path) -> tuple[dict[str, list[int]], list[Usage]]:
    """`(decls, usages)` from one `.ilean`. Definitions are not usages and are not returned."""
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    if doc.get("version") != 5:
        raise ValueError(f"{path}: .ilean version {doc.get('version')!r}, this reader knows 5")
    out: list[Usage] = []
    for key, ref in (doc.get("references") or {}).items():
        k = json.loads(key)
        c = k.get("c")
        if not c:                     # `{"f": ...}` free-variable keys: locals, never constants
            continue
        for u in ref.get("usages") or ():
            out.append(Usage(int(u[0]), int(u[1]), int(u[2]), int(u[3]), c["n"],
                             str(u[4]) if len(u) > 4 and u[4] is not None else ""))
    return dict(doc.get("decls") or {}), out


def ilean_path(module: str, lib_root: str | Path) -> Path:
    """`Mathlib.Order.Disjoint` -> `<lib_root>/Mathlib/Order/Disjoint.ilean`."""
    return Path(lib_root).joinpath(*module.split(".")).with_suffix(".ilean")


def utf16_to_cp(line: str, col16: int) -> int:
    """A UTF-16 column on `line` as a codepoint index. A non-BMP char is 2 code units."""
    n = 0
    for i, ch in enumerate(line):
        if n >= col16:
            return i
        n += 2 if ord(ch) > 0xFFFF else 1
    return len(line)


def cp_to_utf16(line: str, col: int) -> int:
    return sum(2 if ord(ch) > 0xFFFF else 1 for ch in line[:col])


class LineIndex:
    """Codepoint offsets of line starts, for turning (line, codepoint column) into a char offset."""

    def __init__(self, text: str):
        self.text = text
        self.starts = [0]
        for i, ch in enumerate(text):
            if ch == "\n":
                self.starts.append(i + 1)

    def line(self, l0: int) -> str:
        s = self.starts[l0]
        e = self.starts[l0 + 1] - 1 if l0 + 1 < len(self.starts) else len(self.text)
        return self.text[s:e]

    def offset(self, l0: int, col16: int) -> int:
        """0-based line + UTF-16 column -> codepoint offset into the whole text."""
        return self.starts[l0] + utf16_to_cp(self.line(l0), col16)


def usages_as_offsets(usages: Sequence[Usage], text: str) -> list[tuple[int, int, str]]:
    """`(char_start, char_end, const)` in codepoint offsets over `text` (the module's source)."""
    idx = LineIndex(text)
    out = []
    n_lines = len(idx.starts)
    for u in usages:
        if u.l0 >= n_lines or u.l1 >= n_lines:
            continue
        out.append((idx.offset(u.l0, u.c0), idx.offset(u.l1, u.c1), u.const))
    out.sort()
    return out


def refs_in(offsets: Sequence[tuple[int, int, str]], lo: int, hi: int,
            base: int) -> list[tuple[int, int, str]]:
    """The references inside `[lo, hi)`, rebased by `base` (e.g. to proof-relative offsets)."""
    import bisect
    i = bisect.bisect_left(offsets, (lo, -1, ""))
    out = []
    while i < len(offsets) and offsets[i][0] < hi:
        s, e, c = offsets[i]
        if e <= hi:
            out.append((s - base, e - base, c))
        i += 1
    return out


def decl_range_matches(decl_range: Sequence[int], rec_start: Sequence[int],
                       rec_end: Sequence[int], idx: LineIndex) -> bool:
    """The record's 1-based (line, codepoint col) range against the `.ilean`'s 0-based UTF-16 one."""
    l0, c0, l1, c1 = decl_range[:4]
    return (l0 == rec_start[0] - 1 and l1 == rec_end[0] - 1
            and c0 == cp_to_utf16(idx.line(l0), rec_start[1])
            and c1 == cp_to_utf16(idx.line(l1), rec_end[1]))


def iter_modules(records_path: str | Path) -> Iterator[Mapping]:
    with Path(records_path).open(encoding="utf-8") as fh:
        for line in fh:
            yield json.loads(line)


_PRIVATE_PREFIX = "_private."


def demangle(name: str) -> str:
    """`_private.Mathlib.X.0.Foo.bar` -> `Foo.bar`. `.ilean` stores privates mangled (measured on
    `Mathlib.RingTheory.MvPowerSeries.GaussNorm`); records and deps use the user name."""
    if not name.startswith(_PRIVATE_PREFIX):
        return name
    head, sep, tail = name.partition(".0.")
    return tail if sep else name


def written_matches(written: str, const: str) -> bool:
    """Is `written` a way to write `const` — the whole name or a dotted suffix of it, possibly
    behind `_root_.` / `@`? The sanity check that a converted range landed on the identifier."""
    w = written.lstrip("@")
    if w.startswith("_root_."):
        w = w[len("_root_."):]
    return bool(w) and (const == w or const.endswith("." + w))


@dataclass
class DeclRefs:
    """The resolved references inside one declaration's PROOF, proof-relative codepoint offsets."""

    module: str
    full_name: str
    refs: list[tuple[int, int, str]]
    n_text_mismatch: int = 0        # a converted range whose text is not a form of its constant
    #: References inside the STATEMENT (`stmt_source`), relative to `stmt_source`'s own start. Raw
    #: source coordinates on purpose: the TARGET the shard encodes is a rendering of the statement
    #: (`scmd.data.premise`, M2), and M1 does not import M2 — the caller maps these through
    #: `from_source_with_map`. `None` when the statement could not be located in the file.
    stmt_refs: list[tuple[int, int, str]] | None = None


def module_decl_refs(rec: Mapping, text: str, usages: Sequence[Usage]) -> tuple[list[DeclRefs], dict]:
    """Every proof-bearing declaration of one `records.jsonl` module line, with its references.

    The proof is located as the build locates it (`char_end - len(proof_source)`, asserted equal to
    the file text), references are taken by containment in `[proof_offset, char_end)`, constants are
    demangled, and each range's TEXT is checked to be a written form of its constant — a converted
    range that lands anywhere else is dropped and counted, never passed on.
    """
    offs = usages_as_offsets(usages, text)
    out: list[DeclRefs] = []
    stats = {"decls": 0, "proof_located": 0, "proof_mislocated": 0, "refs": 0,
             "text_mismatch": 0, "dup_key": 0, "stmt_located": 0, "stmt_not_located": 0,
             "stmt_refs": 0}
    seen: set[tuple[str, str]] = set()
    mod = rec.get("module", "")
    for d in rec.get("decls") or ():
        proof = d.get("proof_source")
        if not (d.get("full_name") and proof and d.get("char_end") is not None):
            continue
        key = (d.get("module") or mod, d["full_name"])
        if key in seen:
            stats["dup_key"] += 1
            continue
        seen.add(key)
        stats["decls"] += 1
        po = int(d["char_end"]) - len(proof)
        if text[po:int(d["char_end"])] != proof:
            stats["proof_mislocated"] += 1
            continue
        stats["proof_located"] += 1
        refs, bad = [], 0
        for s, e, c in refs_in(offs, po, int(d["char_end"]), po):
            c = demangle(c)
            if written_matches(proof[s:e], c):
                refs.append((s, e, c))
            else:
                bad += 1
        stats["refs"] += len(refs)
        stats["text_mismatch"] += bad
        stmt = d.get("stmt_source") or ""
        so = text.rfind(stmt, 0, po + 1) if stmt else -1
        srefs: list[tuple[int, int, str]] | None = None
        if so >= 0:
            srefs = []
            for s0, e0, c in refs_in(offs, so, so + len(stmt), so):
                c = demangle(c)
                if c != d["full_name"] and written_matches(stmt[s0:e0], c):
                    srefs.append((s0, e0, c))
            stats["stmt_located"] += 1
            stats["stmt_refs"] += len(srefs)
        else:
            stats["stmt_not_located"] += 1
        out.append(DeclRefs(module=key[0], full_name=key[1], refs=refs, n_text_mismatch=bad,
                            stmt_refs=srefs))
    return out, stats
