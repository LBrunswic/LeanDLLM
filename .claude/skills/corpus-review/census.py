"""CORPUS CENSUS: the closure checks a corpus review should never spend attention on.

    python .claude/skills/corpus-review/census.py
    python .claude/skills/corpus-review/census.py --shard corpus_v3

NOT A MEASUREMENT AND NOT A GATE. It reads manifests, fixtures, `config/gates.toml` and the gap
ledgers; it computes no corpus figure and writes nothing. Everything here is a SET DIFFERENCE — the
class of question a reading pass answers badly and slowly, and a script answers exactly.

WHAT EACH CHECK IS FOR, AND ITS FALSE POSITIVES.

1. SHARDS -- which corpora exist on this host, with `corpus_id`, schema and geometry. A review that
   does not name which corpus_id each figure belongs to is unreadable six weeks later, and this
   project has three (corpus_v1, corpus_v2, corpus_v3). FALSE POSITIVE: none, but absence is not
   evidence -- a shard built on node1 exists there ONLY. Run this on both hosts.

2. FIXTURE DRIFT -- every `tests/fixtures/*.json` carrying a `corpus_id`, checked against the
   shards present. This is the check that stops the highest-damage error in a corpus review:
   quoting a fixture measured over corpus_v2 as though it described corpus_v3. FALSE POSITIVE: a
   fixture whose corpus is legitimately absent on this host reads as `absent`, not as drift.

3. GATE TRIAGE -- for each corpus stage, which `required_measurements` have a bound in
   `[<stage>.thresholds]` and which are required-as-a-key-only. `tools/scoreboard.py` checks key
   PRESENCE for a required measurement, so an unbounded one cannot make a stage RED however bad it
   is. That class is WR-103's, and it is worth re-deriving every time rather than remembering.
   FALSE POSITIVE: the name match is heuristic (`shard.leakage_count` -> `leakage_count_max`); a
   threshold whose key shares no stem with its measurement reads as unbounded. Check the block by
   eye before filing anything on this.

4. GAPS -- open gap ledger entries in the corpus modules (M1/M2/M4/TOK/RUNS). A review that
   rediscovers a recorded gap has spent its budget on the one part of the surface that was already
   paid for. FALSE POSITIVE: `state` strings are not binary -- `fix-implemented-at-S7b` is neither
   open nor closed, and the script prints the string rather than interpreting it.

5. INSTRUMENTS -- `tools/measure/*.py`, and whether each has a fixture and a test. An instrument
   with no test is a number nobody is holding; an instrument with no fixture has never been run to
   completion on this host. FALSE POSITIVE: naming is conventional, not enforced -- an instrument
   whose fixture uses a different stem reads as missing.

READ THE OUTPUT AS A WORK LIST, NOT AS FINDINGS. Nothing here is a defect until a human has read the
authority it points at.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))

#: Stages whose subject is the corpus. `[S19]` is the admission rubric, `[S21]` the multi-library
#: freeze, `[S22]` the v3 pilot that spends it.
CORPUS_STAGES: tuple[str, ...] = ("S2", "S3", "S4", "S5", "S6", "S7", "S7b", "S7c",
                                  "S8", "S8b", "S19", "S21", "S22")

#: Gap-id families that own some part of the corpus surface.
GAP_FAMILIES: tuple[str, ...] = ("GAP-M1-", "GAP-M2-", "GAP-M4-", "GAP-TOK-", "GAP-RUNS-")


def _rule(title: str) -> None:
    print(f"\n{'=' * 78}\n{title}\n{'=' * 78}")


def shards() -> dict[str, str]:
    """Every shard directory on this host, with the manifest's own account of itself."""
    _rule("1 - SHARDS ON THIS HOST")
    try:
        from scmd.common.paths import load_host_config
        cfg = load_host_config()
    except Exception as e:                                    # unknown host is a deliberate error
        print(f"  host config unavailable: {type(e).__name__}: {e}")
        return {}
    root = Path(cfg.shard_root)
    print(f"  host={cfg.name}  shard_root={root}")
    if not root.is_dir():
        print("  (no shard_root on this host -- corpora built elsewhere are not visible here)")
        return {}
    found: dict[str, str] = {}
    for d in sorted(p for p in root.iterdir() if p.is_dir()):
        mp = d / "manifest.json"
        if not mp.is_file():
            print(f"  {d.name:<16} no manifest.json")
            continue
        m = json.loads(mp.read_text(encoding="utf-8"))
        cid = str(m.get("corpus_id", "?"))
        found[d.name] = cid
        geom = m.get("geometry") or {}
        gs = " ".join(f"{k}={v}" for k, v in sorted(geom.items())) if isinstance(geom, dict) else ""
        n = m.get("n_examples", m.get("n", "?"))
        decls = d / "decls.txt"
        nd = sum(1 for _ in decls.open(encoding="utf-8")) if decls.is_file() else "-"
        print(f"  {d.name:<16} corpus_id={cid}  schema={m.get('schema','?')}  "
              f"n_examples={n}  decls={nd}")
        if gs:
            print(f"  {'':<16} {gs}")
    return found


