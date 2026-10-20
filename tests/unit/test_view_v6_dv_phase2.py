"""A6's data half, phase 2 (X-083; rulings R13–R15): what the trainer consumes, and the links that
replace every name rule.

  * R13: a stub is placed immediately before the first entry naming it (a target-only stub after every
    entry), and its anchor carries its mention positions in the entries and the target (P-5);
  * the contract (`dv_example.DvExample.check`) holds on every served example of the linked shard and
    of the v6 fixture, and R14's coupling groups are the proof's declaration -> proof uses;
  * V-1 (`universe/view_links`) and V-2 (`examples/stmt_term_links`) are read in place of the name
    rules, and resolve what names cannot (two binders of one name in a term target);
  * A6's own view (dynamic locals): a local no link covers is refused (`unlinked_local`, a helper's
    `aux_unlinked`), never keyed by name;
  * `dvlinks` (the build side): the term spine, structural term links keyed by the database's ids,
    text links onto local symbols (V-3's width-0 declaration token included), a render's links;
  * V-3/V-4's sidecar in scmd-bench's format: loaded with its sha256 checked, turned into inserted
    declaration tokens and helper links, a row with `unlinked_uses` left unlinked (refused downstream),
    and numbered end to end through a dynamic tokenizer;
  * the spec's `[fields]` additions and `[dv]` table, and the shard's optional arrays (absent: as before).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

import test_view_v6_allocate as TA
from scmd.data.view import roles as RL
from scmd.data.view.allocate import (DvSerializer, DvTokens, Entry, Segment, allocate, linked_locals,
                                     place_stubs)
from scmd.data.view.dv_example import RANK_PROOF, DvExample, coupled_units
from scmd.data.view.dvlinks import (AUX_BASE, TERM_INNER_BASE, print_view_links, quads, render_links,
                                    symbol_links, term_links, term_spine)
from scmd.data.view.shard2 import HOLE_ID as H
from scmd.data.view.shard2 import ExampleRec, Shard2, ShardWriter, UniverseRec

K, T = TA.K, TA.T


def _plan(i, seed=0, epoch=0):
    return SimpleNamespace(const_id=100 + i, slots=(1, 2), tiers=("gold", "distractor"))


# ── R13: stub placement and the example contract ────────────────────────────────────────────────

def test_a_stub_precedes_the_first_entry_naming_it():
    e = lambda h, names, t: Entry(h, frozenset(names), (t,))      # noqa: E731
    order = [e(10, (), 0), e(20, (7, 10), 1), e(30, (8, 7), 2)]
    stubs = [Entry(c, frozenset(), (-1, r)) for r, c in enumerate((9, 8, 7))]
    out = [x.head for x in place_stubs(order, stubs)]
    # 7 before 20 (its first namer), 8 before 30, 9 (named by no entry: the target's) after every entry
    assert out == [10, 7, 20, 8, 30, 9]
    assert [x.head for x in place_stubs(order, [])] == [10, 20, 30]


def test_examples_of_the_linked_shard_meet_the_contract(tmp_path):
    s = TA._shard(tmp_path)
    ser = DvSerializer(s, T, assembler=SimpleNamespace(plan=_plan), q5="stub")
    x = ser.example(0)
    assert isinstance(x, DvExample)
    x.check()
    stubs = [a for a in x.anchors if a.source == "stub"]
    assert len(stubs) == 2 and all(a.mentions for a in stubs)
    for a in stubs:
        # a stub's mentions are every non-proof use of it, and none is in the proof
        uses = [p for p, d in enumerate(x.dyn) if d == a.dyn and not x.is_decl[p]]
        assert set(a.mentions) == {p for p in uses if x.rank[p] < RANK_PROOF}
        assert x.entity_const[a.dyn] in (3, 5) and x.entries[a.entry].stub
    # the tokens: an entry's head is the HOLE it was, the proof's tokens are the shard's
    ps, pe = x.span(RANK_PROOF)
    assert x.tok[ps:pe] == [int(t) for t in s.ex("proof", 0)]
    assert all(x.tok[e.start] == H for e in x.entries)
    # R14: the two sibling `x₁` and `h₀` are proof declarations; only those the proof uses couple
    for dp, uses in x.couple:
        assert x.dyn[dp] >= x.k_pre and all(x.decl_of[u] == dp for u in uses)
    units = coupled_units(x.proof_spans, x.couple, (ps, pe))
    assert sorted(p for u in units for p in u) == list(range(ps, pe))
    # a refused load is the Allocation, never an example
    assert ser.example(2).reasons == ("unlinked_local",)


def test_every_example_of_the_v6_fixture_meets_the_contract(tmp_path):
    v = TA._fixture(tmp_path)
    s = Shard2(v)
    ser = DvSerializer(s, DvTokens(local_kind={}), q5="stub", geometry=(16, 8, 32))
    n_stub = 0
    for i in range(len(s)):
        x = ser.example(i, seed=1, epoch=2)
        x.check()
        n_stub += sum(1 for a in x.anchors if a.source == "stub")
        # D8: a stub sits before the first entry naming it
        for j, e in enumerate(x.entries):
            if e.stub:
                d = e.head_dyn
                first_user = min((p for p in range(len(x)) if x.dyn[p] == d and not x.is_decl[p]))
                assert first_user > e.start
                assert x.rank[first_user] == 1 or x.entries[j + 1].start <= first_user
        assert x.proof_spans and all(x.rank[a] == RANK_PROOF for a, _b in x.proof_spans)
    assert n_stub > 0


# ── V-1 / V-2 read in place of the name rules ───────────────────────────────────────────────────

def _linked_shard(tmp_path, *, view_links=True, term_links=True) -> Shard2:
    """`TA._shard`'s examples and universe, with V-1 and V-2 arrays. Example 1's term target binds
    TWO `h₀` (an outer one, statement binder 7, and an inner shadowing one): the proof's use of 7 is
    ambiguous by name and exact by V-2's id."""
    w = ShardWriter(tmp_path / "v", links=True, term_links=term_links, view_links=view_links)
    t0 = [K["s("], K["xx₀"], K["s:"], H, K["s)"], K["s:"], H, K["xx₀"]]
    p0 = [K["srintro"], K["xx₁"], K["xh₀"], K["s:"], H, K["xx₀"], K["xh₀"], K["srintro"], K["xx₁"]]
    pl0 = [1, 2, 1, 1, 2, 3, 2, 1, 5, 6, 0, 0, 6, 7, 2, 0, 8, 9, 3, 1]
    # ( %pi %d h₀ #5 ( %pi %d h₀ #5 %v h₀ ) )
    t1 = [K["s("], K["t%pi"], K["t%d"], K["xh₀"], H, K["s("], K["t%pi"], K["t%d"], K["xh₀"], H,
          K["t%v"], K["xh₀"], K["s)"], K["s)"]]
    tl1 = [3, 4, 7, 1, 8, 9, TERM_INNER_BASE - 1, 1, 11, 12, TERM_INNER_BASE - 1, 0]
    for i, (fam, t, th, p, ph, pl, sl, tl) in enumerate((
            (0, t0, [1, 3], p0, [1], pl0, [1, 2, 0, 1, 7, 8, 0, 0], []),
            (1, t1, [5, 5], [K["srintro"], K["xh₀"]], [], [1, 2, 7, 0], [], tl1))):
        w.add(ExampleRec(const_id=100 + i, row=i, module=0, family=fam, alpha=bytes([i]) * 16, target=t,
                         target_holes=th, proof=p, proof_holes=ph, w=[1], spans=[0, 3, 3, len(p)], d1=[],
                         trefs=[], proof_links=pl, stmt_links=sl, stmt_term_links=tl))
    own2 = [K["s("], K["t%pi"], K["t%d"], K["xx₀"], H, K["s("], K["t%pi"], K["t%d"], K["xx₀"], H,
            K["s("], K["t%v"], K["xx₀"], K["t%^"], K["n1"], K["s)"], K["s)"], K["s)"]]
    comp4 = [K["s("], K["t%lam"], K["t%d"], K["xx₀"], H, K["t%v"], K["xx₀"], K["s)"]]
    v2 = [H] + own2 + [K["t%eqn"], H] + comp4
    st4 = 3 + len(own2)
    s2 = [1, 1 + len(own2), 1, 2, st4, len(v2), 1, 4]
    vl2 = [4, 5, 0, 1, 9, 10, 1, 1, 13, 14, 0, 0, st4 + 3, st4 + 4, 0, 1, st4 + 6, st4 + 7, 0, 0]
    uni = [UniverseRec(1, [H, K["s("], K["xx₀"], K["s:"], H, K["s)"], K["s→"], H, K["xx₀"]], [1, 2, 3],
                       RL.THEOREM, 0, 0, 0, [], [], segs=[1, 9, 0, 1], view_links=[2, 3, 0, 1, 8, 9, 0, 0]),
           UniverseRec(2, v2, [2, 5, 5, 4, 2], RL.DEFINITION, 1, 1, 1, [], [], segs=s2, view_links=vl2),
           UniverseRec(3, [H, K["s:"], K["s_"]], [3], RL.THEOREM, 0, 0, 0, [], [], segs=[1, 3, 0, 3],
                       view_links=[]),
           UniverseRec(5, [H, K["s:"], K["s_"]], [5], RL.INDUCTIVE, 0, 0, 0, [], [], segs=[1, 3, 0, 5],
                       view_links=[])]
    consts = {c: {"name": f"C{c}", "role": RL.THEOREM} for c in (1, 2, 3, 4, 5, 100, 101)}
    w.finish(uni, consts, ["M"], {"view": {"view_id": "t", "database_id": "d"}, "tokenizer": {}})
    return Shard2(tmp_path / "v", verify=True)


