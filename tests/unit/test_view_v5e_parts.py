"""The v5e view's parts, each on its own: the tokenizer stand-in's contract, cutoff_v1 and its
negative control (NC-20), the per-load injection (NC-17, NC-18, D1's rule), the popularity-matched
draw, row kinds, the D7 core lists, and the splits' α-classes and effect-size bound (Q5)."""
from __future__ import annotations

import random
from collections import Counter

import pytest

from scmd.data.view import core as C
from scmd.data.view import cutoff as CU
from scmd.data.view import roles as RL
from scmd.data.view import splits2 as S
from scmd.data.view.distract import DrawPool, length_bucket
from scmd.data.view.index import draw_injection, power_of_two_rule
from scmd.data.view.standin import HOLE_ID, SymboliseError, StandinTokenizer
from scmd.data.view.term import Hole


# ---- the tokenizer stand-in (design §3's interface) --------------------------------------------

def test_a_text_round_trips_byte_exact_with_every_reference_a_hole():
    tok = StandinTokenizer.base()
    text = ":= by\n  rw [foo, Nat.succ_le]\n  exact  h₀.symm"
    refs = [(text.index("foo"), text.index("foo") + 3, 11), (text.index("Nat"), text.index(",") + 0 + 13, 12)]
    refs = [(s, e, c) for s, e, c in refs]
    sym = tok.symbolise(text, [(text.index("foo"), text.index("foo") + 3, 11),
                               (text.index("Nat.succ_le"), text.index("Nat.succ_le") + 11, 12),
                               (text.index("symm"), text.index("symm") + 4, 13)])
    ids, holes = tok.encode(sym)
    assert [c for _, c in holes] == [11, 12, 13]
    assert all(ids[p] == HOLE_ID for p, _ in holes)
    assert all(0 <= i < tok.vocab_size for i in ids if i != HOLE_ID)
    back = tok.decode(ids, ["foo", "Nat.succ_le", "symm"])
    assert back == text
    # layout and spacing are byte-exact symbols: a newline with its indent, a run of spaces
    syms = [tok.id_to_symbol(i) for i in ids if i != HOLE_ID]
    assert "\n  " in syms and "  " in syms


def test_a_frozen_stand_in_writes_unk_for_an_unseen_symbol_and_its_id_moves_with_its_inventory():
    tok = StandinTokenizer.base()
    tok.encode(tok.symbolise("a b"))
    tid = tok.tokenizer_id
    tok.freeze()
    ids, _ = tok.encode(tok.symbolise("zzz"))
    assert ids == [tok.unk_id]
    t2 = StandinTokenizer.base()
    t2.encode(t2.symbolise("a b c"))
    assert t2.tokenizer_id != tid


def test_the_stand_in_refuses_a_tab_and_a_noncanonical_local(tmp_path):
    tok = StandinTokenizer.base()
    with pytest.raises(SymboliseError) as e:
        tok.symbolise("a\tb")
    assert e.value.reason == "whitespace_unsupported"
    with pytest.raises(SymboliseError):
        tok.symbolise("(hx : p)", locals_=[(1, 3)])
    tok.symbolise("(h₀ : p) (x_scmdb3 : q)", locals_=[(1, 3), (10, 18)])
    tok.encode(tok.symbolise("x"))
    p = tok.save(tmp_path)
    again = StandinTokenizer.load(p.parent)
    assert again.tokenizer_id == tok.tokenizer_id and again.frozen


def test_a_term_stream_is_symbols_and_holes_as_given():
    tok = StandinTokenizer.base()
    ids, holes = tok.encode(tok.symbolise_term(["(", "%pi", "%d", "x₀", Hole(5), Hole(6), ")"]))
    assert holes == [(4, 5), (5, 6)]
    assert tok.decode(ids, ["A", "B"], family="term") == "( %pi %d x₀ A B )"


# ---- cutoff_v1 ----------------------------------------------------------------------------------

D1 = {0: [10, 11, 12, 13], 1: [10, 20, 21], 2: [30, 31, 0], 3: [40]}


def test_sym_total_deals_round_robin_and_never_shows_a_base_row_the_target_or_a_core_constant():
    ctx = CU.sym_total(0, {1, 2, 3}, d1=lambda r: D1.get(r, []), core={13}, budget=64, seed=7)
    assert set(ctx) == {10, 11, 12, 20, 21, 30, 31, 40}
    assert len(ctx) == len(set(ctx))
    assert not set(ctx) & {0, 1, 2, 3, 13}


def test_sym_total_stops_at_its_budget_and_each_row_takes_its_turn():
    ctx = CU.sym_total(0, {1, 2, 3}, d1=lambda r: D1.get(r, []), budget=4, seed=1)
    assert len(ctx) == 4
    owners = []
    for x in ctx:
        owners.append(next(r for r in (0, 1, 2, 3) if x in D1[r]))
    assert len(set(owners)) == 4                     # one from each row before any row's second


