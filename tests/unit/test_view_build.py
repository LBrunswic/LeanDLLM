"""The v5d view builder (plan D-1): one reference span, one token; BASE by database id; every row
accounted for. A character-level tokenizer stands in, so each assertion is about the builder."""
from __future__ import annotations

import copy

import pytest

from scmd.data.shard import (PROV_CONST_ID, Manifest, ShardError, ShardGeometry, ShardReader,
                             write_shard)
from scmd.data.view.build import ANON, ViewBuilder, gold_of, written_span
from scmd.data.view.encode import EncodeError, encode, outermost, token_spans
from scmd.data.view.source import FixtureLayer, Ref
from scmd.data.view.spec import ViewSpec

V = 16384


class CharTok:
    """One token per codec character: id = code point % 1000 + 1. `⟨c⟩` and `<unk>` are reserved."""

    vocab_size = V

    def __init__(self, anon: bool = True):
        self.anon = anon

    def encode_codec_with_offsets(self, s):
        return [ord(c) % 1000 + 1 for c in s], [(i, i + 1) for i in range(len(s))]

    def encode_codec(self, s):
        return self.encode_codec_with_offsets(s)[0]

    def token_to_id(self, t):
        return {"<unk>": None, ANON: 2000 if self.anon else None}.get(t)

    def encode(self, text):
        from scmd.tok.codec import CODEC
        return self.encode_codec(CODEC.encode(text))


def test_a_written_span_is_one_token_and_the_rest_is_text():
    text = ":= by\n  rw [double_eq]; omega"
    s = text.index("double_eq")
    e = encode(text, [(s, s + 9, V + 0)], CharTok())
    assert e.ids.count(V) == 1
    assert len(e.ids) == len(e.enc) - 9 + 1                 # the span's 9 characters became 1 token
    assert e.enc.startswith(" ")                            # a fragment carries the LEAD space
    c = encode(" (x₀ : ℕ)", [], CharTok(), continuation=True)
    assert not c.enc.startswith("  ") and c.enc == " (x₀ : ℕ)"


def test_overlapping_written_spans_are_refused():
    with pytest.raises(EncodeError):
        encode("abcdef", [(0, 3, V), (2, 5, V + 1)], CharTok())


def test_a_tactic_span_becomes_the_token_range_covering_it():
    text = ":= by\n  rw [foo]\n  omega"
    s = text.index("rw [foo]")
    e = encode(text, [(text.index("foo"), text.index("foo") + 3, V)], CharTok())
    (spans, inexact) = token_spans(e, [(s, s + 8), (text.index("omega"), len(text))])
    a, b = spans[0]
    assert V in e.ids[a:b] and inexact == 0
    assert outermost([(0, 10), (2, 5), (0, 10), (11, 12)]) == [(0, 10), (11, 12)]


def test_a_universe_instantiation_is_not_part_of_the_reference():
    """The explicit render rungs print `AddOpposite.{u_2}`, one span. The token replaces the name; the
    levels stay text, so the decoded statement still states them (4,533 of the v5d pilot's statement
    spans carry one). A `.{` inside a «»-escaped component is part of the name."""
    text = "(x₀ : AddOpposite.{u_2} ℕ) : «a.{b»"
    s = text.index("AddOpposite")
    assert written_span(text, Ref(s, s + len("AddOpposite.{u_2}"), 1, "term")) == (s, s + len("AddOpposite"))
    s = text.index("«a")
    assert written_span(text, Ref(s, len(text), 1, "term")) == (s, len(text))
    st = "(x₀ : ℕ) : double.{u} (x₀ + 1) = 2 * x₀ + 2"
    e = encode(st, [(*written_span(st, Ref(11, 22, 2, "term")), V)], CharTok())
    assert e.ids.count(V) == 1 and e.enc.endswith(".{u} (x₀ + 1) = 2 * x₀ + 2")


