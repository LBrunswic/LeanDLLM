"""The `arch` batch's pre-registration, checked against the code it governs.

WHY A TEST AND NOT A DOCUMENT. `plan/P14-tuning/objective.md`'s selection rule is "committed here
before any batch it governs runs", and WR-71 records what that is worth without a mechanism: R4's
own pre-registration holds **by timestamp only**, because `declare_comparison` could never fire.
So every number in `tests/fixtures/arch_ladder_prereg.json` that also exists in code is compared
against the code here — an arm table that drifts from `TIERS` or from `BATCHES` is a red test, not
a paragraph a later reader has to notice.

WHAT IS NOT CHECKED HERE. The measured columns (`peak_vram_gb`, `ms_per_optimizer_step`) came from
`scmd.model.cli throughput --advisory` on a card no gate accepts. They are recorded so the batch can
be COSTED and so a later reader can see what the pre-flight knew; nothing asserts them, because this
host cannot carry a throughput claim and a test that pinned one would be manufacturing exactly the
figure `config/hosts/hyperlolipop.toml` refuses.
"""

from __future__ import annotations

import importlib.util
import json
from hashlib import sha256
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PREREG = json.loads((REPO / "tests/fixtures/arch_ladder_prereg.json").read_text(encoding="utf-8"))


def _sweep():
    spec = importlib.util.spec_from_file_location("_sweep", REPO / "tools" / "sweep.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ── the arm table is the code's arm table ────────────────────────────────────────────────────────

def test_the_declared_arms_are_exactly_the_batch_the_driver_would_run():
    """A pre-registration naming arms the driver does not run is not a pre-registration."""
    declared = [a["arm"] for a in PREREG["arms"]]
    assert declared == [arm for arm, _ in _sweep().BATCHES["arch"]]


def test_every_declared_arm_matches_its_sets_in_the_driver():
    sets = dict(_sweep().BATCHES["arch"])
    for a in PREREG["arms"]:
        s = sets[a["arm"]]
        assert s["run.model_tier"] == a["model_tier"], a["arm"]
        assert int(s["optim.micro_batch"]) == a["micro_batch"], a["arm"]
        assert int(s["optim.accum_steps"]) == a["accum_steps"], a["arm"]
        # seed is only spelled out where it varies; absent means the config's own 0.
        assert int(s.get("seed", 0)) == a["seed"], a["arm"]


def test_every_arm_holds_the_effective_batch_the_prereg_declares():
    """64 = micro x accum is the quantity that must be held; the split is forced by 16 GB."""
    want = PREREG["batch"]["effective_batch"]
    for a in PREREG["arms"]:
        assert a["micro_batch"] * a["accum_steps"] == want, a["arm"]


# ── the geometry is the model registry's geometry ────────────────────────────────────────────────

def test_the_declared_geometry_and_parameter_split_re_derive_from_TIERS():
    """`params_body_m` is what the ladder is matched on, so it is recomputed rather than trusted."""
    from scmd.model.scmd import TIERS

    for a in PREREG["arms"]:
        c = TIERS[a["model_tier"]]
        assert (c.d, c.n_enc, c.n_dec, c.h) == (a["d"], a["n_enc"], a["n_dec"], 8), a["arm"]
        assert c.n_enc + c.n_dec == a["depth"], a["arm"]
        emb = c.d * (c.vocab_size + max(c.lt, c.lp) + c.ly + 2)
        total = c.expected_params()
        assert round(total / 1e6, 3) == a["params_total_m"], a["arm"]
        assert round((total - emb) / 1e6, 3) == a["params_body_m"], a["arm"]
        assert round(emb / total, 3) == a["embedding_share"], a["arm"]


def test_the_ladder_is_matched_on_body_parameters_within_the_declared_spread():
    """The claim the whole batch rests on: same body capacity, different shape."""
    bodies = [a["params_body_m"] for a in PREREG["arms"]]
    assert (max(bodies) - min(bodies)) / min(bodies) <= 0.031, bodies


def test_the_encoder_decoder_ratio_is_held_so_shape_is_not_a_second_axis():
    for a in PREREG["arms"]:
        assert 0.60 <= a["n_enc"] / a["n_dec"] <= 0.90, a["arm"]


def test_the_ladder_spans_a_real_depth_range_and_the_control_sits_inside_it():
    depths = sorted({a["depth"] for a in PREREG["arms"]})
    assert max(depths) / min(depths) >= 3.0, depths
    ctrl = next(a["depth"] for a in PREREG["arms"] if a["arm"] == "l7s0")
    assert min(depths) < ctrl < max(depths)


# ── the seed floor exists, because rule 2 cannot be applied without it ───────────────────────────

def test_three_arms_share_the_control_architecture_at_three_seeds():
    """`plan/P14-tuning/objective.md` rule 2 refuses a delta below the seed floor. Measure it here
    or no ranking in this batch is readable."""
    ctrl = [a for a in PREREG["arms"] if a["model_tier"] == "micro"]
    assert len(ctrl) == 3
    assert sorted(a["seed"] for a in ctrl) == [0, 1, 2]
    assert len({(a["d"], a["n_enc"], a["n_dec"]) for a in ctrl}) == 1


# ── the schedule repair is actually reachable ────────────────────────────────────────────────────

def test_the_driver_anneals_each_arm_over_its_own_budget():
    """GAP-RUNS-019. Without this line the batch reproduces the defect that retired two rankings."""
    steps = PREREG["batch"]["steps_per_arm"]
    plan = _sweep()._plan("arch", steps, "configs/micro.toml")
    assert plan, "empty plan"
    for job in plan:
        assert job["sets"]["optim.schedule_total_steps"] == str(steps), job["arm"]


def test_the_step_budget_is_a_whole_number_of_epochs_at_the_declared_batch():
    from scmd.train.loop import steps_per_epoch

    spe = steps_per_epoch(168_807, PREREG["batch"]["effective_batch"])
    assert PREREG["batch"]["steps_per_arm"] % spe == 0, (PREREG["batch"]["steps_per_arm"], spe)


# ── the pre-registration is stamped into what it governs ─────────────────────────────────────────

def test_the_selection_rule_digests_match_the_protocol_documents_on_disk():
    """If the rule is edited after a batch runs, the artifact's stamp and this fixture disagree —
    which is the whole point of stamping it rather than citing it."""
    for rel, want in PREREG["selection_rule_sha"].items():
        f = REPO / rel
        assert f.is_file(), rel
        assert sha256(f.read_bytes()).hexdigest() == want, rel


def test_the_driver_stamps_the_same_documents_this_fixture_pins():
    assert set(_sweep().SELECTION_RULE) == set(PREREG["selection_rule_sha"])


def test_the_selection_rule_stamp_has_a_producer():
    """WR-79's shape: `plan/P14-tuning/objective.md` asserted this stamp and nothing emitted it
    until 2026-08-19. The assertion is that it is computed, not that it is described."""
    sha_map = _sweep()._selection_rule_sha()
    assert sha_map and all(v != "absent" for v in sha_map.values()), sha_map


# ── the prohibitions are structural, not promises ────────────────────────────────────────────────

def test_the_search_tier_is_refused_on_the_training_host_so_no_arm_can_become_a_gated_row():
    """`micro` is allowed only where `gpu24` is refused. That is the mechanism behind every
    'not a measurement' sentence in this batch's artifact."""
    import tomllib

    node1 = tomllib.loads((REPO / "config/hosts/node1.toml").read_text(encoding="utf-8"))
    laptop = tomllib.loads((REPO / "config/hosts/hyperlolipop.toml").read_text(encoding="utf-8"))
    assert "micro" not in node1["gpu"]["tiers_allowed"]
    assert "micro" in laptop["gpu"]["tiers_allowed"]
    assert laptop["gpu"]["vram_gb"] < 23


def test_the_prereg_predates_the_arms_it_governs():
    """A protocol that could have been written after the numbers is not a protocol. The commit named
    here is the one that carries this fixture; the arms run after it."""
    assert PREREG["declared_at"] < "2026-08-20T00:00:00Z"
    assert len(PREREG["declared_at_commit"]) == 40
    assert PREREG["arms"] and all("heldout" not in a for a in PREREG["arms"]), \
        "a pre-registration must not contain results"
