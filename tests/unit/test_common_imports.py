"""`import scmd` must work on a bare interpreter. This is a host-portability test, not a style one.

node1's training interpreter has torch but no `tokenizers`; its `/usr/bin/python3` has no
`transformers`; a CI box may have neither. `python -m scmd.lean.cli` never touches a tensor, so a
package-scope `import torch` anywhere on its path would make the Lean interface fail on a machine
that only needs to talk to Lean.

The natural drift is one convenience re-export in `scmd/__init__.py` that nobody notices until a
stage errors on the wrong host, so the check is mechanical and runs in a subprocess with a clean
interpreter — checking `sys.modules` in-process would pass simply because pytest already imported
numpy.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent.parent

#: Packages absent on at least one host we must run on, or heavy enough that importing them at
#: package scope changes startup cost for a CLI that does not need them.
FORBIDDEN = ("torch", "numpy", "tokenizers", "transformers", "pandas", "scipy", "rich")


def _imported_modules(stmt: str) -> set[str]:
    """Top-level module names present after running `stmt` in a fresh interpreter."""
    code = (
        "import sys, json\n"
        f"{stmt}\n"
        "print(json.dumps(sorted({m.split('.')[0] for m in sys.modules})))\n"
    )
    proc = subprocess.run([sys.executable, "-c", code], cwd=str(REPO),
                          capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, f"{stmt!r} failed:\n{proc.stderr}"
    import json
    return set(json.loads(proc.stdout.strip().splitlines()[-1]))


@pytest.mark.parametrize("stmt", [
    "import scmd",
    "import scmd.common.schemas",
    "import scmd.common.paths",
    "import scmd.common.ids",
    "import scmd.common.rng",
    "import scmd.common.config",
    "import scmd.common.log",
    "import scmd.common.sidecar",
])
def test_no_heavy_import_at_package_scope(stmt):
    got = _imported_modules(stmt)
    leaked = sorted(set(FORBIDDEN) & got)
    assert not leaked, (
        f"{stmt} pulled in {leaked}. Move the import inside the function that needs it. "
        "node1's Lean-only entrypoints run on an interpreter where at least one of these is "
        "absent, and this failure would surface as a crash three stages from now."
    )


def test_rng_is_usable_without_numpy():
    """Seed derivation is stdlib.

    `scmd.lean` needs deterministic fixture selection and must not drag numpy in to get it, and
    blake2b-derived seeds are reproducible across numpy versions in a way that `SeedSequence` spawn
    keys are not.
    """
    got = _imported_modules("import scmd.common.rng as r; assert r.derive('a', 1) > 0")
    assert "numpy" not in got


def test_scmd_init_declares_only_a_version():
    """A convenience re-export here is the most likely way the guarantee above gets broken."""
    src = (REPO / "scmd" / "__init__.py").read_text(encoding="utf-8")
    code_lines = [
        ln.strip() for ln in src.splitlines()
        if ln.strip() and not ln.strip().startswith("#")
    ]
    # Drop the module docstring, however many lines it spans.
    if code_lines and code_lines[0].startswith('"""'):
        if code_lines[0].count('"""') >= 2:
            code_lines = code_lines[1:]
        else:
            end = next(i for i, ln in enumerate(code_lines[1:], 1) if ln.endswith('"""'))
            code_lines = code_lines[end + 1:]
    assert code_lines == ['__version__ = "0.1.0"'], (
        f"scmd/__init__.py should declare only __version__; found {code_lines}"
    )
