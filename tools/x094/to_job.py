"""X-094 WP-X2 (first half): generations -> `v5e-verify` draw jobs. NOT A GATED MEASUREMENT.

    python tools/x094/to_job.py --prompts /data/scmd/data/x094/prompts --gen G.jsonl [--gen …] \\
        [--arm A] [--out /data/scmd/data/x094/jobs] [--pops v5e_test1000,…] [--conds OPEN,BASE]

For every GENERATION record (`tools/x094/contract.py` GENERATION_FIELDS) and every PROMPT record its
`prompt_id` addresses (a generation of a prompt shared by several (population, pin) records — the
statement-identical v5e/v6b targets under OPEN — is written into EACH of their jobs), one draw record in
`<out>/<arm>/<pop>/<cond>/draws.jsonl`, the shape `v5e_draw.draw_target` writes and `v5e-verify` reads
(`scmd/eval/v5e_draw.py` 341-346; `scmd/eval/v5e_cli.py` 1130-1160):

- `target`, `c`, `draw`; `text` = `contract.extract_proof(reply, name).text` (the verifier's suffix),
  back-translated atom by atom under ANON (`contract.back_translate`); `proof_sha = sha256(text)[:32]`.
  A reply nothing can be extracted from is a FAILURE that never reaches Lean: `text` null and
  `decode_error = "extract:<reason>"`, exactly as an undecodable SCMD draw is.
- under BASE and ANON, the BASE it was shown (S50 #20, `v5e_draw.base_fields`' keys): `slot_consts` (the
  prompt's base, in slot order), `core_consts` `{}`, `load` and `base` = `v5e_verify.base_digest(c,
  slot_consts, core)`, with the arm's whole `core` in the job manifest (`pins/<pin>.json`) — so
  `v5e-verify --citations on` reads the job with no re-assembly.

Beside it `extract.jsonl`, one line per draw record (R-5's diagnostics): the extraction `reason`,
`name_match`, the back-translation's `n_replaced` and `withheld`, and the generation's `truncated`,
`tokens_out`, `stop_reason`, `model_served`. And `manifest.json` (written last; `v5e-verify` reads its
`core` and `draw.load_*`). A job directory is WRITE-ONCE, as `v5e_draw.run_draws` makes it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import importlib.util as _ilu  # noqa: E402

C = sys.modules.get("x094_contract")
if C is None:
    _spec = _ilu.spec_from_file_location("x094_contract", REPO / "tools" / "x094" / "contract.py")
    C = _ilu.module_from_spec(_spec)
    sys.modules["x094_contract"] = C
    _spec.loader.exec_module(C)

FORMAT = "scmd-v5e-draws/1"
X094_FORMAT = "x094-job/1"
JOBS_ROOT = Path("/data/scmd/data/x094/jobs")


class JobError(RuntimeError):
    pass


def proof_sha(text: str) -> str:
    """`v5e_verify.proof_sha`: sha256 of the UTF-8 text, first 32 hex digits."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:32]


def base_digest(c: int, slot_consts: Iterable[int], core: Iterable[int | None]) -> str:
    """`v5e_verify.base_digest`, imported (the verdict key's third part must be the verifier's own)."""
    from scmd.lean.v5e_verify import base_digest as bd
    return bd(c, slot_consts, core)


def draw_record(rec: Mapping[str, Any], gen: Mapping[str, Any], *, core: Sequence[int | None],
                load: Sequence[int]) -> tuple[dict[str, Any], dict[str, Any]]:
    """`(draw record, extract record)` for one generation of one prompt record."""
    ex = C.extract_proof(gen.get("reply") or "", rec["name"], rec.get("statement"))
    text, n_rep, withheld = ex.text, 0, ()
    if text is not None and rec["cond"] == "ANON":
        bt = C.back_translate(text, rec["anon_map"])
        text, n_rep, withheld = bt.source, bt.n_replaced, bt.withheld
    d: dict[str, Any] = {"target": rec["target"], "c": int(rec["c"]), "draw": int(gen["draw"]),
                         "text": text, "proof_sha": proof_sha(text) if text is not None else None,
                         "decode_error": None if text is not None else f"extract:{ex.reason}",
                         "prompt_id": rec["prompt_id"]}
    if rec["cond"] != "OPEN":
        slots = [int(b["c"]) for b in rec["base"]]
        d.update({"slot_consts": slots, "core_consts": {}, "load": [int(load[0]), int(load[1])],
                  "base": base_digest(int(rec["c"]), slots, core)})
    e = {"target": rec["target"], "draw": int(gen["draw"]), "prompt_id": rec["prompt_id"],
         "reason": ex.reason, "name_match": bool(ex.name_match), "n_replaced": int(n_rep),
         "withheld": [list(w) for w in withheld], "truncated": gen.get("truncated"),
         "tokens_out": gen.get("tokens_out"), "stop_reason": gen.get("stop_reason"),
         "model_served": gen.get("model_served")}
    return d, e


