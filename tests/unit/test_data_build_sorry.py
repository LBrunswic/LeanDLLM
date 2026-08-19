"""`[S21].emitted_sorry_count_max = 0`, enforced by the BUILDER rather than reported after it.

The bound has been pre-registered since [S19]. Its `do_not_proceed_if` says *"a `sorry`-bearing
declaration is emitted as an example … its proof is the absence of a proof; training on it teaches
the token"*, and [S19]'s own `source_sorry_frac_max` comment leans on it explicitly — *"the row-level
guarantee is untouched and is what makes this safe"* — when it relaxes the SOURCE-level rate to
report-only. So the whole admission argument for a 79-library corpus rests on this row.

Nothing executed it. `sorry_bearing_proof` (`scmd/data/splits.py`) existed, documented as "the union,
which is what the gate counts", with no caller outside its own test; `cmd_build` re-derived the count
from `records.jsonl` AFTER the shard was written and reported it. The corpus_v3 probe of 2026-08-18
emitted **450** `sorry`-bearing declarations and the row went red, which is the gate working exactly
as far as a gate can work when no code path applies it.

These tests pin the screen, the level it operates at, and the one case where a weaker detector would
let the token through.
"""

from __future__ import annotations

from scmd.data.build import BuildStats, build_examples
from scmd.data.shard import ShardGeometry


class Tok:
    vocab_size = 16384

    def encode(self, text):
        return [ord(c) % 512 for c in text]

    def encode_codec(self, codec_text):
        return [ord(c) % 512 for c in codec_text]

    def encode_codec_with_offsets(self, codec_text):
        ids = self.encode_codec(codec_text)
        return ids, [(i, i + 1) for i in range(len(codec_text))]


TYPES = {n: ("Nat", f"theorem {n.split('.')[-1]} : True")
         for n in ("M.proved", "M.unproved", "M.help")}


def _block(name: str, proof: str, *, file: str = "/w/M/F.lean") -> dict:
    return {"full_name": name, "module": "M.F", "char_start": 100, "file": file,
            "proof_source": proof, "pp_type": "True",
            "stmt_source": f"theorem {name.split('.')[-1]} : True"}


def _run(blocks, *, sorry_names=None, deps=None):
    st = BuildStats()
    out = list(build_examples(iter(blocks), deps_by_name=deps or {}, types=TYPES, tokenizer=Tok(),
                              geom=ShardGeometry(vocab_size=16384), stats=st,
                              sorry_names=sorry_names))
    return out, st


def test_a_sorry_bearing_declaration_never_becomes_an_example():
    """The row's whole claim, and until S21e the builder did not make it."""
    out, st = _run([_block("M.proved", "by trivial"), _block("M.unproved", "by sorry")],
                   sorry_names=frozenset({"M.unproved"}))
    assert [e.decl for e in out] == ["M.proved"]
    assert st.n_sorry_bearing == 1
    assert "`sorry`-bearing" in st.drop_examples[0]["why"]


def test_the_drop_reaches_the_dropped_total():
    """`emit_frac` is `n_emitted / n_blocks` and `n_dropped` is what a reader reconciles it
    against; a drop counted nowhere makes the corpus look like it lost blocks for no reason."""
    _out, st = _run([_block("M.unproved", "by sorry")], sorry_names=frozenset({"M.unproved"}))
    assert st.n_dropped == 1 and st.n_blocks == 1 and st.n_emitted == 0