def test_v1_and_v2_replace_the_name_rules(tmp_path):
    s = _linked_shard(tmp_path)
    assert s.has_view_links and s.has_term_links
    assert s.u_links(1).tolist() == [[2, 3, 0, 1], [8, 9, 0, 0]]
    ser = DvSerializer(s, T, assembler=SimpleNamespace(plan=_plan), q5="stub")
    x, a = ser.allocate(0)
    TA.dv_ok(a)
    assert not a.refused and x.diag["view_linked_segments"] == 3 and not x.diag.get("print_slot_segments")
    # the term definition's `%v x₀ %^ 1` is its OUTER binder, by the view's own links
    j2 = [sg.head for sg in x.segments].index(2)
    o2 = a.seg_start[j2]
    assert a.dyn[o2 + 13] == a.dyn[o2 + 4] != a.dyn[o2 + 9]
    ser.example(0).check()
    # V-2: the proof's use of statement binder 7 is the OUTER h₀ by id (the name rule is ambiguous)
    x, a = ser.allocate(1)
    TA.dv_ok(a)
    tgt, prf = a.seg_start[a.labels.index("target")], a.seg_start[a.labels.index("proof")]
    assert not a.refused and not x.diag.get("stmt_binder_by_name")
    assert a.dyn[prf + 1] == a.dyn[tgt + 3] != a.dyn[tgt + 8] and a.dyn[tgt + 11] == a.dyn[tgt + 8]
    old = DvSerializer(_linked_shard(tmp_path / "o", view_links=False, term_links=False), T,
                       assembler=SimpleNamespace(plan=_plan), q5="stub")
    assert old.allocate(1)[1].reasons == ("stmt_binder_ambiguous",)


