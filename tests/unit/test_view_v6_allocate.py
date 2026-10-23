"""A6's dynamic vocabulary, the data half (X-083 phase 1): `scmd.data.view.allocate`.

What is asserted, on hand-built examples (`allocate` alone), on a hand-built linked shard with real
cst2k-shaped token classes (`DvSerializer`), and on `build_view(v6_slices=True)` (the v6 fixture):

  * D1/D2: one id family; the ids are dense and their first occurrences increase (DV1);
  * D3: each id's first occurrence is its declaration — a shown entry's head or a binder — and a
    constant named but not shown is `undeclared_constant` (or `use_before_declaration`);
  * D4: a local's identity is its binder key, never its name: two sibling `x₁` binders are two ids,
    a statement binder the proof uses keeps its statement id, a term stream's `%v x %^ 1` reaches
    the shadowed binder;
  * D5: the proof's ids are exactly `k_pre … k−1`;
  * D7: `k > capacity` is `dynamic_capacity`;
  * D8: entries in dependency order, ties by the shuffle; a cycle is counted;
  * Q4 under Q2 (b): permuting independent shown entries renumbers the ids by ONE bijection, applied
    consistently to every occurrence (target and proof included);
  * the dump's records pass DV1/DV2/DV3/SegOrder as `lc check view` states them (re-checked here in
    Python on the fixture), and nothing in `scmd/` imports the module (inert).
"""
from __future__ import annotations

import json
import random
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import pytest

from scmd.data.view import roles as RL
from scmd.data.view.allocate import (AllocationError, DvSerializer, DvTokens, Entry, LocalOcc, Segment,
                                     allocate, d8_order, dump_record, linked_locals, print_locals, term_locals)
from scmd.data.view.shard2 import HOLE_ID as H
from scmd.data.view.shard2 import ExampleRec, Shard2, ShardWriter, UniverseRec

REPO = Path(__file__).resolve().parents[2]
L = LocalOcc


def seg(label, n, consts=None, locs=(), head=None):
    return Segment(label, n, dict(consts or {}), list(locs), head)


def dv_ok(a) -> None:
    """DV1 (dense, first occurrences increasing), DV2's DeclaredFirst, and `decl_of` consistent."""
    seen: dict[int, int] = {}
    for p, d in enumerate(a.dyn):
        if d < 0:
            continue
        if d not in seen:
            assert d == len(seen), f"id {d} first at {p}, expected {len(seen)}"
            assert a.is_decl[p], f"first occurrence of {d} at {p} is not its declaration"
            seen[d] = p
        else:
            assert not a.is_decl[p]
        assert a.decl_of[p] == seen[d]
    assert len(seen) == a.k


def ex_basic():
    # entry 0 presents 11; entry 1 presents 10 and names 11, binds `a`; target binds row:0 and names
    # 10; proof uses row:0 (a statement binder), binds row:1 (hyp) and names 11
    return [seg("slot:0", 2, {0: 11}, head=11),
            seg("context:1", 4, {0: 10, 2: 11}, [L(1, "a", True), L(3, "a", False)], head=10),
            seg("target", 5, {1: 10}, [L(0, ("row", 0), True), L(3, ("row", 0), False)]),
            seg("proof", 4, {2: 11}, [L(0, ("row", 0), False), L(1, ("row", 1), True, "hyp"),
                                       L(3, ("row", 1), False, "hyp")])]


# ── D1–D5, D7 on hand-built examples ─────────────────────────────────────────────────────────────

def test_ids_are_dense_in_first_occurrence_order_and_declared_first():
    a = allocate(ex_basic(), kind_of=lambda c: "type" if c == 11 else "constant")
    dv_ok(a)
    assert not a.refused and a.k == 5 and a.k_pre == 4
    assert [d for d in a.dyn if d >= 0] == [0, 1, 2, 0, 2, 3, 1, 3, 3, 4, 0, 4]
    assert a.entity_kind == ["type", "constant", "term", "term", "hyp"]
    # the kind is the entity's, never the id's: every occurrence carries its entity's kind
    assert all(a.kind[p] == a.entity_kind[d] for p, d in enumerate(a.dyn) if d >= 0)
    # D5 / DV4: the ids first occurring in the proof are exactly k_pre … k−1
    first_in_proof = {d for p, d in enumerate(a.dyn) if d >= 0 and a.is_decl[p] and a.labels[a.seg[p]] == "proof"}
    assert first_in_proof == set(range(a.k_pre, a.k))


