"""WP-D's tables from the scratch artifacts (doc/v6-verifier-2026-10-19.md is written from these).

    python tools/measure/v6_wpd_tables.py verdicts <draw dir> <verdicts.jsonl> [...]   # family x verdict x reason
    python tools/measure/v6_wpd_tables.py floor <draw dir> <floor dir>                  # tactic x family
    python tools/measure/v6_wpd_tables.py tree <requests.jsonl> <out dir>               # per-family smoke table
"""
from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from scmd.lean.v5e_verify import AUDIT_TAG, family_of_module  # noqa: E402


def _lines(p):
    with open(p, "rb") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def reason_class(verdict: str, reason: str) -> str:
    r = reason
    if verdict == "accepted":
        return r
    if AUDIT_TAG in r:
        return "audit: " + ("no constant" if "no constant" in r else "nonstandard axioms")
    if "no `axioms`" in r:
        return "oracle answered no axioms"
    m = re.search(r"[Uu]nknown identifier [`']?([^`'\s]+)", r)
    if m:
        return "Unknown identifier (local)" if re.match(r"[xh][₀-₉]+$", m.group(1)) else "Unknown identifier (other)"
    for key in ("unknown tactic", "unknown constant", "unexpected token", "Unknown constant", "unsolved goals",
                "type mismatch", "failed to synthesize", "no goals", "simp made no progress", "linarith failed",
                "omega could not", "decide", "ring failed", "positivity failed", "tauto failed", "aesop",
                "failed", "CommandElabM", "unknown namespace", "module_too_heavy", "module_failed", "timeout"):
        if key in r:
            return key
    return r[:60]


def cmd_verdicts(draw_dir: str, *verdict_files: str) -> int:
    rows = {r["target"]: r for r in _lines(Path(draw_dir) / "rows.jsonl")}
    for vf in verdict_files:
        meta = json.loads(Path(vf + ".meta.json").read_text())
        print(f"\n## {vf}\n audit_mode={meta.get('audit_mode')} dense_names={meta.get('dense_names')} "
              f"wall_s={meta.get('wall_s')} cpu={meta.get('cpu_s')} rewrite={meta.get('rewrite')} "
              f"calls={meta.get('rowcheck_calls')} bisect={meta.get('bisect_calls')} caps={[s.get('caps_gb') for s in meta.get('summaries', [])]}")
        tab = collections.defaultdict(collections.Counter)
        reasons = collections.defaultdict(collections.Counter)
        chg = collections.defaultdict(collections.Counter)
        for v in _lines(vf):
            fam = family_of_module(v["module"])
            tab[fam][v["verdict"]] += 1
            reasons[fam][(v["verdict"], reason_class(v["verdict"], v["reason"]))] += 1
            r = rows.get(v["target"]) or {}
            if "proof_changed" in r:
                chg[(fam, "changed" if r["proof_changed"] else "unchanged")][v["verdict"]] += 1
        verdicts = sorted({k for c in tab.values() for k in c})
        print("| family | n | " + " | ".join(verdicts) + " |")
        print("|---|---|" + "---|" * len(verdicts))
        for fam in sorted(tab):
            n = sum(tab[fam].values())
            print(f"| {fam} | {n} | " + " | ".join(str(tab[fam].get(k, 0)) for k in verdicts) + " |")
        print("\nreasons:")
        for fam in sorted(reasons):
            for (vd, rc), n in reasons[fam].most_common():
                print(f"  {fam:9s} {vd:17s} {n:4d}  {rc}")
        if chg:
            print("\nby compaction-changed proof:")
            for (fam, kind), c in sorted(chg.items()):
                print(f"  {fam:9s} {kind:9s} {dict(sorted(c.items()))}")
    return 0


