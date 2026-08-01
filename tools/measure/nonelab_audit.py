#!/usr/bin/env python3
"""Audit the non-elaborating files: heartbeat exhaustion vs mathlib's own leanOptions (WR-25).

WHY THIS EXISTS
───────────────
Two published `[m]` figures — *"0 of 14 sampled non-elaborating files are heartbeat exhaustion"* and
*"6 of the 7 with a real error clear under mathlib's leanOptions"* (whitepaper §3.2, `CLAUDE.md`'s S2
list, `scmd/lean/env_cache.py`) — overturned S2's recorded "mostly heartbeat exhaustion" guess and
are the stated reason `env_cache.declaration_context` re-applies three options. They had no
instrument: no script, no fixture, and no record of which 14 files were sampled. Every other S2/S3
`[m]` figure has a named re-derivation; these had a commit message.

The original 14-file list is not recoverable, so this is an EQUIVALENT SEEDED RE-DERIVATION, not a
replay. Whether it reproduces the published fractions or not, its output is committed beside them
with its own provenance (`tests/fixtures/nonelab_audit.json`), which is the difference between a
measurement and a recollection.

THE POPULATION, FROM THE ARTIFACT RATHER THAN FROM MEMORY
─────────────────────────────────────────────────────────
S2's own records (`$data_root/corpus/extract_v2/records.jsonl`) carry `ok` and `problems` per file.
Re-scanned here: **177 files have `ok = false`** — 137 with elaboration errors, 39 failing only the
declaration dump, 1 with neither string (an import-only root). Note this is the S2 sentence's "177
files do not elaborate cleanly … and 40 more have failing decl dumps" REPARTITIONED: the artifact
has 177 total, of which ~40 are dump-only, not 177 + 40. `ok = not reply.errors and not
dump_problems` (`corpus.extract_one`), so the flag fires on either half.

WHAT IT MEASURES
────────────────
For a seeded sample of those files, against the pinned REPL:

  1. BARE elaboration (`run_file`, no options — exactly the substrate S2 ran, minus the infotree,
     which only changes the reply payload, never the elaboration).
       * any error mentioning "heartbeat" → `heartbeat-exhaustion` — the bucket the S2-era guess
         predicts, and mathlib's `lakefile.lean` sets no heartbeat option at all;
       * errors, none of them heartbeat → `real-elaboration-error`, and step 2 runs;
       * no errors → the declaration dump runs; a failing dump → `decl-dump-only`, a clean one →
         `clean-now` (the S2 failure no longer reproduces — recorded, not smoothed over).
  2. The same source with mathlib's `leanOptions` (`MATHLIB_LEAN_OPTIONS`: `autoImplicit false`,
     `maxSynthPendingDepth 3`, `pp.unicode.fun true`) inserted after the last import — the same
     insertion `env_cache.declaration_context` performs. Errors gone → `cleared-by-leanOptions`;
     errors remaining → `not-cleared`, with the surviving error text kept verbatim, because a file
     that neither the options nor the dump explain is exactly what the fixture must show.

One session per file, deliberately: a poisoned or heavy session must not attribute one file's
verdict to the next, and 14 bare spawns cost seconds (no `import Mathlib` is needed — `run_file`
builds the file's true import environment itself).

The sibling figure at `scmd/lean/verify.py` ("8.6% of the kernel-confirmed premises" for
dot-notation-on-a-local) has a DIFFERENT population — ordinary files, not this one — and a better
instrument than any 14-file sample: `tools/measure/dot_on_local_rate.py` derives it corpus-wide
from the committed artifacts with no Lean at all.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.common.paths import load_host_config          # noqa: E402
from scmd.lean.corpus import EXTRACT_DIR, file_timeout_for  # noqa: E402
from scmd.lean.env_cache import MATHLIB_LEAN_OPTIONS, _command_keyword  # noqa: E402
from scmd.lean.extract import dump_module_decls         # noqa: E402
from scmd.lean.repl import LeanPaths, ReplSession       # noqa: E402


def load_population(records: Path) -> list[dict]:
    """Every `ok = false` file in S2's extraction, with its recorded problems."""
    out: list[dict] = []
    with open(records, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            if r.get("ok"):
                continue
            out.append({"module": r.get("module"), "file": r.get("file"),
                        "problems": [str(p) for p in (r.get("problems") or [])]})
    out.sort(key=lambda r: r["module"] or "")
    return out


def population_buckets(pop: list[dict]) -> dict[str, int]:
    b = {"elab-error": 0, "dump-only": 0, "other": 0}
    for r in pop:
        has_err = any("lean error at" in p for p in r["problems"])
        has_dump = any("decl dump" in p for p in r["problems"])
        b["elab-error" if has_err else "dump-only" if has_dump else "other"] += 1
    return b


def with_options(source: str) -> str:
    """`MATHLIB_LEAN_OPTIONS` inserted after the last import — `declaration_context`'s insertion."""
    lines = source.splitlines(keepends=True)
    last_import = 0
    for i, line in enumerate(lines):
        if _command_keyword(line.strip()) == "import":
            last_import = i + 1
    lines[last_import:last_import] = [MATHLIB_LEAN_OPTIONS]
    return "".join(lines)


def error_texts(reply, limit: int = 5) -> list[str]:
    return [f"{m.get('pos')}: {str(m.get('data'))[:300]}" for m in reply.errors[:limit]]


def audit_one(paths: LeanPaths, path: Path, tmp_dir: Path) -> dict:
    """One file through the ladder above. Returns the fixture row."""
    source = path.read_text(encoding="utf-8")
    timeout = file_timeout_for(len(source.encode("utf-8")))
    row: dict = {"bytes": len(source.encode("utf-8"))}

    session = ReplSession(paths)
    try:
        reply = session.run_file(path, all_tactics=False, infotree=None, timeout_s=timeout)
        if not reply.ok:
            row.update(bucket="repl-infra", detail=f"{reply.outcome.value}: {reply.error[:300]}")
            return row
        row["bare_errors"] = error_texts(reply)
        row["heartbeat"] = any("heartbeat" in str(m.get("data", "")).lower()
                               for m in reply.errors)
        if not reply.errors:
            if reply.env is None:
                row.update(bucket="no-commands")
                return row
            _, dump_problems = dump_module_decls(session, reply.env, timeout_s=600)
            row["dump_problems"] = dump_problems[:5]
            row["bucket"] = "decl-dump-only" if dump_problems else "clean-now"
            return row

        # A real elaboration error. Heartbeat exhaustion is still classified through the options
        # run — the published claim is that ZERO of these are heartbeats, so if one ever appears
        # the fixture should show whether the options clear it anyway.
        row["bucket"] = ("heartbeat-exhaustion" if row["heartbeat"]
                         else "real-elaboration-error")
        patched = tmp_dir / path.name
        patched.write_text(with_options(source), encoding="utf-8")
        reply2 = session.run_file(patched, all_tactics=False, infotree=None, timeout_s=timeout)
        patched.unlink(missing_ok=True)
        if not reply2.ok:
            row["options"] = f"repl-infra: {reply2.outcome.value}: {reply2.error[:300]}"
            return row
        row["options_errors"] = error_texts(reply2)
        row["cleared_by_leanOptions"] = not reply2.errors
        if not reply2.errors and reply2.env is not None:
            _, dump2 = dump_module_decls(session, reply2.env, timeout_s=600)
            row["dump_after_options"] = dump2[:5]
        return row
    finally:
        session.close()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--files", type=int, default=14, help="sample size (the published figure's 14)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--records", default="", help="S2 records.jsonl (default: extract_v2's)")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    cfg = load_host_config()
    paths = LeanPaths.from_host(cfg)
    records = Path(args.records) if args.records else (
        Path(cfg.corpus_root) / EXTRACT_DIR / "records.jsonl")

    pop = load_population(records)
    buckets_pop = population_buckets(pop)
    print(f"population: {len(pop)} not-ok files in {records}")
    print(f"  by recorded problems: {buckets_pop}")

    sample = random.Random(args.seed).sample(pop, min(args.files, len(pop)))
    root = Path(cfg.lean.mathlib_root)

    rows: list[dict] = []
    with tempfile.TemporaryDirectory(prefix="nonelab_audit_") as td:
        for i, rec in enumerate(sample):
            path = root / rec["file"]
            print(f"[{i + 1}/{len(sample)}] {rec['module']}", flush=True)
            row = {"module": rec["module"], "file": rec["file"],
                   "artifact_problems": rec["problems"][:3]}
            row.update(audit_one(paths, path, Path(td)))
            rows.append(row)
            print(f"    -> {row['bucket']}"
                  + (f" cleared={row.get('cleared_by_leanOptions')}"
                     if "cleared_by_leanOptions" in row else ""))

    n = len(rows)
    n_heartbeat = sum(1 for r in rows if r.get("heartbeat"))
    real = [r for r in rows if r.get("bucket") in ("real-elaboration-error",
                                                   "heartbeat-exhaustion")]
    cleared = sum(1 for r in real if r.get("cleared_by_leanOptions"))
    dump_only = sum(1 for r in rows if r.get("bucket") == "decl-dump-only")
    headline = {
        "heartbeat_exhaustion": f"{n_heartbeat} of {n}",
        "real_elaboration_error": len(real),
        "cleared_by_leanOptions": f"{cleared} of {len(real)}",
        "decl_dump_only": f"{dump_only} of {n}",
        "published_at_S3": {"heartbeat": "0 of 14", "cleared": "6 of 7",
                            "dump_only": "7 of 14"},
    }
    print("\nheadline:", json.dumps(headline, indent=2))
    if args.out:
        Path(args.out).write_text(json.dumps(
            {"records": str(records), "population": len(pop),
             "population_buckets": buckets_pop, "seed": args.seed,
             "sample": [r["module"] for r in rows],
             "headline": headline, "rows": rows}, indent=2) + "\n", encoding="utf-8")
        print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
