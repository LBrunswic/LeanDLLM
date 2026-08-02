"""`tools/measure/premise_axioms.py`'s reply parser — the control behind its NEGATIVE result.

WHY THIS EXISTS
───────────────
The script answers "does any cited premise rest on an axiom outside `AMBIENT_V1.axioms`?" and the
answer over the full 110,181-name cited universe is **none** — every premise's closure is a subset
of `{propext, Classical.choice, Quot.sound}`. A negative result is worth exactly as much as the
evidence that the instrument could have said otherwise, which is the same reasoning that put
`paraphrase_planted_negative_rejected` in `gates.toml` and S0's "verify must reject a hand-edited
report" in the harness: a checker that never fires is indistinguishable from `return True`.

So these are planted positives, taken VERBATIM from a live REPL run on 2026-08-02 against the
pinned toolchain:

    theorem scmd_planted_sorry  : True         := by sorry
    theorem scmd_planted_native : (3:Nat) = 3  := by native_decide

`#print axioms` reports `sorryAx` for the first and — this is the part a denylist would miss — a
GENERATED per-declaration axiom `scmd_planted_native._native.native_decide.ax_1` for the second,
never `Lean.ofReduceBool` or `Lean.trustCompiler` by name. That is precisely why `ALLOWED_AXIOMS`
is an allowlist (`scmd/lean/ambient.py`), and the parser has to preserve the generated name intact
for the allowlist to reject it.

The third case is a parsing hazard rather than an axiom one: a mathlib name may END in `'` (7.35%
of cited names carry a suffix), and `#print axioms Foo.bar'` prints `'Foo.bar''`. A lazy regex
silently truncates that to `Foo.bar`, which does not match the name that was asked for — so the
verdict is dropped, the name is retried alone, dropped again, and lands in `n_unresolved` instead
of in a bucket. Every one of those would be a hole in the denominator of a claim of zero.

`unit` tier: the REPL replies are recorded here, so no Lean and no `$data_root`.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

from scmd.lean.ambient import ALLOWED_AXIOMS

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "tools" / "measure" / "premise_axioms.py"


def _load():
    """Import the script by path — `tools/` is not a package, exactly as `test_harness_report` does."""
    spec = importlib.util.spec_from_file_location("_premise_axioms", SCRIPT)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def mod():
    return _load()


def _reply(*datas: str, errors: tuple[str, ...] = ()):
    """A `ReplResult`-shaped stand-in: the parser only ever reads `.messages` and `.errors`."""
    return SimpleNamespace(
        messages=[{"severity": "info", "data": d} for d in datas],
        errors=[{"severity": "error", "data": e} for e in errors],
    )


# ── the planted positives ────────────────────────────────────────────────────────────────────────

def test_a_sorry_backed_premise_is_seen_and_rejected(mod):
    """`sorryAx` is the one that would matter most: a hole carried into a "verified" proof."""
    got, _ = mod.parse_reply(_reply("'scmd_planted_sorry' depends on axioms: [sorryAx]"))
    assert got == {"scmd_planted_sorry": ("sorryAx",)}
    assert [a for a in got["scmd_planted_sorry"] if a not in ALLOWED_AXIOMS] == ["sorryAx"]


def test_the_generated_native_decide_axiom_survives_parsing_intact(mod):
    """A denylist of the two names everyone quotes would pass this. The allowlist must see it."""
    ax = "scmd_planted_native._native.native_decide.ax_1"
    got, _ = mod.parse_reply(_reply(f"'scmd_planted_native' depends on axioms: [{ax}]"))
    assert got == {"scmd_planted_native": (ax,)}
    assert [a for a in got["scmd_planted_native"] if a not in ALLOWED_AXIOMS] == [ax]


def test_a_clean_premise_reports_the_empty_closure_not_a_missing_verdict(mod):
    """"does not depend on any axioms" must become `()`, never a dropped row.

    8,906 of the 110,181 cited premises print exactly this. If it parsed as "no verdict" they
    would be retried, dropped, and silently subtracted from the denominator.
    """
    got, _ = mod.parse_reply(_reply("'scmd_planted_clean' does not depend on any axioms"))
    assert got == {"scmd_planted_clean": ()}
    assert "scmd_planted_clean" in got, "an empty closure is a verdict, not an absence"


def test_a_name_ending_in_a_prime_is_not_truncated(mod):
    """`'Foo.bar'' depends on …` — the greedy group is load-bearing, not incidental."""
    got, _ = mod.parse_reply(_reply("'scmd_planted_prime'' does not depend on any axioms"))
    assert got == {"scmd_planted_prime'": ()}
    got2, _ = mod.parse_reply(_reply("'Nat.sub_one'' depends on axioms: [propext, Quot.sound]"))
    assert got2 == {"Nat.sub_one'": ("Quot.sound", "propext")}


# ── the shape the census depends on ──────────────────────────────────────────────────────────────

def test_axioms_are_sorted_so_a_closure_is_one_bucket_however_lean_orders_it(mod):
    """The census groups by axiom SET. Unsorted tuples would split one set across buckets."""
    a, _ = mod.parse_reply(_reply("'a' depends on axioms: [propext, Classical.choice, Quot.sound]"))
    b, _ = mod.parse_reply(_reply("'b' depends on axioms: [Quot.sound, propext, Classical.choice]"))
    assert a["a"] == b["b"] == ("Classical.choice", "Quot.sound", "propext")
    assert set(a["a"]) <= ALLOWED_AXIOMS, "the mathlib base is inside the allowed set"


def test_replies_are_matched_by_printed_name_never_by_position(mod):
    """One unparseable line takes the rest of its command with it, so position cannot be trusted.

    Here the middle query produced an error instead of a verdict. Position-matching would assign
    the third name's closure to the second — a wrong axiom set that no later check could catch.
    """
    got, errs = mod.parse_reply(_reply(
        "'first' does not depend on any axioms",
        "'third' depends on axioms: [sorryAx]",
        errors=("unknown identifier 'second'",),
    ))
    assert got == {"first": (), "third": ("sorryAx",)}
    assert "second" not in got, "a name with no verdict must stay unresolved, not inherit one"
    assert errs and "second" in errs[0]


def test_a_non_axiom_message_is_ignored_rather_than_parsed_as_a_verdict(mod):
    """The REPL interleaves other output; only the two `#print axioms` forms are verdicts."""
    got, _ = mod.parse_reply(_reply(
        "@Nat.succ : Nat -> Nat",                 # a `#check` reply riding in the same command
        "declaration uses 'sorry'",               # the WARNING, which is not a `#print axioms` line
        "'real' does not depend on any axioms",
    ))
    assert got == {"real": ()}


def test_the_script_takes_its_artifact_dir_from_the_constant_and_not_a_literal(mod):
    """The house rule `test_no_versioned_artifact_dir_is_written_twice_in_the_source` enforces.

    Asserted here too because this script resolves the deps artifact itself: if it ever grew its
    own `"deps_v3"` the census would keep reading a superseded corpus after the constant moved.
    """
    from scmd.lean.corpus import DEPS_DIR

    assert mod.DEPS_DIR == DEPS_DIR
    src = SCRIPT.read_text(encoding="utf-8")
    assert f'"{DEPS_DIR}"' not in src and f"'{DEPS_DIR}'" not in src
