"""Verbatim reuse of two existing instruments, loaded from their own source files (never retyped):

1. The corpus_v5c review's pointer classifier, `classify(u, r)` and its helpers, from
   /data/scmd/scratch/v5c-review/tmp/verify_pointers/reclass2.py (the definitions between
   `NOTATION = re.compile` and `out = open(`), plus `where_field` from tgtlabels.py (the
   line-start structure-field test behind the review's "extra finding A"). Both need `vplib as L`.
2. LeanDLLM's v5d view classifier (`/home/maxbrain/LeanDLLM-v5d-view/scmd/data/view/source.py`):
   `occurrence_kind`, `case_label_spans`, `span_kind`, `DENOTING`, `ACCEPTED` and the dataclasses,
   the definitions between `DENOTING: frozenset` and `# ---- the real database`.

The segments are exec'd into module namespaces; the files' sha256 are recorded in SOURCES so a
reader can check that what ran is what is on disk.
"""
from __future__ import annotations

import hashlib
import re
import sys
import types
from pathlib import Path

VP = Path("/data/scmd/scratch/v5c-review/tmp/verify_pointers")
VIEW = Path("/home/maxbrain/LeanDLLM-v5d-view/scmd/data/view/source.py")
SOURCES = {}


def _segment(path: Path, start_pat: str, end_pat: str) -> str:
    txt = path.read_text(encoding="utf-8")
    SOURCES[str(path)] = hashlib.sha256(txt.encode()).hexdigest()
    lines = txt.split("\n")
    a = next(i for i, l in enumerate(lines) if l.startswith(start_pat))
    b = next(i for i, l in enumerate(lines) if i > a and l.startswith(end_pat))
    return "\n".join(lines[a:b]) + "\n"


def v5c_classifier():
    """Module with `classify`, `pattern_ctx`, `is_case_label`, `is_field_label2`, `where_field`, ..."""
    sys.path.insert(0, str(VP))
    import vplib as L                                     # the verifier's own library
    m = types.ModuleType("v5c_reclass2")
    import json, pickle  # noqa: F401  (names the segment may reference)
    from collections import Counter, defaultdict  # noqa: F401
    m.__dict__.update({"re": re, "L": L, "json": json, "Counter": Counter, "defaultdict": defaultdict})
    exec(compile(_segment(VP / "reclass2.py", "NOTATION = re.compile", "out = open("),
                 str(VP / "reclass2.py"), "exec"), m.__dict__)
    exec(compile(_segment(VP / "tgtlabels.py", "_CLOSE = {", "def where_field") +
                 _segment(VP / "tgtlabels.py", "def where_field", "def work"),
                 str(VP / "tgtlabels.py"), "exec"), m.__dict__)
    m.L = L
    return m


def view_classifier():
    """Module with `occurrence_kind`, `case_label_spans`, `span_kind`, `DENOTING`, `ACCEPTED`, ..."""
    m = types.ModuleType("v5d_view_source")
    sys.modules["v5d_view_source"] = m
    import json
    from dataclasses import dataclass
    from typing import Any, Iterator, Mapping, Protocol, Sequence
    m.__dict__.update({"json": json, "dataclass": dataclass, "Path": Path, "Any": Any, "Iterator": Iterator,
                       "Mapping": Mapping, "Protocol": Protocol, "Sequence": Sequence,
                       "__annotations__": {}, "__name__": "v5d_view_source"})
    seg = _segment(VIEW, "DENOTING: frozenset", "# ---- the real database")
    exec(compile("from __future__ import annotations\n" + seg, str(VIEW), "exec"), m.__dict__)
    return m
