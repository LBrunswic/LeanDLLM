"""The telemetry sidecar's two failure modes, both of which produce a plausible file.

`tools/measure/gpu_telemetry.py` writes context a throughput figure is read against, so its defects
are not crashes — they are records that parse, summarise, and say the wrong thing:

  * **a positional parser** silently re-labels every column the first time `dmon` prints a different
    set, and `dmon`'s set depends on the `-s` groups AND on what the part exposes. `mem` read out of
    the `enc` slot is a number, and nobody re-derives a number that looks reasonable.
  * **a conditionally-emitted attestation** makes "nobody else was on the card" and "nobody looked"
    indistinguishable. `references/gpu/` makes that a checked property for exactly this reason —
    `notes/sustained.md` §2 records a draw contaminated by a concurrent sweep that read as a 2×
    thermal ramp — so the key must be present even when the list is empty.

Neither needs a GPU: `_parse_dmon` is a pure function over lines, and `summarise` is a pure function
over a file. The sampling half is `gpu24`-only and is not exercised here.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

_SRC = Path(__file__).resolve().parents[2] / "tools" / "measure" / "gpu_telemetry.py"
_spec = importlib.util.spec_from_file_location("_gpu_telemetry", _SRC)
assert _spec and _spec.loader
gt = importlib.util.module_from_spec(_spec)
sys.modules["_gpu_telemetry"] = gt
_spec.loader.exec_module(gt)


#: A real `dmon -s pucvmet` capture from node1, trimmed to four samples. The `-` columns are what
#: a GeForce does not expose (`mtemp`, both ECC counters) and are the reason `None` is not `0`.
DMON = """\
# gpu    pwr  gtemp  mtemp     sm    mem    enc    dec    jpg    ofa   mclk   pclk  pviol  tviol     fb   bar1   ccpm  sbecc  dbecc    pci  rxpci  txpci
# Idx      W      C      C      %      %      %      %      %      %    MHz    MHz      %   bool     MB     MB     MB   errs   errs   errs   MB/s   MB/s
    0    402     74      -     96     74      0      0      0      0  10251   2685      0      0  11590  11589      0      -      -      0      9      6
    0    398     75      -     98     73      0      0      0      0  10251   2685      0      0  11590  11589      0      -      -      0     53      6
    0    401     76      -     93     69      0      0      0      0  10251   2685      2      1  11590  11589      0      -      -      0     97     12
"""


def _rows(text: str) -> list[dict]:
    return list(gt._parse_dmon(iter(text.splitlines())))


def test_columns_come_from_the_header_not_from_a_position():
    rows = _rows(DMON)
    assert len(rows) == 3
    # If this were positional, `mem` would pick up `enc` (0) the moment a group changed.
    assert [r["sm"] for r in rows] == [96, 98, 93]
    assert [r["mem"] for r in rows] == [74, 73, 69]
    assert [r["pwr"] for r in rows] == [402, 398, 401]


def test_a_reordered_header_moves_the_values_with_it():
    """The property the docstring claims: names bind to values, not to offsets."""
    swapped = DMON.replace("    sm    mem", "    mem    sm", 1)
    rows = _rows(swapped)
    assert [r["mem"] for r in rows] == [96, 98, 93]
    assert [r["sm"] for r in rows] == [74, 73, 69]


def test_an_unexposed_counter_is_none_and_not_zero():
    row = _rows(DMON)[0]
    assert row["mtemp"] is None and row["sbecc"] is None and row["dbecc"] is None
    # `pci` IS exposed and really is zero — the two must not collapse together.
    assert row["pci"] == 0


def test_a_torn_line_is_skipped_rather_than_guessed():
    torn = DMON + "    0    402     74      -     96\n"
    assert len(_rows(torn)) == 3


def test_lines_before_any_header_are_not_invented_into_rows():
    assert _rows("    0    402     74\n") == []


def _write(tmp_path: Path, rows: list[dict], meta: dict | None = None) -> Path:
    p = tmp_path / "t.jsonl"
    with p.open("w") as fh:
        fh.write(json.dumps({"kind": "meta", "host": "node1", "gpu": "NVIDIA GeForce RTX 4090",
                             "driver": "610.43.02", "power_limit_w": 450.0} | (meta or {})) + "\n")
        for i, r in enumerate(rows):
            fh.write(json.dumps({"kind": "sample", "ts": 1000.0 + i, "elapsed_s": float(i)} | r)
                     + "\n")
    return p


def test_the_attestation_key_is_present_even_when_nobody_else_was_there(tmp_path):
    """An empty list is a measured fact; a missing key would be an unasked question."""
    out = gt.summarise(_write(tmp_path, _rows(DMON)))
    assert "foreign_compute_apps" in out
    assert out["foreign_compute_apps"] == []


def test_a_foreign_app_seen_once_survives_into_the_summary(tmp_path):
    rows = _rows(DMON)
    rows[1] = rows[1] | {"foreign": [{"pid": 42, "name": "ollama", "vram_mb": 8192.0}]}
    out = gt.summarise(_write(tmp_path, rows))
    assert out["foreign_compute_apps"] == [{"pid": 42, "name": "ollama", "vram_mb": 8192.0}]


def test_violations_are_counted_rather_than_averaged_away(tmp_path):
    """One throttled second in a five-minute run is the row that matters; a mean hides it."""
    out = gt.summarise(_write(tmp_path, _rows(DMON)))
    assert out["pviol_samples_nonzero"] == 1
    assert out["tviol_samples_nonzero"] == 1


def test_the_summary_carries_the_three_fields_that_decide_transfer(tmp_path):
    out = gt.summarise(_write(tmp_path, _rows(DMON)))
    assert (out["host"], out["gpu"], out["driver"]) == (
        "node1", "NVIDIA GeForce RTX 4090", "610.43.02")
    assert out["n_samples"] == 3
    assert out["sm"]["max"] == 98 and out["sm"]["min"] == 93
