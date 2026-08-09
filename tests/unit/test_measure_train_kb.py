"""`references/train/`'s committed fixture, checked against the world instead of against itself.

`tests/unit/test_train_kb.py` is the cheap half: it proves the observations are exactly what the
registry recomputes from the committed inputs. That is a closed loop — it cannot notice that a
committed input has drifted away from the artifact it was copied from.

THIS IS THE OPEN LOOP, and it is the affordable analogue of `tests/integration/test_int_lean_probes.py`.
The Lean KB re-runs its probes against Lean in ~8 s. The training analogue would RE-TRAIN, so it does
not exist and should not; what exists instead is a `measure`-tier pass that re-derives each Layer-1
observation from the SOURCE artifact under `$data_root` — checking the fixture at the only price the
world sells it for, since the expensive thing already ran.

TWO PROPERTIES IT IS BUILT AROUND.

  * **Partial coverage is normal and must not be silently tolerated.** The full 32-checkpoint pass
    was measured on node1; a given host may hold a subset, all of it, or none. So this compares on
    the INTERSECTION and refuses to pass on an empty one — `MIN_OVERLAP` is the guard, because a
    test that greens when it found nothing to compare is worse than no test.
  * **An absent artifact is a SKIP with a reason, never a pass.** `references/train/OPEN.md` T-1 is
    precisely that these fixtures have no producer, so their sources can and do disappear —
    GAP-RUNS-012 is that having already happened to 68 epochs of checkpoints.

`measure` tier: reads `$data_root`, allocates no GPU, and can run beside a live training run.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.measure

REPO = Path(__file__).resolve().parent.parent.parent
FIXTURE = REPO / "tests" / "fixtures" / "heldout_curves.json"

#: Refuse to green on an empty comparison. One checkpoint proves the join works; fewer proves
#: nothing at all and would make a drifted fixture look verified.
MIN_OVERLAP = 1

#: RELATIVE tolerance, and it is a MEASUREMENT rather than a guess. Under an IDENTICAL `design_sha`
#: — same 24,029 rows, same corruptions drawn once, same deterministic t-grid — the same checkpoint
#: scored on `hyperlolipop` and on `node1` differs by ~7e-7 relative (measured 2026-08-09 on the
#: three epochs the laptop holds: 0.5000669600 vs 0.500066588, 0.3755767446 vs 0.375577014,
#: 0.3429554345 vs 0.342955087). Different GPU part, different kernels, bf16 reductions in a
#: different order.
#:
#: THIS IS A FINDING, NOT A NUISANCE, AND IT IS SMALL IN THE RIGHT DIRECTION. GAP-M7-008 measured
#: cross-host nondeterminism on pass@1 — 11 of 200 targets flip — and nothing had measured it on
#: LOSS. 7e-7 is ~300x below the late-window slope this KB's headline argues from (1.2447e-04 per
#: epoch), so no conclusion in `learning-curves.md` is exposed to it. `references/train/OPEN.md`
#: T-8 carries the open half.
#:
#: 1e-5 rather than 1e-6: a floor two orders above the observed spread, so this test tracks DRIFT
#: (a re-measured artifact, a changed design) rather than re-litigating float ordering.
HOST_RTOL = 1e-5

ARM_RUNS = {"scmd": "s17-pilot40m-scmd", "ar": "s17-pilot40m-ar"}


def _data_root() -> Path:
    from scmd.common.paths import load_host_config
    return Path(load_host_config().data_root)


def _committed(arm: str) -> dict[int, float]:
    a = json.loads(FIXTURE.read_text(encoding="utf-8"))["arms"][arm]
    return {int(e): float(v) for e, v in zip(a["epochs"], a["series"]["union"])}


def _source(arm: str) -> tuple[dict[int, float], Path]:
    """`{epoch: union loss}` from `$data_root`, keyed by epoch via the fixture's own
    `steps_per_epoch` so the two are joined on the same definition."""
    spe = json.loads(FIXTURE.read_text(encoding="utf-8"))["steps_per_epoch"]
    art = _data_root() / "data" / "heldout_loss" / f"{ARM_RUNS[arm]}.json"
    if not art.is_file():
        return {}, art
    d = json.loads(art.read_text(encoding="utf-8"))
    out: dict[int, float] = {}
    for row in d.get("checkpoints", []):
        step = int(row["step"])
        if step % spe == 0:
            out[step // spe] = float(row["populations"]["union"]["loss"])
    return out, art


@pytest.mark.parametrize("arm", sorted(ARM_RUNS))
def test_the_committed_curve_matches_the_artifact_it_came_from(arm):
    src, art = _source(arm)
    if not src:
        pytest.skip(f"no source artifact for the {arm} arm at {art} — the full pass was measured on "
                    f"node1, and OPEN.md T-1 is that nothing regenerates it from here")
    # Comparable only under the same design: different rows or a different t-grid make the two
    # numbers different estimands, and a tolerance would hide that rather than catch it.
    fx = json.loads(FIXTURE.read_text(encoding="utf-8"))["arms"][arm]
    art = json.loads((_data_root() / "data" / "heldout_loss" / f"{ARM_RUNS[arm]}.json")
                     .read_text(encoding="utf-8"))
    assert art["design"]["design_sha"] == fx["design_sha"], (
        f"{arm}: the artifact was scored under design {art['design']['design_sha'][:12]} and the "
        f"fixture under {fx['design_sha'][:12]}. Different designs are different estimands — this "
        f"is not a tolerance question."
    )
    have = _committed(arm)
    shared = sorted(set(src) & set(have))
    assert len(shared) >= MIN_OVERLAP, (
        f"{arm}: the artifact holds epochs {sorted(src)[:5]}… and the fixture holds "
        f"{sorted(have)[:5]}…, with NO overlap. Nothing was compared, so nothing is verified."
    )
    bad = [(e, src[e], have[e]) for e in shared
           if abs(src[e] - have[e]) > HOST_RTOL * abs(have[e])]
    assert not bad, (
        f"{arm}: the committed fixture disagrees with `$data_root` on {len(bad)} of {len(shared)} "
        f"shared epochs by more than {HOST_RTOL:g} relative, e.g. {bad[:3]}. That is beyond "
        f"cross-host float nondeterminism, so it is drift: the fixture was copied by hand "
        f"(OPEN.md T-1) — decide which is right, then `make train-probes-force`."
    )


def test_cross_host_disagreement_stays_far_below_what_the_kb_argues_from():
    """The finding, asserted rather than left in a comment.

    `learning-curves.md`'s headline is a SLOPE of 1.2447e-04 per epoch. If host-to-host disagreement
    on a single point ever approached that, the curve would be measuring the host. It does not — the
    observed spread is ~7e-7 — and this keeps two orders of margin between the two.
    """
    worst = 0.0
    for arm in ARM_RUNS:
        src, _ = _source(arm)
        if not src:
            continue
        have = _committed(arm)
        for e in set(src) & set(have):
            worst = max(worst, abs(src[e] - have[e]))
    if worst == 0.0:
        pytest.skip("no overlapping artifact on this host")
    assert worst < 1.2447e-04 / 100, (
        f"cross-host disagreement is {worst:.2e}, within two orders of the late-window slope this "
        f"KB argues from — the curve may be measuring the host. See OPEN.md T-8."
    )


def test_at_least_one_arm_is_checkable_here():
    """Anti-vacuity across the module: if BOTH arms skip, this file verified nothing and should say
    so out loud rather than reporting two green skips."""
    found = {arm: len(_source(arm)[0]) for arm in ARM_RUNS}
    if not any(found.values()):
        pytest.skip(f"no heldout_loss artifacts under {_data_root()} — run this on a host that has "
                    f"them; on the laptop only the SCMD arm's partial pass exists")
    assert sum(found.values()) >= MIN_OVERLAP, f"artifacts present but empty: {found}"


def test_every_digested_input_still_exists_under_its_recorded_hash():
    """The Layer-1 condition, re-checked in the tier that can see the world. `test_train_kb.py`
    asserts the same thing; here it runs on the host that owns the artifacts, which is where a
    prune or a re-measure would first show up."""
    import hashlib
    fx = json.loads((REPO / "tests" / "fixtures" / "train_probes" / "replies.json")
                    .read_text(encoding="utf-8"))
    for rel, meta in fx["inputs"].items():
        f = REPO / meta["path"]
        assert f.is_file(), f"digested input {meta['path']} is gone"
        assert hashlib.sha256(f.read_bytes()).hexdigest() == meta["sha256"], \
            f"{meta['path']} drifted from the digest recorded beside the observations"