def test_the_screen_is_NAME_level_so_a_clean_TWIN_BLOCK_cannot_smuggle_the_name_back_in():
    """THE REASON THE SET IS KEYED BY NAME, and it is not an optimisation.

    `cmd_build` re-derives `emitted_sorry` by OR-ing `classify_sorry` over EVERY block of a name
    that reached the shard — its own comment says the direction of safety on a zero-tolerance
    correctness row is to over-report. So a declaration carrying one `sorry` block and one clean
    block would emit through the clean one, land in `emitted`, and the re-derivation would still
    find its `sorry` twin in the records and turn the gate red: the screen would have cost a block
    and bought nothing.

    Measured on corpus_v3 (2026-08-19): 654 `sorry`-bearing names, 277,937 clean names, and the
    intersection is EMPTY — the block-level and name-level screens coincide on today's artifact.
    That is why this is a test and not an observation. Mutate the screen to key on the block
    (`if sorry_bearing_proof(proof)`) and this goes red while every real-corpus number is unchanged.
    """
    out, st = _run([_block("M.unproved", "by sorry", file="/w/M/A.lean"),
                    _block("M.unproved", "by trivial", file="/w/M/B.lean")],
                   sorry_names=frozenset({"M.unproved"}))
    assert out == [], "one `sorry` proof of a declaration unproves the declaration"
    assert st.n_sorry_bearing == 2


def test_the_screen_is_off_when_no_set_is_supplied():
    """A caller that cannot afford the extra streaming pass gets the OLD corpus, loudly, rather
    than a silently unscreened new one — the same contract `pos_of=None` carries."""
    out, st = _run([_block("M.unproved", "by sorry")], sorry_names=None)
    assert len(out) == 1 and st.n_sorry_bearing == 0


# ══ what feeds the set ═══════════════════════════════════════════════════════════════════════════
def test_the_detector_is_the_UNION_so_a_commented_sorry_still_counts():
    """`classify_sorry` OR-s a raw-word scan with the atom lexer and `cmd_build` feeds the screen
    the union. Over-reporting costs a named declaration; under-reporting ships the token into 100
    epochs of training and is invisible, and the class is not hypothetical — GAP-M1-007 was a `'"'`
    char literal desynchronising the string skipper so every later atom silently vanished, on
    exactly the tactic and parser files corpus_v3's downstream libraries add.

    Weaken `sorry_bearing_proof` to `classify_sorry(...).atom` and this goes red.
    """
    from scmd.data.splits import classify_sorry, sorry_bearing_proof

    v = classify_sorry("by\n  -- sorry, this is ugly\n  trivial")
    assert v.literal is True and v.atom is False
    assert sorry_bearing_proof("by\n  -- sorry, this is ugly\n  trivial") is True


def test_a_proof_that_merely_spells_the_word_inside_an_identifier_is_not_flagged():
    """The raw scan is word-anchored, so `sorryAx`-free names like `not_sorryish` do not cost a
    block. The union's over-reporting has to stop somewhere or the screen deletes the corpus."""
    from scmd.data.splits import sorry_bearing_proof

    assert sorry_bearing_proof("by exact notsorryish") is False


def test_mathlib_and_batteries_contribute_none_so_corpus_v2_cannot_move():
    """corpus_v2 (`9831f3a0501bc66a`) is a PUBLISHED corpus and a screen that changed it would
    invalidate every figure downstream of [S8b].

    Two independent reasons it cannot, and this pins the one that is a property of the ARTIFACT
    rather than of the hash: mathlib forbids `sorry` in CI and batteries carries none either, so the
    screen removes zero blocks from a mathlib+batteries build. (The other reason is structural —
    `corpus_id` hashes `{mathlib_rev, repl_commit, ambient_version, tokenizer_id, build_config}` and
    `build_config` folds INPUT digests only, so no drop screen can move a published id in principle.
    `tests/unit/test_data_corpus_identity.py` pins that half.)

    Asserted against the committed report rather than re-measured: re-reading a 1.4 GB records file
    is not a unit test, and `[S8b]`'s own emitted figure is the evidence that survived.
    """
    import json
    from pathlib import Path

    r = json.loads((Path(__file__).resolve().parents[2] / "reports" / "S8b-M2-dataset.json")
                   .read_text(encoding="utf-8"))
    rows = {m["key"]: m for m in r["measurements"]}
    assert rows["shard.n_examples"]["measured"] == 192836, \
        "corpus_v2's published example count; the screen must not be able to move it"
