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
