"""X-094 / X-095: the per-arm prompt wrappers (tools/x094/templates.py).

What is held: every model arm of the pre-registration has exactly one template per condition; every
template WRAPS the contract's one render (never re-renders it); the authors' instruction texts are the
verbatim strings from their cards/repos; and each template's sha is pinned here, so a template cannot change
under an arm without this file changing with it (U-4: the template is part of an arm's identity).
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod                    # dataclasses resolve postponed annotations through sys.modules
    spec.loader.exec_module(mod)
    return mod


C = _load("x094_contract", "tools/x094/contract.py")
T = _load("x094_templates", "tools/x094/templates.py")
PREREG = json.loads((ROOT / "tests/fixtures/x094_prereg.json").read_text(encoding="utf-8"))

#: pinned: changing a template's text, system prompt, lean form or chat kwargs changes its sha
SHAS = {
    "dsp-v2-noncot/1": "c93b8bbe45da2f40",
    "dsp-v2-cot/1": "d7df92b37e7926d6",
    "kimina-rl/1": "a80482bf85079a76",
    "pythagoras/1": "f2bff0a2ed562708",
    "goedel-v2/1": "ea9dd7cb7c591027",
    "claude-x095-open/1": "65ae4c980bddf420",
    "claude-x095-open/2": "3ffe0c2a849cca62",
    "claude-x095-base/1": "04a9110ad4b72d94",
}


def _rec(cond="OPEN"):
    base = [] if cond == "OPEN" else [{"name": "Nat.add_zero" if cond == "BASE" else "slotA",
                                       "render": "(n : ℕ) : n + 0 = n", "kind": "gold"}]
    r = {"pop": "v5e_test1000", "pin": "v5e", "cond": cond, "target": "Foo.bar", "c": 7, "module": "Mathlib.X",
         "family": "mathlib", "imports": ["Mathlib.Data.Nat.Basic"], "preamble": "namespace Foo\nopen Nat",
         "name": "Foo.bar", "statement": "(x₀ : ℕ) : x₀ + 0 = x₀", "base": base,
         "anon_map": {"slotA": "Nat.add_zero"} if cond == "ANON" else {},
         "gold_proof": ":= Nat.add_zero x₀", "strata": {}}
    r["prompt_id"] = C.prompt_id(r)
    return r


def test_template_shas_are_pinned():
    assert {k: t.sha for k, t in T.TEMPLATES.items()} == SHAS


def test_every_model_arm_has_a_template_for_every_condition_it_may_draw():
    for a in PREREG["arms"]:
        if "model" not in a:                                   # floor, hammer
            continue
        for cond in list(a["conditions"]) + list(a.get("conditional_conditions", {})) + \
                ([] if a.get("api") or "ANON" in a["conditions"] else PREREG["pilot"]["conditions"]):
            t = T.template_for(a["id"], cond)
            assert t.route == ("claude" if a.get("api") else "hf-chat"), a["id"]
    with pytest.raises(KeyError):
        T.template_for("H-OPEN", "OPEN")


@pytest.mark.parametrize("arm", ["DSP-nc", "DSP-cot", "Pyth-4", "Goe-8"])
def test_deepseek_style_templates_wrap_the_stripped_render(arm):
    rec = _rec("BASE")
    b = T.build(arm, rec)
    src = C.render_lean_file(rec).strip()
    assert b.user.startswith("Complete the following Lean 4 code:\n\n```lean4\n" + src)
    assert b.system is None and b.messages == [{"role": "user", "content": b.user}]
    assert "-- Nat.add_zero (n : ℕ) : n + 0 = n" in b.user      # the premise list is the contract's, untouched


def test_the_instruction_texts_are_the_authors_verbatim():
    rec = _rec()
    src = C.render_lean_file(rec).strip()
    nc, cot, py, go = (T.build(a, rec).user for a in ("DSP-nc", "DSP-cot", "Pyth-4", "Goe-8"))
    assert nc == f"Complete the following Lean 4 code:\n\n```lean4\n{src}\n```"         # A.1: no plan
    plan = ("Before producing the Lean 4 code to formally prove the given theorem, provide a detailed proof plan "
            "outlining the main proof steps and strategies.\nThe plan should highlight key ideas, intermediate "
            "lemmas, and proof structures that will guide the construction of the final formal proof.")
    assert cot == py == f"Complete the following Lean 4 code:\n\n```lean4\n{src}\n```\n\n{plan}"
    assert go == f"Complete the following Lean 4 code:\n\n```lean4\n{src}```\n\n{plan}"   # card + repo: '{}```'
    assert go.count("  sorry```") == 1
    assert T.build("Pyth-4", rec).chat_kwargs == {"enable_thinking": False}               # repo eval harness
    assert T.build("Goe-8", rec).chat_kwargs == {} and T.build("DSP-cot", rec).chat_kwargs == {}


def test_kimina_is_the_card_with_an_empty_problem_and_no_sorry():
    rec = _rec()
    b = T.build("Kim-1.7", rec)
    assert b.system == "You are an expert in mathematics and proving theorems in Lean 4."
    head = "Think about and solve the following problem step by step in Lean 4.\n# Problem:\n# Formal statement:\n"
    assert b.user.startswith(head + "```lean4\nimport Mathlib.Data.Nat.Basic\n")
    assert b.user.endswith("theorem Foo.bar (x₀ : ℕ) : x₀ + 0 = x₀ := by\n\n```\n")
    assert "sorry" not in b.user
    assert b.user == head + "```lean4\n" + C.render_lean_file(rec)[: -len("  sorry\n")] + "\n```\n"


def test_the_sorry_tail_edit_refuses_a_changed_render(monkeypatch):
    monkeypatch.setattr(C, "render_lean_file", lambda rec: "theorem x : True := trivial\n")
    with pytest.raises(ValueError):
        T.build("Kim-1.7", _rec())


@pytest.mark.parametrize("cond", ["OPEN", "BASE", "ANON"])
def test_claude_user_is_the_render_and_the_system_carries_the_rule_and_the_contract(cond):
    rec = _rec(cond)
    arm = "Hk-ANON" if cond == "ANON" else "Sn"
    b = T.build(arm, rec)
    assert b.route == "claude" and b.user == C.render_lean_file(rec)
    assert "exactly one fenced code block tagged `lean`" in b.system and "`sorry`" in b.system
    if cond == "OPEN":
        assert "any lemma from the library" in b.system and "Use only" not in b.system
    else:
        assert "Use only the premises listed" in b.system and "plus tactics" in b.system
    assert "v4.33 or v4.34" in b.system                     # pin-independent: one prompt_id serves both pins


def test_build_refuses_a_malformed_record():
    r = dict(_rec(), prompt_id="0" * 20)
    with pytest.raises(ValueError):
        T.build("DSP-nc", r)


def test_every_unverified_fact_is_written_down():
    """A template whose source left a fact open says so in the template itself (and the report)."""
    assert T.DSP_NONCOT.unverified and T.PYTHAGORAS.unverified
    for t in T.TEMPLATES.values():
        assert t.sources, t.id


def test_a_claude_open_prompt_with_file_context_gets_the_task_text_that_names_it():
    """Amendment 2: /2 exactly when the record carries a file prefix; the pilot's nofile prompts keep /1."""
    plain = _rec()
    with_file = dict(_rec(), file_prefix="theorem helper : 1 = 1 := rfl\n")
    with_file["prompt_id"] = C.prompt_id(with_file)
    for arm in ("Hk", "Sn", "Op"):
        assert T.build(arm, plain).template_id == "claude-x095-open/1"
        b = T.build(arm, with_file)
        assert b.template_id == "claude-x095-open/2" and "earlier part of the module" in b.system
        assert "theorem helper" in b.user
    assert T.build("Hk", _rec("BASE")).template_id == "claude-x095-base/1"
