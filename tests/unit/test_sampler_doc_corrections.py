"""Two claims the campaign refuted, pinned so they cannot drift back into the documents.

A refuted claim is more dangerous than a stale number. A number that has moved reads as a number and
a later reader checks it; a mechanism argument reads as an explanation and gets repeated. Both of
these were repeated — the AR-splice claim across three documents, the top-$p$ claim inside the
pre-registration that governed the screen — so both are pinned by test rather than by paragraph.

WHAT IS NOT DONE HERE. The pre-registered family-to-bucket map in
`plan/P8-gate/sampler-screen.md` §2.3 is NOT edited. It is what the promotion rule actually ran
against, and rewriting it would leave no artifact showing which prediction the protocol made. The
refutations are recorded beneath it, in the shape §3.1 and §4.1 already use.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
SAMPLE = (REPO / "scmd" / "model" / "sample.py").read_text(encoding="utf-8")
SCREEN_DOC = (REPO / "plan" / "P8-gate" / "sampler-screen.md").read_text(encoding="utf-8")
PILOT_DOC = (REPO / "doc" / "r4-pilot-comparison.md").read_text(encoding="utf-8")
TOPLAN = (REPO / "plan" / "TO-PLAN.md").read_text(encoding="utf-8")
SCREEN = json.loads(
    (REPO / "tests" / "fixtures" / "scmd_sampler_screen.json").read_text(encoding="utf-8"))


def test_the_ar_arm_still_commits_a_drawn_pad_at_a_content_argmax_position():
    """The mechanism itself, read off the code the documents were wrong about.

    `honour_pad_argmax` forces `<pad>` where the ARGMAX is `<pad>`. It says nothing about the draw,
    so where the argmax is content and the draw is `<pad>`, the draw is committed — the same defect
    the diffusion arm has. If this line ever changes shape, the corrections below become wrong in
    the other direction and must be re-read rather than kept.
    """
    assert "nxt = torch.where(greedy == self.pad_id, greedy, nxt)" in SAMPLE
    # and nothing absorbs after it, because `done` has no source while eos_id is None
    assert "eos_id: int | None = None" in SAMPLE
    assert re.search(r"done = done \| \(y\[:, i\] == self\.eos_id\)", SAMPLE)


def test_all_three_documents_carry_the_correction_rather_than_the_refuted_mechanism():
    """The claim appeared in three places and the fix has to reach all three, not the newest one."""
    for name, text in (("r4-pilot-comparison.md", PILOT_DOC), ("TO-PLAN.md", TOPLAN),
                       ("sampler-screen.md", SCREEN_DOC)):
        assert "sample.py:735" in text, f"{name} does not cite the line it was wrong about"
        assert "argmax" in text
    assert "cannot produce the shape at all" in PILOT_DOC, (
        "the refuted sentence was deleted rather than quoted — a correction that erases what it "
        "corrects leaves a reader unable to tell whether the claim was ever made")
    assert "CORRECTION, 2026-08-09" in PILOT_DOC
    assert "as a *count*, not by mechanism" in TOPLAN


def test_family_bs_by_construction_claim_is_refuted_against_the_numbers_that_refuted_it():
    """The prose must agree with the screen it cites, not merely disagree with the old claim.

    `test_reports_gap_prose.py` enforces this shape for gap ledgers; the same rule applies to a
    pre-registration that has started recording outcomes.
    """
    base = SCREEN["variants"]["baseline"]["dead_frac"]
    ratios = {v: round(SCREEN["variants"][v]["dead_frac"] / base, 3)
              for v in ("B1_topk50", "B2_topp95", "B3_topp90")}
    assert ratios == {"B1_topk50": 0.993, "B2_topp95": 0.980, "B3_topp90": 0.966}, ratios
    for r in ratios.values():
        assert f"{r:.3f}" in SCREEN_DOC, f"the document does not quote the measured ratio {r}"
    assert "REFUTED" in SCREEN_DOC


def test_the_pre_registered_map_itself_was_not_rewritten():
    """The row the promotion rule ran against stays exactly as it was pre-registered."""
    assert "| **B** truncation | top-p / top-k over the tempered draw distribution | P1 (preventive), P6, P7 |" in SCREEN_DOC
    assert "The table is not edited" in SCREEN_DOC
