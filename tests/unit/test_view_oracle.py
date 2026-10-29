"""`[S43d]`'s gold oracle (`scmd.data.view.oracle`): where each pinned pair stands, and the verdict on
a checked one from Lean's answer. Lean's answers here are written by hand in the shape `scmdb
rowcheck` returns (`["R", …]`/`["T", …]` records, positions in UTF-8 bytes of `src`). The real
round trip through Lean is scmd-bench's lean tier and the measure-tier test below."""
from __future__ import annotations

import copy
import json
import os
import sys
from pathlib import Path

import pytest

from scmd.data.view import oracle as O
from scmd.data.view.decode import Decoded

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_view_build as T  # noqa: E402
from test_view_decode import V, ExactCharTok, _view, parts  # noqa: E402

NAMES = {1: "Mini.double_eq", 2: "Mini.double", 5: "Mini.A.uses_premise", 9: "Mini.Shape.area"}


def name_parts(c):
    return parts(NAMES[c])


def nj(name):
    return [list(p) for p in parts(name)]


def answer(stmt, proof, refs, *, status="alpha", tactics=(), head="theorem uses_premise "):
    """Lean's answer to a request whose decoded texts are `stmt` and `proof`: `refs` are
    `(side, text, name, kind)`, located in the composed source by text."""
    src = head + stmt + O.SEP + proof
    so, po = len(head.encode()), len((head + stmt + O.SEP).encode())
    rs = []
    for side, text, name, kind in refs:
        base = head + stmt + O.SEP if side == "proof" else head
        body = proof if side == "proof" else stmt
        i = len(base) + body.index(text)
        b0 = len(src[:i].encode())
        rs.append(["R", 0, b0, b0 + len(text.encode()), "term", nj(name), False, "original", kind, "", ""])
    ts = []
    for text, kind in tactics:
        i = len(head + stmt + O.SEP) + proof.index(text)
        b0 = len(src[:i].encode())
        ts.append(["T", 0, b0, b0 + len(text.encode()), kind])
    return {"status": status, "detail": "", "src": src, "stmt_off": so, "proof_off": po, "refs": rs,
            "tactics": ts}


STMT = "(x₀ : ℕ) : _root_.Mini.double (x₀ + 1) = 2 * x₀ + 2"
PROOF = ":= by\n  rw [_root_.Mini.double_eq]; omega"
REQ = {"stmt": STMT, "sep": O.SEP, "proof": PROOF, "const": nj("Mini.A.uses_premise")}
TGT = Decoded(STMT, ((11, 11 + len("_root_.Mini.double"), 2),))
PRF = Decoded(PROOF, ((PROOF.index("_root_.Mini.double_eq"), PROOF.index("]"), 1),))
GOOD = [("stmt", "_root_.Mini.double", "Mini.double", "ident"),
        ("proof", "_root_.Mini.double_eq", "Mini.double_eq", "ident")]


def test_an_accepted_row_whose_tokens_resolve_to_their_constants_passes():
    v = O.judge(REQ, answer(STMT, PROOF, GOOD), TGT, PRF, name_parts)
    assert v["ok"] and v["accepted"] and not v["unresolved"] and not v["unpointed"]


def test_a_token_lean_reads_as_another_constant_fails_though_the_type_checks():
    """scmd-bench's mini negative control: `rw [Mini.Shape.area]` for `rw [area_pt]` still closes."""
    swapped = [GOOD[0], ("proof", "_root_.Mini.double_eq", "Mini.Shape.area", "ident")]
    v = O.judge(REQ, answer(STMT, PROOF, swapped), TGT, PRF, name_parts)
    assert v["accepted"] and not v["ok"] and v["unresolved"] == [["proof", 12, 33, "Mini.double_eq"]]


def test_a_denoting_occurrence_without_a_token_fails_and_the_target_itself_does_not():
    proof = ":= by\n  rw [_root_.Mini.double_eq]; exact Mini.Shape.area"
    prf = Decoded(proof, ((proof.index("_root_.Mini.double_eq"), proof.index("]"), 1),))
    req = {**REQ, "proof": proof}
    extra = [*GOOD, ("proof", "Mini.Shape.area", "Mini.Shape.area", "ident")]
    v = O.judge(req, answer(STMT, proof, extra), TGT, prf, name_parts)
    a = proof.index("Mini.Shape.area")
    assert not v["ok"] and v["unpointed"] == [["proof", a, a + 15, "term", "Mini.Shape.area"]]
    proof2 = ":= by\n  rw [_root_.Mini.double_eq]; exact uses_premise"
    prf2 = Decoded(proof2, ((proof2.index("_root_.Mini.double_eq"), proof2.index("]"), 1),))
    rec = [*GOOD, ("proof", "uses_premise", "Mini.A.uses_premise", "ident")]
    v = O.judge({**REQ, "proof": proof2}, answer(STMT, proof2, rec), TGT, prf2, name_parts)
    assert v["ok"]                                  # a recursive call names the target: not BASE


