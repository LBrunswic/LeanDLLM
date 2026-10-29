"""WP-S3: `v5e_verify.plan_calls` / `verify(packing=)` — which module chunks share a `rowcheck` call.

The K7 campaign's tree/seed1 verify (102,216 distinct candidates, 653 modules, 107 calls) ran ~70 min
per call on ONE oracle worker through slow modules, because the `module` plan lines a module's chunks up
in consecutive calls and a call ends with its slowest module. `heavy` packs big chunks of different
modules together (first-fit decreasing). Asserted here, without Lean, against a FAKE `rowcheck` whose
worker dies for every module chunk that carries a `poison` candidate — so the bisect runs, and runs on
DIFFERENT batches under each packing:
  * the `module` plan is the pre-WP-S3 one, request for request (a copy of the old loop is the oracle);
  * both plans keep every constraint: chunk size, one family per call, at most one chunk of a module
    per call, `max_requests`, each request exactly once;
  * `heavy` needs no more calls than `module`, and on a K7-shaped job about the largest module's chunk
    count;
  * the verdict LIST — and so the verdict file's bytes — is identical under both packings, and equals
    checking every candidate alone (the poison unverified, or rejected as a timeout under
    `--timeout-verdict rejected`);
  * the CLI flag defaults to `module` and the meta names a non-default packing only.
"""
from __future__ import annotations

import argparse
import random
from collections import Counter

import pytest

from scmd.lean import v5e_verify as VV


class FakeCheck:
    """`rowcheck` stand-in: `:= ok…` is accepted (alpha), anything else is an elab error, and EVERY
    request of a module whose chunk in this call carries `:= poison…` comes back `module_failed`
    (a worker that died), with `detail` set (e.g. `timeout`)."""

    def __init__(self, detail: str = "oom") -> None:
        self.detail = detail
        self.calls: list[int] = []

    def __call__(self, reqs):
        self.calls.append(len(reqs))
        poisoned = {r["module"] for r in reqs if r["proof"].startswith(":= poison")}
        out = []
        for r in reqs:
            if r["module"] in poisoned:
                o = {"status": "module_failed", "detail": self.detail}
            elif r["proof"].startswith(":= ok"):
                o = {"status": "alpha", "detail": ""}
            else:
                o = {"status": "elab_error", "detail": "type mismatch"}
            out.append({"id": r["id"], "module": r["module"], **o})
        return out, {"n_requests": len(reqs), "status": {}, "scmd_bench_commit": "fake"}


def _legacy_calls(reqs, max_requests, max_per_module):
    """The pre-WP-S3 packing, verbatim from `verify` at 1f72c94 — the `module` plan's oracle."""
    from collections import defaultdict
    by_mod = defaultdict(list)
    for r in reqs:
        by_mod[(VV.family_of_module(r["module"]), r["module"])].append(r)
    groups = [rs[i:i + max_per_module] for fm in sorted(by_mod)
              for rs in [by_mod[fm]] for i in range(0, len(rs), max_per_module)]
    calls = [[]]
    for g in groups:
        if calls[-1] and (len(calls[-1]) + len(g) > max_requests
                          or any(r["module"] == g[0]["module"] for r in calls[-1])
                          or VV.family_of_module(calls[-1][0]["module"]) != VV.family_of_module(g[0]["module"])):
            calls.append([])
        calls[-1].extend(g)
    return [c for c in calls if c]


MODULES = ([f"Mathlib.M{i:02d}" for i in range(14)] + [f"Init.I{i}" for i in range(4)]
           + [f"Std.S{i}" for i in range(3)] + ["P2M.Big", "Other.X"])


def _reqs(seed: int, n_max: int = 700):
    rng = random.Random(seed)
    out, rid = [], 0
    for m in MODULES:
        for _ in range(rng.choice([1, 3, 17, 40, 255, 256, 257, 513, rng.randrange(1, n_max)])):
            out.append({"id": rid, "module": m, "proof": ":= ok"})
            rid += 1
    rng.shuffle(out)
    return out


@pytest.mark.parametrize("seed", range(8))
@pytest.mark.parametrize("max_requests,max_per_module", [(20000, 256), (600, 256), (64, 16), (5, 3)])
def test_the_module_plan_is_the_pre_wp_s3_plan(seed, max_requests, max_per_module):
    reqs = _reqs(seed)
    _g, calls = VV.plan_calls(reqs, max_requests=max_requests, max_per_module=max_per_module)
    old = _legacy_calls(reqs, max_requests, max_per_module)
    assert [[r["id"] for r in c] for c in calls] == [[r["id"] for r in c] for c in old]


@pytest.mark.parametrize("packing", VV.PACKINGS)
@pytest.mark.parametrize("seed", range(8))
@pytest.mark.parametrize("max_requests,max_per_module", [(20000, 256), (600, 256), (64, 16), (5, 3)])
def test_every_plan_keeps_every_constraint(packing, seed, max_requests, max_per_module):
    reqs = _reqs(seed)
    groups, calls = VV.plan_calls(reqs, max_requests=max_requests, max_per_module=max_per_module,
                                  packing=packing)
    # each request exactly once, and the chunks are the `module` plan's chunks, unsplit
    assert sorted(r["id"] for c in calls for r in c) == sorted(r["id"] for r in reqs)
    chunk_of = {r["id"]: gi for gi, g in enumerate(groups) for r in g}
    for c in calls:
        assert len({VV.family_of_module(r["module"]) for r in c}) == 1          # one family per call
        per_mod = Counter(r["module"] for r in c)
        for m in per_mod:                                                     # at most one chunk of m
            assert len({chunk_of[r["id"]] for r in c if r["module"] == m}) == 1
        assert len(c) <= max(max_requests, max_per_module)
        assert all(len(g) <= max_per_module for g in groups)
    assert sorted(len(g) for g in groups) == sorted(
        Counter(chunk_of[r["id"]] for c in calls for r in c).values())


