"""The v5e view built end to end on two v5e-mathlibonly releases (measure tier: it reads /data): the
4A release, read through the named weaker sources for the three features it lacks, and the Phase B
release, which has them (build 5, `0b031c70…`, the release the `[S43e]` measurement pins).

The first 1,500 database rows of each are built into a `scmd-view/2` shard with the cst2k stand-in,
and the `[S43e]` invariants are re-derived on what was written: the accounting closes (Article 7);
every target and every slot segment is its statement of record (identity: a print family decodes to
its faithful print byte for byte, a term family parses back to `dag/alpha.b16`); and assembled in each
of the three D7 arms, every batch meets the model's contract and the proof's write-set is in BASE ∪
core. cst2k's base builds the Phase B release.
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest

pytestmark = pytest.mark.measure

VIEWS = Path(__file__).resolve().parents[2] / "config" / "views"
#: release: (its directory, its pinned database_id, the stand-in spec, the cst2k spec)
RELEASES = {
    "4a": (Path(os.environ.get("SCMD_V5E_RELEASE", "/data/scmd/scratch/v5e/ml/release")),
           "b0e240dc80c9457c0deb95f7c4285680c47981a6ac70d810d11572d57f08f57c",
           "v5e-mathlibonly-4a.toml", "v5e-mathlibonly-4a-cst2k.toml"),
    "phase_b": (Path(os.environ.get("SCMD_V5E_PHASEB_RELEASE", "/data/scmd/scratch/v5e/ml/release-b5")),
                "0b031c70b0ae2a672cf2dfcaa2d08dba827eb858b5475e24741334b4cddaed0a",
                "v5e-mathlibonly-b5.toml", "v5e-mathlibonly-b5-cst2k.toml"),
}
PHASE_B = ("eqns", "structures", "row_check_kernel")


def _build(tmp_path_factory, release: str, cst2k: bool):
    rel, db, spec_name, cst_name = RELEASES[release]
    if not (rel / "MANIFEST.json").is_file():
        pytest.fail(f"{rel} is absent: the measure tier runs where the v5e release is")
    from scmd.data.view.build2 import ViewBuilder2
    from scmd.data.view.cli2 import load_tokenizer
    from scmd.data.view.shard2 import Shard2
    from scmd.data.view.source2 import Scmdb5Layer
    from scmd.data.view.spec2 import ViewSpec2
    spec = ViewSpec2.load(VIEWS / (cst_name if cst2k else spec_name))
    layer = Scmdb5Layer(rel, expect_database_id=db)
    out = tmp_path_factory.mktemp(f"v5e_{release}{'_cst' if cst2k else ''}") / "view"
    man = ViewBuilder2(layer, spec, load_tokenizer(spec), log=lambda *a: None).build(out, limit=1500)
    return spec, layer, Shard2(out, verify=True), man


@pytest.fixture(scope="module", params=sorted(RELEASES))
def built(request, tmp_path_factory):
    return _build(tmp_path_factory, request.param, cst2k=False)


def test_the_accounting_closes_and_each_missing_feature_is_a_named_fallback(built):
    """Article 7 closes. The 4A release lacks Phase B's three features and is read through the
    weaker source the spec accepts for each, every use counted; the Phase B release accepts none."""
    spec, layer, shard, man = built
    st = man["stats"]
    assert st["n_rows"] == 1500 and st["identity"]
    assert st["n_emitted"] == len(shard) > 500
    if all(f in layer.features for f in PHASE_B):
        assert man["fallbacks"] == {"accepted": {}, "uses": {}}
        assert not spec.raw["database"].get("fallbacks")
    else:
        assert set(man["fallbacks"]["accepted"]) == set(PHASE_B)
        assert man["fallbacks"]["uses"].get("row_check_kernel", 0) == st["families"].get("term", 0)


def test_every_target_and_slot_segment_is_its_statement_of_record(built):
    from scmd.data.view.audit2 import parse_back
    from scmd.data.view.build import _disjoint, written_span
    from scmd.data.view.source import _render_refs
    spec, layer, shard, man = built
    tok = shard.tokenizer()
    k = layer.consts

    def check(c, form, fam, ids, holes):
        if fam == 0:
            r = layer.render(c, form)
            assert layer.faithful(r)
            tw = _render_refs(r)
            cuts = _disjoint([(*written_span(tw.text, x), x.const_id) for x in tw.refs if x.denotes])
            assert [int(h) for h in holes] == [x for _, _, x in cuts]
            assert tok.decode([int(x) for x in ids], [tw.text[a:b] for a, b, _ in cuts]) == tw.text
        else:
            st, r = parse_back(tok, ids, holes, layer, k.lparams[c])
            assert st.alpha(r) == layer.dag.alpha_of(int(k.type_root[c])), layer.name(c)
    for i in range(len(shard)):
        c = int(shard.const[i])
        check(c, "stmt", int(shard.family[i]), shard.ex("target", i), shard.ex("target_holes", i))
    for c in shard.u_ids.tolist()[:3000]:
        ids, holes = shard.u("view", c), shard.u("view_holes", c)
        assert int(ids[0]) == -1 and int(holes[0]) == c
        for a, b, h0, f, cc in shard.segments(c):
            seg = ids[a:b]
            nh = sum(1 for x in seg if int(x) == -1)
            r = layer.render(cc)
            check(cc, r["form"] if r else "sig", f, seg, holes[h0:h0 + nh])


@pytest.mark.parametrize("arm_core", ["none", "first5"])
def test_assembled_batches_meet_the_contract_and_article_14_in_each_arm(built, arm_core):
    from scmd.data.view.assemble2 import Arm, V5eAssembler, collate_v5e
    spec, layer, shard, man = built
    tok = shard.tokenizer()
    core = () if arm_core == "none" else tuple(int(x) for x in shard.ex("w", 0)[:1]) + \
        tuple(int(c) for c in shard.u_ids[:4])
    asm = V5eAssembler(shard, Arm(arm_core, core), vocab_size=tok.vocab_size, self_id=tok.self_id,
                       H=spec.index_pool, k_max=spec.k_max, buckets=spec.k_buckets, c_max=spec.c_max,
                       strict=True)
    batch = []
    for i in range(0, len(shard), 5):
        a = asm.assemble(i, seed=0, epoch=1)
        assert a.diag.get("write_set_missing", 0) == 0
        assert a.diag.get("anon_on_shown_constant", 0) == 0
        assert not set(a.slot_consts) & set(core)
        batch.append(a)
        if len(batch) == 8:
            collate_v5e(batch, lt=1024, ly=2048, lp=1024, layout=asm.layout)
            batch = []


def test_a_gold_proof_decodes_to_the_database_text_with_each_reference_written_by_name(built):
    """§7: pointers, core tokens and `⟨self⟩` become names; every other character is the database's
    proof text, byte for byte, and each name is its constant's (field position: last component)."""
    from scmd.data.view.assemble2 import Arm, V5eAssembler
    from scmd.data.view.build import _disjoint, written_span
    from scmd.data.view.decode import display, user_parts
    from scmd.data.view.decode2 import decode_proof
    from scmd.data.view.source import ScmdbTextLayer
    spec, layer, shard, man = built
    tok = shard.tokenizer()
    core = tuple(int(c) for c in shard.u_ids[:3])
    asm = V5eAssembler(shard, Arm("c3", core), vocab_size=tok.vocab_size, self_id=tok.self_id,
                       H=spec.index_pool, k_max=spec.k_max, buckets=spec.k_buckets, c_max=spec.c_max)
    texts = layer.db.text_rows()
    want = {int(shard.const[i]): i for i in range(0, len(shard), 7)}
    n = 0
    for kr in layer.db.rows():
        t = next(texts)
        i = want.get(int(t["c"]))
        if i is None or t["status"] != "ok":
            continue
        recs = layer.db.proof_records_of(t, ("occ", "tactic"))
        proof, _ = ScmdbTextLayer._proof(layer, t, recs)
        cuts = _disjoint([(*written_span(proof.text, r), r.const_id) for r in proof.refs if r.denotes])
        a = asm.assemble(i, seed=0, epoch=0)
        d = decode_proof(a.proof, layout=asm.layout, tok=tok, slot_consts=a.slot_consts, core=core,
                         target=a.const_id, name_parts=layer.parts)
        assert [c for _, _, c, _ in d.names] == [c for _, _, c in cuts]
        pieces_db, at = [], 0
        for s_, e_, _ in cuts:
            pieces_db.append(proof.text[at:s_])
            at = e_
        pieces_db.append(proof.text[at:])
        pieces_dec, at = [], 0
        for s_, e_, c, how in d.names:
            pieces_dec.append(d.text[at:s_])
            full = display(user_parts(layer.parts(c)))
            name = d.text[s_:e_]
            assert name in ("_root_." + full, display(user_parts(layer.parts(c))[-1:])), (name, full)
            at = e_
        pieces_dec.append(d.text[at:])
        assert pieces_dec == pieces_db
        n += 1
    assert n > 50


