"""The vendored scmd-bench reader is the pinned upstream file, byte for byte, and stands alone.

A consumer pins a corpus_v5d database by `database_id` and reads it with this one file (scmd-bench
`docs/FORMAT.md`). So the copy must be exactly the upstream commit's: an edit made here would turn
`verify()` into a check this repository wrote for itself. And it must import nothing but the standard
library, so that reading the database never depends on the builder.
"""
from __future__ import annotations

import ast
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

VENDOR = Path(__file__).resolve().parents[2] / "scmd" / "data" / "vendor"
PIN = json.loads((VENDOR / "SCMDB_READER.json").read_text(encoding="utf-8"))
FILE = VENDOR / "scmdb_reader.py"


def test_the_copy_is_the_pinned_bytes():
    assert hashlib.sha256(FILE.read_bytes()).hexdigest() == PIN["sha256"]
    assert PIN["path"] == "reader/scmdb_reader.py" and len(PIN["commit"]) == 40


def test_the_reader_imports_only_the_standard_library():
    tree = ast.parse(FILE.read_text(encoding="utf-8"))
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            mods.add(node.module.split(".")[0])
    assert mods - {"__future__"} <= set(sys.stdlib_module_names), mods


def test_the_copy_reads_the_v5e_format():
    """corpus v5e reads scmdb/5 (premise rule v3, relations, a release that binds what it publishes):
    the pin moved to scmd-bench `45a8084` (v5e/builder), whose reader reads every format since
    scmdb/1 and is unchanged for scmdb/4."""
    from scmd.data.vendor import scmdb_reader as R
    assert "scmdb/5" in R.FORMATS and "scmdb/4" in R.FORMATS and "v3" in R.PREMISE_RULES
    assert hasattr(R.Database, "relation_rows")


@pytest.mark.measure
def test_the_copy_is_the_upstream_file_at_its_pinned_commit():
    """Against the scmd-bench repository itself (node1: `PIN["repo"]`), not a copy of a copy."""
    repo = Path(PIN["repo"])
    if not repo.exists():
        pytest.fail(f"{repo} is absent: the measure tier runs where scmd-bench's repository is")
    up = subprocess.run(["git", "-C", str(repo), "show", f"{PIN['commit']}:{PIN['path']}"],
                        capture_output=True, check=True).stdout
    assert up == FILE.read_bytes()
