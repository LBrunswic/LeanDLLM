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


def _run_dv(tmp_path: Path, repo: str | None, extra: dict | None = None) -> subprocess.CompletedProcess:
    """Run the real script, hermetically: its scratch roots point into `tmp_path`, no step is
    selected, and the WP-A gate it waits on reads as failed. A regressed REPO guard then fails this
    test inside `tmp_path` instead of writing node1's dv logs and launching the census scope."""
    env = {k: v for k, v in os.environ.items() if k != "REPO"}
    env["HOME"] = str(tmp_path)
    env["DV_PIPELINE_VIEW_ROOT"] = str(tmp_path / "view")
    env["DV_PIPELINE_DV_ROOT"] = str(tmp_path / "dv")
    env["STEPS"] = "none"
    # the gate (WP-P4, v6b): WP-O's v6b pipeline log, read as STOPPED
    gate = tmp_path / "view" / "logs-v6b" / "pipeline.log"
    gate.parent.mkdir(parents=True, exist_ok=True)
    gate.write_text("build-encode rc 0\nsplits-encode rc 1\nchain STOPPED at splits-encode (rc 1)\n",
                    encoding="utf-8")
    env.update(extra or {})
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


# ── WP-P4 (2026-10-25): the pipeline re-targeted at v6b ───────────────────────────────────────────
def _steps(text: str) -> tuple[list[str], list[str]]:
    default = re.search(r'^STEPS=\$\{STEPS:-"([^"]+)"\}', text, flags=re.MULTILINE).group(1).split()
    ran = re.findall(r"^run ([\w-]+) ", text, flags=re.MULTILINE)
    return default, ran


def test_dv_pipeline_targets_v6b_with_a0s_held_out():
    text = DV.read_text(encoding="utf-8")
    assert re.search(r"^R=/data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da$", text, flags=re.MULTILINE)
    assert "releases/v6a-59a84fd0825ec6e1\n" not in text, "the v6a release is not this pipeline's"
    assert "CB=config/views/v6b-ml-cst2k-dv.toml" in text and "CE=config/views/v6b-ml-cst2k-dv-encode.toml" in text
    for spec in ("v6b-ml-cst2k-dv.toml", "v6b-ml-cst2k-dv-encode.toml"):
        assert (REPO / "config" / "views" / spec).is_file(), spec
    # A6's held-out is A0's: both splits steps reuse A0's database-level document, admitting nothing
    for step in ("splits-base", "splits-encode"):
        line = re.search(rf"^run {step} .*$", text, flags=re.MULTILINE).group(0)
        assert "--reuse $A0_SPLITS" in line and "--admit-missing-as-train" not in line, line
    assert "A0_SPLITS=$A0/splits.database.json" in text
    census = re.search(r"^run census .*?(?<!\\)\n.*?\n", text, flags=re.MULTILINE | re.DOTALL).group(0)
    assert "--view-splits $A0_SPLITS" in census and "--dynamic-locals" in census
    assert "fit-text" in text and "$A0_SPLITS'\"))[\"splits\"]" in text


def test_dv_pipeline_runs_links_check_census_base_measure_and_the_population_check_in_order():
    text = DV.read_text(encoding="utf-8")
    default, ran = _steps(text)
    assert default == ran, "every `run` step is in the default STEPS, in order, and nothing else"
    order = ["links-check", "census", "base", "build-base", "splits-base", "fit-text", "fit",
             "term-symbols-base", "measure", "build-encode", "splits-encode", "population-check",
             "capacity", "dump"]
    assert ran == order
    assert "tools/measure/dv_links_check.py" in re.search(r"^run links-check .*$", text, flags=re.MULTILINE).group(0)
    pop = re.search(r"^run population-check .*?(?<!\\)\n.*?\n", text, flags=re.MULTILINE | re.DOTALL).group(0)
    assert "tools/measure/dv_population_check.py" in pop and "--view $VE" in pop and "$FIXTURE" in pop
    meas = re.search(r"^run measure .*?(?<!\\)\n.*?\n", text, flags=re.MULTILINE | re.DOTALL).group(0)
    assert "--artifact $ART" in meas and "--view-splits $VB/splits.json" in meas
    for tool in ("dv_links_check.py", "dv_population_check.py", "cst2k_release.py"):
        assert (REPO / "tools" / "measure" / tool).is_file(), tool


def test_dv_pipeline_waits_for_a0s_split_and_refuses_when_wp_os_pipeline_stopped(tmp_path):
    r = _run_dv(tmp_path, str(REPO))
    assert r.returncode == 1 and "STOPPED" in r.stderr and "splits.database.json" in r.stderr, r.stderr
    log = (tmp_path / "dv" / "logs" / "pipeline.log").read_text(encoding="utf-8")
    assert "dv gate start" in log and "dv chain STOPPED at gate" in log and "gate passed" not in log
    assert sorted(p.name for p in tmp_path.iterdir()) == ["dv", "view"]


def test_dv_pipeline_refuses_cpus_12_to_15(tmp_path):
    r = _run_dv(tmp_path, str(REPO), {"CPUS": "8-15"})
    assert r.returncode == 2 and "12-15" in r.stderr, r.stderr
    assert not (tmp_path / "dv").exists()
