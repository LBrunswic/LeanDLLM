"""`tools/corpus/comment_audit.py` — Article 13's corpus-wide counts, on a shard small enough to read.

The shard is real: ms16k ids, decoded by the same path the compliance bundle uses. So a count here
fails if the decoding stops seeing a comment, not only if the tally arithmetic is wrong.
"""
from __future__ import annotations

from scmd.common.schemas import SHARD_SCHEMA
from scmd.data.shard import Example, Manifest, ShardGeometry, write_shard
from scmd.tok.artifacts import tokenizer_id
from scmd.tok.pure import PureTokenizer
from tools.corpus.comment_audit import Tally, audit_shard

V = 16384
CLASS_SLOT = "(α : Type) : Prop where /-- a field -/ f : True"
PLAIN_SLOT = "(a : ℕ) : a = a"
ROWS = [
    ("Foo.a (x : ℕ) : x = x -- why", "by\n  rfl", [PLAIN_SLOT]),
    ("Foo.b : True", "by\n  -- a step\n  trivial", [CLASS_SLOT, PLAIN_SLOT]),
    ("Foo.c : True", 'by exact "--"', [CLASS_SLOT]),
]


def _shard(tmp_path):
    tok = PureTokenizer.from_artifact("ms16k")
    geom = ShardGeometry(vocab_size=V)
    exs = [Example(decl=t.split()[0], target=tok.encode(t), proof=tok.encode(p),
                   premises=[tok.encode(s) for s in slots], deps=[f"d{j}" for j in range(len(slots))])
           for t, p, slots in ROWS]
    man = Manifest(schema=SHARD_SCHEMA, corpus_id="c", tokenizer_id=tokenizer_id("ms16k"),
                   geometry=geom, n_examples=0, split="all", seed=0)
    write_shard(tmp_path, iter(exs), manifest=man, geom=geom)
    return tmp_path


def test_every_stream_is_counted_and_a_string_is_not_a_comment(tmp_path):
    r = audit_shard(_shard(tmp_path))
    assert r["tokenizer_key"] == "ms16k" and r["rows"] == 3
    assert r["target"]["with_comment"] == 1 and r["target"]["by_kind"] == {"line": 1}
    assert r["proof"]["with_comment"] == 1                # row 2's "--" is a string literal
    assert r["slot_occurrences"]["n"] == 4 and r["slot_occurrences"]["with_comment"] == 2
    assert r["slot_occurrences"]["by_kind"] == {"doc": 2}
    assert r["distinct_slots"] == 2 and r["distinct_slots_with_comment"] == 1
    assert r["rows_with_slot_comment"] == 2 and r["rows_with_any_comment"] == 3


def test_a_tally_counts_characters_and_kinds():
    t = Tally()
    assert t.add("a -- b") and not t.add("c")
    d = t.as_dict()
    assert (d["n"], d["with_comment"], d["chars"], d["comment_chars"]) == (2, 1, 7, 4)
    assert d["by_kind"] == {"line": 1}


# --- amendment row 6: the source side, where the renderer ate the marker -------------------------

#: records.jsonl declarations, in file order, so the list index IS the provenance ordinal.
RECORDS = [
    ("Foo.a", "theorem Foo.a (x : ℕ) : x = x"),
    ("Prem.eaten", "@[simp high] -- High priority shortcut lemma\nlemma Prem.eaten (a : ℕ) : a = a"),
    ("Prem.plain", "/-- The doc of the plain premise. -/\ntheorem Prem.plain (a : ℕ) : a = a"),
    ("Foo.b", "-- a target note whose marker was eaten\ntheorem Foo.b : True"),
]
EATEN = "High priority shortcut lemma lemma Prem.eaten (a : ℕ) : a = a"
PLAIN = "(a : ℕ) : a = a"
#: (decl, ordinal, target as shown, slots as shown, deps): what the SOURCE renderer produced.
SOURCE_ROWS = [
    ("Foo.a", 0, "Foo.a (x : ℕ) : x = x", [EATEN], ["Prem.eaten"]),
    ("Foo.b", 3, "Foo.b a target note whose marker was eaten theorem Foo.b : True",
     [PLAIN, EATEN], ["Prem.plain", "Prem.eaten"]),
]


