"""A `required_measurements` key that nothing can produce must be a RED test, not a surprise.

WHAT THIS REPLACES. `test_every_gate_with_required_measurements_is_satisfiable` in
`tests/unit/test_harness_report.py` has the right name and asserts that a key contains a dot. It is
the guard WR-79's *Close by* asked for, and it cannot fail for the reason it exists — which is how
`[S31]` came to pre-register three 100-epoch arms whose stated DECISION RULE
(`eval.pointer_mrr_delta_*`) is computed nowhere (WR-121). That test is left alone; this is the half
that bites.

THE SHAPE, AND WHY IT IS AN ALLOW-LIST RATHER THAN A ZERO. Twelve keys are unsatisfiable at HEAD.
Asserting zero would be asserting a repair this test is not entitled to make: three of the twelve
belong to stages that have not run, and fixing them means writing producers or moving
pre-registered rows, both of which are decisions with owners. Asserting the exact SET instead means:

  * a new unsatisfiable key — including any `[S32]` adds — turns the suite red immediately;
  * closing one of the twelve ALSO turns it red, which forces the ledger to move in the same commit
    (the `xfail(strict=True)` discipline, applied to a list);
  * and the twelve are named here, with an owner, instead of being invisible.
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from tools.measure.gate_key_producers import scan  # noqa: E402

#: KNOWN UNSATISFIABLE at HEAD, each with why it is here rather than fixed. Sorted, and compared as
#: a set so the failure message names exactly what moved.
#:
#:   [S31] nine — WR-121. `eval.pointer_mrr_delta_*` is the stanza's own stated decision rule for
#:         whether the WL channel transfers, and `tools/measure/pointer_mrr.py:8` says in as many
#:         words that it produces one arm's number and not the delta. `run.epochs_per_day_*` and
#:         `run.peak_vram_gb_*` are the per-arm throughput rows. The stage has not run; the owner is
#:         the S30/S31 campaign, and this is exactly the pre-spend moment to notice.
#:   [S25] two — the `p_tac` smoke arms are in flight and their emitter lands with the S25 report.
#:   [S7c] one — `slot_closure.gold_witness_frac` predates the current emitter; S7c is not on
#:         `SCOREBOARD.md`.
KNOWN_UNSATISFIABLE: frozenset[tuple[str, str]] = frozenset({
    ("S25", "train.p_tac_loss_final"),
    ("S25", "train.p_tac_step_ms_frac"),
    # WR-121 CLOSED 2026-08-25: `tools/measure/pointer_mrr_delta.py` computes the paired
    # bootstrap and `scmd.report.cli s33-gate` emits `eval.pointer_mrr_delta_*`, so [S31]'s three
    # arm rows and [S33]'s two are satisfiable by the same producer. The entries are DELETED
    # rather than commented out, because this list's whole discipline is that closing one cannot
    # be silent.
    ("S31", "run.epochs_per_day_combo"),
    ("S31", "run.epochs_per_day_gnn"),
    ("S31", "run.epochs_per_day_tele"),
    ("S31", "run.peak_vram_gb_combo"),
    ("S31", "run.peak_vram_gb_gnn"),
    ("S31", "run.peak_vram_gb_tele"),
    ("S7c", "slot_closure.gold_witness_frac"),
    # ── P16 / corpus_v5, added 2026-09-11 with the four blocks ─────────────────────────────────
    # SIXTEEN, and they are NOT all the same case. The list's discipline is that an entry names an
    # owner and a reason, so the two groups are separated rather than pooled.
    #
    #   [S40] TWO, AND THIS GROUP IS THE UNCOMFORTABLE ONE. The stage has RUN — mathlib built at
    #         v4.33.1, the REPL built and probed, the v4.31 world checked unmoved
    #         (doc/corpus-v5-buildcost-2026-09-11.md) — and it still cannot EMIT, because "reports
    #         are generated, never written" and no `s40-gate` exists. So these two are not "a
    #         stage that has not run yet"; they are a measured stage with no emitter, which is the
    #         narrower and more embarrassing half of WR-79. OWNER: the next P16 commit, and the
    #         work is a `scmd.report.cli s40-gate` reading the olean count off the filesystem and
    #         probing the REPL, in the shape `s27-gate` already has. Until it exists [S40] is
    #         INCOMPLETE by computation, which is the correct status and not a workaround.
    ("S40", "toolchain.v5_mathlib_oleans"),
    ("S40", "toolchain.v5_repl_builds"),
    #   [S41] SEVEN — the FLT build, content audit and subtractive-ambient instrument. The build is
    #         IN FLIGHT as this lands (`Theorems` started 2026-09-11T11:34:34Z) and the audit
    #         instruments do not exist; `flt.subtractive_modules` and `flt.p2m_prefix_parse_frac`
    #         are two of the four the phase's own gates.md names as "instruments that do not exist
    #         yet", which is why the blocks were landed before them rather than after. OWNER: the
    #         S41 emitter, due with the FLT build's report.
    ("S41", "flt.build_peak_rss_gb"),
    ("S41", "flt.emitted_sorry_count"),
    ("S41", "flt.local_lemma_count"),
    ("S41", "flt.modules_built"),
    ("S41", "flt.p2m_prefix_parse_frac"),
    ("S41", "flt.sol_targets"),
    ("S41", "flt.subtractive_modules"),
    #   [S42] FIVE — extraction over the v5 population. Nothing has run. Note that `extract.near_dup`
    #         and `extract.leakage` are ABSENT from this list: they clear on S21's existing
    #         producers, which is the scanner working as designed and is the reason the five below
    #         are worth naming. The two resolver rows are the caveats §3 control, split in two
    #         because 76.4% of Sol files `import Mathlib` and cannot disagree with a resolver.
    #         OWNER: the S42 extraction pass.
    ("S42", "extract.cross_revision_dup_frac"),
    ("S42", "extract.k64_coverage"),
    ("S42", "extract.resolver_vs_flt_imports_subset_frac"),
    ("S42", "extract.resolver_vs_imports_agree_frac"),
    ("S42", "extract.sufficiency"),
    #   [S43] TWO — the freeze's two specifications with no default. `shard.n_examples`,
    #         `shard.corpus_id`, `shard.ambient_version` and `shard.source_count` all clear on
    #         S21's producers; these two do not exist because no corpus has ever had a per-source
    #         temporal cut or a per-source eval pin. That is the deferred work P10 named and P16
    #         takes, so the absence here is the phase's largest piece of new machinery showing up
    #         in the one place that counts it. OWNER: the S43 freeze.
    ("S43", "shard.eval_source_pin"),
    ("S43", "shard.temporal_cut"),
})


def test_no_gate_declares_a_measurement_no_producer_can_emit():
    got = scan(REPO)
    live = {(r["stage"], r["key"]) for r in got["unsatisfiable"]}
    new = sorted(live - KNOWN_UNSATISFIABLE)
    fixed = sorted(KNOWN_UNSATISFIABLE - live)
    assert not new, (
        "these `required_measurements` keys have NO producer under any of the three rules "
        f"(full literal, suffix literal, f-string template): {new}. A gate demanding a measurement "
        "nothing computes makes its stage permanently INCOMPLETE — WR-79's shape, and WR-121's. "
        "Write the producer, or remove the row in a commit that says why.")
    assert not fixed, (
        f"these keys gained a producer: {fixed}. That is good — update KNOWN_UNSATISFIABLE and the "
        "gap ledger in THIS commit. The list is asserted exactly so closing an entry cannot be "
        "silent, which is the `xfail(strict=True)` discipline applied to a list.")


def test_the_scanner_is_generous_in_the_direction_that_makes_a_positive_finding_strong():
    """The asymmetry the tool's docstring claims, asserted rather than described.

    Every one of the three rules must be doing work — if `template` matched nothing, the tool would
    report dozens of false positives and the allow-list above would be meaningless; if `literal`
    matched nothing, the scan is not reading the tree at all.
    """
    got = scan(REPO)
    hows = [r["how"] for r in got["rows"]]
    assert got["n_keys"] > 200, "the gate file should declare hundreds of keys"
    assert sum(h == "literal" for h in hows) > 100
    assert sum(h.startswith("template") for h in hows) > 10, \
        "f-string families must be recognised, or a literal grep is wrong about all of them"
    assert sum(h.startswith("suffix") for h in hows) > 0


def test_a_brace_template_expands_to_a_wildcard_and_not_to_a_literal_dot():
    """The escaping bug that made an earlier draft report 62 instead of 12.

    `re.escape` on the whole key leaves a backslash immediately before the substituted `.+`, so
    `run.smoke_steps_{side}` became `run\\.smoke_steps_\\.+` — "…steps_" then a LITERAL DOT. The
    pattern is built by splitting on the braces instead, and this is the regression test for it.
    """
    from tools.measure.gate_key_producers import _template_regex

    r = _template_regex("run.smoke_steps_{side}")
    assert r.match("run.smoke_steps_pilot")
    assert r.match("run.smoke_steps_main")
    assert not r.match("run.smoke_steps_")
    assert not r.match("runXsmoke_steps_pilot"), "the literal dot must stay a literal dot"