def fixture_drift(known: dict[str, str]) -> None:
    """Which committed fixtures describe which corpus. The trap this exists for is quotation."""
    _rule("2 - FIXTURE corpus_id DRIFT")
    ids = set(known.values())
    fixdir = REPO / "tests" / "fixtures"
    rows: list[tuple[str, str, str]] = []
    for f in sorted(fixdir.glob("*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(d, dict):
            continue
        nested = d.get("shard") if isinstance(d.get("shard"), dict) else {}
        cid = d.get("corpus_id") or nested.get("corpus_id")
        if not cid:
            continue
        name = next((k for k, v in known.items() if v == cid), None)
        verdict = f"-> {name}" if name else ("absent on this host" if ids else "no shards here")
        rows.append((f.name, str(cid), verdict))
    if not rows:
        print("  no fixture carries a corpus_id")
        return
    for n, cid, v in rows:
        print(f"  {n:<40} {cid}  {v}")
    print(f"\n  {len(rows)} fixtures carry a corpus_id; distinct ids: "
          f"{len({c for _, c, _ in rows})}")
    print("  A review MUST name the corpus_id beside every figure it quotes from these.")


def gate_triage() -> None:
    """Required measurements that no threshold can fail. WR-103's class, re-derived."""
    _rule("3 - GATE TRIAGE: required measurements vs thresholds")
    gates = tomllib.loads((REPO / "config" / "gates.toml").read_text(encoding="utf-8"))
    for st in CORPUS_STAGES:
        blk = gates.get(st)
        if not isinstance(blk, dict):
            continue
        req = blk.get("required_measurements") or []
        thr = blk.get("thresholds") or {}
        keys = set(thr)
        unbounded: list[str] = []
        for m in req:
            stem = str(m).split(".")[-1]
            if not any(t == stem or t.startswith(stem + "_") for t in keys):
                unbounded.append(str(m))
        mark = "  <-- unbounded" if unbounded else ""
        print(f"  [{st}] {len(req)} required, {len(keys)} thresholds{mark}")
        for m in unbounded:
            print(f"        key-only (cannot fail): {m}")
        if blk.get("do_not_proceed_if"):
            txt = " ".join(str(blk["do_not_proceed_if"]).split())
            print(f"        do_not_proceed_if: {txt[:150]}{'...' if len(txt) > 150 else ''}")


def gaps() -> None:
    """Open corpus gaps, with the ledger's own state string -- not a paraphrase of it."""
    _rule("4 - CORPUS GAP LEDGER")
    gdir = REPO / "reports" / "gaps"
    if not gdir.is_dir():
        print("  no reports/gaps/")
        return
    seen: dict[str, tuple[str, str, str, str]] = {}
    for f in sorted(gdir.glob("*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        # A ledger is a JSON LIST of gap objects. Do not assume a wrapper key -- the first draft
        # of this script looked for d["gaps"] and reported "no corpus-family gaps found" over a
        # ledger holding seventeen of them, which is the exact failure mode section 4 exists to
        # prevent a reviewer from having.
        entries = d if isinstance(d, list) else ([d] if isinstance(d, dict) and "id" in d else [])
        for g in entries:
            if not isinstance(g, dict):
                continue
            gid = str(g.get("id", ""))
            if not any(gid.startswith(p) for p in GAP_FAMILIES):
                continue
            seen[gid] = (str(g.get("state", "?")), str(g.get("severity", "?")),
                         str(g.get("summary") or "")[:76], f.name)
    if not seen:
        print("  no corpus-family gaps found")
        return
    for gid in sorted(seen):
        state, sev, title, src = seen[gid]
        flag = "*" if not state.startswith("closed") else " "
        print(f" {flag} {gid:<15} {state:<26} {sev:<7} {src:<10} {title}")
    live = [g for g, (s, *_ ) in seen.items() if not s.startswith("closed")]
    print(f"\n  {len(seen)} corpus-family gaps, {len(live)} not closed (*). "
          "'state' is not binary -- read the string, do not bucket it: "
          "'fix-implemented-at-S7b' is neither open nor closed.")


def instruments() -> None:
    """Which measurement passes exist, and which of them anything is holding."""
    _rule("5 - INSTRUMENTS: tools/measure -> fixture -> test")
    mdir = REPO / "tools" / "measure"
    fixdir = REPO / "tests" / "fixtures"
    tdir = REPO / "tests" / "unit"
    tests = {p.name: p.read_text(encoding="utf-8", errors="ignore") for p in tdir.glob("*.py")}
    naked: list[str] = []
    for p in sorted(mdir.glob("*.py")):
        stem = p.stem
        src = p.read_text(encoding="utf-8", errors="ignore")
        # A fixture is claimed by the instrument's OWN source, not by a naming convention:
        # proof_anatomy.py writes `scmd_proof_anatomy.json`, heldout_loss.py writes
        # `heldout_curves.json`. Matching on the stem alone flagged 28 of 36 as fixture-less,
        # which is a noise floor, not a work list.
        claimed = {m for m in re.findall(r"fixtures?[\"'/ ]+([A-Za-z0-9_./-]+\.json)", src)}
        claimed |= {m for m in re.findall(r"[\"']([A-Za-z0-9_-]+\.json)[\"']", src)}
        has_fix = (fixdir / f"{stem}.json").is_file() or (fixdir / stem).is_dir() \
            or any((fixdir / c.split("/")[-1]).is_file() for c in claimed)
        has_test = any(re.search(rf"\b{re.escape(stem)}\b", t) for t in tests.values())
        flags = ("fixture" if has_fix else "  --   ") + "  " + ("test" if has_test else " -- ")
        print(f"  {stem:<28} {flags}")
        if not has_test:
            naked.append(stem)
    if naked:
        print(f"\n  {len(naked)} instrument(s) no test names: {', '.join(naked)}")
        print("  An instrument no test names is a number nobody is holding -- but check by hand")
        print("  before filing: the match is on the module stem and a test may name its fixture.")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__ and __doc__.splitlines()[0])
    ap.add_argument("--shard", default=None, help="name a shard to highlight (informational)")
    a = ap.parse_args()
    print(f"corpus census -- repo {REPO}")
    if a.shard:
        print(f"focus shard: {a.shard}")
    known = shards()
    fixture_drift(known)
    gate_triage()
    gaps()
    instruments()
    print("\nNothing above is a finding. Each line points at an authority; read it before filing.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
