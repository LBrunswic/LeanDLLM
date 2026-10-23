"""Every gap ledger is checked as a ledger, not as an appendix to a report. WR-74's lesson.

`reports/gaps/<stage>.json` is where a gap is RECORDED FIRST — a stage files its gaps while it is
being executed, and the report that embeds them is emitted afterwards, sometimes days afterwards and
sometimes (S17) not yet at all. Every existing check reaches a ledger the wrong way round:

  * `tools/scoreboard.py:747` compares `--gaps` against the ledger, but only during an emit;
  * `test_reports_gap_prose.py:111` iterates `REPORTS.glob("S*.json")` and looks up the ledger from
    the report's name, so a ledger whose stage has no report is never opened;
  * `test_data_assemble_measure.py` keys off `$data_root` artifact directories.

Consequence, measured: `reports/gaps/S17.json` — 10 entries, three of them the pre-registration the
R4 kill gate is read under — was **read by nothing**. A typo'd `test:` path, a reused id, a `state`
outside the four the renderer understands: all of it was prose until this file existed.

WHAT IS ASSERTED, and why each one is a defect that has actually happened somewhere in this repo:

  1. Shape — the five keys every entry has, and a repair field (`fix`/`closed_by`/`superseded_by`).
  2. Every `tests/…py::name` in a `test:` string RESOLVES, file and `def` both. A gap whose test was
     renamed is a gap nothing checks, which is the same failure one level up.
  3. `state` starts with one of the four phases the two consumers switch on
     (`scoreboard.py:509` does `startswith("closed")`; `test_data_assemble_measure.py:38` does
     `("open", "superseded")`). A fifth phase would be silently mis-bucketed by both.
  4. An id appears at most once WITHIN a ledger, and the ids shared BETWEEN ledgers are pinned —
     a gap legitimately reappears as a later stage moves it, but a REUSED id is a different bug and
     the pinned set is what separates them. (This test was written because `GAP-M7-006` was about to
     be issued a second time, to an unrelated finding, while S15 already held it.)
  5. A ledger whose stage has no committed report is ALLOWED BUT NAMED. That is the orphan case
     itself, and pinning the set means the next orphan is a red test rather than an invisible file.

NOT asserted, deliberately: severity consistency across ledgers. Four ids carry two values because
the project changed vocabulary mid-flight (`low/medium/high/blocker` -> `minor/major`), and the
early ones are frozen inside committed reports that `scoreboard.py verify` re-derives byte for byte.
Pinning the inconsistency records it; repairing it would mean re-emitting reports on node1's GPU.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
REPORTS = REPO / "reports"
LEDGERS = REPORTS / "gaps"

#: `tests/unit/test_x.py` or `tests/unit/test_x.py::test_name`. Deliberately narrow: a `test:` value
#: is free prose with `·` separators and parenthetical asides ("(node1, ~50 min)"), so splitting it
#: would produce garbage. Matching only what LOOKS like a path is what makes this check exact.
TEST_REF = re.compile(r"tests/[\w/]+\.py(?:::\w+)?")

#: The four `state` phases, and the reason there are exactly four: they are what the renderer and the
#: measurement-ledger check switch on. See the module docstring.
PHASES = ("open", "closed", "fix", "superseded")

#: Ids carried by more than one ledger, with the ledgers that carry them. A gap moving forward as a
#: later stage acts on it is normal; this is the pin that makes an id COLLISION distinguishable.
SHARED_IDS: dict[str, set[str]] = {
    "GAP-F2-001": {"S4", "S6"},
    "GAP-M2-001": {"S6", "S7b", "S8b"},
    "GAP-M2-002": {"S7", "S17"},
    "GAP-M2-003": {"S7", "S8", "S8b"},
    "GAP-M2-011": {"S8b", "S17"},
    "GAP-M2-005": {"S8", "S8b"},
    "GAP-M3-004": {"S9", "S16"},
    "GAP-M4-001": {"S5", "S8"},
    "GAP-M7-004": {"S15", "S17"},
    "GAP-M7-005": {"S15", "S17"},
    "GAP-RUNS-006": {"S16", "S17"},
    "GAP-RUNS-004": {"S16", "S17"},
    "GAP-M5-007": {"S12", "S25"},
}

#: Ledgers with no committed report. S17 is the R4 kill gate: its ledger carries the pre-registration
#: and its report cannot be emitted until both arms have run (and since the 2026-08-11 retirement,
#: never will be — the ledger stays as the record). S21 is mid-flight P10: GAP-M1-007 was filed at
#: S21c and the S21 report lands with the S21e freeze. Allowed, and named so both stay visible.
#:
#: THREE JOINED ON 2026-08-12, and all three are the same shape: a stage whose MEASUREMENT exists
#: and whose REPORT is blocked on something other than the measurement, which is exactly the window
#: in which a failing row would otherwise be recorded nowhere.
#:   · S18 — main-150M is RUNNING (started 17:00:02Z, ~3.96 days). GAP-RUNS-015 files the fired
#:     `peak_vram_gb_max` limb NOW rather than at emit, because the derivation defect behind it is
#:     clearest while the run is in front of us and because the emit is four days away.
#:   · S24 — the measurement is complete; the report needs `required_tiers = ["all"]`, and `gpu`
#:     and `gpu24` cannot execute while S18 holds `/data/scmd/locks/gpu0.lock`. GAP-RUNS-014.
#:   · S25 — mid-flight P13. Two lineages filed the SAME failing identity row on 2026-08-11/12
#:     without seeing each other: p13/masking's GAP-M2-017 (written as GAP-M2-016; renumbered at the
#:     2026-08-16 reconciliation because node1's unfetched lineage had taken that id for the lexical
#:     admission-bar gap) carries the control-comparison reading — input evolution, not the
#:     refactor — and node1's GAP-M2-015 the earlier attribution to the span pass, which node1's own
#:     WR-88 then refuted. Both stay, cross-referenced, and the S25 report lands with the p_tac
#:     smoke. Note that at the time node1's entry was written its checkout had NO `[S25]` block —
#:     the block was on the p13 branch — which is why that entry says the missing gate block is the
#:     thing to settle.
#:   * S27 JOINED 2026-08-17, and it joined RED: `ac08c4d` filed GAP-RUNS-017 and this constant did
#:     not move, so `test_a_ledger_whose_stage_has_no_report_is_allowed_but_named` had been failing
#:     at HEAD ever since — alongside the five-keys test, because that same entry described its
#:     repair inside `summary` and carried no `fix` FIELD. Both were repaired by a later session
#:     rather than by the one that filed the entry, which is the shape WR-113 filed: a commit
#:     claiming green against live `test_gap_ledgers` failures. The stage is a genuine orphan —
#:     `[S27]` emitted green on all 26 rows but no `reports/S27-*.json` is committed yet — so the
#:     membership is correct and only its lateness is the defect.
#:   * S27 LEFT 2026-08-21, and the sentence above is now history: `61beb5f` committed
#:     `reports/S27-runs-runs.json` green on all six required tiers, which is WR-115's citation
#:     becoming true. It left ONE COMMIT LATE and the reason is the mechanism S21's note below
#:     describes, seen from the other side. S27's own emit did NOT go red here, because `cmd_emit`
#:     runs the suite BEFORE it writes the report: during that run S27 was still an orphan and the
#:     set still matched. The report then landed, and the RED surfaced on the NEXT stage's emit —
#:     S29's, 24 minutes later, which is a 25-minute six-tier run wasted on a record this commit
#:     could have carried. So S21's rule is right and needs one clause added: the constant must move
#:     in the same commit as the report, and for a stage whose emit passes, that means moving it
#:     BEFORE the emit rather than after seeing it fail.
#:   * S18 LEFT 2026-08-22, in the SAME session that wrote the clause above and one commit after it.
#:     `fcb871b` committed `reports/S18-runs-runs.json` — RED and INCOMPLETE, which still counts:
#:     the test asks whether a report EXISTS, not whether it is green. The clause was written, and
#:     then not applied to the next stage in the same batch, because at the time it was written S18
#:     genuinely had no report. That is the failure mode worth recording: the rule is not "move the
#:     constant once", it is "before EVERY emit, ask which stage is about to stop being an orphan".
#:     Two lines above cost two 25-minute six-tier runs between them.
#:   * S21 LEFT 2026-08-19, which is what leaving looks like: `reports/S21-M2-dataset.json` is the
#:     corpus_v3 freeze report, so the stage that had been filing gaps since 2026-08-15 now has
#:     somewhere to read them. This constant HAS to move in the same commit as the report, and the
#:     ordering is unavoidable rather than awkward: `make report` runs the suite, and the suite sees
#:     the report the same run just wrote. So the first emit of any stage's first report goes RED on
#:     exactly this assertion, this line moves, and the emit is re-run. Recording the sequence
#:     because the alternative reading — "the freeze broke the ledger test" — is wrong and expensive.
#:   * S43 JOINED 2026-09-21, one commit before its own report, which is the sequence the
#:     paragraph above prescribes rather than the one it warns about: the ledger lands with
#:     S43 named here, the emit then runs against a green suite, and this line loses S43 in
#:     the commit that carries `reports/S43-M2-dataset.json`.
#:   * S43 LEFT 2026-09-22, in that commit: the report is emitted from corpus_v5b, the wide shard.
#:   * S43d JOINED 2026-10-01, filing GAP-M2-036…038 from NC-11 on the compliance subset's
#:     database while the full v5d database is still building. It leaves in the commit that carries
#:     the `[S43d]` report, and that commit moves this line BEFORE it runs the emit (S27's clause).
ORPHAN_LEDGERS = {"S17", "S24", "S25", "S43d", "S50"}

#: The one entry that records no way out. `S4`'s GAP-F2-001 is `open-not-yet-under-test` with a
#: `blocks: ["S6"]` and nothing saying what would close it — filed before the `fix:` field was a
#: convention. Frozen: `reports/S4-M4-tokenizer.json` embeds this ledger byte for byte and
#: `scoreboard.py verify` re-derives the report from it, so repairing the entry means re-emitting a
#: stage. Pinned instead, which is what keeps it from being rediscovered.
NO_REPAIR_FIELD = {("S4", "GAP-F2-001")}

#: Ids whose severity differs between the ledger that filed them and the one that moved them,
#: because the vocabulary changed mid-project (`low/medium/high/blocker` -> `minor/major`).
#: Recorded, not repaired — see the module docstring. GAP-M2-002 is the one entry that JOINED this
#: set deliberately (2026-08-07): it is `low` in S7's frozen ledger and `minor` in S17's, and using
#: the old vocabulary for a new entry to avoid the split would have hidden the vocabulary change
#: instead of recording it. GAP-M2-011 joined it on 2026-08-08 for the same reason: `medium` in
#: S8b's frozen ledger, `minor` in the S17 entry that narrows it. GAP-RUNS-006 did NOT — it is
#: `major` in both, which is what the set looks like when a gap crosses ledgers after the
#: vocabulary settled.
SEVERITY_SPLIT = {"GAP-M2-002", "GAP-M2-003", "GAP-M2-011", "GAP-M3-004", "GAP-M7-004",
                  "GAP-M7-005"}


def _ledgers() -> dict[str, list[dict]]:
    return {p.stem: json.loads(p.read_text(encoding="utf-8"))
            for p in sorted(LEDGERS.glob("S*.json"))}


def test_every_ledger_is_a_list_of_entries_with_the_five_keys_and_a_repair_field() -> None:
    """A ledger entry with no `blocks` cannot be read for impact; with no repair field, for effort.

    If this fails, someone hand-wrote an entry against a shape nothing documents — there is no
    schema and no validator anywhere in the repo, which is why the shape is asserted here.
    """
    led = _ledgers()
    assert led, "no gap ledgers found — the glob or the directory moved"
    for stage, entries in led.items():
        assert isinstance(entries, list), stage
        for e in entries:
            missing = {"id", "severity", "state", "summary", "blocks"} - set(e)
            assert not missing, f"{stage} {e.get('id')}: missing {sorted(missing)}"
            if (stage, e["id"]) not in NO_REPAIR_FIELD:
                assert e.keys() & {"fix", "closed_by", "superseded_by"}, \
                    f"{stage} {e['id']}: no fix/closed_by/superseded_by — the gap records no way out"
            # `WR-nn` is legitimate: S7 closed two WORK_REVIEW findings by filing them as ledger
            # entries, which is the right home for a finding whose evidence is a stage's own emit.
            assert re.fullmatch(r"GAP-[A-Z0-9]+-\d{3}|WR-\d+", e["id"]), \
                f"{stage}: bad id {e['id']!r}"


def test_every_test_reference_in_a_ledger_resolves_to_a_file_and_a_def() -> None:
    """The check WR-74 asked for. A renamed test silently orphans the gap that cited it.

    Both halves matter: a path that no longer exists is obvious once looked at, and a path that
    exists whose `::test_name` was renamed is the one that reads fine forever.
    """
    bad = []
    for stage, entries in _ledgers().items():
        for e in entries:
            for ref in TEST_REF.findall(str(e.get("test") or "")):
                path, _, name = ref.partition("::")
                f = REPO / path
                if not f.is_file():
                    bad.append(f"{stage} {e['id']}: {ref} — no such file")
                elif name and f"def {name}(" not in f.read_text(encoding="utf-8"):
                    bad.append(f"{stage} {e['id']}: {ref} — no such test in the file")
    assert not bad, "\n".join(bad)


def test_every_state_starts_with_one_of_the_four_phases_its_two_consumers_switch_on() -> None:
    """A fifth phase is not a new vocabulary word; it is a gap both consumers mis-bucket.

    `render_md` calls anything not starting `closed` an OPEN gap, and the measurement-ledger check
    counts only `open`/`superseded` as a recorded state. A `deferred-at-S19` would render as open
    and count as neither.
    """
    for stage, entries in _ledgers().items():
        for e in entries:
            assert str(e["state"]).startswith(PHASES), f"{stage} {e['id']}: state {e['state']!r}"


def test_an_id_is_unique_within_a_ledger_and_the_ids_shared_between_ledgers_are_pinned() -> None:
    """A gap moves forward across stages; an id REUSED for a different finding does not.

    The pin is the whole check: without it, issuing an existing id to a new gap reads as a stage
    picking up an old one. That is not hypothetical — `GAP-M7-006` was about to be issued twice.
    """
    seen: dict[str, set[str]] = {}
    for stage, entries in _ledgers().items():
        ids = [e["id"] for e in entries]
        assert len(ids) == len(set(ids)), f"{stage}: duplicate id in one ledger"
        for i in ids:
            seen.setdefault(i, set()).add(stage)
    shared = {i: s for i, s in seen.items() if len(s) > 1}
    assert shared == SHARED_IDS, (
        "the set of gaps carried by more than one ledger moved.\n"
        f"  now:      { {k: sorted(v) for k, v in sorted(shared.items())} }\n"
        f"  expected: { {k: sorted(v) for k, v in sorted(SHARED_IDS.items())} }\n"
        "If a later stage legitimately picked up an earlier gap, add it here. If an id was reused "
        "for an UNRELATED finding, issue the next free number instead.")


def test_a_ledger_whose_stage_has_no_report_is_allowed_but_named() -> None:
    """The orphan case, which is what made this whole file necessary.

    A ledger with no report is legitimate — the stage is mid-flight — but it is exactly the state in
    which every other check stops reaching it, so the set is pinned rather than tolerated silently.
    """
    reported = {p.name.split("-")[0] for p in REPORTS.glob("S*.json")}
    orphans = set(_ledgers()) - reported
    assert orphans == ORPHAN_LEDGERS, (
        f"orphan ledgers moved: {sorted(orphans)} vs {sorted(ORPHAN_LEDGERS)}. A ledger whose stage "
        "emitted is no longer an orphan; a new one means a stage started filing gaps.")


def test_the_severity_vocabulary_split_is_recorded_rather_than_hidden() -> None:
    """Two vocabularies coexist, and the early one is frozen inside committed reports.

    This test exists so the inconsistency is a stated fact with a size, not something a future
    reader discovers by grepping. It fails if the split GROWS — i.e. if a new entry is filed with a
    severity that disagrees with the same gap's earlier ledger.
    """
    sev: dict[str, set[str]] = {}
    for entries in _ledgers().values():
        for e in entries:
            sev.setdefault(e["id"], set()).add(e["severity"])
    split = {i for i, s in sev.items() if len(s) > 1}
    assert split == SEVERITY_SPLIT, sorted(split)
    every = {s for v in sev.values() for s in v}
    assert every == {"blocker", "high", "medium", "low", "major", "minor"}, sorted(every)


def test_every_gap_id_named_in_gates_toml_exists_somewhere_it_can_be_read() -> None:
    """`gates.toml` cites gap ids in the prose that justifies a threshold. A dangling one is a lie.

    "Somewhere it can be read" is a ledger OR a committed report's embedded gaps — the earliest
    gaps (GAP-M1-001) predate the ledger convention and live only in `reports/S0-M0-harness.json`.
    """
    known = {e["id"] for entries in _ledgers().values() for e in entries}
    for jp in REPORTS.glob("S*.json"):
        rep = json.loads(jp.read_text(encoding="utf-8"))
        known |= {g.get("id") for g in (rep.get("gaps") or [])}
    cited = set(re.findall(r"GAP-[A-Z0-9]+-\d{3}",
                           (REPO / "config" / "gates.toml").read_text(encoding="utf-8")))
    assert not (cited - known), f"gates.toml cites gaps nothing records: {sorted(cited - known)}"
