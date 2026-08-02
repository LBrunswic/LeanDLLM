"""The position-impossible dep filter: S7c's byproduct, made a corpus property.

S3's resolver reads a module's names as ONE scope, so it can record a dep that could not have been
in scope where the proof elaborated. Two shapes, both measured by `tools/measure/slot_closure.py`
while it was answering a different question, and both shipping as corpus slots until S8b:

  * a target citing ITSELF — 958 of them. A declaration is not in scope for its own proof.
  * a target citing an own-module premise declared at or below it — 135. The mechanism is the one
    worth remembering: `Finset.card_image_le` writes `card_map`; `Finset.card_map` is 38 lines
    BELOW it, so Lean bound `Multiset.card_map` while the resolver recorded the Finset one.

`[S8b].position_impossible_dep_count = 0` counts deps that SHIP, and the block is dropped whole
rather than repaired — see `build_examples` for why removing the dep is the tidy reading and the
wrong one.
"""

from __future__ import annotations

from scmd.data.build import BuildStats, build_examples, position_impossible
from scmd.data.shard import ShardGeometry

#: `name -> (module, char_start)`. `M.mid` sits between `M.early` and `M.late`; `Other.x` is in a
#: different file, where positions do not compare at all.
POS = {
    "M.early": ("M", 100),
    "M.mid": ("M", 500),
    "M.late": ("M", 900),
    "Other.x": ("Other", 10),
    "Other.y": ("Other", 9000),
}


# ── the predicate ────────────────────────────────────────────────────────────────────────────────

def test_a_target_citing_itself_is_impossible():
    assert position_impossible("M.mid", "M", 500, ["M.mid"], POS) == ["M.mid"]


def test_an_own_module_dep_at_or_below_the_target_is_impossible():
    assert position_impossible("M.mid", "M", 500, ["M.late"], POS) == ["M.late"]
    # `>=`, not `>`: a dep at exactly the target's own offset is the target's own command.
    assert position_impossible("M.mid", "M", 500, ["M.mid"], POS) == ["M.mid"]


def test_an_own_module_dep_above_the_target_is_fine():
    assert position_impossible("M.mid", "M", 500, ["M.early"], POS) == []


def test_a_dep_in_another_module_is_never_impossible_however_it_is_ordered():
    """A position is only comparable inside its own file. `Other.y` sits at offset 9,000 and is
    still perfectly in scope — it is in a different file, which the import graph orders, not the
    character offset."""
    assert position_impossible("M.mid", "M", 500, ["Other.x", "Other.y"], POS) == []


def test_an_own_module_dep_with_no_recorded_position_is_not_flagged():
    """"No record" is not "below". The filter may only reject what it can justify — S3's rule for
    the cheap verifier, applied one module over — and a premise S2 never positioned is a premise
    this pass knows nothing about."""
    assert position_impossible("M.mid", "M", 500, ["M.unknown"], POS) == []


def test_a_target_with_no_position_can_still_be_caught_self_citing():
    """The self-citation half needs no position at all, and it is 88% of the population."""
    assert position_impossible("M.mid", "M", None, ["M.mid", "M.late"], POS) == ["M.mid"]


# ── the builder ──────────────────────────────────────────────────────────────────────────────────

class Tok:
    vocab_size = 16384

    def encode(self, text):
        return [ord(c) % 512 for c in text]

    def encode_codec(self, codec_text):
        return [ord(c) % 512 for c in codec_text]

    def encode_codec_with_offsets(self, codec_text):
        ids = self.encode_codec(codec_text)
        return ids, [(i, i + 1) for i in range(len(codec_text))]


TYPES = {n: ("Nat", f"theorem {n.split('.')[-1]} : True") for n in POS}


def _block(name: str, module: str, char_start: int) -> dict:
    return {"full_name": name, "module": module, "char_start": char_start,
            "proof_source": "by exact trivial", "pp_type": "True",
            "stmt_source": f"theorem {name.split('.')[-1]} : True"}


def _run(blocks, deps, *, pos_of):
    st = BuildStats()
    out = list(build_examples(iter(blocks), deps_by_name=deps, types=TYPES, tokenizer=Tok(),
                              geom=ShardGeometry(vocab_size=16384), stats=st, pos_of=pos_of))
    return out, st


def test_a_self_citing_block_is_dropped_whole_and_counted_by_name():
    out, st = _run([_block("M.mid", "M", 500)], {"M.mid": ["M.early", "M.mid"]}, pos_of=POS)
    assert out == []
    assert st.n_self_cite == 1 and st.n_below_target == 0
    assert st.n_position_impossible_deps == 1
    assert "position-impossible" in st.drop_examples[0]["why"]


def test_a_below_target_block_is_dropped_and_counted_separately():
    out, st = _run([_block("M.mid", "M", 500)], {"M.mid": ["M.late"]}, pos_of=POS)
    assert out == [] and st.n_below_target == 1 and st.n_self_cite == 0


def test_the_block_is_dropped_WHOLE_and_not_repaired_by_removing_the_dep():
    """The tidy reading is wrong. The dep record is known wrong, so the identifier the proof wrote
    resolved to something the dep set does not name; emitting the example minus that dep would
    leave the proof citing a premise with no slot, which is §3's missing-slot failure arriving as
    a silent label instead of a loud drop."""
    out, _ = _run([_block("M.mid", "M", 500)], {"M.mid": ["M.early", "M.late"]}, pos_of=POS)
    assert out == [], "the block was emitted with the impossible dep filtered out"


def test_a_clean_block_survives_and_the_counters_stay_zero():
    out, st = _run([_block("M.late", "M", 900)], {"M.late": ["M.early", "M.mid"]}, pos_of=POS)
    assert len(out) == 1 and list(out[0].deps) == ["M.early", "M.mid"]
    assert st.n_position_impossible_deps == 0 == st.n_self_cite == st.n_below_target


def test_the_filter_is_off_when_no_positions_are_supplied():
    """`pos_of=None` is the pre-S8b behaviour, kept so a caller that cannot afford the extra pass
    over the 700 MB records file gets the old corpus rather than a silently unfiltered new one."""
    out, st = _run([_block("M.mid", "M", 500)], {"M.mid": ["M.mid"]}, pos_of=None)
    assert len(out) == 1 and st.n_position_impossible_deps == 0


def test_dropped_blocks_reach_the_dropped_total():
    """`n_dropped` is what the report's emit fraction is computed against; a drop counted nowhere
    would make the corpus look like it lost examples for no reason."""
    _out, st = _run([_block("M.mid", "M", 500)], {"M.mid": ["M.mid"]}, pos_of=POS)
    assert st.n_dropped == 1
