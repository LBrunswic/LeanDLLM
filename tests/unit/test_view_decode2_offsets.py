"""`decode_proof(offsets=True)`: each id's character range in the decoded text — the map X-073's flat
repair cuts a proof with (a tactic boundary in Lean's coordinates -> a token index to remask from).

Checked against an INDEPENDENT map: `Cst2k.id_offsets` is the ENCODE side's per-id range over the
source text, and the text a proof decodes to is the source byte for byte everywhere but the names
(`test_view_decode2_cst.py`). So every non-name id's decoded piece must be the source's piece at the
encode-side range, and every name slot's range must be its written name. `offsets=False` returns
exactly what `decode_proof` always returned.

`cpu` tier, as cst2k's other tests: a small artifact is written here, no release is read.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from scmd.common.schemas import EOS_ID, PAD_ID  # noqa: E402
from scmd.data.view.assemble2 import IdLayout  # noqa: E402
from scmd.data.view.decode2 import NO_SPAN, Decoded2, decode_proof, token_at_char  # noqa: E402
from scmd.tok.cst.encode import HOLE_ID  # noqa: E402

pytestmark = pytest.mark.cpu_int

from test_tok_cst_tokenizer import TEXTS, _write_artifact  # noqa: E402
from test_view_decode2_cst import _template_merges  # noqa: E402


@pytest.mark.parametrize("fitted", [False, True])
def test_the_decode_side_spans_agree_with_the_encode_side_offsets(tmp_path, fitted):
    base = _write_artifact(tmp_path / "base")
    tok = _write_artifact(tmp_path / "fit", merges=_template_merges(base)) if fitted else base
    for text, refs, locs, tac, kind in TEXTS:
        sym = tok.symbolise(text, refs, locs, tactics=tac, kind=kind)
        ids, holes = tok.encode(sym)
        got_text, spans = tok.decode_spans(ids, sym.hole_text)
        assert got_text == text == tok.decode(ids, sym.hole_text)
        enc = tok.id_offsets(sym)
        hole_at = [p for p, _c in holes]
        for j, x in enumerate(ids):
            a, b = spans[j]
            if x == HOLE_ID:
                assert text[a:b] == sym.hole_text[hole_at.index(j)], "a name's range is its text"
            elif (a, b) != tuple(enc[j]):
                # a template's LOCAL filler: the encode side gives it the placeholder `[end-1, end)`
                # of its template; the decode side gives it its own name's range, inside the
                # template's (which both sides agree on, the line above for the template's id)
                assert _is_filler_placeholder(enc, j), f"id {j} ({x}): {a, b} vs {enc[j]}"
                assert text[a:b] == tok.alphabet.keys[x][1:], "a filler's range is its name"
                t = max(i for i in range(j) if enc[i][1] == enc[j][1] and enc[i][0] < enc[j][0])
                assert spans[t][0] <= a and b <= spans[t][1]


def _is_filler_placeholder(enc, j: int) -> bool:
    """`Cst2k.id_offsets`' filler convention: `[end - 1, end)` of an earlier id's range."""
    a, b = enc[j]
    return b - a == 1 and any(enc[i][1] == b and enc[i][0] < a for i in range(j))


@pytest.mark.parametrize("fitted", [False, True])
def test_decode_proof_offsets_locate_every_piece_of_the_written_text(tmp_path, fitted):
    base = _write_artifact(tmp_path / "base")
    tok = _write_artifact(tmp_path / "fit", merges=_template_merges(base)) if fitted else base
    n_checked = 0
    for text, refs, locs, tac, kind in TEXTS:
        sym = tok.symbolise(text, refs, locs, tactics=tac, kind=kind)
        ids, holes = tok.encode(sym)
        consts = sorted({c for _, c in holes})
        lay = IdLayout(tok.V, 0, 64, 512)
        assembled = list(ids)
        for p, c in holes:
            assembled[p] = lay.v_out + consts.index(c)
        tail = [EOS_ID, PAD_ID, PAD_ID]
        kw = dict(layout=lay, tok=tok, slot_consts=consts, core=(), target=-1,
                  name_parts=lambda c: (("s", "Ns"), ("s", f"c{c}")))
        plain = decode_proof(assembled + tail, **kw)
        d = decode_proof(assembled + tail, offsets=True, **kw)
        assert plain.id_spans is None and plain == Decoded2(d.text, d.names)
        assert (d.text, d.names) == (plain.text, plain.names)
        assert len(d.id_spans) == len(assembled) + len(tail)
        assert d.id_spans[len(assembled):] == (NO_SPAN,) * len(tail)
        enc = tok.id_offsets(sym)
        names = iter(d.names)
        for j, p in enumerate(ids):
            a, b = d.id_spans[j]
            if p == HOLE_ID:
                s_, e_, _c, _h = next(names)
                assert (a, b) == (s_, e_)
            elif not _is_filler_placeholder(enc, j):
                # a template holding a name slot holds its WRITTEN name; put the source's back
                piece, at = [], a
                for (s_, e_, _c, _h), src in zip(d.names, sym.hole_text):
                    if a <= s_ and e_ <= b:
                        piece += [d.text[at:s_], src]
                        at = e_
                piece.append(d.text[at:b])
                assert "".join(piece) == text[enc[j][0]:enc[j][1]], (j, d.text[a:b])
                n_checked += 1
    assert n_checked > 20


def test_the_standin_path_gives_one_range_per_symbol(tmp_path):
    from scmd.data.view.standin import StandinTokenizer

    tok = StandinTokenizer(["by", "\n  ", "simp", " ", "exact", "h"])
    V = len(tok._sym)
    lay = IdLayout(V, 0, 8, 16)
    i = tok._id
    ids = [i["by"], i["\n  "], i["simp"], i["\n  "], i["exact"], i[" "], lay.v_out + 1, EOS_ID, PAD_ID]
    d = decode_proof(ids, layout=lay, tok=tok, slot_consts=[7, 9], core=(), target=-1,
                     name_parts=lambda c: (("s", f"lemma{c}"),), offsets=True)
    pieces = [d.text[a:b] for a, b in d.id_spans[:7]]
    assert "".join(pieces) == d.text
    assert pieces[:6] == ["by", "\n  ", "simp", "\n  ", "exact", " "] and "lemma9" in pieces[6]
    assert d.id_spans[7:] == (NO_SPAN, NO_SPAN)
    # the second tactic starts after "by\n  simp\n  ": the cut keeps ids 0-3 and remasks from 4
    assert token_at_char(d.id_spans, d.text.index("exact")) == 4
    assert token_at_char(d.id_spans, len(d.text)) == 7, "past the text: the <eos> position"


def test_token_at_char_never_keeps_a_token_that_straddles_the_cut():
    spans = ((0, 2), (2, 7), (7, 9), NO_SPAN, (9, 12))
    assert token_at_char(spans, 0) == 0
    assert token_at_char(spans, 2) == 1
    assert token_at_char(spans, 4) == 1, "id 1 holds chars 2-6: cut before it, not after"
    assert token_at_char(spans, 9) == 4
    assert token_at_char(spans, 100) == 5
