"""The main-150M evaluation campaign's pre-registration, pinned against the queue that runs it.

WHAT THIS DEFENDS. `tests/fixtures/main150m_eval_prereg.json` fixes the PROTOCOL (targets, variants,
temperature, steps, seeding, chunk, draws), the COMPARISON BASIS (the pilot's committed p256 curve),
the RANKING KEY (ambient-complement C1 pass@32) and the reading for each outcome — before any
candidate was drawn from `s18-main150m`'s terminal checkpoint. A protocol that can drift from the
queue that executes it is not a pre-registration, so the two are compared field by field here; and
the comparison numbers are read from the committed pilot fixture rather than retyped, so the
"pilot" column of `doc/main150m-eval.md` cannot quietly move.

WHAT IT DOES NOT DO. Nothing here reads a result. `config/gates.toml` takes no diff from the
campaign and this test asserts that too: none of the campaign's output keys is a gate key.
"""

from __future__ import annotations

import json
import tomllib
from datetime import UTC, datetime
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
FIX = json.loads(
    (REPO / "tests" / "fixtures" / "main150m_eval_prereg.json").read_text(encoding="utf-8"))
QUEUE = tomllib.loads(
    (REPO / "plan" / "queue" / "2026-08-16-node1-main150m-eval.toml").read_text(encoding="utf-8"))
#: Queue B — the reduced, corrected campaign after queue A's gold-control fired (the fixture's
#: `amendment_2026_08_16T14_35Z`). Same protocol, the decode config swapped, the scope cut.
QUEUE_B = tomllib.loads(
    (REPO / "plan" / "queue" / "2026-08-16-node1-main150m-eval-b.toml").read_text(encoding="utf-8"))
EVAL_CONFIG = "configs/main150m-eval-shardvocab.toml"
PILOT = json.loads(
    (REPO / "tests" / "fixtures" / "scmd_passk256.json").read_text(encoding="utf-8"))
GATES = (REPO / "config" / "gates.toml").read_text(encoding="utf-8")


def _jobs(prefix: str, queue: dict = QUEUE) -> list[dict]:
    return [j for j in queue["job"] if j["id"].startswith(prefix)]


def _flag(argv: list[str], name: str) -> str:
    return argv[argv.index(name) + 1]


def test_the_declaration_precedes_the_queue_that_runs_it():
    declared = datetime.fromisoformat(FIX["declared_at"].replace("Z", "+00:00"))
    created = datetime.fromisoformat(QUEUE["created_at"].replace("Z", "+00:00"))
    assert declared.tzinfo is not None and declared <= created
    assert declared < datetime(2026, 8, 17, tzinfo=UTC), "the fixture claims a 2026-08-16 declaration"


def test_every_campaign_job_draws_the_pre_registered_protocol():
    """Targets, variants, seeding, chunk and the checkpoint rule are the fixture's, in every slice."""
    slices = _jobs("p64-") + _jobs("p256-")
    assert len(slices) == 7, [j["id"] for j in slices]
    for j in slices:
        argv = j["argv"]
        assert _flag(argv, "--run") == FIX["run"]["run_id"]
        assert _flag(argv, "--config") == FIX["run"]["config"]
        assert _flag(argv, "--names-from").endswith("s17_v1/stageA-names.jsonl")
        assert _flag(argv, "--variants").split(",") == FIX["protocol"]["variants"]
        assert int(_flag(argv, "--chunk")) == FIX["protocol"]["chunk"]
        assert "--per-draw-seed" in argv and "--resume" in argv
        assert "--at-step" not in argv, "no step is chosen: newest = the terminal checkpoint"
        assert "--temperature" not in argv and "--steps" not in argv, \
            "T = 0.7 and 32 steps are sampler_screen's defaults, the pilot's protocol"
    draws = sorted({int(_flag(j["argv"], "--draws")) for j in slices})
    assert draws == [32, 64, 128, 192, 256]
    assert max(draws) == FIX["protocol"]["draws"]["phase_2"]
    assert FIX["protocol"]["draws"]["phase_1"] == 64


def test_the_comparison_basis_is_the_committed_pilot_curve_not_a_retyped_one():
    for variant, want in FIX["comparison_basis"]["pilot"].items():
        got = PILOT["pass_at_k"][variant]
        for k in ("1", "8", "32", "64", "128"):
            assert abs(got["pass_at"][k] - want[f"pass_at_{k}"]) < 1e-9, (variant, k)
        assert got["solved"] == want["ever_solved_at_256"], variant
    assert FIX["comparison_basis"]["ambient_floor_same_targets"]["battery_best_of"] == \
        PILOT["ambient_floor_same_targets"]["battery_best_of"] == 53


def test_the_other_splits_are_paired_across_both_models():
    for split in ("np", "tp"):
        main, pilot = _jobs(f"{split}-main")[0]["argv"], _jobs(f"{split}-pilot")[0]["argv"]
        assert _flag(main, "--names-from") == _flag(pilot, "--names-from")
        assert _flag(main, "--draws") == _flag(pilot, "--draws") == "8"
        assert _flag(main, "--variants") == _flag(pilot, "--variants")
        assert _flag(main, "--split") == _flag(pilot, "--split")
        assert _flag(pilot, "--run") == "s17-pilot40m-scmd"
        # separate verdict files: verify_pool's key carries no run id
        assert _flag(main, "--out-dir") != _flag(pilot, "--out-dir")


