"""Content-addressed identity. The properties that make provenance claims checkable.

The one that matters most is hash stability under key reordering: `config_hash` is compared across a
resume and across the two arms of the R4 gate, so a hash that depended on dict insertion order would
report drift where there is none and, worse, could report agreement where there is drift.
"""

from __future__ import annotations

import json

import pytest

from scmd.common import ids


def test_canonical_json_is_order_independent():
    a = {"b": 1, "a": {"z": 2, "y": [3, 4]}}
    b = {"a": {"y": [3, 4], "z": 2}, "b": 1}
    assert ids.canonical_json(a) == ids.canonical_json(b)
    assert ids.sha256_obj(a) == ids.sha256_obj(b)


def test_canonical_json_has_no_incidental_whitespace():
    """Separators are pinned: the json module's defaults have changed before now."""
    assert ids.canonical_json({"a": 1, "b": [2, 3]}) == '{"a":1,"b":[2,3]}'


def test_canonical_json_preserves_unicode():
    """Lean is unicode-dense. `ensure_ascii=True` would still hash consistently, but the canonical
    form is also what gets *stored* in a report, and `\\u2200` there is unreadable."""
    s = ids.canonical_json({"stmt": "∀ x : ℝ, 0 ≤ |x|"})
    assert "∀" in s and "ℝ" in s


def test_canonical_json_refuses_nan():
    """`NaN` is not valid JSON and does not compare equal to itself.

    A config carrying NaN would produce a hash that looks fine and an equality check that silently
    fails forever — exactly the failure mode the gate's "same data" assertion must not have.
    """
    with pytest.raises(ValueError):
        ids.canonical_json({"lr": float("nan")})


def test_list_order_is_significant_but_key_order_is_not():
    """Distinguishing these two is the whole point: `[8,16]` and `[16,8]` are different K schedules,
    while `{a,b}` and `{b,a}` are the same config."""
    assert ids.sha256_obj({"k": [8, 16]}) != ids.sha256_obj({"k": [16, 8]})
    assert ids.sha256_obj({"a": 1, "b": 2}) == ids.sha256_obj({"b": 2, "a": 1})


def test_sha256_file_matches_hashlib(tmp_path):
    import hashlib
    p = tmp_path / "blob.bin"
    payload = bytes(range(256)) * 5000          # ~1.28 MB, so the streaming loop runs twice
    p.write_bytes(payload)
    assert ids.sha256_file(p) == hashlib.sha256(payload).hexdigest()


def test_sha256_files_binds_name_to_content(tmp_path):
    """Renaming a shard must change the id: the manifest refers to files by name, so a rename is a
    different artifact even with identical bytes."""
    a, b = tmp_path / "a.bin", tmp_path / "b.bin"
    a.write_bytes(b"same")
    b.write_bytes(b"same")
    assert ids.sha256_files([a]) != ids.sha256_files([b])
    # ...and ordering is significant, because a shard set is a sequence.
    c = tmp_path / "c.bin"
    c.write_bytes(b"other")
    assert ids.sha256_files([a, c]) != ids.sha256_files([c, a])


def test_corpus_id_changes_with_every_input_that_can_change_an_example():
    base = dict(mathlib_rev="abc", repl_commit="0cc6026", ambient_version=1,
                tokenizer_id_="tok", build_config={"lp": 32})
    ref = ids.corpus_id(**base)
    for field, value in [("mathlib_rev", "def"), ("repl_commit", "deadbee"),
                         ("ambient_version", 2), ("tokenizer_id_", "tok2"),
                         ("build_config", {"lp": 40})]:
        assert ids.corpus_id(**{**base, field: value}) != ref, f"{field} did not affect corpus_id"


def test_ambient_version_is_part_of_corpus_identity():
    """A different ambient theory `A` is literally a different task (§3).

    Moving a lemma into `A` removes it from every dependency set, so two corpora built at different
    `AMBIENT_VERSION` are not comparable and must not share an id.
    """
    a = ids.corpus_id(mathlib_rev="r", repl_commit="c", ambient_version=1,
                      tokenizer_id_="t", build_config={})
    b = ids.corpus_id(mathlib_rev="r", repl_commit="c", ambient_version=2,
                      tokenizer_id_="t", build_config={})
    assert a != b


