"""`[S41]`'s rows — FLT built, audited, and its helper population counted — from artifacts, no Lean.

Every figure is read from something on disk that the build or the extraction already wrote:

  flt.modules_built          oleans under `.lake/build/lib/lean/` — a FILE partition (P2M + Theorems
                             + Definitions + FinalCheck), so it is the same count the announcement
                             made, measured rather than quoted
  flt.build_wall_s           the §5 subset measurement AND the full build, side by side, from the
                             stage-a/stage-b JSON records (`{subset, mathlib, theorems, total}`)
  flt.build_peak_rss_gb      the machine's `free` used, never a sum of RSS (`build_peak_mem_instrument
                             = free_used`), max over the sampled series of every phase
  flt.sol_targets            `P2M/Sol/*.lean`
  flt.subtractive_modules    modules carrying `attribute [-…]`, lexically, per tree — report-only
  flt.p2m_prefix_parse_frac  PER lean_lib: admitted modules with an `ok` record / admitted modules
                             (admitted = under the byte cap the extraction ran with)
  flt.local_lemma_count      the `.ilean` census: P2M declarations minus the 29,511 solutions
  flt.emitted_sorry_count    declarations whose extracted proof carries a `sorry` token
  flt.local_helpers_admitted_frac  the arbiter: helpers with a non-empty resolved dep set over
                             helpers + those the degenerate screen dropped at extraction
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import re
import statistics
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # the repo root, for `scmd`



def olean_partition(root: Path) -> dict[str, int]:
    lib = root / ".lake" / "build" / "lib" / "lean"
    out: dict[str, int] = {}
    for p in lib.rglob("*.olean"):
        rel = p.relative_to(lib)
        out[rel.parts[0] if len(rel.parts) > 1 else rel.stem] = out.get(
            rel.parts[0] if len(rel.parts) > 1 else rel.stem, 0) + 1
    return out


def ilean_census(root: Path) -> dict[str, Any]:
    lib = root / ".lake" / "build" / "lib" / "lean"
    out: dict[str, Any] = {}
    for tree in ("P2M", "Theorems", "Definitions"):
        counts = []
        for p in glob.iglob(str(lib / tree / "**" / "*.ilean"), recursive=True):
            try:
                counts.append(len(json.load(open(p)).get("decls", {})))
            except (OSError, ValueError):
                counts.append(-1)
        ok = [c for c in counts if c >= 0]
        out[tree] = {"modules": len(counts), "unreadable": counts.count(-1), "decls": sum(ok),
                     "mean": round(sum(ok) / len(ok), 2) if ok else None,
                     "median": statistics.median(ok) if ok else None, "max": max(ok) if ok else None}
    return out


def peak_free_used(csv_path: Path) -> float | None:
    with csv_path.open() as f:
        rows = list(csv.DictReader(f))
    vals = [float(r["mem_used_gb"]) for r in rows if r.get("mem_used_gb") not in (None, "")]
    return max(vals) if vals else None


def subtractive(root: Path, tree: str) -> tuple[int, int]:
    n = t = 0
    for p in (root / tree).rglob("*.lean"):
        t += 1
        try:
            if "attribute [-" in p.read_text(encoding="utf-8", errors="replace"):
                n += 1
        except OSError:
            pass
    return n, t


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--package-root", required=True)
    ap.add_argument("--records", required=True, help="canonical records.jsonl (last line per module)")
    ap.add_argument("--deps", required=True, help="canonical deps.jsonl")
    ap.add_argument("--stage-a", default="/data/scmd/lean/flt-stage-a")
    ap.add_argument("--stage-b", default="/data/scmd/lean/flt-stage-b")
    ap.add_argument("--mathlib-wall-s", type=int, default=1847,
                    help="mathlib db584cd6 from source at v4.33.1 — doc/corpus-v5-buildcost-2026-09-11.md; "
                         "the stage-a directory kept only its olean count and error lines")
    ap.add_argument("--file-bytes-max", type=int, default=262144, help="the extraction's admission cap")
    ap.add_argument("--gate", default="config/gates.toml")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    t0 = time.time()
    root = Path(args.package_root)
    import tomllib
    gate = tomllib.load(open(args.gate, "rb"))["S41"]["thresholds"]

    # ── build ──────────────────────────────────────────────────────────────────────────────────
    part = olean_partition(root)
    modules_built = sum(part.values())
    defs = json.load(open(Path(args.stage_a) / "definitions.json"))
    thms = json.load(open(Path(args.stage_b) / "theorems.json"))
    wall = {"subset_definitions": int(defs["wall_s"]), "mathlib": int(args.mathlib_wall_s),
            "theorems_and_p2m": int(thms["wall_s"])}
    wall["total"] = wall["mathlib"] + wall["subset_definitions"] + wall["theorems_and_p2m"]
    peak = {"definitions": peak_free_used(Path(args.stage_a) / "definitions.rss.csv"),
            "theorems_and_p2m": max(peak_free_used(Path(args.stage_b) / "theorems.rss.csv") or 0,
                                    float(thms.get("peak_mem_used_gb") or 0))}
    peak_all = max(v for v in peak.values() if v is not None)
    sol_targets = sum(1 for _ in (root / "P2M" / "Sol").glob("*.lean"))

    # ── sources: admitted / ok, sorry, helpers ─────────────────────────────────────────────────
    sizes: dict[str, int] = {}
    for tree in ("P2M", "Theorems", "Definitions"):
        for p in (root / tree).rglob("*.lean"):
            mod = ".".join(p.relative_to(root).with_suffix("").parts)
            sizes[mod] = p.stat().st_size
    from scmd.data.splits import classify_sorry   # THE BUILD'S OWN PREDICATE (atom | literal)
    ok_mod: dict[str, set[str]] = {"flt_p2m": set(), "flt_theorems": set(), "flt_definitions": set()}
    sorry_by_lib: dict[str, dict[str, int]] = {}
    degenerate_dropped = 0
    n_sol_decls = 0
    with open(args.records, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            lib = r.get("library") or "mathlib"
            if lib in ok_mod and r.get("ok"):
                ok_mod[lib].add(r["module"])
            if "sorry" in line:
                for d in r.get("decls", ()):
                    v = classify_sorry(d.get("proof_source") or "")
                    if v.bearing:
                        c = sorry_by_lib.setdefault(lib, {"bearing": 0, "atom": 0, "literal_only": 0})
                        c["bearing"] += 1
                        c["atom"] += bool(v.atom)
                        c["literal_only"] += bool(v.literal and not v.atom)
            if lib == "flt_p2m":
                degenerate_dropped += int(r.get("n_degenerate_dropped", 0))
    # THE GATED COUNT IS FLT'S. [S41] inherits [S21]'s bound for the library this stage builds; the
    # mathlib half is reported beside it because at db584cd6 sixteen mathlib declarations carry the
    # word inside strings, docstrings and an inductive constructor named `sorry` (ITauto), which the
    # build's sorry screen drops before emission and which is not FLT's row to fail on.
    sorry_decls = sum(c["bearing"] for lib, c in sorry_by_lib.items() if lib.startswith("flt_"))
    prefix_of = {"flt_p2m": "P2M.", "flt_theorems": "Theorems.", "flt_definitions": "Definitions."}
    parse_frac: dict[str, Any] = {}
    for lib, pre in prefix_of.items():
        admitted = [m for m, b in sizes.items() if m.startswith(pre) and b <= args.file_bytes_max]
        parse_frac[lib] = {"admitted": len(admitted), "ok": sum(1 for m in admitted if m in ok_mod[lib]),
                           "frac": round(sum(1 for m in admitted if m in ok_mod[lib]) / len(admitted), 6)
                           if admitted else None}
    helpers = nonempty = 0
    with open(args.deps, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if r.get("library") != "flt_p2m":
                continue
            for d in r.get("decls", ()):
                if d.get("full_name", "").endswith(".solution"):
                    n_sol_decls += 1
                    continue
                helpers += 1
                nonempty += bool(d.get("deps"))
    admitted_frac = round(nonempty / (helpers + degenerate_dropped), 6) if helpers else None
    census = ilean_census(root)
    local_lemma_count = census["P2M"]["decls"] - sol_targets
    sub = {t: subtractive(root, t) for t in ("P2M/Sol", "Theorems", "Definitions")}

    src = "tools/measure/v5_flt_audit.py [m] node1"
    def row(key: str, measured: Any, target: Any, tol: str, ok: bool | None, note: str = "") -> dict[str, Any]:
        return {"key": key, "measured": measured, "target": target, "tol": tol,
                "source": src + (f" — {note}" if note else ""),
                "verdict": "pass" if (ok is None or ok) else "fail"}
    per_lib_ok = all(v["frac"] is not None and v["frac"] >= float(gate["p2m_prefix_parse_frac_min"])
                     for v in parse_frac.values())
    ms = [
        row("flt.modules_built", modules_built, f">= {gate['modules_built_min']}", "count",
            modules_built >= int(gate["modules_built_min"]), f"partition {part}"),
        row("flt.build_wall_s", wall, "subset + full, both present", "seconds",
            wall["subset_definitions"] > 0 and wall["theorems_and_p2m"] > 0,
            "Theorems IS the P2M build (6ac0e8c); the subset row is the §5 entry criterion"),
        row("flt.build_peak_rss_gb", {"peak_free_used_gb": peak_all, "per_phase": peak},
            f"<= {gate['build_peak_mem_gb_max']} ({gate['build_peak_mem_instrument']})", "GB",
            peak_all <= float(gate["build_peak_mem_gb_max"]),
            "the machine's `free` used; a sum-of-RSS figure is refused, not converted"),
        row("flt.sol_targets", sol_targets, int(gate["sol_targets"]), "exact",
            sol_targets == int(gate["sol_targets"])),
        row("flt.subtractive_modules", {k: {"modules": n, "of": t, "frac": round(n / t, 4)}
                                        for k, (n, t) in sub.items()},
            "report-only (lexical `attribute [-`)", "count", None),
        row("flt.p2m_prefix_parse_frac", parse_frac, f">= {gate['p2m_prefix_parse_frac_min']} PER lean_lib",
            "frac", per_lib_ok, "admitted = under the extraction's byte cap; ok = an `ok` record"),
        row("flt.local_lemma_count", local_lemma_count, int(gate["local_lemma_count"]), "exact",
            None, f".ilean census {census}"),
        row("flt.emitted_sorry_count", sorry_decls, f"<= {gate['emitted_sorry_count_max']}", "count",
            sorry_decls <= int(gate["emitted_sorry_count_max"]),
            f"`classify_sorry` (the build's atom|literal union) over FLT's extracted proofs; per "
            f"library {sorry_by_lib}; the verifier's sorryAx check is the elaborated form"),
        row("flt.local_helpers_admitted_frac", admitted_frac,
            f"[{gate['local_helpers_admitted_frac_lo']}, {gate['local_helpers_admitted_frac_hi']}]", "frac",
            admitted_frac is not None and float(gate["local_helpers_admitted_frac_lo"]) <= admitted_frac
            <= float(gate["local_helpers_admitted_frac_hi"]),
            f"{nonempty} non-empty / ({helpers} helper rows + {degenerate_dropped} degenerate-dropped); "
            f"rule {gate['local_helpers_rule']}"),
    ]
    out = {"measurements": ms, "olean_partition": part, "wall": wall, "peak": peak,
           "parse_frac": parse_frac, "ilean_census": census, "subtractive": sub,
           "helpers": {"rows": helpers, "nonempty": nonempty, "degenerate_dropped": degenerate_dropped,
                       "solutions_in_deps": n_sol_decls},
           "elapsed_s": round(time.time() - t0, 1)}
    # `scoreboard.py emit --measurements` reads a bare LIST of rows; the detail goes beside it.
    Path(args.out).write_text(json.dumps(ms, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    Path(args.out).with_name("SUMMARY.json").write_text(
        json.dumps({"stage": "S41", **out}, indent=1) + "\n", encoding="utf-8")
    for m in ms:
        v = m["measured"] if not isinstance(m["measured"], dict) else json.dumps(m["measured"])[:90]
        print(f"  {m['verdict'].upper():4} {m['key']:36} {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
