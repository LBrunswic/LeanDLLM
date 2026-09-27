"""`scmd.data.ilean_deps` — BASE at depth 1 from Lean's own references, and the stamp that makes a
build refuse a deps file resolved under different inputs (corpus_v5c, rulings 1 + 5, 2026-09-26)."""
from __future__ import annotations

import json

import pytest

from scmd.data import ilean_deps as ild

AMB = frozenset({"Hard.unrenderable"})


def _row(**kw):
    row = {"mod": "P2M.Sol.S_X", "n": "P2MW.S_X.t",
           "target_refs": [[0, 3, "Nat"], [10, 14, "Set.univ"]],
           "refs": [[0, 7, "mul_comm"], [9, 13, "rfl"], [20, 24, "Eq.symm"], [30, 34, "Nat.zero"],
                    [40, 45, "P2MW.S_X.t"], [50, 58, "P2MW.S_X.t.go"], [60, 70, "Hard.unrenderable"],
                    [80, 84, "Set.univ"]],
           "proof_cont": [2], "proof_label": [3], "target_cont": []}
    row.update(kw)
    return row


def test_deps_are_the_written_first_pieces_statement_first_minus_self_labels_and_A():
    deps, dropped = ild.decl_deps(_row(), AMB)
    # statement first, then proof; core constants (Nat, rfl) are BASE (ruling 5); each once
    assert deps == ["Nat", "Set.univ", "mul_comm", "rfl"]
    assert dropped == {"cont_or_label": 2, "self": 2, "ambient": 1}


def test_a_target_continuation_is_excluded_too():
    deps, _ = ild.decl_deps(_row(target_cont=[1], refs=[]), frozenset())
    assert deps == ["Nat"]


def test_an_own_auxiliary_is_self_but_a_sibling_is_not():
    assert ild.is_own("P2MW.S_X.t.go", "P2MW.S_X.t")
    assert not ild.is_own("P2MW.S_X.tt", "P2MW.S_X.t")


def test_the_ambient_list_is_exact_names_with_the_file_sha(tmp_path):
    p = tmp_path / "a.json"
    p.write_text(json.dumps({"constants": [{"name": "X.y", "reason": "no #check reply"}]}))
    names, sha = ild.load_ambient(p)
    assert names == frozenset({"X.y"}) and len(sha) == 64


def _deps_file(tmp_path, stamp=None, n=2):
    p = tmp_path / "deps.jsonl"
    lines = []
    for i in range(n):
        rec = {"module": f"M{i}", "decls": [{"full_name": f"t{i}", "deps": ["a"]}]}
        if stamp is not None:
            rec["deps_stamp"] = stamp if not callable(stamp) else stamp(i)
        lines.append(json.dumps(rec))
    p.write_text("\n".join(lines) + "\n")
    return p


GOOD = ild.Stamp(occurrences_sha="o" * 64, ambient_sha="a" * 64, code_rev="abc").as_dict()


def test_the_stamp_check_passes_on_matching_inputs(tmp_path):
    st = ild.check_stamp(_deps_file(tmp_path, GOOD), ambient_sha="a" * 64,
                         occurrences_sha="o" * 64)
    assert st["rule"] == ild.DEPS_RULE and st["boundary"] == ild.BOUNDARY


def test_an_unstamped_deps_file_is_refused(tmp_path):
    with pytest.raises(ValueError, match="no deps_stamp"):
        ild.check_stamp(_deps_file(tmp_path, None), ambient_sha="a" * 64, occurrences_sha=None)


def test_a_different_ambient_list_is_refused(tmp_path):
    with pytest.raises(ValueError, match="ambient list"):
        ild.check_stamp(_deps_file(tmp_path, GOOD), ambient_sha="b" * 64, occurrences_sha=None)


def test_different_occurrences_are_refused(tmp_path):
    with pytest.raises(ValueError, match="occurrences"):
        ild.check_stamp(_deps_file(tmp_path, GOOD), ambient_sha="a" * 64,
                        occurrences_sha="x" * 64)


def test_a_file_assembled_from_two_runs_is_refused(tmp_path):
    other = dict(GOOD, code_rev="def")
    with pytest.raises(ValueError, match="different deps_stamps"):
        ild.check_stamp(_deps_file(tmp_path, lambda i: GOOD if i == 0 else other),
                        ambient_sha="a" * 64, occurrences_sha=None)


def test_another_rule_is_refused(tmp_path):
    with pytest.raises(ValueError, match="rule"):
        ild.check_stamp(_deps_file(tmp_path, dict(GOOD, rule="lexer_v1")), ambient_sha="a" * 64,
                        occurrences_sha=None)


# ── constitution Article 2: every declared-ambient constant is one token ─────────────────────────

def _ms16k():
    from scmd.tok.pure import PureTokenizer
    return PureTokenizer.from_artifact("ms16k")


def test_article2_declared_ambient_is_one_token():
    """The committed A_v5c, against the corpus tokenizer, bare and after a word. `cmd_build --ambient`
    refuses on the same function (`ambient_token_problems`), so this is the build's check run on the
    file that ships."""
    from pathlib import Path

    names, _sha = ild.load_ambient(Path(__file__).resolve().parents[2] / "config" / "sources"
                                   / "v5c-ambient.json")
    assert names, "A_v5c is empty — this test would pass vacuously"
    assert ild.ambient_token_problems(names, _ms16k().encode) == []


def test_a_multi_token_ambient_member_is_named():
    """FIRING: `Nat.succ_le` is `▁Nat.succ` `_le`."""
    got = ild.ambient_token_problems({"inferInstance", "Nat.succ_le"}, _ms16k().encode)
    assert len(got) == 1 and got[0].startswith("'Nat.succ_le' encodes to 2 token(s)")


def test_a_name_that_merges_with_its_context_is_refused():
    """A name that is one token alone but does not survive after a word is not one token in a proof."""
    def enc(s):
        return {"exact": [1], "X": [9], "exact X": [1, 7, 8]}[s]
    assert ild.ambient_token_problems({"X"}, enc) == ["'X' encodes to 1 token(s) bare and 2 after a word"]
