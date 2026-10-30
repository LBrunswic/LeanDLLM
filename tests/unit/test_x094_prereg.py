"""X-094 / X-095 (2026-10-29): the competitor benchmark's pre-registration, held to its own arithmetic.

`tests/fixtures/x094_prereg.json` is the machine-readable half of `doc/competitor-benchmark-2026-10-29.md`.
It is DESCRIPTIVE (no gate), so what this test holds is what a later reader could otherwise quietly move:
- the populations are the committed fixtures' names, by sha;
- every arm's draw count supports the k it is read at (n >= k + 1, the [S43f]/[S50] draws_min rule);
- every arm's sample count is n x the prompts its scope and conditions imply;
- a bare `by hammer` is never scored with citations on. It names no constant, so it would pass the source-level
  check while using the whole library: GAP-M7-007's mechanism;
- the API block cannot be read as approved before the file is settled;
- no queue for these rows exists while the file is unsigned, so the pre-registration predates every run.

Pure on repo files: nothing under $data_root is read.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "tests" / "fixtures" / "x094_prereg.json"


@pytest.fixture(scope="module")
def pr() -> dict:
    return json.loads(PREREG.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def fixtures() -> dict:
    v5 = json.loads((ROOT / "tests/fixtures/eval_populations_v5e.json").read_text(encoding="utf-8"))
    v6 = json.loads((ROOT / "tests/fixtures/eval_populations_v6.json").read_text(encoding="utf-8"))
    return {"v5e": v5["populations"]["test1000"], "v6": v6["populations"]}


def test_populations_are_the_committed_fixtures_by_sha(pr, fixtures):
    pops = pr["populations"]
    assert pops["v5e_test1000"]["names_sha256"] == fixtures["v5e"]["names_sha256"]
    assert pops["v5e_test1000"]["n"] == fixtures["v5e"]["n"] == 1000
    for s, p in fixtures["v6"].items():
        assert pops[f"v6b_{s}"]["names_sha256"] == p["names_sha256"], s
        assert pops[f"v6b_{s}"]["n"] == p["n"], s
    assert set(pops) == {"v5e_test1000", *(f"v6b_{s}" for s in fixtures["v6"])}


def test_the_headline_set_counts_rederive_from_the_fixtures(pr, fixtures):
    """The STATEMENT counts re-derive from the fixtures; the PROMPT counts are the exporter's measurement
    (amendment 2026-10-29: 341 shared targets render differently at the two pins) and may only exceed them."""
    v6 = fixtures["v6"]
    math = v6["mathlib"]
    ident = {e["key"] for e in math["carry_entries"] if e["stmt_identical"] and e["key"] in set(math["names"])}
    hs = pr["headline_set"]
    assert hs["unique_open_statements"] == 1000 + math["n"] - len(ident)
    assert hs["base_prompts"] == 1000 + math["n"]
    others = sum(p["n"] for s, p in v6.items() if s != "mathlib")
    assert pr["all_populations_unique_open_statements"] == hs["unique_open_statements"] + others
    assert hs["unique_open_statements"] <= hs["unique_open_prompts"] <= hs["base_prompts"]
    assert pr["all_populations_unique_open_prompts"] - hs["unique_open_prompts"] == others
    assert any(a["what"].startswith("headline/all OPEN prompt counts") for a in pr["amendments"])


def _prompts(pr: dict, fixtures: dict, scope: str, cond: str) -> int:
    others = sum(p["n"] for s, p in fixtures["v6"].items() if s != "mathlib")
    hs = pr["headline_set"]
    head = hs["unique_open_prompts"] if cond == "OPEN" else hs["base_prompts"]     # BASE and ANON: one per pin
    if scope == "headline set":
        return head
    assert scope == "all populations", scope
    return pr["all_populations_unique_open_prompts"] if cond == "OPEN" else head + others


def test_every_sampled_arm_supports_its_k_and_its_sample_count(pr, fixtures):
    conds = set(pr["conditions"])
    for a in pr["arms"]:
        assert set(a["conditions"]) <= conds, a["id"]
        assert set(a.get("conditional_conditions", {})) <= conds, a["id"]
        if "k_headline" not in a:                       # floor, hammer: deterministic
            assert a["n"] == 1, a["id"]
            continue
        assert a["n"] >= max(a["k_headline"]) + 1, a["id"]
        assert a["n"] == pr["budget_rule"]["B2_draws"][a["tier"]], a["id"]
        want = sum(a["n"] * _prompts(pr, fixtures, a["scope"], c) for c in a["conditions"])
        assert a["samples"] == want, (a["id"], a["samples"], want)


def test_conditions_carry_their_rule_and_a_bare_hammer_is_never_scored_with_citations_on(pr):
    c = pr["conditions"]
    assert c["OPEN"]["citations"] == "off" and c["BASE"]["citations"] == "on"
    assert all(v["citations"] in ("on", "off") for v in c.values())
    hammer = {a["id"]: a for a in pr["arms"] if a.get("kind") == "LeanHammer"}
    assert hammer["H-OPEN"]["text"] == "by hammer" and hammer["H-OPEN"]["conditions"] == ["OPEN"]
    assert hammer["H-BASE"]["conditions"] == ["BASE"]
    # amendment 3: the option keys differ per Hammer tag; both texts pass a premise list with every count 0
    texts = hammer["H-BASE"]["text"]
    assert set(texts) == {"v5e", "v6b"} and all(t.startswith("by hammer [") for t in texts.values())
    assert "duperPremisesShort" in texts["v6b"] and "duperPremises :=" in texts["v5e"]
    assert hammer["H-BASE"]["base_scope"].startswith("env")


def test_the_api_block_is_separable_and_cannot_read_as_approved(pr):
    api = [a for a in pr["arms"] if a.get("api")]
    assert api and all(a["row"] == "X-095" for a in api)
    assert all(not a.get("api") for a in pr["arms"] if a["row"] == "X-094")
    blk = pr["api_block"]
    assert blk["requires_maintainer_approval"] is True
    if pr["status"] not in ("signed", "settled"):
        assert blk["approved"] is False
    else:                                               # settled: every approval item answered, the route recorded
        assert blk["approved"] is True and not blk["approval_needed"] and blk["route"].startswith("claude -p")
    assert blk["settings"]["fallbacks"] == "none"      # a fallback model's sample would contaminate the arm


def test_no_queue_exists_for_an_unsigned_prereg(pr):
    if pr["status"] in ("signed", "settled"):
        return                                          # queues may exist from here on; git order dates them
    hits = [p.name for p in (ROOT / "plan" / "queue").glob("*.toml")
            if any(t in p.name.lower() for t in ("x094", "x095", "competitor"))]
    assert not hits, f"queues for an unsigned pre-registration: {hits}"


def test_the_hk_scope_rule_s_count_rederives_from_the_headline_set(pr):
    """The rule's fallback count was written on statements (125,160) and survived amendment 1's move to prompts; it is
    held to the headline set's own counts now, so the next count change moves it or turns this red."""
    hs = pr["headline_set"]
    hk = next(a for a in pr["arms"] if a["id"] == "Hk")
    want = hk["n"] * (hs["unique_open_prompts"] + hs["base_prompts"])
    assert f"{want:,}" in pr["api_block"]["hk_scope_rule"]
    dec = pr["api_block"].get("hk_scope_decision")
    if dec and dec["fired"]:
        assert f"{want:,} calls" in dec["scope"] and f"{want:,} calls" in hk["scope_after_rule"]
        assert dec["projection_h_as_designed"] > 72 and dec["before_any_main_round_call"]


def test_amendment_2_keeps_the_file_context_out_of_base(pr):
    c = pr["conditions"]
    assert "file's own source before the declaration" in c["OPEN"]["input"]
    assert "WITHOUT the file's earlier source" in c["BASE"]["input"]
    a2 = [a for a in pr["amendments"] if a.get("number") == 2]
    assert len(a2) == 1 and a2[0]["before_main_round"] and a2[0]["before_any_run"] is False
    assert any("in-file-context stratum" in r for r in pr["reads"] if r.startswith("R-4 "))


def test_the_refusals_and_the_budget_rule_are_all_there(pr):
    assert sorted(pr["unreadable"]) == [f"U-{i}" for i in range(1, 8)]
    assert {"B1_matched_k", "B2_draws", "B3_cost", "B4_caps", "B5_sampling"} <= set(pr["budget_rule"])
    doc = (ROOT / pr["doc"]).read_text(encoding="utf-8")
    assert "X-094" in doc and "X-095" in doc and "Analysis, not evidence" in doc
