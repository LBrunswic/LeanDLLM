"""The `measure` tier for S7b: the hypothesis bank re-derived from the artifact, not read from a file.

`tools/scoreboard.py emit --measurements` reads a JSON that a CLI command wrote, so on its own a
gate proves only that a file exists with the right numbers in it. These tests recompute the figures
from `hypo.jsonl` and assert the pre-registered thresholds directly, so a hand-edited
`measurements.json` is caught by the suite rather than by nobody.

The two with no tolerance at all are the two asserted hardest. `hyp_unparseable_max = 0` is checked
against every accepted rendering rather than against the summary that counted them, because the
summary is the thing that could be wrong. And the bank's `standalone_frac` is recomputed against the
CITED universe read from `deps.jsonl` — not against the bank's own `n_requested` — because a pass
that silently rendered fewer premises would otherwise meet the gate on its own denominator.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scmd.data.cli import measure_dir
from scmd.data.premise import HYP, render_premise
from scmd.lean.corpus import ARTIFACT_DIRS, cited_premise_counts
from scmd.lean.hypo import LEVEL_RUNGS, RUNGS, load_bank, summarise_bank

pytestmark = pytest.mark.measure


@pytest.fixture(scope="module")
def bank_path(host_cfg):
    p = Path(host_cfg.corpus_root) / ARTIFACT_DIRS["hypo"] / "hypo.jsonl"
    if not p.is_file():
        pytest.fail(f"no {p}. The hypothesis bank is a `measure`-tier artifact and the S7b report "
                    "cannot be emitted without it — run `make hypo-bank WORKERS=20` on this host. "
                    "A missing artifact for a SELECTED tier is a session error, not a skip.")
    return p


@pytest.fixture(scope="module")
def cited(host_cfg):
    return cited_premise_counts(Path(host_cfg.corpus_root) / ARTIFACT_DIRS["deps"] / "deps.jsonl")


@pytest.fixture(scope="module")
def bank(bank_path):
    return load_bank(bank_path)


def test_the_bank_covers_the_cited_universe_at_the_pre_registered_rate(bank_path, cited, gates):
    """`hyp_standalone_frac_min`, recomputed against the universe rather than against the pass."""
    st = summarise_bank(bank_path)
    want = float(gates["S7b"]["thresholds"]["hyp_standalone_frac_min"])
    assert st.n_requested == len(cited), (
        f"the bank was asked for {st.n_requested} premises and `deps.jsonl` cites {len(cited)}; "
        "a coverage figure over a smaller population is not the gate")
    assert st.standalone_frac >= want, (st.standalone_frac, dict(st.by_rung), st.errors)


def test_no_accepted_rendering_carries_a_marker_that_cannot_be_parsed_back(bank, gates):
    """`hyp_unparseable_max = 0`, over every row rather than over the count of them.

    `✝` is an inaccessible name and a DELIMITED `⋯` is an elided term. A slot carrying one fails at
    VERIFICATION time, thousands of examples after it was introduced — GAP-TOK-001's shape exactly.
    The character `⋯` alone is not the test: mathlib's `∫⋯∫⁻_s, f ∂μ` contains it and parses.
    """
    from scmd.data.premise import _DAGGER, _ELISION
    cap = int(gates["S7b"]["thresholds"]["hyp_unparseable_max"])
    bad = [n for n, r in bank.items() if _DAGGER in r.hyp_type or _ELISION.search(r.hyp_type)]
    assert len(bad) <= cap, bad[:10]


def test_every_accepted_rendering_survives_the_slot_renderer(bank):
    """`render_premise(style=HYP)` raises on what it cannot present, so this is the same claim as
    the test above made through the code path the shard build will actually use."""
    for n, r in bank.items():
        render_premise("p", r.hyp_type, style=HYP)


def test_every_row_names_a_rung_that_exists_and_a_premise_that_is_cited(bank, cited):
    """A rendering for a name nothing cites is a premise universe that drifted from `deps.jsonl`."""
    assert all(r.rung in RUNGS for r in bank.values())
    stray = [n for n in bank if n not in cited]
    assert not stray, stray[:10]


def test_the_committed_measurements_exist_and_match_this_checkouts_thresholds(host_cfg, gates):
    """The file the report reads, checked against the gates rather than against itself."""
    p = measure_dir("hyp", host_cfg.data_root) / "measurements.json"
    if not p.is_file():
        pytest.fail(f"no {p}. Run `make hyp-gate` on this host before emitting the S7b report.")
    ms = {m["key"]: m for m in json.loads(p.read_text(encoding="utf-8"))}
    th = gates["S7b"]["thresholds"]
    assert ms["hyp.standalone_frac"]["measured"] >= float(th["hyp_standalone_frac_min"])
    assert ms["hyp.unparseable"]["measured"] <= int(th["hyp_unparseable_max"])
    if "hyp.joint_frac" in ms:
        assert ms["hyp.joint_frac"]["measured"] >= float(th["hyp_joint_frac_min"])
    assert all(m["verdict"] != "fail" for m in ms.values()), \
        [k for k, m in ms.items() if m["verdict"] == "fail"]


def test_the_rung_mix_is_reported_because_coverage_alone_would_hide_the_cost(host_cfg):
    """`explicit` costs an order of magnitude more tokens than `root`. A bank drifting onto it
    would meet every gated number and blow the encoder budget without any of them moving."""
    p = measure_dir("hyp", host_cfg.data_root) / "SUMMARY.json"
    if not p.is_file():
        pytest.fail(f"no {p}. Run `make hyp-gate` on this host.")
    detail = json.loads(p.read_text(encoding="utf-8"))["detail"]
    mix = detail["rung_mix"]
    # `2ed70f9` APPENDED the three universe-level rungs (`LEVEL_RUNGS`) after this artifact was
    # measured, and appending leaves every earlier rendering unchanged. So a bank measured before
    # them reports exactly the earlier rungs, and one measured after reports all of them. Either is
    # a full mix; a rung missing from the EARLIER set, or a rung the code does not know, is not.
    assert set(mix) in (set(RUNGS), set(RUNGS) - LEVEL_RUNGS), sorted(set(mix) ^ set(RUNGS))
    # Each share is rounded to 6 places, so the sum can miss 1.0 by up to half an ulp per rung.
    # The first version asserted 1e-6 and failed at 1.0000000000287557e-06 — a tolerance that
    # measured the rounding rather than the mix.
    assert abs(sum(mix.values()) - 1.0) <= len(RUNGS) * 5e-7, mix
