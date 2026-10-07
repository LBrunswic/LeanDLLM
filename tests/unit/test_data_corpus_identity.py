"""`corpus_id` is content-addressed over the corpus's inputs — asserted here for the first time.

`build_config_of`'s docstring has claimed since `27d5534` that it folds in "everything that can
change a single example", and that both published ids re-derive. Nothing checked either sentence.
Both turned out to be one edit from false and one of them WAS false: `deps.jsonl` decides every
example's gold label set and, with `records.jsonl`, the premise universe and every slot's text, and
neither was folded — so two shards built from different corpora shared one `corpus_id`, which is
what `ProvenanceDrift`, `require_same_config` and §9's "the two arms saw the same data" all reduce
to.

The tests are in two halves. The first pins the PAST: the frozen input vectors in
`build.LEGACY_CORPORA` must still hash to the ids `reports/S6-M2-dataset.json` and
`reports/S8b-M2-dataset.json` published, which also pins the tokenizer artifact's bytes. The second
pins the PRESENT: today's builder folds the inputs, and folds them CONDITIONALLY, because an
unconditional fold moves corpus_v1's id even with empty values and breaks the contract the first
half checks.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scmd.common.ids import corpus_id, tokenizer_id
from scmd.data.build import LEGACY_CORPORA, build_config_of, corpus_input_shas
from scmd.data.shard import ShardGeometry

REPO = Path(__file__).resolve().parents[2]
V = 16384


def _id_of(published: str) -> str:
    """Re-derive a published corpus id from its frozen input vector, resolving the tokenizer LIVE.

    The tokenizer is hashed from the committed artifact rather than transcribed, so a change to
    `scmd/tok/artifacts/ms16k/tokenizer.json` fails this test — which is correct and is the second
    thing it pins: the ids only re-derive while the artifact holds the bytes they were built with.
    """
    v = LEGACY_CORPORA[published]
    art = REPO / "scmd" / "tok" / "artifacts" / v["tokenizer_key"] / "tokenizer.json"
    return corpus_id(mathlib_rev=v["mathlib_rev"], repl_commit=v["repl_commit"],
                     ambient_version=v["ambient_version"], tokenizer_id_=tokenizer_id(art),
                     build_config=v["build_config"], sources=v.get("sources"))


# ── the past ─────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("published", sorted(LEGACY_CORPORA))
def test_a_published_corpus_id_re_derives_from_its_frozen_input_vector(published):
    """The check `build_config_of`'s docstring has always asserted and nothing ever ran."""
    assert _id_of(published)[:16] == published


@pytest.mark.parametrize("published, report", [
    ("6776fcb5c8fd4521", "S6-M2-dataset.json"),
    ("9831f3a0501bc66a", "S8b-M2-dataset.json"),
    ("4495a6dfe922184d", "S21-M2-dataset.json"),
])
def test_the_committed_report_still_names_the_id_this_table_re_derives(published, report):
    """Read out of the report rather than trusted to the literal, exactly as
    `test_train_loop.py`'s supersession test reads `n_examples` — so the table cannot rot into a
    comment that used to be true while the corpus moved underneath it."""
    obj = json.loads((REPO / "reports" / report).read_text(encoding="utf-8"))
    figures = {m["key"]: m["measured"] for m in obj["measurements"]}
    assert figures["shard.corpus_id"] == published


def test_the_committed_host_config_still_names_corpus_v3s_sources_in_order():
    """WR-94, closed by the freeze rather than by a new invariant.

    `corpus_id` hashes `sources` as an ORDERED list (`scmd/common/ids.py`), so a reordering of
    `config/hosts/node1.toml` silently produces a different corpus from the same libraries at the
    same revisions. The finding stood open because the only available assertion was prose about a
    "two-then-alphabetical" convention, which restates the file rather than checking it.

    The freeze supplies a better one: `LEGACY_CORPORA` now holds the exact ordered pairs the shard
    was built from, so the config can be checked against a FROZEN artifact instead of against a
    naming rule. This also guards the retirement of `node1-v3.toml` — the array moved files at the
    freeze, and moving 79 blocks by hand is precisely when an order changes unnoticed.

    A deliberate revision bump turns this red, which is correct: it means node1 would no longer
    rebuild `4495a6dfe922184d`, and that is a fact worth being told rather than discovering from a
    corpus_id that moved.
    """
    import tomllib

    doc = tomllib.loads((REPO / "config" / "hosts" / "node1.toml").read_text(encoding="utf-8"))
    live = [(s["name"], s["rev"]) for s in doc["lean"]["sources"]]
    frozen = [tuple(pair) for pair in LEGACY_CORPORA["4495a6dfe922184d"]["sources"]]
    assert live == frozen, \
        "node1.toml no longer names corpus_v3's sources in the order its id was hashed from"
    assert len(live) == 79 and live[0][0] == "mathlib" and live[1][0] == "batteries", \
        "the two workspace sources lead; the other 77 are alphabetical after them"


def test_the_frozen_vectors_are_not_what_this_checkout_builds():
    """"The supersession must be real, not equal" — `test_train_loop.py:194`, applied to identity.

    corpus_v1 predates the S8b `Lp` 64 -> 80 re-pin and both predate the input digests, so a
    builder that could still produce either config would mean the fold had not landed.
    """
    today = build_config_of(ShardGeometry(vocab_size=V), deps_sha="d" * 64, records_sha="r" * 64)
    for published, v in LEGACY_CORPORA.items():
        assert today != v["build_config"], f"{published} must not be re-buildable as-is"


