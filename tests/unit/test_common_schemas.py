"""The frozen constants are actually frozen, and the validators refuse what they must.

The golden file is the mechanism, not the test. `tests/fixtures/schemas_golden.json` pins every
constant in `scmd.common.schemas`; changing one makes this test fail, which forces the author to
regenerate the golden *deliberately* and say why in the commit. Without that, a constant drifts and
the first symptom is a corpus that has to be rebuilt.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scmd.common import schemas as S

GOLDEN = Path(__file__).resolve().parent.parent / "fixtures" / "schemas_golden.json"


def _live() -> dict[str, object]:
    """Every public constant, in a form that JSON round-trips.

    Mappings are included, not just scalars and tuples — `MEASURED` is a mapping and it holds every
    `[m]` reference value in the repo, so leaving it out would exempt the most important table here
    from the freeze. That omission was the first thing this test caught.
    """
    from collections.abc import Mapping

    def flat(v: object) -> object | None:
        if isinstance(v, (int, float, str, bool)):
            return v
        if isinstance(v, tuple) and all(isinstance(x, (int, float, str)) for x in v):
            return list(v)
        if isinstance(v, Mapping) and all(
            isinstance(k, str) and isinstance(x, (int, float, str, bool)) for k, x in v.items()
        ):
            return dict(v)
        return None

    out: dict[str, object] = {}
    for name in dir(S):
        if name.startswith("_") or name in ("annotations",):
            continue
        if (v := flat(getattr(S, name))) is not None:
            out[name] = v
    return out


def test_constants_match_the_committed_golden(fixture_sha):
    """A drifting constant fails HERE rather than three stages downstream."""
    fixture_sha(GOLDEN)
    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    live = _live()

    missing = sorted(set(golden) - set(live))
    added = sorted(set(live) - set(golden))
    # A key ADDED INSIDE a mapping constant is an addition, not a change, and the two must not be
    # reported through the same channel. `MEASURED` gains a row every time a stage re-measures a v1
    # figure — S2 added `corpus.theorem_headers_v1_uncommented` — and reporting that as "constants
    # CHANGED, this invalidates every existing shard" is precisely the cry-wolf that trains an author
    # to regenerate the golden without reading it.
    changed: dict[str, tuple[object, object]] = {}
    for k in set(golden) & set(live):
        g, live_v = golden[k], live[k]
        if g == live_v:
            continue
        if isinstance(g, dict) and isinstance(live_v, dict):
            inner = {ik: (g[ik], live_v[ik]) for ik in set(g) & set(live_v) if g[ik] != live_v[ik]}
            dropped = sorted(set(g) - set(live_v))
            if inner or dropped:
                changed[k] = (inner or f"keys removed: {dropped}", "")
            else:
                added.extend(f"{k}.{ik}" for ik in sorted(set(live_v) - set(g)))
            continue
        changed[k] = (g, live_v)
    added.sort()

    assert not missing, (
        f"constants removed from scmd.common.schemas: {missing}. Removing a constant that a shard "
        "or checkpoint records is a schema break — bump the relevant *_SCHEMA and regenerate "
        f"{GOLDEN.name}."
    )
    assert not changed, (
        f"constants CHANGED (golden -> live): {changed}. If intentional, bump the relevant "
        f"*_SCHEMA, regenerate {GOLDEN.name}, and state the reason in the commit message. Note "
        "that changing K_MAX, LP, LT, LY or any special-token id invalidates every existing shard."
    )
    # Additions are fine — the versioning rule is additive-only within a major — but they must be
    # recorded, so the golden still has to be regenerated.
    assert not added, (
        f"new constants not in the golden: {added}. Additions are allowed without a schema bump, "
        f"but regenerate {GOLDEN.name} so the next change is diffable."
    )


def test_measured_values_match_the_whitepaper():
    """Spot-check the `[m]` figures this repo's own measurements reproduced.

    These are facts about committed artifacts, so they get zero real tolerance. This is the test
    that makes whitepaper §3.2/§4/§5.4 auditable from the code rather than from prose.
    """
    assert S.measured("corpus.parsed_blocks") == 182250
    assert S.measured("corpus.theorem_headers") == 183683
    assert S.measured("deps.max_v1") == 207
    assert S.measured("deps.mean_v1") == pytest.approx(7.785, abs=0.001)
    assert S.measured("deps.zero_frac_v1") == pytest.approx(0.112093, abs=1e-6)
    # §3.2's design point: K=64 gives 99.6% coverage. Note K=128 is 99.978%, NOT 100% as the
    # whitepaper's rounded table shows — worth knowing before anyone treats 128 as exhaustive.
    assert S.measured("deps.k64_coverage_v1") == pytest.approx(0.99614, abs=1e-5)
    assert S.measured("deps.k128_coverage_v1") < 1.0
    assert S.measured("tok.legacy_chars_per_token") == pytest.approx(4.8094, abs=0.0001)
    assert S.measured("model.pilot_params_m") == pytest.approx(46.95, abs=0.01)
    assert S.measured("model.main_params_m") == pytest.approx(144.76, abs=0.01)


def test_derived_schedule_arithmetic():
    """§8.1's `[d]` step counts must actually follow from §3.2's `[m]` example count."""
    import math
    n_examples = int(S.measured("corpus.parsed_blocks"))
    effective_batch = 64                      # §8.1: micro-batch 16 x accum 4
    assert math.ceil(n_examples / effective_batch) == int(S.measured("sched.steps_per_epoch"))
    assert int(S.measured("sched.steps_per_epoch")) * 100 == int(S.measured("sched.total_steps"))


def test_measured_typo_raises_rather_than_returning_zero():
    """A silent 0.0 for a mistyped key would make a comparison trivially pass."""
    with pytest.raises(KeyError, match="no measured reference"):
        S.measured("deps.mean_v3")


def test_out_dim_is_vocab_plus_k_and_fits_uint16():
    """`V + K` under 65,536 is what lets every shard label array be uint16."""
    assert S.out_dim(32768) == 32832
    assert S.out_dim(16384) == 16448
    for v in S.VOCAB_SIZES:
        assert S.out_dim(v) < 65536, "a wider output space would force uint32 shards"


def test_special_ids_are_dense_zero_to_seven_and_inside_vocab():
    """Verified against the shipped artifact: the 8 specials are ids 0..7 INSIDE V, not V+8.

    Getting this wrong by eight is the kind of error that trains a model perfectly well and then
    renders `<pad>` where a token should be.
    """
    ids = [S.PAD_ID, S.MASK_ID, S.TARGET_ID, S.BASE_ID,
           S.PREMISE_ID, S.PROOF_ID, S.EOS_ID, S.UNK_ID]
    assert ids == list(range(8))
    assert len(S.SPECIAL_TOKENS) == S.N_SPECIAL == 8
    assert all(i < min(S.VOCAB_SIZES) for i in ids)
    assert S.PTR_IN_VOCAB is False, "§5.3 puts pointer slots in the OUTPUT space only"


@pytest.mark.parametrize("kind", ["shard", "config", "metric", "ckpt", "report"])
def test_require_schema_accepts_current_and_refuses_everything_else(kind):
    current = {"shard": S.SHARD_SCHEMA, "config": S.CONFIG_SCHEMA, "metric": S.METRIC_SCHEMA,
               "ckpt": S.CKPT_SCHEMA, "report": S.REPORT_SCHEMA}[kind]
    assert S.require_schema(kind, current) == current
    for bad in (current - 1, current + 1):
        with pytest.raises(S.SchemaMismatch):
            S.require_schema(kind, bad)


def test_require_schema_refuses_a_missing_version():
    """An artifact with no version predates the contract and cannot be read safely."""
    with pytest.raises(S.SchemaMismatch, match="missing"):
        S.require_schema("shard", None, where="manifest.json")


def test_require_schema_refuses_a_bool_masquerading_as_one():
    """`True == 1` in Python, so a stray boolean would sail through a naive equality check."""
    with pytest.raises(S.SchemaMismatch, match="must be an int"):
        S.require_schema("shard", True)


def test_require_schema_rejects_an_unknown_kind():
    with pytest.raises(KeyError):
        S.require_schema("premises", 1)


def test_curriculum_endpoints_are_probability_vectors():
    """§7.1 v1.2's two endpoints, asserted exactly.

    Three components since S8b, not four: `near_miss` is withdrawn (see `DISTRACTOR_TIERS`) and its
    0.30 endpoint weight moves onto `retrieval_hard`, leaving the other two where §7.1's anneal
    ended them. The endpoint is pre-registered in `[S7b].mixture_endpoint` and gated at `[S8b]`.
    """
    S.check_curriculum(S.CURRICULUM_START)
    S.check_curriculum(S.CURRICULUM_END)
    assert S.CURRICULUM_START == (0.70, 0.25, 0.05)
    assert S.CURRICULUM_END == (0.10, 0.25, 0.65)
    assert len(S.DISTRACTOR_TIERS) == len(S.CURRICULUM_START) == 3


def test_curriculum_direction_matches_the_stated_intent():
    """The `random` tier must fall and `retrieval_hard` must rise, or the curriculum is inverted."""
    i_rand = S.DISTRACTOR_TIERS.index("random")
    i_hard = S.DISTRACTOR_TIERS.index("retrieval_hard")
    assert S.CURRICULUM_END[i_rand] < S.CURRICULUM_START[i_rand]
    assert S.CURRICULUM_END[i_hard] > S.CURRICULUM_START[i_hard]
    # §7.1 holds `sibling` constant at 0.25 across the anneal.
    i_sib = S.DISTRACTOR_TIERS.index("sibling")
    assert S.CURRICULUM_START[i_sib] == S.CURRICULUM_END[i_sib] == 0.25


@pytest.mark.parametrize("bad", [
    (0.7, 0.30),                       # too few tiers
    (0.7, 0.25, 0.10),                 # sums to 1.05
    (0.8, 0.30, -0.10),                # negative weight, sums to 1.0
])
def test_check_curriculum_rejects_bad_vectors(bad):
    """The negative-weight case is the one a naive `sum == 1` check would let through."""
    with pytest.raises(ValueError):
        S.check_curriculum(bad)


def test_pass_at_k_pins_n_greater_than_k():
    """§9 requires n > k for the unbiased estimator and warns against quoting pass@32 at n=k."""
    assert S.PASSK_N == 64
    assert max(S.PASSK_KS) < S.PASSK_N


def test_ablations_include_the_load_bearing_one():
    """§9's third row is what voids the whole result if it does not collapse."""
    assert "deps_removed" in S.ABLATIONS
    assert S.ABLATIONS[0] == "headline"
    assert set(S.ABLATIONS) == {"headline", "gold_only", "deps_removed",
                                "base_shuffled", "names_opaque"}


def test_k_choices_include_k_max_and_are_ascending():
    assert S.K_CHOICES[-1] == S.K_MAX
    assert list(S.K_CHOICES) == sorted(S.K_CHOICES)


def test_splits_include_novel_premises():
    """§7.3's sharpest split for a pointer-head model, and the one aimed at R1."""
    assert set(S.SPLITS) == {"file", "temporal", "novel_premises"}
    assert S.HOLDOUT_FILE_COUNT == 408
    assert S.TOTAL_LEAN_FILES == 8169
    # §7.3 holds out 5%; 8169 // 20 == 408 exactly, which is why the count is not approximate.
    assert S.TOTAL_LEAN_FILES // 20 == S.HOLDOUT_FILE_COUNT