SIG_DOUBLE_EQ = {"text": "(x₀ : ℕ) : double x₀ = 2 * x₀", "refs": [[11, 17, 2, "term"]]}
FIX = {
    "database_id": "d" * 64,
    "constants": {
        "1": {"name": "Mini.double_eq", "role": "premise", "sig": SIG_DOUBLE_EQ},
        "2": {"name": "Mini.double", "role": "definition", "sig": {"text": "(x₀ : ℕ) : ℕ", "refs": []}},
        "3": {"name": "Mini.Pt", "role": "inductive"},                       # no render
        "5": {"name": "Mini.A.uses_premise", "role": "premise"},
        "6": {"name": "Mini.A.foo", "role": "premise"},
        "7": {"name": "Mini.A.twin", "role": "premise"},
        "8": {"name": "Mini.A.uses_pt", "role": "premise"},
    },
    "rows": [
        {"row": 0, "const_id": 5, "module": "Mini.Targets.A", "status": "ok",
         "statement": {"text": "(x₀ : ℕ) : double (x₀ + 1) = 2 * x₀ + 2", "refs": [[11, 17, 2, "term"]]},
         "proof": {"text": ":= by\n  rw [double_eq]; omega", "refs": [[12, 21, 1, "term"]]},
         "tactics": [[6, 28, "Lean.Parser.Tactic.tacticSeq"], [8, 22, "Lean.Parser.Tactic.rwSeq"],
                     [24, 29, "Lean.Parser.Tactic.omega"]]},
        {"row": 1, "const_id": 6, "module": "Mini.Targets.A", "status": "ok",
         "statement": {"text": "(x₀ : ℕ) : double x₀ = x₀ + x₀", "refs": [[11, 17, 2, "term"]]},
         "proof": {"text": ":= rfl", "refs": []}},
        {"row": 2, "const_id": 7, "module": "Mini.Targets.A", "status": "not_written",
         "statement": {"text": "(x₀ : ℕ) : x₀ = x₀", "refs": []}},
        {"row": 3, "const_id": 8, "module": "Mini.Targets.A", "status": "ok",
         "statement": {"text": "Pt.x p = 0", "refs": [[0, 4, 3, "field_notation"]]},
         "proof": {"text": ":= rfl", "refs": []}},
    ],
}


def spec(**over):
    raw = {"view": {"name": "t", "database_id": "d" * 64},
           "tokenizer": {"key": "char", "certified": False},
           "geometry": {"lt": 128, "ly": 384, "lp": 80, "k_choices": [8, 16, 32, 64], "k_max": 64},
           "slots": {"depth2": "anonymous"}}
    for k, v in over.items():
        raw[k] = {**raw.get(k, {}), **v}
    return ViewSpec.from_dict(raw)


def test_gold_is_every_denoting_constant_in_order_of_first_appearance():
    rows = list(FixtureLayer(FIX).rows())
    assert gold_of(rows[0]) == [2, 1]                         # `double` (statement), then `double_eq`
    assert gold_of(rows[3]) == [3]                            # a text-written field still needs a slot


def test_the_builder_points_at_gold_by_id_and_accounts_for_every_row():
    b = ViewBuilder(FixtureLayer(FIX), spec(), CharTok(), vocab_size=V)
    exs = list(b.examples())
    st = b.stats
    assert st.identity() and st.n_rows == 4 and st.n_emitted == 2
    assert dict(st.refusals) == {"status:not_written": 1, "gold_unrenderable": 1}
    ex = exs[0]
    assert ex.deps == ["2", "1"] and ex.gold == [0, 2, 0, 1] and ex.prov == (0, 5)
    assert ex.target.count(V + 0) == 1 and ex.proof.count(V + 1) == 1   # double -> j=0, double_eq -> j=1
    # the slot of `double_eq` writes its own `double` as the ONE anonymous token
    assert 2000 in ex.premises[1] and st.n_anon_refs >= 1
    # the tactic steps are the outermost NON-container records: `rw [double_eq]` and `omega`
    assert len(ex.spans) == 2
    assert exs[1].deps == ["2"]