def test_a_case_label_and_a_config_option_are_syntax_in_lean_s_answer_too():
    """The pilot's two failure classes, now classified: `| zero =>` sits in the alternative's
    `null`-kind tactic span, and `+contextual` is a configuration option."""
    proof = ":= by\n  induction x₀ with\n  | zero => simp +contextual [_root_.Mini.double_eq]\n  | succ x₁ h₀ => omega"
    prf = Decoded(proof, ((proof.index("_root_.Mini.double_eq"), proof.index("]"), 1),))
    req = {**REQ, "proof": proof}
    recs = [GOOD[0], ("proof", "_root_.Mini.double_eq", "Mini.double_eq", "ident"),
            ("proof", "zero", "Nat.zero", "ident"), ("proof", "succ", "Nat.succ", "ident"),
            ("proof", "contextual", "Lean.Meta.Simp.Config.contextual", "ident")]
    tac = [("| zero =>", "null"), ("| succ x₁ h₀ =>", "null")]
    v = O.judge(req, answer(STMT, proof, recs, tactics=tac), TGT, prf, name_parts)
    assert v["ok"], v
    v = O.judge(req, answer(STMT, proof, recs, tactics=()), TGT, prf, name_parts)
    assert not v["ok"] and {u[4] for u in v["unpointed"]} == {"zero", "succ"}


def test_a_pointer_lean_records_no_reference_for_resolves_through_its_U_record():
    """GAP-M2-036: inside `aesop (add simp …)` Lean records nothing, so `scmdb rowcheck` answers with a
    `U` record, the identifier resolved by Lean's own resolver. The judge reads it as the reference
    the pointer must resolve to, and without it the pointer is unresolved."""
    proof = ":= by\n  rw [_root_.Mini.double_eq]; aesop (add simp _root_.Mini.Shape.area)"
    a = proof.index("_root_.Mini.Shape.area")
    prf = Decoded(proof, ((proof.index("_root_.Mini.double_eq"), proof.index("]"), 1), (a, a + 22, 9)))
    req = {**REQ, "proof": proof}
    res = answer(STMT, proof, GOOD)
    b0 = len(("theorem uses_premise " + STMT + O.SEP + proof[:a]).encode())
    res["refs"].append(["U", 0, b0, b0 + 22, nj("Mini.Shape.area"), nj("Aesop.Frontend.Parser.featIdent")])
    assert O.judge(req, res, TGT, prf, name_parts)["ok"]
    res["refs"].pop()
    v = O.judge(req, answer(STMT, proof, GOOD), TGT, prf, name_parts)
    assert not v["ok"] and v["unresolved"] == [["proof", a, a + 22, "Mini.Shape.area"]]


def test_a_statement_lean_escaped_is_aligned_back():
    """`escapeScopeTokens` writes a scoped token `F` as `«F»` in the statement Lean reads, so Lean's
    positions in the statement are shifted against the decoded text, and the judge undoes it."""
    stmt = "(F : ℕ) : _root_.Mini.double F = F + F"
    tgt = Decoded(stmt, ((stmt.index("_root_"), stmt.index("_root_") + 18, 2),))
    esc = "(«F» : ℕ) : _root_.Mini.double «F» = «F» + «F»"
    ans = answer(esc, PROOF, [("stmt", "_root_.Mini.double", "Mini.double", "ident"), GOOD[1]])
    assert O.judge({**REQ, "stmt": stmt}, ans, tgt, PRF, name_parts)["ok"]
    # a statement Lean changed beyond «» escapes cannot be aligned, and its tokens do not resolve
    ans = answer(esc.replace("ℕ", "Nat"), PROOF, [("stmt", "_root_.Mini.double", "Mini.double", "ident"),
                                                  GOOD[1]])
    v = O.judge({**REQ, "stmt": stmt}, ans, tgt, PRF, name_parts)
    assert not v["ok"] and v["unresolved"][0][0] == "stmt"


def test_a_rejected_row_fails_with_lean_s_reason():
    v = O.judge(REQ, {**answer(STMT, PROOF, GOOD), "status": "elab_error",
                      "detail": "Invalid alternative name"}, TGT, PRF, name_parts)
    assert not v["ok"] and v["lean"] == "elab_error" and "alternative" in v["detail"]
    assert not O.judge(REQ, {"status": "module_failed"}, TGT, PRF, name_parts)["ok"]


