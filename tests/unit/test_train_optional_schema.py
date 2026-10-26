"""`_OPTIONAL`: reach a knob a search tier needs without moving a hash a finished run depends on.

Four keys — `beta1`, `beta2`, `eps`, `schedule_total_steps` — are declared in `configs/micro.toml`
and in no other config. The mechanism, and the reason this module exists:

  * `config_hash` is `sha256_obj` of the RESOLVED config, so a key ABSENT from a config leaves that
    config's hash bit-identical. `pilot40m`/`ar40m` are the finished R4 arms' provenance, recorded in
    `tests/fixtures/r4_prereg.json` and covered by `IMMUTABLE_PROVENANCE`; if either hash moved,
    those runs could not `--resume` and the pre-registration would no longer describe them.
  * `TrainConfig.resolved()` is a SECOND hash, compared by `ckpt.require_same_config` on resume — and
    `ckpt.config_diff` UNIONS the two key sets, so a field merely *added* to `TrainConfig` reads
    `<absent> -> 0` against every checkpoint written before it existed and raises `ConfigDrift`.
    That is why `schedule_total_steps` is omitted from `resolved()` at its default. Getting this
    wrong would have bricked resume on both R4 arms while every config hash still looked fine.

The loosening is one-directional: an unknown key is still refused. Only a MISSING optional key is
tolerated, and every default is the literal the code already carried.

GAP-RUNS-019 is what `schedule_total_steps` repairs — see `doc/training-retrospective.md` section 5.

`unit` tier: no torch, no GPU, no `$data_root`.
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import pytest

from scmd.train.loop import TrainConfig
from scmd.train.run import _OPTIONAL, _OPTIONAL_DEFAULTS, RunError, RunSpec, matched_pair_diff

REPO = Path(__file__).resolve().parent.parent.parent
PREREG = REPO / "tests" / "fixtures" / "r4_prereg.json"

#: The configs whose hash is somebody's provenance. None of them may declare an optional key.
FROZEN = ("configs/pilot40m.toml", "configs/ar40m.toml", "configs/main150m.toml",
          "configs/base.toml", "configs/smoke.toml", "configs/tiny.toml")


def _spec(rel: str) -> RunSpec:
    return RunSpec.load(REPO / rel)


# ── the hashes that may not move ─────────────────────────────────────────────────────────────────

@pytest.mark.xfail(strict=True, reason="GAP-RUNS-020: both finished R4 arms have drifted from the "
                                       "config they were trained under. `run.require_cuda`, added "
                                       "to base.toml by 1794876 (F-17) on 2026-08-11, moved every "
                                       "resolved config's hash — deleting that one key reproduces "
                                       "both pre-registered hashes exactly. The fixture is NOT "
                                       "edited to match: it is the record of what was declared.")
def test_the_finished_arms_hash_exactly_as_their_pre_registration_records():
    """THE ONE THIS MODULE EXISTS FOR. If it fails, `--resume` on a 33-hour run is gone.

    IT FAILS, AND THAT IS THE POINT OF LEAVING IT STRICT. This test arrived on `kb/training-review`
    and fired the moment that branch was rebased onto the mainline, eight days after the drift it
    detects. `reports/gaps/S17.json` GAP-RUNS-020 carries the diagnosis, what is NOT claimed (no
    figure moves; `matched_pair_diff` is still `{}`) and the three options. When the hashes agree
    again this goes XPASS, which is red, which forces the ledger entry to move.
    """
    want = {r["run_id"]: r["config_hash"] for r in json.loads(PREREG.read_text())["run"]}
    for rel, run_id in (("configs/pilot40m.toml", "s17-pilot40m-scmd"),
                        ("configs/ar40m.toml", "s17-pilot40m-ar")):
        got = _spec(rel).config_hash()
        assert got == want[run_id], (
            f"{rel}'s config_hash moved: {got} against the pre-registered {want[run_id]}. "
            f"An optional key declared in a frozen config, or a default that changed."
        )


def test_the_two_arms_are_still_matched():
    assert matched_pair_diff(_spec("configs/pilot40m.toml"), _spec("configs/ar40m.toml")) == {}


@pytest.mark.parametrize("rel", FROZEN)
def test_no_frozen_config_declares_an_optional_key(rel):
    """Declaring one here would move that config's hash — the whole point of `_OPTIONAL` is that
    only the search tier pays for reaching these axes."""
    raw = (REPO / rel).read_text(encoding="utf-8")
    for table, keys in _OPTIONAL.items():
        for key in keys:
            assert f"\n{key} " not in raw and f"\n{key}=" not in raw, \
                f"{rel} declares the optional key {table}.{key}; that moves its config_hash"


def test_the_search_tier_declares_them_all():
    """The mirror: an optional key nothing declares is a knob nothing can turn."""
    raw = (REPO / "configs/micro.toml").read_text(encoding="utf-8")
    for keys in _OPTIONAL.values():
        for key in keys:
            assert f"\n{key} = " in raw, f"configs/micro.toml does not declare {key}"


# ── the loosening is one-directional ─────────────────────────────────────────────────────────────

def test_a_config_omitting_every_optional_key_takes_the_shipped_defaults():
    spec = _spec("configs/pilot40m.toml")
    assert (spec.beta1, spec.beta2) == (_OPTIONAL_DEFAULTS["beta1"], _OPTIONAL_DEFAULTS["beta2"])
    assert spec.eps == _OPTIONAL_DEFAULTS["eps"]
    assert spec.schedule_total_steps == 0


def test_an_unknown_key_is_still_refused():
    """`_require_exact` was written strict on purpose; only *missing optional* became tolerated."""
    cfg = dict(_spec("configs/micro.toml").resolved)
    cfg["optim"] = {**cfg["optim"], "beta3": 0.5}
    with pytest.raises(RunError, match="beta3"):
        RunSpec.from_resolved(cfg)


def test_a_missing_required_key_is_still_refused():
    cfg = dict(_spec("configs/micro.toml").resolved)
    cfg["optim"] = {k: v for k, v in cfg["optim"].items() if k != "peak_lr"}
    with pytest.raises(RunError, match="peak_lr"):
        RunSpec.from_resolved(cfg)


# ── the resume hazard `TrainConfig` carries ──────────────────────────────────────────────────────

def test_resolved_omits_the_schedule_key_at_its_default():
    """`ckpt.config_diff` unions key sets, so an unconditionally-added field reads
    `<absent> -> 0` against every pre-existing checkpoint and blocks resume."""
    tc = _spec("configs/pilot40m.toml").train_config(tokens_per_example=5632, corpus_id="c")
    r = tc.resolved()
    assert "schedule_total_steps" not in r
    assert set(r["derived"]) == {"effective_batch", "steps_per_epoch", "total_steps"}


def test_resolved_records_the_schedule_key_when_a_sweep_sets_it():
    """The other half: a sweep arm resumed under a DIFFERENT schedule must still be caught."""
    tc = TrainConfig(n_examples=168_807, schedule_total_steps=4_000)
    r = tc.resolved()
    assert r["schedule_total_steps"] == 4_000
    assert r["derived"]["schedule_steps"] == 4_000


def test_a_pre_existing_checkpoints_config_still_resumes():
    """Simulated directly: diff a config resolved by today's code against the same config with the
    new key stripped, which is what a checkpoint written before this commit holds."""
    from scmd.train.ckpt import config_diff

    tc = _spec("configs/pilot40m.toml").train_config(tokens_per_example=5632, corpus_id="c")
    new = tc.resolved()
    old = {k: v for k, v in new.items() if k != "schedule_total_steps"}
    assert config_diff(old, new) == [], \
        "a checkpoint written before `schedule_total_steps` existed no longer resumes"


# ── GAP-RUNS-019, repaired ───────────────────────────────────────────────────────────────────────

def test_a_capped_arm_now_anneals_over_its_own_budget():
    """The repair, stated as the property the sweeps lacked: at the last step the LR is at the
    FLOOR, not at 99.98% of the peak."""
    spec = dataclasses.replace(_spec("configs/micro.toml"), schedule_total_steps=4_000)
    assert spec.schedule_steps == 4_000
    sched = spec.train_config(tokens_per_example=5632).schedule()
    assert sched.lr(4_000) == pytest.approx(spec.floor_lr)
    assert sched.lr(4_000) / spec.peak_lr < 0.11, "still ending near peak — the repair is not wired"


def test_the_default_path_is_bitwise_what_it_always_was():
    """Inert by construction: with the key at 0 the cosine is the 263,800-step one, so every
    committed figure and every resumable run is untouched."""
    spec = _spec("configs/pilot40m.toml")
    assert spec.schedule_steps == spec.total_steps == 263_800
    sched = spec.train_config(tokens_per_example=5632).schedule()
    assert sched.lr(4_000) / spec.peak_lr > 0.9998


def test_the_sweep_driver_sets_the_schedule_for_every_arm():
    """Without this the driver reproduces the exact defect GAP-RUNS-019 records."""
    import sys
    sys.path.insert(0, str(REPO))
    from tools.sweep import BATCHES, _plan

    for batch in BATCHES:
        for job in _plan(batch, 4_000, "configs/micro.toml", tag="2"):
            assert job["sets"].get("optim.schedule_total_steps") == "4000", \
                f"{batch}/{job['arm']} would anneal over the full 100-epoch cosine"
            assert job["run_id"].startswith("sweep2-"), "--tag does not reach the run id"


# ── B5: the paired ranking ───────────────────────────────────────────────────────────────────────

def _arm(name: str, per_chunk: list[float], se_unpaired: float) -> dict:
    return {"arm": name, "heldout": {"union": sum(per_chunk) / len(per_chunk)},
            "se_unpaired": {"union": se_unpaired}, "per_chunk": {"union": per_chunk},
            "design_sha": "d"}


def test_pairing_resolves_a_delta_that_the_unpaired_se_cannot():
    """WHY `tools/sweep.py` NOW PAIRS. Two arms score the same chunks under the same corruptions,
    so the between-example term — this theorem is harder than that one — cancels exactly.

    Modelled on the real failure: the 2026-08-09 `warmup` batch reported a spread of 0.0169 inside
    its own `se_unpaired` of 0.0210 and was written down as a ranking anyway. Here the between-chunk
    spread is large and the per-chunk difference is a constant, so the unpaired SE hides a
    difference the paired SE resolves outright.
    """
    import sys
    sys.path.insert(0, str(REPO))
    from tools.sweep import _pair_against_best

    # Big between-chunk spread (the term pairing cancels) plus a small per-chunk wobble on the
    # difference (the term it cannot), so `se_delta` is small but non-degenerate.
    base = [0.30 + 0.05 * ((i * 7) % 11) for i in range(132)]
    diff = [0.004 + 0.0002 * (((i * 5) % 9) - 4) for i in range(132)]
    a = _arm("best", base, se_unpaired=0.0210)
    b = _arm("worse", [x + d for x, d in zip(base, diff)], se_unpaired=0.0210)
    ranked = [a, b]
    _pair_against_best(ranked)

    p = b["paired_vs_best"]
    assert p["reference_arm"] == "best" and p["n_chunks"] == 132
    assert p["delta"] == pytest.approx(sum(diff) / len(diff), abs=1e-9)
    assert p["se_delta"] < 0.0002, f"paired SE {p['se_delta']} is not small — vectors misaligned?"
    assert p["pairing_gain"] > 50.0, "pairing bought nothing — the vectors are not aligned"
    # The whole point: |z| clears 2 on a delta of 0.004 that the unpaired SE of 0.0210 would have
    # left indistinguishable from zero — the `warmup` batch's exact situation.
    assert abs(p["z"]) > 2.0
    assert abs(p["delta"]) < p["se_unpaired_for_scale"], \
        "this test only demonstrates something if the unpaired SE would have hidden the delta"


def test_the_best_arm_is_the_reference_and_carries_no_delta():
    import sys
    sys.path.insert(0, str(REPO))
    from tools.sweep import _pair_against_best

    ranked = [_arm("a", [0.1] * 8, 0.01), _arm("b", [0.2] * 8, 0.01)]
    _pair_against_best(ranked)
    assert "paired_vs_best" not in ranked[0]
    assert ranked[1]["paired_vs_best"]["delta"] == pytest.approx(0.1)


def test_an_arm_without_per_chunk_vectors_says_so_rather_than_reporting_a_number():
    """The two committed 2026-08-09 artifacts predate the persistence change, so pairing them post
    hoc is impossible — and the code must say that instead of inventing a delta."""
    import sys
    sys.path.insert(0, str(REPO))
    from tools.sweep import _pair_against_best

    old = {"arm": "old", "heldout": {"union": 0.5}, "design_sha": "d"}     # no per_chunk
    ranked = [_arm("new", [0.4] * 8, 0.01), old]
    _pair_against_best(ranked)
    assert "note" in old["paired_vs_best"] and "delta" not in old["paired_vs_best"]


# ── run.init_seed_from_run (the [S43f] post-mortem's shared-init defect) ────────────────────────

def test_init_seed_from_run_defaults_off_and_is_read_when_declared():
    """Off by default (every shipped config builds with `init_seed = 0` exactly as before), and a
    config that turns it on is read — the post-mortem's §2.3 found two seeds sharing one init."""
    assert _spec("configs/pilot40m.toml").init_seed_from_run is False
    cfg = dict(_spec("configs/micro.toml").resolved)
    assert cfg["run"]["init_seed_from_run"] is False
    cfg["run"] = {**cfg["run"], "init_seed_from_run": True}
    assert RunSpec.from_resolved(cfg).init_seed_from_run is True


