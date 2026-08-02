"""pass@k — the guard, the transcription, and the brute force that makes both checkable.

`[S14]`'s whole `do_not_proceed_if` is one clause: `pass_at_k` must raise when `n <= k`. It guards
the most-quoted number in the project, so it is tested from three sides — the raise itself, the
labelled escape hatch that is the only other way to that value, and the message, which has to name
the escape hatch or the next caller will delete the guard instead of using it.

`bruteforce_agree = 1.0` is only evidence while the reference stays independent of the thing it
checks, so that independence is itself asserted — on the source, because it is a property of how
the function is written and not of any one call.
"""

from __future__ import annotations

import json
from fractions import Fraction
from math import comb, isclose
from pathlib import Path

import pytest

# numpy is imported unguarded on purpose. The `unit` tier's declared dependency is "stdlib + torch
# CPU" and numpy is a hard dependency of torch, so a host that can run this tier has it. A
# `skipif(numpy is None)` would be the exact idiom conftest.py exists to forbid: it would turn "the
# paper's own reference implementation was never checked" into a green run.
import numpy as np

from scmd.common.schemas import PASSK_KS, PASSK_N
from scmd.eval.passk import (BRUTEFORCE_N_MAX, FLOAT_TOL, NaiveEstimate, PassAtKError,
                             bruteforce_agree, bruteforce_disagreements, mean_pass_at_k, pass_at_k,
                             pass_at_k_bruteforce, pass_at_k_exact, pass_at_k_naive, pass_at_ks)


def _figure3_verbatim(n: int, c: int, k: int) -> float:
    """`chen2021codex` Figure 3, transcribed character-for-character from
    `references/pdf/2107.03374.pdf` (`pdftotext -q references/pdf/2107.03374.pdf - | sed -n
    '192,200p'`), its docstring stripped:

        def pass_at_k(n, c, k):
            if n - c < k: return 1.0
            return 1.0 - np.prod(1.0 - k / np.arange(n - c + 1, n + 1))

    Kept in the tests rather than in `scmd/eval` so that the shipped stdlib implementation is
    pinned against the paper's code and not merely against a reading of the paper's prose.
    """
    if n - c < k:
        return 1.0
    return 1.0 - np.prod(1.0 - k / np.arange(n - c + 1, n + 1))


# ── the guard: [S14]'s do_not_proceed_if ─────────────────────────────────────────────────────────

def test_pass_at_k_raises_when_n_is_not_greater_than_k():
    """`[S14].n_gt_k_enforced`. If this stops raising, every pass@32 the project ever publishes
    could have been computed from 32 samples, and nothing in the stored float would say so."""
    for n, k in ((32, 32), (1, 1), (8, 32), (64, 64)):
        with pytest.raises(PassAtKError):
            pass_at_k(n, 1, k)
        with pytest.raises(PassAtKError):
            pass_at_k_exact(n, 1, k)


def test_the_refusal_names_the_labelled_alternative():
    """A guard with no stated way past it gets deleted rather than obeyed. The message has to point
    at `pass_at_k_naive`, which is the one route to the value that keeps it labelled."""
    with pytest.raises(PassAtKError, match="pass_at_k_naive"):
        pass_at_k(32, 4, 32)


def test_pass_at_ks_refuses_the_whole_row_when_one_k_is_too_large():
    """All-or-nothing: a dict silently missing k=32 is a row a reader completes from memory."""
    with pytest.raises(PassAtKError):
        pass_at_ks(16, 4, ks=PASSK_KS)


def test_section_9s_pinned_n_admits_every_pinned_k():
    """n = 64, k in {1, 8, 32} — the pin exists so the margin is never thin. Read from schemas, so
    that moving the pin without revisiting this stage turns the suite red."""
    row = pass_at_ks(PASSK_N, 7, ks=PASSK_KS)
    assert set(row) == set(PASSK_KS)
    assert all(0.0 <= v <= 1.0 for v in row.values())
    assert max(PASSK_KS) < PASSK_N


# ── the brute force, and its independence ────────────────────────────────────────────────────────

