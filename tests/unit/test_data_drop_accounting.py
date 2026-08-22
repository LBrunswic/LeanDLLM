"""The drop breakdown must sum to the drop total — WR-48 and WR-122, closed structurally.

THE SAME DEFECT TWICE. A screen is added, its counter reaches `BuildStats.n_dropped`, and the
hand-written itemisation in `build_measurements` is not updated:

  * WR-48 (S8b): the breakdown summed to 2,998 of a stated 4,093, and the 1,095 missing were S8b's
    OWN new filter — the largest new drop reason, invisible in the breakdown that exists to explain
    drops.
  * WR-122 (corpus_v3): the same string summed to 19,452 of a stated 21,489. The missing 2,037 were
    `n_sorry_bearing` 597 + `n_unbuilt_module` 1,351 + `n_cross_source_loser` 89. So 597
    `sorry`-bearing blocks were screened out of the frozen corpus with the number appearing ZERO
    times in its committed report — beside a zero-tolerance `emitted_sorry_count` that the screen is
    precisely what satisfies.

Both were found by an auditor doing the arithmetic by hand. `DROP_COUNTERS` is now the one list:
`n_dropped` sums over it and the breakdown renders from it, so they cannot diverge. These tests are
what stop the next author reintroducing a literal.
"""
from __future__ import annotations

import inspect
import re

import pytest

from scmd.data.build import DROP_COUNTERS, BuildStats


def test_n_dropped_is_the_sum_of_the_declared_counters_and_nothing_else():
    """Set every counter to a distinct value; the total must be their sum. Distinct values so a
    transposition or a doubled term cannot cancel."""
    s = BuildStats()
    for i, (field, _) in enumerate(DROP_COUNTERS, start=1):
        setattr(s, field, i)
    want = sum(range(1, len(DROP_COUNTERS) + 1))
    assert s.n_dropped == want, f"n_dropped {s.n_dropped} != {want}"


def test_the_itemisation_sums_to_n_dropped_over_a_realistic_stats_object():
    """The property WR-48 and WR-122 both violated, asserted over the RENDERED numbers rather than
    over the counters — the defect was always in the prose, never in the arithmetic."""
    s = BuildStats(n_blocks=100, n_emitted=60)
    for i, (field, _) in enumerate(DROP_COUNTERS, start=1):
        setattr(s, field, i * 2)
    d = s.as_dict()
    rendered = ", ".join(f"{d.get(f, 0)} {p}" for f, p in DROP_COUNTERS)
    numbers = [int(x) for x in re.findall(r"(\d+) ", rendered + " ")]
    assert sum(numbers) == d["n_dropped"], (
        f"the breakdown sums to {sum(numbers)} against a stated {d['n_dropped']} — that is WR-122, "
        f"and it means a drop reason exists whose count reaches the total and not the prose")


def test_every_declared_counter_is_a_real_field_with_a_distinct_phrase():
    """A typo'd field name would silently contribute 0 to both the total and the breakdown, which
    is a drop reason vanishing from BOTH — worse than the defect this replaced."""
    s = BuildStats()
    fields, phrases = [f for f, _ in DROP_COUNTERS], [p for _, p in DROP_COUNTERS]
    for f in fields:
        assert hasattr(s, f), f"{f} is not a BuildStats field"
        assert isinstance(getattr(s, f), int)
    assert len(set(fields)) == len(fields), "a repeated field would double-count"
    assert len(set(phrases)) == len(phrases), "two reasons sharing a phrase are unreadable"


def test_the_emitter_renders_the_breakdown_from_the_list_and_not_from_literals():
    """The durable half. WR-48 was 'fixed' by adding one clause by hand, and WR-122 is what that
    bought: the next three screens repeated it. This asserts the row is GENERATED."""
    from scmd.data import cli

    src = inspect.getsource(cli.build_measurements)
    head = src[:src.index("shard.position_impossible_dep_count")]
    assert "DROP_COUNTERS" in head, "the n_examples row must render its breakdown from the list"
    for literal in ("n_over_kmax", "n_over_ly", "n_uncodable"):
        assert f"b['{literal}']" not in head and f'b["{literal}"]' not in head, (
            f"{literal} is spelled as a literal in the breakdown again — that is exactly how WR-48 "
            "and WR-122 happened. Add the reason to DROP_COUNTERS instead.")


@pytest.mark.parametrize("field,phrase", DROP_COUNTERS)
def test_each_drop_reason_is_named_in_prose_a_reader_can_act_on(field, phrase):
    """A breakdown that says `n_over_lt 6919` explains nothing to anyone who does not already know
    the field names. Each phrase must be English, not the identifier."""
    assert phrase and phrase != field
    assert "_" not in phrase.replace("_", " ").replace(" ", "_") or " " in phrase