# ── V6 [curriculum]: the second optional table ───────────────────────────────────────────────────

def _curriculum_table(**over) -> dict:
    return {"enabled": True, "total_steps": 1000,
            "phases": [{"name": "a", "add": ["init", "std"]},
                       {"name": "b", "add": ["mathlib"], "start_frac": 0.5}], **over}


def _micro_with(table, **cfg_over) -> RunSpec:
    cfg = dict(_spec("configs/micro.toml").resolved)
    cfg["ckpt"] = {**cfg["ckpt"], "every_steps": 100}
    cfg["optim"] = {**cfg["optim"], "warmup_steps": 10}
    cfg["data"] = {**cfg["data"], "source": "shards"}
    for k, v in cfg_over.items():
        table_name, key = k.split("__")
        cfg[table_name] = {**cfg[table_name], key: v}
    cfg["curriculum"] = table
    return RunSpec.from_resolved(cfg)


def test_no_committed_config_declares_curriculum_so_no_config_hash_moves():
    """`[eval]`'s regression guard, for the second optional table: an absent table is absent from
    the resolved config and so from every committed config's hash."""
    from scmd.common.config import resolve
    from scmd.train.curriculum import CurriculumSpec

    paths = sorted((REPO / "configs").glob("*.toml"))
    assert len(paths) > 10
    # A8 (X-084, ruling R2, 2026-10-20) is the one config whose arm IS the table; nothing else moves
    declared = sorted(p.name for p in paths if "curriculum" in resolve(p))
    assert declared == ["pilot40m-v6-curriculum.toml"], declared
    spec = _spec("configs/pilot40m.toml")
    assert spec.curriculum_spec == CurriculumSpec() and not spec.curriculum_spec.enabled
    tc = spec.train_config(tokens_per_example=5632, corpus_id="c").resolved()
    assert "curriculum" not in tc and "total_steps_override" not in tc


