"""S8b's scope boundary, asserted rather than promised.

S8b is allowed to run ahead of the GAP-M2-008 substrate fork for exactly one reason: it needs none
of Track B's decisions. Pretraining consumes Lean statements as text and elaborates nothing, so
slot scope and substrate bind the corpus the VERIFIER must accept, not this one
(`plan/plan.md`, the 2026-08-02 reorganisation). That reason is only true while it stays true, and
the two ways it stops being true are cheap to check and expensive to notice late:

  * the in-closure filtered draw turned on by default. S7c priced it: it fails its own
    pre-registered bar on both substrates and collapses the realised mixture to 0.146/0.244/0.610,
    so enabling it here would import a maintainer decision AND fail `[S8b]`'s own
    `mixture_realised_maxdev` — the second failure would be diagnosed for weeks as a sampler bug.
  * `scmd/data/paraphrase.py` appearing. Its gates are pre-registered in `[S7b]` and its soundness
    argument rests on the substrate, which is undecided. WR-11's pre-registration property — every
    `paraphrase.*` threshold committed while the file verifiably did not exist — is destroyed by
    the file existing, and unlike most properties it cannot be restored afterwards.

Both are named in `[S8b].do_not_proceed_if`, and `test_every_stop_condition_names_a_live_instrument`
requires a clause to name something live: these are the instruments that clause names.
"""

from __future__ import annotations

import inspect
from pathlib import Path

from scmd.common.paths import repo_root
from scmd.data import distractors


def test_paraphrase_py_is_not_written_at_s8b():
    """The file whose absence is the pre-registration property `[S7b]`'s thresholds depend on."""
    p = repo_root() / "scmd" / "data" / "paraphrase.py"
    assert not p.exists(), (
        f"{p.relative_to(repo_root())} exists. Every `paraphrase.*` threshold in [S7b] was "
        "committed while it did not — that is the property WR-11 established and the one thing a "
        "later commit cannot repair. paraphrase.py belongs to Track B, after the substrate fork is "
        "decided; if the fork HAS been decided, delete this test in the commit that records the "
        "decision, and say so."
    )


def test_the_default_draw_is_unfiltered():
    """`draw` must not filter slots by the target's import closure on its default path.

    Asserted on the SIGNATURE and the source rather than by running a draw, because the failure
    this guards against is a default flipping — a keyword-only argument gaining a truthy default,
    or a closure lookup wired in unconditionally — and both are visible where they are written.
    S7c's `slot_closure.py` is where in-closure filtering legitimately lives: it is a measurement
    tool, and its own gate (`slot_closure_per_example_usable_frac_min`) is unmet on both substrates.
    """
    sig = inspect.signature(distractors.draw)
    for name, param in sig.parameters.items():
        if "closure" in name or "filter" in name:
            assert param.default in (None, False, ()), (
                f"`draw` takes {name}={param.default!r} by default. The in-closure filter is Track "
                "B's; on Track A's corpus it also collapses the realised mixture to "
                "0.146/0.244/0.610, which [S8b].mixture_realised_maxdev would report as a sampler "
                "defect."
            )
    src = Path(inspect.getfile(distractors)).read_text(encoding="utf-8")
    assert "import_closure" not in src, (
        "scmd/data/distractors.py references an import closure. M2 draws from cached pools; slot "
        "scope is measured by tools/measure/slot_closure.py and decided by the maintainer."
    )