def test_a_view_refuses_any_other_database():
    doc = copy.deepcopy(FIX)
    doc["database_id"] = "e" * 64
    with pytest.raises(ValueError, match="NC-14"):
        ViewBuilder(FixtureLayer(doc), spec(), CharTok(), vocab_size=V)


def test_rows_over_the_largest_k_are_refused_and_counted():
    b = ViewBuilder(FixtureLayer(FIX), spec(geometry={"k_choices": [1], "k_max": 1}), CharTok(),
                    vocab_size=V)
    list(b.examples())
    assert b.stats.refusals["gold_over_k_max"] == 1 and b.stats.identity()


def test_without_an_anonymous_token_each_reference_is_counted_as_text():
    b = ViewBuilder(FixtureLayer(FIX), spec(), CharTok(anon=False), vocab_size=V)
    list(b.examples())
    assert b.stats.n_anon_as_text == b.stats.n_anon_refs > 0


def test_the_shard_carries_gold_ids_and_const_id_provenance(tmp_path):
    b = ViewBuilder(FixtureLayer(FIX), spec(), CharTok(), vocab_size=V)
    geom = ShardGeometry(vocab_size=V)
    man = Manifest(schema=2, corpus_id="t", tokenizer_id="t", geometry=geom, n_examples=0, split="all",
                   seed=0)
    write_shard(tmp_path, b.examples(), manifest=man, geom=geom, provenance_format=PROV_CONST_ID)
    r = ShardReader(tmp_path)
    assert r.has_gold and r.example(0)["gold"] == [2, 1] and r.example(0)["const_id"] == 5
    assert r.example(0)["decl_ord"] is None and list(r.const_ids()) == [5, 6]
    with pytest.raises(ShardError, match="ordinals"):
        r.decl_ords()
    assert "gold.u16" in r.manifest.array_sha and not r.verify_arrays()


def test_a_partial_gold_array_is_refused(tmp_path):
    b = ViewBuilder(FixtureLayer(FIX), spec(), CharTok(), vocab_size=V)
    exs = list(b.examples())
    exs[1].gold = None
    geom = ShardGeometry(vocab_size=V)
    man = Manifest(schema=2, corpus_id="t", tokenizer_id="t", geometry=geom, n_examples=0, split="all",
                   seed=0)
    with pytest.raises(ShardError, match="every row or none"):
        write_shard(tmp_path, iter(exs), manifest=man, geom=geom, provenance_format=PROV_CONST_ID)


def _wide_fixture(n_lemmas: int = 12):
    """FIX plus two rows citing `n_lemmas` premises each, so every K has distractors to draw."""
    doc = copy.deepcopy(FIX)
    for w, base in enumerate((100, 200)):
        text, refs = ":= by\n  simp [", []
        for j in range(n_lemmas):
            c = base + j
            doc["constants"][str(c)] = {"name": f"Mini.L{w}.lem{j}", "module": f"Mini.L{j % 3}",
                                        "role": "premise",
                                        "sig": {"text": f"(x₀ : ℕ) : x₀ + {c} = {c} + x₀", "refs": []}}
            nm = f"lem{j}"
            refs.append([len(text), len(text) + len(nm), c, "term"])
            text += nm + (", " if j < n_lemmas - 1 else "]")
        t = 90 + w
        doc["constants"][str(t)] = {"name": f"Mini.A.wide{w}", "module": "Mini.Targets.A", "role": "premise"}
        doc["rows"].append({"row": 4 + w, "const_id": t, "module": "Mini.Targets.A", "status": "ok",
                            "statement": {"text": "(x₀ : ℕ) : x₀ = x₀", "refs": []},
                            "proof": {"text": text, "refs": refs}})
    return doc