def test_an_unknown_key_in_a_declared_curriculum_table_is_refused():
    cfg = dict(_spec("configs/micro.toml").resolved)
    cfg["curriculum"] = {"enabled": False, "patiense": 2}
    with pytest.raises(RunError, match="patiense"):
        RunSpec.from_resolved(cfg)
    cfg["curriculum"] = {"enabled": True, "total_steps": 1000,
                         "phases": [{"name": "a", "add": ["init"]},
                                    {"name": "b", "add": ["mathlib"], "start_fraction": 0.5}]}
    with pytest.raises(RunError, match="start_fraction"):
        RunSpec.from_resolved(cfg)
    cfg["curriculum"] = {"enabled": False}
    spec = RunSpec.from_resolved(cfg)
    assert not spec.curriculum_spec.enabled and spec.total_steps == spec.steps_per_epoch * spec.epochs


def test_the_run_level_curriculum_refusals_fire_at_parse_time():
    spec = _micro_with(_curriculum_table())
    assert spec.curriculum_spec.enabled and spec.total_steps == 1000 == spec.schedule_steps
    assert spec.ckpt_interval == 100
    tc = spec.train_config(tokens_per_example=5632, corpus_id="c")
    assert tc.total_steps == 1000 and tc.resolved()["total_steps_override"] == 1000
    assert tc.resolved()["curriculum"]["phases"][1]["add"] == ["mathlib"]
    with pytest.raises(RunError, match="ckpt.every_steps = 0"):
        _micro_with(_curriculum_table(), ckpt__every_steps=0)
    with pytest.raises(RunError, match="keep_epochs"):
        _micro_with(_curriculum_table(), ckpt__keep_epochs=[1])
    with pytest.raises(RunError, match="data.source = 'shards'"):
        _micro_with(_curriculum_table(), data__source="synthetic")
    # a schedule may END before [curriculum].total_steps only at or after the last boundary (step
    # 500 here): a cooldown branch's (A8's 1x read). Before it, or longer than the run, is refused.
    with pytest.raises(RunError, match="disagree"):
        _micro_with(_curriculum_table(), optim__schedule_total_steps=499)
    with pytest.raises(RunError, match="disagree"):
        _micro_with(_curriculum_table(), optim__schedule_total_steps=1001)
    assert _micro_with(_curriculum_table(), optim__schedule_total_steps=500).schedule_steps == 500
    with pytest.raises(RunError, match="heldout"):
        _micro_with(_curriculum_table(advance="heldout", patience=2,
                                      phases=[{"name": "a", "add": ["init"]},
                                              {"name": "b", "add": ["mathlib"],
                                               "floor_frac": 0.2, "cap_frac": 0.6}]))
    with pytest.raises(RunError, match="total_steps must be set"):
        _micro_with(_curriculum_table(total_steps=0))


