"""S50 #20: the verifier's CITATION CHECK (`scmd.lean.v5e_verify`), against synthetic oracle results.

What is asserted without Lean (the regression on real S43f candidates is
`doc/s50-citation-check-2026-10-24.md`):
  * an oracle-accepted candidate whose proof text DENOTES a constant outside its BASE is
    `refused_citation`, and the verdict line names it (`cites_outside`);
  * a gold-like candidate — every denoted constant a slot, a core constant, an ambient constant or
    the target itself — stays `accepted`, and its line records what it cited;
  * an internal-detail name (`T._proof_1`) is outside BASE unless it is a slot or a core row of
    it (ruling R-LP-3: the view serves equation lemmas `S.eq_3` as premises);
  * a search tactic is refused by its `T` record after Lean and by its token before Lean (no
    request is sent);
  * only the candidate's own proof span counts: the injected statement and the appended axiom
    audit are never read; non-denoting kinds (synthetic notation, a case label, a config option)
    and locals never count; UTF-8 byte offsets are mapped to code points;
  * a result without `refs` is `unverified`, never accepted;
  * the verdict key gains the BASE digest: one (target, text) under two BASEs is sent to Lean ONCE
    and answered per BASE; `read_verdicts` keys on (target, proof_sha, base), still answers the
    two-part key where the files agree and REFUSES it where two BASEs disagree;
  * a candidate with no BASE is checked exactly as before (old line shape);
  * write-time provenance: every verdict file gets a `<file>.sha256` sidecar, and a file whose
    bytes moved after writing is refused by `read_verdicts`.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from scmd.lean import v5e_verify as VV

T = VV.Target("A.foo", 1, "Mathlib.A", (("s", "A"), ("s", "foo")))
SEP = "\n"
HEAD = "theorem A.foo : ∀ x : ℕ, P x"     # the injected statement: carries refs of its own

#: database const id -> name parts, as `layer.parts` gives them
PARTS = {
    1: (("s", "A"), ("s", "foo")),                         # the target
    10: (("s", "Nat"), ("s", "succ_le")),                  # slot
    11: (("s", "B"), ("s", "bar")),                        # slot
    20: (("s", "rfl"),),                                   # core
    30: (("s", "Eq"), ("s", "symm")),                      # ambient
    40: (("s", "C"), ("s", "outside")),                    # in the release, not in BASE
    50: (("s", "_private"), ("s", "Mathlib"), ("s", "A"), ("n", 0), ("s", "B"), ("s", "priv")),
}
NP = PARTS.__getitem__


def base(slots=(10, 11), core=(None, 20), ambient=(30,)):
    return VV.Base.build(1, list(slots), list(core), name_parts=NP, ambient=ambient)


def _parts_json(parts):
    return [[k, p] for k, p in parts]


class Oracle:
    """A `rowcheck` stand-in: answers `alpha` with `src`/`proof_off`/`refs`/`tactics` built from the
    request's proof. `refs_for(proof)` -> [(needle, parts | "fvar", overrides)]; `tacs_for(proof)`
    -> [(needle, kind)]. Every needle is located in the PROOF span of `src` (UTF-8 bytes)."""

    def __init__(self, refs_for=None, tacs_for=None, status="alpha", no_refs=False):
        self.refs_for = refs_for or (lambda p: [])
        self.tacs_for = tacs_for or (lambda p: [])
        self.status, self.no_refs = status, no_refs
        self.calls: list[list[dict]] = []

    def __call__(self, reqs):
        self.calls.append(list(reqs))
        out = []
        for r in reqs:
            proof_sent = r["proof"]
            src = HEAD + r["sep"] + proof_sent
            po = len((HEAD + r["sep"]).encode())
            stmt_ref = ["R", 0, len("theorem A.foo : ∀ x : ".encode()),
                        len("theorem A.foo : ∀ x : ℕ".encode()), "term",
                        _parts_json((("s", "Nat"),)), False, "original", "ident", "", ""]
            refs = [stmt_ref]                    # a statement ref, outside the proof span
            for needle, parts, over in self.refs_for(proof_sent):
                i = proof_sent.index(needle)
                s = po + len(proof_sent[:i].encode())
                e = s + len(needle.encode())
                rec = {"prov": "term", "head": "original", "kind": "ident", **(over or {})}
                tgt = ("_uniq.1" if parts == "fvar" else _parts_json(parts))
                if rec.get("U"):
                    refs.append(["U", 0, s, e, tgt, "Lean.Parser.Term.app"])
                else:
                    refs.append(["R", 0, s, e, "fvar" if parts == "fvar" else rec["prov"], tgt, False,
                                 rec["head"], rec["kind"], "", ""])
            tacs = []
            for needle, kind in self.tacs_for(proof_sent):
                i = proof_sent.index(needle)
                s = po + len(proof_sent[:i].encode())
                tacs.append(["T", 0, s, s + len(needle.encode()), kind])
            o = {"id": r["id"], "module": r["module"], "status": self.status, "detail": "",
                 "src": src, "stmt_off": len("theorem A.foo ".encode()), "proof_off": po,
                 "tactics": tacs}
            if not self.no_refs:
                o["refs"] = refs
            out.append(o)
        return out, {"n_requests": len(reqs), "status": {}, "scmd_bench_commit": "x"}


def one(text, oracle, b=None):
    res = VV.verify([(T, text, b if b is not None else base())], check=oracle)
    assert len(res.checked) == 1
    return res.checked[0]


# ══ the accept rule ═════════════════════════════════════════════════════════════════════════════
def test_an_accepted_candidate_citing_outside_base_is_refused_citation():
    text = ":= by\n  exact C.outside (Nat.succ_le h₀)"
    o = Oracle(lambda p: [("C.outside", PARTS[40], None), ("Nat.succ_le", PARTS[10], None),
                          ("h₀", "fvar", None)])
    c = one(text, o)
    assert c.verdict == VV.V_REFUSED_CITATION and c.status == "alpha"
    assert c.cites_outside == ("C.outside",) and set(c.cites) == {"C.outside", "Nat.succ_le"}
    d = c.as_dict()
    assert d["base"] == base().digest and d["cites_outside"] == ["C.outside"]
    assert "outside BASE" in d["reason"]
    assert VV.V_REFUSED_CITATION in VV.VERDICTS


def test_a_gold_like_candidate_stays_accepted_and_records_what_it_cited():
    # a slot, a core constant, an ambient one, a field-notation slot piece, the target (recursion),
    # a U record (no info node, resolved by Lean's resolver) and a local: all inside BASE
    text = ":= by\n  have := h₀.bar\n  exact Eq.symm (A.foo (Nat.succ_le rfl))"
    o = Oracle(lambda p: [("bar", PARTS[11], {"kind": "Lean.Parser.Term.identProj"}),
                          ("Eq.symm", PARTS[30], None), ("A.foo", PARTS[1], None),
                          ("Nat.succ_le", PARTS[10], {"U": True}), ("rfl", PARTS[20], None),
                          ("h₀", "fvar", None)])
    c = one(text, o)
    assert c.verdict == VV.V_ACCEPTED and c.reason == "alpha"
    assert c.cites_outside == () and set(c.cites) == {"B.bar", "Eq.symm", "A.foo", "Nat.succ_le", "rfl"}


def test_a_private_slot_is_compared_by_its_user_parts():
    text = ":= B.priv"
    o = Oracle(lambda p: [("B.priv", PARTS[50], None)])
    assert one(text, o, base(slots=(50,))).verdict == VV.V_ACCEPTED
    # written private-mangled by the oracle, user-named in BASE: the same constant
    o2 = Oracle(lambda p: [("B.priv", (("s", "B"), ("s", "priv")), None)])
    assert one(text, o2, base(slots=(50,))).verdict == VV.V_ACCEPTED
    assert one(text, o2, base(slots=(10,))).verdict == VV.V_REFUSED_CITATION


#: internal-detail constants for ruling R-LP-3: an equation lemma served as a slot (the S43f gold
#: proof `Polynomial.Chebyshev.S_add_two` cites `S.eq_3`/`S.eq_4`, both slots of its BASE), one as a
#: core row, one only in the release's ambient list
EQ_SLOT, EQ_CORE, EQ_AMB = 60, 61, 62
PARTS.update({EQ_SLOT: (("s", "S"), ("s", "eq_3")), EQ_CORE: (("s", "S"), ("s", "eq_4")),
              EQ_AMB: (("s", "Amb"), ("s", "match_1"))})


def test_an_internal_detail_name_not_presented_by_base_is_outside():
    text = ":= A.foo._proof_1"
    o = Oracle(lambda p: [("A.foo._proof_1", (("s", "A"), ("s", "foo"), ("s", "_proof_1")), None)])
    c = one(text, o)
    assert c.verdict == VV.V_REFUSED_CITATION and c.cites_outside == ("A.foo._proof_1",)
    # in BASE only through the release's ambient list: still outside (R-LP-3 exempts slots/core only)
    o = Oracle(lambda p: [("Amb.match_1", PARTS[EQ_AMB], None)])
    c = one(":= Amb.match_1", o, base(ambient=(30, EQ_AMB)))
    assert c.verdict == VV.V_REFUSED_CITATION and c.cites_outside == ("Amb.match_1",)


def test_an_internal_detail_name_that_is_a_slot_or_core_row_of_base_is_not_outside():
    """Ruling R-LP-3 (2026-10-24): an internal-detail name the example PRESENTED (a slot or a core
    row) is not outside; the S43f gold control goes 0.996 -> 0.997 per arm on it."""
    text = ":= by rw [S.eq_3, S.eq_4]"
    o = Oracle(lambda p: [("S.eq_3", PARTS[EQ_SLOT], None), ("S.eq_4", PARTS[EQ_CORE], None)])
    b = base(slots=(10, EQ_SLOT), core=(None, 20, EQ_CORE))
    c = one(text, o, b)
    assert c.verdict == VV.V_ACCEPTED and c.cites == ("S.eq_3", "S.eq_4") and c.cites_outside == ()
    assert VV.is_internal_detail(PARTS[EQ_SLOT]) and VV.is_internal_detail(PARTS[EQ_CORE])
    assert not VV.cites_outside_base(PARTS[EQ_SLOT], b) and VV.cites_outside_base(PARTS[EQ_AMB], b)
    # the same text with S.eq_4 no longer presented (not a slot, not core): refused, naming it alone
    c = one(text, o, base(slots=(10, EQ_SLOT), core=(None, 20)))
    assert c.verdict == VV.V_REFUSED_CITATION and c.cites_outside == ("S.eq_4",)
    for parts in [(("s", "A"), ("s", "match_1")), (("s", "A"), ("n", 3)), (("s", "A"), ("s", "eq_2")),
                  (("s", "_aux"), ("s", "x"))]:
        assert VV.is_internal_detail(parts)
    for parts in [PARTS[10], (("s", "A"), ("s", "eq_def")), (("s", "A"), ("s", "match_x")), PARTS[50]]:
        assert not VV.is_internal_detail(parts)


def test_non_denoting_kinds_and_references_outside_the_proof_span_never_count():
    # a synthetic (notation) occurrence, a config option, a case label: syntax, not a citation; the
    # statement's own `ℕ` ref sits before proof_off; the appended audit's names after the proof
    text = ":= by\n  induction n with\n  | zero => simp +contextual\n  | succ k ih => exact Nat.succ_le ih"

    def refs(p):
        return [("+", PARTS[40], {"head": "synthetic"}),
                ("contextual", (("s", "Lean"), ("s", "Meta"), ("s", "Simp"), ("s", "Config"),
                                ("s", "contextual")), None),
                ("zero", (("s", "Nat"), ("s", "zero")), None),
                ("Nat.succ_le", PARTS[10], None),
                ("Lean.getEnv", (("s", "Lean"), ("s", "getEnv")), None)]     # inside the audit
    o = Oracle(refs, tacs_for=lambda p: [("| zero =>", "null")])
    res = VV.verify([(T, text, base())], check=o)                # audit_mode command: #eval appended
    assert o.calls[0][0]["proof"].startswith(text) and len(o.calls[0][0]["proof"]) > len(text)
    c = res.checked[0]
    assert c.verdict == VV.V_ACCEPTED, c.reason
    assert c.cites == ("Nat.succ_le",)


def test_a_search_tactic_is_refused_by_its_tactic_record():
    text = ":= by\n  apply foo_search"
    o = Oracle(tacs_for=lambda p: [("apply foo_search", "Lean.Parser.Tactic.apply?")])
    c = one(text, o)
    assert c.verdict == VV.V_REFUSED_CITATION and "Lean.Parser.Tactic.apply?" in c.reason
    o2 = Oracle(tacs_for=lambda p: [("apply foo_search", "Mathlib.Tactic.Says.says")])
    assert one(text, o2).verdict == VV.V_REFUSED_CITATION


@pytest.mark.parametrize("text", [":= by exact?", ":= by\n  rw?", ":= by simp? says simp", ":= by hint",
                                  ":= by simpa? using h", ":= by aesop?", ":= by simp_all?"])
def test_a_search_tactic_token_is_refused_before_lean(text):
    o = Oracle()
    c = one(text, o)
    assert c.verdict == VV.V_REFUSED_CITATION and "search tactic token" in c.reason
    assert o.calls == []                                           # no request was sent


def test_a_field_named_hint_is_not_the_tactic():
    assert VV.search_token(":= h.hint") is None and VV.search_token(":= by exact h.says_x") is None
    assert VV.search_token(":= by exact?") == "exact?"


def test_a_result_without_refs_is_unverified_never_accepted():
    c = one(":= rfl", Oracle(no_refs=True))
    assert c.verdict == VV.V_UNVERIFIED and "refs" in c.reason


def test_a_rejected_candidate_is_rejected_whatever_it_cites():
    o = Oracle(lambda p: [("C.outside", PARTS[40], None)], status="elab_error")
    c = one(":= C.outside", o)
    assert c.verdict == VV.V_REJECTED and c.cites is None


def test_without_a_base_the_check_and_the_line_shape_are_the_old_ones():
    o = Oracle(lambda p: [("C.outside", PARTS[40], None)])
    res = VV.verify([(T, ":= C.outside")], check=o)
    c = res.checked[0]
    assert c.verdict == VV.V_ACCEPTED and c.base is None
    assert set(c.as_dict()) == {"target", "const", "module", "proof_sha", "verdict", "reason", "status"}
    # a search tactic without a base: the old guard does not refuse it
    assert VV.verify([(T, ":= by exact?")], check=Oracle()).checked[0].verdict == VV.V_ACCEPTED


# ══ the verdict key ═════════════════════════════════════════════════════════════════════════════
def test_base_digest_is_a_function_of_the_sets_and_moves_with_them():
    assert VV.base_digest(1, [10, 11], [None, 20]) == VV.base_digest(1, [11, 10, 10], [20])
    assert VV.base_digest(1, [10, 11], [20]) != VV.base_digest(1, [10], [20])
    assert VV.base_digest(1, [10], [20]) != VV.base_digest(1, [10], [])
    assert VV.base_digest(1, [10], [20]) != VV.base_digest(2, [10], [20])
    assert base().digest == VV.base_digest(1, [10, 11], [20])


def test_one_text_under_two_bases_is_sent_once_and_answered_per_base(tmp_path):
    text = ":= C.outside"
    o = Oracle(lambda p: [("C.outside", PARTS[40], None)])
    b_in, b_out = base(slots=(40,)), base(slots=(10,))
    res = VV.verify([(T, text, b_in), (T, text, b_out), (T, text, b_in), (T, text)], check=o)
    assert len(o.calls) == 1 and len(o.calls[0]) == 1               # ONE Lean request
    assert res.n_candidates == 4 and res.n_unique == 1 and res.n_verdict_rows == 3   # 1 (target, text), 3 BASEs
    by = {c.base: c.verdict for c in res.checked}
    assert by == {b_in.digest: VV.V_ACCEPTED, b_out.digest: VV.V_REFUSED_CITATION, None: VV.V_ACCEPTED}
    with pytest.raises(VV.VerifyError, match="two BASEs"):
        res.index()
    idx = res.index(with_base=True)
    sha = VV.proof_sha(text)
    assert idx[(T.key, sha, b_out.digest)].verdict == VV.V_REFUSED_CITATION
    # the files: read back on the three-part key; the two-part key is REFUSED where bases disagree
    p = VV.write_verdicts(tmp_path / "v.jsonl", res, None)
    m, n_conf, _ = VV.read_verdicts([p])
    assert n_conf == 0
    assert m[(T.key, sha, b_in.digest)] == VV.V_ACCEPTED and m[(T.key, sha, b_out.digest)] == VV.V_REFUSED_CITATION
    with pytest.raises(VV.VerifyError, match="BASE digest"):
        m.get((T.key, sha))
    assert m.lookup(T.key, sha, b_out.digest) == VV.V_REFUSED_CITATION
    assert m.lookup(T.key, sha, "0" * 16, "missing") == "missing"   # based lines exist: no fallback
    meta = json.loads(Path(str(p) + ".meta.json").read_text())
    assert meta["citation_check"]["n_based"] == 2 and meta["citation_check"]["n_bases"] == 2


def test_old_verdict_files_read_exactly_as_before(tmp_path):
    """A pre-S50 line (no `base`) answers its two-part key, and a based lookup falls back to it only
    when no based line exists for that (target, text)."""
    f = tmp_path / "old.jsonl"
    f.write_text(json.dumps({"target": "A.foo", "proof_sha": "s1", "verdict": "accepted"}) + "\n" +
                 json.dumps({"target": "A.foo", "proof_sha": "s2", "verdict": "rejected"}) + "\n")
    m, n, conflicts = VV.read_verdicts([f])
    assert (n, conflicts) == (0, [])
    assert m.get(("A.foo", "s1")) == "accepted" and m[("A.foo", "s2")] == "rejected"
    assert ("A.foo", "s1") in m and m.get(("A.foo", "s3"), "UNVERIFIED") == "UNVERIFIED"
    assert m.lookup("A.foo", "s1", "abc") == "accepted"
    g = tmp_path / "other.jsonl"
    g.write_text(json.dumps({"target": "A.foo", "proof_sha": "s1", "verdict": "rejected"}) + "\n")
    _m, n2, c2 = VV.read_verdicts([f, g])
    assert n2 == 1 and c2 == [("A.foo", "s1", "accepted", "rejected")]


def test_a_same_base_disagreement_is_a_conflict(tmp_path):
    a, b = tmp_path / "a.jsonl", tmp_path / "b.jsonl"
    a.write_text(json.dumps({"target": "A.foo", "proof_sha": "s", "base": "d1", "verdict": "accepted"}) + "\n")
    b.write_text(json.dumps({"target": "A.foo", "proof_sha": "s", "base": "d1",
                             "verdict": "refused_citation"}) + "\n" +
                 json.dumps({"target": "A.foo", "proof_sha": "s", "base": "d2", "verdict": "rejected"}) + "\n")
    _m, n, conflicts = VV.read_verdicts([a, b])
    assert n == 1 and conflicts == [("A.foo", "s", "accepted", "refused_citation", "d1")]


# ══ write-time provenance ═══════════════════════════════════════════════════════════════════════
def test_every_verdict_file_gets_a_sha256_sidecar_and_moved_bytes_are_refused(tmp_path):
    res = VV.verify([(T, ":= rfl", base())], check=Oracle(lambda p: [("rfl", PARTS[20], None)]))
    p = VV.write_verdicts(tmp_path / "v.jsonl", res, {"x": 1})
    side = Path(str(p) + ".sha256").read_text().split()
    assert side == [VV.file_sha256(p), "v.jsonl"]
    meta_p = Path(str(p) + ".meta.json")
    assert json.loads(meta_p.read_text())["verdicts_sha256"] == side[0]
    assert VV.check_sha256_sidecar(meta_p) == VV.file_sha256(meta_p)
    m, _n, _c = VV.read_verdicts([p])
    assert m.paths_sha256 == {str(p): side[0]}
    p.write_text(p.read_text() + "\n")
    with pytest.raises(VV.VerifyError, match="is not the"):
        VV.read_verdicts([p])
    assert VV.check_sha256_sidecar(tmp_path / "no-such-sidecar.jsonl") is None


def test_the_verifier_and_the_scorer_read_a_sidecar_through_one_contract(tmp_path):
    """Round-7 review, finding 8: ONE reader (`scmd.common.sidecar`) for both sides — bare hex,
    `sha256sum` output and a JSON `{"sha256": …}` object all verify; an empty or malformed sidecar
    is `malformed` to the scorer and a `VerifyError` (never an IndexError, never "bytes moved") to
    the verifier; a stale digest is a mismatch to both."""
    from scmd.common import sidecar as SC
    from scmd.eval.v5e_score import provenance_of, read_sha256_sidecar

    f = tmp_path / "x.jsonl"
    f.write_text('{"a": 1}\n')
    d = VV.file_sha256(f)
    side = Path(str(f) + ".sha256")
    for text in (d, d.upper() + "\n", f"{d}  x.jsonl\n", json.dumps({"sha256": d})):
        side.write_text(text)
        assert VV.check_sha256_sidecar(f) == d, text
        assert read_sha256_sidecar(f) == d and provenance_of([f])[0]["sidecar"] == SC.SIDECAR_VERIFIED
    for text in ("", "\n", "{}", '{"sha256": "zz"}', "not-a-digest  x.jsonl", "{broken"):
        side.write_text(text)
        assert read_sha256_sidecar(f) == "" and provenance_of([f])[0]["sidecar"] == SC.SIDECAR_MALFORMED
        with pytest.raises(VV.VerifyError, match="no well-formed sha256"):
            VV.check_sha256_sidecar(f)
    side.write_text("0" * 64 + "\n")
    assert provenance_of([f])[0]["sidecar"] == SC.SIDECAR_MISMATCH
    with pytest.raises(VV.VerifyError, match="its writer recorded"):
        VV.check_sha256_sidecar(f)
    side.unlink()
    assert VV.check_sha256_sidecar(f) is None and provenance_of([f])[0]["sidecar"] == SC.SIDECAR_ABSENT
    assert VV.write_sha256_sidecar(f) == d == SC.parse_sha256_sidecar(side.read_text())


def test_the_verdict_meta_records_the_rule_and_n_unique_keeps_its_meaning(tmp_path):
    """Round-7 review, finding 9: `n_unique` is the distinct (target, text) pairs Lean was asked
    about (its pre-S50 meaning); the verdict rows per BASE are `n_verdict_rows`, beside it in the
    meta. The meta also records which accept rule the file was written under (`citations`) and how
    many lines carry a BASE (`citation_lines`); `read_verdicts` counts the same off the bytes."""
    o = Oracle(lambda p: [])
    res = VV.verify([(T, ":= rfl", base()), (T, ":= rfl", base(slots=(10,))), (T, ":= trivial", base())],
                    check=o)
    assert res.n_unique == 2 and res.n_verdict_rows == 3
    p = VV.write_verdicts(tmp_path / "on.jsonl", res, None)
    meta = json.loads(Path(str(p) + ".meta.json").read_text())
    assert meta["n_unique"] == 2 and meta["n_verdict_rows"] == 3
    assert meta["citations"] == "on" and meta["citation_lines"] == {"based": 3, "unbased": 0}
    old = VV.verify([(T, ":= rfl")], check=o)
    q = VV.write_verdicts(tmp_path / "off.jsonl", old, None)
    assert json.loads(Path(str(q) + ".meta.json").read_text())["citations"] == "off"
    m, _n, _c = VV.read_verdicts([p, q])
    assert m.paths_lines == {str(p): {"based": 3, "unbased": 0}, str(q): {"based": 0, "unbased": 1}}
    # a caller's stated rule (v5e-verify --citations) is what the meta records
    r = VV.write_verdicts(tmp_path / "x.jsonl", old, None, extra={"citations": "off"})
    assert json.loads(Path(str(r) + ".meta.json").read_text())["citations"] == "off"


def test_a_record_without_a_base_reads_the_two_part_key_and_one_with_a_base_its_own(tmp_path):
    """`VerdictMap.lookup` (the scorer's path, `v5e_score.verdict_of`): a based record reads its own
    digest's line; a record with no `base` (drawn before S50, verified with `--reassemble-base`)
    reads the two-part key — answered where the BASEs agree, REFUSED where they differ."""
    from scmd.eval.v5e_score import verdict_of

    o = Oracle(lambda p: [("C.outside", PARTS[40], None)])
    b_in, b_out = base(slots=(40,)), base(slots=(10,))
    res = VV.verify([(T, ":= C.outside", b_in), (T, ":= C.outside", b_out)], check=o)
    p = VV.write_verdicts(tmp_path / "v.jsonl", res, None)
    m, _n, _c = VV.read_verdicts([p])
    sha = VV.proof_sha(":= C.outside")
    rec = {"target": T.key, "proof_sha": sha}
    assert verdict_of(m, {**rec, "base": b_in.digest}) == VV.V_ACCEPTED
    assert verdict_of(m, {**rec, "base": b_out.digest}) == VV.V_REFUSED_CITATION
    assert verdict_of(m, {**rec, "base": "0" * 16}) == "unverified"
    with pytest.raises(VV.VerifyError, match="two BASEs"):
        verdict_of(m, rec)
    one = VV.verify([(T, ":= C.outside", b_in)], check=o)
    m1, _n, _c = VV.read_verdicts([VV.write_verdicts(tmp_path / "w.jsonl", one, None)])
    assert verdict_of(m1, rec) == VV.V_ACCEPTED                      # one BASE: the two-part key answers
    assert verdict_of({(T.key, sha): "x"}, rec) == "x"               # a plain mapping: two-part
