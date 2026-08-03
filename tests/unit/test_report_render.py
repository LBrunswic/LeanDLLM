"""The renderer — and the one test that makes this dashboard evidence rather than decoration.

`plan/P6-report/caveats.md` §3: *a golden blob tells you the output changed, not that it is right*.
So the primary test here parses the numbers back OUT of the rendered HTML and compares each one to a
DIRECT SQL query against the same store — every scalar on the page and, for every drawn series, the
envelope and the mean the chart claims it drew. A chart with a correct axis and stale data fails
this; a golden file would have called it unchanged.

The second load-bearing test is `[S13]`'s `do_not_proceed_if`: a green badge must not render for an
INCOMPLETE evidence manifest. It is asserted twice over, once on the rendered bytes and once on
`render`'s own signature — there is no parameter through which a caller could supply a status, a
colour or a boolean, which is what makes the property structural rather than a promise.

The rest are the degenerate stores that are the COMMON CASE during development: zero rows, one row,
a step gap, a run still in progress, a non-finite value, a zero-variance series. A dashboard that
crashes on the first thirty seconds of a run is a dashboard nobody opens during the window when it
matters most.
"""

from __future__ import annotations

import inspect
import json
import re
import sqlite3
from pathlib import Path
from typing import Any

import pytest

from scmd.common.schemas import ABLATIONS
from scmd.report import queries as Q
from scmd.report.render import (GENERATED_AT_MARK, PAGE_COMPARE, PAGE_MAIN, PAGE_MD,
                                PAGE_SCOREBOARD, REFRESH_SECONDS, external_urls, render,
                                stable_text)
from scmd.train.metrics import EvalKey, MetricStore, synthetic_run

from test_report_queries import build, prov, step, view

NUM_RE = re.compile(r'<span class="num" data-k="([^"]+)" data-v="([^"]*)">')
H1_RE = re.compile(r'<h1>.*?(<span class="badge [^"]+">[^<]+</span>)', re.S)


def _project_badge(html: str) -> str:
    """The ONE badge that states the project's evidence status — the one in the `<h1>`.

    Not a grep over the whole page: the modules table legitimately badges each stage, so a page with
    one green stage and one INCOMPLETE stage contains a green badge and must still say INCOMPLETE at
    the top. The claim `[S13]` makes is about the headline badge.
    """
    m = H1_RE.search(html)
    assert m, "no status badge in the page header"
    return m.group(1)


SVG_RE = re.compile(
    r'data-k="(series\.[^"]+)" data-lo="([^"]*)" data-hi="([^"]*)" data-mean="([^"]*)" '
    r'data-n="(\d+)"')


# ══ fixtures ═════════════════════════════════════════════════════════════════════════════════════
def full_store(tmp: Path, *, run_id: str = "smoke-scmd", n_steps: int = 400) -> Path:
    """A run with everything a page draws: series, evals, a naive cell, five ablations, a lease,
    an intruder event and a declared-then-decided R4 comparison."""
    db, runs = tmp / "m.sqlite3", tmp / "runs"
    store = MetricStore(db, runs_root=runs)
    try:
        synthetic_run(store, run_id=run_id, n_steps=n_steps, eval_every=100)
        # n = k = 32: the cell that LOOKS legitimate. `[S15]` blocks the `naive` label, not this.
        store.log_eval(run_id, EvalKey("pass@32", "file"), 0.51, step=n_steps - 1, n=32,
                       estimator="chen2021codex", now=1.7e9)
        for ab, val in (("headline", 0.40), ("deps_removed", 0.03), ("gold_only", 0.55),
                        ("base_shuffled", 0.39), ("names_opaque", 0.33)):
            store.log_eval(run_id, EvalKey("pass@1", "file", ab), val, step=n_steps - 1, n=64,
                           estimator="chen2021codex", now=1.7e9)
        store.log_eval(run_id, "proof_len_mean", 42.0, step=n_steps - 1, now=1.7e9)
        store.log_eval(run_id, "afp", 2.4, step=n_steps - 1, now=1.7e9)
        store.record_lease("gpu0", run_id=run_id, host="test", pid=4242, now=1.7e9)
        store.record_intruder(run_id, pid=99, name="ollama", vram_mb=1024.0, now=1.7e9)
        store.declare_comparison("r4-pilot", arm_a=run_id, arm_b="ar-arm", metric="pass@1/file",
                                 rule={"mcnemar_p_max": 0.01, "pass1_gap_pp_min": 2.0},
                                 git_sha="0" * 40, now=1.7e9)
        store.decide_comparison("r4-pilot", "inconclusive", evidence={"mcnemar_p": 0.34},
                                now=1.7e9 + 10)
    finally:
        store.close()
    return db


