"""A fresh Python decode of random view examples, for `Smoke/Decode.lean` to replay against the
standalone Lean decoder (`Explore.Tok.Decode`) and view reader (`Explore.View.Reader`).

    PYTHONNOUSERSITE=1 PYTHONPATH=/home/maxbrain/LeanDLLM-s50pkg ~/miniconda3/envs/scmd/bin/python \
        tools/py_decode_dump.py [--view DIR] [--release DIR] [--n 2000] [--seed 20261024] [--out TSV]
    ... tools/py_decode_dump.py --unicode-tables      # regenerate Explore/Tok/Unicode.lean

Everything the Python side computes comes from the PRODUCTION code and the RELEASE, never from what
the Lean side reads: `Shard2` (numpy) reads the arrays, `Shard2.tokenizer()` the cst2k artifact
(`tokenizer_id` checked), `scmd.data.view.term.Names` + the release's `constants.jsonl` line `c` give
each constant's name parts (the Lean side parses the VIEW's `consts.jsonl` display names instead), and
the text is `decode2.decode_proof`'s algorithm on a stored stream: `tok.name_slots`, a sentinel decode,
then each slot written by `decode2._name(parts, prev)` (mode `lean`) or `display(user_parts(parts))`
(mode `display`); a term-family stream is `tok.term_text(ids, names)`.

Output: one line per record, tab-separated, every free string hex-encoded UTF-8 (`-` for none / a
refusal), lists comma-separated:

    H  key  value                                                          provenance
    E  i  c  row  module_hex  family  alpha_hex  w  d1  lens  split_hex  name_hex
       (lens = target,target_holes,proof,proof_holes,spans,trefs,stmt_links,proof_links lengths)
    S  i  stream(t|p)  family  ids  holes  slots|-  sentinel_hex|-  lean_hex|-  display_hex|-  err_hex|-
    U  c  pos  role  family  ncomp  comp  view_len  view_holes  segs  segtexts
       (segs = start,end,hole_start,family,const flattened; segtexts = `;`-joined lean_hex|- per segment)
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
VIEW = "/data/scmd/shards/corpus_v6_ml_view"
RELEASE = "/data/scmd-bench/releases/v6a-59a84fd0825ec6e1"
OUT = "/data/scmd/explorer/decode-evidence/py_dump.tsv"
SENT0 = 0xF0000


def hx(s: str | None) -> str:
    return "-" if s is None else s.encode("utf-8").hex()


def csv(xs) -> str:
    return ",".join(str(int(x)) for x in xs)


def unicode_tables(out: Path) -> None:
    import unicodedata

    def ranges(pred):
        rs, s, e = [], None, None
        for v in range(0x110000):
            if pred(chr(v)):
                if s is None:
                    s = v
                e = v
            elif s is not None:
                rs.append((s, e))
                s = None
        if s is not None:
            rs.append((s, e))
        return rs
    tabs = {
        "spaceRanges": ("Python `str.isspace` (one character).", ranges(str.isspace)),
        "closeRanges": ('`unicodedata.category(c) in ("Pe", "Pf")`: close punctuation and final quotes.',
                        ranges(lambda c: unicodedata.category(c) in ("Pe", "Pf"))),
        "scriptNameRanges": ('`unicodedata.name(c, "").startswith(("SUPERSCRIPT", "SUBSCRIPT", "MODIFIER LETTER"))`.',
                             ranges(lambda c: unicodedata.name(c, "").startswith(
                                 ("SUPERSCRIPT", "SUBSCRIPT", "MODIFIER LETTER")))),
    }
    v = sys.version.split()[0]
    lines = [f"""/-!
# Explore.Tok.Unicode — the three Unicode predicates `token_before_dot` reads, as code-point ranges

`scmd/data/view/decode.py:86-122` (`token_before_dot`, `_is_postfix_glyph`) asks Python's `str.isspace`,
`unicodedata.category` and `unicodedata.name`; Lean's core has none of them. These tables are those three
predicates evaluated over every code point by the decoder's own interpreter (Python
{v}, Unicode {unicodedata.unidata_version}, `~/miniconda3/envs/scmd/bin/python`) and written as closed ranges.
GENERATED — regenerate with the snippet in `tools/py_decode_dump.py --unicode-tables`, never edit by hand.
-/

