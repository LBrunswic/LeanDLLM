"""Encode, decode, and the parity between the two implementations of them.

`PureTokenizer` is a second implementation of a function the project already has, which is a
liability unless it is checked against the first one on real data. Everything here runs off
committed fixtures, so it runs on every commit and not only where mathlib is.
"""

from __future__ import annotations

import json

import pytest

from scmd.common.schemas import SPECIAL_TOKENS, UNK_ID
from scmd.tok.artifacts import COMPLETED, TRAINABLE, artifact_path
from scmd.tok.codec import CODEC, METASPACE
from scmd.tok.hf import LeanTokenizer
from scmd.tok.pure import PureTokenizer

pytestmark = pytest.mark.cpu_int

#: §4's worked example, verbatim from the whitepaper.
SECTION_4_EXAMPLE = "theorem Nat.succ_le_iff {m n : ℕ} : succ m ≤ n ↔ m < n := by omega"


def _decl_texts(repo, limit: int = 0) -> list[str]:
    out = []
    with (repo / "tests" / "fixtures" / "corpus_mini" / "decls.jsonl").open(encoding="utf-8") as fh:
        for line in fh:
            d = json.loads(line)
            out += [d[f] for f in ("stmt_source", "proof_source") if d.get(f)]
    return out[:limit] if limit else out


@pytest.fixture(scope="module", params=sorted(TRAINABLE + COMPLETED))
def both(request):
    """`(key, hf, pure)` — the same artifact through both implementations.

    The S26 twins are in the params on purpose: their spliced merges exist only in
    `model.merges`, so id-for-id parity here is the proof the completion never leaned on HF's
    added-token machinery, which `PureTokenizer` does not read.
    """
    key = request.param
    return key, LeanTokenizer.from_artifact(key), PureTokenizer.from_artifact(key)


def test_the_two_implementations_agree_id_for_id_on_real_declarations(both, repo):
    """A divergence here is a model that trains on one tokenisation and is evaluated on another."""
    key, hf, pure = both
    texts = _decl_texts(repo)
    assert len(texts) >= 60, "corpus_mini should carry both halves of ~60 declarations"
    for t in texts:
        assert hf.encode(t) == pure.encode(t), f"{key} disagrees on: {t[:80]!r}"


def test_the_two_implementations_agree_on_decoding_too(both, repo):
    key, hf, pure = both
    for t in _decl_texts(repo):
        ids = hf.encode(t)
        assert hf.decode(ids) == pure.decode(ids) == t, key


def test_every_committed_source_file_round_trips_through_both(both, repo):
    key, hf, pure = both
    for p in sorted((repo / "tests" / "fixtures" / "corpus_mini" / "sources").glob("*.lean")):
        text = p.read_text(encoding="utf-8")
        ids = hf.encode(text)
        assert ids == pure.encode(text), f"{key} / {p.name}"
        assert hf.decode(ids) == text, f"{key} / {p.name}"
        assert pure.decode(ids) == text, f"{key} / {p.name}"


def test_no_unknown_token_on_any_committed_text(both, repo):
    """`<unk>` in a proof is a character the model can never emit. The gate is zero, not 'rare'."""
    key, hf, _ = both
    for t in _decl_texts(repo):
        assert hf.count_unk(hf.encode(t)) == 0, key


def test_the_pre_tokenizer_matches_the_backend_exactly(both, repo):
    """The one step written twice. Metaspace's split rule is easy to get almost right."""
    key, hf, pure = both
    for t in _decl_texts(repo, limit=40):
        codec = CODEC.encode(t)
        want = [w for w, _ in hf.raw.pre_tokenizer.pre_tokenize_str(codec)]
        assert pure.pre_tokenize(codec) == want, f"{key}: {codec[:80]!r}"


def test_a_metaspace_marker_never_survives_into_decoded_text(both, repo):
    key, hf, _ = both
    for t in _decl_texts(repo):
        assert METASPACE not in hf.decode(hf.encode(t)), key


# ── §4's example ─────────────────────────────────────────────────────────────────────────────────