def test_the_gold_control_runs_first_and_is_stamped_as_a_control():
    first = QUEUE["job"][0]
    assert first["id"] == "gold-control" and "--gold-control" in first["argv"]
    assert _flag(first["argv"], "--config") == FIX["run"]["config"]


def test_the_campaign_adds_no_gate_key():
    """None of this campaign's OUTPUT names is a gate key or required measurement — asserted
    against the PARSED gates, not the raw text: [S28] (the correction ladder's reproduction
    control, a different track, pre-registered in the open) legitimately cites the committed
    `scmd_passk256.json` fixture in a comment, and a substring check over prose would confuse a
    citation with a gate. What this test defends is unchanged: the campaign's artifacts satisfy
    no `required_measurement` and set no threshold."""
    gates = tomllib.loads(GATES)
    declared: set[str] = set()
    for block in gates.values():
        if isinstance(block, dict):
            declared |= set(block.get("thresholds", {}))
            declared |= set(block.get("required_measurements", []))
    # `eval.pass32_complement` is RESERVED rather than merely absent, and the reservation has
    # fired once: [S38]'s rows were first spelled that way over a DIFFERENT complement (502 of
    # heldout600, against this campaign's 147 of the pinned 200) and this test caught it. They were
    # renamed to `eval.pass32_heldout600_complement_*`, which is the repair — "the complement"
    # names two populations here and a key that does not say which is one a later reader misreads.
    for key in ("passk64", "passk256", "main150m_eval", "eval.pass32_complement", "s18_v1/p256"):
        assert not any(key in d for d in declared), (key, sorted(d for d in declared if key in d))
    assert "not_a_gate" in FIX


# ── the amendment: queue B draws the SAME protocol under the shard's decode convention ──────────
def test_the_amendment_precedes_queue_b_and_names_what_fired():
    am = FIX["amendment_2026_08_16T14_35Z"]
    created = datetime.fromisoformat(QUEUE_B["created_at"].replace("Z", "+00:00"))
    assert created == datetime(2026, 8, 16, 14, 35, tzinfo=UTC)
    assert "0.30" in am["trigger"] and "GAP-RUNS-016" in am["explanation"]
    assert am["what_changes"]["config_for_sampling"].startswith(EVAL_CONFIG)


def test_queue_b_keeps_every_protocol_field_but_the_decode_config():
    slices = _jobs("p64-", QUEUE_B)
    assert len(slices) == 3, [j["id"] for j in slices]
    for j in slices:
        argv = j["argv"]
        assert _flag(argv, "--run") == FIX["run"]["run_id"]
        assert _flag(argv, "--config") == EVAL_CONFIG
        assert _flag(argv, "--names-from").endswith("s17_v1/stageA-names.jsonl")
        assert _flag(argv, "--variants").split(",") == FIX["protocol"]["variants"]
        assert int(_flag(argv, "--chunk")) == FIX["protocol"]["chunk"]
        assert "--per-draw-seed" in argv and "--resume" in argv and "--at-step" not in argv
        assert "--temperature" not in argv and "--steps" not in argv
    assert sorted({int(_flag(j["argv"], "--draws")) for j in slices}) == [32, 64]
    gold = QUEUE_B["job"][0]
    assert gold["id"].startswith("gold-control") and _flag(gold["argv"], "--config") == EVAL_CONFIG
    held = _jobs("heldout", QUEUE_B)[0]["argv"]
    assert _flag(held, "--config") == FIX["run"]["config"], \
        "held-out loss decodes nothing and is read under the run's OWN config"


def test_the_eval_config_differs_from_the_run_config_in_the_tokenizer_only():
    """The amendment's whole claim: one field, and the model untouched.

    Compared against `configs/main150m-s18-as-run.toml` — the run's config FROZEN from 48922ec —
    not against the living `configs/main150m.toml`, which the GAP-RUNS-016 correction ladder
    repointed at `corpus_v2_ms32k` on 2026-08-16 (fixture `amendment_2026_08_16T19_00Z`). The
    original comparison read the living file, which held only while nothing moved it: the exact
    live-pointer-where-a-frozen-value-was-meant shape this campaign is about.
    """
    import dataclasses

    from scmd.train.run import RunSpec
    frozen = FIX["amendment_2026_08_16T19_00Z"]["config_as_run"]
    a = dataclasses.asdict(RunSpec.load(REPO / frozen))
    b = dataclasses.asdict(RunSpec.load(REPO / EVAL_CONFIG))
    diff = {k for k in a if a[k] != b[k] and k != "resolved"}
    assert diff == {"tokenizer"}, diff
    assert (a["tokenizer"], b["tokenizer"]) == ("ms32k", "ms16k")
    # and the frozen copy really is the run's: same shard, split and count the store recorded
    assert (a["shard"], a["n_examples"]) == ("corpus_v2", 168807)


def test_ms32k_is_a_strict_superset_of_ms16k_id_for_id():
    """What makes decoding an ms32k-labelled model's ids with ms16k READ the tokens as the training
    data meant them: every one of the 16,384 shared ids decodes to the same string under both."""
    from scmd.tok.hf import LeanTokenizer
    a, b = LeanTokenizer.from_artifact("ms16k"), LeanTokenizer.from_artifact("ms32k")
    assert (a.vocab_size, b.vocab_size) == (16384, 32768)
    for i in range(0, a.vocab_size, 97):          # every 97th id, ~169 probes; the full sweep is 16,384
        assert a.decode([i]) == b.decode([i]), i
    for i in (0, 1, 2, 3, 100, 16383):
        assert a.decode([i]) == b.decode([i]), i
