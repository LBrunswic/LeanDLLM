"""`tools/measure/partial_verify.py` in the fast tier: a mock session and an injected verifier.

What only Lean can say — that the default verifier's labels are right, and that affinity really
elaborates each header once — is `tests/integration/test_int_partial_verify.py`'s (`lean` tier).
"""

from __future__ import annotations

import importlib.util
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import pytest

from scmd.common.schemas import MASK_ID, PAD_ID
from scmd.db.frames import frames_of
from scmd.tok.hf import LeanTokenizer
from tests.unit.test_lean_pool import MockSession

pytestmark = pytest.mark.cpu_int
REPO = Path(__file__).resolve().parents[2]
PROV = {"verifier_sha": "v", "repl_commit": "r", "mathlib_rev": "m"}


def _pv():
    spec = importlib.util.spec_from_file_location(
        "_partial_verify_under_test", REPO / "tools" / "measure" / "partial_verify.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def tok():
    return LeanTokenizer.from_artifact("ms16k")


@pytest.fixture(scope="module")
def pv():
    return _pv()


def _row(tok, decl="T.a", draw=0, text="by\n  intro x\n  simp\n  exact x"):
    body = tok.encode(text)
    ids = body + [PAD_ID] * 2
    ra = [1] + [2 + (i % 3) for i in range(len(body) - 1)] + [4, 4]
    return {"variant": "baseline", "decl": decl, "draw": draw, "ids": ids, "resolved_at": ra,
            "n_live": len(body), "base_names": []}


def _verdict(status="sorry", diagnostics=(), errors=()):
    return SimpleNamespace(status=status, verified=False, admissible=True, correct=False,
                           axioms_ok=True, n_errors=0, diagnostics=diagnostics, holes=(),
                           tactic_char_spans=(), elapsed_s=0.01, decided_at="stage2",
                           errors=errors)


def _label(n_inj, n_rep, doomed=False):
    return SimpleNamespace(n_holes_injected=n_inj, n_holes_reported=n_rep, first_error_char=None,
                           outside_base_prefix=(), doomed=doomed, feedback_valid=doomed,
                           doom_reason="elab-in-resolved-tactic" if doomed else "none",
                           error_kind="elab" if doomed else "none",
                           needs_truncation_fallback=n_inj > 0 and n_rep < n_inj)


def _items(pv, tok, rows):
    by, c = pv.build_items(rows, run_uuids=None, bases=None, tok=tok,
                           vocab_size=tok.vocab_size, done=set())
    return by, c


def test_build_items_derives_every_frame_and_skips_what_is_on_disk(pv, tok):
    r = _row(tok)
    by, c = _items(pv, tok, [r])
    n = len(frames_of(r["ids"], r["resolved_at"], r["n_live"]))
    assert c["frames"] == n and len(by["T.a"]) == n - c["refused_empty"]
    first = by["T.a"][0]
    done = {pv.resume_key({**first["key"], "step": first["step"], "render_mode": "sorry"})}
    by2, c2 = pv.build_items([r], run_uuids=None, bases=None, tok=tok,
                             vocab_size=tok.vocab_size, done=done)
    assert c2["already_on_disk"] == 1 and len(by2["T.a"]) == len(by["T.a"]) - 1


def test_the_run_uuid_makes_a_row_loadable(pv, tok):
    r = {**_row(tok), "corpus_row": 7}
    by, _ = pv.build_items([r], run_uuids={"baseline": "uu"}, bases=None, tok=tok,
                           vocab_size=tok.vocab_size, done=set())
    k = by["T.a"][0]["key"]
    assert k["run_uuid"] == "uu" and k["corpus_row"] == 7 and k["draw"] == 0


def test_base_from_refuses_two_draws_with_different_base(pv):
    pv.base_by_decl([{"decl": "a", "base_names": ["x"]}, {"decl": "a", "base_names": ["x"]}])
    with pytest.raises(SystemExit, match="different base_names"):
        pv.base_by_decl([{"decl": "a", "base_names": ["x"]}, {"decl": "a", "base_names": ["y"]}])


def test_truncated_masks_everything_from_the_first_hole(pv):
    fr = frames_of([10, 11, 12, 13], [1, 2, 1, 3], 4)[0]      # step 1: [10, M, 12, M]
    tr = pv.truncated(fr)
    assert tr.ids == (10, MASK_ID, MASK_ID, MASK_ID) and tr.mask_at == (False, True, True, True)


def test_a_chunk_memoises_by_source_and_falls_back_when_holes_go_unreached(pv, tok):
    by, _ = _items(pv, tok, [_row(tok)])
    items = by["T.a"] + by["T.a"][:1]          # a duplicate render: one Lean call, two rows
    calls = []

    def verifier(r, base, mode):
        calls.append(mode)
        return _verdict(), _label(len(r.holes), 0 if mode == "sorry" else len(r.holes))

    s = MockSession()
    got = pv.verify_chunk(s, "T.a", items, None, universe=None, timeout_s=60, worker_rss_gb=None,
                          last=True, tok=tok, vocab_size=tok.vocab_size, provenance=PROV,
                          verifier=verifier)
    modes = Counter(r["render_mode"] for r in got["recs"])
    assert modes["sorry"] == len(items) and modes["truncated-fallback"] == len(items)
    assert got["n_lean"] == len(calls) < 2 * len(items), "the (decl, source) memo did not bite"
    assert all(r["kind"] == "check" and r["verifier_sha"] == "v" for r in got["recs"])
    assert s.spent, "the target's LAST chunk retires its session"


def test_a_non_final_chunk_keeps_its_session_and_its_cache(pv, tok):
    by, _ = _items(pv, tok, [_row(tok)])
    s = MockSession()
    pv.verify_chunk(s, "T.a", by["T.a"], None, universe=None, timeout_s=60, worker_rss_gb=None,
                    last=False, tok=tok, vocab_size=tok.vocab_size, provenance=PROV,
                    verifier=lambda r, b, m: (_verdict(), _label(1, 1)))
    assert not s.spent


def test_a_verdict_with_no_lean_answer_is_infra_not_a_label(pv, tok):
    by, _ = _items(pv, tok, [_row(tok)])
    got = pv.verify_chunk(
        MockSession(), "T.a", by["T.a"][:1], None, universe=None, timeout_s=60,
        worker_rss_gb=None, last=True, tok=tok, vocab_size=tok.vocab_size, provenance=PROV,
        verifier=lambda r, b, m: (_verdict("error", errors=("timeout: 60s",)), _label(1, 0)))
    (rec,) = got["recs"]
    assert rec["kind"] == "infra" and rec["infra_error"].startswith("timeout")


def test_a_raising_verifier_is_a_row_not_a_lost_job(pv, tok):
    by, _ = _items(pv, tok, [_row(tok)])

    def boom(r, b, m):
        raise RuntimeError("REPL died")

    got = pv.verify_chunk(MockSession(), "T.a", by["T.a"][:1], None, universe=None, timeout_s=60,
                          worker_rss_gb=None, last=True, tok=tok, vocab_size=tok.vocab_size,
                          provenance=PROV, verifier=boom)
    assert got["recs"][0]["status"] == "verify-error" and got["recs"][0]["kind"] == "infra"


def test_a_dead_session_hands_the_rest_of_the_chunk_to_a_fresh_one(pv, tok):
    by, _ = _items(pv, tok, [_row(tok), _row(tok, draw=1, text="by\n  constructor\n  rfl\n  rfl")])
    items = by["T.a"]
    assert len(items) >= 2
    s = MockSession()

    def verifier(r, b, m):
        s.poisoned = "timed out after 60s"
        return _verdict("error", errors=("timeout",)), _label(1, 0)

    got = pv.verify_chunk(s, "T.a", items, None, universe=None, timeout_s=60, worker_rss_gb=None,
                          last=True, tok=tok, vocab_size=tok.vocab_size, provenance=PROV,
                          verifier=verifier)
    assert len(got["recs"]) == 1 and got["resume"] is not None
    decl, rest, last = got["resume"]
    assert decl == "T.a" and len(rest) == len(items) - 1 and last is True


def test_the_summary_reads_fire_rates_per_family_and_the_header_misses(pv):
    recs = [
        {"kind": "check", "variant": "b", "decl": "d", "draw": 0, "step": 1,
         "render_mode": "sorry", "doomed": True, "feedback_valid": True,
         "doom_reason": "inadmissible-prefix", "error_kind": "none", "n_holes_reported": 1,
         "n_holes_injected": 1, "elapsed_ms": 10, "decided_at": "stage2"},
        {"kind": "check", "variant": "b", "decl": "d", "draw": 0, "step": 2,
         "render_mode": "sorry", "doomed": False, "feedback_valid": False, "doom_reason": "none",
         "error_kind": "parse", "n_holes_reported": 0, "n_holes_injected": 1, "elapsed_ms": 30,
         "decided_at": "stage2"},
        {"kind": "infra", "status": "error", "infra_error": "timeout: x"},
    ]
    s = pv.summarise(recs, wall_s=2.0, n_lean=2, env_by_decl={"d": {"hits": 3, "misses": 1}},
                     frame_counts=Counter(frames=2))
    v = s["variants"]["b"]
    assert v["doomed_valid_frac"] == 0.5 and v["doomed_valid_by_family"] == {
        "inadmissible-prefix": 1}
    assert v["holes_underreported_frac"] == 0.5 and s["timeouts"] == 1
    assert s["header_env"] == {"targets": 1, "misses_total": 1, "misses_per_target_max": 1,
                               "hits_total": 3}
    assert s["checks_per_s"] == 1.0


def test_more_than_eight_workers_is_refused(pv, tmp_path):
    with pytest.raises(SystemExit, match="refused"):
        pv.main(["--dump", str(tmp_path / "x"), "--out", str(tmp_path / "o"), "--workers", "16"])


def test_a_branch_row_checks_only_its_own_frames(pv, tok):
    """Frames at or before the parent's step are the parent's; the ingest stores only the branch's,
    so checking them again would produce rows that match no state and refuse the whole load."""
    r = {**_row(tok), "parent_state_id": 5, "seed": 9, "parent_step": 2}
    del r["variant"], r["draw"]
    by, c = _items(pv, tok, [r])
    assert by and all(it["step"] > 2 for it in by["T.a"])
    assert all(it["key"]["parent_state_id"] == 5 and it["key"]["seed"] == 9 for it in by["T.a"])


def test_a_broken_header_is_elaborated_once_not_once_per_frame(pv, tok):
    """The s29 pilot: one target's header failed on every frame, 28 builds, five RSS trips."""
    by, _ = _items(pv, tok, [_row(tok, decl="T.broken"), _row(tok, decl="T.broken", draw=1,
                                                               text="by\n  constructor\n  rfl")])
    calls = []

    def verifier(r, b, m):
        calls.append(r.source)
        return _verdict("error", errors=("header env: header env reported errors",)), _label(1, 0)

    pv._BROKEN_HEADERS.discard("T.broken")
    got = pv.verify_chunk(MockSession(), "T.broken", by["T.broken"], None, universe=None,
                          timeout_s=60, worker_rss_gb=None, last=True, tok=tok,
                          vocab_size=tok.vocab_size, provenance=PROV, verifier=verifier)
    assert len(calls) == 1 and len(by["T.broken"]) > 1
    assert all(r["kind"] == "infra" for r in got["recs"])
    pv._BROKEN_HEADERS.discard("T.broken")


def test_the_fallback_can_be_switched_off(pv, tok):
    by, _ = _items(pv, tok, [_row(tok)])
    got = pv.verify_chunk(MockSession(), "T.a", by["T.a"], None, universe=None, timeout_s=60,
                          worker_rss_gb=None, last=True, tok=tok, vocab_size=tok.vocab_size,
                          provenance=PROV, verifier=lambda r, b, m: (_verdict(), _label(2, 0)),
                          fallback=False)
    assert {r["render_mode"] for r in got["recs"]} == {"sorry"}