def test_a_view_shard_assembles_by_id_with_distractors_from_its_universe(tmp_path):
    """The training path end to end on a built view: gold by id from the shard, distractors from the
    universe sidecar, pointers re-pointed to the epoch's slots, and no name joined anywhere."""
    from scmd.data.dataset import EpochSpec, ScmdDataset
    from scmd.data.distractors import PremisePools
    from scmd.data.names import NamePool
    from scmd.data.view import universe as U
    from scmd.data.view.build import build_view

    tok = CharTok()
    man, st = build_view(FixtureLayer(_wide_fixture()), spec(), tok, tmp_path, vocab_size=V,
                         tokenizer_id="t" * 64)
    assert st.identity() and man.extra["view"]["universe_n"] >= 26
    uni = U.load(tmp_path, expect_database_id="d" * 64)
    assert "5" in uni.module_of and "5" not in uni.drawable          # a target, for siblings only
    reader = ShardReader(tmp_path)
    pools = PremisePools.build(uni.module_of, drawable=uni.drawable, namespace_of=uni.namespace_of)
    # a character tokenizer spends one token per character, so the name budget is widened here only
    names = NamePool.build(tok, size=256, seed=0, taken=set(uni.name_of.values()), max_name_tokens=48)
    ds = ScmdDataset(reader, pools=pools, slot_tokens=uni.rests, deps_by_decl={}, names=names,
                     hard_by_decl={}, spec=EpochSpec(0, 0, 1), k_choices=[8])
    for i in range(len(reader)):
        a = ds[i]
        ex = reader.example(i)
        gold = [str(c) for c in ex["gold"]]
        assert a.k >= 8 and len(a.premises) == a.k
        assert set(gold) <= set(a.names) and str(ex["const_id"]) not in a.names
        assert all(n in uni.drawable for n in a.names)
        # each pointer now names the slot its gold constant was shuffled into
        for tok_id in [t for t in a.proof if t >= V]:
            assert a.names[tok_id - V] in gold
        # a gold slot's text is byte-equal to its universe entry (one renderer)
        for j, n in enumerate(a.names):
            if n in gold:
                assert list(a.premises[j])[-len(uni.rests[n]):] == uni.rests[n]


def test_the_audit_rederives_a_clean_view_and_catches_a_moved_pointer(tmp_path):
    """`scmd.data.view.audit` reads the database again and compares: on a clean view every row
    holds; move one pointer to another gold slot and the pointer row says which."""
    import numpy as np

    from scmd.data.view.audit import audit_view
    from scmd.data.view.build import build_view

    layer = FixtureLayer(_wide_fixture())
    tok = CharTok()
    build_view(layer, spec(), tok, tmp_path, vocab_size=V, tokenizer_id="t" * 64)
    tok.decode_codec = lambda ids: "".join(chr(i - 1) for i in ids if 0 < i < 1000)
    a = audit_view(tmp_path, layer, tok)
    assert a["depth1_in_base_frac"] == 1.0 and a["pointer_mismatch_rows"] == 0
    assert a["gold_slot_universe_equal_frac"] == 1.0 and a["accounting_identity"]["holds"]
    proof = np.fromfile(tmp_path / "proof.u16", dtype=np.uint16)
    k = int(np.flatnonzero(proof == V + 1)[0])
    proof[k] = V + 0                                   # the slot of another gold constant
    proof.tofile(tmp_path / "proof.u16")
    b = audit_view(tmp_path, layer, tok)
    assert b["pointer_mismatch_rows"] == 1 and b["pointer_without_reference"] == 1


def test_the_surface_auc_is_mann_whitney_with_ties_counted_half():
    from scmd.data.view.probes import BANK_REGEX, auc
    assert auc([1.0, 1.0], [0.0, 0.0]) == 1.0 and auc([0.0], [1.0]) == 0.0
    assert auc([1.0, 0.0], [1.0, 0.0]) == 0.5 and auc([], [1.0]) is None
    assert BANK_REGEX.search(" : ∀ x, P x") and not BANK_REGEX.search(" (x₀ : ℕ) : P x₀")


