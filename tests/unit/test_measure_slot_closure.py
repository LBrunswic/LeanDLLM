"""`[S7c]`'s probationary gate, and the control that makes the rest of it readable.

`tools/measure/slot_closure.py` answers a question no earlier stage asked: an instance is verified
in the TARGET's header environment (`verify.py`, `cache.env_for(target.header)`) while the premise
bank was rendered in the ROOT `import Mathlib` scope (`hypo.py`, `session.import_mathlib()`), so a
slot whose premise is declared outside the target's import closure cannot be named there at all —
as a minted witness (`unknown constant`) or, more weakly, as a binder type.

GAP-M2-008's sample could not see this. `scmd/data/goldhyp.py` binds `row["deps"]` and nothing
else, so it carried no distractor slots; gold deps are in-closure by construction.

These tests are the floor: they pin the shape of the committed fixture and assert the ONE gated
key, which is the instrument's own control rather than any of its findings. If gold deps do not
resolve at ~1.0 the measurement is reading its own bug and the findings are void — so the control
is the only thing worth gating while the numbers are laptop-derived.
"""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
FIXTURE = REPO / "tests" / "fixtures" / "slot_closure.json"
GATES = REPO / "config" / "gates.toml"
TIERS = ("gold", "sibling", "retrieval_hard", "random")


@pytest.fixture(scope="module")
def closure() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def thresholds() -> dict:
    return tomllib.loads(GATES.read_text(encoding="utf-8"))["S7c"]["thresholds"]


def test_the_gold_control_validates_the_instrument(closure, thresholds):
    """The one GATED key. A proof cites what its own file imports, so gold deps must resolve.

    This is a control, not a finding: it cannot be low for an interesting reason. A low value means
    the import graph, the name→module join or the closure computation is wrong, and every other
    number the script reports is then meaningless rather than merely uncertain.
    """
    bar = thresholds["slot_closure_gold_witness_frac_min"]
    got = closure["tiers"]["gold"]["witness_resolvable"]
    assert got >= bar, (
        f"gold witness resolvability {got} < {bar}: the instrument is measuring its own defect, "
        f"not the substrate's — do not read any other row of {FIXTURE.name}")


def test_the_fixture_was_measured_against_the_pinned_mathlib(closure):
    """A closure figure derived from an unpinned tree describes a library nobody else has."""
    from scmd.common.schemas import PINNED_MATHLIB_REV

    assert closure["mathlib_rev"] == PINNED_MATHLIB_REV


def test_every_tier_is_reported_with_its_denominator(closure):
    """A rate without its `n` cannot be re-derived, and three of these four move a design decision."""
    for tier in TIERS:
        row = closure["tiers"][tier]
        assert row["witness_n"] > 0, f"{tier}: no draws"
        for key in ("witness_resolvable", "type_resolvable"):
            assert 0.0 <= row[key] <= 1.0, f"{tier}.{key} is not a fraction: {row[key]}"


def test_the_findings_stay_report_only_and_only_controls_and_requirements_are_gated(thresholds):
    """The partial gate is the point, and it survives the node1 re-derivation.

    A finding is described, not gated: the per-tier rates are what this phase LEARNED, and turning
    a learned number into its own bar is the move WR-20 refuses. What may be gated is a control
    (gold must resolve, or the instrument is broken) and a requirement derived from somewhere else
    (§3's sufficiency guarantee, which this project already gates at `sufficiency_frac = 1.0`).
    """
    assert thresholds["slot_closure_tier_witness_frac_report_only"] is True
    assert thresholds["slot_closure_tier_type_frac_report_only"] is True
    assert thresholds["slot_closure_per_example_report_only"] is True
    gated = sorted(k for k in thresholds if not k.endswith("_report_only"))
    assert gated == ["slot_closure_gold_witness_frac_min",
                     "slot_closure_per_example_usable_frac_min"], (
        f"[S7c] gates its control and its sufficiency-derived requirement, nothing else; "
        f"found {gated}")


def test_the_measured_host_is_recorded_so_the_m_marker_has_provenance(closure):
    """`[S7c]`'s comment carries these as `[m]`, which is only true of a node1 run.

    The laptop's host config forbids `[m]` figures — it reads another project's live mathlib
    checkout — so a fixture claiming that provenance from the wrong host would be exactly the
    unfalsifiable-number failure the `Host:` trailer check exists to prevent.
    """
    assert closure["host"] == "node1", (
        f"fixture was produced on {closure['host']!r}; the block's [m] figures require node1")
    assert closure["n_sampled_targets"] >= 2000


def test_the_distractor_tiers_are_the_ones_the_pipeline_draws(closure):
    """The measured tiers must be the shipped tiers, or the rates describe a different pipeline."""
    from scmd.data.distractors import RANDOM, RETRIEVAL_HARD, SIBLING

    assert {RANDOM, SIBLING, RETRIEVAL_HARD} <= set(closure["tiers"])
