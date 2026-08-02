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


# ══ the filtered-draw predicates (`--simulate-filtered-draw`) ════════════════════════════════════
#
# Two refinements the module-granularity columns cannot express, each with the failure it exists
# to catch. POSITION: the header env is the file CUT AT THE TARGET, so an own-module premise below
# the target does not exist there — `siblings_of` draws own-module first and the graph gives every
# module its own bit, which made the committed sibling 0.9974 an upper bound. THE FULL SLOT
# CONDITION: a minted slot needs its witness AND its type text to elaborate, so `witness_resolvable`
# alone overstates minted — a premise whose module is in closure but whose rendered type names an
# out-of-closure constant fails BOTH substrates, and only the conjunction sees it.

import importlib.util  # noqa: E402


def _load_script():
    spec = importlib.util.spec_from_file_location(
        "_slot_closure", REPO / "tools" / "measure" / "slot_closure.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def sc():
    return _load_script()


@pytest.fixture(scope="module")
def world():
    """Three modules; the target's file imports B but not C; one premise per interesting case."""
    midx = {"Mathlib.A": 0, "Mathlib.B": 1, "Mathlib.C": 2}
    vis = (1 << 0) | (1 << 1)                    # A sees itself and B, never C
    module_of = {"tgt": "Mathlib.A", "above": "Mathlib.A", "below": "Mathlib.A",
                 "gen": "Mathlib.A", "inB": "Mathlib.B", "inC": "Mathlib.C",
                 "outside": "Mathlib.Zed",       # a module the graph has no file for
                 "Str.mk": "Mathlib.A",          # generated: no record, parent `Str` has one
                 "Nmsp.thm": "Mathlib.A"}        # generated: prefix resolves to ANOTHER module
    pos_of = {"tgt": ("Mathlib.A", 100), "above": ("Mathlib.A", 10),
              "below": ("Mathlib.A", 500), "Str": ("Mathlib.A", 20),
              "Nmsp": ("Mathlib.B", 5)}
    return {"midx": midx, "vis": vis, "module_of": module_of, "pos_of": pos_of}


def _slot_ok(sc, world, p, *, tgt_pos=100):
    return sc.slot_ok(p, "Mathlib.A", tgt_pos, world["vis"], world["midx"],
                      world["module_of"], world["pos_of"])


def test_an_own_module_premise_is_usable_only_above_the_target(sc, world):
    """The file is cut at the target: above exists, below does not, and 'no position' is below.

    The third case is the conservative one that matters: an env-generated own-module name
    (projection, recursor) has no source record, and "cannot prove it is above" must not count as
    usable — that is exactly the module-granularity overstatement this predicate exists to remove.
    """
    assert _slot_ok(sc, world, "above") is True
    assert _slot_ok(sc, world, "below") is False
    assert _slot_ok(sc, world, "gen") is False, "no source position must read as NOT usable"
    assert _slot_ok(sc, world, "above", tgt_pos=None) is False, (
        "an unpositioned TARGET cannot vouch for any own-module premise")


def test_an_imported_module_needs_no_position_and_an_unimported_one_gets_none(sc, world):
    assert _slot_ok(sc, world, "inB") is True
    assert _slot_ok(sc, world, "inC") is False
    assert _slot_ok(sc, world, "nowhere") is False, "a name with no module resolves nowhere"


def test_a_generated_name_inherits_its_parent_commands_position(sc, world):
    """The pinned KB fact, applied: `Str.mk` has no source record, but it exists in the env
    exactly when `Str` has elaborated, and `Str` sits at char 20 — above the target at 100."""
    assert _slot_ok(sc, world, "Str.mk") is True


def test_assume_above_trusts_gold_only_where_nothing_is_known(sc, world):
    """The gold-side rule: an UNPOSITIONED own-module name flips to usable (the proof used it, so
    its generating command precedes the target — elaboration order is the evidence), but a KNOWN
    at-or-below position stays dead under either mode, because that is a position-impossible dep
    record — S3's whole-module-scope mis-resolution or a self-citation — and trusting it would
    fold a measured dataset defect back into the substrate's number."""
    kw = {"midx": world["midx"], "module_of": world["module_of"], "pos_of": world["pos_of"]}
    assert sc.slot_ok("gen", "Mathlib.A", 100, world["vis"], assume_above=True, **kw) is True
    assert sc.slot_ok("gen", "Mathlib.A", 100, world["vis"], assume_above=False, **kw) is False
    assert sc.slot_ok("below", "Mathlib.A", 100, world["vis"], assume_above=True, **kw) is False
    assert sc.slot_ok("Nmsp.thm", "Mathlib.A", 100, world["vis"], assume_above=True, **kw) is True


def test_the_prefix_fallback_rejects_a_parent_from_another_module(sc, world):
    """`Nmsp.thm` is declared in A per the env, but the only positioned prefix (`Nmsp`) lives in
    B — a namespace ancestor, not the generating command. Its char_start is an offset into a
    different file, and comparing it against the target's would be reading two rulers as one.
    `to_additive`-generated names are this case with no recoverable prefix at all: conservative
    NOT-usable, counted in `own_module_dep_no_position_examples` rather than guessed."""
    assert _slot_ok(sc, world, "Nmsp.thm") is False


def _usable(sc, world, p, substrate, bank):
    return sc.usable(p, substrate=substrate, tgt_mod="Mathlib.A", tgt_pos=100,
                     vis=world["vis"], midx=world["midx"], module_of=world["module_of"],
                     pos_of=world["pos_of"], bank=bank, tcache={})


def test_minted_needs_the_witness_where_hypothesis_needs_only_the_type(sc, world):
    """The decomposition the fork arithmetic rests on, at the single slot where they part ways:
    a premise from an unimported module whose rendered TYPE mentions only in-closure constants is
    a fine binder and a dead witness."""
    bank = {"inC": "above", "inB": "above"}
    assert _usable(sc, world, "inC", "hypothesis", bank) is True
    assert _usable(sc, world, "inC", "minted", bank) is False
    assert _usable(sc, world, "inB", "minted", bank) is True


def test_a_type_naming_an_out_of_closure_constant_fails_both_substrates(sc, world):
    """Why `witness_only` is an upper bound for minted: the witness resolves, the ascription dies.

    `inB` is imported, but its bank rendering writes `inC` — root-scope text does not transfer,
    GAP-M2-008's mechanism 3, and it takes the minted slot down with the binder.
    """
    bank = {"inB": "inC"}
    assert _usable(sc, world, "inB", "hypothesis", bank) is False
    assert _usable(sc, world, "inB", "minted", bank) is False


def test_a_type_naming_an_own_module_constant_below_the_target_fails(sc, world):
    bank = {"inB": "below"}
    assert _usable(sc, world, "inB", "minted", bank) is False


def test_an_identifier_outside_the_graph_is_skipped_not_failed(sc, world):
    """The unfiltered `type_resolvable` column skips these, so the filtered one must too — the two
    numbers sit side by side in one fixture and a silent semantic drift between them would make
    the comparison read as a finding."""
    bank = {"inB": "outside"}
    assert _usable(sc, world, "inB", "minted", bank) is True


def test_no_rendering_means_no_slot_under_either_substrate(sc, world):
    assert _usable(sc, world, "inB", "hypothesis", {}) is False
    assert _usable(sc, world, "inB", "minted", {}) is False


def test_minted_usability_implies_hypothesis_usability_everywhere(sc, world):
    """Minted is the strict conjunction; a premise minted-usable but not binder-usable would mean
    the two predicates disagree about the type half, which is the one they share."""
    for p in world["module_of"]:
        for ty in ("above", "below", "inB", "inC", "outside"):
            b = {p: ty}
            m = _usable(sc, world, p, "minted", b)
            h = _usable(sc, world, p, "hypothesis", b)
            assert not (m and not h), f"{p} : {ty} — minted-usable yet not hypothesis-usable"
