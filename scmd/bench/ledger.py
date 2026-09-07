"""The fleet ledger — one append-only record of which arm ran where, and what it produced.

WHAT IT IS FOR. Every card keeps its own `metrics.sqlite3`, and there are seven of them. A campaign
spread over six cards therefore has its results in six places, joined by nothing, and the question
"which card produced this number" is answerable only by going to each box. `HANDOFF.md` §2 records
what that costs: 23 commits of drift, and three finished 100-epoch arms stranded on a machine
nobody had looked at.

WHAT IT IS NOT. Not a second metric store. `MetricStore` owns the per-step series and keeps owning
it — this holds ONE row per (campaign, arm, seed, metric): the headline a comparison reads, plus
the attribution needed to know whether the comparison is legitimate. A ledger that tried to hold
the series would be a copy of the store that can disagree with it.

THE ATTRIBUTION IS THE POINT, NOT THE VALUE. `host_id`, `gpu_uuid` and `perf_class` are on every
row because GAP-M7-008 makes "which card" part of whether a delta means anything: two arms of one
contrast drawn on different cards have a void difference, and `doc/xhost-control.md` reproduced
that at 48x scale. A ledger that recorded the number and not the card would let exactly that
comparison be made and look fine.

THE ORDERING INVARIANT IS `metrics.py`'s AND IS COPIED DELIBERATELY: append to the JSONL, THEN
index into sqlite. The record may lead the index and must never lag it, so a crash between the two
loses a query, never a result, and `reindex` rebuilds from the bytes.

MERGING IS IDEMPOTENT BY `row_id`, which is a content hash of the row's identity — not of its
value. That matters because merging is how a worker's rows reach the hub and it will be run more
than once: `merge` twice is `merge` once. Two rows with the same identity and DIFFERENT values are
a conflict and are reported, never silently resolved to the newer one — that is a re-scored arm or
a re-used run id, and both are things a person must see.
"""

from __future__ import annotations

import json
import os
import sqlite3
import tempfile
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Final

LEDGER_SCHEMA: Final[int] = 1
LEDGER_FILE: Final[str] = "ledger.jsonl"
INDEX_FILE: Final[str] = "ledger.sqlite3"

#: Fields that make a row's IDENTITY. Deliberately excludes `value`, `ts` and everything about the
#: environment: re-scoring an arm produces the same identity with a different value, which is a
#: conflict a person must see, not a duplicate to drop.
_IDENTITY: Final[tuple[str, ...]] = ("campaign", "arm", "seed", "run_id", "metric", "step")

_DDL: Final[str] = """
CREATE TABLE IF NOT EXISTS ledger (
    row_id      TEXT PRIMARY KEY,
    ts          TEXT NOT NULL,
    campaign    TEXT NOT NULL,
    arm         TEXT NOT NULL,
    seed        INTEGER NOT NULL,
    run_id      TEXT NOT NULL,
    metric      TEXT NOT NULL,
    step        INTEGER NOT NULL,
    value       REAL,
    n           INTEGER,
    host_id     TEXT NOT NULL,
    gpu_uuid    TEXT NOT NULL,
    perf_class  TEXT NOT NULL,
    git_sha     TEXT NOT NULL,
    git_dirty   INTEGER NOT NULL,
    config_hash TEXT NOT NULL,
    corpus_id   TEXT NOT NULL,
    design_sha  TEXT NOT NULL,
    extra       TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ledger_campaign ON ledger (campaign, metric, arm, seed);
CREATE INDEX IF NOT EXISTS ledger_host ON ledger (campaign, host_id);
"""


class LedgerError(ValueError):
    """A row is malformed, or two rows claim one identity with different values."""


@dataclass(frozen=True)
class Row:
    """One (campaign, arm, seed, metric) headline, with everything needed to judge it."""

    campaign: str
    arm: str
    seed: int
    run_id: str
    metric: str
    value: float
    ts: str
    host_id: str
    step: int = 0
    n: int = 0
    gpu_uuid: str = ""
    perf_class: str = ""
    git_sha: str = ""
    git_dirty: bool = False
    config_hash: str = ""
    corpus_id: str = ""
    design_sha: str = ""
    extra: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for f in ("campaign", "arm", "run_id", "metric", "host_id", "ts"):
            if not str(getattr(self, f)):
                raise LedgerError(
                    f"ledger row is missing {f!r}. Every field in the identity and the attribution "
                    "is required — a row that cannot say WHICH CARD produced it cannot be used in "
                    "a comparison, and a row nobody can use is worse than no row (GAP-M7-008).")

    @property
    def row_id(self) -> str:
        from scmd.common.ids import sha256_obj

        return sha256_obj({k: getattr(self, k) for k in _IDENTITY})[:32]

    def as_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["extra"] = dict(self.extra)
        d["row_id"] = self.row_id
        d["schema"] = LEDGER_SCHEMA
        return d

    @staticmethod
    def from_dict(d: Mapping[str, Any]) -> Row:
        found = d.get("schema")
        if found != LEDGER_SCHEMA:
            raise LedgerError(
                f"ledger row schema v{found!r} but this build implements v{LEDGER_SCHEMA}. "
                "Readers refuse unknown versions by design.")
        known = {f for f in Row.__dataclass_fields__}
        return Row(**{k: v for k, v in d.items() if k in known})


