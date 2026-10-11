"""[S43f] case selection for the success/failure dashboard — orchestrator (fa1a0335), 2026-10-11.

Reads the six epoch-100 headline runs (draws + verdicts), the floor and the gold control; selects
10 SUCCESS and 10 FAILURE targets from the 881-target floor complement by a stated, seeded rule;
writes everything the dashboard shows to cases.json. Report-only: nothing gated reads it.

  SUCCESS = a complement target at least one run solved at epoch 100. Stratified so the page is not
            only the easy ones: 4 solved by all 6 runs, 3 by 2-5 runs, 3 by exactly 1 run.
  FAILURE = a complement target NO run solved in 960 draws, whose gold proof the verifier accepts
            (so the target is provable as rendered and the failure is the model's).
  Within each stratum: uniform, random.Random(20261011).

Run from ~/LeanDLLM-v5e-train with the scmd-t211 env.
"""
from __future__ import annotations

import collections
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

C = Path("/data/scmd/data/s43f_v1")
RUNS = [("none", 1), ("none", 2), ("lean_core", 1), ("lean_core", 2), ("top100", 1), ("top100", 2)]
SEED = 20261011
REL = "/data/scmd/scratch/v5e/ml/release-b5"
DBID = "0b031c70b0ae2a672cf2dfcaa2d08dba827eb858b5475e24741334b4cddaed0a"


def rkey(a, s):
    return f"{a}.seed{s}"


def fail_class(status, reason):
    """Coarse failure class from a verdict's reason text (or a decode error)."""
    if status == "decode_error":
        return "decode error"
    r = reason or ""
    for pat, name in [
        (r"unexpected token|expected '|unexpected end|unterminated", "parse error"),
        (r"[Uu]nknown (identifier|constant)|unknown namespace|Unknown constant", "unknown name"),
        (r"[Tt]ype mismatch|Application type mismatch|has type", "type mismatch"),
        (r"unsolved goals", "unsolved goals"),
        (r"unknown tactic", "name used as a tactic"),
        (r"Tactic `[^`]+` failed|Did not find an occurrence|made no progress|failed to (simplify|rewrite)|did not find instance of the pattern|motive is not type correct|linarith failed|omega could not|rfl.*failed|The rfl tactic", "tactic failed"),
        (r"[Ff]ields missing|[Ii]nsufficient number of fields|invalid constructor|too many arguments|function expected|Invalid field", "wrong shape"),
        (r"outside_base|not in BASE|admiss", "inadmissible"),
        (r"timeout|heartbeat|deterministic", "timeout"),
    ]:
        if re.search(pat, r):
            return name
    return "other"


