"""Arm 3's deep view built on the Phase B release (build 5, `0b031c70…`; measure tier: it reads /data).

The first 1,500 database rows are built twice with the FITTED cst2k (the tokenizer the training view
is encoded with): once with the training view's spec (`…-encode.toml`) and once with the deep spec
(`…-deep.toml`). Re-derived on what was written:
- the row pass is untouched: every `examples/*` file is byte-identical between the two builds;
- the accounting closes, the universe extensions included (candidates = already + new,
  new = emitted + unencodable), and the deep build's universe contains the plain one's;
- the two new markers are the tokenizer's existing single ids (FIELD = the width-0 line break, 11;
  OWNER = `%proj`, 1903) and every new companion segment is its constant's statement of record;
- a structure carries its parent projections then its fields (at most 16) BEFORE its constructor;
  a projection carries its structure; `len0` is the slot without them;
- an example's `late` list comes from its target stream (NC-20) and is ranked as D1 is;
- assembled with `sym_deep`, phase 1 is the plain view's SYM-total context, every batch meets the
  model's contract, Article 14 holds and the audit's NC-20 check passes.
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest

pytestmark = pytest.mark.measure

from scmd.data.view import roles as RL  # noqa: E402

VIEWS = Path(__file__).resolve().parents[2] / "config" / "views"
REL = Path(os.environ.get("SCMD_V5E_PHASEB_RELEASE", "/data/scmd/scratch/v5e/ml/release-b5"))
DB = "0b031c70b0ae2a672cf2dfcaa2d08dba827eb858b5475e24741334b4cddaed0a"
N = 1500


def _build(tmp_path_factory, spec_name: str):
    if not (REL / "MANIFEST.json").is_file():
        pytest.fail(f"{REL} is absent: the measure tier runs where the v5e release is")
    from scmd.data.view.build2 import ViewBuilder2
    from scmd.data.view.cli2 import load_tokenizer
    from scmd.data.view.shard2 import Shard2
    from scmd.data.view.source2 import Scmdb5Layer
    from scmd.data.view.spec2 import ViewSpec2
    spec = ViewSpec2.load(VIEWS / spec_name)
    layer = Scmdb5Layer(REL, expect_database_id=DB)
    out = tmp_path_factory.mktemp(spec_name.replace(".toml", "")) / "view"
    b = ViewBuilder2(layer, spec, load_tokenizer(spec), log=lambda *a: None)
    man = b.build(out, limit=N)
    return spec, layer, Shard2(out, verify=True), man, b


@pytest.fixture(scope="module")
def plain(tmp_path_factory):
    return _build(tmp_path_factory, "v5e-mathlibonly-b5-cst2k-encode.toml")


@pytest.fixture(scope="module")
def deep(tmp_path_factory):
    return _build(tmp_path_factory, "v5e-mathlibonly-b5-cst2k-deep.toml")


def test_the_row_pass_is_untouched_and_every_example_file_is_identical(plain, deep):
    _, _, s0, m0, _ = plain
    _, _, s1, m1, _ = deep
    ex = sorted(f for f in m0["files"] if f.startswith("examples/"))
    assert ex and ex == sorted(f for f in m1["files"] if f.startswith("examples/"))
    assert all(m0["files"][f] == m1["files"][f] for f in ex)
    assert m0["stats"]["refusals"] == m1["stats"]["refusals"] and m0["n_examples"] == m1["n_examples"]
    assert m0["tokenizer"]["tokenizer_id"] == m1["tokenizer"]["tokenizer_id"] and m1["tokenizer"]["vocab_size"] == 2560
    assert set(s0.u_ids.tolist()) <= set(s1.u_ids.tolist())
    assert "extensions" not in m0 and not s0.has_late


def test_the_accounting_closes_with_every_extension_counted(deep):
    spec, _, shard, man, _ = deep
    st = man["stats"]
    assert st["identity"] and st["n_rows"] == N
    ext = st["extensions"]
    assert set(ext) == {"depth2", "parents", "instances"}
    for e in ext.values():
        assert e["candidates"] == e["already"] + e["new"] and e["new"] == e["emitted"] + e["unencodable"]
    assert man["n_universe"] == len(shard.u_ids)
    assert man["extensions"] == spec.extensions


def test_the_markers_are_existing_single_ids_and_no_tokenizer_changed(deep):
    _, _, shard, man, b = deep
    mk = man["companions"]["marker_ids"]
    assert mk["%field"] == [11] and mk["%proj"] == [1903]
    assert mk["%eqn"] == [1882] and mk["%ctor"] == [1883]
    assert shard.tokenizer().tokenizer_id.startswith("e0e67e4c")


def test_every_new_segment_is_its_constants_statement_of_record(deep):
    from scmd.data.view.audit2 import parse_back
    from scmd.data.view.build import _disjoint, written_span
    from scmd.data.view.source import _render_refs
    _, layer, shard, man, _ = deep
    tok, k = shard.tokenizer(), layer.consts
    n_new = 0
    for j, c in enumerate(shard.u_ids.tolist()):
        if not int(shard.u_comp[j]) & 0b1100 and not (int(shard.u_role[j]) == RL.INSTANCE and int(shard.u_comp[j]) & 1):
            continue
        ids, holes = shard.u("view", c), shard.u("view_holes", c)
        for a, b_, h0, f, cc in shard.segments(c)[1:]:
            seg = ids[a:b_]
            nh = sum(1 for x in seg if int(x) == -1)
            hs = holes[h0:h0 + nh]
            if f == 0:
                r = layer.render(cc)
                tw = _render_refs(r)
                cuts = _disjoint([(*written_span(tw.text, x), x.const_id) for x in tw.refs if x.denotes])
                assert [int(h) for h in hs] == [x for _, _, x in cuts]
                assert tok.decode([int(x) for x in seg], [tw.text[p:q] for p, q, _ in cuts]) == tw.text
            else:
                st, r = parse_back(tok, seg, hs, layer, k.lparams[cc])
                assert st.alpha(r) == layer.dag.alpha_of(int(k.type_root[cc])), layer.name(cc)
            n_new += 1
            if n_new >= 3000:
                return
    assert n_new > 100


def test_structures_carry_fields_before_the_constructor_and_projections_their_owner(deep):
    _, layer, shard, man, b = deep
    structs = layer.structures()
    n_s = n_p = 0
    for j, c in enumerate(shard.u_ids.tolist()):
        ids = [int(x) for x in shard.u("view", c)]
        segs = shard.segments(c)
        consts = [s[4] for s in segs[1:]]
        markers = [ids[s[0] - 2] for s in segs[1:]]
        if c in structs and int(shard.u_comp[j]) & 4:
            want = b.field_companions(c)
            fields = [x for x, m in zip(consts, markers) if m == 11]
            assert fields == [x for x in want if b.own_view(x) is not None]
            assert len(fields) <= 16
            ctor = [n for n, m in enumerate(markers) if m == 1883]
            if ctor:
                assert max(n for n, m in enumerate(markers) if m == 11) < ctor[0]
            assert int(shard.u_len0()[j]) == len(ids) - sum(s[1] - s[0] + 2 for s, m in zip(segs[1:], markers)
                                                            if m == 11)
            n_s += 1
        if int(shard.u_comp[j]) & 8:
            assert markers[-1] == 1903 and c in structs[consts[-1]]["fields"]
            n_p += 1
    assert n_s > 20 and n_p > 20


def test_an_examples_late_list_is_read_from_its_target_stream(deep):
    _, layer, shard, man, b = deep
    for i in range(0, len(shard), 7):
        c = int(shard.const[i])
        want = b.late_list(c, [int(x) for x in shard.ex("target_holes", i)])
        assert [int(x) for x in shard.ex_late(i)] == want
        assert all(b.ip[x] or x in {int(p[0]) for p in (layer.structures().get(c) or {}).get("parents", ())}
                   for x in want)


def test_deep_assembly_keeps_phase_one_and_meets_the_contract(plain, deep):
    from scmd.data.view.assemble2 import Arm, V5eAssembler, collate_v5e
    from scmd.data.view.audit2 import context_mismatch
    sp0, _, s0, _, _ = plain
    sp1, _, s1, _, _ = deep
    tok = s1.tokenizer()
    a0 = V5eAssembler.from_spec(s0, Arm("none", ()), sp0, vocab_size=tok.V, self_id=tok.self_id)
    a1 = V5eAssembler.from_spec(s1, Arm("none", ()), sp1, vocab_size=tok.V, self_id=tok.self_id)
    batch, n_deep = [], 0
    for i in range(0, len(s1), 3):
        p0, p1 = a0.plan(i, seed=1, epoch=4), a1.plan(i, seed=1, epoch=4)
        b0 = {c for c, t in zip(p0.slots, p0.tiers) if t != "context"}
        b1 = {c for c, t in zip(p1.slots, p1.tiers) if t != "context"}
        assert b0 == b1                       # len0 strata: the same gold and distractors
        c0 = {c for c, t in zip(p0.slots, p0.tiers) if t == "context"}
        c1 = {c for c, t in zip(p1.slots, p1.tiers) if t == "context"}
        assert c0 <= c1 or p1.context_cut
        n_deep += p1.n_context_deep
        a = a1.assemble(i, seed=1, epoch=4, plan=p1)
        assert a.diag.get("write_set_missing", 0) == 0 and a.diag.get("anon_on_shown_constant", 0) == 0
        assert not context_mismatch(a1, a, seed=1, epoch=4)
        batch.append(a)
        if len(batch) == 8:
            collate_v5e(batch, lt=1024, ly=512, lp=256, layout=a1.layout)
            batch = []
    assert n_deep > 0