def test_a_constant_named_and_not_shown_is_refused_never_numbered():
    segs = ex_basic()
    segs[2] = seg("target", 5, {1: 10, 2: 99}, segs[2].locals)
    a = allocate(segs)
    assert a.reasons == ("undeclared_constant",) and a.dyn[2 + 4 + 2] == -1
    # named before the entry that shows it: use before declaration (D3), not undeclared
    segs = ex_basic()
    segs[0], segs[1] = seg("slot:0", 3, {0: 10, 2: 11}, head=10), seg("slot:1", 1, {0: 11}, head=11)
    assert allocate(segs).reasons == ("use_before_declaration",)


def test_locals_are_keyed_by_binder_not_name_D4():
    # two sibling binders printed alike (`x₁`) are two entities; a shadowing binder is a fresh id
    segs = [seg("target", 1), seg("proof", 4, {}, [L(0, ("row", 1), True), L(1, ("row", 1), False),
                                                   L(2, ("row", 3), True), L(3, ("row", 3), False)])]
    a = allocate(segs)
    assert [d for d in a.dyn if d >= 0] == [0, 0, 1, 1] and a.k == 2
    # a use with no binder before it, a second binder for one key, a local the data does not link
    assert allocate([seg("target", 1), seg("proof", 1, {}, [L(0, "z", False)])]).reasons == ("undeclared_local",)
    assert allocate([seg("target", 2, {}, [L(0, "z", True), L(1, "z", True)]), seg("proof", 1)]).reasons == \
        ("double_binder",)
    assert allocate([seg("target", 1), seg("proof", 1, {}, [L(0, None, False)])]).reasons == ("unlinked_local",)


def test_capacity_is_one_number_D7():
    a = allocate(ex_basic(), capacity=5)
    assert not a.refused
    a = allocate(ex_basic(), capacity=4)
    assert a.reasons == ("dynamic_capacity",) and a.refusals["dynamic_capacity"] == 1 and a.k == 5


def test_the_serialisation_must_be_D8s():
    with pytest.raises(AllocationError, match="D8"):
        allocate([seg("target", 1), seg("slot:0", 1, {0: 1}, head=1), seg("proof", 1)])
    with pytest.raises(AllocationError, match="does not begin with its head"):
        allocate([seg("slot:0", 2, {1: 1}, head=1), seg("target", 1), seg("proof", 1)])


# ── D8's order ──────────────────────────────────────────────────────────────────────────────────

def test_d8_order_puts_what_a_statement_names_first_ties_by_the_shuffle():
    es = [Entry(1, frozenset({2}), (0, 0)), Entry(2, frozenset(), (1, 0)), Entry(3, frozenset(), (2, 0)),
          Entry(4, frozenset({3, 2}), (3, 0))]
    order, broken = d8_order(es)
    assert [e.head for e in order] == [2, 1, 3, 4] and broken == 0
    order, broken = d8_order([Entry(1, frozenset({2}), (0,)), Entry(2, frozenset({1}), (1,))])
    assert broken == 1 and [e.head for e in order] == [1, 2]
    # a statement naming its own head is no dependency (an equation lemma names its definition)
    assert d8_order([Entry(5, frozenset({5}), (0,))])[1] == 0


def _independent(perm):
    """Three shown entries that name nothing among themselves, each binding a local, in the order
    `perm`; the target and the proof name all three and bind their own locals."""
    entries = [Entry(h, frozenset(), (r,), payload=seg("", 3, {0: h, 2: 7}, [L(1, ("e", h), True)], head=h))
               for h, r in zip((10, 20, 30), perm)]
    order, _ = d8_order(entries)
    segs = [Segment(f"slot:{j}", e.payload.n, e.payload.consts, e.payload.locals, e.head) for j, e in enumerate(order)]
    return [seg("slot:9", 1, {0: 7}, head=7)] + segs + [
        seg("target", 4, {0: 30, 1: 10, 3: 20}, [L(2, ("row", 0), True)]),
        seg("proof", 5, {0: 20, 1: 10, 4: 30}, [L(2, ("row", 0), False), L(3, ("row", 1), True)])]


