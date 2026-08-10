"""`s17-score` assembling one payload from several candidate dumps, and the bound that moved to it.

WHY THIS FILE EXISTS. `s-ar-file` was killed by a 5 h timeout at 240 of 1,000 targets on
2026-08-10, with 15,360 verified-shaped candidates already on disk and `_dump_candidates`
truncating on its first chunk — so re-running it would have deleted 4.8 h of completed work.
Splitting the remainder into a second dump and concatenating at score time recovers it, and that
turned three previously-impossible mistakes into possible ones:

  1. the two dumps could be passed in the wrong order, silently scrambling a cross-arm pairing that
     `verdict.paired_indicators` performs POSITIONALLY;
  2. the same dump could be passed twice, doubling every affected target's denominator;
  3. a continuation could be scored ALONE, publishing a 760-target pass@1 against a pre-registered
     `n_theorems_min = 1000`.

(3) is the one that had no guard anywhere before this change. The bound was enforced only in
`cmd_s17_pass1`, which under `--sample-only` writes no payload at all — so the check sat on a
command that publishes nothing while the command that publishes had none. It now lives where the
assembled count first exists.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
DECLS_A = ("T1", "T2", "T3")
DECLS_B = ("T4", "T5")
N_DRAWS = 4


def _dump(path: Path, decls: tuple[str, ...]) -> None:
    with path.open("w", encoding="utf-8") as fh:
        for d in decls:
            for k in range(N_DRAWS):
                fh.write(json.dumps({"decl": d, "draw": k, "source": f"{d}-{k}"}) + "\n")


def _verdicts(path: Path, decls: tuple[str, ...]) -> None:
    """Draw 0 verifies for every target: pass@1 is exactly 1/N_DRAWS by construction."""
    with path.open("w", encoding="utf-8") as fh:
        for d in decls:
            for k in range(N_DRAWS):
                fh.write(json.dumps({"decl": d, "draw": k, "verified": k == 0}) + "\n")


def _fixture(tmp_path: Path) -> tuple[Path, Path, Path]:
    a, b, v = tmp_path / "a.jsonl", tmp_path / "b.jsonl", tmp_path / "v.jsonl"
    _dump(a, DECLS_A)
    _dump(b, DECLS_B)
    _verdicts(v, DECLS_A + DECLS_B)
    return a, b, v


def _score(tmp_path: Path, cands: list[Path], *extra: str) -> subprocess.CompletedProcess[str]:
    out = tmp_path / "out.json"
    if out.exists():
        out.unlink()
    return subprocess.run(
        [sys.executable, "-m", "scmd.eval.cli", "s17-score",
         "--candidates", *[str(c) for c in cands],
         "--verdicts", str(tmp_path / "v.jsonl"),
         "--arm", "scmd", "--split", "file", "--out", str(out), *extra],
        capture_output=True, text=True, cwd=str(REPO))


def test_two_dumps_assemble_into_one_payload_in_the_order_given(tmp_path):
    a, b, _ = _fixture(tmp_path)
    r = _score(tmp_path, [a, b], "--subset")
    assert r.returncode == 0, r.stderr
    payload = json.loads((tmp_path / "out.json").read_text(encoding="utf-8"))
    assert payload["targets"] == list(DECLS_A + DECLS_B)
    assert payload["n_targets"] == 5
    assert payload["n_candidates"] == 5 * N_DRAWS
    assert payload["n_draws"] == N_DRAWS
    assert payload["pass_at_1"] == round(1 / N_DRAWS, 6)
    assert [row[0] for row in payload["per_target"]] == list(DECLS_A + DECLS_B)
    assert len(payload["inputs"]["candidates"]) == 2


def test_the_argv_order_is_the_payload_order_and_is_not_re_sorted(tmp_path):
    """The pairing is positional, so a reversed argv MUST produce a reversed payload rather than
    being quietly repaired — a scorer that sorted for you would hide the mistake it should expose."""
    a, b, _ = _fixture(tmp_path)
    r = _score(tmp_path, [b, a], "--subset")
    assert r.returncode == 0, r.stderr
    payload = json.loads((tmp_path / "out.json").read_text(encoding="utf-8"))
    assert payload["targets"] == list(DECLS_B + DECLS_A)


def test_the_same_dump_twice_is_refused(tmp_path):
    a, _, _ = _fixture(tmp_path)
    r = _score(tmp_path, [a, a], "--subset")
    assert r.returncode != 0
    assert "duplicate candidate" in r.stderr
    assert not (tmp_path / "out.json").exists()


def test_a_short_assembly_is_refused_against_n_theorems_min(tmp_path):
    """The bound moved here from the sampler. Five targets against a pre-registered 1,000."""
    a, b, _ = _fixture(tmp_path)
    r = _score(tmp_path, [a, b])
    assert r.returncode != 0
    assert "n_theorems_min" in r.stderr
    assert not (tmp_path / "out.json").exists()


def test_subset_is_permitted_but_stamps_the_payload(tmp_path):
    """`s17-gate` reads this stamp, so a diagnostic can never be mistaken for the campaign."""
    a, b, _ = _fixture(tmp_path)
    assert _score(tmp_path, [a, b], "--subset").returncode == 0
    assert json.loads((tmp_path / "out.json").read_text(encoding="utf-8"))["subset"] is True


def test_a_missing_verdict_is_refused_rather_than_counted_as_a_failure(tmp_path):
    """Unchanged behaviour, re-asserted because concatenation makes a partial verification likelier:
    two dumps verified into one file is two chances to score before the pool has finished."""
    a, b, v = _fixture(tmp_path)
    rows = [ln for ln in v.read_text(encoding="utf-8").splitlines() if ln.strip()]
    v.write_text("\n".join(rows[:-1]) + "\n", encoding="utf-8")
    r = _score(tmp_path, [a, b], "--subset")
    assert r.returncode != 0
    assert "no verdict" in r.stderr


def test_the_sampler_defers_the_bound_under_sample_only(tmp_path):
    """`--sample-only` writes candidates and no payload, so `cmd_s17_pass1` must NOT refuse a short
    names file — that is what killed the continuation job on its first launch. Checked at the source
    rather than by running a GPU job."""
    src = (REPO / "scmd" / "eval" / "cli.py").read_text(encoding="utf-8")
    guard = src.split('if not getattr(args, "sample_only", False) and')[1].split("rows =")[0]
    assert 'n_theorems_min' in guard
    assert "cmd_s17_score" in src.split("THE BOUND IS ON THE PAYLOAD")[1][:900], \
        "the sampler's guard must name where the bound went, or the next reader re-adds it here"
