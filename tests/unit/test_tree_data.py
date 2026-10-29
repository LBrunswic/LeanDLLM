"""`scmd.data.tree` (X-065 data row): canon, leaves/aligner, vocab + `expand`, render, shard, assembler.

Runs on `tests/fixtures/tree_train_rows.json` — 34 real rows (tree row + the view's proof stream of the
same const id), one or two of the smallest per feature (escape, `⟨other/more⟩`, dotted, numeral,
resolved `fieldIdx`, `null/more`, `⟨cdot-paren⟩`, arity variant, tactic chain, `choice`, empty
`optConfig`, the two test targets view §1.3 could not align, and two rows where one cst2k lexeme spans
two Lean atoms) — and on
the committed cst2k artifact, whose `tokenizer_id` is the view's (asserted). No `$data_root`, no Lean,
no torch. The tables are fitted on the fixture itself, so these tests check MECHANISMS (identity,
exactness, contracts); the corpus figures are `test_tree_sidecar_measure.py`'s.
"""
from __future__ import annotations

import copy
import json
import random
from pathlib import Path

import numpy as np
import pytest

from scmd.data.tree import build as B
from scmd.data.tree import canon as C
from scmd.data.tree import leaves as L
from scmd.data.tree import render as R
from scmd.data.tree import vocab as VB
from scmd.data.tree.assemble import TreeAssembler
from scmd.data.tree.shard import SidecarMismatch, TreeShard
from scmd.data.tree.types import LEAF_CONST, LEAF_TOKEN, ChildSpec

REPO = Path(__file__).resolve().parents[2]
FIX = REPO / "tests" / "fixtures" / "tree_train_rows.json"
#: `]^` (in `f^[m]^[n]`) is ONE cst2k lexeme over Lean's `]` and `^[`: 428411 is covered by the two
#: stripped atoms together; in 442334 one atom is kept, so the lowest node holding `]^` is an escape
STRADDLE = (428411, 442334)