def test_the_universe_carries_the_databases_whole_name_table(tmp_path):
    """A slot name must collide with no constant of the DATABASE, cited or not."""
    from scmd.data.view import universe as U
    from scmd.data.view.build import build_view
    layer = FixtureLayer(FIX)
    build_view(layer, spec(), CharTok(), tmp_path, vocab_size=V, tokenizer_id="t" * 64)
    uni = U.load(tmp_path)
    assert uni.taken == {c["name"] for c in FIX["constants"].values()}
    assert "Mini.A.twin" in uni.taken and "7" not in uni.module_of     # named, never emitted


def test_a_row_with_the_same_canonical_text_as_an_earlier_one_is_refused_as_a_duplicate():
    doc = copy.deepcopy(FIX)
    twin = copy.deepcopy(doc["rows"][1])
    twin.update(row=9, const_id=7, status="ok")              # Mini.A.foo copied under another name
    doc["rows"].append(twin)
    b = ViewBuilder(FixtureLayer(doc), spec(), CharTok(), vocab_size=V)
    list(b.examples())
    assert b.stats.refusals["duplicate"] == 1 and b.stats.identity()
    b2 = ViewBuilder(FixtureLayer(doc), spec(filters={"dedup": "none"}), CharTok(), vocab_size=V)
    list(b2.examples())
    assert "duplicate" not in b2.stats.refusals


def test_equal_text_naming_different_constants_is_not_a_duplicate():
    """The two wide rows read the same (`simp [lem0, …]`) and cite different lemmas: both stay."""
    b = ViewBuilder(FixtureLayer(_wide_fixture()), spec(), CharTok(), vocab_size=V)
    list(b.examples())
    assert "duplicate" not in b.stats.refusals and b.stats.n_emitted == 4


def test_a_gate_run_checks_a_views_universe_bytes(tmp_path):
    """`_corpus_input_check`'s view branch: the sidecar's manifest sha is the live input compared."""
    from scmd.data.view.build import build_view
    from scmd.train.run import RunError, _corpus_input_check
    man, _ = build_view(FixtureLayer(_wide_fixture()), spec(), CharTok(), tmp_path, vocab_size=V,
                        tokenizer_id="t" * 64)
    meta = man.as_dict()
    got = _corpus_input_check(None, meta, tmp_path / "manifest.json", gate=True)
    assert got["corpus_inputs"] == "verified" and got["database_id"] == "d" * 64
    (tmp_path / "universe" / "manifest.json").write_text(
        (tmp_path / "universe" / "manifest.json").read_text() + " ")
    with pytest.raises(RunError, match="universe sidecar"):
        _corpus_input_check(None, meta, tmp_path / "manifest.json", gate=True)


def test_a_views_splits_are_assigned_by_id_and_read_back_positionally(tmp_path):
    """`scmd.data.view.splits`: assign on a built view, write `splits.json`, and `train_rows` returns
    the shard rows that train in every named split, read by const_id rather than through decls.txt."""
    from scmd.data.view import splits as S
    from scmd.data.view.build import build_view
    layer = FixtureLayer(_wide_fixture())
    build_view(layer, spec(), CharTok(), tmp_path, vocab_size=V, tokenizer_id="t" * 64)
    rows = S.split_rows(tmp_path, layer)
    doc = S.assign(rows, seed=1, frac_file=0.5, frac_novel=0.25)
    S.write(tmp_path, doc)
    r = ShardReader(tmp_path)
    side = doc["assignment_by_id"]
    want = tuple(i for i, c in enumerate(r.const_ids().tolist())
                 if all(side[str(c)][s] == "train" for s in S.SPLITS))
    assert S.train_rows(tmp_path, ["file", "novel_premises"]) == want
    with pytest.raises(ValueError, match="temporal"):
        S.train_rows(tmp_path, ["temporal"])
    assert S.audit(rows, doc, [])["cross_split_exact_twins"] == 0


