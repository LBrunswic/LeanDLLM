"""corpus_v4's tokenizer: the union split, the alphabet it buys, and one parity break it exposed.

`ms16kv4` is ms16kt's recipe trained on the UNION of every admitted source's own seed-0 train half
minus linglib, instead of on mathlib alone. ms16k and ms32k stay byte-frozen — a NEW KEY is the
only way to change an alphabet without orphaning corpus_v1/v2/v3, the s17 checkpoints and every
committed [S4]/[S5] figure.
"""
from __future__ import annotations

import json

import pytest

from scmd.tok.artifacts import ARTIFACTS, artifact, artifact_path
from scmd.tok.codec import CODEC
from scmd.tok.pure import PureTokenizer

pytestmark = pytest.mark.cpu_int


def _card(key: str) -> dict:
    return json.loads((artifact(key).card_path).read_text(encoding="utf-8"))


def test_the_v4_artifact_exists_and_is_the_pilot_geometry():
    spec = ARTIFACTS["ms16kv4"]
    assert spec.vocab_size == 16384 and spec.retrainable and spec.completed
    assert artifact_path("ms16kv4").is_file()


def test_it_was_trained_on_the_union_and_the_card_says_so_with_an_honest_denominator():
    """`roundtrip_files / n_holdout_files` must not read a SKIP as a FAILURE. A skipped file
    carries a character `LayoutCodec.check` rejects and was never measured; a failure means the
    tokenizer lost information. The card carries both."""
    c = _card("ms16kv4")
    assert c["n_train_files"] > 12000, "the union is ~1.7x mathlib's 7,761"
    assert c["n_holdout_skipped"] >= 1, "at least one union file carries a tab or a no-break space"
    measured = c["n_holdout_files"] - c["n_holdout_skipped"]
    assert c["roundtrip_files"] <= measured
    # 3 genuine failures, and each is a file carrying one of the residual unrepresentable chars.
    assert measured - c["roundtrip_files"] <= 5, "more than a handful means an alphabet regression"


def test_the_union_alphabet_is_materially_larger_than_mathlibs():
    """The whole reason the artifact exists. ms16k's alphabet was counted over mathlib's train
    half, which is why corpus_v3 shipped 6,376 `<unk>`, 818 of them inside PROOFS."""
    assert _card("ms16kv4")["initial_alphabet"] > _card("ms16k")["initial_alphabet"] + 100


def test_ms16k_and_ms32k_are_byte_frozen_by_this_change():
    """The `ms16kt` precedent, asserted rather than promised: a new alphabet gets a NEW KEY, so
    every corpus_id, checkpoint and committed [S4] figure keyed to the old ones still re-derives."""
    for key, want in (("ms16k", 3.8206), ("ms32k", 4.0888)):
        assert round(_card(key)["chars_per_token"], 4) == want, key


def test_a_leading_space_decodes_differently_in_pure_and_hf_and_it_predates_this_artifact():
    """GAP-M4-003. `PureTokenizer.decode` drops a leading space that the HF decoder preserves —
    IDS ARE IDENTICAL, so this is a decode-side divergence and not a tokenisation one.

    It predates corpus_v4 and affects ms16k and ms32k identically; it was never observed because no
    mathlib file begins with a space and `pure.py`'s parity fixtures are mathlib fragments. The
    union has such files (`CompPoly/Univariate/Raw.lean`), which is what surfaced it.

    Pinned as a KNOWN divergence rather than repaired here: the fix is a `pure.py` decode change,
    and `[S5]`'s round-trip figures are measured through the HF path, so repairing it silently
    would move which of the two is authoritative. This test is what stops that being invisible.
    """
    from tokenizers import Tokenizer

    text = " /-\nhello\n-/\n"
    for key in ("ms16k", "ms32k", "ms16kv4"):
        enc = CODEC.encode(text)
        pure = PureTokenizer.from_artifact(key)
        raw = Tokenizer.from_file(str(artifact_path(key)))
        ids_pure, ids_hf = pure.encode_codec(enc), raw.encode(enc).ids
        assert ids_pure == ids_hf, f"{key}: the divergence is in DECODE, not in the ids"
        assert CODEC.decode(raw.decode(ids_hf)) == text, f"{key}: HF preserves the leading space"
        assert CODEC.decode(pure.decode(ids_pure)) != text, (
            f"{key}: pure is expected to DROP it. If this now passes, the divergence was repaired "
            "— close GAP-M4-003 and update [S5]'s provenance in the same commit.")


def test_measure_holdout_refuses_a_wrapper_tokenizer_instead_of_skipping_everything():
    """The guard that made this artifact's own numbers trustworthy. `LeanTokenizer`/`PureTokenizer`
    codec-encode INSIDE `.encode()`, so `tok.encode(codec.encode(text))` encodes twice and trips the
    newline-marker guard on every file. The first draft of the skip logic reported
    `measured 0, ok 0, skipped 658` as a clean result — a guard that skips is indistinguishable
    from one that passed."""
    from scmd.tok.train_bpe import measure_holdout

    files = [artifact(k).card_path for k in ("ms16k", "ms32k")] * 10
    with pytest.raises(ValueError, match="not a corpus property"):
        measure_holdout(PureTokenizer.from_artifact("ms16kv4"), files)