def test_run_id_is_sortable_and_carries_both_hashes():
    rid = ids.run_id(tier="pilot40m", arm="scmd", stamp="20260801T101500Z",
                     git8="a1b2c3d4e5f6", cfg8="9f8e7d6c5b4a")
    assert rid == "pilot40m-scmd-20260801T101500Z-a1b2c3d4-9f8e7d6c"
    later = ids.run_id(tier="pilot40m", arm="scmd", stamp="20260801T110000Z",
                       git8="a1b2c3d4e5f6", cfg8="9f8e7d6c5b4a")
    assert rid < later, "run ids must sort chronologically in `ls`"
    # Two runs differing ONLY in a hyperparameter must be distinguishable at a glance.
    other_cfg = ids.run_id(tier="pilot40m", arm="scmd", stamp="20260801T101500Z",
                           git8="a1b2c3d4e5f6", cfg8="0000000000")
    assert other_cfg != rid


def test_evidence_id_is_truncated_and_stable():
    obj = {"stage": "S1", "tests": {"passed": 3}}
    e = ids.evidence_id(obj)
    assert len(e) == ids.SHORT == 16
    assert e == ids.evidence_id({"tests": {"passed": 3}, "stage": "S1"})


def test_git_helpers_never_raise_outside_a_repo(tmp_path):
    """A report generator must still produce a report from a tarball, recording `unknown` honestly."""
    assert ids.git_sha(tmp_path) == "unknown"
    assert ids.git_sha(tmp_path, short=True) == "unknown"
    # Unknown git state counts as dirty — the conservative direction, since a gate run refuses a
    # dirty tree and "we could not tell" must not read as "clean".
    assert ids.git_dirty(tmp_path) is True


def test_git_sha_reports_head_in_this_repo(repo, git_available):
    """An unborn HEAD is a legitimate state, not a bug.

    S0 runs this suite *before* the first commit exists, so `git rev-parse HEAD` fails and the
    helper's contract — return `"unknown"` rather than raise — is exactly what keeps the report
    generator working at that moment. Once a commit exists the full sha must appear.
    """
    if not git_available:
        pytest.skip("git binary unavailable — a platform fact, not this test's subject")
    import subprocess
    unborn = subprocess.run(["git", "rev-parse", "--verify", "HEAD"], cwd=str(repo),
                            capture_output=True).returncode != 0
    sha = ids.git_sha(repo)
    if unborn:
        # NOT "HEAD": `git rev-parse HEAD` prints that literal string on stdout while exiting
        # non-zero, and returning it would put a value that names no commit into every report's
        # provenance and every checkpoint's meta.json.
        assert sha == "unknown"
        return
    assert len(sha) == 40 and all(c in "0123456789abcdef" for c in sha)
    short = ids.git_sha(repo, short=True)
    assert 7 <= len(short) < 40 and sha.startswith(short)


def test_config_hash_is_json_serialisable_input_only():
    """A hash over a non-JSON type would silently depend on `repr`, hence on the Python version."""
    with pytest.raises(TypeError):
        ids.config_hash({"path": object()})


def test_hash_of_nested_structure_is_deterministic_across_processes(tmp_path):
    """Guards against any accidental use of `hash()`, which is randomised per process."""
    import subprocess
    import sys
    from pathlib import Path
    repo = Path(__file__).resolve().parent.parent.parent
    obj = {"z": [1, {"b": 2, "a": 3}], "y": "∀"}
    code = (
        "import sys, json; sys.path.insert(0, '.');"
        "from scmd.common import ids;"
        f"print(ids.sha256_obj(json.loads({json.dumps(json.dumps(obj))})))"
    )
    outs = set()
    for _ in range(2):
        p = subprocess.run([sys.executable, "-c", code], cwd=str(repo),
                           capture_output=True, text=True, timeout=60)
        assert p.returncode == 0, p.stderr
        outs.add(p.stdout.strip())
    assert len(outs) == 1 and outs.pop() == ids.sha256_obj(obj)
