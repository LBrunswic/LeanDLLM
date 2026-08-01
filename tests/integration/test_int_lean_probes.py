"""`references/lean/`'s claims, re-run against a live elaborator.

`tests/unit/test_lean_kb.py` checks that the knowledge base is internally consistent — every note
names a consumer, every probe is explained, the recorded replies cover the registry. It cannot check
the one thing that matters most: whether the replies are still what Lean says.

This is that check, and it is the reason the KB is probes rather than prose. Documentation about a
toolchain goes quietly wrong when the toolchain moves; a recorded reply goes LOUDLY wrong, here, in
the tier a stage already selects. The whole sweep is one session and ~8 s including
`import Mathlib` (measured on hyperlolipop), so there is no budget argument for running a subset —
the `lean` tier's ceiling is 720 s and this is ~1% of it.

WHAT A FAILURE HERE MEANS
─────────────────────────
Not "update the fixture". A diff is a fact about Lean having changed, and the note that cites the
probe is now making a claim about a version nobody is running. The order is: read the diff, decide
whether the NOTE is still true, fix the note, then `make lean-probes-force`. Recording first and
reading later is how a knowledge base becomes a changelog of its own drift.

Three of these probes exist to re-derive what earlier stages paid to discover — S2's `infotree`
finding, S3's dotted-namespace rule, S7's `first`-commits-on-progress. If one of those ever
disagrees with the docstring the repo already trusts, that is a finding to route, not a fixture to
regenerate.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scmd.lean.probes import PROBES, registry_digest, run_probes

pytestmark = pytest.mark.lean

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "lean_probes" / "replies.json"


@pytest.fixture(scope="module")
def recorded() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def observed(lean_session) -> dict:
    """One sweep for the whole module. `lean_session` is conftest's session-scoped REPL."""
    return run_probes(lean_session, PROBES)


def test_the_recorded_replies_were_produced_by_this_registry(recorded):
    assert recorded["registry_digest"] == registry_digest(), (
        "the fixture predates a change to the probe registry — re-run `make lean-probes`")


@pytest.mark.parametrize("probe", PROBES, ids=lambda p: p.id)
def test_lean_still_answers_what_the_knowledge_base_records(probe, observed, recorded):
    """One test per probe, so a red suite names the claim that moved rather than the sweep."""
    want = recorded["observations"][probe.id]
    got = observed[probe.id]
    assert got == want, (
        f"\n{probe.id} — Lean's answer changed.\n"
        f"  asks: {probe.asks}\n"
        f"  cited by: references/lean/notes/{probe.note}.md\n"
        f"  recorded: {json.dumps(want, ensure_ascii=False)[:600]}\n"
        f"  observed: {json.dumps(got, ensure_ascii=False)[:600]}\n"
        "This is a fact about Lean, not a stale file. Decide whether the NOTE is still true "
        "before running `make lean-probes-force`.")
