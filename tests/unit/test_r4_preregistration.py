"""R4's pre-registration, made auditable from the repo instead of from one host. WR-71's fallback.

**The rule R4 kills the project by lived in a sqlite file on node1 and nowhere else.** A clone could
not check what was declared, when, or against which commit — and "it is pre-registered" was
therefore a claim about a machine rather than a property of the record. `tests/fixtures/r4_prereg.json`
is that record copied verbatim (read-only, `mode=ro`), and this file asserts what it shows.

WHAT IT SHOWS, and the two halves point opposite ways.

**The pre-registration is REAL.** All three `r4_pass1_*` rules were declared at
`2026-08-05T22:23:13Z`, **10.8 s before the SCMD arm's own run row existed** and 1.6 days before the
AR arm's, against `declared_git_sha = f7f6a87`, and their `rule_json` is copied from
`[S17.thresholds]` rather than typed — which `test_the_declared_rule_is_read_from_gates_toml_and_never_typed_here`
already enforces at the other end. `rule_sha` then freezes it: `declare_comparison` refuses a
re-declaration whose rule differs.

**The GUARD around it cannot fire.** Both arms carry `is_gate = 0`, so `--gate`'s three refusals
never applied; and both carry `finished_at = NULL` — *including the arm that completed 100 epochs on
2026-08-07* — because only `ExecStopPost=finalize` writes that column and no scmd systemd unit
exists on node1. `declare_comparison` and `decide_comparison` both condition on
`run.finished_at is not None`, so the mechanism that is supposed to enforce the pre-registration is
structurally unable to run. The pre-registration holds **by timestamp, not by mechanism**, and this
file is what makes that statement checkable rather than a paragraph in WORK_REVIEW.

These are pinned as FACTS, not as passing conditions. A test that asserted `finished_at is not None`
would just be red; a test that asserts it is NULL, and says why, records the defect and turns green
the day someone repairs it — at which point the assertion fails and forces this file to be updated
in the same commit. That is the same discipline `xfail(strict=True)` gives a code gap.
"""

from __future__ import annotations

import json
import tomllib
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
DOC = json.loads((REPO / "tests" / "fixtures" / "r4_prereg.json").read_text(encoding="utf-8"))
COMPARISONS = {c["name"]: c for c in DOC["comparison"]}
RUNS = {r["run_id"]: r for r in DOC["run"]}


def _ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def test_all_three_r4_rules_were_declared_before_either_arm_existed():
    """The property the whole comparison rests on, and the one the store CAN prove.

    10.8 s is not a wide margin, and it does not need to be: what makes a pre-registration valid is
    that the rule was fixed before any outcome could be seen, and a run row that does not yet exist
    has produced no steps. The AR arm's margin is 1.6 days.
    """
    assert set(COMPARISONS) == {"r4_pass1_file", "r4_pass1_temporal", "r4_pass1_novel_premises"}
    declared = max(_ts(c["declared_at"]) for c in COMPARISONS.values())
    for run_id in ("s17-pilot40m-scmd", "s17-pilot40m-ar"):
        created = _ts(RUNS[run_id]["created_at"])
        assert declared < created, f"{run_id} existed before the rule was declared"
    # The margins, pinned so a re-declaration cannot quietly shrink one.
    assert (_ts(RUNS["s17-pilot40m-scmd"]["created_at"]) - declared).total_seconds() > 10
    assert (_ts(RUNS["s17-pilot40m-ar"]["created_at"]) - declared).days >= 1


def test_the_declared_rules_are_the_ones_gates_toml_pins():
    """`declare_r4` copies from `[S17.thresholds]`; this checks the copy that actually reached disk.

    The other end of this is asserted in `test_train_cli.py`, on the function. This is the artifact
    — what a machine on the other side of a network committed to two days ago — and the two agreeing
    is what makes "pre-registered" mean the same thing in the repo and in the store.
    """
    t = tomllib.loads((REPO / "config" / "gates.toml").read_text(encoding="utf-8"))
    gate = t["S17"]["thresholds"]
    for name, c in COMPARISONS.items():
        rule = json.loads(c["rule_json"])
        for key, value in rule.items():
            assert gate[key] == value, f"{name}: {key} = {value} in the store, {gate[key]} today"
        # `novel_premises_gap_pp_min` rides only on the split it is about — §9's condition 3.
        assert ("novel_premises_gap_pp_min" in rule) == (name == "r4_pass1_novel_premises")
    # Two rules with the same content share a `rule_sha`; the third differs by exactly one key.
    shas = {n: c["rule_sha"] for n, c in COMPARISONS.items()}
    assert shas["r4_pass1_file"] == shas["r4_pass1_temporal"] != shas["r4_pass1_novel_premises"]


