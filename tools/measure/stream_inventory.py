"""What a names-free corpus_v5d stream must still encode besides syntax and references. Not a gate.

M6 of `doc/v5d-tokenizer-proposal-2026-09-29.md`. The 2k-vocabulary studies (`type_tok.py`,
`syntax_budget.py` on `tok/v5c-small-vocab`) lexed every identifier as ONE placeholder `P`, and
collapsed every literal to `<str>`/`<char>`. A real encoding has to say what a placeholder hides:

  suffixes   dotted pieces after a written name's first piece: generalised field notation on a
             reference (`mul_eq_zero.mp`), on a local (`h.symm`, `hab.le.trans_lt`), on a term
             (`(f x).symm`, `x⁻¹.le`), and leading-dot identifiers (`.inl`). corpus_v5c points only
             at a written name's FIRST piece (`scmd/tok/align.py`, pointer rules v2/v3) and leaves
             the rest as text, so every suffix is spelled today.
  labels     names in positions Art. 3 exempts from BASE: case-alternative labels (`| succ n =>`),
             `case` tags, named arguments (`(motive := …)`) and structure-instance fields
             (`{ toFun := … }`, `where` blocks). Found by lexical position, plus every `.ilean`
             reference Lean marks as a non-first piece that no dot precedes.
  literals   string and character literals, with their content lengths.
  numerals   digit counts and non-decimal forms.
  layout     the indentation width at every line break between two lexemes (TT clamped it at 64).

Population: the 60,000 corpus_v5c rows `nameless_types.py locals` (M4) samples, same seed and
draw. Per row, the statement after its keyword and own name (v5d's target, GAP-M2-033) and the gold
proof, lexed by the Lean-rules lexer read from `tok/v5c-small-vocab` and joined to the elaborator's
references (`atlas.sqlite` table `ref`, `.ilean`). Reads only; run under `ionice -c2 -n7`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import sqlite3
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterator, Mapping, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402

import nameless_types as nt  # noqa: E402

AMBIENT = frozenset({"inferInstance"})   # corpus_v5c's declared A (the v5c freeze handoff)
#: Tokens after which an identifier followed by `:=` names a structure field, not a binder.
_FIELD_PREV = frozenset({"{", ",", "with", "where"})
_OPENERS = frozenset("([{⟨,⦃")


# ══ pure pieces (tested in tests/unit/test_stream_inventory.py) ═══════════════════════════════════
def pieces_after(text: str, start: int, end: int, cut: int) -> list[tuple[str, int]]:
    """The dotted pieces of identifier `text[start:end]` from absolute offset `cut` on, each with
    its absolute start: `mul_eq_zero.mp` cut after `mul_eq_zero` gives `[("mp", start + 12)]`.
    A cut that does not sit on a `.` boundary yields nothing (the reference covers a piece
    partially, which no split can mean)."""
    if cut >= end or text[cut] != ".":
        return []
    out, i = [], cut + 1
    while i < end:
        j = text.find(".", i, end)
        j = end if j < 0 else j
        if j > i:
            out.append((text[i:j], i))
        i = j + 1
    return out


def indent_widths(text: str, lexemes: Sequence[tuple[str, str, int, int]]) -> list[int]:
    """The indentation width at every line break between two lexemes: the layout symbols a
    `↵<n>` codec emits (TT's `_with_layout`, without its clamp)."""
    out, prev = [], None
    for _k, _t, s, e in lexemes:
        if prev is not None:
            gap = text[prev:s]
            nl = gap.rfind("\n")
            if nl >= 0:
                out.append(len(gap) - nl - 1)
        prev = e
    return out


def coverage(counts: Mapping[str, int], qs: Sequence[float] = (0.9, 0.99, 0.999)) -> dict[str, int]:
    """How many distinct keys, most frequent first, cover each fraction of the occurrences."""
    tot = sum(counts.values())
    out: dict[str, int] = {}
    if not tot:
        return {f"{q:g}": 0 for q in qs}
    run, k, want = 0, 0, list(qs)
    for _key, c in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
        run += c
        k += 1
        while want and run >= want[0] * tot - 1e-9:
            out[f"{want.pop(0):g}"] = k
    for q in want:
        out[f"{q:g}"] = k
    return out


def _alt_label(lexemes, i: int) -> bool:
    """Is lexeme `i` (an identifier) the head of a `| ctor x y =>` alternative, i.e. followed by
    nothing but identifiers, `_` and `@` up to `=>`? An rcases pattern `h | h` reaches no `=>`
    and stays a local; `| n + 1 =>` is a pattern over a local. `| n =>` (a catch-all variable)
    passes this rule and is told apart by the caller, which asks whether Lean resolved it."""
    j = i - 1
    if j >= 0 and lexemes[j][1] == "@":
        j -= 1
    if j < 0 or lexemes[j][1] != "|":
        return False
    for k in range(i + 1, len(lexemes)):
        kind, t = lexemes[k][0], lexemes[k][1]
        if t == "=>":
            return True
        if not (kind == "ident" or t in ("_", "@")):
            return False
    return False


def classify(text: str, lexemes: Sequence[tuple[str, str, int, int]],
             refs: Mapping[int, tuple[str, int, int]], *, own: str = "",
             deps: frozenset[str] = frozenset()) -> Iterator[tuple]:
    """Classify one stream's identifier-like lexemes. `lexemes` come from the Lean-rules lexer
    after `_classify` (a tactic word at a head is kind `kw`); `refs` maps a start offset to
    `(const, end, first_piece)` from `.ilean`. Yields:

      ("ref", const, base)            a written name's first piece Lean resolved; base is one of
                                      `base` (a dep of the row), `ambient`, `self`, `other`
      ("suffix", piece, head, const, in_deps)
                                      a dotted piece; head is `ref`, `local`, `cap` (an unresolved
                                      capitalised head), `term` (after `)`, `⁻¹`, …) or `lead`
                                      (a leading-dot identifier); const is what Lean resolved there
      ("label", name, rule, const, in_deps)
                                      rule: `alt_resolved` / `alt_unresolved` (whether Lean
                                      resolved the alternative's head), `case`, `named_arg`,
                                      `field`, `ilean` (a non-first-piece reference no dot
                                      precedes); const is what Lean resolved there, if anything
      ("local", name) / ("cap", name) an unresolved head, lowercase / capitalised
      ("numproj", digits)             `h.1`
    """
    has_where = any(t == "where" for _k, t, _s, _e in lexemes)
    for i, (kind, t, s, e) in enumerate(lexemes):
        prev = lexemes[i - 1] if i else None
        nxt = lexemes[i + 1] if i + 1 < len(lexemes) else None
        if kind == "num":
            if prev is not None and prev[1] == "." and prev[3] == s:
                yield ("numproj", t)
            continue
        if kind != "ident":
            continue
        if s > 0 and text[s - 1] == ".":
            before = text[s - 2] if s > 1 else " "
            head = "lead" if (before.isspace() or before in _OPENERS) else "term"
            for p, ps in [(t.split(".")[0], s)] + pieces_after(text, s, e, s + len(t.split(".")[0])):
                r = refs.get(ps)
                yield ("suffix", p, head, r[0] if r else None, bool(r and r[0] in deps))
            continue
        line_start = prev is None or "\n" in text[prev[3]:s]
        r = refs.get(s)
        if r is None and t.startswith("_root_."):
            r = refs.get(s + 7)                    # pointer rules v2 cover `X` of `_root_.X`
        rc = r[0] if r is not None else None
        rin = bool(rc and rc in deps)
        if nxt is not None and nxt[1] == ":=":
            if prev is not None and prev[1] == "(":
                yield ("label", t, "named_arg", rc, rin)
                continue
            if (prev is not None and prev[1] in _FIELD_PREV) or (has_where and line_start):
                yield ("label", t, "field", rc, rin)
                continue
        if prev is not None and prev[1] in ("case", "case'"):
            yield ("label", t, "case", rc, rin)
            continue
        if _alt_label(lexemes, i):
            yield ("label", t, "alt_resolved" if r is not None else "alt_unresolved", rc, rin)
            continue
        if r is not None and r[2]:
            const, rend = r[0], r[1]
            base = ("self" if const == own else "ambient" if const in AMBIENT
                    else "base" if const in deps else "other")
            yield ("ref", const, base)
            for p, ps in pieces_after(text, s, e, rend):
                rr = refs.get(ps)
                yield ("suffix", p, "ref", rr[0] if rr else None, bool(rr and rr[0] in deps))
            continue
        if r is not None:
            yield ("label", t, "ilean", rc, rin)
            continue
        head = t.split(".")[0]
        hk = "cap" if head[:1].isupper() else "local"
        yield (hk, head)
        for p, ps in pieces_after(text, s, e, s + len(head)):
            rr = refs.get(ps)
            yield ("suffix", p, hk, rr[0] if rr else None, bool(rr and rr[0] in deps))


def tt_units(lexemes: Sequence[tuple[str, str, int, int]], n_breaks: int) -> int:
    """The length TT's `type_tok.py` streams give the same lexemes: one symbol per lexeme, a
    numeral one per character, one `↵<n>` per line break (proofs only; pass 0 for statements)."""
    return sum(len(t) if k == "num" else 1 for k, t, _s, _e in lexemes) + n_breaks


# ══ the pass ══════════════════════════════════════════════════════════════════════════════════════
def cmd_inventory(a: argparse.Namespace) -> int:
    t0 = time.time()
    names_all = nt.NAMES.read_text().split("\n")
    off = np.fromfile(nt.SHARD / "prov.off", dtype=np.int64)
    flat = np.fromfile(nt.SHARD / "prov.u16", dtype=np.uint16).astype(np.int64)
    row_decl = (flat[0::2] << 16) | flat[1::2]
    rng = random.Random(a.seed)                          # M4's draw, row for row
    rows = sorted(rng.sample(range(len(row_decl)), min(a.limit, len(row_decl))))
    want = {int(row_decl[r]) for r in rows}
    cp = nt.Corpus(need_proofs_for=want)
    lexmod = nt.load_git_module(nt.LEXER_REF, "_syntax_budget_lexer")
    lexmod._init1(json.loads(nt.TOKEN_TABLE.read_text()), json.loads(nt.CATEGORIES.read_text()))
    lexer = lexmod._G["lexer"]
    con = sqlite3.connect(f"file:{nt.SHARD / 'atlas.sqlite'}?mode=ro", uri=True)

    ev = {w: Counter() for w in ("statement", "proof")}           # event class counts
    lexc = {w: Counter() for w in ("statement", "proof")}         # lexeme kinds
    units = Counter()
    suffix_str = {w: Counter() for w in ("statement", "proof")}
    suffix_const = Counter()
    label_str = {w: Counter() for w in ("statement", "proof")}
    label_str_nonarg = Counter()
    k_before, k_extra, k_after = [], [], []
    ref_base = {w: Counter() for w in ("statement", "proof")}
    heads = {w: {"local": Counter(), "cap": Counter()} for w in ("statement", "proof")}
    per_row = defaultdict(list)
    rows_with = Counter()
    lib_rows = Counter()
    lib_suffix = Counter()
    str_len, str_chars = [], Counter()
    num_len = Counter()
    num_nondec = 0
    widths = Counter()
    stmt_widths = Counter()
    stmt_multiline = 0
    raw_quote = Counter()
    suffix_nonbase_row = []
    for r in rows:
        o = int(row_decl[r])
        lib = cp.library[o]
        lib_rows[lib] += 1
        deps = frozenset(cp.deps.get(o, ()))
        own = names_all[o]
        refs_by = {"statement": {}, "proof": {}}
        for w, c, cs, ce, fp in con.execute(
                "SELECT \"where\", const, char_start, char_end, first_piece FROM ref "
                "WHERE decl_ord=? AND source='ilean'", (o,)):
            prev = refs_by[w].get(cs)
            if prev is None or (fp and not prev[2]):          # a first piece wins a tie
                refs_by[w][cs] = (c, ce, fp)
        row = Counter()
        nonbase = set()
        nonbase_label = set()
        for w, text in (("statement", cp.stmt.get(o, "")), ("proof", cp.proof.get(o, ""))):
            lex = lexmod._classify(text, list(lexer.lex(text)), proof=(w == "proof"))
            if w == "statement":
                lex = lexmod._type_part(lex)
            raw_quote[w] += '"' in text
            breaks = indent_widths(text, lex)
            if w == "proof":
                widths.update(breaks)
                units[w] += tt_units(lex, len(breaks))
            else:                                     # TT's statement streams carry no layout
                stmt_widths.update(breaks)
                stmt_multiline += bool(breaks)
                units[w] += tt_units(lex, 0)
            for k, t, _s, _e in lex:
                lexc[w][k] += 1
                if k == "str":
                    str_len.append(len(t) - 2)
                    str_chars.update(t[1:-1])
                    row["str"] += 1
                elif k == "char":
                    row["char"] += 1
                elif k == "num":
                    num_len[min(len(t), 12)] += 1
                    num_nondec += not t.isdigit()
            for e in classify(text, lex, refs_by[w], own=own, deps=deps):
                cls = e[0]
                if cls == "suffix":
                    ev[w][f"suffix_{e[2]}"] += 1
                    ev[w]["suffix_resolved" if e[3] else "suffix_unresolved"] += 1
                    suffix_str[w][e[1]] += 1
                    if e[3]:
                        suffix_const[e[3]] += 1
                        ev[w]["suffix_resolved_in_deps" if e[4] else "suffix_resolved_not_in_deps"] += 1
                        if not e[4]:
                            nonbase.add(e[3])
                    row["suffix"] += 1
                    lib_suffix[lib] += 1
                elif cls == "label":
                    ev[w][f"label_{e[2]}"] += 1
                    label_str[w][e[1]] += 1
                    row["label"] += 1
                    if e[2] != "named_arg":
                        label_str_nonarg[e[1]] += 1
                        if e[3]:
                            ev[w]["resolved_label_in_deps" if e[4] else
                                  "resolved_label_not_in_deps"] += 1
                            if not e[4]:
                                nonbase_label.add(e[3])
                elif cls == "ref":
                    ev[w]["ref"] += 1
                    ref_base[w][e[2]] += 1
                else:
                    ev[w][cls] += 1
                    if cls in ("local", "cap"):
                        heads[w][cls][e[1]] += 1
        per_row["suffix"].append(row["suffix"])
        per_row["label"].append(row["label"])
        suffix_nonbase_row.append(len(nonbase))
        extra = (nonbase | nonbase_label) - AMBIENT - {own}
        k_before.append(len(deps))
        k_extra.append(len(extra - deps))
        k_after.append(len(deps | extra))
        for k in ("suffix", "label", "str", "char"):
            rows_with[k] += row[k] > 0
        rows_with["suffix_nonbase_const"] += bool(nonbase)
    con.close()

    n = len(rows)

    def top(c: Counter, k: int = 40) -> list:
        tot = sum(c.values())
        return [[s, v, round(v / tot, 6)] for s, v in c.most_common(k)] if tot else []

    stream = {}
    for w in ("statement", "proof"):
        n_ident = sum(v for k, v in ev[w].items()
                      if k in ("ref", "local", "cap") or k.startswith("label_"))
        n_suffix = sum(v for k, v in ev[w].items() if k.startswith("suffix_") and
                       k[7:] in ("ref", "local", "cap", "term", "lead"))
        stream[w] = {
            "lexemes": dict(sorted(lexc[w].items())),
            "tt_units": units[w],
            "events": dict(sorted(ev[w].items())),
            "suffix_pieces": n_suffix,
            "suffix_per_tt_unit": n_suffix / max(1, units[w]),
            "labels": sum(v for k, v in ev[w].items() if k.startswith("label_")),
            "labels_per_tt_unit": sum(v for k, v in ev[w].items() if k.startswith("label_"))
            / max(1, units[w]),
            "name_like_occurrences": n_ident,
            "ref_base": dict(sorted(ref_base[w].items())),
            "suffix_distinct": len(suffix_str[w]),
            "suffix_coverage": coverage(suffix_str[w]),
            "suffix_top": top(suffix_str[w]),
            "label_distinct": len(label_str[w]),
            "label_coverage": coverage(label_str[w]),
            "label_top": top(label_str[w]),
            "unresolved_head_distinct": {k: len(c) for k, c in heads[w].items()},
            "unresolved_head_top": {k: top(c) for k, c in heads[w].items()},
        }
    all_suffix = suffix_str["statement"] + suffix_str["proof"]
    all_label = label_str["statement"] + label_str["proof"]
    tot_w = sum(widths.values())
    out = {
        "_doc": "M6 of doc/v5d-tokenizer-proposal-2026-09-29. NOT A GATED MEASUREMENT. Identifier "
                "classes are lexical plus the elaborator's .ilean references: a lower bound on "
                "labels found by position, and a suffix is any dotted piece after a written name's "
                "first piece. tt_units is the length type_tok.py's streams give the same lexemes.",
        "provenance": provenance(a, t0),
        "rows": n,
        "rows_by_library": dict(sorted(lib_rows.items())),
        "stream": stream,
        "rows_with_frac": {k: v / max(1, n) for k, v in sorted(rows_with.items())},
        "per_row": {k: nt.quantiles(v) for k, v in sorted(per_row.items())},
        "suffix_pieces_per_row_by_library": {lib: lib_suffix[lib] / max(1, c)
                                             for lib, c in sorted(lib_rows.items())},
        "suffix_all_distinct": len(all_suffix),
        "suffix_all_coverage": coverage(all_suffix),
        "suffix_all_top": top(all_suffix, 60),
        "suffix_resolved_const_top": top(suffix_const, 30),
        "suffix_nonbase_consts_per_row": nt.quantiles(suffix_nonbase_row),
        "base_widening": {
            "_doc": "BASE as the row's depth-1 deps, and the same widened by every constant a "
                    "field suffix or a (non-named-argument) label resolves to that is not a dep",
            "deps": nt.quantiles(k_before), "extra": nt.quantiles(k_extra),
            "widened": nt.quantiles(k_after),
            "rows_over": {str(k): {"before": sum(x > k for x in k_before) / max(1, n),
                                   "after": sum(x > k for x in k_after) / max(1, n)}
                          for k in (32, 64, 128, 208)}},
        "label_nonarg_distinct": len(label_str_nonarg),
        "label_nonarg_coverage": coverage(label_str_nonarg),
        "label_nonarg_top": top(label_str_nonarg, 40),
        "label_all_distinct": len(all_label),
        "label_all_coverage": coverage(all_label),
        "label_all_top": top(all_label, 60),
        "texts_with_a_double_quote": dict(sorted(raw_quote.items())),
        "strings": {"n": len(str_len), "content_chars": nt.quantiles(str_len) if str_len else {},
                    "content_chars_total": sum(str_len),
                    "distinct_chars": len(str_chars),
                    "non_ascii_chars": sorted(c for c in str_chars if ord(c) > 127)[:80]},
        "numerals": {"by_length": {str(k): v for k, v in sorted(num_len.items())},
                     "non_decimal": num_nondec,
                     "total": sum(num_len.values())},
        "layout": {"breaks": tot_w,
                   "distinct_widths": len(widths),
                   "width_quantiles": nt.quantiles([w for w, c in widths.items() for _ in range(c)])
                   if tot_w else {},
                   "max": max(widths) if widths else 0,
                   "frac_over_32": sum(c for w, c in widths.items() if w > 32) / max(1, tot_w),
                   "frac_over_64": sum(c for w, c in widths.items() if w > 64) / max(1, tot_w),
                   "odd_frac": sum(c for w, c in widths.items() if w % 2) / max(1, tot_w)},
        "statement_layout": {"breaks": sum(stmt_widths.values()),
                             "rows_multiline_frac": stmt_multiline / max(1, n),
                             "breaks_per_tt_unit": sum(stmt_widths.values())
                             / max(1, units["statement"]),
                             "distinct_widths": len(stmt_widths),
                             "max": max(stmt_widths) if stmt_widths else 0,
                             "frac_over_64": sum(c for w, c in stmt_widths.items() if w > 64)
                             / max(1, sum(stmt_widths.values()))},
    }
    nt.write(a.out / "inventory.json", out)
    return 0


def provenance(a: argparse.Namespace, t0: float) -> dict[str, Any]:
    rev = subprocess.run(["git", "-C", str(nt.REPO), "rev-parse", "HEAD"], capture_output=True,
                         text=True).stdout.strip()
    man = json.loads((nt.SHARD / "manifest.json").read_text())
    return {"argv": sys.argv[1:], "code_rev": rev,
            "tool_sha": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16],
            "nameless_types_sha": hashlib.sha256(Path(nt.__file__).read_bytes()).hexdigest()[:16],
            "host": os.uname().nodename, "seed": a.seed, "limit": a.limit,
            "elapsed_s": round(time.time() - t0, 1), "corpus_id": man.get("corpus_id"),
            "inputs": {"records": nt.sha_head(nt.RECORDS), "deps": nt.sha_head(nt.DEPS),
                       "names": nt.sha_head(nt.NAMES),
                       "atlas": nt.sha_head(nt.SHARD / "atlas.sqlite")},
            "lexer_ref": nt.LEXER_REF}


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--limit", type=int, default=60000)
    a = p.parse_args(argv)
    return cmd_inventory(a)


if __name__ == "__main__":
    sys.exit(main())