def test_companions_are_a_definitions_equations_and_an_inductives_constructors(built):
    """D4. A definition's equations are its own `eqns` record when the database has one (Phase B,
    scmd-bench 248efc6: Lean's answer, whatever the names), else the name rule: `eq_<n>` in order of
    n, else `eq_def`, else `eq_unfold`. An inductive's constructors are the database's `ctors`
    (Phase B, declaration order), else the `ctor`-kind constants whose type concludes in it. A
    universe slot carries equations exactly when its definition has some."""
    from scmd.data.view import roles as RL
    spec, layer, shard, man = built
    k = layer.consts
    n = 0
    for d in list(layer.equations)[:300]:
        got = layer.defining_equations(d)
        if k.eqns.get(d):
            assert got == k.eqns[d]
        else:
            last = [str(layer.parts(x)[-1][1]) for x in got]
            if last and last[0].startswith("eq_") and last[0][3:].isdigit():
                nums = [int(x[3:]) for x in last]
                assert nums == sorted(nums) and all(x.startswith("eq_") for x in last)
            else:
                assert last in ([], ["eq_def"], ["eq_unfold"]), last
        n += bool(got)
    assert n > 200
    by_name = layer.by_display()
    assert [layer.name(c) for c in layer.ctors(by_name["Prod"])] == ["Prod.mk"]
    nat, orr = [layer.name(c) for c in layer.ctors(by_name["Nat"])], [layer.name(c) for c in layer.ctors(by_name["Or"])]
    if k.has_ctors_field:
        assert (nat, orr) == (["Nat.zero", "Nat.succ"], ["Or.inl", "Or.inr"])   # declaration order
    else:
        assert (sorted(nat), sorted(orr)) == (["Nat.succ", "Nat.zero"], ["Or.inl", "Or.inr"])
    m = 0
    for j, c in enumerate(shard.u_ids.tolist()):
        if int(shard.u_role[j]) == RL.DEFINITION:
            assert bool(int(shard.u_comp[j]) & 1) == bool(layer.defining_equations(c)), layer.name(c)
            m += 1
    assert m > 100


