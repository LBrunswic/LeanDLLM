"""`v5e-draw --sampler tree` end to end on a REAL tree checkpoint (`measure` tier).

`build_runner` trains `configs/micro-tree.toml` two steps on the testbox host of
`test_train_tree_measure.py` (symlinks to the real view and sidecar, so no production record is
written), checkpoints, and the draw CLI's own `args.func` then grows trees from it on the CPU over
two development targets of release-b5. This is the path neither builder could run alone:
tt2/integration's `check_checkpoint_view` (a tree checkpoint's `corpus_id` is
`tree_corpus_id(view_id, sidecar)`, never the bare `view_id`) and `load_eval_model(tree_vocab=)`'s
D25 load, meeting tt2/sampler's tree branch of `cmd_v5e_draw`. It was run in a throwaway merge
worktree by the integration builder and lands here, at the merge that makes it runnable.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pytest

from test_train_tree_measure import REPO, SIDECAR, _spec, box  # noqa: F401  (box is a fixture)

pytestmark = pytest.mark.measure

RELEASE_SUBDIR = Path("scratch") / "v5e" / "ml" / "release-b5"


@pytest.fixture(scope="module")
def release(host_cfg, artifact_sha):
    """The REAL host's release-b5 — resolved before `box` swaps the host to testbox, whose
    `data_root` holds no release."""
    rel = Path(host_cfg.data_root) / RELEASE_SUBDIR
    artifact_sha(rel / "MANIFEST.json")
    return rel


def test_v5e_draw_sampler_tree_on_a_trained_checkpoint(release, box, tmp_path):  # noqa: F811
    from scmd.eval import v5e_cli as C
    from scmd.train import metrics as M
    from scmd.train import run as R

    spec = _spec(**{"ckpt.every_steps": 2})
    store = M.MetricStore.for_host(box)
    try:
        r = R.build_runner(spec, box, store=store, take_lease=False, supervise=False)
        rid = r.run_id
        try:
            r.fit(2)
        finally:
            r.close()
    finally:
        store.close()
    ap = argparse.ArgumentParser()
    C.register(ap.add_subparsers())
    out = tmp_path / "job"
    args = ap.parse_args(["v5e-draw", "--config", str(REPO / "configs" / "micro-tree.toml"),
                          "--set", "data.k_bucket=false", "--run", rid,
                          "--release", str(release), "--out", str(out),
                          "--dev-n", "2", "--n", "2", "--batch", "2", "--sampler", "tree",
                          "--tree-sidecar", str(box.data_root / SIDECAR), "--tree-max-steps", "64",
                          "--device", "cpu"])
    assert args.func(args) == 0
    man = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    # the tree corpus_id folds the sidecar in: equal to the view_id would mean the flat check ran
    assert man["checkpoint"]["corpus_id"] != man["view_id"]
    assert man["sampler"]["vocab_sha"]
    rows = [json.loads(x) for x in (out / "draws.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 4          # 2 targets x n = 2
