"""The vocabulary-size study's fixture is internally consistent, and the prose that quotes it quotes it.

`tests/fixtures/vocab_study_v5b.json` is written by `tools/measure/vocab_study.py report --fixture` from
the node1 run; `doc/vocab-size-study-2026-09-24.md` restates its figures. A restated figure that
nothing re-reads is how a record drifts from its evidence, so this reads them.
NOT A GATE: no `gates.toml` key reads the fixture.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.cpu_int
REPO = Path(__file__).resolve().parents[2]
FIX = json.loads((REPO / "tests/fixtures/vocab_study_v5b.json").read_text(encoding="utf-8"))
DOC = (REPO / "doc/vocab-size-study-2026-09-24.md").read_text(encoding="utf-8")


def _pt(curve: str, v: int) -> dict:
    return next(p for p in FIX["frontier"] if p["curve"] == curve and p["v"] == v)


def test_it_says_what_it_is_and_where_it_came_from():
    assert "NOT A GATED MEASUREMENT" in FIX["_doc"] and "NOT A GATED MEASUREMENT" in DOC
    for step in ("extract", "sweep"):
        prov = FIX["provenance"][step]
        assert prov["host"] == "node1"
        assert prov["git_dirty"] is False, f"{step} ran from a dirty tree"


def test_the_decoded_text_is_the_stored_text():
    """ms16k re-encodes every decoded target, premise and proof to the stored ids."""
    mism = FIX["identity"]["mismatched"]
    assert mism["target"] == 0 and mism["premise"] == 0 and mism["proof"] == 0
    assert FIX["identity"]["checked"]["target"] == 698_736


def test_usage_totals_are_the_array_sizes():
    san = FIX["usage"]["sanity"]
    assert san["target_tokens"] == san["array_sizes"]["target"] == 89_293_699
    assert san["premise_tokens"] == san["array_sizes"]["premise"] == 101_467_795
    assert san["proof_tokens_incl_pointers"] == san["array_sizes"]["proof"] == 90_624_654


def test_the_stored_lengths_reproduce_the_committed_g2_selection():
    """`corpus_v5b_fam/select_lt256_ly640_lp80_k64.json`: 636,202 kept, 104,218 truncating."""
    g2 = FIX["reconciliation_all_rows"]["G2"]
    assert g2["kept"] == 636_202 and g2["truncating"] == 104_218
    assert g2["drops"] == {"over_lt": 48_807, "over_ly": 13_726, "over_kmax": 1}
    assert FIX["pilot_g2_params_at_ms16k"] == 47_412_225


def test_truncation_is_the_fit_at_the_smaller_size():
    chk = FIX["fits"]["mix-p0"]["check_trunc_8192"]
    assert chk["vocab_equal"] and chk["merges_equal"]


def test_the_reference_at_16384_is_ms16k_itself():
    """The sweep's REF@16,384 point re-encodes v5b with ms16k: its ids must be the shard's."""
    ref = _pt("ref", 16384)
    assert ref["base"] == 1467
    pruned = next(p for p in FIX["frontier"] if p["curve"] == "ref-pruned")
    for k in ("E_math_cpt", "E_flt_cpt", "Y_cpt"):
        assert pruned[k] == pytest.approx(ref[k], rel=2e-4), \
            "pruning to the closure of the fit rows must not move held-out compression materially"


@pytest.mark.parametrize("curve", ["ref", "mix-p0", "mix-p1", "math-pall", "slot-p0", "bal-pall"])
def test_more_merges_never_cost_compression(curve):
    pts = sorted((p for p in FIX["frontier"] if p["curve"] == curve), key=lambda p: p["v"])
    for a, b in zip(pts, pts[1:]):
        for k in ("E_math_cpt", "E_flt_uniq_cpt", "Y_cpt"):
            assert b[k] >= a[k] - 1e-3, (curve, a["v"], b["v"], k)


def test_the_twin_fits_agree():
    """Two disjoint halves of the same population: their gap is the noise floor quoted in the doc."""
    for v in (4096, 8192, 16384):
        a, b = _pt("mix-p0", v), _pt("mix-p1", v)
        for k in ("E_math_cpt", "E_flt_uniq_cpt", "Y_cpt"):
            assert abs(a[k] - b[k]) / a[k] < 0.005, (v, k, a[k], b[k])


def test_the_selection_is_the_pre_stated_rule_applied():
    """A: smallest V meeting the pooled and mathlib compression bars, charged its alphabet repair."""
    sel = FIX["selection"]
    ref = sel["ref"]
    bal = sel["bal-pall"]
    assert bal["A"] == 12288 and bal["repair_entries"] == 117 and bal["A_repaired_v"] == 12405
    p = _pt("bal-pall", 12288)
    assert p["E_math_cpt"] >= 0.98 * ref["E_math"]
    below = _pt("bal-pall", 8192)
    assert below["E_math_cpt"] < 0.98 * ref["E_math"], "8,192 must fail the mathlib bar, or A is 8,192"
    fin = next(f for f in FIX["finalists"] if f["curve"] == "bal-pall" and f["v"] == 12288)
    assert fin["passes"] == {"span_exact_vs_ref": True, "names_fit_8": True}
    assert all(sel[c]["C_knee"] is None for c in sel if c != "ref"), "no curve has a knee below 3%"


def test_the_repair_changes_no_token_count_only_the_alphabet():
    rep = FIX["repair"]["per_curve"]
    assert rep["ref"]["missing_chars"] == 0
    for curve, n in (("bal-pall", 117), ("math-pall", 180), ("mix-p0", 92), ("slot-p0", 64)):
        assert rep[curve]["missing_chars"] == n
        assert FIX["selection"][curve]["repair_entries"] == n


def _nums(text: str) -> set[str]:
    return set(re.findall(r"\d[\d,]*\.?\d*", text))


def test_the_prose_quotes_the_fixture():
    """Every headline figure the doc states is the fixture's, formatted as the doc formats it."""
    u = FIX["usage"]["stats"]["union/all"]
    got = _nums(DOC)
    want = {
        f"{u['dead']:,}", f"{u['lt100']:,}", f"{u['lt1000']:,}",
        f"{u['ids_covering']['0.9']:,}", f"{u['ids_covering']['0.99']:,}",
        f"{FIX['usage']['alphabet']['never_in_v5b']:,}",
        f"{FIX['usage']['s4_train']['stats']['used']:,}",
        f"{FIX['usage']['closure_all_rows']['size_with_specials']:,}",
        f"{_pt('ref', 16384)['E_math_cpt']:.3f}", f"{_pt('ref', 16384)['E_flt_uniq_cpt']:.3f}",
        f"{_pt('ref', 16384)['Y_cpt']:.3f}", f"{FIX['selection']['bal-pall']['A_repaired_v']:,}",
        f"{_pt('bal-pall', 12288)['E_math_cpt']:.3f}", f"{_pt('bal-pall', 12288)['Y_cpt']:.3f}",
    }
    missing = sorted(w for w in want if w not in got)
    assert not missing, f"the doc does not state these fixture figures: {missing}"