@pytest.fixture(scope="module")
def built_cst(tmp_path_factory):
    """The Phase B release's first 1,500 rows through cst2k's base (`Cst2k.base()`), as `cli2 build`
    loads it."""
    return _build(tmp_path_factory, "phase_b", cst2k=True)


def test_cst2k_base_builds_both_families_and_names_every_refusal(built_cst):
    """cst2k (design §3's interface) symbolises every print and proof with the inputs its note §6
    asks for, and every term stream through its term entry (O1, 2026-10-05). A text it refuses is a
    cut row, by reason; companions are opened by the term family's markers, one row each; every
    emitted row's proof decodes, with each hole written as the database wrote it, to the database's
    text byte for byte."""
    from scmd.data.view.build import _disjoint, written_span
    from scmd.data.view.source import ScmdbTextLayer
    spec, layer, shard, man = built_cst
    st = man["stats"]
    assert st["identity"] and st["n_emitted"] == len(shard) > 300
    assert man["tokenizer"]["name"] == "cst2k" and man["tokenizer"]["stage"] == "base"
    assert set(st["families"]) == {"print", "term"}
    assert "tokenizer:term_family_unsupported" not in st["refusals"]
    # companions are opened by the term family's markers, one row each
    assert man["companions"]["marker"] == "term"
    eq, ct = man["companions"]["marker_ids"]["%eqn"], man["companions"]["marker_ids"]["%ctor"]
    assert len(eq) == len(ct) == 1 and eq != ct
    assert st["universe"]["definitions_with_equations"] > 0 and st["universe"]["inductives_with_ctors"] > 0
    tok_ = shard.tokenizer()
    assert tok_.decode_term(eq) == ["%eqn"] and tok_.decode_term(ct) == ["%ctor"]
    n_comp = 0
    for c in shard.u_ids.tolist():
        ids, segs = shard.u("view", c), shard.segments(c)
        for (a0, b0, _h, _f, _cc), (a1, _b1, _h1, _f1, _c1) in zip(segs, segs[1:]):
            # between two segments: a marker, then the companion's handle
            assert [int(x) for x in ids[b0:a1]] in (eq + [-1], ct + [-1])
            n_comp += 1
    assert n_comp > 0
    assert all(k.startswith(("status:", "tokenizer:", "gold_unencodable", "spelled_", "duplicate",
                             "w_over_k_max", "written_out")) for k in st["refusals"])
    tok = shard.tokenizer()
    pos = {int(c): i for i, c in enumerate(shard.const.tolist())}
    texts = layer.db.text_rows()
    n = 0
    for kr in layer.db.rows():
        t = next(texts)
        i = pos.get(int(t["c"]))
        if i is None:
            if int(kr["row"] if "row" in kr else 0) > 1500:
                break
            continue
        recs = layer.db.proof_records_of(t, ("occ", "tactic"))
        proof, _ = ScmdbTextLayer._proof(layer, t, recs)
        ids = [int(x) for x in shard.ex("proof", i)]
        holes = [int(x) for x in shard.ex("proof_holes", i)]
        cuts = _disjoint([(*written_span(proof.text, r), r.const_id) for r in proof.refs if r.denotes])
        assert holes == [c for _, _, c in cuts]
        # cst2k keeps an explicit `@` and a leading `.` as syntax: the hole is the name after them
        written = [proof.text[a:b].lstrip("@") for a, b, _ in cuts]
        written = [w[1:] if w.startswith(".") else w for w in written]
        assert tok.decode(ids, written) == proof.text
        n += 1
        if n == 200:
            break
    assert n == 200


