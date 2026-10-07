"""`[S43]`'s rows — the corpus_v5 freeze: the two specifications it must not default, and the
shard-level guarantees re-keyed from the build that produced them.

Every row here is READ from a producer's artifact and re-keyed with its provenance; nothing is
computed from prose. Absent producers DROP their rows so the stage renders INCOMPLETE naming the
key, never green on a default.

  shard.n_examples        the shard build (report-only — `[S43]` pins no size, deliberately)
  shard.corpus_id         the shard build (report-only — it is an identity, not a target)
  shard.ambient_version   `ambient_version_of` at the CALL SITE, judged against `ambient_version`
  shard.source_count      the shard build, judged under `source_accounting`
  shard.temporal_cut      the shard build, judged against `temporal_cut_rule` + the band
  shard.eval_source_pin   the shard build, judged against `eval_source_pin_rule` + the two pins

THE ONE RULE THAT SHAPES THIS MODULE: IT RE-KEYS, IT DOES NOT PASS THROUGH.
──────────────────────────────────────────────────────────────────────────
`compute_status` fails a stage on ANY row whose verdict is `fail`, not only on its required ones.
The shard build judges corpus_v5 under **`[S21]`**'s thresholds — `--stage` accepts only
`S6`/`S8b`/`S21`, and a four-source corpus derives `S21` — so merging its `measurements.json`
wholesale would make this stage RED on rows `[S43]` never pre-registered, which is importing
another stage's gate. Two of those rows do fail on v5 (`near_dup_frac` 0.269114 and
`cross_library_dup_frac` 0.02603 against 0.005), and they are carried here as REPORT-ONLY
companions that state their `[S21]` verdict in the row's target string. The RED stays where it was
pre-registered: in the build's own `[S21]` judgement, recorded in the shard and routed through
`reports/gaps/S43.json`.

WHAT THE COMPANIONS ARE FOR. A freeze report that omitted them would be a report of a corpus whose
two failing measurements are invisible in it. Carrying them unjudged is the honest middle: the
number travels with the freeze, and the verdict travels with the gate that owns it.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

S43_DIR = "s43_v1"

#: Rows the build measured under `[S21]` that a freeze report should carry anyway. Each travels
#: with its own `[S21]` verdict in the target string and NO verdict of its own — see the module
#: docstring. `near_dup_frac` and `cross_library_dup_frac` are the two that fail on v5.
COMPANIONS: tuple[str, ...] = (
    "shard.sufficiency_frac", "shard.leakage_count", "shard.novel_premise_violations",
    "shard.emitted_sorry_count", "shard.near_dup_frac", "shard.cross_library_dup_frac",
    "shard.cross_library_dup_count", "shard.yield_vs_v2", "shard.forced_holdout",
    "shard.holdout_file_count", "shard.zero_gold_frac", "shard.unpointed_gold_frac",
)


def _row(key: str, measured: Any, target: Any, tol: Any, source: str,
         ok: bool | None = None) -> dict[str, Any]:
    """The row shape every stage pass produces. `ok=None` is a report-only row, never a silent pass."""
    return {"key": key, "measured": measured, "target": target, "tol": tol, "source": source,
            "verdict": "pass" if (ok is None or ok) else "fail"}


def _by_key(path: str | Path | None) -> dict[str, dict[str, Any]]:
    """`{key: row}` from a producer's JSON — either `{"measurements": [...]}` or a bare list."""
    if not path:
        return {}
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = doc["measurements"] if isinstance(doc, dict) else doc
    return {r["key"]: r for r in rows}


def _temporal_ok(measured: Any, gate: Mapping[str, Any]) -> tuple[bool, str]:
    """`[S43]`'s specification 1, evaluated rather than restated.

    The rule is per-source with an arbiter band, and a source whose own held fraction cannot be
    placed inside the band is DECLARED UNAVAILABLE and reported as such — that is an honest
    measurement, and the block says so explicitly, so `unavailable` must not read as a failure
    when `temporal_cut_unavailable_is_reportable` is set.
    """
    want_rule = str(gate["temporal_cut_rule"])
    lo, hi = float(gate["temporal_cut_holdout_frac_lo"]), float(gate["temporal_cut_holdout_frac_hi"])
    reportable = bool(gate.get("temporal_cut_unavailable_is_reportable", False))
    target = f"rule {want_rule!r}, each source's held fraction in [{lo}, {hi}] or declared unavailable"
    if not isinstance(measured, Mapping):
        return False, target
    if str(measured.get("rule", "")) != want_rule:
        return False, target
    per = measured.get("per_source") or {}
    if not per:
        return False, target
    for state in per.values():
        # The emitted vocabulary is two bare strings: `cut` (the source was placed inside the band)
        # and `unavailable` (it could not be, and says so rather than silently widening to a global
        # cut). Anything else is a state this rule does not name, and is refused rather than
        # assumed benign.
        if state == "cut":
            continue
        if state == "unavailable" and reportable:
            continue
        return False, target
    # The corpus-wide held fraction is deliberately NOT checked against the band: the band is a
    # PER-SOURCE arbiter, and a corpus whose sources are mostly `unavailable` sits below it for
    # that reason alone. Checking it here would fail v5 for doing exactly what the rule prescribes.
    return True, target