def main():
    from scmd.eval.v5e_cli import _layer
    from scmd.data.view.decode import display

    per = {json.loads(l)["target"]: json.loads(l) for l in open(C / "score-headline/per_target.jsonl")}
    gold_v = {}
    for l in open(C / "controls/none/gold.verdicts.jsonl"):
        v = json.loads(l)
        gold_v[v["target"]] = v["verdict"]
    comp = [t for t, r in per.items() if not r["floor"]]
    nsolve = {t: sum(1 for a, s in RUNS if per[t][f"{rkey(a, s)}.e100"][1] > 0) for t in comp}
    rng = random.Random(SEED)
    strata = {
        "robust (all 6 runs)": sorted(t for t in comp if nsolve[t] == 6),
        "partial (2-5 runs)": sorted(t for t in comp if 2 <= nsolve[t] <= 5),
        "rare (1 run)": sorted(t for t in comp if nsolve[t] == 1),
    }
    succ = []
    for (name, pool), k in zip(strata.items(), (4, 3, 3)):
        succ += [(t, name) for t in rng.sample(pool, k)]
    never = sorted(t for t in comp if nsolve[t] == 0 and gold_v.get(t) == "accepted")
    fail = [(t, "never solved") for t in rng.sample(never, 10)]
    chosen = {t for t, _ in succ + fail}

    # draws + verdicts for all targets (aggregate stats) and detail for the chosen 20
    agg = {"solved": collections.Counter(), "unsolved": collections.Counter()}
    goldlen = {}
    detail = {t: {"runs": {}, "acc": collections.Counter(), "rej": collections.Counter(),
                  "acc_runs": collections.defaultdict(set), "classes": collections.Counter()}
              for t in chosen}
    totals = collections.Counter()
    for a, s in RUNS:
        vpath = C / f"verdicts/{a}/seed{s}/epoch100.jsonl"
        ver = {}
        for l in open(vpath):
            v = json.loads(l)
            ver[(v["target"], v["proof_sha"])] = v
        n = collections.Counter()
        for l in open(C / f"draws/{a}/seed{s}/epoch100/draws.jsonl"):
            d = json.loads(l)
            t = d["target"]
            if d.get("text") is None:
                st, reason, verdict = "decode_error", d.get("decode_error"), "decode_error"
            else:
                v = ver.get((t, d["proof_sha"]), {})
                st, reason, verdict = v.get("status", "unverified"), v.get("reason", ""), v.get("verdict", "unverified")
            cls = "accepted" if verdict == "accepted" else fail_class(st, reason)
            if t in per and not per[t]["floor"]:
                agg["solved" if nsolve[t] else "unsolved"][cls] += 1
                totals[cls] += 1
            if t in chosen:
                D = detail[t]
                D["classes"][cls] += 1
                if verdict == "accepted":
                    n[t] += 1
                    D["acc"][d["text"]] += 1
                    D["acc_runs"][d["text"]].add(rkey(a, s))
                else:
                    D["rej"][(d.get("text") or "", cls, (reason or "")[:600])] += 1
        for t in chosen:
            detail[t]["runs"][rkey(a, s)] = per[t][f"{rkey(a, s)}.e100"]

    L = _layer(REL, DBID)
    db = L.db
    trows = {}
    for tr in db.text_rows():
        trows.setdefault(int(tr["c"]), tr)
    ckey = {}
    for l in open(C / "controls/none/gold/draws.jsonl"):
        g = json.loads(l)
        ckey[g["target"]] = (int(g["c"]), int(g["row"]), g["text"])
    # gold length for every complement target (solved vs never): tokens ~ whitespace pieces
    for t in comp:
        if t in ckey:
            goldlen[t] = len(ckey[t][2].split())

    # BASE: the slots the eval load presents (none arm; the slot SET is arm-independent)
    from scmd.common.paths import load_host_config
    from scmd.train.run import RunSpec
    from scmd.train.v5e import V5eSource
    from scmd.eval import v5e_draw as VD
    spec = RunSpec.load(Path("configs/pilot40m-v5e-none.toml"), [])
    src = V5eSource.from_host(load_host_config("node1"), spec, device="cpu")

    def name_of(c):
        try:
            return display(L.parts(int(c)))
        except Exception:  # noqa: BLE001
            return f"#{c}"

    out = []
    for t, why in succ + fail:
        c, row, gtext = ckey[t]
        rend = db.render(c) or {}
        a = src.asm.assemble(int(row), seed=VD.LOAD_SEED, epoch=VD.LOAD_EPOCH)
        D = detail[t]
        acc = [{"text": x, "count": k, "runs": sorted(D["acc_runs"][x]), "is_gold": x.strip() == gtext.strip()}
               for x, k in D["acc"].most_common(4)]
        rej, seen = [], set()
        for (x, cls, reason), k in D["rej"].most_common():
            if cls == "decode error" and any(r["class"] == "decode error" for r in rej):
                continue
            if x in seen:
                continue
            seen.add(x)
            rej.append({"text": x, "class": cls, "reason": reason, "count": k})
            if len(rej) == 4:
                break
        out.append({"target": t, "kind": "success" if (t, why) in succ else "failure", "stratum": why,
                    "const": c, "row": row, "module": L.module_of(c),
                    "statement": rend.get("text"), "gold": gtext, "gold_db": trows.get(c, {}).get("proof"),
                    "gold_verdict": gold_v.get(t), "base": [name_of(x) for x in a.slot_consts],
                    "runs": D["runs"], "classes": dict(D["classes"]), "accepted": acc, "rejected": rej,
                    "n_runs_solving": nsolve[t]})
    doc = {"format": "s43f-cases/1", "seed": SEED, "rule": __doc__, "cases": out,
           "complement_classes": {k: dict(v) for k, v in agg.items()}, "complement_totals": dict(totals),
           "strata_sizes": {k: len(v) for k, v in strata.items()}, "never_solved_gold_ok": len(never),
           "never_solved": sum(1 for t in comp if nsolve[t] == 0),
           "goldlen": {"solved": sorted(goldlen[t] for t in comp if nsolve[t] and t in goldlen),
                       "never": sorted(goldlen[t] for t in comp if not nsolve[t] and t in goldlen)}}
    (C / "cases").mkdir(exist_ok=True)
    (C / "cases/cases.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False), "utf-8")
    print("wrote", C / "cases/cases.json", len(out))


if __name__ == "__main__":
    main()
