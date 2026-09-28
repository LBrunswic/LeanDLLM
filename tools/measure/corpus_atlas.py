"""CORPUS ATLAS — one numeric row per extracted declaration, over the whole corpus.

    # the corpus v5 was built from, ~10 min on node1 at 16 workers
    python tools/measure/corpus_atlas.py --corpus v5_all_raw --workers 16 \\
        --env-names /data/scmd/lean/env_names_v5_mathlib.tsv \\
        --out /data/scmd/data/atlas/v5

    # a shakeout on the small re-extraction, seconds
    python tools/measure/corpus_atlas.py --corpus v5_mathlib_redo --limit 2000 --out /tmp/atlas

    # explicit paths, for a corpus whose layout is not `<root>/{records,deps}.jsonl`
    python tools/measure/corpus_atlas.py --records .../extract/records.jsonl \\
        --deps .../deps/deps.jsonl --out /tmp/atlas

NOT A GATED MEASUREMENT. CPU only, no GPU, no REPL, no Lean — it reads the extraction artifacts and
nothing else, so it can run while the card is busy and it cannot satisfy a `required_measurement`
(WR-45). `scmd/data/atlas.py` holds every definition; this file is the pass that applies them.

WHAT IT ANSWERS THAT NOTHING ELSE DOES
──────────────────────────────────────
`tools/measure/corpus_shape.py` and `example_quality.py` read a SHARD — post-tokenisation,
post-budget, post-`build`. That is the right level for "what will the decoder see" and the wrong one
for "what did we collect": the shard has no module, no library, no term structure, no premise
statement, and its lengths are in tokens of one tokenizer. This pass reads one level up, where the
answers still exist, and writes them as columns so any later question is a mask rather than a
re-read of 9.1 GB.

The seven axes it was built for are listed in `scmd/data/atlas.py`'s docstring, with the column that
answers each. The one worth naming here is **`n_charged_outside_base`** — the gold proof charges a
premise that is not in `BASE` — because that is C2' from `doc/corpus-quality-criteria.md` §3,
which has only ever been measured on 200 targets by a REPL gold-control campaign (12/200 = 6.0%,
Wilson [3.0%, 9.7%]). Here it is a column over every row that has spans. It is a PROXY and it
over-counts; `ChargeCounts`' docstring states both directions and neither may be dropped when the
number is quoted.

THE TWO PHASES, AND WHY THE JOIN CANNOT HAPPEN IN A WORKER
──────────────────────────────────────────────────────────
Premise LENGTH is the length of another declaration's statement, so it needs an index over the
whole corpus — which does not exist until every record has been read. So:

  phase 1 (parallel, over byte ranges of `records.jsonl`)  per-decl structure, tactic census, and
          the charge counts, which need only that row's own spans plus its `deps.jsonl` entry;
  phase 2 (serial, in the parent)                          the premise join, once the name index is
          complete.

A worker that tried to do the join would either see a partial index — and silently report every
forward reference as `unindexed` — or need the whole corpus in every process.

RESOLUTION OF INPUTS IS BY PATH, AND IT IS PRINTED
──────────────────────────────────────────────────
`doc/corpus-review-2026-08-15.md` §8 found five shipped instruments that fell back to a default
`EXTRACT_DIR` and silently read a different corpus than the flag named — exit 0, plausible numbers.
This pass never guesses: `--corpus` resolves to `<data_root>/corpus/<name>/` and refuses if the two
files are not there, `--records`/`--deps` override it, and `META.json` records the absolute path,
size, mtime and (with `--hash-inputs`) the sha256 of each file actually opened.

MEMORY. Each worker loads its own copy of `deps.jsonl`'s index (~1.5 GB at v5 scale) and of the name
table (~0.4 GB), because forking a 722k-entry dict and then touching it copies it anyway. At 16
workers that is ~30 GB — fine on node1, not fine on the laptop, where `--workers 4` is the setting.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Iterator

_REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_REPO))

from scmd.common.ids import sha256_file                                    # noqa: E402
from scmd.common.paths import load_host_config                             # noqa: E402
from scmd.data.atlas import (ATLAS_VERSION, CHARGE_BASIS, COLUMNS,         # noqa: E402
                             SUBJECT_KIND, ChargeCounts, PremiseIndexEntry, charge_counts,
                             occurrence_chars, premise_stats, proof_shape, role_of, row_for,
                             solution_key_of, subject_of, term_shape, theory_of, topic_of)

#: How many byte ranges each worker is handed. More than one, because file records vary by three
#: orders of magnitude in size and a single range per worker leaves the pass waiting on whichever
#: one drew `Mathlib/Analysis/SpecialFunctions/Trigonometric/Basic.lean`.
CHUNKS_PER_WORKER: int = 4

# ══ the per-worker state ═════════════════════════════════════════════════════════════════════════

_DEPS: dict[str, dict[str, Any]] = {}
_IS_PREMISE = None  # set by `_init`; a predicate over constant names
_IS_THEOREM = None  # `NameUniverse.is_theorem` — proof-carrying constants, not type vocabulary
_WITH_OCC = True    # the premise-occurrence pass; the one column group that is not free
_UNI = None         # the NameUniverse, for the v3 re-resolution columns (None without a table)


def _load_deps(path: Path) -> tuple[dict[Any, dict[str, Any]], int]:
    """The decl's dep record under `(module, full_name)` AND, first record wins, under `full_name`;
    and the collision count (records whose name an earlier record already took). Never merged: a
    name declared twice is two declarations, and silently unioning their dep sets would manufacture
    premises for both. The MODULE key is the exact one (corpus_v5c: 1,351 names are declared in
    several FLT environments with different deps); the name key serves a reader that has no module."""
    out: dict[Any, dict[str, Any]] = {}
    collisions = 0
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            rec = json.loads(line)
            for d in rec.get("decls", ()):
                name = d.get("full_name")
                if name is None:
                    continue
                mkey = (str(d.get("module") or rec.get("module") or ""), name)
                if name in out:
                    collisions += 1
                    out[mkey] = _project_dep(d)
                    continue
                out[name] = out[mkey] = _project_dep(d)
    return out, collisions


def _project_dep(d: dict[str, Any]) -> dict[str, Any]:
    """PROJECTED, not stored whole. A dep record carries `ambiguous`, `unconfirmed` and `shadowed`
    name lists that nothing here reads, and 722k of them is gigabytes per worker for fields no
    column consumes."""
    return {
        "deps": tuple(sys.intern(x) for x in d.get("deps", ()) or ()),
        "n_deps": d.get("n_deps", 0), "n_ambient": d.get("n_ambient", 0),
        "n_unresolved": d.get("n_unresolved", 0),
        "n_confirmed": d.get("n_confirmed", 0),
        "n_unconfirmed": d.get("n_unconfirmed", 0),
        "n_ambiguous": d.get("n_ambiguous", 0),
        "shadowed": tuple(d.get("shadowed", ()) or ()),
        "n_dot_on_local": d.get("n_dot_on_local", 0),
        "n_used_constants": d.get("n_used_constants", 0),
        # v3: `deps_patch.py`'s provenance stamp, so `has_patch` reads the bytes.
        "patched": bool(d.get("patched")),
    }


def _init(deps_path: str, env_names: str, premise_prefixes: tuple[str, ...] = (),
          with_occurrences: bool = True) -> None:
    global _DEPS, _IS_PREMISE, _IS_THEOREM, _WITH_OCC, _UNI
    _WITH_OCC = bool(with_occurrences)
    _DEPS, _ = _load_deps(Path(deps_path))
    if env_names:
        from scmd.lean.ambient import DEFAULT_PREMISE_PREFIXES, NameUniverse
        uni = NameUniverse.load(env_names,
                                premise_prefixes=premise_prefixes or DEFAULT_PREMISE_PREFIXES)
        # v3: private-aware. `used_constants` names a private helper in its mangled form and the
        # public table never holds it, so `uni.is_premise` alone left every charged private helper
        # out of `n_charged_outside_base` (2026-09-25).
        from scmd.data.premise_audit import premise_predicate
        _IS_PREMISE = premise_predicate(uni)
        _IS_THEOREM = uni.is_theorem
        _UNI = uni
    else:
        # NOT a silent degradation: `charge_basis` stays 1 but every charged constant counts as
        # ambient, so `n_charged_outside_base` reads 0 everywhere. The driver refuses to write a
        # summary claiming a sufficiency figure without a name table; see `_summarise`.
        _IS_PREMISE = lambda _name: False  # noqa: E731
        _IS_THEOREM = None


def _outside(d: dict[str, Any], dep: dict[str, Any] | None,
             module: str) -> tuple[int, int, int] | None:
    """The v3 columns. `None` (-> -1) without a name table, a deps record or a proof to lex."""
    if _UNI is None or dep is None or not d.get("proof_source"):
        return None
    from scmd.data.premise_audit import outside_counts
    return outside_counts(d, dep.get("deps", ()), _UNI, module=module)


def _iter_lines(path: Path, start: int, end: int) -> Iterator[str]:
    """Lines whose START offset lies in `[start, end)`. The first partial line belongs to the
    previous range and is dropped there rather than parsed twice."""
    with path.open("rb") as fh:
        if start:
            fh.seek(start - 1)
            if fh.read(1) != b"\n":
                fh.readline()
        else:
            fh.seek(0)
        while fh.tell() < end:
            raw = fh.readline()
            if not raw:
                return
            yield raw.decode("utf-8")


def _scan(task: tuple[str, int, int, int]) -> dict[str, Any]:
    """One byte range of `records.jsonl` -> rows, names, and the index entries it can supply."""
    path_s, start, end, limit = task
    path = Path(path_s)
    rows: list[tuple[int, ...]] = []
    names: list[str] = []
    modules: list[str] = []
    libraries: list[str] = []
    keywords: list[str] = []
    # name -> (library, module, type_chars, type_atoms, is_thm) with STRING library/module; the
    # parent interns them once it has the global tables.
    index: dict[str, tuple[str, str, int, int, int]] = {}
    #: Position of each emitted row among ALL declarations OF THIS RANGE, and the range's total.
    #: The parent turns the pair into a global ordinal by adding the prefix sum of the totals,
    #: which is exact because the ranges partition the file in order and `_iter_lines` reads whole
    #: lines. The counter advances over declarations the scan DROPS as well, so it indexes the
    #: file's declaration stream rather than this pass's output — the same integer
    #: `scmd.tok.corpus.iter_blocks(with_ord=True)` stamps and the shard stores in `prov`.
    ord_in_range: list[int] = []
    n_decls_all = 0
    n_files = n_decls = n_dropped_no_name = 0
    kw_counts: dict[str, int] = {}

    for line in _iter_lines(path, start, end):
        if not line.strip():
            continue
        rec = json.loads(line)
        n_files += 1
        library = rec.get("library") or "?"
        module = rec.get("module") or "?"
        file_ok = bool(rec.get("ok", True))
        n_problems = len(rec.get("problems", ()) or ())
        for d in rec.get("decls", ()):
            my_ord = n_decls_all
            n_decls_all += 1
            name = d.get("full_name")
            if not name:
                n_dropped_no_name += 1
                continue
            n_decls += 1
            dep = _DEPS.get((str(d.get("module") or module), name)) or _DEPS.get(name)
            shape = term_shape(d.get("pp_type"))
            spans = d.get("spans") or ()
            proof = proof_shape(d.get("proof_source"), spans)
            charged = charge_counts(spans, dep.get("deps", ()) if dep else (),
                                    is_premise=_IS_PREMISE, is_theorem=_IS_THEOREM)
            kw = d.get("keyword") or "?"
            kw_counts[kw] = kw_counts.get(kw, 0) + 1
            dmod = d.get("module") or module
            occ = occurrence_chars(
                d.get("proof_source") or "", (dep or {}).get("deps", ()) or (),
                used_constants=[c for sp in spans for c in (sp.get("used_constants") or ())],
                stmt_source=d.get("stmt_source") or "") if _WITH_OCC else None
            rows.append(row_for(d, dep, library_id=-1, module_id=-1, keyword_id=-1,
                                file_ok=file_ok, n_file_problems=n_problems,
                                shape=shape, proof=proof, prem=None,
                                charged=charged,
                                stmt_chars=len(d.get("stmt_source") or "") or -1,
                                occ=occ, outside=_outside(d, dep, dmod)))
            ord_in_range.append(my_ord)
            names.append(name)
            modules.append(dmod)
            libraries.append(library)
            keywords.append(kw)
            index.setdefault(name, (library, dmod, shape.chars, shape.atoms,
                                    int(bool(d.get("is_thm")))))
            if limit and len(rows) >= limit:
                break
        if limit and len(rows) >= limit:
            break
    return {"rows": rows, "names": names, "modules": modules, "libraries": libraries,
            "keywords": keywords, "index": index, "n_files": n_files, "n_decls": n_decls,
            "n_dropped_no_name": n_dropped_no_name, "kw_counts": kw_counts,
            "ord_in_range": ord_in_range, "n_decls_all": n_decls_all, "start": start}


# ══ phase 2: the premise join ════════════════════════════════════════════════════════════════════

def _join_premises(rows: list[list[int]], names: list[str], lib_ids, mod_ids,
                   module_tab: list[str], index: dict[str, PremiseIndexEntry],
                   deps: dict[str, dict[str, Any]], col: dict[str, int]) -> dict[str, int]:
    """Fill the twelve premise columns in place. Returns coverage counters for the summary."""
    n_rows_joined = n_rows_no_record = 0
    for i, name in enumerate(names):
        dep = deps.get((module_tab[int(mod_ids[i])], name)) or deps.get(name)
        if dep is None:
            n_rows_no_record += 1
            continue
        st = premise_stats(dep.get("deps", ()), index=index, modules=module_tab,
                           self_library=int(lib_ids[i]), self_module=module_tab[int(mod_ids[i])])
        r = rows[i]
        r[col["n_prem_indexed"]] = st.n_indexed
        r[col["n_prem_unindexed"]] = st.n_unindexed
        r[col["prem_chars_sum"]] = st.chars_sum
        r[col["prem_chars_max"]] = st.chars_max
        r[col["prem_atoms_sum"]] = st.atoms_sum
        r[col["prem_atoms_max"]] = st.atoms_max
        r[col["n_prem_thm"]] = st.n_thm
        r[col["n_prem_same_module"]] = st.n_same_module
        r[col["n_prem_same_theory"]] = st.n_same_theory
        r[col["n_prem_same_library"]] = st.n_same_library
        r[col["n_prem_cross_library"]] = st.n_cross_library
        r[col["prem_max_distance"]] = st.max_distance
        n_rows_joined += 1
    return {"n_rows_joined": n_rows_joined, "n_rows_without_deps_record": n_rows_no_record}


# ══ summary ══════════════════════════════════════════════════════════════════════════════════════

PCTS: tuple[float, ...] = (50.0, 75.0, 90.0, 95.0, 99.0, 99.9)


def _dist(a, *, where=None) -> dict[str, Any]:
    import numpy as np
    a = np.asarray(a)
    if where is not None:
        a = a[where]
    a = a[a >= 0]  # `-1` is not-measurable and must never enter a mean
    if a.size == 0:
        return {"n": 0}
    q = np.percentile(a, list(PCTS))
    return {"n": int(a.size), "mean": float(a.mean()), "min": int(a.min()), "max": int(a.max()),
            **{f"p{p:g}": float(v) for p, v in zip(PCTS, q)}}


def _summarise(cols: dict[str, Any], names: list[str], tabs: dict[str, list[str]], *,
               have_universe: bool) -> dict[str, Any]:
    import numpy as np

    n = len(names)
    is_thm = cols["is_thm"].astype(bool)
    has_proof = cols["proof_chars"] > 0
    target = is_thm & has_proof          # the population a training instance can be drawn from
    has_dep = cols["has_deps_record"].astype(bool)
    spans_known = cols["charge_basis"] == 1

    def _by(key_ids, table: list[str], mask=None) -> dict[str, int]:
        ids = key_ids if mask is None else key_ids[mask]
        counts = np.bincount(ids, minlength=len(table))
        return {table[i]: int(c) for i, c in enumerate(counts) if c}

    theories = [theory_of(m) for m in tabs["modules"]]
    topics = [topic_of(m) for m in tabs["modules"]]
    th_tab = sorted(set(theories))
    th_of = {t: i for i, t in enumerate(th_tab)}
    th_ids = np.asarray([th_of[theories[i]] for i in cols["module"]], dtype=np.int32)
    tp_tab = sorted(set(topics))
    tp_of = {t: i for i, t in enumerate(tp_tab)}
    tp_ids = np.asarray([tp_of[topics[i]] for i in cols["module"]], dtype=np.int32)

    out: dict[str, Any] = {
        "_doc": "corpus atlas aggregate. NOT A GATED MEASUREMENT (WR-45).",
        "atlas_version": ATLAS_VERSION,
        "n_declarations": n,
        "n_theorems": int(is_thm.sum()),
        "n_with_value": int(has_proof.sum()),
        "n_target_population": int(target.sum()),
        "n_with_deps_record": int(has_dep.sum()),
        "n_without_deps_record": int((~has_dep).sum()),
        "origin": {
            "by_library": _by(cols["library"], tabs["library_tab"]),
            "by_library_targets": _by(cols["library"], tabs["library_tab"], target),
            "n_modules": len(tabs["module_tab"]),
            "n_theories": len(th_tab),
            "by_theory_targets": dict(sorted(_by(th_ids, th_tab, target).items(),
                                             key=lambda kv: -kv[1])),
            "top_topics_targets": dict(sorted(_by(tp_ids, tp_tab, target).items(),
                                              key=lambda kv: -kv[1])[:40]),
            "by_keyword": _by(cols["keyword"], tabs["keyword_tab"]),
        },
        "gold": {
            "n_tactic_proofs": int((cols["has_tactic_proof"] == 1).sum()),
            "n_term_proofs": int((target & (cols["is_term_mode"] == 1)).sum()),
            "n_degenerate": int((target & (cols["is_degenerate"] == 1)).sum()),
            "n_with_sorry": int((cols["has_sorry"] == 1).sum()),
            "n_native_decide": int((cols["has_native_decide"] == 1).sum()),
            "n_file_not_ok": int((cols["file_ok"] == 0).sum()),
            "n_from_file_with_problems": int((cols["n_file_problems"] > 0).sum()),
            "proof_chars": _dist(cols["proof_chars"], where=target),
            "proof_atoms": _dist(cols["proof_atoms"], where=target),
            "proof_lines": _dist(cols["proof_lines"], where=target),
            "n_tactics": _dist(cols["n_tactics"], where=target & (cols["has_tactic_proof"] == 1)),
            "tactic_max_depth": _dist(cols["tactic_max_depth"],
                                      where=target & (cols["has_tactic_proof"] == 1)),
            "tactic_families": {fam: int(cols[f"n_tac_{fam}"][target].sum())
                                for fam in ("have", "rw", "simp", "auto", "case", "close",
                                            "intro", "other")},
        },
        "statement": {
            "type_chars": _dist(cols["type_chars"], where=target),
            "type_atoms": _dist(cols["type_atoms"], where=target),
            "type_depth": _dist(cols["type_depth"], where=target),
            "type_nodes": _dist(cols["type_nodes"], where=target),
            "type_dag_nodes": _dist(cols["type_dag_nodes"], where=target),
            "concl_chars": _dist(cols["concl_chars"], where=target),
            "n_binder_explicit": _dist(cols["n_binder_explicit"], where=target),
            "n_binder_implicit": _dist(cols["n_binder_implicit"], where=target),
            "n_binder_instance": _dist(cols["n_binder_instance"], where=target),
            "n_arrows": _dist(cols["n_arrows"], where=target),
            "n_truncated_scan": int(cols["type_truncated"].sum()),
            "mean_sharing": float(np.mean(
                1.0 - (cols["type_dag_nodes"][target & (cols["type_nodes"] > 0)]
                       / np.maximum(1, cols["type_nodes"][target & (cols["type_nodes"] > 0)])))),
        },
        "base": {
            "n_deps": _dist(cols["n_deps"], where=target & has_dep),
            "n_zero_gold": int((target & has_dep & (cols["n_deps"] == 0)).sum()),
            "n_ambient": _dist(cols["n_ambient"], where=target & has_dep),
            "n_unresolved": _dist(cols["n_unresolved"], where=target & has_dep),
            "prem_chars_max": _dist(cols["prem_chars_max"],
                                    where=target & has_dep & (cols["n_prem_indexed"] > 0)),
            "prem_chars_mean_per_row": _dist(
                (cols["prem_chars_sum"] // np.maximum(1, cols["n_prem_indexed"])),
                where=target & has_dep & (cols["n_prem_indexed"] > 0)),
            "prem_atoms_max": _dist(cols["prem_atoms_max"],
                                    where=target & has_dep & (cols["n_prem_indexed"] > 0)),
            "n_prem_indexed": _dist(cols["n_prem_indexed"], where=target & has_dep),
            "n_prem_unindexed": _dist(cols["n_prem_unindexed"], where=target & has_dep),
            "locality": {
                "same_module": int(cols["n_prem_same_module"][target & has_dep].sum()),
                "same_theory": int(cols["n_prem_same_theory"][target & has_dep].sum()),
                "same_library": int(cols["n_prem_same_library"][target & has_dep].sum()),
                "cross_library": int(cols["n_prem_cross_library"][target & has_dep].sum()),
                "unindexed": int(cols["n_prem_unindexed"][target & has_dep].sum()),
            },
            "n_standalone_targets": int((target & has_dep & (cols["n_deps"] == 0)).sum()),
        },
        "sufficiency": {
            "_doc": ("`n_charged_outside_base > 0` is the C2' PROXY, not the gold-control. It "
                     "over-counts: `used_constants` includes instances and projections nobody "
                     "would call a premise. Read it as a ranking until it is calibrated against "
                     "the 200 gold-control rows."),
            "name_table_loaded": bool(have_universe),
            "charge_basis": CHARGE_BASIS,
            "n_rows_with_spans": int(spans_known.sum()),
            "n_targets_with_spans": int((target & spans_known).sum()),
            "n_charged": _dist(cols["n_charged"], where=target & spans_known),
            "n_charged_premise": _dist(cols["n_charged_premise"], where=target & spans_known),
            "n_charged_outside_base": _dist(cols["n_charged_outside_base"],
                                            where=target & spans_known),
            "n_charged_thm": _dist(cols["n_charged_thm"], where=target & spans_known),
            "n_thm_outside_base": _dist(cols["n_thm_outside_base"], where=target & spans_known),
            "n_thm_outside_base_manual": _dist(cols["n_thm_outside_base_manual"],
                                               where=target & spans_known),
            "n_targets_thm_outside_base_manual": (
                int((target & spans_known & (cols["n_thm_outside_base_manual"] > 0)).sum())
                if have_universe else None),
            "n_targets_thm_outside_base": (
                int((target & spans_known & (cols["n_thm_outside_base"] > 0)).sum())
                if have_universe else None),
            "n_targets_outside_base": (
                int((target & spans_known & (cols["n_charged_outside_base"] > 0)).sum())
                if have_universe else None),
            "n_deps_uncharged": _dist(cols["n_deps_uncharged"], where=target & spans_known),
        },
    }
    if not have_universe:
        out["sufficiency"]["_warning"] = (
            "no --env-names: every constant counted as ambient, so `n_charged_outside_base` is 0 "
            "by construction and means nothing. The column is written; the rate is not.")
    return out


# ══ driver ═══════════════════════════════════════════════════════════════════════════════════════

def main() -> int:
    import numpy as np

    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--corpus", default="",
                    help="resolves to <data_root>/corpus/<name>/{records,deps}.jsonl")
    ap.add_argument("--records", default="")
    ap.add_argument("--deps", default="")
    ap.add_argument("--env-names", default="",
                    help="the `dump_env_names` TSV. Without it no sufficiency rate is reported.")
    ap.add_argument("--premise-prefixes", default="Mathlib.",
                    help="comma-separated module prefixes that make a constant a PREMISE rather "
                         "than part of the ambient theory A. The default is the corpus_v2/v3 "
                         "boundary; a v5 corpus carrying the FLT libraries needs theirs named too "
                         "(`Mathlib.,P2M.,Definitions.,Theorems.`) or their own lemmas read as "
                         "free. Recorded in META.json — a different boundary is a different task.")
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=max(1, min(16, (os.cpu_count() or 4) // 2)))
    ap.add_argument("--limit", type=int, default=0,
                    help="rows per byte range; A SHAKEOUT ONLY, and it disables `decl_ord`")
    ap.add_argument("--no-occurrences", action="store_true",
                    help="skip the premise-occurrence pass (prem_occ_chars / "
                         "proof_chars_skeleton); the one column group that is not free")
    ap.add_argument("--hash-inputs", action="store_true",
                    help="sha256 both inputs into META.json. ~40 s/GB.")
    args = ap.parse_args()

    cfg = load_host_config()
    if args.corpus:
        root = cfg.data_root / "corpus" / args.corpus
        records = Path(args.records) if args.records else root / "records.jsonl"
        deps = Path(args.deps) if args.deps else root / "deps.jsonl"
    else:
        if not (args.records and args.deps):
            raise SystemExit("give --corpus, or both --records and --deps. This pass does not "
                             "guess an input: doc/corpus-review-2026-08-15.md §8 is what that "
                             "costs.")
        records, deps = Path(args.records), Path(args.deps)
    for p in (records, deps):
        if not p.is_file():
            raise SystemExit(f"missing input: {p}")
    if args.limit:
        # `--limit` caps rows PER BYTE RANGE, so it truncates each range mid-stream and every
        # range's declaration total becomes a lie for the ranges after it — which is exactly the
        # prefix sum `decl_ord` is built from. A silently wrong join key is worse than no key, so
        # the two are refused together rather than one quietly poisoning the other.
        print("atlas: --limit is set, so `decl_ord` is NOT emitted (it would be wrong). This pass "
              "is a shakeout and its output must not be joined to a shard.", file=sys.stderr)

    prefixes = tuple(x for x in (s.strip() for s in args.premise_prefixes.split(",")) if x)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    size = records.stat().st_size
    n_tasks = max(1, args.workers * CHUNKS_PER_WORKER)
    bounds = [(i * size) // n_tasks for i in range(n_tasks)] + [size]
    tasks = [(str(records), bounds[i], bounds[i + 1], args.limit) for i in range(n_tasks)]

    print(f"atlas: {records} ({size / 1e9:.2f} GB) x {args.workers} workers, {n_tasks} ranges")
    if args.workers > 1:
        import multiprocessing as mp
        ctx = mp.get_context("fork")
        with ctx.Pool(args.workers, initializer=_init,
                      initargs=(str(deps), args.env_names, prefixes,
                                not args.no_occurrences)) as pool:
            # `imap`, NOT `imap_unordered`. The ranges partition the file IN ORDER, and both the
            # row order of `atlas.npz` and the prefix sums that turn a within-range ordinal into a
            # global one depend on getting them back in that order. Under `imap_unordered` the
            # rows were concatenated in COMPLETION order, so two runs over one input produced
            # different bytes and `names.txt` was not in `records.jsonl` order at all.
            parts = list(pool.imap(_scan, tasks))
    else:
        _init(str(deps), args.env_names, prefixes, not args.no_occurrences)
        parts = [_scan(t) for t in tasks]
    t_scan = time.time() - t0
    print(f"atlas: phase 1 done in {t_scan:.1f}s")

    rows: list[list[int]] = []
    names: list[str] = []
    lib_s: list[str] = []
    mod_s: list[str] = []
    kw_s: list[str] = []
    index_raw: dict[str, tuple[str, str, int, int, int]] = {}
    n_files = n_dropped = 0
    index_collisions = 0
    # Within-range ordinals become global ones by adding the prefix sum of each range's own
    # declaration total. Exact because the ranges partition the file in order and come back in that
    # order (`imap`); `--limit` is refused above precisely because it truncates a range and would
    # make its total a lie for every range after it.
    decl_ords: list[int] = []
    ord_base = 0
    for part in parts:
        decl_ords.extend(ord_base + o for o in part["ord_in_range"])
        ord_base += int(part["n_decls_all"])
        rows.extend(list(r) for r in part["rows"])
        names.extend(part["names"])
        lib_s.extend(part["libraries"])
        mod_s.extend(part["modules"])
        kw_s.extend(part["keywords"])
        n_files += part["n_files"]
        n_dropped += part["n_dropped_no_name"]
        for k, v in part["index"].items():
            if k in index_raw:
                index_collisions += 1
                continue
            index_raw[k] = v

    def _encode(vals: list[str]) -> tuple[list[str], Any]:
        tab = sorted(set(vals))
        of = {v: i for i, v in enumerate(tab)}
        return tab, np.asarray([of[v] for v in vals], dtype=np.int32)

    library_tab, lib_ids = _encode(lib_s)
    module_tab, mod_ids = _encode(mod_s)
    keyword_tab, kw_ids = _encode(kw_s)
    # The v2 origin axes are functions of the MODULE alone, so they are computed once per distinct
    # module and gathered — 68,440 evaluations instead of ~850,000, and one place a rule can differ
    # from itself. The tables ship beside the library/module/keyword ones.
    theory_s = [theory_of(m) for m in mod_s]
    topic_s = [topic_of(m) for m in mod_s]
    subj_pairs = {m: subject_of(m) for m in set(mod_s)}
    solkey_of_mod = {m: solution_key_of(m) for m in set(mod_s)}
    subject_s = [subj_pairs[m][0] for m in mod_s]
    solkey_s = [solkey_of_mod[m] for m in mod_s]
    theory_tab, theory_ids = _encode(theory_s)
    topic_tab, topic_ids = _encode(topic_s)
    subject_tab, subject_ids = _encode(subject_s)
    solkey_tab, solkey_ids = _encode(solkey_s)
    col = {name: i for i, (name, _) in enumerate(COLUMNS)}
    for i, r in enumerate(rows):
        r[col["library"]] = int(lib_ids[i])
        r[col["module"]] = int(mod_ids[i])
        r[col["keyword"]] = int(kw_ids[i])
        r[col["theory"]] = int(theory_ids[i])
        r[col["topic"]] = int(topic_ids[i])
        r[col["subject"]] = int(subject_ids[i])
        r[col["solution_key"]] = int(solkey_ids[i])
        r[col["decl_ord"]] = -1 if args.limit else int(decl_ords[i])

    lib_of = {v: i for i, v in enumerate(library_tab)}
    mod_of = {v: i for i, v in enumerate(module_tab)}
    index = {k: PremiseIndexEntry(library=lib_of[v[0]], module=mod_of.get(v[1], 0),
                                  type_chars=v[2], type_atoms=v[3], is_thm=bool(v[4]))
             for k, v in index_raw.items()}

    # phase 2 — the join needs the whole index, so it happens here and only here.
    t1 = time.time()
    # The parent holds no copy when the pool did the loading — each worker loaded its own.
    deps_map, dep_collisions = (_DEPS, 0) if _DEPS else _load_deps(deps)
    join = _join_premises(rows, names, lib_ids, mod_ids, module_tab, index, deps_map, col)
    print(f"atlas: phase 2 (premise join) {time.time() - t1:.1f}s")

    arr = np.asarray(rows, dtype=np.int64)
    cols = {name: arr[:, i].astype(dtype) for i, (name, dtype) in enumerate(COLUMNS)}
    tabs = {"modules": module_tab, "library_tab": library_tab,
            "module_tab": module_tab, "keyword_tab": keyword_tab}
    summary = _summarise(cols, names, tabs, have_universe=bool(args.env_names))
    summary["index"] = {"n_names": len(index), "n_collisions": index_collisions,
                        **join,
                        "n_deps_records": len(deps_map),
                        "n_deps_record_collisions": dep_collisions}
    summary["run"] = {"n_files": n_files, "n_decls_without_name": n_dropped,
                      "workers": args.workers, "scan_s": round(t_scan, 1),
                      "total_s": round(time.time() - t0, 1), "limit": args.limit}

    np.savez_compressed(out / "atlas.npz", **cols)
    (out / "names.txt").write_text("\n".join(names) + "\n", encoding="utf-8")
    (out / "tables.json").write_text(json.dumps(
        {"library": library_tab, "module": module_tab, "keyword": keyword_tab,
         "theory": theory_tab, "topic": topic_tab, "subject": subject_tab,
         "solution_key": solkey_tab, "subject_kind": SUBJECT_KIND,
         "columns": [c for c, _ in COLUMNS]}, indent=0) + "\n", encoding="utf-8")
    (out / "SUMMARY.json").write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n",
                                      encoding="utf-8")
    meta = {
        "_doc": "provenance of one atlas pass. NOT A GATED MEASUREMENT.",
        "atlas_version": ATLAS_VERSION, "host": cfg.name, "corpus": args.corpus,
        "records": {"path": str(records), "bytes": records.stat().st_size,
                    "mtime": records.stat().st_mtime},
        "deps": {"path": str(deps), "bytes": deps.stat().st_size, "mtime": deps.stat().st_mtime},
        "env_names": args.env_names, "premise_prefixes": list(prefixes),
        "argv": sys.argv,
    }
    if args.hash_inputs:
        meta["records"]["sha256"] = sha256_file(records)
        meta["deps"]["sha256"] = sha256_file(deps)
    (out / "META.json").write_text(json.dumps(meta, indent=1, sort_keys=True) + "\n",
                                   encoding="utf-8")

    print(f"atlas: {len(names)} declarations from {n_files} files "
          f"-> {out} in {time.time() - t0:.1f}s")
    print(f"       targets {summary['n_target_population']} · "
          f"libraries {len(library_tab)} · modules {len(module_tab)} · "
          f"index {len(index)} names ({index_collisions} collisions)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
