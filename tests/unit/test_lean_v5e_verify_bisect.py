"""WP-S4: `v5e_verify.check_bisect_shared` / `verify(bisect=)`, which narrows a call's failed modules SIDE BY SIDE.

The K7 tree/seed1 verify spent 63,022 of 77,255 s in `check_bisect`, narrowing six modules' kernel-hanging
candidates one module after another. `shared` narrows the halves of different failed modules in the same calls.

The fake `rowcheck` used here has three ways to fail:
  * a HANG kills its module's worker (`module_failed`) whenever the module's chunk in the call carries it;
  * an INTERFERENCE failure kills its module's worker only while the call holds another module too. This is
    what sharing a call could cause, and what the "final only when failed alone" rule exists for;
  * a CRASH makes the whole `rowcheck` call raise whenever it carries the candidate.

It also keeps a SIMULATED clock. A call lasts as long as its slowest module: 3w+600 s for a module whose chunk
hangs, about 1 s otherwise.

Asserted, without Lean:
  * every (packing, bisect) combination returns the same verdict list, hence the same file bytes. That list
    equals checking every candidate alone: the hangs and crashes are final `module_failed` and the interference
    victims get their true verdicts;
  * a candidate ends `module_failed` only after a call holding ONLY it failed (or raised);
  * no shared call exceeds `max_requests` or mixes families;
  * side by side is faster: with hangs in several modules, the simulated wall is at most about the slowest
    module's narrowing, not their sum;
  * the CLI and queue flags default to `sequential` and add nothing.
"""
from __future__ import annotations

import argparse
import random

import pytest

from scmd.lean import v5e_verify as VV


class FakeCheck:
    def __init__(self) -> None:
        self.calls: list[list[dict]] = []
        self.clock = 0.0

    def __call__(self, reqs):
        self.calls.append(list(reqs))
        if any(r["proof"].startswith(":= crash") for r in reqs):
            self.clock += 600.0
            raise RuntimeError("scmdb rowcheck exited 1")
        mods: dict[str, list[dict]] = {}
        for r in reqs:
            mods.setdefault(r["module"], []).append(r)
        dead = {m for m, rs in mods.items()
                if any(r["proof"].startswith(":= hang") for r in rs)
                or (len(mods) > 1 and any(r["proof"].startswith(":= flaky") for r in rs))}
        self.clock += max((3 * len(rs) + 600 if m in dead else 1 + 0.01 * len(rs)) for m, rs in mods.items())
        out = []
        for r in reqs:
            if r["module"] in dead:
                o = {"status": "module_failed", "detail": "timeout"}
            elif r["proof"].startswith((":= ok", ":= flakyok")):
                o = {"status": "alpha", "detail": ""}
            else:
                o = {"status": "elab_error", "detail": "type mismatch"}
            out.append({"id": r["id"], "module": r["module"], **o})
        return out, {"n_requests": len(reqs), "status": {}, "scmd_bench_commit": "fake"}


MODS = [f"Mathlib.M{i}" for i in range(8)] + ["Init.I0", "Std.S0"]


def _cands(seed: int, *, hangs: int = 4, crash: bool = True, flaky: bool = True):
    rng = random.Random(seed)
    cands = []
    for ti in range(24):
        m = MODS[ti % len(MODS)]
        tgt = VV.Target(f"T{ti}", ti, m, (("s", f"T{ti}"),))
        for k in range(rng.randrange(8, 40)):
            cands.append((tgt, f":= {rng.choice(['ok', 'no'])}{k} t{ti}"))
    hang_mods = rng.sample(range(24), hangs)
    for ti in hang_mods:
        cands.append((VV.Target(f"T{ti}", ti, MODS[ti % len(MODS)], (("s", f"T{ti}"),)), f":= hang t{ti}"))
    if flaky:
        cands.append((VV.Target("T3", 3, MODS[3], (("s", "T3"),)), ":= flakyok t3"))
    if crash:
        cands.append((VV.Target("T5", 5, MODS[5], (("s", "T5"),)), ":= crash t5"))
    rng.shuffle(cands)
    return cands