def index_prompts(records: Iterable[Mapping[str, Any]]) -> dict[str, list[dict]]:
    """prompt_id -> every PROMPT record it addresses (validated; a malformed record refuses)."""
    out: dict[str, list[dict]] = defaultdict(list)
    for r in records:
        C.validate_prompt(dict(r))
        out[r["prompt_id"]].append(dict(r))
    return dict(out)


def plan_jobs(prompts: Mapping[str, Sequence[Mapping[str, Any]]], gens: Iterable[Mapping[str, Any]], *,
              pins: Mapping[str, Mapping[str, Any]], arm: str | None = None
              ) -> tuple[dict[tuple, list[dict]], dict[tuple, list[dict]], Counter]:
    """Group every (generation, prompt record) pair into jobs keyed `(arm, pop, cond)`.

    REFUSES: a generation whose prompt_id addresses no exported record (it would vanish from the
    denominator), a second generation for the same (arm, prompt_id, draw), and an arm other than
    `arm` when one is named. Returns `(draws, extracts, counts)`."""
    draws: dict[tuple, list[dict]] = defaultdict(list)
    extracts: dict[tuple, list[dict]] = defaultdict(list)
    seen: set[tuple] = set()
    n = Counter()
    for g in gens:
        missing = [k for k in ("arm", "prompt_id", "draw", "reply") if k not in g]
        if missing:
            raise JobError(f"generation record missing {missing}: {str(g)[:200]}")
        if arm is not None and g["arm"] != arm:
            raise JobError(f"generation of arm {g['arm']!r}, --arm says {arm!r}")
        key = (g["arm"], g["prompt_id"], int(g["draw"]))
        if key in seen:
            raise JobError(f"two generations for {key}")
        seen.add(key)
        recs = prompts.get(g["prompt_id"])
        if not recs:
            raise JobError(f"generation {key}: prompt_id addresses no exported prompt record")
        n["generations"] += 1
        for r in recs:
            pin = pins[r["pin"]]
            d, e = draw_record(r, g, core=pin["core"], load=pin["load"])
            jk = (g["arm"], r["pop"], r["cond"])
            draws[jk].append(d)
            extracts[jk].append(e)
            n["draw_records"] += 1
    return dict(draws), dict(extracts), n