def test_nc20_the_context_ignores_which_base_rows_are_gold_and_how_base_is_handed_over():
    """The cutoff takes BASE as an unordered set and nothing about the proof: permuting the gold
    labels inside BASE, or its order, leaves the context byte-identical."""
    rng = random.Random(0)
    d1 = {r: rng.sample(range(100, 400), 12) for r in range(40)}
    for trial in range(50):
        base = rng.sample(range(1, 40), 10)
        ref = CU.sym_total(0, base, d1=lambda r: d1[r], budget=64, seed=f"s{trial}")
        shuffled = list(base)
        rng.shuffle(shuffled)
        assert CU.sym_total(0, shuffled, d1=lambda r: d1[r], budget=64, seed=f"s{trial}") == ref
        assert CU.sym_total(0, set(shuffled), d1=lambda r: d1[r], budget=64, seed=f"s{trial}") == ref


def test_d1_is_most_specific_first_without_instances_projections_or_itself():
    deg = {1: 50, 2: 3, 3: 3, 4: 1, 5: 0}
    got = CU.d1_ranked(9, [1, 2, 3, 4, 5, 9, 2], excluded=lambda x: x == 5, deg=lambda x: deg.get(x, 0))
    assert got == [4, 2, 3, 1]


def test_p5_is_target_first():
    tr = {0: [10, 11], 1: [20], 10: [50], 11: [], 20: [60]}
    got = CU.p5(0, {1}, type_refs=lambda r: tr.get(r, []), equations=lambda r: [], excluded=lambda x: False,
                k=3)
    assert got[:2] == [10, 11]


# ---- index tokens --------------------------------------------------------------------------------

def test_the_injection_is_injective_and_shown_constants_never_overflow():
    shown = list(range(100, 228))
    inj = draw_injection(shown, in_target=range(300, 500), others=range(500, 900), H=512, seed=3)
    assert len(set(inj.handle.values())) == len(inj.handle) == 512
    assert all(c in inj.handle for c in shown)                          # NC-18
    assert all(c in inj.handle for c in range(300, 500))                # the target before the rest
    assert len(inj.overflow) == 128 + 200 + 400 - 512
    assert inj.overflow <= set(range(500, 900))


def test_nc17_a_constant_has_no_stable_index_across_loads():
    hs = {draw_injection([7], (), range(20, 60), H=512, seed=s).handle[7] for s in range(200)}
    assert len(hs) > 150


def test_d1s_rule_picks_the_smallest_power_of_two_at_or_above_400_under_the_bound():
    assert power_of_two_rule({256: 0.0, 512: 0.0008, 1024: 0.0}) == 512
    assert power_of_two_rule({512: 0.01, 1024: 0.0}) == 1024
    assert power_of_two_rule({512: 0.01}) is None


# ---- the popularity-matched draw ------------------------------------------------------------------

def _pool(**kw):
    members = list(range(1, 201))
    strata = {c: (2 if c <= 100 else 3, length_bucket(16 if c % 2 else 70)) for c in members}
    weight = {c: (50 if c in (2, 4) else 1) for c in members}
    return DrawPool(members, weight, lambda c: strata[c], **kw), strata


def test_f_draws_one_distractor_per_gold_stratum_and_at_least_eight():
    pool, strata = _pool()
    rng = random.Random(0)
    d = pool.draw(999, [2, 101], rng=rng, how="F")
    assert len(d) == 8 and not {2, 101, 999} & set(d)
    assert strata[d[0]] == strata[2] and strata[d[1]] == strata[101]
    d = pool.draw(999, list(range(3, 23, 2)), rng=rng, how="F")
    assert len(d) == 10


def test_f_is_popularity_weighted_and_u_is_not():
    pool, _ = _pool()
    f, u = Counter(), Counter()
    for s in range(3000):
        f.update(pool.draw(999, [6], rng=random.Random(s), how="F", limit=1))
        u.update(pool.draw(999, [6], rng=random.Random(s), how="U", limit=1))
    assert f[2] + f[4] > 0.5 * sum(f.values())          # 100 of 147 units of weight in the stratum
    assert u[2] + u[4] < 0.1 * sum(u.values())


def test_a_draw_never_takes_a_core_constant_and_counts_its_fallbacks():
    pool, _ = _pool()
    d = pool.draw(999, [2], rng=random.Random(1), how="F", exclude=set(range(1, 101)))
    assert not set(d) & set(range(1, 101))
    assert sum(pool.fallbacks.values()) > 0


def test_the_retrieval_hard_tier_scores_by_shared_type_references():
    refs = {c: ([7, 8] if c in (11, 13) else [9]) for c in range(1, 201)}
    refs[999] = [7, 8]
    pool, _ = _pool(type_refs=lambda c: refs.get(c, []))
    d = pool.draw(999, [1], rng=random.Random(0), how="H_top", limit=1)
    assert d[0] in (11, 13)


# ---- roles ------------------------------------------------------------------------------------