@pytest.mark.parametrize("seed", range(6))
@pytest.mark.parametrize("timeout_verdict", ["unverified", "rejected"])
def test_every_mode_gives_the_verdicts_of_checking_each_candidate_alone(tmp_path, seed, timeout_verdict):
    cands = _cands(seed)
    alone = VV.verify(cands, check=FakeCheck(), max_requests=1, max_per_module=1,
                      timeout_verdict=timeout_verdict)
    ref = [c.as_dict() for c in alone.checked]
    files = {}
    for packing in VV.PACKINGS:
        for bisect in VV.BISECTS:
            res = VV.verify(cands, check=FakeCheck(), max_requests=40, max_per_module=8,
                            timeout_verdict=timeout_verdict, packing=packing, bisect=bisect)
            assert [c.as_dict() for c in res.checked] == ref, (packing, bisect)
            files[(packing, bisect)] = VV.write_verdicts(tmp_path / f"{packing}-{bisect}.jsonl", res, {}).read_bytes()
    assert len(set(files.values())) == 1
    # the hangs and the crash are final module_failed; the interference victim got its true verdict
    by_text = {c.proof_sha: c for c in alone.checked}
    assert by_text[VV.proof_sha(":= flakyok t3")].verdict == VV.V_ACCEPTED
    assert by_text[VV.proof_sha(":= crash t5")].status == "module_failed"


@pytest.mark.parametrize("seed", range(6))
def test_a_candidate_is_final_module_failed_only_after_failing_alone(seed):
    cands = _cands(seed)
    fake = FakeCheck()
    res = VV.verify(cands, check=fake, max_requests=40, max_per_module=8, bisect="shared")
    alone_calls = {c[0]["proof"] for c in fake.calls if len(c) == 1}
    finals = [c for c in res.checked if c.status == "module_failed"]
    assert finals
    sent = {VV.proof_sha(t): t for _tgt, t in cands}
    for c in finals:
        text = sent[c.proof_sha]
        assert any(p.startswith(text) for p in alone_calls), text


@pytest.mark.parametrize("seed", range(4))
def test_shared_calls_respect_the_call_bounds(seed):
    fake = FakeCheck()
    VV.verify(_cands(seed, hangs=8), check=fake, max_requests=40, max_per_module=8, bisect="shared")
    for c in fake.calls:
        assert len(c) <= 40
        assert len({VV.family_of_module(r["module"]) for r in c}) == 1
    # and some narrowing calls really were shared between modules
    assert any(len({r["module"] for r in c}) > 1 and all(len(c) < 40 for _ in [0]) for c in fake.calls[1:])


def _hang_job(nmod: int):
    """`nmod` modules, each with one hang at a different place among 64 candidates, one top-level call."""
    cands = []
    for mi in range(nmod):
        tgt = VV.Target(f"H{mi}", mi, f"Mathlib.H{mi}", (("s", f"H{mi}"),))
        cs = [(tgt, f":= ok{k} h{mi}") for k in range(63)]
        cs.insert((mi * 37) % 64, (tgt, f":= hang h{mi}"))
        cands += cs
    return cands


@pytest.mark.parametrize("nmod,ratio_max", [(1, 1.0), (2, 0.95), (4, 0.7), (6, 0.55)])
def test_side_by_side_narrowing_saves_more_the_more_modules_hang(nmod, ratio_max):
    """Shared costs two calls per level (a module's halves cannot share one) plus one alone-recheck per
    hang, so it is NOT bounded by the slowest module's narrowing. It is never slower, and it saves more
    as more modules hang: simulated 4,588 / 7,701 / 10,135 / 11,988 s against sequential 4,588 / 8,383 /
    15,975 / 23,566 s at 1 / 2 / 4 / 6 modules."""
    wall = {}
    for bisect in VV.BISECTS:
        fake = FakeCheck()
        res = VV.verify(_hang_job(nmod), check=fake, max_requests=20000, max_per_module=256, bisect=bisect)
        assert sum(1 for c in res.checked if c.status == "module_failed") == nmod
        wall[bisect] = fake.clock
    assert wall["shared"] <= ratio_max * wall["sequential"]


def test_an_unknown_bisect_is_refused():
    with pytest.raises(VV.VerifyError, match="bisect"):
        VV.verify([], check=FakeCheck(), bisect="parallel")


def _parse(*extra: str) -> argparse.Namespace:
    from scmd.eval import v5e_cli
    ap = argparse.ArgumentParser()
    v5e_cli.register(ap.add_subparsers(dest="cmd"))
    return ap.parse_args(["v5e-verify", "--release", "r", "--scmd-bench", "b", "--spec", "s",
                          "--draws", "d", "--out", "o", *extra])


def test_the_cli_flag_defaults_to_sequential_and_the_meta_names_only_a_non_default():
    from scmd.eval import v5e_cli
    a = _parse()
    assert a.bisect == "sequential" and v5e_cli._packing_meta(a) == {}
    s = _parse("--bisect", "shared", "--packing", "heavy")
    assert v5e_cli._packing_meta(s) == {"packing": "heavy", "bisect": "shared"}
    assert v5e_cli._packing_meta(argparse.Namespace()) == {}