def test_a_dynamic_view_never_keys_a_local_by_name(tmp_path):
    keys = TA.KEYS + ["xx", "xh", "xa"]
    D = DvTokens.from_keys(keys)
    assert D.dynamic and not T.dynamic
    assert D.local_kind[keys.index("xa")] == "constant" and D.local_kind[keys.index("xh")] == "hyp"
    # without V-1 / V-2 every slot-body and term-target local is refused, never keyed by its name
    s = _linked_shard(tmp_path / "a", view_links=False, term_links=False)
    x, a = DvSerializer(s, D, assembler=SimpleNamespace(plan=_plan), q5="stub").allocate(1)
    assert "unlinked_local" in a.reasons
    # with them the same view serves
    s = _linked_shard(tmp_path / "b")
    _x, a = DvSerializer(s, D, assembler=SimpleNamespace(plan=_plan), q5="stub").allocate(0)
    assert not a.refused
    # a helper placeholder no link covers is `aux_unlinked`; linked, it is a constant the proof declares
    xa = keys.index("xa")
    occ = linked_locals([K["srintro"], xa, xa], [], D, key=lambda *a_: (("row", 0), ""))
    assert {o.why for o in occ} == {"aux_unlinked"}
    occ = linked_locals([K["srintro"], xa, xa], [[1, 2, AUX_BASE, 1], [2, 3, AUX_BASE, 0]], D,
                        key=lambda idx, isb, nm: (("row", idx), ""))
    a = allocate([Segment("target", 1), Segment("proof", 3, {}, occ)])
    assert not a.refused and a.entity_kind == ["constant"] and a.k_pre == 0 and a.k == 1