def test_row_kinds_use_the_models_table_and_padding_is_zero():
    f = RL.role_of
    assert f("thm", "premise", is_instance=False, is_projection=False, is_class=False) == RL.THEOREM == 2
    assert f("def", "instance", is_instance=True, is_projection=False, is_class=False) == RL.INSTANCE == 8
    assert f("def", "projection", is_instance=False, is_projection=True, is_class=False) == RL.PROJECTION
    assert f("ctor", "premise", is_instance=False, is_projection=False, is_class=False) == RL.CONSTRUCTOR
    assert f("induct", "class", is_instance=False, is_projection=False, is_class=True) == RL.CLASS
    assert f("induct", "inductive", is_instance=False, is_projection=False, is_class=False) == RL.INDUCTIVE
    assert f("opaque", "definition", is_instance=False, is_projection=False, is_class=False) == RL.AXIOM
    assert f("def", "recursor", is_instance=False, is_projection=False, is_class=False) == RL.OTHER == 10
    assert RL.PAD == 0 and RL.TARGET == 1 and RL.N_ROLES == 11


# ---- the D7 core lists --------------------------------------------------------------------------

def test_core_lists_follow_their_recipes_and_resolve_by_name_and_uid(tmp_path):
    rows = [{"w": [1, 2], "holes": [1, 2, 3]}, {"w": [2], "holes": [2, 3]}, {"w": [3], "holes": [3, 4]}]
    names = {1: "a", 2: "b", 3: "c", 4: "d"}
    lists = C.build_lists(rows, name_of=names, uid_of={c: f"u{c}" for c in names},
                          package_of={1: "mathlib", 2: "lean4", 3: "lean4", 4: "lean4"}, n_train=3,
                          source={"database_id": "x"})
    assert [e["name"] for e in lists["top100"]["constants"]] == ["b", "a", "c"]
    assert [e["name"] for e in lists["lean_core"]["constants"]] == ["c", "b", "d"]
    assert lists["none"]["constants"] == []
    C.write_lists(lists, tmp_path)
    core = C.Core.load(tmp_path / "lean_core.json")
    ids, missing = core.resolve({"c": 30, "b": 20}, {30: "u3", 20: "uX"})
    assert ids == [30, None, None] and missing == ["b", "d"]


# ---- splits ---------------------------------------------------------------------------------------

def _rows():
    rows = []
    for c in range(200):
        rows.append({"c": c, "module": f"Mathlib.M{c % 40}", "name": f"T{c}", "alpha": f"a{c}",
                     "w": [1000 + (c % 37), 2000 + c], "w_premise": [True, True],
                     "w_names": [f"P{c % 37}", f"Q{c}"], "proof_key": f"p{c}"})
    rows[5]["alpha"] = rows[6]["alpha"] = "twin"
    return rows


def test_an_alpha_class_never_straddles_a_split():
    rows = _rows()
    doc = S.assign(rows, seed=1, frac_file=0.2, frac_novel=0.2)
    side = doc["assignment_by_id"]
    for s in S.SPLITS:
        assert side["5"][s] == side["6"][s]
    a = S.audit(rows, doc)
    assert a["v5e.cross_split_alpha_twins"] == 0 and a["v5e.alpha_dups_within_train"] == 0


def test_the_novel_premises_bound_is_an_effect_size():
    assert S.rank_auc(["a", "b"], ["c", "d"]) == 0.0
    assert S.rank_auc(["c", "d"], ["a", "b"]) == 1.0
    assert S.rank_auc(["a", "d"], ["b", "c"]) == 0.5
    doc = S.assign(_rows(), seed=1, frac_novel=0.1)
    st = doc["stats"]
    assert st["novel_premises_auc_deviation"] == round(abs(st["novel_premises_auc"] - 0.5), 6)
    assert st["novel_premises_passes"] == (st["novel_premises_auc_deviation"] <= 0.05)


def test_a_view_whose_rows_another_view_holds_takes_that_views_sides():
    """One database, one split: a tokenizer that refuses a family whole must not move the held-out
    families. Assigned on its own rows, the subset view holds out other families; restricted, it
    keeps the reference's side for every row, and a row the reference lacks is refused."""
    rows = _rows()
    ref = S.assign(rows, seed=1, frac_file=0.2, frac_novel=0.2)
    held = set(ref["held_out_families"])
    # the subset drops every row of the first held-out family
    first = sorted(held)[0]
    sub = [r for r in rows if S.family_of(r["module"]) != first]
    own = S.assign(sub, seed=1, frac_file=0.2, frac_novel=0.2)
    moved = [r["c"] for r in sub if own["assignment_by_id"][str(r["c"])]["file"]
             != ref["assignment_by_id"][str(r["c"])]["file"]]
    assert moved, "the subset's own assignment should move some row (the fixture is built for it)"
    got = S.restrict(ref, sub, source="ref")
    assert all(got["assignment_by_id"][str(r["c"])] == ref["assignment_by_id"][str(r["c"])] for r in sub)
    assert got["stats"]["n_rows"] == len(sub) and got["stats"]["reference_n_rows"] == len(rows)
    assert got["assigned_on"] == "ref" and S.audit(sub, got)["v5e.cross_split_alpha_twins"] == 0
    with pytest.raises(ValueError, match="no side"):
        S.restrict(ref, rows + [dict(rows[0], c=999)], source="ref")