def test_a_permutation_of_independent_entries_renumbers_by_one_bijection_Q4():
    base = allocate(_independent((0, 1, 2)))
    dv_ok(base)
    for perm in ((2, 0, 1), (1, 2, 0), (2, 1, 0)):
        b = allocate(_independent(perm))
        dv_ok(b)
        assert b.k == base.k and not b.refused
        sigma = {base.entity.index(e): b.entity.index(e) for e in base.entity}
        assert sorted(sigma.values()) == list(range(base.k))
        assert sigma != {d: d for d in sigma}           # the ids did move
        for lab in ("target", "proof"):
            assert b.ids_of(lab) == [sigma[d] for d in base.ids_of(lab)]
        # each entry, wherever it now stands, carries its ids under the same bijection
        for h in (10, 20, 30):
            ja = next(j for j, s in enumerate(_independent((0, 1, 2))) if s.head == h)
            jb = next(j for j, s in enumerate(_independent(perm)) if s.head == h)
            assert b.ids_of(b.labels[jb]) == [sigma[d] for d in base.ids_of(base.labels[ja])]


# ── the three ways a stream says which binder a local is ─────────────────────────────────────────

KEYS = ["<pad>", "<mask>", "<target>", "<base>", "<premise>", "<proof>", "<eos>", "<unk>", "⟨self⟩",
        "s(", "s)", "t%pi", "t%lam", "t%d", "t%v", "t%^", "n0", "n1", "xx₀", "xx₁", "xh₀", "xthis", "s:",
        "s→", "t%eqn", "s_", "srintro", "t%colon", "t%let", "t%nd0"]
K = {k: i for i, k in enumerate(KEYS)}
T = DvTokens.from_keys(KEYS)


def test_term_streams_scope_binders_structurally():
    # ( %pi %d x₀ T ( %pi %d x₀ T ( %v x₀ %^ 1 ) ) ): the inner use with %^ 1 is the OUTER binder;
    # a binder is not in scope in its own type: ( %lam %d x₀ ( %v x₀ ) %v x₀ ) under an outer x₀
    ids = [K["s("], K["t%pi"], K["t%d"], K["xx₀"], H, K["s("], K["t%pi"], K["t%d"], K["xx₀"], H,
           K["s("], K["t%v"], K["xx₀"], K["t%^"], K["n1"], K["s)"], K["s)"], K["s)"]]
    occ, binders = term_locals(ids, T, "s")
    by = {o.pos: o for o in occ}
    assert by[3].binder and by[8].binder and by[3].key != by[8].key
    assert by[12].key == by[3].key and not by[12].binder
    assert [b[1] for b in binders] == [by[3].key, by[8].key]
    ids = [K["s("], K["t%pi"], K["t%d"], K["xx₀"], H,
           K["s("], K["t%lam"], K["t%d"], K["xx₀"], K["t%v"], K["xx₀"], K["t%v"], K["xx₀"], K["s)"], K["s)"]]
    by = {o.pos: o for o in term_locals(ids, T, "s")[0]}
    assert by[10].key == by[3].key and by[12].key == by[8].key
    # a let binds after its value; a truncated stream stops anywhere; a stray local is counted
    ids = [K["s("], K["t%let"], K["xx₁"], H, K["t%v"], K["xx₁"]]
    by = {o.pos: o for o in term_locals(ids, T, "s")[0]}
    assert by[2].binder and by[5].key is None and by[5].why == "unbound_term_variable"


