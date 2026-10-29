"""The term family's streams (`scmd.data.view.term`): a kernel type written as a `dag_backref`
S-expression with holes, canonical binder names and `%colon`, read back to the same term.

The unit tier builds terms by hand in a digest-carrying store, whose digests are checked here against
an independent transcription of scmd-bench's FORMAT.md rule. The measure tier reads the v5e release
and checks `parse(render(t))` against the database's own `dag/alpha.b16`, constant by constant.
"""
from __future__ import annotations

import hashlib
import os
import random
from pathlib import Path

import pytest

from scmd.data.view import term as T

# A tiny name table: ids are line numbers + 1, as in names.jsonl.
NAME_ROWS = [
    [0, "s", "Nat"],          # 1
    [0, "s", "Eq"],           # 2
    [0, "s", "LT"],           # 3
    [3, "s", "lt"],           # 4  LT.lt
    [0, "s", "inst"],         # 5
    [5, "s", "_@"],           # 6
    [6, "s", "_hyg"],         # 7  inst._@._hyg  (hygienic)
    [0, "s", "a"],            # 8
    [0, "s", "h"],            # 9
    [0, "s", "u"],            # 10 a universe parameter
    [0, "s", "Prod"],         # 11
    [0, "s", "autoParam"],    # 12
    [0, "s", "f"],            # 13
]
NAMES = T.Names(rows=NAME_ROWS)
CONST_OF_NAME = {1: 100, 2: 101, 3: 106, 4: 102, 11: 103, 12: 104, 13: 105}
NAME_OF_CONST = {c: n for n, c in CONST_OF_NAME.items()}


def store(digests=True) -> T.Store:
    return T.Store(NAMES, digests=digests)


def lt_prop(st):
    """`∀ {a : Nat} [inst : LT Nat] (h : @LT.lt Nat inst a a), Eq.{1} Nat a a` — with a shared
    subterm (`a`'s type) and a hygienic instance binder."""
    nat = st.add(("const", 1, ()))
    lvl1 = st.level(("succ", st.level(("zero",))))
    lt_nat = st.add(("app", st.add(("const", 3, ())), nat))
    body_eq = st.add(("app", st.add(("app", st.add(("app", st.add(("const", 2, (lvl1,))), nat)),
                                     st.add(("bvar", 2)))), st.add(("bvar", 2))))
    hyp = st.add(("app", st.add(("app", st.add(("app", st.add(("app", st.add(("const", 4, ())), nat)),
                                                st.add(("bvar", 0)))), st.add(("bvar", 1)))),
                  st.add(("bvar", 1))))
    inner = st.add(("pi", 9, 0, hyp, body_eq))
    mid = st.add(("pi", 7, 3, lt_nat, inner))
    return st.add(("pi", 8, 1, nat, mid))


def roundtrip(st, root, **kw):
    syms = T.SExpr().render(st, root, hole_of=lambda n: CONST_OF_NAME[n], **kw)
    back = store()
    r = T.SExpr().parse(syms, back, name_of_hole=lambda c: NAME_OF_CONST[c])
    return syms, back, r


def test_the_store_digest_is_formats_definition_transcribed_independently():
    """`bvar 3` and `sort zero`, digested by hand from FORMAT.md's normative rule."""
    def H(*parts):
        h = hashlib.blake2b(digest_size=16)
        for p in parts:
            h.update(len(p).to_bytes(4, "little") + p)
        return h.digest()
    neg = (-1).to_bytes(8, "little", signed=True)
    st = store()
    b = st.add(("bvar", 3))
    assert st.merkle(b) == H(bytes([0]), (3).to_bytes(8, "little", signed=True), neg, neg, neg, neg)
    z = st.level(("zero",))
    s = st.add(("sort", z))
    assert st.alpha(s) == H(bytes([1]), H(b"zero"), neg, neg, neg, neg)
    # a const's name enters by its COMPONENTS (scmdb/4): `LT.lt` is two components
    c = st.add(("const", 4, ()))
    key = T.ckey("s", "LT") + T.ckey("s", "lt")
    assert st.merkle(c) == H(bytes([2]), key, neg, neg)


def test_a_stream_reads_back_to_the_same_term_up_to_binder_names():
    st = store()
    root = lt_prop(st)
    syms, back, r = roundtrip(st, root, n_header=3)
    assert back.alpha(r) == st.alpha(root)
    # canonical names replaced the source's, so the merkle digests differ, the alpha ones do not
    assert back.merkle(r) != st.merkle(root)


