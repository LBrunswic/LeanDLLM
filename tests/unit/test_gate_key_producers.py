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
    #   [S40] CLOSED the same day it was opened, 2026-09-11, and the entries are DELETED rather
    #         than commented out because this list's whole discipline is that closing one cannot
    #         be silent. They were here for a few hours with the admission that [S40] was "not a
    #         stage that has not run yet; a measured stage with no emitter, the narrower and more
    #         embarrassing half of WR-79". `scmd/report/s40.py` + `scmd.report.cli s40-gate` is
    #         the producer, and the two keys are satisfiable by it.
    #   [S41] — its seven rows gained `tools/measure/v5_flt_audit.py` on 2026-09-20. Was: SEVEN —
    #         the FLT build, content audit and subtractive-ambient instrument. The build is
    #         IN FLIGHT as this lands (`Theorems` started 2026-09-11T11:34:34Z) and the audit
    #         instruments do not exist; `flt.subtractive_modules` and `flt.p2m_prefix_parse_frac`
    #         are two of the four the phase's own gates.md names as "instruments that do not exist
    #         yet", which is why the blocks were landed before them rather than after. OWNER: the
    #         S41 emitter, due with the FLT build's report.
    #   [S42] — every row gained a producer on 2026-09-20 (`scmd/report/s42.py` + the two
    #         tools/measure/v5_*.py instruments). Was: FIVE — extraction over the v5 population. Note that `extract.near_dup`
    #         and `extract.leakage` are ABSENT from this list: they clear on S21's existing
    #         producers, which is the scanner working as designed and is the reason the five below
    #         are worth naming. The two resolver rows are the caveats §3 control, split in two
    #         because 76.4% of Sol files `import Mathlib` and cannot disagree with a resolver.
    #         OWNER: the S42 extraction pass.
    #   [S43] — its two specification rows gained producers on 2026-09-20 (`_freeze_spec_rows`,
    #         emitted only by a build run with `--temporal-rule per_source`). Was: TWO — `shard.n_examples`,
    #         `shard.corpus_id`, `shard.ambient_version` and `shard.source_count` all clear on
    #         S21's producers; these two do not exist because no corpus has ever had a per-source
    #         temporal cut or a per-source eval pin. That is the deferred work P10 named and P16
    #         takes, so the absence here is the phase's largest piece of new machinery showing up
    #         in the one place that counts it. OWNER: the S43 freeze.
    #         CORRECTED 2026-09-21: "`shard.ambient_version` ... clear[s] on S21's producers" WAS
    #         FALSE, and this list said so for nine days while the scanner agreed with it. Before
    #         `scmd/report/s43.py` existed the string `shard.ambient_version` occurred in
    #         `config/gates.toml` and nowhere else in the tree — no producer, no test, no emitter.
    #         It cleared on RULE 2, the loose suffix match, because the bare token `ambient_version`
    #         appears in `scmd/common/ids.py`, `scmd/data/build.py` and `scmd/train/cli.py`, none of
    #         which emits a measurement row. `gate_key_producers.py` names that looseness itself
    #         ("a suffix that happens to be a literal somewhere unrelated clears the key"), so this
    #         is WR-79's shape surviving the guard written for WR-79 — and the guard that would have
    #         caught it is the PER-STAGE one, `test_report_s43.py::
    #         test_every_required_measurement_key_can_be_emitted`, which reads the real gates.toml
    #         and asserts this module emits every key the stage declares. The key now has a real
    #         producer (`cmd_s43_gate`, computed at the call site), so the entry is true as of the
    #         commit that writes this; it is corrected rather than deleted because the MECHANISM —
    #         a required row clearing on an unrelated literal — is live for every other key here.
    #   [S43d] — added 2026-09-30 with the block, and every one is the same case: a
    #         pre-registration that must precede the corpus it gates (plan D-0, before the v5d
    #         database exists), so it lands before its instruments rather than after them. The
    #         database rows are read off the released scmdb/4 database by the vendored scmd-bench
    #         reader (plan D-2); the view rows are the view builder's (D-1, D-3). OWNER: corpus_v5d
    #         Part D. Each entry is deleted in the commit that makes it satisfiable. THIRTY-TWO are
    #         listed: `v5d.unk_rows` already clears, on the loose suffix rule, because v5c's emitter
    #         writes `unk_rows`. That is the looseness the [S43] correction above names, not a
    #         producer; its real producer is the view build (D-3).
    #         The TWELVE DATABASE rows (`v5d.database_id`, `v5d.db_*`) are DELETED 2026-10-01: the
    #         emitter `scmd/report/s43d.py` reads them off `tools/corpus/v5d_db_audit.py`, which
    #         measures a release through the vendored reader. Twenty view rows remain, owned by D-1/D-3.
    #         TEN of those are DELETED 2026-10-01 in turn: `scmd/data/view/audit.py` re-derives a built
    #         view from its database (view_id, the accounting identity, depth-1 in BASE, pointers
    #         against reference spans, reference-token violations, comment rows, unassemblable rows,
    #         gold slots against the universe, the tokenizer's fit certificate, role composition).
    #         `v5d.surface_probe_auc_max` follows (`scmd/data/view/probes.py`), then the audit's five
    #         duplicate and report-only rows, then the three split rows once ruling A4 was taken
    #         (2026-10-01; `scmd/data/view/splits.py`). The last, `gold_render_oracle_frac`, the Lean
    #         oracle, is DELETED the same day: `scmd/data/view/oracle.py` decodes the pinned pairs from
    #         a view and `scmd/lean/v5d_oracle.py` has scmd-bench's `scmdb rowcheck` check them.
    # ── corpus v5e, added 2026-10-04 with [S43e] and [S43f], both signed before their measurement ──
    #   [S43e] TWENTY-SEVEN — the view's rows. OWNER: the v5e view builder (`scmd/data/view/*2.py`,
    #         branch corpus/v5e-view2, not yet merged here), whose audit, probes, splits and
    #         kernel-mode oracle are being written against the Phase B release now. The database
    #         rows `v5e.database_id` and `v5e.db_verify_ok`, the hygiene rows `v5e.view_comment_rows`
    #         and `v5e.unk_rows`, and the cst2k rows already clear: on the v5d emitters' literals (the
    #         looseness the [S43] correction names) and on `tools/measure/cst2k_release.py`. Each entry
    #         closes, and is deleted, in the commit that lands its producer.
    #         TWENTY-THREE CLOSED 2026-10-05, when corpus/v5e (this block) was merged into
    #         corpus/v5e-view2: the view's audit, probes and splits (`scmd/data/view/audit2.py`,
    #         `probes2.py`, `splits2.py`) already produce them, so their entries are DELETED in the
    #         merge commit. The last FOUR (the three per-arm Article 14 keys, which the audit writes
    #         through an f-string the scan cannot read, and `shown_definitions_without_lemmas`, the
    #         signed correction's) CLOSED the same day: `scmd/report/s43e.py` + `scmd.report.cli
    #         s43e-gate` emit every [S43e] key by its literal name, and their entries are DELETED.
    #         ONE REOPENED 2026-10-05 by the amendment that counts unencodable lemmas apart:
    #         `v5e.shown_definitions_unencodable_lemmas`. OWNER: the view builder's rebuild after the
    #         rulings (corpus/v5e-view2); deleted in the commit that emits it. CLOSED the same day:
    #         `scmd/report/s43e.py` emits it (corpus/v5e-view2 d81bf3a); the entry is DELETED.
    #   [S43f] SEVENTEEN — the pilot's campaign rows. OWNER: the v5e eval harness (draws,
    #         kernel-mode verification, floor, scoring; NOT YET BUILT as this lands) and the launch's
    #         run records. The stage has not run; this is the pre-spend moment the list exists for.
    #         THIRTEEN are DELETED 2026-10-04 (corpus/v5e-eval): `scmd/eval/v5e_score.py`'s
    #         `s43f_measurements`, through `python -m scmd.eval.cli v5e-score`, emits every `eval.*`
    #         row but the two below the list cannot see (`eval.s43f_r9_in_band.*`, the launch's R9 at
    #         construction, and `eval.s43f_deps_removed_ratio.*`, which needs a `deps_removed`
    #         ablation on a v5e view — `V5eSource` refuses every ablation today). Both clear on the
    #         over-broad template `eval.{rv.run.run_id}.{name}` in `scmd/report/render.py`, which
    #         is no producer: the looseness the [S43] correction names. `eval.s43f_pass128` is
    #         emitted only when every headline target carries more than 128 draws; at the signed
    #         `draws_per_target = 64` it cannot be (`pass_at_k` refuses n <= k). The four `train.*`
    #         rows are the launch's run records.
    ("S43f", "train.s43f_days_per_run"),
    ("S43f", "train.s43f_nelbo_final"),
    ("S43f", "train.s43f_placement"),
    ("S43f", "train.s43f_unanchored_rate"),
    #   [S43h] THREE — the same three run-record rows as [S43f]'s, for the [S43h] arms (signed
    #         2026-10-13 for arms 1-2). Every eval.s43h_* row is produced through the v5e scorer's
    #         stage rename (`v5e_cli.stage_keys`, the scan's fourth rule); the run records have no
    #         emitter for either stage, and the owner is the same: the launch's run records.
    ("S43h", "train.s43h_days_per_run"),
    ("S43h", "train.s43h_nelbo_final"),
    ("S43h", "train.s43h_placement"),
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
