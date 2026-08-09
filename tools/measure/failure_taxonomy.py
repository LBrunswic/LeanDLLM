"""Stage 0 of the sampler campaign: what the SCMD arm's failures ARE, against the AR arm's.

NOT A GATED MEASUREMENT. It produces no `measurements.json`, satisfies no `required_measurement`,
reads only committed candidate dumps, and spawns no REPL and no GPU. Its output is a fixture and a
promotion decision, both defined in `plan/P8-gate/sampler-screen.md` BEFORE this file existed.

WHAT IT IS FOR
──────────────
`doc/r4-pilot-comparison.md` §3 records that **308 of the SCMD arm's 452 parse failures have no
splice and no filed cause**, and calls that the larger term. A mitigation campaign that cannot say
what those 308 are is a campaign guessing at which lever to pull. This classifies them.

THE DECISION LIST IS ORDERED AND THE ORDER IS PRE-REGISTERED
────────────────────────────────────────────────────────────
Buckets are mutually exclusive and each candidate lands in the FIRST that matches. That ordering is
part of the pre-registration rather than an implementation detail: re-ordering mutually exclusive
buckets re-allocates mass between them, so a taxonomy whose order can move after the counts exist is
a taxonomy that can be tuned to support whichever family someone wants to build.

THE AR COLUMN IS THE ONE THAT CAN END THE CAMPAIGN
──────────────────────────────────────────────────
Every bucket is reported with the AR arm's rate beside it. A bucket where the two arms are within a
factor of two is model-or-corpus mass that NO sampler change can address — the SCMD arm is not
failing there for a decoding reason. If the addressable mass turns out to be small, the correct
output of this campaign is "the decoder is not the largest term after all", and that has to be
reportable rather than merely survivable.

TWO HONEST LIMITS, BOTH DISCLOSED IN THE OUTPUT RATHER THAN WORKED AROUND
────────────────────────────────────────────────────────────────────────
1. **P4 loses its positional half.** The pre-registration defines truncation-shaped as "the first
   Lean error is at or beyond the last live token's column AND matches `unexpected end of input` or
   an `expected …` at EOF". The committed dumps carry no line or column at all — `lean_verifier`
   runs `localise=False`, so `grep -c 'line [0-9]'` over 1,084 error strings returns 0 — so only the
   string half is computable. The bucket is applied on the string test and `limits` says so.
2. **The interior-pad split is not available here.** Separating a DRAWN `<pad>` at a content-argmax
   position from the fallback's own pads needs `argmax_was_pad`, which the sampler only began
   recording on 2026-08-09. These dumps predate it. P1 is therefore the UNION, exactly as
   GAP-M3-005's ledger says, and Stage 1 is where it comes apart.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

#: The ordered, mutually exclusive decision list. Keep in step with
#: `tests/fixtures/sampler_screen_prereg.json`; `test_measure_failure_taxonomy.py` checks it.
BUCKETS: Final[tuple[tuple[str, str], ...]] = (
    ("P0", "render-error"),
    ("P1", "splice"),
    ("P2", "empty-or-degenerate"),
    ("P3", "unbalanced-delimiters"),
    ("P4", "truncation-shaped"),
    ("P5", "run-on-or-repetition"),
    ("P6", "token-boundary-garbage"),
    ("P7", "malformed-pointer-render"),
    ("P8", "residual"),
)

#: `plan/P8-gate/sampler-screen.md` §2.1's P5 parameters, pre-registered before the counts existed.
P5_LEN_RATIO: Final[float] = 3.0
P5_NGRAM_N: Final[int] = 4
P5_NGRAM_REPEATS: Final[int] = 3

#: Balanced pairs. `⟨⟩` is anonymous-constructor notation and `⟦⟧` is quotient/interval notation;
#: both are ordinary in mathlib proofs and both are things a diffusion decoder can open and not
#: close, which is the whole hypothesis P3 exists to test.
PAIRS: Final[dict[str, str]] = {"(": ")", "[": "]", "{": "}", "⟨": "⟩", "⟦": "⟧"}
CLOSERS: Final[dict[str, str]] = {v: k for k, v in PAIRS.items()}

#: Characters that may sit next to a name without the name being "glued" into a longer identifier.
#: Lean identifiers admit `'`, `_`, `!`, `?` and `.`, so a `Nat.foo` abutting `bar` really is one
#: token to the parser even though a human reads two.
_IDENT = re.compile(r"[A-Za-z0-9_.'!?]")

#: The three parse-failure definitions `doc/r4-pilot-comparison.md` §2 records. None is chosen here:
#: the stop rule is evaluated under all three, because picking the one that flatters the result is
#: the move WR-20 refuses, applied to an analysis choice rather than to a threshold.
_PARSE_BROAD = re.compile(r"unexpected|expected|unknown tactic|syntax", re.I)
_PARSE_STRICT = re.compile(r"^unexpected ", re.I)


def _strip_lean(src: str) -> str:
    """Blank out string literals and comments so a delimiter scan does not count their contents."""
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c == "-" and src.startswith("--", i):
            j = src.find("\n", i)
            i = n if j < 0 else j
            continue
        if c == "/" and src.startswith("/-", i):
            j = src.find("-/", i + 2)
            i = n if j < 0 else j + 2
            continue
        if c == '"':
            i += 1
            while i < n and src[i] != '"':
                i += 2 if src[i] == "\\" else 1
            i += 1
            continue
        out.append(c)
        i += 1
    return "".join(out)


def unbalanced(src: str) -> bool:
    """True when the delimiters do not close. Also true for an unterminated string or block comment.

    A closer with no opener counts too: `_strip_lean` has already removed the contexts where a bare
    bracket is legitimate, so what is left is the parser's own view of the text.
    """
    if src.count('"') % 2:
        return True
    if src.count("/-") != src.count("-/"):
        return True
    stack: list[str] = []
    for ch in _strip_lean(src):
        if ch in PAIRS:
            stack.append(ch)
        elif ch in CLOSERS:
            if not stack or stack.pop() != CLOSERS[ch]:
                return True
    return bool(stack)


def repetitive(src: str, gold: str) -> bool:
    """Run-on or repeating. Either much longer than gold, or an n-gram repeated `P5_NGRAM_REPEATS`.

    Length alone is not enough — a long proof may simply be a long proof — and repetition alone is
    not enough either, since `simp [a, b]; simp [c, d]` legitimately repeats. Together they are the
    signature R8 describes: a decoder that has lost the end of the sequence and keeps going.
    """
    if gold and len(src) > P5_LEN_RATIO * len(gold):
        return True
    toks = src.split()
    if len(toks) < P5_NGRAM_N * P5_NGRAM_REPEATS:
        return False
    grams = Counter(tuple(toks[i:i + P5_NGRAM_N]) for i in range(len(toks) - P5_NGRAM_N + 1))
    return any(v >= P5_NGRAM_REPEATS for v in grams.values())


def _glued(name: str, src: str) -> bool:
    """Every occurrence of `name` in `src` is fused to an identifier character on one side.

    A pointer that renders `Nat.succ` into `hNat.succx` is a MALFORMED RENDER, not a wrong premise:
    the model selected a real slot and the text around it destroyed the reference. That distinction
    matters because the two have opposite remedies — one is a rendering bug and the other is R2.
    """
    if not name:
        return False
    hits = [m.start() for m in re.finditer(re.escape(name), src)]
    if not hits:
        return False
    for s in hits:
        before = src[s - 1] if s else ""
        after = src[s + len(name)] if s + len(name) < len(src) else ""
        if not (_IDENT.match(before) if before else False) and \
           not (_IDENT.match(after) if after else False):
            return False                      # at least one clean occurrence
    return True


def classify(row: dict[str, Any]) -> str:
    """The pre-registered decision list, in order. First match wins."""
    src = str(row.get("source") or "")
    errs = [str(e) for e in (row.get("errors") or ())]
    joined = " ".join(errs)

    if row.get("render_error"):
        return "P0"
    if row.get("live_after_first_pad"):
        return "P1"
    if not src.strip() or not re.search(r"[A-Za-z0-9]", src):
        return "P2"
    if unbalanced(src):
        return "P3"
    # P4 loses its positional half — see the module docstring's `limits`. The string test alone.
    if re.search(r"unexpected end of input", joined, re.I):
        return "P4"
    if repetitive(src, str(row.get("gold_proof") or "")):
        return "P5"
    cited = [str(n) for n in (row.get("cites_base") or ())]
    glued = [n for n in cited if _glued(n, src)]
    if re.search(r"unexpected token", joined, re.I) and glued:
        return "P6"
    if int(row.get("n_ptr") or 0) > 0 and glued:
        return "P7"
    return "P8"


def _load(path: Path) -> list[dict[str, Any]]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def _quintile(rows: list[dict[str, Any]]) -> dict[str, int]:
    """Gold-proof length quintile boundaries, computed over the SCMD arm and shared by both.

    Shared deliberately: two arms cut at their own quantiles would be stratified by two different
    length scales, and the cross-tab would compare different populations while looking like one.
    """
    lens = sorted(len(str(r.get("gold_proof") or "")) for r in rows)
    if not lens:
        return {}
    return {f"q{i}": lens[min(len(lens) - 1, (len(lens) * i) // 5)] for i in range(1, 5)}


def _qbucket(n: int, cuts: dict[str, int]) -> str:
    for i in range(1, 5):
        if n <= cuts.get(f"q{i}", 0):
            return f"Q{i}"
    return "Q5"


def summarise(rows: list[dict[str, Any]], cuts: dict[str, int]) -> dict[str, Any]:
    tally = Counter(classify(r) for r in rows)
    by_stratum: dict[str, Counter] = {"has_gold": Counter(), "zero_gold": Counter()}
    by_q: dict[str, Counter] = {f"Q{i}": Counter() for i in range(1, 6)}
    verified_in: Counter = Counter()
    for r in rows:
        b = classify(r)
        by_stratum["has_gold" if int(r.get("n_gold") or 0) > 0 else "zero_gold"][b] += 1
        by_q[_qbucket(len(str(r.get("gold_proof") or "")), cuts)][b] += 1
        if r.get("verified"):
            verified_in[b] += 1
    # THE STOP RULE'S DENOMINATOR AND ITS NUMERATOR MUST DESCRIBE THE SAME POPULATION. `[S16]`'s
    # rule reads "P8 exceeds 50% of the SCMD arm's PARSE FAILURES", so the numerator is
    # |P8 ∩ parse-failures| and not |P8|. Computing |P8| over ALL candidates against a parse-failure
    # denominator produced 276/260 = 1.06 on the first run — a fraction above 1, which is what
    # caught it. Every bucket is intersected here so the same table answers "of the failures this
    # definition counts, where did they land".
    defs = {"broad_any": lambda es: any(_PARSE_BROAD.search(str(e)) for e in es),
            "strict_any": lambda es: any(_PARSE_STRICT.search(str(e)) for e in es),
            "strict_first": lambda es: bool(es) and bool(_PARSE_STRICT.search(str(es[0])))}
    parse: dict[str, int] = {}
    parse_buckets: dict[str, dict[str, int]] = {}
    for name, pred in defs.items():
        hit = [r for r in rows if pred(list(r.get("errors") or ()))]
        parse[name] = len(hit)
        c = Counter(classify(r) for r in hit)
        parse_buckets[name] = {b: c.get(b, 0) for b, _ in BUCKETS}
    return {
        "n_candidates": len(rows),
        "n_verified": sum(1 for r in rows if r.get("verified")),
        "buckets": {b: tally.get(b, 0) for b, _ in BUCKETS},
        "verified_by_bucket": {b: verified_in.get(b, 0) for b, _ in BUCKETS},
        "by_stratum": {k: {b: v.get(b, 0) for b, _ in BUCKETS} for k, v in by_stratum.items()},
        "by_gold_len_quintile": {k: {b: v.get(b, 0) for b, _ in BUCKETS} for k, v in by_q.items()},
        "parse_failures": parse,
        "buckets_within_parse_failures": parse_buckets,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--scmd", required=True, help="SCMD arm's candidate dump (.jsonl)")
    ap.add_argument("--ar", required=True, help="AR arm's candidate dump (.jsonl)")
    ap.add_argument("--prereg", default="tests/fixtures/sampler_screen_prereg.json")
    ap.add_argument("--out", required=True)
    ap.add_argument("--measured-at", required=True,
                    help="ISO-8601 UTC stamp. REQUIRED and not defaulted to `now`: the fixture has "
                         "to be dated by whoever ran it, and a tool that stamps itself makes the "
                         "pre-registration's ordering check circular.")
    ap.add_argument("--host", default="", help="the host that produced the inputs")
    args = ap.parse_args()

    scmd, ar = _load(Path(args.scmd)), _load(Path(args.ar))
    prereg = json.loads(Path(args.prereg).read_text(encoding="utf-8"))
    cuts = _quintile(scmd)
    s, a = summarise(scmd, cuts), summarise(ar, cuts)

    # The promotion rule, EVALUATED rather than described, and BOTH statistics reported.
    #
    # Amended 2026-08-09 (`plan/P8-gate/sampler-screen.md` §3.1): a family promotes iff AT LEAST ONE
    # bucket it addresses clears both thresholds. The union ratio — the original rule — is computed
    # beside it and carried in the output, so the amended verdict can never be quoted without the
    # one it replaced. Neither threshold moved.
    rule = prereg["stage0_promotion"]
    floor, bar = rule["min_scmd_draws"], rule["min_scmd_to_ar_ratio"]

    def _ratio(mine: int, theirs: int) -> float | None:
        if theirs:
            return round(mine / theirs, 4)
        return None if mine else 0.0          # None reads as "no AR mass at all", not as infinity

    families: dict[str, Any] = {}
    for fam, spec in prereg["families"].items():
        if "P8" in spec["buckets"]:
            raise SystemExit(
                f"family {fam} claims P8. P8 is 'none of the above' and names no mechanism, so a "
                "family cannot address it and claiming it makes the family's ratio a function of "
                "the residual's composition. See `plan/P8-gate/sampler-screen.md` §3.1.")
        per_bucket = {}
        for b in spec["buckets"]:
            mine_b, theirs_b = s["buckets"][b], a["buckets"][b]
            r = _ratio(mine_b, theirs_b)
            per_bucket[b] = {
                "scmd": mine_b, "ar": theirs_b, "ratio": r,
                "clears": bool(mine_b >= floor and (theirs_b == 0 or (r or 0.0) >= bar)),
            }
        mine = sum(s["buckets"][b] for b in spec["buckets"])
        theirs = sum(a["buckets"][b] for b in spec["buckets"])
        union_ratio = _ratio(mine, theirs)
        families[fam] = {
            "name": spec["name"], "buckets": spec["buckets"],
            "scmd_draws": mine, "ar_draws": theirs,
            "per_bucket": per_bucket,
            "clearing_buckets": sorted(b for b, v in per_bucket.items() if v["clears"]),
            #: THE AMENDED STATISTIC.
            "promotes": any(v["clears"] for v in per_bucket.values()),
            #: THE ORIGINAL ONE, kept so the amended verdict cannot be read on its own.
            "union_ratio": union_ratio,
            "promotes_under_original_union_rule": bool(
                mine >= floor and (theirs == 0 or (union_ratio or 0.0) >= bar)),
        }

    # STOP RULE 3, under all three parse-failure definitions rather than under a chosen one, and
    # with the numerator RESTRICTED to the same population as the denominator.
    stop3 = {}
    for k, v in s["parse_failures"].items():
        p8 = s["buckets_within_parse_failures"][k]["P8"]
        stop3[k] = {"parse_failures": v, "p8_within": p8,
                    "p8_frac": round(p8 / v, 4) if v else None,
                    "taxonomy_failed": bool(v and p8 / v > 0.5)}

    payload = {
        "_doc": "Stage 0 of the sampler-mitigation campaign. NOT A GATED MEASUREMENT.",
        "protocol": prereg["doc"],
        "prereg_declared_at": prereg["declared_at"],
        # `test_sampler_screen_preregistration.py` requires every campaign fixture to date itself,
        # so that the protocol can be SHOWN to precede the result rather than asserted to.
        "measured_at": args.measured_at,
        "host": args.host,
        "inputs": {"scmd": str(args.scmd), "ar": str(args.ar)},
        "bucket_order": [b for b, _ in BUCKETS],
        "bucket_names": dict(BUCKETS),
        "gold_len_quintile_cuts": cuts,
        "scmd": s, "ar": a,
        "bucket_ratio_scmd_over_ar": {
            b: (round(s["buckets"][b] / a["buckets"][b], 4) if a["buckets"][b]
                else (None if s["buckets"][b] else 0.0)) for b, _ in BUCKETS},
        "families": families,
        "stop_rule_3": stop3,
        "limits": [
            "P4 loses its positional half: the dumps carry no line or column (`localise=False`), so "
            "only the `unexpected end of input` string test is computable. Disclosed rather than "
            "silently weakened.",
            "P1 is the UNION of GAP-M3-005's two producers. Splitting a DRAWN <pad> at a "
            "content-argmax position from the fallback's own pads needs `argmax_was_pad`, which the "
            "sampler began recording on 2026-08-09; these dumps predate it. Stage 1 splits it.",
            "P6 and P7 use a `_glued` heuristic (every occurrence of a cited BASE name is fused to "
            "an identifier character), not a parser. It can only see names the render kept.",
        ],
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n",
                              encoding="utf-8")

    w = sys.stderr
    print(f"{'bucket':28s} {'SCMD':>6s} {'AR':>6s} {'ratio':>7s}", file=w)
    for b, name in BUCKETS:
        r = payload["bucket_ratio_scmd_over_ar"][b]
        print(f"{b} {name:25s} {s['buckets'][b]:6d} {a['buckets'][b]:6d} "
              f"{'-' if r is None else f'{r:7.2f}'}", file=w)
    print(f"\nparse failures SCMD {s['parse_failures']} / AR {a['parse_failures']}", file=w)
    for fam, f in families.items():
        orig = "promotes" if f["promotes_under_original_union_rule"] else "held"
        print(f"family {fam} ({f['name']:16s}) scmd {f['scmd_draws']:4d} ar {f['ar_draws']:4d} "
              f"union {f['union_ratio']} clearing {f['clearing_buckets'] or '-'} -> "
              f"{'PROMOTES' if f['promotes'] else 'held':8s} (original union rule: {orig})", file=w)
    for k, v in stop3.items():
        print(f"STOP RULE 3 [{k}]: P8-within {v['p8_within']}/{v['parse_failures']} = "
              f"{v['p8_frac']} -> {'TAXONOMY FAILED' if v['taxonomy_failed'] else 'ok'}", file=w)
    print(f"-> {args.out}", file=w)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
