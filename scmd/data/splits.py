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
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Final, Iterable, Mapping, Sequence

from scmd.common.paths import CorpusSource
from scmd.tok.split import seed0_split

#: §7.3's three. Order is fixed because the manifest, the report and the eval harness all index by
#: it, and a reordering would silently re-label every committed figure.
SPLIT_NAMES: Final[tuple[str, ...]] = ("file", "temporal", "novel_premises")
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
        if self.name not in SPLIT_NAMES:
            raise SplitError(f"unknown split {self.name!r}; known: {SPLIT_NAMES}")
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
        return {"name": self.name, "n_train": len(self.train), "n_test": len(self.test),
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

    RAISES on no match, and that is the whole point of the function. The single-library code did the
    equivalent by string prefix and fell through silently: `temporal_split` computed
    `rel = f.relative_to(root) if f.startswith(root) else f`, so a file outside the one root kept its
    ABSOLUTE path, missed every key in `dates`, was treated as undated, sorted oldest, and landed in
    TRAIN. No error, no log line — a held-out-by-date file quietly training.
    """
    best: CorpusSource | None = None
    p = str(Path(path).resolve())
    for s in sources:
        root = str(Path(s.package_root).resolve())
        if p == root or p.startswith(root + os.sep):
            if best is None or len(str(best.package_root)) < len(root):
                best = s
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


def temporal_split_multi(decl_files: Mapping[str, str], sources: Sequence[CorpusSource], *,
                         divisor: int = HOLDOUT_DIVISOR, timeout_s: int = 900) -> Split:
    """Newest ≈5% of files by creation date, dated PER SOURCE and cut GLOBALLY.

    Two decisions, and each is the opposite of `file_split_multi`'s:

    * **Dating is per source**, because `git log` only knows about its own repository. One pass per
      source, keyed `(source, relative path)` so two libraries with a `Basic.lean` cannot collide.
    * **The cut is global**, because §7.3's question is "was this theorem written recently", and
      recency is comparable across repositories in a way that file COUNT is not. Cutting per source
      would hold out each library's newest 5% even where a whole library is older than mathlib's
      oldest file, which is a different question.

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
        keyed.append((dated.get((src.name, rel), ""), f"{src.name}/{rel}", f))
    keyed.sort(key=lambda t: (t[0], t[1]))            # oldest first; undated sort first
    cut = len(keyed) - len(keyed) // divisor
    held = {f for _, _, f in keyed[cut:]}
    train, test = set(), set()
    for decl, path in decl_files.items():
        (test if str(path) in held else train).add(decl)
    n_undated = sum(1 for d, _, _ in keyed if not d)
    per_src = ", ".join(f"{s.name}={sum(1 for _, k, _ in keyed if k.startswith(s.name + '/'))}"
                        for s in sources)
    return Split(name="temporal", train=frozenset(train), test=frozenset(test),
                 basis=f"newest {len(held)} of {len(keyed)} files by per-source "
                       f"`git log --diff-filter=A` creation date, cut GLOBALLY at "
                       f"{keyed[cut][0] if cut < len(keyed) else '?'}; files per source: {per_src}; "
                       f"{n_undated} undated and treated as oldest")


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
    preference.** `decls.txt` carries 9 duplicate declaration names over corpus_v2's 192,836 rows —
    `aux` three times, `SimpleGraph.aux`, `inv_eq_of_mul`, `Fin.instNeZeroHAddNatOfNat`, two
    `CategoryTheory.Abelian.instIsStableUnder*`, `instCommutativeMax`, `instAssociativeMax` — and
    `write_splits` partitions `set(reader.decls)`, so the map from name to row is one-to-many. A
    dict keyed by name silently drops nine rows and attributes them to the wrong side.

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
    unknown = [s for s in splits if s not in SPLIT_NAMES]
    if unknown:
        raise SplitError(f"unknown split(s) {unknown}; known: {SPLIT_NAMES}")
    out = []
    for i, d in enumerate(decls):
        a = assignment.get(d)
        if a is None:
            continue
        if all(a.get(s) == side for s in splits):
            out.append(i)
    return tuple(out)
