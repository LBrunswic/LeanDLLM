"""`tools/measure/vocab_study.py`'s load-bearing rules, each on synthetic input and without `$data_root`.

The study's conclusions rest on five mechanical claims, and each has a test here rather than a comment:
  * truncating a 32,768 fit IS the fit at the smaller size — one fit per population gives the ladder;
  * a candidate differs from ms16k in its merges and nothing else — same pre-tokenizer, decoder, specials;
  * decoding the shard's ids and re-encoding the pieces gives the stored ids back, pointer cuts included;
  * raw characters are counted on the whole proof, with the pointer as a placeholder — decoding the
    pieces one by one would strip the space after a pointer as if it were the codec's LEAD;
  * pruning to the closure of what a corpus emits leaves that corpus's encoding unchanged.
NOT A GATE: no `gates.toml` key reads the tool.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "measure"))
import vocab_study as vs  # noqa: E402

# ══ pure rules (unit tier) ═══════════════════════════════════════════════════════════════════════


def test_unigram_stats_on_a_hand_counted_histogram():
    s = vs.unigram_stats([50, 30, 10, 5, 5, 0, 0, 0])
    assert (s["tokens"], s["used"], s["dead"]) == (100, 5, 3)
    assert s["lt10"] == 5 and s["lt100"] == 8
    # 50% is reached by the first id alone; 90% needs 50+30+10
    assert s["ids_covering"]["0.5"] == 1 and s["ids_covering"]["0.9"] == 3
    h = -sum(p * math.log2(p) for p in (0.5, 0.3, 0.1, 0.05, 0.05))
    assert s["entropy_bits"] == pytest.approx(h)
    assert s["effective_vocab"] == pytest.approx(2 ** h)


def test_zipf_slope_recovers_an_exact_power_law():
    counts = [int(1e9 / r ** 1.4) for r in range(1, 6001)]
    assert vs.zipf_slope(counts, 10, 5000) == pytest.approx(-1.4, abs=1e-3)
    assert vs.zipf_slope([5, 4], 1, 2) is None, "fewer than three points is not a slope"


def test_k_distribution_is_assembly_rule():
    # K ~ U{8,16,32,64}, raised to the smallest choice that holds the gold set
    assert vs.k_distribution(3) == {8: .25, 16: .25, 32: .25, 64: .25}
    assert vs.k_distribution(10) == {16: .5, 32: .25, 64: .25}
    assert vs.k_distribution(40) == {64: 1.0}
    assert vs.k_distribution(65) == {}


def _toy_doc():
    """A hand-built BPE document in HF's shape: specials 0-1, alphabet 2-5, merges 6-8."""
    vocab = {"<pad>": 0, "<unk>": 1, "a": 2, "b": 3, "c": 4, "▁": 5, "ab": 6, "abc": 7, "▁ab": 8}
    return {"model": {"type": "BPE", "vocab": vocab, "merges": [["a", "b"], ["ab", "c"], ["▁", "ab"]]},
            "added_tokens": [{"id": 0, "content": "<pad>"}, {"id": 1, "content": "<unk>"}]}


def test_truncation_cuts_by_result_id_and_keeps_merges_consistent():
    doc = _toy_doc()
    cut = vs.truncate_doc(doc, 7)
    assert set(cut["model"]["vocab"]) == {"<pad>", "<unk>", "a", "b", "c", "▁", "ab"}
    assert cut["model"]["merges"] == [["a", "b"]]
    assert doc["model"]["merges"] == [["a", "b"], ["ab", "c"], ["▁", "ab"]], "the input is not mutated"
    # the older "a b" string spelling truncates the same way
    old = json.loads(json.dumps(doc))
    old["model"]["merges"] = ["a b", "ab c", "▁ ab"]
    assert vs.truncate_doc(old, 8)["model"]["merges"] == ["a b", "ab c"]


def test_truncation_refuses_non_contiguous_ids():
    doc = _toy_doc()
    doc["model"]["vocab"]["zz"] = 42
    with pytest.raises(ValueError, match="contiguous"):
        vs.truncate_doc(doc, 8)