def test_no_constant_is_named_every_one_is_a_hole():
    st = store()
    syms, _, _ = roundtrip(st, lt_prop(st), n_header=3)
    holes = [x for x in syms if isinstance(x, T.Hole)]
    assert {h.const_id for h in holes} == {100, 101, 102, 106}
    for x in syms:
        if isinstance(x, str):
            assert x not in ("Nat", "Eq", "LT", "LT.lt", "lt"), x


def test_colon_is_written_before_the_body_of_the_last_header_binder_and_the_parser_skips_it():
    st = store()
    root = lt_prop(st)
    for n in (0, 1, 2, 3):
        syms, back, r = roundtrip(st, root, n_header=n)
        assert syms.count(T.COLON) == 1
        assert back.alpha(r) == st.alpha(root)
    syms, _, _ = roundtrip(st, root, n_header=0)
    assert syms[0] == T.COLON
    # with one header binder the colon follows that binder's TYPE
    syms, _, _ = roundtrip(st, root, n_header=1)
    i = syms.index(T.COLON)
    assert syms[:i][-1] == T.Hole(100)          # `{x₀ : Nat}` then `%colon`


def test_header_binders_take_the_prints_names_and_a_hygienic_instance_is_hidden():
    st = store()
    root = lt_prop(st)
    namer = T.BinderNamer(header=["x₀", "h₀"])

    def hidden(node):
        n = st.nodes[node]
        return n[2] == 3 and T.is_hygienic(NAMES.parts(n[1]))
    syms = T.SExpr().render(st, root, hole_of=lambda n: CONST_OF_NAME[n], namer=namer, n_header=3,
                            header_hidden=hidden)
    binders = [syms[i + 2] for i, x in enumerate(syms) if x == "%pi"]
    assert binders == ["x₀", "_", "h₀"]
    assert namer.n_approx == 0


def test_binders_no_print_names_are_numbered_after_the_header():
    st = store()
    nat = st.add(("const", 1, ()))
    body = st.add(("lam", 8, 0, nat, st.add(("bvar", 0))))
    root = st.add(("pi", 8, 0, nat, st.add(("app", st.add(("const", 13, ())), body))))
    namer = T.BinderNamer(header=["x₄"])
    syms = T.SExpr().render(st, root, hole_of=lambda n: CONST_OF_NAME[n], namer=namer, n_header=1)
    assert [syms[i + 2] for i, x in enumerate(syms) if x in ("%pi", "%lam")] == ["x₄", "x₅"]
    assert namer.n_approx == 1


def test_a_shared_subterm_is_defined_once_and_referred_to_after():
    st = store()
    nat = st.add(("const", 1, ()))
    pair = st.add(("app", st.add(("app", st.add(("const", 11, ())), nat)), nat))
    big = st.add(("app", st.add(("app", st.add(("const", 11, ())), pair)), pair))
    syms, back, r = roundtrip(st, big)
    assert "%=" in syms and "%^=" in syms
    assert back.merkle(r) == st.merkle(big)


def test_strip_mdata_and_drop_autoparam_are_counted_and_the_rest_round_trips():
    st = store()
    nat = st.add(("const", 1, ()))
    md = st.add(("mdata", '[[[["s","noindex"]],"bool",true]]', nat))
    stx = st.add(("str", "simp"))
    auto = st.add(("app", st.add(("app", st.add(("const", 12, ())), md)), stx))
    root = st.add(("pi", 8, 0, auto, nat))
    s2, r2, n_md = T.strip_mdata(st, root)
    s3, r3, n_ap = T.drop_autoparam(s2, r2, [12])
    assert (n_md, n_ap) == (1, 1)
    syms, back, r = roundtrip(s3, r3, n_header=1)
    assert T.AUTO in syms and '"simp"' not in syms
    assert back.alpha(r) == s3.alpha(r3)
    assert back.alpha(r) != st.alpha(root)        # lossy, and the loss is the named one


def test_universe_renaming_is_invertible():
    st = store()
    u = st.level(("param", 10))
    root = st.add(("pi", 8, 0, st.add(("sort", u)), st.add(("const", 2, (u,)))))
    s2, r2 = T.rename_levels(st, root, {10: T.universe_name(0)})
    syms, back, r = roundtrip(s2, r2, level_name=str)
    assert "u₀" in syms
    s3, r3 = T.rename_levels(back, r, {T.universe_name(0): 10})
    assert s3.alpha(r3) == st.alpha(root)


