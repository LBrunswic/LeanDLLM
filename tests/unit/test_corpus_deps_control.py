"""The deps controls must be able to FAIL, and each on the thing it claims to check.

WHY THIS FILE EXISTS. `tools/corpus/deps_boundary_control.py` shipped for eleven days with no test
and one structural hole: it computed `set(old) & set(new)` and `set(new) - set(old)` and never
`set(old) - set(new)`, so a pass that silently DROPPED declarations printed `CONTROL: PASS`. That
is the shape `CLAUDE.md` names after `EvalHarness._draw` — a check that cannot fire reads exactly
like one that passed — and it is the instrument that would have decided whether a ~14 h `deps_v4`
sweep was interpretable.

Every case here is a hand-built pair of dicts, so the tests are `unit` and need no artifact.
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from tools.corpus.deps_population_control import control  # noqa: E402

F = frozenset


def _pair():
    """A narrow pass and a legal widening of it: same rows unchanged, two `instance` rows added."""
    old = {"T.a": F({"P.x"}), "T.b": F(), "T.c": F({"P.y", "P.z"})}
    new = dict(old) | {"I.d": F({"P.x"}), "I.e": F()}
    kw = {"T.a": "theorem", "T.b": "lemma", "T.c": "theorem",
          "I.d": "instance", "I.e": "instance"}
    return old, new, kw


def test_a_legal_population_widening_passes_and_names_what_it_added():
    old, new, kw = _pair()
    got = control(old, new, kw)
    assert got["verdict"] == "PASS"
    assert got["added"] == 2
    # The histogram is the third assertion's evidence, not decoration: "the additions are the
    # elaborator-minus-source-keyword population" is a claim about WHAT was added.
    assert got["added_keyword_histogram"] == {"instance": 2}
    assert got["coverage_lost"] == 0 and got["intersection_changed"] == 0


def test_a_dropped_declaration_fails_coverage_which_the_boundary_tool_could_not_see():
    """Assertion 1, and the reason this file exists. `deps_v3n_ctrl` is a real INCOMPLETE run with
    a crashed module, so "the new pass has fewer rows" is a state that has actually occurred."""
    old, new, kw = _pair()
    del new["T.b"]
    got = control(old, new, kw)
    assert got["verdict"] == "FAIL"
    assert got["coverage_lost"] == 1 and got["coverage_lost_names"] == ["T.b"]


def test_a_changed_dep_set_on_a_shared_declaration_fails_identity():
    """Assertion 2, and it is STRICTER than the boundary control's superset on purpose: widening
    which blocks are TARGETs cannot change what an existing block's deps are, so even an ADDITION
    to a shared row is a defect here where it would be legal there."""
    old, new, kw = _pair()
    new["T.a"] = F({"P.x", "P.new"})
    got = control(old, new, kw)
    assert got["verdict"] == "FAIL"
    assert got["intersection_changed"] == 1
    row = got["intersection_changed_names"][0]
    assert row["decl"] == "T.a" and row["only_new"] == ["P.new"]

    # ... and a row that LOST a dep fails the same way, which the superset framing would also catch
    # but for a different reason. Both are one assertion here.
    old2, new2, kw2 = _pair()
    new2["T.c"] = F({"P.y"})
    assert control(old2, new2, kw2)["verdict"] == "FAIL"


def test_an_addition_the_extraction_never_saw_is_unattributable_and_fails():
    """Assertion 3. A declaration absent from the records both passes iterated cannot be part of
    the elaborator population either, so it is not a widening — it is something else."""
    old, new, kw = _pair()
    new["Z.ghost"] = F()
    got = control(old, new, kw)                       # `kw` has no entry for Z.ghost
    assert got["verdict"] == "FAIL"
    assert got["added_unattributable_names"] == ["Z.ghost"]


def test_the_control_is_pure_so_the_verdict_cannot_depend_on_an_artifact_being_present():
    """`control` takes dicts and returns data. The CLI does the I/O. That split is what lets these
    tests run on a laptop with no `$data_root` — and it is why the boundary tool, which does its
    comparison inline in `main`, had no test for eleven days."""
    import inspect

    src = inspect.getsource(control)
    for forbidden in ("open(", "Path(", "read_text", "json.load"):
        assert forbidden not in src, f"`control` must do no I/O; found {forbidden!r}"
