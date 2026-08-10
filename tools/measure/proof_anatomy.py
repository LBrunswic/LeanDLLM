"""What are the generated proofs MADE OF — how sophisticated, how do they fail, and in what pattern.

    python tools/measure/proof_anatomy.py --screens <dir> --verdicts <jsonl>... \
        --ambient <ambient summary.json> --out <json>

NOT A GATED MEASUREMENT. It reads `sampler_screen.py`'s candidate JSONLs and `verify_pool.py`'s
verdict JSONLs, spawns no REPL and no GPU, writes nothing into `_STAGE_DIR`, and satisfies no
`required_measurement`.

WHY IT EXISTS. `doc/pass1-audit.md` looked at generated proofs at n = 4 — 800 candidates, of which
83 verified. The saturation run produced **51,200 per variant**, and nothing reads the proofs. Three
questions have no instrument: what does an accepted proof look like beside its gold, which Lean
errors recur, and does either change with the draw index.

IT RE-CLASSIFIES RATHER THAN TRUSTING THE SCREEN'S OWN BUCKET, AND THAT IS A CORRECTION
────────────────────────────────────────────────────────────────────────────────────────
`failure_taxonomy.classify` reads `errors` and `cites_base` off the row. The screen is Lean-FREE, so
every row it wrote carries `errors: []` — which makes **P4 (truncation-shaped) and P6
(token-boundary garbage) structurally unreachable at screen time**, and they are indeed 0 in
`screen-scmd-summary.json` for both variants. Joining the verdict shard back on restores the errors,
and `cites_base` is recomputed by `scmd.eval.smoke.structural_row`'s own rule — `{n for n in base if
n and n in src}` — so P6 and P7 can fire. The screen's bucket counts are reported beside the
re-classified ones rather than replaced, because the screen's are what its summary published.

THE THREE PARSE-FAILURE DEFINITIONS ARE IMPORTED, NOT REDEFINED
───────────────────────────────────────────────────────────────
`doc/r4-pilot-comparison.md` §2 established that the direction of its conditional-reversal claim
depends on which definition of "failed to parse" is used, and recorded all three rather than
choosing. `_PARSE_BROAD` and `_PARSE_STRICT` come from `failure_taxonomy` here for the same reason:
a fourth definition invented in this file would be a fourth chance to pick a flattering one.

THE AMBIENT FLOOR IS THE YARDSTICK FOR "SOPHISTICATED"
──────────────────────────────────────────────────────
GAP-M7-007: a zero-parameter policy closes 53 of these 200 targets, `by aesop` alone 45. A count of
solved targets means nothing without that denominator, so every success statistic here is split by
whether the target is in `reachable_decls` — and the proofs on the targets NO constant tactic reaches
are printed, because those are the only ones that can carry a capability claim.
"""

from __future__ import annotations

import argparse
import collections
import importlib.util
import json
import re
import statistics
import sys
from pathlib import Path
from typing import Any

_REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_REPO))


def _taxonomy() -> Any:
    """Import the Stage 0 classifier by path — `tools/` is not a package, as `sampler_screen` says."""
    here = Path(__file__).resolve().parent / "failure_taxonomy.py"
    spec = importlib.util.spec_from_file_location("_failure_taxonomy", here)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


#: Tactic-block separators. `<;>` must be tried before `;` or it splits into `<` and `>`.
_TAC_SPLIT = re.compile(r"<;>|;|\n")

#: A Lean tactic or term head. Lean identifiers admit `'`, `_`, `!`, `?` and `.`.
_HEAD = re.compile(r"[A-Za-z_][A-Za-z0-9_.'!?]*")

#: Leading noise a tactic segment may carry before its head: focus dots, case bars, brackets.
_SEG_LEAD = re.compile(r"^[\s·•\-|<>\[\](){}⟨⟩]*")