def write_job(out: Path, draws: Sequence[Mapping[str, Any]], extracts: Sequence[Mapping[str, Any]], *,
              manifest: Mapping[str, Any]) -> dict[str, Any]:
    """`draws.jsonl` (+ sha256 sidecar), `extract.jsonl`, then `manifest.json` last. Write-once."""
    from scmd.lean.v5e_verify import write_sha256_sidecar

    out.mkdir(parents=True, exist_ok=True)
    f = out / "draws.jsonl"
    if f.exists() or (out / "manifest.json").exists():
        raise JobError(f"{out} already holds a job; a job is write-once — name a new directory")
    order = sorted(range(len(draws)), key=lambda i: (draws[i]["target"], draws[i]["draw"]))
    with open(f, "w", encoding="utf-8") as fh:
        for i in order:
            fh.write(json.dumps(draws[i], ensure_ascii=False, sort_keys=True) + "\n")
    with open(out / "extract.jsonl", "w", encoding="utf-8") as fh:
        for i in order:
            fh.write(json.dumps(extracts[i], ensure_ascii=False, sort_keys=True) + "\n")
    man = dict(manifest)
    man["draws_sha256"] = write_sha256_sidecar(f)
    write_sha256_sidecar(out / "extract.jsonl")
    (out / "manifest.json").write_text(json.dumps(man, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    write_sha256_sidecar(out / "manifest.json")
    return man


def job_manifest(arm: str, pop: str, cond: str, draws: Sequence[Mapping[str, Any]],
                 extracts: Sequence[Mapping[str, Any]], *, pin: Mapping[str, Any],
                 inputs: Mapping[str, Any]) -> dict[str, Any]:
    reasons = Counter(e["reason"] for e in extracts)
    targets = {d["target"] for d in draws}
    per = Counter(d["target"] for d in draws)
    return {"format": FORMAT, "x094": {"format": X094_FORMAT, "arm": arm, "pop": pop, "pin": pin["pin"],
                                       "cond": cond, "citations": "off" if cond == "OPEN" else "on",
                                       **dict(inputs)},
            "arm": f"x094:{arm}", "view_id": pin["view_id"], "database_id": pin["database_id"],
            "release": pin["release"], "core": list(pin["core"]),
            "core_sha256": pin.get("core_sha256"),
            "draw": {"load_seed": int(pin["load"][0]), "load_epoch": int(pin["load"][1]),
                     "n": max(per.values()) if per else 0},
            "n_targets": len(targets), "n_candidates": len(draws),
            "draws_per_target": dict(sorted(Counter(per.values()).items())),
            "decode_errors": sum(1 for d in draws if d["text"] is None),
            "extraction": dict(sorted(reasons.items())),
            "name_match": sum(1 for e in extracts if e["name_match"]),
            "truncated": sum(1 for e in extracts if e.get("truncated")),
            "written_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}


def load_prompts(root: Path, pops: Sequence[str] | None, conds: Sequence[str] | None,
                 variant: str | None = None) -> list[dict]:
    """Every `<pop>/<cond>.jsonl` (or, with `variant`, `<pop>/<cond>-<variant>.jsonl`: amendment 2's
    `OPEN-nofile`, the pre-amendment OPEN prompts the pilot ran on)."""
    out = []
    for f in sorted(root.glob("*/*.jsonl")):
        pop, (cond, _, var) = f.parent.name, f.stem.partition("-")
        if pop in ("sets", "pins") or cond not in C.CONDITIONS or (var or None) != variant:
            continue
        if (pops and pop not in pops) or (conds and cond not in conds):
            continue
        out.extend(C.read_jsonl(f))
    return out


def load_pins(root: Path) -> dict[str, dict]:
    return {f.stem: json.loads(f.read_text("utf-8")) for f in sorted((root / "pins").glob("*.json"))}


def _sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run(prompts_root: Path, gen_files: Sequence[Path], out_root: Path, *, arm: str | None = None,
        pops: Sequence[str] | None = None, conds: Sequence[str] | None = None,
        variant: str | None = None) -> dict[str, Any]:
    prompts = index_prompts(load_prompts(prompts_root, pops, conds, variant))
    sfx = f"-{variant}" if variant else ""
    pins = load_pins(prompts_root)

    def gens() -> Iterable[dict]:
        for f in gen_files:
            yield from C.read_jsonl(f)

    draws, extracts, n = plan_jobs(prompts, gens(), pins=pins, arm=arm)
    inputs = {"prompts": str(prompts_root), "generations": {str(f): _sha256(f) for f in gen_files},
              "prompt_files": {f"{p}/{c}{sfx}": _sha256(prompts_root / p / f"{c}{sfx}.jsonl")
                               for (_a, p, c) in draws}, "variant": variant}
    written = {}
    for (a, pop, cond), ds in sorted(draws.items()):
        pin = pins[prompts[ds[0]["prompt_id"]][0]["pin"]]
        man = job_manifest(a, pop, cond, ds, extracts[(a, pop, cond)], pin=pin, inputs=inputs)
        write_job(out_root / a / pop / f"{cond}{sfx}", ds, extracts[(a, pop, cond)], manifest=man)
        written[f"{a}/{pop}/{cond}{sfx}"] = {k: man[k] for k in ("n_targets", "n_candidates", "decode_errors",
                                                             "extraction")}
    return {"counts": dict(n), "jobs": written}


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prompts", default="/data/scmd/data/x094/prompts")
    ap.add_argument("--gen", action="append", required=True, help="GENERATION JSONL (repeatable)")
    ap.add_argument("--arm", default=None)
    ap.add_argument("--out", default=str(JOBS_ROOT))
    ap.add_argument("--pops", default="")
    ap.add_argument("--conds", default="")
    ap.add_argument("--variant", default=None,
                    help="read <pop>/<cond>-<variant>.jsonl (amendment 2: `nofile`, the pre-amendment OPEN "
                         "prompts) and write <out>/<arm>/<pop>/<cond>-<variant>/")
    a = ap.parse_args(argv)
    res = run(Path(a.prompts), [Path(g) for g in a.gen], Path(a.out), arm=a.arm,
              pops=[x for x in a.pops.split(",") if x] or None, conds=[x for x in a.conds.split(",") if x] or None,
              variant=a.variant)
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
