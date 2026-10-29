"""The committed encode spec of the view every gen-1 arm trains on (`config/views/v6b-ml-cst2k-encode.toml`
since the v6b re-pin, WP-P7 — it was `v6a-ml-cst2k-encode.toml`, whose view nothing trains on any more)
rebuilds the built view: built at this tree on the v6b release's first rows, every emitted example and
every universe entry is byte-for-byte the one in `<shard_root>/<pilot40m-v6.toml's data.shard>` (measure
tier: it reads the release and the view). No other test builds this spec (WP-M V01-05; O3(a)).

The view's `code_sha` is NOT compared here (`test_view_code_frozen_v6b.py` holds it): what this test
pins is that the code here still produces the view's bytes. `SCMD_V6_ENCODE_REBUILD_ROWS` sets the
release rows built (default 2,000, O3(a)'s figure; 600 rows took 196 s / 3.8 GB on node1's CPU);
`SCMD_V6B_RELEASE` the release (default the v6b one, ruling D-B5).
"""
from __future__ import annotations

import os
import tomllib
from pathlib import Path

import pytest

pytestmark = pytest.mark.measure

REPO = Path(__file__).resolve().parents[2]
SPEC = REPO / "config" / "views" / "v6b-ml-cst2k-encode.toml"
RELEASE = Path(os.environ.get("SCMD_V6B_RELEASE", "/data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da"))
#: the view the configs pin, read from A0's base config (never restated)
SHARD = tomllib.loads((REPO / "configs" / "pilot40m-v6.toml").read_text(encoding="utf-8"))["data"]["shard"]
N_ROWS = int(os.environ.get("SCMD_V6_ENCODE_REBUILD_ROWS", "2000"))


def test_the_encode_spec_rebuilds_the_built_views_first_rows(host_cfg, artifact_sha, tmp_path):
    import numpy as np

    from scmd.data.view.build2 import ViewBuilder2
    from scmd.data.view.cli2 import load_tokenizer
    from scmd.data.view.shard2 import EX_RAGGED, LINKS, U_RAGGED, Shard2
    from scmd.data.view.source2 import Scmdb5Layer
    from scmd.data.view.spec2 import ViewSpec2
    built = Path(host_cfg.shard_root) / SHARD
    for p in (RELEASE / "MANIFEST.json", built / "manifest.json"):
        if not p.is_file():
            pytest.fail(f"the `measure` tier needs {p}. A missing artifact for a SELECTED tier is a "
                        "session error, not a skip.")
    artifact_sha(RELEASE / "MANIFEST.json")
    artifact_sha(built / "manifest.json")
    spec = ViewSpec2.load(SPEC)
    old = Shard2(built)
    assert old.manifest["view"]["database_id"] == spec.database_id
    assert old.manifest["view"]["name"] == spec.name, "the spec is the pinned view's own"
    layer = Scmdb5Layer(RELEASE, expect_database_id=spec.database_id)
    tok = load_tokenizer(spec)
    man = ViewBuilder2(layer, spec, tok, log=lambda *a: None).build(tmp_path / "v", limit=N_ROWS)
    assert man["tokenizer"]["tokenizer_id"] == old.manifest["tokenizer"]["tokenizer_id"]
    new = Shard2(tmp_path / "v", verify=True)
    assert len(new) > 0 and new.has_links == old.has_links
    new_pos = {int(r): i for i, r in enumerate(new.row.tolist())}
    old_pos = {int(r): j for j, r in enumerate(old.row.tolist()) if int(r) < N_ROWS}
    assert set(new_pos) == set(old_pos), "the rows emitted from the first N release rows differ"
    bad = []
    for r, i in sorted(new_pos.items()):
        j = old_pos[r]
        diff = [k for k in EX_RAGGED if not np.array_equal(new.ex(k, i), old.ex(k, j))]
        diff += [k for k in LINKS if not np.array_equal(new.ex_links(k, i), old.ex_links(k, j))]
        if int(new.const[i]) != int(old.const[j]):
            diff.append("const")
        if int(new.family[i]) != int(old.family[j]):
            diff.append("family")
        if new.modules[int(new.module[i])] != old.modules[int(old.module[j])]:
            diff.append("module")
        if bytes(new.alpha[i]) != bytes(old.alpha[j]):
            diff.append("alpha")
        if diff:
            bad.append((r, diff))
    assert not bad, f"{len(bad)} of {len(new_pos)} examples differ from the built view; first {bad[:5]}"
    ubad = []
    for c in new.u_ids.tolist():
        if int(c) not in old.u_pos:
            ubad.append((int(c), "absent"))
            continue
        a, b = new.u_pos[int(c)], old.u_pos[int(c)]
        diff = [k for k in U_RAGGED if not np.array_equal(new.u(k, c), old.u(k, c))]
        diff += [k for k in ("u_role", "u_family", "u_ncomp", "u_comp")
                 if getattr(new, k)[a] != getattr(old, k)[b]]
        if diff:
            ubad.append((int(c), diff))
    assert not ubad, f"{len(ubad)} of {len(new.u_ids)} universe entries differ; first {ubad[:5]}"