def tactic_heads(source: str) -> list[str]:
    """The tactic head of each segment of a `by` block. Empty for a term-mode proof.

    Deliberately lexical and deliberately shallow. A real tactic parser would need the elaborator,
    and the question here is vocabulary — how many distinct things does this decoder ever say — for
    which the first word of each segment is the right resolution.
    """
    s = source.strip()
    if not s.startswith("by"):
        return []
    body = s[2:]
    out: list[str] = []
    for seg in _TAC_SPLIT.split(body):
        seg = _SEG_LEAD.sub("", seg)
        m = _HEAD.match(seg)
        if m:
            out.append(m.group(0))
    return out


def is_term_proof(source: str) -> bool:
    return bool(source.strip()) and not source.strip().startswith("by")


def is_one_tactic(source: str) -> bool:
    """`by aesop`, `by simp`, `rfl` — the shape GAP-M7-007's zero-parameter policy emits.

    The test is on the WHOLE source, not on the first tactic: `by simp [foo]` names a premise and
    `by simp <;> ring` is two steps, and neither is what the ambient floor measures.
    """
    s = source.strip()
    if not s:
        return False
    if s.startswith("by"):
        rest = s[2:].strip()
        return bool(_HEAD.fullmatch(rest))
    return bool(_HEAD.fullmatch(s))


def error_template(err: str) -> str:
    """One Lean message reduced to its shape: identifiers and literals blanked, first line only.

    Lean puts the goal state, the offending term and its type on the lines AFTER the message, and
    those are per-target by construction. Keeping the first line is what makes two occurrences of
    the same defect land in the same bucket.
    """
    first = str(err).split("\n", 1)[0].strip()
    t = re.sub(r"`[^`]*`", "‹x›", first)
    t = re.sub(r"'[^']*'", "‹t›", t)
    t = re.sub(r"\b\d+\b", "‹n›", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t[:180]


#: Coarse families over the templates. ORDERED; first match wins, exactly like the P-buckets, and
#: for the same reason `failure_taxonomy`'s docstring gives: re-ordering mutually exclusive buckets
#: re-allocates mass between them, so an order that can move after the counts exist is an order that
#: can be tuned. This one was written before any count was read and has not moved since.
#:
#: ONE CONSEQUENCE IS WORTH NAMING BECAUSE IT IS NOT OBVIOUS. Lean's field-projection message reads
#: "Invalid field ‹x›: The environment does not contain ‹x›, …", which matches `unknown-name` first.
#: So most field-projection failures are counted as unknown-name, and the `field-projection` family
#: holds only the messages that do NOT name a missing constant. That is a defensible reading — the
#: proximate cause really is a name that is not there — but it is a choice, and the alternative
#: order would move ~2,300 candidates on the C1 arm. Disclosed rather than repaired.
_FAMILIES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("parse", re.compile(r"^unexpected |unterminated|unknown tactic|syntax", re.I)),
    ("unknown-name", re.compile(r"unknown identifier|unknown constant|environment does not contain",
                                re.I)),
    ("field-projection", re.compile(r"invalid field", re.I)),
    ("type-mismatch", re.compile(r"type mismatch|has type|application type mismatch", re.I)),
    ("unsolved", re.compile(r"unsolved goals|no goals|failed to|made no progress|"
                            r"could not|did not close", re.I)),
    ("elaboration", re.compile(r"expected |ambiguous|instance|motive|universe", re.I)),
)


def error_family(template: str) -> str:
    for name, pat in _FAMILIES:
        if pat.search(template):
            return name
    return "other"


def load_verdicts(paths: list[Path]) -> dict[tuple[str, str, int], dict[str, Any]]:
    seen: dict[tuple[str, str, int], dict[str, Any]] = {}
    for p in paths:
        for ln in p.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            seen[(str(r.get("variant", "?")), str(r["decl"]), int(r["draw"]))] = r
    return seen


def _pct(a: int, b: int) -> float | None:
    return round(a / b, 6) if b else None