def reports_dir(tmp: Path, *, statuses: dict[str, str]) -> Path:
    """A synthetic `reports/` tree, so the badge can be exercised against evidence this test owns
    rather than against whatever the repo happens to have committed today."""
    d = tmp / "reports"
    d.mkdir(exist_ok=True)
    for stage, status in statuses.items():
        failed = 1 if status == "RED" else 0
        (d / f"{stage}-M9-thing.json").write_text(json.dumps({
            "stage": stage, "module": "M9", "module_name": "thing", "title": "a thing",
            "status": status, "status_reasons": [] if status == "green" else ["synthetic"],
            "evidence_id": "0" * 16,
            "gate": {"required_tiers": ["unit"], "required_measurements": []},
            "tests": {"totals": {"passed": 3, "failed": failed, "xfailed": 0, "xpassed": 0,
                                 "errors": 0},
                      "by_tier": {"unit": {"passed": 3, "failed": failed}},
                      "not_run": [{"tier": "lean", "reason_code": "tier-not-selected",
                                   "nodeid": "tests/unit/x.py::y"}]},
            "measurements": [], "gaps": [],
            "provenance": {"runs": [{"host": "test", "python": "3.12", "platform": "linux",
                                     "tiers_executed": ["unit"], "started_at": "2026-01-01T00:00Z",
                                     "attestation": {"host": {"hostname": "test"}}}]},
        }), encoding="utf-8")
    return d


def pages(tmp: Path, **kw: Any) -> dict[str, str]:
    with view(tmp, **kw) as v:
        return dict(render(v, live=False, generated_at="2026-01-01T00:00:00.000Z").pages)


# ══ THE test: numbers parsed back out of the HTML ════════════════════════════════════════════════
def test_every_series_chart_draws_the_envelope_sql_reports(tmp_path):
    """The chart's own claim about what it drew, against `MIN`/`MAX`/`AVG`/`COUNT` over the same
    rows. Sixteen columns, checked one by one, with the downsampling in between."""
    db = full_store(tmp_path)
    html = pages(tmp_path)[PAGE_MAIN]
    con = sqlite3.connect(db)
    found = dict()
    for key, lo, hi, mean, n in SVG_RE.findall(html):
        found[key] = (lo, hi, mean, int(n))
    # `ptr_frac_gold` is drawn as a reference line on the pointer chart rather than as a band of
    # its own, so 14 of the 15 reduced columns carry a chart.
    drawn = set(Q.SERIES_COLUMNS) - {"ptr_frac_gold"}
    assert {k.split(".")[-1] for k in found} == drawn
    for col in sorted(drawn):
        key = f"series.smoke-scmd.{col}"
        lo, hi, mean, n = found[key]
        want = con.execute(
            f"SELECT MIN({col}), MAX({col}), AVG({col}), COUNT({col}) FROM step_metric "
            "WHERE run_id='smoke-scmd'").fetchone()
        assert float(lo) == want[0], col
        assert float(hi) == want[1], col
        assert float(mean) == pytest.approx(want[2], abs=1e-9), col
        assert n == want[3], col
    con.close()


def test_every_scalar_on_the_page_equals_a_direct_sql_query(tmp_path):
    """The other half: the numbers that are printed as text rather than drawn.

    Parsed back out of the rendered markup by the `data-k`/`data-v` convention, which is why that
    convention exists. A key here is a contract — renaming one is a test failure by design.
    """
    db = full_store(tmp_path)
    html = pages(tmp_path)[PAGE_MAIN]
    got = dict(NUM_RE.findall(html))
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    last = con.execute("SELECT * FROM step_metric WHERE run_id='smoke-scmd' ORDER BY step DESC "
                       "LIMIT 1").fetchone()
    n_steps = con.execute("SELECT COUNT(*) FROM step_metric WHERE run_id='smoke-scmd'").fetchone()[0]
    run = con.execute("SELECT * FROM run WHERE run_id='smoke-scmd'").fetchone()
    con.close()

    assert int(got["run.smoke-scmd.n_steps"]) == n_steps
    assert float(got["run.smoke-scmd.loss_last"]) == last["loss"]
    assert int(got["run.smoke-scmd.epoch"]) == last["epoch"]
    assert float(got["run.smoke-scmd.step_ms"]) == last["step_ms"]
    assert float(got["run.smoke-scmd.tok_per_s"]) == last["tok_per_s"]
    assert float(got["run.smoke-scmd.vram_peak_gb"]) == last["vram_peak_gb"]
    assert float(got["run.smoke-scmd.clip_norm"]) == run["clip_norm"]
    assert int(got["run.smoke-scmd.n_params"]) == run["n_params"]


