"""CORPUS ATLAS REPORT — read the columns `corpus_atlas.py` wrote and say what the corpus IS.

    python tools/measure/corpus_atlas_report.py --atlas /data/scmd/data/atlas/v5_all_raw
    python tools/measure/corpus_atlas_report.py --atlas ... --by theory --top 25
    python tools/measure/corpus_atlas_report.py --atlas ... --library mathlib --out /tmp/v5.md
    python tools/measure/corpus_atlas_report.py --atlas ... --csv /tmp/by-theory.csv --by theory

NOT A GATED MEASUREMENT. It reads `atlas.npz` and prints markdown; it opens no corpus, spawns
nothing, and every figure in it is a function of columns whose definitions live in
`scmd/data/atlas.py`.

THE POPULATION IS STATED IN EVERY TABLE, BECAUSE IT IS THE USUAL WAY A CORPUS NUMBER MISLEADS
─────────────────────────────────────────────────────────────────────────────────────────────
"The mean proof is 154 characters" is three different numbers depending on whether `def` bodies,
`structure` fields and proofless declarations are in it. The default population here is **targets**
— `is_thm AND has a value` — which is what a training instance can be built from, and `--population`
switches it explicitly. Nothing is ever averaged over a mix.

`-1` IS NOT ZERO, AND THE READER MUST NOT TREAT IT AS ONE
─────────────────────────────────────────────────────────
Three blocks of columns carry `-1` for "not measurable on this row": a charge count where the
declaration has no tactic spans, a premise statistic where the declaration has no `deps.jsonl`
record at all, and a length where there is no value node. Every distribution below filters them out
and prints `n` beside the percentiles, so a figure computed over a third of the corpus cannot be
read as one computed over all of it.

THE LADDERS ARE IN THE ATLAS'S OWN UNITS
────────────────────────────────────────
`--ladder` prices candidate caps on premise count and on statement/proof length. Those are CHARS and
ATOMS, **not tokens**: `Ly = 384` and `Lp = 64` are budgets in one tokenizer's units and comparing
them to a character count is exactly the kind of unit slip that produces a confident wrong decision.
`tools/measure/corpus_shape.py` is the instrument that prices a token budget; this one prices the
thing that exists before any tokenizer does.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

_REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_REPO))

from scmd.data.atlas import ATLAS_VERSION, ROLES  # noqa: E402

PCTS: tuple[float, ...] = (50.0, 90.0, 99.0)
#: Candidate `BASE` sizes. `K_MAX = 64` is what the schema ships, and the rungs either side are what
#: a re-decision would be priced against.
K_LADDER: tuple[int, ...] = (4, 8, 16, 32, 64, 128)
#: Candidate caps on a statement or proof, in CHARACTERS. Not tokens; see the module docstring.
CHAR_LADDER: tuple[int, ...] = (64, 128, 256, 512, 1024, 2048, 4096)


def _load(d: Path) -> tuple[dict[str, Any], list[str], dict[str, Any], dict[str, Any]]:
    import numpy as np
    z = np.load(d / "atlas.npz")
    cols = {k: z[k] for k in z.files}
    names = (d / "names.txt").read_text(encoding="utf-8").splitlines()
    tabs = json.loads((d / "tables.json").read_text(encoding="utf-8"))
    meta = json.loads((d / "META.json").read_text(encoding="utf-8"))
    if meta.get("atlas_version") != ATLAS_VERSION:
        raise SystemExit(f"{d} was written by atlas_version {meta.get('atlas_version')}, this "
                         f"reader is {ATLAS_VERSION}. Re-run the pass rather than reading across "
                         f"a column-meaning change.")
    if len(names) != len(cols["library"]):
        raise SystemExit(f"{d}: names.txt has {len(names)} rows, atlas.npz has "
                         f"{len(cols['library'])}. The pair is not a pair.")
    return cols, names, tabs, meta


def _fmt(x: float) -> str:
    if x != x:
        return "—"
    return f"{x:.0f}" if abs(x) >= 100 else (f"{x:.1f}" if abs(x) >= 10 else f"{x:.2f}")


def _dist_row(label: str, a, *, pcts: tuple[float, ...] = PCTS) -> str:
    import numpy as np
    a = np.asarray(a)
    a = a[a >= 0]
    if a.size == 0:
        return f"| {label} | 0 | — | — | " + " | ".join("—" for _ in pcts) + " |"
    q = np.percentile(a, list(pcts))
    return (f"| {label} | {a.size} | {_fmt(float(a.mean()))} | {int(a.max())} | "
            + " | ".join(_fmt(float(v)) for v in q) + " |")


def _dist_header(what: str, pcts: tuple[float, ...] = PCTS) -> list[str]:
    return [f"| {what} | n | mean | max | " + " | ".join(f"p{p:g}" for p in pcts) + " |",
            "|---|---:|---:|---:|" + "---:|" * len(pcts)]


def _pct(n: int, d: int) -> str:
    return "—" if d == 0 else f"{100.0 * n / d:.2f}%"


def main() -> int:
    import numpy as np

    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--atlas", required=True, help="a directory written by corpus_atlas.py")
    ap.add_argument("--population", default="targets",
                    choices=("targets", "theorems", "with_value", "all"))
    ap.add_argument("--by", default="library",
                    choices=("library", "theory", "topic", "keyword", "subject", "role",
                             "solution_key"))
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--library", default="", help="restrict to one library before anything else")
    ap.add_argument("--ladder", action="store_true", help="price candidate caps")
    ap.add_argument("--csv", default="", help="also write the --by table as CSV")
    ap.add_argument("--out", default="", help="write markdown here instead of stdout")
    args = ap.parse_args()

    d = Path(args.atlas)
    cols, names, tabs, meta = _load(d)
    n_all = len(names)

    is_thm = cols["is_thm"].astype(bool)
    has_value = cols["proof_chars"] > 0
    pop = {"targets": is_thm & has_value, "theorems": is_thm,
           "with_value": has_value, "all": np.ones(n_all, dtype=bool)}[args.population]

    lib_tab = tabs["library"]
    if args.library:
        if args.library not in lib_tab:
            raise SystemExit(f"--library {args.library!r} is not one of {lib_tab}")
        pop = pop & (cols["library"] == lib_tab.index(args.library))

    mod_tab = tabs["module"]
    kw_tab = tabs["keyword"]

    # v2: `theory`, `topic`, `subject`, `solution_key` and `role` are STORED columns with their own
    # tables. They used to be re-derived here from the module string on every report run, which is
    # a second copy of a rule that lives in `scmd.data.atlas`. Grouping now reads what the pass
    # wrote, so a report and the atlas it reads cannot disagree about what a theory is.
    #
    # `subject` is why this matters rather than being tidiness: `theory_of` maps all 29,304 of
    # corpus_v5's `P2M.Sol.*` modules to the single label `Sol`, so `--by theory` puts ~60% of the
    # corpus in one row and says nothing. `--by subject` is the axis that separates them.
    if args.by == "role":
        key_tab = [ROLES[k] for k in sorted(ROLES)]
        key_ids = cols["role"]
    else:
        _BY = {"library": (lib_tab, "library"), "keyword": (kw_tab, "keyword"),
               "theory": (tabs.get("theory"), "theory"), "topic": (tabs.get("topic"), "topic"),
               "subject": (tabs.get("subject"), "subject"),
               "solution_key": (tabs.get("solution_key"), "solution_key")}
        key_tab, key_col = _BY[args.by]
        if key_tab is None:
            raise SystemExit(f"--by {args.by} needs a table this atlas does not carry; re-run the "
                             "pass at the current ATLAS_VERSION")
        key_ids = cols[key_col]

    n_pop = int(pop.sum())
    has_dep = cols["has_deps_record"].astype(bool)
    spans = cols["charge_basis"] == 1
    tac = cols["has_tactic_proof"] == 1

    L: list[str] = []
    A = L.append
    E = L.extend
    A(f"# Corpus atlas — `{meta.get('corpus') or meta['records']['path']}`")
    A("")
    A(f"**{meta['host']}** · atlas v{meta['atlas_version']} · "
      f"records `{meta['records']['path']}` ({meta['records']['bytes'] / 1e9:.2f} GB) · "
      f"deps `{meta['deps']['path']}`")
    A("")
    A("Generated by `tools/measure/corpus_atlas_report.py`. **NOT A GATED MEASUREMENT** — no Lean, "
      "no GPU, no REPL; it cannot satisfy a `required_measurement` (WR-45) and moves no threshold.")
    A("")
    A(f"Population: **{args.population}** "
      f"(`{ {'targets': 'is_thm AND has a value node', 'theorems': 'is_thm', 'with_value': 'has a value node', 'all': 'every declaration'}[args.population] }`)"
      f" — **{n_pop:,}** of {n_all:,} declarations"
      + (f", restricted to library `{args.library}`" if args.library else "") + ".")
    A("")

    # ── 1 · origin ───────────────────────────────────────────────────────────────────────────────
    A("## 1 · Origin — which theory did this proof come from")
    A("")
    A("`theory` is the module's first segment below the library root, which is the taxonomy the "
      "library itself maintains. `standalone` is a target whose resolved `BASE` is EMPTY: the gold "
      "proof cites no premise outside the ambient theory, so it tests arrangement without "
      "selection. GAP-RUNS-006 refuses to remove that class — \"a prover must learn that some "
      "goals need no premise\" — so it is reported, never filtered.")
    A("")
    counts = np.bincount(key_ids[pop], minlength=len(key_tab))
    order = np.argsort(-counts)[:args.top]
    A(f"| {args.by} | n | share | standalone | zero-gold share | mean \\|BASE\\| | "
      "cross-library premises |")
    A("|---|---:|---:|---:|---:|---:|---:|")
    csv_rows = [(args.by, "n", "share", "standalone", "zero_gold_share", "mean_base",
                 "cross_library_premises")]
    for i in order:
        if counts[i] == 0:
            continue
        m = pop & (key_ids == i)
        md = m & has_dep
        zero = int((md & (cols["n_deps"] == 0)).sum())
        base_mean = float(cols["n_deps"][md].mean()) if int(md.sum()) else float("nan")
        xlib = int(cols["n_prem_cross_library"][md].sum())
        A(f"| `{key_tab[i]}` | {int(counts[i]):,} | {_pct(int(counts[i]), n_pop)} | {zero:,} | "
          f"{_pct(zero, int(md.sum()))} | {_fmt(base_mean)} | {xlib:,} |")
        csv_rows.append((key_tab[i], int(counts[i]), f"{counts[i] / max(1, n_pop):.6f}", zero,
                         f"{zero / max(1, int(md.sum())):.6f}", f"{base_mean:.4f}", xlib))
    if len(order) < len(key_tab):
        A(f"| … | | | | | | *{len(key_tab) - len(order)} more {args.by} values* |")
    A("")
    loc = {k: int(cols[f"n_prem_{k}"][pop & has_dep].sum())
           for k in ("same_module", "same_theory", "same_library", "cross_library", "unindexed")}
    tot_cit = loc["same_library"] + loc["cross_library"] + loc["unindexed"]
    A("**Premise locality**, over every citation the population makes "
      f"({tot_cit:,} cited names):")
    A("")
    A("| where the premise lives | citations | share |")
    A("|---|---:|---:|")
    for k in ("same_module", "same_theory", "same_library", "cross_library", "unindexed"):
        A(f"| {k.replace('_', ' ')} | {loc[k]:,} | {_pct(loc[k], tot_cit)} |")
    A("")
    A("`unindexed` is a cited name this corpus does not itself declare — a core-library constant, "
      "or a declaration the extractor never joined. It has no statement here, so it contributes to "
      "no premise-length figure below; that is why `n` differs between this table and §4.")
    A("")

    # ── 2 · gold validity and quality ────────────────────────────────────────────────────────────
    A("## 2 · The gold proof — validity, then quality")
    A("")
    flags = [
        ("has a `deps.jsonl` record", int((pop & has_dep).sum()), n_pop,
         "no record is NOT an empty `BASE` — GAP-RUNS-009's population, whose gold proofs cite "
         "real premises and which are unsolvable by construction"),
        ("tactic proof", int((pop & tac).sum()), n_pop, "the rest are term-mode"),
        ("term-mode proof", int((pop & (cols["is_term_mode"] == 1)).sum()), n_pop,
         "no tactic spans, so no charge column and no tactic census"),
        ("degenerate (one trivial closer)", int((pop & (cols["is_degenerate"] == 1)).sum()), n_pop,
         "`scmd.lean.corpus.is_degenerate_proof`, the build's own screen"),
        ("contains `sorry`/`admit`/`stop`", int((pop & (cols["has_sorry"] == 1)).sum()), n_pop,
         "not a proof at all"),
        ("contains `native_decide`", int((pop & (cols["has_native_decide"] == 1)).sum()), n_pop,
         "compiled rather than checked — different evidence, not invalid"),
        ("from a file the extractor flagged", int((pop & (cols["n_file_problems"] > 0)).sum()),
         n_pop, "the file elaborated with reported problems"),
        ("resolution was ambiguous somewhere",
         int((pop & has_dep & (cols["n_ambiguous"] > 0)).sum()), int((pop & has_dep).sum()),
         "a written token matched more than one constant"),
    ]
    A("| property | n | share | what it means |")
    A("|---|---:|---:|---|")
    for label, n, dd, note in flags:
        A(f"| {label} | {n:,} | {_pct(n, dd)} | {note} |")
    A("")

    if meta.get("env_names"):
        A("### The sufficiency ladder — does the gold proof charge a premise `BASE` does not hold?")
        A("")
        A("C2' in `doc/corpus-quality-criteria.md` §3 has only ever been measured by a REPL "
          "gold-control on 200 targets: **12/200 = 6.0%**, Wilson [3.0%, 9.7%]. The columns below "
          "ask the same question of every row from `spans[].used_constants` — and they OVER-COUNT, "
          "heavily, because the elaborator charges every constant the proof term mentions. Each "
          "rung removes one class of over-count; **none of them is the gold-control rate**, and "
          "the ladder is a ranking until it is calibrated against those 200 rows.")
        A("")
        sp = pop & spans
        n_sp = int(sp.sum())
        A(f"| rung | targets with ≥1 | share of the {n_sp:,} with spans | median count |")
        A("|---|---:|---:|---:|")
        for label, colname in (("any premise charged outside `BASE`", "n_charged_outside_base"),
                               ("…restricted to THEOREM constants", "n_thm_outside_base"),
                               ("…and to non-automation spans", "n_thm_outside_base_manual")):
            v = cols[colname][sp]
            A(f"| {label} | {int((v > 0).sum()):,} | {_pct(int((v > 0).sum()), n_sp)} | "
              f"{_fmt(float(np.median(v)))} |")
        A("")
        A("The mirror image is `n_deps_uncharged` — premises the extractor put in `BASE` that the "
          "proof term never mentions. Expected non-zero and legitimate (a `simp [foo]` argument "
          "that never fires leaves no trace), and it is the difference between a slot BUDGET and a "
          "slot NEED:")
        A("")
        E(_dist_header("charge"))
        A(_dist_row("constants charged (all)", cols["n_charged"][sp]))
        A(_dist_row("…that are premises", cols["n_charged_premise"][sp]))
        A(_dist_row("…that are theorems", cols["n_charged_thm"][sp]))
        A(_dist_row("BASE premises never charged", cols["n_deps_uncharged"][sp]))
        A("")
    else:
        A("*No name table was given to the pass (`--env-names`), so no sufficiency rung can be "
          "read: every charged constant counted as ambient. The columns exist and are zero by "
          "construction.*")
        A("")

    A("### Proof complexity")
    A("")
    E(_dist_header("gold proof"))
    A(_dist_row("characters", cols["proof_chars"][pop]))
    A(_dist_row("lines", cols["proof_lines"][pop]))
    A(_dist_row("identifier atoms", cols["proof_atoms"][pop]))
    A(_dist_row("tactic spans", cols["n_tactics"][pop & tac]))
    A(_dist_row("tactic nesting depth", cols["tactic_max_depth"][pop & tac]))
    A(_dist_row("distinct tactic kinds", cols["n_tactic_kinds"][pop & tac]))
    A("")
    fam = {f: int(cols[f"n_tac_{f}"][pop].sum())
           for f in ("have", "rw", "simp", "auto", "case", "close", "intro", "other")}
    tot = sum(fam.values())
    A("| tactic family | spans | share | members |")
    A("|---|---:|---:|---|")
    from scmd.data.atlas import TACTIC_FAMILIES
    for f, v in sorted(fam.items(), key=lambda kv: -kv[1]):
        members = ("everything not in a family above"
                   if f == "other" else "`" + "`, `".join(TACTIC_FAMILIES[f]) + "`")
        A(f"| {f} | {v:,} | {_pct(v, tot)} | {members} |")
    A("")

    # ── 3 · the target statement ─────────────────────────────────────────────────────────────────
    A("## 3 · The target statement — length and term structure")
    A("")
    E(_dist_header("statement (`pp_type`)"))
    A(_dist_row("characters", cols["type_chars"][pop]))
    A(_dist_row("identifier atoms", cols["type_atoms"][pop]))
    A(_dist_row("distinct identifiers", cols["type_distinct_atoms"][pop]))
    A(_dist_row("conclusion characters", cols["concl_chars"][pop]))
    A(_dist_row("explicit binders", cols["n_binder_explicit"][pop]))
    A(_dist_row("implicit binders", cols["n_binder_implicit"][pop]))
    A(_dist_row("instance binders", cols["n_binder_instance"][pop]))
    A(_dist_row("anonymous hypotheses (`→`)", cols["n_arrows"][pop]))
    A("")
    A("### Term-graph complexity")
    A("")
    A("Read off the PRINTED type, never the `Expr`: `nodes` counts bracket groups plus the "
      "top-level runs between them, `dag nodes` counts them again after identifying subterms with "
      "equal normalised text. `sharing = 1 − dag/nodes` is therefore the fraction of written "
      "structure that repeats something already written — a LOWER bound on the real term's "
      "sharing, since printing hides instantiated implicits and alpha-renames nothing.")
    A("")
    E(_dist_header("term graph"))
    A(_dist_row("bracket depth", cols["type_depth"][pop]))
    A(_dist_row("nodes (as written)", cols["type_nodes"][pop]))
    A(_dist_row("nodes (after sharing)", cols["type_dag_nodes"][pop]))
    A("")
    nz = pop & (cols["type_nodes"] > 0)
    share = 1.0 - (cols["type_dag_nodes"][nz] / np.maximum(1, cols["type_nodes"][nz]))
    A(f"Mean sharing over the population: **{share.mean():.4f}** "
      f"(p50 {np.percentile(share, 50):.4f}, p90 {np.percentile(share, 90):.4f}, "
      f"max {share.max():.4f}); {int(cols['type_truncated'][pop].sum()):,} statements exceeded the "
      f"scan cap and their structural columns describe a prefix.")
    A("")
    A(f"| {args.by} | n | mean depth | mean nodes | mean sharing | mean type chars |")
    A("|---|---:|---:|---:|---:|---:|")
    for i in order:
        m = pop & (key_ids == i) & (cols["type_nodes"] > 0)
        k = int(m.sum())
        if k == 0:
            continue
        sh = 1.0 - (cols["type_dag_nodes"][m] / np.maximum(1, cols["type_nodes"][m]))
        A(f"| `{key_tab[i]}` | {k:,} | {_fmt(float(cols['type_depth'][m].mean()))} | "
          f"{_fmt(float(cols['type_nodes'][m].mean()))} | {sh.mean():.4f} | "
          f"{_fmt(float(cols['type_chars'][m].mean()))} |")
    A("")

    # ── 4 · premises ─────────────────────────────────────────────────────────────────────────────
    A("## 4 · `BASE` — how many premises, and how long are they")
    A("")
    pd_ = pop & has_dep
    E(_dist_header("BASE"))
    A(_dist_row("premises cited (`n_deps`)", cols["n_deps"][pd_]))
    A(_dist_row("…resolvable in this corpus", cols["n_prem_indexed"][pd_]))
    A(_dist_row("…cited but not declared here", cols["n_prem_unindexed"][pd_]))
    A(_dist_row("ambient facts used (free)", cols["n_ambient"][pd_]))
    A(_dist_row("unresolved tokens", cols["n_unresolved"][pd_]))
    A("")
    pi = pd_ & (cols["n_prem_indexed"] > 0)
    E(_dist_header("premise statement length"))
    A(_dist_row("mean chars per premise (per row)",
                cols["prem_chars_sum"][pi] // np.maximum(1, cols["n_prem_indexed"][pi])))
    A(_dist_row("longest premise, chars", cols["prem_chars_max"][pi]))
    A(_dist_row("longest premise, atoms", cols["prem_atoms_max"][pi]))
    A(_dist_row("total BASE chars", cols["prem_chars_sum"][pi]))
    A("")
    A(f"Computed over the {int(pi.sum()):,} rows with at least one premise this corpus declares. "
      "A cited name the corpus does not declare has no statement and is counted, never averaged "
      "in as a zero.")
    A("")

    if args.ladder:
        A("### What a cap would cost")
        A("")
        A("Reported and DECIDES NOTHING: `K_MAX`, `Lp`, `Lt` and `Ly` are schema fields, and moving "
          "one changes `corpus_id`. The units here are premises and CHARACTERS — not tokens.")
        A("")
        nd = cols["n_deps"][pd_]
        A("| `K` (premise slots) | targets whose `BASE` fits | share | premises dropped |")
        A("|---:|---:|---:|---:|")
        for k in K_LADDER:
            fits = int((nd <= k).sum())
            dropped = int(np.maximum(0, nd - k).sum())
            A(f"| {k} | {fits:,} | {_pct(fits, int(pd_.sum()))} | {dropped:,} |")
        A("")
        A("| cap (chars) | statements that fit | proofs that fit | longest premise fits |")
        A("|---:|---:|---:|---:|")
        tc, pc = cols["type_chars"][pop], cols["proof_chars"][pop]
        pm = cols["prem_chars_max"][pi]
        for c in CHAR_LADDER:
            A(f"| {c} | {_pct(int((tc <= c).sum()), n_pop)} | {_pct(int((pc <= c).sum()), n_pop)} "
              f"| {_pct(int((pm <= c).sum()), int(pi.sum()))} |")
        A("")

    # ── 5 · the join's own coverage ──────────────────────────────────────────────────────────────
    summary = json.loads((d / "SUMMARY.json").read_text(encoding="utf-8"))
    idx = summary.get("index", {})
    A("## 5 · Coverage of this pass")
    A("")
    A(f"- declarations read: **{n_all:,}** from {summary.get('run', {}).get('n_files', 0):,} files")
    A(f"- name index: {idx.get('n_names', 0):,} distinct names, "
      f"{idx.get('n_collisions', 0):,} duplicate declarations (the first wins; the rest are "
      f"counted, never merged)")
    A(f"- rows joined to a dep record: {idx.get('n_rows_joined', 0):,}; "
      f"rows with no dep record at all: {idx.get('n_rows_without_deps_record', 0):,}")
    A(f"- rows with tactic spans (so a charge count exists): {int(spans.sum()):,}")
    A(f"- premise boundary: `{', '.join(meta.get('premise_prefixes') or ['—'])}` against "
      f"`{meta.get('env_names') or 'no name table'}`")
    A("")

    text = "\n".join(L) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"wrote {args.out} ({len(text)} bytes)")
    else:
        sys.stdout.write(text)
    if args.csv:
        import csv as _csv
        with open(args.csv, "w", newline="", encoding="utf-8") as fh:
            _csv.writer(fh).writerows(csv_rows)
        print(f"wrote {args.csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