def test_cst2k_term_targets_and_segments_parse_back_to_the_stored_kernel_type(built_cst):
    """Identity for the term family through cst2k (O1): a term-family target and every term slot
    segment, read back with `Cst2k.decode_term` and parsed, give the stored `dag/alpha.b16`."""
    from scmd.data.view.audit2 import parse_back
    spec, layer, shard, man = built_cst
    tok = shard.tokenizer()
    k = layer.consts
    n_t = n_s = 0
    for i in range(len(shard)):
        if int(shard.family[i]) != 1:
            continue
        c = int(shard.const[i])
        st, r = parse_back(tok, shard.ex("target", i), shard.ex("target_holes", i), layer, k.lparams[c])
        assert st.alpha(r) == layer.dag.alpha_of(int(k.type_root[c])), layer.name(c)
        n_t += 1
    for c in shard.u_ids.tolist():
        ids, holes = shard.u("view", c), shard.u("view_holes", c)
        for a, b, h0, f, cc in shard.segments(c):
            if f != 1:
                continue
            seg = ids[a:b]
            nh = sum(1 for x in seg if int(x) == -1)
            st, r = parse_back(tok, seg, holes[h0:h0 + nh], layer, k.lparams[cc])
            assert st.alpha(r) == layer.dag.alpha_of(int(k.type_root[cc])), layer.name(cc)
            n_s += 1
    assert n_t > 50 and n_s > 200