def test_the_scoreboard_cells_equal_the_eval_rows_they_came_from(tmp_path):
    db = full_store(tmp_path)
    html = pages(tmp_path)[PAGE_SCOREBOARD]
    got = dict(NUM_RE.findall(html))
    con = sqlite3.connect(db)
    # The LATEST value per name, which is what the scoreboard shows: `synthetic_run` writes pass@1
    # every 100 steps, and comparing against every historical row would be holding the page to
    # numbers it is right not to display.
    for name, value, n in con.execute(
            "SELECT name, value, n FROM eval_metric WHERE run_id='smoke-scmd' AND "
            "metric LIKE 'pass@%' AND step = (SELECT MAX(step) FROM eval_metric e2 WHERE "
            "e2.run_id='smoke-scmd' AND e2.name = eval_metric.name)"):
        assert float(got[f"passk.smoke-scmd.{name}"]) == value
        assert int(got[f"passk.smoke-scmd.{name}.n"]) == n
    con.close()
    for ab in ABLATIONS:
        assert f"ablation.smoke-scmd.{ab}" in got


def test_no_number_on_a_page_is_unparseable(tmp_path):
    """A `nan`, an `inf` or an empty numeric attribute reaching the page means a formatter was
    bypassed somewhere, and the next reader would have to guess which number is wrong."""
    full_store(tmp_path)
    for name, text in pages(tmp_path).items():
        for key, value in NUM_RE.findall(text):
            if value == "":
                continue                       # deliberately absent: rendered as an em dash
            assert "nan" not in value.lower() and "inf" not in value.lower(), (name, key, value)
            float(value) if not value.lstrip("-").replace(".", "").isalpha() else None


# ══ the badge ════════════════════════════════════════════════════════════════════════════════════
def test_a_green_badge_cannot_render_for_an_incomplete_manifest(tmp_path):
    """`[S13].do_not_proceed_if`, on the rendered bytes.

    INCOMPLETE means a required capability did not run. Rendering it as green would defeat the whole
    honesty scheme P0 built, on the surface most people actually read.
    """
    full_store(tmp_path)
    green_only = reports_dir(tmp_path, statuses={"S1": "green", "S2": "green"})
    assert (_project_badge(pages(tmp_path, reports_dir=green_only)[PAGE_MAIN])
            == '<span class="badge ok">green</span>')

    mixed = reports_dir(tmp_path, statuses={"S1": "green", "S2": "INCOMPLETE"})
    html = pages(tmp_path, reports_dir=mixed)[PAGE_MAIN]
    assert _project_badge(html) == '<span class="badge warn">INCOMPLETE</span>'
    assert "badge ok" not in _project_badge(html)


def test_a_red_stage_makes_every_page_say_red(tmp_path):
    full_store(tmp_path)
    red = reports_dir(tmp_path, statuses={"S1": "green", "S2": "RED"})
    for name, text in pages(tmp_path, reports_dir=red).items():
        if name == PAGE_MD:
            assert "**status: RED**" in text
        else:
            assert _project_badge(text) == '<span class="badge bad">RED</span>'


def test_render_has_no_parameter_that_could_carry_a_status(tmp_path):
    """The structural half of the same property. A `green: bool` argument is all it would take for
    the badge to become something a caller decides, and caveat §5 says derive it from the computed
    status instead."""
    params = set(inspect.signature(render).parameters) - {"view"}
    assert params == {"live", "run_ids", "generated_at"}


def test_an_unknown_status_raises_rather_than_picking_a_colour(tmp_path):
    from scmd.report.render import _status_badge

    with pytest.raises(ValueError, match="not one of"):
        _status_badge("probably fine")


