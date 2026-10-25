"""WP-M X2-12: the two ambient-baseline tests that read the S17 candidate dump are `measure` tier and
find it through the host config, never through a path written for one machine.

They had `/media/maxbrain/DATA/...` (the laptop's `data_root`) written in and `pytest.skip` when it
was absent, so on node1 — which has the dump at its own `data_root` — they skipped on every run,
inside the unit tier, as if passing. A selected test whose input is missing must fail, and a test
that needs `$data_root` belongs to the `measure` tier (conftest's tiers, not skips).
"""
from __future__ import annotations

import inspect

import tests.unit.test_measure_ambient_baseline as M

DUMP_READERS = ("test_the_ambient_reachable_and_ambient_complement_populations_differ_by_20x",
                "test_the_battery_is_not_something_the_corpus_ever_asked_the_model_to_learn")


def test_the_dump_readers_are_measure_tier_and_read_the_dump_under_the_hosts_data_root():
    for name in DUMP_READERS:
        fn = getattr(M, name)
        assert "pytestmark" in vars(fn), f"{name} carries no tier marker: it runs in the unit tier"
        assert "measure" in {m.name for m in vars(fn)["pytestmark"]}, name
        assert "host_cfg" in inspect.signature(fn).parameters, f"{name}: the dump is not resolved " \
                                                                "through the host config"
    src = inspect.getsource(M)
    assert "/media/" not in src, "a host's absolute path is written into the module"
    assert "pytest.skip(" not in src, "a missing dump must fail a selected test, not skip it"
