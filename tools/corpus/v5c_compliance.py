"""Run the constitution's compliance suite on a corpus_v5c shard and summarise it by Article.

    python tools/corpus/v5c_compliance.py --shard /data/scmd/shards/corpus_v5c \
        --constitution ~/LeanDLLM-constitution --out <shard>/compliance.json [--names T ...]

The suite and its bundle builder live on branch `corpus/constitution` (its worktree is
`--constitution`), and the suite is the authority: this driver builds the bundle with that
branch's `tools/corpus/compliance_bundle.py`, runs that branch's `tests/compliance` with the bundle
as its subject, and reads the verdicts from pytest's JUnit XML. Nothing is judged here.

`red_articles` lists the Articles with a failing test in `test_constitution.py`, the source half.
Article 3's TERM half (`test_article3_terms.py`) reads a kernel report from scmd-bench and is not in
C6's gate, so it is reported apart as `red_term_half`. A failing test that names no Article (the
subset checks) is reported as `meta`, which no gate allows.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

PY = sys.executable


def article_of(test_name: str) -> str:
    m = re.search(r"article(\d+)", test_name)
    return m.group(1) if m else "meta"


def summarise_junit(xml_path: Path) -> dict:
    root = ET.parse(xml_path).getroot()
    cases = root.iter("testcase")
    out = {"n_tests": 0, "n_failed": 0, "failed_tests": [], "red_articles": [],
           "red_term_half": [], "passed_tests": []}
    red: set[str] = set()
    red_terms: set[str] = set()
    for c in cases:
        name = c.get("name", "")
        klass = c.get("classname", "")
        out["n_tests"] += 1
        bad = [e for e in c if e.tag in ("failure", "error")]
        if not bad:
            if c.find("skipped") is None:
                out["passed_tests"].append(name)
            continue
        out["n_failed"] += 1
        msg = (bad[0].get("message") or "")[:400]
        out["failed_tests"].append({"test": name, "class": klass, "message": msg})
        (red_terms if "article3_terms" in klass else red).add(article_of(name))
    out["red_articles"] = sorted(red)
    out["red_term_half"] = sorted(red_terms)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shard", type=Path, required=True)
    ap.add_argument("--constitution", type=Path, default=Path.home() / "LeanDLLM-constitution")
    ap.add_argument("--records", type=Path,
                    default=Path("/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl"))
    ap.add_argument("--deps", type=Path, default=Path("/data/scmd/data/v5c/deps_ilean_v5c.jsonl"))
    ap.add_argument("--ambient", type=Path,
                    default=Path(__file__).resolve().parents[2] / "config/sources/v5c-ambient.json")
    ap.add_argument("--names", type=Path, default=Path("/data/scmd/lean/env_names_v5_mathlib.tsv"),
                    help="the env-names table the suite resolves against: the compliance subset's own "
                         "`inputs.names` (mathlib db584cd6 / v4.33.1)")
    ap.add_argument("--terms", type=Path,
                    default=Path("/data/scmd-bench/reports/mathlib-compliance.terms.json"),
                    help="scmd-bench's kernel terms report for the subset (Article 3's term half)")
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    t0 = time.time()
    work = a.out.parent / (a.out.stem + "_work")
    work.mkdir(parents=True, exist_ok=True)
    bundle = work / "bundle.json"
    env = dict(os.environ, PYTHONNOUSERSITE="1")
    # the bundle builder takes the declared ambient list as a flat JSON list of exact names; the
    # corpus spec carries each name with its reason (`scmd.data.ilean_deps.load_ambient` reads both)
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from scmd.data.ilean_deps import load_ambient
    names, amb_sha = load_ambient(a.ambient)
    flat = work / "ambient_list.json"
    flat.write_text(json.dumps(sorted(names)) + "\n", encoding="utf-8")
    commit = subprocess.run(["git", "-C", str(a.constitution), "rev-parse", "HEAD"],
                            capture_output=True, text=True, check=True).stdout.strip()
    cmd = [PY, "tools/corpus/compliance_bundle.py",
           "--subset", "tests/fixtures/compliance_subset.json", "--shard", str(a.shard),
           "--records", str(a.records), "--deps", str(a.deps), "--ambient", str(flat),
           "--workers", str(a.workers), "--out", str(bundle)]
    subprocess.run(cmd, cwd=a.constitution, env=env, check=True)
    xml = work / "junit.xml"
    env.update(SCMD_COMPLIANCE_BUNDLE=str(bundle), SCMD_COMPLIANCE_NAMES=str(a.names),
               SCMD_COMPLIANCE_TERMS=str(a.terms), SCMD_TIERS="unit,measure")
    r = subprocess.run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/compliance",
                        f"--junitxml={xml}"], cwd=a.constitution, env=env,
                       capture_output=True, text=True)
    (work / "pytest.log").write_text(r.stdout + r.stderr, encoding="utf-8")
    out = summarise_junit(xml)
    out.update(shard=str(a.shard), bundle=str(bundle), constitution_commit=commit,
               names=str(a.names), terms=str(a.terms), ambient_sha=amb_sha,
               pytest_exit=r.returncode, wall_s=round(time.time() - t0, 1))
    a.out.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"compliance: {out['n_tests']} tests, {out['n_failed']} failed; red articles "
          f"{out['red_articles']} (term half {out['red_term_half']}); wrote {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
