"""Resume, per-draw seeding, and the one verdict the screen must refuse to emit.

WHY A 1.7-HOUR GPU JOB NEEDED THIS AT ALL. `screen_one` accumulated every row in a list and `main`
wrote the file once, with truncation, after the variant completed. A 256-draw variant killed at draw
200 lost all two hundred. node1 took `Xid 79` through a 32.6-hour training run on 2026-08-07 and the
checkpoint cadence is the only reason that cost 11 minutes instead of a day; a sampling pass with no
incremental write is the same exposure with none of the mitigation.

WHY PER-DRAW SEEDING IS REQUIRED BY RESUME AND NOT MERELY ADVISED. Under one stream the generator is
seeded once per variant, so draw *d*'s tokens are a function of how many draws preceded it IN THAT
PROCESS. Resuming at draw 200 continues a stream that never reached 200: the rows would carry
indices 200..255 and tokens drawn from stream positions 0..55. Nothing downstream could detect it —
the file would have the right length, the right keys and plausible content. So the combination is
refused at the CLI rather than warned about.

WHY IT IS OFF BY DEFAULT. Two campaigns are already committed (`scmd_sampler_screen.json` at n = 8,
`scmd_passk64.json` at n = 64) and both were drawn under one stream per variant. A new default would
mean neither reproduces, which is a reproducibility regression traded for a convenience. Inert-first
is the same discipline that made the `torch.compile` port readable: it landed inert one commit
before anything turned it on, so the port provably changed nothing.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
SRC = (REPO / "tools" / "measure" / "sampler_screen.py").read_text(encoding="utf-8")
PREREG = json.loads(
    (REPO / "tests" / "fixtures" / "sampler_screen_prereg.json").read_text(encoding="utf-8"))
PREFLIGHT = json.loads(
    (REPO / "tests" / "fixtures" / "sampler_screen_resume.json").read_text(encoding="utf-8"))


def _promotion_module():
    """Load the driver without executing `main`, so `_promotion` can be exercised directly."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "_sampler_screen", REPO / "tools" / "measure" / "sampler_screen.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_resume_without_per_draw_seed_is_refused_by_the_cli():
    """The refusal must fire before any model is loaded, so it costs nothing to hit."""
    proc = subprocess.run(
        [sys.executable, str(REPO / "tools" / "measure" / "sampler_screen.py"),
         "--run", "x", "--config", "x", "--out-dir", "/dev/null", "--resume"],
        capture_output=True, text=True, cwd=REPO)
    assert proc.returncode != 0
    assert "--resume requires --per-draw-seed" in proc.stderr + proc.stdout


def test_per_draw_seeding_is_off_by_default_so_committed_campaigns_still_reproduce():
    """A default change here would silently invalidate two committed fixtures."""
    assert 'ap.add_argument("--per-draw-seed", action="store_true"' in SRC
    assert 'ap.add_argument("--resume", action="store_true"' in SRC
    # `store_true` defaults to False; asserted on the source because there is no config object here
    assert "per_draw_seed: bool = False" in SRC


def test_the_seeding_rule_is_a_named_constant_and_not_a_literal_in_a_call():
    """A seeding rule buried as a magic number cannot be quoted in a report."""
    assert "PER_DRAW_SEED_STRIDE: int = 1_000_003" in SRC
    assert "gen.manual_seed(int(seed) * PER_DRAW_SEED_STRIDE + draw)" in SRC


def test_the_sink_flushes_once_per_draw_so_a_kill_costs_at_most_one_draw():
    """Per-candidate flushing would be 12,800 fsyncs; per-variant is the bug. Per draw is the trade."""
    assert "sink(None)                          # end of draw: flush" in SRC
    assert "_fh.flush()" in SRC


def test_an_incomplete_draw_is_discarded_rather_than_resumed_inside():
    """The supervisor kills on timeout, so the last draw on disk is routinely partial.

    Keeping it would make the resumed run redraw that index in full and append a SECOND copy of the
    targets already written. `score_passk` deduplicates those silently — they are identical under
    per-draw seeding, so not even a verdict conflict fires — while `summarise` counts them twice and
    every denominator quietly inflates. The file is rewritten to whole draws only, which is the one
    state both readers agree about.
    """
    assert "complete = {d for d, rs in by_draw.items() if len(rs) == len(rows)}" in SRC
    assert "discarding" in SRC and "incomplete draw" in SRC
    assert "jl.write_text(" in SRC, "the partial draw is dropped in memory but left on disk"


def test_a_fresh_run_truncates_and_a_resumed_run_appends():
    """Sharing one open mode would silently concatenate two campaigns into one file."""
    assert 'jl.open("a" if args.resume else "w", encoding="utf-8")' in SRC