def test_a_committed_status_that_disagrees_with_the_derivation_is_shown(tmp_path):
    """A report claiming green whose own counts say otherwise must not be quietly downgraded OR
    quietly trusted: both numbers are rendered, because a disagreement means the committed report
    was produced by a different rule than this one."""
    full_store(tmp_path)
    d = tmp_path / "reports"
    d.mkdir(exist_ok=True)
    (d / "S3-M9-thing.json").write_text(json.dumps({
        "stage": "S3", "module": "M9", "status": "green", "status_reasons": [],
        "gate": {"required_tiers": ["unit", "lean"], "required_measurements": []},
        "tests": {"totals": {"passed": 3, "failed": 0}, "by_tier": {}, "not_run": []},
        "measurements": [], "gaps": [],
        "provenance": {"runs": [{"host": "test", "tiers_executed": ["unit"]}]},
    }), encoding="utf-8")
    html = pages(tmp_path, reports_dir=d)[PAGE_MAIN]
    assert "committed green / derived INCOMPLETE" in html
    assert _project_badge(html) == '<span class="badge warn">INCOMPLETE</span>'


# ══ external URLs ════════════════════════════════════════════════════════════════════════════════
def test_no_page_contains_an_external_url_in_either_mode(tmp_path):
    """`[S13].external_urls_max = 0`. node1 may be egress-restricted, and a report committed in 2026
    must still render in 2036 — including the stylesheet, which is inlined into every page and is
    therefore part of what this scans."""
    full_store(tmp_path)
    with view(tmp_path) as v:
        for live in (True, False):
            site = render(v, live=live, generated_at="2026-01-01T00:00:00.000Z")
            for name, text in site.pages.items():
                assert external_urls(text) == [], (name, live, external_urls(text)[:5])


# ══ live vs frozen ═══════════════════════════════════════════════════════════════════════════════
def test_live_and_frozen_differ_only_in_the_refresh_tag_and_the_mode_word(tmp_path):
    """`freeze()` runs the SAME `render()`. If the two modes could diverge further, the committed
    report and the dashboard would be two claims about one run."""
    full_store(tmp_path)
    with view(tmp_path) as v:
        live = render(v, live=True, generated_at="X").pages[PAGE_MAIN]
        frozen = render(v, live=False, generated_at="X").pages[PAGE_MAIN]
    assert f'<meta http-equiv="refresh" content="{REFRESH_SECONDS}">' in live
    assert '<meta http-equiv="refresh"' not in frozen
    diff = [ln for ln in live.splitlines() if ln not in frozen.splitlines()]
    assert len(diff) <= 3, diff[:6]


def test_the_meta_refresh_is_the_entire_live_mechanism(tmp_path):
    """No script, no socket, no poller. The failure mode of a reloading page is that it reloads."""
    full_store(tmp_path)
    with view(tmp_path) as v:
        live = render(v, live=True, generated_at="X").pages[PAGE_MAIN]
    assert "<script" not in live.lower() and "websocket" not in live.lower()
    assert "onclick" not in live.lower() and "onload" not in live.lower()


# ══ the one timestamp ════════════════════════════════════════════════════════════════════════════
def test_exactly_one_line_per_page_carries_a_clock_reading(tmp_path):
    """Byte-stability is asserted over everything else, so "everything else" has to be everything
    else: a second clock line anywhere would make a committed report churn on every re-render."""
    full_store(tmp_path)
    stamp = "2026-01-01T00:00:00.000Z"
    for name, text in pages(tmp_path).items():
        carriers = [ln for ln in text.splitlines() if stamp in ln]
        assert carriers, name
        # ONE field, `scmd-generated-at`. An HTML page prints it twice — machine-readable in the
        # head, human-readable in the header — and both are the same field carrying the same value,
        # which is what lets `stable_text` remove every clock reading by removing that one field.
        assert all(GENERATED_AT_MARK in ln for ln in carriers), (name, carriers)
        assert len(carriers) <= 2, (name, carriers)
        assert stamp not in stable_text(text)


def test_two_renders_at_different_wall_clocks_are_byte_identical(tmp_path):
    """The in-process half of `[S13].byte_stable`. The cross-process half needs a second
    interpreter and lives in `test_report_freeze.py`."""
    full_store(tmp_path)
    with view(tmp_path) as v:
        a = render(v, live=False, generated_at="2026-01-01T00:00:00.000Z")
        b = render(v, live=False, generated_at="2031-07-04T12:34:56.789Z")
    for name in a.pages:
        assert stable_text(a.pages[name]) == stable_text(b.pages[name]), name
    assert a.digest() == b.digest()


def test_an_age_is_measured_against_the_store_and_not_against_the_render(tmp_path):
    """The subtle half of byte-stability: heartbeat AGE is a number that changes every second if it
    is read from the clock, and it appears on the page."""
    full_store(tmp_path)
    with view(tmp_path) as v1, view(tmp_path, now=None) as v2:
        assert (stable_text(render(v1, live=False).pages[PAGE_MAIN])
                == stable_text(render(v2, live=False).pages[PAGE_MAIN]))


