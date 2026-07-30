"""One logging format, everywhere, stdlib only.

The log of a 57-hour run is the thing you most regret losing, so two properties matter more than
prettiness: every line carries a UTC timestamp (a run spans days, and "which day was that" must be
answerable from the line itself), and the format is identical between an interactive session and a
systemd unit writing to `append:/data/scmd/runs/<id>/stdout.log`. `rich` is present on both hosts
but is NOT used here — a unit's log file should not contain ANSI escapes.
"""

from __future__ import annotations

import logging
import os
import sys
import time
from pathlib import Path

FORMAT = "%(asctime)s.%(msecs)03dZ %(levelname)-5s %(name)-18s %(message)s"
DATEFMT = "%Y-%m-%dT%H:%M:%S"

_configured = False


class _UtcFormatter(logging.Formatter):
    """UTC, always. Local time in a log that will be read from another timezone is a trap."""

    converter = time.gmtime


def setup(level: str | int | None = None, *, logfile: str | Path | None = None) -> None:
    """Idempotent root configuration. `$SCMD_LOG_LEVEL` wins if `level` is not given."""
    global _configured
    if _configured:
        return
    lvl = level if level is not None else os.environ.get("SCMD_LOG_LEVEL", "INFO")
    root = logging.getLogger()
    root.setLevel(lvl)
    fmt = _UtcFormatter(FORMAT, datefmt=DATEFMT)

    # stderr, so a CLI can pipe machine-readable output on stdout without log lines corrupting it.
    h: logging.Handler = logging.StreamHandler(sys.stderr)
    h.setFormatter(fmt)
    root.addHandler(h)

    if logfile is not None:
        p = Path(logfile)
        p.parent.mkdir(parents=True, exist_ok=True)
        fh = logging.FileHandler(p, encoding="utf-8")
        fh.setFormatter(fmt)
        root.addHandler(fh)

    _configured = True


def get(name: str) -> logging.Logger:
    """A namespaced logger, configuring the root on first use."""
    setup()
    return logging.getLogger(name)
