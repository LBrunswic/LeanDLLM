"""R11's other half, the scorer side (WP-P3, 2026-10-25): the TREE view's corrupt control
(`tools/measure/tree_gold_control.py --source sidecar --corrupt K`, read from
`controls/<slice>/tree_corrupt/control.json`) as `v5e_score.tree_corrupt_rows`'s row
`eval.s43f_tree_corrupt_accepted.<slice>` (`eval.<stage>_…` under the stage rename).

The control is negative: it passes at `accepted <= corrupt_accepted_max` (0) and ONLY over near misses
the verifier judged — an unanswered near miss, an all-excluded control, a control of another kind,
slice, source, view, population or accept rule, a `--limit` sample, or a stanza without the bound is a
validity failure that leaves the tree arm(s) UNREAD, never a pass. The end-to-end reading through
`v5e-score` on the S50 draft is `test_v6_gates_draft.py`'s.
"""
from __future__ import annotations

import pytest

from scmd.eval import v5e_score as S

NAMES = [f"t{i:03d}" for i in range(10)]
POP = {"view_id": "v" * 64, "sha": "p" * 64}
GATE = {"corrupt_accepted_max": 0, "gold_accept_frac_min": 0.99, "verify_citations": "on"}


def _doc(**kw):
    return {"kind": "corrupt", "corrupt_k": 2, "n_targets": len(NAMES), "n_near_misses": 18,
            "n_excluded_no_pointer": 1, "unanswered": 0, "accepted": 0, "source": "sidecar",
            "population_key": "mathlib", "view_id": "v" * 64, "names_sha256": "p" * 64, "limit": None,
            "citations": "on", "path": "controls/mathlib/tree_corrupt/control.json", **kw}


def _row(doc, gate=GATE):
    rows, ok = S.tree_corrupt_rows(doc, "mathlib", NAMES, POP, gate, ["a4"])
    assert len(rows) == 1 and rows[0]["key"] == "eval.s43f_tree_corrupt_accepted.mathlib"
    return rows[0], ok


def test_a_corrupt_control_that_rejects_every_judged_near_miss_passes():
    r, ok = _row(_doc())
    assert ok and r["measured"] == 0 and r["verdict"] == "pass" and r["target"] == 0 and r["tol"] == "<="
    assert "0 of 18 near misses accepted" in r["source"] and "1 targets excluded" in r["source"]
    assert "NOT checked" not in r["source"]


@pytest.mark.parametrize("over,why", [
    ({"accepted": 1}, None),
    ({"unanswered": 2}, "never reached a verdict"),
    ({"n_near_misses": 0, "n_excluded_no_pointer": 10}, "zero scored near misses"),
    ({"kind": "gold"}, "not the corrupt one"),
    ({"kind": None}, "not the corrupt one"),
    ({"population_key": "p2m"}, "control of slice 'p2m'"),
    ({"source": "raw"}, "source 'raw'"),
    ({"limit": 5}, "--limit 5 sample"),
    ({"n_targets": 9}, "9 targets, not the slice's 10"),
    ({"view_id": "w" * 64}, "view wwwwwwwwwwww"),
    ({"names_sha256": "q" * 64}, "population names_sha256 qqqqqqqqqqqq"),
    ({"citations": "off"}, "verified under citations='off'"),
])
def test_every_way_the_control_is_not_evidence_is_a_refusal_never_a_pass(over, why):
    r, ok = _row(_doc(**over))
    assert not ok and r["verdict"] == "fail" and "UNREAD" in r["source"]
    if why is not None:
        assert "REFUSED" in r["source"] and why in r["source"], r["source"]
    else:
        assert r["measured"] == 1 and "REFUSED" not in r["source"]


def test_absent_or_unbounded_is_a_validity_failure():
    r, ok = _row(None)
    assert not ok and r["measured"] is None and "MISSING" in r["source"] and "--corrupt K" in r["source"]
    r, ok = _row(_doc(), gate={k: v for k, v in GATE.items() if k != "corrupt_accepted_max"})
    assert not ok and "pre-registers no `corrupt_accepted_max`" in r["source"]


def test_a_corrupt_control_in_the_gold_controls_place_is_refused_there():
    """The gold row reads `kind` too: the negative control's control.json under tree_gold/ is not the
    positive control (a gold control written before `kind` existed carries none and is read as gold)."""
    gold = {"n_targets": len(NAMES), "accepted": len(NAMES), "tree_print_failed": 0,
            "tree_print_failed_rate": 0.0, "refuse_tree_comparisons": False, "no_gold_tree": 0,
            "source": "sidecar", "population_key": "mathlib", "view_id": "v" * 64,
            "names_sha256": "p" * 64, "limit": None, "citations": "on"}
    rows, ok = S.tree_control_rows(gold, "mathlib", NAMES, POP, GATE, ["a4"])
    assert ok
    rows, ok = S.tree_control_rows({**gold, "kind": "gold"}, "mathlib", NAMES, POP, GATE, ["a4"])
    assert ok
    rows, ok = S.tree_control_rows({**gold, "kind": "corrupt"}, "mathlib", NAMES, POP, GATE, ["a4"])
    assert not ok and "not the gold one" in rows[0]["source"]


def test_load_tree_control_keeps_the_corrupt_fields(tmp_path):
    import json
    p = tmp_path / "control.json"
    p.write_text(json.dumps({**_doc(), "rows_extra": 1}))
    got = S.load_tree_control(p)
    assert {k: got[k] for k in ("kind", "corrupt_k", "n_near_misses", "n_excluded_no_pointer", "unanswered")} == \
        {"kind": "corrupt", "corrupt_k": 2, "n_near_misses": 18, "n_excluded_no_pointer": 1, "unanswered": 0}
    assert got["path"] == str(p) and "rows_extra" not in got
    assert S.load_tree_control(tmp_path / "absent.json") is None


def test_the_s50_draft_requires_the_tree_corrupt_row_on_every_slice_and_says_so():
    """The S50 draft (`doc/v6-gates-draft-2026-10-19.toml`) requires `eval.s50_tree_corrupt_accepted`
    on each of the five slices beside the tree gold row, its stop clause names the corrupt half of the
    tree control, and `control_views` says where it is read. (On this base the draft has one stanza;
    WP-P1's `[S50b]` takes the same five keys on merge — every stanza with a tree arm must.)"""
    import tomllib
    from pathlib import Path

    from scmd.common.schemas import V6_SLICES

    doc = tomllib.loads((Path(__file__).resolve().parents[2] / "doc" / "v6-gates-draft-2026-10-19.toml")
                        .read_text(encoding="utf-8"))
    stanzas = [k for k, b in doc.items() if isinstance(b, dict) and "required_measurements" in b
               and (b.get("thresholds") or {}).get("tree_arms")]
    assert stanzas
    for st in stanzas:
        req, low = doc[st]["required_measurements"], st.lower()
        for sl in V6_SLICES:
            assert f"eval.{low}_tree_corrupt_accepted.{sl}" in req, (st, sl)
            assert f"eval.{low}_tree_gold_accept_frac.{sl}" in req, (st, sl)
        assert "TREE corrupt control" in doc[st]["do_not_proceed_if"]
        assert "tree_corrupt_accepted" in doc[st]["thresholds"]["control_views"]["tree"]
        assert doc[st]["thresholds"]["corrupt_accepted_max"] == 0