def test_closure_pulls_in_intermediates_and_prune_reindexes():
    doc = _toy_doc()
    table, alpha = vs.merge_table(doc)
    assert table == {6: (2, 3), 7: (6, 4), 8: (5, 6)} and alpha == {2, 3, 4, 5}
    need = vs.closure([7], table)            # "abc" needs "ab", then "a", "b" and "c"
    assert need == {7, 6, 2, 3, 4}
    pr = vs.prune_doc(doc, need)
    assert pr["model"]["vocab"] == {"<pad>": 0, "<unk>": 1, "a": 2, "b": 3, "c": 4, "ab": 5, "abc": 6}
    assert pr["model"]["merges"] == [["a", "b"], ["ab", "c"]]
    assert [t["id"] for t in pr["added_tokens"]] == [0, 1]


def test_split_unk_cuts_the_placeholder_out_of_fit_text():
    assert vs.split_unk(" foo<unk>bar<unk>") == [" foo", "bar"]
    assert vs.split_unk("<unk>") == []


def test_vectorised_keep_is_geometry_selection():
    np = pytest.importorskip("numpy")
    from scmd.data.shard import geometry_selection
    rng = np.random.default_rng(0)
    n = 500
    cols = {"target_len": rng.integers(1, 400, n), "proof_len": rng.integers(1, 900, n),
            "n_premises": rng.integers(0, 80, n), "max_premise_len": rng.integers(0, 200, n)}
    frm = {"lt": 8192, "ly": 16384, "lp": 256, "k_max": 208, "name_lp": 8}
    for lt, ly, lp, k in vs.GEOMETRIES.values():
        kept, _, _ = geometry_selection({k_: v.tolist() for k_, v in cols.items()}, frm,
                                        {"lt": lt, "ly": ly, "lp": lp, "k_max": k, "name_lp": 8})
        mask = vs.geometry_keep(cols["target_len"], cols["proof_len"], cols["n_premises"], lt, ly, k)
        assert np.flatnonzero(mask).tolist() == kept


def test_slot_offsets_stay_integer_on_the_stored_uint16_lengths():
    """The first full run's failure: uint16 cumsum -> uint64, + [0] -> float64, np.repeat refuses."""
    np = pytest.importorskip("numpy")
    lens = np.asarray([3, 0, 5, 248], np.uint16)
    off = vs.slot_offsets(lens)
    assert off.dtype == np.int64 and off.tolist() == [0, 3, 3, 8, 256]
    assert np.repeat(np.asarray([True, False, True, True]), np.diff(off)).sum() == 256


def test_pilot_g2_reproduces_the_s44_parameter_count():
    """`PILOT_G2` is not on this branch; the rebuild must be the same model at ms16k."""
    assert vs.pilot_g2(16384).expected_params() == 47_412_225
    smaller = vs.pilot_g2(4096).expected_params()
    assert 47_412_225 - smaller == 512 * (16384 - 4096), "only the tied table moves with V"


def test_k_bucketed_cost_is_one_at_the_reference_and_rises_with_lp():
    mix = {8: .25, 16: .25, 32: .25, 64: .25}
    ref = vs.flops_mixed(16384, 256, 640, 80, mix)["total"]
    assert vs.flops_mixed(16384, 256, 640, 80, mix)["total"] / ref == pytest.approx(1.0)
    assert vs.flops_mixed(16384, 256, 640, 96, mix)["total"] > ref
    assert vs.flops_mixed(4096, 256, 640, 80, mix)["total"] < ref, "a smaller head is cheaper"


# ══ the tokenizer rules (cpu tier: they need `tokenizers`, like test_tok_tokenizer.py) ════════════
LEAN_LIKE = [
    " theorem foo_add (a b : ℕ) : a + b = b + a := by ↵2 rw [Nat.add_comm] ↵2 simp",
    " lemma Finset.sum_le (s : Finset α) (f g : α → ℝ) (h : ∀ i ∈ s, f i ≤ g i) : ∑ i ∈ s, f i ≤ ∑ i ∈ s, g i",
    " exact le_trans (h x hx) (hg x) ↵4 · simp only [Set.mem_setOf_eq] at hx ⊢",
    " (hf : Continuous f) (hg : Continuous g) : Continuous (fun x => f x + g x)",
] * 40


@pytest.mark.cpu_int
def test_truncating_a_fit_is_the_fit_at_the_smaller_size():
    alphabet = vs.alphabet_policy({c: 99 for c in "".join(LEAN_LIKE)})
    big = json.loads(vs.fit_bpe(lambda: iter(LEAN_LIKE), vocab_size=400, alphabet=alphabet).to_str())
    for v in (150, 250):
        small = json.loads(vs.fit_bpe(lambda: iter(LEAN_LIKE), vocab_size=v, alphabet=alphabet).to_str())
        cut = vs.truncate_doc(big, v)
        assert small["model"]["vocab"] == cut["model"]["vocab"]
        assert [vs._merge_pair(m) for m in small["model"]["merges"]] == \
            [vs._merge_pair(m) for m in cut["model"]["merges"]]