def test_ruling_a2_writes_a_field_notation_span_as_one_pointer():
    """`x₀.restrict` names `Place.restrict` through field notation; under A2 the piece is a pointer."""
    doc = copy.deepcopy(FIX)
    doc["constants"]["3"]["sig"] = {"text": "(x₀ : Pt) : ℕ", "refs": []}
    b = ViewBuilder(FixtureLayer(doc), spec(), CharTok(), vocab_size=V)
    exs = list(b.examples())
    ex = next(e for e in exs if e.deps == ["3"])
    assert ex.target.count(V + 0) == 1 and b.stats.written["field_notation:pointer"] == 1


def test_a_row_spelling_a_constant_outside_every_reference_is_refused_with_its_gap_shape():
    """Lean records no reference for an aesop rule name (GAP-M2-036), so the database keeps it as
    text and a view would show the model the name. The twin, whose name has its span, is emitted."""
    doc = copy.deepcopy(FIX)
    text = ":= by\n  rw [double_eq]; aesop (add simp double_eq)"
    doc["rows"][0]["proof"] = {"text": text, "refs": [[12, 21, 1, "term"]]}
    doc["rows"][0].pop("tactics")
    b = ViewBuilder(FixtureLayer(doc), spec(), CharTok(), vocab_size=V)
    list(b.examples())
    assert b.stats.refusals["spelled_outside_reference"] == 1 and b.stats.identity()
    assert b.stats.spelled_shapes == {"aesop_rule": 1}
    s = text.rindex("double_eq")
    doc["rows"][0]["proof"]["refs"].append([s, s + 9, 1, "term"])
    b = ViewBuilder(FixtureLayer(doc), spec(), CharTok(), vocab_size=V)
    list(b.examples())
    assert b.stats.refusals["spelled_outside_reference"] == 0 and b.stats.n_emitted == 2


def test_a_row_whose_only_spelled_name_is_a_universe_level_is_emitted_and_its_twin_refused():
    """A-14 (the v5d-mathlibonly review, 2026-10-03): NC-11 read `Type u` as the constant `u` of the
    row's namespace, and the view refused 100 `ok` rows for universe names alone, 129 for nothing in
    all. Here `u` resolves to `Mini.A.u`; written as a level, the row is emitted. The twin also
    writes `u` as a term in its proof, and is still refused."""
    doc = copy.deepcopy(FIX)
    doc["constants"]["9"] = {"name": "Mini.A.u", "role": "definition"}
    st = "{x₉ : Type u} (x₀ : ℕ) : double (x₀ + 1) = 2 * x₀ + 2"
    s = st.index("double")
    doc["rows"][0]["statement"] = {"text": st, "refs": [[s, s + 6, 2, "term"]]}
    b = ViewBuilder(FixtureLayer(doc), spec(), CharTok(), vocab_size=V)
    list(b.examples())
    assert b.stats.refusals["spelled_outside_reference"] == 0 and b.stats.n_emitted == 2
    doc["rows"][0]["proof"] = {"text": ":= by\n  rw [double_eq]; exact u", "refs": [[12, 21, 1, "term"]]}
    doc["rows"][0].pop("tactics")
    b = ViewBuilder(FixtureLayer(doc), spec(), CharTok(), vocab_size=V)
    list(b.examples())
    assert b.stats.refusals["spelled_outside_reference"] == 1 and b.stats.spelled_shapes == {"unrecorded": 1}


def test_a_row_whose_written_out_notation_spells_a_constant_is_refused_and_counted():
    doc = copy.deepcopy(FIX)
    doc["rows"][0]["written_out"] = 1
    b = ViewBuilder(FixtureLayer(doc), spec(), CharTok(), vocab_size=V)
    list(b.examples())
    assert b.stats.refusals["written_out_notation"] == 1 and b.stats.identity()
