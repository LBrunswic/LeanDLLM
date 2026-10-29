"""X-064 M0: is the syntax failure linearisation, or one-step commitment? -- the final per-seed table.

REPORT-ONLY. No gate reads this file, and it moves no `[m]` figure.

For each seed (1 = node1's card, 2 = ws-rtx4090's card; the [S43f] `none` epoch-100 draws of that seed were drawn on
the same card, so every comparison is within card, GAP-M7-008) and each sampler setting:

* ``off``          -- the [S43f] campaign draws themselves (default ConfidenceSampler, steps 32, n = 160/target);
* ``seqprefix``    -- ``--seq-prefix-frac 0.5``                                       (200 targets x 32);
* ``seq``          -- ``--steps 512 --max-take-per-step 1``: one token committed per step (200 x 32);
* ``l1seq``        -- ``--syntax l1`` + the ``seq`` schedule                          (200 x 32);
* ``l1``           -- ``--syntax l1`` at the default schedule                         (1,000 x 64).

it reports the per-draw failure mix (decode error / Lean parse error / other rejection / accepted / never verified),
the syntax-error rate (decode + parse) and its paired per-target change against ``off`` on the SAME targets, and
verified pass@k (Codex's unbiased estimator; k < n: 1/8/16, and 32 for l1) paired per target against ``off``, with a
percentile bootstrap over targets (10,000 resamples, seed 20261004, 95%). Decode errors and never-verified draws are
failures, exactly as ``scmd.eval.v5e_score.join`` counts them; a parse error is a rejection whose reason matches
``PARSE`` (a Lean parser message at the head of the reason). ``/data/scmd/pm/x064_passk.py``'s looser regex also
counts elaboration errors containing "expected"; its rate is reported as ``parse_error_rate_legacy_regex``.
pass@k does not depend on the classification, and re-derives passk_variants.json's seed-1 figures exactly.

``off`` uses all 160 draws per target (the lower-variance unbiased estimate); the mix of ``off`` restricted to the
same draw indices (draw < n, which ARE the default sampler's draws at that n) is reported beside it as a check.

Usage: python tools/measure/x064_m0.py [--out /data/scmd/data/x064/m0.json]
       python tools/measure/x064_m0.py classify --draws <job>... --verdicts <verdicts.jsonl>... [--out <jsonl>]
         (every draw's class, flat or code-tree: `classify_any`)
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from math import comb
from pathlib import Path

import numpy as np

D = Path("/data/scmd/data/x064_draws")
S43F = Path("/home/maxbrain/ssd-scmd/data/s43f_v1")  # SSD read copy, byte-identical to /data/scmd/data/s43f_v1
SEED, RESAMPLES, CI = 20261004, 10000, 0.95
# A Lean PARSER error: the verifier's reason is the first error message, and a parser error reads
# "unexpected token/identifier/end of input ...; expected ...", "unknown tactic" or "expected ...".
PARSE = re.compile(r"^elab_error: (?:unexpected |unknown tactic|expected )")
# The regex /data/scmd/pm/x064_passk.py uses. It also matches ELABORATION errors that merely contain the word
# "expected" ("... but is expected to have type", "Function expected at", "`obtain` requires either an expected
# type"), so it over-counts parse errors; its rate is reported beside the strict one for reconciliation only.
PARSE_LEGACY = re.compile(r"unexpected token|expected |unexpected end|unknown tactic")
SETTINGS = {  # name -> draw-directory name under D
    "seqprefix": "m0-seqprefix",
    "seq": "m0-seq",
    "l1seq": "m0-l1seq",
    "l1": "l1",
}
ACCEPTED = "accepted"
CLASSES = ("decode_error", "parse_error", "other_rejection", "accepted", "unverified")


def pass_at_k(n: int, c: int, k: int) -> float:
    """Codex's unbiased estimator 1 - C(n-c, k) / C(n, k); requires n > k (as `scmd.eval.passk` does)."""
    if not (0 <= c <= n) or k < 1 or n <= k:
        raise ValueError(f"pass@{k} undefined at n={n}, c={c}")
    if n - c < k:
        return 1.0
    return 1.0 - comb(n - c, k) / comb(n, k)