def test_the_thresholds_come_from_the_pre_registration_and_are_not_typed_into_the_driver():
    """A copy of a threshold is a copy that can disagree with the protocol without saying so."""
    assert "sampler_screen_prereg.json" in SRC
    assert "0.9 * base[" not in SRC, "the amended floor is still hardcoded somewhere"
    assert "0.5 * base[" not in SRC


def test_the_shortlist_verdict_is_withheld_at_a_draw_count_the_protocol_never_named():
    """`distinct_frac` is not scale-invariant, so its ratio floor does not transfer across n.

    Exercised against a synthetic summary rather than asserted on the source, because the behaviour
    that matters is the emitted row: `shortlisted: null` plus a stated reason, not the absence of a
    key — an absent key reads as "not computed" and a null with a reason reads as "not applicable".
    """
    mod = _promotion_module()
    at = int(PREREG["stage1_promotion"]["distinct_frac_thresholds_apply_at_draws"])

    def summary(draws: int) -> dict:
        return {"draws": draws, "variants": {
            "baseline": {"dead_frac": 0.5, "distinct_frac": 0.8},
            "V": {"dead_frac": 0.1, "distinct_frac": 0.6}}}

    ok = summary(at)
    mod._promotion(ok)
    assert ok["promotion_thresholds"]["verdict_emitted"] is True
    assert ok["variants"]["V"]["promotion"]["shortlisted"] is True      # 0.2x dead, 0.75x distinct

    off = summary(at * 32)
    mod._promotion(off)
    assert off["promotion_thresholds"]["verdict_emitted"] is False
    p = off["variants"]["V"]["promotion"]
    assert p["shortlisted"] is None
    assert "not scale-invariant" in p["no_verdict_because"]
    # the ratios are still reported — withholding a verdict is not withholding the measurement
    assert p["dead_frac_ratio"] == 0.2
    assert p["distinct_frac_ratio"] == 0.75


def test_the_port_was_measured_inert_before_anything_turned_a_switch_on():
    """PRE-FLIGHT 1, node1. Default flags reproduce the committed program byte for byte.

    Asserted on a real run rather than argued from the diff, because "these branches are guarded
    off" is exactly the claim the compile/flex port also made — and the reason that port landed inert
    one commit early is that a measurement pass which cannot see a switch can never pin it.
    """
    inert = PREFLIGHT["inertness"]
    assert inert["candidate_jsonl_byte_identical"] is True
    assert len(inert["files_compared"]) == 2


def test_a_split_run_with_resume_reproduces_one_fresh_run():
    """PRE-FLIGHT 2, node1. 4 + 4 draws resumed equals 8 draws fresh, row for row.

    The intermediate 4-draw summary deliberately does NOT match (dead 0.1250 against the fresh
    0.0938) — it describes half the draws and would be alarming if it agreed. Only the completed
    resumed run matches, which is what distinguishes a working resume from a no-op one.
    """
    r = PREFLIGHT["resume_equivalence"]
    assert r["rows_identical"] is True
    assert r["rows_fresh"] == r["rows_resumed"] == 32
    assert sum(r["split_draws"]) == r["fresh_draws"]


def test_the_amended_floor_is_what_the_driver_now_applies():
    """0.75x distinct would have FAILED the original 0.90 floor and passes the amended 0.70 one.

    This is the amendment having an effect, pinned where it can be seen. If the fixture were reverted
    the case above would flip, which is the point of reading the threshold from it.
    """
    mod = _promotion_module()
    at = int(PREREG["stage1_promotion"]["distinct_frac_thresholds_apply_at_draws"])
    s = {"draws": at, "variants": {"baseline": {"dead_frac": 0.5, "distinct_frac": 0.8},
                                   "V": {"dead_frac": 0.1, "distinct_frac": 0.6}}}
    mod._promotion(s)
    assert s["variants"]["V"]["promotion"]["clears_distinct"] is True
    assert 0.6 / 0.8 < PREREG["stage1_promotion"]["distinct_frac_min_ratio_original"]


def test_a_partial_draw_is_dropped_and_the_resumed_file_carries_no_duplicates():
    """PRE-FLIGHT 3, node1. Two rows of a half-written draw injected, then resumed.

    Measured rather than argued, because the failure it guards against is invisible in every
    aggregate: duplicated rows have the right keys, the right content and the right count per
    target, and only the denominators move.
    """
    r = PREFLIGHT["partial_draw_recovery"]
    assert r["discarded_rows"] == 2 and r["discarded_draws"] == 1
    assert r["duplicate_decl_draw_rows"] == 0
    assert r["rows_after_resume_to_8_draws"] == 32
    assert r["draws_present"] == list(range(8))
    fresh = PREFLIGHT["resume_equivalence"]["resumed_summary_matches_fresh"]
    assert r["summary_matches_the_fresh_run"] == fresh, (
        "recovering from a partial draw landed somewhere other than the fresh run")