namespace Explore.Tok.Unicode
"""]
    for name, (doc, rs) in tabs.items():
        body = ", ".join(f"(0x{a:X}, 0x{b:X})" for a, b in rs)
        lines.append(f"/-- {doc} -/\ndef {name} : Array (Nat × Nat) := #[{body}]\n")
    lines.append("""/-- Membership in a sorted array of disjoint closed ranges (binary search). -/
def inRanges (rs : Array (Nat × Nat)) (v : Nat) : Bool := Id.run do
  let mut lo := 0
  let mut hi := rs.size
  while lo < hi do
    let mid := (lo + hi) / 2
    let (a, b) := rs[mid]!
    if v < a then hi := mid
    else if b < v then lo := mid + 1
    else return true
  return false

/-- Python's `c.isspace()`. -/
def isSpace (c : Char) : Bool := inRanges spaceRanges c.toNat
/-- `unicodedata.category(c) in ("Pe", "Pf")`. -/
def isClosePunct (c : Char) : Bool := inRanges closeRanges c.toNat
/-- `unicodedata.name(c, "")` starts with SUPERSCRIPT, SUBSCRIPT or MODIFIER LETTER. -/
def isScriptNamed (c : Char) : Bool := inRanges scriptNameRanges c.toNat

end Explore.Tok.Unicode
""")
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {out}")


class ReleaseNames:
    """Constant `c` -> name parts from the RELEASE: `constants.jsonl` line `c` (line = const id) gives
    the name id, `term.Names` (`names.jsonl`, id = line + 1) its parts."""

    def __init__(self, release: str):
        import numpy as np
        from scmd.data.view.term import Names
        p = Path(release) / "constants.jsonl"
        self.mm = np.memmap(p, dtype=np.uint8, mode="r")
        nl = np.flatnonzero(self.mm == 10)
        self.off = np.concatenate([[0], nl + 1]).astype(np.int64)
        self.names = Names(Path(release) / "names.jsonl")
        self._parts: dict[int, tuple] = {}

    def parts(self, c: int) -> tuple:
        got = self._parts.get(c)
        if got is None:
            a, b = int(self.off[c]), int(self.off[c + 1])
            o = json.loads(bytes(self.mm[a:b]))
            if int(o["id"]) != c:
                raise ValueError(f"constants.jsonl line {c} is constant {o['id']}")
            got = self._parts[c] = self.names.parts(int(o["name"]))
        return got


def decode_stored(tok, ids, holes, family, names: ReleaseNames, target: int, mode: str):
    """A stored stream's text: `decode_proof`'s sentinel algorithm, each slot a hole constant (or
    the target for `⟨self⟩`)."""
    from scmd.data.view.decode import display, user_parts
    from scmd.data.view.decode2 import _name
    ids = [int(x) for x in ids]
    slots = list(tok.name_slots(ids))
    consts, h = [], 0
    for j in slots:
        x = ids[j]
        if x == -1:
            consts.append((int(holes[h]), "hole"))
            h += 1
        elif x == tok.self_id:
            consts.append((int(target), "self"))
        else:
            raise ValueError(f"id {x} at {j} in a stored stream")
    if h != len(holes):
        raise ValueError(f"{len(holes)} hole constants for {h} holes")
    if family == 1:
        return slots, None, tok.term_text(ids, [display(user_parts(names.parts(c))) for c, _ in consts])
    fills = [chr(SENT0 + k) for k in range(len(slots))]
    sent = tok.decode(ids, fills)
    chunks, at = [], 0
    for k, (c, how) in enumerate(consts):
        p = sent.index(chr(SENT0 + k), at)
        chunks.append(sent[at:p])
        prev = "".join(chunks)
        parts = names.parts(c)
        if mode == "display":
            rep = display(user_parts(parts)[-1:]) if how == "self" else display(user_parts(parts))
        else:
            rep = display(user_parts(parts)[-1:]) if how == "self" else _name(parts, prev)
        chunks.append(rep)
        at = p + 1
    chunks.append(sent[at:])
    return slots, sent, "".join(chunks)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--view", default=VIEW)
    ap.add_argument("--release", default=RELEASE)
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=20261024)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--unicode-tables", action="store_true")
    a = ap.parse_args()
    if a.unicode_tables:
        unicode_tables(HERE / "Explore" / "Tok" / "Unicode.lean")
        return 0
    from scmd.data.view.shard2 import Shard2
    t0 = time.time()
    sh = Shard2(a.view)
    # the production resolver (`v5e_draw.view_tokenizer`, D27): the manifest's artifact, or this
    # repo's card when that path is gone and the `tokenizer_id` matches
    from scmd.eval.v5e_draw import view_tokenizer
    tok, tok_src = view_tokenizer(sh)
    names = ReleaseNames(a.release)
    splits = json.loads((Path(a.view) / "splits.json").read_text(encoding="utf-8"))["assignment_by_id"]
    n = len(sh)
    pick = sorted(set(random.Random(a.seed).sample(range(n), min(a.n, n))) | {0, n - 1})
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    counts = {"examples": 0, "streams": 0, "stream_refused": 0, "universe": 0, "segments": 0,
              "segment_refused": 0}
    seen_u: set[int] = set()
    with open(out, "w", encoding="utf-8") as fh:
        def put(*fs):
            fh.write("\t".join(str(f) for f in fs) + "\n")
        put("H", "view", hx(str(a.view)))
        put("H", "release", hx(str(a.release)))
        put("H", "tokenizer_id", hx(tok.tokenizer_id))
        put("H", "tokenizer_src", hx(str(tok_src)))
        put("H", "n_examples", n)
        put("H", "seed", a.seed)
        for i in pick:
            c, row, fam = int(sh.const[i]), int(sh.row[i]), int(sh.family[i])
            mod = sh.modules[int(sh.module[i])]
            lens = [len(sh.ex(k, i)) for k in ("target", "target_holes", "proof", "proof_holes", "spans", "trefs")]
            lens += [int(sh.ex_links(k, i).size) for k in ("stmt_links", "proof_links")]
            sp = splits.get(str(c))
            put("E", i, c, row, hx(mod), fam, bytes(sh.alpha[i]).hex(), csv(sh.ex("w", i)), csv(sh.ex("d1", i)),
                csv(lens), hx(None if sp is None else json.dumps(sp, sort_keys=True)),
                hx(str(sh.consts[c]["name"]) if c in sh.consts else None))
            counts["examples"] += 1
            for st, key, fam_s in (("t", "target", fam), ("p", "proof", 0)):
                ids = sh.ex(key, i)
                holes = sh.ex(key + "_holes", i)
                slots = sent = lean = disp = err = None
                try:
                    slots, sent, lean = decode_stored(tok, ids, holes, fam_s, names, c, "lean")
                    _s, _t, disp = decode_stored(tok, ids, holes, fam_s, names, c, "display")
                except Exception as e:      # the refusal is the observation
                    err = f"{type(e).__name__}: {e}"
                    counts["stream_refused"] += 1
                counts["streams"] += 1
                put("S", i, st, fam_s, csv(ids), csv(holes), "-" if slots is None else csv(slots),
                    hx(sent), hx(lean), hx(disp), hx(err))
            # universe: the first W constant and the first D1 constant that have a slot
            for lst in (sh.ex("w", i), sh.ex("d1", i)):
                for u in (int(x) for x in lst):
                    if u in sh.u_pos:
                        if u not in seen_u:
                            seen_u.add(u)
                            j = sh.u_pos[u]
                            view = sh.u("view", u)
                            vh = sh.u("view_holes", u)
                            segs = sh.segments(u)
                            texts = []
                            for (s, e, hs, f, sc) in segs:
                                seg = [int(x) for x in view[s:e]]
                                nh = sum(1 for x in seg if x == -1)
                                try:
                                    _sl, _se, tx = decode_stored(tok, seg, vh[hs:hs + nh], f, names, sc, "lean")
                                    texts.append(hx(tx))
                                except Exception:
                                    texts.append("-")
                                    counts["segment_refused"] += 1
                                counts["segments"] += 1
                            put("U", u, j, int(sh.u_role[j]), int(sh.u_family[j]), int(sh.u_ncomp[j]),
                                int(sh.u_comp[j]), len(view), csv(vh),
                                csv([v for sg in segs for v in sg]), ";".join(texts) if texts else "_")
                            counts["universe"] += 1
                        break
    meta = {"out": str(out), **counts, "seconds": round(time.time() - t0, 1), "view": a.view,
            "release": a.release, "tokenizer_id": tok.tokenizer_id, "tokenizer_src": str(tok_src), "seed": a.seed}
    Path(str(out) + ".meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(json.dumps(meta))
    return 0


if __name__ == "__main__":
    sys.exit(main())