def cmd_floor(draw_dir: str, floor_dir: str) -> int:
    fam_of = {r["target"]: r["family"] for r in _lines(Path(draw_dir) / "rows.jsonl")}
    doc = json.loads((Path(floor_dir) / "floor.json").read_text())
    bat = doc["battery"]
    tab = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    reach = collections.defaultdict(set)
    n_fam = collections.Counter(fam_of.values())
    from scmd.lean.v5e_verify import proof_sha
    sha_of = {proof_sha(f":= {t}"): t for t in bat}
    for v in _lines(Path(floor_dir) / "verdicts.jsonl"):
        t = sha_of.get(v["proof_sha"])
        fam = fam_of.get(v["target"], family_of_module(v["module"]))
        tab[t][fam][v["verdict"]] += 1
        if v["verdict"] == "accepted":
            reach[fam].add(v["target"])
        if v["verdict"] != "accepted":
            tab[t][fam]["reason:" + reason_class(v["verdict"], v["reason"])] += 1
    fams = sorted(n_fam)
    print(f"floor: {doc['n_reachable']}/{doc['n_targets']} reachable overall ({doc['floor']:.4f}); wall {doc['wall_s']} s; "
          f"unverified {doc['n_unverified']}; counts {doc['counts']}")
    print("per family floor: " + ", ".join(f"{f} {len(reach[f])}/{n_fam[f]}" for f in fams))
    print("\n| tactic | " + " | ".join(f"{f} accepted / dominant failure" for f in fams) + " |")
    print("|---|" + "---|" * len(fams))
    for t in bat:
        cells = []
        for f in fams:
            c = tab[t][f]
            acc = c.get("accepted", 0)
            rs = [(k[7:], n) for k, n in c.items() if k.startswith("reason:")]
            rs.sort(key=lambda x: -x[1])
            cells.append(f"{acc}/{n_fam[f]}" + (f" ({rs[0][0]} ×{rs[0][1]})" if rs else ""))
        print(f"| `{t}` | " + " | ".join(cells) + " |")
    return 0


def cmd_tree(requests: str, out_dir: str) -> int:
    req = {str(r["id"]): r for r in _lines(Path(requests))}
    per = collections.defaultdict(collections.Counter)
    wall = collections.defaultdict(float)
    rss = collections.defaultdict(int)
    mods = collections.defaultdict(int)
    for p in sorted(Path(out_dir).glob("*.jsonl")):
        ls = list(_lines(p))
        head, body = ls[0], ls[1:]
        fam = family_of_module(head["_module"])
        mods[fam] += 1
        wall[fam] += float(head.get("wall_s") or 0) + float((head.get("first_attempt") or {}).get("wall_s") or 0)
        rss[fam] = max(rss[fam], int(head.get("maxrss_mb") or 0))
        c = per[fam]
        c["modules_failed"] += head.get("status") != "ok"
        for o in body:
            c["rows"] += 1
            r = req.get(str(o.get("id"))) or {}
            st = o.get("status")
            c["gold_accepted"] += st in ("exact", "alpha")
            c["r2_equal"] += o.get("rt_syntax_equal") is True
            c["printed"] += o.get("printed") is not None
            c["text_orig"] += o.get("text") == "orig"
            c["module_failed"] += st == "module_failed"
            src = o.get("src")
            if src is not None and o.get("proof_off") is not None:
                dumped = src.encode("utf-8")[int(o["proof_off"]):].decode("utf-8", "replace")
                served = r.get("proof_served", r.get("proof"))
                c["src_ne_served"] += (served is not None and dumped != served)
                c["src_eq_served"] += (served is not None and dumped == served)
            if st not in ("exact", "alpha") and st is not None:
                c["fail:" + reason_class("rejected", f"{st}: {o.get('detail') or ''}")] += 1
    fams = sorted(per)
    print("| family | modules | rows | gold accepted (R1) | R2 (rt tree equal) | printed | checked on orig text | dump src ≠ served proof | wall s (sum) | maxrss MB (max) |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for f in fams:
        c = per[f]
        print(f"| {f} | {mods[f]} ({c['modules_failed']} failed) | {c['rows']} | {c['gold_accepted']} | {c['r2_equal']} | {c['printed']} | "
              f"{c['text_orig']} | {c['src_ne_served']} | {wall[f]:.1f} | {rss[f]} |")
    print("\nfailures:")
    for f in fams:
        for k, n in per[f].most_common():
            if k.startswith("fail:"):
                print(f"  {f:9s} {n:4d}  {k[5:]}")
    return 0


if __name__ == "__main__":
    cmd = {"verdicts": cmd_verdicts, "floor": cmd_floor, "tree": cmd_tree}[sys.argv[1]]
    sys.exit(cmd(*sys.argv[2:]))
