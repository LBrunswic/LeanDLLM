"""Dump Python's `re.UNICODE` character classes as a range table, for #22's uclass replay.

`Scmd.Verify.UClass` makes the verifier model read the External's own classes: `\\w` (`word`),
`\\d` (`digit`) and `str.isdigit` (`isdigit`). This script writes the classes of THIS interpreter
(the one that ran `diff_textguard.py`: node1's `~/miniconda3/envs/scmd`, CPython 3.13.14, Unicode
15.1.0) as inclusive code-point ranges over the NON-ASCII scalar values (U+0080..U+10FFFF, the
surrogates excluded: they are not Lean `Char`s and cannot occur in UTF-8 text). On ASCII the classes
are fixed by `UClass.ascii`; the script asserts Python agrees there and writes nothing for it.

Each class is decided by the regex engine itself (`re.fullmatch(r"\\w", ch)`, `re.fullmatch(r"\\d", ch)`)
and `ch.isdigit()`, not by a re-implementation. Output, one line per range:

    # comment lines (interpreter, Unicode version, counts)
    w <lo hex> <hi hex>
    d <lo hex> <hi hex>
    i <lo hex> <hi hex>

Read by `Scmd.Evidence.DiffTextGuardU.parseTable`. Run (node1):

    PYTHONNOUSERSITE=1 ~/miniconda3/envs/scmd/bin/python tools/evidence/uclass_table.py --out OUT
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
import unicodedata

WORD = re.compile(r"\w", re.UNICODE)
DIGIT = re.compile(r"\d", re.UNICODE)


def ranges(pred) -> list[tuple[int, int]]:
    out: list[tuple[int, int]] = []
    lo = None
    for c in range(0x80, 0x110000):
        ok = (not 0xD800 <= c <= 0xDFFF) and pred(chr(c))
        if ok and lo is None:
            lo = c
        elif not ok and lo is not None:
            out.append((lo, c - 1))
            lo = None
    if lo is not None:
        out.append((lo, 0x10FFFF))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    for c in range(128):
        ch = chr(c)
        assert bool(WORD.fullmatch(ch)) == (ch.isascii() and (ch.isalnum() or ch == "_")), c
        assert bool(DIGIT.fullmatch(ch)) == ("0" <= ch <= "9"), c
        assert ch.isdigit() == ("0" <= ch <= "9"), c
    tables = {"w": ranges(lambda ch: WORD.fullmatch(ch) is not None),
              "d": ranges(lambda ch: DIGIT.fullmatch(ch) is not None),
              "i": ranges(lambda ch: ch.isdigit())}
    lines = [f"# python {sys.version.split()[0]}; unicodedata {unicodedata.unidata_version}",
             "# classes of U+0080..U+10FFFF (surrogates excluded); ASCII asserted equal to UClass.ascii"]
    for k, rs in tables.items():
        lines.append(f"# {k}: {len(rs)} ranges, {sum(h - l + 1 for l, h in rs)} code points")
    for k, rs in tables.items():
        lines.extend(f"{k} {lo:x} {hi:x}" for lo, hi in rs)
    body = "\n".join(lines) + "\n"
    with open(a.out, "w", encoding="ascii") as fh:
        fh.write(body)
    print(f"{a.out}: sha256 {hashlib.sha256(body.encode()).hexdigest()}; "
          + ", ".join(f"{k} {len(rs)} ranges" for k, rs in tables.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