def test_section_4s_example_is_still_19_tokens_of_66_characters_under_the_legacy_artifact():
    """The published claim, checked against the artifact it was made on."""
    from tokenizers import Tokenizer
    assert len(SECTION_4_EXAMPLE) == 66
    leg = Tokenizer.from_file(str(artifact_path("legacy")))
    enc = leg.encode(SECTION_4_EXAMPLE)
    assert len(enc.ids) == 19
    assert "Nat.succ" in enc.tokens and "_le_iff" in enc.tokens, \
        "§4's finding is that identifiers merge whole rather than splitting on `.` and `_`"


@pytest.mark.parametrize("key", sorted(TRAINABLE))
def test_the_retrained_artifacts_reproduce_the_example_token_for_token(key):
    """19 tokens for 66 characters, unchanged from §4 — and now decodable as well.

    It was 20 at 32k and 21 at 16k before `LayoutCodec.LEAD`: a 66-character fragment starting at
    position 0 paid the bare `theorem` rather than the `▁theorem` the corpus trained. That the
    count returns exactly to the published 19 is the clearest single reading of what the lead does.
    """
    tok = LeanTokenizer.from_artifact(key)
    ids = tok.encode(SECTION_4_EXAMPLE)
    assert len(ids) == 19, "§4's example, same count as the legacy artifact"
    assert tok.decode(ids) == SECTION_4_EXAMPLE, "and unlike the legacy artifact, it comes back"
    pieces = [tok.id_to_token(i) for i in ids]
    assert f"{METASPACE}Nat.succ" in pieces and "_le_iff" in pieces, \
        "the merge §4 measured must survive the codec, or the 68% finding does not transfer"


def test_the_legacy_artifact_recovers_nothing_and_the_new_ones_recover_everything():
    """The negative test GAP-TOK-001 asks for, side by side with the positive one it motivated."""
    from tokenizers import Tokenizer
    text = "theorem t : True := by\n  constructor\n  · exact trivial"
    leg = Tokenizer.from_file(str(artifact_path("legacy")))
    got = leg.decode(leg.encode(text).ids)
    assert got != text
    assert "\n" not in got, "every newline is gone — this is the gap, not an approximation of it"
    assert got == " ".join(text.split()), "words joined by single spaces is all that survives"
    for key in TRAINABLE:
        tok = LeanTokenizer.from_artifact(key)
        assert tok.decode(tok.encode(text)) == text, key


# ── shapes the model will actually produce ───────────────────────────────────────────────────────

def test_special_ids_decode_to_their_spellings_in_both_paths(both):
    """`skip_special_tokens=False`. A dropped `<unk>` is a corruption that reads as a clean decode."""
    _key, hf, pure = both
    ids = list(range(len(SPECIAL_TOKENS)))
    assert hf.decode_codec(ids) == pure.decode_codec(ids)
    assert SPECIAL_TOKENS[UNK_ID] in hf.decode_codec([UNK_ID])


def test_an_out_of_range_id_does_not_crash_the_pure_decoder():
    """The sampler can emit anything before its constraints are asserted; decode must be total."""
    pure = PureTokenizer.from_artifact("ms32k")
    assert isinstance(pure.decode_codec([999999, 3, -1]), str)


def test_a_fragment_costs_the_same_with_or_without_a_space_in_front_of_it(both, repo):
    """`LayoutCodec.LEAD`'s point, on real declarations. Gated corpus-wide at 0.000% [m].

    Every statement and proof is a fragment starting at position 0, and without the lead each one
    paid the unmerged bare form of its first word. The invariance matters beyond the saving: §5.3
    gives a premise ONE slot serving every occurrence, so `exact Foo` and `[Foo,` must not tokenise
    the shared part differently.
    """
    key, hf, _ = both
    for t in _decl_texts(repo):
        bare, spaced = hf.encode(t), hf.encode(" " + t)
        assert len(bare) == len(spaced) - 1, key
        assert bare[1:] == spaced[2:], "the difference is the space alone, not a different split"