@pytest.mark.cpu_int
def test_a_candidate_differs_from_ms16k_only_in_its_merges():
    from scmd.tok.artifacts import artifact_path
    ref = json.loads(artifact_path("ms16k").read_text(encoding="utf-8"))
    alphabet = vs.alphabet_policy({c: 99 for c in "".join(LEAN_LIKE)})
    cand = json.loads(vs.fit_bpe(lambda: iter(LEAN_LIKE), vocab_size=300, alphabet=alphabet).to_str())
    for key in ("normalizer", "pre_tokenizer", "post_processor", "decoder", "truncation", "padding"):
        assert cand.get(key) == ref.get(key), key
    assert {k: v for k, v in cand["model"].items() if k not in ("vocab", "merges")} == \
        {k: v for k, v in ref["model"].items() if k not in ("vocab", "merges")}
    assert [(t["id"], t["content"]) for t in cand["added_tokens"]] == \
        [(t["id"], t["content"]) for t in ref["added_tokens"]]


@pytest.mark.cpu_int
def test_the_alphabet_is_exactly_the_policy_set():
    counts = {c: 99 for c in "".join(LEAN_LIKE)}
    counts["⊢"] = 3                                       # below the S4 threshold
    alphabet = vs.alphabet_policy(counts)
    assert "⊢" not in alphabet and "↵" in alphabet and "▁" in alphabet
    doc = json.loads(vs.fit_bpe(lambda: iter(LEAN_LIKE), vocab_size=300, alphabet=alphabet).to_str())
    _, alpha = vs.merge_table(doc)
    inv = {i: s for s, i in doc["model"]["vocab"].items()}
    assert {inv[i] for i in alpha} == set(alphabet)


@pytest.mark.cpu_int
def test_pruning_to_the_closure_leaves_the_corpus_encoding_unchanged():
    from tokenizers import Tokenizer
    alphabet = vs.alphabet_policy({c: 99 for c in "".join(LEAN_LIKE)})
    doc = json.loads(vs.fit_bpe(lambda: iter(LEAN_LIKE), vocab_size=400, alphabet=alphabet).to_str())
    tok = Tokenizer.from_str(json.dumps(doc))
    corpus = LEAN_LIKE[:2]                       # a SUBSET: most merges are never applied to it
    emitted = {i for s in corpus for i in tok.encode(s, add_special_tokens=False).ids}
    table, _ = vs.merge_table(doc)
    pruned = vs.prune_doc(doc, vs.closure(emitted, table))
    assert len(pruned["model"]["vocab"]) < len(doc["model"]["vocab"])
    ptok = Tokenizer.from_str(json.dumps(pruned))
    for s in corpus:
        a = [tok.id_to_token(i) for i in tok.encode(s, add_special_tokens=False).ids]
        b = [ptok.id_to_token(i) for i in ptok.encode(s, add_special_tokens=False).ids]
        assert a == b


