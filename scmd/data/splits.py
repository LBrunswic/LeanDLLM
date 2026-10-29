"""The three §7.3 splits, and the leakage checks that make them mean something.

A split is only evidence if nothing crosses it. §9's whole argument is that the diffusion arm and
the AR arm saw the same data and were evaluated on data neither saw — so `assert_no_leakage` runs in
the suite rather than by hand, and near-duplicate detection runs beside it, because two theorems
that differ only in a variable name are the same theorem for memorisation purposes and an exact-id
check calls them different.

THREE SPLITS, THREE DIFFERENT THINGS THEY CATCH
───────────────────────────────────────────────
* **file** — the tokenizer's own seed-0 partition, byte-identical (`scmd.tok.split`). It is the
  headline split, and its one job is that the tokenizer was never fitted to the evaluation files.
  Byte-identical is not a nicety: a tokenizer that saw an eval file has already been fitted to the
  names it must not have memorised, and the two definitions drifting apart would be invisible.
* **temporal** — held out by FILE-CREATION date, newest ≈5%. Answers a different question: can the
  model prove things written after everything it saw? `git log --diff-filter=A` over the whole
  history in ONE pass; per-declaration blame is deliberately not used, because mathlib's periodic
  `lemma` → `theorem` reformatting rewrites lines wholesale and would date a 2019 lemma to 2024.
  That is a documented deviation from §7.3's wording.
* **novel_premises** — LeanDojo's split: a test theorem must cite at least one premise no training
  theorem cites. The hardest of the three and the one §9 leans on, because winning the file split
  while losing this one is winning by memorisation.

WHY THE HOLDOUT IS NOT SAMPLED PER-DECLARATION
──────────────────────────────────────────────
All three partition FILES, not theorems. A file is the unit mathlib's authors work in: neighbouring
declarations in one file share notation, variables, `open`s and often a proof idea, so splitting
inside a file puts a theorem's near-twin on the other side of the wall. `near_duplicate_pairs`
measures how much of that survives anyway.
"""

from __future__ import annotations

import os
import re
import subprocess
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Final, Iterable, Mapping, Sequence

from scmd.common import schemas
from scmd.common.paths import CorpusSource
from scmd.tok.split import seed0_split

#: §7.3's three. Order is fixed because the manifest, the report and the eval harness all index by
#: it, and a reordering would silently re-label every committed figure.
SPLIT_NAMES: Final[tuple[str, ...]] = ("file", "temporal", "novel_premises")
#: The names a `Split` or a `split_indices` call may carry: the v2 triple above (the writers iterate
#: THAT) plus corpus v6's five held-out slices (`schemas.V6_SLICES`, WP-0 of the v6 generation).
KNOWN_SPLIT_NAMES: Final[tuple[str, ...]] = SPLIT_NAMES + schemas.V6_SLICES
#: Held-out share for the splits that are not the tokenizer's. §7.3 says ≈5%; `file` inherits
#: 408/8,169 = 4.994% from the tokenizer, and the other two match it by construction.
HOLDOUT_DIVISOR: Final[int] = 20


class SplitError(ValueError):
    """A split is not usable — an overlap, an empty side, or a missing input."""


@dataclass(frozen=True)
class Split:
    """One partition of the corpus, by declaration id."""

    name: str
    train: frozenset[str]
    test: frozenset[str]
    #: How the boundary was drawn, for the report. Free text, never parsed.
    basis: str = ""

    def __post_init__(self) -> None:
        if self.name not in KNOWN_SPLIT_NAMES:
            raise SplitError(f"unknown split {self.name!r}; known: {KNOWN_SPLIT_NAMES}")
        if not self.train or not self.test:
            raise SplitError(f"{self.name}: one side is empty "
                             f"({len(self.train)} train, {len(self.test)} test)")

    @property
    def n(self) -> int:
        return len(self.train) + len(self.test)

    @property
    def test_frac(self) -> float:
        return round(len(self.test) / self.n, 6) if self.n else 0.0

    def overlap(self) -> frozenset[str]:
        return self.train & self.test

    def as_dict(self) -> dict[str, Any]:
        # `n_overlap` is 0 for any split that survives `assert_no_leakage`, and it is written down
        # anyway. `shard.leakage_count` used to be a literal 0 wearing a comprehension
        # (`sum(1 for s in ... if False)`) on the argument that the assertion had already raised —
        # true, but it made a `do_not_proceed_if` row unreachable rather than merely satisfied, and
        # an unreachable row cannot distinguish "checked and clean" from "not checked". This is the
        # quantity that row now reads.
        return {"name": self.name, "n_train": len(self.train), "n_test": len(self.test),
                "n_overlap": len(self.overlap()),
                "test_frac": self.test_frac, "basis": self.basis}


def assert_no_leakage(splits: Iterable[Split]) -> None:
    """Raise on the first overlap. Runs in the suite, never by hand.

    `leakage_count_max = 0` is a `do_not_proceed_if`, so this is not a warning and there is no
    tolerance to tune: one theorem on both sides of a wall makes every number measured across that
    wall a number about memorisation.
    """
    for s in splits:
        both = s.overlap()
        if both:
            raise SplitError(
                f"{s.name}: {len(both)} declaration(s) in BOTH halves, e.g. {sorted(both)[:3]}")


# ══ file ═════════════════════════════════════════════════════════════════════════════════════════
def file_split(decl_files: Mapping[str, str], mathlib_root: str | Path) -> Split:
    """The tokenizer's partition, lifted from files to declarations.

    `decl_files` maps declaration id -> the absolute `.lean` path it was extracted from. The
    partition itself is `scmd.tok.split.seed0_split` and is NOT recomputed here — one definition,
    called, so "byte-identical to the tokenizer's split" is true by construction rather than by
    a test that compares two implementations and passes until one of them changes.
    """
    sp = seed0_split(mathlib_root)
    held = {str(p) for p in sp.holdout}
    train, test = set(), set()
    for decl, path in decl_files.items():
        (test if str(path) in held else train).add(decl)
    return Split(name="file", train=frozenset(train), test=frozenset(test),
                 basis=f"scmd.tok.split.seed0_split: {len(sp.holdout)} of "
                       f"{len(sp.train) + len(sp.holdout)} files, sha {sp.sha256[:16]}")


def owning_source(path: str | Path, sources: Sequence[CorpusSource]) -> CorpusSource:
    """Which source does this file belong to? LONGEST matching `package_root` wins.

    Longest-prefix rather than first-match because one source's package root can sit inside
    another's workspace — `<ws>/.lake/packages/mathlib` is under `<ws>`, which is exactly the layout
    a first-party library plus its dependencies produces.

    `package_root + subdir` FIRST, AND A ROOT ALONE CANNOT SEPARATE SIBLINGS. A `[[lean.sources]]`
    entry is a LIBRARY and a repository holds several: corpus_v3's 79 sources come out of 59 package
    roots, and 31 of them share one with at least one sibling — `Verified-zkEVM__VCVio` alone holds
    eight (`ffi`, `hashsig`, `interop`, `latticecrypto`, `latticecryptotest`, `tomathlib`,
    `vcviotest`, `vcviowidgets`), `leanprover-community__Physlib` holds `physlib`, `physlibalpha`
    and `quantuminfo`. Matching on the root alone gave every one of those libraries' files to
    whichever sibling this loop reached first, so `examples_per_source` read ZERO for twelve sources
    that had emitted thousands of rows between them, and `[S21]`'s accounting identity would have
    named all twelve UNACCOUNTED and refused a corpus that was fine. Measured on the 2026-08-18
    probe: 57 attributed sources where 67 emitted. The discriminating prefix is `<root>/<subdir>`,
    which is what a lib IS; the root-only match stays as a FALLBACK for a file that sits above every
    subdir (a package's own root module), where it is the only answer available.

    RAISES on no match, and that is the whole point of the function. The single-library code did the
    equivalent by string prefix and fell through silently: `temporal_split` computed
    `rel = f.relative_to(root) if f.startswith(root) else f`, so a file outside the one root kept its
    ABSOLUTE path, missed every key in `dates`, was treated as undated, sorted oldest, and landed in
    TRAIN. No error, no log line — a held-out-by-date file quietly training.
    """
    best: CorpusSource | None = None
    best_len = -1
    fallback: CorpusSource | None = None
    fb_len = -1
    p = str(Path(path).resolve())
    for s in sources:
        root = str(Path(s.package_root).resolve())
        if not (p == root or p.startswith(root + os.sep)):
            continue
        if len(root) > fb_len:
            fallback, fb_len = s, len(root)
        lib = str(Path(s.package_root, s.subdir).resolve()) if s.subdir else root
        if (p == lib or p.startswith(lib + os.sep)) and len(lib) > best_len:
            best, best_len = s, len(lib)
    if best is None:
        best = fallback
    if best is None:
        raise SplitError(
            f"{path} belongs to no configured corpus source "
            f"({', '.join(f'{s.name}={s.package_root}' for s in sources) or 'none configured'}). "
            "A file with no source cannot be dated, cannot be attributed, and must not be guessed at."
        )
    return best