def test_curriculum_spec_is_a_matched_field():
    from scmd.train.run import MATCHED_FIELDS

    assert "curriculum_spec" in MATCHED_FIELDS
    on, off = _micro_with(_curriculum_table()), _micro_with({"enabled": False})
    assert set(matched_pair_diff(on, off)) == {"curriculum_spec"}
    assert matched_pair_diff(on, _micro_with(_curriculum_table())) == {}


# ── V6 `data.train_families` (WP-G, X-080): A1 as one knob on A0's view ─────────────────────────

def _micro_families(fams, **cfg_over) -> RunSpec:
    """micro with a family filter, on the shard source, at an explicit schedule and cadence."""
    cfg = dict(_spec("configs/micro.toml").resolved)
    cfg.pop("curriculum", None)
    cfg["ckpt"] = {**cfg["ckpt"], "every_steps": 100}
    cfg["optim"] = {**cfg["optim"], "warmup_steps": 10, "schedule_total_steps": 5000}
    cfg["data"] = {**cfg["data"], "source": "shards", "train_families": fams}
    for k, v in cfg_over.items():
        table_name, key = k.split("__")
        if table_name == "curriculum":
            cfg["curriculum"] = v
        else:
            cfg[table_name] = {**cfg[table_name], key: v}
    return RunSpec.from_resolved(cfg)


