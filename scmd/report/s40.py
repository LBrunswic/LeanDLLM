"""`[S40]`'s rows — corpus_v5's second toolchain, and the negative claim that it changes nothing.

WHY THIS MODULE EXISTS AT ALL, WHICH IS NOT THE USUAL REASON. Every other stage emitter was
written before or with its measurement. This one is written AFTER: the v4.33.1 world was built on
2026-09-11 (`doc/corpus-v5-buildcost-2026-09-11.md`), the rows were checked by hand, and the stage
still could not emit, because reports are generated and never written. `[S40]`'s two
`required_measurements` went into `KNOWN_UNSATISFIABLE` with that admission attached — *"not a
stage that has not run yet; a measured stage with no emitter, the narrower and more embarrassing
half of WR-79"* — and this module is what takes them back out.

WHAT THE STAGE CLAIMS, AND IT IS ALMOST ENTIRELY NEGATIVE. Adding a second Lean world must not
perturb the first. The v4.31 world carries corpus_v1/v2/v3, S15's gold oracle, both R4 arms and
every `[S17]` row; a re-pin of it is a decision P16 did not take (`objective.md`, fork 1). So five
of this stage's seven rows assert that something did NOT move, and the two positive rows only say
that a v4.33.1 toolchain exists and answers.

THIS MODULE IS M6 AND NEVER SPAWNS LEAN. That is the M1 boundary and it is not negotiable here:
`scmd/lean/` is the only module that may run `lake`/`lean`/`repl`. The REPL probe is a FILE this
pass reads, produced by `tools/measure/v5_toolchain.py` against the real binary, exactly as
`[S27]`'s eval rows arrive as files from `tools/measure/`. The olean count and the config bytes
are filesystem facts and are read directly, because counting files is not talking to Lean.

WHY THE INERT ROWS READ THE REPO RATHER THAN A PROBE FILE. `v2_corpus_id_unmoved`,
`v3_corpus_id_unmoved` and `ambient_v1_digest` are recomputed from `scmd.data.build.LEGACY_CORPORA`
and `scmd.lean.ambient.AMBIENT_V1` in THIS process. A probe file would attest what some earlier
process saw; recomputing attests what the code does now, which is the only version of the claim
worth making — the failure being guarded against is a future edit to the v4.31 world, and an edit
would not update a stale file.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from scmd.report.s16 import REPORT_ONLY, _row

S40_DIR = "s40_v1"


def _olean_count(library_root: Path) -> int:
    """oleans under the v5 mathlib package. A filesystem fact, not a Lean invocation."""
    pkg = library_root / ".lake" / "packages" / "mathlib" / ".lake"
    if not pkg.is_dir():
        return 0
    return sum(1 for _ in pkg.rglob("*.olean"))


def _node1_toml_sha(repo: Path) -> str:
    """sha256 of `config/hosts/node1.toml`. The v5 world is an OPT-IN host file, so the default
    host config must be byte-identical — that is what makes every run which does not name
    `--host node1-v5` see exactly the world it saw before."""
    p = repo / "config" / "hosts" / "node1.toml"
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16] if p.is_file() else ""


def s40_measurements(detail: Mapping[str, Any], gate: Mapping[str, Any]) -> list[dict[str, Any]]:
    """`[S40]`'s rows. `detail` carries the probe payload and the recomputed inert values."""
    rows: list[dict[str, Any]] = []
    src = detail.get("source", "s40-gate")

    # ── the two positive rows: a v4.33.1 world exists and answers ──────────────────────────────
    oleans = int(detail.get("v5_mathlib_oleans", 0))
    lo = int(gate["v5_mathlib_oleans_min"])
    rows.append(_row("toolchain.v5_mathlib_oleans", oleans, f">= {lo}", "count", src,
                     ok=oleans >= lo))

    probe = detail.get("repl_probe") or {}
    # THREE CONJUNCTS, NOT ONE BOOLEAN. A REPL that builds but cannot import Mathlib is useless to
    # S42, and one that imports Mathlib but not `P2M.Util` fails all 29,511 Sol files — caveats §2
    # measured that dependency at 29,511/29,511, so it is the row's business, not a detail.
    built = bool(probe.get("answers")) and bool(probe.get("imports_mathlib")) \
        and bool(probe.get("imports_p2m_util"))
    rows.append(_row("toolchain.v5_repl_builds", built, True, "bool", src,
                     ok=built is bool(gate["v5_repl_builds"])))
    # The pin is a pair, and the row records BOTH halves because the commit alone names a tree that
    # does not reproduce the binary: leanprover-community/repl has no v4.33.1 commit, so the v5
    # REPL is `bbeedf3` with its `lean-toolchain` bumped one line.
    rows.append(_row("toolchain.v5_repl_pin",
                     f"{probe.get('repl_commit', '?')} + {gate['v5_repl_local_patch']}",
                     f"{gate['v5_repl_commit']} + {gate['v5_repl_local_patch']}", "exact", src,
                     ok=str(probe.get("repl_commit", "")) == str(gate["v5_repl_commit"])))

    # ── the five inert rows: the v4.31 world, unmoved ──────────────────────────────────────────
    for key, got in (("v2_corpus_id_unmoved", detail.get("v2_corpus_id")),
                     ("v3_corpus_id_unmoved", detail.get("v3_corpus_id")),
                     ("ambient_v1_digest", detail.get("ambient_v1_digest"))):
        want = str(gate[key])
        rows.append(_row(f"toolchain.{key}", got, want, "exact", src, ok=str(got) == want))

    sha = detail.get("node1_toml_sha256_16")
    pinned = detail.get("node1_toml_sha256_16_pinned")
    # A sha with nothing to compare against is not a check. When the pin is absent the row is
    # REPORT-ONLY and says so, rather than passing on a comparison it did not make — the S16
    # getattr lesson, where a guard that SKIPS is indistinguishable from one that succeeded.
    if pinned:
        rows.append(_row("toolchain.node1_toml_unmoved", sha == pinned, True, "bool", src,
                         ok=sha == pinned))
    else:
        rows.append(_row("toolchain.node1_toml_sha256_16", sha, "—", REPORT_ONLY, src))

    verify = detail.get("verify_exit")
    if verify is None:
        rows.append(_row("toolchain.verify_exit", "not run", int(gate["verify_exit"]),
                         REPORT_ONLY, src))
    else:
        rows.append(_row("toolchain.verify_exit", int(verify), int(gate["verify_exit"]), "exact",
                         src, ok=int(verify) == int(gate["verify_exit"])))
    return rows


def load_probe(path: str | Path) -> dict[str, Any]:
    """The `tools/measure/v5_toolchain.py` payload. Absent keys DROP their rows rather than
    defaulting — `s16-gate --pass1-from`'s designed behaviour, so a probe that did not run makes
    the stage INCOMPLETE naming the key instead of green on a default."""
    return json.loads(Path(path).read_text(encoding="utf-8"))