def test_heavy_packs_a_k7_shaped_job_into_about_its_largest_module_s_chunk_count():
    """87 of the K7 job's 653 modules exceed 256 candidates; the largest (1,056) is 5 chunks."""
    rng = random.Random(20261026)
    sizes = [1056, 1035, 756, 741, 700, 647, 633, 627] + [rng.randrange(257, 600) for _ in range(79)] \
        + [rng.randrange(1, 257) for _ in range(566)]
    reqs, rid = [], 0
    for i, n in enumerate(sizes):
        for _ in range(n):
            reqs.append({"id": rid, "module": f"Mathlib.K{i:03d}", "proof": ":= ok"})
            rid += 1
    _g, mod_calls = VV.plan_calls(reqs, packing="module")
    _g, heavy_calls = VV.plan_calls(reqs, packing="heavy")
    lower = max(-(-n // 256) for n in sizes)                                  # 5
    floor_by_size = -(-len(reqs) // 20000)
    assert len(heavy_calls) <= len(mod_calls)
    assert max(lower, floor_by_size) <= len(heavy_calls) <= max(lower, floor_by_size) + 2
    # and the heavy plan's first call starts with full chunks of several different modules
    first = heavy_calls[0]
    assert len({r["module"] for r in first[:256 * 4]}) == 4


def _cands(seed: int):
    rng = random.Random(seed)
    cands = []
    for ti in range(30):
        m = rng.choice(MODULES[:10] + ["Init.I0", "Std.S1"])
        tgt = VV.Target(f"T{ti}", ti, m, (("s", f"T{ti}"),))
        for k in range(rng.randrange(5, 60)):
            kind = rng.choices(["ok", "no", "poison"], weights=[5, 5, 0.15])[0]
            cands.append((tgt, f":= {kind}{k} {ti}"))
            if rng.random() < 0.2:
                cands.append((tgt, f":= {kind}{k} {ti}"))                  # a duplicate draw
    return cands


@pytest.mark.parametrize("seed", range(6))
@pytest.mark.parametrize("detail,timeout_verdict", [("oom", "unverified"), ("timeout", "rejected")])
def test_the_verdicts_and_the_file_bytes_do_not_depend_on_the_packing(tmp_path, seed, detail,
                                                                       timeout_verdict):
    cands = _cands(seed)
    assert any(t.startswith(":= poison") for _g, t in cands)
    res = {}
    for packing in VV.PACKINGS:
        res[packing] = VV.verify(cands, check=FakeCheck(detail), max_requests=60, max_per_module=8,
                                 timeout_verdict=timeout_verdict, packing=packing)
    # every candidate alone: no batching at all
    alone = VV.verify(cands, check=FakeCheck(detail), max_requests=1, max_per_module=1,
                      timeout_verdict=timeout_verdict)
    rows = {k: [c.as_dict() for c in r.checked] for k, r in res.items()}
    assert rows["module"] == rows["heavy"] == [c.as_dict() for c in alone.checked]
    assert res["module"].counts() == res["heavy"].counts()
    poison = [c for c in alone.checked if c.reason and c.status == "module_failed"]
    assert poison and all(c.verdict == (VV.V_REJECTED if timeout_verdict == "rejected" else VV.V_UNVERIFIED)
                          for c in poison)
    paths = {}
    for k, r in res.items():
        paths[k] = VV.write_verdicts(tmp_path / f"{k}.jsonl", r, {"x": 1})
    assert paths["module"].read_bytes() == paths["heavy"].read_bytes()
    # the heavy plan made no more top-level calls than the module plan
    top = {k: r.log.calls - r.log.bisect_calls for k, r in res.items()}
    assert top["heavy"] <= top["module"]


def test_an_unknown_packing_is_refused():
    with pytest.raises(VV.VerifyError, match="packing"):
        VV.plan_calls([], packing="fastest")
    with pytest.raises(VV.VerifyError, match="packing"):
        VV.verify([], check=FakeCheck(), packing="fastest")


def _parse(*extra: str) -> argparse.Namespace:
    from scmd.eval import v5e_cli
    ap = argparse.ArgumentParser()
    v5e_cli.register(ap.add_subparsers(dest="cmd"))
    return ap.parse_args(["v5e-verify", "--release", "r", "--scmd-bench", "b", "--spec", "s",
                          "--draws", "d", "--out", "o", *extra])


def test_the_cli_flag_defaults_to_the_module_plan_and_the_meta_names_only_a_non_default():
    from scmd.eval import v5e_cli
    a = _parse()
    assert a.packing == "module" and v5e_cli._packing_meta(a) == {}
    h = _parse("--packing", "heavy")
    assert h.packing == "heavy" and v5e_cli._packing_meta(h) == {"packing": "heavy"}
    # a Namespace built without the field (a pre-WP-S3 caller) is the default
    assert v5e_cli._packing_meta(argparse.Namespace()) == {}
    with pytest.raises(SystemExit):
        _parse("--packing", "fastest")
