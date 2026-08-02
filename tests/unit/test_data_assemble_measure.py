"""The `measure` tier for S8: the golden batch re-assembled, and the pass's figures re-derived.

`tests/fixtures/batch_golden.npz` is the artifact S8 asks to be committed, and its value is that
every property of the assembler is a property of an ARRAY. A golden file catches a change; the
arithmetic tests in `test_data_assemble.py` say whether the change was right. Neither replaces the
other, and a golden file nobody rebuilds is a file that pins the bug it was generated with — so the
test here REBUILDS it from the shard rather than comparing it to itself.

Same construction as `test_data_measure.py`, and for the same reason: `--measurements` reads a JSON
a CLI command wrote, so on its own a gate proves that a file exists with the right numbers in it.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from scmd.data.cli import measure_dir, premise_universe
from scmd.data.dataset import GOLDEN_EPOCH, GOLDEN_INDICES, GOLDEN_SEED, golden_batch
from scmd.data.distractors import PremisePools
from scmd.data.premise import SOURCE, premise_rest
from scmd.data.shard import ShardReader
from scmd.lean.corpus import ARTIFACT_DIRS

pytestmark = pytest.mark.measure

GOLDEN = Path(__file__).resolve().parent.parent / "fixtures" / "batch_golden.npz"


@pytest.fixture(scope="module")
def built(host_cfg, artifact_sha):
    """The shard, the pools and the slot tokens — everything `golden_batch` needs, rebuilt."""
    import json

    from scmd.data.dataset import build_slot_tokens
    from scmd.tok.corpus import load_deps
    from scmd.tok.pure import PureTokenizer

    corpus = Path(host_cfg.corpus_root)
    records = corpus / ARTIFACT_DIRS["extract"] / "records.jsonl"
    deps = corpus / ARTIFACT_DIRS["deps"] / "deps.jsonl"
    shard = measure_dir("shards", host_cfg.data_root)
    for p in (records, deps, shard / "manifest.json"):
        if not p.is_file():
            pytest.fail(f"the `measure` tier needs {p}. A missing artifact for a SELECTED tier is "
                        "a session error, not a skip.")
    artifact_sha(shard / "manifest.json")  # records/deps are attested by `corpus_paths`'s hashes

    types, _ = premise_universe(records, deps)
    text = {n: premise_rest(n, pp, style=SOURCE, stmt_source=src)
            for n, (pp, src) in types.items()}
    from scmd.data.cli import _modules_of
    pools = PremisePools.build(_modules_of(records, set(text)))
    tok = PureTokenizer.from_artifact("ms16k")
    reader = ShardReader(shard)

    hard_path = measure_dir("assemble", host_cfg.data_root) / "hard_negatives.json"
    hard = {}
    if hard_path.is_file():
        hard = json.loads(hard_path.read_text(encoding="utf-8")).get("lists", {})
    from scmd.data.cli import _name_pool
    return (reader, pools, build_slot_tokens(text, tok), load_deps(deps), hard,
            _name_pool(host_cfg, tok)[0])


def test_the_committed_golden_batch_rebuilds_from_the_shard(built):
    """A golden file nobody rebuilds pins the bug it was generated with.

    Every array must match element for element: the padded target and proof, the `V + slot` pointer
    labels after the shuffle, the premise slots in slot order, and the mask marking which of the
    `K_MAX` slots are real.
    """
    import numpy as np

    if not GOLDEN.is_file():
        pytest.fail(f"no {GOLDEN}. Run `make assemble` on this host — S8 commits it.")
    reader, pools, slot_tokens, deps_by_decl, hard, names = built
    fresh = golden_batch(reader, pools=pools, slot_tokens=slot_tokens,
                         deps_by_decl=deps_by_decl, hard_by_decl=hard, names=names)
    with np.load(GOLDEN, allow_pickle=True) as z:
        for key in ("target", "target_mask", "proof", "proof_mask", "premise", "premise_len",
                    "premise_mask", "k"):
            assert np.array_equal(z[key], fresh[key]), key
        assert list(z["decls"]) == list(fresh["decls"])


def test_the_golden_coordinates_are_pinned_and_not_a_default(built):
    """The artifact's whole value is that regenerating it is not a choice.

    Epoch 7 rather than 0 because epoch 0 is the curriculum's START, and a golden batch taken at an
    endpoint pins the one point every off-by-one in `epoch_progress` agrees on. The coordinate did
    NOT move when the fourth tier was withdrawn at S8b, deliberately: moving a pinned coordinate to
    match a change is what pinning it was meant to prevent.
    """
    assert (GOLDEN_SEED, GOLDEN_EPOCH) == (0, 7)
    assert len(GOLDEN_INDICES) == len(set(GOLDEN_INDICES)) == 8


def test_the_committed_measurements_match_this_checkouts_gates(host_cfg, gates):
    import json

    p = measure_dir("assemble", host_cfg.data_root) / "measurements.json"
    if not p.is_file():
        pytest.fail(f"no {p}. Run `make assemble` on this host before emitting the S8 report.")
    ms = {m["key"]: m for m in json.loads(p.read_text(encoding="utf-8"))}
    th = gates["S8"]["thresholds"]
    assert ms["assemble.slot_chi2"]["measured"] <= float(th["slot_chi2_max"])
    assert ms["assemble.k_freq_maxdev"]["measured"] <= float(th["k_freq_maxdev"])
    assert ms["assemble.dataloader_ex_per_s"]["measured"] >= float(th["dataloader_ex_per_s_min"])
    assert ms["assemble.epoch37_pure"]["measured"] is True


def test_the_drawn_arity_is_uniform_even_where_the_realised_one_is_not(host_cfg):
    """The distinction WR-27's lesson demands: `k_freq_maxdev` measures what the model SEES, and
    §3's sufficiency guarantee raises K for examples whose gold set does not fit the draw. The
    sampler is measured by `k_drawn_maxdev`, and only that one would move if `random.choice` or the
    seed derivation were biased."""
    import json

    p = measure_dir("assemble", host_cfg.data_root) / "SUMMARY.json"
    if not p.is_file():
        pytest.fail(f"no {p}. Run `make assemble` on this host.")
    h = json.loads(p.read_text(encoding="utf-8"))["detail"]["hist"]["1.0"]
    assert h["k_drawn_maxdev"] <= h["k_freq_maxdev"], (h["k_drawn_maxdev"], h["k_freq_maxdev"])
    assert h["n_k_raised"] > 0, "no example needed its K raised — check the corpus, not the sampler"
    assert sum(h["k_drawn_freq"].values()) == sum(h["k_freq"].values())