def test_pass_at_k_agrees_with_brute_force_enumeration_for_every_n_up_to_twelve(gates):
    """`[S14].bruteforce_agree = 1.0`, against the pre-registered threshold rather than a literal.

    Both implementations are checked against the enumeration: the exact rational must be EQUAL to
    it, and Figure 3's float within FLOAT_TOL. A disagreement here means the estimator is not the
    quantity it is named for, which no amount of downstream care could repair.
    """
    assert bruteforce_disagreements() == []
    assert bruteforce_agree() == gates["S14"]["thresholds"]["bruteforce_agree"] == 1.0
    assert gates["S14"]["thresholds"]["n_gt_k_enforced"] is True


def test_the_brute_force_is_written_independently_of_the_estimator():
    """Asserted on the SOURCE, because it is a property of how the reference is written.

    A brute force that called `comb` — or worse, `pass_at_k_exact` — would make
    `bruteforce_agree = 1.0` a statement that one expression equals itself. It must enumerate.
    """
    import inspect

    src = inspect.getsource(pass_at_k_bruteforce)
    body = src.split('"""')[2]                    # past the docstring: the code, not its prose
    assert "combinations" in body, "the reference must enumerate subsets"
    for forbidden in ("comb(", "pass_at_k_exact", "_figure3", "prod"):
        assert forbidden not in body, (
            f"{forbidden!r} appears in pass_at_k_bruteforce's body. The reference must share no "
            "algebra with what it checks, or [S14].bruteforce_agree compares one expression to "
            "itself."
        )


def test_the_brute_force_refuses_section_9s_real_n():
    """C(64, 32) is 1.8e18 subsets. A refusal is a test failure; an accepted call is a test run
    that never returns, which is worse."""
    with pytest.raises(PassAtKError, match="brute force refuses"):
        pass_at_k_bruteforce(PASSK_N, 8, 32)
    assert BRUTEFORCE_N_MAX == 12


def test_the_brute_force_itself_is_right_on_a_case_countable_by_hand():
    """n=4, c=1, k=2: of the C(4,2)=6 pairs, the 3 containing the single correct sample are solved.

    The reference needs its own check — an off-by-one in the enumeration would move the estimator's
    verdict with it and the agreement test would still pass.
    """
    assert pass_at_k_bruteforce(4, 1, 2) == Fraction(3, 6)
    assert pass_at_k_bruteforce(4, 0, 2) == Fraction(0, 1)
    assert pass_at_k_bruteforce(4, 4, 2) == Fraction(1, 1)


# ── the transcription ────────────────────────────────────────────────────────────────────────────

