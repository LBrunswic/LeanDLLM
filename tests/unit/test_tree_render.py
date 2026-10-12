"""`scmd.data.tree.render` (code-tree training D20): field position by SLOT, and the one JSON path.

Two defects tt/lean's gold escape run found in tt/data's renderer (tt/lean 6383356's commit body):

(a) `_cnodes` passed the parent's kind to every child, so the PROJECTED TERM of a `proj` and the
    arguments of a `pipeProj` were written as fields: `(Fin.le_castSucc_iff).2` as
    `(le_castSucc_iff).2`. 18 holes in the 110 gold escape rows; `tests/fixtures/tree_render_field_rows.json`
    holds the 10 rows that carry them. The check is the escape tool's (`tools/measure/tree_escape_gold.py`
    `gold_names`): a hole is in field position exactly when the gold text writes a `.` before it.
(b) `name_json` wrote `[anonymous]` (and a numeric component) as a one-component STRING name, which
    no re-parse is `structEq` to (eq_p 59/110 against 106/110). `to_lean_json` is now
    `scmd.lean.tree_print.oracle_json`, one code path.

No `$data_root`, no Lean, no torch: the fixtures and the committed cst2k artifact only.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from scmd.data.tree import build as B
from scmd.data.tree import leaves as L
from scmd.data.tree import render as R
from scmd.data.tree.types import LEAF_CONST

REPO = Path(__file__).resolve().parents[2]
FIELD_FIX = REPO / "tests" / "fixtures" / "tree_render_field_rows.json"
TRAIN_FIX = REPO / "tests" / "fixtures" / "tree_train_rows.json"


#: `(const id, hole ordinal)` of the 18 holes tt/lean's run counted `render_field_flag_disagrees`
#: (re-derived on node1 2026-10-12 with tree_escape_gold.gold_names over final-aa33f53/rows.jsonl)
THE_18 = ((52906, 17), (57761, 3), (165001, 1), (195877, 7), (195877, 10), (207326, 1), (207326, 5),
          (207326, 12), (207326, 17), (207326, 22), (219505, 6), (219505, 8), (219505, 17), (219505, 19),
          (249638, 4), (391499, 29), (444027, 13), (748755, 2))


@pytest.fixture(scope="module")
def tok():
    from scmd.tok.cst.tokenizer import Cst2k
    return Cst2k.load()


def _build(path: Path, tok):
    doc = json.loads(path.read_text(encoding="utf-8"))
    assert tok.tokenizer_id == doc["tokenizer_id"]
    vocab, _, results = B.build_in_memory(doc["rows"], tok, train=lambda c: True)
    exs = []
    for j, r in enumerate(doc["rows"]):
        packed = results[j][0]
        cols = {f: packed[:, k].tolist() for k, f in enumerate(B.FIELDS[:-2])}
        exs.append(B.to_example(cols, j, int(r["tree"]["c"])))
    return doc, vocab, exs


@pytest.fixture(scope="module")
def field_rows(tok):
    return _build(FIELD_FIX, tok)


@pytest.fixture(scope="module")
def train_rows(tok):
    return _build(TRAIN_FIX, tok)


def _field_audit(doc, vocab, exs, tok):
    """Per constant hole the renderer names outside an escape: `(c, hole, slot key, render's field flag,
    the gold text's field position)`."""
    out = []
    for r, ex in zip(doc["rows"], exs):
        t = r["tree"]
        text, cp = B._cp_map(t["src"].encode(), t["proof_off"])
        vs = L.view_symbols(np.asarray(r["proof"]), tok)
        spans = L.align(vs, text, B._ref_ends(t, cp))
        holes = [(a, b) for (a, b), k in zip(spans, vs.keys) if k == L.HOLE]
        slot_of = {ex.leaf_val[v]: vocab.slot_keys[ex.slot[v]] for v in range(ex.n_nodes)
                   if ex.leaf_kind[v] == LEAF_CONST}

        def names(x, field, c=int(t["c"])):
            a, b = holes[x]
            if x in slot_of:  # an escape's holes are named by its text (`escape_text`), not by a slot
                out.append((c, x, slot_of[x], bool(field), a > 0 and text[a - 1] == "."))
            return text[a:b]
        R.to_plain(ex, vocab, tok=tok, names=names)
    return out


def test_the_18_holes_are_no_longer_fields(field_rows, tok):
    audit = _field_audit(*field_rows, tok)
    wrong = [a for a in audit if a[3] != a[4]]
    assert wrong == []
    got = {(a[0], a[1]): a for a in audit}
    # every one of the 18 is rendered, at the slot the full sidecar puts it, as a term (the fixture's
    # own vocabulary escapes less than the K = 500 one, so it sees 2 more proj#0 holes, also terms)
    assert set(THE_18) <= set(got)
    assert {got[k][2] for k in THE_18} == {"Lean.Parser.Term.proj#0", "Lean.Parser.Term.pipeProj#4.0"}
    assert not any(got[k][3] for k in THE_18)
    # the field children of the same rows stay fields (`.1`/`.2` resolved to `Iff.mp`/`Iff.mpr`, D5)
    assert any(a[2] == "fieldIdx#0" and a[3] for a in audit)


def test_every_fixture_hole_agrees_with_the_gold_text(train_rows, tok):
    """The 34 tree_train rows: proj#0 (172062), proj#2, fieldIdx, dotted heads and tails."""
    audit = _field_audit(*train_rows, tok)
    assert [a for a in audit if a[3] != a[4]] == []
    slots = {a[2] for a in audit}
    assert {"Lean.Parser.Term.proj#0", "Lean.Parser.Term.proj#2", "fieldIdx#0", "⟨dotted⟩#1"} <= slots
    assert all(a[3] for a in audit if a[2] in ("Lean.Parser.Term.proj#2", "fieldIdx#0", "⟨dotted⟩#1"))