def bootstrap_ci(values, *, resamples=RESAMPLES, seed=SEED, ci=CI):
    """Percentile interval of the mean under resampling targets with replacement (= `v5e_score.bootstrap_ci`)."""
    v = np.asarray(values, dtype=np.float64)
    rng = np.random.default_rng(int(seed))
    idx = rng.integers(0, v.size, size=(int(resamples), v.size))
    lo, hi = np.quantile(v[idx].mean(axis=1), [(1.0 - ci) / 2.0, (1.0 + ci) / 2.0])
    return [round(float(lo), 6), round(float(hi), 6)]


def load_jsonl(p: Path):
    with open(p, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def classify(draw: dict, ver: dict) -> str:
    if draw.get("decode_error") is not None or draw.get("text") is None:
        return "decode_error"
    r = ver.get((draw["target"], draw["proof_sha"]))
    if r is None:
        return "unverified"
    if r["verdict"] == ACCEPTED:
        return "accepted"
    return "parse_error" if PARSE.search(r.get("reason") or "") else "other_rejection"


# ── the code-tree draws (`scmd.eval.v5e_draw.tree_record`, code-tree training) ─────────────────
# A tree draw is a record with a `tree_status` (`scmd.model.tree_sample.STATUSES`) whose text, when it
# has one, is Lean's print of the rendered tree (`scmd.lean.tree_print`, D20). Its failure before the
# kernel is one of five TREE classes, each a refinement of what `classify` calls `decode_error` (the
# record carries `decode_error`, so `classify` and `v5e_score.join` count it as one either way):
#   tree_unfinished   `step_cap`: the sampler hit max_steps with holes open (a FAILED draw);
#   tree_bug          `illegal` / `canvas_overflow`: states the legality and budget masks make
#                     unreachable — any count above 0 is a sampler bug, never a model failure;
#   tree_render_error the Python renderer refused an `ok` tree (`render_error:…`);
#   tree_print_failed Lean's `tree_print` could not print it (`tree_print_failed:<status>`);
#   tree_unprinted    an `ok` tree that never went through render -> tree_print (a pipeline gap).
# A printed tree then takes X-064's classes, exactly as a flat text does.
TREE_CLASSES = ("tree_unfinished", "tree_bug", "tree_render_error", "tree_print_failed", "tree_unprinted")
TREE_BUG_STATUSES = ("illegal", "canvas_overflow")


def classify_tree(draw: dict, ver: dict) -> str:
    """A tree draw's class: one of `TREE_CLASSES`, or `classify`'s for a printed tree."""
    st = draw.get("tree_status")
    if st in TREE_BUG_STATUSES:
        return "tree_bug"
    if st is not None and st != "ok":
        return "tree_unfinished"
    err = str(draw.get("decode_error") or "")
    if err.startswith("tree_print_failed:"):
        return "tree_print_failed"
    if err.startswith("render_error"):
        return "tree_render_error"
    if st == "ok" and draw.get("text") is None and not err:
        return "tree_unprinted"     # an `ok` tree that never went through render -> tree_print
    return classify(draw, ver)


def classify_any(draw: dict, ver: dict) -> str:
    """`classify_tree` for a tree record (it has `tree_status`), `classify` for a flat one."""
    return classify_tree(draw, ver) if "tree_status" in draw else classify(draw, ver)


def classify_main(argv) -> int:
    """`x064_m0.py classify --draws <job dir or draws.jsonl>... --verdicts <verdicts.jsonl>... [--out]`:
    every draw's class (`classify_any`) and the mix per draw file."""
    ap = argparse.ArgumentParser(prog="x064_m0.py classify")
    ap.add_argument("--draws", nargs="+", required=True)
    ap.add_argument("--verdicts", nargs="*", default=[])
    ap.add_argument("--out", default="", help="per-draw classes, JSONL (default: stdout summary only)")
    a = ap.parse_args(argv)
    ver = {}
    for vf in a.verdicts:
        ver.update({(r["target"], r["proof_sha"]): r for r in load_jsonl(Path(vf))})
    summary, rows = {}, []
    for d in a.draws:
        p = Path(d) / "draws.jsonl" if Path(d).is_dir() else Path(d)
        draws = load_jsonl(p)
        cls = [classify_any(x, ver) for x in draws]
        rows += [{"draws": str(p), "target": x["target"], "draw": x["draw"], "class": c}
                 for x, c in zip(draws, cls)]
        summary[str(p)] = {"n_draws": len(draws), "classes": dict(collections.Counter(cls))}
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows), encoding="utf-8")
    print(json.dumps(summary, indent=1, sort_keys=True))
    return 0