def test_every_pinned_pair_is_located_or_accounted_for(tmp_path):
    doc = copy.deepcopy(T.FIX)
    doc["constants"]["1"]["module"] = "Mini.Defs"
    for c in ("5", "6", "7", "8"):
        doc["constants"][c]["module"] = "Mini.Targets.A"
    layer, tok, _ = _view(tmp_path, doc)
    pins = [{"module": "Mini.Targets.A", "full_name": "Mini.A.uses_premise", "role": 5},   # a view row
            {"module": "Mini.Targets.A", "full_name": "Mini.A.twin", "role": 5},           # not_written
            {"module": "Mini.Targets.A", "full_name": "Mini.A.uses_pt", "role": 5},        # refused by the view
            {"module": "Mini.Defs", "full_name": "Mini.double_eq", "role": 2},             # no text row
            {"module": "Mini.Targets.B", "full_name": "Mini.A.uses_premise", "role": 1}]   # absent
    got = [p.status for p in O.locate(pins, layer, tmp_path)]
    assert got == ["checked", "row_status:not_written", "not_in_view", "no_text_row", "absent_from_database"]


def test_the_measurement_runs_end_to_end_with_lean_s_answers_given(tmp_path):
    doc = copy.deepcopy(T.FIX)
    for c in ("5", "6", "7", "8"):
        doc["constants"][c]["module"] = "Mini.Targets.A"
    layer, tok, _ = _view(tmp_path, doc)
    pins = tmp_path / "pins.json"
    pins.write_text(json.dumps({"seed": 1, "n_pairs": 2, "pairs": [
        {"module": "Mini.Targets.A", "full_name": "Mini.A.uses_premise", "role": 5},
        {"module": "Mini.Targets.A", "full_name": "Mini.A.foo", "role": 5}]}))
    asked = []

    def check(reqs):
        asked.extend(reqs)
        out = []
        for r in reqs:
            refs = [("stmt", "_root_.Mini.double", "Mini.double", "ident")]
            if "double_eq" in r["proof"]:
                refs.append(("proof", "_root_.Mini.double_eq", "Mini.double_eq", "ident"))
            out.append({"id": r["id"], **answer(r["stmt"], r["proof"], refs)})
        return out

    doc = O.run(tmp_path, layer, tok, pins, check)
    assert [r["const"][-1][1] for r in asked] == ["uses_premise", "foo"]
    assert asked[0]["stmt"] == "(x₀ : ℕ) : _root_.Mini.double (x₀ + 1) = 2 * x₀ + 2"
    assert asked[0]["proof"] == ":= by\n  rw [_root_.Mini.double_eq]; omega"
    assert doc["n_checked"] == 2 and doc["gold_render_oracle_frac"] == 1.0
    assert doc["database_id"] == "d" * 64 and doc["format"] == O.FORMAT


@pytest.mark.measure
def test_the_oracle_on_scmd_bench_s_mini_release(tmp_path):
    """The real round trip: a view of scmd-bench's mini release, decoded and checked by Lean
    through `scmdb rowcheck`. The subject is named by SCMD_V5D_ORACLE_MINI=<release>:<checkout>:<spec>.
    With no subject the test FAILS rather than skips (Article 10)."""
    subj = os.environ.get("SCMD_V5D_ORACLE_MINI")
    assert subj, "SCMD_V5D_ORACLE_MINI=<mini release>:<scmd-bench checkout>:<mini spec> is not set"
    release, checkout, spec_path = subj.split(":")
    from scmd.data.view.build import build_view
    from scmd.data.view.source import ScmdbTextLayer
    from scmd.data.view.spec import ViewSpec
    from scmd.lean.v5d_oracle import rowcheck
    layer = ScmdbTextLayer(release)
    spec = ViewSpec.from_dict({"view": {"name": "mini-oracle", "database_id": layer.database_id},
                               "tokenizer": {"key": "char", "certified": False},
                               "geometry": {"lt": 512, "ly": 1024, "lp": 512, "k_choices": [8, 16, 32, 64],
                                            "k_max": 64}, "slots": {"depth2": "anonymous"}})
    tok = ExactCharTok()
    build_view(layer, spec, tok, tmp_path, vocab_size=V, tokenizer_id="t" * 64)
    pins = tmp_path / "pins.json"
    rows = [t for t in layer.db.text_rows() if t["status"] == "ok"]
    pins.write_text(json.dumps({"seed": 0, "n_pairs": len(rows), "pairs": [
        {"module": t["module"], "full_name": layer.name(t["c"]), "role": 0} for t in rows]}))
    doc = O.run(tmp_path, layer, tok, pins,
                lambda reqs: rowcheck(reqs, scmd_bench=checkout, spec=spec_path, jobs=2, cap_gb=6,
                                      slice_cap_gb=10, reserve_gb=8)[0])
    assert doc["n_checked"] >= 10 and doc["gold_render_oracle_frac"] == 1.0, doc["failures"]
