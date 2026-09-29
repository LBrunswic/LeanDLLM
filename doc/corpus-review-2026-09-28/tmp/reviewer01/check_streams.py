"""Mechanical cross-check of a dossier's model view against its source + the .ilean ref table.

Expected TARGET  = SOURCE rendering (strip attributes/docstring, flatten whitespace, drop keyword and
                   written name, prefix the full name) of stmt_source with every first-piece ref whose
                   constant is a slot replaced by ⟦Pj⟧.
Expected PROOF   = proof_source with every first-piece ref whose constant is a slot replaced by ⟦Pj⟧.
Prints OK or a unified diff. This is an aid to the hand review, not a substitute: a difference is a
lead to read, and agreement only says the builder did what the ref table says.

usage: python check_streams.py <row> [<row> ...]   (run with PYTHONPATH = the v5c worktree)
"""
import difflib
import json
import re
import sqlite3
import sys

sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.lean.verify import strip_attributes  # noqa: E402
from scmd.data.premise import _KEYWORDS  # noqa: E402

DOSS = "/data/scmd/scratch/v5c-review/dossiers"
DB = "file:/data/scmd/shards/corpus_v5c/atlas.sqlite?mode=ro"
WS = re.compile(r"\s+")


def substitute(text, refs, slots):
    """Replace ref spans (first_piece=1, const in slots) by ⟦Pj⟧, right to left."""
    spans = sorted({(s, e, c) for c, s, e in refs if c in slots}, key=lambda t: -t[0])
    out = text
    for s, e, c in spans:
        w = out[s:e]
        if w.startswith("_root_."):
            pass
        out = out[:s] + f"⟦P{slots[c]}⟧" + out[e:]
    return out


def render_target(full_name, stmt):
    s = WS.sub(" ", strip_attributes(stmt)).strip()
    for kw in _KEYWORDS:
        if s.startswith(kw):
            s = s[len(kw):].lstrip()
            break
    k = 0
    while k < len(s) and not s[k].isspace() and s[k] not in "(:{[⦃":
        k += 1
    rest = s[k:].lstrip()
    return f"{full_name} {rest}" if rest else full_name


def main():
    c = sqlite3.connect(DB, uri=True)
    for arg in sys.argv[1:]:
        d = json.load(open(f"{DOSS}/row_{arg}.json"))
        slots = {}
        for s in d["slots"]:
            slots.setdefault(s["premise"], s["j"])
        refs = list(c.execute('select const, "where", char_start, char_end, first_piece from ref where decl_ord=?',
                              (d["decl_ord"],)))
        st = [(k, s, e) for k, w, s, e, fp in refs if w == "statement" and fp == 1]
        pr = [(k, s, e) for k, w, s, e, fp in refs if w == "proof" and fp == 1]
        exp_t = render_target(d["decl"], substitute(d["stmt_source"] or "", st, slots))
        exp_p = substitute(d["proof_source"] or "", pr, slots)
        for label, exp, got in (("TARGET", exp_t, d["target_model_view"]), ("PROOF", exp_p, d["proof_model_view"])):
            if exp == got:
                print(f"row {arg} {label}: OK ({len(got)} chars)")
            else:
                print(f"row {arg} {label}: DIFF")
                a, b = exp.splitlines(), got.splitlines()
                if len(a) == 1 and len(b) == 1:
                    sm = difflib.SequenceMatcher(None, a[0], b[0], autojunk=False)
                    for op, i1, i2, j1, j2 in sm.get_opcodes():
                        if op != "equal":
                            print(f"   {op}: expected {a[0][max(0,i1-30):i2+30]!r}\n          got      {b[0][max(0,j1-30):j2+30]!r}")
                else:
                    for line in difflib.unified_diff(a, b, "expected", "model_view", lineterm="", n=1):
                        print("   " + line)


main()
