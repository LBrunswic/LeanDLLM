"""X-094 WP-X2: the scorer, on synthetic verdicts.

Every read the pre-registration names is computed by the project's own pieces (`v5e_score.join`,
`passk.pass_at_k`, `contract.paired` / `cluster_gain`); what is pinned here is the glue: [S43f]'s
per-target `[n, c]` shape, `n/a` (never an estimate) where n <= k, pairing on the targets both sides carry,
the strata cells, complementarity, and R-5's diagnostic classes. Nothing reads /data.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load(name: str, file: str):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / "x094" / file)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


C = _load("x094_contract", "contract.py")
E = _load("x094_export", "export.py")
TJ = _load("x094_to_job", "to_job.py")
S = _load("x094_score", "score.py")


def test_nc_and_the_per_target_line_are_s43f_shaped():
    per = {"a": ["accepted", "rejected", "accepted"], "b": ["decode_error"]}
    nc = S.nc_of(per)
    assert nc == {"a": [3, 2], "b": [1, 0]}
    assert S.per_target_lines(nc, "Hk", ["a", "b", "c"]) == [
        {"target": "a", "Hk": [3, 2]}, {"target": "b", "Hk": [1, 0]}, {"target": "c", "Hk": [0, 0]}]


def test_pass_row_is_codex_with_a_bootstrap_interval_and_na_below_k_plus_one():
    from scmd.eval.passk import pass_at_k
    nc = {"a": [10, 3], "b": [10, 0], "c": [10, 10]}
    row = S.pass_row(nc, ["a", "b", "c"], 1, resamples=500)
    want = (pass_at_k(10, 3, 1) + 0 + 1) / 3
    assert row["pass"] == round(want, 6) and row["ever_solved"] == 2
    assert row["ci95"][0] <= row["pass"] <= row["ci95"][1]
    assert isinstance(S.pass_row(nc, ["a", "b"], 10), str)       # n = k: refused, disclosed
    assert S.pass_row(nc, [], 1) == "n/a: no targets"


def test_paired_reads_only_targets_both_sides_carry_at_k_and_clusters_by_module():
    arm = {"a": [40, 40], "b": [40, 0], "c": [5, 5]}
    ref = {"a": [160, 0], "b": [160, 16], "c": [160, 160]}
    res = S.paired_row(arm, ref, ["a", "b", "c"], 8, resamples=500,
                       module_of={"a": "M1", "b": "M1", "c": "M2"})
    assert res["n_targets"] == 2 and res["n_dropped_n_le_k"] == 1
    assert res["targets_pos"] == 1 and res["targets_neg"] == 1
    assert res["cluster"]["n_clusters"] == 1
    comp = S.complementarity(arm, ref, ["a", "b", "c"])
    assert (comp["arm_only"], comp["ref_only"], comp["both"], comp["union"]) == (1, 1, 1, 3)


def test_strata_cells_and_targets_without_strata_are_counted():
    nc = {t: [10, i % 2 * 10] for i, t in enumerate("abcd")}
    st = {"a": {"gold_len": 3, "D0": True, "NEAR1": True}, "b": {"gold_len": 30, "D0": False, "NEAR1": False},
          "c": {"gold_len": 9, "D0": False, "NEAR1": True}, "d": {}}
    rows = S.strata_rows(nc, st, list("abcd"), 1, resamples=200)
    assert rows["n_without_strata"] == 1
    assert rows["all"]["n_targets"] == 3 and rows["8+"]["n_targets"] == 2
    assert rows["1-7|D0:twin"]["n_targets"] == 1 and rows["16-23"] == "n/a: empty cell"
    dr = S.dated_rows(nc, {"a": "2021-05-01", "b": "2026-09-10", "c": "core"}, list("abc"), 1, "2025-01-01",
                      resamples=200)
    assert dr["before"]["n_targets"] == 1 and dr["after"]["n_targets"] == 1 and dr["n_undated_or_core"] == 1


def test_diagnostics_name_the_drift_citation_and_verbatim_classes():
    draws = [{"target": "a", "draw": 0, "text": ":= rfl", "proof_sha": "s0", "base": None},
             {"target": "a", "draw": 1, "text": ":= foo", "proof_sha": "s1", "base": None},
             {"target": "a", "draw": 2, "text": ":= by simp", "proof_sha": "s2", "base": None},
             {"target": "a", "draw": 3, "text": None, "proof_sha": None, "base": None}]
    per = {"a": ["accepted", "rejected", "refused_citation", "decode_error"]}
    reasons = {("a", "s1", None): "elab_error: unknown identifier 'foo'"}
    ex = [{"reason": "ok", "truncated": False, "tokens_out": 10, "name_match": True}] * 3 + \
         [{"reason": "no_block", "truncated": True, "tokens_out": 30, "name_match": False}]
    d = S.diagnostics(draws, ex, per, reasons, {"a": ":=  rfl"})
    assert d["extraction_rate"] == 0.75 and d["truncation_rate"] == 0.25 and d["mean_tokens_out"] == 15.0
    assert d["n_toolchain_drift"] == 1 and d["toolchain_drift_share_of_failures"] == round(1 / 3, 6)
    assert d["refused_citation_share_of_closed"] == 0.5
    assert d["n_verbatim_gold"] == 1 and d["verbatim_gold_rate_of_accepted"] == 1.0


def test_score_end_to_end_on_a_synthetic_job(tmp_path):
    from scmd.lean.v5e_verify import base_digest
    prompts = tmp_path / "prompts"
    recs = []
    for i, t in enumerate(("T.a", "T.b")):
        r = E.make_record(pop="v6b_ns_euler", pin="v6b", cond="BASE", target=t, c=10 + i, module=f"Euler.M{i}",
                          family="ns_euler", imports=["Euler.M"], preamble="", name=t.split(".")[1],
                          statement=": True", base=[{"real": "triv", "render": ": True", "c": 99, "tier": "gold",
                                                     "handle": 3}],
                          gold_proof=":= trivial", strata={"gold_len": 2 + 20 * i, "D0": True, "NEAR1": False})
        recs.append(r)
    E.write_jsonl(prompts / "v6b_ns_euler" / "BASE.jsonl", recs)
    pins = {"v6b": {"pin": "v6b", "core": [], "load": [20261004, 0], "view_id": "v", "database_id": "d",
                    "release": "/r", "core_sha256": "z"}}
    gens = [{"arm": "Hk", "prompt_id": r["prompt_id"], "draw": j,
             "reply": f"```lean\ntheorem {r['name']} : True := {'trivial' if j % 2 == 0 else 'foo'}\n```",
             "tokens_out": 5, "truncated": False} for r in recs for j in range(10)]
    draws, ext, _ = TJ.plan_jobs(TJ.index_prompts(recs), gens, pins=pins)
    k = ("Hk", "v6b_ns_euler", "BASE")
    man = TJ.job_manifest(*k, draws[k], ext[k], pin=pins["v6b"], inputs={"prompts": str(prompts)})
    job = tmp_path / "jobs" / "Hk" / "v6b_ns_euler" / "BASE"
    TJ.write_job(job, draws[k], ext[k], manifest=man)
    vf = tmp_path / "v.jsonl"
    with open(vf, "w") as fh:
        for d in draws[k]:
            ok = d["text"].endswith("trivial")
            fh.write(json.dumps({"target": d["target"], "proof_sha": d["proof_sha"],
                                 "base": base_digest(d["c"], [99], []),
                                 "verdict": "accepted" if ok else "rejected",
                                 "reason": "alpha" if ok else "elab_error: unknown identifier 'foo'"}) + "\n")
    res = S.score(job, [vf], refs=[f"scmd=" + str(_ref(tmp_path)) + ":none.seed1.e100"], ks=[1, 8])
    assert res["verdict_counts"] == {"accepted": 10, "rejected": 10}
    assert res["pass"]["all"]["1"]["pass"] == 0.5 and "cluster" in res["pass"]["all"]["1"]
    assert res["per_target"] == [{"target": "T.a", "Hk": [10, 5]}, {"target": "T.b", "Hk": [10, 5]}]
    assert res["paired"]["scmd"]["all"]["8"]["n_targets"] == 2
    assert res["diagnostics"]["n_toolchain_drift"] == 10
    assert res["diagnostics"]["verbatim_gold_rate_of_accepted"] == 1.0


def _ref(tmp_path: Path) -> Path:
    p = tmp_path / "ref.jsonl"
    p.write_text("\n".join(json.dumps({"target": t, "none.seed1.e100": [160, n]})
                           for t, n in (("T.a", 0), ("T.b", 80))) + "\n")
    return p


def test_read_ref_refuses_a_missing_column(tmp_path):
    with pytest.raises(S.ScoreError):
        S.read_ref(f"x={_ref(tmp_path)}:nope")


def test_a_deterministic_arm_reads_solved_any_never_pass_at_k():
    nc = {"a": [1, 1], "b": [1, 0], "c": [1, 0], "d": [1, 1]}
    assert isinstance(S.pass_row(nc, list(nc), 1), str)
    row = S.solved_any_row(nc, list(nc), resamples=300, module_of={"a": "M", "b": "M", "c": "N", "d": "N"})
    assert row["solved_any"] == 0.5 and row["draws_per_target"] == {1: 4} and row["cluster"]["n_clusters"] == 2
