"""The seed-0 split — and the ordering trap that would move it without moving any count.

S4 trains on this partition, S5 measures on it, S6 must reproduce it byte-identically. Three
stages, one definition, and a failure mode that no count would reveal: a differently-ordered input
list yields the same 8,169 files, the same 7,761/408 sizes, and a different 408.
"""

from __future__ import annotations

import glob
import os
import random
from pathlib import Path

import pytest

from scmd.tok.split import (CORPUS_SUBDIR, HOLDOUT_DIVISOR, SPLIT_SEED, Split,
                            corpus_files_glob_order, seed0_split)


def _tree(root: Path, names: list[str]) -> None:
    for n in names:
        p = root / CORPUS_SUBDIR / n
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"-- {n}\n", encoding="utf-8")


#: The real collision, from mathlib: a directory whose name is a prefix of a sibling file's name.
COLLIDING = ["Algebra/Algebra/Hom.lean", "Algebra/Algebra/Hom/Rat.lean",
             "Algebra/Algebra/Equiv.lean", "Algebra/Ring.lean", "Analysis/Normed.lean"]


def test_glob_order_and_rglob_order_are_not_the_same_list(tmp_path):
    """`'.'` (0x2E) sorts before `'/'` (0x2F) as a character and after it as a path boundary.

    This is the entire bug. Both lists contain the same files, so every count downstream matches
    and nothing looks wrong until the seeded shuffle turns order into membership.
    """
    _tree(tmp_path, COLLIDING)
    root = tmp_path / CORPUS_SUBDIR
    as_glob = corpus_files_glob_order(tmp_path)
    as_rglob = [str(p) for p in sorted(root.rglob("*.lean"))]
    assert set(as_glob) == set(as_rglob), "same files"
    assert as_glob != as_rglob, "different order — that is what makes this worth a test"
    assert as_glob.index(str(root / "Algebra/Algebra/Hom.lean")) < \
        as_glob.index(str(root / "Algebra/Algebra/Hom/Rat.lean"))


def test_the_split_is_reproduced_from_the_inherited_four_lines(tmp_path):
    """Byte-for-byte against `research/scmd/measure/train_tok2.py`, which produced §4's 4.809."""
    _tree(tmp_path, [f"D{i // 10}/F{i}.lean" for i in range(200)] + COLLIDING)
    split = seed0_split(tmp_path)

    files = sorted(glob.glob(os.path.join(str(tmp_path / CORPUS_SUBDIR), "**", "*.lean"),
                             recursive=True))
    random.seed(SPLIT_SEED)
    random.shuffle(files)
    cut = len(files) // HOLDOUT_DIVISOR
    assert [str(p) for p in split.holdout] == files[:cut]
    assert [str(p) for p in split.train] == files[cut:]


def test_the_module_level_rng_and_a_dedicated_one_draw_the_same_shuffle(tmp_path):
    """`random.Random(0)` vs `random.seed(0)` — the same Mersenne Twister, asserted not assumed."""
    _tree(tmp_path, [f"D{i // 7}/F{i}.lean" for i in range(120)])
    files = corpus_files_glob_order(tmp_path)
    a = list(files)
    random.Random(SPLIT_SEED).shuffle(a)
    b = list(files)
    random.seed(SPLIT_SEED)
    random.shuffle(b)
    assert a == b


def test_the_two_halves_are_disjoint_and_cover_everything(tmp_path):
    _tree(tmp_path, [f"D{i // 5}/F{i}.lean" for i in range(100)])
    split = seed0_split(tmp_path)
    assert not set(split.train) & set(split.holdout)
    assert len(split.train) + len(split.holdout) == 100
    assert len(split.holdout) == 100 // HOLDOUT_DIVISOR


def test_the_split_hash_identifies_the_partition_and_not_the_draw_order():
    a = Split(train=(Path("t/a.lean"),), holdout=(Path("h/x.lean"), Path("h/y.lean")))
    b = Split(train=(Path("t/a.lean"),), holdout=(Path("h/y.lean"), Path("h/x.lean")))
    assert a.sha256 == b.sha256, "S6 compares partitions; a reordering is not a difference"
    c = Split(train=(Path("t/a.lean"),), holdout=(Path("h/x.lean"), Path("h/z.lean")))
    assert a.sha256 != c.sha256


def test_an_overlapping_split_is_refused():
    p = Path("m/x.lean")
    with pytest.raises(ValueError, match="both halves"):
        Split(train=(p,), holdout=(p,)).assert_disjoint()


def test_the_corpus_subdir_agrees_with_m1s():
    """Two constants, one meaning. They are separate so `scmd.tok` need not import `scmd.lean`."""
    from scmd.lean.corpus import CORPUS_SUBDIR as M1_SUBDIR
    assert CORPUS_SUBDIR == M1_SUBDIR


def test_a_missing_corpus_root_says_what_it_wanted(tmp_path):
    with pytest.raises(FileNotFoundError, match="PACKAGE root"):
        seed0_split(tmp_path)


# ── the real corpus ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.measure
def test_the_real_split_is_7761_and_408_with_the_committed_hash(host_cfg):
    """The number the cards claim, re-derived from mathlib on whichever host runs `measure`."""
    import json
    from scmd.tok.artifacts import artifact
    split = seed0_split(host_cfg.lean.mathlib_root)
    assert (len(split.train), len(split.holdout)) == (7761, 408)
    card = json.loads(artifact("ms32k").card_path.read_text(encoding="utf-8"))
    assert split.sha256 == card["split_sha256"], \
        "this host's mathlib produces a different partition than the artifact was trained on"