def file_split_multi(decl_files: Mapping[str, str], sources: Sequence[CorpusSource]) -> Split:
    """Each source's own seed-0 holdout, unioned — NOT one shuffle over the concatenation.

    Per-source, because a global shuffle would renumber mathlib's holdout and
    `[S20].holdout_file_count = 408` would go red for a reason that has nothing to do with mathlib.
    Each source holding out 1/20 of its own files also keeps the holdout proportional per library
    rather than letting one large source dominate it by luck of the draw.
    """
    held: set[str] = set()
    parts: list[str] = []
    for s in sources:
        sp = seed0_split(s.package_root, subdir=s.subdir)
        held |= {str(p) for p in sp.holdout}
        parts.append(f"{s.name}: {len(sp.holdout)}/{len(sp.train) + len(sp.holdout)} sha {sp.sha256[:8]}")
    train, test = set(), set()
    for decl, path in decl_files.items():
        (test if str(path) in held else train).add(decl)
    return Split(name="file", train=frozenset(train), test=frozenset(test),
                 basis="scmd.tok.split.seed0_split per source — " + "; ".join(parts))


# ══ temporal ═════════════════════════════════════════════════════════════════════════════════════
#: `git log --format=C%aI` lines. The offset alternates are LOAD-BEARING: mathlib's entire history
#: is bot-merged in UTC, so `%aI` prints `Z` and the original `Z?$` regex matched every line it had
#: ever seen — then matched ZERO of batteries' 1,268 commits, authored by humans in `-04:00`,
#: `+10:00`, `+09:00`, and the temporal split died with "is it a git checkout?" on a perfectly good
#: checkout. A parser validated against one repo is validated against one timezone policy.
_ISO: Final[re.Pattern[str]] = re.compile(
    r"^C(\d{4}-\d{2}-\d{2}T[\d:]+(?:Z|[+-]\d{2}:\d{2})?)$")


def _utc(stamp: str) -> str:
    """An ISO stamp normalised to UTC, formatted exactly as mathlib's `Z` form.

    NORMALISED BECAUSE THE CUT COMPARES STRINGS. Lexicographic order equals chronological order
    only within a single fixed offset — `2026-06-15T01:00+10:00` is lexicographically LATER than
    `2026-06-14T23:00-04:00` and chronologically five hours EARLIER. corpus_v2 never saw the hazard
    (one repo, one offset); a multi-source cut across author timezones would quietly misorder the
    boundary. For a `Z` stamp this function is the identity byte-for-byte, which is what keeps
    mathlib's temporal split unmoved.
    """
    from datetime import timezone

    s = stamp[:-1] + "+00:00" if stamp.endswith("Z") else stamp
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return stamp
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def file_creation_dates(mathlib_root: str | Path, *, subdir: str = "Mathlib",
                        timeout_s: int = 900) -> dict[str, str]:
    """`relative path -> ISO date of the commit that ADDED it`. One `git log`, not 8,169.

    `--diff-filter=A --name-only` walks the history newest-first, so the LAST date seen for a path
    is the one that added it. The plan budgeted 0.50 s per file for a per-file invocation; one pass
    over the whole history costs seconds, and the difference is 68 minutes of process spawning.

    `--no-renames` on purpose: mathlib moves files between namespaces constantly, and following a
    rename would date `Mathlib/Order/Filter/Basic.lean` to whatever it was called in 2019. The
    question §7.3 asks is when the file at this path came into existence, which is what the
    unfollowed history answers.
    """
    root = Path(mathlib_root)
    out = subprocess.run(
        ["git", "-C", str(root), "log", "--diff-filter=A", "--name-only", "--no-renames",
         "--format=C%aI", "--", subdir],
        capture_output=True, text=True, timeout=timeout_s)
    if out.returncode != 0:
        raise SplitError(f"git log failed in {root}: {out.stderr[:300]}")
    dates: dict[str, str] = {}
    stamp = ""
    for line in out.stdout.splitlines():
        m = _ISO.match(line)
        if m:
            stamp = _utc(m.group(1))
        elif line.strip() and stamp:
            dates[line.strip()] = stamp        # newest-first, so the last write is the add
    if not dates:
        raise SplitError(f"no file-creation dates from {root}; is it a git checkout?")
    return dates


def temporal_split(decl_files: Mapping[str, str], mathlib_root: str | Path, *,
                   dates: Mapping[str, str] | None = None,
                   divisor: int = HOLDOUT_DIVISOR, subdir: str = "Mathlib") -> Split:
    """Newest ≈5% of FILES by creation date, held out.

    Ties are broken by path so the partition is deterministic: a mathlib PR adds a dozen files in
    one commit, and without a tie-break the cut through that commit would depend on dict ordering.
    """
    root = Path(mathlib_root)
    dates = dates if dates is not None else file_creation_dates(root, subdir=subdir)
    files = sorted({str(p) for p in decl_files.values()})
    keyed = []
    for f in files:
        rel = str(Path(f).relative_to(root)) if str(f).startswith(str(root)) else f
        keyed.append((dates.get(rel, ""), rel, f))
    keyed.sort(key=lambda t: (t[0], t[1]))            # oldest first; undated sort first
    cut = len(keyed) - len(keyed) // divisor
    held = {f for _, _, f in keyed[cut:]}
    train, test = set(), set()
    for decl, path in decl_files.items():
        (test if str(path) in held else train).add(decl)
    n_undated = sum(1 for d, _, _ in keyed if not d)
    return Split(name="temporal", train=frozenset(train), test=frozenset(test),
                 basis=f"newest {len(held)} of {len(keyed)} files by `git log --diff-filter=A` "
                       f"creation date, cut at {keyed[cut][0] if cut < len(keyed) else '?'}; "
                       f"{n_undated} file(s) undated and treated as oldest")


#: The source whose calendar defines "later" for the `temporal` split. See `temporal_split_multi`.
TEMPORAL_ANCHOR = "mathlib"


