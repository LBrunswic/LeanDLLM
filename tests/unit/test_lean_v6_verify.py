"""The v5e verifier on a corpus v6a release (V6 generation WP-D): every `expect_revs` pin checked, the
per-family memory policy's up-front refusal, the oracle-side axiom audit on Init/Std, one family per
rowcheck call, and the dense-name rewrite hook. No Lean: the oracle is faked as in
`test_lean_v5e_verify.py`."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from scmd.lean import v5e_verify as VV

T_MATH = VV.Target("Nat.foo", 1, "Mathlib.Data.Nat.Basic", (("s", "Nat"), ("s", "foo")))
T_INIT = VV.Target("Nat.bar", 2, "Init.Data.Nat.Basic", (("s", "Nat"), ("s", "bar")))
T_STD = VV.Target("Std.baz", 3, "Std.Data.HashMap.Basic", (("s", "Std"), ("s", "baz")))
T_P2M = VV.Target("P2M.thm", 4, "P2M.Sol.S_Heavy_theorem", (("s", "P2M"), ("s", "thm")))
T_DEF = VV.Target("Def.x", 5, "Definitions.Def_Thing", (("s", "Def"), ("s", "x")))
T_NS = VV.Target("Euler.e", 6, "Euler.EulerProof", (("s", "Euler"), ("s", "e")))


class FakeOracle:
    """Answers every request `alpha`; records the calls; with `axioms` answers them under `audit`."""

    def __init__(self, axioms=None, status="alpha"):
        self.calls: list[list[dict]] = []
        self.axioms = axioms
        self.status = status

    def __call__(self, reqs):
        self.calls.append(list(reqs))
        out = []
        for r in reqs:
            o = {"id": r["id"], "module": r["module"], "status": self.status, "detail": ""}
            if r.get("audit") and self.axioms is not None:
                o["axioms"] = list(self.axioms)
            out.append(o)
        return out, {"n_requests": len(reqs), "n_modules": len({r["module"] for r in reqs}),
                     "scmd_bench_commit": "c", "spec": "s"}


# ══ families and the memory policy ═══════════════════════════════════════════════════════════════
@pytest.mark.parametrize("module,family", [
    ("Mathlib.Data.Nat.Basic", "mathlib"), ("Init.Prelude", "init"), ("Std.Do.Triple", "std"),
    ("NavierStokes", "ns_euler"), ("NavierStokes.OutgoingEntranceCone", "ns_euler"),
    ("Euler", "ns_euler"), ("Euler.EulerProof", "ns_euler"), ("P2M.Sol.S_x", "p2m"),
    ("Definitions.Def_x", "p2m"), ("Theorems.Thm_x", "p2m"), ("Lean.Elab.Command", "other"),
])
def test_every_v6a_module_prefix_has_its_family(module, family):
    assert VV.family_of_module(module) == family


def test_the_policy_bounds_the_family_table_by_the_run_s_maxima_and_refuses_p2m_by_default():
    m = VV.MemoryPolicy()                              # the [S43f] defaults 8/16/24
    assert m.caps_for("mathlib") == (8, 16, 24) and m.caps_for("init") == (4, 8, 16)
    assert m.caps_for("p2m") == (8, 16, 24)             # the table's 24/64/64, bounded
    assert m.too_heavy(T_MATH.module) is None and m.too_heavy(T_NS.module) is None
    why = m.too_heavy(T_P2M.module)
    assert why and T_P2M.module in why and "64" in why
    assert m.too_heavy(T_DEF.module)                    # Definitions reach 62 GB too
    assert m.as_dict()["refused_families"] == ["p2m"]
    # the brief's discipline on a shared box: 6/12/16 still carries mathlib and NS/Euler
    tight = VV.MemoryPolicy(6, 12, 16)
    assert tight.caps_for("ns_euler") == (6, 12, 16) and tight.too_heavy(T_NS.module) is None
    # a free box can give P2M its own regime, and then nothing is refused
    free = VV.MemoryPolicy(24, 64, 64)
    assert free.too_heavy(T_P2M.module) is None and free.caps_for("p2m") == (24, 64, 64)
    assert free.caps_for("init") == (4, 8, 16)          # a family never gets more than its table


def test_p2m_needs_and_is_capped_at_64_gb_the_measured_62_1_ceiling_rounded_to_r4_s_figure():
    """R22 / WP-M V11-03 option B (2026-10-25): the P2M family's NEED and its heavy CAP are both 64 GB.
    The v6a elab measured a per-module maxrss ceiling of 62.1 GB, twenty modules were OOM-killed at
    the spec's 60 GB cap, and R4 ruled 64 GB for the same heavy modules in the tree dump. A need of
    60 GB was the cap, not the need: a run at `--heavy-cap-gb 60` admitted the modules the elab saw
    die at 60, to be bisected into `unverified` at Lean-hours of cost. It is refused up front now."""
    assert VV.FAMILY_NEED_GB["p2m"] == 64.0 and VV.FAMILY_CAPS["p2m"] == (24, 64, 64)
    # every other family is its measured maximum rounded up, unchanged
    assert {f: VV.FAMILY_NEED_GB[f] for f in ("mathlib", "init", "std", "ns_euler")} == {
        "mathlib": 2.0, "init": 1.2, "std": 1.2, "ns_euler": 7.2}
    at60 = VV.MemoryPolicy(24, 60, 64)
    for t in (T_P2M, T_DEF):
        why = at60.too_heavy(t.module)
        assert why and t.module in why and "64 GB" in why and "--heavy-cap-gb 60" in why
    assert VV.MemoryPolicy(24, 64, 64).too_heavy(T_P2M.module) is None



def test_a_heavy_cap_above_the_slice_cap_is_refused_at_construction():
    """WP-M V11-02 (filed): `too_heavy` compared the family's need with the HEAVY cap only, so
    `--heavy-cap-gb 64` alone (slice at its default 24) lifted the P2M refusal and handed scmd-bench
    caps {24, 64, 24} — 64 GB workers inside a 24 GB slice, killed by the slice, bisected and recorded
    `unverified` at Lean-hours of cost, the very thing the up-front refusal exists to avoid. scmd-bench
    checks slice >= heavy only for a spec file's elab caps, not for rowcheck's overrides. Refused here,
    where the run's maxima are fixed; equal caps are a legal regime (P2M's own 64/64)."""
    with pytest.raises(VV.VerifyError, match="--heavy-cap-gb 64.*--slice-cap-gb 24"):
        VV.MemoryPolicy(cap_gb=24, heavy_cap_gb=64, slice_cap_gb=24)
    assert VV.MemoryPolicy(cap_gb=24, heavy_cap_gb=64, slice_cap_gb=64).too_heavy(T_P2M.module) is None
    assert VV.MemoryPolicy(cap_gb=8, heavy_cap_gb=24, slice_cap_gb=24).caps_for("mathlib") == (8, 16, 24)


def test_a_p2m_candidate_is_refused_up_front_as_module_too_heavy_and_never_reaches_the_oracle():
    o = FakeOracle()
    res = VV.verify([(T_P2M, ":= rfl"), (T_MATH, ":= rfl")], check=o, memory=VV.MemoryPolicy())
    idx = res.index()
    heavy = idx[(T_P2M.key, VV.proof_sha(":= rfl"))]
    assert heavy.verdict == VV.V_MODULE_TOO_HEAVY and T_P2M.module in heavy.reason
    assert heavy.verdict != VV.V_UNVERIFIED and heavy.status is None      # never bisected, never sent
    assert idx[(T_MATH.key, VV.proof_sha(":= rfl"))].verdict == VV.V_ACCEPTED
    assert all(r["module"] != T_P2M.module for call in o.calls for r in call)
    assert res.counts() == {"accepted": 1, "module_too_heavy": 1}
    # with the heavy cap the family needs, the same candidate is checked
    o2 = FakeOracle()
    res2 = VV.verify([(T_P2M, ":= rfl")], check=o2, memory=VV.MemoryPolicy(24, 64, 64))
    assert res2.counts() == {"accepted": 1} and len(o2.calls) == 1


def test_each_rowcheck_call_holds_one_family_and_the_bound_oracle_gives_it_that_family_s_caps(monkeypatch):
    o = FakeOracle()
    VV.verify([(T_MATH, ":= a"), (T_INIT, ":= b"), (T_STD, ":= c"), (T_NS, ":= d")], check=o,
              memory=VV.MemoryPolicy())
    fams = [sorted({VV.family_of_module(r["module"]) for r in call}) for call in o.calls]
    assert all(len(f) == 1 for f in fams) and sorted(f[0] for f in fams) == ["init", "mathlib", "ns_euler", "std"]
    seen = []

    def fake_rowcheck(reqs, **kw):
        seen.append((VV.family_of_module(reqs[0]["module"]), kw["cap_gb"], kw["heavy_cap_gb"], kw["slice_cap_gb"]))
        return ([{"id": r["id"], "module": r["module"], "status": "alpha"} for r in reqs],
                {"scmd_bench_commit": "c0ffee"})
    import scmd.lean.v5d_oracle as O
    monkeypatch.setattr(O, "rowcheck", fake_rowcheck)
    pins = VV.OraclePins("b", "c0ffee", "s", "sha", "ws", "tc", "rev", "rel", "db")
    check = VV.bound_rowcheck(pins, memory=VV.MemoryPolicy(6, 12, 16))
    check([{"id": 0, "module": T_INIT.module}])
    check([{"id": 0, "module": T_MATH.module}])
    assert seen == [("init", 4, 8, 16), ("mathlib", 6, 12, 16)]


# ══ the axiom audit on Init/Std ══════════════════════════════════════════════════════════════════
def test_auto_picks_the_oracle_audit_for_init_and_std_and_the_command_audit_elsewhere():
    assert VV.audit_mode_for("init") == "oracle" and VV.audit_mode_for("std") == "oracle"
    assert VV.audit_mode_for("mathlib") == "command" and VV.audit_mode_for("ns_euler") == "command"
    assert VV.audit_mode_for("init", "command") == "command"
    with pytest.raises(VV.VerifyError):
        VV.audit_mode_for("init", "nope")


def test_an_oracle_audit_request_carries_the_flag_and_no_eval_and_a_command_request_is_unchanged():
    r = VV.build_request(0, T_INIT, ":= rfl", audit_mode="oracle")
    assert r["audit"] is True and VV.AUDIT_TAG not in r["proof"] and r["proof"] == ":= rfl"
    c = VV.build_request(0, T_INIT, ":= rfl", audit_mode="command")
    assert "audit" not in c and VV.AUDIT_TAG in c["proof"] and "CommandElabM" in c["proof"]
    assert VV.build_request(0, T_INIT, ":= rfl") == c                   # the default is the [S43f] path
    assert "audit" not in VV.build_request(0, T_INIT, ":= rfl", audit=False, audit_mode="oracle")


def test_under_the_oracle_audit_the_axioms_are_read_off_the_result():
    std = {"status": "alpha", "axioms": ["propext", "Classical.choice", "Quot.sound"]}
    assert VV.classify(std, audit_mode="oracle") == (VV.V_ACCEPTED, "alpha")
    bad = {"status": "alpha", "axioms": ["propext", "sorryAx"]}
    v, why = VV.classify(bad, audit_mode="oracle")
    assert v == VV.V_REFUSED_AXIOM and "sorryAx" in why and why.startswith(VV.AUDIT_TAG)
    v, why = VV.classify({"status": "exact", "axioms": ["Lean.ofReduceBool"]}, audit_mode="oracle")
    assert v == VV.V_REFUSED_AXIOM
    # an oracle without the feature answers no `axioms`: never credited
    v, why = VV.classify({"status": "alpha"}, audit_mode="oracle")
    assert v == VV.V_UNVERIFIED and "axioms" in why
    # a rejection is a rejection whatever the axioms say; the command path reads no axioms
    assert VV.classify({"status": "mismatch", "axioms": []}, audit_mode="oracle")[0] == VV.V_REJECTED
    assert VV.classify({"status": "alpha"}, audit_mode="command") == (VV.V_ACCEPTED, "alpha")


def test_verify_under_auto_sends_init_and_std_to_the_oracle_audit_and_mathlib_to_the_command_audit():
    o = FakeOracle(axioms=["propext"])
    res = VV.verify([(T_MATH, ":= a"), (T_INIT, ":= b"), (T_STD, ":= c")], check=o,
                    memory=VV.MemoryPolicy(), audit_mode="auto")
    assert res.counts() == {"accepted": 3}
    by_mod = {r["module"]: r for call in o.calls for r in call}
    assert by_mod[T_INIT.module].get("audit") is True and by_mod[T_STD.module].get("audit") is True
    assert "audit" not in by_mod[T_MATH.module] and VV.AUDIT_TAG in by_mod[T_MATH.module]["proof"]
    # the oracle without the feature: Init/Std unverified, mathlib untouched
    res2 = VV.verify([(T_MATH, ":= a"), (T_INIT, ":= b")], check=FakeOracle(axioms=None),
                     memory=VV.MemoryPolicy(), audit_mode="auto")
    assert res2.counts() == {"accepted": 1, "unverified": 1}
    res3 = VV.verify([(T_INIT, ":= b")], check=FakeOracle(axioms=["propext", "sorryAx"]), audit_mode="auto")
    assert res3.counts() == {"refused_axiom": 1}


# ══ the dense-name rewrite hook ══════════════════════════════════════════════════════════════════
def test_a_rewrite_is_applied_before_the_guard_and_the_request_and_the_verdict_keeps_the_drawn_text():
    o = FakeOracle()

    def rewrite(cands):
        return [(t.replace("x₁", "x₂"), {"kind": "derived", "n_subst": t.count("x₁"), "n_fresh": 0})
                for _tg, t in cands]
    res = VV.verify([(T_NS, ":= x₁"), (T_NS, ":= x₁"), (T_MATH, ":= rfl")], check=o, rewrite=rewrite)
    sent = {r["module"]: r["proof"] for call in o.calls for r in call}
    assert sent[T_NS.module].startswith(":= x₂")
    c = res.index()[(T_NS.key, VV.proof_sha(":= x₁"))]                  # keyed by the text AS DRAWN
    assert c.rewrite == {"kind": "derived", "n_subst": 1, "n_fresh": 0} and c.verdict == VV.V_ACCEPTED
    assert c.as_dict()["rewrite"]["n_subst"] == 1
    assert res.index()[(T_MATH.key, VV.proof_sha(":= rfl"))].rewrite == {"kind": "derived", "n_subst": 0, "n_fresh": 0}
    assert res.n_unique == 2
    with pytest.raises(VV.VerifyError, match="rewrite answered"):
        VV.verify([(T_NS, ":= x₁")], check=o, rewrite=lambda cands: [])


def test_the_rewrite_summary_counts_kinds_and_changed_texts():
    from scmd.lean import v5e_dense as VD
    s = VD.summarize([{"kind": "derived", "n_subst": 3, "n_fresh": 1}, {"kind": "identity", "n_subst": 0},
                      None, {"kind": "mismatch", "n_subst": 0}])
    assert s == {"n": 3, "kinds": {"derived": 1, "identity": 1, "mismatch": 1}, "n_text_changed": 1,
                 "n_subst": 3, "n_fresh": 1}


def test_the_dense_inversion_runs_in_the_scmd_bench_checkout_and_is_refused_without_it(tmp_path):
    from scmd.lean import v5e_dense as VD
    with pytest.raises(VV.VerifyError, match="dense_invert"):
        VD.invert_candidates([(T_NS, ":= x₁")], scmd_bench=tmp_path, release=tmp_path)
    assert VD.invert_candidates([], scmd_bench=tmp_path, release=tmp_path) == []


# ══ the pins: every expect_revs entry ════════════════════════════════════════════════════════════
def _v6_pinned(tmp_path, *, spec_revs=None, built=None, ws_revs=None, githash="g1"):
    ws = tmp_path / "ws"
    ws.mkdir(parents=True)
    (ws / "lean-toolchain").write_text("leanprover/lean4:v4.34.0\n")
    ws_revs = ws_revs if ws_revs is not None else {"mathlib": "m1", "flt_e2e": "f1", "NavierStokesAndEuler": "n1"}
    (ws / "lake-manifest.json").write_text(json.dumps({"packages": [{"name": k, "rev": v} for k, v in ws_revs.items()]}))
    spec_revs = spec_revs if spec_revs is not None else {"mathlib": "m1", "flt_e2e": "f1",
                                                          "NavierStokesAndEuler": "n1", "lean4": "g1"}
    spec = tmp_path / "spec.toml"
    revs = ", ".join(f'{k} = "{v}"' for k, v in spec_revs.items())
    spec.write_text(f'[source]\nworkspace = "{ws}"\npackage = "v6a"\nexpect_toolchain = "leanprover/lean4:v4.34.0"\n'
                    f'expect_revs = {{ {revs} }}\n')
    built = built if built is not None else {"mathlib": "m1", "flt_e2e": "f1", "NavierStokesAndEuler": "n1",
                                             "lean4": "g1", "v6a": None}
    rel = tmp_path / "rel"
    rel.mkdir()
    (rel / "MANIFEST.json").write_text(json.dumps({"database_id": "d" * 64, "source": {
        "toolchain": "leanprover/lean4:v4.34.0", "package_rev": None, "packages": built, "githash": githash}}))
    (rel / "RELEASE.json").write_text(json.dumps({"database_id": "d" * 64}))
    bench = tmp_path / "bench"
    bench.mkdir()
    return bench, spec, rel


def test_a_multi_package_spec_has_every_expect_rev_checked_against_workspace_and_release(tmp_path, monkeypatch):
    import scmd.lean.v5d_oracle as O
    monkeypatch.setattr(O, "scmd_bench_commit", lambda p: "c0ffee")
    p = VV.check_pins(*_v6_pinned(tmp_path / "ok"))
    assert dict(p.package_revs) == {"mathlib": "m1", "flt_e2e": "f1", "NavierStokesAndEuler": "n1", "lean4": "g1"}
    assert p.mathlib_rev == "m1" and p.as_dict()["package_revs"]["lean4"] == "g1"
    # a dependency the workspace has at another rev
    with pytest.raises(VV.VerifyError, match="flt_e2e at f2"):
        VV.check_pins(*_v6_pinned(tmp_path / "ws", ws_revs={"mathlib": "m1", "flt_e2e": "f2", "NavierStokesAndEuler": "n1"}))
    # the toolchain's own library: its githash is the pin
    with pytest.raises(VV.VerifyError, match="lean4 at g2"):
        VV.check_pins(*_v6_pinned(tmp_path / "gh", githash="g2"))
    # the release was built with another rev than the spec pins
    with pytest.raises(VV.VerifyError, match="built with NavierStokesAndEuler at n9"):
        VV.check_pins(*_v6_pinned(tmp_path / "built", built={"mathlib": "m1", "flt_e2e": "f1",
                                                              "NavierStokesAndEuler": "n9", "lean4": "g1"}))
    # a package the release records and the spec does not pin
    with pytest.raises(VV.VerifyError, match="does not pin"):
        VV.check_pins(*_v6_pinned(tmp_path / "unpinned", spec_revs={"mathlib": "m1", "flt_e2e": "f1",
                                                                    "NavierStokesAndEuler": "n1"}))


# ══ the CLI pass end to end, no Lean ═════════════════════════════════════════════════════════════
def test_cmd_v5e_verify_runs_end_to_end_on_a_fake_oracle_and_writes_the_v6_meta(tmp_path, monkeypatch):
    """The whole subcommand (draw file -> targets -> verify -> verdict file + meta): a NameError in
    the meta block after a 12-minute Lean pass lost that pass once (2026-10-19), so the pass is
    exercised to the files it writes."""
    import argparse

    from scmd.eval import v5e_cli as C

    class Layer:
        database_id = "d" * 64

        def module_of(self, c):
            return {1: T_MATH.module, 2: T_INIT.module, 4: T_P2M.module}[c]

        def parts(self, c):
            return {1: T_MATH.parts, 2: T_INIT.parts, 4: T_P2M.parts}[c]
    pins = VV.OraclePins("b", "c0ffee", "s", "sha", "ws", "tc", "rev", "rel", "d" * 64)
    oracle = FakeOracle(axioms=["propext"])
    monkeypatch.setattr(C, "_oracle", lambda args: (pins, oracle))
    monkeypatch.setattr(C, "_layer", lambda release, db: Layer())
    draws = tmp_path / "draws"
    draws.mkdir()
    (draws / "draws.jsonl").write_text("".join(json.dumps(d) + "\n" for d in [
        {"target": T_MATH.key, "c": 1, "text": ":= rfl"}, {"target": T_INIT.key, "c": 2, "text": ":= rfl"},
        {"target": T_P2M.key, "c": 4, "text": ":= rfl"}, {"target": T_MATH.key, "c": 1, "text": None}]))
    out = tmp_path / "v.jsonl"
    args = argparse.Namespace(release="rel", scmd_bench="b", spec="s", database_id="", jobs=2, cap_gb=6,
                              heavy_cap_gb=12, slice_cap_gb=16, reserve_gb=8, python="", draws=[str(draws)],
                              out=str(out), no_audit=False, no_guard=False, timeout_verdict="unverified",
                              max_requests=20000, max_per_module=256, audit_mode="auto",
                              dense_names="reject", no_served_check=False)
    assert C.cmd_v5e_verify(args) == 0
    meta = json.loads(Path(str(out) + ".meta.json").read_text())
    assert meta["counts"] == {"accepted": 2, "module_too_heavy": 1}
    assert meta["families"] == {"init": 1, "mathlib": 1, "p2m": 1} and meta["audit_mode"] == "auto"
    assert meta["dense_names"] == "reject" and meta["rewrite"] == {"n": 0, "kinds": {}, "n_text_changed": 0,
                                                                   "n_subst": 0, "n_fresh": 0}
    assert meta["memory"]["refused_families"] == ["p2m"] and meta["n_decode_errors"] == 1
    assert len(out.read_text().splitlines()) == 3


# ══ R1 (maintainer, 2026-10-20): the --dense-names default follows the release ══════════════════
def _release(d: Path, *, fmt: str = "scmdb/5", features=("binder_links", "locals_dense", "text_layer")) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    (d / "MANIFEST.json").write_text(json.dumps({"format": fmt, "features": list(features),
                                                 "database_id": "d" * 64}))
    return d


def test_the_dense_names_default_is_derive_on_a_v6a_release_and_reject_otherwise(tmp_path):
    from scmd.lean import v5e_dense as VD
    assert VD.default_mode(_release(tmp_path / "v6a")) == "derive"
    # a v5e release: scmdb/5 without locals_dense (its served names ARE the kernel's)
    assert VD.default_mode(_release(tmp_path / "v5e", features=("text_layer", "eqns"))) == "reject"
    # the feature on another format is not a v6a
    assert VD.default_mode(_release(tmp_path / "v4", fmt="scmdb/4")) == "reject"
    with pytest.raises(VV.VerifyError, match="no default without the release's manifest"):
        VD.default_mode(tmp_path / "missing")
    pol = VD.resolve_mode(None, tmp_path / "v6a")
    assert pol == {"effective": "derive", "given": None, "release_default": "derive"}
    # an explicit flag wins and the manifest is not consulted (a missing one is fine)
    assert VD.resolve_mode("reject", tmp_path / "missing") == {"effective": "reject", "given": "reject",
                                                              "release_default": None}
    with pytest.raises(VV.VerifyError, match="one of"):
        VD.resolve_mode("print", tmp_path / "v6a")


def test_the_cli_parser_leaves_the_flag_unset_so_the_release_decides():
    import argparse

    from scmd.eval import v5e_cli as C
    p = argparse.ArgumentParser()
    sub = p.add_subparsers()
    C.register(sub)
    ns = sub.choices["v5e-verify"].parse_args(["--draws", "x", "--out", "y", "--release", "r",
                                               "--scmd-bench", "b", "--spec", "s"])
    assert ns.dense_names is None


@pytest.mark.parametrize("release_kind,given,effective,rewritten", [
    ("v6a", None, "derive", True), ("v5e", None, "reject", False), ("v6a", "reject", "reject", False)])
def test_cmd_v5e_verify_applies_and_records_the_effective_dense_policy(tmp_path, monkeypatch, release_kind,
                                                                      given, effective, rewritten):
    import argparse

    from scmd.eval import v5e_cli as C
    from scmd.lean import v5e_dense as VD

    class Layer:
        database_id = "d" * 64

        def module_of(self, c):
            return T_MATH.module

        def parts(self, c):
            return T_MATH.parts
    release = _release(tmp_path / release_kind,
                       features=("binder_links", "locals_dense") if release_kind == "v6a" else ("text_layer",))
    pins = VV.OraclePins("b", "c0ffee", "s", "sha", "ws", "tc", "rev", str(release), "d" * 64)
    monkeypatch.setattr(C, "_oracle", lambda args: (pins, FakeOracle(axioms=["propext"])))
    monkeypatch.setattr(C, "_layer", lambda rel, db: Layer())
    seen = []

    def fake_invert(cands, **kw):
        seen.append(len(cands))
        return [(text, {"kind": "inverted", "n_subst": 1, "n_fresh": 0}) for _t, text in cands]
    monkeypatch.setattr(VD, "invert_candidates", fake_invert)
    draws = tmp_path / f"draws-{release_kind}-{given}"
    draws.mkdir()
    (draws / "draws.jsonl").write_text(json.dumps({"target": T_MATH.key, "c": 1, "text": ":= rfl"}) + "\n")
    out = tmp_path / f"v-{release_kind}-{given}.jsonl"
    args = argparse.Namespace(release=str(release), scmd_bench="b", spec="s", database_id="", jobs=1, cap_gb=6,
                              heavy_cap_gb=12, slice_cap_gb=16, reserve_gb=8, python="", draws=[str(draws)],
                              out=str(out), no_audit=False, no_guard=False, timeout_verdict="unverified",
                              max_requests=20000, max_per_module=256, audit_mode="auto",
                              dense_names=given, no_served_check=False)
    assert C.cmd_v5e_verify(args) == 0
    meta = json.loads(Path(str(out) + ".meta.json").read_text())
    assert meta["dense_names"] == effective
    assert meta["dense_names_policy"]["effective"] == effective
    assert meta["dense_names_policy"]["given"] == given
    assert bool(seen) is rewritten
    assert meta["rewrite"]["n"] == (1 if rewritten else 0)