@pytest.fixture(scope="module")
def doc():
    return json.loads(FIX.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def tok(doc):
    from scmd.tok.cst.tokenizer import Cst2k
    t = Cst2k.load()
    assert t.tokenizer_id == doc["tokenizer_id"]
    return t


def _train(doc):
    a = {int(r["tree"]["c"]): r["assignment"] for r in doc["rows"]}
    return lambda c: all(v == "train" for v in a[int(c)].values())


@pytest.fixture(scope="module")
def built(doc, tok):
    vocab, tables, results = B.build_in_memory(doc["rows"], tok, train=_train(doc))
    return vocab, tables, results


def _example(res, j, c):
    packed = res[0]
    cols = {f: packed[:, k].tolist() for k, f in enumerate(B.FIELDS[:-2])}
    return B.to_example(cols, j, c)


# ── the census helpers moved, the census did not change ─────────────────────────────────────────


def test_census_imports_the_factored_helpers():
    import importlib.util
    from scmd.data.tree import syntax
    spec = importlib.util.spec_from_file_location("_tc", REPO / "tools" / "measure" / "tree_census.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for name in ("walk", "null_index", "constructor", "ident_class", "split_name", "name_category"):
        assert getattr(mod, name) is getattr(syntax, name)
    assert [syntax.null_index(i) for i in range(6)] == [0, 1, 2, 3, 2, 3]


# ── canon ───────────────────────────────────────────────────────────────────────────────────────


def _n(kind, *kids):
    return ["node", kind, 0, 1, list(kids)]


def _a(v):
    return ["atom", v, 0, 1]


def _i(v):
    return ["ident", v, v, 0, 1]


def test_rewrite_rules():
    lp = _n("Lean.Parser.Term.hygienicLParen", _a("("), _n("hygieneInfo", ["ident", "", "[anonymous]", 0, 0]))
    inner = _n("Lean.Parser.Term.app", _i("f"), _n("null", _i("x")))
    paren = _n(C.PAREN, lp, inner, _a(")"))
    assert C.positionless(C.rewrite(paren)) == C.positionless(inner)           # lifted
    cd = _n(C.PAREN, lp, _n("«term_+_»", _n(C.CDOT, _a("·")), _a("+"), _i("x")), _a(")"))
    assert C.rewrite(cd)[1] == C.CDOT_PAREN                                     # the `·` scope stays
    nested = _n(C.PAREN, lp, _n("Lean.Parser.Term.app", _i("g"), _n("null", cd)), _a(")"))
    assert C.rewrite(nested)[1] == "Lean.Parser.Term.app"                       # cdot under a nested paren
    ch = _n(C.CHOICE, _i("a"), _i("b"))
    assert C.rewrite(ch) == _i("a")                                             # D12
    oc = _n(C.OPTCONFIG, _n("null"))
    assert C.rewrite(oc)[1] == C.OPT_EMPTY
    assert C.unmark(C.positionless(C.rewrite(oc))) == C.positionless(oc)
    v = _n("Lean.Parser.Term.inferInstanceAs", _a("inferInstanceAs"), _i("T"))
    assert C.rewrite(v)[1] == "Lean.Parser.Term.inferInstanceAs⟦2⟧"
    assert C.base_kind("Lean.Parser.Term.inferInstanceAs⟦2⟧") == "Lean.Parser.Term.inferInstanceAs"
    assert C.base_kind("Quotient.«term⟦_⟧»") == "Quotient.«term⟦_⟧»"           # a real kind is left alone


def test_strip_reinflate_identity_on_every_row(built, doc):
    _, tables, _ = built
    for r in doc["rows"]:
        ok, why = C.identity_ok(r["tree"]["syntax"], tables)
        assert ok, (r["tree"]["c"], why)


def test_strip_table_holds_only_leaf_free_subtrees(built):
    _, tables, _ = built
    assert tables.strip
    for slot, sig in tables.strip.items():
        t = json.loads(sig)
        stack = [t]
        while stack:
            x = stack.pop()
            if x[0] == "node":
                stack.extend(x[2])
            elif x[0] == "ident":
                assert x[2] == "[anonymous]", slot
            assert x[0] != "missing"


def test_reinflate_refuses_a_missing_child(built, doc):
    _, tables, _ = built
    rw = C.rewrite(doc["rows"][0]["tree"]["syntax"])
    c = C.canonical(rw, tables)
    victim = next(n for n in c.iter() if not n.is_leaf and n.kids)
    victim.kids.pop()
    with pytest.raises(C.ReinflateError):
        C.reinflate(c, tables)


# ── leaves: the byte↔symbol map ──────────────────────────────────────────────────────────────────


def test_view_symbols_are_the_decoders(doc, tok):
    from scmd.tok.cst.decode import ids_to_symbols
    for r in doc["rows"]:
        vs = L.view_symbols(r["proof"], tok)
        keys, _ = ids_to_symbols(r["proof"], tok.alphabet, tok.token_view, tok.self_id)
        assert vs.keys == keys
        assert [h for h in vs.hole if h >= 0] == list(range(len(r["proof_holes"])))


def test_align_is_byte_exact(doc, tok):
    from scmd.tok.cst.symbols import symbol_text
    for r in doc["rows"]:
        t = r["tree"]
        text, cp = B._cp_map(t["src"].encode(), t["proof_off"])
        vs = L.view_symbols(r["proof"], tok)
        spans = L.align(vs, text, B._ref_ends(t, cp))
        for (a, b), k in zip(spans, vs.keys):
            if k == L.HOLE:
                assert b > a
            else:
                assert text[a:b] == symbol_text(k), (t["c"], k)
        offs = L.token_offsets(vs, spans)
        assert len(offs) == len(r["proof"])
        assert all(x[0] <= y[0] and x[1] <= y[1] for x, y in zip(offs, offs[1:]))


def test_align_refuses_a_text_that_is_not_the_views(doc, tok):
    r = next(r for r in doc["rows"] if len(r["proof_holes"]) >= 1)
    t = r["tree"]
    text, cp = B._cp_map(t["src"].encode(), t["proof_off"])
    vs = L.view_symbols(r["proof"], tok)
    with pytest.raises(L.Refusal) as e:
        L.align(vs, text.replace(":=", ":= ", 1), B._ref_ends(t, cp))
    assert e.value.cls == "respell_mismatch"


# ── the build on the fixture ─────────────────────────────────────────────────────────────────────


def test_every_row_encodes(built, doc):
    _, _, results = built
    for r, res in zip(doc["rows"], results):
        assert res[1] == "ok", (r["tree"]["c"], res[1], res[3])


def test_a_lexeme_over_two_atoms(built, doc, tok):
    """`]^` over `]` and `^[`: covered when both atoms are re-inflated; when one is KEPT, the lowest
    node holding the lexeme becomes an escape and every hole still lands in order."""
    _, tables, _ = built
    kept = C.CanonTables(strip={k: v for k, v in tables.strip.items() if not k.startswith("«term_^[_]»")},
                         determined=tables.determined, arity=tables.arity, arity_at=tables.arity_at,
                         marker_slots=tables.marker_slots)
    for c in STRADDLE:
        r = next(r for r in doc["rows"] if int(r["tree"]["c"]) == c)
        t = r["tree"]
        text, cp = B._cp_map(t["src"].encode(), t["proof_off"])
        vs = L.view_symbols(r["proof"], tok)
        spans = L.align(vs, text, B._ref_ends(t, cp))
        leaves: list = []
        B._leaf_spans(t["syntax"], cp, leaves)
        cn = C.canonical(C.rewrite(t["syntax"]), kept)
        kinds = frozenset(n.cons for n in cn.iter() if not n.is_leaf)
        enc = L.RowEncoder(tok, kinds)
        root = enc.encode(cn, vs, spans, cp, leaves)              # raises if a hole were lost
        assert enc.counts.get("straddle_escapes", 0) >= 1
        assert root.cons is not None and not root.cons.startswith("⟨other/")


def test_the_two_targets_view_13_could_not_align_now_do(built, doc):
    _, _, results = built
    got = {int(r["tree"]["c"]): res[1] for r, res in zip(doc["rows"], results)}
    assert got[374580] == "ok" and got[387732] == "ok"


def test_examples_validate_and_expand_reproduces_every_node(built, doc):
    vocab, _, results = built
    for j, (r, res) in enumerate(zip(doc["rows"], results)):
        ex = _example(res, j, int(r["tree"]["c"]))
        ex.validate()
        assert B.grammar_check(ex, vocab) is None


def test_global_leaves_are_the_proof_holes_in_order(built, doc):
    _, _, results = built
    for j, (r, res) in enumerate(zip(doc["rows"], results)):
        ex = _example(res, j, int(r["tree"]["c"]))
        holes = [ex.leaf_val[v] for v in range(ex.n_nodes) if ex.leaf_kind[v] == LEAF_CONST]
        assert holes == list(range(len(r["proof_holes"])))


def test_fixture_covers_every_feature(built, doc):
    vocab, _, results = built
    seen = set()
    for res in results:
        p = res[0]
        for c in p[:, 0].tolist():
            if c >= 0:
                n = vocab.kinds[c]
                for f in ("⟨other/more⟩", "⟨other/", "⟨dotted/", "⟨num/", "null/more", "⟨cdot-paren⟩", "⟦"):
                    if f in n:
                        seen.add(f)
        if (p[:, 6] >= 0).any():
            seen.add("chain")
        if (p[:, 8] == L.RULE["literal"]).any():
            seen.add("literal_const")
        if (p[:, 8] == L.RULE["escape"]).any():
            seen.add("escape_const")
    assert seen >= {"⟨other/more⟩", "⟨other/", "⟨dotted/", "⟨num/", "null/more", "⟨cdot-paren⟩", "⟦",
                    "chain", "literal_const", "escape_const"}


def test_legality_forbids_no_train_gold(built, doc):
    vocab, _, results = built
    train = _train(doc)
    for j, (r, res) in enumerate(zip(doc["rows"], results)):
        if train(int(r["tree"]["c"])):
            ex = _example(res, j, int(r["tree"]["c"]))
            assert VB.forbidden(vocab, ex.cons, ex.leaf_kind, ex.slot) == 0


# ── vocab ────────────────────────────────────────────────────────────────────────────────────────


def test_n_cons_at_k500_is_587(built):
    _, tables, _ = built
    assert len(VB.fixed_constructors()) == 34 + 33 + 8 + 12
    v = VB.make_vocab([f"K{i}" for i in range(500)], tables, list(VB.SPECIAL_SLOTS), [()] * 5, [()] * 5, {}, {})
    assert v.n_cons == 586 + VB.N_CONS_EXTRA == 587


def test_expand_of_the_fixed_constructors(built):
    vocab, _, _ = built
    sid = VB._rt(vocab)["slot_id"]
    tok_slot = sid[VB.ESC_TOK]
    e = vocab.expand(VB.cons_id(vocab, "⟨other/3⟩"), tok_slot)
    assert e == (ChildSpec(tok_slot, -1, False), ChildSpec(tok_slot, -1, True), ChildSpec(tok_slot, -1, True))
    m = vocab.expand(VB.cons_id(vocab, VB.OTHER_MORE), sid[VB.ESC_MORE])
    assert len(m) == 33 and m[-1] == ChildSpec(sid[VB.ESC_MORE], -1, True)
    d = vocab.expand(VB.cons_id(vocab, "⟨dotted/3⟩"), tok_slot)
    assert [x.slot for x in d] == [sid[VB.DOT_HEAD], sid[VB.DOT_TAIL], sid[VB.DOT_TAIL]]
    n = vocab.expand(VB.cons_id(vocab, "⟨num/2⟩"), tok_slot)
    assert [x.slot for x in n] == [sid[VB.NUM_DIGIT]] * 2


def test_vocab_json_round_trip_and_tamper(built, tmp_path):
    vocab, _, _ = built
    p = tmp_path / "vocab.json"
    sha = VB.save(vocab, p)
    w = VB.load(p, expect_sha=sha)
    assert w.sha() == vocab.sha() and w.kinds == vocab.kinds
    with pytest.raises(ValueError):
        VB.load(p, expect_sha="0" * 64)
    d = json.loads(p.read_text())
    d["allowed_leaf"][0] = []
    p.write_text(json.dumps(d))
    with pytest.raises(ValueError):
        VB.load(p)


# ── render ───────────────────────────────────────────────────────────────────────────────────────


def test_render_writes_syntaxofjson(built, doc, tok):
    vocab, _, results = built
    j = next(j for j, r in enumerate(doc["rows"]) if int(r["tree"]["c"]) == 4818)
    ex = _example(results[j], j, 4818)
    names = {0: "toEquiv", 1: "apply_symm_apply"}
    out = R.to_syntax_json(ex, vocab, tok=tok, names=lambda x, field: names[x])
    assert out[0] == "node" and out[1] == [["s", "Lean"], ["s", "Parser"], ["s", "Command"],
                                           ["s", "declValSimple"]]
    flat = json.dumps(out, ensure_ascii=False)
    assert '["ident", "x₄.toEquiv.apply_symm_apply", [["s", "x₄"], ["s", "toEquiv"], ' \
           '["s", "apply_symm_apply"]], []]' in flat
    assert '["atom", ":="]' in flat                                           # re-inflated


def test_render_escape_contract(built, doc, tok):
    vocab, _, _ = built
    j = next(j for j, r in enumerate(doc["rows"]) if int(r["tree"]["c"]) == 374580)
    r = doc["rows"][j]
    cols, t0, t1 = B.root_escape_cols(np.asarray(r["proof"]), tok, vocab)  # a refused row (D6)
    ex = B.to_example(cols, j, 374580)
    ex.validate()
    assert B.grammar_check(ex, vocab) is None
    assert len(r["proof"]) > VB.OTHER_CAP                                   # ⟨other/more⟩ chunks
    leaves = [v for v in range(ex.n_nodes) if ex.cons[v] < 0]
    assert [(t0[v], t1[v]) for v in leaves] == [(k, k + 1) for k in range(len(r["proof"]))]
    t = r["tree"]
    text, cp = B._cp_map(t["src"].encode(), t["proof_off"])
    vs = L.view_symbols(r["proof"], tok)
    spans = L.align(vs, text, B._ref_ends(t, cp))
    plain = R.to_plain(ex, vocab, tok=tok, names=B._spell_names(vs, spans, text))
    assert plain[0] == "escape" and plain[1] == "proof" and plain[2] == text.rstrip()
    lean = R.to_lean_json(plain)
    assert lean[1] == [["s", "scmd"], ["s", "escape"]] and lean[2][0] == ["atom", "proof"]


def test_name_resolver_rule():
    parts = {7: (("s", "Iff"), ("s", "mpr")), 9: (("s", "Foo"), ("s", "bar"))}
    nr = R.NameResolver(vocab_size=10, v_out=12, self_id=8, core=[7, None], slot_consts=[9], target=9,
                        name_parts=lambda c: parts[c], bare=lambda s: s == "Iff.mpr")
    assert nr(10, False) == "Iff.mpr"                # bare resolves
    assert nr(10, True) == "mpr"                     # field position
    assert nr(12, False) == "_root_.Foo.bar"
    assert nr(8, False) == "bar"                     # ⟨self⟩
    with pytest.raises(R.RenderError):
        nr(11, False)                                # a core token with no constant


# ── the sidecar on disk, the guard, the assembler ───────────────────────────────────────────────


class _FakeView:
    def __init__(self, d: Path, const, proofs):
        self.dir = d
        self.const = np.asarray(const, dtype=np.int64)
        self._proofs = proofs
        (d / "manifest.json").write_text('{"x": 1}')
        (d / "splits.json").write_text('{"s": 1}')
        self.manifest = {"view": {"view_id": "V" * 64}, "tokenizer": {"tokenizer_id": "T" * 64},
                         "files": {"examples/const.i64": "a" * 64, "examples/proof_holes.i32": "b" * 64}}

    def ex(self, key, i):
        assert key == "proof"
        return np.asarray(self._proofs[i], dtype=np.int32)


@pytest.fixture()
def sidecar(built, doc, tmp_path):
    vocab, _, results = built
    view = _FakeView(tmp_path, [r["tree"]["c"] for r in doc["rows"]], [r["proof"] for r in doc["rows"]])
    out = tmp_path / "side"
    vsha, _, _ = B.write_sidecar(out, [r[0] for r in results], [r[1] for r in results],
                                 [r["tree"]["c"] for r in doc["rows"]], vocab)
    B.write_manifest(out, {"format": "scmd-tree/1", "view_id": "V" * 64, "vocab_sha": vsha,
                           "vocab_doc_sha": VB.grammar_sha(vocab),
                           "view_manifest_sha256": B.sha256_file(tmp_path / "manifest.json"),
                           "view_const_sha256": "a" * 64, "view_proof_holes_sha256": "b" * 64,
                           "tokenizer_id": "T" * 64, "splits_sha256": B.sha256_file(tmp_path / "splits.json"),
                           "population_sha": "P" * 64})
    return out, view


def test_sidecar_reads_back(sidecar, built, doc):
    out, view = sidecar
    ts = TreeShard(out, view=view, population_sha="P" * 64, verify=True)
    _, _, results = built
    for j, r in enumerate(doc["rows"]):
        assert ts.example(j) == _example(results[j], j, int(r["tree"]["c"]))
        assert ts.ledger_class(j) == results[j][1]


def test_sidecar_guard_refuses_mismatches(sidecar):
    out, view = sidecar
    with pytest.raises(SidecarMismatch):
        TreeShard(out, view=view, population_sha="Q" * 64)
    v2 = copy.copy(view)
    v2.manifest = copy.deepcopy(view.manifest)
    v2.manifest["view"]["view_id"] = "W" * 64
    with pytest.raises(SidecarMismatch):
        TreeShard(out, view=v2)
    v3 = copy.copy(view)
    v3.const = view.const.copy()
    v3.const[0] += 1
    with pytest.raises(SidecarMismatch):
        TreeShard(out, view=v3)
    (view.dir / "splits.json").write_text('{"s": 2}')
    with pytest.raises(SidecarMismatch):
        TreeShard(out, view=view)
    (view.dir / "splits.json").write_text('{"s": 1}')
    TreeShard(out, view=view)
    # a grammar edit keeps `vocab_sha` (alphabet + legality) but not `vocab_doc_sha`
    vj = out / "vocab.json"
    d = json.loads(vj.read_text(encoding="utf-8"))
    k0 = next(iter(d["grammar"]["auto"]))
    d["grammar"]["auto"][k0] = d["grammar"]["auto"][k0] + 1
    vj.write_text(json.dumps(d, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    VB.load(vj, expect_sha=d["sha"])
    with pytest.raises(SidecarMismatch, match="vocab_doc_sha"):
        TreeShard(out, view=view)
    p = out / "tree" / "cons.i32"
    b = bytearray(p.read_bytes())
    b[0] ^= 1
    p.write_bytes(bytes(b))
    with pytest.raises(SidecarMismatch):
        TreeShard(out, verify=True)


class _FakeAssembled:
    def __init__(self, proof):
        self.proof = proof


class _FakeViewAsm:
    """Stands in for `V5eAssembler`: `.s`, `.overflow_id` and an `assemble` that injects pointers
    `1000 + h`."""

    #: `⟨c⟩` — what the real assembler writes at a proof hole it cannot resolve
    overflow_id = 999_999

    def __init__(self, view):
        self.s = view
        self.calls = []

    def assemble(self, i, *, seed=0, epoch=0, draw=None, plan=None):
        self.calls.append((i, seed, epoch, draw, plan))
        raw = self.s.ex("proof", i).tolist()
        h = iter(range(10 ** 6))
        self.last = _FakeAssembled([1000 + next(h) if x == -1 else x for x in raw])
        return self.last


def test_tree_assembler_is_inert_and_resolves_leaves(sidecar, doc):
    out, view = sidecar
    ts = TreeShard(out, view=view)
    va = _FakeViewAsm(view)
    ta = TreeAssembler(va, ts)
    state_py, state_np = random.getstate(), np.random.get_state()
    for j, r in enumerate(doc["rows"]):
        a, ex, ids = ta.assemble(j, seed=3, epoch=2)
        assert a is va.last and va.calls[-1] == (j, 3, 2, None, None)    # the view's load, untouched
        for v in range(ex.n_nodes):
            if ex.leaf_kind[v] == LEAF_CONST:
                assert ids[v] == 1000 + ex.leaf_val[v]
            elif ex.leaf_kind[v] == LEAF_TOKEN:
                assert ids[v] == ex.leaf_val[v]
            else:
                assert ids[v] == -1
    assert random.getstate() == state_py
    st2 = np.random.get_state()
    assert st2[0] == state_np[0] and (st2[1] == state_np[1]).all() and st2[2:] == state_np[2:]


def test_tree_assembler_refuses_another_shard(sidecar):
    out, view = sidecar
    ts = TreeShard(out)
    other = _FakeView(view.dir, view.const + 1, [])
    with pytest.raises(SidecarMismatch):
        TreeAssembler(_FakeViewAsm(other), ts)


class _HoleyViewAsm(_FakeViewAsm):
    """`V5eAssembler(strict=False)` on a load whose proof constants are in no slot: every hole is
    written `overflow_id` (`⟨c⟩`, counted `write_set_missing`) — what the real assembler does
    (assemble2.py `assemble`), NOT `HOLE_ID`, which it never leaves in a proof."""

    def assemble(self, i, *, seed=0, epoch=0, draw=None, plan=None):
        self.last = _FakeAssembled([self.overflow_id if x == -1 else x
                                    for x in self.s.ex("proof", i).tolist()])
        return self.last


class _UnfilledViewAsm(_FakeViewAsm):
    """A broken assembler that leaves a hole as `HOLE_ID` — refused too."""

    def assemble(self, i, *, seed=0, epoch=0, draw=None, plan=None):
        self.last = _FakeAssembled(self.s.ex("proof", i).tolist())
        return self.last


def test_tree_assembler_refuses_or_counts_an_unresolved_hole(sidecar, doc):
    """The stage-2 fix: the guard reads the `⟨c⟩` the view writes (`write_set_missing`,
    `gold_removed_in_proof`). Stage 1 compared against `HOLE_ID` only, which a real load never
    contains, so the guard could not fire."""
    out, view = sidecar
    ts = TreeShard(out, view=view)
    j = next(j for j in range(len(doc["rows"])) if LEAF_CONST in ts.example(j).leaf_kind)
    with pytest.raises(ValueError, match="unresolved"):
        TreeAssembler(_HoleyViewAsm(view), ts).assemble(j)
    with pytest.raises(ValueError, match="unfilled"):
        TreeAssembler(_UnfilledViewAsm(view), ts).assemble(j)
    ta = TreeAssembler(_HoleyViewAsm(view), ts, strict=False)
    _, ex, ids = ta.assemble(j)
    n = sum(k == LEAF_CONST for k in ex.leaf_kind)
    assert ta.unresolved == n > 0 and sum(x == _FakeViewAsm.overflow_id for x in ids) == n


# ── legality is sound for a sampler: every legal pair expands, every child it opens has an option ──


def _legal_pairs_expand(vocab) -> list:
    """Every `(slot, c, reason)` a sampler drawing from the legal set could not complete."""
    bad = []
    for s, ac in enumerate(vocab.allowed_cons):
        for c in ac:
            try:
                kids = vocab.expand(c, s)
            except VB.GrammarError:
                bad.append((s, c, "grammar"))
                continue
            for k in kids:
                if k.auto >= 0:
                    if k.auto not in vocab.allowed_cons[k.slot]:
                        bad.append((s, c, "auto"))
                elif not vocab.allowed_cons[k.slot] and not vocab.allowed_leaf[k.slot]:
                    bad.append((s, c, "dead"))
    return bad


def test_every_legal_pair_expands(built):
    vocab, _, _ = built
    assert _legal_pairs_expand(vocab) == []
    lsum = vocab.meta["legality"]
    # the closure DID admit unexpandable pairs on the fixture (both mechanisms the review named),
    # and the prune is what removes them
    assert lsum["pruned_unexpandable"]["no_arity"] > 0 and lsum["pruned_unexpandable"]["missing_child"] > 0
    assert lsum["entries"] + sum(lsum["pruned_unexpandable"].values()) == lsum["entries_closure"]


def test_prune_reaches_a_fixpoint_through_dead_children(built):
    vocab, _, _ = built
    # pick a non-auto child slot X opened by some legal pair (s, c); kill X; (s, c) must go
    for s, ac in enumerate(vocab.allowed_cons):
        hit = next(((c, k.slot) for c in sorted(ac) for k in vocab.expand(c, s)
                    if k.auto < 0 and k.slot != s), None)
        if hit:
            break
    c, x = hit
    ac = [set(a) for a in vocab.allowed_cons]
    al = [set(a) for a in vocab.allowed_leaf]
    ac[x], al[x] = set(), set()
    out, why = VB.prune_unexpandable(vocab, ac, al)
    assert c not in out[s] and why["dead_child"] >= 1
    assert why["no_arity"] == why["missing_child"] == 0          # the vocab is already pruned


# ── `build.main` end to end over a fake view (WP-M V13-07; R20, R11: population pins per slice) ────
#
# `main` was measure-only (V13-05): the population pin it records had no unit coverage, and the v6
# fixture (one population per slice, no `test1000`) died in it with a raw KeyError. Here it runs over
# the fixture rows, written one `<module>.jsonl` per module, against a stand-in for `Shard2`
# (monkeypatched: `scmd/data/view/*.py` is frozen for the v6b build and is not touched), in process
# (`--jobs 1`), with the repository's cst2k (the fixture's tokenizer id).


class _MainView:
    """What `build.main` reads off a `Shard2`: `dir`, `manifest`, `const`, `ex("proof", i)`."""

    def __init__(self, d: Path, doc, view_id: str = "V" * 64):
        d.mkdir(parents=True, exist_ok=True)
        self.dir = d
        self.const = np.asarray([int(r["tree"]["c"]) for r in doc["rows"]], dtype=np.int64)
        self._proofs = [r["proof"] for r in doc["rows"]]
        (d / "manifest.json").write_text(json.dumps({"view_id": view_id}), encoding="utf-8")
        (d / "splits.json").write_text(json.dumps({"assignment_by_id": {
            str(int(r["tree"]["c"])): r["assignment"] for r in doc["rows"]}}), encoding="utf-8")
        self.manifest = {"view": {"view_id": view_id},
                         "tokenizer": {"tokenizer_id": doc["tokenizer_id"], "artifact": None},
                         "files": {"examples/const.i64": "a" * 64, "examples/proof_holes.i32": "b" * 64}}

    def ex(self, key, i):
        assert key == "proof"
        return np.asarray(self._proofs[i], dtype=np.int32)


def _write_trees(d: Path, rows, modules=None) -> Path:
    """`rows`' tree rows as one `<module>.jsonl` per module (only `modules`, when given)."""
    d.mkdir(parents=True, exist_ok=True)
    by: dict[str, list] = {}
    for r in rows:
        by.setdefault(r["tree"]["module"], []).append(r["tree"])
    for m, ts in by.items():
        if modules is None or m in modules:
            (d / f"{m}.jsonl").write_text("".join(json.dumps(t, ensure_ascii=False) + "\n" for t in ts),
                                          encoding="utf-8")
    return d


def _pop_fixture(p: Path, entries: dict) -> Path:
    p.write_text(json.dumps({"format": "scmd-v6-population/1", "populations": entries}), encoding="utf-8")
    return p


def _entry(cs, view_id="V" * 64, sha=None):
    names = sorted(f"n{c}" for c in cs)
    return {"view_id": view_id, "names": names, "const_ids": [int(c) for c in cs], "n": len(cs),
            "names_sha256": sha or __import__("hashlib").sha256("\n".join(names).encode()).hexdigest()}


@pytest.fixture()
def main_view(doc, tmp_path, monkeypatch):
    view = _MainView(tmp_path / "view", doc)
    monkeypatch.setattr("scmd.data.view.shard2.Shard2", lambda path, **kw: view)
    return view


def _main(view, trees, out, pops, *extra):
    argv = ["--view", str(view.dir), "--trees", *[str(t) for t in trees], "--out", str(out),
            "--populations", str(pops), "--jobs", "1", *extra]
    assert B.main(argv) == 0
    return json.loads((Path(out) / "manifest.json").read_text(encoding="utf-8"))


def test_build_refuses_a_population_fixture_without_its_key(doc, main_view, tmp_path):
    """V13-07's Close-by: a fixture lacking the population the caller names is a NAMED refusal, never
    a KeyError — and so are a fixture with no populations, an entry missing a field the pin needs, and
    an entry drawn on another view. Each refuses before any pass runs (no tree file is read)."""
    trees = _write_trees(tmp_path / "trees", doc["rows"])
    cs = [int(r["tree"]["c"]) for r in doc["rows"]]
    v6 = _pop_fixture(tmp_path / "v6.json", {"mathlib": _entry(cs[:3]), "p2m": _entry(cs[3:5])})
    with pytest.raises(SystemExit, match=r"has no population \['test1000'\].*it has \['mathlib', 'p2m'\]"):
        B.main(["--view", str(main_view.dir), "--trees", str(trees), "--out", str(tmp_path / "o"),
                "--populations", str(v6), "--population-keys", "test1000", "--jobs", "1"])
    empty = _pop_fixture(tmp_path / "empty.json", {})
    with pytest.raises(SystemExit, match="no populations"):
        _main(main_view, [trees], tmp_path / "o", empty)
    lacking = _entry(cs[:3])
    del lacking["const_ids"]
    with pytest.raises(SystemExit, match=r"population 'mathlib' .*lacks \['const_ids'\]"):
        _main(main_view, [trees], tmp_path / "o", _pop_fixture(tmp_path / "l.json", {"mathlib": lacking}))
    with pytest.raises(SystemExit, match="population 'p2m' was drawn on view WWWWWWWWWWWWWWWW"):
        _main(main_view, [trees], tmp_path / "o", _pop_fixture(
            tmp_path / "w.json", {"mathlib": _entry(cs[:3]), "p2m": _entry(cs[3:5], "W" * 64)}))
    assert not (tmp_path / "o").exists()


def test_build_pins_every_population_of_the_fixture_and_reports_each(doc, main_view, tmp_path):
    """R11 / R20: a v6 fixture (one population per slice) is pinned WHOLE — `population_shas` maps
    each key to its `names_sha256`, the report has one block per population — and `TreeShard` accepts
    any pinned sha, refusing one that is not. A v6 sidecar carries no scalar `population_sha` (there
    is no one population); `--population-keys` pins a named subset."""
    trees = _write_trees(tmp_path / "trees", doc["rows"])
    cs = [int(r["tree"]["c"]) for r in doc["rows"]]
    ents = {"mathlib": _entry(cs[:3]), "p2m": _entry(cs[3:5]), "std": _entry(cs[5:6])}
    m = _main(main_view, [trees], tmp_path / "side", _pop_fixture(tmp_path / "v6.json", ents))
    assert m["population_shas"] == {k: e["names_sha256"] for k, e in ents.items()}
    assert "population_sha" not in m
    rep = m["report"]["populations"]
    assert sorted(rep) == ["mathlib", "p2m", "std"]
    assert [rep[k]["n"] for k in ("mathlib", "p2m", "std")] == [3, 2, 1]
    assert all(rep[k]["ok"] + len(rep[k]["root_escapes"]) == rep[k]["n"] for k in rep)
    assert "test1000" not in m["report"] and "positions_test1000" not in m["report"]["canvas"]
    assert m["report"]["join"]["with_tree_row"] == len(cs)
    for k in ents:
        TreeShard(tmp_path / "side", view=main_view, population_sha=ents[k]["names_sha256"], verify=True)
    with pytest.raises(SidecarMismatch, match="built for populations"):
        TreeShard(tmp_path / "side", population_sha="Q" * 64)
    sub = _main(main_view, [trees], tmp_path / "side2", _pop_fixture(tmp_path / "v6b.json", ents),
                "--population-keys", "p2m")
    assert sub["population_shas"] == {"p2m": ents["p2m"]["names_sha256"]}


def test_build_keeps_the_v5e_single_population_field(doc, main_view, tmp_path):
    """The v5e shape (`test1000` alone) still writes the scalar `population_sha` it always wrote, and
    the `test1000` report keys, beside `population_shas`; and a sidecar whose manifest carries ONLY
    the scalar (every sidecar built before R20) still loads and checks its pin."""
    trees = _write_trees(tmp_path / "trees", doc["rows"])
    cs = [int(r["tree"]["c"]) for r in doc["rows"]]
    e = _entry(cs[:4])
    m = _main(main_view, [trees], tmp_path / "side", _pop_fixture(tmp_path / "v5e.json", {"test1000": e}))
    assert m["population_sha"] == e["names_sha256"] and m["population_shas"] == {"test1000": e["names_sha256"]}
    assert m["report"]["test1000"]["n"] == 4 and "positions_test1000" in m["report"]["canvas"]
    assert "forbidden_rows_test1000" in m["report"]["legality"]
    # an old manifest: no `population_shas`
    mp = tmp_path / "side" / "manifest.json"
    old = json.loads(mp.read_text(encoding="utf-8"))
    del old["population_shas"]
    mp.write_text(json.dumps(old), encoding="utf-8")
    TreeShard(tmp_path / "side", population_sha=e["names_sha256"])
    with pytest.raises(SidecarMismatch, match="built for population"):
        TreeShard(tmp_path / "side", population_sha="Q" * 64)


def test_build_reads_several_tree_directories_as_one(doc, main_view, tmp_path):
    """`--trees out/ out-heavy/` (the v6a dump's two directories): the files of every directory, in
    one name order, are the source — the sidecar's arrays and `tree_source_sha` are the single
    directory's — and a module dumped in two of them is refused (which copy is current is not the
    build's to guess), as is a directory with no dump file."""
    mods = sorted({r["tree"]["module"] for r in doc["rows"]})
    one = _write_trees(tmp_path / "one", doc["rows"])
    a = _write_trees(tmp_path / "a", doc["rows"], set(mods[::2]))
    b = _write_trees(tmp_path / "b", doc["rows"], set(mods[1::2]))
    pops = _pop_fixture(tmp_path / "p.json", {"mathlib": _entry([int(doc["rows"][0]["tree"]["c"])])})
    m1 = _main(main_view, [one], tmp_path / "s1", pops)
    m2 = _main(main_view, [a, b], tmp_path / "s2", pops)
    assert m2["tree_files"] == m1["tree_files"] == len(mods)
    assert m2["tree_source_sha"] == m1["tree_source_sha"]
    assert m2["tree_source"] == [str(a), str(b)] and m1["tree_source"] == str(one)
    assert {k: v for k, v in m2["files"].items()} == m1["files"]
    _write_trees(tmp_path / "dup", doc["rows"], {mods[0]})
    with pytest.raises(SystemExit, match=rf"{mods[0]}\.jsonl is in both"):
        _main(main_view, [one, tmp_path / "dup"], tmp_path / "s3", pops)
    (tmp_path / "nothing").mkdir()
    with pytest.raises(SystemExit, match="no <module>.jsonl"):
        _main(main_view, [one, tmp_path / "nothing"], tmp_path / "s4", pops)
