"""S25's mapping: tactic spans onto the FINAL label sequence — GAP-M5-007's coordinate half.

Three properties, each with the failure it exists to catch:

  * **byte-identity** — `gold_labels` and `gold_labels_with_spans` emit the same ids, both
    implementations, over real fixture rows. The refactor that factored `_occurrence_cuts` out of
    `gold_labels` must be invisible at the id level; the corpus-scale version of this guard is
    `[S25].v2_array_identity`.
  * **byte-level slice correctness** — an exact span's token slice decodes to the very characters
    the span covers (the S23-corruption-test shape: text against tokens, no arithmetic trusted).
  * **counted, never silent** — a boundary inside an occurrence and a span that fails to map are
    COUNTS the caller ships onward, not exceptions that kill the example and not silent drops.
"""

from __future__ import annotations

import json

import pytest

from scmd.tok.align import (LabelSpans, _map_boundary, _occurrence_cuts, dep_occurrences,
                            gold_labels, gold_labels_with_spans)
from scmd.tok.codec import CODEC
from scmd.tok.hf import LeanTokenizer
from scmd.tok.pure import PureTokenizer

pytestmark = pytest.mark.cpu_int

V = 32768


@pytest.fixture(scope="module")
def tok():
    return LeanTokenizer.from_artifact("ms32k")


@pytest.fixture(scope="module")
def pure():
    return PureTokenizer.from_artifact("ms32k")


def _fixture_rows(repo):
    """`(proof, antichain-rebased spans)` for every span-bearing corpus_mini declaration."""
    from scmd.tok.corpus import antichain, proof_offset

    out = []
    path = repo / "tests" / "fixtures" / "corpus_mini" / "decls.jsonl"
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            d = json.loads(line)
            if not (d.get("proof_source") and d.get("spans")):
                continue
            base = proof_offset(d)
            chain = [dict(s, char_start=int(s["char_start"]) - base,
                          char_end=int(s["char_end"]) - base)
                     for s in antichain(list(d["spans"]))]
            out.append((d["proof_source"], chain))
    assert len(out) >= 20, "corpus_mini should carry >= 20 span-bearing declarations"
    return out


def test_the_sibling_emits_the_same_ids_as_gold_labels_on_every_fixture_row(tok, pure, repo):
    """Byte-identity across the refactor, both implementations, real spans, no occurrences."""
    for proof, chain in _fixture_rows(repo):
        for t in (tok, pure):
            plain = gold_labels(proof, [], {}, t, V, base_names=[])
            ids, ls = gold_labels_with_spans(proof, [], {}, t, V, base_names=[],
                                             tactic_spans=chain)
            assert ids == plain
            assert ls.n == len(chain) and ls.n_map_error == 0
            assert ls.n_boundary_in_occurrence == 0, "no occurrences were applied"


def test_the_sibling_emits_the_same_ids_when_pointers_are_in_play(tok, pure):
    text = "by\n  simp only [mem_union]\n  exact Nat.le_refl n"
    deps = ["Set.mem_union", "Nat.le_refl"]
    slots = {d: i for i, d in enumerate(deps)}
    occ = dep_occurrences(text, deps).occurrences
    spans = [{"char_start": 5, "char_end": 26, "kind": "t"},       # "simp only [mem_union]"
             {"char_start": 29, "char_end": len(text), "kind": "t"}]  # "exact Nat.le_refl n"
    for t in (tok, pure):
        plain = gold_labels(text, occ, slots, t, V, base_names=deps)
        ids, ls = gold_labels_with_spans(text, occ, slots, t, V, base_names=deps,
                                         tactic_spans=spans)
        assert ids == plain
        assert ls.n_map_error == 0 and ls.n_boundary_in_occurrence == 0
        # Every pointer id sits inside exactly one span pair — the tactic that names its premise.
        for j, i in enumerate(ids):
            if i >= V:
                covering = [p for p in ls.pairs if p[0] <= j < p[1]]
                assert len(covering) == 1, f"pointer at {j} covered by {covering}"


