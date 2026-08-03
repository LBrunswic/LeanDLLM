"""Freezing, verifying, and the byte-stability the audit trail depends on.

`[S13].byte_stable` is not a tidiness preference. `tools/scoreboard.py verify` re-derives every
committed report on every reports-touching commit, and a renderer whose output moved on its own
would make that diff noisy forever — at which point people stop reading it, and the one mechanism
that catches an edited number stops working.

The in-process half (two renders, two wall clocks, identical bytes) is in `test_report_render.py`.
The half that matters more is here and is marked `cpu_int`, because it needs a SECOND INTERPRETER:
two renders in one process share every module cache, the hash seed, the import order and the
already-parsed `gates.toml`, so the failures byte-stability exists to catch — a `set` iterated into
the output, a `dict` ordered by hash, a path resolved differently, a clock read in a second place —
all survive an in-process comparison and none survives a subprocess with a different
`PYTHONHASHSEED`.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from scmd.report import freeze as F
from scmd.report.cli import main as cli_main
from scmd.report.render import PAGE_MAIN, PAGE_MD, render, stable_text
from scmd.train.metrics import MetricStore

from test_report_queries import build, step, view

REPO = Path(__file__).resolve().parents[2]


def frozen(tmp: Path, **kw) -> tuple[Path, F.FreezeResult]:
    build(tmp, steps=[step(i, loss=1.0 / (1 + i)) for i in range(120)])
    out = tmp / "out"
    with view(tmp) as v:
        res = F.freeze(v, out, **kw)
    return out, res


# ══ what freezing writes ═════════════════════════════════════════════════════════════════════════
def test_freeze_writes_the_pages_the_manifest_and_the_csv(tmp_path):
    out, res = frozen(tmp_path)
    assert set(res.files) == {"report.html", "report.md", "compare.html", "scoreboard.html",
                              F.MANIFEST, F.CSV_NAME}
    for name in res.files:
        assert (out / name).exists() and (out / name).stat().st_size > 0


def test_freeze_is_render_with_live_false_and_not_a_second_code_path(tmp_path):
    """If the two could diverge, the committed report and the dashboard would be two claims about
    one run with nothing to adjudicate between them."""
    out, _res = frozen(tmp_path, generated_at="2026-01-01T00:00:00.000Z")
    with view(tmp_path) as v:
        direct = render(v, live=False, generated_at="2026-01-01T00:00:00.000Z")
    for name, text in direct.pages.items():
        assert (out / name).read_text(encoding="utf-8") == text
    assert "refresh" not in (out / PAGE_MAIN).read_text(encoding="utf-8")


def test_the_manifest_carries_the_evidence_status_and_the_page_digests(tmp_path):
    out, res = frozen(tmp_path)
    m = json.loads((out / F.MANIFEST).read_text(encoding="utf-8"))
    assert m["freeze_schema"] == F.FREEZE_SCHEMA
    assert m["pages"] == dict(res.page_digests)
    assert m["digest"] == res.digest
    assert m["evidence"]["status"] in ("green", "INCOMPLETE", "RED")
    assert m["runs"][0]["run_id"] == "r0"


def test_two_freezes_at_different_wall_clocks_produce_the_same_digest(tmp_path):
    """The committed artifact must not churn. The stamp lines differ; nothing else does."""
    build(tmp_path, steps=[step(i) for i in range(30)])
    with view(tmp_path) as v:
        a = F.freeze(v, tmp_path / "a", generated_at="2026-01-01T00:00:00.000Z")
        b = F.freeze(v, tmp_path / "b", generated_at="2031-12-31T23:59:59.999Z")
    assert a.digest == b.digest
    for name in a.page_digests:
        left = (tmp_path / "a" / name).read_text(encoding="utf-8")
        right = (tmp_path / "b" / name).read_text(encoding="utf-8")
        assert left != right, "the frozen page should still SAY when it was frozen"
        assert stable_text(left) == stable_text(right)


def test_verify_is_quiet_on_an_unchanged_store_and_names_the_page_that_moved(tmp_path):
    """A diff that is always noisy is a diff nobody reads; a diff that never fires is worse."""
    out, _res = frozen(tmp_path)
    with view(tmp_path) as v:
        assert F.verify(v, out).ok

    writer = MetricStore(tmp_path / "m.sqlite3", runs_root=tmp_path / "runs")
    try:
        writer.log_step("r0", step(500, loss=99.0))
    finally:
        writer.close()
    with view(tmp_path) as v:
        res = F.verify(v, out)
    assert not res.ok
    assert PAGE_MAIN in res.changed
    assert PAGE_MAIN in res.report() and "changed" in res.report()


def test_verify_without_a_manifest_says_what_is_missing(tmp_path):
    build(tmp_path, steps=[step(0)])
    with view(tmp_path) as v, pytest.raises(FileNotFoundError, match="nothing to verify"):
        F.verify(v, tmp_path / "nowhere")


def test_the_csv_row_matches_the_store_and_uses_unix_line_endings(tmp_path):
    """`\\r\\n` is csv's default terminator and would make the file differ between platforms — the
    least interesting way imaginable to break byte-stability."""
    build(tmp_path, steps=[step(i, loss=2.0, grad=0.5 + i) for i in range(10)])
    with view(tmp_path) as v:
        text = F.summary_csv(v)
        rv = v.run_view("r0")
    assert "\r" not in text
    header, row = text.strip().splitlines()
    cells = dict(zip(header.split(","), row.split(",")))
    assert cells["run_id"] == "r0" and int(cells["n_steps"]) == 10
    assert float(cells["grad_norm_max"]) == rv.series["grad_norm_preclip"].hi == 9.5
    assert float(cells["loss_min"]) == 2.0


def test_an_absent_scalar_is_an_empty_csv_cell_and_not_a_zero(tmp_path):
    build(tmp_path, steps=[step(0)])                     # no vram, no pointer fraction
    with view(tmp_path) as v:
        header, row = F.summary_csv(v).strip().splitlines()
    cells = dict(zip(header.split(","), row.split(",")))
    assert cells["vram_peak_gb"] == "" and cells["ptr_frac_pred_last"] == ""


# ══ the CLI ══════════════════════════════════════════════════════════════════════════════════════
def test_the_cli_freezes_verifies_and_exits_zero(tmp_path):
    build(tmp_path, steps=[step(i) for i in range(20)])
    args = ["--db", str(tmp_path / "m.sqlite3"), "--runs-root", str(tmp_path / "runs")]
    assert cli_main([*args, "freeze", "--out", str(tmp_path / "out")]) == 0
    assert cli_main([*args, "verify", str(tmp_path / "out")]) == 0
    assert cli_main([*args, "digest"]) == 0

    writer = MetricStore(tmp_path / "m.sqlite3", runs_root=tmp_path / "runs")
    try:
        writer.log_step("r0", step(21, loss=7.0))
    finally:
        writer.close()
    assert cli_main([*args, "verify", str(tmp_path / "out")]) == 1, (
        "verify must exit non-zero when a page moved, or a CI step could not use it")


def test_the_cli_renders_a_store_with_no_runs_at_all(tmp_path):
    """Exit 0 on the emptiest possible store — the state of `$data_root` before the first run."""
    MetricStore(tmp_path / "m.sqlite3", runs_root=tmp_path / "runs").close()
    args = ["--db", str(tmp_path / "m.sqlite3"), "--runs-root", str(tmp_path / "runs")]
    assert cli_main([*args, "freeze", "--out", str(tmp_path / "out")]) == 0
    assert cli_main([*args, "verify", str(tmp_path / "out")]) == 0


# ══ byte-stability across processes ══════════════════════════════════════════════════════════════
@pytest.mark.cpu_int
def test_a_second_interpreter_renders_the_same_bytes(tmp_path):
    """`[S13].byte_stable`, measured the only way it means anything.

    A different `PYTHONHASHSEED` is the point: it reorders every `set` iteration and every
    hash-ordered `dict` in the process. If any of that reached the output, this fails and the
    in-process comparison would not have.
    """
    build(tmp_path, steps=[step(i, loss=1.0 / (1 + i)) for i in range(200)])
    db, runs = tmp_path / "m.sqlite3", tmp_path / "runs"
    with view(tmp_path) as v:
        here = render(v, live=False).digest()

    seen = {here}
    for seed in ("1", "7"):
        proc = subprocess.run(
            [sys.executable, "-m", "scmd.report.cli", "--db", str(db), "--runs-root", str(runs),
             "digest"],
            cwd=str(REPO), env={**os.environ, "PYTHONPATH": str(REPO), "PYTHONHASHSEED": seed},
            capture_output=True, text=True, timeout=600)
        assert proc.returncode == 0, proc.stderr[-2000:]
        seen.add(proc.stdout.strip().splitlines()[-1])
    assert len(seen) == 1, f"three renders produced {len(seen)} distinct digests: {seen}"


@pytest.mark.cpu_int
def test_the_frozen_bytes_themselves_match_across_processes(tmp_path):
    """The digest is over `stable_text`, so this checks the digest is not hiding a difference: the
    two processes' page bytes are compared directly, with only the stamp lines removed."""
    build(tmp_path, steps=[step(i) for i in range(60)])
    db, runs = tmp_path / "m.sqlite3", tmp_path / "runs"
    with view(tmp_path) as v:
        F.freeze(v, tmp_path / "here", generated_at="2026-01-01T00:00:00.000Z")
    proc = subprocess.run(
        [sys.executable, "-m", "scmd.report.cli", "--db", str(db), "--runs-root", str(runs),
         "freeze", "--out", str(tmp_path / "there")],
        cwd=str(REPO), env={**os.environ, "PYTHONPATH": str(REPO), "PYTHONHASHSEED": "3"},
        capture_output=True, text=True, timeout=600)
    assert proc.returncode == 0, proc.stderr[-2000:]
    for name in (PAGE_MAIN, PAGE_MD, "compare.html", "scoreboard.html"):
        left = (tmp_path / "here" / name).read_text(encoding="utf-8")
        right = (tmp_path / "there" / name).read_text(encoding="utf-8")
        assert stable_text(left) == stable_text(right), name
    assert ((tmp_path / "here" / F.CSV_NAME).read_text(encoding="utf-8")
            == (tmp_path / "there" / F.CSV_NAME).read_text(encoding="utf-8"))
