"""X-094 WP-X2: generations -> `v5e-verify` draw jobs.

The job must be what `v5e-verify` reads with no re-assembly: the record shape `v5e_draw.draw_target`
writes, under BASE the BASE fields `v5e_draw.base_fields` writes (the digest is the verifier's own), the
manifest's `core` and load. An extraction failure is a counted failure that never reaches Lean; a shared
prompt is written into every job it serves; a generation addressing no prompt refuses. Nothing reads /data.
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
G = _load("x094_goldpath", "goldpath.py")

BASE = [{"real": "Nat.add_zero", "render": "(x₀ : ℕ) : x₀ + 0 = x₀", "c": 11, "tier": "gold", "handle": 17},
        {"real": "Nat.zero_add", "render": "(x₀ : ℕ) : 0 + x₀ = x₀", "c": 12, "tier": "distractor", "handle": 3}]
PINS = {"v5e": {"pin": "v5e", "core": [], "load": [20261004, 0], "view_id": "v5", "database_id": "d5",
                "release": "/r5", "core_sha256": "x"},
        "v6b": {"pin": "v6b", "core": [5, None, 6], "load": [20261004, 0], "view_id": "v6", "database_id": "d6",
                "release": "/r6", "core_sha256": "y"}}


def _rec(cond="OPEN", pop="v5e_test1000", pin="v5e", c=7, statement="(x₀ : ℕ) : x₀ + 0 = x₀"):
    return E.make_record(pop=pop, pin=pin, cond=cond, target="Foo.bar", c=c, module="Mathlib.X",
                         family="mathlib", imports=["Mathlib.X"], preamble="namespace Foo", name="bar",
                         statement=statement, base=BASE, gold_proof=":= Nat.add_zero x₀", strata={})


def _gen(rec, reply, draw=0, arm="m"):
    return {"arm": arm, "prompt_id": rec["prompt_id"], "draw": draw, "reply": reply, "tokens_out": 12,
            "truncated": False, "stop_reason": "end", "model_served": "m@sha", "wall_s": 1.0, "meta": {}}


def test_an_open_draw_is_the_flat_record_shape_with_no_base():
    r = _rec()
    d, e = TJ.draw_record(r, _gen(r, "```lean\ntheorem bar (x₀ : ℕ) : x₀ + 0 = x₀ := by simp\n```"),
                          core=[], load=[20261004, 0])
    assert {k: d[k] for k in ("target", "c", "draw", "text", "decode_error")} == \
        {"target": "Foo.bar", "c": 7, "draw": 0, "text": ":= by simp", "decode_error": None}
    assert d["proof_sha"] == TJ.proof_sha(":= by simp") and len(d["proof_sha"]) == 32
    assert "slot_consts" not in d
    assert (e["reason"], e["name_match"], e["tokens_out"]) == ("ok", True, 12)


def test_a_base_draw_carries_the_verifiers_base_fields():
    from scmd.lean.v5e_verify import base_digest
    r = _rec("BASE", pop="v6b_mathlib", pin="v6b")
    d, _ = TJ.draw_record(r, _gen(r, "```lean\ntheorem bar : x := Nat.add_zero x₀\n```"),
                          core=PINS["v6b"]["core"], load=[20261004, 0])
    assert d["slot_consts"] == [11, 12] and d["core_consts"] == {} and d["load"] == [20261004, 0]
    assert d["base"] == base_digest(7, [11, 12], [5, None, 6])


def test_an_anon_draw_is_back_translated_atom_by_atom():
    r = _rec("ANON")
    d, e = TJ.draw_record(r, _gen(r, "```lean\ntheorem bar : x := by\n  rw [η₁₇]\n  exact η₃.symm\n```"),
                          core=[], load=[20261004, 0])
    assert d["text"] == ":= by\n  rw [Nat.add_zero]\n  exact Nat.zero_add.symm"
    assert e["n_replaced"] == 2 and e["withheld"] == []


def test_an_extraction_failure_is_a_counted_failure_that_never_reaches_lean():
    r = _rec()
    d, e = TJ.draw_record(r, _gen(r, "I cannot prove this."), core=[], load=[0, 0])
    assert d["text"] is None and d["proof_sha"] is None and d["decode_error"] == "extract:no_block"
    assert e["reason"] == "no_block"


def test_a_shared_prompt_is_written_into_every_job_it_serves_and_strays_refuse():
    a = _rec()
    b = _rec(pop="v6b_mathlib", pin="v6b", c=9)
    assert a["prompt_id"] == b["prompt_id"]
    prompts = TJ.index_prompts([a, b])
    draws, ext, n = TJ.plan_jobs(prompts, [_gen(a, "```lean\ntheorem bar : x := rfl\n```", d)
                                           for d in range(3)], pins=PINS)
    assert sorted(draws) == [("m", "v5e_test1000", "OPEN"), ("m", "v6b_mathlib", "OPEN")]
    assert [x["c"] for x in draws[("m", "v6b_mathlib", "OPEN")]] == [9, 9, 9]
    assert n == {"generations": 3, "draw_records": 6}
    with pytest.raises(TJ.JobError):
        TJ.plan_jobs(prompts, [dict(_gen(a, "x"), prompt_id="nope")], pins=PINS)
    with pytest.raises(TJ.JobError):
        TJ.plan_jobs(prompts, [_gen(a, "x"), _gen(a, "y")], pins=PINS)
    with pytest.raises(TJ.JobError):
        TJ.plan_jobs(prompts, [_gen(a, "x")], pins=PINS, arm="other")


def test_write_job_is_write_once_and_its_manifest_is_what_the_verifier_reads(tmp_path):
    r = _rec("BASE")
    prompts = TJ.index_prompts([r])
    draws, ext, _ = TJ.plan_jobs(prompts, [_gen(r, "```lean\ntheorem bar : x := rfl\n```", 1),
                                           _gen(r, "nothing", 0)], pins=PINS)
    k = ("m", "v5e_test1000", "BASE")
    man = TJ.job_manifest(*k, draws[k], ext[k], pin=PINS["v5e"], inputs={})
    out = tmp_path / "job"
    TJ.write_job(out, draws[k], ext[k], manifest=man)
    got = [json.loads(x) for x in (out / "draws.jsonl").read_text().splitlines()]
    assert [g["draw"] for g in got] == [0, 1] and got[0]["decode_error"] == "extract:no_block"
    m = json.loads((out / "manifest.json").read_text())
    assert m["core"] == [] and m["draw"]["load_seed"] == 20261004 and m["x094"]["citations"] == "on"
    assert m["decode_errors"] == 1 and m["extraction"] == {"no_block": 1, "ok": 1}
    assert (out / "draws.jsonl.sha256").is_file() and (out / "extract.jsonl").is_file()
    with pytest.raises(TJ.JobError):
        TJ.write_job(out, draws[k], ext[k], manifest=man)


def test_the_gold_path_reply_extracts_back_to_the_gold_in_every_value_form():
    for gold in (":= Nat.add_zero x₀", "| 0 => rfl\n  | x₁ + 1 => rfl", "where\n  mp := id"):
        r = dict(_rec(), gold_proof=gold)
        r["prompt_id"] = C.prompt_id(r)
        e = C.extract_proof(G.gold_reply(r), r["name"])
        assert (e.reason, e.text, e.name_match) == ("ok", gold, True)
    gens = G.synthesize([_rec(), _rec(pop="v6b_mathlib", pin="v6b", c=9)])
    assert len(gens) == 1 and gens[0]["arm"] == "gold" and gens[0]["draw"] == 0


def test_anon_gold_renames_plain_identifier_uses_of_slots_and_round_trips():
    gold = ":= by\n  refine Completion.induction_on x₂ ?_\n  exact h₀.trans (@continuous_const _ _)\n  simp [_root_.coe_zero]"
    occs = [{"const": 1, "s": gold.index("Completion"), "e": gold.index(" x₂"), "okind": "term"},
            {"const": 2, "s": gold.index("trans"), "e": gold.index("trans") + 5, "okind": "field_notation"},
            {"const": 3, "s": gold.index("@cont"), "e": gold.index(" _ _"), "okind": "term"},
            {"const": 4, "s": gold.index("_root_"), "e": gold.index("]"), "okind": "term"},
            {"const": 9, "s": 0, "e": 2, "okind": "term"}]
    eta = {1: "η₁", 2: "η₂", 3: "η₃", 4: "η₄"}
    full = {1: "UniformSpace.Completion.induction_on", 2: "Eq.trans", 3: "continuous_const", 4: "Foo.coe_zero"}
    text, n, kept = G.anon_gold(gold, occs, eta, full)
    assert (n, kept) == (2, 2)
    assert text == ":= by\n  refine η₁ x₂ ?_\n  exact h₀.trans (@η₃ _ _)\n  simp [_root_.coe_zero]"
    bt = C.back_translate(text, {v: full[k] for k, v in eta.items()})
    assert bt.source == (":= by\n  refine UniformSpace.Completion.induction_on x₂ ?_\n"
                         "  exact h₀.trans (@continuous_const _ _)\n  simp [_root_.coe_zero]")
    # a structure-instance field label and a case label are never citations (the view's classifier)
    lab = "where\n  mp h₀ := h₀.1"
    t2, n2, k2 = G.anon_gold(lab, [{"const": 5, "s": 8, "e": 10, "okind": "label"}], {5: "η₅"}, {5: "Iff.mp"})
    assert (t2, n2, k2) == (lab, 0, 1)
    uni = ":= foo.{w} x"
    assert G.anon_gold(uni, [{"const": 6, "s": 7, "e": 8, "okind": "term"}], {6: "η₆"}, {6: "A.w"})[1:] == (0, 1)


def test_the_nofile_variant_is_read_from_its_own_file_and_written_to_its_own_job(tmp_path):
    # amendment 2: the pilot's pre-amendment OPEN prompts stay scorable as `OPEN-nofile`
    root = tmp_path / "prompts"
    with_prefix = E.make_record(pop="v5e_test1000", pin="v5e", cond="OPEN", target="Foo.bar", c=7, module="M",
                                family="mathlib", imports=["M"], preamble="", name="bar", statement=": True",
                                base=[], gold_proof=":= trivial", strata={}, file_prefix="theorem e : True := trivial")
    nofile = dict(with_prefix, file_prefix="", file_prefix_truncated=False)
    nofile["prompt_id"] = C.prompt_id(nofile)
    E.write_jsonl(root / "v5e_test1000" / "OPEN.jsonl", [with_prefix])
    E.write_jsonl(root / "v5e_test1000" / "OPEN-nofile.jsonl", [nofile])
    (root / "pins").mkdir()
    (root / "pins" / "v5e.json").write_text(json.dumps(PINS["v5e"]))
    assert [r["prompt_id"] for r in TJ.load_prompts(root, None, None)] == [with_prefix["prompt_id"]]
    assert [r["prompt_id"] for r in TJ.load_prompts(root, None, None, "nofile")] == [nofile["prompt_id"]]
    gf = tmp_path / "g.jsonl"
    gf.write_text(json.dumps(_gen(nofile, "```lean\ntheorem bar : True := trivial\n```")) + "\n")
    res = TJ.run(root, [gf], tmp_path / "jobs", variant="nofile")
    assert list(res["jobs"]) == ["m/v5e_test1000/OPEN-nofile"]
    with pytest.raises(TJ.JobError):                 # a nofile generation is not an amended-OPEN one
        TJ.run(root, [gf], tmp_path / "jobs2")
