"""`--deps-by-module` (corpus_v5c): a row's BASE is its OWN declaration's deps record.

The 2026-09-27 mini gate found the defect: `scmd.tok.corpus.load_deps` keys by full name and the
last record read wins, while corpus_v5's FLT half declares one public name in several environments
(1,351 names over 5,409 declarations in `deps_ilean_v5c.jsonl`, 512 of them with differing deps).
A row could therefore be presented another declaration's premises. These tests pin the repair.
Each test that fires under the old keying has a quiet twin showing what does not move.
"""

from __future__ import annotations

import json

import pytest

from scmd.data.build import BuildStats, build_config_of, build_examples, sufficiency_violations
from scmd.data.shard import ShardGeometry
from scmd.tok.corpus import deps_union_by_name, load_deps, load_deps_by_module


class FakeTok:
    """Character codes, as in `test_data_build_join.py`: which text reaches a slot is what matters."""

    vocab_size = 16384

    def encode(self, text: str) -> list[int]:
        return [ord(c) % 512 for c in text]

    def encode_codec(self, codec_text: str) -> list[int]:
        return [ord(c) % 512 for c in codec_text]

    def encode_codec_with_offsets(self, codec_text: str):
        ids = self.encode_codec(codec_text)
        return ids, [(i, i + 1) for i in range(len(codec_text))]


TYPES = {"Foo.x": ("theorem x : True", "True"), "Foo.y": ("theorem y : True", "True")}


def _block(module: str, premise: str, ordinal: int) -> dict:
    return {"full_name": "Foo.bar", "module": module, "proof_source": f"by exact {premise}",
            "pp_type": "True", "stmt_source": "theorem bar : True", "_decl_ord": ordinal}


def _deps_file(tmp_path, records):
    p = tmp_path / "deps.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    return p


TWO_ENVS = [{"module": "P2M.A", "decls": [{"full_name": "Foo.bar", "module": "P2M.A",
                                            "deps": ["Foo.x"]}]},
            {"module": "P2M.B", "decls": [{"full_name": "Foo.bar", "module": "P2M.B",
                                            "deps": ["Foo.y"]}]}]


def _build(blocks, **kw):
    st = BuildStats()
    out = list(build_examples(iter(blocks), types=TYPES, tokenizer=FakeTok(),
                              geom=ShardGeometry(vocab_size=16384), stats=st, **kw))
    return out, st


def test_the_module_keyed_table_keeps_each_environments_record(tmp_path):
    p = _deps_file(tmp_path, TWO_ENVS)
    assert load_deps(p) == {"Foo.bar": ("Foo.y",)}                 # the defect: last one wins
    assert load_deps_by_module(p) == {("P2M.A", "Foo.bar"): ("Foo.x",),
                                      ("P2M.B", "Foo.bar"): ("Foo.y",)}


def test_a_repeated_key_is_accepted_when_identical_and_refused_when_it_disagrees(tmp_path):
    same = _deps_file(tmp_path, [TWO_ENVS[0], TWO_ENVS[0]])
    assert load_deps_by_module(same) == {("P2M.A", "Foo.bar"): ("Foo.x",)}
    clash = _deps_file(tmp_path, [TWO_ENVS[0], {"module": "P2M.A", "decls": [
        {"full_name": "Foo.bar", "module": "P2M.A", "deps": ["Foo.z"]}]}])
    with pytest.raises(ValueError, match="disagree"):
        load_deps_by_module(clash)


def test_the_name_level_union_keeps_order_and_unions_repeats():
    by_mod = {("A", "n"): ("p", "q"), ("B", "n"): ("q", "r"), ("A", "m"): ("z", "a")}
    assert deps_union_by_name(by_mod) == {"n": ("p", "q", "r"), "m": ("z", "a")}


def test_each_block_is_built_from_its_own_modules_record(tmp_path):
    """Fires under the old keying: module A's block is handed module B's premise."""
    p = _deps_file(tmp_path, TWO_ENVS)
    blocks = [_block("P2M.A", "Foo.x", 0), _block("P2M.B", "Foo.y", 1)]
    old, _ = _build([dict(b) for b in blocks], deps_by_name=load_deps(p))
    assert [list(e.deps) for e in old] == [["Foo.y"], ["Foo.y"]]
    new, st = _build([dict(b) for b in blocks], deps_by_name=deps_union_by_name(
        load_deps_by_module(p)), deps_by_key=load_deps_by_module(p))
    assert [list(e.deps) for e in new] == [["Foo.x"], ["Foo.y"]]
    assert st.n_emitted == 2


def test_a_name_declared_once_builds_the_same_either_way(tmp_path):
    """The quiet twin: where no other environment declares the name, nothing moves."""
    p = _deps_file(tmp_path, TWO_ENVS[:1])
    blocks = [_block("P2M.A", "Foo.x", 0)]
    old, _ = _build([dict(b) for b in blocks], deps_by_name=load_deps(p))
    new, _ = _build([dict(b) for b in blocks], deps_by_name=load_deps(p),
                    deps_by_key=load_deps_by_module(p))
    assert [(e.decl, list(e.deps), list(e.proof), [list(x) for x in e.premises]) for e in old] == \
           [(e.decl, list(e.deps), list(e.proof), [list(x) for x in e.premises]) for e in new]


def test_require_deps_record_asks_for_the_rows_own_record(tmp_path):
    """A block from a module with no record of its own is dropped, even though another module has a
    record under the same name; name keying would have emitted it with that record's BASE."""
    p = _deps_file(tmp_path, TWO_ENVS[:1])
    block = _block("P2M.C", "Foo.x", 2)
    kept, _ = _build([dict(block)], deps_by_name=load_deps(p), require_deps_record=True)
    assert len(kept) == 1
    dropped, st = _build([dict(block)], deps_by_name=load_deps(p), require_deps_record=True,
                         deps_by_key=load_deps_by_module(p))
    assert dropped == [] and st.n_no_deps_record == 1


def test_the_flag_is_corpus_identity_only_when_on():
    geom = ShardGeometry(vocab_size=16384)
    assert "deps_by_module" not in build_config_of(geom)
    assert build_config_of(geom, deps_by_module=True)["deps_by_module"] is True


class _Reader:
    def __init__(self, rows):
        self.rows = rows

    def __len__(self):
        return len(self.rows)

    def example(self, i):
        return self.rows[i]


def test_the_sufficiency_reread_joins_a_row_to_its_own_record_through_decl_ord():
    by_key = {("P2M.A", "Foo.bar"): ("Foo.x",), ("P2M.B", "Foo.bar"): ("Foo.y", "Foo.z")}
    rows = [{"decl": "Foo.bar", "decl_ord": 0, "premises": [[1]]},
            {"decl": "Foo.bar", "decl_ord": 1, "premises": [[1], [2]]}]
    key_of_ord = {0: ("P2M.A", "Foo.bar"), 1: ("P2M.B", "Foo.bar")}
    assert sufficiency_violations(_Reader(rows), {}, deps_by_key=by_key, key_of_ord=key_of_ord) == []
    # name keying cannot tell the two rows apart: one of them always reads the wrong count
    assert sufficiency_violations(_Reader(rows), {"Foo.bar": ("Foo.y", "Foo.z")}) != []
    # a row whose ordinal the build never saw is a violation, not a pass
    assert sufficiency_violations(_Reader(rows), {}, deps_by_key=by_key, key_of_ord={0: key_of_ord[0]})