def test_both_arms_are_parameter_matched_and_share_the_corpus_and_tokenizer():
    """§9's matched comparison, read off the store rather than off the configs it was built from."""
    a, b = RUNS["s17-pilot40m-scmd"], RUNS["s17-pilot40m-ar"]
    assert a["n_params"] == b["n_params"] == 47_215_617
    assert a["corpus_id"] == b["corpus_id"]
    assert a["tokenizer_id"] == b["tokenizer_id"]
    assert a["host"] == b["host"] == "node1"
    assert a["gpu_name"] == b["gpu_name"]
    assert a["git_dirty"] == b["git_dirty"] == 0


def test_the_guard_that_should_enforce_the_pre_registration_cannot_fire_and_that_is_recorded():
    """WR-71, pinned as a fact. Repairing it must break this test — that is the point.

    `declare_comparison` and `decide_comparison` both require `run.finished_at is not None`, and
    only `ExecStopPost=finalize` writes it. There is no scmd systemd unit on node1, so the column is
    NULL for every run — including the SCMD arm, which finished its 100th epoch on 2026-08-07 and
    still reads `status = "running"`. And neither arm was launched with `--gate`, so `is_gate = 0`
    and the three refusals that flag installs never applied either.

    So the three rules are genuinely pre-registered (see above) and NOTHING MECHANICAL ENFORCED IT.
    """
    for run_id, run in RUNS.items():
        assert run["finished_at"] is None, (
            f"{run_id} now records finished_at — WR-71 is repaired. Update this fixture and turn "
            "these assertions into the positive ones they were always meant to become.")
        assert run["is_gate"] == 0, f"{run_id} ran with --gate; WR-71's second half is repaired"
    assert RUNS["s17-pilot40m-scmd"]["status"] == "running", (
        "the SCMD arm's status moved off 'running'. It completed 100 epochs on 2026-08-07; if this "
        "now reads 'finished', the finalisation path exists and WR-71 is closed.")
    assert all(c["verdict"] == "undecided" and c["decided_at"] is None
               for c in COMPARISONS.values()), "a verdict landed — R4 has been decided, update this"


def test_the_two_arms_ran_from_different_commits_and_the_diff_is_recorded_as_harmless():
    """GAP-RUNS-010 / WR-78. Nothing in the project compares the arms' CODE, so it is pinned here.

    §9's matching is enforced over `MATCHED_FIELDS`, a set of CONFIG keys, so two arms can differ in
    the model code, the sampler, the objective or the verifier and still present as matched. For
    THIS pair the difference is verified empty where it would matter — `git diff --name-only
    f7f6a87..5bf9b72` is seven files, none under `scmd/`, `configs/` or `config/` — and that is
    exactly why it is worth pinning: a control that happens to be satisfied is indistinguishable
    from one that does not exist until someone checks.
    """
    import subprocess
    a, b = RUNS["s17-pilot40m-scmd"]["git_sha"], RUNS["s17-pilot40m-ar"]["git_sha"]
    assert a != b
    out = subprocess.run(["git", "diff", "--name-only", f"{a}..{b}"], cwd=REPO,
                         capture_output=True, text=True, check=False)
    if out.returncode != 0:                                 # a shallow clone without both commits
        import pytest
        pytest.skip("both arm commits are not in this clone")
    touched = [p for p in out.stdout.split() if p.startswith(("scmd/", "configs/", "config/"))]
    assert not touched, (
        f"the arms' commits differ under code or config: {touched}. The paired comparison is "
        "between two different programs and the S17 report must say so.")