def temporal_split_multi(decl_files: Mapping[str, str], sources: Sequence[CorpusSource], *,
                         divisor: int = HOLDOUT_DIVISOR, timeout_s: int = 900,
                         anchor: str = TEMPORAL_ANCHOR) -> Split:
    """Newest ≈5% of files by creation date, dated PER SOURCE and cut at the ANCHOR's calendar.

    Two decisions, and each is the opposite of `file_split_multi`'s:

    * **Dating is per source**, because `git log` only knows about its own repository. One pass per
      source, keyed `(source, relative path)` so two libraries with a `Basic.lean` cannot collide.
    * **The cut is one global DATE**, because §7.3's question is "was this theorem written
      recently", and recency is comparable across repositories in a way that file COUNT is not.
      Cutting per source would hold out each library's newest 5% even where a whole library is
      older than mathlib's oldest file, which is a different question.

    THE DATE IS THE ANCHOR'S, AND A GLOBAL RANK IS WHAT BROKE. Until 2026-08-15 the cut was the
    newest `1/divisor` of the POOLED file list, which is the same thing as an anchor date only while
    the sources' histories overlap. At 79 sources they do not: mathlib's pin has newest file
    `2026-06-13T14:25:04Z` and **2,109 non-mathlib files are newer**, against a holdout of 1,672 —
    so mathlib held out **ZERO of its 9,719 dated files** and `linglib` alone took 684 of the 1,672
    (41%). The split would have stopped measuring *"can it prove things written later"* and started
    measuring *"can it prove things written elsewhere, in another library's notation"* — and since
    `[S21].eval_source_pin` scores on mathlib `fabf563a`, a temporal holdout with no mathlib file in
    it has no scorable target at all.

    Nothing could have caught it: `assert_no_leakage` passes, the holdout is still ~5% of files, the
    `basis` string is free text nothing parses, `shard.temporal_test_frac` is report-only by
    pre-registration, and this function had no test. Measured and decided 2026-08-15;
    `doc/corpus-review-2026-08-15.md` §7.1 is the measurement.

    So: the anchor's own newest `1/divisor` fixes a DATE, and every file of every source at or after
    that date is held out. The anchor keeps exactly its ~5%; other libraries contribute in
    proportion to how much of their work postdates it, which is the quantity the split is about.

    **This is byte-identical for a single-source corpus**, which is why corpus_v1 and corpus_v2 do
    not move: with one source the anchor list IS the pooled list and the selection is still the same
    positional slice. The stamp comparison only ever adds NON-anchor files.

    A missing or undated anchor RAISES. Falling back to the pooled rank would silently restore the
    defect this refusal exists to prevent.

    Undated files are counted and REPORTED in the basis rather than silently sorted oldest. They
    still sort oldest — that is the inherited behaviour and changing it would move corpus_v2 — but
    a number nobody prints is a number nobody notices going up.
    """
    dated: dict[tuple[str, str], str] = {}
    for s in sources:
        for rel, stamp in file_creation_dates(s.package_root, subdir=s.subdir,
                                              timeout_s=timeout_s).items():
            dated[(s.name, rel)] = stamp

    keyed: list[tuple[str, str, str]] = []
    for f in sorted({str(p) for p in decl_files.values()}):
        src = owning_source(f, sources)
        rel = str(Path(f).resolve().relative_to(Path(src.package_root).resolve()))
        keyed.append((dated.get((src.name, rel), ""), f"{src.name}/{rel}", f, src.name))
    keyed.sort(key=lambda t: (t[0], t[1]))            # oldest first; undated sort first

    anchored = [t for t in keyed if t[3] == anchor]
    if not anchored:
        raise SplitError(
            f"temporal split: anchor source {anchor!r} contributes no file, so there is no calendar "
            f"to cut on. Sources present: {sorted({t[3] for t in keyed})}. Cutting on the pooled "
            "rank instead is the defect this refusal exists to prevent — it held mathlib out of its "
            "own temporal split at 79 sources.")
    cut = len(anchored) - len(anchored) // divisor
    held = {f for _, _, f, _ in anchored[cut:]}
    cut_stamp = anchored[cut][0] if cut < len(anchored) else ""
    if not cut_stamp:
        raise SplitError(
            f"temporal split: anchor source {anchor!r} has no dated file at its own cut position "
            f"({cut} of {len(anchored)}), so the cut date would be the empty string and every dated "
            "file in every source would be held out.")
    held |= {f for st, _, f, name in keyed if name != anchor and st >= cut_stamp}

    train, test = set(), set()
    for decl, path in decl_files.items():
        (test if str(path) in held else train).add(decl)
    n_undated = sum(1 for d, _, _, _ in keyed if not d)
    per_src = ", ".join(f"{s.name}={sum(1 for _, _, _, n in keyed if n == s.name)}"
                        for s in sources)
    n_anchor_held = sum(1 for _, _, f, n in keyed if n == anchor and f in held)
    return Split(name="temporal", train=frozenset(train), test=frozenset(test),
                 basis=f"newest {len(held)} of {len(keyed)} files by per-source "
                       f"`git log --diff-filter=A` creation date, cut at the {anchor!r} calendar's "
                       f"{cut_stamp} ({n_anchor_held} of {len(anchored)} {anchor} files held); "
                       f"files per source: {per_src}; {n_undated} undated and treated as oldest")



def temporal_split_per_source(decl_files: Mapping[str, str], sources: Sequence[CorpusSource], *,
                              divisor: int = HOLDOUT_DIVISOR, timeout_s: int = 900,
                              anchor: str = TEMPORAL_ANCHOR,
                              band: tuple[float, float] = (0.03, 0.12)) -> tuple[Split, dict[str, Any]]:
    """`[S43.thresholds].temporal_cut_rule = "per_source"` — each source is cut on ITS OWN calendar,
    and a source whose cut cannot land inside `band` is declared UNAVAILABLE rather than widened.

    corpus_v5 is why the anchor-date rule (`temporal_split_multi`) cannot serve: FLT's checkout is
    one commit (`aa2d8b34`, 2026-09-03) and its 60,475 files are all dated after mathlib
    `db584cd6`'s cut, so the anchor rule holds out 100% of FLT — a degenerate split, not an
    informative one. The pre-registered rule: cut per source, and require each source's held-out
    FILE fraction to land in `band` (the [0.03, 0.12] that corpus_v2's `file` split and v3's
    temporal bracket). A source that cannot — no dated file, one date for every file, or a cut
    whose ties push the fraction out of the band — contributes NOTHING to the temporal holdout and
    is reported as `unavailable` with its reason. Declared-unavailable is an honest measurement; a
    degenerate holdout is not, and a silent widening to the global date is what this refuses.

    The anchor's own selection is the positional slice `temporal_split_multi` takes, so mathlib's
    held-out set under this rule is byte-identical to the anchor rule's for the same files. Every
    other source is cut at ITS newest `1/divisor` file's stamp, holding every file at or after it.

    Returns the split and a per-source record the freeze emits as `shard.temporal_cut`.
    """
    lo, hi = float(band[0]), float(band[1])
    info: dict[str, Any] = {"rule": "per_source", "band": [lo, hi], "divisor": divisor,
                            "per_source": {}}
    held: set[str] = set()
    n_files_total = 0
    for s in sources:
        dated = file_creation_dates(s.package_root, subdir=s.subdir, timeout_s=timeout_s)
        keyed: list[tuple[str, str, str]] = []
        for f in sorted({str(p) for p in decl_files.values()}):
            if owning_source(f, sources).name != s.name:
                continue
            rel = str(Path(f).resolve().relative_to(Path(s.package_root).resolve()))
            keyed.append((dated.get(rel, ""), rel, f))
        keyed.sort()
        n = len(keyed)
        n_files_total += n
        rec: dict[str, Any] = {"n_files": n, "n_dated": sum(1 for st, _, _ in keyed if st),
                               "n_distinct_dates": len({st for st, _, _ in keyed if st})}
        if n == 0:
            rec.update(status="absent", held_files=0, held_frac=None, cut_stamp="")
            info["per_source"][s.name] = rec
            continue
        cut = n - n // divisor
        cut_stamp = keyed[cut][0] if cut < n else ""
        if s.name == anchor:
            chosen = {f for _, _, f in keyed[cut:]}          # positional: the anchor rule's slice
        else:
            chosen = {f for st, _, f in keyed if st and cut_stamp and st >= cut_stamp}
        frac = len(chosen) / n
        rec.update(cut_stamp=cut_stamp, held_files=len(chosen), held_frac=round(frac, 6))
        if not cut_stamp:
            rec.update(status="unavailable", reason="no dated file at the cut position")
        elif rec["n_distinct_dates"] < 2:
            rec.update(status="unavailable",
                       reason=f"every dated file carries one date ({cut_stamp}); a cut holds out "
                              "everything or nothing")
        elif not (lo <= frac <= hi):
            rec.update(status="unavailable",
                       reason=f"held-out file fraction {frac:.4f} outside [{lo}, {hi}]")
        else:
            rec.update(status="cut")
            held |= chosen
        info["per_source"][s.name] = rec
    train, test = set(), set()
    for decl, path in decl_files.items():
        (test if str(path) in held else train).add(decl)
    per = ", ".join(f"{k}={v['status']}" + (f"@{v['cut_stamp']}({v['held_files']}/{v['n_files']})"
                                           if v["status"] == "cut" else "")
                    for k, v in info["per_source"].items())
    info["n_files"] = n_files_total
    info["held_files"] = len(held)
    return (Split(name="temporal", train=frozenset(train), test=frozenset(test),
                  basis=f"per-source cut ([S43] rule), band [{lo}, {hi}] of files, newest "
                        f"1/{divisor} by `git log --diff-filter=A` creation date: {per}; "
                        f"{len(held)} of {n_files_total} files held"),
            info)