def _eval_pin_ok(measured: Any, gate: Mapping[str, Any]) -> tuple[bool, str | dict[str, Any]]:
    """`[S43]`'s specification 2, evaluated AS WRITTEN — including where that disagrees with the
    build.

    The rule names two literal revisions: mathlib keeps `fabf563a` "so every prior mathlib figure
    stays comparable", FLT verifies at `db584cd6`. The build instead emits each source's OWN `rev`,
    which for v5 is mathlib `db584cd6` and FLT `aa2d8b34`. So the row as pre-registered does not
    hold, and this returns the disagreement per source rather than a bare False, because WHICH
    limb disagrees is the whole content of the finding.

    It is not this module's place to decide which side is wrong, and there is a real argument that
    the rule is: corpus_v5 EXTRACTS mathlib at `db584cd6`, so pinning its mathlib targets to
    `fabf563a` would verify against an environment that need not contain them — the exact failure
    the block's own next sentence refuses in the other direction. That belongs in the ledger.
    """
    want_rule = str(gate["eval_source_pin_rule"])
    ml, flt = str(gate["eval_source_pin_mathlib"]), str(gate["eval_source_pin_flt"])
    target = (f"rule {want_rule!r}, mathlib {ml[:8]}, every other source {flt[:8]}, "
              "every source pinned")
    if not isinstance(measured, Mapping):
        return False, target
    if str(measured.get("rule", "")) != want_rule:
        return False, target
    pins = measured.get("pins") or {}
    if not pins:
        return False, target
    disagree = {name: {"pinned": str(rev)[:8], "rule_wants": (ml if name == "mathlib" else flt)[:8]}
                for name, rev in pins.items()
                if str(rev) != (ml if name == "mathlib" else flt)}
    if disagree:
        return False, {"target": target, "disagrees": disagree}
    return True, target


def s43_measurements(detail: Mapping[str, Any], gate: Mapping[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    host = detail.get("host", "?")
    sh = detail.get("shard") or {}
    src_sh = f"the shard build's measurements ({detail.get('shard_path', '?')}) [m] {host}"

    # ── the two identity rows. `[S43]` pins neither, and says so: "NOTHING PINS
    # `shard.n_examples`, DELIBERATELY — corpus_v5's size is the measurement, not the target."
    if "shard.n_examples" in sh:
        rows.append(_row("shard.n_examples", sh["shard.n_examples"]["measured"],
                         "report-only ([S43] pins no size, deliberately)", "count", src_sh))
    if "shard.corpus_id" in sh:
        rows.append(_row("shard.corpus_id", sh["shard.corpus_id"]["measured"],
                         "report-only (an identity, not a target)", "sha16", src_sh))

    # ── the ambient version, COMPUTED AT THE CALL SITE. `[S43]`'s stop clause refuses a value
    # "obtained by editing the AMBIENT_V1 constant rather than computed at the call site", so the
    # producer is `ambient_version_of(cfg.lean.premise_prefixes)` — the same expression the build
    # folds into `corpus_id` — and never a literal. It returns 1 or 2 and structurally cannot
    # return 3, which is `ambient_version_required_decision`'s open question, not a typo here.
    if "ambient_version" in detail:
        v = int(detail["ambient_version"])
        want = int(gate["ambient_version"])
        dec = str(gate.get("ambient_version_required_decision", ""))
        tgt = f"== {want}"
        if dec:
            tgt += f" (decision {dec}; the producer returns 1|2 and cannot return {want})"
        rows.append(_row("shard.ambient_version", v, tgt, "exact",
                         f"ambient_version_of(premise_prefixes) at the call site [m] {host}",
                         v == want))

    # ── source accounting: [S21]'s row on the v5 population, so a corpus built from the subset
    # that happens to work cannot go green with nothing red (WR-103's shape).
    if "shard.source_count" in sh:
        r = sh["shard.source_count"]
        ok = r.get("verdict") != "fail" if bool(gate.get("source_accounting")) else None
        rows.append(_row("shard.source_count", r["measured"],
                         "n_sources + |exclusions| == the declared count"
                         if bool(gate.get("source_accounting")) else "report-only",
                         r.get("tol", "count"), src_sh, ok))

    # ── the two specifications. Evaluated here rather than restated, because a rule written into
    # a gate and never evaluated is the shape `test_every_stop_condition_names_a_live_instrument`
    # exists to refuse.
    if "shard.temporal_cut" in sh:
        m = sh["shard.temporal_cut"]["measured"]
        ok, tgt = _temporal_ok(m, gate)
        rows.append(_row("shard.temporal_cut", m, tgt, "spec", src_sh, ok))
    if "shard.eval_source_pin" in sh:
        m = sh["shard.eval_source_pin"]["measured"]
        ok, tgt = _eval_pin_ok(m, gate)
        rows.append(_row("shard.eval_source_pin", m, tgt, "spec", src_sh, ok))

    # ── the frozen eval populations. NO `shard.frozen_eval_population_leak` ROW IS INVENTED HERE.
    # The build emits `{n_requested, n_present, n_absent, moved_per_split}` and no leak count, and
    # a row computed as `m.get("n_leaked", 0)` would read 0 on every corpus forever — a measurement
    # that cannot fail, which is the false green this project refuses. `shard.forced_holdout`
    # travels as a companion carrying the build's own verdict instead.

    # ── the companions. No verdict of their own; each carries [S21]'s in its target string.
    for key in COMPANIONS:
        if key not in sh:
            continue
        r = sh[key]
        v21 = r.get("verdict", "?")
        tgt = r.get("target", "—")
        rows.append(_row(key, r["measured"],
                         f"report-only here; [S21] judged it {v21} against {tgt}",
                         r.get("tol", "—"), src_sh))
    return rows