def test_the_shipped_product_equals_codexs_own_figure_3_code():
    """The stdlib product against the paper's numpy one, over a grid that includes Codex's own
    n = 200, k <= 100 — the scale Figure 3 exists for and the one no brute force can reach."""
    for n, k in ((200, 100), (200, 1), (64, 32), (64, 1), (13, 12), (100, 50)):
        for c in range(0, n + 1, max(1, n // 17)):
            assert isclose(pass_at_k(n, c, k), float(_figure3_verbatim(n, c, k)),
                           rel_tol=0.0, abs_tol=FLOAT_TOL), (n, c, k)


def test_the_exact_rational_and_the_product_agree_where_the_paper_warned_they_might_not():
    """"Calculating this estimator directly results in very large numbers and numerical
    instability" — C(200,100) is 9.05e58. In Python that is an exact int and `Fraction` divides it
    exactly, so the two paths must agree; the instability is float64's, not the formula's."""
    assert comb(200, 100) > 9e58
    for c in (0, 1, 37, 99, 100, 150, 200):
        assert isclose(pass_at_k(200, c, 100), float(pass_at_k_exact(200, c, 100)),
                       rel_tol=0.0, abs_tol=FLOAT_TOL), c


# ── edge cases, exactly ──────────────────────────────────────────────────────────────────────────

def test_no_correct_samples_is_exactly_zero():
    for n, k in ((64, 32), (13, 1), (200, 100)):
        assert pass_at_k(n, 0, k) == 0.0
        assert pass_at_k_exact(n, 0, k) == 0


def test_all_correct_samples_is_exactly_one():
    for n, k in ((64, 32), (13, 1), (200, 100)):
        assert pass_at_k(n, n, k) == 1.0
        assert pass_at_k_exact(n, n, k) == 1


def test_pass_at_1_is_exactly_the_sample_mean():
    """k=1 collapses to c/n, and it must do so exactly — pass@1 is the number R4 is decided on."""
    for n in (2, 7, 64, 200):
        for c in range(n + 1):
            assert pass_at_k_exact(n, c, 1) == Fraction(c, n)
            assert isclose(pass_at_k(n, c, 1), c / n, rel_tol=0.0, abs_tol=FLOAT_TOL)


def test_fewer_failures_than_k_makes_success_certain():
    """Figure 3's `if n - c < k: return 1.0`, as a fact rather than as a branch: every k-subset
    must contain a correct sample once the failures cannot fill one."""
    n, k = 10, 4
    for c in range(n - k + 1, n + 1):
        assert pass_at_k(n, c, k) == 1.0
        assert pass_at_k_bruteforce(n, c, k) == 1


def test_the_estimate_is_monotone_in_c_and_in_k():
    """More correct samples cannot lower pass@k, and a larger budget cannot either. Both are
    properties of the estimand; a violation is an implementation error the point checks can miss."""
    n = 12
    for k in range(1, n):
        vals = [pass_at_k_exact(n, c, k) for c in range(n + 1)]
        assert vals == sorted(vals)
    for c in range(n + 1):
        vals = [pass_at_k_exact(n, c, k) for k in range(1, n)]
        assert vals == sorted(vals)


def test_bad_shapes_raise_rather_than_coerce():
    """`pass_at_k(64, 0.5, 1)` must not return a plausible float. c is a COUNT of verified proofs;
    a fractional one means the caller passed a rate, and a rate silently becomes c=0 under int()."""
    for args in ((64, 0.5, 1), (64.0, 1, 1), (64, 1, 1.0), (64, True, 1)):
        with pytest.raises(PassAtKError):
            pass_at_k(*args)                       # type: ignore[arg-type]
    for args in ((0, 0, 1), (64, 65, 1), (64, -1, 1), (64, 1, 0), (64, 1, -1)):
        with pytest.raises(PassAtKError):
            pass_at_k(*args)


# ── the naive value, and its label ───────────────────────────────────────────────────────────────

def test_the_naive_value_at_n_equals_k_is_the_solved_indicator():
    """(1) at n = k: C(n,k) = 1 and C(n-c,k) = 0 for c >= 1, so the estimate is 0 or 1 and nothing
    between. That is Kulal's "solved if any sample passes" — unbiased, per Codex's Appendix A, and
    carrying no information about the sampling distribution, which is why the project refuses it."""
    for c in range(33):
        assert pass_at_k_naive(32, c, 32).value == (1.0 if c else 0.0)
        assert pass_at_k_bruteforce(12, min(c, 12), 12) == (1 if c else 0)


def test_the_naive_value_is_not_a_float_and_says_which_estimate_it_is():
    """It must be impossible to write into a `pass@k` row by passing the wrong variable — [S15]'s
    `naive_estimator_in_passk_rows = 0` enforces the same rule in the store."""
    est = pass_at_k_naive(32, 4, 32)
    assert isinstance(est, NaiveEstimate) and not isinstance(est, float)
    assert est.unbiased is False and est.estimator == "naive"
    assert "naive" in str(est) and "high variance" in str(est)
    with pytest.raises(TypeError):
        _ = est + 0.0                              # type: ignore[operator]


def test_the_naive_value_matches_the_estimator_wherever_both_are_defined():
    """The two functions differ by the guard and by nothing else. If they ever diverge numerically,
    the guard has stopped being a policy and become a second implementation."""
    for n, k in ((64, 32), (13, 4), (200, 100)):
        for c in (0, 1, n // 3, n):
            assert pass_at_k_naive(n, c, k).value == pass_at_k(n, c, k)


def test_the_naive_value_still_refuses_to_draw_more_samples_than_exist():
    with pytest.raises(PassAtKError):
        pass_at_k_naive(8, 2, 32)


# ── the outer expectation ────────────────────────────────────────────────────────────────────────

def test_mean_pass_at_k_is_the_mean_over_problems_and_not_over_pooled_samples():
    """(1) is an expectation over PROBLEMS. Pooling (n, c) across problems and estimating once
    gives a different number whenever n varies, and §9's protocol lets it vary (a problem whose
    sampling was cut short still counts)."""
    problems = [(64, 64), (64, 0), (16, 8)]
    expected = (pass_at_k(64, 64, 8) + pass_at_k(64, 0, 8) + pass_at_k(16, 8, 8)) / 3
    assert mean_pass_at_k(problems, 8) == expected
    pooled_n = sum(n for n, _ in problems)
    pooled_c = sum(c for _, c in problems)
    assert not isclose(expected, pass_at_k(pooled_n, pooled_c, 8), abs_tol=1e-6), (
        "the fixture was chosen so the two aggregates differ; if they now agree it no longer "
        "distinguishes them"
    )
    with pytest.raises(PassAtKError):
        mean_pass_at_k([], 8)


# ── the record ───────────────────────────────────────────────────────────────────────────────────

def test_the_module_quotes_the_paper_rather_than_paraphrasing_it(repo):
    """The estimator's definition must be transcribed, not remembered — and the transcription must
    still be there. Checked against the archived PDF's own text so that an edit to either side
    fails rather than drifts (`references/pdf/2107.03374.pdf`, §2)."""
    src = (repo / "scmd" / "eval" / "passk.py").read_text(encoding="utf-8")
    assert "we generate n >= k samples" in src, "the sampling condition, as the paper states it"
    assert "numerical instability" in src, "the reason Figure 3's shape is the shipped one"
    assert "np.arange(n - c + 1, n + 1)" in src, "Figure 3 itself"
    # The correction that cost an independent grounding pass: Codex says n >= k, and calls the
    # n = k estimate unbiased. `n > k` is this project's decision, on variance grounds.
    assert "n >= k, not n > k" in src or "requires `n >= k`, not `n > k`" in src, (
        "the module must say, in its own text, that the n > k rule is the PROJECT's and not "
        "chen2021codex's — the attribution is the thing an independent pass found wrong"
    )


@pytest.mark.parametrize("module", ["scmd.eval.passk", "scmd.eval.diagnostics"])
def test_the_estimator_path_pulls_in_neither_lean_nor_a_tensor_library(module):
    """M7's arithmetic must be importable wherever a number needs re-deriving.

    `scmd.eval` is where M1 and M3 eventually meet (S15's injected `verify_fn`), but S14 is pure
    arithmetic and importing either from it would make re-checking a published pass@k require a
    built mathlib or a CUDA stack. Run in a fresh interpreter, because pytest has already imported
    numpy in-process and `sys.modules` would say nothing.
    """
    import json
    import subprocess
    import sys

    code = (f"import {module}, sys, json\n"
            "print(json.dumps(sorted({m.split('.')[0] for m in sys.modules} | "
            "{m for m in sys.modules if m.startswith('scmd.')})))\n")
    proc = subprocess.run([sys.executable, "-c", code], cwd=str(Path(__file__).parents[2]),
                          capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stderr
    got = set(json.loads(proc.stdout.strip().splitlines()[-1]))
    leaked = sorted(got & {"torch", "numpy", "scipy", "tokenizers"})
    leaked += sorted(m for m in got if m.startswith("scmd.lean"))
    assert not leaked, f"{module} pulled in {leaked}; S14 is stdlib arithmetic."


@pytest.mark.cpu_int
def test_the_estimator_holds_over_a_committed_verification_ledger(repo, fixture_sha):
    """A shape check at corpus scale, on the 200 rows S15's gold oracle will score.

    Each row stands in for one problem: `n` samples of which `c` verified. The point is not the
    number — no model has run — but that the estimator is total over the shapes the harness will
    actually hand it, including the 59 zero-dependency targets, and that pass@1 <= pass@8 <=
    pass@32 holds row by row at §9's pinned n.
    """
    fx = Path(repo) / "tests" / "fixtures" / "gold_oracle.jsonl"
    fixture_sha(fx)
    rows = [json.loads(ln) for ln in fx.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(rows) == 200

    # c is derived from the row rather than invented: one verified sample per gold dependency,
    # capped at n. It is a stand-in for a model's count, and it spans c = 0 (59 rows) to c = 13.
    for r in rows:
        c = min(len(r["deps"]), PASSK_N)
        row = pass_at_ks(PASSK_N, c, ks=PASSK_KS)
        assert row[1] <= row[8] <= row[32] <= 1.0
        assert row[1] == pytest.approx(c / PASSK_N)
        if c == 0:
            assert row[32] == 0.0
    assert sum(1 for r in rows if not r["deps"]) == 59, "the zero-dependency population"