def test_the_gold_oracle_decodes_every_pinned_view_row_and_scores_lean_s_verdicts(built_cst):
    """`oracle2.run` on the cst2k view, Lean replaced by a stub (the real oracle is the lean tier's):
    every pinned row the view serves is assembled, decoded and sent; a row the view does not serve is
    reported by why, never replaced; the figure is the accepted share of the served rows."""
    from scmd.data.view import oracle2
    spec, layer, shard, man = built_cst
    view = str(shard.dir)
    served = [int(c) for c in shard.const.tolist()][:40]
    rows = [{"c": c, "name": layer.name(c), "module": layer.module_of(c)} for c in served] + \
        [{"c": 1, "name": "absent", "module": "M"}]
    sample = {"format": oracle2.SAMPLE_FORMAT, "database_id": layer.database_id, "seed": 0, "n": len(rows),
              "rule": "test", "rows": rows}
    sent: list = []

    def accept(reqs):
        sent.extend(reqs)
        assert all(r["mode"] == "kernel" and "stmt" not in r for r in reqs)
        return [{"id": r["id"], "module": r["module"], "status": "alpha"} for r in reqs], {}

    def reject(reqs):
        return [{"id": r["id"], "module": r["module"], "status": "mismatch"} for r in reqs], {}
    doc = oracle2.run(view, str(layer.path), sample, check=accept, spec_path=str(VIEWS / RELEASES["phase_b"][3]))
    assert doc["n_view_rows"] == 40 and len(sent) == 40 and doc["v5e.gold_oracle_whole_view_frac"] == 1.0
    assert doc["outcomes"].get("row_status:None", 0) + doc["outcomes"].get("not_in_view", 0) == 1
    bad = oracle2.run(view, str(layer.path), sample, check=reject, spec_path=str(VIEWS / RELEASES["phase_b"][3]))
    assert bad["v5e.gold_oracle_whole_view_frac"] == 0.0 and len(bad["failures"]) == 40


def test_the_fit_texts_lines_are_cst2ks_own_merge_views(built_cst):
    """`cli2 fit-text` writes a base-encoded stream's merge view from its ids; it must be exactly what
    `Cst2k.merge_view(symbolise(...))` gives for the same text and inputs."""
    from scmd.data.view.cli2 import merge_view_of_ids
    spec, layer, shard, man = built_cst
    tok = shard.tokenizer()
    pos = {int(c): i for i, c in enumerate(shard.const.tolist())}
    n = 0
    table = tok.table
    for row in layer.rows(cst_inputs=True, scoped_known=frozenset(table.scoped)):
        i = pos.get(row.const_id)
        if i is None:
            continue
        sym = tok.symbolise(row.proof.text, row.proof.refs, row.proof_locals or None, scopes=row.scopes,
                            tactics=list(row.tactics), kind="proof")
        assert merge_view_of_ids(tok, shard.ex("proof", i)) == tok.merge_view(sym)
        n += 1
        if n == 100:
            break
    assert n == 100


