"""§3.2's v1 dependency extractor, reproduced. The BASELINE S3's v2 figures are compared against.

    python tools/measure/deps_v1_baseline.py                      # whole corpus
    python tools/measure/deps_v1_baseline.py --files a.lean b.lean # a sample
    python tools/measure/deps_v1_baseline.py --out v1.json --per-theorem

WHY THIS LIVES UNDER `tools/measure/` AND IS NEVER IMPORTED FROM `scmd/`
───────────────────────────────────────────────────────────────────────
Same rule S2 applied to the header regex: the inherited measurement is the thing the production
extractor is *compared to*, so importing it would make the comparison circular. It is transcribed
from `research/scmd/measure/final_budget.py` — the script that produced §3.2's `|deps|` row and
Appendix A4's provenance line — with the tokenizer work and the I/O paths removed and nothing else
changed. Its `deps` output reproduces `research/scmd/measured-distributions.json`.

WHAT v1 ACTUALLY COUNTED, WHICH IS NOT WHAT §3.2 SAYS IT COUNTED
───────────────────────────────────────────────────────────────
§3.2 describes the row as "source-level premises — the identifiers written in the proof text",
resolved against the 186,442 declared names. The rule is:

    if t in declared_full or (("_" in s or "." in t) and s in declared_simple): refs.add(t)

where `t` is the written token and `s` its last dotted component. The second disjunct is the one
that matters, and it has three consequences §3.2 does not state:

  1. ANY dotted token counts if its last component is a declared simple name ANYWHERE in mathlib.
     `h.symm` counts. `e.symm` counts. `hf.finsetImage_subset` counts. These are projections applied
     to LOCAL hypotheses — no premise is named.
  2. ANY token containing `_` counts on the same basis, so a local hypothesis called `h_pos` counts
     if some declaration anywhere is called `h_pos`.
  3. Deduplication is by WRITTEN TOKEN, not by resolved constant. `h.symm` and `e.symm` are two
     dependencies; `Nat.foo` and a bare `foo` under `open Nat` are two more.

Appendix A4 already records (1) — "local hypotheses and dot-notation projections are picked up as
premises (e.g. `f`, `trans_le` appeared in sampled examples)" — and predicts the true distribution is
"somewhat *tighter*". This script is what turns that prediction into a number, per theorem, against
the same files.

`--per-theorem` writes one record per block — `{file, name, occurrence, deps}` — so v2 can be checked
for the containment the staged plan predicts (`deps_v2(t) ⊆ deps_v1(t)`) rather than only the two
means being compared.

The record carries `file` and `occurrence` because **the name alone is not a key**: 17.1% of the
182,250 blocks share a written name with another block (`toLex_lt_toLex` is declared three times, in
`Data/Sum/Order.lean`, `Data/Prod/Lex.lean` and `Order/Interval/Lex.lean`, because v1's `DECL` regex
captures the name *as written* and drops the namespace). Keying by name silently paired 17% of
theorems with a different theorem's dependency list, which showed up as a large phantom bucket of
"tokens that are not in the proof body" — statement-level type names belonging to the other
declaration entirely.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent

# ── transcribed verbatim from final_budget.py ────────────────────────────────────────────────────
DECL = re.compile(r"^(?:@\[[^\]]*\]\s*)?(?:private\s+|protected\s+|nonrec\s+|noncomputable\s+)*"
                  r"(theorem|lemma|def|instance|abbrev|structure|inductive|class|example)\s+"
                  r"([A-Za-z_À-￿][^\s:({\[]*)", re.M)
IDENT = re.compile(r"[A-Za-z_À-￿][A-Za-z0-9_'À-￿]*(?:\.[A-Za-z0-9_'À-￿]+)*")
KEYWORDS = set("""by exact refine apply intro intros simp rw rwa erw omega ring ring_nf field_simp
linarith nlinarith positivity norm_num decide rfl trivial constructor cases rcases obtain use
have let fun with at this in to from calc induction rintro ext funext congr gcongr push_cast
all_goals any_goals first try repeat conv show change subst set specialize aesop Nat Int Real
Complex Set Finset Filter Function Prop Type Sort True False And Or Not Iff Eq if then else do
match where deriving instance theorem lemma def abbrev variable universe open namespace end
section attribute local notation infixl infixr prefix postfix macro syntax""".split())


def run(files: list[Path], *, root: Path | None = None) -> dict[str, object]:
    declared_full: set[str] = set()
    declared_simple: set[str] = set()
    blocks: list[tuple[str, str, str, str, int]] = []
    seen_in_file: dict[tuple[str, str], int] = {}
    for f in files:
        try:
            rel = str(f.resolve().relative_to(root.resolve())) if root else str(f)
        except ValueError:
            rel = str(f)
        src = f.read_text(encoding="utf-8", errors="replace")
        hits = list(DECL.finditer(src))
        for i, m in enumerate(hits):
            kind, name = m.group(1), m.group(2)
            declared_full.add(name)
            declared_simple.add(name.split(".")[-1])
            if kind not in ("theorem", "lemma"):
                continue
            end = hits[i + 1].start() if i + 1 < len(hits) else len(src)
            body = src[m.start():end]
            depth, cut = 0, None
            for j, ch in enumerate(body):
                if ch in "([{":
                    depth += 1
                elif ch in ")]}":
                    depth -= 1
                elif ch == ":" and depth == 0 and body[j:j + 2] == ":=":
                    cut = j
                    break
            if cut is None:
                continue
            stmt, proof = body[:cut].rstrip(), body[cut + 2:].strip()
            if proof and len(proof) <= 20000:
                k = (rel, name)
                occ = seen_in_file.get(k, 0)
                seen_in_file[k] = occ + 1
                blocks.append((name, stmt, proof, rel, occ))

    counts: list[int] = []
    per_theorem: list[dict[str, object]] = []
    for name, _stmt, proof, rel, occ in blocks:
        refs: set[str] = set()
        for m in IDENT.finditer(proof):
            t = m.group(0)
            s = t.split(".")[-1]
            if t in KEYWORDS:
                continue
            if t in declared_full or (("_" in s or "." in t) and s in declared_simple):
                refs.add(t)
        refs.discard(name)
        counts.append(len(refs))
        per_theorem.append({"file": rel, "name": name, "occurrence": occ,
                            "deps": sorted(refs)})

    counts_sorted = sorted(counts)

    def pct(p: float) -> int:
        if not counts_sorted:
            return 0
        return counts_sorted[max(0, int(len(counts_sorted) * p / 100) - 1)]

    n = len(counts) or 1
    return {
        "n_files": len(files),
        "n_blocks": len(blocks),
        "declared_full": len(declared_full),
        "declared_simple": len(declared_simple),
        "mean": sum(counts) / n,
        "p50": pct(50), "p75": pct(75), "p90": pct(90), "p95": pct(95), "p99": pct(99),
        "max": max(counts) if counts else 0,
        "zero_frac": sum(1 for c in counts if c == 0) / n,
        "k_coverage": {str(k): sum(1 for c in counts if c <= k) / n
                       for k in (8, 16, 32, 64, 128)},
        "counts": counts,
        "per_theorem": per_theorem,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--files", nargs="*", default=None, help="specific .lean files")
    ap.add_argument("--out", default="", help="write the full JSON here")
    ap.add_argument("--per-theorem", action="store_true", help="keep the per-theorem token lists")
    args = ap.parse_args(argv)

    root = None
    if args.files:
        files = [Path(f) for f in args.files]
    else:
        sys.path.insert(0, str(REPO))
        from scmd.common.paths import load_host_config
        from scmd.lean.corpus import corpus_files
        root = Path(load_host_config().lean.mathlib_root)
        files = corpus_files(root)

    res = run(files, root=root if not args.files else None)
    print(f"v1 baseline over {res['n_files']} file(s): {res['n_blocks']} (stmt, proof) blocks, "
          f"{res['declared_full']} declared full / {res['declared_simple']} simple names")
    print(f"  mean |deps| {res['mean']:.3f}  p50 {res['p50']}  p75 {res['p75']}  p90 {res['p90']}  "
          f"p95 {res['p95']}  p99 {res['p99']}  max {res['max']}")
    print(f"  zero-dep {res['zero_frac']:.6f}")
    print("  K coverage " + "  ".join(f"K={k}:{v:.5f}" for k, v in res["k_coverage"].items()))

    if args.out:
        payload = dict(res)
        if not args.per_theorem:
            payload.pop("per_theorem")
        Path(args.out).write_text(json.dumps(payload) + "\n", encoding="utf-8")
        print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
