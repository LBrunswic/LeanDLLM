"""The v6b view-code FREEZE, as a red test (WP-P Phase 0, 2026-10-25).

The v6b encode view is built from the frozen checkout 769e45c (`v6/wp-o-v6b-holdout`), and the
view records that checkout's `scmd.data.view.spec.code_sha()` — one sha256 over every
`scmd/data/view/*.py` and the vendored reader. A launch compares it to the running code
(`scmd.train.v5e.view_code_check`), so any edit to those files on the line that trains on v6b
turns `view_code_same` False for every v6 run (WP-M V07-05). The orchestrator relayed the rule on
2026-10-24: nothing may change `scmd/data/view/*.py` on the integration line until the build
finishes, and gen1 must carry WP-O's view code unchanged.

This literal is the code sha recomputed at 769e45c. When the v6b view lands, the re-pin (WP-P
Phase 3) checks it against the manifest's recorded `view.code_sha` on the real view.
"""

from __future__ import annotations

from scmd.data.view import spec

#: `spec.code_sha()` at 769e45c, the checkout the v6b encode view is built from.
V6B_BUILD_CODE_SHA = "0f8b29da09edd1ebb23eaa29c737d9a710722d4383d2851fe32dd4f3b819cccc"


def test_the_view_code_is_the_v6b_build_s():
    """Red the moment any view file or the vendored reader moves: the change would make every v6
    run's `view_code_same` False against the view it trains on. Moving this literal needs a
    rebuild of the view (or a ruling), not an edit."""
    assert spec.code_sha() == V6B_BUILD_CODE_SHA