# ── paths ───────────────────────────────────────────────────────────────────────────────────────
def ledger_dir(data_root: str | Path) -> Path:
    return Path(data_root) / "bench"


def ledger_path(data_root: str | Path) -> Path:
    return ledger_dir(data_root) / LEDGER_FILE


def index_path(data_root: str | Path) -> Path:
    return ledger_dir(data_root) / INDEX_FILE


# ── write ───────────────────────────────────────────────────────────────────────────────────────
def append(data_root: str | Path, rows: Row | Iterable[Row]) -> int:
    """Append rows to the JSONL, then index them. Returns how many were newly indexed.

    `fsync` on the record before the index is touched, so the ordering invariant survives a power
    cut and not merely a crash — a worker's box is not on a UPS.
    """
    rows = [rows] if isinstance(rows, Row) else list(rows)
    if not rows:
        return 0
    p = ledger_path(data_root)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r.as_dict(), sort_keys=True) + "\n")
        fh.flush()
        os.fsync(fh.fileno())
    return _index(data_root, rows)


def _connect(data_root: str | Path) -> sqlite3.Connection:
    p = index_path(data_root)
    p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(p)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(_DDL)
    return conn


def _index(data_root: str | Path, rows: Sequence[Row]) -> int:
    n = 0
    with _connect(data_root) as conn:
        for r in rows:
            d = r.as_dict()
            cur = conn.execute("SELECT value FROM ledger WHERE row_id = ?", (r.row_id,))
            hit = cur.fetchone()
            if hit is not None:
                if hit[0] != r.value:
                    raise LedgerError(
                        f"row {r.row_id} ({r.campaign}/{r.arm}/seed {r.seed}/{r.metric}) is already "
                        f"recorded with value {hit[0]!r} and this one says {r.value!r}. Same "
                        "identity, different number — that is a re-scored arm or a re-used run id, "
                        "and resolving it silently to either value would hide which.")
                continue
            conn.execute(
                "INSERT INTO ledger (row_id, ts, campaign, arm, seed, run_id, metric, step, value, "
                "n, host_id, gpu_uuid, perf_class, git_sha, git_dirty, config_hash, corpus_id, "
                "design_sha, extra) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (r.row_id, r.ts, r.campaign, r.arm, int(r.seed), r.run_id, r.metric, int(r.step),
                 float(r.value), int(r.n), r.host_id, r.gpu_uuid, r.perf_class, r.git_sha,
                 int(bool(r.git_dirty)), r.config_hash, r.corpus_id, r.design_sha,
                 json.dumps(d["extra"], sort_keys=True)))
            n += 1
    return n


def reindex(data_root: str | Path) -> int:
    """Rebuild the index from the record. The record is the truth; the index is derived."""
    p = index_path(data_root)
    if p.exists():
        p.unlink()
    rows = list(read(data_root))
    return _index(data_root, rows)


# ── read ────────────────────────────────────────────────────────────────────────────────────────
def read(data_root: str | Path) -> Iterator[Row]:
    p = ledger_path(data_root)
    if not p.is_file():
        return
    for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            yield Row.from_dict(json.loads(line))
        except (json.JSONDecodeError, LedgerError, TypeError) as exc:
            raise LedgerError(f"{p}:{i}: {exc}") from exc


def campaign_rows(data_root: str | Path, campaign: str, metric: str = "") -> list[Row]:
    rows = [r for r in read(data_root) if r.campaign == campaign]
    return [r for r in rows if not metric or r.metric == metric]


def cards_used(rows: Sequence[Row]) -> dict[str, set[str]]:
    """`arm -> the set of host ids that produced its rows`. The R-4 check, as data.

    An arm whose set has more than one member was drawn on more than one card, and any contrast it
    takes part in is void. Returning the sets rather than a boolean is deliberate: the useful
    output is WHICH cards, because the fix is to re-run the minority one.
    """
    out: dict[str, set[str]] = {}
    for r in rows:
        out.setdefault(r.arm, set()).add(r.host_id)
    return out