def test_print_and_linked_locals():
    occ = print_locals([K["s("], K["xx₀"], K["s:"], K["xx₀"], K["xh₀"]], T, "e")
    assert [(o.pos, o.binder) for o in occ] == [(1, True), (3, False), (4, True)]
    assert occ[2].kind == "hyp" and occ[0].key == occ[1].key != occ[2].key
    ids = [K["srintro"], K["xx₁"], K["xthis"]]
    occ = linked_locals(ids, [[1, 2, 5, 1]], T, key=lambda idx, isb, nm: (("row", idx), ""))
    assert [(o.pos, o.key, o.binder) for o in occ] == [(1, ("row", 5), True), (2, None, False)]
    assert occ[1].why == "unlinked_local" and occ[1].kind == "hyp"


# ── DvSerializer on a hand-built linked shard ────────────────────────────────────────────────────

def _shard(tmp_path) -> Shard2:
    w = ShardWriter(tmp_path / "v", links=True)
    # ex 0 (print): target `( x₀ : #1 ) : #3 x₀`; proof `rintro x₁ h₀ : #1 x₀ h₀ rintro x₁` with
    # two sibling x₁ binders (idx 1, 3), h₀ (idx 2) and a use of the statement binder (idx 0)
    t0 = [K["s("], K["xx₀"], K["s:"], H, K["s)"], K["s:"], H, K["xx₀"]]
    p0 = [K["srintro"], K["xx₁"], K["xh₀"], K["s:"], H, K["xx₀"], K["xh₀"], K["srintro"], K["xx₁"]]
    pl0 = [1, 2, 1, 1, 2, 3, 2, 1, 5, 6, 0, 0, 6, 7, 2, 0, 8, 9, 3, 1]
    # ex 1 (term): target `( %pi %d h₀ #5 %v h₀ )`, the proof `rintro h₀` a use of statement binder 7
    t1 = [K["s("], K["t%pi"], K["t%d"], K["xh₀"], H, K["t%v"], K["xh₀"], K["s)"]]
    # ex 2: ex 0 with an unlinked `this`
    p2 = p0[:6] + [K["xthis"]]
    for i, (fam, t, th, p, ph, pl, sl) in enumerate((
            (0, t0, [1, 3], p0, [1], pl0, [1, 2, 0, 1, 7, 8, 0, 0]),
            (1, t1, [5], [K["srintro"], K["xh₀"]], [], [1, 2, 7, 0], []),
            (0, t0, [1, 3], p2, [1], pl0[:12], [1, 2, 0, 1, 7, 8, 0, 0]))):
        w.add(ExampleRec(const_id=100 + i, row=i, module=0, family=fam, alpha=bytes([i]) * 16, target=t,
                         target_holes=th, proof=p, proof_holes=ph, w=[1], spans=[], d1=[], trefs=[],
                         proof_links=pl, stmt_links=sl))
    # c=2: a term definition `( %pi %d x₀ #5 ( %pi %d x₀ #5 ( %v x₀ %^ 1 ) ) )` + its %eqn companion 4,
    # `( %lam %d x₀ #2 %v x₀ )`
    own2 = [K["s("], K["t%pi"], K["t%d"], K["xx₀"], H, K["s("], K["t%pi"], K["t%d"], K["xx₀"], H,
            K["s("], K["t%v"], K["xx₀"], K["t%^"], K["n1"], K["s)"], K["s)"], K["s)"]]
    comp4 = [K["s("], K["t%lam"], K["t%d"], K["xx₀"], H, K["t%v"], K["xx₀"], K["s)"]]
    v2 = [H] + own2 + [K["t%eqn"], H] + comp4
    s2 = [1, 1 + len(own2), 1, 2, 3 + len(own2), len(v2), 1, 4]
    uni = [UniverseRec(1, [H, K["s("], K["xx₀"], K["s:"], H, K["s)"], K["s→"], H, K["xx₀"]], [1, 2, 3],
                       RL.THEOREM, 0, 0, 0, [], [], segs=[1, 9, 0, 1]),
           UniverseRec(2, v2, [2, 5, 5, 4, 2], RL.DEFINITION, 1, 1, 1, [], [], segs=s2),
           UniverseRec(3, [H, K["s:"], K["s_"]], [3], RL.THEOREM, 0, 0, 0, [], [], segs=[1, 3, 0, 3]),
           UniverseRec(5, [H, K["s:"], K["s_"]], [5], RL.INDUCTIVE, 0, 0, 0, [], [], segs=[1, 3, 0, 5])]
    consts = {c: {"name": f"C{c}", "role": RL.THEOREM} for c in (1, 2, 3, 4, 5, 100, 101, 102)}
    w.finish(uni, consts, ["M"], {"view": {"view_id": "t", "database_id": "d"}, "tokenizer": {}})
    return Shard2(tmp_path / "v")


