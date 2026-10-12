"""[S43f] post-mortem, follow-up: does each arm WRITE the frequent constants a proof needs? (REPORT-ONLY)

Population: the floor's complement among the 1,000 test targets, split by whether the target's gold
proof (assembled under `lean_core`, `postmortem/gold_lean_core.jsonl`) writes at least one lean_core
constant. For those targets, the rendered text of each such constant (e.g. `rfl`, `mp` in `h.mp`) is
looked for in every epoch-100 draw of every arm. The text is matched with identifier boundaries, so a
needed constant counts the same whether the arm wrote it as a POINTER (`none`) or a CORE token
(`lean_core`, `top100`). It is a text match, so it is approximate. Per-draw acceptance comes from the
campaign's own verdict files.

Run (CPU only): python3 <this file>
Writes /data/scmd/data/s43f_v1/postmortem/core_emission.json
"""
import collections
import json
import re
import time
from pathlib import Path

C = Path("/data/scmd/data/s43f_v1")
OUT = C / "postmortem" / "core_emission.json"


def main():
    floor = set(json.loads((C / "floor/floor.json").read_text())["reachable"])
    need_strings = {}
    for line in open(C / "postmortem/gold_lean_core.jsonl", encoding="utf-8"):
        r = json.loads(line)
        if r["target"] in floor or not r.get("names"):
            continue
        need_strings[r["target"]] = sorted({t for t, how in r["names"] if how == "core"})
    need = {t: s for t, s in need_strings.items() if s}
    pats = {t: [re.compile(r"(?<![\w'])" + re.escape(s) + r"(?![\w'])") for s in ss] for t, ss in need.items()}
    out = {"meta": {"script": __file__, "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "complement_targets": len(need_strings), "targets_needing_lean_core": len(need),
                    "report_only": "nothing gated reads this"}, "runs": {}}
    for arm in ("none", "lean_core", "top100"):
        for seed in (1, 2):
            verdict = {}
            for line in open(C / f"verdicts/{arm}/seed{seed}/epoch100.jsonl", encoding="utf-8"):
                r = json.loads(line)
                verdict[(r["target"], r["proof_sha"])] = r["verdict"]
            c = collections.Counter()
            for line in open(C / f"draws/{arm}/seed{seed}/epoch100/draws.jsonl", encoding="utf-8"):
                r = json.loads(line)
                t = r["target"]
                if t not in need_strings:
                    continue
                g = "need" if t in need else "no_need"
                ok = r["decode_error"] is None and verdict.get((t, r["proof_sha"])) == "accepted"
                c[f"{g}.draws"] += 1
                c[f"{g}.accepted"] += ok
                c[f"{g}.decode_error"] += r["decode_error"] is not None
                c[f"{g}.has_core_token"] += (r.get("n_core") or 0) > 0
                if g == "need" and r["text"] is not None:
                    hit = [bool(p.search(r["text"])) for p in pats[t]]
                    c["need.writes_all_needed"] += all(hit)
                    c["need.writes_any_needed"] += any(hit)
            rates = {}
            for g in ("need", "no_need"):
                n = c[f"{g}.draws"]
                for k in ("accepted", "decode_error", "has_core_token", "writes_all_needed", "writes_any_needed"):
                    if f"{g}.{k}" in c or k in ("accepted", "decode_error", "has_core_token"):
                        rates[f"{g}.{k}"] = round(c[f"{g}.{k}"] / n, 4) if n else None
                rates[f"{g}.draws"] = n
            out["runs"][f"{arm}.seed{seed}"] = rates
    OUT.write_text(json.dumps(out, indent=1), "utf-8")
    print(json.dumps(out["runs"], indent=1))


if __name__ == "__main__":
    main()