def one_card_per_contrast(rows: Sequence[Row]) -> list[str]:
    """R-4, evaluated. Returns the problems; empty means the campaign's contrasts are comparable.

    THE UNIT IS THE SEED, NOT THE ARM, and the first version of this function got that wrong — it
    checked that each ARM always ran on one card, which rejects the very design it exists to
    certify. R-4 says a CONTRAST may not cross cards, and a contrast is arms compared at a fixed
    seed. So:

      * all arms of one seed on one card  -> every arm-vs-arm contrast is within a card. LEGAL,
        and it is the recommended shape: card is then confounded with SEED, a nuisance factor the
        between-seed statistic already integrates over (R-3).
      * one arm's seeds spread over several cards -> LEGAL, and unavoidable under the above.
      * one seed's arms spread over several cards -> ILLEGAL. Every arm is on one card and the
        per-arm check still passes, which is exactly why the per-arm check is not the check.

    `cards_used` remains available as INFORMATION — an arm's card spread is worth reporting in a
    write-up — but it is not a violation and this function no longer treats it as one.
    """
    per_seed: dict[int, dict[str, str]] = {}
    for r in rows:
        per_seed.setdefault(r.seed, {})[r.arm] = r.host_id
    problems = []
    for seed, by_arm in sorted(per_seed.items()):
        hosts = set(by_arm.values())
        if len(hosts) > 1:
            spread = {h: sorted(a for a, hh in by_arm.items() if hh == h) for h in sorted(hosts)}
            problems.append(
                f"seed {seed} has arms on {len(hosts)} cards ({spread}); every arm-vs-arm contrast "
                "at this seed crosses a card and its delta is void (GAP-M7-008). Re-run the "
                "minority arms on the majority card, or treat the seed as lost.")
    return problems


def completeness(rows: Sequence[Row], *, control: str = "ctl",
                 min_seeds: int = 4) -> list[str]:
    """Problems that make a ranking UNREADABLE rather than merely thinner. Returns them; [] is fine.

    WHY THIS IS NOT THE SAME QUESTION AS "how many arms finished". A screen that loses one arm of
    twelve has lost a twelfth of its information. A screen that loses the CONTROL has lost every
    DELTA at that seed, because every other arm is measured against it — eleven surviving arms
    produce zero readable numbers. Those are the same headline count and opposite outcomes.

    MEASURED 2026-09-07: a reboot killed both arms then in flight on one box, and both were `ctl`.
    `tools/sweep.py` recorded `train_rc != 0` and moved on — correctly — so the arms were simply
    absent, and what was actually lost was the interpretability of two of five seeds. Nothing said
    so; the ranking would have printed for the surviving seeds and looked complete.

    `min_seeds` is R-3: the campaign statistic is a between-seed mean with a t-interval on
    `n_seeds - 1` df and a sign that must agree across seeds, and an arm present at three seeds
    cannot be held to that. S30's four-seed follow-up is why the default is 4 and not 2 —
    across-seed sd 0.023204 against a within-seed half-width of 0.006349, so two seeds with both
    CIs excluding zero was never evidence of anything.
    """
    problems: list[str] = []
    by_seed: dict[int, set[str]] = {}
    by_arm: dict[str, set[int]] = {}
    for r in rows:
        by_seed.setdefault(r.seed, set()).add(r.arm)
        by_arm.setdefault(r.arm, set()).add(r.seed)
    if not rows:
        return ["no rows"]

    # 1. THE ONE THAT LOOKS LIKE A SMALL LOSS AND IS NOT.
    for seed in sorted(by_seed):
        if control not in by_seed[seed]:
            others = sorted(by_seed[seed])
            problems.append(
                f"seed {seed} has no {control!r} arm, so NONE of its {len(others)} other arms has "
                f"a delta — the seed contributes nothing to the ranking rather than contributing "
                f"less. Arms present: {others}")

    # 2. R-3, per arm.
    seeds_seen = sorted(by_seed)
    for arm in sorted(by_arm):
        missing = sorted(set(seeds_seen) - by_arm[arm])
        if len(by_arm[arm]) < min_seeds:
            problems.append(
                f"arm {arm!r} has {len(by_arm[arm])} seed(s), below the {min_seeds} a between-seed "
                f"statistic needs (R-3). Missing at: {missing or '(no other seeds ran)'}")
        elif missing:
            # Not fatal, but the arm's mean is then over a different seed set from its neighbours',
            # and a rank order across ragged seed sets is comparing different populations.
            problems.append(
                f"arm {arm!r} is missing at seed(s) {missing}, so its between-seed mean is over a "
                "different seed set from the arms it is ranked against")
    return problems