def test_no_committed_config_but_a1_and_the_search_tier_declares_train_families():
    """The `[curriculum]` guard for the `[data]` key: an absent key is absent from the resolved
    config and so from every committed config's hash. The search tier declares it at its default
    (`[]`, as it declares every optional key), the A1 arm declares its filter, and nothing else."""
    from scmd.common.config import resolve

    declared = {}
    for path in sorted((REPO / "configs").glob("*.toml")):
        fams = resolve(path)["data"].get("train_families")
        if fams is not None:
            declared[path.name] = fams
    assert {k: v for k, v in declared.items() if v} == {
        "pilot40m-v6-a1.toml": ["mathlib", "init", "std"]}
    assert set(k for k, v in declared.items() if not v) <= {"micro.toml", "micro-node1.toml"}
    spec = _spec("configs/pilot40m.toml")
    assert spec.train_families == ()
    tc = spec.train_config(tokens_per_example=5632, corpus_id="c").resolved()
    assert "train_families" not in tc
    assert _spec("configs/micro.toml").train_families == ()


def test_the_family_filter_is_recorded_in_the_train_config_and_is_not_a_length():
    spec = _micro_families(["mathlib", "init", "std"])
    off = _micro_families([])
    assert spec.train_families == ("mathlib", "init", "std")
    assert (spec.n_examples, spec.steps_per_epoch, spec.total_steps, spec.schedule_steps) == \
        (off.n_examples, off.steps_per_epoch, off.total_steps, off.schedule_steps)
    tc = spec.train_config(tokens_per_example=5632, corpus_id="c",
                           train_rows={"n_rows": 7, "rows_sha": "f" * 64}).resolved()
    assert tc["train_families"] == {"families": ["mathlib", "init", "std"], "n_rows": 7,
                                    "rows_sha": "f" * 64}
    assert tc["derived"]["total_steps"] == off.train_config(tokens_per_example=5632,
                                                            corpus_id="c").resolved()["derived"]["total_steps"]
    from scmd.train.ckpt import config_diff
    assert [ln.split(":")[0].strip() for ln in config_diff(
        off.train_config(tokens_per_example=5632, corpus_id="c").resolved(), tc)] == \
        ["train_families.families", "train_families.n_rows", "train_families.rows_sha"]


