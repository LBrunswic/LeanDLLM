"""The `lean` tier for `tools/measure/partial_verify.py`: a real pool, real headers, real holes.

Two claims the fast tier cannot make. (1) AFFINITY WORKS END TO END: a target whose frames are split
over several chunk jobs has its header elaborated ONCE — `EnvStats` misses per target is exactly 1 —
which is the whole reason chunking is affordable. (2) The pooled path labels GOLD frames soundly: a
gold proof is a verifying completion of every frame of itself, so no gold frame may come back
`doomed ∧ feedback_valid` — the same free control `test_int_lean_partial.py` runs on one session,
here through the pool, the chunking and the persistent cache.

Contexts come from the committed gold-oracle fixture (`prepare_targets`), not from S2's
`records.jsonl`, so this runs on any host with the pinned REPL — node1 or the laptop.
"""

from __future__ import annotations

import importlib.util
import random
import sys
from pathlib import Path

import pytest

from scmd.common.paths import load_host_config
from scmd.common.schemas import PAD_ID
from scmd.lean.ambient import NameUniverse, dump_env_names
from scmd.lean.corpus import prepare_targets, read_fixture
from scmd.lean.pool import ReplPool
from scmd.lean.repl import LeanPaths, ReplSession
from scmd.tok.hf import LeanTokenizer

pytestmark = pytest.mark.lean

REPO = Path(__file__).resolve().parents[2]
FIXTURE = REPO / "tests" / "fixtures" / "gold_oracle.jsonl"
N_TARGETS, N_DRAWS, CHUNK = 3, 3, 2


def _pv():
    spec = importlib.util.spec_from_file_location(
        "_partial_verify_int", REPO / "tools" / "measure" / "partial_verify.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def cfg():
    return load_host_config()


@pytest.fixture(scope="module")
def paths(cfg):
    return LeanPaths.from_host(cfg)


@pytest.fixture(scope="module")
def universe(cfg, paths, tmp_path_factory) -> NameUniverse:
    path = Path(cfg.data_root) / "lean" / "env_names_v1.tsv"
    if not path.is_file():
        path = tmp_path_factory.mktemp("names") / "env_names_v1.tsv"
        with ReplSession(paths) as s:
            r = s.import_mathlib()
            dump_env_names(s, r.env, path)
    return NameUniverse.load(path)


@pytest.fixture(scope="module")
def run(cfg, paths, universe):
    """Gold proofs as trajectories: every token resolved at a seeded step in 1..4."""
    pv = _pv()
    tok = LeanTokenizer.from_artifact("ms16k")
    gold = prepare_targets(read_fixture(FIXTURE), Path(cfg.lean.mathlib_root))
    plain = [r for r in gold if r["proof_source"].lstrip().startswith("by")
             and r.get("value_sep", " := ").strip() == ":="][:N_TARGETS]
    rows = []
    for g in plain:
        ids = tok.encode(g["proof_source"])
        for draw in range(N_DRAWS):
            rng = random.Random(draw)
            ra = [rng.randint(1, 4) for _ in ids]
            ra[0] = 1
            rows.append({"variant": "gold", "decl": g["full_name"], "draw": draw,
                         "ids": ids + [PAD_ID], "resolved_at": ra + [4], "n_live": len(ids),
                         "base_names": list(g["deps"])})
    by_decl, counts = pv.build_items(rows, run_uuids=None, bases=None, tok=tok,
                                     vocab_size=tok.vocab_size, done=set())
    ctxs = {g["full_name"]: g for g in plain}
    prov = {"verifier_sha": "test", "repl_commit": "test", "mathlib_rev": "test"}
    with ReplPool(pv.pool_config(2, 8.0, 32.0), paths) as pool:
        got = pv.run_pool(pool, by_decl, ctxs, chunk=CHUNK, universe=universe, tok=tok,
                          vocab_size=tok.vocab_size, timeout_s=60, worker_rss_gb=8.0,
                          provenance=prov)
    return by_decl, counts, got


def test_every_chunk_job_completed_and_every_frame_has_a_row(run):
    by_decl, _, got = run
    assert got["failed"] == 0
    firsts = [r for r in got["recs"] if r["render_mode"] == "sorry"]
    assert len(firsts) == sum(len(v) for v in by_decl.values())
    assert all(r["kind"] in ("check", "infra") for r in got["recs"])
    assert sum(r["kind"] == "check" for r in firsts) >= 0.9 * len(firsts)


def test_a_chunked_target_elaborates_its_header_exactly_once(run):
    """The claim affinity exists for. A target with more frames than one chunk spans several jobs;
    with the cache persisting per session and the jobs pinned to one worker, its header is a
    single miss and every later chunk hits."""
    by_decl, _, got = run
    multi = [d for d, its in by_decl.items() if len(its) > CHUNK]
    assert multi, "the fixture must produce at least one target spanning several chunks"
    for d in multi:
        env = got["env_by_decl"][d]
        assert env["misses"] == 1 and env["hits"] >= 1, (d, env)


def test_no_gold_frame_is_labelled_doomed_through_the_pool(run):
    """A gold proof completes every frame of itself and verifies, so `doomed ∧ feedback_valid`
    on any of them is a false positive — the pre-registered falsification, free."""
    _, _, got = run
    bad = [r for r in got["recs"] if r["kind"] == "check" and r["doomed"] and r["feedback_valid"]]
    assert not bad, [(r["decl"], r["step"], r["doom_reason"], r["source"][:120]) for r in bad]