def per_target(draws, ver, targets=None, nmax=None):
    """target -> list of classes in draw order (a repeated draw index raises: two jobs were concatenated)."""
    by = collections.defaultdict(dict)
    for d in draws:
        t = d["target"]
        if targets is not None and t not in targets:
            continue
        i = int(d["draw"])
        if nmax is not None and i >= nmax:
            continue
        if i in by[t]:
            raise ValueError(f"target {t!r}: draw index {i} repeats")
        by[t][i] = classify(d, ver)
    return {t: [v[i] for i in sorted(v)] for t, v in by.items()}


TACTIC_AS_TERM = re.compile(r"^elab_error: Unknown identifier `(?:rw|rwa|apply|exact|simp|simpa|refine|intro|intros|"
                            r"obtain|rcases|cases|induction|constructor|use|aesop|linarith|omega|norm_num|ring|"
                            r"field_simp|positivity|ext|funext|congr|calc|have|show|by_contra|exists|left|right)`")


def tactic_as_term_rate(draws, ver, names) -> float:
    """Report-only sub-class of `other_rejection`: a tactic keyword elaborated as a term identifier (a syntactic
    position error the parser accepts). Not included in syntax_error_rate."""
    names = set(names)
    n = k = 0
    for d in draws:
        if d["target"] not in names:
            continue
        n += 1
        if d.get("decode_error") is None and d.get("text") is not None:
            r = ver.get((d["target"], d["proof_sha"]))
            k += bool(r and r["verdict"] != ACCEPTED and TACTIC_AS_TERM.search(r.get("reason") or ""))
    return round(k / n, 6)


def legacy_parse_rate(draws, ver, names) -> float:
    names = set(names)
    n = k = 0
    for d in draws:
        if d["target"] not in names:
            continue
        n += 1
        if d.get("decode_error") is None and d.get("text") is not None:
            r = ver.get((d["target"], d["proof_sha"]))
            k += bool(r and r["verdict"] != ACCEPTED and PARSE_LEGACY.search(r.get("reason") or ""))
    return round(k / n, 6)


def mix(pt: dict, names) -> dict:
    c = collections.Counter(x for t in names for x in pt[t])
    n = sum(c.values())
    out = {"n_draws": n, **{f"{k}_rate": round(c[k] / n, 6) for k in CLASSES}}
    out["syntax_error_rate"] = round((c["decode_error"] + c["parse_error"]) / n, 6)
    return out


def top_reasons(draws, ver, names, nmax=None, top=10) -> dict:
    """The most common rejection reasons among draws classified parse_error, digits normalised, first 70 chars."""
    names = set(names)
    c = collections.Counter()
    for d in draws:
        if d["target"] not in names or (nmax is not None and int(d["draw"]) >= nmax):
            continue
        if classify(d, ver) == "parse_error":
            r = ver[(d["target"], d["proof_sha"])].get("reason") or ""
            c[re.sub(r"\d+", "N", r.replace("\n", " "))[:70]] += 1
    return dict(c.most_common(top))


def rate(xs, cls) -> float:
    return sum(1 for x in xs if x in cls) / len(xs)