def test_hf_and_pure_agree_on_the_pairs_too(tok, pure, repo):
    for proof, chain in _fixture_rows(repo):
        a = gold_labels_with_spans(proof, [], {}, tok, V, base_names=[], tactic_spans=chain)
        b = gold_labels_with_spans(proof, [], {}, pure, V, base_names=[], tactic_spans=chain)
        assert a[0] == b[0] and a[1] == b[1]


def test_an_exact_span_token_slice_decodes_to_the_characters_it_covers(pure, repo):
    """The byte-level check: no arithmetic is trusted, the text is compared to the tokens.

    An exact span's covering tokens, decoded, are the codec substring `[lo, hi)` — possibly with
    the one leading space `_content_start` documents (the Metaspace space absorbed into the first
    token). Checked on the PURE path because its `decode_codec` is a plain spelling join.
    """
    checked = 0
    for proof, chain in _fixture_rows(repo):
        _canon, enc, pm, _cuts, applied = _occurrence_cuts(proof, [], {}, [])
        ids, ls = gold_labels_with_spans(proof, [], {}, pure, V, base_names=[],
                                         tactic_spans=chain)
        exact_pairs = ls.pairs if ls.n_exact == ls.n else None
        if exact_pairs is None:
            continue
        for (s, chain_span) in zip(sorted(chain, key=lambda c: c["char_start"]),
                                   sorted(ls.pairs)):
            lo = pm.to_codec(int(s["char_start"]))
            hi = pm.to_codec(int(s["char_end"]))
            got = pure.decode_codec(ids[chain_span[0]:chain_span[1]])
            want = enc[lo:hi]
            assert got in (want, " " + want), (
                f"slice {chain_span} decodes to {got!r}, span covers {want!r}")
            checked += 1
    assert checked >= 40, f"only {checked} exact spans byte-checked — the floor is 40"


def test_a_boundary_inside_an_occurrence_is_counted_and_snapped_outward(tok):
    """The 'cannot happen' case: counted, snapped so the pointer token stays INSIDE the span."""
    text = "by exact Nat.le_refl n"
    deps = ["Nat.le_refl"]
    occ = dep_occurrences(text, deps).occurrences
    assert len(occ) == 1
    o = occ[0]
    p = o.char_start + 3                       # strictly inside the occurrence
    spans = [{"char_start": 0, "char_end": p, "kind": "t"}]
    ids, ls = gold_labels_with_spans(text, occ, {deps[0]: 0}, tok, V, base_names=deps,
                                     tactic_spans=spans)
    assert ls.n_boundary_in_occurrence == 1
    assert ls.n_map_error == 0 and len(ls.pairs) == 1
    (s, e) = ls.pairs[0]
    ptr = ids.index(V)
    assert s <= ptr < e, "snapping outward must keep the whole pointer token inside the span"


def test_a_span_that_cannot_map_is_dropped_and_counted_and_the_example_still_ships(tok):
    text = "by rfl"
    good = {"char_start": 3, "char_end": 6, "kind": "t"}
    bad = {"char_start": 100, "char_end": 104, "kind": "t"}
    ids, ls = gold_labels_with_spans(text, [], {}, tok, V, base_names=[],
                                     tactic_spans=[good, bad])
    assert ids == gold_labels(text, [], {}, tok, V, base_names=[])
    assert ls.n == 2 and ls.n_map_error == 1 and len(ls.pairs) == 1


def test_map_boundary_shifts_are_the_cut_arithmetics_own():
    """`_map_boundary` against `_occurrence_cuts` on the same text: one arithmetic, two readers."""
    text = "by\n  simp only [mem_union]\n  exact le_refl n"
    deps = ["Set.mem_union", "Nat.le_refl"]
    slots = {d: i for i, d in enumerate(deps)}
    occ = dep_occurrences(text, deps).occurrences
    canon, _enc, _pm, _cuts, applied = _occurrence_cuts(text, occ, slots, deps)
    # A boundary AFTER both substitutions: shifted by both deltas, and the canonical slice from
    # the mapped offset reads the same characters the original slice read.
    p = len(text)
    q, bio = _map_boundary(p, applied, deps, "end")
    assert not bio and q == len(canon)
    # A boundary before any occurrence: unshifted.
    assert _map_boundary(2, applied, deps, "start") == (2, False)