# ══ degenerate stores ════════════════════════════════════════════════════════════════════════════
def _empty(tmp: Path) -> None:
    build(tmp, steps=[])


def _single(tmp: Path) -> None:
    build(tmp, steps=[step(0)])


def _gap(tmp: Path) -> None:
    build(tmp, steps=[step(i) for i in range(50)] + [step(i) for i in range(9000, 9050)])


def _zero_variance(tmp: Path) -> None:
    build(tmp, steps=[step(i, loss=1.0, grad=1.0) for i in range(60)])


def _in_progress(tmp: Path) -> None:
    db, runs = build(tmp, steps=[step(i) for i in range(3)])
    st = MetricStore(db, runs_root=runs)
    try:
        st.heartbeat("r0", now=1.7e9 + 5)
    finally:
        st.close()


def _non_finite(tmp: Path) -> None:
    from test_report_queries import _insert_raw_step

    db, _runs = build(tmp, steps=[step(i) for i in range(30)])
    _insert_raw_step(db, step_no=31, loss=float("inf"), grad_norm_preclip=float("-inf"))


def _nan(tmp: Path) -> None:
    """A NaN can only exist in a NULLABLE column — SQLite stores NaN as NULL and the `NOT NULL`
    columns refuse the write — so the case the renderer has to survive is a t-bucket and a pointer
    fraction that are silently absent for one step."""
    from test_report_queries import _insert_raw_step

    db, _runs = build(tmp, steps=[step(i) for i in range(25)])
    _insert_raw_step(db, step_no=26, loss_t0=float("nan"), ptr_frac_pred=float("nan"))


def _no_runs_at_all(tmp: Path) -> None:
    MetricStore(tmp / "m.sqlite3", runs_root=tmp / "runs").close()


@pytest.mark.parametrize("make", [_empty, _single, _gap, _zero_variance, _in_progress,
                                  _non_finite, _nan, _no_runs_at_all],
                         ids=["zero-row", "single-row", "step-gap", "zero-variance",
                              "in-progress", "non-finite", "nan", "no-runs"])
def test_every_degenerate_store_renders(make, tmp_path):
    """The exit criterion, and the reason it is first among them: these are the COMMON case during
    development, and a dashboard that crashes on the first thirty seconds of a run is one nobody
    opens during the window when it matters most."""
    make(tmp_path)
    out = pages(tmp_path)
    assert set(out) == {PAGE_MAIN, PAGE_COMPARE, PAGE_SCOREBOARD, PAGE_MD}
    for name, text in out.items():
        assert text.strip()
        assert "Traceback" not in text
        assert external_urls(text) == []
        if name != PAGE_MD:
            assert text.startswith("<!doctype html>") and text.rstrip().endswith("</html>")


# ══ the views ════════════════════════════════════════════════════════════════════════════════════
def test_the_naive_cell_is_badged_and_its_row_never_says_unbiased(tmp_path):
    """Caveat §7. The dashboard is where a number gets quoted from, so this is the second place the
    rule has to hold — and the word is suppressed in the CELL, not on the page, because the other
    cells are estimated at n = 64 and are entitled to it."""
    full_store(tmp_path)
    html = pages(tmp_path)[PAGE_SCOREBOARD]
    rows = re.findall(r"<tr>(.*?)</tr>", html, flags=re.S)
    naive = [r for r in rows if "pass@32" in r]
    assert naive, "the naive cell is not on the page at all"
    for r in naive:
        assert "unbiased" not in r
        assert 'class="badge bad">naive n = k' in r
    honest = [r for r in rows if "pass@1" in r and "pass@32" not in r]
    assert any("unbiased" in r for r in honest), (
        "no legitimate cell says `unbiased` — the suppression would then be untested")


def test_the_five_ablations_are_rendered_with_deps_removed_first_and_red_when_it_fails(tmp_path):
    db, runs = tmp_path / "m.sqlite3", tmp_path / "runs"
    store = MetricStore(db, runs_root=runs)
    try:
        store.open_run(prov("r0"), now=1.7e9)
        store.log_step("r0", step(0))
        for ab, val in (("headline", 0.40), ("deps_removed", 0.38)):
            store.log_eval("r0", EvalKey("pass@1", "file", ab), val, step=0, n=64,
                           estimator="chen2021codex", now=1.7e9)
    finally:
        store.close()
    html = pages(tmp_path)[PAGE_SCOREBOARD]
    order = [html.index(f"ablation.r0.{ab}") for ab in ABLATIONS if f"ablation.r0.{ab}" in html]
    assert len(order) == len(ABLATIONS), "the table is fixed: five rows, present or not"
    assert html.index("ablation.r0.deps_removed") == min(order), (
        "deps_removed must be the first row — it is `[S17]`'s condition 1 and the only ablation "
        "with a pass/fail")
    assert '<span class="badge bad">fail</span>' in html