# ══ corpus_v4's two screens: inert by default, and accounted when on ══════════════════════════════

def _one_block(name: str = "T.a", proof: str = "rfl"):
    """The smallest block `build_examples` will emit, so a screen can be tested in isolation."""
    return {"full_name": name, "proof_source": proof, "stmt_source": f"theorem {name} : True",
            "module": "M", "file": "M.lean", "char_start": 0, "spans": []}


def _run(blocks, **kw):
    from scmd.common.schemas import K_MAX, LP, LT, LY
    from scmd.data.build import build_examples
    from scmd.data.shard import ShardGeometry
    from scmd.tok.pure import PureTokenizer

    st = BuildStats()
    geom = ShardGeometry(lt=LT, ly=LY, lp=LP, name_lp=8, k_max=K_MAX, vocab_size=16384)
    out = list(build_examples(iter(blocks), deps_by_name={}, types={},
                              tokenizer=PureTokenizer.from_artifact("ms16k"),
                              geom=geom, stats=st, **kw))
    return out, st


def test_the_screens_are_inert_unless_their_flag_is_passed():
    """`[S32]` is what turns these on. Until then the build must be byte-identical, which is the
    `land it inert first` discipline every threshold-adjacent change in this repo follows."""
    out, st = _run([_one_block()])
    assert len(out) == 1 and st.n_emitted == 1
    assert st.n_unk_refused == 0 and st.n_screen_unverifiable == 0


def test_the_drop_list_screen_refuses_a_named_row_and_accounts_for_it():
    """GAP-RUNS-009 option (e). The list is an INPUT — this builder verifies nothing, which keeps
    M2 free of M1."""
    out, st = _run([_one_block("T.a"), _one_block("T.b")], drop_names=frozenset({"T.b"}))
    assert [e.decl for e in out] == ["T.a"]
    assert st.n_screen_unverifiable == 1
    assert st.n_blocks == st.n_emitted + st.n_dropped, "the accounting identity must still close"


def test_a_refused_row_is_not_also_counted_as_emitted():
    """The ordering bug this test exists for: the `<unk>` scan originally sat BESIDE the counters it
    feeds, which is AFTER `n_emitted += 1`. Refusing there would have made
    `n_blocks == n_emitted + n_dropped` false — the identity WR-122's whole accounting rests on."""
    blocks = [_one_block("T.a"), _one_block("T.unk", proof="rfl -- \U0001F852")]
    out, st = _run(blocks, refuse_unk=True)
    assert st.n_unk_refused == 1, "the arrow is outside ms16k's alphabet"
    assert [e.decl for e in out] == ["T.a"]
    assert st.n_emitted == 1
    assert st.n_blocks == st.n_emitted + st.n_dropped
    # ... and the EMITTED counters must not describe a row that was refused.
    assert st.n_unk_rows == 0 and st.n_unk_in_proof == 0


def test_without_the_flag_the_same_row_ships_and_is_counted_rather_than_refused():
    """The two states are different, and both are honest: report-only counts what shipped, the
    refusal drops it. What must never happen is a row counted in both."""
    blocks = [_one_block("T.unk", proof="rfl -- \U0001F852")]
    out, st = _run(blocks)
    assert len(out) == 1 and st.n_unk_rows == 1 and st.n_unk_refused == 0
    assert st.n_blocks == st.n_emitted + st.n_dropped


def test_every_drop_phrase_is_parseable_by_the_guard_that_reads_them():
    """The phrase rule, asserted rather than remembered — a violation is SILENT.

    The breakdown is `", ".join(f"{n} {phrase}")` and WR-48's guard parses it back with
    `(?<![(\\w])(\\d[\\d,]*)\\s+(?=[a-zA-Z])`. A phrase that starts with a non-letter is skipped; one
    containing `(` truncates the parse; one containing `,` over-splits. Any of the three makes the
    guard read a SHORT SUM, which is indistinguishable from the defect it exists to catch — so the
    guard would fail for the wrong reason, or worse, pass.

    Both mistakes were made while writing the list: a bracket took the parse to 7 clauses of 13, a
    leading backtick to 12.
    """
    for field, phrase in DROP_COUNTERS:
        assert phrase[:1].isalpha(), f"{field}: {phrase!r} must start with a letter"
        assert "(" not in phrase and ")" not in phrase, f"{field}: {phrase!r} has a bracket"
        assert "," not in phrase, f"{field}: {phrase!r} has a comma"