def _plan(i, seed=0, epoch=0):
    return SimpleNamespace(const_id=100 + i, slots=(1, 2), tiers=("gold", "distractor"))


def test_the_serialiser_numbers_a_linked_shard(tmp_path):
    s = _shard(tmp_path)
    asm = SimpleNamespace(plan=_plan)
    ref = DvSerializer(s, T, assembler=asm, q5="refuse")
    _, a = ref.allocate(0)
    assert a.reasons == ("undeclared_constant",)     # #3 and #5 are named and not shown
    ser = DvSerializer(s, T, assembler=asm, q5="stub")
    x, a = ser.allocate(0)
    dv_ok(a)
    assert not a.refused and x.diag["stubs"] == 2
    heads = [sg.head for sg in x.segments if sg.head is not None]
    # 2 before 1 (1's statement names 2) and before 4 (its eqn); R13: each stub immediately before
    # the first entry naming it (5 before 2, whose own view names it; 3 before 1)
    assert heads == [5, 2, 3, 1, 4]
    assert [x.tiers[j] for j in (0, 2)] == ["stub", "stub"] and all(x.segments[j].n == 1 for j in (0, 2))
    assert a.entity_kind[a.entity.index(("c", 5))] == "type"
    # the term definition's `%v x₀ %^ 1` is its OUTER binder
    j2 = [sg.head for sg in x.segments].index(2)
    o2 = a.seg_start[j2]
    outer, inner, use = o2 + 1 + 3, o2 + 1 + 8, o2 + 1 + 12
    assert a.is_decl[outer] and a.is_decl[inner] and a.dyn[use] == a.dyn[outer] != a.dyn[inner]
    # D4 across the statement/proof boundary, and two sibling `x₁` binders
    tgt, prf = a.seg_start[a.labels.index("target")], a.seg_start[a.labels.index("proof")]
    assert a.is_decl[tgt + 1] and a.dyn[prf + 5] == a.dyn[tgt + 1]
    assert a.is_decl[prf + 1] and a.is_decl[prf + 8] and a.dyn[prf + 1] != a.dyn[prf + 8]
    assert set(a.ids_of("proof")) - set(range(a.k_pre)) == set(range(a.k_pre, a.k))
    # the term target: the proof's use of statement binder 7 is resolved by name to the target's h₀
    x, a = ser.allocate(1)
    dv_ok(a)
    tgt, prf = a.seg_start[a.labels.index("target")], a.seg_start[a.labels.index("proof")]
    assert x.diag["stmt_binder_by_name"] == 1 and a.dyn[prf + 1] == a.dyn[tgt + 3] and a.is_decl[tgt + 3]
    # an unlinked `this` is refused, never guessed
    assert ser.allocate(2)[1].reasons == ("unlinked_local",)


def test_geometry_cuts_before_numbering(tmp_path):
    s = _shard(tmp_path)
    ser = DvSerializer(s, T, assembler=SimpleNamespace(plan=_plan), q5="stub", geometry=(4, 6, 3))
    x, a = ser.allocate(0)
    dv_ok(a)
    assert x.diag["target_cut"] == 1 and x.diag["proof_cut"] == 1 and x.diag["slot_cut"] >= 1
    assert x.diag["companions_cut"] == 1                  # slot 2's companion starts past lp = 6
    assert a.labels.count("target") == 1 and len([1 for p in range(len(a.dyn)) if a.labels[a.seg[p]] == "proof"]) == 3


