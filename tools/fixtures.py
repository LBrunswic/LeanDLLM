"""The sanctioned path for regenerating a committed fixture. `make fixtures-review`.

WHY THIS EXISTS, AND WHY IT EXISTS LATE
───────────────────────────────────────
`plan/plan.md`'s conventions section lists it among the things that are "enforced by hooks and
tests, not by discipline":

    Fixtures are never regenerated as a side effect of anything. `make fixtures-review` refuses to
    write without `--accept "<reason>"`, which appends to `fixtures/CHANGELOG.md`.

Two docstrings cite it as the sanctioned path (`test_lean_extract.py`, `plan/P0-harness/caveats.md`
§7). It did not exist. Every regeneration until now was a hand-edit of a file whose whole purpose is
to be hard to hand-edit — which is survivable while the fixture is a hash table nobody would edit by
accident, and not survivable at S8b, where a schema major bump legitimately invalidates two
fixtures at once and the temptation is to make the suite green rather than to state what changed.

THE CONTRACT
────────────
  * `--check` (the default) regenerates in memory and DIFFS. It never writes. Exit 1 on drift, so
    it is usable in CI as "no fixture is stale".
  * `--accept "<reason>"` writes, and appends a dated row to `tests/fixtures/CHANGELOG.md` naming
    the fixture, the reason, and the git sha the regeneration ran at. A reason under 12 characters
    is refused: "update", "fix" and "wip" are the three ways this control gets defeated.
  * A fixture whose builder needs `$data_root` or a live REPL declares that, and is SKIPPED with a
    named reason on a host that cannot build it — never silently regenerated as empty. That is the
    tiers-not-skips rule applied to fixtures.

Adding a fixture here is the point: the registry is the list of things a human is allowed to
regenerate mechanically, and anything absent from it must be rebuilt by the pass that owns it.

    python tools/fixtures.py --check
    python tools/fixtures.py --only schemas_golden --accept "S8b: DISTRACTOR_TIERS 4 -> 3"
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

FIXTURES = REPO / "tests" / "fixtures"
CHANGELOG = FIXTURES / "CHANGELOG.md"

#: Shorter than this and the reason is not a reason. The three observed defeats of a control like
#: this one are "update", "fix" and "wip".
MIN_REASON = 12


class Unbuildable(RuntimeError):
    """This host cannot build this fixture, and saying so beats writing an empty one."""


@dataclass(frozen=True)
class Fixture:
    name: str
    path: Path
    #: Returns the fixture's bytes. Raises `Unbuildable` when the host lacks what it needs.
    build: Callable[[], bytes]
    needs: str = ""


# ══ builders ═════════════════════════════════════════════════════════════════════════════════════
def _schemas_golden() -> bytes:
    """Every frozen constant in `scmd.common.schemas`, in the shape the test flattens them to.

    Imports the test's own `_live()` rather than reimplementing the flattening: two definitions of
    "what counts as a constant" would drift, and the one that matters is the test's.
    """
    sys.path.insert(0, str(REPO / "tests" / "unit"))
    from test_common_schemas import _live  # type: ignore[import-not-found]

    return (json.dumps(_live(), indent=2, sort_keys=True) + "\n").encode("utf-8")


def _batch_golden() -> bytes:
    """`tests/fixtures/batch_golden.npz` — assembled from the SHARD, never from itself.

    Needs `$data_root`: the shard, S2's records and S3's deps. On a host without them this raises
    rather than producing a file, because a golden batch built from nothing is a golden batch that
    pins nothing.
    """
    import io

    from scmd.common.paths import load_host_config
    from scmd.data.cli import _modules_of, measure_dir, premise_universe
    from scmd.data.dataset import golden_batch
    from scmd.data.distractors import PremisePools
    from scmd.data.premise import SOURCE, premise_rest
    from scmd.data.shard import ShardReader
    from scmd.lean.corpus import ARTIFACT_DIRS
    from scmd.tok.corpus import load_deps
    from scmd.tok.pure import PureTokenizer

    cfg = load_host_config()
    corpus = Path(cfg.corpus_root)
    records = corpus / ARTIFACT_DIRS["extract"] / "records.jsonl"
    deps = corpus / ARTIFACT_DIRS["deps"] / "deps.jsonl"
    shard = measure_dir("shards", cfg.data_root)
    for p in (records, deps, shard / "manifest.json"):
        if not p.is_file():
            raise Unbuildable(f"missing {p}")

    from scmd.data.dataset import build_slot_tokens

    types, _ = premise_universe(records, deps)
    rests = {n: premise_rest(n, pp, style=SOURCE, stmt_source=src)
             for n, (pp, src) in types.items()}
    # Keyed by universe AND targets, drawn from the universe only — `cmd_assemble`'s construction
    # since GAP-M2-012's repair, and it has to be identical here or `--accept` regenerates the
    # golden batch from a pool the pass would never have used. Three call sites build these pools
    # (the pass, this generator, and the `measure` tier's rebuild) and all three must agree; the
    # rebuild test is what catches them drifting.
    _reader = ShardReader(shard)
    pools = PremisePools.build(_modules_of(records, set(rests) | set(_reader.decls)),
                               drawable=set(rests))
    tok = PureTokenizer.from_artifact("ms16k")
    hard_path = measure_dir("assemble", cfg.data_root) / "hard_negatives.json"
    hard = (json.loads(hard_path.read_text(encoding="utf-8")).get("lists", {})
            if hard_path.is_file() else {})
    from scmd.data.cli import _name_pool

    batch = golden_batch(_reader, pools=pools,
                         slot_tokens=build_slot_tokens(rests, tok),
                         deps_by_decl=load_deps(deps), hard_by_decl=hard,
                         names=_name_pool(cfg, tok)[0])

    import numpy as np
    buf = io.BytesIO()
    np.savez_compressed(buf, **batch)
    return buf.getvalue()


def _batch_golden_guarded() -> bytes:
    """`_batch_golden`, with the two host conditions turned into `Unbuildable` rather than tracebacks.

    A shard from the previous major is the interesting one: `require_schema` refusing it is the
    versioning rule working, not a tool failure, and reporting it as "this host has no v2 shard yet"
    is what tells the reader the ORDER — build `corpus_v2`, then regenerate the golden batch from it.
    """
    from scmd.data.shard import ShardError

    try:
        return _batch_golden()
    except ShardError as e:
        raise Unbuildable(f"{e} — build corpus_v2 on this host first (`make shards`)") from None
    except FileNotFoundError as e:
        raise Unbuildable(str(e)) from None


REGISTRY: tuple[Fixture, ...] = (
    Fixture("schemas_golden", FIXTURES / "schemas_golden.json", _schemas_golden),
    Fixture("batch_golden", FIXTURES / "batch_golden.npz", _batch_golden_guarded,
            needs="$data_root: shards/, corpus/extract, corpus/deps"),
)


# ══ the review ═══════════════════════════════════════════════════════════════════════════════════
def _diff(name: str, old: bytes, new: bytes) -> str:
    """A readable diff for JSON, a size/hash line for anything binary."""
    import hashlib

    def sha256_bytes(b: bytes) -> str:
        return hashlib.sha256(b).hexdigest()

    try:
        a, b = json.loads(old or b"{}"), json.loads(new)
    except (ValueError, UnicodeDecodeError):
        return (f"    binary: {len(old)} -> {len(new)} bytes, "
                f"sha256 {sha256_bytes(old)[:16]} -> {sha256_bytes(new)[:16]}")
    if not isinstance(a, dict) or not isinstance(b, dict):
        return f"    changed ({name}); not a mapping, so no per-key diff"
    lines = []
    for k in sorted(set(a) | set(b)):
        if k not in a:
            lines.append(f"    + {k} = {b[k]!r}")
        elif k not in b:
            lines.append(f"    - {k} = {a[k]!r}")
        elif a[k] != b[k]:
            lines.append(f"    ~ {k}: {a[k]!r} -> {b[k]!r}")
    return "\n".join(lines) or "    (byte difference with no key difference)"


def _git_sha() -> str:
    r = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=str(REPO),
                       capture_output=True, text=True, timeout=30)
    return r.stdout.strip() if r.returncode == 0 else "unknown"


def _append_changelog(rows: list[tuple[str, str]], reason: str) -> None:
    if not CHANGELOG.exists():
        CHANGELOG.write_text(
            "# fixtures — CHANGELOG\n\n"
            "Every mechanical regeneration of a committed fixture, with the reason it was accepted."
            "\nWritten only by `tools/fixtures.py --accept`; a hand-written row here is a row that "
            "did not happen.\n\n"
            "| date (UTC) | fixture | git | reason |\n|---|---|---|---|\n",
            encoding="utf-8")
    day = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%d")
    sha = _git_sha()
    with CHANGELOG.open("a", encoding="utf-8") as fh:
        for name, _ in rows:
            fh.write(f"| {day} | `{name}` | `{sha}` | {reason} |\n")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--accept", default="",
                    help=f"write, recording this reason ({MIN_REASON}+ chars) in the CHANGELOG")
    ap.add_argument("--check", action="store_true", help="diff only; the default")
    ap.add_argument("--only", default="", help="comma-separated fixture names")
    args = ap.parse_args(argv)

    if args.accept and len(args.accept.strip()) < MIN_REASON:
        print(f"fixtures: --accept needs a reason of at least {MIN_REASON} characters. "
              "'update', 'fix' and 'wip' are how this control gets defeated.", file=sys.stderr)
        return 2

    want = {s.strip() for s in args.only.split(",") if s.strip()}
    known = {f.name for f in REGISTRY}
    if unknown := want - known:
        print(f"fixtures: unknown fixture(s) {sorted(unknown)}; known: {sorted(known)}",
              file=sys.stderr)
        return 2

    stale: list[tuple[str, str]] = []
    skipped: list[tuple[str, str]] = []
    for f in REGISTRY:
        if want and f.name not in want:
            continue
        try:
            new = f.build()
        except Unbuildable as e:
            skipped.append((f.name, str(e)))
            continue
        old = f.path.read_bytes() if f.path.exists() else b""
        if old == new:
            print(f"ok       {f.name}")
            continue
        stale.append((f.name, _diff(f.name, old, new)))
        print(f"STALE    {f.name}  ({f.path.relative_to(REPO)})")
        print(stale[-1][1])
        if args.accept:
            f.path.parent.mkdir(parents=True, exist_ok=True)
            f.path.write_bytes(new)
            print(f"  written ({len(new)} bytes)")

    for name, why in skipped:
        print(f"skipped  {name}: {why}")
        print("         NOT regenerated — a fixture built from nothing pins nothing.")

    if not stale:
        return 0
    if args.accept:
        _append_changelog(stale, args.accept.strip())
        print(f"\n{len(stale)} fixture(s) regenerated; "
              f"{CHANGELOG.relative_to(REPO)} updated. Commit both.")
        return 0
    print(f"\n{len(stale)} fixture(s) differ from the committed bytes. Re-run with "
          '--accept "<why>" once you have read the diff above.', file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
