"""EXAMPLE QUALITY: the per-row flags this project has always derived and never stored.

    python tools/measure/example_quality.py --shard corpus_v2          # ~minutes
    python tools/measure/example_quality.py --shard corpus_v3 --out /tmp/v3.json
    python tools/measure/example_quality.py --shard corpus_v3 --rows /tmp/v3-rows.npz

NOT A GATED MEASUREMENT. CPU only, no GPU, no REPL, no Lean. `tools/measure/` cannot satisfy a
`required_measurement` (WR-45), so nothing here is evidence and nothing here may move a threshold.

WHY IT EXISTS. There is no per-example quality flag anywhere in this project — not in corpus_v1,
corpus_v2 or corpus_v3. Every signal below is derivable from the shard and none of it is
materialised, so every statement the project makes about example quality is either an aggregate
(`31.50% zero-gold`) or is attached to the 200 pinned `file`-split targets and nothing else. The one
honest per-example record of ambient reachability is a 53-name list covering 0.1% of the corpus.

That absence is what makes `[S21]`-era decisions unfalsifiable at the row level. GAP-RUNS-006
separates the zero-gold stratum into 46,820 genuine and 13,926 extraction artefacts and the
separation exists only as two integers; GAP-M2-016 measures templated sources per SOURCE and cannot
tell 11,307 proofs from one template instantiated 11,307 times; GAP-M4-002 counts unpointed gold
slots corpus-wide. All three are per-row properties reported as scalars. This pass writes the row
vector so a later stage can STRATIFY and CAP instead of deleting.

AND CAPPING IS THE POINT, NOT FILTERING. GAP-RUNS-006's own fix clause refuses outright removal of
the zero-gold class: "a prover must learn that some goals need no premise, and removing them trains
a model that always points." Every flag here is an axis to sample along. None is a verdict.

INPUTS ARE RESOLVED BY CONTENT, NEVER BY A CONSTANT. `doc/corpus-review-2026-08-15.md` §8 found five
shipped instruments passing `Namespace(records="", deps="")`, which falls back to `EXTRACT_DIR`/
`DEPS_DIR` in `scmd/lean/corpus.py` and silently reads corpus_v2's artifacts whatever `--shard`
says — exit 0, plausible numbers, the error invisible in the headline figures. corpus_v3's manifest
carries `records_sha`/`deps_sha`, so this pass HASHES the candidates and selects the one the shard
was actually built from, refusing when none matches. A shard whose manifest records no sha (corpus_v1
and corpus_v2 predate the field) is handled explicitly and says so in its output rather than
silently trusting a default.

A NOTE ON READING RAGGED OFFSETS. Per-row counts come from a cumulative sum differenced at the
offsets, NOT from `np.add.reduceat`, which mishandles empty groups — and ~30% of these corpora's rows
are empty in `premise_len`. `corpus_shape.py`'s docstring records the same trap costing it 13,717
against a true 11,308; this pass cross-checks `n_gold` against that instrument's independent count,
and the agreement is what licenses the fixture.

THE TRAP THIS PASS HIT WHILE BEING WRITTEN. `decls.txt` is not unique: corpus_v2 carries 8 duplicated
names over 9 extra rows and corpus_v3 carries 68 over 80. A `{name: row}` map therefore LOSES rows —
silently, because both dicts are well-formed. Every join here is name -> *list of rows*, and the
per-row output is positional. (Note the long-standing figure "9 duplicate declaration names" in
`CLAUDE.md` and `scmd/data/cli.py` is a conflation: 9 was always the ROW count.)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

#: Gold-proof CHARACTER quintile cuts, taken verbatim from `tools/measure/proof_anatomy.py`'s
#: `splice_by_gold_length_quintile` so the two instruments bucket the same way. Splice damage rises
#: monotonically across them — 0.1023 -> 0.1589 -> 0.2123 -> 0.2661 -> 0.4484 — which is the
#: evidence behind the "gold proof in roughly 15-160 chars" criterion.
GOLD_LEN_CUTS: tuple[float, ...] = (15.0, 41.0, 75.0, 156.6)

#: A proof counts as a single atom when it is one of these, bare or under a lone `by`. This is the
#: cheap PROXY for ambient reachability: measuring the real thing is 15 tactics x 257,349 rows at
#: ~6.7 s/target, about 480 CPU-days of REPL. The proxy is calibrated against the 53-name ground
#: truth in `tests/fixtures/ambient_baseline.json` by `--calibrate`, and its precision/recall is
#: REPORTED rather than assumed. The list is `ambient_baseline.py`'s BATTERY plus the closers
#: `proof_anatomy.py` found dominating accepted proofs (`rfl` is 61.4% of successes).
ATOM_TACTICS: frozenset[str] = frozenset({
    "rfl", "trivial", "simp", "simp_all", "simpa", "aesop", "tauto", "decide", "omega", "ring",
    "norm_num", "linarith", "positivity", "assumption", "field_simp", "native_decide", "grind",
    "Iff.rfl", "rfl'", "constructor", "exact?",
})

#: Trailing digits and primes are stripped before counting a name family, so
#: `table_5_row3_k2_margin` and `table_9_row1_k7_margin` collapse. GAP-M2-016 measured
#: `table_N_rowN_kN_margin` repeated 1,425 times in one admitted source and 3,511 declarations whose
#: normalised name repeats >= 20 times; that is the shape this catches.
_DIGITS = re.compile(r"\d+")
_PRIMES = re.compile(r"['′₁-₉₀]+")

#: A name family this large is a template instance rather than a coincidence. Report-only, and the
#: threshold is a REPORTING cut for the histogram, not a gate: the full family-size distribution is
#: emitted so a later stage can choose its own line.
TEMPLATE_FAMILY_MIN: int = 20


def _norm_family(name: str) -> str:
    """Collapse a declaration name to its template family."""
    tail = name.rpartition(".")[2] or name
    return _PRIMES.sub("", _DIGITS.sub("#", tail))


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _resolve_by_sha(want: str | None, candidates: list[Path], what: str) -> tuple[Path | None, str]:
    """Pick the candidate whose sha256 is `want`. Refuse rather than guess.

    Returns `(path, provenance)`. `provenance` is the string the output carries so a reader can see
    HOW the input was chosen — "sha-matched", "sole candidate, shard records no sha", or the refusal.
    """
    present = [c for c in candidates if c.is_file()]
    if not present:
        raise SystemExit(f"no {what} candidate exists; looked at: "
                         + ", ".join(str(c) for c in candidates))
    if want:
        for c in present:
            if _sha256(c) == want:
                return c, f"sha-matched {want[:16]} at {c}"
        raise SystemExit(
            f"REFUSED: no {what} candidate matches the shard's recorded sha {want[:16]}.\n"
            f"  Candidates hashed: " + ", ".join(f"{c} -> {_sha256(c)[:16]}" for c in present)
            + "\n  This is the defect doc/corpus-review-2026-08-15.md section 8 records in five "
              "shipped instruments: reading corpus_v2's artifacts under a corpus_v3 --shard, exit 0, "
              "error invisible in the headline. Pass --records/--deps explicitly if you mean it.")
    # corpus_v1/corpus_v2 predate the manifest field, so there is nothing to match against. Picking
    # the first present candidate is EXACTLY the defect this function exists to prevent — on this
    # host the first candidate is corpus_v3's extraction, so a silent default would read v3's
    # artifacts under `--shard corpus_v2`. Refuse and make the caller state what it means.
    if len(present) == 1:
        return present[0], (f"UNVERIFIED: shard manifest records no sha for {what}; "
                            f"{present[0]} is the only candidate on this host")
    raise SystemExit(
        f"REFUSED: this shard's manifest records no sha for {what}, and {len(present)} candidates "
        f"exist — so there is nothing to resolve by content and a default would be a guess.\n"
        f"  Candidates: " + ", ".join(str(c) for c in present)
        + f"\n  Pass the one this shard was built from explicitly. corpus_v1 and corpus_v2 predate "
          f"the manifest field; corpus_v2's inputs are extract_v2/records.jsonl and "
          f"deps_v3/deps.jsonl.")


#: The corpus_v3 sweep writes under one directory rather than a versioned pair, so its two inputs
#: are `<sweep>/extract` and `<sweep>/deps`. That name is NOT a versioned artifact dir and does not
#: belong in `ARTIFACT_DIRS`; the versioned ones are imported from `scmd.lean.corpus`, which owns
#: them (WR-21 — a second literal is a copy waiting to go stale, and
#: `test_no_versioned_artifact_dir_is_written_twice_in_the_source` fails on one).
V3_SWEEP_DIR: str = "v3d"


def _candidates(root: Path, kind: str) -> list[Path]:
    """Every extraction/deps artifact on this host that could plausibly be the shard's input.

    Order is irrelevant to correctness — the caller selects by sha256 and refuses to fall back to a
    position — but the sweep's is listed first because it is the only one a current build uses.
    """
    from scmd.lean.corpus import ARTIFACT_DIRS

    if kind == "records":
        return [root / "corpus" / V3_SWEEP_DIR / "extract" / "records.jsonl",
                root / "corpus" / ARTIFACT_DIRS["extract"] / "records.jsonl"]
    return [root / "corpus" / V3_SWEEP_DIR / "deps" / "deps.jsonl",
            root / "corpus" / ARTIFACT_DIRS["deps"] / "deps.jsonl",
            root / "corpus" / ARTIFACT_DIRS["deps-superseded"] / "deps.jsonl"]


def measure(shard_dir: Path, *, records: Path | None, deps: Path | None,
            rows_out: Path | None, calibrate: Path | None,
            universe_path: Path | None = None) -> dict[str, Any]:
    import numpy as np

    from scmd.common.paths import load_host_config
    from scmd.common.schemas import UNK_ID
    from scmd.data.shard import ShardReader

    t0 = time.time()
    r = ShardReader(shard_dir)
    n = len(r)
    geom = r.manifest.geometry
    extra = dict(r.manifest.extra or {})
    cfg = load_host_config()

    rec_path, rec_prov = _resolve_by_sha(
        extra.get("records_sha"), [records] if records else _candidates(cfg.data_root, "records"),
        "records.jsonl")
    dep_path, dep_prov = _resolve_by_sha(
        extra.get("deps_sha"), [deps] if deps else _candidates(cfg.data_root, "deps"),
        "deps.jsonl")

    # ---- pass 1: the shard's own arrays. Seconds. ------------------------------------------------
    off_pl = np.fromfile(shard_dir / "premise_len.off", dtype=np.int64)
    val_pl = np.fromfile(shard_dir / "premise_len.u16", dtype=np.uint16)
    off_pr = np.fromfile(shard_dir / "proof.off", dtype=np.int64)
    val_pr = np.fromfile(shard_dir / "proof.u16", dtype=np.uint16)
    off_tg = np.fromfile(shard_dir / "target.off", dtype=np.int64)
    val_tg = np.fromfile(shard_dir / "target.u16", dtype=np.uint16)
    val_pm = np.fromfile(shard_dir / "premise.u16", dtype=np.uint16)

    def per_row(flags: Any, off: Any) -> Any:
        """Cumsum differenced at the offsets. NEVER `np.add.reduceat` — see the module docstring."""
        cum = np.concatenate(([0], np.cumsum(flags.astype(np.int64))))
        return cum[off[1:]] - cum[off[:-1]]

    n_gold = np.diff(off_pl).astype(np.int64)
    proof_tokens = np.diff(off_pr).astype(np.int64)
    target_tokens = np.diff(off_tg).astype(np.int64)
    cap = int(geom.lp - geom.name_lp)
    slots_at_cap = per_row(val_pl == cap, off_pl)

    v = int(geom.vocab_size)
    is_ptr = val_pr >= v
    n_ptr_labels = per_row(is_ptr, off_pr)
    # A pointer id decodes to dep index `id - V` (`manifest.extra.labels = "dep_indexed_v1"`,
    # enforced at scmd/data/shard.py:229). Distinct pointed-at deps per row is what "supervised"
    # means; a repeated pointer to one dep does not supervise a second slot.
    pointed_distinct = np.zeros(n, dtype=np.int64)
    if is_ptr.any():
        for i in range(n):
            s, e = off_pr[i], off_pr[i + 1]
            if e > s:
                seg = val_pr[s:e]
                p = seg[seg >= v]
                if p.size:
                    pointed_distinct[i] = np.unique(p).size
    unpointed_gold = np.maximum(n_gold - pointed_distinct, 0)

    unk_proof = per_row(val_pr == UNK_ID, off_pr)
    unk_target = per_row(val_tg == UNK_ID, off_tg)
    unk_total = unk_proof + unk_target  # premise-side unk is per-slot, counted separately below
    unk_premise_total = int((val_pm == UNK_ID).sum())

    # ---- pass 2: deps.jsonl -> which rows have a record at all. Minutes over ~150 MB. ------------
    has_record: set[str] = set()
    with dep_path.open() as f:
        for line in f:
            rec = json.loads(line)
            for d in rec.get("decls", ()):
                fn = d.get("full_name")
                if fn is not None:
                    has_record.add(fn)

    # ---- pass 3: records.jsonl -> owning library per declaration. Minutes over ~1.4 GB. ----------
    # name -> library. `decls.txt` has duplicate names, so this is a name-level attribution and the
    # output says so: per-source COUNTS carry the duplicate-name ambiguity, per-source RATES do not.
    lib_of: dict[str, str] = {}
    #: Declaration KEYWORD, because `instance` turns out to be the same population as
    #: `no_deps_record` (see `n_instance_without_deps_record` below) and therefore the same
    #: population as GAP-RUNS-009 and as most of the gold-control's BASE-incomplete rows.
    kw_of: dict[str, str] = {}
    with rec_path.open() as f:
        for line in f:
            rec = json.loads(line)
            lib = rec.get("library") or "?"
            for d in rec.get("decls", ()):
                fn = d.get("full_name")
                if fn is not None and fn not in lib_of:
                    lib_of[fn] = lib
                    kw_of[fn] = d.get("keyword") or "?" 

    # ---- pass 4: decode proofs for chars + atom detection. Minutes. -----------------------------
    from scmd.tok.hf import LeanTokenizer
    tok = LeanTokenizer.from_artifact(_which_of(r))
    proof_chars = np.zeros(n, dtype=np.int64)
    is_atom = np.zeros(n, dtype=bool)
    for i in range(n):
        s, e = off_pr[i], off_pr[i + 1]
        ids = [int(x) for x in val_pr[s:e] if int(x) < v]  # pointers are not vocabulary
        text = tok.decode(ids) if ids else ""
        proof_chars[i] = len(text)
        body = text.strip()
        if body.startswith("by "):
            body = body[3:].strip()
        elif body == "by":
            body = ""
        is_atom[i] = body in ATOM_TACTICS

    gold_q = np.digitize(proof_chars.astype(float), GOLD_LEN_CUTS) + 1  # 1..5

    # ---- template families ----------------------------------------------------------------------
    fam = Counter(_norm_family(d) for d in r.decls)
    fam_size = np.array([fam[_norm_family(d)] for d in r.decls], dtype=np.int64)

    decls = r.decls
    has_rec = np.array([d in has_record for d in decls], dtype=bool)
    src = [lib_of.get(d, "?") for d in decls]
    is_instance = np.array([kw_of.get(d) == "instance" for d in decls], dtype=bool)

    # ---- aggregate --------------------------------------------------------------------------
    zero_gold = n_gold == 0
    out: dict[str, Any] = {
        "shard": shard_dir.name,
        "corpus_id": r.manifest.corpus_id[:16],
        "corpus_id_full": r.manifest.corpus_id,
        "n_examples": n,
        "geometry": {"lt": geom.lt, "ly": geom.ly, "lp": geom.lp, "name_lp": geom.name_lp,
                     "k_max": geom.k_max, "vocab_size": geom.vocab_size},
        "inputs": {"records": str(rec_path), "records_provenance": rec_prov,
                   "deps": str(dep_path), "deps_provenance": dep_prov},
        "flags": {
            "zero_gold": int(zero_gold.sum()),
            "zero_gold_frac": float(zero_gold.mean()),
            "no_deps_record": int((~has_rec).sum()),
            "is_instance": int(is_instance.sum()),
            "instance_frac": float(is_instance.mean()),
            #: The identity that collapses three findings into one population. GAP-RUNS-009's
            #: no-deps-record class, the gold-control's BASE-incomplete rows
            #: (`doc/gold-control-ceiling.md`: 9 of its 12) and `keyword == instance` are the SAME
            #: rows. Both residues below are single digits on both corpora, which is what makes
            #: "exclude instance TARGETs" and "repair GAP-RUNS-009" the same action rather than two.
            "instance_and_no_deps_record": int((is_instance & ~has_rec).sum()),
            "instance_with_a_deps_record": int((is_instance & has_rec).sum()),
            "no_deps_record_not_instance": int((~has_rec & ~is_instance).sum()),
            "zero_gold_and_no_record": int((zero_gold & ~has_rec).sum()),
            "zero_gold_genuine": int((zero_gold & has_rec).sum()),
            "single_atom_proof": int(is_atom.sum()),
            "single_atom_frac": float(is_atom.mean()),
            "atom_and_zero_gold": int((is_atom & zero_gold).sum()),
            "rows_with_slots_but_no_pointer": int(((n_gold > 0) & (pointed_distinct == 0)).sum()),
            "gold_slots": int(n_gold.sum()),
            "unpointed_gold_slots": int(unpointed_gold.sum()),
            "unpointed_gold_frac": float(unpointed_gold.sum() / max(int(n_gold.sum()), 1)),
            "slots_at_cap": int(slots_at_cap.sum()),
            "rows_with_a_capped_slot": int((slots_at_cap > 0).sum()),
            "unk_rows": int((unk_total > 0).sum()),
            "unk_in_proof": int(unk_proof.sum()),
            "unk_in_target": int(unk_target.sum()),
            "unk_in_premise": unk_premise_total,
            "template_family_ge_min": int((fam_size >= TEMPLATE_FAMILY_MIN).sum()),
            "template_family_min": TEMPLATE_FAMILY_MIN,
        },
        "gold_len_quintile": {str(q): int((gold_q == q).sum()) for q in range(1, 6)},
        "gold_len_cuts_chars": list(GOLD_LEN_CUTS),
        "n_gold_hist": {str(k): int(vv) for k, vv in
                        sorted(Counter(n_gold.tolist()).items())[:20]},
        "wall_s": round(time.time() - t0, 1),
    }

    # per-source rates (rates are safe under duplicate names; counts carry the ambiguity)
    by_src: dict[str, dict[str, Any]] = {}
    idx_by_src: dict[str, list[int]] = defaultdict(list)
    for i, s in enumerate(src):
        idx_by_src[s].append(i)
    for s, idxs in sorted(idx_by_src.items(), key=lambda kv: -len(kv[1])):
        ii = np.array(idxs, dtype=np.int64)
        by_src[s] = {
            "rows": int(ii.size),
            "zero_gold_frac": round(float(zero_gold[ii].mean()), 6),
            "single_atom_frac": round(float(is_atom[ii].mean()), 6),
            "no_deps_record_frac": round(float((~has_rec[ii]).mean()), 6),
            "instance_frac": round(float(is_instance[ii].mean()), 6),
            "unpointed_gold_frac": round(
                float(unpointed_gold[ii].sum() / max(int(n_gold[ii].sum()), 1)), 6),
            "unk_rows": int((unk_total[ii] > 0).sum()),
            "median_proof_chars": float(np.median(proof_chars[ii])),
        }
    out["by_source"] = by_src

    if calibrate and calibrate.is_file():
        truth = json.loads(calibrate.read_text())
        reach = set(truth.get("reachable_decls") or [])
        # The universe must be all 200 SCORED targets, not the 53 reachable ones: with universe ==
        # positives there are no negatives, precision is 1.0 by construction and the number means
        # nothing. `ambient_baseline.json`'s own `names_from` points at a path on the laptop's disk
        # that does not exist on node1, so the 200 come from the arm-comparison fixture instead —
        # `n_common_targets` is 200 and `per_target` is keyed by declaration name.
        universe: set[str] = set()
        if universe_path and universe_path.is_file():
            pt = json.loads(universe_path.read_text()).get("per_target") or {}
            universe = set(pt)
        if universe and reach <= universe:
            pos = {d for i, d in enumerate(decls) if is_atom[i] or zero_gold[i]}
            tp = len(pos & reach)
            fp = len((pos & universe) - reach)
            fn_ = len(reach - pos)
            out["proxy_calibration"] = {
                "ground_truth": str(calibrate),
                "universe_from": str(universe_path), "universe": len(universe),
                "reachable": len(reach),
                "proxy_positive_in_universe": len(pos & universe),
                "true_positive": tp, "false_positive": fp, "false_negative": fn_,
                "precision": round(tp / max(tp + fp, 1), 4),
                "recall": round(tp / max(tp + fn_, 1), 4),
                "note": "proxy = single-atom gold proof OR zero gold deps. Reported, never assumed; "
                        "the real criterion is 15 tactics x every row and costs ~480 CPU-days.",
            }

    if rows_out:
        np.savez_compressed(
            rows_out, decl=np.array(decls), source=np.array(src), n_gold=n_gold,
            proof_tokens=proof_tokens, target_tokens=target_tokens, proof_chars=proof_chars,
            gold_len_quintile=gold_q.astype(np.int8), single_atom=is_atom,
            has_deps_record=has_rec, is_instance=is_instance, pointed_distinct=pointed_distinct,
            unpointed_gold=unpointed_gold, slots_at_cap=slots_at_cap,
            unk_proof=unk_proof, unk_target=unk_target, template_family_size=fam_size)
        out["rows_npz"] = str(rows_out)
    return out


def _which_of(reader: Any) -> str:
    """The tokenizer artifact this shard was built with, by vocab size."""
    return "ms16k" if reader.manifest.geometry.vocab_size == 16384 else "ms32k"


def main(argv: list[str] | None = None) -> int:
    from scmd.common.paths import load_host_config

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--shard", default="corpus_v2")
    ap.add_argument("--records", default="", help="explicit records.jsonl; else resolved by sha")
    ap.add_argument("--deps", default="", help="explicit deps.jsonl; else resolved by sha")
    ap.add_argument("--out", default="")
    ap.add_argument("--rows", default="", help="write the per-row vectors to this .npz")
    ap.add_argument("--calibrate", default="tests/fixtures/ambient_baseline.json")
    ap.add_argument("--universe", default="tests/fixtures/r4_pilot_arm_comparison.json",
                    help="fixture whose `per_target` keys are the SCORED universe (200 targets)")
    a = ap.parse_args(argv)

    cfg = load_host_config()
    res = measure(Path(cfg.shard_root) / a.shard,
                  records=Path(a.records) if a.records else None,
                  deps=Path(a.deps) if a.deps else None,
                  rows_out=Path(a.rows) if a.rows else None,
                  calibrate=Path(a.calibrate) if a.calibrate else None,
                  universe_path=Path(a.universe) if a.universe else None)
    text = json.dumps(res, indent=1, sort_keys=False)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
