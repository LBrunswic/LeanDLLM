"""`scmd.lean.v5e_verify`, the v5e verifier's Lean half, against a FAKE `rowcheck`.

What is asserted without Lean (the real round trip is `test_lean_v5e_verify_oracle.py`, measure):
  * the two guards: the text guard refuses every escape hatch the oracle was measured to accept
    (`sorry`, `admit`, `sorryAx`, `native_decide`, `decide +native`, ...) and none of the legitimate
    shapes the release's gold proofs use; the axiom audit is appended to every request and its
    refusal comes back as `refused_axiom`;
  * kernel mode: every request carries `"mode": "kernel"` and no `stmt`;
  * only `exact` and `alpha` are accepted;
  * identical texts are checked once per target, never across targets;
  * a module whose worker failed is bisected until the poison candidate is alone, and only it is
    unverified; a `rowcheck` call that raises is split by module, then halved;
  * a module's candidates never share a call with the same module's next chunk;
  * verdict files that disagree are counted as conflicts;
  * the pins refuse a workspace or release that is not the one the database was built at.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from scmd.lean import v5e_verify as VV

T1 = VV.Target("A.foo", 1, "M.A", (("s", "A"), ("s", "foo")))
T2 = VV.Target("B.bar", 2, "M.B", (("s", "B"), ("s", "bar")))
PRIV = VV.Target("C.baz", 3, "M.C", (("s", "_private"), ("s", "M"), ("s", "C"), ("n", 0),
                                     ("s", "C"), ("s", "baz")))


class FakeCheck:
    """A `rowcheck` stand-in: accepts `:= ok…`, rejects anything else, and fails the WHOLE module
    of any call that contains a `:= poison` request (as a worker that ran out of memory would)."""

    def __init__(self, raise_on_poison: bool = False, audit_hit: str = "",
                 poison_detail: str = "oom") -> None:
        self.calls: list[list[dict]] = []
        self.raise_on_poison = raise_on_poison
        self.audit_hit = audit_hit
        self.poison_detail = poison_detail

    def __call__(self, reqs):
        self.calls.append(list(reqs))
        poisoned = {r["module"] for r in reqs if r["proof"].startswith(":= poison")}
        if poisoned and self.raise_on_poison:
            raise RuntimeError("scmdb rowcheck exited 1")
        out = []
        for r in reqs:
            if r["module"] in poisoned:
                o = {"status": "module_failed", "detail": self.poison_detail}
            elif self.audit_hit and r["proof"].startswith(self.audit_hit):
                o = {"status": "elab_error", "detail": f"{VV.AUDIT_TAG} nonstandard axioms [sorryAx]"}
            elif r["proof"].startswith(":= ok"):
                o = {"status": "alpha", "detail": ""}
            else:
                o = {"status": "elab_error", "detail": "type mismatch"}
            out.append({"id": r["id"], "module": r["module"], **o})
        return out, {"n_requests": len(reqs), "status": {}, "scmd_bench_commit": "x"}


# ══ the guards ═══════════════════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("proof", [
    ":= sorry", ":= by sorry", ":= by admit", ":= by exact sorryAx _ false", ":= by exact «sorry»",
    ":= by native_decide", ":= by decide +native", ":= by decide (config := {native := true})",
    ":= Lean.ofReduceBool _ _ rfl", ":= by simp\n#exit",
    ":= by\n  set_option debug.skipKernelTC true in exact h", ":= by run_tac pure ()",
])
def test_the_text_guard_refuses_every_escape_the_oracle_accepted(proof):
    assert VV.text_guard(proof) is not None


@pytest.mark.parametrize("proof", [
    ":= by aesop (add unsafe mul_mem_mul)", ":=\n  h₀.prefix x₂.dropLast_prefix",
    ":= by\n  set_option backward.isDefEq.respectTransparency false in\n    rw [h]",
    ":= h.sorry_free_lemma", ":= by simp [Nat.native_like]", ":= by exact h.infix",
    ":= by decide",
    # corpus v6a (R22 / WP-M V11-05 B, V11-04): NavierStokesAndEuler's own field `native` and its
    # `native*` identifiers are ordinary names; 26 + 3 such gold proofs were refused, one of them (const
    # 600680) in the committed ns_euler population, its gold control refused by construction
    ":= by\n  apply nativeMask_comp_jets x₁₀.native.toDomain\n    (fun x₁₁ x₁₂ => (x₁₀.coordinate x₁₁ x₁₂).1)",
    ":= by\n  exact (x₆.native.toDomain_eq h₁).trans rfl",
    ":= by\n  funext x₁₁; exact f (nativeArgument x₂ x₃ 0 + nativeLinear x₀ x₂ x₁₁)",
    ":= by exact f 0 + nativeLinear x", ":= by exact a +nativeArg b", ":= by exact x.native",
    ":= by simp [native_like, x.native]", ":= by decide -native",
])
def test_the_text_guard_passes_the_shapes_gold_proofs_use(proof):
    """Calibrated on the v6a release's 846,326 `ok` gold proofs (`tools/measure/v6_text_guard_calib.py`):
    one refusal (Mathlib's Bertrand `run_tac`); v5e's 186,012 gave the same one."""
    assert VV.text_guard(proof) is None


@pytest.mark.parametrize("proof", [
    ":= by native_decide", ":= by decide +native", ":= by decide +kernel +native",
    ":= by decide (config := {native := true})", ":= by decide (config := { kernel := false, native := true })",
    ":= by decide (native := true)", ":= by decide (native:=true)", ":= by decide +«native»",
    ":= by decide («native» := true)", ":= by decide (config := { (cfg) with native := true })",
    ":= by decide  +  native", ":= by exact Lean.ofReduceBool _ _ rfl", ":= by exact ofReduceNat _ _ rfl",
    ":= by exact «native_decide»", ":= by exact Lean.trustCompiler",
])
def test_the_narrowed_native_rule_still_refuses_every_option_and_escape_spelling(proof):
    """R22 / WP-M V11-05 option B: `native` is no longer a forbidden identifier PIECE (which refused
    `x.native.toDomain`), only an OPTION spelling — `+native`, `native :=` (a config item or a
    `DecideConfig` field), escapes included — beside the tokens that reach the compiler's axioms. The
    axiom audit stays the check of record for anything a lexical guard cannot see (e.g. a positional
    `DecideConfig.mk`): every native evaluation reaches `Lean.ofReduceBool`, outside STANDARD_AXIOMS."""
    assert VV.text_guard(proof) is not None



@pytest.mark.parametrize("proof", [
    ":= by bv_decide", ":= by bv_decide?", ":= by bv_check \"proof.lrat\"",
    ":= by\n  set_option debug.byAsSorry true in\n  simp", ":= by simp\n/-", ":= by simp /- a /- b -/",
])
def test_the_guard_refuses_what_only_the_audit_used_to_catch(proof):
    """WP-M V11-06 (filed): `bv_decide`/`bv_check` reach `Lean.ofReduceBool` and `debug.byAsSorry`
    reaches `sorryAx`, so only the axiom audit refused them; an unterminated `/-` could swallow the
    appended `#eval` audit. 0 of the v6a release's 846,326 ok gold proofs contain any of them
    (`tools/measure/v6_text_guard_calib.py`), so the cheap first line now refuses them too."""
    assert VV.text_guard(proof) is not None


@pytest.mark.parametrize("proof", [
    ":= by bv_omega", ":= by simp /- a remark -/", ":= by\n  /-- doc -/\n  simp", ":= by simp -- note",
    ":= by simp /- a /- nested -/ remark -/",
])
def test_the_v11_06_rules_pass_balanced_comments_and_other_bitvector_tactics(proof):
    assert VV.text_guard(proof) is None


def test_native_is_an_option_spelling_not_a_forbidden_identifier_piece():
    """The narrowing itself (V11-05 B): the bare piece is out of the token set, the option spellings
    are the `NATIVE_OPTION` pattern, and the guard names which rule fired."""
    assert "native" not in VV.FORBIDDEN_TOKENS and "native_decide" in VV.FORBIDDEN_TOKENS
    assert VV.text_guard(":= by decide +native") == "+native"
    assert VV.text_guard(":= by decide (native := true)") == "native :="
    assert VV.text_guard(":= by exact x₁₀.native.toDomain") is None


def test_every_request_is_kernel_mode_with_no_statement_and_carries_the_audit():
    r = VV.build_request(7, T1, ":= ok")
    assert r["mode"] == "kernel" and "stmt" not in r
    assert r["const"] == [["s", "A"], ["s", "foo"]] and r["module"] == "M.A" and r["sep"] == "\n"
    assert r["proof"].startswith(":= ok\n\n#eval")
    assert VV.AUDIT_TAG in r["proof"] and "Lean.collectAxioms" in r["proof"]
    for ax in VV.STANDARD_AXIOMS:
        assert f"``{ax}" in r["proof"]
    assert VV.build_request(7, T1, ":= ok", audit=False)["proof"] == ":= ok"


def test_the_audit_names_a_private_constant_by_its_user_name_and_looks_it_up_both_ways():
    """Under the module system the oracle's row is declared `_private.<module>.0.<name>` (measured
    on Mathlib.Data.Bool.Basic): the audit must find it there, not report "no constant"."""
    assert VV.user_parts(PRIV.parts) == (("s", "C"), ("s", "baz"))
    cmd = VV.audit_command(PRIV.parts)
    assert '((Lean.Name.anonymous).str "C").str "baz"' in cmd
    assert "Lean.mkPrivateName env u" in cmd and "_private" not in cmd
    assert VV.name_literal((("s", "a"), ("n", 3))) == '((Lean.Name.anonymous).str "a").num 3'


@pytest.mark.parametrize("status,verdict", [
    ("exact", VV.V_ACCEPTED), ("alpha", VV.V_ACCEPTED),
    ("alpha_norm", VV.V_REJECTED), ("alpha_univ", VV.V_REJECTED), ("alpha_aux", VV.V_REJECTED),
    ("defeq_inst", VV.V_REJECTED), ("binder_info_mismatch", VV.V_REJECTED),
    ("mismatch", VV.V_REJECTED), ("elab_error", VV.V_REJECTED),
    ("module_failed", VV.V_UNVERIFIED), ("no_command", VV.V_UNVERIFIED),
    ("exception", VV.V_UNVERIFIED), ("chain_misaligned", VV.V_UNVERIFIED),
])
def test_only_exact_and_alpha_are_accepted(status, verdict):
    assert VV.classify({"status": status, "detail": "x"})[0] == verdict


def test_the_audit_refusal_is_its_own_verdict():
    assert VV.classify({"status": "elab_error", "detail": f"{VV.AUDIT_TAG} nonstandard axioms "
                        "[Lean.ofReduceBool]"})[0] == VV.V_REFUSED_AXIOM


# ══ the pass ═════════════════════════════════════════════════════════════════════════════════════
def test_a_guarded_candidate_never_reaches_lean_and_identical_texts_are_checked_once_per_target():
    chk = FakeCheck()
    cands = [(T1, ":= ok a"), (T1, ":= ok a"), (T1, ":= bad"), (T2, ":= ok a"), (T1, ":= sorry")]
    res = VV.verify(cands, check=chk)
    sent = [r for c in chk.calls for r in c]
    assert res.n_candidates == 5 and res.n_unique == 4 and len(sent) == 3
    assert not any("sorry" in r["proof"].split("\n\n#eval")[0] for r in sent)
    idx = res.index()
    assert idx[("A.foo", VV.proof_sha(":= ok a"))].verdict == VV.V_ACCEPTED
    assert idx[("B.bar", VV.proof_sha(":= ok a"))].verdict == VV.V_ACCEPTED
    assert idx[("A.foo", VV.proof_sha(":= bad"))].verdict == VV.V_REJECTED
    assert idx[("A.foo", VV.proof_sha(":= sorry"))].verdict == VV.V_REFUSED_TEXT


def test_the_audit_refusal_reaches_the_verdict_file():
    res = VV.verify([(T1, ":= ok but axiomatic")], check=FakeCheck(audit_hit=":= ok but"))
    assert [c.verdict for c in res.checked] == [VV.V_REFUSED_AXIOM]


def test_a_failed_module_is_bisected_until_only_the_poison_candidate_is_unverified():
    chk = FakeCheck()
    cands = [(T1, f":= ok {i}") for i in range(7)] + [(T1, ":= poison")] + [(T2, ":= ok z")]
    res = VV.verify(cands, check=chk)
    v = {c.proof_sha: c.verdict for c in res.checked}
    assert v[VV.proof_sha(":= poison")] == VV.V_UNVERIFIED
    assert all(v[VV.proof_sha(f":= ok {i}")] == VV.V_ACCEPTED for i in range(7))
    assert v[VV.proof_sha(":= ok z")] == VV.V_ACCEPTED
    assert res.log.bisect_calls > 0
    assert len(chk.calls[-1]) == 1 and chk.calls[-1][0]["proof"].startswith(":= poison")


@pytest.mark.parametrize("detail,timeout_verdict,verdict", [
    ("timeout", "unverified", VV.V_UNVERIFIED),     # [S43f]'s reading, the default
    ("timeout", "rejected", VV.V_REJECTED),         # code-tree training, prereg amendment A2
    ("signal_9", "rejected", VV.V_UNVERIFIED),      # an OOM is the harness's, never the candidate's
    ("exit_1", "rejected", VV.V_UNVERIFIED),
])
def test_a_singleton_module_timeout_scores_as_the_ruling_says_and_nothing_else_moves(
        detail, timeout_verdict, verdict):
    chk = FakeCheck(poison_detail=detail)
    cands = [(T1, f":= ok {i}") for i in range(3)] + [(T1, ":= poison")]
    res = VV.verify(cands, check=chk, timeout_verdict=timeout_verdict)
    v = {c.proof_sha: c.verdict for c in res.checked}
    assert v[VV.proof_sha(":= poison")] == verdict
    assert all(v[VV.proof_sha(f":= ok {i}")] == VV.V_ACCEPTED for i in range(3))


def test_the_per_request_timeout_is_rejected_whatever_the_setting_and_a_bad_setting_is_refused():
    for tv in VV.TIMEOUT_VERDICTS:
        assert VV.classify({"status": "timeout", "detail": ""}, timeout_verdict=tv)[0] == VV.V_REJECTED
    assert VV.classify({"status": "module_failed", "detail": "timeout"})[0] == VV.V_UNVERIFIED
    with pytest.raises(VV.VerifyError):
        VV.classify({"status": "exact"}, timeout_verdict="accepted")
    with pytest.raises(VV.VerifyError):
        VV.verify([], check=FakeCheck(), timeout_verdict="accepted")


def test_a_call_that_raises_is_split_by_module_then_halved():
    chk = FakeCheck(raise_on_poison=True)
    cands = [(T1, f":= ok {i}") for i in range(4)] + [(T1, ":= poison")] + [(T2, ":= ok z")]
    res = VV.verify(cands, check=chk)
    v = {(c.target, c.proof_sha): c.verdict for c in res.checked}
    assert v[("B.bar", VV.proof_sha(":= ok z"))] == VV.V_ACCEPTED
    assert v[("A.foo", VV.proof_sha(":= poison"))] == VV.V_UNVERIFIED
    assert all(v[("A.foo", VV.proof_sha(f":= ok {i}"))] == VV.V_ACCEPTED for i in range(4))
    assert res.log.raised > 0


def test_a_module_s_chunks_go_to_separate_calls():
    chk = FakeCheck()
    VV.verify([(T1, f":= ok {i}") for i in range(10)] + [(T2, ":= ok z")], check=chk,
              max_per_module=4, max_requests=100)
    for call in chk.calls:
        assert sum(1 for r in call if r["module"] == "M.A") <= 4
    assert sum(1 for c in chk.calls for r in c if r["module"] == "M.A") == 10


def test_verdict_files_that_disagree_are_conflicts(tmp_path):
    a, b = tmp_path / "a.jsonl", tmp_path / "b.jsonl"
    row = {"target": "A.foo", "proof_sha": "s1", "verdict": "accepted"}
    a.write_text(json.dumps(row) + "\n" + json.dumps({**row, "proof_sha": "s2"}) + "\n")
    b.write_text(json.dumps({**row, "verdict": "rejected"}) + "\n" + json.dumps({**row, "proof_sha": "s2"}) + "\n")
    seen, n, conf = VV.read_verdicts([a, b])
    assert n == 1 and conf[0][:2] == ("A.foo", "s1") and seen[("A.foo", "s2")] == "accepted"
    assert VV.read_verdicts([a, a])[1] == 0


def test_write_verdicts_records_the_pins_and_counts(tmp_path):
    res = VV.verify([(T1, ":= ok"), (T1, ":= bad")], check=FakeCheck())
    p = VV.write_verdicts(tmp_path / "v.jsonl", res, {"scmd_bench_commit": "c", "database_id": "d"})
    meta = json.loads(Path(str(p) + ".meta.json").read_text())
    assert meta["pins"]["database_id"] == "d" and meta["counts"] == {"accepted": 1, "rejected": 1}
    assert meta["accepted_statuses"] == ["alpha", "exact"]
    assert len(p.read_text().splitlines()) == 2


# ══ the pins ═════════════════════════════════════════════════════════════════════════════════════
def _pinned(tmp_path, *, tc="leanprover/lean4:v4.33.1", rev="r1", db="d" * 64, rel_db=None):
    ws = tmp_path / "ws"
    ws.mkdir(parents=True)
    (ws / "lean-toolchain").write_text(tc + "\n")
    (ws / "lake-manifest.json").write_text(json.dumps({"packages": [{"name": "mathlib", "rev": rev}]}))
    spec = tmp_path / "spec.toml"
    spec.write_text(f'[source]\nworkspace = "{ws}"\npackage = "mathlib"\nexpect_rev = "r1"\n'
                    f'expect_toolchain = "leanprover/lean4:v4.33.1"\n')
    rel = tmp_path / "rel"
    rel.mkdir()
    (rel / "MANIFEST.json").write_text(json.dumps({"database_id": db, "source": {
        "toolchain": "leanprover/lean4:v4.33.1", "package_rev": "r1"}}))
    (rel / "RELEASE.json").write_text(json.dumps({"database_id": rel_db or db}))
    bench = tmp_path / "bench"
    bench.mkdir()
    return bench, spec, rel


def test_the_pins_refuse_a_workspace_or_release_the_database_was_not_built_at(tmp_path, monkeypatch):
    import scmd.lean.v5d_oracle as O
    monkeypatch.setattr(O, "scmd_bench_commit", lambda p: "c0ffee")
    bench, spec, rel = _pinned(tmp_path / "ok")
    p = VV.check_pins(bench, spec, rel, expect_database_id="d" * 64)
    assert p.database_id == "d" * 64 and p.mathlib_rev == "r1" and p.scmd_bench_commit == "c0ffee"
    with pytest.raises(VV.VerifyError, match="expected"):
        VV.check_pins(bench, spec, rel, expect_database_id="e" * 64)
    with pytest.raises(VV.VerifyError, match="v4.33.0"):
        VV.check_pins(*_pinned(tmp_path / "tc", tc="leanprover/lean4:v4.33.0"))
    with pytest.raises(VV.VerifyError, match="r2"):
        VV.check_pins(*_pinned(tmp_path / "rev", rev="r2"))
    with pytest.raises(VV.VerifyError, match="disagree"):
        VV.check_pins(*_pinned(tmp_path / "db", rel_db="f" * 64))


def test_the_audit_never_writes_a_bare_constructor_pattern():
    """The audit runs in the declaration's scope, where an `open` can make `some` ambiguous
    (`Finsupp.some`, `WithTop.some`): its pattern is `.some`, resolved by the discriminant's type."""
    cmd = VV.audit_command(PRIV.parts)
    assert "let .some n :=" in cmd
    assert " some " not in cmd.replace(".some", "")
