"""The `measure` tier: §4's holdout figures, re-derived in the suite rather than trusted.

`tools/scoreboard.py emit --measurements` reads a JSON a CLI command wrote, so on its own the gate
proves that a file exists with the right numbers in it. These tests re-run the measurement from
mathlib and assert the same rows, which is what makes the tier evidence instead of transcription.

The corpus round-trip is NOT here. It needs S2's 707 MB `records.jsonl`, which lives only on the
host that ran the extraction — the same reason `canon` is not part of `make report-S3`. What
travels is `roundtrip_v1/measurements.json`, and `test_the_corpus_pass_is_present_and_agrees`
checks the committed report against it rather than pretending to recompute it.
"""

from __future__ import annotations

import json

import pytest

from scmd.tok.artifacts import TRAINABLE, artifact, artifact_path
from scmd.tok.measure import failing, holdout_measurements
from scmd.tok.split import seed0_split

pytestmark = pytest.mark.measure


@pytest.fixture(scope="module")
def holdout(host_cfg):
    return seed0_split(host_cfg.lean.mathlib_root).holdout


def test_every_holdout_row_passes_its_pre_registered_threshold(holdout, gates, host_cfg):
    """The whole §4 table, from mathlib, against `config/gates.toml` — nothing read from a file."""
    from scmd.tok.cli import measure_legacy
    from scmd.tok.hf import LeanTokenizer

    detail = {"split": {"n_holdout": len(holdout)},
              "legacy": measure_legacy(holdout, artifact_path("legacy"))}
    for key in TRAINABLE:
        tok = LeanTokenizer.from_artifact(key)
        chars = tokens = ok = unk = 0
        for p in holdout:
            text = p.read_text(encoding="utf-8", errors="replace")
            ids = tok.encode(text)
            chars += len(text)
            tokens += len(ids)
            unk += tok.count_unk(ids)
            ok += tok.decode(ids) == text
        detail[key] = {"chars": chars, "tokens": tokens, "chars_per_token": chars / tokens,
                       "roundtrip_files": ok, "n_files": len(holdout), "unk": unk,
                       "vocab_size": tok.vocab_size}
    detail["initial_alphabet"] = json.loads(
        artifact("ms32k").card_path.read_text(encoding="utf-8"))["initial_alphabet"]

    rows = holdout_measurements(detail, gates["S4"]["thresholds"])
    assert failing(rows) == [], "\n".join(
        f"{r['key']}: {r['measured']} vs {r['target']} {r['tol']}" for r in failing(rows))

    by_key = {r["key"]: r for r in rows}
    assert by_key["tok.legacy_roundtrip"]["measured"] == 0, \
        "GAP-TOK-001: the legacy artifact recovers no holdout file, and that is the record of it"
    for key in TRAINABLE:
        assert by_key[f"tok.holdout_roundtrip_{key}"]["measured"] == len(holdout)


def test_the_card_beside_each_artifact_matches_a_fresh_measurement(holdout):
    """A card is a claim about a training run. This is the run's own holdout figure, re-taken."""
    from scmd.tok.hf import LeanTokenizer
    for key in TRAINABLE:
        card = json.loads(artifact(key).card_path.read_text(encoding="utf-8"))
        tok = LeanTokenizer.from_artifact(key)
        chars = sum(len(p.read_text(encoding="utf-8", errors="replace")) for p in holdout)
        tokens = sum(len(tok.encode(p.read_text(encoding="utf-8", errors="replace")))
                     for p in holdout)
        assert chars == card["holdout_chars"] and tokens == card["holdout_tokens"], key
        assert abs(chars / tokens - card["chars_per_token"]) < 1e-9


def test_the_corpus_pass_is_present_and_its_rows_follow_from_its_own_counts(host_cfg, gates,
                                                                            artifact_sha):
    """The one pass that runs on the other host, so it is checked rather than recomputed.

    `measurements.json` is a derived view of `SUMMARY.json`'s counts, and re-deriving it here is
    what makes a hand-edited row fail: the verdicts must follow from 393,857 and 196,929, not from
    whatever a text editor left in the file.

    An absent directory is a real state — a fresh clone that has not received the pass — and it
    fails loudly rather than letting the stage read as complete.
    """
    from scmd.tok.artifacts import measure_dir
    from scmd.tok.measure import corpus_roundtrip_measurements

    d = measure_dir("roundtrip", host_cfg.data_root)
    assert (d / "measurements.json").is_file(), (
        f"{d} is missing. Run `make tok-roundtrip` on the host with S2's records.jsonl and copy "
        "the output directory here — the same way canon_v1 travels.")
    artifact_sha(d / "measurements.json")  # the `measure` attestation: the bytes checked below
    artifact_sha(d / "SUMMARY.json")
    rows = json.loads((d / "measurements.json").read_text(encoding="utf-8"))
    summary = json.loads((d / "SUMMARY.json").read_text(encoding="utf-8"))
    assert corpus_roundtrip_measurements(summary["detail"], gates["S4"]["thresholds"]) == rows, \
        "measurements.json does not follow from the counts beside it"

    by_key = {m["key"]: m for m in rows}
    assert failing(rows) == []
    assert by_key["tok.roundtrip_frac"]["measured"] == 1.0
    assert by_key["tok.uncodable_texts"]["measured"] == 0
    for key in TRAINABLE:
        assert by_key[f"tok.corpus_unk_{key}"]["measured"] == 0
        assert by_key[f"tok.lead_invariance_pct_{key}"]["measured"] == 0.0
    assert summary["detail"]["parsed_blocks"] >= gates["S4"]["thresholds"]["parsed_blocks_min"]
    assert summary["host"] and summary["mathlib_rev"].startswith("fabf563a")