# ── dvlinks (the build side) ────────────────────────────────────────────────────────────────────

def test_the_term_spine_and_structural_links_keyed_by_the_database():
    # ( %pi %d x₀ ( %pi %d x₁ T T ) %colon ( %pi %i h₀ T ( %lam %d x₀ T %v x₀ ) ) )
    keys = ["s(", "t%pi", "t%d", "xx₀", "s(", "t%pi", "t%d", "xx₁", "P", "P", "s)", "t%colon",
            "s(", "t%pi", "t%i", "xh₀", "P", "s(", "t%lam", "t%d", "xx₀", "P", "t%v", "xx₀", "s)", "s)", "s)"]
    assert term_spine(keys) == [3, 15]
    got, cnt = term_links(keys, spine_ids={"x₀": 40, "h₀": 41}, inner_base=TERM_INNER_BASE)
    by = {p: (idx, b) for p, idx, b in got}
    assert by[3] == (40, 1) and by[15] == (41, 1)
    assert by[7][0] == TERM_INNER_BASE - 1 and by[20][0] == TERM_INNER_BASE - 3   # not on the spine
    assert by[23] == (by[20][0], 0)                    # the lambda's x₀ shadows the spine's
    assert cnt["spine_linked"] == 2 and cnt["inner"] == 2
    # without ids: ordinals (a slot segment's V-1)
    got, _ = term_links(keys)
    assert {p: i for p, i, _b in got}[3] == 0 and {p: i for p, i, _b in got}[15] == 2


def test_text_links_land_on_local_symbols_and_a_render_links_by_local_number():
    sym = SimpleNamespace(keys=["s(", "xx₀", "s:", "xthis", "s:", "xx₀", "P"],
                          offs=[(0, 1), (1, 3), (4, 5), (6, 6), (6, 7), (8, 10), (11, 12)])
    got, miss = symbol_links(sym, [(1, 3, 0, 1), (8, 10, 0, 0), (6, 6, -1, 1), (11, 12, 9, 0), (4, 5, 3, 0)])
    assert got == [(1, 0, 1), (5, 0, 0), (3, -1, 1)] and miss == 2
    assert quads(got, {1: 1, 5: 9, 3: 4}, offset=10) == [11, 12, 0, 1, 19, 20, 0, 0, 14, 15, -1, 1]
    r = {"locals": [[1, 3, 0, [["s", "x₀"]], False], [4, 6, 1, [["s", "x₀"]], False],
                    [10, 12, 0, [["s", "x₀"]], False], [14, 16, 1, [["s", "x₀"]], False]], "spans": []}
    # two binders of ONE name are two ids (the render's local number), first occurrence binding
    assert render_links(r) == [(1, 3, 0, 1), (4, 6, 1, 1), (10, 12, 0, 0), (14, 16, 1, 0)]


def test_a_print_views_links_fill_a_missing_binding_occurrence_only_by_a_unique_name():
    # `if h₀ : x₀ = 0 then 0 else h₀`: the release's locals omit the `dite` binder (as Real.log.eq_1's
    # render does); its name has ONE local number, so the occurrence joins it and, being first, binds
    keys = ["s(", "xx₀", "s)", "sif", "xh₀", "s:", "xx₀", "s=", "n0", "selse", "xh₀", "xx₁", "xx₁"]
    offs = [(i * 3, i * 3 + 2) for i in range(len(keys))]
    sym = SimpleNamespace(keys=keys, offs=offs)
    r = {"locals": [[3, 5, 0, [["s", "x₀"]], False], [18, 20, 0, [["s", "x₀"]], False],
                    [30, 32, 1, [["s", "h₀"]], True]], "spans": []}
    got, cnt = print_view_links(sym, r)
    assert got == [(1, 0, 1), (4, 1, 1), (6, 0, 0), (10, 1, 0)]
    # `x₁` has no local number at all: left uncovered (the allocator refuses it), never invented
    assert cnt == {"unmapped": 0, "name_filled": 1, "uncovered": 2}
    # a name with two local numbers is not filled
    r["locals"].append([33, 35, 2, [["s", "h₀"]], True])
    got, cnt = print_view_links(sym, r)
    assert 4 not in {si for si, _i, _b in got} and cnt["name_filled"] == 0


