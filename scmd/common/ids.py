"""Content-addressed identity: the hashes that make provenance claims checkable.

WHY EVERY ARTIFACT GETS A CONTENT HASH
──────────────────────────────────────
Whitepaper §9's whole argument is a comparison: "an autoregressive decoder on the *same* premise
encoder, same parameter count, **same data**, same wall-clock". If "same data" is a promise rather
than a checkable fact, the R4 gate decides nothing. So the diffusion arm and the AR arm each record
`tokenizer_id`, `corpus_id`, `config_hash`, `shard_manifest_sha`, `git_sha` and `git_dirty`, and the
gate asserts the first four are equal before it reports a verdict.

CANONICAL JSON, NOT `repr`
──────────────────────────
`config_hash` must be stable across Python versions, dict insertion order, and float formatting, or
a resume on a different host would look like config drift. So: `sort_keys=True`, no whitespace,
`ensure_ascii=False`, and floats normalised through `repr` (which round-trips exactly in Python 3).
Tests assert the hash is invariant under key reordering.

`PYTHONHASHSEED` IS NOT SET BY DEFAULT
──────────────────────────────────────
which means `set` iteration order varies run to run and host to host. Nothing here iterates a set,
and nothing in the data path may either — §7.2's claim is that the per-epoch instance is
*reproducible*, and a set iteration in distractor assembly silently makes it not. The units export
`PYTHONHASHSEED=0` and a lint in the test suite bans set iteration under `scmd/data/`.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

#: Hash prefix length used in human-facing ids (run ids, evidence ids). Full digests are stored;
#: only the display form is truncated.
SHORT: int = 16


def canonical_json(obj: Any) -> str:
    """Deterministic JSON: sorted keys, no whitespace, unicode preserved.

    Not for storage — for hashing. `separators` matters: the default `", "` / `": "` would make the
    digest depend on json module defaults that have changed before.
    """
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False)


def sha256_str(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def sha256_obj(obj: Any) -> str:
    """sha256 of an object's canonical JSON. Invariant under key order by construction."""
    return sha256_str(canonical_json(obj))


def sha256_file(path: str | Path, *, chunk: int = 1 << 20) -> str:
    """Streamed, so a 2.3 GB checkpoint does not need 2.3 GB of RAM to verify."""
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        while block := fh.read(chunk):
            h.update(block)
    return h.hexdigest()


def sha256_files(paths: Iterable[str | Path]) -> str:
    """A single digest over an ordered set of files, binding name and content together.

    Names are included, so renaming a shard changes the id — which is correct: the manifest refers
    to files by name, and a rename is a different artifact even with identical bytes.
    """
    h = hashlib.sha256()
    for p in paths:
        p = Path(p)
        h.update(p.name.encode("utf-8"))
        h.update(b"\0")
        h.update(bytes.fromhex(sha256_file(p)))
    return h.hexdigest()


def tokenizer_id(artifact: str | Path) -> str:
    """Identity of a tokenizer = sha256 of its JSON artifact.

    This is what makes "the tokenizer never saw a held-out file" and "the shards and the model agree
    about V" checkable. A shard manifest records it; loading a shard whose `tokenizer_id` differs
    from the live tokenizer is a hard error, which matters because shards are built on the laptop
    and consumed on node1.
    """
    return sha256_file(artifact)


def corpus_id(*, mathlib_rev: str, repl_commit: str, ambient_version: int,
              tokenizer_id_: str, build_config: Mapping[str, Any],
              sources: Sequence[tuple[str, str]] | None = None,
              repl_binary_sha256: str | None = None) -> str:
    """Identity of an extracted+canonicalised+tokenised corpus.

    Every input that can change a single training example is folded in. `ambient_version` is
    included because a different ambient theory `A` is literally a different task (§3): a lemma that
    was ambient becomes a required premise, so the dependency sets change.

    `sources` is the ordered `(name, revision)` list of the libraries the corpus was built from.
    **Omitting it, or passing exactly `[("mathlib", mathlib_rev)]`, hashes precisely what the
    single-library form hashed** — no `sources` key enters the object — so `6776fcb5c8fd4521`
    (corpus_v1) and `9831f3a0501bc66a` (corpus_v2) do not move. That is not a convenience: those two
    ids are pinned by `tests/unit/test_data_corpus_identity.py` and by `LEGACY_CORPORA`, and every
    report in `reports/` is keyed to them, so a refactor that shifted either would silently
    invalidate the project's entire measured history including R4's two completed arms.

    A second source makes the key appear, which changes the id — correctly and unavoidably. It is
    the same reasoning as `ambient_version`: a corpus drawn from a different set of libraries is a
    different task, not a bigger one.
    """
    obj: dict[str, Any] = {
        "mathlib_rev": mathlib_rev,
        "repl_commit": repl_commit,
        "ambient_version": int(ambient_version),
        "tokenizer_id": tokenizer_id_,
        "build_config": build_config,
    }
    if sources is not None and list(sources) != [("mathlib", mathlib_rev)]:
        obj["sources"] = [[str(n), str(r)] for n, r in sources]
    # THE REPL COMMIT DOES NOT NAME THE BINARY (WORK_REVIEW WR-128, 2026-09-19). corpus_v5's
    # records were written by two binaries at ONE commit — stock `bbeedf3`+toolchain bump, and the
    # same tree plus `tools/repl_patches/repl-bbeedf3-skeleton.patch` — proven record-identical on
    # 39 files, and `repl_commit` alone could not tell a corpus built from one apart from the
    # other. A host that pins `[lean].repl_binary_sha256` folds it here. Conditional for the same
    # reason `sources` is: no pre-v5 host pins a digest, so `6776fcb5c8fd4521`, `9831f3a0501bc66a`
    # and every corpus_v3 id hash exactly what they always hashed.
    if repl_binary_sha256:
        obj["repl_binary_sha256"] = str(repl_binary_sha256).lower()
    return sha256_obj(obj)


