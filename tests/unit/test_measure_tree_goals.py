"""X-064 M3/M4 reducer (`tools/measure/tree_goals.py`): the cut rules, on one real oracle line.

The fixture is `gold:212191` of `Mathlib.Algebra.BigOperators.Intervals` as `scmd-oracle rowcheck`
`"mode": "syntax"` (scmd-bench-tree 7121862, goals "orig") returned it on node1, 2026-10-11:

    := by
      rw [← prod_ite_mem_eq, prod_fin_eq_prod_range]
      apply prod_congr_of_eq_on_inter <;> grind
"""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("tree_goals", ROOT / "tools/measure/tree_goals.py")
T = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T)
ROW = json.loads((ROOT / "tests/fixtures/x064_tree_goals_row.json").read_text(encoding="utf-8"))


def proof():
    return ROW["src"].encode()[ROW["proof_off"]:].decode()


def test_seq_items_reads_the_two_written_tactics():
    seqs = T.seq_items(ROW["syntax"])
    assert len(seqs) == 1
    _, _, items = seqs[0]
    assert [i[1] for i in items] == ["Lean.Parser.Tactic.rwSeq", "Lean.Parser.Tactic.«tactic_<;>_»"]


def test_tail_sites_whole_and_last_with_their_goal_counts():
    ts = T.tail_sites(ROW)
    assert [(t["pos"], t["n_goals_before"], t["text"]) for t in ts] == [
        ("whole", 1, "refine ?_"), ("last", 1, "refine ?_")]
    whole = T.cut_text(ROW, [(ts[0]["s"], ts[0]["e"], ts[0]["text"])])
    assert whole == ":= by\n  refine ?_"
    last = T.cut_text(ROW, [(ts[1]["s"], ts[1]["e"], ts[1]["text"])])
    assert last.endswith("prod_fin_eq_prod_range]\n  refine ?_")


def test_term_sites_drop_rw_lemma_slots_and_mark_safety():
    sites = T.term_sites(ROW)
    # the two rw rules are excluded; `prod_congr_of_eq_on_inter` (under `apply`, the LAST item) stays
    assert [(ROW["src"].encode()[s["s"]:s["e"]].decode(), s["safe"], s["in_tactic"]) for s in sites] == [
        ("prod_congr_of_eq_on_inter", True, True)]


def test_inserted_offsets_follow_earlier_replacements():
    a = {"s": 10, "e": 20, "text": "refine ?_"}       # shrinks by 1 byte
    b = {"s": 30, "e": 32, "text": "?_"}
    assert T.inserted_offsets([b, a]) == [10 + 7, 30 - 1]
    bul = {"s": 5, "e": 9, "text": "· refine ?_\n  · refine ?_"}
    offs = T.inserted_offsets([bul])
    assert [bul["text"].encode()[o - 5:o - 5 + 2] for o in offs] == [b"?_", b"?_"]


def test_tail_text_bullets_for_several_goals_at_line_start():
    s = ROW["src"].encode().index(b"apply")
    text, holes, spell = T.tail_text(ROW, s, 3)
    assert (holes, spell) == (3, "bullets")
    assert text == "· refine ?_\n  · refine ?_\n  · refine ?_"
    assert T.tail_text(ROW, s, 1) == ("refine ?_", 1, "refine")


def test_gold_reference_for_a_tactic_site_is_its_goals_before():
    ts = T.tail_sites(ROW)
    ref = T.gold_reference(ROW, ts[1])
    g = T.goal_at(ROW, ts[1]["s"], ts[1]["item_e"], ts[1]["item_kind"])
    assert ref == g["before"] and len(ref) == 1 and "⊢" in ref[0]


def test_norm_and_drop_case():
    assert T.norm("a\n  b   c") == "a b c"
    assert T.drop_case("case h\nx : T\n⊢ P") == T.norm("x : T\n⊢ P")


def test_quantile_nearest_rank():
    assert T.q([1, 2, 3, 4], 0.5) == 2 and T.q([1, 2, 3, 4], 0.99) == 4