#: The split a forced hold-out may disturb. `file` is a SEEDED RANDOM PARTITION — `seed0_split` over
#: a sorted file list — so which side a declaration lands on carries no mathematical claim, and
#: moving one is bookkeeping. The other two are splits whose MEMBERSHIP IS A PROPERTY: `temporal`
#: means "written at or after this date" and `novel_premises` means "cites a premise no training
#: theorem cites". Forcing a name into either asserts something false about it.
FORCE_HOLDOUT_SPLIT: Final[str] = "file"


def force_holdout(splits: Sequence[Split], names: Iterable[str], *,
                  into: str = FORCE_HOLDOUT_SPLIT) -> tuple[list[Split], dict[str, Any]]:
    """`[S43.thresholds].frozen_eval_population_leak_max = 0`, enforced at the split rather than
    discovered after an arm has trained on its own eval targets.

    A name is TRAINABLE when it is train-side in ALL THREE splits, because a run trains on the
    three-way intersection. So moving it test-side in ONE split is enough to exclude it, and this
    moves it in exactly one: `into`, which defaults to `file`.

    **THAT RESTRAINT IS THE WHOLE DESIGN AND IT WAS LEARNED THE EXPENSIVE WAY.** The first version
    moved every name in every split it was train-side in, which on corpus_v5 meant 512 names forced
    into `novel_premises` — a split whose test side is DEFINED by "cites a premise with a
    corpus-wide citation count of one". 20 of the forced names cite nothing novel, so
    `shard.novel_premise_violations` went 0 -> 20 and the build landed RED on the row that exists to
    check that split's own property. The check was right and the forcing was wrong: membership in a
    property-defined split is not a thing a caller may assert.

    Names the corpus does not carry are counted and reported — a declaration renamed or removed at a
    new mathlib revision is not a leak, but it is a target no arm on this corpus can be scored on.
    Measured on corpus_v5's probe build before any of this existed: 186 of `heldout600` and 142 of
    `pinned200` were trainable, 215 absent (`tools/measure/eval_population_leak.py`).
    """
    if not any(sp.name == into for sp in splits):
        raise SplitError(f"force_holdout: no split named {into!r} to hold out into; "
                         f"got {sorted(sp.name for sp in splits)}")
    want = set(names)
    out: list[Split] = []
    moved: dict[str, int] = {}
    present: set[str] = set()
    for sp in splits:
        present |= want & (sp.train | sp.test)
        to_move = (want & sp.train) if sp.name == into else set()
        moved[sp.name] = len(to_move)
        out.append(Split(name=sp.name, train=frozenset(sp.train - to_move),
                         test=frozenset(sp.test | to_move),
                         basis=sp.basis + (f"; {len(to_move)} frozen eval-population name(s) forced "
                                           "test-side ([S43] frozen_eval_population_leak_max = 0)"
                                           if to_move else "")))
    info = {"n_requested": len(want), "n_present": len(present), "n_absent": len(want - present),
            "forced_into": into, "moved_per_split": moved,
            "absent_names": sorted(want - present)[:100]}
    return out, info

# ══ novel premises ═══════════════════════════════════════════════════════════════════════════════
def novel_premises_split(deps_by_decl: Mapping[str, Sequence[str]], *,
                         divisor: int = HOLDOUT_DIVISOR,
                         key: Callable[[str], Any] | None = None) -> Split:
    """LeanDojo's split: a test theorem cites a premise no training theorem cites.

    Eligible are exactly the theorems citing a premise with a corpus-wide citation count of ONE:
    that premise is cited by this theorem and by nothing else, so moving the theorem to test makes
    it novel *permanently*, whatever else moves.

    THE VERSION THAT LOOKS SMARTER AND IS WRONG. An earlier draft also accepted a premise already
    "claimed" by an earlier test theorem — reasoning that if every citer ends up in test, the
    premise is test-only. It is not: `shared_a` cited by one test theorem and a hundred training
    ones would be claimed on the first pass, and then every one of those hundred qualifies. The
    check `novel_premise_violations` caught it, which is why the property is verified against the
    FINAL partition and not asserted from the construction.

    Deterministic: candidates ordered by `(citation count of the rarest premise, decl id)`, so the
    theorems taken are the ones the training set can most afford to lose.
    """
    counts: dict[str, int] = {}
    for deps in deps_by_decl.values():
        for d in deps:
            counts[d] = counts.get(d, 0) + 1

    def rarity(decl: str) -> tuple[int, Any]:
        deps = deps_by_decl[decl]
        return (min((counts[d] for d in deps), default=1 << 30), key(decl) if key else decl)

    want = len(deps_by_decl) // divisor
    eligible = [d for d in deps_by_decl
                if deps_by_decl[d] and any(counts[p] == 1 for p in deps_by_decl[d])]
    test = set(sorted(eligible, key=rarity)[:want])
    train = frozenset(d for d in deps_by_decl if d not in test)
    return Split(name="novel_premises", train=train, test=frozenset(test),
                 basis=f"{len(test)} of {len(eligible)} eligible theorems, each citing >=1 premise "
                       f"cited exactly once corpus-wide, from {len(counts)} distinct premises"
                       + (f"; wanted {want}" if len(test) < want else ""))


def novel_premise_violations(split: Split,
                             deps_by_decl: Mapping[str, Sequence[str]]) -> list[str]:
    """Test theorems whose premises are ALL seen in training. The split's own property, checked.

    A greedy construction is easy to get subtly wrong, and "it looked novel when I added it" is not
    the property — the property is about the final partition, so it is verified against the final
    partition.
    """
    seen: set[str] = set()
    for d in split.train:
        seen.update(deps_by_decl.get(d, ()))
    return sorted(d for d in split.test
                  if deps_by_decl.get(d) and not (set(deps_by_decl[d]) - seen))


# ══ near duplicates ══════════════════════════════════════════════════════════════════════════════
_TOKEN: Final[re.Pattern[str]] = re.compile(r"[A-Za-z_][A-Za-z0-9_.']*|[^\sA-Za-z0-9]")


