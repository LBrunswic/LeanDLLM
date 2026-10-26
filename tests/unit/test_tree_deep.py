"""Deep v6 trees through the sidecar build (2026-10-26).

The first v6b tree sidecar build (WP-P Phase 3, from 40ee9ec) died in pass 1 with `RecursionError`:
`dense_rename` (R1's forward renaming, never exercised on a full dump before v6) copied each renamed
row's `syntax` with `copy.deepcopy`, which recurses once per tree level, and a v6 tree is deeper
than Python's default limit. The module already ran `flatten_example` under a raised limit
(`RECURSION_LIMIT`), but only inside that one walk, in whatever worker reached it; every pass's
workers now run under it.
"""

from __future__ import annotations

import sys

from scmd.data.tree import build as B

DEPTH = 5_000


def _deep_row(depth: int = DEPTH) -> dict:
    """`h0` inside `depth` nested nodes, the proof starting at byte 0 of `src`."""
    t: list = ["atom", "h0", 0, 2]
    for _ in range(depth):
        t = ["node", "k", 0, 2, [t]]
    return {"c": 1, "src": "h0", "proof_off": 0, "syntax": t}


def _innermost(t: list) -> list:
    while t[0] == "node":
        t = t[4][0]
    return t


def test_a_renamed_row_deeper_than_the_default_recursion_limit_is_renamed():
    """Red before the fix (`RecursionError` in `copy.deepcopy`), at the interpreter's default limit —
    set here, because other test modules raise the process's limit and would hide the defect."""
    before = sys.getrecursionlimit()
    sys.setrecursionlimit(1_000)
    try:
        r = _deep_row()
        out = B.dense_rename(r, [[0, 2, "h0", "h_1"]])
    finally:
        sys.setrecursionlimit(before)
    assert out["src"] == "h_1" and out["dense_renamed"] == 1
    assert _innermost(out["syntax"]) == ["atom", "h_1", 0, 3]
    assert out["syntax"][2:4] == [0, 3]
    # the input row is untouched: the copy is a real copy at every level
    assert _innermost(r["syntax"]) == ["atom", "h0", 0, 2] and r["syntax"][2:4] == [0, 2]


def test_the_tree_copy_is_a_deep_copy_of_lists_and_dicts():
    t = ["node", "k", 0, 5, [["atom", "a", 0, 1], {"x": [1, [2, 3]]}, None, 7]]
    c = B._copy_tree(t)
    assert c == t
    c[4][0][1] = "b"
    c[4][1]["x"][1][0] = 9
    assert t[4][0][1] == "a" and t[4][1]["x"][1][0] == 2


def _limit(_: str) -> int:
    return sys.getrecursionlimit()


def test_every_pass_worker_runs_under_the_raised_recursion_limit():
    """In a `Pool` worker and in process (`jobs == 1`) alike."""
    assert all(n >= B.RECURSION_LIMIT for n in B._run_pass(2, {}, _limit, ["a", "b", "c"], 1))
    before = sys.getrecursionlimit()
    try:
        assert all(n >= B.RECURSION_LIMIT for n in B._run_pass(1, {}, _limit, ["a"], 1))
    finally:
        sys.setrecursionlimit(before)