def test_the_family_filter_refusals_fire_at_parse_time():
    with pytest.raises(RunError, match=r"names \['p2m'\]"):
        _micro_families(["mathlib", "p2m"])                     # a slice name, not a family
    with pytest.raises(RunError, match="twice"):
        _micro_families(["init", "init"])
    with pytest.raises(RunError, match="the string"):
        _micro_families("mathlib")
    with pytest.raises(RunError, match="data.source = 'shards'"):
        _micro_families(["init"], data__source="synthetic")
    with pytest.raises(RunError, match=r"\[curriculum\] are both set"):
        _micro_families(["init"], curriculum__x=_curriculum_table(total_steps=5000))
    with pytest.raises(RunError, match="keep_epochs"):
        _micro_families(["init"], ckpt__keep_epochs=[1])
    with pytest.raises(RunError, match="every_steps = 0"):
        _micro_families(["init"], ckpt__every_steps=0)
    with pytest.raises(RunError, match="schedule_total_steps is not"):
        _micro_families(["init"], optim__schedule_total_steps=0)


def test_train_families_is_not_a_matched_field():
    """The arm's knob, as `run.tier` is the arm's name: the A1-vs-A0 pair diffs {} on the matched
    fields, and the resolved config says what differs."""
    from scmd.train.run import MATCHED_FIELDS

    assert "train_families" not in MATCHED_FIELDS
    assert matched_pair_diff(_micro_families(["mathlib"]), _micro_families([])) == {}


# ── V6 `data.train_subsample` (X-088, A1b; ruling R12): train_families' plumbing ─────────────────────

def _micro_sub(sub, **cfg_over) -> RunSpec:
    cfg = dict(_spec("configs/micro.toml").resolved)
    cfg.pop("curriculum", None)
    cfg["ckpt"] = {**cfg["ckpt"], "every_steps": 100}
    cfg["optim"] = {**cfg["optim"], "warmup_steps": 10, "schedule_total_steps": 5000}
    cfg["data"] = {**cfg["data"], "source": "shards", "train_subsample": sub}
    for k, v in cfg_over.items():
        table_name, key = k.split("__")
        if table_name == "curriculum":
            cfg["curriculum"] = v
        else:
            cfg[table_name] = {**cfg[table_name], key: v}
    return RunSpec.from_resolved(cfg)


def test_no_committed_config_but_a1b_and_the_search_tier_declares_train_subsample():
    from scmd.common.config import resolve

    declared = {}
    for path in sorted((REPO / "configs").glob("*.toml")):
        sub = resolve(path)["data"].get("train_subsample")
        if sub is not None:
            declared[path.name] = sub
    # n is A1's kept-row count on the view the v6 configs pin (201,912 on v6b; v6a's 217,878), held
    # to the view by `test_train_v6_configs.py`; restating it here would be a second literal to move
    assert {k for k, v in declared.items() if v} == {"pilot40m-v6-a1b.toml"}
    assert set(declared["pilot40m-v6-a1b.toml"]) == {"n", "seed"}
    assert declared["pilot40m-v6-a1b.toml"]["seed"] == 20261020 and declared["pilot40m-v6-a1b.toml"]["n"] >= 1
    assert set(k for k, v in declared.items() if not v) <= {"micro.toml", "micro-node1.toml"}
    spec = _spec("configs/pilot40m.toml")
    assert spec.train_subsample == ()
    assert "train_subsample" not in spec.train_config(tokens_per_example=5632, corpus_id="c").resolved()
    assert _spec("configs/micro.toml").train_subsample == ()