def _source_inputs(tmp_path, *, prov=True, deps_for_b=("Prem.plain", "Prem.eaten")):
    import json

    tok = PureTokenizer.from_artifact("ms16k")
    geom = ShardGeometry(vocab_size=V)
    exs = [Example(decl=d, target=tok.encode(t), proof=tok.encode("by\n  rfl"),
                   premises=[tok.encode(s) for s in slots], deps=deps,
                   prov=(o >> 16, o & 0xFFFF) if prov else ())
           for d, o, t, slots, deps in SOURCE_ROWS]
    man = Manifest(schema=SHARD_SCHEMA, corpus_id="c", tokenizer_id=tokenizer_id("ms16k"),
                   geometry=geom, n_examples=0, split="all", seed=0)
    shard = tmp_path / "shard"
    write_shard(shard, iter(exs), manifest=man, geom=geom)
    rec = tmp_path / "records.jsonl"
    rec.write_text(json.dumps({"module": "M", "decls": [
        {"full_name": n, "module": "M", "stmt_source": s, "pp_type": "T"} for n, s in RECORDS]})
        + "\n", encoding="utf-8")
    deps = tmp_path / "deps.jsonl"
    deps.write_text(json.dumps({"module": "M", "decls": [
        {"full_name": "Foo.a", "deps": ["Prem.eaten"]},
        {"full_name": "Foo.b", "deps": list(deps_for_b)}]}) + "\n", encoding="utf-8")
    return shard, str(rec), str(deps)


def test_the_source_side_counts_what_the_lexer_cannot_see(tmp_path):
    shard, rec, deps = _source_inputs(tmp_path)
    r = audit_shard(shard, rec, deps, workers=2)
    # The lexer sees nothing: every marker was eaten or stripped.
    assert r["target"]["with_comment"] == 0 and r["slot_occurrences"]["with_comment"] == 0
    s = r["source"]
    assert s["join"] == "decl_ord" and s["rows_unjoined"] == 0 and s["rows_slot_join_failed"] == 0
    assert s["target"] == {"source_matched": 1, "source_only": 1, "union": 1,
                           "unjudged_short_comments": 0, "unexplained_leading_doc": 0}
    # Prem.eaten twice, and the plain premise's leading doc (stripped by the renderer) not at all.
    assert s["slot_occurrences"] == {"source_matched": 2, "source_only": 2, "union": 2,
                                     "unexplained_leading_doc": 0}
    assert s["distinct_premises_source_matched"] == 1
    assert s["rows_with_slot_comment_union"] == 2 and s["rows_with_any_comment_union"] == 2


def test_without_source_inputs_the_source_side_is_unmeasured_not_zero(tmp_path):
    shard, _, _ = _source_inputs(tmp_path)
    assert audit_shard(shard)["source"] is None


def test_a_row_the_joins_cannot_reach_is_counted_not_guessed(tmp_path):
    # A deps record whose length differs from the row's slot count joins no slot.
    shard, rec, deps = _source_inputs(tmp_path, deps_for_b=("Prem.plain",))
    s = audit_shard(shard, rec, deps, workers=2)["source"]
    assert s["rows_slot_join_failed"] == 1 and s["slot_occurrences"]["source_matched"] == 1
    # Without provenance the row is joined by name, as corpus_v2 must be.
    shard2, rec2, deps2 = _source_inputs(tmp_path / "noprov", prov=False)
    s2 = audit_shard(shard2, rec2, deps2, workers=2)["source"]
    assert s2["join"] == "name" and s2["target"]["source_matched"] == 1
