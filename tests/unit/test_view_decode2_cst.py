"""`decode2` through cst2k's interface (design §3): `name_slots` finds every name a proof holds, the
fillers of a fitted template included, and `decode(ids, filled)` writes the text around them. A
decoded proof is the source text with each name written as its constant's; nothing else moves.

`cpu` tier, as cst2k's other tests: the artifact is a small one written here (its token table, base
symbols and merges), so no release is read.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from scmd.data.view.assemble2 import IdLayout  # noqa: E402
from scmd.data.view.decode2 import decode_proof  # noqa: E402
from scmd.tok.cst.encode import NAME_CHAR  # noqa: E402
from scmd.tok.render import PointerError  # noqa: E402

pytestmark = pytest.mark.cpu_int

from test_tok_cst_tokenizer import TEXTS, _write_artifact  # noqa: E402


def _template_merges(base) -> list[tuple[str, str]]:
    """Merges that make templates: each character written right before a name, with the name."""
    out = []
    for text, refs, locs, tac, kind in TEXTS:
        v = base.merge_view(base.symbolise(text, refs, locs, tactics=tac, kind=kind))
        for j in range(1, len(v)):
            if v[j] == NAME_CHAR and v[j - 1] != NAME_CHAR and (v[j - 1], NAME_CHAR) not in out:
                out.append((v[j - 1], NAME_CHAR))
    return out


@pytest.mark.parametrize("fitted", [False, True])
def test_a_cst2k_proof_decodes_with_every_name_slot_filled(tmp_path, fitted):
    base = _write_artifact(tmp_path / "base")
    tok = _write_artifact(tmp_path / "fit", merges=_template_merges(base)) if fitted else base
    n_templates = 0
    for text, refs, locs, tac, kind in TEXTS:
        sym = tok.symbolise(text, refs, locs, tactics=tac, kind=kind)
        ids, holes = tok.encode(sym)
        if not holes:
            continue
        n_templates += sum(1 for x in ids if 0 <= x < tok.V and tok.arity(x) > 0)
        consts = sorted({c for _, c in holes})
        lay = IdLayout(tok.V, 0, 64, 512)
        assembled = list(ids)
        for p, c in holes:
            assembled[p] = lay.v_out + consts.index(c)
        d = decode_proof(assembled, layout=lay, tok=tok, slot_consts=consts, core=(), target=-1,
                         name_parts=lambda c: (("s", "Ns"), ("s", f"c{c}")))
        assert [c for _, _, c, _ in d.names] == [c for _, c in holes]
        # the text around the names is the source's, byte for byte
        back, at = [], 0
        for (s_, e_, _c, how), orig in zip(d.names, sym.hole_text):
            assert how == "pointer" and d.text[s_:e_] in (f"_root_.Ns.c{_c}", f"c{_c}")
            back.append(d.text[at:s_])
            back.append(orig)
            at = e_
        back.append(d.text[at:])
        assert "".join(back) == text
    if fitted:
        assert n_templates > 0, "no template with a name slot was exercised"


def test_an_index_token_or_an_unassembled_hole_in_a_cst2k_proof_raises(tmp_path):
    tok = _write_artifact(tmp_path / "base")
    text, refs, locs, tac, kind = TEXTS[2]
    ids, holes = tok.encode(tok.symbolise(text, refs, locs, tactics=tac, kind=kind))
    lay = IdLayout(tok.V, 0, 64, 512)
    for bad in (lay.index_base, lay.overflow_id, -1):
        x = list(ids)
        x[holes[0][0]] = bad
        with pytest.raises(PointerError):
            decode_proof(x, layout=lay, tok=tok, slot_consts=[holes[0][1]], core=(), target=-1,
                         name_parts=lambda c: (("s", f"c{c}"),))