# ── the present ──────────────────────────────────────────────────────────────────────────────────

def test_every_corpus_determining_input_reaches_the_build_config():
    """`deps.jsonl` decides the gold label sets; `records.jsonl` decides every slot's TEXT, every
    target statement and the position filter. A config missing either produces an id that compares
    equal across two different corpora, which is the one thing `corpus_id` exists to prevent."""
    cfg = build_config_of(ShardGeometry(vocab_size=V), deps_sha="d" * 64, records_sha="r" * 64)
    assert cfg["deps_sha"] == "d" * 64
    assert cfg["records_sha"] == "r" * 64


@pytest.mark.parametrize("field", ["deps_sha", "records_sha", "hyp_bank_sha"])
def test_changing_any_one_input_digest_changes_the_corpus_id(field):
    """Folding deps but not records would give an id that moves when the gold set moves and not
    when the statements do — a strictly worse invariant than either extreme."""
    base = dict(deps_sha="d" * 64, records_sha="r" * 64, hyp_bank_sha="b" * 64)
    moved = dict(base, **{field: "0" * 64})
    geom = ShardGeometry(vocab_size=V)
    kw = dict(mathlib_rev="rev", repl_commit="repl", ambient_version=1, tokenizer_id_="tok")
    assert corpus_id(build_config=build_config_of(geom, **base), **kw) \
        != corpus_id(build_config=build_config_of(geom, **moved), **kw)


def test_the_digests_are_folded_only_when_present_so_the_published_ids_survive():
    """MEASURED, not stylistic. `sha256_obj` hashes canonical JSON, so an absent key and an empty
    one are different digests: an unconditional fold moves `6776fcb5c8fd4521` off its published
    value EVEN WITH EMPTY STRINGS, and the re-derivation test above would fail with it.

    `cmd_build` always passes the digests, so every future build is honest while both published ids
    stay re-derivable from their frozen configs. That is the whole trade, and it only works because
    the fold is conditional.
    """
    plain = build_config_of(ShardGeometry(vocab_size=V, lp=64))
    assert "deps_sha" not in plain and "records_sha" not in plain and "hyp_bank_sha" not in plain
    assert plain == LEGACY_CORPORA["6776fcb5c8fd4521"]["build_config"]

    folded = build_config_of(ShardGeometry(vocab_size=V, lp=64), deps_sha="d" * 64)
    assert {k: v for k, v in folded.items() if k != "deps_sha"} == plain, \
        "folding one digest must not disturb any other key"


def test_the_input_shas_are_read_from_the_files_and_the_bank_alone_is_optional(tmp_path):
    """One definition, consumed by `cmd_build` and by `shard_identity`. `records` and `deps` are
    mandatory — `cmd_build` exits without either — and the bank's absence is a real buildable world
    (GAP-M2-001's pre-join corpus), so only it is conditional."""
    (tmp_path / "records.jsonl").write_bytes(b"records\n")
    (tmp_path / "deps.jsonl").write_bytes(b"deps\n")
    without = corpus_input_shas(records=tmp_path / "records.jsonl", deps=tmp_path / "deps.jsonl")
    assert set(without) == {"records_sha", "deps_sha"}

    (tmp_path / "hypo.jsonl").write_bytes(b"bank\n")
    with_bank = corpus_input_shas(records=tmp_path / "records.jsonl",
                                  deps=tmp_path / "deps.jsonl",
                                  hyp_bank=tmp_path / "hypo.jsonl")
    assert set(with_bank) == {"records_sha", "deps_sha", "hyp_bank_sha"}
    assert {k: with_bank[k] for k in without} == without

    # A named bank that is not there contributes nothing rather than an empty digest, because an
    # empty value and an absent key are different `corpus_id`s.
    assert "hyp_bank_sha" not in corpus_input_shas(
        records=tmp_path / "records.jsonl", deps=tmp_path / "deps.jsonl",
        hyp_bank=tmp_path / "nope.jsonl")


def test_the_repl_binary_digest_is_folded_only_when_a_host_pins_one():
    """WR-128: `repl_commit` names a tree, not a binary — corpus_v5 was written by two binaries at
    one commit. A pinned digest must move the id; an unpinned host must hash exactly what the
    published ids hashed, or `6776fcb5c8fd4521` and `9831f3a0501bc66a` would move with this line."""
    geom = ShardGeometry(vocab_size=V)
    kw = dict(mathlib_rev="rev", repl_commit="repl", ambient_version=1, tokenizer_id_="tok",
              build_config=build_config_of(geom))
    plain = corpus_id(**kw)
    assert corpus_id(repl_binary_sha256=None, **kw) == plain
    assert corpus_id(repl_binary_sha256="", **kw) == plain
    skel = corpus_id(repl_binary_sha256="c0e00824" + "0" * 56, **kw)
    stock = corpus_id(repl_binary_sha256="559dfbb1" + "0" * 56, **kw)
    assert plain != skel != stock and plain != stock
    assert corpus_id(repl_binary_sha256=("C0E00824" + "0" * 56), **kw) == skel, "case-insensitive"
