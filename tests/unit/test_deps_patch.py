"""`premise_audit.plan_patch` and `tools/corpus/deps_patch.py` — a patch that cannot drop a row.

Each refusal reason is a rule `build_examples` would otherwise apply to the WHOLE row, so each gets
a case: the test is that the addition is refused, not that the row survives some later filter.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.data import premise_audit as pa                   # noqa: E402
from tools.corpus.deps_patch import decide_all, rewrite     # noqa: E402

POS = {"Mod.early": ("P2M.Sol.S_X", 10), "Mod.late": ("P2M.Sol.S_X", 900),
       "Thm.shim": ("Theorems.Thm_A", 5), "Def.obj": ("Definitions.Def_B", 5)}
TYPED = frozenset({"Mod.early", "Mod.late", "Thm.shim", "Def.obj", "Other.shim", "old_dep"})


def _plan(additions, *, recorded=("old_dep",), proof="by exact Thm.shim (Def.obj old_dep)",
          k_max=208, bank=frozenset()):
    return pa.plan_patch(target="P2MW.t", module="P2M.Sol.S_X", char_start=500, proof=proof,
                         stmt="theorem t : x", recorded=list(recorded), additions=additions,
                         typed=TYPED, bank=bank, positions=POS, k_max=k_max)


def test_real_citations_are_accepted_in_order():
    d = _plan(["Thm.shim", "Def.obj"])
    assert d.accepted == ("Thm.shim", "Def.obj") and not d.refused and d.unpointed == ()


def test_an_unrenderable_addition_is_refused_unless_the_bank_has_it():
    assert _plan(["No.type"]).refused == {"No.type": pa.REFUSE_UNRENDERABLE}
    assert _plan(["No.type"], bank=frozenset({"No.type"})).accepted == ("No.type",)


def test_a_later_sibling_and_the_target_itself_are_position_impossible():
    assert _plan(["Mod.late"]).refused == {"Mod.late": pa.REFUSE_POSITION}
    assert _plan(["Mod.early"]).accepted == ("Mod.early",)
    assert pa.plan_patch(target="Mod.early", module="P2M.Sol.S_X", char_start=10, proof="by rfl",
                         stmt="", recorded=[], additions=["Mod.early"], typed=TYPED,
                         bank=frozenset(), positions=POS, k_max=8).refused == {
        "Mod.early": pa.REFUSE_POSITION}


def test_k_max_is_checked_against_the_deps_accepted_so_far():
    d = _plan(["Thm.shim", "Def.obj"], k_max=2)
    assert d.accepted == ("Thm.shim",) and d.refused == {"Def.obj": pa.REFUSE_KMAX}


def test_an_addition_that_would_take_pointers_from_an_existing_dep_is_refused():
    # `shim` is written bare; today it points at the recorded `Other.shim`. Adding `Thm.shim` makes
    # the suffix ambiguous and the builder would label NEITHER — the existing pointer would vanish.
    d = _plan(["Thm.shim"], recorded=("Other.shim",), proof="by exact shim")
    assert d.refused == {"Thm.shim": pa.REFUSE_COLLISION}


def test_an_accepted_but_unwritten_addition_is_reported_unpointed():
    d = _plan(["Def.obj"], proof="by simp")
    assert d.accepted == ("Def.obj",) and d.unpointed == ("Def.obj",)


# ══ the tool: ledger, rewrite, idempotence ═══════════════════════════════════════════════════════


def _delta_row(**kw):
    row = {"n": "P2MW.t", "mod": "P2M.Sol.S_X", "lib": "flt_p2m", "has_rec": True,
           "added": {"Theorems": ["Thm.shim"], "Mathlib": ["mul_comm"]}, "char_start": 500,
           "proof": "by exact Thm.shim (mul_comm old_dep)", "stmt": "theorem t : x",
           "rec_deps": ["old_dep"], "uncertain": []}
    row.update(kw)
    return row


def test_only_the_chosen_classes_are_written_and_the_ledger_counts_them():
    dec, led = decide_all([_delta_row(), _delta_row(n="P2MW.u", has_rec=False)],
                          ["Theorems", "Definitions", "private"], typed=TYPED | {"mul_comm"},
                          bank=frozenset(), positions=POS, k_max=208)
    assert list(dec) == [("P2M.Sol.S_X", "P2MW.t")]
    assert dec[("P2M.Sol.S_X", "P2MW.t")].accepted == ("Thm.shim",)
    assert led["by_class"] == {"Theorems": {"proposed": 1, "accepted": 1}}
    assert led["rows_patched"] == {"flt_p2m": 1, "ALL": 1}


def test_rewrite_preserves_fields_stamps_provenance_and_is_idempotent(tmp_path):
    src = tmp_path / "deps.jsonl"
    rec = {"module": "P2M.Sol.S_X", "ok": True, "decls": [
        {"full_name": "P2MW.t", "module": "P2M.Sol.S_X", "deps": ["old_dep"], "n_deps": 1,
         "ambiguous": ["old_dep"], "unconfirmed": ["old_dep"]},
        {"full_name": "P2MW.untouched", "module": "P2M.Sol.S_X", "deps": []}]}
    other = {"module": "Mathlib.X", "decls": [{"full_name": "foo", "deps": ["bar"]}]}
    src.write_text(json.dumps(rec) + "\n" + json.dumps(other) + "\n")
    dec, _ = decide_all([_delta_row()], ["Theorems"], typed=TYPED, bank=frozenset(),
                        positions=POS, k_max=208)
    out = tmp_path / "deps2.jsonl"
    assert rewrite(src, out, dec) == 1
    lines = out.read_text().splitlines()
    d0 = json.loads(lines[0])["decls"][0]
    assert d0["deps"] == ["old_dep", "Thm.shim"] and d0["n_deps"] == 2
    assert d0["ambiguous"] == ["old_dep"] and d0["unconfirmed"] == ["old_dep"]
    assert d0["patched"] == {"by": "deps_patch_v1", "added": ["Thm.shim"]}
    assert lines[1] == json.dumps(other)                    # an untouched line is byte-identical
    out2 = tmp_path / "deps3.jsonl"
    assert rewrite(out, out2, dec) == 0
    assert out2.read_text() == out.read_text()


def test_the_parallel_decision_is_the_serial_one():
    from tools.corpus.deps_patch import decide_parallel
    rows = [_delta_row(n=f"P2MW.t{i}", added={"Theorems": ["Thm.shim"], "Definitions": ["Def.obj"]})
            for i in range(7)] + [_delta_row(n="P2MW.x", has_rec=False)]
    kw = dict(typed=TYPED, bank=frozenset(), positions=POS, k_max=208)
    s_dec, s_led = decide_all(rows, ["Theorems", "Definitions"], **kw)
    p_dec, p_led = decide_parallel(rows, ["Theorems", "Definitions"], workers=2, **kw)
    assert p_dec == s_dec and p_led == s_led