def test_let_proj_nat_str_round_trip():
    st = store()
    nat = st.add(("const", 1, ()))
    p = st.add(("proj", 11, 1, st.add(("bvar", 0))))
    let = st.add(("let", 8, nat, st.add(("nat", "42")), st.add(("app", st.add(("const", 13, ())), p)), 0))
    root = st.add(("lam", 9, 0, nat, st.add(("app", let, st.add(("str", "a\"b"))))))
    syms, back, r = roundtrip(st, root)
    assert back.alpha(r) == st.alpha(root)
    i = syms.index("%proj")
    assert syms[i + 1] == T.Hole(103)              # the structure is a hole too


def test_header_colon_and_header_names_read_off_a_print():
    text = "{x₀ : Multiset ℕ+} [Foo x₀] (h₀ : P x₀) :\n  Q x₀ → R"
    assert text[T.header_colon(text)] == ":" and text[T.header_colon(text) + 1] == "\n"
    assert T.header_colon(": Multiset ℕ+") == 0
    assert T.header_colon("(x₀ : ℕ) : x₀ := 0") == 9
    locs = [[1, 3, 0, [["s", "x₀"]], False], [24, 26, 0, [["s", "x₀"]], False],
            [29, 31, 1, [["s", "h₀"]], True], [36, 38, 0, [["s", "x₀"]], False],
            [47, 49, 2, [["s", "x₁"]], False]]
    assert T.header_names_from_render(text, locs) == [("x₀", False), ("h₀", True)]
    # a binder nested in a header binder's type is not a header binder, nor is an instance group's
    text = "{x₀ : Type} [DecidablePred fun (x₁ : x₀) ↦ p] (h₀ : ∀ (x₂ : x₀), q x₂) {x₃ : x₀} : r"
    locs = [[1, 3, 0, [["s", "x₀"]], False], [32, 34, 1, [["s", "x₁"]], False],
            [47, 49, 2, [["s", "h₀"]], True], [55, 57, 3, [["s", "x₂"]], False],
            [72, 74, 4, [["s", "x₃"]], False]]
    assert [text[a:b] for a, b, *_ in locs] == ["x₀", "x₁", "h₀", "x₂", "x₃"]
    assert T.header_names_from_render(text, locs) == [("x₀", False), ("h₀", True), ("x₃", False)]


@pytest.mark.measure
def test_term_views_read_back_to_the_databases_alpha_digest():
    """Over a seeded sample of the v5e-mathlibonly release's constants: every type the two lossy
    steps leave untouched reads back with `dag/alpha.b16`'s digest exactly."""
    rel = Path(os.environ.get("SCMD_V5E_RELEASE", "/data/scmd/scratch/v5e/ml/release"))
    if not (rel / "dag" / "alpha.b16").is_file():
        pytest.fail(f"{rel} is absent: the measure tier runs where the v5e release is")
    import json
    dag = T.Dag(rel)
    types, names, lps = [], [], []
    with open(rel / "constants.jsonl", encoding="utf-8") as fh:
        for line in fh:
            o = json.loads(line)
            types.append(o["type"])
            names.append(o["name"])
            lps.append(o["lparams"])
    const_of = {n: i for i, n in enumerate(names)}
    rng = random.Random(20261004)
    sample = rng.sample(range(len(types)), 2000)
    checked = 0
    for c in sample:
        # the view's default: no lossy transform, so EVERY type must come back (mdata included)
        tv = T.term_view(dag, types[c], hole_of=lambda n: const_of[n], lparams=lps[c], strip=False,
                         drop_auto=False)
        back = T.Store(dag.names)
        r = T.SExpr().parse(tv.symbols, back, name_of_hole=lambda k: names[k])
        inv = {T.universe_name(i): int(p) for i, p in enumerate(lps[c])}
        s2, r2 = T.rename_levels(back, r, inv)
        assert s2.alpha(r2) == dag.alpha_of(types[c]), (c, tv.symbols[:40])
        checked += 1
    assert checked == 2000


def test_header_binders_read_one_per_kernel_binder_with_unnamed_instances():
    text = ("{x₀ : Type u_1} [inst_scmdb0 : CommRing x₀] [Algebra x₀ x₀] (x₁ x₂ : x₀) "
            "(h₀ : x₁ = x₂) :\n  P")
    locs = []
    for nm in ("x₀", "inst_scmdb0", "x₁", "x₂", "h₀"):
        a = text.index(nm)
        locs.append([a, a + len(nm), len(locs), [["s", nm]], nm.startswith("h")])
    assert T.header_binders_from_render(text, locs) == ["x₀", "inst_scmdb0", None, "x₁", "x₂", "h₀"]
    # a group whose names are not all locals cannot be read
    assert T.header_binders_from_render(text, locs[:1]) is None
    assert T.header_binders_from_render(": P", []) == []
