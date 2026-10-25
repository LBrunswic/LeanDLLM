"""The committed v6 view-build pipelines stamp what their outputs were made from.

`tools/measure/cst2k_release.py base` stamps an artifact's provenance from its inputs since
b41c872 (`database.corpus`/`format` from the release MANIFEST, `token_table.made_by` from
`--tokens-made-by`, default null). A pipeline that runs the pre-b41c872 tool, or never passes the
flag, re-stamps the artifact with v5e literals or with nothing (V15-06: `dv_pipeline.sh` defaulted
REPO to the pre-fix e2-data tree and its base step passed no `--tokens-made-by`).
"""
from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DV = REPO / "doc" / "v6-view-build-2026-10-19" / "pipelines" / "dv_pipeline.sh"
FIX_COMMIT = "b41c872"


def _base_step(text: str) -> str:
    m = re.search(r"^run base .*?(?<!\\)\n", text, flags=re.MULTILINE | re.DOTALL)
    assert m, "dv_pipeline.sh has no `run base` step"
    return m.group(0)


def test_dv_pipeline_stamps_provenance():
    text = DV.read_text(encoding="utf-8")
    base = _base_step(text)
    assert "--tokens-made-by" in base, (
        "dv_pipeline.sh's base step passes no --tokens-made-by: the artifact's token_table.made_by "
        "would be null")
    assert "wp-e2-data" not in re.search(r"^REPO=.*$", text, flags=re.MULTILINE).group(0), (
        "dv_pipeline.sh defaults REPO to the e2-data tree, whose cst2k_release.py predates "
        f"{FIX_COMMIT}")
    assert f"merge-base --is-ancestor {FIX_COMMIT}" in text, (
        f"dv_pipeline.sh does not refuse a REPO whose HEAD lacks {FIX_COMMIT}")


def _run_dv(tmp_path: Path, repo: str | None) -> subprocess.CompletedProcess:
    """Run the real script, hermetically: its scratch roots point into `tmp_path`, no step is
    selected, and the WP-A gate it waits on reads as failed. A regressed REPO guard then fails this
    test inside `tmp_path` instead of writing node1's dv logs and launching the census scope."""
    env = {k: v for k, v in os.environ.items() if k != "REPO"}
    env["HOME"] = str(tmp_path)
    env["DV_PIPELINE_VIEW_ROOT"] = str(tmp_path / "view")
    env["DV_PIPELINE_DV_ROOT"] = str(tmp_path / "dv")
    env["STEPS"] = "none"
    gate = tmp_path / "view" / "logs" / "pipeline.log"
    gate.parent.mkdir(parents=True, exist_ok=True)
    gate.write_text("chain2 start\nchain2: refit failed\n", encoding="utf-8")
    if repo is not None:
        env["REPO"] = repo
    return subprocess.run(["bash", str(DV)], cwd=tmp_path, env=env, capture_output=True,
                          text=True, timeout=60)


def test_dv_pipeline_refuses_a_missing_or_pre_fix_repo_before_writing_anything(tmp_path):
    r = _run_dv(tmp_path, None)
    assert r.returncode != 0 and "REPO" in r.stderr, r.stderr
    pre = tmp_path / "pre-fix"
    pre.mkdir()
    for args in (["init", "-q"], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q",
                                  "--allow-empty", "-m", "x"]):
        subprocess.run(["git", "-C", str(pre), *args], check=True, capture_output=True)
    r = _run_dv(tmp_path, str(pre))
    assert r.returncode != 0 and FIX_COMMIT in r.stderr, r.stderr
    assert not (pre / "scmd").exists() and not (tmp_path / "dv").exists()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["pre-fix", "view"]