def test_444027_renders_the_projected_lemma_by_its_full_name(field_rows, tok):
    """The commit body's example: `Fin.le_castSucc_iff.2 h₁` keeps `Fin.le_castSucc_iff` whole."""
    doc, vocab, exs = field_rows
    j = next(j for j, r in enumerate(doc["rows"]) if int(r["tree"]["c"]) == 444027)
    r, ex = doc["rows"][j], exs[j]
    t = r["tree"]
    text, cp = B._cp_map(t["src"].encode(), t["proof_off"])
    vs = L.view_symbols(np.asarray(r["proof"]), tok)
    spans = L.align(vs, text, B._ref_ends(t, cp))
    holes = [text[a:b] for (a, b), k in zip(spans, vs.keys) if k == L.HOLE]
    plain = R.to_plain(ex, vocab, tok=tok, names=lambda x, field: holes[x].rpartition(".")[2] if field
                       else holes[x])
    assert holes[13] == "Fin.le_castSucc_iff"
    assert "Fin.le_castSucc_iff" in R.plain_text(plain).split()


def test_field_slots_are_the_lean_grammar_s():
    assert R.FIELD_SLOTS == {"Lean.Parser.Term.proj#2", "Lean.Parser.Term.dotIdent#1",
                             "Lean.Parser.Term.pipeProj#2"}


# ── (b) one JSON path ────────────────────────────────────────────────────────────────────────────


def _plains(doc, vocab, exs, tok):
    return [R.to_plain(ex, vocab, tok=tok, names=lambda x, field: f"c{x}") for ex in exs]


def _idents(t, out):
    if t[0] == "node":
        for c in t[2]:
            _idents(c, out)
    elif t[0] == "ident":
        out.append(t)
    return out


def test_to_lean_json_is_oracle_json(train_rows, field_rows, tok):
    from scmd.lean.tree_print import oracle_json
    n_anon = 0
    for built in (train_rows, field_rows):
        for plain in _plains(*built, tok):
            lean = R.to_lean_json(plain)
            assert lean == oracle_json(plain)
            for i in _idents(lean, []):
                assert i[2] != [["s", "[anonymous]"]]          # the two-path version's one-component name
                n_anon += i[2] == []
    assert n_anon > 0                                         # a re-inflated hygieneInfo is on the fixtures


def test_name_json_reads_names_as_lean_prints_them():
    assert R.name_json("[anonymous]") == []
    assert R.name_json("Nat.succ") == [["s", "Nat"], ["s", "succ"]]
    assert R.name_json("_private.Mathlib.X.0.termZ") == [["s", "_private"], ["s", "Mathlib"], ["s", "X"],
                                                         ["n", 0], ["s", "termZ"]]
    assert R.name_json("Mathlib.«term_+_»") == [["s", "Mathlib"], ["s", "term_+_"]]
    assert R.to_lean_json(["node", "_private.M.0.termZ", []]) == \
        ["node", [["s", "_private"], ["s", "M"], ["n", 0], ["s", "termZ"]], []]


def test_importing_render_does_not_load_scmd_lean():
    """M3 imports `scmd.data.tree` and must never import M1 (`test_model_repair.py`): the one path is
    imported at call time."""
    import subprocess
    import sys
    out = subprocess.run([sys.executable, "-c", "import sys, scmd.data.tree.render; "
                          "print([m for m in sys.modules if m.startswith('scmd.lean')])"],
                         capture_output=True, text=True, cwd=str(REPO), check=True).stdout.strip()
    assert out == "[]"