def test_closure_shows_what_it_can_and_stubs_the_rest(tmp_path):
    s = _shard(tmp_path)
    x, a = DvSerializer(s, T, assembler=SimpleNamespace(plan=_plan), q5="closure_stub").allocate(0)
    dv_ok(a)
    assert not a.refused and x.diag["closure_added"] == 2 and x.diag.get("stubs", 0) == 0
    assert {sg.head for sg in x.segments if sg.head is not None} == {1, 2, 3, 4, 5}


# ── the v6 fixture (`build_view(v6_slices=True)`) and the dump ───────────────────────────────────

def _fixture(tmp_path):
    pytest.importorskip("torch")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import test_train_v5e as TV
    return TV.build_view(tmp_path / "v6", v6_slices=True)


def check_dump_line(o: dict) -> None:
    """DV1, DV2, DV3 and D8 SegOrder as scmd-bench `certify/README.md` states them, on one record."""
    rank = {"target": 1, "proof": 2}
    occ = o["occ"]
    last, first, seen_seg = -1, {}, None
    ent_of: dict[int, str] = {}
    id_of: dict[str, int] = {}
    for j, (d, isd, kd, sg, en) in enumerate(occ):
        r = rank.get(sg, 0)
        assert r >= last
        last = r
        starts = r == 0 and sg != seen_seg
        seen_seg = sg if r == 0 else None
        if d is None:
            assert (isd, kd, en) == (0, "plain", None) and not starts
            continue
        assert o["entities"][en] == kd
        assert ent_of.setdefault(d, en) == en and id_of.setdefault(en, d) == d
        if d not in first:
            assert d == len(first) and isd == 1
            first[d] = j
            if starts:
                assert kd in ("constant", "type")
            elif r < 2:
                assert kd in ("term", "hyp")
        else:
            assert isd == 0
        if starts:
            assert isd == 1 and kd in ("constant", "type")


def test_the_dump_of_the_v6_fixture_is_well_formed(tmp_path):
    from scmd.data.view.allocate import write_dump
    v = _fixture(tmp_path)
    man = write_dump(str(v), str(tmp_path / "dump"), artifact="", rows=None, tokens=DvTokens(local_kind={}),
                     log=lambda *a: None)
    lines = [json.loads(x) for x in (tmp_path / "dump" / "dump.jsonl").read_text().splitlines()]
    assert man["n_examples"] == len(lines) > 0 and man["rows"]["n_drawn"] == len(lines) + sum(man["refusals"].values())
    assert man["q5"] == "stub" and man["batch_hashes"] == [] and "mask" not in lines[0]
    for o in lines:
        check_dump_line(o)
        assert any(x[3] == "target" for x in o["occ"]) and any(x[3] == "proof" for x in o["occ"])
    # an entity key is opaque: no constant id or name appears in it
    assert all(len(k) == 16 for o in lines for k in o["entities"])
    # under `refuse`, the fixture's targets name constants no slot shows: refused and counted
    man = write_dump(str(v), str(tmp_path / "dump-r"), artifact="", rows=None, q5="refuse",
                     tokens=DvTokens(local_kind={}), log=lambda *a: None)
    assert man["refusals"].get("undeclared_constant", 0) > 0


def test_on_the_fixture_shown_entries_begin_with_heads_and_the_self_reference_is_static(tmp_path):
    v = _fixture(tmp_path)
    s = Shard2(v)
    ser = DvSerializer(s, DvTokens(local_kind={}), q5="stub", geometry=(16, 8, 32))
    seen = Counter()
    for i in range(len(s)):
        x, a = ser.allocate(i, seed=1, epoch=3)
        dv_ok(a)
        assert not a.refused
        c_t = int(s.const[i])
        assert ("c", c_t) not in a.entity and x.diag["self_reference_proof"] == 1   # ⟨self⟩ stays static
        for sg in x.segments:
            if sg.head is not None:
                assert sg.consts[0] == sg.head
        # every gold constant is a shown entry (Article 14 under R5's dynamic core)
        heads = {sg.head for sg in x.segments if sg.head is not None and x.tiers[x.segments.index(sg)] == "gold"}
        assert heads == {int(c) for c in s.ex("w", i)}
        seen[x.diag["stubs"] > 0] += 1
    assert seen[True] > 0
    # a pure function of the load: the same load gives the same ids
    a1 = ser.allocate(5, seed=1, epoch=3)[1]
    a2 = ser.allocate(5, seed=1, epoch=3)[1]
    assert a1.dyn == a2.dyn and dump_record("x", a1, salt=b"s") == dump_record("x", a2, salt=b"s")


