"""Every figure in `deck.tex`, derived from corpus_v5b's own artifacts — never typed by hand.

    python3 derive_numbers.py            # -> numbers.json + numbers.tex beside this file
    python3 derive_numbers.py --check    # re-derive and diff against the committed numbers.json

Sources, in order of authority: the shard's `measurements.json` / `SUMMARY.json` (what `[S21]`
judged), its `manifest.json` (geometry, hashes), and `atlas.sqlite` (the per-row database). Nothing
here re-implements a corpus rule; the database is queried and the gate rows are read.

The deck's macros are `\vNAME`. A figure with no macro is not in the deck.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

SHARD = Path("/data/scmd/shards/corpus_v5b")
HERE = Path(__file__).resolve().parent
PCT = (50, 90, 99, 100)


def q1(con, sql, *a):
    r = con.execute(sql, a).fetchone()
    return r[0] if r else None


def dist(con, col, where="1=1"):
    """p50/p90/p99/max of a column, and its mean, over `where`."""
    n = q1(con, f"SELECT COUNT(*) FROM rows WHERE {where}")
    out = {"n": n, "mean": round(q1(con, f"SELECT AVG(\"{col}\") FROM rows WHERE {where}") or 0, 2)}
    for p in PCT:
        k = max(0, min(n - 1, round((p / 100) * (n - 1))))
        out[f"p{p}"] = q1(con, f'SELECT "{col}" FROM rows WHERE {where} ORDER BY "{col}" '
                               f"LIMIT 1 OFFSET {k}")
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--shard", default=str(SHARD))
    a = ap.parse_args()
    shard = Path(a.shard)
    man = json.loads((shard / "manifest.json").read_text())
    meas = json.loads((shard / "measurements.json").read_text())
    summ = json.loads((shard / "SUMMARY.json").read_text())
    con = sqlite3.connect(f"file:{shard / 'atlas.sqlite'}?mode=ro", uri=True)

    # `measurements.json` is a LIST of {key, measured, source} — the rows `[S21]` judged.
    rows = {r["key"]: r for r in meas}

    def gate(key):
        return (rows.get(key) or {}).get("measured")

    n = q1(con, "SELECT COUNT(*) FROM rows")
    det = summ.get("detail", {})
    N: dict = {
        "shard": {
            "n_examples": n,
            "corpus_id": man["corpus_id"][:16],
            "tokenizer_id": man["tokenizer_id"][:16],
            "geometry": man["geometry"],
            "records_sha": man["extra"]["records_sha"][:8],
            "deps_sha": man["extra"]["deps_sha"][:8],
            "n_sources": len(man["extra"].get("sources", []) or []),
            "build_wall_h": round(det.get("wall_s", 0) / 3600, 1),
            "xsrc_wall_h": round(det.get("cross_source", {}).get("wall_s", 0) / 3600, 1),
            "sufficiency": gate("shard.sufficiency_frac"),
            "leakage": gate("shard.leakage_count"),
            "sorry": gate("shard.emitted_sorry_count"),
            "yield_vs_v2": gate("shard.yield_vs_v2"),
            "near_dup": gate("shard.near_dup_frac"),
            "near_dup_novel": gate("shard.near_dup_frac_novel_premises"),
            "near_dup_temporal": gate("shard.near_dup_frac_temporal"),
            "cross_library": gate("shard.cross_library_dup_frac"),
            "cross_library_count": gate("shard.cross_library_dup_count"),
            "holdout_file_count": gate("shard.holdout_file_count"),
            "novel_premises_test_frac": gate("shard.novel_premises_test_frac"),
            "temporal_test_frac": gate("shard.temporal_test_frac"),
            "zero_gold_frac": gate("shard.zero_gold_frac"),
            "unpointed_gold_frac": gate("shard.unpointed_gold_frac"),
            "unk_row_count": gate("shard.unk_row_count"),
            "premise_truncated": gate("shard.premise_truncated"),
            "solvable_rows": gate("shard.solvable_rows"),
            "dropped_rows": gate("shard.cross_source_dropped_rows"),
        },
        "build": {k: det["build"][k] for k in (
            "n_blocks", "n_emitted", "n_dropped", "emit_frac", "n_over_lt", "n_over_ly",
            "n_over_kmax", "n_unrenderable_premise", "n_self_cite", "n_below_target",
            "n_cross_source_loser", "n_no_deps", "n_deps_total", "n_gold_slots",
            "n_recovered_via_bank", "n_bank_premises", "n_premise_truncated", "n_solvable",
            "n_with_spans", "spans_present_frac", "spans_exact_frac", "n_unpointed_gold_slots",
            "n_unk_rows", "n_uncertain_decls", "n_sorry_bearing")},
        "origin": {
            "by_library": con.execute(
                "SELECT library_s, COUNT(*) FROM rows GROUP BY 1 ORDER BY 2 DESC").fetchall(),
            "by_role": con.execute(
                "SELECT r.role, c.label, COUNT(*) FROM rows r JOIN _codes c "
                "ON c.column_name='role' AND c.code=r.role GROUP BY 1,2 ORDER BY 3 DESC").fetchall(),
            "by_keyword": con.execute(
                "SELECT keyword_s, COUNT(*) FROM rows GROUP BY 1 ORDER BY 2 DESC").fetchall(),
            "n_modules": q1(con, "SELECT COUNT(DISTINCT module) FROM rows"),
            "n_theories": q1(con, "SELECT COUNT(DISTINCT theory) FROM rows"),
            "n_theories_mathlib": q1(con, "SELECT COUNT(DISTINCT theory) FROM rows "
                                          "WHERE library_s='mathlib'"),
            "n_subjects": q1(con, "SELECT COUNT(DISTINCT subject) FROM rows"),
            "n_solution_keys": q1(con, "SELECT COUNT(DISTINCT solution_key) FROM rows "
                                       "WHERE solution_key_s <> ''"),
            "top_subjects": con.execute(
                "SELECT subject_s, COUNT(*) FROM rows WHERE library_s LIKE 'flt%' "
                "GROUP BY 1 ORDER BY 2 DESC LIMIT 8").fetchall(),
            "top_theories_mathlib": con.execute(
                "SELECT theory_s, COUNT(*) FROM rows WHERE library_s='mathlib' "
                "GROUP BY 1 ORDER BY 2 DESC LIMIT 8").fetchall(),
            "n_standalone": q1(con, "SELECT COUNT(*) FROM rows WHERE is_standalone=1"),
            "n_private": q1(con, "SELECT COUNT(*) FROM rows WHERE is_private=1"),
            "n_dup_name_rows": q1(con, "SELECT COUNT(*) FROM rows WHERE n_rows_same_name>1"),
            "n_dup_names": q1(con, "SELECT COUNT(*) FROM (SELECT decl FROM rows "
                                   "GROUP BY 1 HAVING COUNT(*)>1)"),
            "splits": {s: con.execute(f"SELECT split_{s}, COUNT(*) FROM rows GROUP BY 1").fetchall()
                       for s in ("file", "temporal", "novel_premises")},
            "premise_locality": {
                k: round(q1(con, f"SELECT 1.0*SUM({k})/SUM(n_prem_indexed) FROM rows "
                                 "WHERE n_prem_indexed>0") or 0, 4)
                for k in ("n_prem_same_module", "n_prem_same_theory", "n_prem_same_library",
                          "n_prem_cross_library")},
            "n_with_deps": q1(con, "SELECT COUNT(*) FROM rows WHERE has_deps_record=1"),
        },
        "complexity": {
            "dists": {c: dist(con, c) for c in
                      ("target_len", "proof_len", "n_premises", "sum_premise_len",
                       "max_premise_len", "n_spans", "n_prem_uses", "proof_chars",
                       "proof_chars_skeleton", "type_chars", "type_depth", "type_nodes",
                       "n_tactics", "tactic_max_depth")},
            "median_by_library": con.execute(
                "SELECT library_s, COUNT(*), AVG(target_len), AVG(proof_len), AVG(n_premises), "
                "AVG(n_prem_uses), AVG(type_depth) FROM rows GROUP BY 1 ORDER BY 2 DESC").fetchall(),
            "n_zero_premises": q1(con, "SELECT COUNT(*) FROM rows WHERE n_premises=0"),
            "n_term_mode": q1(con, "SELECT COUNT(*) FROM rows WHERE is_term_mode=1"),
            "n_degenerate": q1(con, "SELECT COUNT(*) FROM rows WHERE is_degenerate=1"),
            "n_truncated_type": q1(con, "SELECT COUNT(*) FROM rows WHERE type_truncated=1"),
            "sharing_mean": round(q1(con, "SELECT AVG(1.0 - 1.0*type_dag_nodes/type_nodes) "
                                          "FROM rows WHERE type_nodes>0") or 0, 4),
            "tactic_mix": {f: q1(con, f"SELECT SUM(n_tac_{f}) FROM rows WHERE n_tactics>0")
                           for f in ("simp", "rw", "close", "case", "have", "intro", "auto", "other")},
            "n_charge_measurable": q1(con, "SELECT COUNT(*) FROM rows WHERE charge_basis=1"),
            "n_thm_outside_base_manual": q1(
                con, "SELECT COUNT(*) FROM rows WHERE n_thm_outside_base_manual>0"),
            "n_unpointed": q1(con, "SELECT COUNT(*) FROM rows WHERE n_gold_unpointed>0"),
            "longest_proof_tokens": q1(con, "SELECT MAX(proof_len) FROM rows"),
            "longest_target_tokens": q1(con, "SELECT MAX(target_len) FROM rows"),
            "most_premises": q1(con, "SELECT MAX(n_premises) FROM rows"),
        },
        "database": {
            "n_columns": q1(con, "SELECT COUNT(*) FROM _columns"),
            "n_codes": q1(con, "SELECT COUNT(*) FROM _codes"),
            "n_lookup": q1(con, "SELECT COUNT(*) FROM _lookup"),
            "n_meta": q1(con, "SELECT COUNT(*) FROM _meta"),
            "n_examples_q": q1(con, "SELECT COUNT(*) FROM _examples"),
            "groups": con.execute("SELECT grp, COUNT(*) FROM _columns GROUP BY 1 "
                                  "ORDER BY MIN(position)").fetchall(),
            "sizes_mb": {p.name: round(p.stat().st_size / 1e6, 1)
                         for p in sorted(shard.iterdir())
                         if p.suffix in (".sqlite", ".npz", ".u16", ".json", ".txt", ".off")},
            "join": json.loads(q1(con, "SELECT value FROM _meta WHERE key='join'")),
            "git_head": q1(con, "SELECT value FROM _meta WHERE key='git_head'")[:7],
        },
    }
    con.close()

    out = HERE / "numbers.json"
    text = json.dumps(N, indent=1, sort_keys=True) + "\n"
    if a.check:
        if out.read_text() != text:
            print("numbers.json is STALE — re-run without --check", file=sys.stderr)
            return 1
        print("numbers.json re-derives")
        return 0
    out.write_text(text)

    #: TeX macro names are LETTERS ONLY — `\vYieldVsV2` reads as `\vYieldVsV` followed by a stray
    #: "2", which in the preamble fails as "Missing \begin{document}". Digits are spelled out.
    _DIGIT = {"0": "Zero", "1": "One", "2": "Two", "3": "Three", "4": "Four", "5": "Five",
              "6": "Six", "7": "Seven", "8": "Eight", "9": "Nine"}

    def macro(name, value):
        nm = "".join(_DIGIT.get(ch, ch) for ch in name if ch.isalpha() or ch.isdigit())
        return "\\newcommand{\\v%s}{%s}" % (nm, value)

    def num(x):
        if isinstance(x, float):
            return f"{x:.4f}".rstrip("0").rstrip(".")
        return f"{x:,}".replace(",", "\\,") if isinstance(x, int) else str(x)

    lines = ["% generated by derive_numbers.py — do not edit"]
    for grp, d in (("", N["shard"]), ("Org", N["origin"]), ("Cx", N["complexity"]),
                   ("Db", N["database"]), ("Bld", N["build"])):
        for k, v in d.items():
            if isinstance(v, (int, float, str)):
                nm = grp + "".join(p.capitalize() for p in k.split("_"))
                lines.append(macro(nm, num(v)))
    # shares the deck states in prose, derived here so no percentage is typed into a slide
    tot_ = N["shard"]["n_examples"]
    b_ = N["build"]
    pct = {
        "PctStandalone": 100 * N["origin"]["n_standalone"] / tot_,
        "PctZeroGold": 100 * N["complexity"]["n_zero_premises"] / tot_,
        "PctUnpointedGold": 100 * float(N["shard"]["unpointed_gold_frac"]),
        "PctUnk": 100 * N["shard"]["unk_row_count"] / tot_,
        "PctPremiseTruncated": 100 * N["shard"]["premise_truncated"] / tot_,
        "PctSpans": 100 * float(b_["spans_present_frac"]),
        "PctNearDup": 100 * float(N["shard"]["near_dup"]),
        "PctCrossLibrary": 100 * float(N["shard"]["cross_library"]),
        "PctSolvable": 100 * N["shard"]["solvable_rows"] / tot_,
        "PctCrossLibPremises": 100 * N["origin"]["premise_locality"]["n_prem_cross_library"],
    }
    lines += [macro(k, f"{v:.1f}\\%") for k, v in pct.items()]
    lines.append(macro("YieldRound", f"{float(N['shard']['yield_vs_v2']):.2f}"))
    lines.append(macro("NLenDrops", num(b_["n_over_lt"] + b_["n_over_ly"] + b_["n_over_kmax"])))
    lines.append(macro("NNoSpans", num(tot_ - b_["n_with_spans"])))
    g = N["shard"]["geometry"]
    lines += [macro("GeomLt", num(g["lt"])), macro("GeomLy", num(g["ly"])),
              macro("GeomLp", num(g["lp"])), macro("GeomK", num(g["k_max"])),
              macro("GeomVocab", num(g["vocab_size"]))]
    for c, d in N["complexity"]["dists"].items():
        nm = "".join(p.capitalize() for p in c.split("_"))
        for p in PCT:
            lines.append(macro(f"D{nm}P{p}", num(d[f"p{p}"])))  # P50 -> PFiveZero, P100 -> POneZeroZero
        lines.append(macro(f"D{nm}Mean", num(d["mean"])))
    (HERE / "numbers.tex").write_text("\n".join(lines) + "\n")

    # ── the list tables, as \input-able fragments, so the deck types NO figure at all ──────────
    def table(name, header, body, align):
        rows_ = "\n".join(" & ".join(str(x) for x in r) + r" \\" for r in body)
        (HERE / f"tab_{name}.tex").write_text(
            "% generated by derive_numbers.py\n"
            f"\\begin{{tabular}}{{{align}}}\n\\toprule\n"
            + " & ".join(header) + r" \\" + "\n\\midrule\n" + rows_
            + "\n\\bottomrule\n\\end{tabular}\n")

    tot = N["shard"]["n_examples"]
    table("library", ("library", "rows", "share"),
          [(f"\\texttt{{{l.replace('_', chr(92) + '_')}}}", num(c), f"{100 * c / tot:.1f}\\%")
           for l, c in N["origin"]["by_library"]], "lrr")
    table("keyword", ("keyword", "rows"),
          [(f"\\texttt{{{k}}}", num(c)) for k, c in N["origin"]["by_keyword"] if c > 1], "lr")
    table("role", ("role", "rows"),
          [(lab.split(" — ")[0].replace("_", " "), num(c)) for _, lab, c in N["origin"]["by_role"]], "lr")
    table("subjects", ("FLT subject", "rows"),
          [(s_, num(c)) for s_, c in N["origin"]["top_subjects"]], "lr")
    table("theories", ("mathlib theory", "rows"),
          [(t, num(c)) for t, c in N["origin"]["top_theories_mathlib"]]
          + [(f"\\dots {N['origin']['n_theories_mathlib']} in all", "")], "lr")
    table("locality", ("premise citations", "share"),
          [(k.replace("n_prem_", "").replace("_", " "), f"{100 * v:.1f}\\%")
           for k, v in N["origin"]["premise_locality"].items()], "lr")
    sp = N["origin"]["splits"]
    table("splits", ("split", "train", "held out"),
          [(f"\\texttt{{{s_.replace('_', chr(92) + '_')}}}",
            num(dict(v).get(0, 0)), num(dict(v).get(1, 0))) for s_, v in sp.items()], "lrr")
    table("groups", ("group", "cols"),
          [(f"\\texttt{{{g}}}", c) for g, c in N["database"]["groups"]], "lr")
    mix = sorted(N["complexity"]["tactic_mix"].items(), key=lambda kv: -kv[1])
    table("tacticmix", ("family", "steps"),
          [(f"\\texttt{{{k}}}", num(v)) for k, v in mix], "lr")
    sz = N["database"]["sizes_mb"]
    arrays = round(sum(v for k, v in sz.items() if k.endswith((".u16", ".off"))) - sz["metrics.u16"], 1)
    table("files", ("file", "what", "MB"), [
        (r"\texttt{target/proof/premise .u16 + .off}", "the token arrays, ragged", arrays),
        (r"\texttt{decls.txt}", "one declaration name per row", sz["decls.txt"]),
        (r"\texttt{splits.json}", "the three split assignments", sz["splits.json"]),
        (r"\texttt{manifest.json}", "geometry, hashes, corpus\\_id", sz["manifest.json"]),
        (r"\texttt{measurements/SUMMARY.json}", "the gate rows and their detail",
         round(sz["measurements.json"] + sz["SUMMARY.json"], 1)),
        (r"\texttt{metrics.u16 + .json}", "9 uint16 budget columns per row", sz["metrics.u16"]),
        (r"\texttt{atlas.npz + atlas.json}", f"{N['database']['n_columns']} columns, numpy",
         round(sz["atlas.npz"] + sz["atlas.json"], 1)),
        (r"\texttt{atlas.sqlite}", "the same, as SQL, self-documenting", sz["atlas.sqlite"]),
    ], "llr")
    print(f"{len(lines) - 1} macros -> numbers.tex; 10 tab_*.tex; numbers.json written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