#: `w`-gram width. 3 is the usual choice for near-duplicate detection and it is the smallest that
#: sees ARRANGEMENT rather than vocabulary.
SHINGLE_N: Final[int] = 3


def _is_binder_name(tok: str) -> bool:
    """A one-letter ASCII identifier, or a `✝` inaccessible name. Nothing else.

    NOT "any token of length 1", which is what this was first and which was wrong in a way that
    inflated the near-duplicate rate: `≤ < ↔ → , { }` are all one character, so dropping by length
    threw away every operator and left only the vocabulary. `a ≤ b ↔ c ≤ d` and `a < b ↔ c < d`
    became the same token list, and the check reported genuinely different theorems as identical.
    Binder names are what needs normalising; the operators are where the content is.
    """
    return tok.endswith("✝") or (len(tok) == 1 and tok.isascii() and tok.isalpha())


def shingles(statement: str, *, n: int = SHINGLE_N) -> frozenset[str]:
    """Overlapping `n`-grams of the statement's tokens, binder names normalised away.

    Single-letter and `x✝`-style names are dropped, because `theorem foo (a : α)` and
    `theorem foo (b : α)` are the same theorem and an exact-id check calls them different. That is
    the whole reason this check exists beside `assert_no_leakage`.

    n-GRAMS, NOT UNIGRAMS, AND THE FIRST VERSION HERE WAS UNIGRAMS. A set of unigrams sees the
    VOCABULARY of a statement and not its arrangement, so two theorems built from the same
    ingredients score 1.0 however differently they are put together. Measured: over the file split
    it reported 342 of 8,332 test declarations as near-duplicates (4.1%, against a 0.5% gate), and
    the top offenders were pairs like `AntisymmRel.antisymmRel_congr` against
    `AntisymmRel.trans_covBy` — genuinely different theorems whose `pp_type`s share an instance
    -binder preamble and little else. "Shingling" means k-grams; the unigram version was a bug
    wearing the right name.

    PASS THE STATEMENT BODY, NOT THE DECLARATION. The theorem's own name is metadata, and two
    genuinely identical statements always have different names — including them would put a ceiling
    on the similarity of exactly the pairs this is looking for. `Finset.card_Icc_finset` and
    `Finset.card_Ico_finset` differ in their names by construction and that is not the question.
    """
    toks = [t for t in _TOKEN.findall(statement) if not _is_binder_name(t)]
    if len(toks) < n:
        return frozenset([" ".join(toks)]) if toks else frozenset()
    return frozenset(" ".join(toks[i:i + n]) for i in range(len(toks) - n + 1))


def jaccard(a: frozenset[str], b: frozenset[str]) -> float:
    if not a and not b:
        return 1.0
    u = len(a | b)
    return len(a & b) / u if u else 0.0


@dataclass
class NearDupResult:
    n_test: int = 0
    n_near_dup: int = 0
    offenders: list[dict[str, Any]] = field(default_factory=list)

    @property
    def frac(self) -> float:
        return round(self.n_near_dup / self.n_test, 6) if self.n_test else 0.0

    def as_dict(self) -> dict[str, Any]:
        return {"n_test": self.n_test, "n_near_dup": self.n_near_dup, "frac": self.frac,
                "offenders": self.offenders[:20]}