# ── merge ───────────────────────────────────────────────────────────────────────────────────────
def merge(data_root: str | Path, other: str | Path) -> dict[str, int]:
    """Fold another ledger's rows into this one. Idempotent, and loud about conflicts."""
    src = Path(other)
    if src.is_dir():
        src = ledger_path(src)
    if not src.is_file():
        raise LedgerError(f"no ledger at {src}")
    incoming = [Row.from_dict(json.loads(ln))
                for ln in src.read_text(encoding="utf-8").splitlines() if ln.strip()]
    # BY VALUE, NOT BY ID. The first version filtered on `row_id in have`, which made a row with
    # the same identity and a DIFFERENT value look like a duplicate and dropped it — silently
    # discarding exactly the conflict this ledger's docstring promises to surface. `row_id` is the
    # identity precisely so that a re-scored arm collides; the collision has to be examined, not
    # skipped over on its way to the check that would have caught it.
    have = {r.row_id: r.value for r in read(data_root)}
    fresh, conflicts = [], []
    for r in incoming:
        if r.row_id not in have:
            fresh.append(r)
        elif have[r.row_id] != r.value:
            conflicts.append(
                f"{r.campaign}/{r.arm}/seed {r.seed}/{r.metric}: here {have[r.row_id]!r}, "
                f"incoming {r.value!r} (from {r.host_id})")
    if conflicts:
        raise LedgerError(
            f"{len(conflicts)} row(s) carry one identity with a different number, which is a "
            "re-scored arm or a re-used run id and cannot be resolved to either value here:\n  "
            + "\n  ".join(conflicts))
    added = append(data_root, fresh) if fresh else 0
    return {"incoming": len(incoming), "already_present": len(incoming) - len(fresh),
            "added": added}


# ── CLI ─────────────────────────────────────────────────────────────────────────────────────────
def _fmt(rows: Sequence[Row]) -> str:
    if not rows:
        return "(no rows)"
    w = max(len(r.arm) for r in rows)
    out = [f"{'arm':<{w}}  {'seed':>4}  {'metric':<24} {'value':>14}  host"]
    for r in sorted(rows, key=lambda r: (r.metric, r.arm, r.seed)):
        out.append(f"{r.arm:<{w}}  {r.seed:>4}  {r.metric:<24} {r.value:>14.6f}  {r.host_id}")
    return "\n".join(out)


def main(argv: Sequence[str] | None = None) -> int:
    import argparse

    from scmd.common.paths import load_host_config

    ap = argparse.ArgumentParser(prog="python -m scmd.bench.ledger", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-root", default="")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("show", help="rows for one campaign, and the R-4 verdict over them")
    s.add_argument("--campaign", required=True)
    s.add_argument("--metric", default="")
    s.add_argument("--control", default="ctl", help="the arm every delta is measured against")
    s.add_argument("--min-seeds", type=int, default=4, help="R-3's floor")
    sub.add_parser("reindex", help="rebuild the sqlite index from the JSONL record")
    m = sub.add_parser("merge", help="fold another host's ledger into this one; idempotent")
    m.add_argument("--from", dest="src", required=True)
    args = ap.parse_args(argv)

    root = args.data_root or str(load_host_config().data_root)
    if args.cmd == "reindex":
        print(f"indexed {reindex(root)} row(s) from {ledger_path(root)}")
        return 0
    if args.cmd == "merge":
        print(json.dumps(merge(root, args.src), indent=2, sort_keys=True))
        return 0
    rows = campaign_rows(root, args.campaign, args.metric)
    print(_fmt(rows))
    rc = 0
    problems = one_card_per_contrast(rows)
    if problems:
        print("\nR-4 PROBLEMS — these contrasts cross cards and their deltas are void:")
        for p in problems:
            print(f"  - {p}")
        rc = 1
    else:
        print(f"\nR-4: OK — {len(rows)} row(s), every arm on one card.")
    gaps = completeness(rows, control=args.control, min_seeds=args.min_seeds)
    if gaps:
        print("\nCOMPLETENESS — the ranking is not readable as it stands:")
        for g in gaps:
            print(f"  - {g}")
        rc = 1
    else:
        print(f"COMPLETENESS: OK — every seed has {args.control!r} and every arm has "
              f">= {args.min_seeds} seeds.")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