def test_the_fit_text_is_what_cst2ks_fit_reads_and_fits(built_cst, tmp_path, capsys):
    """`cli2 fit-text`'s record sits where `python -m scmd.tok.cst.fit` reads it (the fit text's path
    with the suffix .json); its `comment_free_checked` is the line count and its sha256 the fit's own,
    so the fit accepts it, and the fitted tokenizer encodes the view's texts in fewer ids."""
    import json
    from scmd.data.view.cli2 import fit_text_sidecar, write_fit_text
    from scmd.tok.cst.fit import _lines, main as fit_main, text_sha256
    from scmd.tok.cst.tokenizer import Cst2k
    spec, layer, shard, man = built_cst
    out = tmp_path / "fit_text.txt"
    rows = list(range(len(shard)))
    side = write_fit_text(shard, spec, rows, out, epoch=99, seed=0, population={"what": "test"})
    assert fit_text_sidecar(out) == tmp_path / "fit_text.json"
    assert json.loads((tmp_path / "fit_text.json").read_text(encoding="utf-8")) == side
    sha, n = text_sha256(_lines(out))
    assert (side["sha256"], side["n_texts"], side["comment_free_checked"]) == (sha, n, n)
    c = side["counts"]
    assert c["with_a_comment"] == 0 and c["proofs"] == len(rows) and c["slot_segments"] > len(rows)
    assert c["targets_term"] > 0 and c["slot_segments_term"] > 0          # the term family is in it (O1)
    assert n == c["targets"] + c["proofs"] + c["slot_segments"]
    assert fit_main(["--fit-text", str(out), "--base", man["tokenizer"]["artifact"],
                     "--out", str(tmp_path / "fit"), "--merges", "64"]) == 0
    fitted = Cst2k.load(tmp_path / "fit")
    card = json.loads(capsys.readouterr().out)
    assert card["n_merges"] == 64 and card["tokenizer_id"] == fitted.tokenizer_id
    assert fitted.V == len(fitted.alphabet) + 64
    from scmd.tok.cst.encode import merge_parts
    views = list(_lines(out))[:500]
    assert sum(len(merge_parts(v, fitted.alphabet, fitted.merges)) for v in views) < sum(map(len, views))


def test_a_cst2k_gold_proof_decodes_to_the_database_text_by_name(built_cst):
    """decode2 through cst2k's own `name_slots`/`decode(ids, filled)`: assembled in an arm with a
    core, every proof decodes to the database's text with each reference written as its constant's
    name (cst2k keeps an explicit `@` and a leading `.` as syntax, so the name follows them)."""
    from scmd.data.view.assemble2 import Arm, V5eAssembler
    from scmd.data.view.build import _disjoint, written_span
    from scmd.data.view.decode import display, user_parts
    from scmd.data.view.decode2 import decode_proof
    from scmd.data.view.source import ScmdbTextLayer
    spec, layer, shard, man = built_cst
    tok = shard.tokenizer()
    core = tuple(int(c) for c in shard.u_ids[:3])
    asm = V5eAssembler(shard, Arm("c3", core), vocab_size=tok.V, self_id=tok.self_id,
                       H=spec.index_pool, k_max=spec.k_max, buckets=spec.k_buckets, c_max=spec.c_max)
    texts = layer.db.text_rows()
    want = {int(shard.const[i]): i for i in range(len(shard))}
    n = 0
    for kr in layer.db.rows():
        t = next(texts)
        i = want.get(int(t["c"]))
        if i is None or t["status"] != "ok":
            continue
        recs = layer.db.proof_records_of(t, ("occ", "tactic"))
        proof, _ = ScmdbTextLayer._proof(layer, t, recs)
        cuts = _disjoint([(*written_span(proof.text, r), r.const_id) for r in proof.refs if r.denotes])
        trimmed = []
        for a, b, c in cuts:
            while proof.text[a] == "@":
                a += 1
            if proof.text[a] == ".":
                a += 1
            trimmed.append((a, b, c))
        a_ = asm.assemble(i, seed=0, epoch=0)
        d = decode_proof(a_.proof, layout=asm.layout, tok=tok, slot_consts=a_.slot_consts, core=core,
                         target=a_.const_id, name_parts=layer.parts)
        assert [c for _, _, c, _ in d.names] == [c for _, _, c in trimmed]
        pieces_db, at = [], 0
        for s_, e_, _ in trimmed:
            pieces_db.append(proof.text[at:s_])
            at = e_
        pieces_db.append(proof.text[at:])
        pieces_dec, at = [], 0
        for s_, e_, c, how in d.names:
            pieces_dec.append(d.text[at:s_])
            full = display(user_parts(layer.parts(c)))
            assert d.text[s_:e_] in ("_root_." + full, display(user_parts(layer.parts(c))[-1:]))
            at = e_
        pieces_dec.append(d.text[at:])
        assert pieces_dec == pieces_db
        n += 1
        if n == 150:
            break
    assert n == 150
