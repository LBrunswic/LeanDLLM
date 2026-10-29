"""WP-M B06 (X4-04, X4-07): train/pm comments that state a fact the tree can re-derive.

- `scmd/train/ema.py`'s first line names the shadow's real dtype (X4-04: it said "fp32", and
  `SHADOW_DTYPE` is float64);
- `scmd/pm/jobs.py`'s `STALE_AFTER_S` rationale states the shipped heartbeat and the interval count
  that follows from it (X4-07: it said 30 s and six intervals, and the configs ship 60 s, which is
  three). The value itself is not this test's: it reads whatever `STALE_AFTER_S` is.
"""
from __future__ import annotations

import re
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
         "nine": 9, "ten": 10, "twelve": 12}


def test_ema_docstring_first_line_names_the_shadow_dtype():
    from scmd.train import ema
    first = ema.__doc__.strip().splitlines()[0]
    dtype = str(ema.SHADOW_DTYPE).removeprefix("torch.")
    assert dtype in first and "fp32 shadow" not in first, (
        f"ema.py's first docstring line says {first!r}; SHADOW_DTYPE is {dtype}")


def _stale_after_comment() -> str:
    lines = (REPO / "scmd" / "pm" / "jobs.py").read_text(encoding="utf-8").splitlines()
    end = next(i for i, ln in enumerate(lines) if ln.startswith("STALE_AFTER_S"))
    start = end
    while lines[start - 1].startswith("#:"):
        start -= 1
    return " ".join(ln.removeprefix("#:").strip() for ln in lines[start:end])


def test_stale_after_rationale_states_the_shipped_heartbeat_and_its_interval_count():
    from scmd.pm.jobs import STALE_AFTER_S
    text = _stale_after_comment()
    m = re.search(r"`\[supervise\]\.heartbeat_s` is (\d+)", text)
    assert m, f"the STALE_AFTER_S comment no longer states the heartbeat it is sized against: {text!r}"
    stated = float(m.group(1))
    base = tomllib.loads((REPO / "configs" / "base.toml").read_text(encoding="utf-8"))
    shipped = float(base["supervise"]["heartbeat_s"])
    assert stated == shipped, (
        f"jobs.py says `[supervise].heartbeat_s` is {stated:g}; configs/base.toml ships {shipped:g}")
    for cfg in sorted((REPO / "configs").glob("*.toml")):
        set_here = tomllib.loads(cfg.read_text(encoding="utf-8")).get("supervise", {})
        if "heartbeat_s" in set_here:
            assert float(set_here["heartbeat_s"]) == stated, (
                f"{cfg.name} ships heartbeat_s {set_here['heartbeat_s']}, the comment says "
                f"{stated:g} in every shipped config")
    n = re.search(r"\b(" + "|".join(WORDS) + r") intervals\b", text, flags=re.IGNORECASE)
    assert n, f"the STALE_AFTER_S comment states no interval count: {text!r}"
    assert WORDS[n.group(1).lower()] == STALE_AFTER_S / shipped, (
        f"the comment says {n.group(1)} intervals; STALE_AFTER_S {STALE_AFTER_S:g} at a "
        f"{shipped:g} s heartbeat is {STALE_AFTER_S / shipped:g}")
