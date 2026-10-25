"""The code-tree path's Lean drivers without Lean (stage 2, D20/D24): `tools/measure/tree_gold_control.py`
and `tools/measure/tree_k6.py` over a STUBBED oracle, and the D24 helpers they share in
`scmd.lean.tree_print` (`collapse_choice`, `eq_modulo_choice`, `reparse_texts`).

`LeanStub` answers the three request modes the drivers send — `tree_print` (a print and its `eq_p`),
`syntax` (the D24 re-parse of a print) and `kernel` (the verifier's verdict) — so each driver runs end to
end: the sidecar adapter over a real (fixture-built) `scmd-tree/1` sidecar and `TreeAssembler`, the
reduction, and `main` writing its artifacts. No `$data_root`, no Lean, no torch.
"""
from __future__ import annotations

import importlib
import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from scmd.lean import tree_print as TP
from scmd.lean import v5e_verify as VV

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))


def _tool(name: str):
    spec = importlib.util.spec_from_file_location(f"_{name}_drivers_under_test", REPO / "tools" / "measure" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def node(kind, *kids):
    return ["node", TP.name_parts(kind), list(kids)]


def pos(t):
    """A positionless tree back to the positioned syntax-mode shape `positionless` reads."""
    if t[0] == "node":
        k = ".".join(p[1] if p[0] == "s" else str(p[1]) for p in t[1]) if t[1] else "[anonymous]"
        return ["node", k, None, None, [pos(c) for c in t[2]]]
    if t[0] == "atom":
        return ["atom", t[1], None, None]
    if t[0] == "ident":
        v = ".".join(p[1] if p[0] == "s" else str(p[1]) for p in t[2]) if t[2] else "[anonymous]"
        return ["ident", t[1], v, None, None]
    return ["missing"]


SENT = node("Lean.Parser.Command.declValSimple", ["atom", ":="], TP.ident("rfl"))
#: what the parser gives back for SENT when the print is ambiguous: a `choice` whose first alternative
#: is the sent term (D12 collapsed it), inside a paren the parenthesizer added
CHOICE_BACK = node("Lean.Parser.Command.declValSimple", ["atom", ":="],
                   node("choice", node("Lean.Parser.Term.paren", ["atom", "("], TP.ident("rfl"), ["atom", ")"]),
                        TP.ident("Eq.refl")))
OTHER_BACK = node("Lean.Parser.Command.declValSimple", ["atom", ":="], TP.ident("trivial"))


class LeanStub:
    """`tree_print`: printed = `:= <tree sha>`, `eq_p` False for a tree in `eq_false`; `syntax`: the
    positioned tree `reparse[text]` (absent: `syntax: null`); `kernel`: `alpha`, or `type_mismatch` for a
    text in `reject`."""

    def __init__(self, eq_false=(), reparse=None, reject=(), cites=None):
        self.eq_false = {TP.tree_sha(t) for t in eq_false}
        self.reparse = dict(reparse or {})
        self.reject = set(reject)
        #: S50 #20: `kernel` answers carry `src`/`proof_off`/`refs` (the citation check reads them):
        #: `cites[text]` = [name parts] each DENOTED once in the text (none by default)
        self.cites = dict(cites or {})
        self.modes: list[str] = []

    @staticmethod
    def text_of(tree):
        return ":= " + TP.tree_sha(tree)

    def __call__(self, reqs):
        out = []
        for r in reqs:
            self.modes.append(r["mode"])
            if r["mode"] == "tree_print":
                eq = TP.tree_sha(r["tree"]) not in self.eq_false
                out.append({"id": r["id"], "status": "printed", "printed": self.text_of(r["tree"]), "eq_p": eq,
                            "guards": 0, "print_ms": 1, "eq_exact": eq, **({} if eq else {"p_diff": "under x"})})
            elif r["mode"] == "syntax":
                assert r["goals"] == "none" and r["roundtrip"] is False and "tree" not in r
                t = self.reparse.get(r["proof"])
                out.append({"id": r["id"], "status": "alpha", "syntax": pos(t) if t is not None else None,
                            **({} if t is not None else {"syntax_why": "no node at or after proof_off"})})
            else:
                assert r["mode"] == "kernel"
                text = r["proof"].split("\n")[0]
                refs = [["R", 0, 0, len(text.encode()), "term", [list(x) for x in parts], False, "original",
                         "ident", "", ""] for parts in self.cites.get(text, ())]
                out.append({"id": r["id"], "status": "type_mismatch" if text in self.reject else "alpha",
                            "detail": "", "src": r["proof"], "proof_off": 0, "refs": refs, "tactics": []})
        return out, {"n_requests": len(reqs)}


# ── D24 in scmd.lean.tree_print ──────────────────────────────────────────────────────────────────
def test_collapse_choice_takes_the_first_alternative_everywhere():
    t = node("a", node("choice", node("choice", TP.ident("x"), TP.ident("y")), TP.ident("z")), ["atom", "k"])
    assert TP.collapse_choice(t) == node("a", TP.ident("x"), ["atom", "k"])
    assert TP.collapse_choice(SENT) == SENT


def test_eq_modulo_choice_is_paren_and_choice_blind_and_nothing_else():
    assert TP.strip_paren(SENT) != TP.strip_paren(CHOICE_BACK)          # the oracle's eq_p: false
    assert TP.eq_modulo_choice(SENT, CHOICE_BACK)                       # D24: equal
    assert not TP.eq_modulo_choice(SENT, OTHER_BACK)
    # an escape in the sent tree matches whatever its text parsed to, and only there
    esc = node("Lean.Parser.Command.declValSimple", ["atom", ":="], TP.escape("term", "rfl"))
    assert TP.eq_modulo_choice(esc, OTHER_BACK) and TP.eq_modulo_choice(esc, CHOICE_BACK)
    esc2 = node("Lean.Parser.Command.declValSimple", ["atom", "=>"], TP.escape("term", "rfl"))
    assert not TP.eq_modulo_choice(esc2, OTHER_BACK)
    assert TP.eq_modulo_choice(TP.escape(TP.ROOT_ESCAPE, ":= rfl"), OTHER_BACK)


def test_reparse_texts_dedups_and_says_why_a_text_has_no_tree():
    stub = LeanStub(reparse={":= a": CHOICE_BACK})
    t1, t2 = VV.Target("t1", 1, "M", (("s", "t1"),)), VV.Target("t2", 2, "N", (("s", "t2"),))
    got = TP.reparse_texts([(t1, ":= a"), (t1, ":= a"), (t2, ":= a"), (t1, ":= b")], check=stub)
    assert stub.modes == ["syntax"] * 3
    assert got[("t1", VV.proof_sha(":= a"))].tree == CHOICE_BACK and got[("t2", VV.proof_sha(":= a"))].why is None
    b = got[("t1", VV.proof_sha(":= b"))]
    assert b.tree is None and b.why == "no node at or after proof_off"
    req = TP.reparse_request(0, "M", [["s", "x"]], ":= rfl")
    assert req["mode"] == "syntax" and req["proof"] == ":= rfl" and req["const"] == [["s", "x"]]


# ── tree_gold_control.control: D24 beside the oracle's eq_p ─────────────────────────────────────
def test_gold_control_reports_eq_p_uncollapsed_and_modulo_choice():
    gc = _tool("tree_gold_control")
    a, b2, c3 = SENT, node("Lean.Parser.Command.declValSimple", ["atom", ":="], TP.ident("Iff.rfl")), \
        node("Lean.Parser.Command.declValSimple", ["atom", ":="], TP.ident("le_rfl"))
    stub = LeanStub(eq_false=[a, b2], reparse={LeanStub.text_of(a): CHOICE_BACK, LeanStub.text_of(b2): OTHER_BACK},
                    reject={LeanStub.text_of(c3)})
    tg = [VV.Target(f"t{i}", i, f"M{i}", (("s", f"t{i}"),)) for i in range(4)]
    items = [gc.GoldItem(tg[0], a), gc.GoldItem(tg[1], b2), gc.GoldItem(tg[2], c3),
             gc.GoldItem(tg[3], None, None, "render_error:RenderError: x")]
    res = gc.control(items, print_check=stub, verify_fn=lambda cands: VV.verify(cands, check=stub),
                     reparse_fn=lambda xs: TP.reparse_texts(xs, check=stub))
    assert res["eq_p"]["uncollapsed"] == {"true": 1, "false": 2, "rate": round(1 / 3, 6)}
    assert res["eq_p"]["mod_choice"]["true"] == 2 and res["eq_p"]["mod_choice"]["unknown"] == 0
    assert res["accepted"] == 2 and res["render_error"] == 1 and res["no_gold_tree"] == 0
    assert res["classes"] == {"accepted": 2, "rejected": 1, "render_error:RenderError: x": 1}
    rows = {r["target"]: r for r in res["rows"]}
    assert rows["t0"]["eq_p_mod_choice"] is True and rows["t1"]["eq_p_mod_choice"] is False
    assert rows["t2"]["eq_p_mod_choice"] is True and rows["t0"]["reparse"] == "ok"
    # without the re-parse D24 is unmeasured, never guessed
    res0 = gc.control(items, print_check=stub, verify_fn=lambda cands: VV.verify(cands, check=stub))
    assert res0["eq_p"]["mod_choice"]["measured"] is False and res0["eq_p"]["mod_choice"]["unknown"] == 2


def test_spread_takes_one_target_per_module_first():
    gc = _tool("tree_gold_control")
    pop = [(f"n{i}", i) for i in range(12)]
    mod = {i: f"M{i // 4}" for i in range(12)}                         # three modules of four
    s = gc.spread(pop, 3, mod.__getitem__, seed=1)
    assert len(s) == 3 and len({mod[c] for _, c in s}) == 3 and s == sorted(s, key=pop.index)
    assert gc.spread(pop, 3, mod.__getitem__, seed=1) == s
    assert len(gc.spread(pop, 5, mod.__getitem__, seed=1)) == 5 and gc.spread(pop, 99, mod.__getitem__, 1) == pop


# ── tree_gold_control.sidecar_items over a fixture-built sidecar and the real TreeAssembler ──────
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


class _FakeAsm:
    """The view assembler's surface `TreeAssembler` and `sidecar_items` read: each hole is injected as
    the pointer `V_out + j` of its constant's slot `j` (the `none` arm: no core, V_out = V)."""

    def __init__(self, view, holes, vocab_size):
        self.s = view
        self.holes = holes
        self.self_id = 8
        self.layout = SimpleNamespace(vocab_size=vocab_size, v_out=vocab_size)
        self.arm = SimpleNamespace(core=[])
        #: the view's `⟨c⟩` id, which `TreeAssembler`'s unresolved-hole guard reads (tt2/integration);
        #: this fake resolves every hole, so it never writes it
        self.overflow_id = 999_999

    def assemble(self, i, *, seed=0, epoch=0, draw=None, plan=None):
        consts = sorted(set(self.holes[i]))
        it = iter(self.holes[i])
        proof = [self.layout.v_out + consts.index(next(it)) if x == -1 else int(x) for x in self.s.ex("proof", i)]
        return SimpleNamespace(proof=proof, slot_consts=consts, const_id=int(self.s.const[i]))


@pytest.fixture(scope="module")
def fixture_sidecar(tmp_path_factory):
    from scmd.data.tree import build as B
    from scmd.data.tree import vocab as VB
    from scmd.data.tree.assemble import TreeAssembler
    from scmd.data.tree.shard import TreeShard
    from scmd.tok.cst.tokenizer import Cst2k

    doc = json.loads((REPO / "tests" / "fixtures" / "tree_train_rows.json").read_text(encoding="utf-8"))
    tok = Cst2k.load()
    vocab, _, results = B.build_in_memory(doc["rows"], tok, train=lambda c: True)
    tmp = tmp_path_factory.mktemp("sidecar")
    consts = [r["tree"]["c"] for r in doc["rows"]]
    view = _FakeView(tmp, consts, [r["proof"] for r in doc["rows"]])
    out = tmp / "side"
    vsha, _, _ = B.write_sidecar(out, [r[0] for r in results], [r[1] for r in results], consts, vocab)
    B.write_manifest(out, {"format": "scmd-tree/1", "view_id": "V" * 64, "vocab_sha": vsha,
                           "vocab_doc_sha": VB.grammar_sha(vocab),
                           "view_manifest_sha256": B.sha256_file(tmp / "manifest.json"),
                           "view_const_sha256": "a" * 64, "view_proof_holes_sha256": "b" * 64,
                           "tokenizer_id": "T" * 64, "splits_sha256": B.sha256_file(tmp / "splits.json"),
                           "population_sha": "P" * 64})
    sh = TreeShard(out, view=view, population_sha="P" * 64)
    asm = _FakeAsm(view, [r["proof_holes"] for r in doc["rows"]], len(tok.alphabet.keys))
    return doc, tok, TreeAssembler(asm, sh)


def test_sidecar_items_render_every_fixture_row_through_the_assembler(fixture_sidecar):
    gc = _tool("tree_gold_control")
    doc, tok, ta = fixture_sidecar
    layer = SimpleNamespace(module_of=lambda c: f"M{int(c) % 3}", parts=lambda c: (("s", "Ns"), ("s", f"c{int(c)}")))
    rows = [(f"k{r['tree']['c']}", j) for j, r in enumerate(doc["rows"])]
    flat = []
    items = gc.sidecar_items(rows, tree_asm=ta, tok=tok, layer=layer, bare_of=lambda c: None,
                             target_of=lambda name, c, m, parts: VV.Target(name, c, m, tuple(parts)),
                             load_seed=20261004, load_epoch=0,
                             flat_text=lambda a, bare: flat.append(a.const_id) or "FLAT")
    assert [it.why for it in items] == [None] * len(rows) and ta.unresolved == 0
    assert flat == [int(r["tree"]["c"]) for r in doc["rows"]]
    blob = json.dumps([it.tree for it in items], ensure_ascii=False)
    # a pointer outside field position is written `_root_.<full name>`, in field position by its last
    # component, `⟨self⟩` by its own; every name is in tree_print's encoding (no `[anonymous]` string)
    assert '["s", "_root_"], ["s", "Ns"]' in blob and '"[anonymous]"' not in blob
    j = next(j for j, r in enumerate(doc["rows"]) if r["feature"] == "fieldidx_const")
    assert any(i[2] == [["s", f"c{h}"]] for i in TP_idents(items[j].tree) for h in doc["rows"][j]["proof_holes"])
    # and the control runs on them end to end — S50 #20: each item carries its gold row's BASE, so
    # the prints are verified through the citation check
    assert all(it.base is not None for it in items)
    stub = LeanStub()
    res = gc.control(items, print_check=stub, verify_fn=lambda cands: VV.verify(cands, check=stub),
                     reparse_fn=lambda xs: TP.reparse_texts(xs, check=stub))
    assert res["accepted"] == len(rows) and res["pass"] is True and res["tree_print_failed"] == 0
    assert res["citations"] == "on" and res["n_verified_with_base"] == len(rows)


def test_tree_gold_control_runs_the_citation_check_under_each_gold_rows_base(fixture_sidecar):
    """The R11 tree control under the S50 accept rule (round-7 review, finding 1): every gold print is
    handed to the verifier WITH its gold row's BASE (slots at the load, the arm's core, the release's
    ambient), so a print that names a constant outside it is `refused_citation`, a slot it names is
    fine, and `--citations off` (no BASE) is the old rule and says so."""
    gc = _tool("tree_gold_control")
    doc, tok, ta = fixture_sidecar
    layer = SimpleNamespace(module_of=lambda c: f"M{int(c) % 3}", parts=lambda c: (("s", "Ns"), ("s", f"c{int(c)}")))
    rows = [(f"k{r['tree']['c']}", j) for j, r in enumerate(doc["rows"])]
    kw = dict(tree_asm=ta, tok=tok, layer=layer, bare_of=lambda c: None,
              target_of=lambda name, c, m, parts: VV.Target(name, c, m, tuple(parts)), load_seed=20261004,
              load_epoch=0)
    items = gc.sidecar_items(rows, **kw, ambient=[777])
    j = next(j for j, it in enumerate(items) if ta.view.assemble(rows[j][1]).slot_consts)
    slot = ta.view.assemble(rows[j][1]).slot_consts[0]
    assert items[j].base.n_slots >= 1 and items[j].base.n_ambient == 1
    out_parts, slot_parts, amb_parts = (("s", "Ns"), ("s", "c424242")), layer.parts(slot), layer.parts(777)
    # the print texts, as the stub's tree_print answers them (one pass with no citations)
    first = gc.control(items, print_check=LeanStub(), verify_fn=lambda cands: VV.verify(cands, check=LeanStub()))
    texts = [first["_prints"].for_item(k).printed for k in range(len(items))]
    assert first["accepted"] == len(rows)
    k0 = next(k for k in range(len(items)) if k != j and texts[k] != texts[j])
    stub = LeanStub(cites={texts[k0]: [out_parts], texts[j]: [slot_parts, amb_parts]})
    res = gc.control(items, print_check=stub, verify_fn=lambda cands: VV.verify(cands, check=stub))
    by = {r["target"]: r for r in res["rows"]}
    assert by[items[k0].target.key]["class"] == VV.V_REFUSED_CITATION       # names a constant not shown
    assert by[items[j].target.key]["class"] == VV.V_ACCEPTED                # a slot + an ambient constant
    assert res["citations"] == "on" and res["refused_citation"] == 1 and res["accepted"] == len(rows) - 1
    # without a BASE (the raw source, or --citations off): the pre-S50 rule, recorded as such
    off = gc.sidecar_items(rows, **kw, citations=False)
    res0 = gc.control(off, print_check=stub, verify_fn=lambda cands: VV.verify(cands, check=stub))
    assert res0["citations"] == "off" and res0["accepted"] == len(rows) and res0["refused_citation"] == 0


# ── R11's TREE CORRUPT control (WP-P3): near misses of the gold trees, none may be accepted ──────
def test_corrupt_leaf_ids_moves_every_pointer_leaf_to_another_slot_and_nothing_else():
    """`corrupt_leaf_ids` is `v5e_draw.corrupted_gold`'s rule on a tree's leaf ids: each pointer leaf
    `V_out + j` goes to another REAL slot (never its own), every other leaf is untouched, the draw is
    seeded by (draw_seed, row, variant), and a tree with no pointer leaf — or an example with one
    slot — has nothing to move."""
    gc = _tool("tree_gold_control")
    v_out, k_real = 100, 3
    ids = [-1, 5, v_out + 0, v_out + 2, 7, v_out + 0, 99]
    out = gc.corrupt_leaf_ids(ids, v_out=v_out, k_real=k_real, k=4, draw_seed=1, row=11)
    assert len(out) == 4
    for v in out:
        assert [x for i, x in enumerate(v) if i not in (2, 3, 5)] == [-1, 5, 7, 99]
        assert all(v_out <= v[i] < v_out + k_real and v[i] != ids[i] for i in (2, 3, 5))
    assert out == gc.corrupt_leaf_ids(ids, v_out=v_out, k_real=k_real, k=4, draw_seed=1, row=11)
    assert out != gc.corrupt_leaf_ids(ids, v_out=v_out, k_real=k_real, k=4, draw_seed=2, row=11)
    assert gc.corrupt_leaf_ids(ids, v_out=v_out, k_real=1, k=4, draw_seed=1, row=11) == []
    assert gc.corrupt_leaf_ids([-1, 5, 99], v_out=v_out, k_real=3, k=4, draw_seed=1, row=11) == []


def test_the_tree_corrupt_control_renders_near_misses_of_each_gold_tree_and_none_may_verify(fixture_sidecar):
    """`sidecar_items(corrupt=K)`: K near misses per target whose gold tree has a pointer leaf and
    whose example has two slots or more — each a DIFFERENT tree from the gold, under the gold row's
    BASE — and one excluded item otherwise; `control` + `corrupt_summary` count the excluded apart,
    pass only at 0 accepted with every near miss answered, and fail on one accepted near miss or one
    that never reached a verdict."""
    gc = _tool("tree_gold_control")
    doc, tok, ta = fixture_sidecar
    layer = SimpleNamespace(module_of=lambda c: f"M{int(c) % 3}", parts=lambda c: (("s", "Ns"), ("s", f"c{int(c)}")))
    rows = [(f"k{r['tree']['c']}", j) for j, r in enumerate(doc["rows"])]
    kw = dict(tree_asm=ta, tok=tok, layer=layer, bare_of=lambda c: None,
              target_of=lambda name, c, m, parts: VV.Target(name, c, m, tuple(parts)), load_seed=20261004,
              load_epoch=0)
    gold = {it.target.key: it for it in gc.sidecar_items(rows, **kw)}
    near = gc.sidecar_items(rows, **kw, corrupt=2, draw_seed=1)
    movable = {key for key, j in rows
               if len(ta.view.assemble(j).slot_consts) >= 2
               and any(ta.view.layout.v_out <= x for x in ta.assemble(j)[2])}
    assert movable and len(movable) < len(rows), "the fixture has both kinds"
    by: dict = {}
    for it in near:
        by.setdefault(it.target.key, []).append(it)
    for key, its in by.items():
        if key in movable:
            assert len(its) == 2 and all(it.tree is not None and it.why is None for it in its)
            assert all(it.tree != gold[key].tree and it.base == gold[key].base for it in its)
        else:
            assert [it.why for it in its] == [gc.EXCLUDED_NO_POINTER]
    first = gc.control(near, print_check=LeanStub(), verify_fn=lambda cands: VV.verify(cands, check=LeanStub()))
    texts = sorted({r.printed for r in first["_prints"].printed})
    stub = LeanStub(reject=set(texts))                     # the kernel rejects every near miss
    res = gc.control(near, print_check=stub, verify_fn=lambda cands: VV.verify(cands, check=stub))
    summ = gc.corrupt_summary(res, n_targets=len(rows), k=2, draw_seed=1)
    assert summ["kind"] == gc.KIND_CORRUPT and summ["n_targets"] == len(rows)
    assert summ["n_near_misses"] == 2 * len(movable) and summ["n_excluded_no_pointer"] == len(rows) - len(movable)
    assert res["accepted"] == 0 and summ["unanswered"] == 0 and summ["pass"] is True
    one = LeanStub(reject=set(texts[1:]))                  # one near miss verifies: the control fails
    res1 = gc.control(near, print_check=one, verify_fn=lambda cands: VV.verify(cands, check=one))
    assert res1["accepted"] >= 1 and gc.corrupt_summary(res1, n_targets=len(rows), k=2, draw_seed=1)["pass"] is False
    first_scored = next(k for k, it in enumerate(near) if it.tree is not None)
    broken = list(near)
    broken[first_scored] = gc.GoldItem(near[first_scored].target, None, None, "render_error:X: y")
    res2 = gc.control(broken, print_check=stub, verify_fn=lambda cands: VV.verify(cands, check=stub))
    s2 = gc.corrupt_summary(res2, n_targets=len(rows), k=2, draw_seed=1)
    assert s2["unanswered"] == 1 and s2["pass"] is False, "a near miss that never reached a verdict is no rejection"


def test_corrupt_needs_the_sidecar_source(stubbed, tmp_path):
    gcm, _, _ = stubbed
    pop = tmp_path / "pop.json"
    pop.write_text(json.dumps({"populations": {"test1000": {"names": ["a"], "const_ids": [0], "n": 1}}}))
    with pytest.raises(SystemExit, match="--corrupt needs --source sidecar"):
        gcm.main(["--source", "raw", "--raw", str(_raw(tmp_path)), "--population", str(pop), "--corrupt", "2",
                  "--out", str(tmp_path / "o"), *ORC])


def TP_idents(t, out=None):
    out = [] if out is None else out
    if t[0] == "node":
        for c in t[2]:
            TP_idents(c, out)
    elif t[0] == "ident":
        out.append(t)
    return out


# ── the two mains, end to end over the stub ──────────────────────────────────────────────────────
def _raw(tmp_path: Path) -> Path:
    raw = tmp_path / "raw"
    raw.mkdir()
    for m in range(3):
        lines = [json.dumps({"_module": f"M{m}"})]
        for j in range(3):
            c = 100 * m + j
            lines.append(json.dumps({"id": f"gold:{c}", "c": c, "const": [["s", f"t{c}"]],
                                     "syntax": pos(SENT if j else CHOICE_BACK), "printed": ":= rfl"}))
        (raw / f"M{m}.jsonl").write_text("\n".join(lines) + "\n")
    return raw


@pytest.fixture()
def stubbed(monkeypatch):
    gcm = importlib.import_module("tools.measure.tree_gold_control")
    stub = LeanStub()
    pins = SimpleNamespace(as_dict=lambda: {"scmd_bench": "stub"}, scmd_bench="stub", scmd_bench_commit="0" * 40)
    b = {"tp_pins": pins, "v_pins": pins, "print_check": stub,
         "verify_fn": lambda cands: VV.verify(cands, check=stub),
         "reparse_fn": lambda xs: TP.reparse_texts(xs, check=stub), "log": lambda m: None,
         "caps": {"jobs": 2, "slice_name": "treetrain.slice"},
         "memory": VV.MemoryPolicy(), "dense": {"effective": "reject", "given": None, "release_default": "reject"}}
    seen = {}

    def bind(a):
        seen["jobs"] = a.jobs
        if not 1 <= a.jobs <= gcm.MAX_JOBS:
            raise SystemExit("jobs")
        return b
    monkeypatch.setattr(gcm, "bind_oracles", bind)
    monkeypatch.setattr(gcm, "binaries", lambda b: {"tree_print": {"binary": "stub"}, "verify": {"binary": "stub"}})
    return gcm, stub, seen


#: WP-I: one checkout and its spec are REQUIRED (no default pin to the v4.33.1 checkouts)
ORC = ["--scmd-bench", "stub-bench", "--spec", "stub-spec.toml"]


def test_gold_control_main_raw_dry_run(stubbed, tmp_path):
    gcm, stub, seen = stubbed
    pop = tmp_path / "pop.json"
    pop.write_text(json.dumps({"populations": {"test1000": {
        "names": ["a", "b", "c", "d"], "const_ids": [0, 1, 100, 999], "n": 4}}}))
    out = tmp_path / "gc"
    assert gcm.main(["--source", "raw", "--raw", str(_raw(tmp_path)), "--population", str(pop),
                     "--limit", "3", "--out", str(out), *ORC]) == 0
    doc = json.loads((out / "control.json").read_text())
    assert doc["n_targets"] == 3 and seen["jobs"] == 2 and doc["binaries"]["verify"]["binary"] == "stub"
    assert doc["accepted"] == 2 and doc["no_gold_tree"] == 1          # one per module: 0, 100 and the absent 999
    assert {p.name for p in out.iterdir()} >= {"control.json", "rows.jsonl", "prints.jsonl", "prints.jsonl.meta.json",
                                                "verdicts.jsonl", "verdicts.jsonl.meta.json"}
    assert json.loads((out / "verdicts.jsonl.meta.json").read_text())["cpu_s"]["workers_s"] is None
    assert set(stub.modes) <= {"tree_print", "kernel", "syntax"}
    # S50 #20: a raw row has no BASE — the pre-S50 rule ran, and control.json and the verdict meta
    # say so; the control's bytes get a write-time sidecar
    assert doc["citations"] == "off" and doc["citations_requested"] == "off"
    assert json.loads((out / "verdicts.jsonl.meta.json").read_text())["citations"] == "off"
    from scmd.common.sidecar import SIDECAR_VERIFIED, sidecar_status
    assert sidecar_status(out / "control.json")[1] == SIDECAR_VERIFIED
    with pytest.raises(SystemExit, match="needs --source sidecar"):
        gcm.main(["--source", "raw", "--raw", str(tmp_path / "raw"), "--population", str(pop),
                  "--citations", "on", "--out", str(out), *ORC])
    with pytest.raises(SystemExit):
        gcm.main(["--source", "raw", "--raw", str(tmp_path / "raw"), "--population", str(pop), "--jobs", "5",
                  "--out", str(out), *ORC])


def test_the_control_records_its_memory_and_dense_policies_and_refuses_a_family_it_cannot_size(stubbed, tmp_path):
    """WP-P3 (R1 / R22): `control.json` and the verdict meta record the per-family memory policy and
    the effective dense-name policy the verifier ran under; and a population holding a module whose
    family needs more than the run's heavy cap (P2M: 64 GB) is REFUSED before any Lean worker
    starts, naming the module and the flags — a p2m slice control under the default caps would only
    produce print and verify failures that say nothing about the tree path."""
    gcm, stub, _ = stubbed
    pop = tmp_path / "pop.json"
    pop.write_text(json.dumps({"populations": {"test1000": {"names": ["a", "b"], "const_ids": [0, 1], "n": 2}}}))
    out = tmp_path / "gc"
    assert gcm.main(["--source", "raw", "--raw", str(_raw(tmp_path)), "--population", str(pop),
                     "--out", str(out), *ORC]) == 0
    doc = json.loads((out / "control.json").read_text())
    assert doc["memory"] == VV.MemoryPolicy().as_dict() and doc["dense_names_policy"]["effective"] == "reject"
    meta = json.loads((out / "verdicts.jsonl.meta.json").read_text())
    assert meta["memory"] == doc["memory"] and meta["dense_names_policy"] == doc["dense_names_policy"]
    raw = tmp_path / "rawp2m"
    raw.mkdir()
    (raw / "P2M.Sol.S_heavy.jsonl").write_text("\n".join([json.dumps({"_module": "P2M.Sol.S_heavy"}), json.dumps(
        {"id": "gold:7", "c": 7, "const": [["s", "t7"]], "syntax": pos(SENT), "printed": ":= rfl"})]) + "\n")
    pop7 = tmp_path / "pop7.json"
    pop7.write_text(json.dumps({"populations": {"p2m": {"names": ["t7"], "const_ids": [7], "n": 1}}}))
    with pytest.raises(SystemExit, match=r"P2M\.Sol\.S_heavy \(p2m\) needs .*--heavy-cap-gb"):
        gcm.main(["--source", "raw", "--raw", str(raw), "--population", str(pop7), "--population-key", "p2m",
                  "--out", str(tmp_path / "gc7"), *ORC])
    assert stub.modes.count("tree_print") == 2, "the refused control started no Lean request"


def test_bind_oracles_hands_the_memory_and_dense_policies_to_the_print_and_the_verifier(tmp_path, monkeypatch):
    """`bind_oracles` binds the print (`tree_print.bound_tree_rowcheck`) and the verifier
    (`v5e_verify.bound_rowcheck`, `verify`) under ONE `MemoryPolicy` built from the run's caps
    (their maxima, as `v5e-verify`'s `_memory`), and verifies under the dense-name policy the RELEASE
    decides (R1: `derive` on a v6a scmdb/5 `locals_dense` release, inverting the compaction map on
    each print first; `reject` otherwise), an explicit `--dense-names` winning — as `v5e-verify`."""
    import argparse
    from functools import partial

    from scmd.lean import v5e_dense as VD
    gcm = importlib.import_module("tools.measure.tree_gold_control")
    ap = argparse.ArgumentParser()
    gcm.add_oracle_args(ap)
    rel6, rel5 = tmp_path / "v6a", tmp_path / "v5e"
    for d, man in ((rel6, {"format": "scmdb/5", "features": ["locals_dense"]}), (rel5, {"format": "scmdb/4"})):
        d.mkdir()
        (d / "MANIFEST.json").write_text(json.dumps(man))
    pins = VV.OraclePins("bench", "c" * 40, "s", "h", "w", "tc", "m", "r", "d")
    monkeypatch.setattr(VV, "check_pins", lambda *a, **k: pins)
    seen: dict = {}
    monkeypatch.setattr(TP, "bound_tree_rowcheck", lambda p, **kw: seen.__setitem__("print", kw) or "pc")
    monkeypatch.setattr(VV, "bound_rowcheck", lambda p, **kw: seen.__setitem__("bind", kw) or "vc")
    monkeypatch.setattr(VV, "verify", lambda cands, **kw: seen.__setitem__("verify", kw) or "res")
    b = gcm.bind_oracles(ap.parse_args([*ORC, "--release", str(rel6), "--cap-gb", "8", "--heavy-cap-gb", "64",
                                        "--slice-cap-gb", "64"]))
    assert b["memory"] == VV.MemoryPolicy(8, 64, 64)
    assert seen["print"]["memory"] is b["memory"] and seen["bind"]["memory"] is b["memory"]
    assert b["verify_fn"]([]) == "res" and seen["verify"]["memory"] is b["memory"]
    rw = seen["verify"]["rewrite"]
    assert isinstance(rw, partial) and rw.func is VD.invert_candidates and rw.keywords["release"] == str(rel6)
    assert rw.keywords["scmd_bench"] == "bench" and rw.keywords["served_check"] is True
    assert b["dense"] == {"effective": "derive", "given": None, "release_default": "derive"}
    b = gcm.bind_oracles(ap.parse_args([*ORC, "--release", str(rel5)]))
    b["verify_fn"]([])
    assert seen["verify"]["rewrite"] is None and b["dense"]["effective"] == "reject"
    b = gcm.bind_oracles(ap.parse_args([*ORC, "--release", str(rel6), "--dense-names", "reject"]))
    b["verify_fn"]([])
    assert seen["verify"]["rewrite"] is None and b["dense"] == {"effective": "reject", "given": "reject",
                                                                "release_default": None}


def test_gold_control_population_all_takes_every_raw_row_and_counts_by_family(stubbed, tmp_path):
    """WP-I (corpus v6a): `--population all` is every row of `--raw` that has a tree, named by its id,
    and `by_family` splits the control by corpus family (the module prefix)."""
    gcm, stub, _ = stubbed
    out = tmp_path / "gc-all"
    assert gcm.main(["--source", "raw", "--raw", str(_raw(tmp_path)), "--population", "all", "--out", str(out),
                     *ORC]) == 0
    doc = json.loads((out / "control.json").read_text())
    assert doc["n_targets"] == 9 and doc["no_gold_tree"] == 0 and doc["accepted"] == 9
    assert doc["by_family"] == {"other": {"n": 9, "printed": 9, "eq_p": doc["eq_p"]["uncollapsed"]["true"],
                                          "printed_identical": doc["printed_identical"], "accepted": 9,
                                          "tree_print_failed": 0, "escapes": 0}}
    rows = [json.loads(x) for x in (out / "rows.jsonl").read_text().splitlines()]
    assert sorted(r["target"] for r in rows) == sorted(f"gold:{100 * m + j}" for m in range(3) for j in range(3))
    with pytest.raises(SystemExit, match="raw"):
        gcm.main(["--source", "sidecar", "--population", "all", "--out", str(out), *ORC])


def test_gold_control_needs_a_checkout_and_verifies_on_it_unless_told_otherwise():
    """WP-I: no default checkout (the v4.33.1 pins `~/scmd-bench-tree-print` / `~/scmd-bench-probe`
    9491050 are gone as defaults), the verdicts run on `--scmd-bench` unless `--verify-scmd-bench` names
    another, no commit is expected by default, K10 is off, and the audit is the verifier's `auto`."""
    import argparse
    gcm = importlib.import_module("tools.measure.tree_gold_control")
    ap = argparse.ArgumentParser()
    gcm.add_oracle_args(ap)
    with pytest.raises(SystemExit):
        ap.parse_args([])
    a = ap.parse_args(ORC)
    assert (a.verify_scmd_bench, a.verify_spec, a.expect_verify_commit) == ("", "", "")
    assert a.request_timeout_s is None and a.audit_mode == "auto"


def test_k6_main_dry_run_reports_r1_both_ways_and_kernel_acceptance(stubbed, tmp_path):
    gcm, stub, _ = stubbed
    k6 = _tool("tree_k6")
    out = tmp_path / "k6"
    assert k6.main(["--raw", str(_raw(tmp_path)), "--arm", "strip_paren", "--limit", "9", "--out", str(out),
                    *ORC]) == 0
    doc = json.loads((out / "k6.json").read_text())
    assert doc["n"] == 9 and doc["R1"]["rate"] == 1.0 and doc["kill"] is False
    assert doc["kernel_accepted"] == {"k": 9, "n": 9, "rate": 1.0}
    # the three CHOICE_BACK gold rows: strip_paren keeps the choice, so both identities hold uncollapsed too
    assert doc["R1_uncollapsed"]["rate"] == 1.0 and doc["reinflate_identity_mod_choice"] == 1.0


def test_k6_canon_arm_collapses_choice_and_d24_restores_r1(tmp_path):
    """D12 in the canon arm drops a `choice`; the plain identity fails on such a row and D24's holds."""
    k6 = _tool("tree_k6")
    rows = [("M0", {"id": "g0", "c": 0, "const": [["s", "t0"]], "syntax": pos(CHOICE_BACK), "printed": ":= rfl"})]
    collapse = lambda x: TP.strip_paren(TP.collapse_choice(TP.positionless(x)))  # noqa: E731
    items = k6.k6_items(rows, collapse)
    assert items[0]["reinflate_identity"] is False and items[0]["reinflate_identity_mod_choice"] is True
    p = TP.Printed("M0:g0", "s", "printed", ":= rfl", False, 0, 1, None, {"p_diff": "choice"})
    key = ("M0:g0", VV.proof_sha(":= rfl"))
    r = k6.reduce(items, [p], reparsed={key: TP.Reparsed(*key, CHOICE_BACK, None)},
                  verdicts={key: VV.Checked("M0:g0", 0, "M0", key[1], VV.V_ACCEPTED, "alpha")})
    assert r["R1"]["k"] == 1 and r["R1_uncollapsed"]["k"] == 0 and r["kill"] is False and r["kill_uncollapsed"] is True
    assert r["failures"] == {} and r["failures_uncollapsed"] == {"reinflate_not_identity": 1}
    assert r["eq_p_false_mod_choice_equal"] == 1 and r["kernel_accepted"]["k"] == 1
    unknown = k6.reduce(items, [p], reparsed={})
    assert unknown["R1"]["k"] == 0 and unknown["failures"] == {"eq_p_false_reparse_unknown": 1}


def test_strip_paren_model_keeps_only_a_cdot_scoping_paren():
    """`--strip-paren` hands over the MODEL's shape: every `Term.paren` lifted except one whose term holds
    a `·` before any nested paren (`scmd.data.tree.canon.rewrite`'s rule)."""
    gcm = importlib.import_module("tools.measure.tree_gold_control")
    P = TP.PAREN
    cdot = ["node", gcm.CDOT, [["atom", "·"]]]

    def paren(x):
        return ["node", P, [["node", [["s", "Lean"], ["s", "Parser"], ["s", "Term"], ["s", "hygienicLParen"]], []], x,
                            ["atom", ")"]]]
    app = ["node", [["s", "app"]], [["ident", "f", [["s", "f"]], []], cdot]]
    plain = ["node", [["s", "app"]], [["ident", "g", [["s", "g"]], []], ["atom", "1"]]]
    assert gcm.strip_paren_model(paren(plain)) == plain
    assert gcm.strip_paren_model(paren(app)) == paren(app)               # scopes the `·`: kept
    inner = paren(paren(app))                                            # the inner paren scopes it
    assert gcm.strip_paren_model(inner) == paren(app)
