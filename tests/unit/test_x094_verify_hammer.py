"""X-094 WP-X4 (LeanDLLM side): what `scmd.lean.v5e_verify` does with the hammer oracle's answers, against a
FAKE `rowcheck` (no Lean):

  * `time_limit` (scmd-bench x094/hammer-*'s per-request limit) is UNVERIFIED under either
    `timeout_verdict`, never accepted and never a rejection, and its verdict row keeps the status;
  * it is INERT for every other status: `classify` answers them exactly as before (the cases are the
    statuses every earlier verdict file holds), and a pass whose oracle never says `time_limit` writes
    the same verdict file;
  * a call's summary keeps the hammer oracle's new keys when present, and is the old nine-key record
    when they are absent (so the meta of every earlier pass is unchanged);
  * the oracle's captured messages (and a cut's record) go to a `.messages.jsonl` sidecar, never into
    the verdict row; no messages, no sidecar and no meta key.
"""
from __future__ import annotations

import json

import pytest

from scmd.lean import v5e_verify as VV

T1 = VV.Target("A.foo", 1, "M.A", (("s", "A"), ("s", "foo")))
T2 = VV.Target("B.bar", 2, "M.B", (("s", "B"), ("s", "bar")))

OLD_SUMMARY_KEYS = ("n_requests", "n_modules", "status", "modules_failed", "modules_retried", "wall_s",
                    "scmd_bench_commit", "spec", "caps_gb")
HAMMER_SUMMARY = {"extra_imports": {"digest": "d" * 64, "imports": ["Hammer", "X094.Select.Cloud"]},
                  "profile": {"path": "/p.json", "sha256": "s" * 64, "via": "env"},
                  "request_limit": {"limit_s": 65.0, "n_cut": 1, "n_final": 1},
                  "load": {"loadavg_start": [1.0, 1.0, 1.0]}, "unjudged": {"time_limit": 1, "module_failed": 0},
                  "capture_messages": True}


class FakeCheck:
    """Accepts `:= ok…`, CUTS `:= hang…` (`time_limit`, as the hammer oracle answers a request it cut),
    rejects anything else; `messages` attaches a captured message to every answer; `summary_extra` is
    merged into the call's summary."""

    def __init__(self, messages: bool = False, summary_extra: dict | None = None) -> None:
        self.messages = messages
        self.summary_extra = summary_extra or {}

    def __call__(self, reqs):
        out = []
        for r in reqs:
            if r["proof"].startswith(":= ok"):
                o = {"status": "alpha", "detail": ""}
            elif r["proof"].startswith(":= hang"):
                o = {"status": "time_limit", "detail": "no verdict within the 65 s per-request limit",
                     "time_limit_s": 65.0, "cut": {"id": r["id"], "open_s": 65.2, "loadavg": [3.0, 2.0, 1.0],
                                                   "workers_running": 4},
                     "rerun_alone": {"id": r["id"], "open_s": 65.1}}
            else:
                o = {"status": "elab_error", "detail": "type mismatch"}
            if self.messages:
                o["messages"] = [{"severity": "information", "pos": [3, 6], "off": 80, "end_pos": [3, 12],
                                  "caption": "", "text": "Try this:\n\n  [apply] duper [*] {preprocessing := full}"}]
            out.append({"id": r["id"], "module": r["module"], **o})
        return out, {"n_requests": len(reqs), "n_modules": 1, "status": {}, "scmd_bench_commit": "x",
                     **self.summary_extra}


# ══ 1. time_limit is unjudged ═══════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("tv", VV.TIMEOUT_VERDICTS)
def test_time_limit_is_unverified_under_either_timeout_setting(tv):
    v, why = VV.classify({"status": "time_limit", "detail": "no verdict within the 65 s per-request limit"},
                         timeout_verdict=tv)
    assert v == VV.V_UNVERIFIED and why.startswith("time_limit: ")
    assert "time_limit" in VV.UNJUDGED_STATUSES and "time_limit" not in VV.ACCEPTED


#: (result, verdict) for every status an earlier verdict file holds, with the verdict it was given then
#: (the rules of `classify` before WP-X4: K10's `timeout` rejected either way, a singleton module timeout
#: by the setting, the target statuses unverified, the rest rejected)
BEFORE = [({"status": "alpha"}, "accepted"), ({"status": "exact"}, "accepted"),
          ({"status": "elab_error", "detail": "type mismatch"}, "rejected"),
          ({"status": "elab_error", "detail": f"{VV.AUDIT_TAG} nonstandard axioms [sorryAx]"}, "refused_axiom"),
          ({"status": "timeout", "detail": "no verdict within the 20 s per-request limit"}, "rejected"),
          ({"status": "module_failed", "detail": "timeout"}, "unverified"),
          ({"status": "module_failed", "detail": "signal_9"}, "unverified"),
          ({"status": "mismatch", "detail": "x"}, "rejected"), ({"status": "defeq", "detail": ""}, "rejected"),
          *[({"status": s, "detail": "d"}, "unverified") for s in sorted(VV.TARGET_STATUSES)]]


@pytest.mark.parametrize("res,verdict", BEFORE)
def test_classify_is_unchanged_for_every_other_status(res, verdict):
    assert VV.classify(res)[0] == verdict
    if res["status"] == "module_failed" and res["detail"] == "timeout":
        assert VV.classify(res, timeout_verdict="rejected")[0] == "rejected"