# ── V-3 / V-4: scmd-bench's sidecar ─────────────────────────────────────────────────────────────

def _sidecar(tmp_path, lines) -> tuple[Path, str]:
    p = tmp_path / "links.jsonl"
    p.write_text("".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8")
    return p, hashlib.sha256(p.read_bytes()).hexdigest()


PROOF = "(x₀ : ℕ) : this = go x₀"


def test_the_sidecar_is_loaded_checked_and_turned_into_inserts_and_links(tmp_path):
    """scmd-bench's `scmd-links/1` (`/data/scmd-bench/releases/v6a-59a84fd0825ec6e1-links/README.md`):
    `binder` = [s, e, kind]; a ZERO-WIDTH `anchor` is an insertion point (and a colon-less `suffices`
    also gets its `:`); a named binder's anchor is its own `this` token; `unlinked_uses` leaves the
    row unlinked; a helper used above its declaration refuses the row."""
    from scmd.data.view.build2 import Stats2, ViewBuilder2, load_local_links
    colon = PROOF.index(":", 5)
    this_use = PROOF.index("this")
    go = PROOF.index("go")
    lines = [{"c": 7, "row": 3, "this": [{"binder": [0, 4, "have_typed"], "anchor": [colon, colon],
                                          "uses": [[this_use, this_use + 4]]}],
              "aux": [{"name": "go", "const": 99, "kind": "where", "decl": [go, go + 2], "uses": []}]},
             {"c": 8, "row": 4, "this": [{"binder": [0, 4, "have_untyped"], "anchor": [0, 0], "uses": [[2, 6]]}],
              "unlinked_uses": 1, "unlinked": [[9, 13, "fvar_unrecorded"]]},
             {"c": 9, "row": 5, "this": [{"binder": [0, 8, "suffices"], "anchor": [9, 9], "uses": []},
                                         {"binder": [20, 24, "named_have"], "anchor": [25, 29],
                                          "uses": [[40, 44]]}]},
             {"c": 10, "row": 6, "aux": [{"name": "go", "const": 99, "kind": "where", "decl": [50, 52],
                                          "uses": [[10, 12]]}]}]
    p, sha = _sidecar(tmp_path, lines)
    side, rec = load_local_links({"path": str(p), "sha256": sha}, repo_root=tmp_path)
    assert rec["rows"] == 4 and rec["this"] == 4 and rec["aux"] == 2 and (7, 3) in side
    with pytest.raises(ValueError, match="sha256"):
        load_local_links({"path": str(p), "sha256": "0" * 64}, repo_root=tmp_path)
    vb = object.__new__(ViewBuilder2)
    vb.sidecar, vb.stats = side, Stats2()
    ins, locs, refs, links = vb._sidecar_inputs(7, 3)
    assert ins == [(colon, "xthis")] and locs == [(this_use, this_use + 4, "this")]
    assert refs == [(go, go + 2, -1, "auxlocal")]
    assert links == [(colon, colon, -1, 1), (this_use, this_use + 4, -1, 0), (go, go + 2, AUX_BASE, 1)]
    # `unlinked_uses`: no `this` link at all, every `this` an unlinked local (the allocator refuses
    # the row, never guesses)
    assert vb._sidecar_inputs(8, 4) == ([], [(2, 6, "this"), (9, 13, "this")], [], [])
    assert vb.stats.term["local_links_rows_unlinked_uses"] == 1
    assert vb._sidecar_inputs(1, 1) == ([], [], [], [])
    # a colon-less `suffices` declares `⟨d⟩ :`; a named binder is its own token, linked in place
    ins, locs, _refs, links = vb._sidecar_inputs(9, 5)
    assert ins == [(9, "xthis"), (9, "s:")]
    assert locs == [(25, 29, "this"), (40, 44, "this")]
    assert links == [(9, 9, -1, 1), (25, 29, -2, 1), (40, 44, -2, 0)]
    # a helper used above its declaration refuses the row; one used below does not
    assert vb._aux_used_before_decl(10, 6) and not vb._aux_used_before_decl(7, 3)


def test_a_sidecar_row_numbers_end_to_end_through_a_dynamic_tokenizer(tmp_path):
    """The A6 build's path for one proof: symbolise with the inserted `this` declaration and the
    helper as a local, encode (placeholders), map the sidecar's links onto the ids, number them."""
    import test_tok_cst_dynamic_locals as TD
    tok = TD._dyn_artifact(tmp_path / "d")
    colon = PROOF.index(":", 5)
    this_use, go = PROOF.index("this"), PROOF.index("go")
    links = [(1, 3, 0, 1), (PROOF.index("x₀", go), PROOF.index("x₀", go) + 2, 0, 0),
             (colon, colon, -1, 1), (this_use, this_use + 4, -1, 0), (go, go + 2, AUX_BASE, 1)]
    sym = tok.symbolise(PROOF, [(go, go + 2, -1, "auxlocal")], [(1, 3, "x₀"), (this_use, this_use + 4, "this")],
                        inserts=[(colon, "xthis")])
    ids, _ = tok.encode(sym)
    got, miss = symbol_links(sym, links)
    assert miss == 0
    q = quads(got, tok.name_positions(sym))
    D = DvTokens.from_tokenizer(tok)
    assert D.dynamic
    occ = linked_locals(ids, [q[k:k + 4] for k in range(0, len(q), 4)], D, key=lambda idx, isb, nm: (("row", idx), ""))
    a = allocate([Segment("target", 1), Segment("proof", len(ids), {}, occ)])
    TA.dv_ok(a)
    assert not a.refused and a.k == 3 and sorted(a.entity_kind) == ["constant", "hyp", "term"]
    # the inserted declaration precedes its use, at the anchor
    hyp = a.entity_kind.index("hyp")
    decl = a.dyn.index(hyp)
    assert a.is_decl[decl] and sym.offs[[i for i, k in enumerate(sym.keys) if k == "xthis"][0]] == (colon, colon)


# ── the spec and the shard ──────────────────────────────────────────────────────────────────────

DB = "59a84fd0825ec6e1d9f0a3e07caedc052e0d3363a8b30fbaa789af5ab13d0272"


def test_the_spec_reads_the_a6_fields_and_dv_table():
    from scmd.data.view.spec2 import SpecError, ViewSpec2
    base = {"view": {"name": "t", "database_id": DB}, "database": {"needs": ["text_layer", "binder_links"]}}
    s = ViewSpec2.from_dict({**base, "fields": {"binder_links": True, "view_links": True, "stmt_term_links": True,
                                                "local_links": {"path": "x.jsonl", "sha256": "a" * 64}},
                             "dv": {"capacity": 2048, "stubs": True, "couple_decl_uses": True}})
    assert s.view_links and s.stmt_term_links and s.local_links["sha256"] == "a" * 64
    assert s.dv == {"capacity": 2048, "stubs": True, "couple_decl_uses": True}
    old = ViewSpec2.from_dict({**base, "fields": {"binder_links": True}})
    assert not old.view_links and not old.stmt_term_links and old.local_links is None and old.dv is None
    for bad, msg in ((({"stmt_term_links": True}), "binder_links"),
                     ({"binder_links": True, "local_links": {"path": "x"}}, "local_links"),
                     ({"binder_links": True, "local_links": {"path": "x", "sha256": "z"}}, "sha256")):
        with pytest.raises(SpecError, match=msg):
            ViewSpec2.from_dict({**base, "fields": bad})
    with pytest.raises(SpecError, match="power of two"):
        ViewSpec2.from_dict({**base, "dv": {"capacity": 2000}})
    with pytest.raises(SpecError, match="unknown"):
        ViewSpec2.from_dict({**base, "dv": {"capacity": 2048, "nope": 1}})


def test_the_optional_arrays_are_absent_unless_asked(tmp_path):
    s0 = TA._shard(tmp_path / "plain")
    assert not s0.has_view_links and not s0.has_term_links
    assert s0.u_links(1).shape == (0, 4) and s0.ex_links("stmt_term_links", 0).shape == (0, 4)
    s1 = _linked_shard(tmp_path / "linked")
    files = set(s1.manifest["files"])
    assert {"universe/view_links.i32", "examples/stmt_term_links.off"} <= files
    assert s1.ex_links("stmt_term_links", 1).tolist()[0] == [3, 4, 7, 1]
    with pytest.raises(ValueError, match="quadruples"):
        ShardWriter(tmp_path / "bad", term_links=True).add(ExampleRec(
            const_id=1, row=0, module=0, family=1, alpha=bytes(16), target=[1], target_holes=[], proof=[2],
            proof_holes=[], w=[], spans=[], d1=[], trefs=[], stmt_term_links=[1, 2]))