def analyse(screen: Path, verdicts: dict[tuple[str, str, int], dict[str, Any]],
            tax: Any, reachable: set[str]) -> dict[str, Any]:
    """Everything this tool says about one variant, in one streaming pass plus one over successes."""
    variant = screen.stem.split("-", 2)[2]

    n_rows = 0
    screen_buckets: collections.Counter[str] = collections.Counter()
    rebuckets: collections.Counter[str] = collections.Counter()
    templates: collections.Counter[str] = collections.Counter()
    families: collections.Counter[str] = collections.Counter()
    fam_by_bucket: dict[str, collections.Counter[str]] = collections.defaultdict(
        collections.Counter)
    per_target: dict[str, list[int]] = collections.defaultdict(list)
    gold_len: dict[str, int] = {}
    splice_by_draw: collections.Counter[int] = collections.Counter()
    fam_by_drawbin: dict[int, collections.Counter[str]] = collections.defaultdict(
        collections.Counter)
    ok_by_drawbin: collections.Counter[int] = collections.Counter()
    n_by_drawbin: collections.Counter[int] = collections.Counter()
    splice_by_goldq: dict[int, list[int]] = collections.defaultdict(list)
    parse_defs = {"broad_any": 0, "strict_any": 0, "strict_first": 0}
    verified_rows: list[dict[str, Any]] = []
    n_missing_verdict = 0

    gold_lens_all: list[int] = []
    for ln in screen.read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        r = json.loads(ln)
        gold_lens_all.append(len(str(r.get("gold_proof") or "")))
        break
    # a second pass is not worth it: quintile cuts come from the per-target gold, computed below

    rows_gold: dict[str, int] = {}
    for ln in screen.read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        r = json.loads(ln)
        rows_gold.setdefault(str(r["decl"]), len(str(r.get("gold_proof") or "")))
    cuts = statistics.quantiles(sorted(rows_gold.values()), n=5, method="inclusive") \
        if len(rows_gold) >= 5 else []

    def qbucket(n: int) -> int:
        return sum(1 for c in cuts if n > c)

    for ln in screen.read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        r = json.loads(ln)
        n_rows += 1
        decl, draw = str(r["decl"]), int(r["draw"])
        src = str(r.get("source") or "")
        base = [str(n) for n in (r.get("base_names") or ())]
        r["cites_base"] = sorted({n for n in base if n and n in src})
        v = verdicts.get((variant, decl, draw))
        if v is None:
            n_missing_verdict += 1
            errs: list[str] = []
            ok = False
        else:
            errs = [str(e) for e in (v.get("errors") or ())]
            ok = bool(v.get("verified"))
        r["errors"] = errs

        screen_buckets[str(r.get("bucket") or "?")] += 1
        b = tax.classify(r)
        rebuckets[b] += 1

        gold_len[decl] = len(str(r.get("gold_proof") or ""))
        per_target[decl].append(1 if ok else 0)

        if errs:
            if any(tax._PARSE_BROAD.search(e) for e in errs):
                parse_defs["broad_any"] += 1
            if any(tax._PARSE_STRICT.search(e) for e in errs):
                parse_defs["strict_any"] += 1
            if tax._PARSE_STRICT.search(errs[0]):
                parse_defs["strict_first"] += 1
            t = error_template(errs[0])
            fam = error_family(t)
            templates[t] += 1
            families[fam] += 1
            fam_by_bucket[b][fam] += 1
            fam_by_drawbin[draw // 32][fam] += 1

        bin_ = draw // 32
        n_by_drawbin[bin_] += 1
        ok_by_drawbin[bin_] += int(ok)
        if r.get("live_after_first_pad"):
            splice_by_draw[bin_] += 1
            splice_by_goldq[qbucket(gold_len[decl])].append(1)
        else:
            splice_by_goldq[qbucket(gold_len[decl])].append(0)

        if ok:
            verified_rows.append({
                "decl": decl, "draw": draw, "source": src,
                "gold_proof": str(r.get("gold_proof") or ""),
                "n_ptr": int(r.get("n_ptr") or 0),
                "ptr_slots": list(r.get("ptr_slots") or ()),
                "cites_base": r["cites_base"], "n_live": int(r.get("n_live") or 0),
                "tactics": tactic_heads(src),
                "term_proof": is_term_proof(src),
                "one_tactic": is_one_tactic(src),
            })

    solved = {d for d, v in per_target.items() if any(v)}
    solved_reach = solved & reachable
    solved_hard = solved - reachable

    tac = collections.Counter(t for r in verified_rows for t in r["tactics"])
    lit = collections.Counter(r["source"].strip() for r in verified_rows)
    n_ok = len(verified_rows)
    by_rows = [r for r in verified_rows if not r["term_proof"]]

    # THE PROOFS ON THE TARGETS NO CONSTANT TACTIC REACHES. This is the only population in the file
    # that can carry a capability claim, so it is printed rather than summarised: one line per
    # target, its most common accepted proof, and the gold beside it.
    hard_examples = []
    for d in sorted(solved_hard):
        rs = [r for r in verified_rows if r["decl"] == d]
        c = collections.Counter(r["source"].strip() for r in rs)
        top, top_n = c.most_common(1)[0]
        hard_examples.append({
            "decl": d, "n_success": len(rs), "n_draws": len(per_target[d]),
            "distinct_accepted": len(c),
            "modal_proof": top, "modal_n": top_n,
            "gold_proof": rs[0]["gold_proof"],
            "modal_is_one_tactic": is_one_tactic(top),
            "modal_cites_base": sorted({n for n in rs[0]["cites_base"] if n in top}),
        })

    # n_ptr vs cites_base: the two are reported as different quantities by `structural_row`, and on
    # this data they coincide exactly. A 2x2 is the only way to say that rather than assert it.
    ptr_x_cites = collections.Counter(
        (bool(r["n_ptr"]), bool(r["cites_base"])) for r in verified_rows)

    def _m(xs: list[float]) -> float | None:
        return round(statistics.fmean(xs), 4) if xs else None

    def _med(xs: list[float]) -> float | None:
        return round(statistics.median(xs), 4) if xs else None

    out: dict[str, Any] = {
        "variant": variant,
        "n_candidates": n_rows,
        "n_missing_verdict": n_missing_verdict,
        "n_verified": n_ok,
        "n_targets": len(per_target),
        "n_solved": len(solved),

        "sophistication": {
            "_doc": "Over VERIFIED candidates only. Every rate is also split by whether the target "
                    "is reachable by a zero-parameter constant tactic (GAP-M7-007).",
            "len_chars": {"mean": _m([len(r["source"]) for r in verified_rows]),
                          "median": _med([len(r["source"]) for r in verified_rows])},
            "len_chars_gold": {"mean": _m([len(r["gold_proof"]) for r in verified_rows]),
                               "median": _med([len(r["gold_proof"]) for r in verified_rows])},
            "n_live_tokens": {"mean": _m([r["n_live"] for r in verified_rows]),
                              "median": _med([r["n_live"] for r in verified_rows])},
            "n_tactics": {"mean": _m([len(r["tactics"]) for r in verified_rows]),
                          "median": _med([len(r["tactics"]) for r in verified_rows])},
            "n_tactics_among_by_proofs": {
                "_doc": "conditioned on the proof being a tactic block at all — a term proof has no "
                        "tactics and averaging zeros over it says nothing about the tactic ones",
                "n": len(by_rows),
                "mean": _m([len(r["tactics"]) for r in by_rows]),
                "median": _med([len(r["tactics"]) for r in by_rows]),
                "max": max((len(r["tactics"]) for r in by_rows), default=0)},
            "term_proof_frac": _pct(sum(1 for r in verified_rows if r["term_proof"]), n_ok),
            "one_tactic_frac": _pct(sum(1 for r in verified_rows if r["one_tactic"]), n_ok),
            "exact_gold_match_frac": _pct(
                sum(1 for r in verified_rows if r["source"].strip() == r["gold_proof"].strip()),
                n_ok),
            "distinct_tactic_heads": len(tac),
            "tactic_heads_top": dict(tac.most_common(25)),
            "pointer": {
                "with_n_ptr_gt_0_frac": _pct(sum(1 for r in verified_rows if r["n_ptr"]), n_ok),
                "mean_n_ptr": _m([r["n_ptr"] for r in verified_rows]),
                "cites_base_frac": _pct(sum(1 for r in verified_rows if r["cites_base"]), n_ok),
                "mean_n_cites_base": _m([len(r["cites_base"]) for r in verified_rows]),
                "_doc": "n_ptr counts pointer tokens the model EMITTED; cites_base counts BASE "
                        "names that survived into the rendered text. `smoke.structural_row` "
                        "records that they differ.",
                "n_ptr_by_cites_base_2x2": {
                    f"n_ptr={p}_cites={c}": ptr_x_cites[(p, c)]
                    for p in (True, False) for c in (True, False)},
            },
            "literal_concentration": {
                "distinct_sources": len(lit),
                "top": [{"source": s, "n": c} for s, c in lit.most_common(10)],
                "top1_share_of_successes": _pct(lit.most_common(1)[0][1], n_ok) if lit else None,
            },
        },

        "ambient_crosstab": {
            "_doc": "GAP-M7-007's 53 constant-tactic-reachable targets, against what this variant "
                    "ever solves. The `hard` row is the only one that can carry a capability claim.",
            "n_reachable_targets": len(reachable),
            "solved_reachable": len(solved_reach),
            "solved_hard": len(solved_hard),
            "hard_targets": sorted(solved_hard),
            "success_rate_on_reachable": _pct(
                sum(sum(per_target[d]) for d in solved_reach),
                sum(len(per_target[d]) for d in solved_reach)),
            "success_rate_on_hard": _pct(
                sum(sum(per_target[d]) for d in solved_hard),
                sum(len(per_target[d]) for d in solved_hard)),
            "one_tactic_frac_on_reachable": _pct(
                sum(1 for r in verified_rows if r["one_tactic"] and r["decl"] in reachable),
                sum(1 for r in verified_rows if r["decl"] in reachable)),
            "one_tactic_frac_on_hard": _pct(
                sum(1 for r in verified_rows if r["one_tactic"] and r["decl"] not in reachable),
                sum(1 for r in verified_rows if r["decl"] not in reachable)),
            "cites_base_frac_on_reachable": _pct(
                sum(1 for r in verified_rows if r["cites_base"] and r["decl"] in reachable),
                sum(1 for r in verified_rows if r["decl"] in reachable)),
            "cites_base_frac_on_hard": _pct(
                sum(1 for r in verified_rows if r["cites_base"] and r["decl"] not in reachable),
                sum(1 for r in verified_rows if r["decl"] not in reachable)),
            "median_len_on_reachable": _med(
                [len(r["source"]) for r in verified_rows if r["decl"] in reachable]),
            "median_len_on_hard": _med(
                [len(r["source"]) for r in verified_rows if r["decl"] not in reachable]),
            "hard_examples": hard_examples,
        },

        "errors": {
            "_doc": "Templates are the FIRST error of each failing candidate, identifiers and "
                    "literals blanked. Families are a coarse ORDERED classification over templates, "
                    "first match wins; the order predates every count. Note that Lean's "
                    "field-projection message names a missing constant and therefore lands in "
                    "`unknown-name`, so `field-projection` holds only the messages that do not — "
                    "see the `_FAMILIES` comment in the tool.",
            "n_with_errors": sum(templates.values()),
            "families": dict(families.most_common()),
            "templates_top": [{"template": t, "n": c, "family": error_family(t)}
                              for t, c in templates.most_common(30)],
            "distinct_templates": len(templates),
            "family_by_rebucket": {b: dict(c.most_common()) for b, c in sorted(fam_by_bucket.items())},
            "parse_failure_definitions": {
                "_doc": "doc/r4-pilot-comparison.md §2's three, imported from failure_taxonomy so "
                        "this file cannot invent a fourth.",
                **parse_defs,
            },
        },

        "buckets": {
            "_doc": "The screen wrote its buckets with errors=[] because it is Lean-free, which "
                    "makes P4 and P6 unreachable there. `rebucketed` joins the verdicts back on.",
            "as_the_screen_published": dict(sorted(screen_buckets.items())),
            "rebucketed_with_lean_errors": dict(sorted(rebuckets.items())),
        },

        "patterns": {
            "per_target_success_histogram": dict(sorted(collections.Counter(
                sum(v) for v in per_target.values()).items())),
            "n_targets_never_solved": sum(1 for v in per_target.values() if not any(v)),
            "n_targets_always_solved": sum(1 for v in per_target.values() if all(v)),
            "draw_bins_of_32": {
                "_doc": "Exchangeability check: pass@1 and the error mix must not drift with the "
                        "draw index, or the pass@k estimator's iid assumption is reading a trend.",
                "n": dict(sorted(n_by_drawbin.items())),
                "verified": dict(sorted(ok_by_drawbin.items())),
                "rate": {str(b): _pct(ok_by_drawbin[b], n_by_drawbin[b])
                         for b in sorted(n_by_drawbin)},
                "family_mix": {str(b): dict(c.most_common(5))
                               for b, c in sorted(fam_by_drawbin.items())},
            },
            "splice_by_gold_length_quintile": {
                str(q): {"n": len(v), "splice_frac": _pct(sum(v), len(v))}
                for q, v in sorted(splice_by_goldq.items())},
            "gold_length_quintile_cuts": [round(c, 1) for c in cuts],
        },
    }
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--screens", required=True,
                    help="directory holding screen-<arm>-<variant>.jsonl")
    ap.add_argument("--verdicts", required=True, nargs="+")
    ap.add_argument("--ambient", required=True,
                    help="ambient baseline summary json, for `reachable_decls`")
    ap.add_argument("--variants", default="", help="comma-separated; default every screen present")
    ap.add_argument("--out", default="")
    ap.add_argument("--measured-at", default="")
    ap.add_argument("--host", default="")
    args = ap.parse_args()

    tax = _taxonomy()
    verdicts = load_verdicts([Path(p) for p in args.verdicts])
    amb = json.loads(Path(args.ambient).read_text(encoding="utf-8"))
    reachable = set(amb["reachable_decls"])

    screens = sorted(Path(args.screens).glob("screen-*-*.jsonl"))
    if args.variants:
        want = {v.strip() for v in args.variants.split(",") if v.strip()}
        screens = [p for p in screens if p.stem.split("-", 2)[2] in want]
    if not screens:
        raise SystemExit(f"no screen-*-*.jsonl under {args.screens}")

    out: dict[str, Any] = {
        "_doc": "Anatomy of the generated proofs: what verifies, how it fails, and in what pattern. "
                "NOT A GATED MEASUREMENT.",
        "measured_at": args.measured_at, "host": args.host,
        "screens": str(args.screens), "verdicts": [str(p) for p in args.verdicts],
        "ambient": {"source": str(args.ambient),
                    "best_of_battery": amb.get("best_of_battery"),
                    "by_aesop": amb.get("per_tactic", {}).get("by aesop"),
                    "n_reachable": len(reachable)},
        "variants": {},
    }
    for p in screens:
        row = analyse(p, verdicts, tax, reachable)
        out["variants"][row["variant"]] = row
        s, a = row["sophistication"], row["ambient_crosstab"]
        print(f"{row['variant']}: {row['n_verified']}/{row['n_candidates']} verified over "
              f"{row['n_solved']}/{row['n_targets']} targets")
        print(f"  median len {s['len_chars']['median']} vs gold {s['len_chars_gold']['median']} · "
              f"tactics {s['n_tactics']['median']} · one-tactic {s['one_tactic_frac']} · "
              f"term {s['term_proof_frac']}")
        print(f"  distinct tactic heads {s['distinct_tactic_heads']} · "
              f"pointer-emitting {s['pointer']['with_n_ptr_gt_0_frac']} · "
              f"cites-base {s['pointer']['cites_base_frac']}")
        print(f"  ambient: {a['solved_reachable']}/{a['n_reachable_targets']} reachable, "
              f"{a['solved_hard']} hard · rate reach {a['success_rate_on_reachable']} "
              f"hard {a['success_rate_on_hard']}")
        print(f"  errors: {row['errors']['families']}")
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(out, indent=2, sort_keys=True, ensure_ascii=False)
                                  + "\n", encoding="utf-8")
        print(f"-> {args.out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