def compare(var: dict, off: dict, names, ks) -> dict:
    res = {"n_targets": len(names)}
    syn = ("decode_error", "parse_error")
    for label, cls in (("syntax_error", syn), ("decode_error", ("decode_error",)), ("parse_error", ("parse_error",))):
        dv = [rate(var[t], cls) for t in names]
        do = [rate(off[t], cls) for t in names]
        diff = [a - b for a, b in zip(dv, do)]
        mv, mo = float(np.mean(dv)), float(np.mean(do))
        res[f"{label}_rate"] = {"variant": round(mv, 6), "off": round(mo, 6), "diff": round(mv - mo, 6),
                                "ci95": bootstrap_ci(diff),
                                "relative_reduction": round(1 - mv / mo, 6) if mo else None}
    for k in ks:
        pv = [pass_at_k(len(var[t]), var[t].count(ACCEPTED), k) for t in names]
        po = [pass_at_k(len(off[t]), off[t].count(ACCEPTED), k) for t in names]
        diff = [a - b for a, b in zip(pv, po)]
        res[f"pass@{k}"] = {"variant": round(float(np.mean(pv)), 6), "off": round(float(np.mean(po)), 6),
                            "diff": round(float(np.mean(diff)), 6), "ci95": bootstrap_ci(diff)}
    cv = {t: var[t].count(ACCEPTED) for t in names}
    co = {t: off[t].count(ACCEPTED) for t in names}
    res["n_solved_variant"] = sum(1 for t in names if cv[t])
    res["n_solved_off"] = sum(1 for t in names if co[t])
    res["solved_variant_never_off"] = sorted(t for t in names if cv[t] and not co[t])
    res["solved_off_never_variant"] = sorted(t for t in names if co[t] and not cv[t])
    return res


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "classify":
        return classify_main(argv[1:])
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default="/data/scmd/data/x064/m0.json")
    ap.add_argument("--seeds", default="1,2")
    a = ap.parse_args(argv)
    floor = {r["target"]: bool(r["floor"]) for r in load_jsonl(S43F / "score-headline/per_target.jsonl")}
    out = {"note": __doc__.split("\n\n")[0] + " REPORT-ONLY.",
           "protocol": {"bootstrap": {"resamples": RESAMPLES, "seed": SEED, "ci": CI, "unit": "target, paired"},
                        "parse_regex": PARSE.pattern, "estimator": "Codex unbiased pass@k, n > k",
                        "off": "[S43f] none seed<S> epoch100, all 160 draws/target, same card as the variant"},
           "seeds": {}, "missing": []}
    for s in [int(x) for x in a.seeds.split(",")]:
        od = S43F / f"draws/none/seed{s}/epoch100/draws.jsonl"
        ov = S43F / f"verdicts/none/seed{s}/epoch100.jsonl"
        off_draws = load_jsonl(od)
        off_ver = {(r["target"], r["proof_sha"]): r for r in load_jsonl(ov)}
        off = per_target(off_draws, off_ver)
        off_ident = json.loads((od.parent / "manifest.json").read_text()).get("draw_identity")
        seed_out = {"off": {"draws": str(od), "verdicts": str(ov), "draw_identity": off_ident,
                            "n_targets": len(off), "mix_all_targets": mix(off, sorted(off))},
                    "settings": {}}
        for name, dname in SETTINGS.items():
            dd, vf = D / dname / f"seed{s}", D / dname / "verdicts" / f"seed{s}.jsonl"
            mf = dd / "manifest.json"
            if not (mf.exists() and (dd / "draws.jsonl").exists() and vf.exists()):
                out["missing"].append(f"{name}.seed{s}: " + ", ".join(
                    w for w, p in (("manifest", mf), ("draws", dd / "draws.jsonl"), ("verdicts", vf)) if not p.exists()))
                continue
            man = json.loads(mf.read_text())
            n = int(man["draw"]["n"])
            draws = load_jsonl(dd / "draws.jsonl")
            if len(draws) != int(man["n_targets"]) * n:
                out["missing"].append(f"{name}.seed{s}: draws incomplete ({len(draws)} lines)")
                continue
            ver = {(r["target"], r["proof_sha"]): r for r in load_jsonl(vf)}
            var = per_target(draws, ver)
            names = sorted(t for t, v in var.items() if len(v) == n and t in off)
            if len(names) != len(var):
                raise ValueError(f"{name}.seed{s}: {len(var) - len(names)} targets incomplete or not in off")
            n_unver = sum(x.count("unverified") for x in var.values())
            off_same_n = per_target(off_draws, off_ver, set(names), n)
            ks = [k for k in (1, 8, 16, 32) if k < n]
            comp = [t for t in names if floor.get(t) is False]
            seed_out["settings"][name] = {
                "draws": str(dd), "verdicts": str(vf), "draw_identity": man.get("draw_identity"),
                "sampler": man.get("sampler"), "syntax": man.get("syntax", (man.get("draw") or {}).get("syntax")),
                "n_targets": len(names), "n_per_target": n, "n_unverified_draws": n_unver,
                "mix_variant": mix(var, names), "mix_off_same_targets": mix(off, names),
                "mix_off_same_targets_draw_lt_n": mix(off_same_n, names),
                "parse_error_rate_legacy_regex": {"variant": legacy_parse_rate(draws, ver, names),
                                                  "off": legacy_parse_rate(off_draws, off_ver, names)},
                "tactic_as_term_rate": {"variant": tactic_as_term_rate(draws, ver, names),
                                        "off": tactic_as_term_rate(off_draws, off_ver, names)},
                "parse_reasons_top_variant": top_reasons(draws, ver, names),
                "parse_reasons_top_off": top_reasons(off_draws, off_ver, names),
                "all": compare(var, off, names, ks),
                "complement": compare(var, off, comp, ks),
            }
            if man.get("draw_identity") != off_ident:
                seed_out["settings"][name]["WARNING"] = "draw_identity differs from off: not within card"
        out["seeds"][str(s)] = seed_out
    # seed-averaged paired difference, where both seeds have the setting (per target: mean over seeds of the diff)
    both = {}
    for name in SETTINGS:
        if all(name in out["seeds"].get(str(s), {}).get("settings", {}) for s in (1, 2)):
            both[name] = {}
            for key in ("syntax_error_rate", "pass@1", "pass@8", "pass@16", "pass@32"):
                e1 = out["seeds"]["1"]["settings"][name]["all"].get(key)
                e2 = out["seeds"]["2"]["settings"][name]["all"].get(key)
                if e1 and e2:
                    both[name][key] = {f: round((e1[f] + e2[f]) / 2, 6) for f in ("variant", "off", "diff")}
    out["seed_mean"] = both
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    print_table(out)
    print(f"-> {a.out}", file=sys.stderr)
    return 0


