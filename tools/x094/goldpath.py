"""X-094 U-1: the gold path through the competitor pipeline. NOT A GATED MEASUREMENT.

    python tools/x094/goldpath.py jobs  --pop v5e_test1000 --cond OPEN [--cond BASE]   # synthesize + to_job
    python tools/x094/goldpath.py cmds  --pop v5e_test1000 --cond OPEN                 # the v5e-verify argv
    python tools/x094/goldpath.py read  --pop v5e_test1000 --cond OPEN                 # acceptance vs SCMD's control

Doc §7 U-1: for every (population, condition) the gold proof sent through render -> fenced block ->
extraction -> job writer -> `v5e-verify` (with the condition's rule) must verify on >= 0.99 of the targets
whose gold verifies in SCMD's own gold control; otherwise that (population, condition) is unread for
every arm. The synthetic reply (`gold_reply`) is what a model that recalled the gold proof would write:
one fenced `lean` block `theorem <name> <statement> <gold proof>`. Each (population, condition) is run
on ITS OWN prompts (`to_job.run(pops=[pop])`), so a prompt shared across pins carries each pin's own gold.

SCMD's own gold control (`REFERENCES`): v5e — `[S43f]`'s `controls/none/gold` (`v5e-draw --gold`, the view's
decoded gold, verified at the same pins); v6b — the release's own row check (`text/rows.jsonl` `check`,
the `elab` stage's `rowCheck` on the gold, the code `rowcheck` re-runs), because no v6b gold control at
the population's scale exists yet (`/data/scmd/data/s50_v1` absent, 2026-10-29).
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Mapping, Sequence

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import importlib.util as _ilu  # noqa: E402


def _load(name: str, file: str) -> Any:
    m = sys.modules.get(name)
    if m is None:
        spec = _ilu.spec_from_file_location(name, REPO / "tools" / "x094" / file)
        m = _ilu.module_from_spec(spec)
        sys.modules[name] = m
        spec.loader.exec_module(m)
    return m


C = _load("x094_contract", "contract.py")
TJ = _load("x094_to_job", "to_job.py")

ARM = "gold"
PROMPTS = Path("/data/scmd/data/x094/prompts")
JOBS = Path("/data/scmd/data/x094/jobs")
BENCH_PYTHON = "/home/maxbrain/miniconda3/envs/scmd/bin/python"
#: The verifier pins per pin (`floor.json` / `gold.verdicts` metas; `tools/v6_draw_queue.py`'s oracle) and
#: the launcher's packing defaults (WP-S3/S4, `v6_draw_queue.Plan.verify_*`).
ORACLE: dict[str, list[str]] = {
    "v5e": ["--release", "/data/scmd/scratch/v5e/ml/release-b5",
            "--scmd-bench", "/home/maxbrain/scmd-bench-probe",
            "--spec", "/home/maxbrain/scmd-bench-probe/corpora/v5e-mathlibonly.toml"],
    "v6b": ["--release", "/data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da",
            "--scmd-bench", "/home/maxbrain/scmd-bench-lead/v6-wpd",
            "--spec", "/home/maxbrain/scmd-bench-lead/v6-wpd/corpora/v6a.toml"],
}
PACKING = ["--packing", "heavy", "--bisect", "shared", "--bisect-arity", "16"]
REFERENCES: dict[str, dict[str, str]] = {
    "v5e_test1000": {"kind": "verdicts", "path": "/data/scmd/data/s43f_v1/controls/none/gold.verdicts.jsonl"},
    "v6b_mathlib": {"kind": "release_check", "path": "/data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da"},
    "v6b_p2m": {"kind": "release_check", "path": "/data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da"},
    "v6b_ns_euler": {"kind": "release_check", "path": "/data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da"},
    "v6b_init": {"kind": "release_check", "path": "/data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da"},
    "v6b_std": {"kind": "release_check", "path": "/data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da"},
}
THRESHOLD = 0.99


def gold_reply(rec: Mapping[str, Any]) -> str:
    """The reply a model recalling the gold proof writes: one fenced `lean` block holding the theorem."""
    gold = str(rec["gold_proof"])
    sep = " " if gold.lstrip().startswith(":=") else "\n"
    return f"Here is the proof.\n\n```lean\ntheorem {rec['name']} {rec['statement']}{sep}{gold}\n```\n"


def synthesize(records: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """One GENERATION record per distinct prompt_id of `records` (draw 0, arm `gold`)."""
    out, seen = [], set()
    for r in records:
        if r["prompt_id"] in seen:
            continue
        seen.add(r["prompt_id"])
        out.append({"arm": ARM, "prompt_id": r["prompt_id"], "draw": 0, "reply": gold_reply(r),
                    "tokens_out": None, "truncated": False, "stop_reason": "synthetic",
                    "model_served": "gold", "wall_s": 0.0,
                    "meta": {"rule": "goldpath.gold_reply: ```lean theorem <name> <statement> <gold>```"}})
    return out


def anon_gold(gold: str, occs: Sequence[Mapping[str, Any]], eta_of: Mapping[int, str],
              full_of: Mapping[int, str]) -> tuple[str, int, int]:
    """The gold proof as a model shown ANON's slot names would write it: every occurrence of a randomised
    slot's constant that the VIEW'S OWN classifier calls a plain-identifier citation (`okind == "term"`:
    `scmd.data.view.source.occurrence_kind`, the classifier the citation check and the view's write set
    use — so a structure-instance field label `mp h₀ := …`, a case label `| succ n =>`, an option and
    a notation are never renamed), whose text is a dotted suffix of the constant's name (`@` kept),
    becomes the slot's name. A dot-notation use, an alias, a `_root_.`-spelled one and one inside a
    universe instantiation `.{…}` (the release records `isSheaf_iff.{w}`'s `w` as a constant occurrence,
    which SCMD's own decoded gold control also fails on) stay as written
    (the slot's constant is still in BASE, so the citation check admits it). Each `occs` entry carries
    `okind` (`make_anon_jobs` computes it). Returns `(text, n_anonymised, n_kept)`."""
    reps: list[tuple[int, int, str]] = []
    kept = 0
    seen: set[tuple[int, int]] = set()
    for o in occs:
        c = o.get("const")
        if c is None or int(c) not in eta_of:
            continue
        a, b = int(o["s"]), int(o["e"])
        if (a, b) in seen:
            continue
        seen.add((a, b))
        txt = gold[a:b]
        at = txt.startswith("@")
        comps = (txt[1:] if at else txt).split(".")
        u = gold.rfind(".{", 0, a)
        in_universes = u >= 0 and "}" not in gold[u:a]      # `foo.{w}`: a level, never a citation
        if o.get("okind") != "term" or in_universes or full_of[int(c)].split(".")[-len(comps):] != comps:
            kept += 1
            continue
        reps.append((a, b, ("@" if at else "") + eta_of[int(c)]))
    out = gold
    for a, b, r in sorted(reps, reverse=True):
        out = out[:a] + r + out[b:]
    return out, len(reps), kept


def classified_occurrences(db: Any, t: Mapping[str, Any], names: Mapping[int, str]) -> list[dict[str, Any]]:
    """Text row `t`'s proof occurrences of the constants in `names`, each with `okind` =
    `source.occurrence_kind` over the proof's own case-label spans (`case_label_spans` of its tactic
    records): the reading `v5e_verify.proof_citations` and `tools/measure/cst2k_release.py` make."""
    from scmd.data.view.source import case_label_spans, occurrence_kind

    recs = db.proof_records_of(t, ("occ", "tactic")) or []
    text = t["proof"]
    alts = case_label_spans(text, [(o["s"], o["e"], str(o.get("kind", ""))) for o in recs if o["t"] == "tactic"])
    out = []
    for o in recs:
        if o["t"] != "occ" or o.get("const") is None or int(o["const"]) not in names:
            continue
        s, e = int(o["s"]), int(o["e"])
        k = occurrence_kind(o, names[int(o["const"])], text[s:e], before=text[max(0, s - 2):s],
                            after=text[e:e + 4], case_label=any(a <= s and e <= b for a, b in alts))
        out.append({**o, "okind": k})
    return out


def make_anon_jobs(pop: str, *, prompts_root: Path = PROMPTS, jobs_root: Path = JOBS) -> dict[str, Any]:
    """U-1 for ANON: the gold, anonymised by `anon_gold` from the release's own occurrence records, through
    the ANON pipeline (`to_job`: extraction, then `contract.back_translate`)."""
    import re as _re

    from scmd.data.vendor.scmdb_reader import Database

    recs = list(C.read_jsonl(prompts_root / pop / "ANON.jsonl"))
    pin = json.loads((prompts_root / "pins" / f"{recs[0]['pin']}.json").read_text("utf-8"))
    rel = Path(pin["read_release"])
    want = {int(r["c"]) for r in recs}
    rows: dict[int, dict] = {}
    pat = _re.compile(r'"c":(\d+)[,}]')
    with open(rel / "text" / "rows.jsonl", encoding="utf-8") as fh:
        for line in fh:
            m = pat.search(line, 0, 400)
            if m is not None and int(m.group(1)) in want:
                o = json.loads(line)
                rows.setdefault(int(o["c"]), o)
    db = Database(rel)
    gens, stats = [], Counter()
    for r in sorted(recs, key=lambda x: (rows[int(x["c"])]["module"], x["target"])):
        t = rows[int(r["c"])]
        if t["proof"] != r["gold_proof"]:
            raise ValueError(f"{r['target']}: the release's proof is not the record's gold")
        eta_of = {int(b["c"]): b["name"] for b in r["base"] if b["name"] in r["anon_map"]}
        full_of = {int(b["c"]): b.get("full") or r["anon_map"][b["name"]].removeprefix("_root_.")
                   for b in r["base"] if b["name"] in r["anon_map"]}
        text, n_anon, n_kept = anon_gold(t["proof"], classified_occurrences(db, t, full_of), eta_of, full_of)
        stats["anonymised"] += n_anon
        stats["kept"] += n_kept
        stats["targets_with_anon"] += bool(n_anon)
        g = synthesize([{**r, "gold_proof": text}])[0]
        g["meta"] = {"rule": "goldpath.anon_gold over Database.proof_refs_of, then gold_reply",
                     "n_anonymised": n_anon, "n_kept": n_kept}
        gens.append(g)
    gd = jobs_root / ARM / "_generations"
    gd.mkdir(parents=True, exist_ok=True)
    gf = gd / f"{pop}-ANON.jsonl"
    with open(gf, "w", encoding="utf-8") as fh:
        for g in gens:
            fh.write(json.dumps(g, ensure_ascii=False, sort_keys=True) + "\n")
    res = TJ.run(prompts_root, [gf], jobs_root, arm=ARM, pops=[pop], conds=["ANON"])
    res["anon_gold"] = dict(stats)
    return res


def verify_argv(pin: str, job: Path, cond: str, *, jobs: int = 2, python: str = sys.executable) -> list[str]:
    """`v5e-verify` on one job at the pin's oracle, the condition's citation rule, mathlib-family caps
    (`FAMILY_CAPS`; a P2M job is refused here: it needs 64 GB workers on a quiet node1)."""
    from scmd.lean.v5e_verify import FAMILY_CAPS
    pop = job.parent.name
    fam = pop.split("_", 1)[1] if pop.startswith("v6b_") else "mathlib"
    c, h, s = FAMILY_CAPS[fam]
    return [python, "-m", "scmd.eval.cli", "v5e-verify", *ORACLE[pin], "--python", BENCH_PYTHON,
            "--cap-gb", str(c), "--heavy-cap-gb", str(h), "--slice-cap-gb", str(s), "--jobs", str(jobs),
            *PACKING, "--citations", "off" if cond == "OPEN" else "on", "--draws", str(job),
            "--out", str(job) + ".verdicts.jsonl"]


def reference_verified(pop: str, targets: Mapping[str, int], *, path: str | None = None) -> dict[str, bool]:
    """target -> did SCMD's own gold control verify it (`REFERENCES[pop]`)."""
    ref = REFERENCES[pop]
    p = path or ref["path"]
    if ref["kind"] == "verdicts":
        out: dict[str, bool] = {}
        for v in C.read_jsonl(p):
            t = v.get("target")
            if t in targets:
                out[t] = out.get(t, False) or v.get("verdict") == "accepted"
        return out
    want = {int(c): k for k, c in targets.items()}
    out = {}
    import re
    pat = re.compile(r'"c":(\d+)[,}]')
    with open(Path(p) / "text" / "rows.jsonl", encoding="utf-8") as fh:
        for line in fh:
            m = pat.search(line, 0, 400)
            if m is None or int(m.group(1)) not in want:
                continue
            o = json.loads(line)
            out[want[int(o["c"])]] = o.get("status") == "ok" and o.get("check") in ("exact", "alpha")
    return out


def failure_class(v: Mapping[str, Any] | None, ex: Mapping[str, Any] | None, rec: Mapping[str, Any]) -> str:
    """A named class for one non-accepted gold-path target (doc §7 U-1's diagnosis)."""
    if ex is not None and ex.get("reason") != "ok":
        return f"extract:{ex['reason']}"
    if v is None:
        return "no_verdict"
    verdict, reason = v.get("verdict"), str(v.get("reason") or v.get("detail") or "")
    if verdict == "refused_citation":
        return "refused_citation"
    if verdict == "rejected":
        renamed = bool(rec["strata"].get("renamed"))
        if "unknown identifier" in reason or "unknown constant" in reason:
            return "rejected:unknown_identifier" + (":renamed_row" if renamed else "")
        return "rejected:" + (reason.split(":")[0][:40] if reason else "?")
    return str(verdict)


def read(pop: str, cond: str, *, jobs_root: Path = JOBS, prompts_root: Path = PROMPTS,
         reference: str | None = None) -> dict[str, Any]:
    job = jobs_root / ARM / pop / cond
    recs = {r["target"]: r for r in C.read_jsonl(prompts_root / pop / f"{cond}.jsonl")}
    ex = {e["target"]: e for e in C.read_jsonl(job / "extract.jsonl")}
    vfile = Path(str(job) + ".verdicts.jsonl")
    verd: dict[str, dict] = {}
    for v in C.read_jsonl(vfile):
        verd[v["target"]] = v
    ref = reference_verified(pop, {k: r["c"] for k, r in recs.items()}, path=reference)
    acc = {k: (verd.get(k) or {}).get("verdict") == "accepted" for k in recs}
    gold_ok = [k for k in recs if ref.get(k)]
    passed = [k for k in gold_ok if acc[k]]
    classes = Counter(failure_class(verd.get(k), ex.get(k), recs[k]) for k in gold_ok if not acc[k])
    examples: dict[str, list] = {}
    for k in gold_ok:
        if acc[k]:
            continue
        cl = failure_class(verd.get(k), ex.get(k), recs[k])
        if len(examples.setdefault(cl, [])) < 4:
            v = verd.get(k) or {}
            examples[cl].append({"target": k, "reason": str(v.get("reason") or "")[:240]})
    frac = len(passed) / len(gold_ok) if gold_ok else None
    meta = json.loads(Path(str(vfile) + ".meta.json").read_text("utf-8")) if Path(str(vfile) + ".meta.json").is_file() else {}
    return {"pop": pop, "cond": cond, "n_targets": len(recs), "reference": REFERENCES[pop],
            "n_reference_verified": len(gold_ok), "n_pipeline_accepted": sum(acc.values()),
            "n_accepted_of_reference": len(passed), "acceptance": frac, "threshold": THRESHOLD,
            "pass": frac is not None and frac >= THRESHOLD,
            "accepted_not_in_reference": sorted(k for k in recs if acc[k] and not ref.get(k)),
            "failure_classes": dict(classes.most_common()), "examples": examples,
            "verdict_counts": meta.get("counts"), "citations": meta.get("citations"),
            "pins": meta.get("pins"), "wall_s": meta.get("wall_s")}


def summary(jobs_root: Path = JOBS) -> dict[str, Any]:
    """U-1 per (population, condition): every `<pop>/<cond>.goldpath.json` `read` wrote."""
    out: dict[str, Any] = {"threshold": THRESHOLD, "rows": {}}
    for f in sorted((jobs_root / ARM).glob("*/*.goldpath.json")):
        r = json.loads(f.read_text("utf-8"))
        out["rows"][f"{r['pop']}/{r['cond']}"] = {
            k: r.get(k) for k in ("n_targets", "n_reference_verified", "n_accepted_of_reference", "acceptance",
                                  "pass", "n_pipeline_accepted", "failure_classes", "citations", "verdict_counts")}
        out["rows"][f"{r['pop']}/{r['cond']}"]["reference"] = r["reference"]["kind"]
    out["all_pass"] = bool(out["rows"]) and all(v["pass"] for v in out["rows"].values())
    return out


def make_jobs(pop: str, conds: Sequence[str], *, prompts_root: Path = PROMPTS, jobs_root: Path = JOBS,
              gen_dir: Path | None = None) -> dict[str, Any]:
    out = {}
    for cond in conds:
        recs = list(C.read_jsonl(prompts_root / pop / f"{cond}.jsonl"))
        gens = synthesize(recs)
        gd = gen_dir or (jobs_root / ARM / "_generations")
        gd.mkdir(parents=True, exist_ok=True)
        gf = gd / f"{pop}-{cond}.jsonl"
        with open(gf, "w", encoding="utf-8") as fh:
            for g in gens:
                fh.write(json.dumps(g, ensure_ascii=False, sort_keys=True) + "\n")
        out[cond] = TJ.run(prompts_root, [gf], jobs_root, arm=ARM, pops=[pop], conds=[cond])
    return out


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("jobs", "cmds", "read", "summary"))
    ap.add_argument("--pop", default="")
    ap.add_argument("--cond", action="append", default=[])
    ap.add_argument("--prompts", default=str(PROMPTS))
    ap.add_argument("--jobs-root", default=str(JOBS))
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--reference", default=None, help="override REFERENCES[pop]'s path")
    a = ap.parse_args(argv)
    if a.cmd == "summary":
        res = summary(Path(a.jobs_root))
        (Path(a.jobs_root) / ARM / "U1.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", "utf-8")
        print(json.dumps(res, indent=1))
        return 0
    if not a.pop or not a.cond:
        raise SystemExit("--pop and --cond are required")
    pin = "v5e" if a.pop.startswith("v5e") else "v6b"
    if a.cmd == "jobs":
        res = make_jobs(a.pop, [c for c in a.cond if c != "ANON"], prompts_root=Path(a.prompts),
                        jobs_root=Path(a.jobs_root))
        if "ANON" in a.cond:
            res["ANON"] = make_anon_jobs(a.pop, prompts_root=Path(a.prompts), jobs_root=Path(a.jobs_root))
        print(json.dumps(res, indent=1))
    elif a.cmd == "cmds":
        for cond in a.cond:
            print(" ".join(verify_argv(pin, Path(a.jobs_root) / ARM / a.pop / cond, cond, jobs=a.jobs)))
    else:
        res = [read(a.pop, cond, jobs_root=Path(a.jobs_root), prompts_root=Path(a.prompts),
                    reference=a.reference) for cond in a.cond]
        for r in res:
            out = Path(a.jobs_root) / ARM / a.pop / f"{r['cond']}.goldpath.json"
            out.write_text(json.dumps(r, indent=1, sort_keys=True) + "\n", "utf-8")
        print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