def near_duplicate_pairs(split: Split, statements: Mapping[str, str], *, threshold: float = 0.9,
                         max_offenders: int = 200) -> NearDupResult:
    """Test theorems with a training near-twin. Jaccard >= `threshold` on normalised statements.

    Blocked by shared rare tokens rather than compared all-pairs: 182,250 x 9,000 is 1.6 billion
    comparisons and the answer is the same. A pair sharing NO token above the blocking cutoff cannot
    reach 0.9, so it is never a false negative — only the block sizes change.
    """
    train_sh = {d: shingles(statements[d]) for d in split.train if d in statements}
    by_token: dict[str, list[str]] = {}
    for d, sh in train_sh.items():
        for t in sh:
            by_token.setdefault(t, []).append(d)
    # A token in half the corpus blocks nothing and costs everything.
    common = {t for t, ds in by_token.items() if len(ds) > max(50, len(train_sh) // 200)}

    res = NearDupResult()
    for d in sorted(split.test):
        if d not in statements:
            continue
        res.n_test += 1
        sh = shingles(statements[d])
        cands: set[str] = set()
        for t in sh:
            if t not in common:
                cands.update(by_token.get(t, ()))
        best, best_j = "", 0.0
        for c in cands:
            j = jaccard(sh, train_sh[c])
            if j > best_j:
                best, best_j = c, j
        if best_j >= threshold:
            res.n_near_dup += 1
            if len(res.offenders) < max_offenders:
                res.offenders.append({"test": d, "train": best, "jaccard": round(best_j, 4)})
    return res


# ══ cross-source hygiene: the [S21] rows the multi-library merge made necessary ══════════════════
# `shard.cross_library_dup_count`, `shard.source_count`, `shard.examples_per_source` and
# `shard.emitted_sorry_count`, all emitted by `scmd.data.cli.build_measurements`. They live beside
# `near_duplicate_pairs` rather than in `build.py` for the reason it does: they are checks that make
# a PARTITION mean something, the duplicate half reuses `shingles`/`jaccard` unchanged, and one more
# module reading corpus text for hygiene is one more place the definitions can drift apart.

#: The source a name is credited to when several libraries declare it. `[S21].dup_resolution`
#: pre-registers the string `"mathlib_wins"`, and this is that string turned into code — NOT
#: `sorted(sources)[0]`, which credits a mathlib/Carleson collision entirely to Carleson because
#: `'c' < 'm'` and is a silent contradiction of the gate sitting three lines below it in the block.
PRIMARY_SOURCE: Final[str] = "mathlib"
#: Kept as a literal so a test can assert `[S21].dup_resolution` still names the rule implemented
#: here. If the maintainer re-decides the resolution, this string and `_owner_rank` move together.
DUP_RESOLUTION: Final[str] = "mathlib_wins"


def _owner_rank(order: Sequence[str]) -> Callable[[str], tuple[int, int, str]]:
    """Sort key implementing `mathlib_wins`, with a deterministic answer for every other tie.

    mathlib first BY NAME, not by position: `[S21]`'s rule is about the library whose extraction is
    already gated at S2/S3/S6/S8b, and reading it as "whatever `[[lean.sources]]` lists first" would
    make the resolution depend on a host TOML's ordering. The configured order is the tiebreak for a
    collision between two NON-mathlib sources, which `[S21]` does not legislate and which still has
    to be answered the same way twice.
    """
    pos = {name: i for i, name in enumerate(order)}

    def key(name: str) -> tuple[int, int, str]:
        return (0 if name == PRIMARY_SOURCE else 1, pos.get(name, len(pos)), name)

    return key


def attribute_sources(files_of_decl: Mapping[str, Iterable[str]],
                      sources: Sequence[CorpusSource],
                      ) -> tuple[dict[str, str], dict[str, tuple[str, ...]]]:
    """`decl -> owning source name`, and separately every decl more than one source declares.

    `files_of_decl` must carry EVERY file a declaration was parsed from, not the first one seen.
    First-wins is how the mis-attribution this function exists to prevent gets in: the collision is
    invisible once the set has been collapsed, and every downstream count then agrees with itself.

    THE SHARD RECORDS NO PER-ROW PROVENANCE, so attribution is per NAME and cannot be otherwise:
    `decls.txt` is a list of ids in emission order and `build_examples` keeps no file column. Under
    a GREEN `[S21].cross_library_dup_count_max = 0` that costs nothing — every name has exactly one
    source, so per-name and per-row attribution coincide — and when the gate is RED the returned
    collision map names the rows the attribution had to guess at. That is the honest reading of
    `examples_per_source` and the reason the two are computed together.
    """
    rank = _owner_rank([s.name for s in sources])
    owner: dict[str, str] = {}
    multi: dict[str, tuple[str, ...]] = {}
    # Memoised per PATH: `owning_source` calls `Path.resolve()` once per configured source, and the
    # corpus has ~192k declarations over ~8.3k files, so the same path is resolved ~23 times on
    # average. Measured on corpus_v3_pilot (192,272 rows, 2 sources), node1 2026-08-13: 21.8 s ->
    # 1.2 s on a loaded box and 0.3 s on an idle one, with the same per-source counts either way.
    src_of_path: dict[str, str] = {}
    for decl, paths in files_of_decl.items():
        names: set[str] = set()
        for p in paths:
            got = src_of_path.get(p)
            if got is None:
                got = src_of_path[p] = owning_source(p, sources).name
            names.add(got)
        if not names:
            raise SplitError(f"{decl!r} was given no file to attribute it by. A declaration with no "
                             "source cannot be credited to one, and guessing would put rows in a "
                             "library that never contained them.")
        ranked = tuple(sorted(names, key=rank))
        owner[decl] = ranked[0]
        if len(ranked) > 1:
            multi[decl] = ranked
    return owner, multi


def examples_per_source(decls: Sequence[str], owner: Mapping[str, str]) -> dict[str, int]:
    """Emitted ROWS per source, counted positionally over `decls`.

    Positionally, because a name can own more than one ROW and `{name: index}` is therefore always
    wrong here — the same reason `split_indices` scans rather than dict-lookups. Re-derived
    2026-08-22 (A14): corpus_v2 has **8 duplicated NAMES over 17 rows**, i.e. 9 EXCESS rows, and
    corpus_v3 has **68 names over 148 rows**, i.e. 80 excess. The oft-quoted "9" is the excess-row
    count, not a number of names, and on corpus_v3 — which this code now runs on — it is 80. `sum(...) == len(decls)` holds whenever every row is attributed, which makes
    it a COMPLETENESS check and not evidence that any row went to the right library; the check for
    that is `cross_library_dup_count == 0`.
    """
    per: dict[str, int] = {}
    for d in decls:
        try:
            src = owner[d]
        except KeyError:
            raise SplitError(f"emitted row {d!r} has no owning source. Every row must be "
                             "attributable, or `examples_per_source` sums to less than the "
                             "corpus and says so nowhere.") from None
        per[src] = per.get(src, 0) + 1
    return per


@dataclass
class CrossSourceDupResult:
    """`shard.cross_library_dup_count` and the accounting that makes the number readable."""

    n_rows: int = 0
    n_names: int = 0
    n_sources: int = 0
    #: Unordered (source, source) pairs over names declared by more than one library. `[S21]`'s
    #: unit is CROSS-source pairs, so a name in three libraries contributes 3, not 1 and not 2.
    n_name_collision_pairs: int = 0
    #: Cross-source declaration pairs whose normalised statements are near-identical under DIFFERENT
    #: names — the `ForMathlib/` vector after an upstreaming rename, which no name check can see.
    n_statement_pairs: int = 0
    #: A PARTITION of `n_rows - n_names`, which the two fields are computed to be: extra rows of a
    #: name several libraries declare, and extra rows of a name only one does (mathlib's own 9).
    n_cross_source_extra_rows: int = 0
    n_intra_source_extra_rows: int = 0
    n_statements_read: int = 0
    #: DISTINCT EMITTED DECLARATIONS involved in at least one cross-source duplicate, by either
    #: half. This is the numerator of `frac`, and it is a ROW count rather than a PAIR count on
    #: purpose: `near_dup_frac` is `n_near_dup / n_test`, declarations over declarations, and a
    #: fraction meant to mirror it has to be the same quantity. Pairs over rows is not a fraction
    #: of anything -- one declaration duplicated in six libraries is 15 pairs and 6 rows, and only
    #: the second number is bounded by the corpus.
    n_dup_decls: int = 0
    #: Whether the statement half RAN. A single-source corpus has no cross-source pair to find, so
    #: the pass returns early — and a report that cannot tell "0 found" from "not looked for" is how
    #: a correctness gate reads green on a check that never executed.
    statement_half_ran: bool = False
    #: Indexed declarations too lexically common to block on, compared against everything instead.
    #: See `cross_source_duplicates` for why the blocking is complete rather than merely cheap.
    n_dense_indexed: int = 0
    #: which search found the statement pairs: "rare_dense" (the default) or "prefix". Serialised
    #: only when it is not the default, so every published summary stays byte-identical.
    method: str = "rare_dense"
    collisions: list[dict[str, Any]] = field(default_factory=list)
    near_dups: list[dict[str, Any]] = field(default_factory=list)
    wall_s: float = 0.0

    @property
    def count(self) -> int:
        """Every cross-source duplicate PAIR, by name or by statement. Report-only since S21e."""
        return self.n_name_collision_pairs + self.n_statement_pairs

    @property
    def frac(self) -> float:
        """The gated figure since S21e: duplicated declarations over emitted declarations.

        `[S21.thresholds]` bounded `count` at ZERO until 2026-08-18. That bound was written for the
        `ForMathlib/` vector -- a lemma staged downstream and already upstreamed -- and the NAME
        half of it is satisfied by construction, because `mathlib_wins` drops the loser's block
        before it can be emitted (`scmd/data/build.py`, `keep_files`). What the zero actually bound
        was the STATEMENT half, for which there is no drop path in this file or any other, so it
        was a gate the build could not satisfy even in principle.

        It is a fraction now, and 0.005, for the reasons `[S21.thresholds]` records: the
        train/test LEAKAGE this was feared for is separately and directly gated by
        `near_dup_frac_max` ACROSS SPLITS, so what is left here is within-corpus redundancy, which
        at 79 independently maintained libraries is substantially a property of the ecosystem
        rather than a defect in the merge. A COUNT would also have to be re-cut every time a source
        joined; a fraction does not, which is why `near_dup` is one.
        """
        return round(self.n_dup_decls / self.n_names, 6) if self.n_names else 0.0

    def as_dict(self) -> dict[str, Any]:
        return {"count": self.count, "frac": self.frac, "n_dup_decls": self.n_dup_decls,
                "n_rows": self.n_rows, "n_names": self.n_names,
                "n_sources": self.n_sources,
                "n_name_collision_pairs": self.n_name_collision_pairs,
                "n_statement_pairs": self.n_statement_pairs,
                "n_cross_source_extra_rows": self.n_cross_source_extra_rows,
                "n_intra_source_extra_rows": self.n_intra_source_extra_rows,
                "n_statements_read": self.n_statements_read,
                "statement_half_ran": self.statement_half_ran,
                "n_dense_indexed": self.n_dense_indexed,
                "dup_resolution": DUP_RESOLUTION,
                "collisions": self.collisions[:20], "near_dups": self.near_dups[:20],
                "wall_s": round(self.wall_s, 1),
                **({"method": self.method} if self.method != "rare_dense" else {})}


def cross_source_duplicates(decls: Sequence[str],
                            owner: Mapping[str, str],
                            multi_source: Mapping[str, Sequence[str]],
                            statements: Mapping[str, str],
                            *, threshold: float = 0.9,
                            max_offenders: int = 200,
                            method: str = "rare_dense") -> CrossSourceDupResult:
    """`[S21].cross_library_dup_count`: the same lemma reaching the corpus from two libraries.

    TWO HALVES, BECAUSE UPSTREAMING RENAMES. A lemma staged in Carleson's `ForMathlib/` and already
    merged into mathlib is two examples with one name — caught by `multi_source`, which
    `attribute_sources` produced from the file sets. But mathlib's review process renames, so the
    same statement also arrives under two DIFFERENT names, and only the statement half sees that.
    Both are counted in `count` and reported separately.

    WHY THE BLOCKING IS COMPLETE, NOT JUST CHEAP. `near_duplicate_pairs` blocks by shared rare
    shingle and argues a pair sharing none cannot reach 0.9; here the same argument is made exactly,
    because a zero-valued correctness gate cannot rest on "unlikely". The inverted index is built
    over the NON-largest sources only — every cross-source pair has at least one endpoint outside
    the largest source, so indexing the small side loses nothing and costs `O(non-primary)` memory
    instead of `O(corpus)`. For an indexed `b` and any partner `a`,
    `jaccard(a,b) >= t` forces `|a & b| >= t*|a | b| >= t*|b|`, so `a` may miss at most `(1-t)*|b|`
    of `b`'s shingles: if MORE than that many of `b`'s shingles are rare, `a` must contain one of
    them and the index finds it. The remainder — `b`s whose shingles are almost all corpus-common —
    are compared against every declaration exhaustively and counted in `n_dense_indexed`. There is
    no third case, so the search is exact.

    RAISES rather than reporting zero when a multi-source corpus supplies no statement at all: the
    statement half would then be a check that cannot fail, reported beside a check that can.

    `method="prefix"` (corpus_v5c, 2026-09-28) finds the SAME pairs by prefix filtering: every
    shingle set is ordered by global frequency (rarest first, ties by text), and a set of size `n`
    keeps its first `n - ceil(t*n) + 1` shingles. If `jaccard(a, b) >= t`, the two prefixes share a
    shingle (Chaudhuri et al. 2006; Bayardo et al. 2007, "AllPairs"), so probing an index of the
    indexed side's prefixes with each query's prefix misses no pair. `ceil(t*n)` is computed on
    `Fraction(str(t))`, because a float `0.9 * n` can land a hair above an integer and shorten the
    prefix by one, which would lose pairs. Empty shingle sets have jaccard 1.0 with each other and
    no prefix, so they are paired explicitly. There is no dense pass and `n_dense_indexed` stays 0.
    On corpus_v5b the rare/dense search took 108,320 s (30 h) of a 33 h build; `test_data_splits`
    checks the two methods agree pair for pair.
    """
    if method not in ("rare_dense", "prefix"):
        raise ValueError(f"method must be 'rare_dense' or 'prefix', got {method!r}")
    t0 = time.time()
    res = CrossSourceDupResult(n_rows=len(decls))
    #: `frac`'s numerator, accumulated by BOTH halves so the one gated row cannot be satisfied by a
    #: half that did not run. The name half adds the duplicated name itself; the statement half adds
    #: both members of every pair it records.
    dup_decls: set[str] = set()
    rows_per_name: dict[str, int] = {}
    for d in decls:
        rows_per_name[d] = rows_per_name.get(d, 0) + 1
    res.n_names = len(rows_per_name)

    for decl, srcs in sorted(multi_source.items()):
        if decl not in rows_per_name:
            continue                      # declared twice, emitted never — not a corpus duplicate
        k = len(srcs)
        res.n_name_collision_pairs += k * (k - 1) // 2
        res.n_cross_source_extra_rows += rows_per_name[decl] - 1
        dup_decls.add(decl)
        if len(res.collisions) < max_offenders:
            res.collisions.append({"decl": decl, "sources": list(srcs),
                                   "credited_to": owner.get(decl, ""),
                                   "rows": rows_per_name[decl]})
    res.n_intra_source_extra_rows = ((res.n_rows - res.n_names)
                                     - res.n_cross_source_extra_rows)

    names = sorted(rows_per_name)
    by_owner: dict[str, list[str]] = {}
    for d in names:
        try:
            by_owner.setdefault(owner[d], []).append(d)
        except KeyError:
            raise SplitError(f"emitted row {d!r} has no owning source; "
                             "cross-source duplication is undefined without one.") from None
    res.n_sources = len(by_owner)
    if res.n_sources < 2:
        res.n_dup_decls = len(dup_decls)
        res.wall_s = time.time() - t0
        return res

    if not any(statements.get(d) for d in names):
        raise SplitError(
            f"{res.n_sources} sources and not one of {len(names)} emitted declarations has a "
            "statement to compare. The statement half of the duplicate check would report 0 "
            "cross-source near-duplicates because it looked at nothing, which is indistinguishable "
            "in the report from having looked and found none.")

    bulk = max(sorted(by_owner), key=lambda s: len(by_owner[s]))
    if method == "prefix":
        return _statement_half_prefix(res, names, owner, statements, bulk, dup_decls,
                                      threshold=threshold, max_offenders=max_offenders, t0=t0)
    indexed = {d: shingles(statements[d])
               for s, ds in by_owner.items() if s != bulk for d in ds if statements.get(d)}
    by_token: dict[str, list[str]] = {}
    for d, sh in indexed.items():
        for tok in sh:
            by_token.setdefault(tok, []).append(d)
    # "Rare" is relative to the INDEX, which is the only side a posting list can be long in. The cap
    # bounds the candidate work; completeness is restored by the dense pass below, not assumed.
    rare_cap = max(1, len(indexed) // 10)
    rare = {tok for tok, ds in by_token.items() if len(ds) <= rare_cap}
    miss_budget = 1.0 - threshold
    dense = [d for d, sh in indexed.items()
             if sum(1 for tok in sh if tok in rare) <= miss_budget * len(sh)]
    res.n_dense_indexed = len(dense)

    seen: set[tuple[str, str]] = set()

    def record(a: str, b: str, j: float) -> None:
        key = (a, b) if a < b else (b, a)
        if key in seen:
            return
        seen.add(key)
        res.n_statement_pairs += 1
        dup_decls.update(key)
        if len(res.near_dups) < max_offenders:
            res.near_dups.append({"a": key[0], "a_source": owner[key[0]],
                                  "b": key[1], "b_source": owner[key[1]],
                                  "jaccard": round(j, 4)})

    for d in names:
        text = statements.get(d)
        if not text:
            continue
        res.n_statements_read += 1
        sh = shingles(text)
        cands: set[str] = set()
        for tok in sh:
            if tok in rare:
                cands.update(by_token.get(tok, ()))
        cands.update(dense)
        for c in cands:
            if c == d or owner[c] == owner[d]:
                continue
            j = jaccard(sh, indexed[c])
            if j >= threshold:
                record(d, c, j)
    res.statement_half_ran = True
    res.n_dup_decls = len(dup_decls)
    res.wall_s = time.time() - t0
    return res


def _statement_half_prefix(res: CrossSourceDupResult, names: Sequence[str],
                           owner: Mapping[str, str], statements: Mapping[str, str], bulk: str,
                           dup_decls: set[str], *, threshold: float, max_offenders: int,
                           t0: float) -> CrossSourceDupResult:
    """The statement half by prefix filtering. Same pairs as the rare/dense search, see the caller."""
    import math
    from collections import Counter
    from fractions import Fraction

    t = Fraction(str(threshold))
    sets = {d: shingles(statements[d]) for d in names if statements.get(d)}
    freq: Counter = Counter()
    for sh in sets.values():
        freq.update(sh)

    def prefix(sh: frozenset[str]) -> list[str]:
        n = len(sh)
        return sorted(sh, key=lambda tok: (freq[tok], tok))[:n - math.ceil(t * n) + 1]

    index: dict[str, list[str]] = {}
    empty_indexed: list[str] = []
    for d, sh in sets.items():
        if owner[d] == bulk:
            continue
        if not sh:
            empty_indexed.append(d)
            continue
        for tok in prefix(sh):
            index.setdefault(tok, []).append(d)

    seen: set[tuple[str, str]] = set()

    def record(a: str, b: str, j: float) -> None:
        key = (a, b) if a < b else (b, a)
        if key in seen:
            return
        seen.add(key)
        res.n_statement_pairs += 1
        dup_decls.update(key)
        if len(res.near_dups) < max_offenders:
            res.near_dups.append({"a": key[0], "a_source": owner[key[0]],
                                  "b": key[1], "b_source": owner[key[1]],
                                  "jaccard": round(j, 4)})

    for d in names:
        sh = sets.get(d)
        if sh is None:
            continue
        res.n_statements_read += 1
        if not sh:
            cands: set[str] | list[str] = empty_indexed
        else:
            cands = set()
            for tok in prefix(sh):
                cands.update(index.get(tok, ()))
        for c in cands:
            if c == d or owner[c] == owner[d]:
                continue
            j = jaccard(sh, sets[c])
            if j >= threshold:
                record(d, c, j)
    res.statement_half_ran = True
    res.method = "prefix"
    res.n_dup_decls = len(dup_decls)
    res.wall_s = time.time() - t0
    return res


# ══ `sorry`: the one row whose direction of safety is to over-report ══════════════════════════════
#: `sorry` written as a whole word. `\w` is Python's unicode class, which covers Lean's subscript
#: and letter-like identifier continuations, so `sorry₁` and `sorryFoo` do not match while `.sorry`
#: and `(sorry)` do. Deliberately NOT anchored to term position: see `classify_sorry`.
_SORRY_WORD: Final[re.Pattern[str]] = re.compile(r"(?<![\w'!?])sorry(?![\w'!?])")


@dataclass(frozen=True)
class SorryVerdict:
    """Why a proof counts as `sorry`-bearing. Two detectors, OR-ed, never AND-ed."""

    #: The atom lexer saw `sorry` as an identifier — strings and comments already excluded.
    atom: bool
    #: The raw text contains the bare word anywhere at all, comments and string literals included.
    literal: bool

    @property
    def bearing(self) -> bool:
        return self.atom or self.literal


def classify_sorry(proof_source: str) -> SorryVerdict:
    """Does this proof contain `sorry`? Answered twice, and the gate reads the union.

    `[S21].emitted_sorry_count_max = 0` is a CORRECTNESS row — a `sorry`-bearing proof is the
    absence of a proof and training on it teaches the token — so the two error directions are not
    symmetric. Over-reporting costs a red gate and a named declaration to look at; under-reporting
    ships the token into 100 epochs of training and is invisible.

    WHY THE ATOM LEXER ALONE IS NOT ENOUGH. `scmd.lean.deps.lean_atoms` is the precise detector: it
    skips string literals and (nesting) comments, so it answers the question the gate is really
    asking. But any lexer defect is a FALSE NEGATIVE on a zero-tolerance correctness gate — the
    invisible error direction — and the class is not hypothetical: GAP-M1-007
    (`reports/gaps/S21.json`) was exactly that, a `'"'` char literal desynchronising the string
    skipper so every later atom silently vanished, on precisely the tactic and parser files
    corpus_v3's downstream libraries add. The raw-word scan is defence-in-depth against that whole
    class: it cannot under-report whatever the lexer's state machine does, it runs unconditionally,
    and the two verdicts are OR-ed. This detector must not be weakened when a lexer fix lands —
    the union is what makes the NEXT lexer defect a divergence between two reported rows instead
    of a silent shipment.

    The raw-word scan cannot under-report, because a `sorry` the elaborator sees is a `sorry` the
    text contains as a whole word. It CAN over-report on `-- sorry, this is ugly` or on a string
    literal, which is why the two verdicts are kept apart: `shard.emitted_sorry_count` is the union
    and `shard.emitted_sorry_atom_count` is the lexer's precise view, so a divergence between them
    names its own cause instead of being a mystery red.
    """
    if "sorry" not in proof_source:
        return SorryVerdict(atom=False, literal=False)   # exact: no substring, no token
    from scmd.lean.deps import lean_atoms

    literal = _SORRY_WORD.search(proof_source) is not None
    atom = any(a.text == "sorry" or a.text.endswith(".sorry") for a in lean_atoms(proof_source))
    return SorryVerdict(atom=atom, literal=literal)


def sorry_bearing_proof(proof_source: str) -> bool:
    """`classify_sorry(...).bearing` — the union, which is what the gate counts."""
    return classify_sorry(proof_source).bearing


# ══ reading the splits back ══════════════════════════════════════════════════════════════════════
# `write_splits` (`scmd.data.build`) has had no reader since it was written. These are it, and they
# live here rather than in M5 or M7 because BOTH need them — the trainer to hold the test side out,
# the eval probe to draw from it — and two readers of one file is how the model ends up training on
# what it is scored against while both call-sites look correct.
def load_assignment(shard_dir: str | Path) -> dict[str, dict[str, str]]:
    """`splits.json`'s `assignment`: declaration -> {split -> "train" | "test"}."""
    import json

    p = Path(shard_dir) / "splits.json"
    if not p.exists():
        raise SplitError(
            f"no splits.json beside {shard_dir}. It is written by `scmd.data.cli build` next to the "
            "shard; a shard without one cannot be held out from, and guessing a partition here "
            "would be a second definition of the thing §7.3 measures.")
    doc = json.loads(p.read_text(encoding="utf-8"))
    return dict(doc.get("assignment", {}))


def split_indices(decls: Sequence[str], assignment: Mapping[str, Mapping[str, str]], *,
                  side: str = "train",
                  splits: Sequence[str] = SPLIT_NAMES) -> tuple[int, ...]:
    """Shard ROW indices whose declaration is on `side` of EVERY split in `splits`.

    **Positional over `decls`, never through a `{name: index}` dict, and that is not a style
    preference.** `decls.txt` carries **8 duplicated NAMES over 17 rows** on corpus_v2's 192,836 —
    `aux` three times, `SimpleGraph.aux`, `inv_eq_of_mul`, `Fin.instNeZeroHAddNatOfNat`, two
    `CategoryTheory.Abelian.instIsStableUnder*`, `instCommutativeMax`, `instAssociativeMax` — and
    `write_splits` partitions `set(reader.decls)`, so the map from name to row is one-to-many. A
    dict keyed by name silently drops **9 EXCESS rows** and attributes them to the wrong side.

    The two numbers are different quantities and this docstring conflated them until A14: the
    itemisation above lists EIGHT names, and 9 is `17 - 8`. It matters now because the figure moved
    with the corpus — **corpus_v3 has 68 duplicated names over 148 rows, 80 excess**, re-derived
    2026-08-22 over both `decls.txt` files — so a reader carrying "9" forward to the corpus this
    code actually runs on is wrong by an order of magnitude.

    **`side="train"` means train on ALL of them, and that is what R4 needs.** `[S17]` scores one
    checkpoint on `file`, `temporal` and `novel_premises`, so a row is trainable only if it is
    train-side in every one. Holding out `file` alone leaves `novel_premises` test rows in the
    training set and condition 3 goes on measuring nothing. Over corpus_v2 the intersection is
    168,807 rows — 12.46% held out, not the ~5% any single split suggests.

    `side="test"` is the complement PER SPLIT, not the complement of the intersection: an eval on
    `file` wants rows that are `file`-test, whatever the other two say.
    """
    if side not in ("train", "test"):
        raise SplitError(f"side must be 'train' or 'test', got {side!r}")
    unknown = [s for s in splits if s not in KNOWN_SPLIT_NAMES]
    if unknown:
        raise SplitError(f"unknown split(s) {unknown}; known: {KNOWN_SPLIT_NAMES}")
    out = []
    for i, d in enumerate(decls):
        a = assignment.get(d)
        if a is None:
            continue
        if all(a.get(s) == side for s in splits):
            out.append(i)
    return tuple(out)