def test_nothing_imports_the_allocator_but_its_function_local_users():
    """Phase 1 was inert: only `cli2`'s `dv-dump` imported it. Phase 2 adds two importers, each INSIDE a
    function so importing their module does not load it: the data half's `dvlinks` (the build's term
    scoping) and the model half's `decode2.decode_proof_dv` (numbering derived after decoding, Q8 option 1).
    M3 never imports it — the model sees no D-id — and the contract `dv_example` names it in prose only.
    WP-E3 (the integration) adds the fourth, again function-local: M5's A6 training source
    (`scmd/train/dv_source.py`: `DvSerializer`, `assembler_for`, `tokens_for`, the dynamic-card check).
    Read off the import statements (AST), not the text."""
    import ast

    hits = {}
    for p in (REPO / "scmd").rglob("*.py"):
        if p.name == "allocate.py":
            continue
        tree = ast.parse(p.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            mod = None
            if isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                if mod == "scmd.data.view" and any(a.name == "allocate" for a in node.names):
                    mod = "scmd.data.view.allocate"
            elif isinstance(node, ast.Import):
                mod = next((a.name for a in node.names if a.name.endswith("view.allocate")), None)
            if mod == "scmd.data.view.allocate":
                hits.setdefault(p.relative_to(REPO).as_posix(), []).append(node.col_offset)
    assert sorted(hits) == ["scmd/data/view/cli2.py", "scmd/data/view/decode2.py",
                            "scmd/data/view/dvlinks.py", "scmd/train/dv_source.py"], sorted(hits)
    assert all(c > 0 for cs in hits.values() for c in cs), "imported inside a function only"
    assert not any(p.startswith("scmd/model/") for p in hits)
    xsrc = (REPO / "scmd/data/view/dv_example.py").read_text(encoding="utf-8")
    assert not [ln for ln in xsrc.splitlines() if ln.lstrip().startswith(("import scmd", "from scmd"))]


def test_random_examples_stay_dense_under_shuffled_entries():
    rng = random.Random(7)
    for _ in range(50):
        n = rng.randint(1, 6)
        heads = rng.sample(range(10, 40), n)
        es = []
        for r, h in enumerate(heads):
            names = frozenset(x for x in heads if x != h and rng.random() < 0.3 and x < h)
            body = {q + 1: c for q, c in enumerate(sorted(names))}
            es.append(Entry(h, names, (rng.random(),), payload=seg("", 1 + len(body) + 1, {0: h, **body},
                                                               [L(len(body) + 1, ("e", h), True)], head=h)))
        order, broken = d8_order(es)
        assert broken == 0
        segs = [Segment(f"slot:{j}", e.payload.n, e.payload.consts, e.payload.locals, e.head)
                for j, e in enumerate(order)]
        a = allocate(segs + [seg("target", 1, {0: heads[0]}), seg("proof", 2, {1: heads[-1]}, [L(0, "p", True)])])
        dv_ok(a)
        assert not a.refused and a.k == 2 * n + 1 and a.k_pre == 2 * n


def test_a_fitted_view_is_refused_and_cut_lengths_come_from_it_in_base_symbols(tmp_path):
    from scmd.data.view.allocate import FittedCuts, tokens_for
    with pytest.raises(AllocationError, match="BASE-symbol"):
        tokens_for(SimpleNamespace(manifest={"tokenizer": {"stage": "encode", "tokenizer_id": "x"}}), "")
    base = _shard(tmp_path)
    # a "fitted" view of the same rows: id 30 merges two symbols, id 31 is a template `aP` whose name
    # (a filler) follows it; every base id, local row and HOLE_ID is one symbol
    view = [k[:1] for k in KEYS] + ["ab", "aP"]
    w = ShardWriter(tmp_path / "f")
    w.add(ExampleRec(const_id=100, row=0, module=0, family=0, alpha=bytes(16),
                     target=[31, K["xx₀"], 30, H, 30, H], target_holes=[1, 3], proof=[30, 30, 30, H], proof_holes=[1],
                     w=[1], spans=[], d1=[], trefs=[]))
    w.finish([UniverseRec(1, [H, 30, 30, 30], [1], RL.THEOREM, 0, 0, 0, [], [])], {1: {}, 100: {}}, ["M"],
             {"view": {"view_id": "f", "database_id": "d"}, "tokenizer": {}})
    cuts = FittedCuts(Shard2(tmp_path / "f"), view, len(KEYS), (3, 2, 2), "P").bind(base)
    assert cuts.target(0) == 1 + 1 + 2 and cuts.proof(0) == 4 and cuts.slot(1) == 1 + 2
    assert cuts.slot(2) == 2 and cuts.missing["slot"] == 1          # not in the fitted universe: plain lp
    assert cuts.target(1) == 3 and cuts.missing["row"] == 1         # a row the fitted view lacks
    assert cuts.row_refused(0) is None and cuts.row_refused(1) == "not_in_fitted_view"
    _, a1 = DvSerializer(base, T, assembler=SimpleNamespace(plan=_plan), q5="stub", cuts=cuts).allocate(1)
    assert "geometry_refused" in a1.reasons
    x, a = DvSerializer(base, T, assembler=SimpleNamespace(plan=_plan), q5="stub", cuts=cuts).allocate(0)
    dv_ok(a)
    assert a.labels.count("target") == 1 and x.diag["target_cut"] == 1
    assert sum(1 for p in range(len(a.dyn)) if a.labels[a.seg[p]] == "target") == 4


def test_merge_cuts_measure_the_encode_geometry_in_base_symbols():
    """`MergeCuts` re-encodes a base stream with the fitted merges (the encode stage's own path), so
    its fitted length is the encoder's, and a base prefix cut at `L` fitted ids encodes to <= L ids."""
    from scmd.data.view.allocate import MergeCuts
    from scmd.tok.cst.encode import NAME_CHAR, encode_view
    from scmd.tok.cst.tokenizer import Cst2k
    art = REPO / "scmd/tok/artifacts/cst2k_v6"
    if not (art / "tokenizer.json").is_file():
        pytest.skip("no fitted cst2k_v6 artifact in this checkout")
    tok = Cst2k.load(art)
    ix = tok.alphabet.id_of
    keys = ["s(", "s(", "t%univ", "xx_scmdb9", "t%lp", "su₀", "s)", "t%v", "xx₀", "s)", "s(", "t%pi", "t%d",
            "xx₁", "s_", "t%v", "xx₁", "s)"]
    ids = [ix[k] if k in ix else H for k in keys]
    ids[3] = H                                              # a constant's hole inside the `%univ` template
    s = SimpleNamespace(ex=lambda key, i: ids, u=lambda key, c: ids)
    mc = MergeCuts(s, tok, (len(ids), 5, len(ids)), refuse=False, proof_eos=False)
    view = "".join(NAME_CHAR if x == H else tok.token_view[x] for x in ids)
    fill = [x if x == H or tok.token_view[x] == NAME_CHAR else -2 for x in ids]
    fids, toks = encode_view(view, fill, tok.alphabet, tok.merges, tok.token_id)
    want = len(fids)
    assert mc.fitted_len(ids) == want < len(ids)           # the merges do merge this stream
    assert mc.base_cut(ids, want) is None and mc.target(0) is None
    last = 0
    for L in range(1, want):
        b = mc.base_cut(ids, L)
        # the base symbols the first L fitted ids cover: each template's own symbols, each filler one
        cover = sum(1 if t == NAME_CHAR else len(t) - t.count(NAME_CHAR) for t in toks[:L])
        assert b == cover and last <= b < len(ids)
        last = b
    assert mc.slot(7) == mc.base_cut(ids, 5)
    mc2 = MergeCuts(s, tok, (want - 1, 5, 100), refuse=True, proof_eos=True)
    assert mc2.row_refused(0) == "target_over_lt" and mc2.target(0) is None