def test_the_subsample_is_recorded_in_the_train_config_and_is_not_a_length():
    spec, off = _micro_sub({"n": 5, "seed": 3}), _micro_sub({})
    assert spec.train_subsample == (5, 3) and off.train_subsample == ()
    assert (spec.n_examples, spec.steps_per_epoch, spec.total_steps, spec.schedule_steps) == \
        (off.n_examples, off.steps_per_epoch, off.total_steps, off.schedule_steps)
    tc = spec.train_config(tokens_per_example=5632, corpus_id="c",
                           subsample_rows={"n_rows": 5, "rows_sha": "f" * 64}).resolved()
    assert tc["train_subsample"] == {"n": 5, "seed": 3, "n_rows": 5, "rows_sha": "f" * 64}
    from scmd.train.ckpt import config_diff
    assert [ln.split(":")[0].strip() for ln in config_diff(
        off.train_config(tokens_per_example=5632, corpus_id="c").resolved(), tc)] == \
        ["train_subsample.n", "train_subsample.n_rows", "train_subsample.rows_sha", "train_subsample.seed"]


def test_the_subsample_refusals_fire_at_parse_time():
    for bad, msg in (({"n": 5}, "exactly n and seed"), ({"n": 5, "seed": 1, "k": 2}, "exactly n and seed"),
                     ({"n": "5", "seed": 1}, "must be an integer"), ({"n": True, "seed": 1}, "must be an integer"),
                     ({"n": 0, "seed": 1}, "n must be >= 1"), ({"n": 5, "seed": -1}, "seed >= 0"),
                     ([5, 1], "must be a table")):
        with pytest.raises(RunError, match=msg):
            _micro_sub(bad)
    with pytest.raises(RunError, match="data.source = 'shards'"):
        _micro_sub({"n": 5, "seed": 1}, data__source="synthetic")
    with pytest.raises(RunError, match="train_families are both set"):
        _micro_sub({"n": 5, "seed": 1}, data__train_families=["init"])
    with pytest.raises(RunError, match=r"\[curriculum\] are both set"):
        _micro_sub({"n": 5, "seed": 1}, curriculum__x=_curriculum_table(total_steps=5000))
    with pytest.raises(RunError, match="keep_epochs"):
        _micro_sub({"n": 5, "seed": 1}, ckpt__keep_epochs=[1])
    with pytest.raises(RunError, match="every_steps = 0"):
        _micro_sub({"n": 5, "seed": 1}, ckpt__every_steps=0)
    with pytest.raises(RunError, match="schedule_total_steps is not"):
        _micro_sub({"n": 5, "seed": 1}, optim__schedule_total_steps=0)


def test_train_subsample_is_not_a_matched_field():
    from scmd.train.run import MATCHED_FIELDS

    assert "train_subsample" not in MATCHED_FIELDS
    assert matched_pair_diff(_micro_sub({"n": 5, "seed": 1}), _micro_sub({})) == {}


def test_subsample_rows_is_a_seeded_uniform_draw_keyed_by_const_id():
    from scmd.train.curriculum import CurriculumError, subsample_rows, subsample_rows_sha

    universe = list(range(0, 2000, 2))                      # 1,000 rows
    const = [10_000 + 3 * i for i in range(2000)]
    a = subsample_rows(250, 1, universe, const)
    assert len(a) == 250 and list(a) == sorted(a) and set(a) <= set(universe)
    assert a == subsample_rows(250, 1, list(reversed(universe)), const), "row order is not an input"
    assert a != subsample_rows(250, 2, universe, const)
    # keyed by CONST ID: the same consts at other row positions get the same verdicts
    moved = [None] * 4000
    for i in universe:
        moved[i + 2000] = const[i]
    b = subsample_rows(250, 1, [i + 2000 for i in universe], moved)
    assert [i - 2000 for i in b] == list(a)
    # uniform: each half of the universe holds ~half the kept rows (binomial sd ~7.9 at n = 250)
    assert abs(sum(1 for i in a if i < 1000) - 125) < 40
    assert subsample_rows(1000, 1, universe, const) == tuple(universe)
    with pytest.raises(CurriculumError, match="above the 1000"):
        subsample_rows(1001, 1, universe, const)
    with pytest.raises(CurriculumError, match="at least one"):
        subsample_rows(0, 1, universe, const)
    assert subsample_rows_sha(250, 1, a) != subsample_rows_sha(250, 2, a)
