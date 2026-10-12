"""Post-mortem [S43f]: is D7's OUTCOME robust to using 64 headline draws (the stanza's text) vs 160?"""
import json, random, sys, tomllib
from pathlib import Path
from scmd.eval.v5e_cli import load_jobs
from scmd.eval.v5e_score import pass_table, decide, mean, K_HEADLINE
from scmd.lean.v5e_verify import read_verdicts

camp = Path("/data/scmd/data/s43f_v1")
gate = tomllib.loads(Path("config/gates.toml").read_text())["S43f"]["thresholds"]
pop = json.loads(Path("tests/fixtures/eval_populations_v5e.json").read_text())["populations"]["test1000"]["names"]
floor = set(json.loads((camp / "floor/floor.json").read_text()).get("reachable") or [])
comp = [t for t in pop if t not in floor]
verdicts, _, _ = read_verdicts(sorted((camp / "verdicts").rglob("*.jsonl")))
jobs = load_jobs(camp, verdicts)
head = {(j.arm, j.seed): j for j in jobs if j.ablation is None and j.epochs_completed == 100}
assert len(head) == 6, head.keys()
ns = {k: sorted({len(j.per_target[t]) for t in comp}) for k, j in head.items()}

def run(sub):
    tabs = {}
    for k, j in head.items():
        orig = j.per_target
        j.per_target = {t: sub(v) for t, v in orig.items()}
        tabs[k] = pass_table(j, comp, K_HEADLINE)
        j.per_target = orig
    gains = {a: {s: {t: tabs[(a, s)][t] - tabs[("none", s)][t] for t in comp} for s in (1, 2)}
             for a in ("lean_core", "top100")}
    d = decide(gains, comp, seeds=[1, 2], resamples=int(gate["decision_resamples"]),
               seed=int(gate["decision_seed"]), ci=float(gate["decision_ci"]))
    return {"d7": d["d7"], "arms": {a: {"mean_gain": r["mean_gain"], "ci": r["ci"], "qualifies": r["qualifies"]}
                                    for a, r in d["arms"].items()}}

out = {"n_complement": len(comp), "draws_per_target_headline": {f"{a}.s{s}": v for (a, s), v in ns.items()},
       "all160": run(lambda v: v), "first64": run(lambda v: v[:64]), "last64": run(lambda v: v[-64:])}
rs = []
for i in range(20):
    rng = random.Random(1000 + i)
    rs.append(run(lambda v, rng=rng: [v[j] for j in sorted(rng.sample(range(len(v)), 64))]))
out["random64_x20"] = {"d7": sorted({r["d7"] for r in rs}),
                       "max_mean_gain_any_arm_seed": max(g for r in rs for a in r["arms"].values() for g in a["mean_gain"].values()),
                       "max_ci_hi_any_arm": max(a["ci"][1] for r in rs for a in r["arms"].values())}
Path(sys.argv[1]).write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps(out, indent=1))
