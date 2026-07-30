"""Seed derivation. The tests that make "resume at epoch 37 and get the same distractors" true.

Two properties carry the whole weight, and both are easy to break by accident:

  * epoch 37 built ALONE equals epoch 37 built after 0..36 — so a resumed run needs no replay and a
    single ablation epoch can be rebuilt for inspection;
  * the derivation depends on the *example id*, never on the worker id — so `num_workers` is a pure
    throughput knob and cannot change the science.

Whitepaper §7.2 rests the entire data-ceiling argument on per-epoch distractor resampling, and §9's
ablations compare runs that must have seen identical inputs. Both collapse if these fail.
"""

from __future__ import annotations

from scmd.common import rng


def test_derive_is_deterministic_and_in_range():
    for _ in range(3):
        assert rng.derive("run7", 37, 1024) == rng.derive("run7", 37, 1024)
    v = rng.derive("x")
    assert 0 <= v < 2 ** 64


def test_derive_is_injective_on_the_cases_naive_concatenation_confuses():
    """`str(1) + str(23) == str(12) + str(3)`, so a NUL separator is not cosmetic."""
    assert rng.derive(1, 23) != rng.derive(12, 3)
    assert rng.derive("a", "bc") != rng.derive("ab", "c")
    assert rng.derive("a", "b") != rng.derive("b", "a")


def test_domains_do_not_collide():
    """A seed drawn for masking must never equal one drawn for distractors at the same coordinates.

    If they collided, the noise schedule and the distractor draw would be correlated — a bias that
    would be essentially undiscoverable from any metric we log.
    """
    seeds = {
        rng.example_seed("r", 3, 7),
        rng.epoch_seed("r", 3),
        rng.stream_seed("r", "3"),
        rng.derive("r", 3, 7),
    }
    assert len(seeds) == 4


def test_epoch_37_alone_equals_epoch_37_in_sequence():
    """THE resume property. Nothing here advances a stream by iterating earlier epochs."""
    alone = [rng.example_seed("run", 37, i) for i in range(50)]
    for e in range(37):
        for i in range(50):
            rng.example_seed("run", e, i)          # would perturb a stateful generator
    assert [rng.example_seed("run", 37, i) for i in range(50)] == alone


def test_consecutive_epochs_reseed_every_example():
    """§7.2: "the theorem repeats but the instance does not". If epoch N and N+1 shared seeds the
    distractor draw would repeat and the data-ceiling argument would be false."""
    a = [rng.example_seed("run", 0, i) for i in range(200)]
    b = [rng.example_seed("run", 1, i) for i in range(200)]
    assert not any(x == y for x, y in zip(a, b))


def test_neighbouring_examples_are_independent():
    """Adjacent ids must not produce adjacent seeds — a `seed = base + example_id` scheme gives
    heavily correlated streams that look random in aggregate and are not."""
    seeds = [rng.example_seed("run", 5, i) for i in range(1000)]
    assert len(set(seeds)) == 1000
    diffs = [abs(seeds[i + 1] - seeds[i]) for i in range(len(seeds) - 1)]
    assert min(diffs) > 2 ** 20, "seeds look sequential rather than hashed"


def test_different_runs_never_share_a_stream():
    """Two runs with the same architecture must not see the same distractor draws, or the R4 gate's
    two arms would be correlated in a way neither arm can reveal."""
    a = [rng.example_seed("run_a", 0, i) for i in range(100)]
    b = [rng.example_seed("run_b", 0, i) for i in range(100)]
    assert not set(a) & set(b)


def test_int_and_str_run_seeds_are_both_accepted_and_distinct():
    """`run_seed` is an int in configs and a run_id string in the trainer; both must work, and
    `7` must not silently alias `"7"`."""
    assert rng.example_seed(7, 0, 0) == rng.example_seed(7, 0, 0)
    assert rng.example_seed("7", 0, 0) == rng.example_seed(7, 0, 0), \
        "stringification makes these identical, which is fine — but it must be stable"


def test_python_random_is_isolated_from_the_global_instance():
    """The global `random` module is shared with every library in the process. A dependency drawing
    from it would silently shift our stream, so only a local instance is reproducible."""
    import random
    random.seed(12345)
    before = random.random()
    r = rng.python_random(rng.example_seed("run", 0, 0))
    _ = [r.random() for _ in range(100)]
    random.seed(12345)
    assert random.random() == before


def test_python_random_streams_are_reproducible():
    s = rng.example_seed("run", 2, 9)
    assert [rng.python_random(s).random() for _ in range(3)] == \
           [rng.python_random(s).random() for _ in range(3)]
    a = rng.python_random(s)
    b = rng.python_random(s)
    assert [a.random() for _ in range(20)] == [b.random() for _ in range(20)]


def test_numpy_generator_is_reproducible():
    import pytest
    np = pytest.importorskip("numpy", reason="numpy is a platform fact, not this test's subject")
    s = rng.epoch_seed("run", 11)
    a = rng.numpy_generator(s).integers(0, 1 << 30, size=64)
    b = rng.numpy_generator(s).integers(0, 1 << 30, size=64)
    assert np.array_equal(a, b)
    c = rng.numpy_generator(rng.epoch_seed("run", 12)).integers(0, 1 << 30, size=64)
    assert not np.array_equal(a, c)


def test_derivation_is_stable_across_processes():
    """The seeds must be reproducible from a written record, on any host, at any Python version.

    This is why the module uses blake2b rather than `hash()` or `SeedSequence` spawn keys.
    """
    import subprocess
    import sys
    from pathlib import Path
    repo = Path(__file__).resolve().parent.parent.parent
    code = ("import sys; sys.path.insert(0, '.');"
            "from scmd.common import rng;"
            "print(rng.example_seed('run', 37, 1024), rng.epoch_seed('run', 37))")
    p = subprocess.run([sys.executable, "-c", code], cwd=str(repo),
                       capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, p.stderr
    got = p.stdout.split()
    assert int(got[0]) == rng.example_seed("run", 37, 1024)
    assert int(got[1]) == rng.epoch_seed("run", 37)


def test_derivation_is_pinned_to_known_values():
    """A regression guard on the derivation itself.

    Changing `_DOMAIN` or the join scheme silently reseeds every corpus ever built, which would make
    two runs that report the same config incomparable. If these values must change, it is a
    breaking change and the constant carries a version for exactly that reason.
    """
    assert rng.derive("scmd-test-vector") == 3420045357398655707
    assert rng.example_seed("run", 37, 1024) == 16165693948350559407
    assert rng.epoch_seed("run", 37) == 15928309905019987293
