"""X-064 M0 reducer: its estimator, bootstrap and failure classes agree with the campaign's own code."""
import importlib.util
from pathlib import Path

import pytest

from scmd.eval.passk import pass_at_k as campaign_pass_at_k

_spec = importlib.util.spec_from_file_location(
    "x064_m0", Path(__file__).resolve().parents[2] / "tools/measure/x064_m0.py")
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)


@pytest.mark.parametrize("n,c,k", [(32, 0, 1), (32, 5, 8), (64, 63, 32), (160, 7, 16), (160, 160, 1)])
def test_pass_at_k_matches_campaign_estimator(n, c, k):
    assert M.pass_at_k(n, c, k) == pytest.approx(campaign_pass_at_k(n, c, k), abs=1e-12)


def test_pass_at_k_refuses_n_le_k():
    with pytest.raises(ValueError):
        M.pass_at_k(32, 1, 32)


def test_classify_counts_decode_parse_other_accepted_unverified():
    ver = {("t", "a"): {"verdict": "accepted"},
           ("t", "b"): {"verdict": "rejected", "reason": "elab_error: unexpected token ')'; expected ']'"},
           ("t", "c"): {"verdict": "rejected", "reason": "elab_error: `simp` made no progress"}}
    draws = [{"target": "t", "draw": 0, "proof_sha": "a", "text": "x", "decode_error": None},
             {"target": "t", "draw": 1, "proof_sha": "b", "text": "x", "decode_error": None},
             {"target": "t", "draw": 2, "proof_sha": "c", "text": "x", "decode_error": None},
             {"target": "t", "draw": 3, "proof_sha": None, "text": None, "decode_error": "DecodeError"},
             {"target": "t", "draw": 4, "proof_sha": "z", "text": "x", "decode_error": None}]
    pt = M.per_target(draws, ver)
    assert pt["t"] == ["accepted", "parse_error", "other_rejection", "decode_error", "unverified"]
    assert M.mix(pt, ["t"])["syntax_error_rate"] == pytest.approx(0.4)


def test_repeated_draw_index_raises():
    d = {"target": "t", "draw": 0, "proof_sha": "a", "text": "x", "decode_error": None}
    with pytest.raises(ValueError):
        M.per_target([d, dict(d)], {})


def test_bootstrap_is_seeded_and_brackets_the_mean():
    v = [0.0, 1.0, 0.5, 0.25] * 10
    lo, hi = M.bootstrap_ci(v)
    assert M.bootstrap_ci(v) == [lo, hi] and lo <= sum(v) / len(v) <= hi


@pytest.mark.parametrize("reason,parse", [
    ("elab_error: unexpected token ')'; expected ']'", True),
    ("elab_error: unexpected identifier; expected '['", True),
    ("elab_error: unknown tactic", True),
    ("elab_error: Application type mismatch: The argument\n  h has type\n  A\nbut is expected to have type\n  B", False),
    ("elab_error: `obtain` requires either an expected type or a value.", False),
    ("elab_error: Function expected at\n  rfl", False),
])
def test_parse_class_is_a_parser_message_not_the_word_expected(reason, parse):
    ver = {("t", "a"): {"verdict": "rejected", "reason": reason}}
    d = {"target": "t", "draw": 0, "proof_sha": "a", "text": "x", "decode_error": None}
    assert (M.classify(d, ver) == "parse_error") is parse


def _tree(status, *, text=None, sha=None, err=None):
    return {"target": "t", "draw": 0, "tree_status": status, "text": text, "proof_sha": sha,
            "decode_error": err if err is not None else (None if status == "ok" else status)}


def test_classify_tree_refines_decode_error_into_the_tree_classes():
    """A code-tree draw's failure before the kernel is one of the TREE classes; a printed tree takes
    X-064's classes exactly as a flat text does; and `classify` alone still calls every tree failure
    `decode_error`, so `v5e_score.join` and the old reducer agree on what a failure is."""
    ver = {("t", "a"): {"verdict": "accepted"},
           ("t", "b"): {"verdict": "rejected", "reason": "elab_error: unexpected token ')'; expected ']'"},
           ("t", "c"): {"verdict": "rejected", "reason": "elab_error: Unknown identifier `x`"}}
    cases = [(_tree("step_cap"), "tree_unfinished"), (_tree("illegal"), "tree_bug"),
             (_tree("canvas_overflow"), "tree_bug"),
             (_tree("ok", err="render_error:DecodeError: …"), "tree_render_error"),
             (_tree("ok", err="tree_print_failed:escape_parse_error"), "tree_print_failed"),
             (_tree("ok"), "tree_unprinted"),
             (_tree("ok", text="x", sha="a"), "accepted"), (_tree("ok", text="x", sha="b"), "parse_error"),
             (_tree("ok", text="x", sha="c"), "other_rejection"), (_tree("ok", text="x", sha="z"), "unverified")]
    for d, want in cases:
        assert M.classify_any(d, ver) == want, d
        assert want in M.TREE_CLASSES or want in M.CLASSES
        if want in M.TREE_CLASSES:
            assert M.classify(d, ver) == "decode_error"
    flat = {"target": "t", "draw": 0, "proof_sha": "a", "text": "x", "decode_error": None}
    assert M.classify_any(flat, ver) == M.classify(flat, ver) == "accepted"


def test_the_classify_subcommand_writes_every_draw_s_class(tmp_path, capsys):
    import json
    job = tmp_path / "job"
    job.mkdir()
    rows = [_tree("step_cap"), {**_tree("ok", text="x", sha="a"), "draw": 1}]
    (job / "draws.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (tmp_path / "v.jsonl").write_text(json.dumps({"target": "t", "proof_sha": "a", "verdict": "accepted"}) + "\n")
    assert M.main(["classify", "--draws", str(job), "--verdicts", str(tmp_path / "v.jsonl"),
                   "--out", str(tmp_path / "c.jsonl")]) == 0
    got = [json.loads(x)["class"] for x in (tmp_path / "c.jsonl").read_text().splitlines()]
    assert got == ["tree_unfinished", "accepted"]
    assert json.loads(capsys.readouterr().out)[str(job / "draws.jsonl")]["classes"] == \
        {"tree_unfinished": 1, "accepted": 1}