def test_the_compare_page_renders_inconclusive_as_a_verdict(tmp_path):
    """`inconclusive` is a first-class verdict, not a failure to decide. A UI offering only
    pass/fail quietly converts one into the other."""
    full_store(tmp_path)
    html = pages(tmp_path)[PAGE_COMPARE]
    assert '<span class="badge warn">inconclusive</span>' in html
    assert "equal params" in html and "equal FLOPs" in html and "equal epochs" in html
    assert "token presentations" in html, "the x-axis must be token presentations, not steps"
    assert "rule.r4-pilot.mcnemar_p_max" in html and "0.01" in html
    assert "declared at" in html and "1970" not in html
    assert "du2026a3" in html or "weaker of the two" in html


def test_the_compare_page_says_when_no_comparison_was_declared(tmp_path):
    _single(tmp_path)
    html = pages(tmp_path)[PAGE_COMPARE]
    assert "No comparison has been declared" in html


def test_the_modules_view_shows_not_run_distinctly_and_names_the_host(tmp_path):
    """Caveat §8: a module page showing 184 green ticks without saying they came from a host with no
    Lean is the exact failure the tier system exists to prevent, reintroduced at the presentation
    layer."""
    full_store(tmp_path)
    d = reports_dir(tmp_path, statuses={"S1": "green"})
    html = pages(tmp_path, reports_dir=d)[PAGE_MAIN]
    assert 'class="notrun lean"' in html
    assert "module.S1.lean.not_run" in html and "module.S1.unit.passed" in html
    assert re.search(r"module\.S1\.lean\.not_run\" data-v=\"1\"", html)
    # the host travels with the counts, in the same row
    row = next(r for r in re.findall(r"<tr>(.*?)</tr>", html, flags=re.S)
               if "module.S1.passed" in r)
    assert "test" in row, "the host must travel in the same row as the counts, never aggregated"


def test_the_risk_view_lists_every_risk_with_its_instrument(tmp_path):
    full_store(tmp_path)
    html = pages(tmp_path)[PAGE_MAIN]
    for rid in [f"R{i}" for i in range(1, 16)]:
        assert f"<td>{rid}</td>" in html
    assert "grad_norm_preclip" in html and "ptr_frac_pred" in html and "proof_len_mean" in html
    assert "no live instrument" in html


def test_the_reference_lines_carry_the_pinned_values_from_gates_toml(tmp_path):
    """§5.4's measured MFU as a reference line, and `[S9]`'s re-pinned ms/step beside the measured
    one. A transcribed 135.7 would still be drawn beside a 341.9 ms run."""
    full_store(tmp_path)
    html = pages(tmp_path)[PAGE_MAIN]
    s9 = Q.thresholds(Q.load_gates(), "S9")
    assert f"ref {s9['pilot_step_ms']:g}" in html or str(s9["pilot_step_ms"]) in html
    assert "§2.2 [m] 0.33" in html
    assert "R8 · 5 × baseline" in html


def test_the_registry_shows_heartbeat_age_and_the_gpu_lease(tmp_path):
    full_store(tmp_path)
    html = pages(tmp_path)[PAGE_MAIN]
    assert "heartbeat age" in html and "lease.gpu0.pid" in html
    assert "intruder" in html, "a VRAM intruder event belongs beside the MFU it degraded"


def test_the_markdown_twin_carries_the_same_headline_numbers(tmp_path):
    """`report.md` is a second SERIALISATION of one view model, not a second renderer: it reads the
    same objects in the same call, so the two cannot describe different runs."""
    full_store(tmp_path)
    out = pages(tmp_path)
    md, html = out[PAGE_MD], out[PAGE_MAIN]
    got = dict(NUM_RE.findall(html))
    assert f"{int(got['run.smoke-scmd.n_steps']):,}" in md
    assert "smoke-scmd" in md and "| risk | state | reading |" in md
    for rid in ("R8", "R9", "R10", "R15"):
        assert rid in md
