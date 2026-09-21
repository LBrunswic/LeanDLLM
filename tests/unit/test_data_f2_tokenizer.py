"""`premise.under_lp_frac` must be measured with the tokenizer the shard is BUILT with.

WHY THIS IS NOT A DETAIL. `Lp` is a budget in TOKENS, so its coverage is a statement about one
artifact. `cmd_f2_gate` curves several for comparison — that part is a report — but ONE block
produces the row `[S8b]`'s `lp_ladder` arbitrated `Lp = 80` on and `[S21]` gates, and it hardcoded
`ms16k`. corpus_v4 is built with `ms16kv4`, whose initial alphabet is 647 codepoints against
ms16k's 458, so measuring its gated coverage under ms16k would arbitrate the ladder on a budget the
corpus does not have.

`TRAINABLE` deliberately does NOT grow to fix this: eight sites read it, including `[S4]`'s and
`[S5]`'s measurement loops and `tok-train`'s default, and every one would silently gain an artifact.
"""
from __future__ import annotations

import argparse
import inspect

import pytest

from scmd.tok.artifacts import ARTIFACTS, TRAINABLE


def test_trainable_is_unchanged_so_the_s4_and_s5_loops_are_untouched():
    """The fix must not be 'add ms16kv4 to TRAINABLE'. That tuple is what `[S4]`'s chars/token
    loop, `[S5]`'s roundtrip loop and `make tok-train` all iterate."""
    assert TRAINABLE == ("ms32k", "ms16k")
    assert "ms16kv4" in ARTIFACTS and "ms16kv4" not in TRAINABLE


def test_f2_gate_takes_a_tokenizer_and_defaults_to_trainable():
    """Inert by default: every existing invocation passes no `--which` and must be byte-identical."""
    src = inspect.getsource(__import__("scmd.data.cli", fromlist=["cmd_f2_gate"]).cmd_f2_gate)
    assert 'getattr(args, "which"' in src, "the flag must be read"
    assert "keys or list(TRAINABLE)" in src, "and TRAINABLE must remain the default"


def test_the_gated_row_uses_the_shards_tokenizer_and_the_rule_is_narrow():
    """The block that produces `premise.under_lp_frac` — the SHARD's own arithmetic, `name_lp` plus
    the continuation-encoded rest — must select on `--which`, and only when it is unambiguous."""
    src = inspect.getsource(__import__("scmd.data.cli", fromlist=["cmd_f2_gate"]).cmd_f2_gate)
    assert 'open_tok("ms16k")' not in src, "the gated row must not hardcode a tokenizer"
    assert 'mixed_key = keys[0] if len(keys) == 1 else "ms16k"' in src, (
        "one key selects it; anything else keeps ms16k, so a multi-artifact comparison run cannot "
        "silently change which tokenizer the GATED row was measured with")
    assert 'detail["mixed_tokenizer"]' in src, \
        "and the artifact must record WHICH tokenizer produced its gated row"


def test_an_unknown_tokenizer_is_refused_rather_than_silently_defaulted():
    """A typo must not fall back to ms16k — that is the failure this whole change is about, with a
    different cause."""
    src = inspect.getsource(__import__("scmd.data.cli", fromlist=["cmd_f2_gate"]).cmd_f2_gate)
    assert "unknown tokenizer" in src


@pytest.mark.parametrize("key", ["ms16k", "ms16kv4"])
def test_both_candidate_artifacts_exist_and_are_the_pilot_geometry(key):
    """A v4 f2 run naming `ms16kv4` must find it, and it must be the same vocabulary size — the
    `Lp` comparison is only meaningful between artifacts of the same geometry."""
    assert ARTIFACTS[key].vocab_size == 16384
