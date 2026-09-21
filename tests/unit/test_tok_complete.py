"""[S26]: the merge-splice completion, the frozen originals, and the twins' one guarantee.

The parity half — HF and pure agreeing id-for-id on the twins — lives in
`test_tok_tokenizer.py`, whose `both` fixture now parametrizes over `TRAINABLE + COMPLETED`.
This file owns what is specific to completion: the pinned tactic list against the digest-frozen
ambient sets (the one place M1 and M4 meet, in a test), the splice mechanics, and the negative
test that the completion touched nothing it must not.
"""

from __future__ import annotations

import hashlib
import json

from scmd.common.schemas import SPECIAL_TOKENS
from scmd.lean.ambient import AUTOMATION_TACTICS, STRUCTURAL_TACTICS
from scmd.tok.artifacts import ARTIFACTS, COMPLETED, artifact, check_vocab_layout, load_artifact
from scmd.tok.codec import CODEC, METASPACE
from scmd.tok.complete import (COMPLETION_TACTICS, complete_doc, completion_budget,
                               plan_completion, verify_completion)
from scmd.tok.pure import PureTokenizer


def test_the_completion_list_is_the_frozen_ambient_union():
    """M4 does not import M1, so the list is transcribed — and THIS is the transcription check.

    A tactic added to the ambient sets without a matching completion entry (or vice versa) fails
    here, which is the only way the two spellings are allowed to exist.
    """
    assert set(COMPLETION_TACTICS) == AUTOMATION_TACTICS | STRUCTURAL_TACTICS
    assert list(COMPLETION_TACTICS) == sorted(COMPLETION_TACTICS), \
        "keep the tuple sorted — it is greppable documentation"


def test_every_base_tactic_is_one_token_on_every_completed_artifact():
    """[S26].tactic_single_frac's property, as a test — leading-space form, pure path."""
    for key in COMPLETED:
        tok = PureTokenizer.from_artifact(key)
        multi = [t for t in COMPLETION_TACTICS if len(tok.encode_codec(CODEC.encode(t))) != 1]
        assert not multi, f"{key}: still multi-token: {multi}"


def test_the_frozen_artifacts_did_not_move():
    """[S26].frozen_artifacts_unchanged as a test: the completion's negative space.

    ms32k and ms16k's bytes are provenance — their tokenizer_ids fold into corpus_v1/v2, the S21c
    pilot corpus and the s17 checkpoints — so the commit that lands the twins must leave both
    shas exactly where their committed CARDs put them.
    """
    for key in ("ms32k", "ms16k"):
        spec = artifact(key)
        card = json.loads(spec.card_path.read_text(encoding="utf-8"))
        assert hashlib.sha256(spec.path.read_bytes()).hexdigest() == card["tokenizer_id"], \
            f"{key}'s shipped bytes no longer match its committed CARD — the freeze is broken"


def test_completion_is_merges_not_added_tokens():
    """The twins' `added_tokens` is exactly the 8 specials, and every tactic is in model.vocab.

    An entry in `added_tokens` beyond the specials would be reachable by HF and invisible to
    `PureTokenizer` — the structural break `scmd.tok.complete`'s docstring names.
    """
    for key in COMPLETED:
        doc = load_artifact(key)
        assert [a["content"] for a in doc.get("added_tokens") or []] == list(SPECIAL_TOKENS), key
        vocab = doc["model"]["vocab"]
        missing = [t for t in COMPLETION_TACTICS if METASPACE + t not in vocab]
        assert not missing, f"{key}: not in model.vocab: {missing}"


def test_layout_holds_on_the_twins():
    for key in COMPLETED:
        check_vocab_layout(load_artifact(key), vocab_size=ARTIFACTS[key].vocab_size)


def test_the_shipped_ms16k_needs_exactly_the_recorded_splices():
    """The session measurement, pinned: 10 tactics missing from ms16k, 13 entries to fix them.

    This is a fact about the COMMITTED ms16k bytes — a retrain that shifts it fails
    `test_the_frozen_artifacts_did_not_move` first.
    """
    doc = load_artifact("ms16k")
    assert [p.tactic for p in plan_completion(doc)] == [
        "any_goals", "constructorm", "focus", "interval_cases", "nlinarith",
        "nth_rewrite", "polyrith", "refine'", "rfl'", "skip"]
    assert completion_budget(doc) == 13


def test_complete_doc_verifies_itself_and_keeps_plain_text():
    """The splice is additive at the text level: a tactic-free text tokenizes identically."""
    doc = load_artifact("ms16k")
    new, plans = complete_doc(doc)
    verify_completion(new)
    assert len(new["model"]["vocab"]) == len(doc["model"]["vocab"]) + sum(
        len(p.adds) for p in plans)
    plain = "theorem add_comm' (a b : Nat) : a + b = b + a := Nat.add_comm a b"
    before = PureTokenizer.from_doc(doc).encode_codec(CODEC.encode(plain))
    after = PureTokenizer.from_doc(new).encode_codec(CODEC.encode(plain))
    assert before == after


def test_the_twin_cards_record_the_splice_arithmetic():
    """`base_vocab_size + n_spliced == vocab_size` — the fixed point, as the CARD states it."""
    for key in COMPLETED:
        card = json.loads(artifact(key).card_path.read_text(encoding="utf-8"))
        extra = card["extra"]
        assert extra["base_vocab_size"] + extra["n_spliced"] == ARTIFACTS[key].vocab_size, key
        assert set(extra["completed_tactics"]) <= set(COMPLETION_TACTICS), key
        assert card["roundtrip_files"] == card["n_holdout_files"] == 408, \
            f"{key}: the holdout round-trip is the S4 bar and it is not negotiable"
        assert card["unk_tokens"] == 0, key