def config_hash(resolved_config: Mapping[str, Any]) -> str:
    """Identity of a fully *resolved* run config — after TOML includes and CLI overrides.

    Hashing the resolved form rather than the file is deliberate: two different files that resolve
    to the same settings are the same run, and one file read with different overrides is not.
    """
    return sha256_obj(resolved_config)


def git_sha(repo: str | Path, *, short: bool = False) -> str:
    """HEAD's sha, or `"unknown"` if there is no commit to name.

    Never raises: a report generator must still produce a report from a tarball or from a repo whose
    first commit does not exist yet, and it records `"unknown"` honestly rather than failing.

    THE RETURN CODE MUST BE CHECKED. On an unborn HEAD — which is exactly the state during the very
    first commit — `git rev-parse HEAD` exits non-zero *and prints the literal string `HEAD` on
    stdout*. Trusting stdout alone therefore writes `git_sha = "HEAD"` into a report's provenance and
    into every checkpoint's `meta.json`: a plausible-looking value that identifies no commit at all.
    The output is also validated as hex, so no other git message can impersonate a sha.
    """
    args = ["git", "rev-parse"] + (["--short"] if short else []) + ["HEAD"]
    try:
        out = subprocess.run(args, cwd=str(repo), capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return "unknown"
    if out.returncode != 0:
        return "unknown"
    sha = out.stdout.strip()
    if not sha or not all(c in "0123456789abcdef" for c in sha.lower()):
        return "unknown"
    return sha


def git_dirty(repo: str | Path) -> bool:
    """Is the working tree dirty?

    Recorded in every run row and every checkpoint, and *refused* for a gate run: a number produced
    by uncommitted code is attributable to nothing, and the R4 gate's whole value is attributability.
    Unknown git state counts as dirty — the conservative direction.
    """
    try:
        out = subprocess.run(["git", "status", "--porcelain"], cwd=str(repo),
                             capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return True
    if out.returncode != 0:
        return True
    return bool(out.stdout.strip())


def git_diff_sha(repo: str | Path) -> str | None:
    """sha256 of the uncommitted diff, so a dirty run is at least reproducible in principle."""
    if not git_dirty(repo):
        return None
    try:
        out = subprocess.run(["git", "diff", "HEAD"], cwd=str(repo),
                             capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return sha256_str(out.stdout)


def run_id(*, tier: str, arm: str, stamp: str, git8: str, cfg8: str) -> str:
    """`<tier>-<arm>-<UTC stamp>-<git8>-<cfg8>`, e.g. `pilot40m-scmd-20260801T101500Z-a1b2c3d4-9f8e7d6c`.

    Lexically sortable, self-describing, and it carries BOTH the code hash and the config hash — so
    two runs differing only in a hyperparameter are distinguishable in `ls` and in `git tag`. The
    timestamp is passed in rather than read from the clock, because a run id must be reproducible
    from a record.
    """
    return f"{tier}-{arm}-{stamp}-{git8[:8]}-{cfg8[:8]}"


def evidence_id(report_obj: Mapping[str, Any]) -> str:
    """Content hash of a stage report's JSON, truncated for a commit message.

    A commit message links three things because each fails differently: the relative path (works
    with `git show`), the blob hash (pins exact bytes even if the file is later rewritten), and this
    — which ties the message to the specific pytest session that produced the numbers.
    """
    return sha256_obj(report_obj)[:SHORT]