def print_table(out: dict) -> None:
    for s, so in out["seeds"].items():
        print(f"\nseed {s}  (off: {so['off']['draw_identity']})")
        print(f"{'setting':10s} {'T':>5s} {'n':>4s} {'decode':>7s} {'parse':>7s} {'other':>7s} {'acc':>7s} "
              f"{'syn(off)':>16s} {'dSyn [95%]':>26s}  pass@k variant/off diff [95%]")
        seen = set()
        for name, e in so["settings"].items():  # one `off` row per target population
            mo = e["mix_off_same_targets"]
            if e["n_targets"] in seen:
                continue
            seen.add(e["n_targets"])
            pk = "  ".join(f"@{k[5:]} {v['off']:.4f}" for k, v in e["all"].items() if k.startswith("pass@"))
            print(f"{'off':10s} {e['n_targets']:5d} {160:4d} {mo['decode_error_rate']:7.4f} {mo['parse_error_rate']:7.4f} "
                  f"{mo['other_rejection_rate']:7.4f} {mo['accepted_rate']:7.4f} {mo['syntax_error_rate']:.4f}"
                  f"{'':34s}{pk}")
        for name, e in so["settings"].items():
            m, mo, al = e["mix_variant"], e["mix_off_same_targets"], e["all"]
            sy = al["syntax_error_rate"]
            pk = "  ".join(f"@{k[5:]} {v['variant']:.4f}/{v['off']:.4f} {v['diff']:+.4f} [{v['ci95'][0]:+.4f},{v['ci95'][1]:+.4f}]"
                           for k, v in al.items() if k.startswith("pass@"))
            print(f"{name:10s} {e['n_targets']:5d} {e['n_per_target']:4d} {m['decode_error_rate']:7.4f} "
                  f"{m['parse_error_rate']:7.4f} {m['other_rejection_rate']:7.4f} {m['accepted_rate']:7.4f} "
                  f"{m['syntax_error_rate']:.4f}({mo['syntax_error_rate']:.4f}) "
                  f"{sy['diff']:+.4f} [{sy['ci95'][0]:+.4f},{sy['ci95'][1]:+.4f}]  {pk}")
    if out["missing"]:
        print("missing:", *out["missing"], sep="\n  ")


if __name__ == "__main__":
    raise SystemExit(main())