def test_a_cut_candidate_is_unverified_in_the_verdict_file_with_its_status(tmp_path):
    res = VV.verify([(T1, ":= ok"), (T1, ":= hang"), (T2, ":= nope")], check=FakeCheck())
    by = {c.proof_sha: c for c in res.checked}
    cut = by[VV.proof_sha(":= hang")]
    assert (cut.verdict, cut.status) == (VV.V_UNVERIFIED, "time_limit")
    assert res.counts() == {"accepted": 1, "rejected": 1, "unverified": 1}
    VV.write_verdicts(tmp_path / "v.jsonl", res, {})
    rows = [json.loads(x) for x in (tmp_path / "v.jsonl").read_text().splitlines()]
    assert [r for r in rows if r["status"] == "time_limit"][0]["verdict"] == "unverified"


def test_without_the_hammer_oracle_the_verdict_file_has_the_old_shape(tmp_path):
    """No `time_limit`, no messages, no new summary key: every verdict row has exactly the old keys, there
    is no sidecar and no `messages_sidecar` meta key, and every summary is the old nine-key record."""
    cands = [(T1, ":= ok"), (T1, ":= nope"), (T2, ":= ok2")]
    a = VV.verify(cands, check=FakeCheck())
    VV.write_verdicts(tmp_path / "a.jsonl", a, {"x": 1})
    rows = (tmp_path / "a.jsonl").read_text().splitlines()
    assert all(set(json.loads(r)) == {"target", "const", "module", "proof_sha", "verdict", "reason", "status"}
               for r in rows)
    meta = json.loads((tmp_path / "a.jsonl.meta.json").read_text())
    assert "messages_sidecar" not in meta and not (tmp_path / "a.jsonl.messages.jsonl").exists()
    assert all(set(s) == set(OLD_SUMMARY_KEYS) for s in meta["summaries"])   # (the meta sorts its keys)


# ══ 2. the summary's new keys ═══════════════════════════════════════════════════════════════════
def test_summary_record_keeps_the_hammer_keys_when_present_and_only_then():
    old = {"n_requests": 3, "status": {"alpha": 3}, "scmd_bench_commit": "c", "oracle": "/x", "module_timings": {}}
    assert tuple(VV.summary_record(old)) == OLD_SUMMARY_KEYS            # absent: the old record, in order
    rec = VV.summary_record({**old, **HAMMER_SUMMARY})
    assert tuple(rec)[:len(OLD_SUMMARY_KEYS)] == OLD_SUMMARY_KEYS
    assert {k: rec[k] for k in VV.SUMMARY_KEYS_OPTIONAL} == HAMMER_SUMMARY
    assert "oracle" not in rec and "module_timings" not in rec


@pytest.mark.parametrize("bisect", ["sequential", "shared"])
def test_the_verdict_meta_carries_the_hammer_provenance(tmp_path, bisect):
    res = VV.verify([(T1, ":= ok"), (T2, ":= hang")], check=FakeCheck(summary_extra=HAMMER_SUMMARY),
                    bisect=bisect, bisect_arity=2)
    VV.write_verdicts(tmp_path / "v.jsonl", res, {})
    meta = json.loads((tmp_path / "v.jsonl.meta.json").read_text())
    assert meta["summaries"] and all(s["extra_imports"]["digest"] == "d" * 64 and s["profile"]["via"] == "env"
                                     and s["request_limit"]["limit_s"] == 65.0 for s in meta["summaries"])


# ══ the messages sidecar ════════════════════════════════════════════════════════════════════════
def test_captured_messages_go_to_the_sidecar_never_into_the_verdict_row(tmp_path):
    cands = [(T1, ":= ok"), (T1, ":= hang"), (T2, ":= nope")]
    plain = VV.verify(cands, check=FakeCheck())
    withm = VV.verify(cands, check=FakeCheck(messages=True))
    VV.write_verdicts(tmp_path / "p.jsonl", plain, {})
    VV.write_verdicts(tmp_path / "m.jsonl", withm, {})
    assert (tmp_path / "p.jsonl").read_bytes() == (tmp_path / "m.jsonl").read_bytes()
    side = [json.loads(x) for x in (tmp_path / "m.jsonl.messages.jsonl").read_text().splitlines()]
    assert len(side) == 3 and all(s["messages"][0]["text"].startswith("Try this:") for s in side)
    cut = [s for s in side if s["status"] == "time_limit"][0]
    assert cut["cut"]["workers_running"] == 4 and cut["rerun_alone"]["open_s"] == 65.1
    meta = json.loads((tmp_path / "m.jsonl.meta.json").read_text())
    assert meta["messages_sidecar"]["n_rows"] == 3
    assert VV.check_sha256_sidecar(tmp_path / "m.jsonl.messages.jsonl") is not None


def test_request_ms_rides_in_the_sidecar_only_beside_captured_messages(tmp_path):
    """An oracle that times every request (`request_ms`, scmd-bench's v6 lineage) adds it to a sidecar row
    that exists for its messages, and never makes a sidecar appear on its own."""
    class Timed(FakeCheck):
        def __call__(self, reqs):
            out, summ = super().__call__(reqs)
            return [{**o, "request_ms": 1234} for o in out], summ

    cands = [(T1, ":= ok"), (T2, ":= nope")]
    VV.write_verdicts(tmp_path / "t.jsonl", VV.verify(cands, check=Timed()), {})
    VV.write_verdicts(tmp_path / "p.jsonl", VV.verify(cands, check=FakeCheck()), {})
    assert not (tmp_path / "t.jsonl.messages.jsonl").exists()
    assert (tmp_path / "t.jsonl").read_bytes() == (tmp_path / "p.jsonl").read_bytes()
    VV.write_verdicts(tmp_path / "m.jsonl", VV.verify(cands, check=Timed(messages=True)), {})
    side = [json.loads(x) for x in (tmp_path / "m.jsonl.messages.jsonl").read_text().splitlines()]
    assert [s["request_ms"] for s in side] == [1234, 1234]