@pytest.mark.cpu_int
def test_decoding_stored_ids_and_re_encoding_the_pieces_is_the_identity():
    """Rows built the way the shard builder builds them, with ms16k itself."""
    np = pytest.importorskip("numpy")
    from tokenizers import Tokenizer

    from scmd.tok.align import encode_continuation
    from scmd.tok.artifacts import artifact_path
    from scmd.tok.codec import CODEC
    from scmd.tok.hf import LeanTokenizer
    lt = LeanTokenizer.from_artifact("ms16k")
    raw = Tokenizer.from_file(str(artifact_path("ms16k")))
    doc = json.loads(artifact_path("ms16k").read_text(encoding="utf-8"))
    tab = vs._token_strings(doc, vs.SHARD_V)
    target = "Finset.sum_le_sum (h : ∀ i ∈ s, f i ≤ g i) : ∑ i ∈ s, f i ≤ ∑ i ∈ s, g i"
    rest = " (s : Finset α) (f : α → ℝ) : 0 ≤ ∑ i ∈ s, f i"
    # a proof whose premise occurrence sits right after a newline marker, and a space follows it
    proof = "by\n  refine le_trans ?_ h\n  exact Finset.sum_nonneg fun i _ => (hf i)"
    occ = proof.index("Finset.sum_nonneg")
    enc = CODEC.encode(proof)
    cut_at = CODEC.encode_with_map(proof)[1].to_codec(occ)
    before, after = enc[:cut_at], enc[cut_at + len("Finset.sum_nonneg"):]
    y = np.asarray(raw.encode(before, add_special_tokens=False).ids + [vs.SHARD_V + 0]
                   + raw.encode(after, add_special_tokens=False).ids, np.int64)
    t = np.asarray(lt.encode(target), np.int64)
    p = np.asarray(encode_continuation(lt, rest), np.int64)
    # decode exactly as `extract` does
    ts, ps, ys = "".join(tab[t]), "".join(tab[p]), "".join(tab[y])
    assert raw.encode(ts, add_special_tokens=False).ids == t.tolist()
    assert raw.encode(ps, add_special_tokens=False).ids == p.tolist()
    pieces = [s for s in ys.split(vs.PH) if s]
    got = [i for s in pieces for i in raw.encode(s, add_special_tokens=False).ids]
    assert got == [int(i) for i in y if i < vs.SHARD_V]
    # raw characters: the whole proof minus the premise name, and the target minus the LEAD
    assert len(CODEC.decode(ys)) - 1 == len(proof) - len("Finset.sum_nonneg")
    assert len(ts) - 1 == len(target)
    # decoding the pieces separately would get it wrong — the regression this rule exists for
    assert sum(len(CODEC.decode(s)) for s in pieces) != len(proof) - len("Finset.sum_nonneg")


# ══ the v5b span probe (cpu tier) ════════════════════════════════════════════════════════════════
def _ms16k_row():
    """A proof built the way the shard builder builds one: cut at a premise occurrence, the pieces
    encoded alone, a pointer label between them; spans as ms16k token ranges over that sequence."""
    from tokenizers import Tokenizer

    from scmd.tok.artifacts import artifact_path
    from scmd.tok.codec import CODEC
    raw = Tokenizer.from_file(str(artifact_path("ms16k")))
    proof = "by\n  refine le_trans ?_ h\n  exact Finset.sum_nonneg fun i _ => (hf i)"
    enc = CODEC.encode(proof)
    cut = CODEC.encode_with_map(proof)[1].to_codec(proof.index("Finset.sum_nonneg"))
    before, after = enc[:cut], enc[cut + len("Finset.sum_nonneg"):]
    b_ids = raw.encode(before, add_special_tokens=False).ids
    a_ids = raw.encode(after, add_special_tokens=False).ids
    ids = b_ids + [vs.SHARD_V] + a_ids
    return raw, ids


@pytest.mark.cpu_int
def test_ms16k_scores_exactly_one_against_its_own_stored_span_edges():
    import json as _json

    from tokenizers import Tokenizer

    from scmd.tok.artifacts import artifact_path
    raw, ids = _ms16k_row()
    doc = _json.loads(artifact_path("ms16k").read_text(encoding="utf-8"))
    tab = vs._token_strings(doc, vs.SHARD_V)
    pairs = [(0, 2), (2, 7), (7, len(ids))]            # whole-token ranges, as the builder stores them
    text, edges = vs.ms16k_span_edges(ids, tab, pairs)
    assert vs.PH in text
    pieces, bases = vs.split_pieces(text)
    assert "".join(p + vs.PH for p in pieces)[:-1] == text
    offs = [e.offsets for e in raw.encode_batch(pieces, add_special_tokens=False)]
    S, E = vs.candidate_edges(text, offs, bases)
    assert all(lo in S and hi in E for lo, hi in edges), "ms16k must be exact on its own edges"
    # a tokenizer with no merges at all has a boundary at every character: exact by construction
    chars = Tokenizer.from_str(_json.dumps(vs.truncate_doc(doc, 1467)))
    offs = [e.offsets for e in chars.encode_batch(pieces, add_special_tokens=False)]
    S, E = vs.candidate_edges(text, offs, bases)
    assert all(lo in S and hi in E for lo, hi in edges)


def test_a_boundary_inside_a_token_is_not_exact():
    text = " exact foo_bar"
    # one token covers " foo_bar"; a span ending after "foo" falls inside it
    S, E = vs.candidate_edges(text, [[(0, 6), (6, 14)]], [0])
    assert 1 in S and 14 in E and 7 in S        # content starts skip the leading space
    assert 10 not in E
