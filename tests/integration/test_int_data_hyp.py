"""The `cpu` tier for S7b: what a `BASE` slot will actually say, pinned as a committed fixture.

`tests/fixtures/hypo_sample.jsonl` is 59 real premises drawn from the cited universe and rendered by
the real ladder (`python -m scmd.lean.cli hypo-fixtures`), so a reviewer can read what the model will
be shown without a Lean toolchain and without the 110,181-premise artifact. Everything asserted here
is a property of the rendering that no live check would catch, because a live check asks Lean and
Lean is happy to accept a type that costs 1,882 tokens.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scmd.common.paths import repo_root
from scmd.data.premise import HYP, premise_rest, render_premise
from scmd.lean.hypo import RUNGS, HypRendering, joint_scope, probe_command, universe_vars

pytestmark = pytest.mark.cpu_int

FIXTURE = repo_root() / "tests" / "fixtures" / "hypo_sample.jsonl"


@pytest.fixture
def rows(fixture_sha):
    """Function-scoped so `fixture_sha` records the attestation the `cpu` tier is defined by —
    a module-scoped cache would read the file once and attest it for a run that never opened it."""
    fixture_sha(FIXTURE)
    return [json.loads(x) for x in FIXTURE.read_text(encoding="utf-8").splitlines() if x.strip()]


def test_the_fixture_is_a_sample_of_the_real_artifact(rows):
    assert len(rows) >= 50
    assert all(set(r) >= {"name", "rung", "hyp_type", "universes", "compact", "cited"} for r in rows)
    assert all(r["rung"] in RUNGS for r in rows)
    assert all(r["cited"] >= 1 for r in rows), "a rendering for a name nothing cites"


def test_every_rendering_survives_the_slot_renderer(rows):
    """`render_premise(style=HYP)` raises on `⋯` and `✝`. Nothing in the artifact should reach it."""
    for r in rows:
        text = render_premise("p", r["hyp_type"], style=HYP)
        assert text.startswith("p : ")
        assert "\n" not in text


def test_the_recorded_universes_are_the_ones_the_type_mentions(rows):
    """The bank stores them so the verifier does not have to re-derive them, which makes the two
    derivations a thing that can silently disagree. They are checked against each other instead."""
    for r in rows:
        assert universe_vars(r["hyp_type"]) == sorted(r["universes"]), r["name"]


def test_a_universe_written_in_application_syntax_is_seen(rows):
    """`[CategoryTheory.Category.{u_1, u_2} C]` is how mathlib's printer writes a level argument,
    and it is the alternative GAP-M2-006's 43.5% floor came from missing."""
    dotted = [r for r in rows if ".{" in r["hyp_type"]]
    assert dotted, "the sample should contain at least one; regenerate it if mathlib moved"
    for r in dotted:
        assert r["universes"], r["name"]


def test_a_compacted_rendering_kept_its_instance_binders(rows):
    """Dropping `inst :` must drop the NAME and not the binder — `[C α]` is still an instance."""
    compact = [r for r in rows if r["compact"]]
    assert compact, "no compaction in the sample; regenerate it"
    for r in compact:
        assert "[inst" not in r["hyp_type"], r["name"]
        assert "[" in r["hyp_type"], r["name"]


def test_the_probe_command_for_every_row_binds_what_it_uses(rows):
    """The command the bank accepted the rendering on, rebuilt from the stored row: every universe
    the type mentions has to be declared ahead of it or the check was never valid."""
    for r in rows:
        cmd = probe_command(r["hyp_type"], r["name"])
        assert cmd.endswith(f":= @{r['name']}")
        for u in r["universes"]:
            assert f"universe " in cmd and u in cmd.splitlines()[0], (r["name"], u)


def test_a_joint_scope_over_the_whole_sample_keeps_every_slots_universes_apart(rows):
    """59 premises from 59 files in one declaration. The property asserted without Lean is the one
    Lean cannot report: that no two slots ended up sharing a universe NAME."""
    src = joint_scope([r["hyp_type"] for r in rows])
    declared = src.splitlines()[0].split()[1:]
    assert len(declared) == len(set(declared)), "two slots share a universe variable"
    assert len(declared) == sum(len(r["universes"]) for r in rows)
    assert all(f"(scmd_p{i} : " in src for i in range(len(rows)))


def test_collisions_were_real_before_renumbering(rows):
    """If the sample had no repeated universe NAME across slots, the renumbering would be untested
    by the assertion above — so the collision it removes is asserted to have existed."""
    names = [u for r in rows for u in r["universes"]]
    assert len(names) > len(set(names)), "no universe name repeats across slots in this sample"


def test_the_row_round_trips_through_the_dataclass(rows):
    for r in rows:
        h = HypRendering.from_dict(r)
        assert {k: v for k, v in h.as_dict().items()} == {k: r[k] for k in h.as_dict()}


def test_every_fixture_rendering_reaches_a_base_slot_through_the_hyp_route(rows):
    """GAP-M2-001's join against the committed bank sample: a bank-sourced dep no longer drops the
    block, and the slot text is `name : <hyp_type>` byte for byte — `render_premise(style=HYP)`,
    never `SOURCE`, whose `_from_source` deletes a leading token and would mangle a binder type."""
    from scmd.data.build import BuildStats, build_examples
    from scmd.data.shard import ShardGeometry
    from scmd.tok.align import encode_continuation

    class Tok:
        vocab_size = 16384

        def encode(self, text):
            return [ord(c) % 512 for c in text]

        def encode_codec(self, codec_text):
            return [ord(c) % 512 for c in codec_text]

        # S25 grew the builder's tokenizer protocol: `gold_labels_with_spans` records per-token
        # codec offsets during the one emission loop, so a stub without this method drops every
        # block as a label error. One char = one token here, so the offsets are the identity tiling.
        def encode_codec_with_offsets(self, codec_text):
            return ([ord(c) % 512 for c in codec_text],
                    [(i, i + 1) for i in range(len(codec_text))])

    bank = {r["name"]: r["hyp_type"] for r in rows}
    blocks = [{"full_name": f"Scmd.t{i}", "proof_source": "by exact trivial",
               "pp_type": "True", "stmt_source": f"theorem t{i} : True"}
              for i in range(len(rows))]
    deps_by_name = {f"Scmd.t{i}": [r["name"]] for i, r in enumerate(rows)}
    st = BuildStats()
    out = list(build_examples(iter(blocks), deps_by_name=deps_by_name, types={}, tokenizer=Tok(),
                              geom=ShardGeometry(vocab_size=16384), stats=st, hyp_types=bank))
    assert len(out) == len(rows) == st.n_recovered_via_bank
    assert st.n_unrenderable_premise == 0
    geom = ShardGeometry(vocab_size=16384)
    for ex, r in zip(out, rows):
        want = render_premise(r["name"], r["hyp_type"], style=HYP)
        got = ex.premises[0]
        # The shard holds the slot's REST: the name is randomised per example and prepended at
        # assembly (S8b), so the budget the builder applies here is `lp - name_lp`.
        rest = premise_rest(r["name"], r["hyp_type"], style=HYP)
        assert got == encode_continuation(Tok(), rest)[:len(got)]
        assert len(got) <= geom.lp - geom.name_lp
        assert want == f"{r['name']}{rest}" and want.startswith(f"{r['name']} : ")
