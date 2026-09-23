"""`[S16].run.pass1_nonzero`'s pieces, on a laptop: the draw, the payload, the path relativisation.

The live pass needs a checkpoint, the 707 MB corpus and a REPL, so what is testable here is
everything that decides WHAT gets probed and HOW the number is reported — which is where the failures
that matter live. A probe that silently drops targets, or that reports a figure without the caveat
that its targets were trained on, is worse than one that does not run.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scmd.eval.smoke import FAILURE_ROWS, STRATA, pass1_payload, probe_targets


def _assignment(names, *, test_side=()):
    return {n: {"file": "test" if n in test_side else "train",
                "temporal": "train", "novel_premises": "train"} for n in names}


# ── the draw ─────────────────────────────────────────────────────────────────────────────────────
def test_the_draw_is_seeded_and_reproducible():
    """Two calls at one seed give one draw. The probe records the names it drew so the next run can
    pin them, which is the half that stops the gold-oracle failure repeating."""
    decls = [f"D{i}" for i in range(100)]
    a = _assignment(decls, test_side={f"D{i}" for i in range(0, 100, 2)})
    first = probe_targets(decls, a, split="file", n=10, seed=0)
    assert first == probe_targets(decls, a, split="file", n=10, seed=0)
    assert first != probe_targets(decls, a, split="file", n=10, seed=1)
    assert len(first) == 10
    assert all(decls[i].endswith(("0", "2", "4", "6", "8")) for i in first), \
        "every drawn row must be on the TEST side of the named split"


def test_a_pinned_draw_refuses_to_shrink_silently():
    """`--names-from` exists because regenerating `gold_oracle.jsonl` once produced 200 declarations
    sharing ZERO rows with the committed set, and every test keyed to names paired nothing.

    A pinned name that is no longer in the shard is an ERROR. Dropping it would make the probe
    quietly measure fewer targets than it reports, which is the same failure with a smaller number.
    """
    decls = ["A", "B", "C"]
    a = _assignment(decls)
    assert probe_targets(decls, a, split="file", n=2, names_from=["C", "A"]) == [2, 0], \
        "a pinned draw keeps the ORDER it was pinned in"
    with pytest.raises(ValueError, match="not in this shard"):
        probe_targets(decls, a, split="file", n=2, names_from=["A", "GONE"])


def test_a_pinned_name_resolves_to_its_first_row_because_names_repeat():
    """`decls.txt` carries 9 duplicate names over corpus_v2. A pinned draw has to be deterministic
    about which row a repeated name means, and `first` is the only choice that is stable under a
    shard that grows."""
    decls = ["dup", "X", "dup"]
    assert probe_targets(decls, _assignment(decls), split="file", n=1, names_from=["dup"]) == [0]


def test_a_split_with_too_few_test_rows_is_refused_rather_than_quietly_shortened():
    """`pass1_probe_targets` is pre-registered. Returning 40 targets when 200 were declared would
    report a probe nobody registered, and widening after a zero is the move WR-20 refuses."""
    decls = ["A", "B", "C"]
    with pytest.raises(ValueError, match="fewer than the pre-registered"):
        probe_targets(decls, _assignment(decls, test_side={"A"}), split="file", n=200)


# ── the payload ──────────────────────────────────────────────────────────────────────────────────
class _Cand:
    def __init__(self, ok):
        self.verified = ok


class _Target:
    def __init__(self, oks):
        self.candidates = [_Cand(o) for o in oks]
        self.n = len(oks)

    def pass_at_k(self, k):
        return 1.0 if any(c.verified for c in self.candidates) else 0.0


class _Result:
    def __init__(self, targets):
        self.targets = targets

    @property
    def n_candidates(self):
        return sum(t.n for t in self.targets)

    def pass_at_k(self, k):
        return sum(t.pass_at_k(k) for t in self.targets) / len(self.targets)


def test_the_payload_carries_the_seven_keys_the_row_builder_reads():
    """`scmd/report/s16.py` destructures these by name; a renamed key is a dropped row, which is an
    INCOMPLETE stage with no visible cause."""
    res = _Result([_Target([False, True, False, False]), _Target([False] * 4)])
    p = pass1_payload(res, n_targets=2, split="file", n_draws=4, repl_rev="0cc6026deadbeef",
                      names=["A", "B"], held_out=False, run_id="s16-scmd-lr3e4")
    for k in ("pass_at_1", "n_verified", "n_candidates", "n_targets", "split", "n_draws",
              "repl_rev"):
        assert k in p, k
    assert p["n_verified"] == 1 and p["n_candidates"] == 8 and p["pass_at_1"] == 0.5
    json.dumps(p)


def test_the_payload_records_the_contamination_rather_than_leaving_it_to_prose():
    """GAP-RUNS-004: `corpus_v2`'s manifest reads `split = "all"`, so the smoke trained on the
    `file`-split test side. `pass1_min` is a pipeline check and survives that; a reader who takes
    the number for a held-out figure does not. The caveat travels IN the artifact."""
    p = pass1_payload(_Result([_Target([True])]), n_targets=1, split="file", n_draws=4,
                      repl_rev="r", names=["A"], held_out=False, run_id="r0")
    assert p["held_out"] is False
    assert p["targets"] == ["A"], "the draw is recorded so the next run can pin it"
    assert p["run_id"] == "r0", "a figure that does not name its checkpoint is not evidence"


def test_the_payload_separates_the_three_ways_a_zero_can_happen():
    """A pass@1 of 0 is the honest expectation at 20 epochs, and on its own it is un-actionable.

    "The model cannot prove anything yet", "the renderer emits something Lean will not parse" and
    "the verifier never ran" are indistinguishable from the headline figure and have completely
    different remedies. This is the same objection `pass1_min` itself invites, one level down.
    """
    class _V:
        def __init__(self, status):
            self.status = status

    class _C:
        def __init__(self, status, *, render_error=False, inadmissible=False):
            self.verified = status == "verified"
            self.verdict = _V(status)
            self.render_error = render_error
            self.inadmissible = inadmissible
            self.correct_but_inadmissible = False

    class _T:
        def __init__(self, cs):
            self.candidates = cs
            self.n = len(cs)

        def pass_at_k(self, k):
            return 1.0 if any(c.verified for c in self.candidates) else 0.0

    class _R:
        def __init__(self, ts):
            self.targets = ts

        @property
        def n_candidates(self):
            return sum(t.n for t in self.targets)

        def pass_at_k(self, k):
            return sum(t.pass_at_k(k) for t in self.targets) / len(self.targets)

    res = _R([_T([_C("error"), _C("render-error", render_error=True),
                  _C("inadmissible", inadmissible=True), _C("error")])])
    p = pass1_payload(res, n_targets=1, split="file", n_draws=4, repl_rev="r", names=["A"],
                      held_out=False, run_id="r0")
    assert p["pass_at_1"] == 0.0
    b = p["breakdown"]
    assert b["status"] == {"error": 2, "inadmissible": 1, "render-error": 1}
    assert b["render_errors"] == 1 and b["inadmissible"] == 1
    # A zero where every candidate is a render error is a HARNESS reading, not a model reading.
    allbad = _R([_T([_C("render-error", render_error=True)] * 4)])
    assert pass1_payload(allbad, n_targets=1, split="file", n_draws=4, repl_rev="r", names=["A"],
                         held_out=False, run_id="r0")["breakdown"]["render_errors"] == 4


def test_a_failing_candidate_names_its_target_because_a_count_does_not():
    """The gold control read `{error: 2, inadmissible: 24, incorrect: 20}` over GOLD proofs — 23 of
    200 targets failing a control whose only correct answer is 1.0 — and the artifact named not one
    of them. A category count says a class exists; it cannot say which rows are in it, so the
    residual could only be characterised by re-running an 18-minute pass with a scratch script.
    The rows travel in the payload, capped, with the exact counts beside them.
    """
    class _V:
        def __init__(self, status, outside=()):
            self.status, self.admissible, self.correct = status, not outside, False
            self.outside_base = outside
            self.errors = (f"unknown identifier '{outside[0]}'",) if outside else ()

    class _C2:
        def __init__(self, i, status, outside=()):
            self.index, self.verified = i, status == "ok"
            self.verdict = _V(status, outside)
            self.render_error = ""

    class _T2:
        def __init__(self, decl, cs):
            self.decl, self.candidates, self.n = decl, cs, len(cs)

        def pass_at_k(self, k):
            return 1.0 if any(c.verified for c in self.candidates) else 0.0

    class _R2:
        def __init__(self, ts):
            self.targets = ts

        @property
        def n_candidates(self):
            return sum(t.n for t in self.targets)

        def pass_at_k(self, k):
            return sum(t.pass_at_k(k) for t in self.targets) / len(self.targets)

    res = _R2([_T2("Good.thm", [_C2(0, "ok")]),
               _T2("Bad.thm", [_C2(0, "inadmissible", ("Foo.bar",)), _C2(1, "incorrect")])])
    f = pass1_payload(res, n_targets=2, split="file", n_draws=2, repl_rev="r", names=["A", "B"],
                      held_out=False, run_id="r0")["failures"]
    assert [r["decl"] for r in f] == ["Bad.thm", "Bad.thm"], "a verifying candidate is not a failure"
    assert f[0]["outside_base"] == ["Foo.bar"], "an admissibility rejection IS its cited names"
    assert "Foo.bar" in f[0]["error"] and f[1]["error"] == ""
    assert [r["index"] for r in f] == [0, 1], "which draw failed, not just that one did"

    # THE CAP IS ON ROWS AND ONLY ON ROWS. A genuinely-zero 800-candidate run must not turn the
    # payload into a transcript, and a truncated list must never be readable as a total — which is
    # why `n_candidates`/`n_verified`/`breakdown` are computed over every candidate.
    big = _R2([_T2(f"T{i}", [_C2(0, "incorrect")]) for i in range(FAILURE_ROWS + 40)])
    p = pass1_payload(big, n_targets=1, split="file", n_draws=1, repl_rev="r", names=["A"],
                      held_out=False, run_id="r0")
    assert len(p["failures"]) == FAILURE_ROWS
    assert p["n_candidates"] == FAILURE_ROWS + 40 and p["n_verified"] == 0
    assert p["breakdown"]["status"] == {"incorrect": FAILURE_ROWS + 40}


# ══ cross-host record paths ══════════════════════════════════════════════════════════════════════
def _decl(file: str, char_end: int) -> dict:
    """One `records.jsonl` decl. `iter_blocks` yields only `is_thm` rows that carry a
    `proof_source`, so a fixture missing either is silently empty rather than wrong."""
    return {"full_name": "t", "source_name": "t", "module": "Mathlib.Algebra.Foo", "file": file,
            "is_thm": True, "proof_source": "trivial", "stmt_source": "theorem t : True",
            "char_start": 0, "char_end": char_end, "prefix_source": "", "opens": [],
            "value_sep": " := ", "is_private": False}


def test_contexts_for_recovers_a_module_path_from_another_hosts_records(tmp_path):
    """`records.jsonl` is 707 MB and is COPIED between hosts, so its absolute paths are foreign.

    The decl-level `"file"` is absolute (node1's `/data/scmd/lean/library-v4.31.0/...`), and
    `prepare_targets` joins it onto the local root — where an absolute path wins and the reader is
    sent at the other host's tree. `relative_to` cannot help because the record is not under this
    root at all. The original fallback kept the absolute path, which is the failure `contexts_for`'s
    own docstring describes arriving through the branch written to prevent it: on the laptop it
    raised `FileNotFoundError` on node1's path, and on a host that HAS both trees it would have
    silently read the wrong one.
    """
    from scmd.eval.smoke import contexts_for

    root = tmp_path / "lib" / ".lake" / "packages" / "mathlib"
    src = root / "Mathlib" / "Algebra" / "Foo.lean"
    src.parent.mkdir(parents=True)
    body = "theorem t : True := trivial\n"
    src.write_text(body, encoding="utf-8")

    rec = tmp_path / "records.jsonl"
    rec.write_text(json.dumps({"decls": [_decl(
        "/data/scmd/lean/library-v4.31.0/.lake/packages/mathlib/Mathlib/Algebra/Foo.lean",
        len(body))]}) + "\n", encoding="utf-8")

    got = contexts_for(["t"], records=rec, mathlib_root=root)
    assert got["t"]["full_name"] == "t"
    # The header is the file cut at the declaration — proof that a LOCAL file was read, not that a
    # foreign path was carried through and silently produced an empty context.
    assert "header" in got["t"]


def test_contexts_for_refuses_a_path_it_cannot_recover(tmp_path):
    """No `Mathlib` component means nothing to recover — refused, not passed through as absolute."""
    from scmd.eval.smoke import contexts_for

    rec = tmp_path / "records.jsonl"
    rec.write_text(json.dumps({"decls": [_decl("/elsewhere/Other/Foo.lean", 28)]}) + "\n",
                   encoding="utf-8")
    with pytest.raises(ValueError, match="no `Mathlib` component"):
        contexts_for(["t"], records=rec, mathlib_root=tmp_path / "nope")


# ── the context dict must not defeat the defaults it is consumed through ─────────────────────────
def test_contexts_omit_absent_keys_rather_than_writing_none():
    """`lean_verifier` is built out of `.get(key, default)`, and a key present with value `None`
    defeats every one of them.

    `records.jsonl` does not carry `value_sep` for most declarations, so a `{k: r.get(k)}`
    comprehension wrote `value_sep: None` on nearly every target and `Target` was constructed with
    no separator. It cost the whole of `[S16].run.pass1_nonzero`: the gold control fed the GOLD
    PROOF through this path and got 0 of 42 verified, on targets whose render is byte-identical to
    gold and which S15's oracle verifies at 1.000000.

    Asserted against the CONSUMER's contract rather than against a key list, so a new default in
    `lean_verifier` is covered without editing this test.
    """
    from scmd.eval.smoke import contexts_for

    prepared = [{
        "full_name": "A.b", "source_name": "b", "module": "M", "stmt_source": "theorem b : True",
        "header": "import Mathlib\n", "prefix_source": "", "opens": [],
        # `value_sep` absent, exactly as `records.jsonl` leaves it for most declarations.
    }]

    class _FakePrepare:
        def __call__(self, rows, root, sources=()):
            return prepared

    import scmd.eval.smoke as S
    import scmd.lean.corpus as C
    orig = C.prepare_targets
    C.prepare_targets = _FakePrepare()
    try:
        ctx = contexts_for(["A.b"], records=Path("/dev/null"), mathlib_root=Path("/tmp"))
    finally:
        C.prepare_targets = orig

    got = ctx["A.b"]
    assert "value_sep" not in got, f"absent keys must be OMITTED, got {got.get('value_sep')!r}"
    assert None not in got.values(), f"no value may be None: {got}"
    # And the consumer's default is then reachable, which is the property that actually matters.
    assert got.get("value_sep", " := ") == " := "
    assert got["stmt_source"] == "theorem b : True"


# ══ the stratum C1 is about ══════════════════════════════════════════════════════════════════════
def test_the_strata_recombine_into_the_headline_rather_than_replacing_it():
    """31.50% of `corpus_v2` carries ZERO gold slots (GAP-RUNS-006), and C1 is a claim about
    SELECTION — on those rows there is nothing to select, so an aggregate pass@1 averages the
    claim's own regime together with a third of targets that do not pose the question.

    The property that makes this a disaggregation and not a second measurement: the two strata
    recombine into the gated figure exactly. If they did not, the report would carry three numbers
    with no stated relation and a reader could pick. Asserted arithmetically, not by inspection.
    """
    class _V:
        status, admissible, correct, outside_base, errors = "ok", True, True, (), ()

    class _C3:
        def __init__(self, ok):
            self.index, self.verified, self.verdict = 0, ok, _V()
            self.render_error = ""

    class _T3:
        def __init__(self, decl, gold, oks):
            self.decl, self.gold_deps = decl, gold
            self.candidates, self.n = [_C3(o) for o in oks], len(oks)

        def pass_at_k(self, k):
            return sum(c.verified for c in self.candidates) / self.n

    class _R3:
        def __init__(self, ts):
            self.targets = ts

        @property
        def n_candidates(self):
            return sum(t.n for t in self.targets)

        def pass_at_k(self, k):
            return sum(t.pass_at_k(k) for t in self.targets) / len(self.targets)

    res = _R3([_T3("Z1", (), [False] * 4), _T3("Z2", (), [True, False, False, False]),
               _T3("H1", ("A.lemma",), [True, True, False, False]),
               _T3("H2", ("B.lemma", "C.lemma"), [True, False, False, False])])
    p = pass1_payload(res, n_targets=4, split="file", n_draws=4, repl_rev="r",
                      names=["Z1", "Z2", "H1", "H2"], held_out=False, run_id="r0")
    s = p["strata"]
    assert set(s) == set(STRATA)
    assert s["zero_gold"] == {"n_targets": 2, "n_candidates": 8, "n_verified": 1,
                              "pass_at_1": 1 / 8}
    assert s["has_gold"] == {"n_targets": 2, "n_candidates": 8, "n_verified": 3,
                             "pass_at_1": 3 / 8}
    # THE RECOMBINATION. Candidate-weighted, the two strata are the headline — exactly.
    tot_v = sum(s[k]["n_verified"] for k in STRATA)
    tot_c = sum(s[k]["n_candidates"] for k in STRATA)
    assert (tot_v, tot_c) == (p["n_verified"], p["n_candidates"])
    assert tot_v / tot_c == pytest.approx(p["pass_at_1"])


def test_both_strata_are_reported_even_when_one_is_empty():
    """A stratum that vanishes must appear as zero, not disappear. A probe drawn from a split with
    no zero-gold rows would otherwise publish only `has_gold`, and the missing key reads as
    'stratification was not applicable' rather than 'this draw had none' — which are different
    facts, and the second one is itself a finding about the split."""
    class _V2:
        status, admissible, correct, outside_base, errors = "ok", True, True, (), ()

    class _C4:
        def __init__(self):
            self.index, self.verified, self.verdict, self.render_error = 0, True, _V2(), ""

    class _T4:
        decl, gold_deps = "H", ("A.lemma",)
        candidates, n = [_C4()], 1

        def pass_at_k(self, k):
            return 1.0

    class _R4:
        targets = [_T4()]
        n_candidates = 1

        def pass_at_k(self, k):
            return 1.0

    s = pass1_payload(_R4(), n_targets=1, split="file", n_draws=1, repl_rev="r", names=["H"],
                      held_out=False, run_id="r0")["strata"]
    assert s["zero_gold"] == {"n_targets": 0, "n_candidates": 0, "n_verified": 0, "pass_at_1": None}
    assert s["zero_gold"]["pass_at_1"] is None, "an empty stratum has no rate, and 0.0 is a lie"


# ── the structural columns, and the split GAP-M3-005 could not make ──────────────────────────────
def _pad():
    from scmd.common.schemas import PAD_ID
    return PAD_ID


def test_structural_row_reads_the_shape_from_ids_alone_and_needs_no_lean_and_no_tokenizer():
    """The whole point of extracting it: the Lean-free screen and the scored path share ONE
    implementation of `live_after_first_pad`. Two that disagreed on one edge case would make the
    cheap stage's verdict untransferable to the expensive one, which is the funnel's architecture.
    """
    from scmd.eval.smoke import structural_row

    p = _pad()
    row = structural_row([9, 10, p, 11, p, p], vocab_size=100)
    assert row["n_ids"] == 6 and row["n_live"] == 3
    assert row["first_pad"] == 2
    assert row["live_after_first_pad"] is True
    assert row["n_pad_interior"] == 1, "one pad strictly inside the live region"
    # A clean proof with a pad TAIL is not a splice: the tail is how this corpus terminates.
    clean = structural_row([9, 10, p, p], vocab_size=100)
    assert clean["live_after_first_pad"] is False and clean["n_pad_interior"] == 0


def test_the_per_position_argmax_separates_the_two_mechanisms_that_make_an_interior_pad():
    """THE COLUMN GAP-M3-005's LEDGER SAYS THE DUMP LACKS, in its own words.

    An interior `<pad>` has two producers and only one of them is repairable. (a) a DRAWN pad where
    the position's own argmax was CONTENT — temperature-only, and what `pad_draw_policy` fixes;
    (b) the unrankable fallback or the post-loop fill padding a position before content committed
    earlier — temperature-FREE, present at `T = 0`, and untouched by any policy. Without this split
    the pilot's 194 spliced draws are one number that cannot be acted on.
    """
    from scmd.eval.smoke import structural_row

    p = _pad()
    ids = [9, p, p, 11, p]                       # two interior pads, one live token after them
    row = structural_row(ids, vocab_size=100,
                         argmax_was_pad=[False, False, True, False, True])
    assert row["n_pad_interior"] == 2
    assert row["pad_interior_against_argmax"] == 1, "position 1: drew pad where it wanted content"
    assert row["pad_interior_with_argmax"] == 1, "position 2: the model itself wanted pad"
    assert (row["pad_interior_against_argmax"] + row["pad_interior_with_argmax"]
            == row["n_pad_interior"]), "the split must partition the interior pads"


def test_the_order_of_commitment_is_recoverable_so_late_and_early_pads_are_distinguishable():
    """`resolved_at` turns "committed late into a gap" and "committed early and then surrounded"
    from the same row into two, which is the difference between a schedule defect and a draw one."""
    from scmd.eval.smoke import structural_row

    p = _pad()
    row = structural_row([9, p, 11, p], vocab_size=100, resolved_at=[1, 7, 2, 8])
    assert row["resolved_at"] == [1, 7, 2, 8]
    assert row["pad_interior_steps"] == [7], "the interior pad was committed at step 7"


def test_the_columns_are_omitted_rather_than_zeroed_when_the_sampler_does_not_report_them():
    """A zeroed `argmax_was_pad` would read as "the model wanted content at every position".

    That is the OPPOSITE of what the pilot checkpoint measures — `<pad>` is the argmax at ~1.0 of
    masked tail positions — and it would flow straight into the taxonomy as a finding. `_GoldSampler`
    has no trajectory at all, and every stub in the suite predates these columns, so absent has to
    stay absent.
    """
    from scmd.eval.smoke import structural_row

    row = structural_row([9, 10, _pad()], vocab_size=100)
    assert "pad_interior_against_argmax" not in row
    assert "resolved_at" not in row and "pad_interior_steps" not in row


def test_the_committed_dump_keys_survive_the_extraction():
    """`candidate_rows` is what wrote every artifact `doc/r4-pilot-comparison.md` reads.

    The refactor is only safe if the six columns it moved keep their names and meanings — a renamed
    `live_after_first_pad` would silently zero the splice rate in the next analysis rather than
    failing.
    """
    from scmd.eval.smoke import structural_row

    row = structural_row([9, 10, _pad()], vocab_size=100)
    assert set(row) >= {"n_ids", "n_live", "first_pad", "live_after_first_pad", "ptr_slots",
                        "n_ptr"}


def test_a_pointer_id_is_reported_as_its_slot_rather_than_as_its_token_id():
    """Pointer ids are `V + slot`, so a dump that stored the raw id would make every slot look
    out of range and `cites_base` unreadable against `K_MAX`."""
    from scmd.eval.smoke import structural_row

    row = structural_row([9, 100 + 3, 100 + 0, _pad()], vocab_size=100)
    assert row["ptr_slots"] == [3, 0] and row["n_ptr"] == 2
