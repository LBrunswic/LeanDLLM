"""The seed-0 file split — one definition, because three stages have to agree on it byte for byte.

S4 trains on it, S5 measures the holdout against it, and S6's `file` split must be **byte-identical**
to it or §9's whole comparison is contaminated: a tokenizer that saw an evaluation file has already
been fitted to the names it must not have memorised.

The definition is inherited, not invented. `research/scmd/measure/train_tok2.py` produced §4's
published 4.809 with:

    files = sorted(glob.glob(os.path.join(ROOT, "**/*.lean"), recursive=True))
    random.seed(0); random.shuffle(files)
    hold, train = files[:len(files)//20], files[len(files)//20:]

and reproducing that exactly is the only way the new artifacts are comparable to the old number.

THE TRAP: `sorted(glob.glob(...))` IS NOT `sorted(Path.rglob(...))`
──────────────────────────────────────────────────────────────────
`glob` returns strings and sorts them as strings; `Path.rglob` returns paths and sorts them
component-wise. They disagree the first time a directory name is a prefix of a sibling file name —
`Algebra/Algebra/Hom.lean` against `Algebra/Algebra/Hom/Rat.lean`, at index 12 of mathlib's 8,169 —
because `'.'` (0x2E) sorts before `'/'` (0x2F) as a character but after it as a boundary.

The two orders contain the same 8,169 files, so every count downstream is identical and nothing
looks wrong. But `random.shuffle` consumes order, so the holdouts differ by **34 of 408 files**
(8.3%) [m]. `scmd.lean.corpus.corpus_files` uses `rglob` — correctly, it has no seeded shuffle
downstream — which is precisely why this module does not call it.
"""

from __future__ import annotations

import glob
import hashlib
import os
import random
from pathlib import Path
from typing import Final, NamedTuple

#: `len(files) // 20`. Not "5%" — the floor matters: 8169 // 20 = 408, and `round(8169 * 0.05)` is
#: 408 too, but only by luck of this corpus size.
HOLDOUT_DIVISOR: Final[int] = 20
SPLIT_SEED: Final[int] = 0

#: The corpus subtree, matching `scmd.lean.corpus.CORPUS_SUBDIR`. Duplicated here rather than
#: imported so `scmd.tok` does not depend on `scmd.lean` for a string; the test asserts they agree.
CORPUS_SUBDIR: Final[str] = "Mathlib"


class Split(NamedTuple):
    """The two file lists, in the order the shuffle produced them."""

    train: tuple[Path, ...]
    holdout: tuple[Path, ...]

    @property
    def sha256(self) -> str:
        """Content-free identity of the split: the sorted holdout basenames, hashed.

        Sorted rather than shuffled, so it identifies the *partition* and not the draw order — S6
        compares partitions, and a reordering that kept the same files would be a false alarm.
        """
        return hashlib.sha256(
            "\n".join(sorted(p.name for p in self.holdout)).encode("utf-8")).hexdigest()

    def assert_disjoint(self) -> None:
        both = set(self.train) & set(self.holdout)
        if both:
            raise ValueError(f"{len(both)} file(s) in both halves, e.g. {sorted(both)[0]}")


def corpus_files_glob_order(mathlib_root: str | Path, *, subdir: str = CORPUS_SUBDIR) -> list[str]:
    """The corpus in `sorted(glob.glob(...))` order — the order the seed-0 shuffle was drawn from."""
    root = Path(mathlib_root) / subdir
    if not root.is_dir():
        raise FileNotFoundError(
            f"{root} is not a directory. `mathlib_root` must be the mathlib PACKAGE root (the "
            f"directory containing {subdir}/), not the {subdir}/ subtree itself.")
    return sorted(glob.glob(os.path.join(str(root), "**", "*.lean"), recursive=True))


def seed0_split(mathlib_root: str | Path, *, subdir: str = CORPUS_SUBDIR) -> Split:
    """The 7,761 / 408 split §4's holdout figures are measured on."""
    files = corpus_files_glob_order(mathlib_root, subdir=subdir)
    rng = random.Random(SPLIT_SEED)
    rng.shuffle(files)
    cut = len(files) // HOLDOUT_DIVISOR
    split = Split(tuple(Path(f) for f in files[cut:]), tuple(Path(f) for f in files[:cut]))
    split.assert_disjoint()
    return split
